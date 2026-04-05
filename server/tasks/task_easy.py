"""Task 1 — basic_triage (EASY)

Five clear-cut patients with obvious ESI assignments.
Grader checks ESI exact match (0.4), complaint category (0.3),
and disposition (0.3).  No critical flags required.

Expected score for GPT-4 class model: ~0.80–0.90
"""

from __future__ import annotations

EASY_CONFIG: dict = {
    "name": "basic_triage",
    "difficulty": "easy",
    "max_steps": 5,
    "description": (
        "Five clear-cut triage cases with obvious acuity levels. "
        "Tests basic ESI assignment, complaint categorisation, and "
        "disposition recommendation."
    ),
    "default_weights": {
        "esi": 0.4,
        "category": 0.3,
        "flags": 0.0,
        "disposition": 0.3,
    },
    "task_filter": "basic_triage",
}
