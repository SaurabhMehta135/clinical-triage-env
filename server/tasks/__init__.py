"""Task definitions for the Clinical Triage Environment."""

from __future__ import annotations

from typing import Any

from .task_easy import EASY_CONFIG
from .task_medium import MEDIUM_CONFIG
from .task_hard import HARD_CONFIG

_TASK_REGISTRY: dict[str, dict[str, Any]] = {
    "basic_triage": EASY_CONFIG,
    "critical_flags": MEDIUM_CONFIG,
    "complex_multisystem": HARD_CONFIG,
}


def load_task(task_name: str) -> dict[str, Any]:
    """Return the configuration dict for a registered task.

    Raises
    ------
    ValueError
        If *task_name* is not one of the registered tasks.
    """
    if task_name not in _TASK_REGISTRY:
        raise ValueError(
            f"Unknown task '{task_name}'. "
            f"Available: {list(_TASK_REGISTRY.keys())}"
        )
    return _TASK_REGISTRY[task_name]
