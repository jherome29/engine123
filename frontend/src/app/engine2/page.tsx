'use client';

import React, { useEffect, useRef, useState } from 'react';
import { TypeBadge } from '@/components/ui/TypeBadge';
import { LoadingSpinner } from '@/components/ui/LoadingSpinner';
import { CounterScoreBar } from '@/components/engines/CounterScoreBar';
import { MatchupTable } from '@/components/engines/MatchupTable';
import { AuthGuard } from '@/components/ui/AuthGuard';
import { api } from '@/lib/api';
import type { Engine2Response, TeamStatEntry } from '@/types';

/* ── Type colour map ─────────────────────────────────────────────── */
const TYPE_COLORS: Record<string, { primary: string; bg: string; glow: string }> = {
  Normal:   { primary: '#A8A878', bg: 'rgba(168,168,120,0.10)', glow: 'rgba(168,168,120,0.35)' },
  Fire:     { primary: '#F08030', bg: 'rgba(240,128,48,0.10)',  glow: 'rgba(240,128,48,0.40)' },
  Water:    { primary: '#6890F0', bg: 'rgba(104,144,240,0.10)', glow: 'rgba(104,144,240,0.40)' },
  Grass:    { primary: '#78C850', bg: 'rgba(120,200,80,0.10)',  glow: 'rgba(120,200,80,0.35)' },
  Electric: { primary: '#F8D030', bg: 'rgba(248,208,48,0.10)',  glow: 'rgba(248,208,48,0.45)' },
  Ice:      { primary: '#98D8D8', bg: 'rgba(152,216,216,0.10)', glow: 'rgba(152,216,216,0.35)' },
  Fighting: { primary: '#C03028', bg: 'rgba(192,48,40,0.10)',   glow: 'rgba(192,48,40,0.40)' },
  Poison:   { primary: '#A040A0', bg: 'rgba(160,64,160,0.10)',  glow: 'rgba(160,64,160,0.40)' },
  Ground:   { primary: '#E0C068', bg: 'rgba(224,192,104,0.10)', glow: 'rgba(224,192,104,0.35)' },
  Flying:   { primary: '#A890F0', bg: 'rgba(168,144,240,0.10)', glow: 'rgba(168,144,240,0.40)' },
  Psychic:  { primary: '#F85888', bg: 'rgba(248,88,136,0.10)',  glow: 'rgba(248,88,136,0.40)' },
  Bug:      { primary: '#A8B820', bg: 'rgba(168,184,32,0.10)',  glow: 'rgba(168,184,32,0.35)' },
  Rock:     { primary: '#B8A038', bg: 'rgba(184,160,56,0.10)',  glow: 'rgba(184,160,56,0.35)' },
  Ghost:    { primary: '#705898', bg: 'rgba(112,88,152,0.10)',  glow: 'rgba(112,88,152,0.45)' },
  Dragon:   { primary: '#7038F8', bg: 'rgba(112,56,248,0.10)',  glow: 'rgba(112,56,248,0.45)' },
  Dark:     { primary: '#705848', bg: 'rgba(112,88,72,0.12)',   glow: 'rgba(112,88,72,0.35)' },
  Steel:    { primary: '#B8B8D0', bg: 'rgba(184,184,208,0.10)', glow: 'rgba(184,184,208,0.35)' },
  Fairy:    { primary: '#EE99AC', bg: 'rgba(238,153,172,0.10)', glow: 'rgba(238,153,172,0.40)' },
};

const BLUE = { primary: '#6890F0', bg: 'rgba(104,144,240,0.08)', glow: 'rgba(104,144,240,0.2)' };

const REQUIRED_COLS = ['pokemon_name', 'type_1', 'hp', 'attack', 'defense', 'special_attack', 'special_defense', 'speed'];

/* ── CSV parser ─────────────────────────────────────────────────── */
function parseCSV(text: string): Record<string, string>[] {
  const lines = text.split(/\r?\n/).filter((l) => l.trim());
  if (lines.length < 2) return [];
  const headers = lines[0].split(',').map((h) => h.trim().toLowerCase().replace(/\s+/g, '_'));
  return lines.slice(1).map((line) => {
    const vals = line.split(',').map((v) => v.trim());
    return Object.fromEntries(headers.map((h, i) => [h, vals[i] ?? '']));
  });
}

function isRestricted(row: Record<string, string>): boolean {
  const v = (row['restricted_status'] ?? '').toLowerCase().trim();
  return v === '1' || v === 'true' || v === 'restricted';
}

/* ── Dominant type helper ────────────────────────────────────────── */
function detectDominantType(types: string[]): string {
  if (!types.length) return 'Normal';
  const freq: Record<string, number> = {};
  for (const t of types) {
    const c = t.charAt(0).toUpperCase() + t.slice(1).toLowerCase();
    freq[c] = (freq[c] ?? 0) + 1;
  }
  return Object.entries(freq).sort((a, b) => b[1] - a[1])[0][0] ?? 'Normal';
}

/* ── Arena background ────────────────────────────────────────────── */
function ArenaBackground({ tc }: { tc: { primary: string; bg: string } }) {
  return (
    <div aria-hidden="true" className="pk-arena-bg">
      <svg width="100%" height="100%" style={{ position: 'absolute', inset: 0, opacity: 0.03 }}>
        <defs>
          <pattern id="e2-tiles" x="0" y="0" width="40" height="40" patternUnits="userSpaceOnUse">
            <rect width="20" height="20" fill={tc.primary} />
            <rect x="20" y="20" width="20" height="20" fill={tc.primary} />
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#e2-tiles)" />
      </svg>
      <div style={{ position: 'absolute', inset: 0, background: `radial-gradient(ellipse 60% 40% at 50% 50%, ${tc.bg} 0%, transparent 70%)` }} />
      <div style={{ position: 'absolute', inset: 0, background: 'linear-gradient(to bottom, rgba(10,14,26,0.6) 0%, transparent 35%, transparent 65%, rgba(10,14,26,0.6) 100%)' }} />
    </div>
  );
}

