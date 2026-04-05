"""Tests for the Clinical Triage Environment."""

from __future__ import annotations

import pytest

import sys
import pathlib

# Ensure the project root is on sys.path so we can import server.*
_PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from server.env import ClinicalTriageEnv
from server.models import TriageAction, TriageObservation, TriageReward
from server.graders import compute_reward


# ── Fixtures ─────────────────────────────────────────────────────

@pytest.fixture
def env_easy() -> ClinicalTriageEnv:
    return ClinicalTriageEnv(task_name="basic_triage")


@pytest.fixture
def env_medium() -> ClinicalTriageEnv:
    return ClinicalTriageEnv(task_name="critical_flags")


@pytest.fixture
def env_hard() -> ClinicalTriageEnv:
    return ClinicalTriageEnv(task_name="complex_multisystem")


# ── Test: reset returns valid TriageObservation ──────────────────

def test_reset_returns_valid_observation(env_easy: ClinicalTriageEnv) -> None:
    obs = env_easy.reset()
    assert isinstance(obs, TriageObservation)
    assert obs.patient_id
    assert obs.note
    assert obs.vitals
    assert obs.step_number == 0
    assert obs.previous_actions == []
    assert obs.time_elapsed_minutes == 0


# ── Test: step with perfect action returns high reward ───────────

def test_step_perfect_action_high_reward(env_easy: ClinicalTriageEnv) -> None:
    env_easy.reset()
    # Case 001 ground truth: ESI 1, cardiac, cardiac_arrest, admit_icu
    perfect_action = TriageAction(
        esi_level=1,
        complaint_category="cardiac",
        critical_flags=["cardiac_arrest"],
        disposition="admit_icu",
        reasoning="Post-ROSC cardiac arrest — immediate ICU admission.",
    )
    obs, reward, done, info = env_easy.step(perfect_action)
    assert isinstance(reward, TriageReward)
    assert reward.value >= 0.9, f"Expected ~1.0 for perfect action, got {reward.value}"
    assert reward.esi_correct is True
    assert reward.category_correct is True
    assert reward.disposition_correct is True


# ── Test: dangerous under-triage returns low reward ──────────────

def test_undertriage_safety_penalty(env_easy: ClinicalTriageEnv) -> None:
    env_easy.reset()
    # Case 001 is ESI 1 (cardiac arrest). Assigning ESI 5 should be penalised.
    bad_action = TriageAction(
        esi_level=5,
        complaint_category="general",
        critical_flags=[],
        disposition="discharge",
        reasoning="Looks fine.",
    )
    _, reward, _, _ = env_easy.step(bad_action)
    assert reward.value < 0.3, (
        f"Expected <0.3 for dangerous under-triage, got {reward.value}"
    )


# ── Test: done after MAX_STEPS ───────────────────────────────────

def test_done_after_max_steps(env_easy: ClinicalTriageEnv) -> None:
    env_easy.reset()
    generic = TriageAction(
        esi_level=3,
        complaint_category="general",
        critical_flags=[],
        disposition="observe",
        reasoning="test",
    )
    done = False
    steps = 0
    for _ in range(10):  # more than max_steps
        _, _, done, _ = env_easy.step(generic)
        steps += 1
        if done:
            break
    assert done is True, "Episode should end after max_steps or all cases."
    assert steps <= env_easy.max_steps


# ── Test: state returns correct step count ───────────────────────

def test_state_step_count(env_easy: ClinicalTriageEnv) -> None:
    env_easy.reset()
    state = env_easy.state()
    assert state["current_step"] == 0
    assert state["task_name"] == "basic_triage"

    generic = TriageAction(
        esi_level=3,
        complaint_category="general",
        critical_flags=[],
        disposition="observe",
        reasoning="test",
    )
    env_easy.step(generic)
    state = env_easy.state()
    assert state["current_step"] == 1


# ── Test: all tasks instantiate without error ────────────────────

