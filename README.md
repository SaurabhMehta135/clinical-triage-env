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
  - medical-ai
  - emergency-medicine
license: mit
---

# 🏥 Clinical Triage Environment

> An OpenEnv-compatible environment for training and evaluating AI agents
> on emergency department triage decision-making.

## Why This Matters
Emergency Department (ED) triage is a high-stakes, high-volume real-world task performed millions of times every day across the globe. When a patient arrives, triage nurses have only moments to synthesize unstructured clinical narratives and objective vital signs to determine medical urgency. Poor triage decisions can lead to disastrous outcomes, including patient deaths in the waiting room due to delayed care. Conversely, excellent AI-driven triage support has the potential to act as a fail-safe, standardizing care and consistently saving lives.

This environment enables rigorous, reproducible evaluation of frontier medical AI agents on authentic clinical reasoning tasks. Unlike standard multiple-choice medical benchmarks (e.g., MedQA), this environment tests an agent's ability to navigate noisy, conflicting data, recognize buried clinical emergencies, and resist cognitive biases like anchoring. It fills a critical gap in the OpenEnv ecosystem by introducing a dynamic, state-based simulation of acute healthcare workflows.

## Environment Overview
In this environment, the AI agent acts as a first-line clinical triage assistant. For each patient case, the agent reads an unstructured intake note and numerical vital signs. It must then output a structured JSON decision that assigns an Emergency Severity Index (ESI) level, categorizes the chief complaint, identifies critical clinical flags (e.g., stroke symptoms, sepsis), and recommends a disposition. The task is exceptionally challenging because the agent must cut through distracting histories and recognize atypical disease presentations, actively penalizing dangerous under-triage decisions.

## Observation Space

| Field | Type | Description | Example |
|-------|------|-------------|---------|
| patient_id | string | Unique case identifier | "case_001" |
| note | string | Full ED triage note with medical abbreviations | "72 y/o M c/o CP..." |
| vitals | object | HR, BP, SpO2, Temp, RR | {"hr": 110, "bp": "88/60"...} |
| arrival_mode | string | How patient arrived | "ambulance" |
| chief_complaint | string | Patient's primary complaint | "chest pain" |
| step_number | int | Current step in episode | 3 |
| previous_actions | list | History of agent actions | [...] |
| time_elapsed_minutes | int | Episode time tracking | 15 |

## Action Space

| Field | Type | Valid Values | Description |
|-------|------|-------------|-------------|
| esi_level | int | 1-5 | Emergency Severity Index (1=immediate, 5=non-urgent) |
| complaint_category | string | cardiac, respiratory, neurological, trauma, psychiatric, general | Primary complaint classification |
| critical_flags | list[string] | chest_pain, stroke_symptoms, sepsis, altered_mental_status, respiratory_failure, hemorrhage, anaphylaxis, overdose, cardiac_arrest, thunderclap_headache | Critical findings requiring immediate attention |
| disposition | string | admit_icu, admit_ward, observe, discharge, refer_specialist | Recommended patient disposition |
| reasoning | string | Any text (min 20 words for hard task) | Clinical reasoning explanation |

## Reward Function

Explain the reward function clearly with this formula:

### Per-Step Reward
reward = (esi_weight × esi_score) +
(category_weight × category_score) +
(flags_weight × flags_f1_score) +
(disposition_weight × disposition_score) +
(reasoning_weight × reasoning_score)  # hard task only

### ESI Scoring
| Difference | Score | Note |
|------------|-------|------|
| Exact match | 1.0 | Perfect |
| ±1 level | 0.5 | Partial credit |
| ±2+ levels | 0.0 | Wrong |
| ESI 1/2 → ESI 4/5 | -0.3 to -0.4 | Safety penalty |

### Flags Scoring
Critical findings are evaluated using an F1 score method. The system calculates precision and recall between the predicted clinical flags and the ground truth expected flags, heavily rewarding agents that identify exactly the correct emergencies without hallucinating false positives.

### Episode Score (NEW)
episode_score = (0.7 × avg_reward) +
(0.2 × consistency_score) +
(0.1 × completion_bonus)

- **avg_reward**: The mean reward across all steps in the episode.
- **consistency_score**: A mathematical penalty on high variance. Measures whether the agent performs consistently well across various cases.
- **completion_bonus**: A binary flat 0.1 bonus for fully completing all patients within the episode.

