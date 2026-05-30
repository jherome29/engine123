import streamlit as st
import pandas as pd
import sqlite3
import json
import uuid
# Optional Plotly imports guarded to avoid missing module errors
try:
    import plotly.express as px
    import plotly.graph_objects as go
except ImportError:
    px = None
    go = None

# Helper: convert a team DataFrame to Pokemon Showdown import format
def df_to_showdown(df):
    """Return a string in Showdown's team import format.
    Uses placeholder values for EVs and Nature, but actual values for Ability and Moves.
    """
    # Competitive Heuristics
    TOP_TIER_ABILITIES = {
        "Intimidate", "Levitate", "Magic Guard", "Regenerator", "Huge Power", 
        "Speed Boost", "Protean", "Libero", "Shadow Tag", "Arena Trap", 
        "Multiscale", "Adaptability", "Tough Claws", "Prankster", "Serene Grace",
        "Beast Boost", "Protosynthesis", "Quark Drive", "Sword Of Ruin",
        "Beads Of Ruin", "Vessel Of Ruin", "Tablets Of Ruin", "Unaware",
        "Guts", "Poison Heal", "Mold Breaker", "Moxie", "Drizzle", "Drought",
        "Sand Stream", "Snow Warning", "Static", "Flame Body", "Iron Barbs",
        "Rough Skin", "Water Absorb", "Volt Absorb", "Flash Fire", "Sap Sipper"
    }

    TOP_TIER_MOVES = {
        "Earthquake", "Close Combat", "Ice Beam", "Thunderbolt", "Flamethrower", 
        "Surf", "Scald", "Knock Off", "U Turn", "Volt Switch", "Stealth Rock", 
        "Defog", "Roost", "Recover", "Spikes", "Toxic Spikes", "Toxic",
        "Thunder Wave", "Will O Wisp", "Brave Bird", "Flare Blitz", 
        "Hydro Pump", "Draco Meteor", "Leaf Storm", "Overheat", "Stone Edge", 
        "Sludge Bomb", "Sludge Wave", "Shadow Ball", "Dark Pulse", "Moonblast", 
        "Play Rough", "Iron Head", "Flash Cannon", "Aura Sphere", "Focus Blast", 
        "Psychic", "Psyshock", "Dragon Dance", "Swords Dance", "Nasty Plot", 
        "Calm Mind", "Bulk Up", "Agility", "Protect", "Substitute", "Taunt", 
        "Encore", "Trick", "Leech Seed", "Rapid Spin", "Sucker Punch",
        "Mach Punch", "Bullet Punch", "Aqua Jet", "Extreme Speed", "Fake Out",
        "First Impression", "Ice Shard", "Shadow Sneak", "Flip Turn", "Parting Shot"
    }

    lines = []
    for _, row in df.iterrows():
        name = str(row.get('pokemon_name', '')).title()
        
        abilities_raw = str(row.get('abilities', ''))
        ability = ""
        if abilities_raw and abilities_raw.lower() != 'nan':
            abilities_list = [a.strip().title().replace('-', ' ') for a in abilities_raw.split(',') if a.strip()]
            best_abilities = [a for a in abilities_list if a in TOP_TIER_ABILITIES]
            ability = best_abilities[0] if best_abilities else (abilities_list[0] if abilities_list else '')
        else:
            ability = str(row.get('ability') or '').title()

        # Extract base stats for heuristics
        attack = int(row.get('attack', 0))
        sp_atk = int(row.get('special_attack', 0))
        defense = int(row.get('defense', 0))
        sp_def = int(row.get('special_defense', 0))
        speed = int(row.get('speed', 0))
        hp = int(row.get('hp', 0))

        # Determine EVs and Nature based on stat profile
        if speed >= 95:
            if attack > sp_atk:
                evs = "252 Atk / 4 SpD / 252 Spe"
                nature = "Jolly"
            else:
                evs = "252 SpA / 4 SpD / 252 Spe"
                nature = "Timid"
        elif defense >= 110 or sp_def >= 110 or hp >= 110:
            if defense > sp_def:
                evs = "252 HP / 252 Def / 4 SpD"
                nature = "Impish" if attack > sp_atk else "Bold"
            else:
                evs = "252 HP / 4 Def / 252 SpD"
                nature = "Careful" if attack > sp_atk else "Calm"
        elif attack >= 110 or sp_atk >= 110:
            if attack > sp_atk:
                evs = "252 HP / 252 Atk / 4 SpD"
                nature = "Adamant"
            else:
                evs = "252 HP / 252 SpA / 4 SpD"
                nature = "Modest"
        else:
            if attack > sp_atk:
                evs = "252 HP / 252 Atk / 4 Spe"
                nature = "Adamant"
            else:
                evs = "252 HP / 252 SpA / 4 Spe"
                nature = "Modest"
        
        # Showdown Banned Moves (OHKO, Evasion, etc.)
        BANNED_MOVES = {
            "Horn Drill", "Guillotine", "Fissure", "Sheer Cold",
            "Double Team", "Minimize", "Swagger", "Baton Pass",
            "Last Respects", "Shed Tail"
        }
        
        moves_raw = str(row.get('moves', ''))
        if moves_raw and moves_raw.lower() != 'nan':
            moves_list = [m.strip().title().replace('-', ' ') for m in moves_raw.split(',') if m.strip()]
            
            # Prioritize Top Tier competitive moves
            best_moves_found = [m for m in moves_list if m in TOP_TIER_MOVES]
            
            remaining_needed = 4 - len(best_moves_found)
            other_moves = [m for m in moves_list if m not in best_moves_found]
            
            # Fill the rest with the last valid moves (usually TM/TR moves)
            fillers = other_moves[-remaining_needed:] if remaining_needed > 0 else []
            
            selected_moves = best_moves_found[:4] + fillers
            
            moves = "\n".join([f"- {m}" for m in selected_moves])
        else:
            moves = ""

        # Determine Item based on stat profile and identity
        item = "Leftovers" # Default reliable item
        name_lower = name.lower()
        if "pikachu" in name_lower:
            item = "Light Ball"
        elif "marowak" in name_lower:
            item = "Thick Club"
        elif "ditto" in name_lower:
            item = "Choice Scarf"
        elif "chansey" in name_lower or "porygon2" in name_lower or "dusclops" in name_lower:
            item = "Eviolite"
        else:
            # Dynamically infer the best item using the previously extracted stats
            
            # Fast Sweepers
            if speed >= 95:
                if attack > sp_atk:
                    item = "Choice Band" if speed >= 105 else "Life Orb"
                else:
                    item = "Choice Specs" if speed >= 105 else "Life Orb"
            # Bulky Walls
            elif defense >= 110 or sp_def >= 110 or hp >= 110:
                if defense > sp_def:
                    item = "Rocky Helmet"
                else:
                    item = "Heavy-Duty Boots"
            # Bulky Attackers / Wallbreakers
            elif attack >= 110 or sp_atk >= 110:
                if attack > sp_atk:
                    item = "Assault Vest" if sp_def >= 80 else "Choice Band"
                else:
                    item = "Assault Vest" if sp_def >= 80 else "Choice Specs"

        lines.append(f"{name} @ {item}")
        if ability:
            lines.append(f"Ability: {ability}")
        lines.append(f"EVs: {evs}")
        lines.append(f"{nature} Nature")
        if moves:
            lines.append(moves)
        lines.append("")
    return "\n".join(lines)

