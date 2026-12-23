// Repeatable fights: node tools/fight-test.mjs [cards=240]     (about a minute; needs google-chrome and firefox; muted)
// The same cards are fought in Node, Chrome and Firefox and every fighter's final HP and place must match to the last bit. Cards:
// a third from played runs (levels 1-3, waves 1-30), a third random armies with every class, grade, imprint and trait, a third garrison
// fights. Then real fights on screen at 1x, 2x and 3x, each played again from its card in Node: same result.
import http from 'node:http'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { spawn } from 'node:child_process'; import { fileURLToPath } from 'node:url';
import { loadEngine, HOOK } from './fight-engine.mjs';
const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), N = +(process.argv[2] || 240), SHARDS = 6;
const HARNESS = `
window.__deal=(n,seed)=>{const mr=Math.random,keep=meta,out=[];Math.random=mulberry(seed);meta=Object.assign({},meta,{up:Object.assign({},NOUP,{cap:3,energy:3,spins:1,slots:1,start:1})});
 const pick=l=>l[rnd(l.length)];
 const army=()=>Array.from({length:4+rnd(9)},()=>{const type=pick(TYPES),lvl=1+rnd(3),u={id:uid++,type,lvl,g:rnd(5),p:[],x:8+rnd(38),y:10+rnd(40),ax:BAL.absorb.star[lvl]||0,imp:{},tr:[]};
  if(lvl>1)u.p=[rnd(pathsOf(u).length)];for(let i=rnd(5);i>0;i--)u.imp[pick(Object.keys(IMPRINT))]=1+rnd(4);for(const id of new Set([pick(Object.keys(TRAIT)),pick(Object.keys(TRAIT))]))u.tr.push({id,r:rnd(3)});return u});
 const run=(l,w)=>{R=freshRun(l,30);R.wave=w;R.army=army();for(const id of Object.keys(ITEM))if(Math.random()<.15&&ITEM[id].v){R.items.push(id);R.ilv=Object.assign(R.ilv||{},{[id]:1+rnd(3)})}};
 try{SIM.dt=TICK;SIM.cont=true;const third=Math.ceil(n/3);
  while(out.length<third){SIM.novice=Math.random()<.5;SIM.ap=2;R=freshRun(1+rnd(3),30);makeWave();rollShop();
   for(let w=1;w<=30&&out.length<third;w++){simManage();if(!SIM.novice)simPlace();out.push(fightCard(newSeed()));if(w<30){turnAdvance();makeWave();restock()}}}
  while(out.length<2*third){run(1+rnd(3),1+rnd(30));makeWave();out.push(fightCard(newSeed()))}
  while(out.length<n){run(1,9);const g=cqSnap();run(1+rnd(3),1+rnd(20));R.cq={gar:g,gk:pick([1,.7,.4]),tw:9};out.push(fightCard(newSeed()))}
 }finally{SIM.cont=false;SIM.novice=false;Math.random=mr;meta=keep;R=null;F=null}
 return out};
window.__live=(c,sp)=>new Promise(ok=>{R=Object.assign(freshRun(c.level,30),JSON.parse(JSON.stringify(c)));delete R.cq;R.capBonus=30;view='game';busy=false;speed=sp;LASTF=null;render();startBattle();
 const t=setInterval(()=>{if(LASTF){clearInterval(t);const l=LASTF;ok(l)}},50)});
`;
const html = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8').split('\n').filter(l => !l.includes('fonts.googleapis')).join('\n');
if (html.split(HOOK).length !== 2) throw new Error('hook not found');
const page = html.replace(HOOK, () => HARNESS + HOOK);
const JOB = `<script>addEventListener('load',()=>setTimeout(async()=>{const q=new URLSearchParams(location.search),k=q.get('job');let r;
 try{if(k==='live'){r=[];const j=await(await fetch('/live')).json();r=await __live(j[+q.get('i')].card,j[+q.get('i')].speed)}
  else{const c=await(await fetch('/cards?i='+q.get('i'))).json();r=c.map(x=>dwFight.play(x))}}catch(e){r={err:String(e)+e.stack}}
 fetch('/done?id='+q.get('id'),{method:'POST',body:JSON.stringify(r)})},200))</script></body>`;
