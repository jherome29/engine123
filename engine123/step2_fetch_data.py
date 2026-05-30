import requests
import pandas as pd
import concurrent.futures
import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Native region mapping
REGION_MAP = {
    'generation-i': 'Kanto',
    'generation-ii': 'Johto',
    'generation-iii': 'Hoenn',
    'generation-iv': 'Sinnoh',
    'generation-v': 'Unova',
    'generation-vi': 'Kalos',
    'generation-vii': 'Alola',
    'generation-viii': 'Galar',
    'generation-ix': 'Paldea'
}

def get_session():
    session = requests.Session()
    retry = Retry(connect=5, backoff_factor=0.5, status_forcelist=[ 500, 502, 503, 504 ])
    adapter = HTTPAdapter(max_retries=retry)
    session.mount('http://', adapter)
    session.mount('https://', adapter)
    return session

def build_generation_map(session):
    """Fetches all 9 generations to map species names to their generation."""
    print("Building generation mapping to save API calls...")
    species_to_gen = {}
    for gen_id in range(1, 10):
        url = f"https://pokeapi.co/api/v2/generation/{gen_id}/"
        try:
            resp = session.get(url, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                gen_name = data['name']
                for species in data['pokemon_species']:
                    species_to_gen[species['name']] = gen_name
        except Exception as e:
            print(f"Failed to fetch generation {gen_id}: {e}")
    return species_to_gen

def fetch_pokemon_details(pokemon_basic, species_to_gen, session):
    """Fetches details for a single Pokemon."""
    name = pokemon_basic['name']
    url = pokemon_basic['url']
    
    pokemon_id = int(url.rstrip('/').split('/')[-1])
    
    try:
        resp = session.get(url, timeout=15)
        if resp.status_code != 200:
            return None
            
        data = resp.json()
        
        # Get Types
        types = data['types']
        type_1 = types[0]['type']['name'] if len(types) > 0 else None
        type_2 = types[1]['type']['name'] if len(types) > 1 else None
        
        # Get Abilities
        abilities = [ab['ability']['name'] for ab in data.get('abilities', [])]
        abilities_str = ",".join(abilities)

        # Get Moves
        moves = [m['move']['name'] for m in data.get('moves', [])]
        moves_str = ",".join(moves)
        
        # Get Stats
        stats = {}
        for stat in data['stats']:
            stats[stat['stat']['name']] = stat['base_stat']
            
        # Get Generation from our map (using species name, which is usually the same or in the species object)
        species_name = data['species']['name']
        generation_name = species_to_gen.get(species_name, 'Unknown')
        native_region = REGION_MAP.get(generation_name, 'Unknown')
        
        return {
            'pokemon_id': pokemon_id,
            'pokemon_name': name,
            'native_region': native_region,
            'generation': generation_name,
            'type_1': type_1,
            'type_2': type_2,
            'hp': stats.get('hp', 0),
            'attack': stats.get('attack', 0),
            'defense': stats.get('defense', 0),
            'special_attack': stats.get('special-attack', 0),
            'special_defense': stats.get('special-defense', 0),
            'speed': stats.get('speed', 0),
            'abilities': abilities_str,
            'moves': moves_str
        }
    except Exception as e:
        print(f"Error fetching {name}: {e}")
        return None

def main():
    print("Fetching list of 1010 Pokemon...")
    start_time = time.time()
    session = get_session()
    
    # Pre-fetch generation map
    species_to_gen = build_generation_map(session)
    
    url = "https://pokeapi.co/api/v2/pokemon?limit=1010"
    resp = session.get(url)
    pokemon_list = resp.json()['results']
    
    print(f"Fetched {len(pokemon_list)} Pokemon. Now fetching details...")
    
    results = []
    # Lowered workers to 10 to avoid SSL connection drops from PokeAPI
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        future_to_pokemon = {
            executor.submit(fetch_pokemon_details, p, species_to_gen, session): p 
            for p in pokemon_list
        }
        
        count = 0
        for future in concurrent.futures.as_completed(future_to_pokemon):
            data = future.result()
            if data:
                results.append(data)
            count += 1
            if count % 100 == 0:
                print(f"Processed {count}/{len(pokemon_list)} Pokemon...")
                
    results.sort(key=lambda x: x['pokemon_id'])
    df = pd.DataFrame(results)
    
    output_file = 'pokemon_data.csv'
    df.to_csv(output_file, index=False)
    
    elapsed = time.time() - start_time
    print(f"\nDone in {elapsed:.2f} seconds!")
    print(f"Saved {len(df)} rows to {output_file}")
    
    # QA spot checks
    print("\nSpot Check:")
    try:
        print(df[df['pokemon_name'] == 'pikachu'][['pokemon_name', 'native_region', 'type_1']])
        print(df[df['pokemon_name'] == 'mudkip'][['pokemon_name', 'native_region', 'type_1']])
    except KeyError:
        print("Spot check failed. Columns might be missing.")

if __name__ == "__main__":
    main()
