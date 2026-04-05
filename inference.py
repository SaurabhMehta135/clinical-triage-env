"""inference.py — OpenEnv-mandatory inference entry-point.

Drives an LLM agent through the Clinical Triage Environment, calling the
local FastAPI server via httpx, and logs results in the required
[START]/[STEP]/[END] format.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
import textwrap
import time
from typing import Any

import httpx
from openai import OpenAI

# ── Configuration ────────────────────────────────────────────────
API_KEY = os.getenv("HF_TOKEN") or os.getenv("API_KEY")
API_BASE_URL = os.getenv("API_BASE_URL", "https://router.huggingface.co/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "Qwen/Qwen2.5-72B-Instruct")
ENV_BASE_URL = os.getenv("ENV_BASE_URL", "http://localhost:7860")
ENV_NAME = "clinical-triage-env"
TASKS = ["basic_triage", "critical_flags", "complex_multisystem"]
MAX_STEPS = 5

def get_system_prompt(task_name: str) -> str:
    base = """
    You are a clinical triage AI assistant in an emergency department.
    Given a patient note and vitals, respond with ONLY a JSON object:
    {
      "esi_level": <int 1-5>,
      "complaint_category": <"cardiac"|"respiratory"|"neurological"|
                             "trauma"|"psychiatric"|"general">,
      "critical_flags": [<strings from allowed list below>],
      "disposition": <"admit_icu"|"admit_ward"|"observe"|
                      "discharge"|"refer_specialist">,
      "reasoning": <your detailed clinical reasoning — minimum 30 words>
    }
    
    Allowed critical_flags values ONLY:
    chest_pain, stroke_symptoms, sepsis, altered_mental_status,
    respiratory_failure, hemorrhage, anaphylaxis, overdose,
    cardiac_arrest, thunderclap_headache
    
    ESI Scale:
    1 = Immediate (dying, needs resuscitation NOW)
    2 = Emergent (high risk, confused, severe pain)
    3 = Urgent (needs 2+ resources, stable vitals)
    4 = Less Urgent (needs 1 resource)
    5 = Non-Urgent (no resources needed)
    
    Be conservative: when in doubt assign HIGHER acuity.
    """
    
    if task_name == "complex_multisystem":
        base += """
        HARD MODE: These cases have hidden diagnoses and misleading 
        presentations. Read every word carefully. Check medications 
        for implied conditions. Vitals may appear deceptively normal.
        Provide thorough reasoning of at least 50 words.
        """
    elif task_name == "critical_flags":
        base += """
        MEDIUM MODE: Look carefully for subtle critical findings buried 
        in the note. Do not anchor on the chief complaint alone.
        Check labs, timing, and physical exam findings carefully.
        """
    
    return textwrap.dedent(base).strip()

# ── Dry-run default action ───────────────────────────────────────
DRY_RUN_ACTION: dict[str, Any] = {
    "esi_level": 2,
    "complaint_category": "cardiac",
    "critical_flags": ["chest_pain"],
    "disposition": "admit_ward",
    "reasoning": "dry run test action",
}


# ── Logging helpers (mandatory OpenEnv format) ───────────────────

def log_start(task_name: str) -> None:
    """Emit required [START] line."""
    print(
        f"[START] task={task_name} env={ENV_NAME} model={MODEL_NAME}"
    )


def log_step(
    step: int,
    action: dict[str, Any],
    reward_value: float,
    done: bool,
    error: str | None = None,
    reasoning_score: float | None = None,
) -> None:
    """Emit required [STEP] line.

    - reward formatted to 2 decimal places
    - done and error use lowercase true/false/null
    """
    action_json = json.dumps(action, separators=(",", ":"))
    done_str = "true" if done else "false"
    error_str = "null" if error is None else json.dumps(error)
    rs = f" reasoning={reasoning_score:.2f}" if reasoning_score is not None else ""
    print(
        f"[STEP] step={step} "
        f"action={action_json} "
        f"reward={reward_value:.2f} "
        f"done={done_str} "
        f"error={error_str}{rs}", flush=True
    )


def log_end(
    success: bool,
    steps: int,
    score: float,
    rewards: list[float],
) -> None:
    """Emit required [END] line.

    - success is lowercase true/false
    - score clamped to [0.0, 1.0]
    """
    success_str = "true" if success else "false"
    clamped_score = min(max(score, 0.0), 1.0)
    rewards_str = ",".join(f"{r:.2f}" for r in rewards)
    print(
        f"[END] success={success_str} steps={steps} "
        f"score={clamped_score:.2f} rewards={rewards_str}"
    )


# ── LLM interaction ──────────────────────────────────────────────

def build_user_prompt(observation: dict[str, Any]) -> str:
    """Build a user prompt from an environment observation."""
    vitals = observation.get("vitals", {})
    vitals_str = (
        f"HR {vitals.get('hr', '?')}, BP {vitals.get('bp', '?')}, "
        f"SpO2 {vitals.get('spo2', '?')}%, Temp {vitals.get('temp', '?')}°C, "
        f"RR {vitals.get('rr', '?')}"
    )
    return textwrap.dedent(f"""\
        PATIENT ID: {observation.get('patient_id', 'unknown')}
        ARRIVAL MODE: {observation.get('arrival_mode', 'unknown')}
        CHIEF COMPLAINT: {observation.get('chief_complaint', '')}
        VITALS: {vitals_str}

        TRIAGE NOTE:
        {observation.get('note', '')}

        Respond with a JSON triage decision.
    """)


def parse_llm_response(text: str) -> dict[str, Any]:
    """Extract a JSON object from the LLM's response text."""
    text = text.strip()

    # Remove markdown code fences if present
    if text.startswith("```"):
        lines = text.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        text = "\n".join(lines).strip()

    # Try direct JSON parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try to find JSON object in the text
    match = re.search(r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass

    # Fallback: return a safe default
    return {
        "esi_level": 3,
        "complaint_category": "general",
        "critical_flags": [],
        "disposition": "observe",
        "reasoning": f"Failed to parse LLM response: {text[:200]}",
    }


def call_llm(client: OpenAI, observation: dict[str, Any], task_name: str) -> dict[str, Any]:
    """Send observation to LLM and parse the triage action."""
    user_prompt = build_user_prompt(observation)
    system_prompt = get_system_prompt(task_name)
    tokens = 300 if task_name == "complex_multisystem" else 1024
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.1,
            max_tokens=tokens,
        )
        raw = response.choices[0].message.content or ""
        action = parse_llm_response(raw)
    except Exception as e:
        action = {
            "esi_level": 3,
            "complaint_category": "general",
            "critical_flags": [],
            "disposition": "observe",
            "reasoning": f"LLM call failed: {e}",
        }

    # Validate and clamp values
    action["esi_level"] = max(1, min(5, int(action.get("esi_level", 3))))
    valid_categories = {
        "cardiac", "respiratory", "neurological",
        "trauma", "psychiatric", "general",
    }
    if action.get("complaint_category") not in valid_categories:
        action["complaint_category"] = "general"
    valid_dispositions = {
        "admit_icu", "admit_ward", "observe",
        "discharge", "refer_specialist",
    }
    if action.get("disposition") not in valid_dispositions:
        action["disposition"] = "observe"
    if not isinstance(action.get("critical_flags"), list):
        action["critical_flags"] = []
    if not isinstance(action.get("reasoning"), str):
        action["reasoning"] = ""

    return action


