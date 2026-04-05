"""Core environment logic for the Clinical Triage Environment."""

from __future__ import annotations

import json
import pathlib
from typing import Any

from .graders import compute_reward
from .models import TriageAction, TriageObservation, TriageReward
from .tasks import load_task


class EpisodeTracker:
    """
    Tracks full episode statistics and computes trajectory-aware
    reward signals across all cases in a task.
    """
    
    def __init__(self, task_name: str, total_cases: int):
        self.task_name = task_name
        self.total_cases = total_cases
        self.step_rewards: list[float] = []
        self.case_scores: list[dict] = []
        self.start_time = None
        self.end_time = None
    
    def start(self):
        import time
        self.start_time = time.time()
    
    def record_step(self, step: int, case_id: str, reward: float, 
                    breakdown: dict):
        self.step_rewards.append(reward)
        self.case_scores.append({
            "step": step,
            "case_id": case_id,
            "reward": reward,
            "breakdown": breakdown
        })
    
    def get_running_average(self) -> float:
        if not self.step_rewards:
            return 0.0
        return sum(self.step_rewards) / len(self.step_rewards)
    
    def get_trend(self) -> str:
        """Returns 'improving', 'declining', or 'stable'"""
        if len(self.step_rewards) < 2:
            return "stable"
        recent = self.step_rewards[-2:]
        if recent[-1] > recent[-2] + 0.05:
            return "improving"
        elif recent[-1] < recent[-2] - 0.05:
            return "declining"
        return "stable"
    
    def get_consistency_score(self) -> float:
        """
        Rewards agents that perform consistently well.
        Low variance = high consistency score.
        Formula: 1.0 - (std_dev / max_possible_std)
        max_possible_std = 0.5 (for rewards in [0,1])
        Returns 0.0 - 1.0
        """
        if len(self.step_rewards) < 2:
            return 1.0
        import statistics
        std = statistics.stdev(self.step_rewards)
        consistency = 1.0 - (std / 0.5)
        return round(max(0.0, min(1.0, consistency)), 4)
    
    def get_partial_progress_signal(self) -> float:
        """
        Provides a reward signal based on partial episode completion.
        Even if agent doesn't finish, partial progress is rewarded.
        Formula: (cases_completed / total_cases) * avg_reward_so_far
        Returns 0.0 - 1.0
        """
        if not self.step_rewards:
            return 0.0
        cases_done = len(self.step_rewards)
        avg = self.get_running_average()
        return round((cases_done / self.total_cases) * avg, 4)
    
    def get_final_episode_score(self) -> dict:
        """
        Computes comprehensive final episode statistics.
        Called when episode is done.
        """
        import time
        self.end_time = time.time()
        duration = round(self.end_time - self.start_time, 2) \
                   if self.start_time else 0.0
        
        avg = self.get_running_average()
        consistency = self.get_consistency_score()
        partial = self.get_partial_progress_signal()
        
        # Composite episode score:
        # 70% raw average + 20% consistency + 10% completion bonus
        completion_bonus = 0.1 if len(self.step_rewards) == self.total_cases \
                           else 0.0
        composite = (0.7 * avg) + (0.2 * consistency) + completion_bonus
        composite = round(max(0.0, min(1.0, composite)), 4)
        
        return {
            "episode_score": composite,
            "avg_reward": round(avg, 4),
            "consistency_score": consistency,
            "partial_progress": partial,
            "completion_bonus": completion_bonus,
            "best_case": round(max(self.step_rewards), 4) \
                         if self.step_rewards else 0.0,
            "worst_case": round(min(self.step_rewards), 4) \
                          if self.step_rewards else 0.0,
            "trend": self.get_trend(),
            "cases_completed": len(self.step_rewards),
            "total_cases": self.total_cases,
            "duration_seconds": duration,
            "case_scores": self.case_scores
        }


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
        self.tracker = EpisodeTracker(task_name, len(self.cases))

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
        
        self.tracker = EpisodeTracker(self.task_name, len(self.cases))
        self.tracker.start()
        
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

        self.tracker.record_step(
            step=self.current_step,
            case_id=case["id"],
            reward=reward.value,
            breakdown=reward.breakdown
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
            "running_average": self.tracker.get_running_average(),
            "trend": self.tracker.get_trend(),
            "partial_progress": self.tracker.get_partial_progress_signal(),
            "consistency_score": self.tracker.get_consistency_score(),
            "cumulative_reward": round(
                sum(self.episode_rewards) / len(self.episode_rewards), 4
            ),
            "reward_breakdown": reward.breakdown,
            "reasoning_score": reward.breakdown.get("reasoning", None),
            "cases_remaining": len(self.cases) - self.current_case_idx if not done else 0
        }
        
        if done:
            info["episode_summary"] = self.tracker.get_final_episode_score()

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
            "running_average": self.tracker.get_running_average(),
            "trend": self.tracker.get_trend(),
            "partial_progress": self.tracker.get_partial_progress_signal(),
            "consistency_score": self.tracker.get_consistency_score(),
            "cases_completed": len(self.tracker.step_rewards)
        }
