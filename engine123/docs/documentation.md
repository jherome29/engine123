# Pokémon Day II — Engine System Documentation

## 1. System Information
**System Title:** Pokémon Day II Data-Driven Engine System
**Section:** 3ISC
**Developer:** [Your Name]
**Purpose:** To support Pokémon Showdown battles through data-driven logic, including Gym Leader team generation, Challenger counter-team recommendations, and Battle outcome predictions.

## 2. Engines Description
1. **Team Engine:** Generates a 6-Pokémon defending team for a Gym Leader based on their assigned region and type specialization. The engine uses a Rule-Based Scoring model (Total Base Stats) to select the strongest eligible Pokémon.
2. **Challenger Selection Engine:** Recommends a 6-Pokémon counter-lineup for challengers (restricted to Johto, Kalos, and Alola for section 3ISC). It calculates a Counter Score based on type advantages (Super Effective STABs / Resistances), stat differentials, and speed differences.
3. **Battle Prediction Engine:** Predicts the expected winner before the battle begins by comparing average total stats and the total number of type weaknesses across both lineups. The result is logged into the database.

## 3. Data Pipeline Process
- **Data Source & Retrieval:** Data was retrieved directly from the `pokeapi.co/api/v2/pokemon` and `/generation` endpoints using Python `requests`.
- **Native Region Mapping:** Native regions were mapped by correlating the Pokémon's original generation (I to IX) to the canonical game regions (Kanto to Paldea).
- **Battle Restriction Filtering:** The `/pokemon-species/` endpoint was queried to exclude any Pokémon flagged as `is_legendary` or `is_mythical`. Paradox Pokémon were excluded using a hardcoded list of known Generation IX Paradox names.
- **Cleaning & Feature Engineering:** Data was structured into a pandas DataFrame. We engineered features like `total_stats` (summing all base stats) and `counter_score` (combining type multipliers, stats, and speed).

### Data Pipeline Diagram
```mermaid
graph TD
    A[PokéAPI] --> B[Fetch Data & Map Native Regions]
    B --> C[Filter Restrictions]
    C --> D[Data Cleaning & Feature Engineering]
    D --> E[(SQLite Database)]
    E --> F[Team Engine]
    E --> G[Challenger Engine]
    F --> H[Streamlit UI]
    G --> H
    H --> I[Battle Prediction]
    I --> J[Showdown Battle]
    J --> K[Log Ground Truth]
    K --> L[Analytics & Confusion Matrix]
```

## 4. Models and Algorithms Used
- **Team Engine Model:** Rule-Based Scoring (ranked by descending Total Base Stats).
- **Challenger Engine Model:** Multi-factor Scoring (Type advantage multipliers + normalized stat differential + speed advantage).
- **Prediction Engine Model:** Linear Scoring (calculating the net difference in team average stats and the net difference in STAB type weaknesses).

## 5. Database & Audit Trail
The system is backed by a local SQLite database (`pokeday2.db`). It contains:
- `pokemon_data`: The core filtered dataset.
- `team_engine_output` & `challenger_selection_output`: Logs of all generated lineups.
- `prediction` & `ground_truth`: Logs of pre-battle predictions and post-battle actual results.
- `audit_log`: A comprehensive trail capturing all actions (who, what, old value, new value, timestamp) for accountability.

## 6. How to Use the System
1. Open a terminal and run `python -m streamlit run app.py`
2. Navigate the sidebar to access the different engines.
3. Use the **Team Engine** to generate the Gym Leader team.
4. Use the **Challenger Selection Engine** to find a counter team.
5. Use the **Battle Prediction Engine** to record the prediction BEFORE the battle starts.
6. After the battle on Pokémon Showdown, use the **Ground Truth** tab to record the actual result.
7. View performance metrics in the **Analytics** tab.

## 7. Limitations & Future Improvements
- **Limitation:** The type effectiveness engine currently assumes standard STAB attacks and doesn't account for complex dual-type movepools or abilities (e.g., Levitate).
- **Limitation:** The prediction engine is purely statistical and doesn't account for player skill or held items.
- **Improvement:** Implement an ML classifier (like Random Forest) for the Prediction Engine once enough historical battle data is recorded.
