import sqlite3
import numpy as np
import pandas as pd
import argparse
import json
import ast
from step8_audit_log import log_action

TEAM_SIZE = 4

TYPE_CHART = {
    'normal':   {'weak': ['fighting'], 'resist': [], 'immune': ['ghost']},
    'fire':     {'weak': ['water', 'ground', 'rock'], 'resist': ['fire', 'grass', 'ice', 'bug', 'steel', 'fairy'], 'immune': []},
    'water':    {'weak': ['electric', 'grass'], 'resist': ['fire', 'water', 'ice', 'steel'], 'immune': []},
    'electric': {'weak': ['ground'], 'resist': ['electric', 'flying', 'steel'], 'immune': []},
    'grass':    {'weak': ['fire', 'ice', 'poison', 'flying', 'bug'], 'resist': ['water', 'electric', 'grass', 'ground'], 'immune': []},
    'ice':      {'weak': ['fire', 'fighting', 'rock', 'steel'], 'resist': ['ice'], 'immune': []},
    'fighting': {'weak': ['flying', 'psychic', 'fairy'], 'resist': ['bug', 'rock', 'dark'], 'immune': []},
    'poison':   {'weak': ['ground', 'psychic'], 'resist': ['grass', 'fighting', 'poison', 'bug', 'fairy'], 'immune': []},
    'ground':   {'weak': ['water', 'grass', 'ice'], 'resist': ['poison', 'rock'], 'immune': ['electric']},
    'flying':   {'weak': ['electric', 'ice', 'rock'], 'resist': ['grass', 'fighting', 'bug'], 'immune': ['ground']},
    'psychic':  {'weak': ['bug', 'ghost', 'dark'], 'resist': ['fighting', 'psychic'], 'immune': []},
    'bug':      {'weak': ['fire', 'flying', 'rock'], 'resist': ['grass', 'fighting', 'ground'], 'immune': []},
    'rock':     {'weak': ['water', 'grass', 'fighting', 'ground', 'steel'], 'resist': ['normal', 'fire', 'poison', 'flying'], 'immune': []},
    'ghost':    {'weak': ['ghost', 'dark'], 'resist': ['poison', 'bug'], 'immune': ['normal', 'fighting']},
    'dragon':   {'weak': ['ice', 'dragon', 'fairy'], 'resist': ['fire', 'water', 'electric', 'grass'], 'immune': []},
    'dark':     {'weak': ['fighting', 'bug', 'fairy'], 'resist': ['ghost', 'dark'], 'immune': ['psychic']},
    'steel':    {'weak': ['fire', 'fighting', 'ground'], 'resist': ['normal', 'grass', 'ice', 'flying', 'psychic', 'bug', 'rock', 'dragon', 'steel', 'fairy'], 'immune': ['poison']},
    'fairy':    {'weak': ['poison', 'steel'], 'resist': ['fighting', 'bug', 'dark'], 'immune': ['dragon']}
}

# ── Ability-based immunity overrides ────────────────────────────────────────
ABILITY_IMMUNITIES = {
    'levitate':      ['ground'],
    'flash-fire':    ['fire'],
    'water-absorb':  ['water'],
    'storm-drain':   ['water'],
    'volt-absorb':   ['electric'],
    'motor-drive':   ['electric'],
    'sap-sipper':    ['grass'],
    'lightning-rod': ['electric'],
    'earth-eater':   ['ground'],
    'wind-rider':    ['flying'],
    'well-baked-body': ['fire'],
}

