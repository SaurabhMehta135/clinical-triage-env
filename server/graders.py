"""Grading logic for clinical triage actions."""

from __future__ import annotations

from typing import Any

from .models import TriageAction, TriageReward


# Pairs of dispositions considered "adjacent" (partial credit)
_ADJACENT_DISPOSITIONS: set[tuple[str, str]] = {
    ("admit_icu", "admit_ward"),
    ("admit_ward", "observe"),
    ("discharge", "observe"),
}


def compute_reward(
    action: TriageAction,
    ground_truth: dict[str, Any],
) -> TriageReward:
    """Score a triage action against ground truth with partial credit.

    Parameters
    ----------
    action:
        The agent's submitted triage action.
    ground_truth:
        Dict with keys: esi_level, category, critical_flags, disposition,
        and optional weights dict.

    Returns
    -------
    TriageReward with value clamped to [0.0, 1.0].
    """

    # ── ESI scoring ──────────────────────────────────────────────
    esi_diff = abs(action.esi_level - ground_truth["esi_level"])
    if esi_diff == 0:
        esi_score = 1.0
    elif esi_diff == 1:
        esi_score = 0.5
    else:
        esi_score = 0.0

    # Safety penalty: dangerous under-triage of critical patients
    if ground_truth["esi_level"] <= 2 and action.esi_level >= 4:
        esi_score -= 0.5

    # ── Category scoring ─────────────────────────────────────────
    category_score = (
        1.0 if action.complaint_category == ground_truth["category"] else 0.0
    )

    # ── Flags F1 score ───────────────────────────────────────────
    predicted = set(action.critical_flags)
    expected = set(ground_truth["critical_flags"])

    if not expected and not predicted:
        flags_f1 = 1.0
    elif not expected or not predicted:
        flags_f1 = 0.0
    else:
        tp = len(predicted & expected)
        precision = tp / len(predicted)
        recall = tp / len(expected)
        flags_f1 = 2 * precision * recall / (precision + recall + 1e-9)

    # ── Disposition scoring ──────────────────────────────────────
    if action.disposition == ground_truth["disposition"]:
        disposition_score = 1.0
    else:
        pair = tuple(sorted([action.disposition, ground_truth["disposition"]]))
        disposition_score = 0.5 if pair in _ADJACENT_DISPOSITIONS else 0.0

    # ── Weighted total ───────────────────────────────────────────
    weights = ground_truth.get(
        "weights",
        {"esi": 0.35, "category": 0.2, "flags": 0.3, "disposition": 0.15},
    )

    total = (
        weights["esi"] * max(esi_score, 0.0)
        + weights["category"] * category_score
        + weights["flags"] * flags_f1
        + weights["disposition"] * disposition_score
    )

    clamped = round(min(max(total, 0.0), 1.0), 4)

    return TriageReward(
        value=clamped,
        esi_correct=(esi_diff == 0),
        category_correct=(category_score == 1.0),
        flags_f1=round(flags_f1, 4),
        disposition_correct=(disposition_score == 1.0),
        breakdown={
            "esi": esi_score,
            "category": category_score,
            "flags": flags_f1,
            "disposition": disposition_score,
        },
    )
