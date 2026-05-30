# Pokemon Day II — Data Mining Project

UST 3ISC Data Mining — Pokémon Day II battle simulation system.

Three ML-powered engines: gym team builder, counter-pick selector, battle predictor.

---

## Project Structure

```
POKEMONDAY/
├── frontend/     Next.js 14 app (port 3000)
├── backend/      FastAPI + Python engines + SQLite DB (port 3001)
└── screenshots/  UI screenshots
```

---

## Prerequisites

| Tool | Version | Check |
|------|---------|-------|
| Node.js | 18+ | `node -v` |
| Python | 3.10+ | `python --version` |
| pip | any | `pip --version` |

---

## Setup

### Backend

```bash
cd backend
pip install fastapi uvicorn pandas numpy scikit-learn
```

### Frontend

```bash
cd frontend
npm install --legacy-peer-deps
```

---

## Running

Open **two terminals**.

**Terminal 1 — Backend (port 3001)**
```bash
cd backend
python fastapi_server.py
```
Wait for: `Uvicorn running on http://0.0.0.0:3001`

**Terminal 2 — Frontend (port 3000)**
```bash
cd frontend
npm run dev
```
Wait for: `Ready in Xms`

Open **http://localhost:3000**

Login with any username and password (auth stub — accepts everything).

---

## Verify Both Running

- Backend API docs: http://localhost:3001/docs
- Frontend app: http://localhost:3000

---

## Engine Overview

### Engine 1 — Gym Team Builder
Builds a 4-Pokémon gym leader team using K-Means clustering.
- Select region, type theme, gym leader name
- Returns team with roles (Tank, Sweeper, All-Rounder, Pivot)
- Silhouette score shows cluster quality (closer to 1.0 = better separation)

### Engine 2 — Counter Pick
Finds optimal 4 counter-picks against an opponent team.
- Input: opponent team via name search OR CSV upload OR paste (Showdown format supported)
- Scores candidates on type effectiveness, stat advantage, speed, team synergy
- Deterministic — same input always returns same best team
- Downloads/copies result as Pokémon Showdown export format

### Engine 3 — Battle Predictor
Predicts battle winner between two 4-Pokémon teams.
- Auto-fills from Engine 2 counter result via "Load Counter Team"
- Scoring: stat difference + type weakness count
- Record actual result after battle to build accuracy history

---

## Workflow

```
Engine 1 (build our gym team)
    ↓
Engine 2 (upload opponent CSV or paste names → get counter picks)
    ↓  [PREDICT OUTCOME button]
Engine 3 (auto-predicts — counter picks as Team A, opponent as Team B)
```

---

## Database

SQLite at `backend/pokeday2.db`

Key tables:
- `pokemon_data` — full Pokédex with stats, types, region
- `team_engine_output` — Engine 1 history
- `challenger_selection_output` — Engine 2 history
- `prediction` — Engine 3 predictions
- `ground_truth` — recorded actual battle results

---

## Regions Available

Kanto, Johto, Hoenn, Sinnoh, Unova, Kalos, Alola, Galar, Paldea

---

## Common Issues

**`'next' is not recognized`**
```bash
cd frontend && npm install --legacy-peer-deps
```

**FastAPI `ModuleNotFoundError`**
```bash
cd backend && pip install fastapi uvicorn pandas numpy scikit-learn
```

**Port already in use**
```bash
# Kill port 3001
netstat -ano | findstr :3001
taskkill /PID <pid> /F
```

**Pokémon not found in counter pick**
The name must match the database exactly (lowercase, hyphens for spaces e.g. `mr-mime`).
