"""Grading logic for clinical triage actions."""

from __future__ import annotations

import re
from typing import Any

from .models import TriageAction, TriageReward


_ADJACENT_DISPOSITIONS: set[tuple[str, str]] = {
    ("admit_icu", "admit_ward"),
    ("admit_ward", "observe"),
    ("discharge", "observe"),
}


REASONING_KEYWORDS = {
    "case_011": {
        "keywords": ["diabetic", "silent", "troponin", "LBBB", "pneumonia", 
                     "sepsis", "bilateral", "insulin"],
        "contradictions": ["indigestion", "anxiety", "benign", "discharge"]
    },
    "case_012": {
        "keywords": ["stroke", "tPA", "NIHSS", "OCP", "thrombolysis", 
                     "last known well", "ischemic", "neurological"],
        "contradictions": ["migraine", "discharge", "observation only", "benign"]
    },
    "case_013": {
        "keywords": ["neutropenic", "ANC", "chemotherapy", "fever protocol",
                     "sepsis", "immunocompromised", "oncology"],
        "contradictions": ["mild", "discharge", "outpatient", "low risk"]
    },
    "case_014": {
        "keywords": ["warfarin", "INR", "intracranial", "anticoagulated",
                     "hemorrhage", "reversal", "neurosurgery"],
        "contradictions": ["low risk", "discharge", "observation", "minor"]
    },
    "case_015": {
        "keywords": ["meningitis", "kernig", "photophobia", "petechiae",
                     "lumbar puncture", "antibiotics", "sepsis"],
        "contradictions": ["intoxication", "alcohol", "psychiatric", "discharge"]
    }
}


def score_reasoning(reasoning: str, ground_truth: dict[str, Any]) -> float:
    """
    Score the quality of clinical reasoning provided by the agent.
    Returns 0.0 - 1.0
    
    Scoring criteria:
    1. Length check: reasoning must be at least 20 words (0.0 if too short)
    2. Keyword presence: check if reasoning mentions expected clinical keywords
       - Each keyword match adds points
       - keywords come from ground_truth["reasoning_keywords"] list or lookup
       - score = matches / total_keywords (capped at 1.0)
    3. Contradiction check: if reasoning contains contradiction_words
       penalize -0.2 per word found
    4. Final score clamped to [0.0, 1.0]
    """
    words = [w for w in re.split(r'\s+', reasoning.strip()) if w]
    if len(words) < 20:
        return 0.0

    reasoning_lower = reasoning.lower()
    
    keywords = ground_truth.get("reasoning_keywords", [])
    contradictions = ground_truth.get("contradiction_words", [])

    if not keywords and ground_truth.get("case_id") in REASONING_KEYWORDS:
        case_id = ground_truth["case_id"]
        keywords = REASONING_KEYWORDS[case_id]["keywords"]
        contradictions = REASONING_KEYWORDS[case_id]["contradictions"]
        
    keywords_lower = [k.lower() for k in keywords]
    contradictions_lower = [c.lower() for c in contradictions]
    
    score = 1.0
    if keywords_lower:
        matches = sum(1 for kw in keywords_lower if kw in reasoning_lower)
        score = matches / len(keywords_lower)
        score = min(score, 1.0)
    
    for cw in contradictions_lower:
        if cw in reasoning_lower:
            score -= 0.2
            
    return max(0.0, min(1.0, score))


def compute_trajectory_bonus(episode_rewards: list[float]) -> float:
    """
    Rewards agents that improve over the course of an episode.
    """
    if len(episode_rewards) < 2:
        return 0.0
        
    mid = len(episode_rewards) // 2
    first_half_avg = sum(episode_rewards[:mid]) / mid
    second_half_avg = sum(episode_rewards[mid:]) / (len(episode_rewards) - mid)
    
    if first_half_avg <= 0:
        improvement_ratio = 1.0 if second_half_avg > 0 else 0.0
    else:
        improvement_ratio = (second_half_avg - first_half_avg) / first_half_avg
        
    if second_half_avg > first_half_avg:
        bonus = 0.1 * improvement_ratio
        return max(0.0, min(0.1, bonus))
        
    return 0.0


def compute_reward(
    action: TriageAction,
    ground_truth: dict[str, Any],
    task_difficulty: str = "easy",
    episode_rewards: list[float] | None = None,
) -> TriageReward:
    """Score a triage action against ground truth with partial credit."""
    if episode_rewards is None:
        episode_rewards = []
        
    esi_diff = abs(action.esi_level - ground_truth["esi_level"])
    if esi_diff == 0:
        esi_score = 1.0
    elif esi_diff == 1:
        esi_score = 0.5
    else:
        esi_score = 0.0

    category_score = 1.0 if action.complaint_category == ground_truth["category"] else 0.0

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

    if action.disposition == ground_truth["disposition"]:
        disposition_score = 1.0
    else:
        pair = tuple(sorted([action.disposition, ground_truth["disposition"]]))
        disposition_score = 0.5 if pair in _ADJACENT_DISPOSITIONS else 0.0

    breakdown: dict[str, float] = {
        "esi": esi_score,
        "category": category_score,
        "flags": flags_f1,
        "disposition": disposition_score,
    }

    if task_difficulty == "hard":
        rs = score_reasoning(action.reasoning, ground_truth)
        breakdown["reasoning"] = rs
        
        weights = {
            "esi": 0.30, 
            "category": 0.15, 
            "flags": 0.30, 
            "disposition": 0.10, 
            "reasoning": 0.15
        }
        
        total = (
            weights["esi"] * max(esi_score, 0.0)
            + weights["category"] * category_score
            + weights["flags"] * flags_f1
            + weights["disposition"] * disposition_score
            + weights["reasoning"] * rs
        )
        
        if ground_truth["esi_level"] <= 2 and action.esi_level >= 4:
            total -= 0.4
    else:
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
        
        if ground_truth["esi_level"] <= 2 and action.esi_level >= 4:
            total -= 0.3

    if episode_rewards:
        traj_bonus = compute_trajectory_bonus(episode_rewards)
        if traj_bonus > 0.0:
            total += traj_bonus
            breakdown["trajectory_bonus"] = traj_bonus
            
    clamped = round(min(max(total, 0.0), 1.0), 4)

    return TriageReward(
        value=clamped,
        esi_correct=(esi_diff == 0),
        category_correct=(category_score == 1.0),
        flags_f1=round(flags_f1, 4),
        disposition_correct=(disposition_score == 1.0),
        breakdown=breakdown,
    )