from step5_team_engine import generate_team
from step6_challenger_engine import select_challenger_team
from step7_prediction_engine import predict_battle, record_ground_truth

# Basic Config
st.set_page_config(page_title="Pokémon Day II Dashboard", page_icon="⚡", layout="wide")

# CSS for Rich Aesthetics
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&family=Exo+2:ital,wght@0,100..900;1,100..900&display=swap');

/* Base */
.stApp {
    background: #0a0e1a !important;
    color: #E2E8F0;
    font-family: 'Exo 2', system-ui, sans-serif;
}

/* Headers */
h1, h2, h3 {
    color: #F8D030;
    font-family: 'Exo 2', system-ui, sans-serif;
}

/* Buttons */
.stButton>button {
    background: #EF4444;
    color: white;
    border-radius: 8px;
    border: none;
    padding: 0.5rem 1.5rem;
    font-weight: 700;
    transition: all 0.2s ease;
    box-shadow: 0 4px 14px rgba(239,68,68,0.35);
}
.stButton>button:hover {
    background: #B91C1C !important;
    box-shadow: 0 4px 20px rgba(239,68,68,0.5);
    color: white !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #8B0000 0%, #6B0000 4%, #0f1420 8%, #0a0e1a 100%) !important;
    border-right: 3px solid #B71C1C !important;
}