@pytest.mark.parametrize(
    "task_name",
    ["basic_triage", "critical_flags", "complex_multisystem"],
)
def test_all_tasks_instantiate(task_name: str) -> None:
    env = ClinicalTriageEnv(task_name=task_name)
    obs = env.reset()
    assert isinstance(obs, TriageObservation)
    assert len(env.cases) > 0, f"Task '{task_name}' should have at least 1 case."


# ── Test: reward always clamped to [0.0, 1.0] ───────────────────

def test_reward_clamped() -> None:
    # Create an extreme case with severe under-triage
    gt = {
        "esi_level": 1,
        "category": "cardiac",
        "critical_flags": ["cardiac_arrest", "chest_pain"],
        "disposition": "admit_icu",
        "weights": {"esi": 0.35, "category": 0.2, "flags": 0.3, "disposition": 0.15},
    }
    bad = TriageAction(
        esi_level=5,
        complaint_category="general",
        critical_flags=["overdose"],
        disposition="discharge",
        reasoning="No idea",
    )
    reward = compute_reward(bad, gt)
    assert 0.0 <= reward.value <= 1.0, (
        f"Reward must be in [0, 1], got {reward.value}"
    )


# ── Test: reward for partial credit on adjacent disposition ──────

def test_adjacent_disposition_partial_credit() -> None:
    gt = {
        "esi_level": 3,
        "category": "general",
        "critical_flags": [],
        "disposition": "admit_ward",
        "weights": {"esi": 0.35, "category": 0.2, "flags": 0.3, "disposition": 0.15},
    }
    action = TriageAction(
        esi_level=3,
        complaint_category="general",
        critical_flags=[],
        disposition="observe",  # adjacent to admit_ward
        reasoning="obs",
    )
    reward = compute_reward(action, gt)
    # Should get partial credit for disposition but full credit elsewhere
    assert reward.value > 0.8, f"Expected high score with adjacent disp, got {reward.value}"
    assert reward.disposition_correct is False
    assert reward.breakdown["disposition"] == 0.5


# ── Test: flags F1 computation ───────────────────────────────────

def test_flags_f1_partial_match() -> None:
    gt = {
        "esi_level": 2,
        "category": "cardiac",
        "critical_flags": ["chest_pain", "altered_mental_status"],
        "disposition": "admit_icu",
        "weights": {"esi": 0.25, "category": 0.2, "flags": 0.35, "disposition": 0.2},
    }
    action = TriageAction(
        esi_level=2,
        complaint_category="cardiac",
        critical_flags=["chest_pain"],  # got one of two
        disposition="admit_icu",
        reasoning="Partial",
    )
    reward = compute_reward(action, gt)
    # precision = 1/1 = 1.0, recall = 1/2 = 0.5, F1 ≈ 0.6667
    assert 0.6 < reward.flags_f1 < 0.7
    assert reward.esi_correct is True
    assert reward.category_correct is True


# ── Test: invalid task raises ValueError ─────────────────────────

def test_invalid_task_raises() -> None:
    with pytest.raises(ValueError, match="Unknown task"):
        ClinicalTriageEnv(task_name="nonexistent_task")


# ── Test: reset after done allows new episode ────────────────────

def test_reset_after_done(env_easy: ClinicalTriageEnv) -> None:
    env_easy.reset()
    action = TriageAction(
        esi_level=3,
        complaint_category="general",
        critical_flags=[],
        disposition="observe",
        reasoning="test",
    )
    # Exhaust episode
    for _ in range(10):
        _, _, done, _ = env_easy.step(action)
        if done:
            break

    # Reset
    obs = env_easy.reset()
    assert obs.step_number == 0
    assert env_easy.state()["current_step"] == 0
    assert env_easy.state()["done"] is False

