# Pokémon Day II — Engine System Implementation Plan

Based on the `guidelines.md` file, this project involves building three engine systems for Pokémon Showdown battles: a Team Engine, a Challenger Selection Engine, and a Battle Prediction Engine, along with a Streamlit UI and a SQLite database.

We will strictly follow the **Development Build Order** outlined in the guidelines, completing and QA-testing each step before moving on to the next.

## Proposed Changes / Build Order

### [Development Pipeline]

#### [NEW] Step 1: Install Dependencies
- Run `pip install requests pandas sqlalchemy streamlit scikit-learn` in the terminal to set up the environment.

#### [NEW] Step 2: Fetch Pokémon Data from PokéAPI (`step2_fetch_data.py`)
- Script to fetch all 1010 Pokémon from `https://pokeapi.co/api/v2/pokemon?limit=1010`.
- Extract name, types, stats, and generation.
- Map generation to `native_region`.
- Save output to `pokemon_data.csv`.

#### [NEW] Step 3: Flag Restricted Pokémon (`step3_flag_restrictions.py`)
- Script to load `pokemon_data.csv` and check `is_legendary` and `is_mythical` via the species API.
- Filter out Paradox Pokémon.
- Add `restricted_status` column and save to `pokemon_data_filtered.csv`.

#### [NEW] Step 4: Load Data into SQLite Database (`step4_setup_database.py`)
- Script to create `pokeday2.db` and insert data from `pokemon_data_filtered.csv` into the `pokemon_data` table.

#### [NEW] Step 5: Build the Team Engine (`step5_team_engine.py`)
- Script to generate a 6-Pokémon Gym Leader team based on region and type, excluding restricted Pokémon.
- Save output to the `team_engine_output` table in `pokeday2.db`.

#### [NEW] Step 6: Build the Challenger Selection Engine (`step6_challenger_engine.py`)
- Script to recommend a challenger lineup from a specific region pool (e.g., 3ISA, 3ISB, 3ISC) to counter a given Gym Leader team.
- Save output to the `challenger_selection_output` table in `pokeday2.db`.

#### [NEW] Step 7: Build the Battle Prediction Engine (`step7_prediction_engine.py`)
- Script to predict the winner before the battle and record ground truth after.
- Save predictions and results to `prediction` and `ground_truth` tables in `pokeday2.db`.

#### [NEW] Step 8: Wire Up Logging and Audit Trail (`step8_audit_log.py`)
- Implement logging for team generation, predictions, and results to the `audit_log` table.

#### [NEW] Step 9: Build the Streamlit UI (`app.py`)
- Create a 5-page dashboard (Team Engine, Challenger Selection, Battle Prediction, Ground Truth, Analytics) using `streamlit`.

#### [NEW] Step 10: Demo Preparation & Documentation
- Ensure all QA checks pass.
- Generate sample data, metrics, and data pipeline diagrams for the final documentation submission.

## Verification Plan

### Manual Verification
- At the end of each step, we will verify the specific **QA Checklist** provided in the guidelines. We will not proceed to the next step until all QA points for the current step are satisfied.

## User Review Required

> [!IMPORTANT]
> Please review this plan. If you agree with the step-by-step approach, we can begin with **Step 1: Install Dependencies** and proceed to write the first Python script.
> 
> Also, could you confirm your section (3ISA, 3ISB, or 3ISC) so we know which regions are allowed for the Challenger Selection Engine?