const engine = loadEngine({ extra: HARNESS }), t0 = Date.now(), secs = () => ((Date.now() - t0) / 1000).toFixed(0) + 's';
const cards = JSON.parse(JSON.stringify(engine.window.__deal(N, 20261223)));
const shard = i => cards.filter((_, k) => k % SHARDS === i);
const wins = [], nodeRes = cards.map(c => engine.play(c)), again = cards.map(c => engine.play(c)); nodeRes.forEach((r, i) => { if (r.won) wins.push(i) });
const story = wins.filter(i => !cards[i].cq && cards[i].army.length > 3 && nodeRes[i].t < 16000), LIVE = [1, 2, 3, 1, 2, 3].map((speed, k) => ({ speed, card: cards[story[Math.floor((k >> 0) * story.length / 6)]] }));
const waits = {}; const done = id => new Promise(ok => { waits[id] = ok });
const TYPES = { '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html;charset=utf-8', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png', '.mp3': 'audio/mpeg' };
const srv = http.createServer((q, r) => { const u = new URL(q.url, 'http://x');
  if (u.pathname === '/done') { let b = ''; q.on('data', c => b += c).on('end', () => { r.end('ok'); waits[u.searchParams.get('id')]?.(JSON.parse(b)) }); return }
  if (u.pathname === '/cards') return r.end(JSON.stringify(shard(+u.searchParams.get('i'))));
  if (u.pathname === '/live') return r.end(JSON.stringify(LIVE));
  if (u.pathname === '/play') { r.setHeader('content-type', TYPES['.html']); return r.end(page.replace('</body>', () => JOB)) }
  const f = path.join(ROOT, path.normalize(decodeURIComponent(u.pathname))); if (!f.startsWith(ROOT + path.sep) || !fs.existsSync(f) || !fs.statSync(f).isFile()) { r.statusCode = 404; return r.end() }
  r.setHeader('content-type', TYPES[path.extname(f)] || 'application/octet-stream'); fs.createReadStream(f).pipe(r) });
await new Promise(ok => srv.listen(0, '127.0.0.1', ok)); const base = `http://127.0.0.1:${srv.address().port}/play?`;
const kids = [], dirs = [];
const tmp = (root, n) => { const d = fs.mkdtempSync(path.join(root, n)); dirs.push(d); return d };
const chrome = urls => kids.push(spawn('google-chrome', ['--headless=new', '--mute-audio', '--no-sandbox', '--no-first-run', '--disable-dev-shm-usage', '--password-store=basic', '--disable-renderer-backgrounding', '--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows', '--window-size=1280,800', '--user-data-dir=' + tmp(os.tmpdir(), 'dw-fight-'), ...urls], { stdio: 'ignore' }));
const ffRoot = fs.existsSync(os.homedir() + '/snap/firefox/common') ? os.homedir() + '/snap/firefox/common' : os.tmpdir();
const firefox = urls => { const d = tmp(ffRoot, 'dw-fight-'); fs.writeFileSync(d + '/user.js', 'user_pref("media.volume_scale","0.0");user_pref("browser.shell.checkDefaultBrowser",false);user_pref("datareporting.policy.dataSubmissionEnabled",false);user_pref("dom.min_background_timeout_value",4);'); kids.push(spawn('firefox', ['--headless', '--no-remote', '--profile', d, ...urls], { stdio: 'ignore' })) };
const quit = code => { for (const k of kids) k.kill(); srv.close(); setTimeout(() => { for (const d of dirs) try { fs.rmSync(d, { recursive: true, force: true }) } catch {} process.exit(code) }, 1200) };
setTimeout(() => { console.log('TIMEOUT', secs()); quit(1) }, 150000);
let bad = 0; const say = (n, ok, all) => { if (ok !== all) bad++; console.log(`${ok === all ? 'ok  ' : 'FAIL'} ${n}: ${ok}/${all} (${secs()})`) };
console.log(`${N} cards, ${wins.length} won by the attacker; Node twice in ${secs()}`); say('Node, twice', nodeRes.filter((r, i) => r.sum === again[i].sum).length, N);
const sharded = (n, open) => { const w = Array.from({ length: SHARDS }, (_, i) => done(n + i)); open(w.map((_, i) => `${base}sim=1&job=cards&i=${i}&id=${n}${i}`));
  return Promise.all(w).then(R => { const out = []; R.forEach((r, i) => { if (r.err) return console.log(n, r.err.slice(0, 400)); r.forEach((x, k) => { out[k * SHARDS + i] = x }) });
    const miss = nodeRes.map((r, i) => out[i]?.sum === r.sum && out[i].won === r.won ? -1 : i).filter(i => i >= 0); say(n + ' = Node', N - miss.length, N); if (miss.length) console.log('  first misses', miss.slice(0, 8), 'of thirds: run, random, garrison') }) };
const live = async () => { const w = LIVE.map((_, i) => done('live' + i)); LIVE.forEach((_, i) => chrome([`${base}job=live&i=${i}&id=live${i}`]));
  const L = await Promise.all(w); L.forEach((l, i) => l.err && console.log(l.err.slice(0, 400)));
  say('on screen (1x, 2x, 3x) = Node', L.filter(l => l.card && engine.play(l.card).sum === l.sum).length, L.length); console.log('  fights:', L.map((l, i) => l.card && `${LIVE[i].speed}x wave ${l.card.wave} ${l.won ? 'won' : 'lost'} ${(l.t / 1000).toFixed(1)}s`).join(' · ')) };
// Chrome's two parts take turns: 12 at once ran out of shared memory and never answered
await Promise.all([sharded('Chrome', urls => urls.forEach(u => chrome([u]))).then(() => { for (const k of kids.filter(k => k.spawnfile === 'google-chrome')) k.kill(); return live() }), sharded('Firefox', firefox)]);
console.log(bad ? 'NOT repeatable' : 'All repeatable', secs()); quit(bad ? 1 : 0);