### Task Weights Table
| Task | ESI | Category | Flags | Disposition | Reasoning |
|------|-----|----------|-------|-------------|-----------|
| basic_triage | 0.35 | 0.20 | 0.30 | 0.15 | — |
| critical_flags | 0.35 | 0.20 | 0.30 | 0.15 | — |
| complex_multisystem | 0.30 | 0.15 | 0.30 | 0.10 | 0.15 |

## Tasks

### Task 1: basic_triage (Easy 🟢)
- Description: Clear-cut cases with obvious diagnoses
- Cases: 5 patients (cardiac arrest → medication refill)
- Expected Score: 0.80–0.90 for GPT-4 class models
- Key Challenge: Correct ESI assignment and disposition

### Task 2: critical_flags (Medium 🟡)  
- Description: Subtle critical findings hidden in verbose notes
- Cases: 5 patients with buried diagnoses
- Expected Score: 0.55–0.70 for GPT-4 class models
- Key Challenge: Identifying critical flags despite misleading presentation

### Task 3: complex_multisystem (Hard 🔴)
- Description: Complex patients with multiple comorbidities
- Cases: 5 patients with conflicting clinical data
- Expected Score: 0.30–0.50 for GPT-4 class models
- Key Challenge: Synthesizing conflicting data, resisting anchoring bias,
  providing detailed clinical reasoning

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /reset | Reset environment, returns initial observation |
| POST | /step | Submit triage action, returns reward + next obs |
| GET | /state | Current environment state |
| GET | /health | Health check |
| GET | /episode | Current episode statistics and trajectory |
| GET | /metadata | Environment metadata |
| GET | /schema | Action/observation schemas |
| POST | /mcp | MCP JSON-RPC endpoint |

## Setup & Usage

### Quick Start with Docker
```bash
docker build -t clinical-triage-env .
docker run -p 7860:7860 \
  -e HF_TOKEN=your_token \
  -e API_BASE_URL=https://router.huggingface.co/v1 \
  -e MODEL_NAME=Qwen/Qwen2.5-72B-Instruct \
  clinical-triage-env
```

### API Usage Examples
```bash
# Reset to easy task
curl -X POST http://localhost:7860/reset \
  -H "Content-Type: application/json" \
  -d '{"task": "basic_triage"}'

# Submit a triage action
curl -X POST http://localhost:7860/step \
  -H "Content-Type: application/json" \
  -d '{
    "esi_level": 2,
    "complaint_category": "cardiac",
    "critical_flags": ["chest_pain"],
    "disposition": "admit_icu",
    "reasoning": "Patient presents with classic STEMI symptoms"
  }'

# Check episode progress
curl http://localhost:7860/episode

# Get current state
curl http://localhost:7860/state
```

### Running inference.py
```bash
export HF_TOKEN="your_hf_token"
export API_BASE_URL="https://router.huggingface.co/v1"
export MODEL_NAME="Qwen/Qwen2.5-72B-Instruct"

# Full run against all 3 tasks
python inference.py

# Dry run (no API key needed)
python inference.py --dry-run
```

## Baseline Scores

| Task | Difficulty | Dry Run Score | Expected LLM Score |
|------|------------|---------------|-------------------|
| basic_triage | Easy 🟢 | 0.26 | 0.80–0.90 |
| critical_flags | Medium 🟡 | 0.52 | 0.55–0.70 |
| complex_multisystem | Hard 🔴 | 0.34 | 0.30–0.50 |

Note: Dry run uses hardcoded actions. Real LLM scores will be higher.

## Project Structure
```
clinical_triage_env/
├── Dockerfile
├── openenv.yaml
├── README.md
├── requirements.txt
├── inference.py
└── server/
    ├── main.py        # FastAPI endpoints
    ├── env.py         # ClinicalTriageEnv + EpisodeTracker
    ├── models.py      # Pydantic typed models
    ├── graders.py     # Reward computation
    ├── tasks/
    │   ├── task_easy.py
    │   ├── task_medium.py
    │   └── task_hard.py
    └── data/
        └── triage_cases.json  # 15 synthetic patient cases
```

## Extending the Environment
To extend this environment, simply add a new synthetic patient case dictionary into the `server/data/triage_cases.json` array. Ensure you format the `ground_truth` correctly according to the strict JSON standards required. For creating a completely new assessment domain, you can duplicate an existing task template from `server/tasks/task_easy.py` and modify its properties, weight configuration, or logic. Any specific custom grading criteria can be instantiated as a new task config filter parsing through `server/graders.py`.

## License
MIT
