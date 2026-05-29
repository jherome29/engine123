import requests
import pandas as pd
import concurrent.futures
import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Paradox Pokemon list (from Gen IX)
PARADOX_POKEMON = {
    'great-tusk', 'scream-tail', 'brute-bonnet', 'flutter-mane', 
    'slither-wing', 'sandy-shocks', 'iron-treads', 'iron-bundle', 
    'iron-hands', 'iron-jugulis', 'iron-moth', 'iron-thorns', 
    'roaring-moon', 'iron-valiant', 'walking-wake', 'iron-leaves', 
    'raging-bolt', 'iron-crown', 'gouging-fire', 'iron-boulder'
}

def get_session():
    session = requests.Session()
    retry = Retry(connect=5, backoff_factor=0.5, status_forcelist=[ 500, 502, 503, 504 ])
    adapter = HTTPAdapter(max_retries=retry)
    session.mount('http://', adapter)
    session.mount('https://', adapter)
    return session

def check_restriction(pokemon_name, session):
    """Hits the species API to check for legendary or mythical status."""
    # Check Paradox list first
    if pokemon_name in PARADOX_POKEMON:
        return True
        
    url = f"https://pokeapi.co/api/v2/pokemon-species/{pokemon_name}/"
    try:
        resp = session.get(url, timeout=15)
        if resp.status_code == 200:
            data = resp.json()
            is_legendary = data.get('is_legendary', False)
            is_mythical = data.get('is_mythical', False)
            return is_legendary or is_mythical
    except Exception as e:
        print(f"Error checking {pokemon_name}: {e}")
        
    return False

def main():
    print("Loading pokemon_data.csv...")
    start_time = time.time()
    
    try:
        df = pd.read_csv('pokemon_data.csv')
    except FileNotFoundError:
        print("Error: pokemon_data.csv not found! Run Step 2 first.")
        return
        
    session = get_session()
    
    print("Checking restriction status for each Pokemon (this may take a minute)...")
    
    # Store results in a dictionary to map back to the dataframe
    restriction_map = {}
    pokemon_names = df['pokemon_name'].tolist()
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        future_to_pokemon = {
            executor.submit(check_restriction, name, session): name 
            for name in pokemon_names
        }
        
        count = 0
        for future in concurrent.futures.as_completed(future_to_pokemon):
            name = future_to_pokemon[future]
            is_restricted = future.result()
            restriction_map[name] = is_restricted
            
            count += 1
            if count % 100 == 0:
                print(f"Processed {count}/{len(pokemon_names)} Pokemon...")
                
    # Apply to dataframe
    df['restricted_status'] = df['pokemon_name'].map(restriction_map)
    
    # Fill any None values with False just in case an API call failed
    df['restricted_status'] = df['restricted_status'].fillna(False)
    
    # Save to new CSV
    output_file = 'pokemon_data_filtered.csv'
    df.to_csv(output_file, index=False)
    
    elapsed = time.time() - start_time
    print(f"\nDone in {elapsed:.2f} seconds!")
    
    restricted_count = df['restricted_status'].sum()
    allowed_count = len(df) - restricted_count
    print(f"Total Restricted: {restricted_count}")
    print(f"Total Allowed: {allowed_count}")
    print(f"Saved to {output_file}")
    
    print("\nQA Spot Check:")
    test_names = ['mewtwo', 'mew', 'charizard', 'garchomp', 'iron-valiant']
    for name in test_names:
        row = df[df['pokemon_name'] == name]
        if not row.empty:
            status = row.iloc[0]['restricted_status']
            print(f"{name}: restricted_status = {status}")
        else:
            print(f"{name}: Not found in data")

if __name__ == "__main__":
    main()
