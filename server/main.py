"""FastAPI server exposing the Clinical Triage Environment.

Endpoints
---------
POST /reset     — Reset the environment (optionally switch tasks).
POST /step      — Submit a triage action and advance.
GET  /state     — Get the current environment state snapshot.
GET  /health    — Health-check endpoint.
GET  /metadata  — Environment metadata (name, description, version).
GET  /schema    — Action / observation / state JSON schemas.
POST /mcp       — Minimal JSON-RPC MCP shim for OpenEnv tooling.
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse

from .env import ClinicalTriageEnv
from .models import (
    ResetRequest,
    StepResponse,
    TriageAction,
    TriageObservation,
    TriageReward,
)

app = FastAPI(
    title="Clinical Triage Environment",
    description=(
        "OpenEnv-compatible environment for evaluating AI agents on "
        "emergency department triage decision-making."
    ),
    version="1.0.0",
)

# ── Global stateful environment instance ─────────────────────────
_env: ClinicalTriageEnv = ClinicalTriageEnv()


# ── Root redirect ────────────────────────────────────────────────

@app.get("/", include_in_schema=False)
async def root():
    """Redirect root to the interactive API docs."""
    return RedirectResponse(url="/docs")


# ── Core OpenEnv endpoints ───────────────────────────────────────

@app.post(
    "/reset",
    response_model=TriageObservation,
    summary="Reset the environment",
)
async def reset(request: ResetRequest | None = None) -> TriageObservation:
    """Reset the environment and return the first observation.

    Optionally pass ``{"task": "critical_flags"}`` to switch task.
    """
    global _env
    task = request.task if request else "basic_triage"
    valid_tasks = {"basic_triage", "critical_flags", "complex_multisystem"}
    if task not in valid_tasks:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid task '{task}'. Valid: {sorted(valid_tasks)}",
        )
    _env = ClinicalTriageEnv(task_name=task)
    return _env.reset()


@app.post(
    "/step",
    response_model=StepResponse,
    summary="Submit a triage action",
)
async def step(action: TriageAction) -> StepResponse:
    """Grade the submitted action and advance to the next patient case."""
    obs, reward, done, info = _env.step(action)
    return StepResponse(
        observation=obs,
        reward=reward,
        done=done,
        info=info,
    )


@app.get(
    "/state",
    response_model=dict[str, Any],
    summary="Get environment state",
)
async def state() -> dict[str, Any]:
    """Return the full current environment state snapshot."""
    return _env.state()


# ── OpenEnv standard endpoints ───────────────────────────────────

@app.get(
    "/health",
    summary="Health check",
)
async def health() -> dict[str, str]:
    """Health-check endpoint — returns ``{"status": "healthy"}``."""
    return {"status": "healthy"}


@app.get("/episode", response_model=dict)
async def get_episode_stats():
    """Get current episode statistics and trajectory information"""
    return {
        "task": _env.task_name,
        "cases_completed": len(_env.tracker.step_rewards),
        "total_cases": _env.tracker.total_cases,
        "running_average": _env.tracker.get_running_average(),
        "trend": _env.tracker.get_trend(),
        "consistency_score": _env.tracker.get_consistency_score(),
        "partial_progress": _env.tracker.get_partial_progress_signal(),
        "step_rewards": _env.tracker.step_rewards,
        "case_scores": _env.tracker.case_scores
    }


@app.get(
    "/metadata",
    summary="Environment metadata",
)
async def metadata() -> dict[str, Any]:
    """Return environment metadata: name, description, version, tasks."""
    return {
        "name": "clinical-triage-env",
        "description": (
            "Emergency department triage decision support environment. "
            "An AI agent reads patient intake notes and assigns urgency "
            "levels, identifies critical clinical flags, and recommends "
            "dispositions."
        ),
        "version": "1.0.0",
        "domain": "healthcare",
        "tasks": [
            {"name": "basic_triage", "difficulty": "easy"},
            {"name": "critical_flags", "difficulty": "medium"},
            {"name": "complex_multisystem", "difficulty": "hard"},
        ],
    }


@app.get(
    "/schema",
    summary="Environment schemas",
)
async def schema() -> dict[str, Any]:
    """Return JSON schemas for the action, observation, and state spaces."""
    return {
        "action": TriageAction.model_json_schema(),
        "observation": TriageObservation.model_json_schema(),
        "state": {
            "type": "object",
            "properties": {
                "task_name": {"type": "string"},
                "difficulty": {"type": "string"},
                "current_case_idx": {"type": "integer"},
                "current_step": {"type": "integer"},
                "max_steps": {"type": "integer"},
                "total_cases": {"type": "integer"},
                "done": {"type": "boolean"},
                "history": {"type": "array"},
                "episode_rewards": {"type": "array", "items": {"type": "number"}},
                "mean_reward": {"type": "number", "nullable": True},
            },
        },
    }


@app.post(
    "/mcp",
    summary="MCP JSON-RPC endpoint",
)
async def mcp(request: Request) -> JSONResponse:
    """Minimal Model Context Protocol JSON-RPC shim.

    Supports ``initialize`` and ``tools/list`` methods for OpenEnv tooling.
    """
    try:
        body = await request.json()
    except Exception:
        body = {}

    method = body.get("method", "")
    req_id = body.get("id", 1)

    if method == "initialize":
        return JSONResponse(
            {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2025-03-26",
                    "serverInfo": {
                        "name": "clinical-triage-env",
                        "version": "1.0.0",
                    },
                    "capabilities": {"tools": {}},
                },
            }
        )

    if method == "tools/list":
        return JSONResponse(
            {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "tools": [
                        {
                            "name": "reset",
                            "description": "Reset the triage environment",
                            "inputSchema": ResetRequest.model_json_schema(),
                        },
                        {
                            "name": "step",
                            "description": "Submit a triage action",
                            "inputSchema": TriageAction.model_json_schema(),
                        },
                        {
                            "name": "get_state",
                            "description": "Get environment state",
                            "inputSchema": {"type": "object", "properties": {}},
                        },
                    ]
                },
            }
        )

    # Fallback: method not found
    return JSONResponse(
        {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {
                "code": -32601,
                "message": f"Method not found: {method}",
            },
        }
    )
