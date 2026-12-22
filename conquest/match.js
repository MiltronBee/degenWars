// degenWars · Conquest: a match on the War Table (owner, 2026-12-04: Risk + Demacia Rising, async PvP).
// Each player starts on one faction HQ. Hexes are grouped into Risk-style territories joined by roads; you may attack only a
// territory next to one you hold. Neutral territories hold the story mode's enemies, harder the further they are from the
// bases. A territory you take keeps a copy of the army that took it (its garrison): whoever attacks it later fights that army.
// PURE MODULE like map-core.js: no DOM, no Math.random, no clock of its own (callers pass `now`), so the server can run it.
import { generate, hexDist, BIOMES, FACTIONS, LANDMARKS, hashSeed } from './map-core.js';

export const CQ_VERSION = 'match 0.1';
export const CQ = {
  R: 6,                    // board radius (map-core's smallest): 127 hexes, ~105 land
  size: 3,                 // hexes per territory, on average
  minutes: 60,             // a match's length
  // a neutral territory's enemy plays as this story-mode wave, by its march distance from the nearest base in hexes
  // (the mean over its hexes; never a 5/10 multiple: normal ground has no elites or bosses)
  waveAt: (dist) => Math.max(1, Math.min(19, Math.round(1 + 2.7 * (dist - 1)))),
  lmkWave: (dist) => (dist <= 3.5 ? 5 : 15), // landmarks: an elite wave
  lairWave: 20, exchangeWave: 20,      // lairs and the Exchange: a boss wave
  hqWave: 15,                          // an empty faction HQ (1v1): an elite wave
  pts: { land: 1, pass: 1, lmk: 2, lair: 2, hq: 2, exchange: 3, home: 1 },
  // what holding ground gives each turn (Risk's reinforcements): energy per territory, army allowance per N territories
  income: { per: 1, max: 15 }, cap: { every: 4, max: 4 },
};

