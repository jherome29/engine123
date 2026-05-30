# 4-Pokemon Team Size Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Change generated team size from 6 to 4 in both Team Engine and Challenger Selection Engine by introducing a `TEAM_SIZE = 4` constant.

**Architecture:** Add `TEAM_SIZE = 4` constant at module top in step5 and step6. Replace every hardcoded `6` that means "team size" with the constant. K-Means in step5 switches to always 2 clusters (clean 2+2 split for 4-slot teams). step7 and app.py require no changes — they are already team-size agnostic.

**Tech Stack:** Python 3.12, SQLite, pandas, scikit-learn, Streamlit

---

## File Map

| File | Change |
|------|--------|
| `step5_team_engine.py` | Add `TEAM_SIZE = 4`; replace 3 hardcoded-6 references; fix n_clusters |
| `step6_challenger_engine.py` | Add `TEAM_SIZE = 4`; replace 1 hardcoded-6 reference |
| `step7_prediction_engine.py` | No change |
| `app.py` | No change |

---

### Task 1: Update step5_team_engine.py

**Files:**
- Modify: `step5_team_engine.py`

- [ ] **Step 1: Add TEAM_SIZE constant and fix the pool-size warning**

Open `step5_team_engine.py`. After the imports block (after line 7 `from step8_audit_log import log_action`), add:

```python
TEAM_SIZE = 4
```

Then find:
```python
    if len(df) < 6:
        print(f"Warning: Only {len(df)} allowed {type_specialization}-type Pokémon found in {region}.")
```
Replace with:
```python
    if len(df) < TEAM_SIZE:
        print(f"Warning: Only {len(df)} allowed {type_specialization}-type Pokémon found in {region}.")
```

- [ ] **Step 2: Fix n_clusters — always use 2 for 4-slot teams**

Find:
```python
        n_clusters = 3 if len(df) >= 6 else 2
```
Replace with:
```python
        n_clusters = 2
```

- [ ] **Step 3: Fix target_size**

Find:
```python
        target_size = min(6, len(df))
```
Replace with:
```python
        target_size = min(TEAM_SIZE, len(df))
```

- [ ] **Step 4: Verify the file looks correct**

Run:
```powershell
python -c "
import ast, sys
with open('step5_team_engine.py') as f:
    src = f.read()
assert 'TEAM_SIZE = 4' in src, 'Missing TEAM_SIZE constant'
assert 'min(TEAM_SIZE' in src, 'target_size not updated'
assert 'n_clusters = 2' in src, 'n_clusters not fixed'
assert 'min(6' not in src, 'Stale hardcoded 6 found'
print('step5 checks pass')
"
```
Expected output: `step5 checks pass`

- [ ] **Step 5: Commit**

```bash
git add step5_team_engine.py
git commit -m "feat: reduce gym leader team size from 6 to 4 via TEAM_SIZE constant"
```

---

### Task 2: Update step6_challenger_engine.py

**Files:**
- Modify: `step6_challenger_engine.py`

- [ ] **Step 1: Add TEAM_SIZE constant**

Open `step6_challenger_engine.py`. After the imports block (after line 7 `from step8_audit_log import log_action`), add:

```python
TEAM_SIZE = 4
```

- [ ] **Step 2: Fix the selection loop**

Find:
```python
    for i in range(min(6, len(candidates_df))):
```
Replace with:
```python
    for i in range(min(TEAM_SIZE, len(candidates_df))):
```

- [ ] **Step 3: Verify the file looks correct**

Run:
```powershell
python -c "
with open('step6_challenger_engine.py') as f:
    src = f.read()
assert 'TEAM_SIZE = 4' in src, 'Missing TEAM_SIZE constant'
assert 'min(TEAM_SIZE' in src, 'loop not updated'
assert 'min(6' not in src, 'Stale hardcoded 6 found'
print('step6 checks pass')
"
```
Expected output: `step6 checks pass`

- [ ] **Step 4: Commit**

```bash
git add step6_challenger_engine.py
git commit -m "feat: reduce challenger team size from 6 to 4 via TEAM_SIZE constant"
```

---

### Task 3: End-to-End Verification

**Files:**
- Read: `step5_team_engine.py`, `step6_challenger_engine.py`

- [ ] **Step 1: Run a quick smoke test for Team Engine**

```powershell
python -c "
from step5_team_engine import generate_team
team = generate_team('Kanto', 'electric')
assert len(team) <= 4, f'Expected 4 pokemon, got {len(team)}'
print(f'Team Engine OK — {len(team)} pokemon generated')
print(team[['pokemon_name','type_1','type_2']].to_string(index=False))
"
```
Expected output: `Team Engine OK — 4 pokemon generated` followed by a 4-row table.

- [ ] **Step 2: Run a quick smoke test for Challenger Engine**

```powershell
python -c "
from step5_team_engine import generate_team
from step6_challenger_engine import select_challenger_team
gl_team = generate_team('Kanto', 'electric')
chall_team = select_challenger_team(gl_team.to_dict('records'), 'Johto')
assert len(chall_team) <= 4, f'Expected 4 pokemon, got {len(chall_team)}'
print(f'Challenger Engine OK — {len(chall_team)} pokemon generated')
print(chall_team[['pokemon_name','type_1','counter_score']].to_string(index=False))
"
```
Expected output: `Challenger Engine OK — 4 pokemon generated` followed by a 4-row table.

- [ ] **Step 3: Confirm Showdown export has 4 sets**

```powershell
python -c "
from step5_team_engine import generate_team
import sys
sys.path.insert(0, '.')
team = generate_team('Kanto', 'fire')

# Count sets by counting blank-line separators
# Each set ends with a blank line
from app import df_to_showdown
txt = df_to_showdown(team)
sets = [s for s in txt.strip().split('\n\n') if s.strip()]
assert len(sets) == len(team), f'Showdown set count mismatch: {len(sets)} vs {len(team)}'
print(f'Showdown export OK — {len(sets)} sets')
"
```
Expected output: `Showdown export OK — 4 sets`

- [ ] **Step 4: Commit verification note**

```bash
git add .
git commit -m "test: verify 4-pokemon team size end-to-end"
```