# ── Move → type mapping (common competitive moves) ──────────────────────────
MOVE_TYPES = {
    # Physical
    'earthquake': 'ground', 'stone-edge': 'rock', 'iron-head': 'steel',
    'play-rough': 'fairy', 'x-scissor': 'bug', 'crunch': 'dark',
    'close-combat': 'fighting', 'superpower': 'fighting', 'brick-break': 'fighting',
    'ice-punch': 'ice', 'thunder-punch': 'electric', 'fire-punch': 'fire',
    'aqua-tail': 'water', 'waterfall': 'water', 'zen-headbutt': 'psychic',
    'outrage': 'dragon', 'dragon-claw': 'dragon', 'aerial-ace': 'flying',
    'poison-jab': 'poison', 'u-turn': 'bug', 'bullet-punch': 'steel',
    'extreme-speed': 'normal', 'aqua-jet': 'water', 'quick-attack': 'normal',
    'sucker-punch': 'dark', 'mach-punch': 'fighting', 'ice-shard': 'ice',
    'cross-chop': 'fighting', 'body-slam': 'normal', 'return': 'normal',
    'double-edge': 'normal', 'headbutt': 'normal', 'slash': 'normal',
    'wing-attack': 'flying', 'brave-bird': 'flying', 'acrobatics': 'flying',
    'rock-slide': 'rock', 'rock-blast': 'rock', 'rollout': 'rock',
    'dig': 'ground', 'drill-run': 'ground', 'stomping-tantrum': 'ground',
    'leech-life': 'bug', 'megahorn': 'bug', 'smart-strike': 'steel',
    'shadow-claw': 'ghost', 'shadow-sneak': 'ghost',
    'psycho-cut': 'psychic', 'throat-chop': 'dark', 'knock-off': 'dark',
    'poison-sting': 'poison', 'gunk-shot': 'poison',
    'fire-fang': 'fire', 'ice-fang': 'ice', 'thunder-fang': 'electric',
    'dragon-rush': 'dragon', 'outrage': 'dragon',
    # Special
    'flamethrower': 'fire', 'fire-blast': 'fire', 'heat-wave': 'fire',
    'focus-blast': 'fighting', 'aura-sphere': 'fighting', 'vacuum-wave': 'fighting',
    'shadow-ball': 'ghost', 'hex': 'ghost',
    'ice-beam': 'ice', 'blizzard': 'ice', 'freeze-dry': 'ice',
    'thunderbolt': 'electric', 'thunder': 'electric', 'charge-beam': 'electric',
    'surf': 'water', 'hydro-pump': 'water', 'scald': 'water', 'water-pulse': 'water',
    'psychic': 'psychic', 'psyshock': 'psychic', 'stored-power': 'psychic',
    'energy-ball': 'grass', 'leaf-storm': 'grass', 'giga-drain': 'grass',
    'sludge-bomb': 'poison', 'sludge-wave': 'poison', 'venoshock': 'poison',
    'dark-pulse': 'dark', 'foul-play': 'dark', 'night-daze': 'dark',
    'bug-buzz': 'bug', 'signal-beam': 'bug',
    'air-slash': 'flying', 'hurricane': 'flying',
    'dragon-pulse': 'dragon', 'draco-meteor': 'dragon',
    'moonblast': 'fairy', 'dazzling-gleam': 'fairy', 'charm': 'fairy',
    'flash-cannon': 'steel', 'mirror-shot': 'steel',
    'earth-power': 'ground', 'mud-bomb': 'ground',
    'power-gem': 'rock', 'ancient-power': 'rock',
    'thunderbolt': 'electric', 'discharge': 'electric',
}

# ── Move → category ──────────────────────────────────────────────────────────
MOVE_CATEGORY = {
    # Physical
    'earthquake': 'physical', 'stone-edge': 'physical', 'iron-head': 'physical',
    'play-rough': 'physical', 'x-scissor': 'physical', 'crunch': 'physical',
    'close-combat': 'physical', 'superpower': 'physical', 'brick-break': 'physical',
    'ice-punch': 'physical', 'thunder-punch': 'physical', 'fire-punch': 'physical',
    'aqua-tail': 'physical', 'waterfall': 'physical', 'zen-headbutt': 'physical',
    'outrage': 'physical', 'dragon-claw': 'physical', 'aerial-ace': 'physical',
    'poison-jab': 'physical', 'u-turn': 'physical', 'bullet-punch': 'physical',
    'extreme-speed': 'physical', 'aqua-jet': 'physical', 'quick-attack': 'physical',
    'sucker-punch': 'physical', 'mach-punch': 'physical', 'ice-shard': 'physical',
    'cross-chop': 'physical', 'body-slam': 'physical', 'return': 'physical',
    'double-edge': 'physical', 'headbutt': 'physical', 'slash': 'physical',
    'wing-attack': 'physical', 'brave-bird': 'physical', 'acrobatics': 'physical',
    'rock-slide': 'physical', 'rock-blast': 'physical', 'rollout': 'physical',
    'dig': 'physical', 'drill-run': 'physical', 'stomping-tantrum': 'physical',
    'leech-life': 'physical', 'megahorn': 'physical', 'smart-strike': 'physical',
    'shadow-claw': 'physical', 'shadow-sneak': 'physical',
    'psycho-cut': 'physical', 'throat-chop': 'physical', 'knock-off': 'physical',
    'poison-sting': 'physical', 'gunk-shot': 'physical',
    'fire-fang': 'physical', 'ice-fang': 'physical', 'thunder-fang': 'physical',
    'dragon-rush': 'physical',
    # Special
    'flamethrower': 'special', 'fire-blast': 'special', 'heat-wave': 'special',
    'focus-blast': 'special', 'aura-sphere': 'special', 'vacuum-wave': 'special',
    'shadow-ball': 'special', 'hex': 'special',
    'ice-beam': 'special', 'blizzard': 'special', 'freeze-dry': 'special',
    'thunderbolt': 'special', 'thunder': 'special', 'charge-beam': 'special',
    'surf': 'special', 'hydro-pump': 'special', 'scald': 'special', 'water-pulse': 'special',
    'psychic': 'special', 'psyshock': 'special', 'stored-power': 'special',
    'energy-ball': 'special', 'leaf-storm': 'special', 'giga-drain': 'special',
    'sludge-bomb': 'special', 'sludge-wave': 'special', 'venoshock': 'special',
    'dark-pulse': 'special', 'foul-play': 'special', 'night-daze': 'special',
    'bug-buzz': 'special', 'signal-beam': 'special',
    'air-slash': 'special', 'hurricane': 'special',
    'dragon-pulse': 'special', 'draco-meteor': 'special',
    'moonblast': 'special', 'dazzling-gleam': 'special',
    'flash-cannon': 'special', 'mirror-shot': 'special',
    'earth-power': 'special', 'mud-bomb': 'special',
    'power-gem': 'special', 'ancient-power': 'special',
    'discharge': 'special',
}

