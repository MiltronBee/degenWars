// The game's fight engine in Node, with no browser: loads index.html's own script on a stand-in page and returns window.dwFight.
//   import { loadEngine } from './fight-engine.mjs';  const { play } = loadEngine();  play(card) -> {won, t, sum}
// The multiplayer server will settle attacks with this, so it always runs the very code the players run.
import vm from 'node:vm'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
export const HOOK = 'window.dwDev={get R(){return R}'; // where extra test code can be let into the game's scope
export function loadEngine({ page = path.join(ROOT, 'index.html'), extra = '' } = {}) {
  const html = fs.readFileSync(page, 'utf8'), src = f => fs.readFileSync(path.join(ROOT, f), 'utf8');
  let main = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]).sort((a, b) => b.length - a.length)[0];
  if (extra) { if (main.split(HOOK).length !== 2) throw new Error('hook not found'); main = main.replace(HOOK, () => extra + '\n' + HOOK) }
  // an element that takes any call and holds nothing
  const stub = () => { const own = {}; const p = new Proxy(function () {}, {
    get: (t, k) => k === Symbol.toPrimitive ? () => '' : k === Symbol.iterator ? function* () {} : k === 'length' ? 0 : k === 'then' ? undefined : k in own ? own[k] : (own[k] = stub()),
    set: (t, k, v) => (own[k] = v, true), apply: () => stub(), construct: () => stub(), has: () => true }); return p };
  const store = {}, none = () => 0; let loading = true; // while the script loads, every element it looks for exists; afterwards none does
  const doc = new Proxy({ querySelector: () => loading ? stub() : null, querySelectorAll: () => [], getElementById: () => loading ? stub() : null, getElementsByClassName: () => [], addEventListener: none, readyState: 'loading', hidden: false, cookie: '', baseURI: 'http://engine/', currentScript: { src: 'http://engine/x.js' } }, { get: (t, k) => k in t ? t[k] : (t[k] = stub()) });
  const w = { console, Math, JSON, Date, performance: { now: () => performance.now() }, document: doc, location: { search: '?sim=1', href: 'http://engine/', hash: '', pathname: '/', protocol: 'http:' }, navigator: { userAgent: 'engine', maxTouchPoints: 0 },
    localStorage: { getItem: k => store[k] ?? null, setItem: (k, v) => { store[k] = String(v) }, removeItem: k => { delete store[k] } },
    matchMedia: () => ({ matches: false, addEventListener: none, addListener: none }), addEventListener: none, removeEventListener: none, dispatchEvent: none, requestAnimationFrame: none, cancelAnimationFrame: none,
    setTimeout: none, clearTimeout: none, setInterval: none, clearInterval: none, fetch: () => new Promise(() => {}), getComputedStyle: () => stub(), Image: stub(), Audio: stub(), Path2D: stub(), DOMMatrix: stub(), AudioContext: undefined,
    ResizeObserver: stub(), IntersectionObserver: stub(), MutationObserver: stub(), CustomEvent: stub(), Event: stub(), URL, URLSearchParams, innerWidth: 1280, innerHeight: 720, devicePixelRatio: 1, scrollTo: none, history: stub(), screen: stub(), CSS: stub(), createImageBitmap: () => new Promise(() => {}), structuredClone, queueMicrotask: none };
  w.window = w.self = w.globalThis = w; const c = vm.createContext(w);
  for (const f of ['codex.js', 'ground.js']) vm.runInContext(src(f), c, { filename: f });
  vm.runInContext(main, c, { filename: 'degenwars.js' }); loading = false;
  if (!w.dwFight) throw new Error('the engine did not start');
  return Object.assign(w.dwFight, { window: w });
}