// ------------------------------------------------------------------ rng (same family as map-core)
function mulberry(a) { return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
function makeRng(seed) { const r = mulberry(hashSeed(seed)); const f = () => r(); f.int = (n) => Math.floor(r() * n); f.shuffle = (a) => { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }; return f; }

const NAMES = [ // per biome (map-core BIOMES order: Rotlands, Crash Site, Foundry)
  ['Bagholder Fen', 'Rugpull Bog', 'Paperhand Hollow', 'Exit Liquidity', 'Dead Cat Bayou', 'Copium Marsh', 'Gutter Wick', 'Margin Mire', 'Panic Sell Pits', 'Capitulation Creek', 'Red Candle Row', 'Funding Swamp', 'Rekt Ridge', 'Long Wick Woods', 'Shitcoin Shallows', 'Liquidation Lanes', 'Stop Loss Sump', 'Bleeding Edge'],
  ['Moonshot Crater', 'Pump Ridge', 'Alt Season Flats', 'Airdrop Field', 'Mempool Basin', 'Hash Wells', 'Gas Fee Gulch', 'Whale Fall', 'Laser Eyes Mesa', 'Wen Lambo Wastes', 'Block Height', 'Orbit Dump', 'Ape Landing', 'Pod Drop', 'Halo Shards', 'Signal Spire', 'Comet Tail', 'Rocket Scrub'],
  ['Mint Works', 'Forkyard', 'Validator Row', 'Node Furnace', 'Slashing Yards', 'Gas Mill', 'Rollup Rails', 'Bridge Hack Docks', 'Oracle Forge', 'Ledger Smelter', 'Staking Kilns', 'Merkle Plant', 'Shard Foundry', 'Rebase Mill', 'Peg Works', 'Burn Address', 'Sequencer Sheds', 'Gas Station'],
];
const LAIR_NAME = ['The Rot Lair', 'The Hive Lair', 'The Factory Lair'];
const LAND = (t) => t.terrain && !['mountain', 'sea', 'exchange', 'hq'].includes(t.terrain) && !t.island;

// ------------------------------------------------------------------ the board: map + territories (deterministic per seed)
const boards = new Map();
export function board(seed) {
  seed = String(seed); if (boards.has(seed)) return boards.get(seed);
  const m = generate({ seed, R: CQ.R }), T = m.tiles, rng = makeRng(seed + '#cq');
  const tid = new Int32Array(T.length).fill(-1), terr = [];
  const add = (hexes, kind, x = {}) => { const id = terr.length; terr.push(Object.assign({ id, kind, hexes }, x)); for (const h of hexes) tid[h] = id; return id; };
  // faction HQs (one hex each) and the Exchange (its 4 free hexes: the centre prize)
  const hqT = m.hqs.map((i, fi) => add([i], 'hq', { hqOf: fi, biome: T[i].biome }));
  const exT = add(T.filter((t) => t.terrain === 'exchange').map((t) => t.i), 'exchange', { biome: rng.int(3) });
  // lairs and passes stand alone; landmarks seed a territory of their own
  for (const i of m.lairs) if (LAND(T[i])) add([i], 'lair', { biome: T[i].biome });
  for (const i of m.passes) if (tid[i] < 0 && LAND(T[i])) add([i], 'pass', { biome: T[i].biome });
  const free = () => T.filter((t) => LAND(t) && tid[t.i] < 0).map((t) => t.i);
  const nTarget = Math.max(6, Math.round(free().length / CQ.size));
  const seeds = Object.values(m.landmarks).filter((i) => tid[i] < 0 && LAND(T[i]));
  for (const i of rng.shuffle(free())) { if (seeds.length >= nTarget) break; if (seeds.every((s) => hexDist(T[s], T[i]) >= 2)) seeds.push(i); }
  const base = terr.length;
  for (const s of seeds) add([s], T[s].lmk ? 'lmk' : 'land', { biome: T[s].biome, wedge: T[s].wedge, lmk: T[s].lmk || null });
  // balanced growth: the smallest territory with a free neighbour in its own wedge takes the closest one, one hex at a time
  for (let grew = true; grew;) {
    grew = false;
    const order = terr.slice(base).sort((a, b) => a.hexes.length - b.hexes.length || a.id - b.id);
    for (const r of order) {
      let pick = -1, best = Infinity;
      for (const h of r.hexes) for (const j of T[h].nb) if (j >= 0 && tid[j] < 0 && LAND(T[j]) && T[j].wedge === r.wedge) {
        const d = hexDist(T[j], T[r.hexes[0]]) + j * 1e-6; if (d < best) { best = d; pick = j; }
      }
      if (pick >= 0) { r.hexes.push(pick); tid[pick] = r.id; grew = true; break; }
    }
  }
  // leftovers (cut off from their wedge's seeds): join any land territory next door, else stand alone
  for (let left = free(); left.length; left = free()) {
    let moved = false;
    for (const i of left) { const j = T[i].nb.find((j) => j >= 0 && tid[j] >= base); if (j !== undefined) { terr[tid[j]].hexes.push(i); tid[i] = tid[j]; moved = true; } }
    if (!moved) { const i = left[0]; add([i], 'land', { biome: T[i].biome, wedge: T[i].wedge, lmk: null }); }
  }
  // single-hex land territories join their smallest land neighbour in the same wedge
  for (const r of terr.slice(base)) {
    if (r.kind !== 'land' || r.hexes.length !== 1 || r.dead) continue;
    const nbs = [...new Set(T[r.hexes[0]].nb.filter((j) => j >= 0 && tid[j] >= base).map((j) => tid[j]))].map((k) => terr[k]).filter((o) => o !== r && !o.dead && o.wedge === r.wedge && (o.kind === 'land' || o.kind === 'lmk'));
    if (!nbs.length) continue;
    const o = nbs.sort((a, b) => a.hexes.length - b.hexes.length || a.id - b.id)[0];
    o.hexes.push(r.hexes[0]); tid[r.hexes[0]] = o.id; r.dead = true;
  }
  // renumber without the merged ones
  const keep = terr.filter((r) => !r.dead), remap = new Map(keep.map((r, k) => [r.id, k]));
  keep.forEach((r, k) => { r.id = k; for (const h of r.hexes) tid[h] = k; });
  const TT = keep;
  // roads: territories that share a hex edge
  for (const r of TT) {
    const s = new Set(); for (const h of r.hexes) for (const j of T[h].nb) if (j >= 0 && tid[j] >= 0 && tid[j] !== r.id) s.add(tid[j]);
    r.nb = [...s].sort((a, b) => a - b);
  }
  // march distance in hexes from the nearest HQ (all three, so the board is fair to every seat), never through the Exchange
  const hqIds = hqT.map((i) => remap.get(i)), exId = remap.get(exT), hd = new Array(T.length).fill(Infinity);
  let q = m.hqs.slice(); for (const i of q) hd[i] = 0;
  while (q.length) { const nq = []; for (const u of q) for (const v of T[u].nb) if (v >= 0 && LAND(T[v]) && hd[v] === Infinity) { hd[v] = hd[u] + 1; nq.push(v); } q = nq; }
  // and road steps between territories (for the AI and the tile card)
  const d = new Array(TT.length).fill(Infinity);
  q = hqIds.slice(); for (const i of q) d[i] = 0;
  while (q.length) { const nq = []; for (const u of q) for (const v of TT[u].nb) if (v !== exId && d[v] === Infinity) { d[v] = d[u] + 1; nq.push(v); } q = nq; }
  // names, difficulty, points, label point
  const pools = NAMES.map((a, b) => makeRng(seed + '#names' + b).shuffle(a.slice())), used = [0, 0, 0];
  for (const r of TT) {
    r.d = d[r.id] === Infinity ? 99 : d[r.id];
    r.dist = r.kind === 'hq' || r.kind === 'exchange' ? 0 : +(r.hexes.reduce((a, h) => a + hd[h], 0) / r.hexes.length).toFixed(2);
    r.level = (r.biome ?? 0) + 1; // the story mode's level picks the enemy roster: 1 Zombie Horde, 2 Alien Swarm, 3 Rogue Machines
    const st = CQ.waveAt(r.dist);
    if (r.kind === 'hq') { r.name = FACTIONS[r.hqOf].name + ' HQ'; r.wave = CQ.hqWave; r.pts = CQ.pts.hq; }
    else if (r.kind === 'exchange') { r.name = 'The Exchange'; r.wave = CQ.exchangeWave; r.pts = CQ.pts.exchange; }
    else if (r.kind === 'lair') { r.name = LAIR_NAME[r.biome]; r.wave = CQ.lairWave; r.pts = CQ.pts.lair; }
    else if (r.kind === 'lmk') { r.name = LANDMARKS[r.lmk].name; r.wave = CQ.lmkWave(r.dist); r.pts = CQ.pts.lmk; }
    else { const b = r.biome ?? 0, nm = pools[b][used[b]++ % pools[b].length]; r.name = r.kind === 'pass' ? nm.replace(/ \w+$/, '') + ' Pass' : nm; r.wave = r.kind === 'pass' ? st + 1 : st; r.pts = CQ.pts[r.kind]; }
    if (r.wave % 5 === 0 && (r.kind === 'land' || r.kind === 'pass')) r.wave++; // normal ground never lands on an elite or boss wave
    let sx = 0, sy = 0; for (const h of r.hexes) { sx += T[h].x; sy += T[h].y; } sx /= r.hexes.length; sy /= r.hexes.length;
    const c = r.hexes.reduce((b, h) => (Math.hypot(T[h].x - sx, T[h].y - sy) < Math.hypot(T[b].x - sx, T[b].y - sy) ? h : b), r.hexes[0]);
    r.cx = sx; r.cy = sy; r.hx = c; // the label and the pieces stand on hex c
  }
  const B = { seed, m, T: TT, tid, hq: hqIds, ex: exId };
  boards.set(seed, B);
  return B;
}

// ------------------------------------------------------------------ match state
// players: [{fi (faction index 0 Bears, 1 Bulls, 2 Crabs), name, bot}]; one per faction
export function newMatch({ seed, players, minutes = CQ.minutes, now }) {
  const B = board(seed);
  const S = { v: 1, seed: String(seed), created: now, ends: now + minutes * 60000, minutes,
    players: players.map((p) => ({ fi: p.fi, name: p.name, bot: !!p.bot, home: B.hq[p.fi], turns: 0, won: 0, lost: 0 })),
    own: new Array(B.T.length).fill(-1), gar: new Array(B.T.length).fill(null), took: new Array(B.T.length).fill(0), log: [] };
  S.players.forEach((p, pi) => { S.own[p.home] = pi; });
  return S;
}
export const isHomeOfPlayer = (S, t) => S.players.some((p) => p.home === t);
export const held = (S, pi) => S.own.reduce((a, o, t) => (o === pi ? a.concat(t) : a), []);
// what pi may attack: next to a territory pi holds, not pi's own, not a player's home base
export function targets(B, S, pi) {
  const out = new Set();
  for (const t of held(S, pi)) for (const n of B.T[t].nb) if (S.own[n] !== pi && !isHomeOfPlayer(S, n)) out.add(n);
  return [...out].sort((a, b) => a - b);
}
export function canAttack(B, S, pi, t) {
  if (S.own[t] === pi) return { ok: false, why: 'Already yours.' };
  if (isHomeOfPlayer(S, t)) return { ok: false, why: 'A player\'s HQ cannot be attacked.' };
  if (!B.T[t].nb.some((n) => S.own[n] === pi)) return { ok: false, why: 'No road to it: take a territory next to it first.' };
  return { ok: true };
}
// the attack's result. garrison: the army that won (what defends it from now on); null keeps the old one on a loss
export function resolve(B, S, pi, t, won, garrison, now) {
  const was = S.own[t], p = S.players[pi]; p.turns++;
  if (won) { p.won++; S.own[t] = pi; S.gar[t] = garrison; S.took[t] = now; } else p.lost++;
  const e = { at: now, pi, t, won, from: was }; S.log.push(e); if (S.log.length > 200) S.log.shift();
  return e;
}
export function score(B, S) { return S.players.map((p, pi) => S.own.reduce((a, o, t) => a + (o === pi ? (t === p.home ? CQ.pts.home : B.T[t].pts) : 0), 0)); }
export const count = (S, pi) => S.own.filter((o) => o === pi).length;
// Risk's reinforcements: what holding ground adds each turn
export function income(S, pi) { const n = count(S, pi) - 1; return { energy: Math.min(CQ.income.max, n * CQ.income.per), cap: Math.min(CQ.cap.max, Math.floor(n / CQ.cap.every)) }; }
export const timeLeft = (S, now) => Math.max(0, S.ends - now);
export const over = (S, now) => now >= S.ends;
export function winner(B, S) { const s = score(B, S), top = Math.max(...s), w = s.filter((x) => x === top); return w.length > 1 ? -1 : s.indexOf(top); }

// ------------------------------------------------------------------ The Front: the persistent map (owner, 2026-12-22)
// One shared map, three factions, a season of days. S.players are the FACTIONS here (index = faction); who holds a territory is in
// its garrison's `by` {id, n, bot}. You keep one army, prepared beforehand, and attack straight with it. Attacks and camp supplies
// arrive with the clock, the same for everyone. Built on the match rules above; still pure (callers pass `now`).
const H = 3600e3;
export const FRONT = {
  days: 14,            // a season
  tick: 8 * H,         // every tick: one attack and one camp supply (a turn's energy, nudges and shop), so 3 a day
  atkStart: 3, atkMax: 6,
  shield: 8 * H,       // a territory just taken can't be attacked
  fresh: 48 * H, gone: 144 * H, low: .4, // a garrison fights at full strength for 2 days, fades to 40%, leaves on day 6
  wide: .4,            // a faction holding more than this share of the map is stretched thin: its garrisons age faster
  wild: .2, wildAge: 24 * H, // the enemy always keeps this share: below it, it overruns the oldest garrisons (never one under a day old)
  seats: 4,            // commanders per faction; bots fill the empty seats
};
export function newFront({ seed, now, names }) {
  const S = newMatch({ seed, players: names.map((name, fi) => ({ fi, name })), minutes: FRONT.days * 1440, now });
  S.front = 1; return S;
}
// a commander's purse {att, sup, t}: what the clock has brought since t
export function accrue(p, now) { const n = Math.max(0, Math.floor((now - p.t) / FRONT.tick)); p.t += n * FRONT.tick; p.att = Math.min(FRONT.atkMax, p.att + n); p.sup += n; return n; }
export const shieldLeft = (S, t, now) => (S.own[t] >= 0 && S.gar[t] ? Math.max(0, S.took[t] + FRONT.shield - now) : 0);
// how fast a faction's garrisons age: 1 up to FRONT.wide of the map, then in step with its share
export function pace(S, pi) { const n = S.own.length - S.players.length; return Math.max(1, (count(S, pi) - 1) / n / FRONT.wide); }
export function strength(S, t, now) { const a = (now - S.took[t]) * pace(S, S.own[t]); return a <= FRONT.fresh ? 1 : Math.max(FRONT.low, 1 - (1 - FRONT.low) * (a - FRONT.fresh) / (FRONT.gone - FRONT.fresh)); }
// garrisons past their time go home and the enemy takes the ground back; returns [{t, from, by}]
export function expire(S, now) {
  const out = [], drop = (t, why) => { out.push({ t, from: S.own[t], by: S.gar[t].by, why }); S.own[t] = -1; S.gar[t] = null; };
  const pc = S.players.map((_, pi) => pace(S, pi)), held = (t) => S.own[t] >= 0 && S.gar[t];
  S.own.forEach((o, t) => { if (held(t) && (now - S.took[t]) * pc[o] >= FRONT.gone) drop(t, 'gone'); });
  let want = Math.ceil((S.own.length - S.players.length) * FRONT.wild) - S.own.filter((o) => o < 0).length;
  if (want > 0) for (const t of S.own.map((_, t) => t).filter((t) => held(t) && now - S.took[t] >= FRONT.wildAge).sort((a, b) => S.took[a] - S.took[b])) { if (want-- <= 0) break; drop(t, 'overrun'); }
  return out;
}
export function canAttackFront(B, S, pi, t, now, att) {
  if (S.own[t] === pi) return { ok: false, why: 'Your faction holds it.' };
  if (isHomeOfPlayer(S, t)) return { ok: false, why: 'A faction HQ cannot be attacked.' };
  const c = canAttack(B, S, pi, t); if (!c.ok) return { ok: false, why: 'No road to it: your faction must hold a territory next to it.' };
  if (shieldLeft(S, t, now) > 0) return { ok: false, why: 'Just taken: it is protected for now.', shield: shieldLeft(S, t, now) };
  if (att < 1) return { ok: false, why: 'No attacks left. The next one is on its way.' };
  return { ok: true };
}
export const flags = (S, id) => S.gar.filter((g) => g && g.by && g.by.id === id).length;