# ── Main loop ────────────────────────────────────────────────────

async def run_task(
    client: OpenAI | None,
    http_client: httpx.AsyncClient,
    task_name: str,
    dry_run: bool = False,
) -> float:
    """Run a single task and return the mean score."""
    log_start(task_name)

    # Reset environment
    resp = await http_client.post(
        f"{ENV_BASE_URL}/reset",
        json={"task": task_name},
    )
    resp.raise_for_status()
    observation = resp.json()

    scores: list[float] = []
    success = True

    for step_idx in range(MAX_STEPS):
        error_msg: str | None = None

        try:
            # Get action — dry run or LLM
            if dry_run:
                action = dict(DRY_RUN_ACTION)
            else:
                assert client is not None
                action = call_llm(client, observation, task_name)

            # Submit to environment
            step_resp = await http_client.post(
                f"{ENV_BASE_URL}/step",
                json=action,
            )
            step_resp.raise_for_status()
            result = step_resp.json()

            reward = result["reward"]
            done = result["done"]
            info = result.get("info", {})
            next_obs = result["observation"]

            reward_value = float(reward["value"])
            reasoning_score_val = info.get("reasoning_score")
            scores.append(reward_value)

        except Exception as e:
            error_msg = str(e)
            reward_value = 0.0
            done = True
            action = DRY_RUN_ACTION
            reasoning_score_val = None
            scores.append(0.0)
            success = False

        log_step(
            step=step_idx + 1,
            action=action,
            reward_value=reward_value,
            done=done,
            error=error_msg,
            reasoning_score=reasoning_score_val,
        )

        if done:
            break

        observation = next_obs

    # Compute final score
    mean_score = sum(scores) / len(scores) if scores else 0.0
    clamped = min(max(mean_score, 0.0), 1.0)

    log_end(
        success=success,
        steps=len(scores),
        score=clamped,
        rewards=scores,
    )

    return clamped


async def main(dry_run: bool = False) -> None:
    """Entry-point: run all tasks sequentially."""
    if not dry_run and not API_KEY:
        print("ERROR: Set HF_TOKEN or API_KEY environment variable.")
        sys.exit(1)

    client: OpenAI | None = None
    if not dry_run:
        client = OpenAI(api_key=API_KEY, base_url=API_BASE_URL)

    all_scores: dict[str, float] = {}

    async with httpx.AsyncClient(timeout=60.0) as http_client:
        for task_name in TASKS:
            score = await run_task(client, http_client, task_name, dry_run)
            all_scores[task_name] = score

    # Final summary
    print()
    for task, score in all_scores.items():
        print(f"[SUMMARY] task={task} score={score:.2f}")
    overall = sum(all_scores.values()) / len(all_scores) if all_scores else 0.0
    print(f"[SUMMARY] overall={overall:.2f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clinical Triage inference")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Skip LLM calls, use hardcoded actions for testing",
    )
    args = parser.parse_args()
    asyncio.run(main(dry_run=args.dry_run))
