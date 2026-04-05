"""Pydantic models for the Clinical Triage Environment."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class TriageObservation(BaseModel):
    """Observation returned to the agent at each step."""

    patient_id: str = Field(
        ..., description="Unique identifier for the patient case."
    )
    note: str = Field(
        ..., description="Raw triage note text describing the patient presentation."
    )
    vitals: dict[str, Any] = Field(
        ...,
        description=(
            "Patient vital signs: hr (int), bp (str), spo2 (int), "
            "temp (float), rr (int)."
        ),
    )
    arrival_mode: str = Field(
        ...,
        description="Mode of arrival: 'ambulance', 'walk-in', or 'transfer'.",
    )
    chief_complaint: str = Field(
        ..., description="Raw text of the patient's chief complaint."
    )
    step_number: int = Field(
        ..., description="Current step number in the episode (0-indexed)."
    )
    previous_actions: list[str] = Field(
        default_factory=list,
        description="Summary strings of actions taken in previous steps.",
    )
    time_elapsed_minutes: int = Field(
        ...,
        description="Simulated minutes elapsed since episode start.",
    )


class TriageAction(BaseModel):
    """Action submitted by the agent."""

    esi_level: int = Field(
        ...,
        ge=1,
        le=5,
        description="Emergency Severity Index level (1=immediate life threat, 5=non-urgent).",
    )
    complaint_category: str = Field(
        ...,
        description=(
            "Complaint category: 'cardiac', 'respiratory', 'neurological', "
            "'trauma', 'psychiatric', or 'general'."
        ),
    )
    critical_flags: list[str] = Field(
        default_factory=list,
        description=(
            "List of critical clinical flags identified, e.g. "
            "'chest_pain', 'stroke_symptoms', 'sepsis', 'altered_mental_status', "
            "'respiratory_failure', 'hemorrhage', 'anaphylaxis', 'overdose', "
            "'cardiac_arrest', 'thunderclap_headache'."
        ),
    )
    disposition: str = Field(
        ...,
        description=(
            "Recommended disposition: 'admit_icu', 'admit_ward', "
            "'observe', 'discharge', or 'refer_specialist'."
        ),
    )
    reasoning: str = Field(
        default="",
        description="Agent's clinical reasoning for the triage decision.",
    )


class TriageReward(BaseModel):
    """Reward signal returned after grading an action."""

    value: float = Field(
        ..., ge=0.0, le=1.0, description="Overall reward score (0.0–1.0)."
    )
    esi_correct: bool = Field(
        ..., description="Whether the ESI level exactly matched ground truth."
    )
    category_correct: bool = Field(
        ..., description="Whether the complaint category matched ground truth."
    )
    flags_f1: float = Field(
        ..., ge=0.0, le=1.0, description="F1 score for critical flags."
    )
    disposition_correct: bool = Field(
        ..., description="Whether the disposition exactly matched ground truth."
    )
    breakdown: dict[str, float] = Field(
        ...,
        description="Detailed sub-scores: esi, category, flags, disposition.",
    )


class ResetRequest(BaseModel):
    """Request body for the /reset endpoint."""

    task: str = Field(
        default="basic_triage",
        description="Task name: 'basic_triage', 'critical_flags', or 'complex_multisystem'.",
    )


class StepResponse(BaseModel):
    """Response body for the /step endpoint."""

    observation: TriageObservation
    reward: TriageReward
    done: bool
    info: dict[str, Any] = Field(default_factory=dict)
