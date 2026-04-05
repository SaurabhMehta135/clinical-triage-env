"""Task 2 — critical_flags (MEDIUM)

Five patients with subtle but serious symptoms hidden in verbose notes.
Grader checks ESI ±1 accepted (0.25), complaint category (0.2),
critical flags F1 (0.35 — KEY difficulty), and disposition (0.2).

Expected score for GPT-4 class model: ~0.55–0.70
"""

from __future__ import annotations

MEDIUM_CONFIG: dict = {
    "name": "critical_flags",
    "difficulty": "medium",
    "max_steps": 5,
    "description": (
        "Five patients with subtle but serious symptoms hidden in verbose "
        "triage notes. The key challenge is identifying critical clinical "
        "flags (chest pain, stroke symptoms, sepsis, etc.) from indirect "
        "or atypical presentations."
    ),
    "default_weights": {
        "esi": 0.25,
        "category": 0.2,
        "flags": 0.35,
        "disposition": 0.2,
    },
    "task_filter": "critical_flags",
}
