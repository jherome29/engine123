# engine123 UI Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the teal/pink Streamlit CSS and inline HTML panels in `app.py` with Lloyd's pokemon-data-engine dark/red aesthetic — no logic changes.

**Architecture:** Single-file edit to `app.py`. Two categories: (1) replace the `<style>` block injected via `st.markdown()` at lines 174–229 with Lloyd's full design system CSS; (2) rewrite 6 inline HTML `<div>` panels to use the `pokedex-card` class defined in that CSS. No Python logic, no new files.

**Tech Stack:** Streamlit, CSS (injected via `st.markdown(unsafe_allow_html=True)`), Google Fonts CDN

---

### Task 1: Replace CSS injection block (lines 174–229)

**Files:**
- Modify: `engine123/app.py:174-229`

- [ ] **Step 1: Replace the entire `st.markdown("""<style>...</style>""")` block**

Find lines 174–229 in `app.py` — the block starting with:
```python
st.markdown("""
<style>
    /* Global Styles */
    .stApp {
```
and ending with:
```python
</style>
""", unsafe_allow_html=True)
```

Replace the entire block with:

```python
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
```

- [ ] **Step 2: Run app and verify CSS applies**

```bash
cd engine123
streamlit run app.py
```

Open browser. Check:
- Background is solid dark `#0a0e1a` (not teal gradient)
- Sidebar has dark red gradient + red right border
- "Generate Gym Leader Team" button is red with glow
- Headers (h1/h2/h3) are gold `#F8D030`
- Scrollbar thumb is red

If sidebar background does not apply: add `backdrop-filter: none !important;` to the `[data-testid="stSidebar"]` rule.

- [ ] **Step 3: Commit**

```bash
git add engine123/app.py
git commit -m "style: replace CSS injection block with Lloyd's dark/red design system"
```

---

### Task 2: Rewrite Team Engine and Challenger DB Engine Insights panels

**Files:**
- Modify: `engine123/app.py:298-304` (Team Engine panel)
- Modify: `engine123/app.py:365-371` (Challenger DB panel)

- [ ] **Step 1: Replace Team Engine "Engine Insights" panel (around line 298)**

Find:
```python
        st.markdown(f"""
        <div style='background-color: rgba(255, 255, 255, 0.1); padding: 15px; border-radius: 8px; margin-bottom: 15px; border-left: 4px solid #f7d794;'>
            <h4 style='margin-top: 0; color: #f7d794;'>🧠 Engine Insights</h4>
            <strong>Model Used:</strong> {model_name}<br>
            <strong>Explanation:</strong> {explanation}
        </div>
        """, unsafe_allow_html=True)
```

Replace with:
```python
        st.markdown(f"""
        <div class="pokedex-card" style="padding:20px; margin-bottom:15px;">
            <div class="pokedex-card-inner">
                <h4 style="margin-top:0; color:#EF4444;">🧠 Engine Insights</h4>
                <strong>Model Used:</strong> {model_name}<br>
                <strong>Explanation:</strong> {explanation}
            </div>
        </div>
        """, unsafe_allow_html=True)
```

- [ ] **Step 2: Replace Challenger DB "Engine Insights" panel (around line 365)**

Find:
```python
            st.markdown(f"""
            <div style='background-color: rgba(255,255,255,0.1); padding: 15px; border-radius: 8px;
                        margin-bottom: 15px; border-left: 4px solid #1dd1a1;'>
                <h4 style='margin-top:0; color:#1dd1a1;'>🧠 Engine Insights</h4>
                <strong>Model Used:</strong> {model_used}
            </div>
            """, unsafe_allow_html=True)
```

Replace with:
```python
            st.markdown(f"""
            <div class="pokedex-card" style="padding:20px; margin-bottom:15px;">
                <div class="pokedex-card-inner">
                    <h4 style="margin-top:0; color:#EF4444;">🧠 Engine Insights</h4>
                    <strong>Model Used:</strong> {model_used}
                </div>
            </div>
            """, unsafe_allow_html=True)
```

- [ ] **Step 3: Run app and verify panels on Team Engine and Challenger Selection pages**

```bash
streamlit run app.py
```

Navigate to "Team Engine" page, generate a team. Check:
- Insight panel has dark `#111827` bg
- Animated red→purple gradient bar visible at top of panel
- Faint scanlines visible over panel
- "🧠 Engine Insights" h4 is red `#EF4444`

Navigate to "Challenger Selection" → "From Database" tab. Run counter team. Same checks.

- [ ] **Step 4: Commit**

```bash
git add engine123/app.py
git commit -m "style: rewrite Team Engine and Challenger DB insight panels to pokedex-card"
```

---

### Task 3: Rewrite CSV panels

**Files:**
- Modify: `engine123/app.py:381-390` (CSV info panel)
- Modify: `engine123/app.py:478-485` (CSV Engine Insights panel)

- [ ] **Step 1: Replace CSV info panel (around line 381)**

Find:
```python
        st.markdown("""
        <div style='background: rgba(255,255,255,0.08); padding: 14px; border-radius: 8px;
                    border-left: 4px solid #feca57; margin-bottom: 18px; font-size: 0.92em;'>
            <strong>📋 Expected CSV columns:</strong><br>
            <code>pokemon_id, pokemon_name, native_region, generation, type_1, type_2,
            hp, attack, defense, special_attack, special_defense, speed</code><br><br>
            Optional extra columns (<code>abilities</code>, <code>moves</code>, <code>restricted_status</code>)
            are accepted and used when available. The rival gym leader just needs to share their
            <strong>pokemon_data_filtered.csv</strong> (or a 6-row slice of it).
        </div>
        """, unsafe_allow_html=True)
```

