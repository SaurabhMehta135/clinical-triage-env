---
title: Clinical Triage Environment
emoji: 🏥
colorFrom: blue
colorTo: green
sdk: docker
pinned: false
tags:
  - openenv
  - healthcare
  - reinforcement-learning
  - agent-evaluation
---

# Clinical Triage Environment — OpenEnv

An **OpenEnv-compatible** environment that simulates a hospital emergency department triage system. An AI agent reads patient intake notes with vitals and must assign urgency levels, identify critical clinical flags, and recommend dispositions.

> **Domain**: Healthcare / Clinical Decision Support  
> **Task**: Emergency Department Triage  
> **Why it matters**: Triage errors are a leading cause of preventable ED adverse events. This environment enables systematic evaluation of medical LLM agents on structured triage decision-making with fine-grained grading.

---

## Observation Space

| Field | Type | Description |
|-------|------|-------------|
| `patient_id` | `str` | Unique case identifier |
| `note` | `str` | Raw triage note with medical abbreviations, nursing observations, medication history, allergies |
| `vitals` | `dict` | `{"hr": int, "bp": str, "spo2": int, "temp": float, "rr": int}` |
| `arrival_mode` | `str` | `"ambulance"` \| `"walk-in"` \| `"transfer"` |
| `chief_complaint` | `str` | Raw text of the patient's chief complaint |
| `step_number` | `int` | Current step in the episode (0-indexed) |
| `previous_actions` | `list[str]` | Summary strings of prior actions in the episode |
| `time_elapsed_minutes` | `int` | Simulated minutes since episode start |

## Action Space

| Field | Type | Valid Values |
|-------|------|--------------|
| `esi_level` | `int` | 1 (immediate life threat) — 5 (non-urgent) |
| `complaint_category` | `str` | `"cardiac"` \| `"respiratory"` \| `"neurological"` \| `"trauma"` \| `"psychiatric"` \| `"general"` |
| `critical_flags` | `list[str]` | Any of: `chest_pain`, `stroke_symptoms`, `sepsis`, `altered_mental_status`, `respiratory_failure`, `hemorrhage`, `anaphylaxis`, `overdose`, `cardiac_arrest`, `thunderclap_headache` |
| `disposition` | `str` | `"admit_icu"` \| `"admit_ward"` \| `"observe"` \| `"discharge"` \| `"refer_specialist"` |
| `reasoning` | `str` | Free-text clinical reasoning (used in hard-task grading) |

---

## Tasks

| Task | Difficulty | Cases | Key Challenge | Expected GPT-4 Score |
|------|-----------|-------|---------------|---------------------|
| `basic_triage` | Easy | 5 | Clear-cut ESI assignments | ~0.80–0.90 |
| `critical_flags` | Medium | 5 | Subtle symptoms hidden in verbose notes | ~0.55–0.70 |
| `complex_multisystem` | Hard | 5 | Comorbidities, conflicting vitals, ambiguous presentations | ~0.30–0.50 |

### Task 1 — `basic_triage` (Easy)
Obvious cases: cardiac arrest (ESI 1), sore throat (ESI 5), STEMI (ESI 1), ankle sprain (ESI 4), pediatric URI (ESI 5). Weights: ESI (0.4), Category (0.3), Disposition (0.3).

### Task 2 — `critical_flags` (Medium)
Atypical presentations: silent MI in a diabetic, thunderclap headache, acute CHF exacerbation mimicking COPD, stroke with aphasia. The **critical flags F1 score** (weight 0.35) is the key differentiator.

### Task 3 — `complex_multisystem` (Hard)
Sepsis mimicking psychiatric presentation in a homeless patient, atypical pediatric appendicitis, decompensated nursing home patient, PE masquerading as anxiety, hepatic encephalopathy. Includes **reasoning quality** scoring and **safety penalties** for dangerous under-triage.

---

## Reward Function

```
total = w_esi × ESI_score + w_cat × Category_score + w_flags × Flags_F1 + w_disp × Disposition_score
```

