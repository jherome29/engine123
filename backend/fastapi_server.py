"""
FastAPI bridge server — exposes Jherome's Python engines as the REST API
that Lloyd's Next.js frontend (localhost:3000) expects on port 3001.
"""

import os
import sys
import json
import sqlite3
import uuid
import math

# Ensure all relative DB paths in step* modules resolve correctly
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from typing import Optional, List
from fastapi import FastAPI, HTTPException, Header, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from step5_team_engine import generate_team
from step6_challenger_engine import select_challenger_team, load_gym_leader_team
from step7_prediction_engine import predict_battle, record_ground_truth

app = FastAPI(title="Pokémon Day II — Bridge API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pokeday2.db")

REGION_GEN = {
    "Kanto": 1, "Johto": 2, "Hoenn": 3, "Sinnoh": 4,
    "Unova": 5, "Kalos": 6, "Alola": 7, "Galar": 8, "Paldea": 9,
}

# ── Helpers ─────────────────────────────────────────────────────────────────

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def wrap(data):
    return {"success": True, "data": data}

def infer_role(row) -> str:
    atk = int(row["attack"] or 0)
    spa = int(row["special_attack"] or 0)
    df_ = int(row["defense"] or 0)
    spd = int(row["special_defense"] or 0)
    spe = int(row["speed"] or 0)
    hp  = int(row["hp"] or 0)

    if (df_ + spd + hp) >= 250 and max(atk, spa) < 100:
        return "Tank"
    if spe >= 90 and max(atk, spa) >= 100:
        return "Sweeper"
    if spe >= 80:
        return "Pivot"
    if max(atk, spa) >= 120:
        return "Wall-breaker"
    return "All-rounder"

def infer_speed_tier(speed: int) -> str:
    if speed >= 100:
        return "fast"
    if speed >= 70:
        return "mid"
    return "slow"

def row_to_pokemon(row, user_assigned: bool = False) -> dict:
    t2 = row["type_2"] if row["type_2"] and str(row["type_2"]).lower() not in ("none", "nan", "") else None
    speed = int(row["speed"] or 0)
    bst = (int(row["hp"] or 0) + int(row["attack"] or 0) + int(row["defense"] or 0) +
           int(row["special_attack"] or 0) + int(row["special_defense"] or 0) + speed)
    rs = str(row["restricted_status"] or 0)
    restricted = rs in ("1", "True", "true", "restricted")
    d = {
        "pokemon_id": int(row["pokemon_id"]),
        "pokeapi_id": int(row["pokemon_id"]),
        "name": str(row["pokemon_name"]),
        "type_1": str(row["type_1"]).capitalize(),
        "type_2": t2.capitalize() if t2 else None,
        "hp": int(row["hp"] or 0),
        "attack": int(row["attack"] or 0),
        "defense": int(row["defense"] or 0),
        "special_attack": int(row["special_attack"] or 0),
        "special_defense": int(row["special_defense"] or 0),
        "speed": speed,
        "total_base_stats": bst,
        "role_label": infer_role(row),
        "speed_tier": infer_speed_tier(speed),
        "weakness_count": 0,
        "resistance_count": 0,
        "is_assigned": 1 if user_assigned else 0,
        "native_region": str(row["native_region"]) if row["native_region"] else None,
        "restricted_status": "restricted" if restricted else "allowed",
    }
    if user_assigned:
        d["user_assigned"] = True
    return d

def parse_sil_score(metric_str: str) -> float:
    try:
        if metric_str and "Silhouette Score:" in metric_str:
            return float(metric_str.split(":")[1].strip())
    except Exception:
        pass
    return 0.75

# ── Auth stubs ───────────────────────────────────────────────────────────────

class AuthBody(BaseModel):
    username: str
    password: str
    section: Optional[str] = None

@app.post("/api/auth/register")
def auth_register(body: AuthBody):
    return wrap({"access_token": "demo_token", "username": body.username, "id": "1"})