/* DataFrames */
[data-testid="stDataFrame"] {
    background-color: #111827;
    border-radius: 8px;
    padding: 10px;
}

/* Metric values */
[data-testid="stMetricValue"] {
    color: #EF4444 !important;
    font-weight: 900;
}
[data-testid="stMetricLabel"] {
    color: #94A3B8 !important;
}

/* Scrollbar */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: #111827; }
::-webkit-scrollbar-thumb { background: #EF4444; border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #B91C1C; }

/* Tab active underline */
[data-testid="stTabs"] button[aria-selected="true"] {
    border-bottom-color: #EF4444 !important;
    color: #EF4444 !important;
}

/* Alert/info boxes — dark bg, colored left border only */
[data-testid="stAlert"] {
    background-color: #111827 !important;
    border-radius: 8px;
}

/* pokedex-card component */
.pokedex-card {
    background: #111827;
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 1rem;
    position: relative;
    overflow: hidden;
    outline: 4px solid #0d0d1a;
    outline-offset: 2px;
    box-shadow: inset 0 0 40px rgba(0,255,120,0.012), 0 2px 8px rgba(0,0,0,0.6);
}

/* Animated gradient top bar */
.pokedex-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: linear-gradient(90deg, #EF4444, #7038F8, #EF4444);
    background-size: 200%;
    animation: gradient-slide 3s linear infinite;
}

/* Scanline overlay */
.pokedex-card::after {
    content: '';
    position: absolute;
    inset: 0;
    background: repeating-linear-gradient(
        0deg,
        rgba(0,0,0,0.04) 0px, rgba(0,0,0,0.04) 1px,
        transparent 1px, transparent 3px
    );
    pointer-events: none;
    border-radius: inherit;
    z-index: 0;
}

.pokedex-card-inner {
    position: relative;
    z-index: 1;
}

@keyframes gradient-slide {
    0%   { background-position: 0% 50%; }
    100% { background-position: 200% 50%; }
}
</style>
""", unsafe_allow_html=True)

REGIONS = ['Kanto', 'Johto', 'Hoenn', 'Sinnoh', 'Unova', 'Kalos', 'Alola', 'Galar', 'Paldea']
TYPES = ['Normal', 'Fire', 'Water', 'Electric', 'Grass', 'Ice', 'Fighting', 'Poison', 'Ground', 'Flying', 'Psychic', 'Bug', 'Rock', 'Ghost', 'Dragon', 'Dark', 'Steel', 'Fairy']

# Sidebar Navigation
st.sidebar.image("https://raw.githubusercontent.com/PokeAPI/media/master/logo/pokeapi_256.png", width=200)
st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to", ["Team Engine", "Challenger Selection", "Battle Prediction", "Ground Truth", "Analytics"])

st.sidebar.markdown("---")
st.sidebar.info("**Pokémon Day II System**\n\nSection: **3ISC**\n\nAllowed Challenger Regions: **Johto, Kalos, Alola**")

def get_latest_gl_team():
    conn = sqlite3.connect('pokeday2.db')
    cursor = conn.cursor()
    cursor.execute("SELECT generated_team FROM team_engine_output ORDER BY timestamp DESC LIMIT 1")
    row = cursor.fetchone()
    conn.close()
    if row:
        return json.loads(row[0])
    return None

def get_latest_challenger_team():
    conn = sqlite3.connect('pokeday2.db')
    cursor = conn.cursor()
    cursor.execute("SELECT recommended_challenger_team FROM challenger_selection_output ORDER BY timestamp DESC LIMIT 1")
    row = cursor.fetchone()
    conn.close()
    if row:
        return json.loads(row[0])
    return None

# Global session state initialization (runs for all pages)
if 'gym_leader_team' not in st.session_state:
    st.session_state['gym_leader_team'] = None
if 'challenger_team' not in st.session_state:
    st.session_state['challenger_team'] = None

if page == "Team Engine":
    st.title("🛡️ Gym Leader Team Engine")
    st.markdown("Generate a formidable Gym Leader defending team based on region and type.")
    
    st.markdown("<br>", unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        selected_region = st.selectbox("Native Region", REGIONS)
    with col2:
        selected_type = st.selectbox("Type Specialization", TYPES)
        
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("Generate Gym Leader Team"):
        with st.spinner("Crunching stats..."):
            team = generate_team(selected_region, selected_type)
            if team is not None:
                st.success(f"Team successfully generated and saved!")
                # Store the generated team in session state for later download
                st.session_state['gym_leader_team'] = team
            else:
                st.error("Not enough Pokémon found matching these criteria.")

    # Persistent display of Gym Leader team after generation
    if st.session_state.get('gym_leader_team') is not None:
        team_df = st.session_state['gym_leader_team']
        st.subheader("Gym Leader Team")
        
        model_name = team_df['model_used'].iloc[0] if 'model_used' in team_df.columns else "Rule-Based Selection"
        explanation = team_df['explanation'].iloc[0] if 'explanation' in team_df.columns else "Standard selection criteria."
        
        st.markdown(f"""
        <div class="pokedex-card" style="padding:20px; margin-bottom:15px;">
            <div class="pokedex-card-inner">
                <h4 style="margin-top:0; color:#EF4444;">🧠 Engine Insights</h4>
                <strong>Model Used:</strong> {model_name}<br>
                <strong>Explanation:</strong> {explanation}
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        display_cols = [c for c in team_df.columns if c not in ['model_used', 'explanation']]
        st.dataframe(team_df[display_cols], use_container_width=True)
        
        showdown_text = df_to_showdown(team_df)
        st.download_button(
            label="Download Showdown Team (.txt)",
            data=showdown_text,
            file_name="gym_leader_team.txt",
            mime="text/plain"
        )



elif page == "Challenger Selection":
    # Initialize session state for persisted challenger team
    if 'challenger_team' not in st.session_state:
        st.session_state['challenger_team'] = None
    if 'csv_gl_team' not in st.session_state:
        st.session_state['csv_gl_team'] = None

    st.title("⚔️ Challenger Selection Engine")
    st.markdown("Find the optimal counter-team to defeat the Gym Leader.")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Two modes ────────────────────────────────────────────────────────────
    tab_db, tab_csv = st.tabs(["📂 From Database (Our Team Engine)", "📤 From CSV (Rival Gym Leader)"])

    # ── TAB 1 : existing database-driven flow ────────────────────────────────
    with tab_db:
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Gym Leader Team (Latest from DB)")
            gl_team = get_latest_gl_team()
            if gl_team:
                df_gl = pd.DataFrame(gl_team)
                st.dataframe(df_gl[['pokemon_name', 'type_1', 'type_2']], hide_index=True)
            else:
                st.warning("No Gym Leader team found in database.")

        with col2:
            st.subheader("Challenger Region (3ISC)")
            challenger_region = st.selectbox("Region Pool", ["Johto", "Kalos", "Alola"], key="db_region")

            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Find Counter Team", key="db_counter"):
                if not gl_team:
                    st.error("Cannot select challenger without a Gym Leader team!")
                else:
                    with st.spinner("Analyzing matchups..."):
                        top_6 = select_challenger_team(gl_team, challenger_region, section="3ISC")
                        if top_6 is not None:
                            st.success("Challenger team selected and saved!")
                            st.session_state['challenger_team'] = top_6

        if st.session_state.get('challenger_team') is not None:
            chall_team = st.session_state['challenger_team']
            st.subheader("Recommended Challenger Team")
            model_used = chall_team['model_used'].iloc[0] if 'model_used' in chall_team.columns else "Type/Stat/Speed Scoring Algorithm"
            st.markdown(f"""
            <div class="pokedex-card" style="padding:20px; margin-bottom:15px;">
                <div class="pokedex-card-inner">
                    <h4 style="margin-top:0; color:#EF4444;">🧠 Engine Insights</h4>
                    <strong>Model Used:</strong> {model_used}
                </div>
            </div>
            """, unsafe_allow_html=True)
            st.dataframe(chall_team[['pokemon_name', 'native_region', 'type_1', 'counter_score', 'advantage_explanation']],
                         use_container_width=True)
            st.download_button("Download Challenger Team (.txt)", df_to_showdown(chall_team),
                               file_name="challenger_team.txt", mime="text/plain", key="dl_db")

    # ── TAB 2 : CSV upload from a rival gym leader ───────────────────────────
    with tab_csv:
        st.subheader("📤 Import Rival Gym Leader Team via CSV")
        st.markdown("""
        <div class="pokedex-card" style="padding:18px; margin-bottom:18px; font-size:0.92em;">
            <div class="pokedex-card-inner">
                <strong style="color:#F8D030;">📋 Expected CSV columns:</strong><br>
                <code>pokemon_id, pokemon_name, native_region, generation, type_1, type_2,
                hp, attack, defense, special_attack, special_defense, speed</code><br><br>
                Optional extra columns (<code>abilities</code>, <code>moves</code>, <code>restricted_status</code>)
                are accepted and used when available. The rival gym leader just needs to share their
                <strong>pokemon_data_filtered.csv</strong> (or a 6-row slice of it).
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Required columns that must exist in the uploaded file
        REQUIRED_CSV_COLS = {
            'pokemon_name', 'type_1',
            'hp', 'attack', 'defense',
            'special_attack', 'special_defense', 'speed'
        }

        uploaded_file = st.file_uploader(
            "Upload the rival's CSV file",
            type=["csv"],
            key="csv_uploader",
            help="Upload the gym leader's team CSV. Must contain at minimum: pokemon_name, type_1, hp, attack, defense, special_attack, special_defense, speed."
        )

        if uploaded_file is not None:
            try:
                rival_df = pd.read_csv(uploaded_file)
                rival_df.columns = [c.strip().lower() for c in rival_df.columns]

                # ── Validation ───────────────────────────────────────────────
                missing_cols = REQUIRED_CSV_COLS - set(rival_df.columns)
                if missing_cols:
                    st.error(f"❌ CSV is missing required columns: **{', '.join(sorted(missing_cols))}**")
                    st.stop()

                # Drop restricted Pokémon if the column exists
                if 'restricted_status' in rival_df.columns:
                    before = len(rival_df)
                    rival_df = rival_df[rival_df['restricted_status'].astype(str).str.lower().isin(['false', '0', 'no'])]
                    removed = before - len(rival_df)
                    if removed:
                        st.warning(f"⚠️ {removed} restricted Pokémon were automatically removed from the CSV.")

                if rival_df.empty:
                    st.error("No valid (non-restricted) Pokémon found in the uploaded file.")
                    st.stop()

                # ── Preview ──────────────────────────────────────────────────
                preview_cols = [c for c in ['pokemon_name', 'native_region', 'type_1', 'type_2',
                                             'hp', 'attack', 'defense',
                                             'special_attack', 'special_defense', 'speed']
                                if c in rival_df.columns]

                st.success(f"✅ CSV loaded — **{len(rival_df)} Pokémon** found.")
                st.markdown("**Preview of uploaded team:**")
                st.dataframe(rival_df[preview_cols].head(10), use_container_width=True)

                if len(rival_df) > 6:
                    st.info(f"ℹ️ The CSV has {len(rival_df)} rows. The engine will treat **all of them** as the gym leader's pool and score your counter team against their full lineup.")

                # Store parsed team in session state
                st.session_state['csv_gl_team'] = rival_df.to_dict('records')

            except Exception as e:
                st.error(f"Failed to read CSV: {e}")

        # ── Counter-team generation ──────────────────────────────────────────
        if st.session_state.get('csv_gl_team'):
            st.markdown("<hr>", unsafe_allow_html=True)
            col_a, col_b = st.columns(2)
            with col_a:
                st.markdown("**Your Section (3ISC) — Challenger Region:**")
                csv_challenger_region = st.selectbox("Region Pool", ["Johto", "Kalos", "Alola"], key="csv_region")
            with col_b:
                rival_gl_label = st.text_input("Rival Gym Leader Name (optional)", "Rival GL", key="csv_gl_name")

            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("⚔️ Generate Counter Team vs Rival CSV", key="csv_counter"):
                with st.spinner("Analyzing type matchups against rival team..."):
                    try:
                        csv_top_6 = select_challenger_team(
                            st.session_state['csv_gl_team'],
                            csv_challenger_region,
                            section="3ISC",
                            group_name=f"vs {rival_gl_label}"
                        )
                        if csv_top_6 is not None:
                            st.session_state['csv_challenger_team'] = csv_top_6
                            st.success(f"✅ Counter team generated against **{rival_gl_label}**'s CSV team!")
                    except Exception as e:
                        st.error(f"Engine error: {e}")

        if st.session_state.get('csv_challenger_team') is not None:
            csv_chall = st.session_state['csv_challenger_team']
            st.subheader("🏆 Recommended Counter Team")
            model_used_csv = csv_chall['model_used'].iloc[0] if 'model_used' in csv_chall.columns else "Type/Stat/Speed Scoring Algorithm"
            st.markdown(f"""
            <div class="pokedex-card" style="padding:20px; margin-bottom:15px;">
                <div class="pokedex-card-inner">
                    <h4 style="margin-top:0; color:#EF4444;">🧠 Engine Insights</h4>
                    <strong>Model Used:</strong> {model_used_csv}<br>
                    <strong>Counter against:</strong> Rival Gym Leader CSV import
                </div>
            </div>
            """, unsafe_allow_html=True)
            st.dataframe(
                csv_chall[['pokemon_name', 'native_region', 'type_1', 'counter_score', 'advantage_explanation']],
                use_container_width=True
            )
            st.download_button(
                "📥 Download Counter Team (.txt)",
                df_to_showdown(csv_chall),
                file_name="counter_team_vs_rival.txt",
                mime="text/plain",
                key="dl_csv"
            )

elif page == "Battle Prediction":
    st.title("🔮 Battle Prediction Engine")
    st.markdown("Predict the winner based on advanced type coverage and stat metrics.")
    
    st.markdown("<br>", unsafe_allow_html=True)
    match_id = st.text_input("Match ID", value=f"match_{uuid.uuid4().hex[:6]}")
    
    col1, col2 = st.columns(2)
    with col1:
        gl_name = st.text_input("Gym Leader Name", "Leader Lt. Surge")
        st.caption("Latest GL Team from DB:")
        gl_team = get_latest_gl_team()
        if gl_team:
            st.write(", ".join([p['pokemon_name'].capitalize() for p in gl_team]))
            
    with col2:
        challenger_name = st.text_input("Challenger Name", "Challenger Ash")
        st.caption("Latest Challenger Team from DB:")
        chall_team = get_latest_challenger_team()
        if chall_team:
            st.write(", ".join([p['pokemon_name'].capitalize() for p in chall_team]))
            
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("Predict Outcome"):
        if not gl_team or not chall_team:
            st.error("Teams not found in DB.")
        else:
            with st.spinner("Running prediction model..."):
                pred_winner, conf, reason = predict_battle(match_id, gl_name, challenger_name, 
                                                         [p['pokemon_name'] for p in gl_team], 
                                                         [p['pokemon_name'] for p in chall_team])
                
                # Big UI for prediction
                st.markdown(f"""
                <div class="pokedex-card" style="padding:30px; margin-top:20px; text-align:center;">
                    <div class="pokedex-card-inner">
                        <h2 style="color:#E2E8F0; margin-bottom:0; font-family:'Exo 2',sans-serif;">PREDICTED WINNER</h2>
                        <h1 style="color:#EF4444; font-size:5em; margin:10px 0; text-transform:uppercase; font-family:'Exo 2',sans-serif;">{pred_winner}</h1>
                        <h3 style="color:#F8D030; font-size:2em; font-family:'Exo 2',sans-serif;">Confidence: {conf:.1f}%</h3>
                        <p style="font-size:1.2em; color:#94A3B8;"><em>{reason}</em></p>
                    </div>
                </div>
                """, unsafe_allow_html=True)

elif page == "Ground Truth":
    st.title("📝 Ground Truth Recorder")
    st.markdown("Log actual battle results after they conclude.")
    
    conn = sqlite3.connect('pokeday2.db')
    pending = pd.read_sql_query("""
        SELECT match_id, gym_leader, challenger, predicted_winner 
        FROM prediction 
        WHERE match_id NOT IN (SELECT match_id FROM ground_truth)
    """, conn)
    conn.close()
    
    st.markdown("<br>", unsafe_allow_html=True)
    if pending.empty:
        st.info("No pending predictions to resolve.")
    else:
        selected_match = st.selectbox("Select Pending Match", pending['match_id'].tolist())
        match_info = pending[pending['match_id'] == selected_match].iloc[0]
        
        st.markdown(f"""
        <div class="pokedex-card" style="padding:15px; margin-bottom:20px;">
            <div class="pokedex-card-inner">
                <h4 style="color:#E2E8F0;">Match: {match_info['gym_leader']} vs {match_info['challenger']}</h4>
                <p style="color:#F8D030; font-weight:bold;">Predicted Winner: {match_info['predicted_winner']}</p>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        actual_winner = st.text_input("Actual Winner Name")
        col1, col2 = st.columns(2)
        score = col1.text_input("Final Score", "2-0")
        turns = col2.number_input("Number of Turns", min_value=1, value=15)
        
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Save Result"):
            if not actual_winner:
                st.error("Please enter the actual winner.")
            else:
                correct = record_ground_truth(selected_match, actual_winner, score, turns)
                if correct:
                    st.success("Result Saved! Prediction was CORRECT! 🎉")
                    st.balloons()
                else:
                    st.warning("Result Saved! Prediction was INCORRECT. 😞")

elif page == "Analytics":
    st.title("📈 Analytics Dashboard")
    st.markdown("Evaluate engine performance and battle statistics.")
    
    conn = sqlite3.connect('pokeday2.db')
    try:
        results = pd.read_sql_query("""
            SELECT p.match_id, p.predicted_winner, p.gym_leader, p.challenger, 
                   g.actual_winner, g.correct_prediction 
            FROM ground_truth g
            JOIN prediction p ON g.match_id = p.match_id
        """, conn)
    except Exception as e:
        results = pd.DataFrame()
    conn.close()
    
    if results.empty:
        st.info("Not enough data to display analytics yet.")
    else:
        total_count = len(results)
        correct_count = results['correct_prediction'].sum()
        accuracy = (correct_count / total_count) * 100 if total_count > 0 else 0
        
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Battles", total_count)
        col2.metric("Correct Predictions", correct_count)
        col3.metric("Accuracy", f"{accuracy:.1f}%")
        
        # Calculate Metrics (Assuming Challenger = Positive Class)
        # We need to determine if prediction/actual was challenger or gym leader
        results['predicted_is_challenger'] = (results['predicted_winner'].str.lower() == results['challenger'].str.lower())
        results['actual_is_challenger'] = (results['actual_winner'].str.lower() == results['challenger'].str.lower())
        
        TP = sum((results['predicted_is_challenger'] == True) & (results['actual_is_challenger'] == True))
        FP = sum((results['predicted_is_challenger'] == True) & (results['actual_is_challenger'] == False))
        TN = sum((results['predicted_is_challenger'] == False) & (results['actual_is_challenger'] == False))
        FN = sum((results['predicted_is_challenger'] == False) & (results['actual_is_challenger'] == True))
        
        precision = TP / (TP + FP) if (TP + FP) > 0 else 0
        recall = TP / (TP + FN) if (TP + FN) > 0 else 0
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
        
        st.markdown("<hr>", unsafe_allow_html=True)
        st.subheader("Model Evaluation Metrics")
        mcol1, mcol2, mcol3 = st.columns(3)
        mcol1.metric("Precision", f"{precision:.2f}")
        mcol2.metric("Recall", f"{recall:.2f}")
        mcol3.metric("F1-Score", f"{f1_score:.2f}")
        
        st.markdown("<hr>", unsafe_allow_html=True)
        st.subheader("Confusion Matrix")
        
        cm_data = [[TN, FP], [FN, TP]]
        fig_cm = go.Figure(data=go.Heatmap(
                   z=cm_data,
                   x=['Predicted GL', 'Predicted Chall'],
                   y=['Actual GL', 'Actual Chall'],
                   colorscale='Viridis',
                   text=cm_data,
                   texttemplate="%{text}",
                   textfont={"size":20}))
        fig_cm.update_layout(
            paper_bgcolor='rgba(0,0,0,0)', 
            plot_bgcolor='rgba(0,0,0,0)', 
            font=dict(color='white'),
            title='Confusion Matrix (Challenger vs Gym Leader)'
        )
        st.plotly_chart(fig_cm, use_container_width=True)



