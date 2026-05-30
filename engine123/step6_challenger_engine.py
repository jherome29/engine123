import sqlite3
import numpy as np
import pandas as pd
import argparse
import json
import ast
from step8_audit_log import log_action

TEAM_SIZE = 4

TYPE_CHART = {
    'normal': {'weak': ['fighting'], 'resist': [], 'immune': ['ghost']},
    'fire': {'weak': ['water', 'ground', 'rock'], 'resist': ['fire', 'grass', 'ice', 'bug', 'steel', 'fairy'], 'immune': []},
    'water': {'weak': ['electric', 'grass'], 'resist': ['fire', 'water', 'ice', 'steel'], 'immune': []},
    'electric': {'weak': ['ground'], 'resist': ['electric', 'flying', 'steel'], 'immune': []},
    'grass': {'weak': ['fire', 'ice', 'poison', 'flying', 'bug'], 'resist': ['water', 'electric', 'grass', 'ground'], 'immune': []},
    'ice': {'weak': ['fire', 'fighting', 'rock', 'steel'], 'resist': ['ice'], 'immune': []},
    'fighting': {'weak': ['flying', 'psychic', 'fairy'], 'resist': ['bug', 'rock', 'dark'], 'immune': []},
    'poison': {'weak': ['ground', 'psychic'], 'resist': ['grass', 'fighting', 'poison', 'bug', 'fairy'], 'immune': []},
    'ground': {'weak': ['water', 'grass', 'ice'], 'resist': ['poison', 'rock'], 'immune': ['electric']},
    'flying': {'weak': ['electric', 'ice', 'rock'], 'resist': ['grass', 'fighting', 'bug'], 'immune': ['ground']},
    'psychic': {'weak': ['bug', 'ghost', 'dark'], 'resist': ['fighting', 'psychic'], 'immune': []},
    'bug': {'weak': ['fire', 'flying', 'rock'], 'resist': ['grass', 'fighting', 'ground'], 'immune': []},
    'rock': {'weak': ['water', 'grass', 'fighting', 'ground', 'steel'], 'resist': ['normal', 'fire', 'poison', 'flying'], 'immune': []},
    'ghost': {'weak': ['ghost', 'dark'], 'resist': ['poison', 'bug'], 'immune': ['normal', 'fighting']},
    'dragon': {'weak': ['ice', 'dragon', 'fairy'], 'resist': ['fire', 'water', 'electric', 'grass'], 'immune': []},
    'dark': {'weak': ['fighting', 'bug', 'fairy'], 'resist': ['ghost', 'dark'], 'immune': ['psychic']},
    'steel': {'weak': ['fire', 'fighting', 'ground'], 'resist': ['normal', 'grass', 'ice', 'flying', 'psychic', 'bug', 'rock', 'dragon', 'steel', 'fairy'], 'immune': ['poison']},
    'fairy': {'weak': ['poison', 'steel'], 'resist': ['fighting', 'bug', 'dark'], 'immune': ['dragon']}
}

def get_multiplier(attack_type, defend_types):
    multiplier = 1.0
    for d_type in defend_types:
        if not d_type or pd.isna(d_type): continue
        d_chart = TYPE_CHART.get(d_type, {})
        if attack_type in d_chart.get('weak', []):
            multiplier *= 2.0
        elif attack_type in d_chart.get('resist', []):
            multiplier *= 0.5
        elif attack_type in d_chart.get('immune', []):
            multiplier *= 0.0
    return multiplier

def load_gym_leader_team(conn, gym_leader_team_names=None):
    if gym_leader_team_names:
        names_tuple = tuple([n.lower() for n in gym_leader_team_names])
        placeholders = ','.join(['?'] * len(names_tuple))
        query = f"SELECT * FROM pokemon_data WHERE pokemon_name IN ({placeholders})"
        df = pd.read_sql_query(query, conn, params=names_tuple)
        return df.to_dict('records')
    else:
        # Load most recent from db if none provided
        cursor = conn.cursor()
        cursor.execute("SELECT generated_team FROM team_engine_output ORDER BY timestamp DESC LIMIT 1")
        row = cursor.fetchone()
        if row:
            return json.loads(row[0])
    return []