@app.post("/api/auth/login")
def auth_login(body: AuthBody):
    return wrap({"access_token": "demo_token", "username": body.username, "id": "1"})

# ── Pokémon ──────────────────────────────────────────────────────────────────

@app.get("/api/pokemon")
def get_pokemon(
    role: Optional[str] = None,
    type: Optional[str] = None,
    is_assigned: Optional[int] = None,
):
    conn = db()
    query = "SELECT * FROM pokemon_data WHERE 1=1"
    params: list = []
    if type:
        query += " AND (LOWER(type_1)=LOWER(?) OR LOWER(type_2)=LOWER(?))"
        params += [type, type]
    rows = conn.execute(query, params).fetchall()
    conn.close()
    result = [row_to_pokemon(r) for r in rows]
    if role:
        result = [p for p in result if p["role_label"].lower() == role.lower()]
    return wrap(result)

@app.get("/api/pokemon/my-pool")
def get_my_pool():
    conn = db()
    rows = conn.execute("SELECT * FROM pokemon_data WHERE restricted_status=0 LIMIT 30").fetchall()
    conn.close()
    return wrap([row_to_pokemon(r, user_assigned=True) for r in rows])

@app.get("/api/pokemon/{name}")
def get_pokemon_by_name(name: str):
    conn = db()
    row = conn.execute(
        "SELECT * FROM pokemon_data WHERE LOWER(pokemon_name)=LOWER(?)", (name,)
    ).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Pokémon not found")
    return wrap(row_to_pokemon(row))

@app.post("/api/pokemon/assign")
def assign_pokemon(body: dict):
    return wrap(None)

@app.delete("/api/pokemon/assign")
def unassign_pokemon(body: dict):
    return wrap(None)

# ── Engine 1 ─────────────────────────────────────────────────────────────────

class Engine1Body(BaseModel):
    theme: str
    difficulty: str = "medium"
    region: Optional[str] = "Kanto"
    gym_leader_name: Optional[str] = "Unknown"
    section: Optional[str] = "3ISC"
    group_name: Optional[str] = "Team Engine"

