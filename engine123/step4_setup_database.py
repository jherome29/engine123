import pandas as pd
import sqlite3
import os

def create_database():
    db_file = 'pokeday2.db'
    
    # If it exists, let's just connect to it (or we could delete and recreate for idempotency)
    # To be safe and clean, if we are setting it up from scratch, we might drop the table first.
    
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    
    # Create the pokemon_data table
    # Schema matches the CSV output + guidelines required columns
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS pokemon_data (
        pokemon_id INTEGER PRIMARY KEY,
        pokemon_name TEXT NOT NULL,
        native_region TEXT,
        generation TEXT,
        type_1 TEXT,
        type_2 TEXT,
        hp INTEGER,
        attack INTEGER,
        defense INTEGER,
        special_attack INTEGER,
        special_defense INTEGER,
        speed INTEGER,
        abilities TEXT,
        moves TEXT,
        restricted_status BOOLEAN,
        source TEXT DEFAULT 'PokeAPI'
    )
    ''')
    
    # Also create the other tables mentioned in the Database Schema just to be ready
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS team_engine_output (
        team_output_id INTEGER PRIMARY KEY AUTOINCREMENT,
        section TEXT,
        group_name TEXT,
        gym_leader TEXT,
        region TEXT,
        type_specialization TEXT,
        generated_team TEXT,
        native_region_validation BOOLEAN,
        model_used TEXT,
        metric_used TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS challenger_selection_output (
        challenger_output_id INTEGER PRIMARY KEY AUTOINCREMENT,
        section TEXT,
        group_name TEXT,
        target_gym_leader TEXT,
        challenger_region TEXT,
        gym_leader_team TEXT,
        recommended_challenger_team TEXT,
        native_region_validation BOOLEAN,
        model_used TEXT,
        counter_score REAL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS prediction (
        match_id TEXT PRIMARY KEY,
        gym_leader TEXT,
        challenger TEXT,
        gym_leader_team TEXT,
        challenger_team TEXT,
        predicted_winner TEXT,
        confidence_score REAL,
        prediction_reason TEXT,
        timestamp_before_battle DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS ground_truth (
        match_id TEXT PRIMARY KEY,
        actual_winner TEXT,
        correct_prediction BOOLEAN,
        final_score TEXT,
        number_of_turns INTEGER,
        replay_link TEXT,
        screenshot_or_photo_link TEXT,
        timestamp_after_battle DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS audit_log (
        audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_or_operator TEXT,
        action_done TEXT,
        affected_record TEXT,
        old_value TEXT,
        new_value TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    conn.commit()
    return conn

def load_data(conn):
    try:
        df = pd.read_csv('pokemon_data_filtered.csv')
    except FileNotFoundError:
        print("Error: pokemon_data_filtered.csv not found!")
        return
        
    df['source'] = 'PokeAPI'
    
    # Load into SQLite (replace existing data if re-running)
    df.to_sql('pokemon_data', conn, if_exists='replace', index=False)
    
    print("Data successfully loaded into pokemon_data table!")
    
    # Run QA Checks
    cursor = conn.cursor()
    
    print("\n--- QA Check: Test Query (Kanto, Not Restricted, Limit 5) ---")
    cursor.execute("SELECT pokemon_name, type_1 FROM pokemon_data WHERE native_region = 'Kanto' AND restricted_status = 0 LIMIT 5")
    rows = cursor.fetchall()
    for row in rows:
        print(row)
        
    print("\n--- QA Check: Allowed Pokemon Count ---")
    cursor.execute("SELECT COUNT(*) FROM pokemon_data WHERE restricted_status = 0")
    count = cursor.fetchone()[0]
    print(f"Allowed Pokemon: {count}")
    
    print("\n--- QA Check: Distinct Regions ---")
    cursor.execute("SELECT DISTINCT native_region FROM pokemon_data")
    regions = cursor.fetchall()
    print([r[0] for r in regions])
    
    conn.close()

if __name__ == "__main__":
    connection = create_database()
    load_data(connection)