# Priority moves — useful even on slow mons
PRIORITY_MOVES = {
    'extreme-speed', 'aqua-jet', 'quick-attack', 'bullet-punch',
    'sucker-punch', 'mach-punch', 'ice-shard', 'vacuum-wave',
    'shadow-sneak', 'water-shuriken',
}

# ── Helper functions ─────────────────────────────────────────────────────────

def parse_abilities(raw):
    """Parse comma-separated ability string to list of lowercase hyphenated names."""
    if not raw or str(raw).lower() in ('none', 'nan', ''):
        return []
    return [a.strip().lower().replace(' ', '-') for a in str(raw).split(',') if a.strip()]

def parse_moves(raw):
    """Parse comma-separated move string to list of lowercase names."""
    if not raw or str(raw).lower() in ('none', 'nan', ''):
        return []
    return [m.strip().lower() for m in str(raw).split(',') if m.strip()]

def get_multiplier(attack_type, defend_types, defender_abilities=None):
    """
    Type effectiveness multiplier. Optionally checks defender's abilities for immunities.
    defender_abilities: list of parsed ability names (from parse_abilities)
    """
    # Ability-based immunity check first
    if defender_abilities:
        for ab in defender_abilities:
            immune_types = ABILITY_IMMUNITIES.get(ab, [])
            if attack_type in immune_types:
                return 0.0

    multiplier = 1.0
    for d_type in defend_types:
        if not d_type or pd.isna(d_type):
            continue
        d_chart = TYPE_CHART.get(d_type, {})
        if attack_type in d_chart.get('weak', []):
            multiplier *= 2.0
        elif attack_type in d_chart.get('resist', []):
            multiplier *= 0.5
        elif attack_type in d_chart.get('immune', []):
            multiplier *= 0.0
    return multiplier

def bulk_score(p):
    """HP × (Def + SpDef) / 100 — measures survivability better than flat BST."""
    hp  = int(p.get('hp', 0) or 0)
    df  = int(p.get('defense', 0) or 0)
    spd = int(p.get('special_defense', 0) or 0)
    return (hp * (df + spd)) / 100.0

def offense_score(p):
    """Peak offensive stat — whichever is higher."""
    return max(int(p.get('attack', 0) or 0), int(p.get('special_attack', 0) or 0))

def best_move_score(cand_moves, cand_types, cand_is_physical, gl_types, cand_abilities):
    """
    Find the best move coverage score against gl_types.
    Applies: category alignment (phys/spec), STAB (1.5x), ability-based immunities.
    Returns (best_mult_with_stab, has_priority).
    """
    best = 0.0
    has_priority = any(m in PRIORITY_MOVES for m in cand_moves)

    for move in cand_moves:
        mtype = MOVE_TYPES.get(move)
        if not mtype:
            continue
        mcat = MOVE_CATEGORY.get(move, 'special')
        # Category must align with candidate's stronger offensive stat
        if cand_is_physical and mcat == 'special':
            continue
        if not cand_is_physical and mcat == 'physical':
            continue
        mult = get_multiplier(mtype, gl_types)  # no ability check on attacker
        stab = 1.5 if mtype in cand_types else 1.0
        effective = mult * stab
        if effective > best:
            best = effective

    return best, has_priority


