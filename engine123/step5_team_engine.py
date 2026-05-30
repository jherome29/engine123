import sqlite3
import pandas as pd
import numpy as np
import argparse
import json
import random
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
from step8_audit_log import log_action

TEAM_SIZE = 4

def generate_team(region, type_specialization, section="3ISC", group_name="Team Engine", gym_leader="Unknown"):
    conn = sqlite3.connect('pokeday2.db')
    
    query = f"""
        SELECT pokemon_name, native_region, type_1, type_2, hp, attack, defense, special_attack, special_defense, speed, abilities, moves
        FROM pokemon_data
        WHERE native_region = '{region}'
          AND (type_1 = '{type_specialization.lower()}' OR type_2 = '{type_specialization.lower()}')
          AND restricted_status = 0
    """
    
    df = pd.read_sql_query(query, conn)
    
    if len(df) < TEAM_SIZE:
        print(f"Warning: Only {len(df)} allowed {type_specialization}-type Pokémon found in {region}.")
        # To strictly require 4, we could raise an error or just return what we have.
    
    # Calculate Total Base Stats for fallback/display
    df['total_stats'] = df['hp'] + df['attack'] + df['defense'] + df['special_attack'] + df['special_defense'] + df['speed']
    
    model_name = "Rule-Based Random Selection"
    metric_name = "Total Base Stats"
    explanation_text = f"Randomly selected from eligible {type_specialization}-type Pokémon in the {region} region pool."
    
    if len(df) >= 3:
        # Use K-Means Clustering to identify combat roles
        features = ['hp', 'attack', 'defense', 'special_attack', 'special_defense', 'speed']
        scaler = StandardScaler()
        scaled_stats = scaler.fit_transform(df[features])
        
        # Determine optimal clusters based on pool size
        n_clusters = 2
        kmeans = KMeans(n_clusters=n_clusters, n_init=10, random_state=None)
        df['cluster'] = kmeans.fit_predict(scaled_stats)
        
        # Calculate Metric
        if len(np.unique(kmeans.labels_)) > 1:
            sil_score = silhouette_score(scaled_stats, df['cluster'])
            metric_name = f"Silhouette Score: {sil_score:.3f}"
        
        model_name = "K-Means Clustering (Role Balancing)"
        explanation_text = f"Grouped {region} {type_specialization} Pokémon into {n_clusters} combat roles using K-Means. Drafted evenly across clusters for balanced offensive/defensive synergy."
        
        # Round-robin sampling from clusters to ensure role diversity
        selected_indices = []
        cluster_ids = list(range(n_clusters))
        random.shuffle(cluster_ids)
        
        pool = df.copy()
        target_size = min(TEAM_SIZE, len(df))
        
        while len(selected_indices) < target_size:
            for c_id in cluster_ids:
                if len(selected_indices) >= target_size: break
                
                c_pool = pool[pool['cluster'] == c_id]
                if not c_pool.empty:
                    picked = c_pool.sample(n=1).index[0]
                    selected_indices.append(picked)
                    pool = pool.drop(picked)
                    
        team = df.loc[selected_indices].reset_index(drop=True)
        # Drop the cluster column so it doesn't mess up the output schema entirely, 
        # but actually keeping it doesn't hurt since it's JSON encoded. We'll drop it for cleanliness.
        team = team.drop(columns=['cluster'])
    else:
        # Fallback for very small pools
        sample_size = len(df)
        team = df.sample(n=sample_size, replace=False).reset_index(drop=True)
    
    team['model_used'] = model_name
    team['explanation'] = explanation_text
            
    print(f"\n--- Generated {region} {type_specialization} Team ---")
    print(team.to_string(index=False))
    
    # Convert team to JSON string for storage
    generated_team_json = team.to_dict(orient='records')
    
    # Validate native region (all should match)
    all_native = all(r.lower() == region.lower() for r in team['native_region'])
    
    # Save to database
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO team_engine_output 
        (section, group_name, gym_leader, region, type_specialization, generated_team, native_region_validation, model_used, metric_used)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        section,
        group_name,
        gym_leader,
        region,
        type_specialization,
        json.dumps(generated_team_json),
        all_native,
        model_name,
        metric_name
    ))
    
    conn.commit()
    print("\nTeam saved to database!")
    conn.close()
    
    log_action(group_name, "Generated Gym Leader Team", "team_engine_output", None, {"region": region, "type": type_specialization})
    
    return team

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Team Engine")
    parser.add_argument("--region", type=str, required=True, help="Native region (e.g., Kanto)")
    parser.add_argument("--type", type=str, required=True, help="Type specialization (e.g., Electric)")
    
    args = parser.parse_args()
    
    # Ensure proper casing
    region = args.region.capitalize()
    type_spec = args.type.lower()
    
    generate_team(region, type_spec)