def select_challenger_team(gym_leader_team, challenger_region, section="3ISC", group_name="Challenger Engine"):
    conn = sqlite3.connect('pokeday2.db')
    
    # Load GL team — supports multiple input formats:
    if isinstance(gym_leader_team, list) and len(gym_leader_team) > 0:
        if isinstance(gym_leader_team[0], dict):
            # Already a list of dicts (e.g. parsed from an uploaded CSV)
            gl_team_data = gym_leader_team
        elif isinstance(gym_leader_team[0], str):
            # List of pokemon names — look them up in the DB
            gl_team_data = load_gym_leader_team(conn, gym_leader_team)
        else:
            gl_team_data = load_gym_leader_team(conn)
    elif isinstance(gym_leader_team, str):
        try:
            gl_team_data = ast.literal_eval(gym_leader_team)  # fallback if stringified list
        except:
            gl_team_data = load_gym_leader_team(conn)
    else:
        gl_team_data = load_gym_leader_team(conn)
        
    if not gl_team_data:
        print("Could not load Gym Leader team.")
        return
        
    # Get candidate pool
    query = f"""
        SELECT * FROM pokemon_data
        WHERE native_region = '{challenger_region}'
          AND restricted_status = 0
    """
    candidates_df = pd.read_sql_query(query, conn)
    
    # Calculate candidate total stats
    candidates_df['total_stats'] = (candidates_df['hp'] + candidates_df['attack'] + 
                                    candidates_df['defense'] + candidates_df['special_attack'] + 
                                    candidates_df['special_defense'] + candidates_df['speed'])
                                    
    # Compute scores
    scores = []
    explanations = []
    
    for idx, candidate in candidates_df.iterrows():
        cand_score = 0
        cand_types = [t for t in [candidate['type_1'], candidate['type_2']] if t and not pd.isna(t)]
        cand_stats = candidate['total_stats']
        cand_speed = candidate['speed']
        
        explanation_parts = []
        
        for gl_poke in gl_team_data:
            gl_types = [t for t in [gl_poke.get('type_1'), gl_poke.get('type_2')] if t and not pd.isna(t)]
            gl_stats = (gl_poke.get('hp',0) + gl_poke.get('attack',0) + gl_poke.get('defense',0) + 
                        gl_poke.get('special_attack',0) + gl_poke.get('special_defense',0) + gl_poke.get('speed',0))
            gl_speed = gl_poke.get('speed',0)
            
            # Type Advantage
            max_atk_mult = max([get_multiplier(ct, gl_types) for ct in cand_types]) if cand_types else 1.0
            max_def_mult = max([get_multiplier(glt, cand_types) for glt in gl_types]) if gl_types and cand_types else 1.0
            
            if max_atk_mult > 1:
                cand_score += 10 * max_atk_mult
                explanation_parts.append(f"SE dmg on {gl_poke['pokemon_name']}")
            if max_def_mult < 1:
                cand_score += 5 * (1 - max_def_mult)
            
            # Stat Advantage
            stat_diff = cand_stats - gl_stats
            cand_score += stat_diff * 0.05
            
            # Speed Advantage
            if cand_speed > gl_speed:
                cand_score += 5
                
        scores.append(round(cand_score, 2))
        # Keep explanation short
        exp_summary = ", ".join(list(set(explanation_parts))[:2])
        if not exp_summary: exp_summary = "Stat/Speed advantage"
        explanations.append(exp_summary)

    candidates_df['base_score'] = scores
    candidates_df['advantage_explanation'] = explanations
    
    selected_indices = []
    team_weaknesses = {}
    physical_count = 0
    special_count = 0
    
    pool_df = candidates_df.copy()
    
    for i in range(min(TEAM_SIZE, len(candidates_df))):
        if pool_df.empty: break
            
        current_scores = pool_df['base_score'].copy()
        
        for idx, candidate in pool_df.iterrows():
            synergy_penalty = 0
            synergy_bonus = 0
            
            cand_types = [t for t in [candidate['type_1'], candidate['type_2']] if t and not pd.isna(t)]
            
            # 1. Weakness Overlap Penalty
            for t_type in TYPE_CHART.keys():
                mult = get_multiplier(t_type, cand_types)
                if mult > 1:
                    if team_weaknesses.get(t_type, 0) > 0:
                        synergy_penalty += 15 * team_weaknesses[t_type]
                        
            # 2. Physical/Special Balance
            is_physical = candidate['attack'] > candidate['special_attack']
            if is_physical and physical_count > special_count + 1:
                synergy_penalty += 10
            elif not is_physical and special_count > physical_count + 1:
                synergy_penalty += 10
                
            if not is_physical and physical_count >= 2:
                synergy_bonus += 15
            elif is_physical and special_count >= 2:
                synergy_bonus += 15
                
            current_scores.loc[idx] += synergy_bonus - synergy_penalty
            
        # Ensure non-negative
        min_score = current_scores.min()
        if min_score < 0:
            current_scores = current_scores - min_score + 0.001
            
        current_scores += np.random.uniform(0, 0.01, size=len(current_scores))
        
        # Sample 1
        picked_idx = current_scores.sample(n=1, weights=current_scores).index[0]
        selected_indices.append(picked_idx)
        
        # Update team state
        picked_cand = pool_df.loc[picked_idx]
        picked_types = [t for t in [picked_cand['type_1'], picked_cand['type_2']] if t and not pd.isna(t)]
        for t_type in TYPE_CHART.keys():
            mult = get_multiplier(t_type, picked_types)
            if mult > 1:
                team_weaknesses[t_type] = team_weaknesses.get(t_type, 0) + 1
                
        if picked_cand['attack'] > picked_cand['special_attack']:
            physical_count += 1
        else:
            special_count += 1
            
        pool_df = pool_df.drop(picked_idx)
        
    selected_team = candidates_df.loc[selected_indices].reset_index(drop=True)
    # Rename base_score to counter_score so downstream logic works perfectly
    selected_team.rename(columns={'base_score': 'counter_score'}, inplace=True)

    selected_team['model_used'] = "Advanced Rule-Based Algorithm (Synergy Aware)"
    
    
    print(f"\n--- Recommended Challenger Team ({challenger_region}) ---")
    display_cols = ['pokemon_name', 'native_region', 'type_1', 'counter_score', 'advantage_explanation']
    print(selected_team[display_cols].to_string(index=False))
    
    # Save to database (same as before)
    generated_team_json = selected_team.to_dict(orient='records')
    gl_team_json = gl_team_data
    all_native = all(r.lower() == challenger_region.lower() for r in selected_team['native_region'])
    
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO challenger_selection_output 
        (section, group_name, target_gym_leader, challenger_region, gym_leader_team, recommended_challenger_team, native_region_validation, model_used, counter_score)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        section,
        group_name,
        "Recent GL",
        challenger_region,
        json.dumps(gl_team_json),
        json.dumps(generated_team_json),
        all_native,
        "Type/Stat/Speed Scoring",
        sum(selected_team['counter_score']) # aggregate score for record
    ))
    conn.commit()
    print("\nChallenger team saved to database!")
    conn.close()
    
    log_action(group_name, "Generated Challenger Team", "challenger_selection_output", None, {"region": challenger_region, "target_gl": "Recent GL"})
    return selected_team

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Challenger Selection Engine")
    parser.add_argument("--region", type=str, required=True, help="Challenger Native region (e.g., Johto)")
    parser.add_argument("--gl_team", type=str, nargs='*', help="List of Gym Leader Pokemon names")
    
    args = parser.parse_args()
    
    region = args.region.capitalize()
    
    # 3ISC is allowed Johto, Kalos, Alola
    if region not in ["Johto", "Kalos", "Alola"]:
        print(f"Warning: {region} is not natively assigned to section 3ISC.")
        print("Allowed regions are: Johto, Kalos, Alola.")
        # Proceed anyway for demo/testing flexibility, but good to warn
        
    select_challenger_team(args.gl_team, region)
