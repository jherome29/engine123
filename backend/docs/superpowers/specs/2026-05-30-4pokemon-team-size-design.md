# Design: 4-Pokemon Team Size

**Date:** 2026-05-30  
**Status:** Approved  

## Goal

Reduce generated team size from 6 to 4 for both the Gym Leader Team Engine and the Challenger Selection Engine.

## Approach

Introduce a `TEAM_SIZE = 4` constant at the top of each affected file. Replace all hardcoded `6` references that represent team size with this constant.

## Files Changed

### step5_team_engine.py

- Add `TEAM_SIZE = 4` at module top
- `if len(df) < 6` → `if len(df) < TEAM_SIZE`
- `n_clusters = 3 if len(df) >= 6 else 2` → `n_clusters = 2` always
  - Rationale: 2 clusters (offense/defense) produces a clean 2+2 slot split for 4-pokemon teams. 3 clusters were tuned for 6-slot round-robin and produce uneven fills at size 4.
- `target_size = min(6, len(df))` → `target_size = min(TEAM_SIZE, len(df))`

### step6_challenger_engine.py

- Add `TEAM_SIZE = 4` at module top
- `for i in range(min(6, len(candidates_df)))` → `for i in range(min(TEAM_SIZE, len(candidates_df)))`
- Balance threshold `physical_count > special_count + 1` — unchanged. Still correct for 4-slot teams (max 3/1 split triggers penalty as intended).

### step7_prediction_engine.py

No changes. Prediction logic operates on whatever list is passed — team size agnostic.

### app.py

No changes. Display and download logic already adapts to DataFrame length.

## Out of Scope

- UI/UX improvements (role labels, coverage score)
- Type diversity enforcement
- Shared config.py

## Verification

After implementation:
1. Generate Gym Leader team → confirm exactly 4 Pokémon returned
2. Generate Challenger team → confirm exactly 4 Pokémon returned
3. Run Battle Prediction with both 4-pokemon teams → confirm prediction saves to DB correctly
4. Download Showdown .txt → confirm 4 sets exported
