#!/usr/bin/env python3
# Win rates of the scripted players over many runs, per profile and level, through the headless sim (?sim=1, tools/sim-run.mjs).
#
#   python3 tools/sim-report.py                      # 1000 runs each of expert, novice and rookie, level 1, depth 30
#   python3 tools/sim-report.py --levels 1 2 3       # every theme: level 1 Mother Rot, 2 the Overlord, 3 the Juggernaut
#   python3 tools/sim-report.py --page old.html      # another build (keep it in the project root: the page loads its scripts and art by relative path)
#   python3 tools/sim-report.py --pin off            # the scripted players never use the Pin (to measure it)
#   python3 tools/sim-report.py --bal '{"hard":{"elite":1,"boss":1}}' --foes '{"brute":{"arena":null,"call":null}}'   # dwSim.run overrides
#   python3 tools/sim-report.py --json out.json      # also save the summed results
#
# Runs are split into chunks of --chunk and played in parallel tabs (--tabs). 1000 runs of each profile take about a minute per
# level on 24 tabs. Per profile it prints: clear = the share of runs that win all 30 waves; win% at the elite and boss waves (of the
# runs that got there); reach = the share of runs that fought that wave; deaths by wave; and fights lost to the time limit
# (BAL.fightMax), which are losses too. "arena"/"call" count the fights where a boss's v8 phases fired.
import argparse, json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument('--page', default='index.html')
ap.add_argument('--levels', type=int, nargs='+', default=[1])
ap.add_argument('--skills', nargs='+', default=['expert', 'novice', 'rookie'])
ap.add_argument('--n', type=int, default=1000)
ap.add_argument('--depth', type=int, default=30)
ap.add_argument('--chunk', type=int, default=50)
ap.add_argument('--tabs', type=int, default=24)
ap.add_argument('--fac', choices=['auto', 'on', 'off'], default='auto', help="pick 2★ classes by faction; auto: the expert does, the others don't")
ap.add_argument('--pin', choices=['on', 'off'], default='on')
ap.add_argument('--up', default=None, help='JSON: base upgrades, e.g. \'{"cap":3,"energy":3,"spins":1,"start":1,"slots":1}\' (about the owner\'s base). Default none: clears come out far lower')
ap.add_argument('--no-shop', action='store_true', help='nobody buys items')
ap.add_argument('--bal', default=None, help='JSON: BAL overrides for dwSim.run')
ap.add_argument('--foes', default=None, help='JSON: enemy overrides for dwSim.run')
ap.add_argument('--json', default=None)
a = ap.parse_args()

def job(L, sk, n):
    j = {'level': L, 'depth': a.depth, 'n': n, 'skill': sk}
    if a.fac != 'auto': j['fac'] = a.fac == 'on'
    if a.pin == 'off': j['pin'] = False
    if a.up: j['up'] = json.loads(a.up)
    if a.no_shop: j['shop'] = False
    if a.bal: j['bal'] = json.loads(a.bal)
    if a.foes: j['foes'] = json.loads(a.foes)
    return j

jobs, keys = [], []
for L in a.levels:
    for sk in a.skills:
        left = a.n
        while left > 0:
            n = min(a.chunk, left); left -= n
            jobs.append(job(L, sk, n)); keys.append((L, sk))
with tempfile.TemporaryDirectory() as tmp:
    jf, of = os.path.join(tmp, 'jobs.json'), os.path.join(tmp, 'out.json')
    json.dump(jobs, open(jf, 'w'))
    subprocess.run(['node', os.path.join(ROOT, 'tools', 'sim-run.mjs'), os.path.join(ROOT, a.page) if not os.path.isabs(a.page) else a.page, jf, of, str(a.tabs)], check=True, cwd=ROOT)
    out = json.load(open(of))

W = a.depth + 1
tot = {}
for (L, sk), r in zip(keys, out):
    t = tot.setdefault((L, sk), {'n': 0, 'clear': 0, 'att': [0] * W, 'win': [0] * W, 'timeout': [0] * W, 'arena': [0] * W, 'call': [0] * W, 'death': {}})
    t['n'] += r['n']; t['clear'] += round(r['clear'] * r['n'])
    for k in ('att', 'win', 'timeout', 'arena', 'call'):
        for w in range(W): t[k][w] += (r.get(k) or [0] * W)[w]
    for w, c in r['death'].items(): t['death'][w] = t['death'].get(w, 0) + c

marks = [w for w in (5, 10, 15, 20, 25, 30) if w <= a.depth]
for L in a.levels:
    print(f"\nLevel {L}, depth {a.depth}, factions {a.fac}, Pin {a.pin}, base upgrades {a.up or 'none'}, items {'off' if a.no_shop else 'on'}" + (f", bal {a.bal}" if a.bal else '') + (f", foes {a.foes}" if a.foes else ''))
    print(f"{'profile':8s} {'runs':>5s} {'clear':>6s}  " + ' '.join(f"{'w'+str(w)+' win':>8s}" for w in marks) + '   ' + ' '.join(f"{'reach w'+str(w):>9s}" for w in (10, 20, 30) if w <= a.depth))
    for sk in a.skills:
        t = tot[(L, sk)]; n = t['n']
        wp = lambda w: f"{100 * t['win'][w] / t['att'][w]:7.1f}%" if t['att'][w] else '      - '
        print(f"{sk:8s} {n:5d} {100 * t['clear'] / n:5.1f}%  " + ' '.join(f"{wp(w):>8s}" for w in marks) + '   ' + ' '.join(f"{100 * t['att'][w] / n:8.1f}%" for w in (10, 20, 30) if w <= a.depth))
        top = sorted(t['death'].items(), key=lambda x: -x[1])[:5]
        bw = [w for w in (20, 30) if w <= a.depth]
        print(f"{'':8s} deaths at " + ', '.join(f"w{w} {c}" for w, c in top) + f" | time-outs {sum(t['timeout'])} (" + ', '.join(f"w{w} {t['timeout'][w]}" for w in bw) + ")"
              + ' | boss phases fired: ' + ', '.join(f"w{w} arena {t['arena'][w]}/{t['att'][w]}" + (f" call {t['call'][w]}" if w == 30 else '') for w in bw))
if a.json:
    json.dump({f"{L}:{sk}": v for (L, sk), v in tot.items()}, open(a.json, 'w'))