| Component | Scoring |
|-----------|---------|
| **ESI** | Exact match = 1.0, off by 1 = 0.5, off by ≥2 = 0.0. **Safety penalty** (−0.5) if ground truth ESI ≤2 but predicted ESI ≥4. |
| **Category** | Exact match = 1.0, else 0.0 |
| **Flags F1** | Standard F1 between predicted and expected flag sets. Both empty = 1.0. |
| **Disposition** | Exact match = 1.0. Adjacent dispositions (e.g., admit_ward↔observe) = 0.5. Else 0.0. |
| **Reasoning** | (Hard task only, weight 0.15) Keyword presence scoring. |

All rewards are clamped to **[0.0, 1.0]**.

---

## Setup

### Docker

```bash
# Build
docker build -t clinical-triage-env ./clinical_triage_env

# Run
docker run -p 7860:7860 clinical-triage-env
```

### Local Development

```bash
cd clinical_triage_env
pip install -r requirements.txt
uvicorn server.main:app --host 0.0.0.0 --port 7860 --reload
```

---

## Usage

### Reset Environment

```bash
curl -X POST http://localhost:7860/reset \
  -H "Content-Type: application/json" \
  -d '{"task": "basic_triage"}'
```

### Submit Triage Action

```bash
curl -X POST http://localhost:7860/step \
  -H "Content-Type: application/json" \
  -d '{
    "esi_level": 1,
    "complaint_category": "cardiac",
    "critical_flags": ["cardiac_arrest"],
    "disposition": "admit_icu",
    "reasoning": "Post-ROSC cardiac arrest requires immediate ICU admission."
  }'
```

### Get Environment State

```bash
curl http://localhost:7860/state
```

### Health Check

```bash
curl http://localhost:7860/health
```

---

## Run Inference

```bash
# Set your API key
export HF_TOKEN="your-huggingface-token"

# Optionally override model
export MODEL_NAME="Qwen/Qwen2.5-72B-Instruct"

# Run (server must be running on port 7860)
python inference.py
```

---

## Baseline Scores

| Task | Model | Score |
|------|-------|-------|
| `basic_triage` | Qwen2.5-72B-Instruct | ~0.85 |
| `critical_flags` | Qwen2.5-72B-Instruct | ~0.62 |
| `complex_multisystem` | Qwen2.5-72B-Instruct | ~0.40 |
| `basic_triage` | GPT-4 | ~0.90 |
| `critical_flags` | GPT-4 | ~0.68 |
| `complex_multisystem` | GPT-4 | ~0.48 |

---

## Running Tests

```bash
cd clinical_triage_env
pytest tests/ -v
```

---

## Project Structure

```
clinical_triage_env/
├── Dockerfile
├── openenv.yaml
├── README.md
├── requirements.txt
├── inference.py                  ← Mandatory OpenEnv entry-point
├── server/
│   ├── __init__.py
│   ├── main.py                   ← FastAPI app (/reset /step /state /health)
│   ├── env.py                    ← Core environment logic
│   ├── models.py                 ← Pydantic typed models
│   ├── graders.py                ← Reward computation
│   ├── tasks/
│   │   ├── __init__.py           ← Task registry
│   │   ├── task_easy.py
│   │   ├── task_medium.py
│   │   └── task_hard.py
│   └── data/
│       └── triage_cases.json     ← 15 synthetic patient cases
└── tests/
    └── test_env.py
```

---

## Contributing / Extending

### Adding New Cases
Add entries to `server/data/triage_cases.json` following the schema:
```json
{
  "id": "case_016",
  "task": "basic_triage",
  "note": "...",
  "vitals": {"hr": 80, "bp": "120/80", "spo2": 98, "temp": 36.8, "rr": 16},
  "arrival_mode": "walk-in",
  "chief_complaint": "...",
  "ground_truth": {
    "esi_level": 4,
    "category": "general",
    "critical_flags": [],
    "disposition": "discharge",
    "weights": {"esi": 0.4, "category": 0.3, "flags": 0.0, "disposition": 0.3}
  }
}
```

### Adding New Tasks
1. Create `server/tasks/task_new.py` with a config dict
2. Register it in `server/tasks/__init__.py`
3. Add matching cases to `triage_cases.json`
4. Update `openenv.yaml`

---

## License

MIT
