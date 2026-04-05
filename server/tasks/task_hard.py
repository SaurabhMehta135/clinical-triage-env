"""Task 3 — complex_multisystem (HARD)

Five complex patients with comorbidities, conflicting vitals, and
ambiguous notes.  Grader checks ESI exact (0.2) with safety penalty if
ESI off by >1 on ESI 1/2 cases (-0.3), complaint category (0.15),
critical flags F1 (0.3), disposition (0.2), and reasoning quality (0.15).

Expected score for GPT-4 class model: ~0.30–0.50
"""

from __future__ import annotations

HARD_CONFIG: dict = {
    "name": "complex_multisystem",
    "difficulty": "hard",
    "max_steps": 5,
    "description": (
        "Five complex patients with comorbidities, conflicting vitals, "
        "and intentionally ambiguous notes. Includes sepsis mimicking "
        "psychiatric presentation, atypical paediatric appendicitis, and "
        "occult PE masquerading as anxiety. Reasoning quality is scored."
    ),
    "default_weights": {
        "esi": 0.2,
        "category": 0.15,
        "flags": 0.3,
        "disposition": 0.2,
        "reasoning": 0.15,
    },
    "task_filter": "complex_multisystem",
}
