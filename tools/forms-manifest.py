#!/usr/bin/env python3
"""
The evolution-form sheets the game can draw (TREES with useFullEvolutionSprites in game.src.html; owner 2026-12-15).

A form sheet is a baked unit of its own:  assets/units/<troop>_<grade>_<form>/sheet-v2.json + sheet-v2.webp
(e.g. grunt_epic_stalker), baked like any unit (meshy-unit -> retarget -> bake-unit -> pack-unit --name sheet-v2) with the
troop's clip names (the Grunt: idle, walk, shoot, hit, death, win). The 1★ "base" forms are the grade models already in the
game (soldier, soldier-g1 ... soldier-g4), so they are not listed.

    python3 tools/forms-manifest.py            writes assets/units/forms.json (the baked form sheets; the game only fetches these)
    python3 tools/forms-manifest.py --check    also prints every sheet the trees expect, by priority, baked or missing

The build (tools/style-v2/build.py) runs it, so a freshly baked form shows up on the next build.
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
UNITS = ROOT / 'assets' / 'units'
GRADES = ['common', 'rare', 'epic', 'legendary', 'prismatic']   # 'prototype' until 2026-12-15
BANDS = [['common'], ['rare', 'epic'], ['legendary', 'prismatic']]          # CLAN_BAND in game.src.html
BASE = {'common': '', 'rare': '-g1', 'epic': '-g2', 'legendary': '-g3', 'prismatic': '-g4'}
KEY = re.compile(r'^[a-z0-9]+_(' + '|'.join(GRADES) + r')_[a-z0-9-]+$')


def baked():
    return sorted(d.name for d in UNITS.iterdir() if d.is_dir() and KEY.match(d.name)
                  and (d / 'sheet-v2.json').exists() and (d / 'sheet-v2.webp').exists())


def trees():
    """{type: (id, [[(2★ id, 2★ name, 3★ id, 3★ name), ...] per band])} read from TREES in game.src.html"""
    src = (ROOT / 'game.src.html').read_text()
    i = src.index('const TREES={'); block = src[i:src.index('\n};', i)]
    out, cur = {}, None
    for line in block.splitlines()[1:]:
        m = re.match(r"\s*(\w+):\{id:'([a-z0-9]+)'", line)
        if m: cur = out.setdefault(m.group(1), (m.group(2), [])); continue
        s = line.strip()
        if cur is None or not s.lstrip('[').startswith('{id:'): continue
        if s.startswith('[{'): cur[1].append([])
        g = lambda k: re.search(k + r":'([^']+)'", s).group(1)
        cur[1][-1].append((g(r'\bid'), g(r'\bn'), g('id3'), g('t3')))
    return out


def main():
    have = baked()
    (UNITS / 'forms.json').write_text(json.dumps(have) + '\n')
    print(f'assets/units/forms.json: {len(have)} form sheet(s) baked', file=sys.stderr)
    if '--check' not in sys.argv: return
    for t, (tid, bands) in trees().items():
        print(f'\n{tid} ({t}): sheets to bake, by priority')
        n = 0
        groups = [[g] for g in GRADES] if len(bands) == 5 else BANDS   # a tree with one band per grade (the Grunt, 2026-12-15)
        for b, grades in enumerate(groups):
            print(f'\n  {b + 1}. {" / ".join(g.capitalize() for g in grades)}')
            for g in grades:
                print(f'     {tid}_{g}_base  = assets/units/{t}{BASE[g]}/sheet-v2  (already in the game)')
            for star in (2, 3):
                for c in bands[b]:
                    fid, name = (c[0], c[1]) if star == 2 else (c[2], c[3])
                    for g in grades:
                        k = f'{tid}_{g}_{fid}'; ok = k in have; n += not ok
                        print(f'     [{"x" if ok else " "}] {k:<34} {star}★ {name} ({g.capitalize()})  assets/units/{k}/sheet-v2.webp + .json')
        print(f'\n  {n} to bake')


if __name__ == '__main__':
    main()