Replace with:
```python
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
```

- [ ] **Step 2: Replace CSV Engine Insights panel (around line 478)**

Find:
```python
            st.markdown(f"""
            <div style='background: rgba(255,255,255,0.1); padding: 15px; border-radius: 8px;
                        margin-bottom: 15px; border-left: 4px solid #ff9ff3;'>
                <h4 style='margin-top:0; color:#ff9ff3;'>🧠 Engine Insights</h4>
                <strong>Model Used:</strong> {model_used_csv}<br>
                <strong>Counter against:</strong> Rival Gym Leader CSV import
            </div>
            """, unsafe_allow_html=True)
```

Replace with:
```python
            st.markdown(f"""
            <div class="pokedex-card" style="padding:20px; margin-bottom:15px;">
                <div class="pokedex-card-inner">
                    <h4 style="margin-top:0; color:#EF4444;">🧠 Engine Insights</h4>
                    <strong>Model Used:</strong> {model_used_csv}<br>
                    <strong>Counter against:</strong> Rival Gym Leader CSV import
                </div>
            </div>
            """, unsafe_allow_html=True)
```

- [ ] **Step 3: Run app and verify CSV tab panels**

```bash
streamlit run app.py
```

Navigate to "Challenger Selection" → "From CSV" tab. Check:
- CSV info panel has dark bg, animated gradient bar, gold "📋 Expected CSV columns:" label
- Upload a CSV file, generate counter team. CSV Engine Insights panel shows pokedex-card styling with red h4.

- [ ] **Step 4: Commit**

```bash
git add engine123/app.py
git commit -m "style: rewrite CSV info and CSV Engine Insights panels to pokedex-card"
```

---

### Task 4: Rewrite Battle Prediction and Ground Truth panels

**Files:**
- Modify: `engine123/app.py:531-538` (Battle Prediction winner panel)
- Modify: `engine123/app.py:559-564` (Ground Truth match info panel)

- [ ] **Step 1: Replace Battle Prediction winner panel (around line 531)**

Find:
```python
                st.markdown(f"""
                <div style="background: rgba(0,0,0,0.6); padding: 30px; border-radius: 15px; text-align: center; border: 2px solid #1dd1a1; margin-top: 20px;">
                    <h2 style="color: white; margin-bottom: 0;">PREDICTED WINNER</h2>
                    <h1 style="color: #1dd1a1; font-size: 5em; margin: 10px 0; text-transform: uppercase;">{pred_winner}</h1>
                    <h3 style="color: #feca57; font-size: 2em;">Confidence: {conf:.1f}%</h3>
                    <p style="font-size: 1.2em; color: #c8d6e5;"><em>{reason}</em></p>
                </div>
                """, unsafe_allow_html=True)
```

Replace with:
```python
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
```

- [ ] **Step 2: Replace Ground Truth match info panel (around line 559)**

Find:
```python
        st.markdown(f"""
        <div style="background: rgba(255,255,255,0.1); padding: 15px; border-radius: 10px; margin-bottom: 20px;">
            <h4>Match: {match_info['gym_leader']} vs {match_info['challenger']}</h4>
            <p style="color: #feca57; font-weight: bold;">Predicted Winner: {match_info['predicted_winner']}</p>
        </div>
        """, unsafe_allow_html=True)
```

Replace with:
```python
        st.markdown(f"""
        <div class="pokedex-card" style="padding:15px; margin-bottom:20px;">
            <div class="pokedex-card-inner">
                <h4 style="color:#E2E8F0;">Match: {match_info['gym_leader']} vs {match_info['challenger']}</h4>
                <p style="color:#F8D030; font-weight:bold;">Predicted Winner: {match_info['predicted_winner']}</p>
            </div>
        </div>
        """, unsafe_allow_html=True)
```

- [ ] **Step 3: Run app and verify Battle Prediction and Ground Truth pages**

```bash
streamlit run app.py
```

Navigate to "Battle Prediction". Enter match ID, names, click "Predict Outcome". Check:
- Winner panel has dark bg + animated gradient bar
- Winner name is red `#EF4444` (large font)
- Confidence is gold `#F8D030`
- Reason text is muted `#94A3B8`

Navigate to "Ground Truth". Select a pending match (if any). Check:
- Match info panel has dark bg + animated gradient bar
- "Predicted Winner:" text is gold `#F8D030`

- [ ] **Step 4: Final full-app verification**

```bash
streamlit run app.py
```

Walk all 5 pages in order: Team Engine → Challenger Selection → Battle Prediction → Ground Truth → Analytics. Check:
- No Python errors in terminal
- No layout breaks (columns, tabs still work)
- All 6 pokedex-card panels show gradient bar animation
- Metrics on Analytics page show red values
- Confusion matrix chart (Plotly) still renders

- [ ] **Step 5: Final commit**

```bash
git add engine123/app.py
git commit -m "style: rewrite Battle Prediction and Ground Truth panels to pokedex-card

Completes Lloyd design port — all 6 inline HTML panels now use pokedex-card
class with animated gradient top bar and scanline overlay."
```