@app.post("/api/engine1/generate")
def engine1_generate(body: Engine1Body):
    try:
        team_df = generate_team(
            region=body.region or "Kanto",
            type_specialization=body.theme,
            section=body.section or "3ISC",
            group_name=body.group_name or "Team Engine",
            gym_leader=body.gym_leader_name or "Unknown",
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    if team_df is None or len(team_df) == 0:
        raise HTTPException(status_code=422, detail="Not enough Pokémon found matching criteria.")

    # Fetch silhouette score from latest DB record
    conn = db()
    rec = conn.execute(
        "SELECT metric_used FROM team_engine_output ORDER BY timestamp DESC LIMIT 1"
    ).fetchone()
    conn.close()
    sil_score = parse_sil_score(rec["metric_used"] if rec else "")

    team_slots = []
    for i, (_, row) in enumerate(team_df.iterrows()):
        t2 = row.get("type_2")
        if not t2 or str(t2).lower() in ("none", "nan", ""):
            t2 = None
        bst = int(row.get("total_stats", 0))
        team_slots.append({
            "slot": i + 1,
            "role": infer_role(row),
            "name": str(row["pokemon_name"]),
            "type_1": str(row["type_1"]).capitalize(),
            "type_2": t2.capitalize() if t2 else None,
            "total_base_stats": bst,
            "usefulness_score": round(min(bst / 600.0, 1.0), 3),
            "reason": str(row.get("explanation", "")),
            "native_region": str(row.get("native_region", "")),
            "generation": REGION_GEN.get(str(row.get("native_region", "")), 1),
            "restricted_status": "allowed",
        })

    return wrap({
        "theme": body.theme,
        "difficulty": body.difficulty,
        "team": team_slots,
        "model_used": str(team_df["model_used"].iloc[0]),
        "metrics": {"silhouette_score": sil_score},
        "explanation": str(team_df["explanation"].iloc[0]),
    })

# ── Engine 2 ─────────────────────────────────────────────────────────────────

class Engine2Body(BaseModel):
    opponent_team: List[str]
    challenger_region: Optional[str] = "Johto"
    section: Optional[str] = "3ISC"
    group_name: Optional[str] = "Challenger Engine"

@app.post("/api/engine2/counter")
def engine2_counter(body: Engine2Body):
    try:
        result_df = select_challenger_team(
            gym_leader_team=body.opponent_team,
            challenger_region=body.challenger_region or "Johto",
            section=body.section or "3ISC",
            group_name=body.group_name or "Challenger Engine",
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    if result_df is None or len(result_df) == 0:
        raise HTTPException(status_code=422, detail="Could not generate counter team.")

    counter_slots = []
    for i, (_, row) in enumerate(result_df.iterrows()):
        t2 = row.get("type_2")
        if not t2 or str(t2).lower() in ("none", "nan", ""):
            t2 = None
        score = float(row.get("counter_score", 0))
        counter_slots.append({
            "rank": i + 1,
            "name": str(row["pokemon_name"]),
            "counter_score": round(score, 2),
            "score_breakdown": {"tcs": round(score, 2), "sas": 0, "rs": 0, "knn": 0, "dt": 0},
            "type_1": str(row["type_1"]).capitalize(),
            "type_2": t2.capitalize() if t2 else None,
            "reason": str(row.get("advantage_explanation", "")),
            "hp": int(row.get("hp", 0) or 0),
            "attack": int(row.get("attack", 0) or 0),
            "defense": int(row.get("defense", 0) or 0),
            "special_attack": int(row.get("special_attack", 0) or 0),
            "special_defense": int(row.get("special_defense", 0) or 0),
            "speed": int(row.get("speed", 0) or 0),
            "total_base_stats": int(row.get("total_stats", 0) or 0),
            "pokeapi_id": int(row.get("pokeapi_id", 0) or 0),
        })

    # Fetch opponent stats from DB
    opp_conn = db()
    opp_data = load_gym_leader_team(opp_conn, body.opponent_team)
    opp_conn.close()
    opponent_team_data = []
    for p in opp_data:
        t2 = p.get("type_2")
        if not t2 or str(t2).lower() in ("none", "nan", ""): t2 = None
        opponent_team_data.append({
            "name": str(p.get("pokemon_name", "")),
            "type_1": str(p.get("type_1", "")).capitalize(),
            "type_2": t2.capitalize() if t2 else None,
            "hp": int(p.get("hp", 0) or 0),
            "attack": int(p.get("attack", 0) or 0),
            "defense": int(p.get("defense", 0) or 0),
            "special_attack": int(p.get("special_attack", 0) or 0),
            "special_defense": int(p.get("special_defense", 0) or 0),
            "speed": int(p.get("speed", 0) or 0),
            "total_base_stats": int((p.get("hp",0) or 0) + (p.get("attack",0) or 0) + (p.get("defense",0) or 0) + (p.get("special_attack",0) or 0) + (p.get("special_defense",0) or 0) + (p.get("speed",0) or 0)),
            "pokeapi_id": int(p.get("pokeapi_id", 0) or 0),
        })

    return wrap({
        "opponent_team": body.opponent_team,
        "opponent_team_data": opponent_team_data,
        "recommended_team": counter_slots,
        "model_used": str(result_df["model_used"].iloc[0]),
        "matchup_table": {},
    })

class Engine2DataBody(BaseModel):
    opponent_team_data: list  # list of dicts from CSV
    challenger_region: Optional[str] = "Johto"
    section: Optional[str] = "3ISC"
    group_name: Optional[str] = "Challenger Engine"
    rival_name: Optional[str] = None

@app.post("/api/engine2/counter-from-data")
def engine2_counter_from_data(body: Engine2DataBody):
    if not body.opponent_team_data:
        raise HTTPException(status_code=422, detail="No opponent team data provided.")
    INT_COLS = ['hp','attack','defense','special_attack','special_defense','speed']
    normalized = []
    for row in body.opponent_team_data:
        r = dict(row)
        for col in INT_COLS:
            try: r[col] = int(float(r.get(col, 0) or 0))
            except (ValueError, TypeError): r[col] = 0
        normalized.append(r)
    group = body.group_name or (f"vs {body.rival_name}" if body.rival_name else "Challenger Engine")
    try:
        result_df = select_challenger_team(
            gym_leader_team=normalized,
            challenger_region=body.challenger_region or "Johto",
            section=body.section or "3ISC",
            group_name=group,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    if result_df is None or len(result_df) == 0:
        raise HTTPException(status_code=422, detail="Could not generate counter team.")

    counter_slots = []
    for i, (_, row) in enumerate(result_df.iterrows()):
        t2 = row.get("type_2")
        if not t2 or str(t2).lower() in ("none", "nan", ""):
            t2 = None
        score = float(row.get("counter_score", 0))
        counter_slots.append({
            "rank": i + 1,
            "name": str(row["pokemon_name"]),
            "counter_score": round(score, 2),
            "score_breakdown": {"tcs": round(score, 2), "sas": 0, "rs": 0, "knn": 0, "dt": 0},
            "type_1": str(row["type_1"]).capitalize(),
            "type_2": t2.capitalize() if t2 else None,
            "reason": str(row.get("advantage_explanation", "")),
            "native_region": str(row.get("native_region", "")),
            "hp": int(row.get("hp", 0) or 0),
            "attack": int(row.get("attack", 0) or 0),
            "defense": int(row.get("defense", 0) or 0),
            "special_attack": int(row.get("special_attack", 0) or 0),
            "special_defense": int(row.get("special_defense", 0) or 0),
            "speed": int(row.get("speed", 0) or 0),
            "total_base_stats": int(row.get("total_stats", 0) or 0),
            "pokeapi_id": int(row.get("pokeapi_id", 0) or 0),
        })

    # Build opponent team data from CSV rows
    opponent_team_data = []
    for d in normalized:
        t2 = d.get("type_2")
        if not t2 or str(t2).lower() in ("none", "nan", ""): t2 = None
        opponent_team_data.append({
            "name": str(d.get("pokemon_name", "")),
            "type_1": str(d.get("type_1", "")).capitalize(),
            "type_2": t2.capitalize() if t2 else None,
            "hp": int(d.get("hp", 0) or 0),
            "attack": int(d.get("attack", 0) or 0),
            "defense": int(d.get("defense", 0) or 0),
            "special_attack": int(d.get("special_attack", 0) or 0),
            "special_defense": int(d.get("special_defense", 0) or 0),
            "speed": int(d.get("speed", 0) or 0),
            "total_base_stats": int(d.get("hp",0) or 0) + int(d.get("attack",0) or 0) + int(d.get("defense",0) or 0) + int(d.get("special_attack",0) or 0) + int(d.get("special_defense",0) or 0) + int(d.get("speed",0) or 0),
        })

    return wrap({
        "opponent_team": [d.get("pokemon_name", "") for d in body.opponent_team_data],
        "opponent_team_data": opponent_team_data,
        "recommended_team": counter_slots,
        "model_used": str(result_df["model_used"].iloc[0]),
        "matchup_table": {},
    })

@app.get("/api/engine2/metrics")
def engine2_metrics():
    conn = db()
    total = conn.execute("SELECT COUNT(*) FROM challenger_selection_output").fetchone()[0]
    conn.close()
    return wrap({"total": total, "wins": 0, "rate": 0.0, "rate_pct": "0.0%"})

# ── Engine 3 ─────────────────────────────────────────────────────────────────

class Engine3PredictBody(BaseModel):
    match_id: Optional[str] = None
    battler_a: str
    battler_b: str
    team_a: List[str]
    team_b: List[str]

class Engine3ResultBody(BaseModel):
    match_id: str
    actual_winner: str
    replay_link: Optional[str] = None
    screenshot_link: Optional[str] = None
    final_score: Optional[str] = None

@app.post("/api/engine3/predict")
def engine3_predict(body: Engine3PredictBody):
    match_id = body.match_id or f"match_{uuid.uuid4().hex[:8]}"
    try:
        result = predict_battle(
            match_id=match_id,
            gym_leader=body.battler_a,
            challenger=body.battler_b,
            gl_team_names=body.team_a,
            chall_team_names=body.team_b,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    if result is None:
        raise HTTPException(status_code=422, detail="Could not load one or both teams.")

    winner, confidence, reason = result
    return wrap({
        "match_id": match_id,
        "battler_a": body.battler_a,
        "battler_b": body.battler_b,
        "predicted_winner": winner,
        "confidence": round(confidence, 2),
        "reason": reason,
        "model_votes": {"rule_based": winner},
    })

@app.post("/api/engine3/result")
def engine3_result(body: Engine3ResultBody):
    try:
        record_ground_truth(
            match_id=body.match_id,
            actual_winner=body.actual_winner,
            final_score=body.final_score or "2-0",
            replay_link=body.replay_link or "",
            photo_link=body.screenshot_link or "",
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    return wrap(None)

@app.get("/api/engine3/history")
def engine3_history():
    conn = db()
    rows = conn.execute("""
        SELECT
            p.match_id,
            p.gym_leader    AS battler_a,
            p.challenger    AS battler_b,
            p.gym_leader_team  AS team_a_raw,
            p.challenger_team  AS team_b_raw,
            p.predicted_winner,
            p.confidence_score,
            p.timestamp_before_battle AS predicted_at,
            g.actual_winner,
            g.correct_prediction,
            g.replay_link,
            g.screenshot_or_photo_link AS screenshot_link,
            g.final_score,
            g.timestamp_after_battle AS result_at
        FROM prediction p
        LEFT JOIN ground_truth g ON p.match_id = g.match_id
        ORDER BY p.timestamp_before_battle DESC
    """).fetchall()
    conn.close()

    history = []
    for r in rows:
        def names(raw):
            try:
                team = json.loads(raw or "[]")
                if isinstance(team, list):
                    return [p.get("pokemon_name", "") for p in team if isinstance(p, dict)]
            except Exception:
                pass
            return []

        history.append({
            "match_id": r["match_id"],
            "battler_a": r["battler_a"],
            "battler_b": r["battler_b"],
            "team_a": names(r["team_a_raw"]),
            "team_b": names(r["team_b_raw"]),
            "predicted_winner": r["predicted_winner"],
            "confidence_score": float(r["confidence_score"] or 0),
            "actual_winner": r["actual_winner"],
            "correct_prediction": int(r["correct_prediction"]) if r["correct_prediction"] is not None else None,
            "replay_link": r["replay_link"],
            "screenshot_link": r["screenshot_link"],
            "final_score": r["final_score"],
            "predicted_at": str(r["predicted_at"] or ""),
            "result_at": str(r["result_at"]) if r["result_at"] else None,
        })

    return wrap(history)

@app.get("/api/engine3/accuracy")
def engine3_accuracy():
    conn = db()
    rows = conn.execute("""
        SELECT g.correct_prediction, p.predicted_winner, p.challenger
        FROM ground_truth g
        JOIN prediction p ON g.match_id = p.match_id
    """).fetchall()
    conn.close()

    total = len(rows)
    if total == 0:
        return wrap({
            "accuracy": 0.0, "precision": 0.0, "recall": 0.0, "f1": 0.0,
            "brier_score": 0.0, "log_loss": 0.0,
            "confusion_matrix": {"tp": 0, "fp": 0, "tn": 0, "fn": 0},
            "total_battles": 0, "correct_predictions": 0,
        })

    correct = sum(1 for r in rows if r["correct_prediction"])
    # Challenger = positive class
    tp = sum(1 for r in rows if r["predicted_winner"].lower() == r["challenger"].lower() and r["correct_prediction"])
    fp = sum(1 for r in rows if r["predicted_winner"].lower() == r["challenger"].lower() and not r["correct_prediction"])
    tn = sum(1 for r in rows if r["predicted_winner"].lower() != r["challenger"].lower() and r["correct_prediction"])
    fn = sum(1 for r in rows if r["predicted_winner"].lower() != r["challenger"].lower() and not r["correct_prediction"])

    accuracy = correct / total
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

    return wrap({
        "accuracy": round(accuracy, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "brier_score": 0.0,
        "log_loss": 0.0,
        "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "total_battles": total,
        "correct_predictions": correct,
    })

# ── Audit log ────────────────────────────────────────────────────────────────

@app.get("/api/audit")
def get_audit(limit: int = Query(50)):
    conn = db()
    rows = conn.execute(
        "SELECT * FROM audit_log ORDER BY timestamp DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return wrap([
        {
            "audit_id": r["audit_id"],
            "user_or_group": r["user_or_operator"],
            "action_done": r["action_done"],
            "affected_table": r["affected_record"],
            "affected_record": r["affected_record"],
            "new_value": r["new_value"] or "",
            "timestamp": str(r["timestamp"]),
        }
        for r in rows
    ])


_TOP_ABILITIES = {
    "Intimidate","Levitate","Magic Guard","Regenerator","Huge Power","Speed Boost","Protean",
    "Libero","Shadow Tag","Arena Trap","Multiscale","Adaptability","Tough Claws","Prankster",
    "Serene Grace","Beast Boost","Protosynthesis","Quark Drive","Sword Of Ruin","Beads Of Ruin",
    "Vessel Of Ruin","Tablets Of Ruin","Unaware","Guts","Poison Heal","Mold Breaker","Moxie",
    "Drizzle","Drought","Sand Stream","Snow Warning","Static","Flame Body","Iron Barbs",
    "Rough Skin","Water Absorb","Volt Absorb","Flash Fire","Sap Sipper"
}
_TOP_MOVES = {
    "Earthquake","Close Combat","Ice Beam","Thunderbolt","Flamethrower","Surf","Scald",
    "Knock Off","U Turn","Volt Switch","Stealth Rock","Defog","Roost","Recover","Spikes",
    "Toxic Spikes","Toxic","Thunder Wave","Will O Wisp","Brave Bird","Flare Blitz",
    "Hydro Pump","Draco Meteor","Leaf Storm","Overheat","Stone Edge","Sludge Bomb",
    "Sludge Wave","Shadow Ball","Dark Pulse","Moonblast","Play Rough","Iron Head",
    "Flash Cannon","Aura Sphere","Focus Blast","Psychic","Psyshock","Dragon Dance",
    "Swords Dance","Nasty Plot","Calm Mind","Bulk Up","Agility","Protect","Substitute",
    "Taunt","Encore","Trick","Leech Seed","Rapid Spin","Sucker Punch","Mach Punch",
    "Bullet Punch","Aqua Jet","Extreme Speed","Fake Out","First Impression","Ice Shard",
    "Shadow Sneak","Flip Turn","Parting Shot"
}
_BANNED_MOVES = {
    "Horn Drill","Guillotine","Fissure","Sheer Cold","Double Team","Minimize",
    "Swagger","Baton Pass","Last Respects","Shed Tail"
}

def _showdown_entry(row) -> str:
    name = str(row["pokemon_name"]).title()
    atk = int(row["attack"] or 0); spa = int(row["special_attack"] or 0)
    dfn = int(row["defense"] or 0); spd = int(row["special_defense"] or 0)
    spe = int(row["speed"] or 0);  hp  = int(row["hp"] or 0)

    abilities_raw = str(row["abilities"] or "")
    ability = ""
    if abilities_raw and abilities_raw.lower() not in ("nan","none",""):
        alist = [a.strip().title().replace("-"," ") for a in abilities_raw.split(",") if a.strip()]
        best  = [a for a in alist if a in _TOP_ABILITIES]
        ability = best[0] if best else (alist[0] if alist else "")

    if spe >= 95:
        evs, nature = ("252 Atk / 4 SpD / 252 Spe","Jolly") if atk > spa else ("252 SpA / 4 SpD / 252 Spe","Timid")
    elif dfn >= 110 or spd >= 110 or hp >= 110:
        if dfn > spd:
            evs, nature = "252 HP / 252 Def / 4 SpD", "Impish" if atk > spa else "Bold"
        else:
            evs, nature = "252 HP / 4 Def / 252 SpD", "Careful" if atk > spa else "Calm"
    elif atk >= 110 or spa >= 110:
        evs, nature = ("252 HP / 252 Atk / 4 SpD","Adamant") if atk > spa else ("252 HP / 252 SpA / 4 SpD","Modest")
    else:
        evs, nature = ("252 HP / 252 Atk / 4 Spe","Adamant") if atk > spa else ("252 HP / 252 SpA / 4 Spe","Modest")

    nl = name.lower()
    if "pikachu" in nl:           item = "Light Ball"
    elif "marowak" in nl:         item = "Thick Club"
    elif "ditto" in nl:           item = "Choice Scarf"
    elif any(x in nl for x in ("chansey","porygon2","dusclops")): item = "Eviolite"
    elif spe >= 95:
        item = ("Choice Band" if spe >= 105 else "Life Orb") if atk > spa else ("Choice Specs" if spe >= 105 else "Life Orb")
    elif dfn >= 110 or spd >= 110 or hp >= 110:
        item = "Rocky Helmet" if dfn > spd else "Heavy-Duty Boots"
    elif atk >= 110 or spa >= 110:
        item = ("Assault Vest" if spd >= 80 else "Choice Band") if atk > spa else ("Assault Vest" if spd >= 80 else "Choice Specs")
    else:
        item = "Leftovers"

    moves_raw = str(row["moves"] or "")
    move_lines = []
    if moves_raw and moves_raw.lower() not in ("nan","none",""):
        mlist = [m.strip().title().replace("-"," ") for m in moves_raw.split(",") if m.strip()]
        mlist = [m for m in mlist if m not in _BANNED_MOVES]
        best  = [m for m in mlist if m in _TOP_MOVES]
        rest  = [m for m in mlist if m not in best]
        needed = max(0, 4 - len(best))
        selected = (best[:4] + rest[-needed:])[:4]
        move_lines = [f"- {m}" for m in selected]

    lines = [f"{name} @ {item}"]
    if ability:
        lines.append(f"Ability: {ability}")
    lines.append(f"EVs: {evs}")
    lines.append(f"{nature} Nature")
    lines.extend(move_lines)
    lines.append("")
    return "\n".join(lines)

class ShowdownBody(BaseModel):
    names: list

@app.post("/api/showdown-export")
def showdown_export(body: ShowdownBody):
    if not body.names:
        raise HTTPException(status_code=422, detail="No names provided")
    conn = db()
    entries = []
    for name in body.names:
        row = conn.execute(
            "SELECT * FROM pokemon_data WHERE LOWER(pokemon_name)=LOWER(?)", (str(name),)
        ).fetchone()
        if row:
            entries.append(_showdown_entry(row))
    conn.close()
    return wrap("\n".join(entries).strip())


if __name__ == "__main__":
    import uvicorn
    print("Starting bridge API on http://localhost:3001")
    uvicorn.run("fastapi_server:app", host="0.0.0.0", port=3001, reload=False)