def load_gym_leader_team(conn, gym_leader_team_names=None):
    if gym_leader_team_names:
        names_tuple = tuple([n.lower() for n in gym_leader_team_names])
        placeholders = ','.join(['?'] * len(names_tuple))
        query = f"SELECT * FROM pokemon_data WHERE pokemon_name IN ({placeholders})"
        df = pd.read_sql_query(query, conn, params=names_tuple)
        return df.to_dict('records')
    else:
        cursor = conn.cursor()
        cursor.execute("SELECT generated_team FROM team_engine_output ORDER BY timestamp DESC LIMIT 1")
        row = cursor.fetchone()
        if row:
            return json.loads(row[0])
    return []


def select_challenger_team(gym_leader_team, challenger_region, section="3ISC", group_name="Challenger Engine"):
    conn = sqlite3.connect('pokeday2.db')

    # Load GL team
    if isinstance(gym_leader_team, list) and len(gym_leader_team) > 0:
        if isinstance(gym_leader_team[0], dict):
            gl_team_data = gym_leader_team
        elif isinstance(gym_leader_team[0], str):
            gl_team_data = load_gym_leader_team(conn, gym_leader_team)
        else:
            gl_team_data = load_gym_leader_team(conn)
    elif isinstance(gym_leader_team, str):
        try:
            gl_team_data = ast.literal_eval(gym_leader_team)
        except Exception:
            gl_team_data = load_gym_leader_team(conn)
    else:
        gl_team_data = load_gym_leader_team(conn)

    if not gl_team_data:
        print("Could not load Gym Leader team.")
        return

    # Candidate pool
    query = f"""
        SELECT * FROM pokemon_data
        WHERE native_region = '{challenger_region}'
          AND restricted_status = 0
    """
    candidates_df = pd.read_sql_query(query, conn)

    # ── Scoring ──────────────────────────────────────────────────────────────
    scores = []
    explanations = []

    for idx, candidate in candidates_df.iterrows():
        cand_score = 0
        cand_types = [t.lower() for t in [candidate['type_1'], candidate.get('type_2')]
                      if t and not pd.isna(t)]
        cand_speed     = int(candidate['speed'] or 0)
        cand_is_phys   = int(candidate['attack'] or 0) > int(candidate['special_attack'] or 0)
        cand_abilities = parse_abilities(candidate.get('abilities', ''))
        cand_moves     = parse_moves(candidate.get('moves', ''))
        cand_bulk      = bulk_score(candidate)
        cand_off       = offense_score(candidate)

        explanation_parts = []

        for gl_poke in gl_team_data:
            gl_types = [t.lower() for t in [gl_poke.get('type_1'), gl_poke.get('type_2')]
                        if t and not pd.isna(t)]
            gl_speed   = int(gl_poke.get('speed', 0) or 0)
            gl_abilities = parse_abilities(gl_poke.get('abilities', ''))

            # ── 1. Offensive type advantage (own types) ───────────────────
            max_atk_mult = max(
                [get_multiplier(ct, gl_types) for ct in cand_types], default=1.0
            ) if cand_types else 1.0

            # ── 2. Defensive resistance (ability-aware) ───────────────────
            max_def_mult = max(
                [get_multiplier(glt, cand_types, cand_abilities) for glt in gl_types],
                default=1.0
            ) if gl_types and cand_types else 1.0

            # ── 3. Move coverage + STAB ───────────────────────────────────
            move_mult, has_priority = best_move_score(
                cand_moves, cand_types, cand_is_phys, gl_types, cand_abilities
            )

            # Use best offensive option: own-type vs coverage move
            # Own-type STAB is implicit (attacking with own type)
            own_effective = max_atk_mult
            if move_mult > own_effective:
                # Coverage move is better
                cand_score += 8 * move_mult
                explanation_parts.append(f"Coverage move on {gl_poke.get('pokemon_name','?')}")
            elif own_effective > 1.0:
                cand_score += 10 * own_effective
                explanation_parts.append(f"SE dmg on {gl_poke.get('pokemon_name','?')}")

            # ── 4. Defensive bonus ────────────────────────────────────────
            if max_def_mult < 1.0:
                cand_score += 5 * (1.0 - max_def_mult)
            if max_def_mult == 0.0:
                explanation_parts.append(f"Immune to {gl_poke.get('pokemon_name','?')}")

            # ── 5. Bulk vs raw stat diff ──────────────────────────────────
            gl_bulk = bulk_score(gl_poke)
            gl_off  = offense_score(gl_poke)
            cand_score += (cand_off - gl_off) * 0.08    # can we hit hard?
            cand_score += (cand_bulk - gl_bulk) * 0.03  # can we survive?

            # ── 6. Speed tier (scaled) + priority ────────────────────────
            speed_margin = cand_speed - gl_speed
            if speed_margin > 0:
                cand_score += min(5.0 + speed_margin * 0.02, 8.0)
            elif has_priority:
                cand_score += 4.0  # priority move = functionally outspeeds

        scores.append(round(cand_score, 2))
        exp_summary = ", ".join(list(set(explanation_parts))[:2])
        if not exp_summary:
            exp_summary = "Bulk/Speed advantage"
        explanations.append(exp_summary)

    candidates_df['base_score']            = scores
    candidates_df['advantage_explanation'] = explanations

    # ── Greedy synergy-aware team selection ───────────────────────────────────
    selected_indices = []
    team_weaknesses  = {}
    physical_count   = 0
    special_count    = 0

    pool_df = candidates_df.copy()

    for i in range(min(TEAM_SIZE, len(candidates_df))):
        if pool_df.empty:
            break

        current_scores = pool_df['base_score'].copy()

        for idx, candidate in pool_df.iterrows():
            synergy_penalty = 0
            synergy_bonus   = 0
            cand_types = [t.lower() for t in [candidate['type_1'], candidate.get('type_2')]
                          if t and not pd.isna(t)]
            cand_abilities = parse_abilities(candidate.get('abilities', ''))

            # Weakness overlap penalty (ability-aware)
            for t_type in TYPE_CHART.keys():
                mult = get_multiplier(t_type, cand_types, cand_abilities)
                if mult > 1:
                    if team_weaknesses.get(t_type, 0) > 0:
                        synergy_penalty += 15 * team_weaknesses[t_type]

            # Physical/special balance
            is_physical = int(candidate['attack'] or 0) > int(candidate['special_attack'] or 0)
            if is_physical and physical_count > special_count + 1:
                synergy_penalty += 10
            elif not is_physical and special_count > physical_count + 1:
                synergy_penalty += 10
            if not is_physical and physical_count >= 2:
                synergy_bonus += 15
            elif is_physical and special_count >= 2:
                synergy_bonus += 15

            current_scores.loc[idx] += synergy_bonus - synergy_penalty

        min_score = current_scores.min()
        if min_score < 0:
            current_scores = current_scores - min_score + 0.001

        picked_idx = current_scores.idxmax()
        selected_indices.append(picked_idx)

        picked_cand    = pool_df.loc[picked_idx]
        picked_types   = [t.lower() for t in [picked_cand['type_1'], picked_cand.get('type_2')]
                          if t and not pd.isna(t)]
        picked_abilities = parse_abilities(picked_cand.get('abilities', ''))

        for t_type in TYPE_CHART.keys():
            mult = get_multiplier(t_type, picked_types, picked_abilities)
            if mult > 1:
                team_weaknesses[t_type] = team_weaknesses.get(t_type, 0) + 1

        if int(picked_cand['attack'] or 0) > int(picked_cand['special_attack'] or 0):
            physical_count += 1
        else:
            special_count += 1

        pool_df = pool_df.drop(picked_idx)

    selected_team = candidates_df.loc[selected_indices].reset_index(drop=True)
    selected_team.rename(columns={'base_score': 'counter_score'}, inplace=True)
    selected_team['model_used'] = "Enhanced Algorithm (Abilities + Coverage + Bulk)"

    print(f"\n--- Recommended Challenger Team ({challenger_region}) ---")
    display_cols = ['pokemon_name', 'native_region', 'type_1', 'counter_score', 'advantage_explanation']
    print(selected_team[display_cols].to_string(index=False))

    # Save to database
    generated_team_json = selected_team.to_dict(orient='records')
    gl_team_json        = gl_team_data
    all_native = all(str(r).lower() == challenger_region.lower() for r in selected_team['native_region'])

    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO challenger_selection_output
        (section, group_name, target_gym_leader, challenger_region, gym_leader_team,
         recommended_challenger_team, native_region_validation, model_used, counter_score)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        section, group_name, "Recent GL", challenger_region,
        json.dumps(gl_team_json), json.dumps(generated_team_json),
        all_native,
        "Enhanced: Abilities + Coverage + Bulk",
        float(selected_team['counter_score'].sum()),
    ))
    conn.commit()
    print("\nChallenger team saved to database!")
    conn.close()

    log_action(group_name, "Generated Challenger Team", "challenger_selection_output",
               None, {"region": challenger_region, "target_gl": "Recent GL"})
    return selected_team


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Challenger Selection Engine")
    parser.add_argument("--region",  type=str, required=True)
    parser.add_argument("--gl_team", type=str, nargs='*')
    args = parser.parse_args()
    region = args.region.capitalize()
    select_challenger_team(args.gl_team, region)