def test_episode_tracker_basic():
    """Test EpisodeTracker records steps correctly"""
    from server.env import EpisodeTracker
    tracker = EpisodeTracker("basic_triage", 5)
    tracker.start()
    tracker.record_step(1, "case_001", 0.85, {})
    tracker.record_step(2, "case_002", 0.90, {})
    assert len(tracker.step_rewards) == 2
    assert abs(tracker.get_running_average() - 0.875) < 0.01
    assert tracker.get_consistency_score() >= 0.0
    assert tracker.get_trend() in ["improving", "declining", "stable"]

def test_episode_tracker_consistency():
    """High consistency for similar rewards"""
    from server.env import EpisodeTracker
    tracker = EpisodeTracker("basic_triage", 5)
    tracker.start()
    # All same rewards = perfect consistency
    for i in range(5):
        tracker.record_step(i+1, f"case_00{i+1}", 0.80, {})
    consistency = tracker.get_consistency_score()
    assert consistency >= 0.9, f"Expected high consistency, got {consistency}"

def test_episode_tracker_completion_bonus():
    """Completion bonus awarded when all cases done"""
    from server.env import EpisodeTracker
    tracker = EpisodeTracker("basic_triage", 5)
    tracker.start()
    for i in range(5):
        tracker.record_step(i+1, f"case_00{i+1}", 0.80, {})
    final = tracker.get_final_episode_score()
    assert final["completion_bonus"] == 0.1
    assert final["cases_completed"] == 5

def test_episode_tracker_partial_completion():
    """No completion bonus for partial episodes"""
    from server.env import EpisodeTracker
    tracker = EpisodeTracker("basic_triage", 5)
    tracker.start()
    # Only 3 out of 5 cases done
    for i in range(3):
        tracker.record_step(i+1, f"case_00{i+1}", 0.80, {})
    final = tracker.get_final_episode_score()
    assert final["completion_bonus"] == 0.0
    assert final["cases_completed"] == 3

def test_episode_tracker_score_range():
    """Episode score always in [0.0, 1.0]"""
    from server.env import EpisodeTracker
    tracker = EpisodeTracker("basic_triage", 5)
    tracker.start()
    for i in range(5):
        tracker.record_step(i+1, f"case_00{i+1}", 1.0, {})
    final = tracker.get_final_episode_score()
    assert 0.0 <= final["episode_score"] <= 1.0

def test_state_includes_tracker_fields():
    """State should include episode tracking fields"""
    from server.env import ClinicalTriageEnv
    env = ClinicalTriageEnv("basic_triage")
    env.reset()
    state = env.state()
    assert "running_average" in state
    assert "trend" in state
    assert "consistency_score" in state
    assert "cases_completed" in state

def test_step_info_includes_tracking():
    """Step info dict should include tracking fields"""
    from server.env import ClinicalTriageEnv
    from server.models import TriageAction
    env = ClinicalTriageEnv("basic_triage")
    env.reset()
    action = TriageAction(
        esi_level=2,
        complaint_category="cardiac",
        critical_flags=["chest_pain"],
        disposition="admit_icu",
        reasoning="High acuity cardiac presentation requiring immediate care"
    )
    obs, reward, done, info = env.step(action)
    assert "running_average" in info
    assert "trend" in info
    assert "partial_progress" in info
    assert "consistency_score" in info

def test_episode_summary_on_final_step():
    """Episode summary present in info on final step"""
    from server.env import ClinicalTriageEnv
    from server.models import TriageAction
    env = ClinicalTriageEnv("basic_triage")
    env.reset()
    action = TriageAction(
        esi_level=2,
        complaint_category="cardiac",
        critical_flags=["chest_pain"],
        disposition="admit_icu",
        reasoning="High acuity cardiac presentation requiring immediate care"
    )
    obs, reward, done, info = env.step(action)
    # Run through all steps
    while not done:
        obs, reward, done, info = env.step(action)
    assert "episode_summary" in info
    assert "episode_score" in info["episode_summary"]
    assert "consistency_score" in info["episode_summary"]
    assert "completion_bonus" in info["episode_summary"]