const ALL_POKEMON_NAMES = [
  'bulbasaur','ivysaur','venusaur','charmander','charmeleon','charizard','squirtle','wartortle','blastoise',
  'pikachu','raichu','sandshrew','sandslash','nidoran-f','nidoran-m','nidorina','nidorino','nidoqueen','nidoking',
  'clefairy','clefable','vulpix','ninetales','jigglypuff','wigglytuff','zubat','golbat','oddish','gloom','vileplume',
  'paras','parasect','venonat','venomoth','diglett','dugtrio','meowth','persian','psyduck','golduck','mankey','primeape',
  'growlithe','arcanine','poliwag','poliwhirl','poliwrath','abra','kadabra','alakazam','machop','machoke','machamp',
  'bellsprout','weepinbell','victreebel','tentacool','tentacruel','geodude','graveler','golem','ponyta','rapidash',
  'slowpoke','slowbro','magnemite','magneton','farfetchd','doduo','dodrio','seel','dewgong','grimer','muk',
  'shellder','cloyster','gastly','haunter','gengar','onix','drowzee','hypno','krabby','kingler','voltorb','electrode',
  'exeggcute','exeggutor','cubone','marowak','hitmonlee','hitmonchan','lickitung','koffing','weezing','rhyhorn','rhydon',
  'chansey','tangela','kangaskhan','horsea','seadra','goldeen','seaking','staryu','starmie','mr-mime','scyther','jynx',
  'electabuzz','magmar','pinsir','tauros','magikarp','gyarados','lapras','ditto','eevee','vaporeon','jolteon','flareon',
  'porygon','omanyte','omastar','kabuto','kabutops','aerodactyl','snorlax','articuno','zapdos','moltres','dratini',
  'dragonair','dragonite','mewtwo','mew',
  'chikorita','bayleef','meganium','cyndaquil','quilava','typhlosion','totodile','croconaw','feraligatr',
  'sentret','furret','hoothoot','noctowl','ledyba','ledian','spinarak','ariados','crobat','chinchou','lanturn',
  'pichu','cleffa','igglybuff','togepi','togetic','natu','xatu','mareep','flaaffy','ampharos','bellossom',
  'marill','azumarill','sudowoodo','politoed','hoppip','skiploom','jumpluff','aipom','sunkern','sunflora',
  'yanma','wooper','quagsire','espeon','umbreon','murkrow','slowking','misdreavus','unown','wobbuffet',
  'girafarig','pineco','forretress','dunsparce','gligar','steelix','snubbull','granbull','qwilfish','scizor',
  'shuckle','heracross','sneasel','teddiursa','ursaring','slugma','magcargo','swinub','piloswine','corsola',
  'remoraid','octillery','delibird','mantine','skarmory','houndour','houndoom','kingdra','phanpy','donphan',
  'porygon2','stantler','smeargle','tyrogue','hitmontop','smoochum','elekid','magby','miltank','blissey',
  'raikou','entei','suicune','larvitar','pupitar','tyranitar','lugia','ho-oh','celebi',
];

