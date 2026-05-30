# engine123 UI Redesign — Design Spec

**Date:** 2026-05-30
**Scope:** `app.py` CSS/HTML restyle only — zero feature or logic changes
**Goal:** Port Lloyd's `pokemon-data-engine` design language into Jherome's Streamlit app

---

## 1. What Changes

Single file: `app.py`

Two categories of edits:
1. **CSS injection block** (lines 174–229) — full replacement
2. **6 inline HTML `<div>` panels** — restyle to `pokedex-card` class

Nothing else changes. No Python logic, no imports, no layout restructuring.

---

## 2. Design Tokens (sourced from Lloyd's `pokemon-theme.css`)

| Token | Value |
|---|---|
| Background | `#0a0e1a` (solid midnight, no gradient) |
| Panel bg | `#111827` |
| Elevated surface | `#1a2235` |
| Primary accent | `#EF4444` (red) |
| Red glow | `rgba(239,68,68,0.35)` |
| Red dark | `#B91C1C` |
| Gold | `#F8D030` |
| Text | `#E2E8F0` |
| Text muted | `#94A3B8` |
| Font pixel | `'Press Start 2P'`, monospace |
| Font body | `'Exo 2'`, system-ui, sans-serif |

---

## 3. CSS Injection Block (replaces lines 174–229)

### 3a. Google Fonts Import
```css
@import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&family=Exo+2:ital,wght@0,100..900;1,100..900&display=swap');
```

### 3b. Rule Groups

| Selector | Change |
|---|---|
| `.stApp` | `background: #0a0e1a`, `color: #E2E8F0`, `font-family: Exo 2` |
| `h1, h2, h3` | `color: #F8D030`, no text-shadow |
| `.stButton>button` | `background: #EF4444`, white text, `border-radius: 8px`, `box-shadow: 0 4px 14px rgba(239,68,68,0.35)` |
| `.stButton>button:hover` | `background: #B91C1C`, stronger glow |
| `[data-testid="stSidebar"]` | `linear-gradient(180deg, #8B0000 0%, #6B0000 4%, #0f1420 8%, #0a0e1a 100%)`, `border-right: 3px solid #B71C1C` |
| `[data-testid="stDataFrame"]` | `background: #111827`, no glow |
| `[data-testid="stMetricValue"]` | `color: #EF4444` |
| `[data-testid="stMetricLabel"]` | `color: #94A3B8` |
| Input/select focus | `border-color: #EF4444`, `box-shadow: 0 0 0 3px rgba(239,68,68,0.35)` |
| Tab active underline | `background: #EF4444` |
| `st.info/success/warning/error` | dark `#111827` bg, colored left border only |
| DataFrame header | `background: rgba(239,68,68,0.08)`, uppercase text |
| DataFrame row hover | `box-shadow: inset 3px 0 0 #EF4444` |
| Scrollbar thumb | `background: #EF4444` |

### 3c. `.pokedex-card` Class

```css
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
```

---

## 4. Inline HTML Panel Rewrites (6 divs)

All 6 panels change from raw `style="..."` inline to `class="pokedex-card"` wrapper.

**Template:**
```html
<div class="pokedex-card" style="padding:20px; margin-bottom:15px;">
  <div class="pokedex-card-inner">
    <!-- existing content, with color tokens updated -->
  </div>
</div>
```

### Panel-by-panel color token updates

| Panel | Location | Color changes inside |
|---|---|---|
| Team Engine "Engine Insights" | line 298 | `h4` color `#f7d794` → `#EF4444` |
| Challenger DB "Engine Insights" | line 365 | `h4` color `#1dd1a1` → `#EF4444` |
| CSV info panel | line 381 | border-left `#feca57` → `#F8D030` |
| CSV "Engine Insights" | line 478 | `h4` color `#ff9ff3` → `#EF4444` |
| Battle Prediction winner | line 531 | winner name `#1dd1a1` → `#EF4444`; confidence `#feca57` → `#F8D030`; remove old `border: 2px solid #1dd1a1` |
| Ground Truth match info | line 559 | predicted winner text `#feca57` → `#F8D030` |

---

## 5. Constraints

- No Python logic changes
- No new files
- No new `st.markdown()` wrappers around native Streamlit components
- Google Fonts loads from CDN — requires internet at app start
- Streamlit CSS selector targets (`[data-testid="..."]`) may need `!important` on some properties due to Streamlit's inline style injection

---

## 6. Out of Scope

- Pokeball spinner (replaces `st.spinner`) — future enhancement
- `◆ SECTION NAME` pixel font section labels — future enhancement  
- Global scanline overlay div — future enhancement
- Any analytics chart restyling (Plotly charts have their own theming)

---

## 7. Success Criteria

- App background is solid `#0a0e1a` (not teal gradient)
- Sidebar has dark red gradient + red right border
- All buttons are red with glow
- All 6 insight/info panels show animated gradient top bar + scanlines
- Fonts render as Exo 2 (body) and Press Start 2P where applied
- No layout breaks, no Python errors
- All 5 pages function identically to before
