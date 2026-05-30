# Pokémon Day II — Engine System

## Overview

This folder contains the three required engine systems for **Pokémon Day II**, developed as part of a Data Mining / Business Intelligence course activity. The systems support Pokémon Showdown battles using data-driven logic, models, predictions, logs, and analytics.

All Pokémon data must be sourced from the **[PokéAPI](https://pokeapi.co/)**.

---

## Programming Languages and Tech Stack

### Primary Language

| Language | Version | Purpose |
|---|---|---|
| Python | 3.8 or higher | Everything — data fetching, engines, models, database, UI |

### Python Libraries

| Library | Version | Purpose |
|---|---|---|
| `requests` | latest | Hitting the PokéAPI endpoints |
| `pandas` | latest | Loading, cleaning, and organizing Pokémon data |
| `sqlalchemy` | latest | Talking to the SQLite database |
| `scikit-learn` | latest | ML models (K-NN, Decision Tree, Random Forest, etc.) |
| `streamlit` | latest | Building the UI and dashboard |
| `sqlite3` | built-in | SQLite database — no install needed, comes with Python |
| `json` | built-in | Parsing PokéAPI responses |
| `datetime` | built-in | Timestamps for predictions and logs |
| `os` | built-in | File path handling |

### Database

| Tool | Purpose |
|---|---|
| SQLite | Local database for all tables — Pokémon data, team outputs, predictions, ground truth, audit logs |

> SQLite is a single `.db` file. No server setup needed. Works fully offline on battle day.

### UI / Dashboard

| Tool | Purpose |
|---|---|
| Streamlit | Web-based dashboard for running engines, recording predictions, and viewing analytics |

> Run with `streamlit run app.py` — opens automatically in your browser.

### Data Format

| Format | Purpose |
|---|---|
| CSV | Intermediate storage of fetched and filtered Pokémon data |
| JSON | Raw PokéAPI response format |
| SQLite `.db` | Final storage for all logs, outputs, and records |

### Install Command

Run this once before starting:

```bash
pip install requests pandas sqlalchemy streamlit scikit-learn
```

### What You Do NOT Need

| Tool | Why Not Needed |
|---|---|
| Node.js / npm | JavaScript only — not used in this project |
| Supabase / PostgreSQL / MySQL | Overkill — SQLite is sufficient |
| Docker | Not required for a local system |
| Flask / Django | Streamlit replaces the need for a separate web framework |
| Jupyter Notebook | Antigravity IDE runs `.py` scripts directly |

---

## Critical Dates

| Milestone | Date / Time |
|---|---|
| System Demo to Sir CG | Before June 2 |
| System Deployment / Use | June 2, 9:00 AM |
| Documentation Submission | June 3, 12:00 NOON |

> **Note for AI agents:** Predictions must be recorded **before** each battle starts. Any prediction encoded after a battle begins is invalid and will not be counted.

---

## Section Region Assignments (Challenger Selection Engine)

| Section | Allowed Regions |
|---|---|
| 3ISA | Hoenn, Sinnoh, Galar |
| 3ISB | Kanto, Unova, Paldea |
| 3ISC | Johto, Kalos, Alola |

---

## Battle Restrictions

The following are **strictly prohibited** in all engine outputs:

- Legendary Pokémon
- Mythical Pokémon
- Mega Evolution
- Gigantamax / Dynamax
- Paradox Pokémon
- Z-Moves
- Terastallization

Any team or recommendation containing restricted Pokémon or mechanics is considered **invalid output**.

---

## Native Region Rule

**Region-specific = native to the region, not merely obtainable there.**

A Pokémon's native region is determined by its **original generation/debut**, regardless of how many other games or regional Pokédexes it appears in.

| Generation | Native Region |
|---|---|
| Generation I | Kanto |
| Generation II | Johto |
| Generation III | Hoenn |
| Generation IV | Sinnoh |
| Generation V | Unova |
| Generation VI | Kalos |
| Generation VII | Alola |
| Generation VIII | Galar |
| Generation IX | Paldea |

**Example:** Pikachu is Generation I → Kanto-native. Even if it appears in other games, only the Kanto engine may use it.

This rule applies to both the Team Engine and the Challenger Selection Engine.

---

## Development Build Order

Build one step at a time. **Do not proceed to the next step until the current step passes QA.**

---

### STEP 1 — Install Dependencies

Run this once in your terminal before anything else:

```bash
pip install requests pandas sqlalchemy streamlit scikit-learn
```

**SQLite is built into Python — no installation needed.**

**QA Check for Step 1:**
- [ ] No errors during pip install
- [ ] Run `python -c "import requests, pandas, sqlalchemy, streamlit, sklearn; print('All good')"` and it prints `All good`

---

### STEP 2 — Fetch Pokémon Data from PokéAPI

**File to create:** `step2_fetch_data.py`

**What this script must do:**
1. Connect to `https://pokeapi.co/api/v2/pokemon?limit=1010`
2. For each Pokémon, retrieve:
   - `name`
   - `types` (type_1, type_2)
   - `stats` (hp, attack, defense, special-attack, special-defense, speed)
   - `species URL` → follow it to get `generation`
3. Map `generation` to `native_region` using the table above
4. Save everything to `pokemon_data.csv`

**Do NOT proceed to Step 3 until this CSV exists and looks correct.**

**QA Check for Step 2:**
- [ ] `pokemon_data.csv` is created in your project folder
- [ ] Open the CSV — confirm it has columns: `pokemon_id, pokemon_name, native_region, generation, type_1, type_2, hp, attack, defense, special_attack, special_defense, speed`
- [ ] Spot check: Pikachu → `native_region = Kanto`, `type_1 = electric`
- [ ] Spot check: Mudkip → `native_region = Hoenn`, `type_1 = water`
- [ ] Row count should be around 1010 Pokémon
- [ ] No blank `native_region` values

---

### STEP 3 — Flag Restricted Pokémon

**File to create:** `step3_flag_restrictions.py`

**What this script must do:**
1. Load `pokemon_data.csv`
2. For each Pokémon, hit `https://pokeapi.co/api/v2/pokemon-species/{name}` and check:
   - `is_legendary` → flag as restricted
   - `is_mythical` → flag as restricted
3. For Paradox Pokémon — these are Generation IX Pokémon with specific names (e.g., Iron Valiant, Roaring Moon, etc.) — flag them manually or by name list
4. Add a `restricted_status` column: `True` if restricted, `False` if allowed
5. Save updated data to `pokemon_data_filtered.csv`

**Do NOT proceed to Step 4 until this is verified.**

**QA Check for Step 3:**
- [ ] `pokemon_data_filtered.csv` exists
- [ ] `restricted_status` column is present
- [ ] Spot check: Mewtwo → `restricted_status = True`
- [ ] Spot check: Mew → `restricted_status = True`
- [ ] Spot check: Charizard → `restricted_status = False`
- [ ] Spot check: Garchomp → `restricted_status = False`
- [ ] Count of restricted Pokémon printed to console — confirm it's a reasonable number (should be 100+)

---

### STEP 4 — Load Data into SQLite Database

**File to create:** `step4_setup_database.py`

**What this script must do:**
1. Load `pokemon_data_filtered.csv`
2. Create a SQLite database file: `pokeday2.db`
3. Create the `pokemon_data` table with all columns
4. Insert all rows from the CSV into the table
5. Print row count to confirm

**QA Check for Step 4:**
- [ ] `pokeday2.db` file exists in your project folder
- [ ] Run a test query: `SELECT * FROM pokemon_data WHERE native_region = 'Kanto' AND restricted_status = 0 LIMIT 5` — confirm it returns results
- [ ] Run: `SELECT COUNT(*) FROM pokemon_data WHERE restricted_status = 0` — confirm allowed Pokémon count is reasonable
- [ ] Run: `SELECT DISTINCT native_region FROM pokemon_data` — confirm all 9 regions appear

---

### STEP 5 — Build the Team Engine

**File to create:** `step5_team_engine.py`

**What this script must do:**
1. Accept two inputs: `region` and `type_specialization`
2. Query `pokeday2.db` for Pokémon where:
   - `native_region = selected region`
   - `type_1 OR type_2 = selected type`
   - `restricted_status = False`
3. Run a model or scoring logic to rank and select the best 6 Pokémon
4. Print the generated team in a readable table
5. Save the output to the `team_engine_output` table in `pokeday2.db`

**Suggested model to start with:** Rule-Based Scoring (rank by total base stats, prioritize type match)

**Do NOT proceed to Step 6 until a full team of 6 is generated correctly.**

**QA Check for Step 5:**
- [ ] Run with `region = Kanto`, `type = Electric` → get 6 Kanto Electric-type Pokémon
- [ ] Run with `region = Hoenn`, `type = Water` → get 6 Hoenn Water-type Pokémon
- [ ] No restricted Pokémon appear in any output
- [ ] No Pokémon from the wrong region appear
- [ ] Output shows: name, native_region, type_1, type_2, hp, attack, defense, special_attack, special_defense, speed
- [ ] Output is saved to `pokeday2.db` team_engine_output table
- [ ] Timestamp is recorded

---

### STEP 6 — Build the Challenger Selection Engine

**File to create:** `step6_challenger_engine.py`

**What this script must do:**
1. Accept two inputs: `gym_leader_team` (list of 6 Pokémon) and `challenger_region`
2. Query `pokeday2.db` for challenger pool:
   - `native_region = challenger_region` (must match section's allowed regions)
   - `restricted_status = False`
3. Score each candidate Pokémon against the Gym Leader team based on:
   - Type advantage
   - Stat advantage
   - Speed advantage
4. Select the top 6 highest-scoring Pokémon
5. Print the recommended lineup with counter scores
6. Save the output to the `challenger_selection_output` table in `pokeday2.db`

**Do NOT proceed to Step 7 until a counter team is generated correctly.**

**QA Check for Step 6:**
- [ ] Feed it a sample Kanto Electric team from Step 5 → get a valid counter team
- [ ] Challenger Pokémon are all from the correct challenger region
- [ ] No restricted Pokémon appear
- [ ] Counter scores are shown for each recommended Pokémon
- [ ] Advantage explanation is shown (e.g., Ground-type beats Electric)
- [ ] Output saved to `pokeday2.db`
- [ ] Timestamp recorded

---

### STEP 7 — Build the Battle Prediction Engine

**File to create:** `step7_prediction_engine.py`

**What this script must do:**
1. Accept both lineups: `gym_leader_team` and `challenger_team`
2. Compute a prediction score based on:
   - Type coverage comparison
   - Average stats comparison
   - Weakness count comparison
3. Output: `predicted_winner`, `confidence_score`, `prediction_reason`
4. **Save prediction to `prediction` table in `pokeday2.db` with timestamp — BEFORE battle**
5. After battle: accept `actual_winner` input and save to `ground_truth` table
6. Compare prediction vs actual → mark `correct_prediction` as True or False
7. Update confusion matrix counts

**QA Check for Step 7:**
- [ ] Feed it two sample teams → get a predicted winner with confidence score
- [ ] Prediction is saved to DB with a timestamp
- [ ] After entering actual winner, ground truth is saved
- [ ] `correct_prediction` field is populated correctly
- [ ] Confusion matrix counts update correctly
- [ ] Run 3 sample predictions and confirm all are logged

---

### STEP 8 — Wire Up Logging and Audit Trail

**File to create:** `step8_audit_log.py`

**What this script must do:**
1. Every time a team is generated, a prediction is made, or a result is recorded — write a row to the `audit_log` table
2. Each audit row must include: `user_or_operator`, `action_done`, `affected_record`, `old_value`, `new_value`, `timestamp`

**QA Check for Step 8:**
- [ ] Generate a team → confirm audit log entry appears
- [ ] Make a prediction → confirm audit log entry appears
- [ ] Record a result → confirm audit log entry appears
- [ ] Query `SELECT * FROM audit_log` — confirm all actions are recorded with timestamps

---

### STEP 9 — Build the Streamlit UI

**File to create:** `app.py`

**What this script must do:**
1. Page 1 — Team Engine: dropdown for region + type → button to generate team → display table
2. Page 2 — Challenger Selection: input gym leader team → dropdown for challenger region → button to generate counter team → display table with scores
3. Page 3 — Battle Prediction: input both teams → button to predict → show winner + confidence
4. Page 4 — Ground Truth: input match ID + actual winner → save result
5. Page 5 — Analytics: show confusion matrix, accuracy, precision, recall, F1-score, graphs

**Run with:**
```bash
streamlit run app.py
```

**QA Check for Step 9:**
- [ ] App opens in browser without errors
- [ ] Team Engine page generates and displays a team
- [ ] Challenger Engine page generates and displays a counter team
- [ ] Prediction page shows predicted winner and confidence score
- [ ] Ground truth page saves results correctly
- [ ] Analytics page shows confusion matrix and metrics
- [ ] All outputs are still being saved to `pokeday2.db`

---

### STEP 10 — Demo Preparation

**Before June 2, demo the full system to Sir CG.**

**Demo checklist:**
- [ ] Show `pokemon_data_filtered.csv` or `pokeday2.db` as data source proof
- [ ] Show native region mapping working (Pikachu → Kanto)
- [ ] Show restriction filter working (Mewtwo excluded)
- [ ] Generate a Gym Leader team live
- [ ] Generate a challenger counter team live
- [ ] Make a battle prediction live
- [ ] Show the prediction saved in the DB with timestamp
- [ ] Show the audit log
- [ ] Show the confusion matrix / metrics page
- [ ] Show the data pipeline diagram (can be a draft at this point)

---

## Project Folder Structure

```
pokeday2/
│
├── step2_fetch_data.py
├── step3_flag_restrictions.py
├── step4_setup_database.py
├── step5_team_engine.py
├── step6_challenger_engine.py
├── step7_prediction_engine.py
├── step8_audit_log.py
├── app.py
│
├── pokemon_data.csv
├── pokemon_data_filtered.csv
├── pokeday2.db
│
├── README.md
└── docs/
    ├── data_pipeline_diagram.png
    └── screenshots/
```

---

## Required Systems Summary

### 1. Team Engine
**Purpose:** Generates a Gym Leader's 6-Pokémon defending team based on region and type specialization.

**Inputs:** Region, Type Specialization, Native Region Filter, Battle Restriction Filter, PokéAPI data

**Required Outputs:** Gym Leader Region, Gym Leader Type, 6-Pokémon Team, Native Region per Pokémon, Types, Stats, Model Used, Explanation

**Possible Models:** K-Means Clustering, K-NN, Cosine Similarity, Gower's Distance, Decision Tree, Random Forest, Rule-Based Scoring

---

### 2. Challenger Selection Engine
**Purpose:** Recommends a challenger lineup to counter a given Gym Leader team.

**Inputs:** Gym Leader Team, Challenger Region (section-restricted), Challenger Pool, Native Region Filter, Battle Restriction Filter

**Required Outputs:** Target Gym Leader, Gym Leader Team, Challenger Region, Recommended 6-Pokémon Lineup, Native Region per Pokémon, Counter Score, Advantage Explanation, Model Used

**Possible Models:** K-NN, Gower's Distance, Cosine Similarity, Decision Tree, Random Forest, Rule-Based Scoring

---

### 3. Battle Prediction Engine
**Purpose:** Predicts the expected winner before each battle. Records ground truth after.

#### Pre-Battle Inputs (must be recorded BEFORE battle starts):

| Field | Description |
|---|---|
| match_id | Unique battle identifier |
| gym_leader | Gym Leader name |
| challenger | Challenger name |
| gym_leader_region_and_type | Region and type specialization |
| challenger_region | Assigned challenger region |
| gym_leader_lineup | Pokémon used by Gym Leader |
| challenger_lineup | Pokémon used by challenger |
| engines_used | Which engines were used |

#### Pre-Battle Outputs (saved BEFORE battle):

| Field | Description |
|---|---|
| predicted_winner | Expected winner |
| confidence_score | e.g., 0.70 or 70% |
| prediction_reason | Key factors driving the prediction |
| timestamp_before_battle | Time prediction was recorded |

#### Post-Battle Ground Truth (saved AFTER battle):

| Field | Description |
|---|---|
| actual_winner | Winner per Pokémon Showdown result |
| correct_prediction | TRUE or FALSE |
| replay_link | Pokémon Showdown replay URL |
| screenshot_or_photo_link | Supporting proof |
| final_score | e.g., 2-0, 1-0 |
| number_of_turns | Battle length |
| timestamp_after_battle | Time result was recorded |

**Possible Models:** Decision Tree, Random Forest, K-NN, Naive Bayes, Logistic Regression, Rule-Based Classifier

**Required Metrics:** Accuracy, Confusion Matrix, Precision, Recall, F1-Score

---

## Database Schema

### pokemon_data
`pokemon_id, pokemon_name, native_region, generation, type_1, type_2, hp, attack, defense, special_attack, special_defense, speed, restricted_status, source`

### team_engine_output
`team_output_id, section, group_name, gym_leader, region, type_specialization, generated_team, native_region_validation, model_used, metric_used, timestamp`

### challenger_selection_output
`challenger_output_id, section, group_name, target_gym_leader, challenger_region, gym_leader_team, recommended_challenger_team, native_region_validation, model_used, counter_score, timestamp`

### prediction
`match_id, gym_leader, challenger, gym_leader_team, challenger_team, predicted_winner, confidence_score, prediction_reason, timestamp_before_battle`

### ground_truth
`match_id, actual_winner, correct_prediction, final_score, number_of_turns, replay_link, screenshot_or_photo_link, timestamp_after_battle`

### audit_log
`audit_id, user_or_operator, action_done, affected_record, old_value, new_value, timestamp`

---

## Data Pipeline

```
PokéAPI
  → Native Region Mapping
  → Battle Restriction Filtering
  → Data Cleaning
  → Feature Engineering
  → Model / Engine Processing
  → Team / Prediction Output
  → Pokémon Showdown Battle
  → Prediction Logging (before battle)
  → Ground Truth Logging (after battle)
  → Metrics / Analytics
  → Documentation
```

A **data pipeline diagram** is required in the final documentation. Acceptable tools: Canva, PowerPoint, Lucidchart, draw.io, Figma, Google Slides.

---

## Documentation Requirements (Due June 3, 12:00 NOON)

- System title, section, and developer names
- Purpose of the system
- Description of all three engines
- Data source and PokéAPI retrieval process
- Native region mapping method
- Battle restriction filtering method
- Data cleaning and feature engineering process
- Data pipeline diagram
- Models and algorithms used with explanation
- Input/output screenshots
- Sample generated Gym Leader team
- Sample generated challenger lineup
- Sample battle prediction
- Sample ground truth record
- Sample confusion matrix and evaluation metrics
- Sample graphs or dashboard
- Database/log/audit trail explanation
- Instructions on how to use the system
- Limitations of the system
- Problems encountered and fixes made
- Evidence that system was demoed to Sir CG
- Evidence that system was used or prepared for Pokémon Day
- Final reflection on how the system can be improved

---

## Plus Points

| Credit Option | Maximum Additional Points |
|---|---|
| Finals Period Quizzes Score | Up to +25 points |
| Finals Exam Score | Up to +15 points |

> Plus points depend on actual contribution. No documentation = no evidence. No demo = system may not be used officially.

---

## Key Reminders for AI Agents

1. **All Pokémon data must come from PokéAPI.** No invented or hardcoded Pokémon data.
2. **Region-specific = native to the region.** Use original generation to determine native region.
3. **Filter out all restricted Pokémon and mechanics** before generating any output.
4. **Predictions must be timestamped and saved before each battle starts.**
5. **Ground truth must be recorded after each battle ends.**
6. **The confusion matrix must update with each recorded battle result.**
7. **Every output must be logged.** No log = output cannot be validated.
8. **Challenger regions are section-specific.** Enforce the correct region pool per section (3ISA/3ISB/3ISC).
9. **Do not mix native region and obtainability.** Pikachu is Kanto-native even if available in other regions.
10. **A data pipeline diagram is required** in the documentation submission.
11. **Follow the build order — Steps 1 through 10 — one at a time.** Do not skip steps.
12. **Each step has a QA checklist.** All items must pass before moving to the next step.
