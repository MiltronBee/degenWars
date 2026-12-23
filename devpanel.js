// degenWars dev panel. F1 (or the ` key) opens it; ?dev=1 opens it on load.
//  Test      a proving ground: build any army and any enemy line-up, fight it as a TEST (nothing in the run changes: army,
//            energy, credits, hearts and wave are put back), spawn enemies into a running fight, kill a side, change speed.
//            A sandbox run (level L, wave W, full bank, 999 credits) makes every fight a test.
//  Troops / Enemies / Balance
//            live edits to UNITS, UMOVE, ENEMY, EMOVE and BAL. Every edit applies at once (the waiting wave is rebuilt with the
//            same enemies) and is saved in this browser (localStorage), so it survives reloads; nobody else's game changes.
//            Export copies the edits as JSON: hand it over and the numbers can be made the game's own.
// The game hands this file its live tables and hooks as window.dwDev (game.src.html, next to window.dwGame).
(() => {
  const D = window.dwDev; if (!D || /[?&]sim=1/.test(location.search)) return;
  const KEY = 'degenWars.dev.v1', bus = window.degenCues;
  const clone = o => JSON.parse(JSON.stringify(o));
  const TBL = { u: D.UNITS, um: D.UMOVE, e: D.ENEMY, em: D.EMOVE };
  const DEF = { u: clone(D.UNITS), um: clone(D.UMOVE), e: clone(D.ENEMY), em: clone(D.EMOVE), bal: clone(D.BAL) };
  const getP = (o, p) => p.split('.').reduce((a, k) => a == null ? a : a[k], o);
  const setP = (o, p, v) => { const ks = p.split('.'), last = ks.pop(); const t = ks.reduce((a, k) => a[k], o); t[last] = v };
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

  // ---- overrides: {u|um|e|em: {id: {path: value}}, bal: {path: value}} ----
  let ov = (() => { try { return JSON.parse(localStorage.getItem(KEY)) || {} } catch (e) { return {} } })();
  for (const k of ['u', 'um', 'e', 'em', 'bal']) ov[k] = ov[k] || {};
  const save = () => localStorage.setItem(KEY, JSON.stringify(ov));
  const count = () => Object.keys(ov.bal).length + ['u', 'um', 'e', 'em'].reduce((s, k) => s + Object.values(ov[k]).reduce((a, o) => a + Object.keys(o).length, 0), 0);
  function applyAll() {
    for (const k of ['u', 'um', 'e', 'em']) for (const id in ov[k]) for (const p in ov[k][id]) if (TBL[k][id] && getP(DEF[k][id], p) !== undefined) setP(TBL[k][id], p, clone(ov[k][id][p]));
    for (const p in ov.bal) if (getP(DEF.bal, p) !== undefined) setP(D.BAL, p, clone(ov.bal[p]));
  }
  // set one value (tbl 'bal' or u/um/e/em with an id); equal to the default = the override goes
  function setVal(tbl, id, p, v) {
    if (tbl === 'bal') { setP(D.BAL, p, v); if (same(v, getP(DEF.bal, p))) delete ov.bal[p]; else ov.bal[p] = v }
    else { setP(TBL[tbl][id], p, v); const o = ov[tbl][id] || (ov[tbl][id] = {}); if (same(v, getP(DEF[tbl][id], p))) delete o[p]; else o[p] = v; if (!Object.keys(o).length) delete ov[tbl][id] }
    save(); afterEdit(tbl)
  }
  function resetAll() {
    for (const k of ['u', 'um', 'e', 'em']) for (const id in ov[k]) for (const p in ov[k][id]) setP(TBL[k][id], p, clone(getP(DEF[k][id], p)));
    for (const p in ov.bal) setP(D.BAL, p, clone(getP(DEF.bal, p)));
    ov = { u: {}, um: {}, e: {}, em: {}, bal: {} }; save(); afterEdit('bal')
  }
  // enemy and balance edits rebuild the waiting wave with the same enemies; troop edits only redraw
  function afterEdit(tbl) {
    const R = D.R; if (!R || R.phase === 'battle') return;
    if (tbl === 'u' || tbl === 'um') D.renderField(); else D.setWave(R.enemies.map(e => e.t));
    if (tab === 'test') draw()
  }
  applyAll();

  // ---- what can be edited ----
  const UF = [['hp', 'u'], ['atk', 'u'], ['cd', 'u'], ['rng', 'um'], ['spd', 'um']];
  const EF = ['hp', 'atk', 'cd', 'heal', 'burst', 'armor', 'w', 'from', 'max', 'hpk', 'minus', 'warp', 'spawn.every', 'spawn.n', 'spawn.max',
    'split.at', 'split.n', 'split.hp', 'split.atk', 'guard.at', 'guard.n', 'plate.at', 'plate.spd', 'plate.cd', 'arena.at', 'arena.ms', 'arena.v', 'arena.hp', 'call.at'];
  const HELP = { hp: 'HP', atk: 'damage per hit', cd: 'ms between attacks', rng: 'range (field units; melee ≤ 12)', spd: 'walk speed', heal: 'heal per hit',
    burst: 'death burst × its attack', armor: 'damage taken cut (0-1)', w: 'pick weight in its wave', from: 'first wave it can come', max: 'most per wave (+1 every 10 waves)',
    hpk: 'boss HP × (one, or one per boss wave 10/20/30)', minus: 'escorts it comes without', warp: 'ms before it blinks in', 'spawn.every': 'ms between hatches',
    'spawn.n': 'hatched each time', 'spawn.max': 'most alive at once', 'split.at': 'bursts at this HP fraction', 'split.n': 'parts', 'split.hp': 'part HP (× boss)',
    'split.atk': 'part attack (× boss)', 'guard.at': 'shield at this HP fraction', 'guard.n': 'orbiters', 'plate.at': 'plate off at this HP fraction',
    'plate.spd': 'speed × after', 'plate.cd': 'attack time × after',
    'arena.at': 'wave 20+: arena modifier at this HP fraction', 'arena.ms': 'arena modifier lasts (ms)', 'arena.v': 'cloud: max HP lost a second · EMP: attack speed cut · wall: ranged damage cut',
    'arena.hp': 'shield wall wear before it breaks (× boss HP)', 'call.at': 'wave 30: calls its 2 elites at this HP fraction' };
  const QUICK = [
    ['Enemies', [['ehp', 'Enemy HP ×'], ['eatk', 'Enemy damage ×'], ['nPer', 'Enemies added per wave'], ['n0', 'Enemies at wave 0'], ['nMax', 'Most enemies in a wave'],
      ['elite.hp', 'Elite HP ×'], ['elite.atk', 'Elite damage ×'], ['bossUnit.hp', 'Boss HP ×'], ['bossUnit.atk', 'Boss damage ×'], ['bossUnit.minus', 'Boss wave: escorts fewer by'], ['hard.elite', 'Elite waves 5/15/25: HP and damage ×'], ['hard.boss', 'Boss waves 10/20/30: HP and damage ×'], ['tilt', 'HP vs attack tilt (0 = off)'], ['fightMax', 'Fight time limit (ms)']]],
    ['Curve (enemy stats × this per wave)', [['a', 'a  (a + b·w + c·w²)'], ['b', 'b'], ['c', 'c'], ['early.0', 'Zombie waves 1-4'], ['early.1', 'Alien waves 1-2'], ['early.2', 'Machine waves 1-2'],
      ['theme', 'Theme strength Z / A / M'], ['ease.k', 'Level 1 starts at (×)'], ['ease.k2', 'Later levels start at (×)'], ['ease.until', 'Ease gone by wave'], ['ease.end', 'Ease ends at (×)'],
      ['boss.0', 'Boss spikes Zombie W10/20/30'], ['boss.1', 'Boss spikes Alien'], ['boss.2', 'Boss spikes Machines'], ['eliteWave', 'Elite spikes W5/15/25'],
      ['lvlStep', 'Each level ×'], ['ramp', 'Level + threat full by wave'], ['threat', 'Threat per base upgrade'], ['tw', 'Threat growth per wave']]],
    ['Help and economy', [['assist.fade', 'Hidden help ends at wave (level 1)'], ['assist.min', 'Hidden help: enemies at least ×'], ['lives', 'Hearts per run'],
      ['drop.energy', 'Energy per kill'], ['drop.elite', 'Energy per elite'], ['drop.boss', 'Energy per boss'], ['econ.start', 'Start energy'], ['econ.turn', 'Energy per turn'],
      ['econ.grow', 'Spin price step (1.5 = each spin +50% of the first)'], ['econ.spins', 'Spins per turn'], ['absorb.lv', 'Absorb LV: HP and damage each'], ['absorb.ip', 'Imprint strength'], ['absorb.star', 'Absorb LV for 1★ / 2★ / 3★']]]];
  // every other number in BAL, for the "All numbers" list (arrays of numbers are one field)
  const leaves = (o, pre = '', out = []) => { for (const k in o) { const v = o[k], p = pre ? pre + '.' + k : k;
    if (typeof v === 'number' || (Array.isArray(v) && v.every(x => typeof x === 'number'))) out.push(p); else if (v && typeof v === 'object') leaves(v, p, out) } return out };

  // ---- value <-> text ----
  const show = v => Array.isArray(v) ? v.join(', ') : v == null ? '' : String(+(+v).toFixed(4));
  const parse = (txt, def) => { if (Array.isArray(def)) { const a = txt.split(/[,\s]+/).filter(Boolean).map(Number); return a.length && a.every(x => isFinite(x)) ? a : null }
    const n = Number(txt); return txt.trim() !== '' && isFinite(n) ? n : null };
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  // one input: data-t table, data-i id, data-p path
  function field(tbl, id, p, label, help) {
    const cur = tbl === 'bal' ? getP(D.BAL, p) : getP(TBL[tbl][id], p), def = tbl === 'bal' ? getP(DEF.bal, p) : getP(DEF[tbl][id], p);
    if (def === undefined) return '';
    const chg = !same(cur, def);
    return `<label class="df ${chg ? 'chg' : ''}" title="${esc((help ? help + ' · ' : '') + 'default ' + show(def))}"><span>${esc(label)}</span><input data-t="${tbl}" data-i="${id || ''}" data-p="${p}" value="${esc(show(cur))}" ${Array.isArray(def) ? '' : 'inputmode="decimal"'}>${chg ? `<button class="dx" data-rt="${tbl}" data-ri="${id || ''}" data-rp="${p}" title="back to ${esc(show(def))}">↺</button>` : ''}</label>`;
  }

  // ---- battle log (owner 2026-12-04, before the balance pass: "lo del registro antes de hacer los cambios") ----
  // Records every fight played in this browser (on by default; the Log tab turns it off): the army and the wave at the start,
  // then each blow: hits to kill an enemy, the size of every landed hit as a % of its target's max HP (both ways), blows each
  // enemy swung, troops lost, fight length, plus what the player did in the turn before (cues counted from the bus). Dev-panel
  // test fights are kept but flagged. The last LOG_MAX fights stay in localStorage; Download hands them over as one JSON file.
  // The game calls BLOG.aim/hit from hurt(), BLOG.start from startBattle and BLOG.end from endWave (game.src.html).
  const LKEY = 'degenWars.battlelog.v1', LOG_MAX = 300;
  let LOG = (() => { try { return JSON.parse(localStorage.getItem(LKEY)) } catch (e) { return null } })() || { on: true, fights: [] };
  const lsave = () => { for (let k = 0; k < 4; k++) { try { localStorage.setItem(LKEY, JSON.stringify(LOG)); return } catch (e) { LOG.fights.splice(0, 40) } } };
  const TURN_CUES = new Set(['spin_start', 'nudge', 'blast', 'absorb', 'hold_absorb', 'hold_merged', 'star_up', 'summon', 'class_pick', 'shop_buy', 'shop_reroll',
    'shop_sell', 'shop_lock', 'core_pick', 'core_buy', 'core_socket', 'core_scrap', 'merc_hire', 'unit_drop', 'unit_lock', 'line_win', 'jackpot', 'dud',
    'gilded_mint', 'bailout', 'army_full', 'army_over', 'cascade', 'flywheel', 'luck', 'sure_win']);
  let cur = null, turn = {}; // the fight being recorded; the cues since the last fight
  const pct = (d, hp) => Math.min(101, Math.round(100 * d / Math.max(1, hp))); // a hit as a whole % of its target's max HP (101 = more than all of it)
  const tally = (o, k) => { o[k] = (o[k] || 0) + 1 };
  const runId = R => R.logId || (R.logId = Date.now().toString(36));
  const BLOG = {
    start(F, test) {
      cur = null; const R = D.R; if (!LOG.on || !R) return;
      const st = new Map(); for (const f of [...F.P, ...F.E]) st.set(f, { ai: 0, sw: 0, hi: 0, hd: 0, ho: 0, dd: 0, k: 0, die: null, first: null });
      const mode = R.cq ? (F.pvp ? 'pvp' : 'conquest') : 'story', w = R.cq && R.cq.tw || R.wave; // Conquest: the territory's wave (R.wave counts turns there)
      cur = { F, st, mode, test: test || !!R.sandbox, at: Date.now(), run: runId(R), lvl: R.level, depth: R.depth, wave: w, turn: R.turn,
        kind: D.isBoss(w) ? 'boss' : D.isElite(w) ? 'elite' : 'normal', lives: R.lives, assist: +(+F.assist || 1).toFixed(2),
        energy: R.energy, credits: R.credits, items: (R.items || []).map(id => id + (R.ilv && R.ilv[id] > 1 ? ':' + R.ilv[id] : '')), cores: (R.cores || []).slice(),
        did: turn, eh: {}, ph: {}, bh: {}, kh: [], ke: [], ka: [], eAim: 0, eHit: 0, pAim: 0, pHit: 0, lost: 0, oneShotP: 0 };
      turn = {};
    },
    aim(a, src, o) {
      if (!cur || cur.F !== D.F || o.dot || !src || src.side === a.side || a.orb || src.orb) return;
      const s = cur.st.get(a), ss = cur.st.get(src); if (s) s.ai++; if (ss) ss.sw++; if (a.side === 'P') cur.eAim++; else cur.pAim++;
    },
    hit(a, dmg, was, src, o, kill) {
      if (!cur || cur.F !== D.F || !(was > 0)) return;
      let s = cur.st.get(a); if (!s) { s = { ai: 0, sw: 0, hi: 0, hd: 0, ho: 0, dd: 0, k: 0, die: null, first: null, add: 1 }; cur.st.set(a, s) } // spawned mid-fight
      const real = Math.min(dmg, was), blow = !o.dot && src && src.side !== a.side && !a.orb && !src.orb, ss = src && cur.st.get(src);
      s.hd += real; if (ss) { ss.dd += real; if (kill) ss.k++ }
      if (blow) { s.hi++; if (s.first == null) s.first = pct(dmg, a.maxHp); if (ss) ss.ho++ }
      if (a.side === 'E') {
        if (blow) { cur.pHit++; tally(cur.ph, pct(dmg, a.maxHp)) }
        if (kill) { s.die = Math.round(D.F.t); (a.boss || a.orb ? null : a.add || s.add ? cur.ka : a.elite ? cur.ke : cur.kh)?.push(s.hi) }
      } else if (!a.orb) {
        if (blow) { cur.eHit++; tally(cur.eh, pct(dmg, a.maxHp)); if (src.boss) tally(cur.bh, pct(dmg, a.maxHp)); if (kill && was >= a.maxHp) cur.oneShotP++ }
        if (kill) { s.die = Math.round(D.F.t); cur.lost++ }
      }
    },
    end(F, won, last) {
      if (!cur || cur.F !== F) return; const c = cur, R = D.R; cur = null;
      const P = F.P.filter(f => !f.orb), r1 = x => Math.round(x * 10) / 10;
      const army = P.map(f => { const u = f.u || {}, s = c.st.get(f) || {};
        return { t: f.k, n: u.type ? D.uname(u) : f.k, s: u.lvl || 1, g: u.g || 0, ax: Math.floor(u.ax || 0), tr: u.type ? D.traits(u).map(x => x.id) : [],
          imp: Object.values(u.imp || {}).reduce((a, b) => a + b, 0), hp: f.maxHp, atk: f.atk, cd: Math.round(f.cd), x: Math.round(u.x ?? f.x), y: Math.round(u.y ?? f.y),
          left: r1(Math.max(0, f.hp) / f.maxHp), aimedAt: s.ai, swings: s.sw, hitsIn: s.hi, dmgIn: s.hd, hitsOut: s.ho, dmgOut: s.dd, kills: s.k, died: s.die } });
      const foes = {}; for (const e of F.E) { const s = c.st.get(e) || {}, add = !!(e.add || s.add), key = (e.t || e.k) + (e.boss ? '!' : e.elite ? '*' : add ? '+' : '');
        const g = foes[key] || (foes[key] = { t: e.t || e.k, boss: !!e.boss, elite: !!e.elite, add, n: 0, hp: e.maxHp, atk: e.atk, cd: Math.round(e.cd), killed: 0, hitsToDie: 0, swings: 0, landed: 0, dmgDone: 0, firstHit: [] });
        g.n++; g.swings += s.sw || 0; g.landed += s.ho || 0; g.dmgDone += s.dd || 0; if (s.die != null) { g.killed++; g.hitsToDie += s.hi } if (s.first != null && g.firstHit.length < 12) g.firstHit.push(s.first) }
      for (const g of Object.values(foes)) g.hitsToDie = g.killed ? r1(g.hitsToDie / g.killed) : null;
      const boss = F.E.find(e => e.boss), bs = boss && (c.st.get(boss) || {});
      const sum = l => l.reduce((a, f) => a + f, 0);
      delete c.F; delete c.st;
      Object.assign(c, { won: !!won, secs: r1(F.t / 1000), timeout: !won && F.t > (D.BAL.fightMax || 60000), army, foes: Object.values(foes),
        boss: boss ? { t: boss.t, hp: boss.maxHp, atk: boss.atk, hitsIn: bs.hi, died: bs.die, left: r1(Math.max(0, boss.hp) / boss.maxHp), swings: bs.sw, landed: bs.ho } : null,
        armyHpLeft: r1(sum(P.map(f => Math.max(0, f.hp))) / Math.max(1, sum(P.map(f => f.maxHp)))),
        runOver: R && c.mode === 'story' ? (won ? R.wave >= R.depth : !(R.lives > 1 && c.kind === 'normal')) : null });
      if (last) { c.sum = last.sum; c.card = last.card } // the fight itself: dwFight.play(card) plays it again, blow by blow
      LOG.fights.push(c); for (const f of LOG.fights.slice(0, -40)) delete f.card; // cards are big: only the last 40 fights keep theirs
      if (LOG.fights.length > LOG_MAX) LOG.fights.splice(0, LOG.fights.length - LOG_MAX); lsave();
      if (!el.hidden && tab === 'log') draw();
    } };
  D.blog = BLOG;
  bus && bus.on('*', e => { if (LOG.on && TURN_CUES.has(e) && D.R && D.R.phase !== 'battle') tally(turn, e) });

  // the Log tab: the recorded fights summed up by wave band, as hits (median of the pooled hits, so a fight with more blows counts more)
  const hmed = hs => { const ks = Object.keys(hs).map(Number).sort((a, b) => a - b), n = ks.reduce((a, k) => a + hs[k], 0); if (!n) return null; let c = 0;
    for (const k of ks) { c += hs[k]; if (c >= n / 2) return k } };
  const hadd = (to, hs) => { for (const k in hs) to[k] = (to[k] || 0) + hs[k]; return to };
  const lmed = l => { if (!l.length) return null; const s = l.slice().sort((a, b) => a - b); return s[s.length >> 1] };
  function logHTML() {
    const all = LOG.fights, cq = all.filter(f => !f.test && f.mode && f.mode !== 'story').length, real = all.filter(f => !f.test && (!f.mode || f.mode === 'story')), runs = new Set(real.map(f => f.run)).size, fmt = (x, d = 1) => x == null ? '–' : (+x).toFixed(d);
    let h = `<div class="row"><label class="df"><input type="checkbox" id="lgOn" ${LOG.on ? 'checked' : ''} style="width:auto"> Record every fight</label>
      <span class="mute">${real.length} fight${real.length === 1 ? '' : 's'} from ${runs} run${runs === 1 ? '' : 's'}${all.length - real.length - cq ? ` · ${all.length - real.length - cq} test` : ''}${cq ? ` · ${cq} Conquest` : ''} · keeps the last ${LOG_MAX}</span></div>
      <div class="row"><button id="lgDown" class="go" ${all.length ? '' : 'disabled'}>Download log</button><button id="lgCopy" ${all.length ? '' : 'disabled'}>Copy</button><button id="lgClr" class="red" ${all.length ? '' : 'disabled'}>Clear</button></div>`;
    if (!real.length) return h + `<div class="mute" style="margin-top:8px">Play a run: every fight lands here. Test fights from this panel are kept apart.</div>`;
    const bands = [['Waves 1-4', f => f.wave <= 4 && f.kind === 'normal'], ['Waves 5-9', f => f.wave >= 5 && f.wave <= 9 && f.kind === 'normal'], ['Waves 11-19', f => f.wave > 10 && f.wave < 20 && f.kind === 'normal'],
      ['Waves 21-30', f => f.wave > 20 && f.kind === 'normal'], ['Elite waves', f => f.kind === 'elite'], ['Boss waves', f => f.kind === 'boss']];
    h += `<h4>By wave (real fights)</h4><div class="mute">Hits: blows that landed. Enemy dies in: your hits to drop one regular enemy. Its hit: how much of a troop's max HP one enemy blow takes. Swings: blows each enemy threw.</div>
      <table class="lg"><tr><th></th><th>fights</th><th>won</th><th>enemy dies in</th><th>1-hit kills</th><th>its hit</th><th>swings</th><th>troops lost</th><th>secs</th></tr>`;
    for (const [n, ok] of bands) { const fs = real.filter(ok); if (!fs.length) continue;
      const kh = fs.flatMap(f => [...f.kh, ...f.ke]), eh = fs.reduce((a, f) => hadd(a, f.eh), {}), en = fs.reduce((a, f) => a + f.foes.reduce((s, g) => s + g.n, 0), 0);
      h += `<tr><td>${n}</td><td>${fs.length}</td><td>${Math.round(100 * fs.filter(f => f.won).length / fs.length)}%</td><td>${fmt(lmed(kh), 0)} hits</td><td>${kh.length ? Math.round(100 * kh.filter(x => x === 1).length / kh.length) + '%' : '–'}</td>
        <td>${hmed(eh) == null ? '–' : hmed(eh) + '%'}</td><td>${fmt(fs.reduce((a, f) => a + f.eAim, 0) / Math.max(1, en))}</td><td>${fmt(fs.reduce((a, f) => a + f.lost, 0) / fs.length)} of ${fmt(fs.reduce((a, f) => a + f.army.length, 0) / fs.length)}</td>
        <td>${fmt(fs.reduce((a, f) => a + f.secs, 0) / fs.length)}</td></tr>` }
    h += `</table>`;
    const bf = real.filter(f => f.boss);
    if (bf.length) h += `<h4>Bosses</h4>` + bf.slice(-8).reverse().map(f => `<div class="res ${f.won ? 'w' : 'l'}">L${f.lvl} W${f.wave} ${esc(enemyName(f.boss.t))} · ${f.won ? 'WON' : 'LOST'} · took ${f.boss.hitsIn} hits${f.boss.died != null ? ` in ${fmt(f.boss.died / 1000)}s` : `, ${Math.round(f.boss.left * 100)}% left`} · its hit ${hmed(f.bh) == null ? '–' : hmed(f.bh) + '%'} of a troop · you lost ${f.lost}/${f.army.length}</div>`).join('');
    h += `<h4>Last fights</h4>` + all.slice(-15).reverse().map(f => `<div class="res ${f.won ? 'w' : 'l'}">${f.test ? '<b>TEST</b> ' : ''}${f.mode && f.mode !== 'story' ? `<b>${f.mode === 'pvp' ? 'PVP' : 'CONQUEST'}</b> ` : ''}L${f.lvl} W${f.wave}${f.kind !== 'normal' ? ' ' + f.kind : ''} · ${f.won ? 'WON' : f.timeout ? 'TIME UP' : 'LOST'} ${fmt(f.secs)}s · ${f.foes.reduce((s, g) => s + g.n, 0)} enemies · lost ${f.lost}/${f.army.length} · enemy dies in ${fmt(lmed([...f.kh, ...f.ke]), 0)} · its hit ${hmed(f.eh) == null ? '–' : hmed(f.eh) + '%'}</div>`).join('');
    return h;
  }
  const logJSON = () => JSON.stringify({ v: 1, game: 'degenWars battle log', exported: new Date().toISOString(), devChanges: ov, fights: LOG.fights });

  // ---- the panel ----
  const css = `#devp{position:fixed;top:8px;right:8px;bottom:8px;width:min(440px,calc(100vw - 16px));z-index:100000;display:flex;flex-direction:column;background:rgba(18,15,12,.97);
  border:1px solid #6b5a3a;border-radius:10px;box-shadow:0 10px 40px rgba(0,0,0,.6);color:#e8dcc0;font:13px/1.35 'Chakra Petch',system-ui,sans-serif}
  #devp[hidden]{display:none}
  #devp header{display:flex;align-items:center;gap:6px;padding:8px 10px;border-bottom:1px solid #3a3126}
  #devp header b{font:15px 'Russo One',sans-serif;color:#ffd23f;letter-spacing:.04em;margin-right:auto}
  #devp .tabs{display:flex;gap:4px;padding:6px 10px;border-bottom:1px solid #3a3126;flex-wrap:wrap}
  #devp button{font:inherit;color:#e8dcc0;background:#2c251c;border:1px solid #5a4a32;border-radius:6px;padding:4px 9px;cursor:pointer}
  #devp button:hover{background:#3a3024}#devp button.on{background:#ffd23f;color:#1a1408;border-color:#ffd23f}
  #devp button.red{background:#5a1f1a;border-color:#a8433a}#devp button.go{background:#2d4a1f;border-color:#6aa64a}
  #devp .body{flex:1;overflow:auto;padding:8px 10px 14px}
  #devp h4{margin:12px 0 5px;font:12px 'Russo One',sans-serif;letter-spacing:.06em;color:#c9b27a;text-transform:uppercase}
  #devp .row{display:flex;flex-wrap:wrap;gap:5px;align-items:center;margin:4px 0}
  #devp select,#devp input{font:inherit;color:#f3ead2;background:#0f0d0a;border:1px solid #4a3e2c;border-radius:5px;padding:3px 5px}
  #devp input{width:64px}#devp .mute{color:#9c8f74;font-size:12px}
  #devp .df{display:inline-flex;align-items:center;gap:4px;margin:2px 8px 2px 0;font-size:12px;color:#b8a98a}
  #devp .df.chg span{color:#ffd23f}#devp .df.chg input{border-color:#ffd23f}
  #devp .dx{padding:0 5px;font-size:12px}
  #devp .card{border:1px solid #3a3126;border-radius:7px;padding:6px 8px;margin:6px 0;background:rgba(255,255,255,.02)}
  #devp .card>b{color:#f3ead2}#devp .card .pv{float:right;font-size:11px;color:#9c8f74}
  #devp .foe{display:grid;grid-template-columns:1fr auto auto auto;gap:4px;align-items:center;padding:2px 0;border-bottom:1px dashed #2e271e}
  #devp .foe .n{min-width:22px;text-align:center;color:#ffd23f}
  #devp .chip{display:inline-flex;align-items:center;gap:4px;background:#241e16;border:1px solid #4a3e2c;border-radius:12px;padding:1px 4px 1px 8px;margin:2px;font-size:12px}
  #devp .chip button{padding:0 5px;border-radius:10px}
  #devp textarea{width:100%;height:110px;font:11px monospace;color:#f3ead2;background:#0f0d0a;border:1px solid #4a3e2c;border-radius:5px}
  #devp footer{display:flex;gap:6px;align-items:center;padding:8px 10px;border-top:1px solid #3a3126;flex-wrap:wrap}
  #devp footer .mute{margin-right:auto}
  #devp .res{font-size:12px;padding:2px 0}#devp .res.w{color:#9be07a}#devp .res.l{color:#ff8a7a}
  #devp table.lg{width:100%;border-collapse:collapse;font-size:12px;margin-top:4px}#devp .lg th{color:#c9b27a;font-weight:400;text-align:right;padding:2px 3px;vertical-align:bottom}
  #devp .lg td{text-align:right;padding:2px 3px;border-top:1px dashed #2e271e}#devp .lg td:first-child,#devp .lg th:first-child{text-align:left;color:#f3ead2}`;
  document.head.insertAdjacentHTML('beforeend', `<style>${css}</style>`);
  const el = document.createElement('div'); el.id = 'devp'; el.hidden = true; document.body.appendChild(el);
  let tab = 'test', picks = {}, foeFilter = 'theme', results = [], io = null;
  const add = { t: D.TYPES[0], s: 1, c: '0', n: 1, imm: false, harm: false, own: '', g: 0 }; // own: its first trait ('' = random; the ones its stars add are random) // the add-troop row keeps its choices across redraws
  const efl = { immortal: false, harmless: false };   // dummies: flags for the enemies a test fights or spawns
  const enemyName = t => (D.ENEMY[t] && D.ENEMY[t].n) || t;
  const themeOf = t => D.THEMES.findIndex(th => th.boss.t === t || th.units.some(u => u.t === t));
  const isBossT = t => D.THEMES.some(th => th.boss.t === t);
  const tk = s => Math.pow(Math.max(1, s), D.BAL.tilt || 0); // BAL.tilt: HP × this, attack ÷ this (game.src.html tiltK)

  function testHTML() {
    const R = D.R, F = D.F, L = R ? R.level : 1, W = R ? R.wave : 1, s = D.waveScale(L, W), hk = D.hardK ? D.hardK(W) : 1, th = R ? D.theme(R.level) : D.THEMES[0]; // hk: v8 elite/boss wave bonus (BAL.hard)
    const status = !R ? 'No run. Start a sandbox, or deploy a run and press F1 again.' : `${R.sandbox ? '<b style="color:#9be07a">SANDBOX</b> (every fight is a test)' : 'Real run'} · Level ${L} (${th.n}) · Wave ${W}${F ? ' · <b style="color:#ff8a7a">fighting</b>' : ''}`;
    let h = `<div class="mute">${status}</div>
    <h4>Sandbox run</h4><div class="row">Level <input id="dvL" value="${L}" style="width:44px"> Wave <input id="dvW" value="${W}" style="width:44px"><button id="dvSand" class="go">New sandbox</button>
    ${R ? '<button id="dvJump">Set run to this level/wave</button>' : ''}</div>`;
    if (!R) return h;
    // army
    h += `<h4>Your army (${R.army.length})</h4><div>${R.army.map(u => `<span class="chip">${u.g ? `<b style="color:${D.GLIT[u.g]}">${esc(D.GRADE[u.g])}</b> ` : ''}${esc(D.uname(u))} ${'★'.repeat(u.lvl)}${D.traits(u).map(x => ` <small style="color:${D.TCOL[D.TRAIT[x.id].t]}">${esc(D.TRAIT[x.id].n)}</small>`).join('')}${u.dev && u.dev.immortal ? ' <b title="infinite HP" style="color:#9be07a">∞</b>' : ''}${u.dev && u.dev.harmless ? ' <b title="no attack" style="color:#ff8a7a">⊘</b>' : ''}<button data-del="${u.id}" title="remove">×</button></span>`).join('') || '<span class="mute">empty</span>'}</div>
    <div class="row"><select id="dvT">${['tdummy', ...D.TYPES].map(t => `<option value="${t}" ${add.t === t ? 'selected' : ''}>${esc(D.UNITS[t].n)}</option>`).join('')}</select>
    <select id="dvS">${[1, 2, 3].map(v => `<option value="${v}" ${add.s === v ? 'selected' : ''}>${v}★</option>`).join('')}</select><select id="dvC"></select><select id="dvG" title="Its grade">${D.GRADE.map((n, g) => `<option value="${g}" ${add.g === g ? 'selected' : ''}>${esc(n)}</option>`).join('')}</select><select id="dvO" title="Its first trait">${['', ...Object.keys(D.TRAIT).filter(k => !D.TRAIT[k].old)].map(k => `<option value="${k}" ${add.own === k ? 'selected' : ''}>${k ? esc(D.TRAIT[k].n) : 'random trait'}</option>`).join('')}</select>
    × <input id="dvN" value="${add.n}" style="width:40px"><label class="df"><input type="checkbox" id="dvImm" ${add.imm ? 'checked' : ''} style="width:auto"> ∞ HP</label><label class="df"><input type="checkbox" id="dvHarm" ${add.harm ? 'checked' : ''} style="width:auto"> no attack</label><button id="dvAdd" class="go" ${F ? 'disabled' : ''}>Add</button><button id="dvClr" ${F ? 'disabled' : ''}>Clear army</button></div>`;
    // enemies
    const all = Object.keys(D.ENEMY), ti = D.THEMES.indexOf(th);
    const list0 = foeFilter === 'all' ? all : foeFilter === 'theme' ? all.filter(t => themeOf(t) === ti || (themeOf(t) < 0 && t === 'rotling' && ti === 0)) : all.filter(t => themeOf(t) === +foeFilter);
    const list = ['dummy', ...list0.filter(t => t !== 'dummy')]; // the Training Dummy heads every list
    const waiting = R.enemies.reduce((m, e) => (m[e.t] = (m[e.t] || 0) + 1, m), {});
    h += `<h4>Enemies</h4><div class="row"><select id="dvF"><option value="theme" ${foeFilter === 'theme' ? 'selected' : ''}>This level's roster</option>${D.THEMES.map((t, i) => `<option value="${i}" ${foeFilter === String(i) ? 'selected' : ''}>${esc(t.n)}</option>`).join('')}<option value="all" ${foeFilter === 'all' ? 'selected' : ''}>All</option></select>
    <span class="mute">waiting: ${Object.entries(waiting).map(([t, n]) => `${n} ${esc(enemyName(t))}`).join(', ') || 'none'}</span></div>
    ${list.map(t => { const d = D.ENEMY[t], bk = isBossT(t) ? D.BAL.bossUnit.hp * ((Array.isArray(d.hpk) ? d.hpk[Math.max(0, Math.min(2, Math.floor(W / 10) - 1))] : d.hpk) || 1) : 1;
      return `<div class="foe"><span>${esc(d.n)} <span class="mute">${isBossT(t) ? 'boss · ' : ''}HP ${Math.round(d.hp * s * tk(s) * bk * D.BAL.ehp * hk)} · dmg ${Math.round(d.atk * s / tk(s) * (isBossT(t) ? D.BAL.bossUnit.atk : 1) * D.BAL.eatk * hk)}</span></span>
      <button data-pm="${t}">−</button><span class="n">${picks[t] || 0}</span><button data-pp="${t}">+</button></div>` }).join('')}
    <div class="mute" style="margin-top:4px">HP and damage at wave ${W} on level ${L}. Picked: ${Object.entries(picks).filter(([, n]) => n).map(([t, n]) => `${n} ${esc(enemyName(t))}`).join(', ') || 'none (a test fights the waiting wave)'}</div>
    <div class="row"><span class="mute">These enemies:</span><label class="df"><input type="checkbox" id="dvEImm" ${efl.immortal ? 'checked' : ''} style="width:auto"> ∞ HP</label><label class="df"><input type="checkbox" id="dvEHarm" ${efl.harmless ? 'checked' : ''} style="width:auto"> no attack</label><span class="mute">(the Training Dummy is always ∞ and never moves)</span></div>
    <div class="row"><button id="dvFight" class="go" ${F ? 'disabled' : ''}>Test fight</button><button id="dvSet" ${F ? 'disabled' : ''}>Make it the waiting wave</button>
    <button id="dvSpawn">${F ? 'Spawn into the fight' : 'Add to the waiting wave'}</button><button id="dvReroll" ${F ? 'disabled' : ''}>Re-roll wave</button><button id="dvPick0">Clear picks</button></div>
    <h4>Fight</h4><div class="row"><button id="dvKillE" class="red" ${F ? '' : 'disabled'}>Kill all enemies</button><button id="dvKillP" class="red" ${F ? '' : 'disabled'}>Kill my army</button>
    Speed ${[1, 2, 3, 5].map(v => `<button data-spd="${v}" class="${D.speed === v ? 'on' : ''}">${v}x</button>`).join('')}</div>
    <h4>Test results</h4>${results.map(r => `<div class="res ${r.won ? 'w' : 'l'}">${r.won ? 'WON' : r.timeUp ? 'TIME UP' : 'LOST'} · L${r.L} W${r.W} · ${esc(r.foes)} · ${r.secs}s · ${r.alive}/${r.all} standing · ${r.hp}% HP left${r.dummyE ? ` · <b>∞ enemies took ${r.dummyE.dmg} (${Math.round(r.dummyE.dmg / r.secs)}/s)</b>` : ''}${r.dummyP ? ` · <b>your ∞ troops took ${r.dummyP.dmg} (${Math.round(r.dummyP.dmg / r.secs)}/s)</b>` : ''}</div>`).join('') || '<div class="mute">none yet</div>'}`;
    return h;
  }
  function troopsHTML() {
    return `<div class="mute">Base numbers at 1★ (2★ ×1.7, 3★ ×2.8, then classes, items and Absorb LV). Hover a name for what it is. Saved in this browser.</div>` +
      D.TYPES.map(t => { const st = D.R && D.R.army.find(u => u.type === t); return `<div class="card"><b>${esc(D.UNITS[t].n)}</b> <span class="mute">${t}</span>
      <div>${UF.map(([p, tb]) => field(tb, t, p, p, HELP[p])).join('')}</div></div>` }).join('');
  }
  function enemiesHTML() {
    const R = D.R, L = R ? R.level : 1, W = R ? R.wave : 1, s = D.waveScale(L, W), hk = D.hardK ? D.hardK(W) : 1;
    return `<div class="mute">Base numbers; in a wave they are × the wave's scale (now ×${s.toFixed(2)} at level ${L}, wave ${W}${hk !== 1 ? `, and ×${hk} HP and damage on this ${W % 10 ? 'elite' : 'boss'} wave` : ''}). Hover a field for what it does.</div>` +
      D.THEMES.map((th, i) => `<h4>${esc(th.n)}</h4>` + [...th.units.map(u => u.t), th.boss.t, ...(i === 0 ? ['rotling'] : [])].map(t => { const d = D.ENEMY[t];
        return `<div class="card"><b>${esc(d.n)}</b> <span class="mute">${t}${isBossT(t) ? ' · boss' : ''}</span><span class="pv">W${W}: HP ${Math.round(d.hp * s * tk(s) * D.BAL.ehp * hk)} · dmg ${Math.round(d.atk * s / tk(s) * D.BAL.eatk * hk)}</span>
        <div>${EF.map(p => field('e', t, p, p, HELP[p])).join('')}${field('em', t, 'rng', 'rng', HELP.rng)}${field('em', t, 'spd', 'spd', HELP.spd)}</div></div>` }).join('')).join('');
  }
  function balanceHTML() {
    const used = new Set(QUICK.flatMap(g => g[1].map(x => x[0])));
    const rest = leaves(DEF.bal).filter(p => !used.has(p) && ![...used].some(u => p.startsWith(u + '.')));
    return `<div class="mute">Applies to every level. Waves already waiting are rebuilt with the same enemies.</div>` +
      QUICK.map(([g, fs]) => `<h4>${esc(g)}</h4><div>${fs.map(([p, l]) => field('bal', null, p, l)).join('')}</div>`).join('') +
      `<h4>All other numbers</h4><div>${rest.map(p => field('bal', null, p, p)).join('')}</div>`;
  }
  function draw() {
    if (el.hidden) return;
    const keep = el.querySelector('.body')?.scrollTop || 0;
    el.innerHTML = `<header><b>DEV PANEL</b><span class="mute">F1</span><button id="dvX">×</button></header>
    <div class="tabs">${[['test', 'Test'], ['troops', 'Troops'], ['enemies', 'Enemies'], ['bal', 'Balance'], ['log', 'Log']].map(([k, n]) => `<button data-tab="${k}" class="${tab === k ? 'on' : ''}">${n}</button>`).join('')}</div>
    <div class="body">${tab === 'test' ? testHTML() : tab === 'troops' ? troopsHTML() : tab === 'enemies' ? enemiesHTML() : tab === 'log' ? logHTML() : balanceHTML()}
    ${io ? `<h4>${io === 'out' ? 'Export (copied if the browser allowed it)' : 'Import: paste, then Apply'}</h4><textarea id="dvIO">${io === 'out' ? esc(JSON.stringify(ov, null, 1)) : ''}</textarea>${io === 'in' ? '<div class="row"><button id="dvApply" class="go">Apply</button></div>' : ''}` : ''}</div>
    <footer><span class="mute">${count()} change${count() === 1 ? '' : 's'} saved in this browser</span><button id="dvOut">Export</button><button id="dvIn">Import</button><button id="dvReset" class="red">Reset all</button></footer>`;
    el.querySelector('.body').scrollTop = keep;
    wire();
  }
  const classes = () => { const t = add.t, s = D.UNITS[t].dev ? 1 : add.s, c = el.querySelector('#dvC'); if (!c) return;
    c.innerHTML = D.UNITS[t].dev ? '<option value="">stands, never attacks or falls</option>' : s < 2 ? '<option value="">no class at 1★</option>' : (D.pathsFor ? D.pathsFor(t, add.g) : D.PATHS[t]).map((o, k) => `<option value="${k}" ${add.c === String(k) ? 'selected' : ''}>${esc(s === 3 ? o.t3 : o.n)}</option>`).join(''); c.disabled = s < 2 };
  const foesList = () => Object.entries(picks).flatMap(([t, n]) => Array(n).fill(t));
  function wire() {
    const q = s => el.querySelector(s), on = (s, f) => { const b = q(s); if (b) b.onclick = f };
    on('#dvX', () => toggle(false));
    el.querySelectorAll('[data-tab]').forEach(b => b.onclick = () => { tab = b.dataset.tab; draw() });
    // edits: on change (Enter or leaving the field)
    el.querySelectorAll('input[data-t]').forEach(i => i.onchange = () => { const t = i.dataset.t, id = i.dataset.i, p = i.dataset.p;
      const def = t === 'bal' ? getP(DEF.bal, p) : getP(DEF[t][id], p), v = parse(i.value, def);
      if (v == null) { i.style.borderColor = '#ff6b6b'; return } setVal(t, id, p, v); draw() });
    el.querySelectorAll('[data-rt]').forEach(b => b.onclick = e => { e.preventDefault(); const t = b.dataset.rt, id = b.dataset.ri, p = b.dataset.rp;
      setVal(t, id, p, clone(t === 'bal' ? getP(DEF.bal, p) : getP(DEF[t][id], p))); draw() });
    on('#dvOut', () => { io = io === 'out' ? null : 'out'; draw(); try { navigator.clipboard.writeText(JSON.stringify(ov, null, 1)) } catch (e) { } });
    on('#dvIn', () => { io = io === 'in' ? null : 'in'; draw() });
    on('#dvApply', () => { try { const o = JSON.parse(q('#dvIO').value); resetAll(); ov = Object.assign({ u: {}, um: {}, e: {}, em: {}, bal: {} }, o); applyAll(); save(); afterEdit('bal'); io = null; draw() } catch (e) { q('#dvIO').style.borderColor = '#ff6b6b' } });
    // log tab
    if (q('#lgOn')) q('#lgOn').onchange = () => { LOG.on = q('#lgOn').checked; lsave() };
    on('#lgDown', () => { const a = document.createElement('a'), d = new Date(), z = n => String(n).padStart(2, '0');
      a.href = URL.createObjectURL(new Blob([logJSON()], { type: 'application/json' }));
      a.download = `degenwars-battles-${d.getFullYear()}${z(d.getMonth() + 1)}${z(d.getDate())}-${z(d.getHours())}${z(d.getMinutes())}.json`;
      document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 5000) });
    on('#lgCopy', () => { try { navigator.clipboard.writeText(logJSON()).then(() => { q('#lgCopy').textContent = 'Copied' }) } catch (e) { } });
    on('#lgClr', () => { if (confirm('Delete every recorded fight in this browser?')) { LOG.fights = []; lsave(); draw() } });
    on('#dvReset', () => { if (confirm('Put every number back to the game\'s own values?')) { resetAll(); draw() } });
    // test tab
    on('#dvSand', () => { D.sandbox(Math.max(1, +q('#dvL').value || 1), Math.max(1, +q('#dvW').value || 1)); picks = {}; draw() });
    on('#dvJump', () => { const R = D.R; if (!R || R.phase === 'battle') return; R.level = Math.max(1, +q('#dvL').value || 1); R.wave = Math.max(1, +q('#dvW').value || 1); D.setWave(); draw() });
    if (q('#dvT')) { q('#dvT').onchange = () => { add.t = q('#dvT').value; classes() }; q('#dvS').onchange = () => { add.s = +q('#dvS').value; classes() };
      q('#dvC').onchange = () => { add.c = q('#dvC').value }; q('#dvO').onchange = () => { add.own = q('#dvO').value }; q('#dvG').onchange = () => { add.g = +q('#dvG').value; classes() /* a troop with an evolution tree by grade (TREES) has other classes at each grade band */ }; q('#dvN').onchange = () => { add.n = Math.max(1, Math.min(20, +q('#dvN').value || 1)) }; classes() }
    on('#dvAdd', () => { add.n = Math.max(1, Math.min(20, +q('#dvN').value || 1)); const t = add.t, s = D.UNITS[t].dev ? 1 : add.s, c = s < 2 ? '' : add.c, n = add.n;
      for (let i = 0; i < n; i++) D.addUnit(t, s, c === '' ? null : +c, { immortal: add.imm, harmless: add.harm }, add.own || null, add.g); draw() });
    if (q('#dvImm')) { q('#dvImm').onchange = () => { add.imm = q('#dvImm').checked }; q('#dvHarm').onchange = () => { add.harm = q('#dvHarm').checked } }
    if (q('#dvEImm')) { q('#dvEImm').onchange = () => { efl.immortal = q('#dvEImm').checked }; q('#dvEHarm').onchange = () => { efl.harmless = q('#dvEHarm').checked } }
    on('#dvClr', () => { if (D.R && !D.F) { D.R.army = []; D.R.sel = null; D.render(); draw() } });
    el.querySelectorAll('[data-del]').forEach(b => b.onclick = () => { const R = D.R; if (!R || D.F) return; R.army = R.army.filter(u => u.id !== +b.dataset.del); if (R.sel === +b.dataset.del) R.sel = null; D.render(); draw() });
    on('#dvF', null); if (q('#dvF')) q('#dvF').onchange = () => { foeFilter = q('#dvF').value; draw() };
    el.querySelectorAll('[data-pp]').forEach(b => b.onclick = () => { picks[b.dataset.pp] = (picks[b.dataset.pp] || 0) + 1; draw() });
    el.querySelectorAll('[data-pm]').forEach(b => b.onclick = () => { picks[b.dataset.pm] = Math.max(0, (picks[b.dataset.pm] || 0) - 1); draw() });
    on('#dvPick0', () => { picks = {}; draw() });
    on('#dvFight', () => { const R = D.R; if (!R) return; last = { L: R.level, W: R.wave, foes: (foesList().length ? foesList() : R.enemies.map(e => e.t)) };
      if (!D.test({ foes: foesList(), flags: efl })) alert('Could not start: is there an army, and does every 2★ unit have a class?'); toggle(false) });
    on('#dvSet', () => { if (foesList().length) D.setWave(foesList(), efl); draw() });
    on('#dvSpawn', () => { for (const [t, n] of Object.entries(picks)) if (n) D.spawn(t, n, efl); draw() });
    on('#dvReroll', () => { D.setWave(); draw() });
    on('#dvKillE', () => D.kill('E')); on('#dvKillP', () => D.kill('P'));
    el.querySelectorAll('[data-spd]').forEach(b => b.onclick = () => { D.speed = +b.dataset.spd; draw() });
  }
  let last = null;
  // the panel hides for a test fight (so the field shows), and comes back with the result
  bus && bus.on('test_end', r => { const f = last ? last.foes.reduce((m, t) => (m[t] = (m[t] || 0) + 1, m), {}) : {};
    results.unshift(Object.assign({ L: last ? last.L : '?', W: last ? last.W : '?', foes: Object.entries(f).map(([t, n]) => `${n} ${enemyName(t)}`).join(', ') }, r)); results = results.slice(0, 12);
    if (reopen) { reopen = false; toggle(true) } else draw() });
  let reopen = false;
  bus && bus.on('*', e => { if (!el.hidden && tab === 'test' && !el.contains(document.activeElement) && /turn_|wave|absorb|summon|army|test_end|class_pick/.test(e)) draw() });
  function toggle(v) { const show = v == null ? el.hidden : v; if (!show && D.testing) reopen = true; el.hidden = !show; if (show) draw() }
  // a test started from the panel hides it; it comes back when the fight ends
  const origTest = D.test; D.test = o => { const ok = origTest(o); if (ok) reopen = true; return ok };
  addEventListener('keydown', e => { if (e.key === 'F1' || (e.key === '`' && !e.target.closest?.('input,textarea'))) { e.preventDefault(); e.stopPropagation(); toggle() } }, true);
  window.dwDevPanel = { toggle, get overrides() { return clone(ov) } };
  if (/[?&]dev=1/.test(location.search)) setTimeout(() => toggle(true), 300);
})();