function PokemonSlotInput({ index, value, onChange, names }: { readonly index: number; readonly value: string; readonly onChange: (v: string) => void; readonly names?: string[] }) {
  const [open, setOpen] = React.useState(false);
  const closeRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pool = names && names.length > 0 ? names : ALL_POKEMON_NAMES;
  const q = value.trim().toLowerCase();
  const suggestions = open && q.length >= 1
    ? pool.filter(n => n.includes(q)).slice(0, 8)
    : [];

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '0.625rem', flex: 1 }}>
      <span className="pk-slot-number">{index + 1}</span>
      <div style={{ position: 'relative', flex: 1 }}>
        <input
          type="text"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onFocus={() => { if (closeRef.current) clearTimeout(closeRef.current); setOpen(true); }}
          onBlur={() => { closeRef.current = setTimeout(() => setOpen(false), 150); }}
          placeholder={`Pokémon ${index + 1}`}
          className="pk-input"
          style={{ fontSize: '16px', width: '100%' }}
          aria-label={`Opponent Pokémon slot ${index + 1}`}
          autoComplete="off"
        />
        {suggestions.length > 0 && (
          <div style={{ position: 'absolute', top: '100%', left: 0, right: 0, zIndex: 100, background: '#0d1120', border: '1px solid rgba(104,144,240,0.4)', borderRadius: '0 0 0.5rem 0.5rem', overflow: 'hidden', marginTop: '2px', boxShadow: '0 8px 24px rgba(0,0,0,0.6)' }}>
            {suggestions.map(name => (
              <div key={name} onMouseDown={() => { if (closeRef.current) clearTimeout(closeRef.current); onChange(name); setOpen(false); }}
                style={{ padding: '0.4rem 0.625rem', cursor: 'pointer', fontSize: '0.8rem', textTransform: 'capitalize', color: 'var(--pk-text)' }}
                onMouseEnter={e => (e.currentTarget.style.background = 'rgba(104,144,240,0.15)') }
                onMouseLeave={e => (e.currentTarget.style.background = 'transparent') }
              >{name}</div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

/* ── Showdown export helper (client-side) ────────────────────────── */
function buildShowdownText(team: Engine2Response['recommended_team']): string {
  return team.map((p) => {
    const lines = [`${p.name.charAt(0).toUpperCase() + p.name.slice(1)} @ Leftovers`];
    lines.push(`- Tackle`);
    return lines.join('\n');
  }).join('\n\n');
}

/* ── Team VS comparison ──────────────────────────────────────────── */
const STAT_COLS = [
  { key: 'hp',              label: 'HP',    color: '#4ADE80' },
  { key: 'attack',         label: 'Atk',   color: '#F87171' },
  { key: 'defense',        label: 'Def',   color: '#FBBF24' },
  { key: 'special_attack', label: 'SpAtk', color: '#A78BFA' },
  { key: 'special_defense',label: 'SpDef', color: '#60A5FA' },
  { key: 'speed',          label: 'Spe',   color: '#34D399' },
] as const;

function PokemonCard({ p, accent }: { readonly p: TeamStatEntry; readonly accent: string }) {
  const [spriteUrl, setSpriteUrl] = React.useState<string | null>(
    p.pokeapi_id ? `https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/${p.pokeapi_id}.png` : null
  );
  React.useEffect(() => {
    if (spriteUrl) return;
    const name = p.name.toLowerCase().replace(/\s+/g, '-');
    fetch(`https://pokeapi.co/api/v2/pokemon/${name}`)
      .then(r => r.json())
      .then(d => setSpriteUrl(d.sprites?.front_default ?? null))
      .catch(() => null);
  }, [p.name]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div style={{ background: 'rgba(255,255,255,0.03)', border: `1px solid ${accent}33`, borderRadius: '0.625rem', padding: '0.75rem', display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
      {/* Header: sprite + name + types */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
        {spriteUrl && (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={spriteUrl} alt={p.name} width={48} height={48} style={{ imageRendering: 'pixelated', flexShrink: 0 }} />
        )}
        <div>
          <div style={{ fontWeight: 800, textTransform: 'capitalize', color: 'var(--pk-text)', fontSize: '0.9rem' }}>{p.name}</div>
          <div style={{ display: 'flex', gap: '0.25rem', marginTop: '0.2rem' }}>
            <TypeBadge type={p.type_1} />
            {p.type_2 && <TypeBadge type={p.type_2} />}
          </div>
        </div>
        <div style={{ marginLeft: 'auto', textAlign: 'right' }}>
          <div style={{ fontSize: '0.38rem', fontFamily: 'var(--font-pixel)', color: 'var(--pk-text-muted)', letterSpacing: '0.06em' }}>TOTAL</div>
          <div style={{ fontSize: '0.9rem', fontWeight: 900, color: accent }}>{p.total_base_stats}</div>
        </div>
      </div>
      {/* Stat bars */}
      {STAT_COLS.map(s => {
        const val = p[s.key as keyof TeamStatEntry] as number;
        const pct = Math.min(100, Math.round((val / 255) * 100));
        return (
          <div key={s.key} style={{ display: 'grid', gridTemplateColumns: '3rem 1fr 2rem', alignItems: 'center', gap: '0.35rem' }}>
            <span style={{ fontSize: '0.42rem', fontFamily: 'var(--font-pixel)', color: s.color, letterSpacing: '0.04em' }}>{s.label}</span>
            <div style={{ height: '5px', background: 'rgba(255,255,255,0.08)', borderRadius: '3px', overflow: 'hidden' }}>
              <div style={{ width: `${pct}%`, height: '100%', background: s.color, borderRadius: '3px' }} />
            </div>
            <span style={{ fontSize: '0.65rem', color: 'var(--pk-text-muted)', textAlign: 'right' }}>{val}</span>
          </div>
        );
      })}
    </div>
  );
}

function TeamVsComparison({ teamA, teamB, challengerRegion, rivalName }: {
  readonly teamA: TeamStatEntry[];
  readonly teamB: TeamStatEntry[];
  readonly challengerRegion: string;
  readonly rivalName?: string;
}) {
  if (!teamA.length && !teamB.length) return null;

  function handlePredict() {
    sessionStorage.setItem('csv_battle_transfer', JSON.stringify({
      counterTeam: teamA.map(p => p.name),
      rivalTeam: teamB.map(p => p.name),
      rivalName: rivalName || 'Rival Gym Leader',
      region: challengerRegion,
      autoSubmit: true,
    }));
    window.location.href = '/engine3';
  }

  return (
    <section aria-label="Team stat comparison">
      <p className="pk-section-label"><span aria-hidden="true">◆</span> TEAM STAT COMPARISON</p>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr auto 1fr', gap: '0.75rem', alignItems: 'start', marginBottom: '1rem' }}>
        {/* Team A */}
        <div>
          <p style={{ margin: '0 0 0.5rem', fontSize: '0.65rem', fontFamily: 'var(--font-pixel)', color: '#EF4444', letterSpacing: '0.08em' }}>🔴 TEAM A: OUR COUNTER PICKS</p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            {teamA.map((p, i) => <PokemonCard key={i} p={p} accent="#EF4444" />)}
          </div>
        </div>
        {/* VS divider */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '2rem 0.25rem', fontFamily: 'var(--font-pixel)', fontSize: '0.7rem', color: '#F8D030', textShadow: '0 0 10px rgba(248,208,48,0.5)' }}>VS</div>
        {/* Team B */}
        <div>
          <p style={{ margin: '0 0 0.5rem', fontSize: '0.65rem', fontFamily: 'var(--font-pixel)', color: '#6890F0', letterSpacing: '0.08em' }}>🔵 TEAM B: OPPONENT</p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            {teamB.map((p, i) => <PokemonCard key={i} p={p} accent="#6890F0" />)}
          </div>
        </div>
      </div>
      {/* Predict button */}
      <div style={{ display: 'flex', justifyContent: 'center', marginTop: '0.5rem' }}>
        <button type="button" onClick={handlePredict} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', background: 'linear-gradient(135deg, rgba(248,208,48,0.2), rgba(248,208,48,0.08))', border: '2px solid rgba(248,208,48,0.5)', borderRadius: '0.625rem', color: '#F8D030', fontFamily: 'var(--font-pixel)', fontSize: '0.55rem', letterSpacing: '0.08em', padding: '0.875rem 2rem', cursor: 'pointer', boxShadow: '0 0 20px rgba(248,208,48,0.15)', transition: 'all 0.2s ease' }}>
          ⚔ PREDICT OUTCOME →
        </button>
      </div>
    </section>
  );
}

/* ── Results section (shared between tabs) ───────────────────────── */
function CounterResults({
  result, challengerRegion, rivalName,
}: {
  readonly result: Engine2Response;
  readonly challengerRegion: string;
  readonly rivalName?: string;
}) {
  const dominantType = detectDominantType(
    result.recommended_team.flatMap((c) => [c.type_1, c.type_2 ?? ''].filter(Boolean))
  );
  const tc = TYPE_COLORS[dominantType] ?? BLUE;
  const counterNames = result.recommended_team.map((c) => c.name);
  const [copied, setCopied] = useState(false);

  // Save latest counter pick to localStorage so Engine 3 can load it
  useEffect(() => {
    localStorage.setItem('last_counter_pick', JSON.stringify({
      counterTeam: counterNames,
      rivalTeam: result.opponent_team.slice(0, 4),
      rivalName: rivalName,
      region: challengerRegion,
    }));
  }, [result, rivalName, challengerRegion]); // eslint-disable-line react-hooks/exhaustive-deps

  async function getShowdownText(): Promise<string> {
    try {
      return await api.exportShowdown(result.recommended_team.map((c) => c.name));
    } catch {
      return buildShowdownText(result.recommended_team);
    }
  }

  async function handleDownload() {
    const text = await getShowdownText();
    const blob = new Blob([text], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'counter_team.txt';
    a.click();
    URL.revokeObjectURL(url);
  }

  async function handleCopy() {
    const text = await getShowdownText();
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  function handleSendToBattle() {
    // Use counter team names for team B; for team A use first 6 opponent names
    // (opponent_team may be a large pool — take first 6 as representative)
    const rivalSix = result.opponent_team.slice(0, 4);
    sessionStorage.setItem('csv_battle_transfer', JSON.stringify({
      rivalTeam: rivalSix,
      counterTeam: result.recommended_team.map((c) => c.name),
      rivalName: rivalName || 'Rival Gym Leader',
      region: challengerRegion,
      autoSubmit: true,
    }));
    window.location.href = '/engine3';
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem', animation: 'slide-in-up 0.4s ease-out' }}>
      {/* Opponent team tags */}
      <section aria-label="Opponent team">
        <p className="pk-section-label"><span aria-hidden="true">◆</span> OPPONENT TEAM ({result.opponent_team.length} Pokémon)</p>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
          {result.opponent_team.slice(0, 12).map((name) => (
            <span key={name} className="pk-opponent-tag">⚔ {name}</span>
          ))}
          {result.opponent_team.length > 12 && (
            <span className="pk-opponent-tag" style={{ opacity: 0.55 }}>+{result.opponent_team.length - 12} more</span>
          )}
        </div>
      </section>

      {/* Counter cards arena */}
      <section aria-label="Recommended counter team">
        <div style={{
          position: 'relative', borderRadius: '1rem', overflow: 'hidden',
          border: `2px solid ${tc.primary}44`,
          boxShadow: `0 0 40px ${tc.glow}, inset 0 0 50px ${tc.bg}`,
          background: '#0d1120',
          transition: 'border-color 0.4s ease, box-shadow 0.4s ease',
        }}>
          <ArenaBackground tc={tc} />
          <div style={{ position: 'relative', zIndex: 1, padding: 'clamp(1rem, 2.5vw, 1.5rem)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1rem', flexWrap: 'wrap' }}>
              <div>
                <p style={{ margin: '0 0 0.15rem', fontSize: '0.45rem', fontFamily: 'var(--font-pixel)', color: tc.primary, letterSpacing: '0.1em' }}>COUNTER TEAM READY</p>
                <h2 style={{ margin: 0, fontSize: 'clamp(0.95rem, 2vw, 1.3rem)', fontWeight: 900, color: '#fff' }}>Recommended Counters</h2>
              </div>
              <span style={{ fontSize: '0.42rem', fontFamily: 'var(--font-pixel)', color: '#6890F0', border: '1px solid rgba(104,144,240,0.4)', borderRadius: '0.25rem', padding: '0.2rem 0.55rem', letterSpacing: '0.06em', background: 'rgba(104,144,240,0.08)', textTransform: 'uppercase' }}>
                {challengerRegion} POOL
              </span>
              <span style={{ fontSize: '0.42rem', fontFamily: 'var(--font-pixel)', color: 'rgba(255,255,255,0.35)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '0.25rem', padding: '0.2rem 0.5rem', letterSpacing: '0.06em', marginLeft: 'auto' }}>
                {result.model_used.toUpperCase()}
              </span>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))', gap: '0.875rem' }}>
              {result.recommended_team.map((counter) => {
                const cType = counter.type_1.charAt(0).toUpperCase() + counter.type_1.slice(1).toLowerCase();
                const cColor = TYPE_COLORS[cType] ?? tc;
                return (
                  <div key={counter.name} className="pk-counter-card" style={{ '--card-accent': cColor.primary } as React.CSSProperties}>
                    <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: '0.5rem', marginBottom: '0.75rem' }}>
                      <div style={{ display: 'flex', alignItems: 'flex-start', gap: '0.5rem' }}>
                        {counter.pokeapi_id ? (
                          // eslint-disable-next-line @next/next/no-img-element
                          <img src={`https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/${counter.pokeapi_id}.png`} alt="" width={48} height={48} style={{ imageRendering: 'pixelated', flexShrink: 0, marginTop: '-4px' }} loading="lazy" />
                        ) : null}
                        <div>
                        <h3 style={{ margin: '0 0 0.35rem', fontWeight: 800, color: 'var(--pk-text)', textTransform: 'capitalize', fontSize: 'clamp(0.9rem, 1.5vw, 1.05rem)' }}>{counter.name}</h3>
                        <div style={{ display: 'flex', gap: '0.25rem', flexWrap: 'wrap' }}>
                          <TypeBadge type={counter.type_1} />
                          {counter.type_2 && <TypeBadge type={counter.type_2} />}
                        </div>
                        </div>
                      </div>
                      <div style={{ textAlign: 'right', flexShrink: 0 }}>
                        <p style={{ margin: 0, fontSize: '0.4rem', fontFamily: 'var(--font-pixel)', color: cColor.primary, letterSpacing: '0.08em' }}>RANK</p>
                        <p style={{ margin: 0, fontSize: '0.75rem', fontFamily: 'var(--font-pixel)', color: cColor.primary, textShadow: `0 0 8px ${cColor.glow}` }}>#{counter.rank}</p>
                      </div>
                    </div>
                    <CounterScoreBar score={counter.counter_score} breakdown={counter.score_breakdown} rank={counter.rank} />
                    <p style={{ margin: '0.75rem 0 0', fontSize: '0.75rem', color: 'var(--pk-text-muted)', lineHeight: 1.55, borderTop: '1px solid rgba(255,255,255,0.06)', paddingTop: '0.625rem' }}>
                      {counter.reason}
                    </p>
                  </div>
                );
              })}
            </div>

            {/* Action buttons */}
            <div style={{ display: 'flex', justifyContent: 'center', gap: '0.75rem', marginTop: '1.25rem', flexWrap: 'wrap' }}>
              <button type="button" onClick={handleDownload} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', background: 'transparent', border: '2px solid rgba(120,200,80,0.5)', borderRadius: '0.625rem', color: '#78C850', fontFamily: 'var(--font-pixel)', fontSize: '0.55rem', letterSpacing: '0.08em', padding: '0.75rem 1.5rem', cursor: 'pointer' }}>
                📥 DOWNLOAD (.txt)
              </button>
              <button type="button" onClick={handleCopy} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', background: copied ? 'rgba(120,200,80,0.12)' : 'transparent', border: `2px solid ${copied ? 'rgba(120,200,80,0.7)' : 'rgba(120,200,80,0.5)'}`, borderRadius: '0.625rem', color: '#78C850', fontFamily: 'var(--font-pixel)', fontSize: '0.55rem', letterSpacing: '0.08em', padding: '0.75rem 1.5rem', cursor: 'pointer', transition: 'all 0.2s ease' }}>
                {copied ? '✅ COPIED!' : '📋 COPY TXT'}
              </button>
              <button type="button" onClick={() => { navigator.clipboard.writeText(counterNames.join('\n')); }} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', background: 'transparent', border: '2px solid rgba(104,144,240,0.5)', borderRadius: '0.625rem', color: '#6890F0', fontFamily: 'var(--font-pixel)', fontSize: '0.55rem', letterSpacing: '0.08em', padding: '0.75rem 1.5rem', cursor: 'pointer' }}>
                📋 COPY NAMES
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* Matchup table */}
      {result.opponent_team.length > 0 && counterNames.length > 0 && Object.keys(result.matchup_table).length > 0 && (
        <section aria-label="Type matchup heatmap">
          <p className="pk-section-label"><span aria-hidden="true">◆</span> TYPE MATCHUP TABLE</p>
          <MatchupTable matchupTable={result.matchup_table} opponentTeam={result.opponent_team} counterTeam={counterNames} />
        </section>
      )}

      {/* Team VS comparison */}
      <TeamVsComparison
        teamA={result.recommended_team.map(c => ({
          name: c.name, type_1: c.type_1, type_2: c.type_2,
          hp: c.hp ?? 0, attack: c.attack ?? 0, defense: c.defense ?? 0,
          special_attack: c.special_attack ?? 0, special_defense: c.special_defense ?? 0,
          speed: c.speed ?? 0, total_base_stats: c.total_base_stats ?? 0,
          pokeapi_id: c.pokeapi_id,
        }))}
        teamB={result.opponent_team_data ?? []}
        challengerRegion={challengerRegion}
        rivalName={rivalName}
      />
    </div>
  );
}

/* ══════════════════════════════════════════════════════════════════ */
export default function Engine2Page() {
  const [activeTab, setActiveTab] = useState<'names' | 'csv'>(() => {
    if (typeof window !== 'undefined') return (sessionStorage.getItem('e2_tab') as 'names' | 'csv') || 'names';
    return 'names';
  });

  function switchTab(t: 'names' | 'csv') {
    sessionStorage.setItem('e2_tab', t);
    setActiveTab(t); setResult(null); setError(null);
  }

  /* ── Pokémon name pool + sprite ID map ── */
  const [pokemonPool, setPokemonPool] = useState<string[]>([]);
  const [pokemonIdMap, setPokemonIdMap] = useState<Record<string, number>>({});
  useEffect(() => {
    api.getPokemon().then(list => {
      setPokemonPool(list.map(p => p.name.toLowerCase()));
      const map: Record<string, number> = {};
      list.forEach(p => { map[p.name.toLowerCase()] = p.pokeapi_id; });
      setPokemonIdMap(map);
    }).catch(() => {});
  }, []);

  /* ── Tab: From Names state ── */
  const [opponentSlots, setOpponentSlots] = useState<string[]>(['', '', '', '']);
  const [namesRegion, setNamesRegion] = useState('Johto');
  const [namesSection, setNamesSection] = useState('3ISC');
  const [namesGroup, setNamesGroup] = useState('');

  /* ── Tab: From CSV state ── */
  const fileRef = useRef<HTMLInputElement>(null);
  const [csvRows, setCsvRows] = useState<Record<string, string>[] | null>(null);
  const [csvError, setCsvError] = useState<string | null>(null);
  const [csvRemovedCount, setCsvRemovedCount] = useState(0);
  const [csvRegion, setCsvRegion] = useState('Johto');
  const [csvRivalName, setCsvRivalName] = useState('');
  const [pasteNames, setPasteNames] = useState('');

  /* ── Shared result/loading/error ── */
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<Engine2Response | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [resultRegion, setResultRegion] = useState('Johto');
  const [resultRivalName, setResultRivalName] = useState<string | undefined>();

  function updateSlot(i: number, val: string) {
    setOpponentSlots((prev) => { const next = [...prev]; next[i] = val; return next; });
  }

  /* ── CSV file handler ── */
  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    setCsvRows(null); setCsvError(null); setCsvRemovedCount(0);
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (ev) => {
      const text = ev.target?.result as string;
      const parsed = parseCSV(text);
      if (parsed.length === 0) { setCsvError('CSV is empty or has no data rows.'); return; }

      // Validate required cols
      const missing = REQUIRED_COLS.filter((c) => !(c in parsed[0]));
      if (missing.length) { setCsvError(`Missing required columns: ${missing.join(', ')}`); return; }

      // Remove restricted
      const before = parsed.length;
      const filtered = parsed.filter((r) => !isRestricted(r));
      const removed = before - filtered.length;

      if (filtered.length === 0) { setCsvError('No valid (non-restricted) Pokémon in the file.'); return; }
      setCsvRemovedCount(removed);
      setCsvRows(filtered);
    };
    reader.readAsText(file);
  }

  /* ── Parse pasted names (Showdown format or plain list) ── */
  function parsePasteNames(text: string): string[] {
    return text
      .split(/[\r\n,]+/)
      .map((line) => {
        // Strip Showdown item annotation: "Pikachu @ Light Ball" → "pikachu"
        const name = line.replace(/@.*$/, '').trim().toLowerCase().replace(/\s+/g, '-');
        return name;
      })
      .filter((n) => n.length > 0);
  }

  /* ── Submit: names tab ── */
  async function handleNamesSubmit(e: React.FormEvent) {
    e.preventDefault();
    const filled = opponentSlots.filter((s) => s.trim() !== '');
    if (!filled.length) { setError('Enter at least one Pokémon name.'); return; }
    setLoading(true); setError(null); setResult(null); setResultRegion(namesRegion); setResultRivalName(undefined);
    try {
      const data = await api.getCounterTeam(filled, namesRegion, namesSection, namesGroup);
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to get counters');
    } finally {
      setLoading(false);
    }
  }

  /* ── Submit: CSV tab ── */
  async function handleCsvSubmit(e: React.FormEvent) {
    e.preventDefault();
    const pastedNames = parsePasteNames(pasteNames);
    if (!csvRows?.length && !pastedNames.length) { setError('Upload a CSV or paste Pokémon names first.'); return; }
    setLoading(true); setError(null); setResult(null); setResultRegion(csvRegion); setResultRivalName(csvRivalName || undefined);
    try {
      let data;
      if (csvRows?.length) {
        data = await api.getCounterTeamFromData(csvRows, csvRegion, '3ISC', undefined, csvRivalName || undefined);
      } else {
        // paste-names path: use names tab endpoint with pasted names
        data = await api.getCounterTeam(pastedNames, csvRegion, '3ISC', undefined);
      }
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Counter engine failed');
    } finally {
      setLoading(false);
    }
  }

  const tabStyle = (active: boolean) => ({
    fontFamily: 'var(--font-pixel)',
    fontSize: '0.52rem',
    letterSpacing: '0.08em',
    padding: '0.55rem 1.2rem',
    borderRadius: '0.5rem 0.5rem 0 0',
    cursor: 'pointer',
    border: 'none',
    background: active ? '#0d1120' : 'transparent',
    color: active ? '#6890F0' : 'rgba(255,255,255,0.35)',
    borderBottom: active ? '2px solid #6890F0' : '2px solid transparent',
    transition: 'all 0.15s ease',
  });

  const regionBtnStyle = (active: boolean) => ({
    fontFamily: 'var(--font-pixel)',
    fontSize: '0.5rem',
    letterSpacing: '0.06em',
    padding: '0.4rem 0.9rem',
    borderRadius: '0.4rem',
    cursor: 'pointer',
    border: active ? '2px solid #6890F0' : '2px solid rgba(104,144,240,0.2)',
    background: active ? 'rgba(104,144,240,0.12)' : 'rgba(0,0,0,0.25)',
    color: active ? '#6890F0' : 'rgba(255,255,255,0.4)',
    boxShadow: active ? '0 0 10px rgba(104,144,240,0.35)' : 'none',
    transition: 'all 0.15s ease',
  });

  return (
    <AuthGuard>
    <div className="pk-section">
      <div className="pk-page-glow" aria-hidden="true" />

      {/* ── Page header ─────────────────────────────────── */}
      <header style={{ marginBottom: 'clamp(1.25rem, 3vw, 2rem)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem', flexWrap: 'wrap' }}>
          <span style={{ fontSize: '0.55rem', fontFamily: 'var(--font-pixel)', color: 'var(--pk-red)', letterSpacing: '0.12em' }}>ENGINE 2</span>
          <div style={{ display: 'inline-flex', alignItems: 'center', gap: '0.4rem', background: 'rgba(104,144,240,0.08)', border: '1px solid rgba(104,144,240,0.3)', borderRadius: '0.4rem', padding: '0.25rem 0.6rem' }}>
            <span style={{ fontSize: '0.55rem', fontFamily: 'var(--font-pixel)', color: '#6890F0', letterSpacing: '0.06em' }}>🛡 COUNTER PICK</span>
          </div>
        </div>
        <h1 style={{ margin: '0 0 0.375rem', fontSize: 'clamp(1.3rem, 3vw, 2rem)', fontWeight: 900, color: 'var(--pk-text)' }}>
          Counter-Pick Engine
        </h1>
        <p style={{ margin: 0, fontSize: '0.85rem', color: 'var(--pk-text-muted)' }}>
          Analyse an opponent team and find optimal counter-picks via type effectiveness and stat analysis.
        </p>
      </header>

      {/* ── Tab bar ─────────────────────────────────────── */}
      <div style={{ display: 'flex', gap: '0.25rem', borderBottom: '1px solid rgba(104,144,240,0.2)', marginBottom: '1.5rem' }}>
        <button type="button" onClick={() => switchTab('names')} style={tabStyle(activeTab === 'names')}>
          📂 FROM DATABASE
        </button>
        <button type="button" onClick={() => switchTab('csv')} style={tabStyle(activeTab === 'csv')}>
          📤 FROM CSV (RIVAL GL)
        </button>
      </div>

      {/* ══ TAB: FROM NAMES ══════════════════════════════ */}
      {activeTab === 'names' && (
        <form onSubmit={handleNamesSubmit} aria-label="Counter pick by names" noValidate style={{ marginBottom: '1.5rem' }}>
          <div style={{ position: 'relative', borderRadius: '1rem', overflow: 'hidden', border: '2px solid rgba(104,144,240,0.3)', boxShadow: '0 0 32px rgba(104,144,240,0.12)', background: '#0d1120' }}>
            <ArenaBackground tc={BLUE} />
            <div style={{ position: 'relative', zIndex: 1, padding: 'clamp(1.25rem, 3vw, 1.75rem)' }}>

              {/* Challenger Region */}
              <div style={{ marginBottom: '1rem' }}>
                <p style={{ margin: '0 0 0.4rem', fontSize: '0.5rem', fontFamily: 'var(--font-pixel)', color: 'var(--pk-text-muted)', letterSpacing: '0.08em' }}>◆ CHALLENGER REGION (3ISC)</p>
                <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                  {(['Johto', 'Kanto', 'Hoenn', 'Sinnoh', 'Unova', 'Kalos', 'Alola', 'Galar', 'Paldea'] as const).map((r) => (
                    <button key={r} type="button" onClick={() => setNamesRegion(r)} style={regionBtnStyle(namesRegion === r)}>
                      {{'Kanto':'🌸','Johto':'🌿','Hoenn':'🌊','Sinnoh':'❄️','Unova':'🏙️','Kalos':'🗼','Alola':'🌺','Galar':'⚔️','Paldea':'🌄'}[r]} {r.toUpperCase()}
                    </button>
                  ))}
                </div>
              </div>

              {/* Section + Group */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem', maxWidth: '640px', marginBottom: '1.25rem' }}>
                <div>
                  <label htmlFor="names-section" style={{ display: 'block', marginBottom: '0.4rem', fontSize: '0.5rem', fontFamily: 'var(--font-pixel)', color: 'var(--pk-text-muted)', letterSpacing: '0.08em' }}>◆ SECTION</label>
                  <input id="names-section" type="text" value={namesSection} onChange={(e) => setNamesSection(e.target.value)} placeholder="e.g. 3ISC" className="pk-input" style={{ fontSize: '16px' }} />
                </div>
                <div>
                  <label htmlFor="names-group" style={{ display: 'block', marginBottom: '0.4rem', fontSize: '0.5rem', fontFamily: 'var(--font-pixel)', color: 'var(--pk-text-muted)', letterSpacing: '0.08em' }}>◆ GROUP NAME</label>
                  <input id="names-group" type="text" value={namesGroup} onChange={(e) => setNamesGroup(e.target.value)} placeholder="e.g. Group 1" className="pk-input" style={{ fontSize: '16px' }} />
                </div>
              </div>

              <p className="pk-section-label">◆ OPPONENT TEAM ROSTER</p>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: '0.625rem', marginBottom: '1.25rem' }}>
                {opponentSlots.map((val, i) => (
                  <PokemonSlotInput key={i} index={i} value={val} onChange={(v) => updateSlot(i, v)} names={pokemonPool} />
                ))}
              </div>

              <div style={{ display: 'flex', justifyContent: 'center' }}>
                <button type="submit" disabled={loading} className="pk-analyse-btn"
                  style={{ borderColor: '#6890F0', background: loading ? 'rgba(104,144,240,0.05)' : 'linear-gradient(135deg, rgba(104,144,240,0.2), rgba(104,144,240,0.1))', boxShadow: loading ? 'none' : '0 0 20px rgba(104,144,240,0.2)', opacity: loading ? 0.55 : 1, cursor: loading ? 'not-allowed' : 'pointer' }}>
                  {loading ? <><LoadingSpinner size="sm" /><span>ANALYSING...</span></> : <>🔍 FIND COUNTERS</>}
                </button>
              </div>
            </div>
          </div>
        </form>
      )}

      {/* ══ TAB: FROM CSV ════════════════════════════════ */}
      {activeTab === 'csv' && (
        <form onSubmit={handleCsvSubmit} aria-label="Counter pick from CSV" noValidate style={{ marginBottom: '1.5rem' }}>
          <div style={{ position: 'relative', borderRadius: '1rem', overflow: 'hidden', border: '2px solid rgba(104,144,240,0.3)', boxShadow: '0 0 32px rgba(104,144,240,0.12)', background: '#0d1120' }}>
            <ArenaBackground tc={BLUE} />
            <div style={{ position: 'relative', zIndex: 1, padding: 'clamp(1.25rem, 3vw, 1.75rem)' }}>

              {/* Info card */}
              <div className="pokedex-card" style={{ padding: '1rem 1.25rem', marginBottom: '1.25rem' }}>
                <div className="pokedex-card-inner">
                  <p style={{ margin: '0 0 0.5rem', fontSize: '0.5rem', fontFamily: 'var(--font-pixel)', color: '#F8D030', letterSpacing: '0.06em' }}>📋 EXPECTED CSV COLUMNS</p>
                  <p style={{ margin: '0 0 0.35rem', fontSize: '0.75rem', color: 'var(--pk-text-muted)', lineHeight: 1.6, fontFamily: 'monospace' }}>
                    pokemon_name, type_1, type_2, hp, attack, defense, special_attack, special_defense, speed
                  </p>
                  <p style={{ margin: 0, fontSize: '0.7rem', color: 'var(--pk-text-dim)' }}>
                    Optional: <code>native_region</code>, <code>abilities</code>, <code>moves</code>, <code>restricted_status</code>.
                    Restricted Pokémon are auto-removed.
                  </p>
                </div>
              </div>

              {/* File upload */}
              <div style={{ marginBottom: '1rem' }}>
                <p style={{ margin: '0 0 0.5rem', fontSize: '0.5rem', fontFamily: 'var(--font-pixel)', color: 'var(--pk-text-muted)', letterSpacing: '0.08em' }}>◆ UPLOAD RIVAL GYM LEADER CSV</p>
                <div
                  onClick={() => fileRef.current?.click()}
                  style={{
                    border: '2px dashed rgba(104,144,240,0.4)',
                    borderRadius: '0.75rem',
                    padding: '1.5rem',
                    textAlign: 'center',
                    cursor: 'pointer',
                    background: 'rgba(104,144,240,0.04)',
                    transition: 'border-color 0.2s',
                  }}
                >
                  <p style={{ margin: '0 0 0.25rem', fontSize: '1.5rem' }}>📂</p>
                  <p style={{ margin: 0, fontSize: '0.5rem', fontFamily: 'var(--font-pixel)', color: '#6890F0', letterSpacing: '0.06em' }}>
                    {csvRows ? `✅ ${csvRows.length} POKÉMON LOADED` : 'CLICK TO UPLOAD CSV'}
                  </p>
                  {csvRemovedCount > 0 && (
                    <p style={{ margin: '0.25rem 0 0', fontSize: '0.65rem', color: '#F8D030' }}>
                      ⚠ {csvRemovedCount} restricted Pokémon removed
                    </p>
                  )}
                </div>
                <input ref={fileRef} type="file" accept=".csv" onChange={handleFileChange} style={{ display: 'none' }} />
              </div>

              {/* Paste names alternative */}
              <div style={{ margin: '0.75rem 0' }}>
                <p style={{ margin: '0 0 0.4rem', fontSize: '0.5rem', fontFamily: 'var(--font-pixel)', color: 'var(--pk-text-muted)', letterSpacing: '0.08em' }}>◆ OR PASTE NAMES (one per line, comma-separated, or Showdown format)</p>
                <textarea
                  value={pasteNames}
                  onChange={(e) => setPasteNames(e.target.value)}
                  placeholder={"Pikachu\nGengar\nLapras\nDragonite\n\nor:\nPikachu @ Light Ball\nGengar @ Choice Specs"}
                  className="pk-input"
                  rows={4}
                  style={{ fontSize: '14px', width: '100%', resize: 'vertical', fontFamily: 'monospace' }}
                  aria-label="Paste opponent Pokémon names"
                />
              </div>

              {/* CSV parse error */}
              {csvError && (
                <div className="pk-error" role="alert" style={{ marginBottom: '1rem' }}>
                  <span style={{ fontFamily: 'var(--font-pixel)', fontSize: '0.52rem' }}>⚠ {csvError}</span>
                </div>
              )}

              {/* Preview table */}
              {csvRows && csvRows.length > 0 && (
                <div style={{ marginBottom: '1.25rem' }}>
                  <p style={{ margin: '0 0 0.5rem', fontSize: '0.5rem', fontFamily: 'var(--font-pixel)', color: 'var(--pk-text-muted)', letterSpacing: '0.08em' }}>◆ PREVIEW ({Math.min(csvRows.length, 10)} of {csvRows.length})</p>
                  <div style={{ overflowX: 'auto', borderRadius: '0.5rem', border: '1px solid rgba(255,255,255,0.07)' }}>
                    <table className="pk-table" style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.78rem', tableLayout: 'fixed' }}>
                      <colgroup>
                        <col style={{ width: '22%' }} />
                        <col style={{ width: '10%' }} />
                        <col style={{ width: '10%' }} />
                        <col style={{ width: '8%' }} />
                        <col style={{ width: '9%' }} />
                        <col style={{ width: '9%' }} />
                        <col style={{ width: '9%' }} />
                        <col style={{ width: '9%' }} />
                        <col style={{ width: '9%' }} />
                      </colgroup>
                      <thead>
                        <tr style={{ borderBottom: '2px solid rgba(104,144,240,0.2)' }}>
                          {[
                            { key: 'pokemon_name', label: 'NAME',   align: 'left' },
                            { key: 'type_1',       label: 'TYPE 1', align: 'left' },
                            { key: 'type_2',       label: 'TYPE 2', align: 'left' },
                            { key: 'hp',           label: 'HP',     align: 'right' },
                            { key: 'attack',       label: 'ATK',    align: 'right' },
                            { key: 'defense',      label: 'DEF',    align: 'right' },
                            { key: 'special_attack',  label: 'SP.ATK', align: 'right' },
                            { key: 'special_defense', label: 'SP.DEF', align: 'right' },
                            { key: 'speed',        label: 'SPE',    align: 'right' },
                          ].map(({ key, label, align }) => (
                            <th key={key} style={{ fontFamily: 'var(--font-body)', fontWeight: 700, fontSize: '0.72rem', padding: '0.5rem 0.6rem', textAlign: align as 'left' | 'right', whiteSpace: 'nowrap', color: 'var(--pk-text-muted)', letterSpacing: '0.04em', background: 'rgba(104,144,240,0.06)', textTransform: 'uppercase' }}>{label}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {csvRows.slice(0, 10).map((row, i) => {
                          const name = (row['pokemon_name'] ?? '').toLowerCase();
                          const spriteId = pokemonIdMap[name];
                          const spriteUrl = spriteId ? `https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/${spriteId}.png` : null;
                          return (
                          <tr key={i} className="pk-log-table-row">
                            {/* Name column with sprite */}
                            <td style={{ padding: '0.3rem 0.6rem', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                              <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                                {spriteUrl ? (
                                  // eslint-disable-next-line @next/next/no-img-element
                                  <img src={spriteUrl} alt="" width={28} height={28} style={{ imageRendering: 'pixelated', flexShrink: 0 }} loading="lazy" />
                                ) : (
                                  <div style={{ width: 28, height: 28, flexShrink: 0 }} />
                                )}
                                <span style={{ textTransform: 'capitalize', fontWeight: 600 }}>{row['pokemon_name'] ?? '—'}</span>
                              </div>
                            </td>
                            {[
                              { key: 'type_1',       align: 'left',  cap: true },
                              { key: 'type_2',       align: 'left',  cap: true },
                              { key: 'hp',           align: 'right', cap: false },
                              { key: 'attack',       align: 'right', cap: false },
                              { key: 'defense',      align: 'right', cap: false },
                              { key: 'special_attack',  align: 'right', cap: false },
                              { key: 'special_defense', align: 'right', cap: false },
                              { key: 'speed',        align: 'right', cap: false },
                            ].map(({ key, align, cap }) => {
                              const val = row[key];
                              const isEmpty = val === undefined || val === null || val === '';
                              return (
                                <td key={key} style={{ padding: '0.3rem 0.6rem', textAlign: align as 'left' | 'right', textTransform: cap ? 'capitalize' : 'none', fontVariantNumeric: 'tabular-nums', color: isEmpty ? 'var(--pk-text-dim)' : 'inherit', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                  {isEmpty ? '—' : val}
                                </td>
                              );
                            })}
                          </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                  {csvRows.length > 10 && (
                    <p style={{ margin: '0.4rem 0 0', fontSize: '0.65rem', color: 'var(--pk-text-dim)' }}>
                      ℹ All {csvRows.length} Pokémon will be used as the rival's team pool.
                    </p>
                  )}
                </div>
              )}

              {/* Challenger Region + Rival Name */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1.25rem', maxWidth: '640px' }}>
                <div>
                  <p style={{ margin: '0 0 0.4rem', fontSize: '0.5rem', fontFamily: 'var(--font-pixel)', color: 'var(--pk-text-muted)', letterSpacing: '0.08em' }}>◆ YOUR CHALLENGER REGION</p>
                  <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
                    {(['Johto', 'Kanto', 'Hoenn', 'Sinnoh', 'Unova', 'Kalos', 'Alola', 'Galar', 'Paldea'] as const).map((r) => (
                      <button key={r} type="button" onClick={() => setCsvRegion(r)} style={regionBtnStyle(csvRegion === r)}>
                        {{'Kanto':'🌸','Johto':'🌿','Hoenn':'🌊','Sinnoh':'❄️','Unova':'🏙️','Kalos':'🗼','Alola':'🌺','Galar':'⚔️','Paldea':'🌄'}[r]} {r.toUpperCase()}
                      </button>
                    ))}
                  </div>
                </div>
                <div>
                  <label htmlFor="csv-rival-name" style={{ display: 'block', marginBottom: '0.4rem', fontSize: '0.5rem', fontFamily: 'var(--font-pixel)', color: 'var(--pk-text-muted)', letterSpacing: '0.08em' }}>◆ RIVAL GYM LEADER NAME</label>
                  <input id="csv-rival-name" type="text" value={csvRivalName} onChange={(e) => setCsvRivalName(e.target.value)} placeholder="e.g. Rival GL" className="pk-input" style={{ fontSize: '16px' }} />
                </div>
              </div>

              <div style={{ display: 'flex', justifyContent: 'center' }}>
                <button type="submit" disabled={loading || (!csvRows?.length && !pasteNames.trim())} className="pk-analyse-btn"
                  style={{ borderColor: '#6890F0', background: (loading || (!csvRows?.length && !pasteNames.trim())) ? 'rgba(104,144,240,0.05)' : 'linear-gradient(135deg, rgba(104,144,240,0.2), rgba(104,144,240,0.1))', boxShadow: (loading || (!csvRows?.length && !pasteNames.trim())) ? 'none' : '0 0 20px rgba(104,144,240,0.2)', opacity: (loading || (!csvRows?.length && !pasteNames.trim())) ? 0.45 : 1, cursor: (loading || (!csvRows?.length && !pasteNames.trim())) ? 'not-allowed' : 'pointer' }}>
                  {loading
                    ? <><LoadingSpinner size="sm" /><span>ANALYSING...</span></>
                    : <>⚔ GENERATE COUNTER TEAM vs {csvRivalName || 'RIVAL CSV'}</>}
                </button>
              </div>
            </div>
          </div>
        </form>
      )}

      {/* ── Shared error toast ───────────────────────────────── */}
      {error && (
        <div className="pk-toast-error" role="alert">
          <span style={{ fontSize: '1rem' }}>⚠</span>
          <span style={{ fontFamily: 'var(--font-pixel)', fontSize: '0.52rem', color: '#FCA5A5', letterSpacing: '0.06em' }}>{error}</span>
          <button type="button" onClick={() => setError(null)} style={{ marginLeft: '0.5rem', background: 'transparent', border: 'none', color: 'rgba(255,255,255,0.5)', cursor: 'pointer', fontSize: '1rem' }}>×</button>
        </div>
      )}

      {/* ── Skeleton loader ─────────────────────────────────── */}
      {loading && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))', gap: '0.875rem', marginTop: '1rem' }}>
          {[1,2,3,4].map(i => (
            <div key={i} style={{ borderRadius: '1rem', padding: '1.25rem', background: '#0d1120', border: '1px solid rgba(255,255,255,0.06)', display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              <div className="pk-skeleton" style={{ height: '1.1rem', width: '55%' }} />
              <div className="pk-skeleton" style={{ height: '0.75rem', width: '35%' }} />
              <div className="pk-skeleton" style={{ height: '10px', width: '100%' }} />
              <div style={{ display: 'flex', gap: '0.4rem' }}>
                <div className="pk-skeleton" style={{ height: '1.4rem', width: '3rem', borderRadius: '0.25rem' }} />
                <div className="pk-skeleton" style={{ height: '1.4rem', width: '3rem', borderRadius: '0.25rem' }} />
              </div>
              <div className="pk-skeleton" style={{ height: '2.5rem', width: '100%' }} />
            </div>
          ))}
        </div>
      )}

      {/* ── Shared results ───────────────────────────────── */}
      {result && !loading && (
        <CounterResults result={result} challengerRegion={resultRegion} rivalName={resultRivalName} />
      )}
    </div>
    </AuthGuard>
  );
}
