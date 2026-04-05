"""Core environment logic for the Clinical Triage Environment."""

from __future__ import annotations

import json
import pathlib
from typing import Any

from .graders import compute_reward
from .models import TriageAction, TriageObservation, TriageReward
from .tasks import load_task

# ── Data loading ─────────────────────────────────────────────────
_DATA_DIR = pathlib.Path(__file__).resolve().parent / "data"
_CASES: list[dict[str, Any]] | None = None


def _load_cases() -> list[dict[str, Any]]:
    """Load triage cases from JSON (cached after first call)."""
    global _CASES
    if _CASES is None:
        with open(_DATA_DIR / "triage_cases.json", encoding="utf-8") as f:
            _CASES = json.load(f)
    return _CASES


# ── Environment class ────────────────────────────────────────────


class ClinicalTriageEnv:
    """Stateful clinical triage environment."""

    def __init__(self, task_name: str = "basic_triage") -> None:
        self.task_name = task_name
        self.task_config = load_task(task_name)
        self.cases = self._filter_cases()
        self.max_steps = self.task_config.get("max_steps", 5)
        self.current_case_idx: int = 0
        self.current_step: int = 0
        self.history: list[dict[str, Any]] = []
        self.episode_rewards: list[float] = []
        self._done: bool = False

    # ── helpers ───────────────────────────────────────────────────

    def _filter_cases(self) -> list[dict[str, Any]]:
        """Return only the cases that belong to the current task."""
        task_filter = self.task_config["task_filter"]
        return [c for c in _load_cases() if c["task"] == task_filter]

    def _build_observation(self) -> TriageObservation:
        """Build an observation from the current case."""
        case = self.cases[self.current_case_idx]
        return TriageObservation(
            patient_id=case["id"],
            note=case["note"],
            vitals=case["vitals"],
            arrival_mode=case["arrival_mode"],
            chief_complaint=case["chief_complaint"],
            step_number=self.current_step,
            previous_actions=[
                h.get("action_summary", "") for h in self.history
            ],
            time_elapsed_minutes=self.current_step * 3,  # ~3 min per case
        )

    def _check_trajectory_improvement(self) -> bool:
        if len(self.episode_rewards) < 2:
            return False
        mid = len(self.episode_rewards) // 2
        first_half = sum(self.episode_rewards[:mid]) / mid
        second_half = sum(self.episode_rewards[mid:]) / (len(self.episode_rewards) - mid)
        return second_half > first_half

    # ── public API ────────────────────────────────────────────────

    def reset(self, task_name: str | None = None) -> TriageObservation:
        """Reset the environment, optionally switching tasks."""
        if task_name is not None and task_name != self.task_name:
            self.task_name = task_name
            self.task_config = load_task(task_name)
            self.cases = self._filter_cases()
            self.max_steps = self.task_config.get("max_steps", 5)

        self.current_case_idx = 0
        self.current_step = 0
        self.history = []
        self.episode_rewards = []
        self._done = False
        return self._build_observation()

    def step(
        self, action: TriageAction
    ) -> tuple[TriageObservation, TriageReward, bool, dict[str, Any]]:
        """Process an agent action and advance the environment."""
        if self._done:
            obs = self._build_observation()
            reward = TriageReward(
                value=0.0,
                esi_correct=False,
                category_correct=False,
                flags_f1=0.0,
                disposition_correct=False,
                breakdown={"esi": 0.0, "category": 0.0, "flags": 0.0, "disposition": 0.0},
            )
            return obs, reward, True, {"message": "Episode already done. Call /reset."}

        # Grade the action
        case = self.cases[self.current_case_idx]
        
        # Inject case_id into ground_truth for compute_reward reasoning match
        ground_truth = case["ground_truth"].copy()
        ground_truth["case_id"] = case["id"]
        
        task_diff = self.task_config.get("difficulty", "easy")
        
        reward = compute_reward(
            action=action, 
            ground_truth=ground_truth,
            task_difficulty=task_diff,
            episode_rewards=self.episode_rewards
        )

        # Record history
        self.history.append(
            {
                "step": self.current_step,
                "case_id": case["id"],
                "action": action.model_dump(),
                "reward": reward.model_dump(),
                "action_summary": (
                    f"ESI={action.esi_level} "
                    f"cat={action.complaint_category} "
                    f"disp={action.disposition}"
                ),
            }
        )
        self.episode_rewards.append(reward.value)

        # Advance
        self.current_step += 1
        self.current_case_idx += 1

        done = (
            self.current_step >= self.max_steps
            or self.current_case_idx >= len(self.cases)
        )
        self._done = done

        # Build next observation (stay on last case if done)
        if not done:
            obs = self._build_observation()
        else:
            # Return the last observation as terminal
            self.current_case_idx = min(
                self.current_case_idx, len(self.cases) - 1
            )
            obs = self._build_observation()

        # Build info dict with tracking elements requested
        info: dict[str, Any] = {
            "case_id": case["id"],
            "task": self.task_name,
            "step": self.current_step,
            "cumulative_reward": round(
                sum(self.episode_rewards) / len(self.episode_rewards), 4
            ),
            "reward_breakdown": reward.breakdown,
            "reasoning_score": reward.breakdown.get("reasoning", None),
            "trajectory_bonus": reward.breakdown.get("trajectory_bonus", 0.0),
            "cases_remaining": len(self.cases) - self.current_case_idx if not done else 0
        }
        
        if done:
            info["episode_summary"] = {
                "total_cases": len(self.cases),
                "avg_reward": sum(self.episode_rewards) / len(self.episode_rewards) if self.episode_rewards else 0.0,
                "best_case": max(self.episode_rewards) if self.episode_rewards else 0.0,
                "worst_case": min(self.episode_rewards) if self.episode_rewards else 0.0,
                "trajectory_improved": self._check_trajectory_improvement()
            }

        return obs, reward, done, info

    def state(self) -> dict[str, Any]:
        """Return the full current state snapshot."""
        return {
            "task_name": self.task_name,
            "difficulty": self.task_config.get("difficulty", "unknown"),
            "current_case_idx": self.current_case_idx,
            "current_step": self.current_step,
            "max_steps": self.max_steps,
            "total_cases": len(self.cases),
            "done": self._done,
            "history": self.history,
            "episode_rewards": self.episode_rewards,
            "mean_reward": (
                round(
                    sum(self.episode_rewards) / len(self.episode_rewards), 4
                )
                if self.episode_rewards
                else None
            ),
        }
