"""Task 3 — complex_multisystem (HARD)"""

from __future__ import annotations
import json
import pathlib

_DATA_DIR = pathlib.Path(__file__).resolve().parent.parent / "data"

class ComplexMultisystemTask:
    name = "complex_multisystem"
    difficulty = "hard"
    max_steps = 5
    description = """
    Advanced triage cases with multiple comorbidities, conflicting 
    clinical data, and atypical presentations. Each case requires 
    synthesizing multiple data points and resisting anchoring bias.
    Frontier models score approximately 0.30-0.50 on this task.
    """
    
    PASSING_SCORE = 0.45  # higher bar than easy/medium
    
    def get_cases(self) -> list[dict]:
        # Load only cases with task="complex_multisystem" from JSON
        with open(_DATA_DIR / "triage_cases.json", encoding="utf-8") as f:
            cases = json.load(f)
        return [c for c in cases if c["task"] == self.name]
    
    def get_grader_config(self) -> dict:
        return {
            "task_difficulty": "hard",
            "weights": {
                "esi": 0.30,
                "category": 0.15, 
                "flags": 0.30,
                "disposition": 0.10,
                "reasoning": 0.15
            },
            "safety_penalty": 0.4,
            "trajectory_bonus": True,
            "reasoning_scoring": True
        }
    
    def get_system_prompt_hint(self) -> str:
        """
        Returns a hint for the inference script system prompt
        specific to hard cases.
        """
        return """
        These are complex cases. Think carefully about:
        1. What is NOT being said — missing information matters
        2. Anchoring bias — first impression may be wrong  
        3. Vital signs in context — normal vitals can be abnormal for the patient
        4. Medications tell a story — what conditions do they imply?
        5. Timing matters — when did symptoms start relative to other events?
        Always provide detailed reasoning explaining your clinical thinking.
        """

# Maintain backward compatibility for __init__.py loading
_task_instance = ComplexMultisystemTask()
HARD_CONFIG = _task_instance.get_grader_config()
HARD_CONFIG.update({
    "name": _task_instance.name,
    "difficulty": _task_instance.difficulty,
    "max_steps": _task_instance.max_steps,
    "description": _task_instance.description,
    "task_filter": _task_instance.name,
})
