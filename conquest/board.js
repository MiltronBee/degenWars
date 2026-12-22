// degenWars · Conquest map renderer: the War Table's painted board (lab/map.js) with Risk-style territories, roads, owners and
// targets on top. No rules here (conquest/match.js); the game passes a view and gets taps back.
//   const b = createBoard(canvas, B, { onTap: (territoryId | -1) => … }); b.set(view); … b.destroy();
//   view = { own: [player | -1 per territory], fac: [faction per player], me, sel, targets: [ids], gar: [garrison size per territory] }
import { hashSeed, DIRS, toXY, FACTIONS } from './map-core.js';

const S3 = Math.sqrt(3);
const P = { ivory: '#D4C9AD', bumber: '#5C4838', oxide: '#864F3B', char: '#30312F', cad: '#a8322a', warn: '#c0682b', mustard: '#b59a3a', brass: '#d2a75e' };
const TC = { // terrain: base + stroke palette (as lab/map.js)
  wasteland: ['#9a8565', ['#A58F70', '#AF9561', '#8a7556', '#B6AD94', '#6e5a44']],
  city: ['#6b6559', ['#30312F', '#898F8C', '#5C4838', '#7d776a', '#A58F70']],
  forest: ['#55503d', ['#62644C', '#3f3c2e', '#5C4838', '#777256', '#30312F']],
  hills: ['#8c7a58', ['#AF9561', '#A58F70', '#6e5a44', '#B6AD94', '#62644C']],
  mountain: ['#4e4740', ['#30312F', '#5C4838', '#898F8C', '#6b6156', '#211E1B']],
  pass: ['#6f6150', ['#5C4838', '#898F8C', '#A58F70', '#30312F']],
  crater: ['#6e6252', ['#5C4838', '#30312F', '#898F8C', '#A58F70']],
  coast: ['#aea38a', ['#B6AD94', '#D4C9AD', '#A58F70', '#898F8C']],
  sea: ['#2b3d45', ['#34505a', '#22323a', '#45606a', '#485354', '#2f444d']],
  marsh: ['#5a5c3e', ['#62644C', '#4b4d33', '#6d6b3a', '#3a3d2c', '#7a7448']],
  crystal: ['#5d6d6a', ['#485354', '#6f8583', '#898F8C', '#3e4c4b', '#9aa9a3']],
  scrap: ['#6e4a38', ['#864F3B', '#5C4838', '#30312F', '#9a6a4a', '#898F8C']],
  exchange: ['#b9ad90', ['#D4C9AD', '#B6AD94', '#898F8C', '#A58F70']],
  hq: ['#8f7f62', ['#A58F70', '#B6AD94', '#5C4838']],
};
export const FC = [ // faction: light, mid, dark (map-core FACTIONS order: Rust Bears, Verdigris Bulls, Slate Crabs)
  { l: '#e29a78', m: '#b0573b', d: '#5e2a1b' },
  { l: '#bfe0b4', m: '#7d9c78', d: '#2f4a35' },
  { l: '#cfe0f0', m: '#8ba0b4', d: '#34465a' },
];
const BC = [{ face: '#3d3f24', acc: P.mustard }, { face: '#26393b', acc: '#86a7a8' }, { face: '#3e2219', acc: P.warn }]; // biome tokens

function rnd(seed) { let a = seed | 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const hexPath = (c, x, y, s) => { c.beginPath(); for (let k = 0; k < 6; k++) { const a = Math.PI / 3 * k; c.lineTo(x + s * Math.cos(a), y + s * Math.sin(a)); } c.closePath(); };
const stroke = (c, col, w, a = 1) => { c.strokeStyle = col; c.lineWidth = w; c.globalAlpha = a; c.stroke(); c.globalAlpha = 1; };
const disc = (c, x, y, r, face, rim, w = 0.22) => { c.beginPath(); c.arc(x, y, r, 0, 7); c.fillStyle = face; c.fill(); c.lineWidth = r * w; c.strokeStyle = rim; c.stroke(); };
const texCache = {};
const loadImg = (src) => texCache[src] || (texCache[src] = new Promise((res) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => res(null); i.src = src; }));

// inset(): screen px the page covers on each side ({t, r, b, l}); fit() centres the board in what's left
export function createBoard(cv, B, { onTap = () => {}, base = 'conquest/', inset = () => ({}) } = {}) {
  const map = B.m, T = map.tiles, R = map.R, ctx = cv.getContext('2d');
  let W = 0, H = 0, DPR = 1, cam = { x: 0, y: 0, z: 20 }, dirty = true, cache = null, cacheZ = 70, tex = {}, view = { own: [], fac: [], me: 0, sel: -1, targets: [], gar: [] }, raf = 0, alive = true;
  // edge k of a hex (corners k, k+1) faces the neighbour at angle 60k+30: which hex is across it
  const across = T.map((t) => [0, 1, 2, 3, 4, 5].map((k) => { const a = (Math.PI / 3) * k + Math.PI / 6, nx = t.x + S3 * Math.cos(a), ny = t.y + S3 * Math.sin(a); const j = t.nb.find((jj) => jj >= 0 && Math.abs(T[jj].x - nx) < 1e-3 && Math.abs(T[jj].y - ny) < 1e-3); return j === undefined ? -1 : j; }));
  // roads: anchor → the crossing hex pair nearest both anchors → anchor
  const roads = [];
  for (const a of B.T) for (const b of a.nb) if (b > a.id) {
    const A = T[a.hx], Bh = T[B.T[b].hx]; let best = null;
    for (const h of a.hexes) for (const j of T[h].nb) if (j >= 0 && B.tid[j] === b) { const s = Math.hypot(T[h].x - A.x, T[h].y - A.y) + Math.hypot(T[j].x - Bh.x, T[j].y - Bh.y); if (!best || s < best.s) best = { s, h, j }; }
    if (!best) continue;
    const mx = (T[best.h].x + T[best.j].x) / 2, my = (T[best.h].y + T[best.j].y) / 2;
    roads.push({ a: a.id, b, pts: [[A.x, A.y], [mx, my], [Bh.x, Bh.y]] });
  }
  const extent = () => ({ w: 3 * R + 2, h: S3 * (2 * R + 1) });

  // ------------------------------------------------ painted cache (static terrain + territory grooves)
  function buildCache() {
    const ext = extent(), pad = 1.2, cw = Math.ceil((ext.w + pad * 2) * cacheZ), ch = Math.ceil((ext.h + pad * 2) * cacheZ);
    cache = document.createElement('canvas'); cache.width = cw; cache.height = ch;
    const c = cache.getContext('2d'); c.translate(cw / 2, ch / 2); c.scale(cacheZ, cacheZ);
    for (const t of T) { hexPath(c, t.x, t.y, 1.04); c.fillStyle = '#1b1612'; c.fill(); }
    for (const t of T) paintHex(c, t);
    for (const t of T) { if (t.terrain !== 'sea') continue; t.nb.forEach((j) => { if (j < 0 || T[j].terrain === 'sea') return; const o = T[j], mx = (t.x + o.x) / 2, my = (t.y + o.y) / 2, dx = (o.x - t.x) / S3, dy = (o.y - t.y) / S3; c.beginPath(); c.moveTo(mx - dy * 0.55, my + dx * 0.55); c.lineTo(mx + dy * 0.55, my - dx * 0.55); stroke(c, '#d9d2bf', 0.05, 0.55); }); }
    c.lineJoin = 'round';
    for (const t of T) { hexPath(c, t.x, t.y, 0.985); c.strokeStyle = 'rgba(25,19,14,.45)'; c.lineWidth = 0.035; c.stroke(); }
    if (tex.paint) {
      c.save(); c.beginPath(); for (const t of T) { for (let k = 0; k < 6; k++) { const a = Math.PI / 3 * k; c[k ? 'lineTo' : 'moveTo'](t.x + 1.04 * Math.cos(a), t.y + 1.04 * Math.sin(a)); } c.closePath(); } c.clip();
      c.setTransform(1, 0, 0, 1, 0, 0); c.globalCompositeOperation = 'overlay'; c.globalAlpha = 0.42;
      c.fillStyle = c.createPattern(tex.paint, 'repeat'); c.fillRect(0, 0, cw, ch); c.restore(); c.globalCompositeOperation = 'source-over'; c.globalAlpha = 1;
    }
    for (const rv of map.rivers) drawRiver(c, rv);
    cache.off = { x: -cw / 2 / cacheZ, y: -ch / 2 / cacheZ, w: cw / cacheZ, h: ch / cacheZ };
  }
  function paintHex(c, t) {
    const r = rnd(hashSeed(map.seed + ':' + t.i)), [base, pal] = TC[t.terrain] || TC.wasteland;
    c.save(); hexPath(c, t.x, t.y, 1.0); c.clip();
    c.fillStyle = base; c.fillRect(t.x - 1.1, t.y - 1.1, 2.2, 2.2);
    t.nb.forEach((j) => { if (j < 0) return; const o = T[j]; if (o.terrain === t.terrain) return; const g = c.createLinearGradient(t.x, t.y, (t.x + o.x) / 2, (t.y + o.y) / 2); g.addColorStop(0.45, 'rgba(0,0,0,0)'); g.addColorStop(1, (TC[o.terrain] || TC.wasteland)[0] + '88'); c.fillStyle = g; c.fillRect(t.x - 1.1, t.y - 1.1, 2.2, 2.2); });
    const flow = (t.wedge * 2.1 + (t.terrain === 'sea' ? 0 : 0.6)) + (r() - 0.5) * 0.8, n = t.terrain === 'sea' ? 26 : 34; c.lineCap = 'round';
    for (let k = 0; k < n; k++) {
      const x = t.x + (r() - 0.5) * 1.9, y = t.y + (r() - 0.5) * 1.8, a = (t.terrain === 'sea' ? 0 : flow) + (r() - 0.5) * 0.9, L = 0.18 + r() * 0.45;
      c.strokeStyle = pal[Math.floor(r() * pal.length)]; c.globalAlpha = 0.25 + r() * 0.45; c.lineWidth = 0.04 + r() * 0.12;
      c.beginPath(); c.moveTo(x - Math.cos(a) * L / 2, y - Math.sin(a) * L / 2); c.quadraticCurveTo(x + (r() - 0.5) * 0.12, y + (r() - 0.5) * 0.12, x + Math.cos(a) * L / 2, y + Math.sin(a) * L / 2); c.stroke();
    }
    c.globalAlpha = 1; MOTIF[t.terrain] && MOTIF[t.terrain](c, t, r);
    const g = c.createLinearGradient(t.x - 0.9, t.y - 0.9, t.x + 0.9, t.y + 0.9); g.addColorStop(0, 'rgba(240,220,170,.10)'); g.addColorStop(1, 'rgba(10,6,3,.22)'); c.fillStyle = g; c.fillRect(t.x - 1.1, t.y - 1.1, 2.2, 2.2);
    c.restore();
  }
  const MOTIF = {
    wasteland(c, t, r) { for (let k = 0; k < 3; k++) { let x = t.x + (r() - 0.5) * 1.2, y = t.y + (r() - 0.5) * 1.1; c.beginPath(); c.moveTo(x, y); for (let s = 0; s < 4; s++) { x += (r() - 0.3) * 0.22; y += (r() - 0.5) * 0.22; c.lineTo(x, y); } stroke(c, '#3e3122', 0.025, 0.6); } },
    city(c, t, r) { for (let k = 0; k < 8; k++) { const x = t.x + (r() - 0.5) * 1.25, y = t.y + (r() - 0.5) * 1.1, w = 0.1 + r() * 0.17, h = 0.12 + r() * (k < 2 ? 0.55 : 0.28); c.fillStyle = r() < 0.5 ? '#2c2b28' : '#3d3a33'; c.globalAlpha = 0.85; c.beginPath(); c.moveTo(x, y); c.lineTo(x, y - h); c.lineTo(x + w * 0.55, y - h + (r() - 0.3) * 0.12); c.lineTo(x + w, y - h * (0.6 + r() * 0.4)); c.lineTo(x + w, y); c.closePath(); c.fill(); c.globalAlpha = 0.5; c.fillStyle = '#c9bd9f'; c.fillRect(x, y - h, 0.025, h); c.globalAlpha = 1; } },
    forest(c, t, r) { for (let k = 0; k < 10; k++) { const x = t.x + (r() - 0.5) * 1.3, y = t.y + (r() - 0.5) * 1.2 + 0.2, h = 0.22 + r() * 0.3; c.beginPath(); c.moveTo(x, y); c.lineTo(x + (r() - 0.5) * 0.05, y - h); c.moveTo(x, y - h * 0.55); c.lineTo(x - 0.09, y - h * 0.8); c.moveTo(x, y - h * 0.4); c.lineTo(x + 0.1, y - h * 0.7); stroke(c, '#26231b', 0.03, 0.85); } },
    hills(c, t, r) { for (let k = 0; k < 3; k++) { const x = t.x + (r() - 0.5) * 0.9, y = t.y + (r() - 0.5) * 0.8 + 0.15, w = 0.35 + r() * 0.25; c.beginPath(); c.ellipse(x, y, w, w * 0.55, 0, Math.PI, 0); c.fillStyle = '#7a6a4c'; c.globalAlpha = 0.7; c.fill(); c.beginPath(); c.ellipse(x, y, w, w * 0.55, 0, Math.PI, Math.PI * 1.55); stroke(c, '#d1bf92', 0.05, 0.55); c.beginPath(); c.ellipse(x, y, w, w * 0.55, 0, Math.PI * 1.6, 0); stroke(c, '#3b2f22', 0.05, 0.6); c.globalAlpha = 1; } },
    mountain(c, t, r) { const peaks = 2 + Math.floor(r() * 2); for (let k = 0; k < peaks; k++) { const x = t.x + (k - (peaks - 1) / 2) * 0.55 + (r() - 0.5) * 0.15, b = t.y + 0.55, h = 0.85 + r() * 0.45, w = 0.42 + r() * 0.15, px = x + (r() - 0.5) * 0.15; c.beginPath(); c.moveTo(x - w, b); c.lineTo(px, b - h); c.lineTo(px + 0.02, b); c.closePath(); c.fillStyle = '#9b8b70'; c.fill(); c.beginPath(); c.moveTo(px, b - h); c.lineTo(x + w, b); c.lineTo(px + 0.02, b); c.closePath(); c.fillStyle = '#2d2925'; c.fill(); c.beginPath(); c.moveTo(px - 0.13, b - h + 0.2); c.lineTo(px, b - h); c.lineTo(px + 0.1, b - h + 0.16); c.fillStyle = '#ddd5c2'; c.globalAlpha = 0.8; c.fill(); c.globalAlpha = 1; } },
    pass(c, t, r) { MOTIF.mountain(c, { x: t.x - 0.62, y: t.y - 0.05 }, r); MOTIF.mountain(c, { x: t.x + 0.62, y: t.y - 0.05 }, r); c.beginPath(); c.moveTo(t.x, t.y - 0.95); c.bezierCurveTo(t.x + 0.2, t.y - 0.3, t.x - 0.2, t.y + 0.3, t.x, t.y + 0.95); c.setLineDash([0.09, 0.07]); stroke(c, '#e2d6b8', 0.07, 0.85); c.setLineDash([]); },
    crater(c, t, r) { const x = t.x + (r() - 0.5) * 0.3, y = t.y + (r() - 0.5) * 0.3, w = 0.5 + r() * 0.15; c.beginPath(); c.ellipse(x, y, w, w * 0.7, 0, 0, 7); c.fillStyle = '#2f2923'; c.globalAlpha = 0.75; c.fill(); c.globalAlpha = 1; c.beginPath(); c.ellipse(x, y, w, w * 0.7, 0, Math.PI * 0.05, Math.PI * 0.95); stroke(c, '#cdbb92', 0.07, 0.7); },
    coast(c, t) { t.nb.forEach((j) => { if (j < 0 || T[j].terrain !== 'sea') return; const o = T[j], mx = (t.x + o.x) / 2, my = (t.y + o.y) / 2; c.beginPath(); c.arc(mx, my, 0.55, 0, 7); c.fillStyle = '#3f4b4a'; c.globalAlpha = 0.9; c.fill(); c.beginPath(); c.arc(mx, my, 0.6, 0, 7); stroke(c, '#dcd3bd', 0.04, 0.6); c.globalAlpha = 1; }); },
    sea(c, t, r) { for (let k = 0; k < 6; k++) { const x = t.x + (r() - 0.5) * 1.4, y = t.y + (r() - 0.5) * 1.3; c.beginPath(); c.moveTo(x - 0.18, y); c.quadraticCurveTo(x - 0.06, y - 0.07, x, y); c.quadraticCurveTo(x + 0.08, y + 0.06, x + 0.18, y); stroke(c, '#9aa7a2', 0.025, 0.45); } },
    marsh(c, t, r) { for (let k = 0; k < 4; k++) { const x = t.x + (r() - 0.5) * 1.1, y = t.y + (r() - 0.5) * 1.0; c.beginPath(); c.ellipse(x, y, 0.16 + r() * 0.18, 0.07 + r() * 0.06, 0, 0, 7); c.fillStyle = '#2b3426'; c.globalAlpha = 0.85; c.fill(); c.globalAlpha = 1; } },
    crystal(c, t, r) { for (let k = 0; k < 6; k++) { const x = t.x + (r() - 0.5) * 1.2, y = t.y + (r() - 0.5) * 1.1 + 0.1, h = 0.2 + r() * 0.35, w = 0.06 + r() * 0.07, lean = (r() - 0.5) * 0.2; c.beginPath(); c.moveTo(x - w, y); c.lineTo(x + lean, y - h); c.lineTo(x + w, y); c.closePath(); c.fillStyle = r() < 0.5 ? '#7d9896' : '#516867'; c.fill(); } },
    scrap(c, t, r) { for (let k = 0; k < 6; k++) { const x = t.x + (r() - 0.5) * 1.2, y = t.y + (r() - 0.5) * 1.1; c.beginPath(); for (let q = 0; q < 5; q++) { const a = q / 5 * 6.28 + r() * 0.5, d = 0.07 + r() * 0.12; c.lineTo(x + Math.cos(a) * d * 1.4, y + Math.sin(a) * d); } c.closePath(); c.fillStyle = r() < 0.5 ? '#7a3e2a' : '#3a2a22'; c.fill(); } },
    exchange(c, t, r) { for (let k = 0; k < 14; k++) { const x = t.x + (r() - 0.5) * 1.4, y = t.y + (r() - 0.5) * 1.3, w = 0.07 + r() * 0.09, h = 0.15 + r() * 0.35; c.fillStyle = r() < 0.5 ? '#3a3a35' : '#565550'; c.globalAlpha = 0.8; c.fillRect(x, y - h, w, h); c.fillStyle = '#e6dcc2'; c.globalAlpha = 0.5; c.fillRect(x, y - h, 0.018, h); c.globalAlpha = 1; }
      if (t.ring === 0) { c.beginPath(); c.moveTo(t.x - 0.2, t.y + 0.4); c.lineTo(t.x - 0.06, t.y - 0.95); c.lineTo(t.x + 0.06, t.y - 0.95); c.lineTo(t.x + 0.2, t.y + 0.4); c.closePath(); c.fillStyle = '#26231f'; c.fill(); c.fillStyle = P.brass; c.fillRect(t.x - 0.03, t.y - 0.9, 0.06, 0.25); } },
    hq(c, t) { hexPath(c, t.x, t.y, 0.62); c.fillStyle = '#4b4338'; c.fill(); hexPath(c, t.x, t.y, 0.62); stroke(c, '#cdbf9c', 0.04, 0.5); },
  };
  function drawRiver(c, rv) {
    const V = map.verts, pts = rv.path.map((v) => [V[v].x, V[v].y]);
    const line = () => { c.beginPath(); c.moveTo(pts[0][0], pts[0][1]); for (let k = 1; k < pts.length - 1; k++) { const mx = (pts[k][0] + pts[k + 1][0]) / 2, my = (pts[k][1] + pts[k + 1][1]) / 2; c.quadraticCurveTo(pts[k][0], pts[k][1], mx, my); } const l = pts[pts.length - 1]; c.lineTo(l[0], l[1]); };
    c.lineCap = 'round'; c.lineJoin = 'round';
    line(); stroke(c, '#1a1715', 0.3, 0.85); line(); stroke(c, '#4b5d5d', 0.19, 1); line(); stroke(c, '#7d908b', 0.07, 0.7);
  }

  // ------------------------------------------------ live layers
  const flagMark = (c, x, y) => { // The Front: a gold pennant on the ground your own army guards
    c.lineCap = 'round'; c.beginPath(); c.moveTo(x, y + 0.62); c.lineTo(x, y - 0.2); stroke(c, '#1a130d', 0.16); stroke(c, '#fff1c8', 0.07);
    c.beginPath(); c.moveTo(x, y - 0.2); c.lineTo(x + 0.56, y); c.lineTo(x, y + 0.22); c.closePath(); c.fillStyle = '#ffd23f'; c.fill(); stroke(c, '#1a130d', 0.06); };
  const toW = (sx, sy) => [(sx - W / 2) / cam.z + cam.x, (sy - H / 2) / cam.z + cam.y];
  function pickTerr(sx, sy) {
    const [x, y] = toW(sx, sy), q = (2 / 3) * x, r = (-1 / 3) * x + (S3 / 3) * y;
    let rx = Math.round(q), rz = Math.round(r); const ry = Math.round(-q - r), dx = Math.abs(rx - q), dz = Math.abs(rz - r), dy = Math.abs(ry + q + r);
    if (dx > dy && dx > dz) rx = -ry - rz; else if (dy <= dz) rz = -rx - ry;
    const t = T.find((t) => t.q === rx && t.r === rz); return t ? B.tid[t.i] : -1;
  }
  const facOf = (t) => { const o = view.own[t]; return o >= 0 ? view.fac[o] : -1; };
  // the outline of one territory: every hex edge that faces another territory (or nothing)
  function outline(c, id) { c.beginPath(); for (const h of B.T[id].hexes) { const t = T[h]; for (let k = 0; k < 6; k++) { const j = across[h][k]; if (j >= 0 && B.tid[j] === id) continue; const a0 = (Math.PI / 3) * k, a1 = a0 + Math.PI / 3; c.moveTo(t.x + Math.cos(a0), t.y + Math.sin(a0)); c.lineTo(t.x + Math.cos(a1), t.y + Math.sin(a1)); } } }
  function fillTerr(c, id, col, a) { c.globalAlpha = a; c.fillStyle = col; for (const h of B.T[id].hexes) { hexPath(c, T[h].x, T[h].y, 1.0); c.fill(); } c.globalAlpha = 1; }
  function draw(now) {
    dirty = false;
    const c = ctx, z = cam.z; c.setTransform(DPR, 0, 0, DPR, 0, 0); c.clearRect(0, 0, W, H);
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-cam.x, -cam.y);
    c.fillStyle = '#1e150f'; c.fillRect(-90, -90, 180, 180);
    if (tex.table) { const e = extent(), sz = Math.max(e.w, e.h) * 2.4; c.drawImage(tex.table, -sz / 2, -sz / 2, sz, sz); }
    drawFrame(c);
    if (cache) c.drawImage(cache, cache.off.x, cache.off.y, cache.off.w, cache.off.h);
    // owners: a wash of the faction's colour; neutral ground stays the painting, a little darker the harder it is
    for (const r of B.T) { const f = facOf(r.id); if (f >= 0) fillTerr(c, r.id, FC[f].m, 0.42); else if (r.kind !== 'hq') fillTerr(c, r.id, '#140c06', Math.min(0.32, 0.04 + r.wave * 0.013)); }
    // territory borders: a dark groove between every pair, the owner's colour inside its own
    c.lineCap = 'round';
    for (const r of B.T) { outline(c, r.id); stroke(c, '#140e09', 0.13, 0.85); }
    for (const r of B.T) { const f = facOf(r.id); if (f < 0) continue; c.save(); c.beginPath(); for (const h of r.hexes) hexPath(c, T[h].x, T[h].y, 1.0); c.clip(); outline(c, r.id); stroke(c, FC[f].l, 0.22, 0.95); c.restore(); }
    // roads
    const tg = new Set(view.targets), mine = (id) => view.own[id] === view.me;
    // only the roads that matter now (owner 2026-12-04: "muchas líneas… no deberían verse todas, solo las disponibles para
    // atacar"; then "caminos que conectan de un conquistado a otro no deberían salir"): gold from your ground to what you can
    // attack, and a thin dashed line for the roads of the territory you tapped (where it leads). Every other road stays hidden.
    const sel = view.sel;
    for (const rd of roads) {
      const hot = (mine(rd.a) && tg.has(rd.b)) || (mine(rd.b) && tg.has(rd.a)), ofSel = sel >= 0 && (rd.a === sel || rd.b === sel), [p0, p1, p2] = rd.pts;
      if (!hot && !ofSel) continue;
      const path = () => { c.beginPath(); c.moveTo(p0[0], p0[1]); c.quadraticCurveTo(p1[0], p1[1], p2[0], p2[1]); };
      c.lineCap = 'round';
      if (hot) { path(); stroke(c, '#140d08', 0.24, 0.6); path(); stroke(c, '#ffd166', 0.12, 1); c.setLineDash([0.14, 0.22]); c.lineDashOffset = -((now / 50) % 36) / 10; path(); stroke(c, '#fff8e2', 0.055, 0.95); c.setLineDash([]); }
      else { c.setLineDash([0.16, 0.14]); path(); stroke(c, '#140d08', 0.13, 0.5); path(); stroke(c, '#efe6d2', 0.05, 0.8); c.setLineDash([]); }
      c.lineCap = 'butt';
    }
    // targets pulse, the selection glows
    const pulse = 0.5 + 0.5 * Math.sin(now / 260);
    for (const id of view.targets) { outline(c, id); stroke(c, '#ffd77a', 0.1 + 0.05 * pulse, 0.45 + 0.4 * pulse); }
    if (view.sel >= 0) { outline(c, view.sel); stroke(c, '#1a120b', 0.3, 0.9); outline(c, view.sel); stroke(c, '#fff1c8', 0.12, 1); }
    // pieces
    for (const r of B.T) marker(c, r, z);
    labels(c, z);
    if (view.flash >= 0 && view.flashT && now - view.flashT < 1600) { const k = (now - view.flashT) / 1600, r = B.T[view.flash]; outline(c, r.id); stroke(c, '#ffffff', 0.3 * (1 - k), 1 - k); dirty = true; }
    c.restore();
    const g = c.createRadialGradient(W * 0.46, H * 0.42, Math.min(W, H) * 0.15, W / 2, H / 2, Math.max(W, H) * 0.78);
    g.addColorStop(0, 'rgba(255,214,150,0.05)'); g.addColorStop(0.55, 'rgba(20,12,6,0.10)'); g.addColorStop(1, 'rgba(8,5,3,0.7)'); c.fillStyle = g; c.fillRect(0, 0, W, H);
  }
  function drawFrame(c) {
    const k = R + 1.25, pts = []; for (let q = 0; q < 6; q++) { const [dq, dr] = DIRS[q]; pts.push(toXY(dq * k, dr * k)); }
    const poly = (s) => { c.beginPath(); pts.forEach(([x, y], q) => (q ? c.lineTo(x * s, y * s) : c.moveTo(x * s, y * s))); c.closePath(); };
    c.save(); c.shadowColor = 'rgba(0,0,0,.8)'; c.shadowBlur = 40; poly(1.06); c.fillStyle = '#2a1d14'; c.fill(); c.restore();
    poly(1.06); stroke(c, '#140e0a', 0.35, 1); poly(1.0); c.fillStyle = '#1b1612'; c.fill(); poly(1.0); stroke(c, '#8a6a3c', 0.12, 0.9); poly(0.985); stroke(c, '#e0bf7a', 0.025, 0.45);
  }
  function marker(c, r, z) {
    const t = T[r.hx], x = t.x, y = t.y, f = facOf(r.id);
    if (r.kind === 'hq') { piece(c, x, y, f >= 0 ? f : -1, 1.15, f >= 0 ? FACTIONS[f].id : '?', view.own[r.id] === view.me); if (f < 0) waveTag(c, x + 0.62, y - 0.5, r); }
    else if (f >= 0) { piece(c, x, y, f, 0.72, view.gar[r.id] ? String(view.gar[r.id]) : '', view.own[r.id] === view.me); if (view.flag && view.flag[r.id]) flagMark(c, x + 0.42, y - 0.62); }
    else if (r.kind === 'lair') { lairIcon(c, x, y, r.biome); waveTag(c, x + 0.5, y - 0.5, r); }
    else if (r.kind === 'exchange') { disc(c, x, y + 0.05, 0.5, '#2b241c', P.brass); c.fillStyle = '#e6c47e'; txt(c, '$', x, y + 0.06, 0.3, 'bold {}px Impact,"Arial Black",sans-serif', 'middle'); waveTag(c, x + 0.55, y - 0.45, r); }
    else if (r.kind === 'lmk') { disc(c, x, y, 0.42, '#2b241c', P.brass); c.fillStyle = '#e6c47e'; txt(c, '★', x, y + 0.02, 0.34, 'bold {}px Impact,"Arial Black",sans-serif', 'middle'); waveTag(c, x + 0.5, y - 0.45, r); }
    else token(c, x, y, r);
  }
  function token(c, x, y, r) { // a neutral territory: the enemy's chip with the wave it plays as
    const bc = BC[r.biome || 0], rr = 0.36;
    c.beginPath(); c.ellipse(x, y + rr * 0.3, rr, rr * 0.6, 0, 0, 7); c.fillStyle = '#0c0908'; c.fill();
    c.beginPath(); c.ellipse(x, y, rr, rr * 0.62, 0, 0, 7); c.fillStyle = bc.face; c.fill(); c.lineWidth = 0.05; c.strokeStyle = '#a98a52'; c.stroke();
    c.fillStyle = '#f3e6c4'; txt(c, String(r.wave), x, y + 0.01, 0.32, 'bold {}px "Courier New",monospace', 'middle');
  }
  function waveTag(c, x, y, r) { const boss = r.wave % 10 === 0; c.fillStyle = boss ? '#7a1d16' : '#5a4320'; c.strokeStyle = '#e6c47e'; c.lineWidth = 0.03; c.beginPath(); c.roundRect ? c.roundRect(x - 0.32, y - 0.16, 0.64, 0.32, 0.08) : c.rect(x - 0.32, y - 0.16, 0.64, 0.32); c.fill(); c.stroke(); c.fillStyle = '#f3e6c4'; txt(c, (boss ? 'B' : 'E') + r.wave, x, y + 0.01, 0.2, 'bold {}px "Courier New",monospace', 'middle'); }
  // canvas text at a fraction of a pixel, scaled up, comes out with ragged spacing: draw it at TXK times the size, scaled down
  const TXK = 64;
  function txt(c, s, x, y, size, font, base) { c.save(); c.translate(x, y); c.scale(1 / TXK, 1 / TXK); c.font = font.replace('{}', (size * TXK).toFixed(1)); c.textAlign = 'center'; c.textBaseline = base || 'alphabetic'; c.fillText(s, 0, 0); c.restore(); }
  function txtW(c, s, size, font) { c.save(); c.font = font.replace('{}', (size * TXK).toFixed(1)); const w = c.measureText(s).width / TXK; c.restore(); return w; }
  const LFONT = '600 {}px "Barlow Condensed","Chakra Petch","Arial Narrow",sans-serif';
  // names (owner 2026-12-04: always visible, as on Demacia Rising's map, in our own look): a parchment tag per territory with an
  // icon for its kind (castle HQ, swords lair, star landmark, $ the Exchange, peak pass, house land) in its owner's colour.
  // Each tag tries below, above, right and left of its piece and takes the first spot clear of the pieces and the tags
  // already placed; the selection, your targets, held ground, HQs, lairs, landmarks and the Exchange go first and always show
  // (on the least crowded spot if none is clear). On a small screen (zoomed far out) plain neutral land waits for a zoom.
  function iconPath(c, kind) { // unit glyphs, about 2 across
    c.beginPath();
    if (kind === 'hq') { const p = [[-0.8, 0.8], [-0.8, -0.55], [-0.48, -0.55], [-0.48, -0.25], [-0.16, -0.25], [-0.16, -0.55], [0.16, -0.55], [0.16, -0.25], [0.48, -0.25], [0.48, -0.55], [0.8, -0.55], [0.8, 0.8]]; p.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.closePath(); return 'fill'; }
    if (kind === 'lmk') { for (let k = 0; k < 10; k++) { const a = -Math.PI / 2 + (k * Math.PI) / 5, r = k % 2 ? 0.42 : 0.95; c.lineTo(r * Math.cos(a), r * Math.sin(a)); } c.closePath(); return 'fill'; }
    if (kind === 'pass') { [[-0.95, 0.7], [-0.3, -0.6], [0.05, -0.05], [0.35, -0.4], [0.95, 0.7]].forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.closePath(); return 'fill'; }
    if (kind === 'lair') { c.moveTo(-0.75, -0.75); c.lineTo(0.75, 0.75); c.moveTo(0.75, -0.75); c.lineTo(-0.75, 0.75); c.moveTo(0.3, 0.8); c.lineTo(0.8, 0.3); c.moveTo(-0.3, 0.8); c.lineTo(-0.8, 0.3); return 'stroke'; }
    [[-0.7, 0.75], [-0.7, -0.05], [0, -0.75], [0.7, -0.05], [0.7, 0.75]].forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.closePath(); return 'fill';
  }
  function split(s) { if (s.length <= 13 || !s.includes(' ')) return [s]; let best = -1; for (let i = 0; i < s.length; i++) if (s[i] === ' ' && (best < 0 || Math.abs(i - s.length / 2) < Math.abs(best - s.length / 2))) best = i; return [s.slice(0, best), s.slice(best + 1)]; }
  function labels(c, z) {
    const tg = new Set(view.targets), pr = (r) => (r.id === view.sel ? 0 : tg.has(r.id) ? 1 : view.own[r.id] >= 0 ? 2 : r.kind !== 'land' && r.kind !== 'pass' ? 3 : 4);
    const small = z < 24, s = Math.max(0.2, Math.min(0.36, (small ? 10 : 12) / z)), lh = s * 1.08, ir = s * 0.78;
    const L = B.T.filter((r) => !small || pr(r) < 4).sort((a, b) => pr(a) - pr(b) || a.id - b.id);
    const hit = (a, b) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;
    // what a tag must not cover: every piece, and the wave tag (E15, B20) beside lairs, landmarks, the Exchange and a neutral HQ
    const boxes = [];
    if (view.flag) for (const r of B.T) if (view.flag[r.id]) { const t = T[r.hx]; boxes.push({ x0: t.x + 0.36, x1: t.x + 1, y0: t.y - 0.86, y1: t.y }); } // your own pennants
    for (const r of B.T) {
      const t = T[r.hx], f = facOf(r.id), tall = r.kind === 'hq' || f >= 0, rad = r.kind === 'lair' || r.kind === 'exchange' ? 0.52 : 0.42;
      boxes.push({ x0: t.x - rad, x1: t.x + rad, y0: t.y - (tall ? 0.85 : rad), y1: t.y + rad });
      if (f < 0 && (r.kind === 'lair' || r.kind === 'lmk' || r.kind === 'exchange' || r.kind === 'hq')) boxes.push({ x0: t.x + 0.15, x1: t.x + 0.97, y0: t.y - 0.7, y1: t.y - 0.26 });
    }
    const over = (b) => boxes.reduce((n, o) => n + (hit(o, b) ? (Math.min(o.x1, b.x1) - Math.max(o.x0, b.x0)) * (Math.min(o.y1, b.y1) - Math.max(o.y0, b.y0)) : 0), 0);
    for (const r of L) {
      const t = T[r.hx], f = facOf(r.id), lines = split(r.name), tw = Math.max(...lines.map((l) => txtW(c, l, s, LFONT)));
      const w = ir * 2 + s * 0.35 + tw + s * 0.5, h = Math.max(lines.length * lh + s * 0.42, ir * 2 + s * 0.24), top = r.kind === 'hq' || f >= 0 ? 0.95 : 0.5;
      const spots = [[t.x - w / 2, t.y + 0.46], [t.x - w / 2, t.y - top - h], [t.x + 0.5, t.y - h / 2 + 0.12], [t.x - 0.5 - w, t.y - h / 2], [t.x + 0.4, t.y + 0.3], [t.x - 0.4 - w, t.y + 0.3]];
      const cand = spots.map(([x0, y0]) => ({ x0, x1: x0 + w, y0, y1: y0 + h }));
      let at = cand.find((b) => !boxes.some((o) => hit(o, b)));
      if (!at) { if (pr(r) > (small ? 2 : 3)) continue; at = cand.reduce((a, b) => (over(b) < over(a) ? b : a)); } // must show: the least crowded spot
      boxes.push(at);
      const hi = r.id === view.sel, isT = tg.has(r.id), rr = Math.min(h / 2, s * 0.5);
      c.beginPath(); c.roundRect ? c.roundRect(at.x0, at.y0, w, h, rr) : c.rect(at.x0, at.y0, w, h);
      c.save(); c.shadowColor = 'rgba(0,0,0,.55)'; c.shadowBlur = 0.25 * z; c.shadowOffsetY = 0.04 * z; c.fillStyle = hi ? '#fffaf0' : '#efe5cd'; c.fill(); c.restore();
      c.lineWidth = hi ? 0.07 : isT ? 0.06 : 0.03; c.strokeStyle = hi ? '#ffffff' : isT ? '#e0a33a' : '#6b5238'; c.stroke();
      const cx = at.x0 + s * 0.22 + ir, cy = at.y0 + h / 2;
      c.beginPath(); c.arc(cx, cy, ir, 0, 7); c.fillStyle = f >= 0 ? FC[f].m : r.kind === 'exchange' ? '#5a4320' : '#2c241c'; c.fill(); c.lineWidth = 0.025; c.strokeStyle = f >= 0 ? FC[f].d : '#1a130d'; c.stroke();
      c.fillStyle = c.strokeStyle = '#f6ecd3';
      if (r.kind === 'exchange') txt(c, '$', cx, cy + s * 0.04, s * 1.05, 'bold {}px Impact,"Arial Black",sans-serif', 'middle');
      else { c.save(); c.translate(cx, cy); const g = ir * 0.55; c.scale(g, g); const how = iconPath(c, r.kind); if (how === 'fill') c.fill(); else { c.lineWidth = 0.28; c.lineCap = 'round'; c.stroke(); } c.restore(); }
      c.fillStyle = '#2a1f14'; const tx = at.x0 + ir * 2 + s * 0.35 + tw / 2, ty0 = cy - ((lines.length - 1) * lh) / 2;
      lines.forEach((l, i) => txt(c, l, tx, ty0 + i * lh, s, hi || isT ? LFONT.replace('600', '700') : LFONT, 'middle'));
    }
  }
  function lairIcon(c, x, y, b) {
    const r = 0.5; c.beginPath(); c.arc(x, y + 0.06, r, 0, 7); c.fillStyle = '#000b'; c.fill(); disc(c, x, y, r, BC[b || 0].face, '#6d5432');
    c.beginPath(); c.arc(x, y, r * 0.78, 0, 7); c.lineWidth = 0.035; c.strokeStyle = P.cad; c.stroke();
    c.fillStyle = '#d8ccb0'; c.beginPath(); c.arc(x, y - 0.06, 0.2, Math.PI, 0); c.lineTo(x + 0.15, y + 0.12); c.lineTo(x - 0.15, y + 0.12); c.closePath(); c.fill();
    c.fillStyle = BC[b || 0].face; c.beginPath(); c.arc(x - 0.08, y - 0.04, 0.05, 0, 7); c.arc(x + 0.08, y - 0.04, 0.05, 0, 7); c.fill();
  }
  // a carved wooden piece: a keep (HQ, big) or a banner post (a held territory, with its garrison's size)
  function piece(c, x, y0, f, big, n, me) {
    const col = f >= 0 ? FC[f] : { l: '#bdb3a0', m: '#77705f', d: '#3a352c' }, k = big * 0.55, y = y0 + 0.3 * k;
    c.beginPath(); c.ellipse(x + 0.06 * k, y + 0.1 * k, 0.55 * k, 0.2 * k, 0, 0, 7); c.fillStyle = 'rgba(8,5,3,.6)'; c.fill();
    const h = big > 1 ? 1.05 : 0.8;
    const body = () => { c.beginPath(); c.moveTo(x - 0.42 * k, y); c.lineTo(x - 0.32 * k, y - h * k); c.lineTo(x - 0.36 * k, y - h * k); c.lineTo(x - 0.36 * k, y - (h + 0.2) * k); c.lineTo(x - 0.16 * k, y - (h + 0.2) * k); c.lineTo(x - 0.16 * k, y - (h + 0.08) * k); c.lineTo(x + 0.16 * k, y - (h + 0.08) * k); c.lineTo(x + 0.16 * k, y - (h + 0.2) * k); c.lineTo(x + 0.36 * k, y - (h + 0.2) * k); c.lineTo(x + 0.36 * k, y - h * k); c.lineTo(x + 0.32 * k, y - h * k); c.lineTo(x + 0.42 * k, y); c.closePath(); };
    body(); c.fillStyle = col.m; c.fill();
    c.save(); body(); c.clip(); c.fillStyle = col.d; c.globalAlpha = 0.55; c.fillRect(x + 0.05 * k, y - 1.5 * k, 0.6 * k, 1.6 * k); c.globalAlpha = 0.6; c.strokeStyle = col.l; c.lineWidth = 0.05 * k; c.beginPath(); c.moveTo(x - 0.28 * k, y - 0.05 * k); c.lineTo(x - 0.25 * k, y - 1.1 * k); c.stroke(); c.restore(); c.globalAlpha = 1;
    body(); c.strokeStyle = me ? '#fff1c8' : '#150f0a'; c.lineWidth = (me ? 0.07 : 0.045) * k; c.stroke();
    if (n) { c.fillStyle = '#f0e4c6'; txt(c, n, x, y - 0.32 * k, 0.38 * k, '{}px Impact,"Arial Black",sans-serif'); }
  }

  // ------------------------------------------------ camera, input, loop
  function resize() { const r = cv.getBoundingClientRect(); DPR = Math.min(2, window.devicePixelRatio || 1); W = Math.max(1, r.width); H = Math.max(1, r.height); cv.width = Math.round(W * DPR); cv.height = Math.round(H * DPR); dirty = true; }
  const ins = () => { const o = inset() || {}; return { t: o.t || 0, r: o.r || 0, b: o.b || 0, l: o.l || 0 }; };
  const fitZ = () => { const e = extent(), i = ins(); return Math.min(Math.max(80, W - i.l - i.r) / (e.w + 1.6), Math.max(80, H - i.t - i.b) / (e.h + 1.6)); };
  const clampZ = (z) => Math.max(fitZ() * 0.85, Math.min(120, z));
  const clampCam = () => { const e = extent(); cam.x = Math.max(-e.w / 2, Math.min(e.w / 2, cam.x)); cam.y = Math.max(-e.h / 2, Math.min(e.h / 2, cam.y)); };
  function fit() { const i = ins(); cam.z = fitZ(); cam.x = (i.r - i.l) / (2 * cam.z); cam.y = (i.b - i.t) / (2 * cam.z); dirty = true; }
  function zoomAt(sx, sy, f) { const [wx, wy] = toW(sx, sy); cam.z = clampZ(cam.z * f); cam.x = wx - (sx - W / 2) / cam.z; cam.y = wy - (sy - H / 2) / cam.z; clampCam(); dirty = true; }
  const ptrs = new Map(); let pan = null, pinch = null, downAt = null;
  const onDown = (e) => { cv.setPointerCapture(e.pointerId); ptrs.set(e.pointerId, [e.offsetX, e.offsetY]); downAt = { x: e.offsetX, y: e.offsetY, t: performance.now(), moved: false };
    if (ptrs.size === 1) pan = { x: e.offsetX, y: e.offsetY, cx: cam.x, cy: cam.y };
    if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; pinch = { d: Math.hypot(a[0] - b[0], a[1] - b[1]), z: cam.z, m: toW((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) }; pan = null; } };
  const onMove = (e) => { if (!ptrs.has(e.pointerId)) return; ptrs.set(e.pointerId, [e.offsetX, e.offsetY]);
    if (downAt && Math.hypot(e.offsetX - downAt.x, e.offsetY - downAt.y) > 6) downAt.moved = true;
    if (pinch && ptrs.size >= 2) { const [a, b] = [...ptrs.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]), mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2; cam.z = clampZ(pinch.z * d / pinch.d); cam.x = pinch.m[0] - (mx - W / 2) / cam.z; cam.y = pinch.m[1] - (my - H / 2) / cam.z; clampCam(); dirty = true; }
    else if (pan && downAt && downAt.moved) { cam.x = pan.cx - (e.offsetX - pan.x) / cam.z; cam.y = pan.cy - (e.offsetY - pan.y) / cam.z; clampCam(); dirty = true; } };
  const onUp = (e) => { if (!ptrs.has(e.pointerId)) return; ptrs.delete(e.pointerId); if (ptrs.size < 2) pinch = null;
    if (ptrs.size === 0 && downAt && !downAt.moved && performance.now() - downAt.t < 600 && e.type === 'pointerup') onTap(pickTerr(e.offsetX, e.offsetY));
    if (ptrs.size === 1) { const [p] = [...ptrs.values()]; pan = { x: p[0], y: p[1], cx: cam.x, cy: cam.y }; } else pan = null; };
  const onWheel = (e) => { e.preventDefault(); zoomAt(e.offsetX, e.offsetY, Math.exp(-e.deltaY * 0.0015)); };
  cv.addEventListener('pointerdown', onDown); cv.addEventListener('pointermove', onMove); cv.addEventListener('pointerup', onUp); cv.addEventListener('pointercancel', onUp); cv.addEventListener('wheel', onWheel, { passive: false });
  const ro = new ResizeObserver(() => { const keep = cam.z <= fitZ() * 1.01; resize(); if (keep) fit(); }); ro.observe(cv);
  let lastPulse = 0;
  const loop = (now) => { if (!alive) return; if (dirty || (view.targets.length && now - lastPulse > 40)) { lastPulse = now; draw(now); } raf = requestAnimationFrame(loop); };
  resize(); fit(); buildCache(); raf = requestAnimationFrame(loop);
  Promise.all([loadImg(base + 'art/paint.webp'), loadImg(base + 'art/table.webp')]).then(([paint, table]) => { if (!alive) return; tex.paint = paint; tex.table = table; buildCache(); dirty = true; });
  return {
    set(v) { view = Object.assign({ own: [], fac: [], me: 0, sel: -1, targets: [], gar: [], flash: -1 }, v); dirty = true; },
    fit, resize,
    zoom(f) { zoomAt(W / 2, H / 2, f); },
    focus(id, z) { const t = T[B.T[id].hx]; cam.x = t.x; cam.y = t.y; if (z) cam.z = clampZ(z); clampCam(); dirty = true; },
    destroy() { alive = false; cancelAnimationFrame(raf); ro.disconnect(); cv.removeEventListener('pointerdown', onDown); cv.removeEventListener('pointermove', onMove); cv.removeEventListener('pointerup', onUp); cv.removeEventListener('pointercancel', onUp); cv.removeEventListener('wheel', onWheel); },
  };
}
