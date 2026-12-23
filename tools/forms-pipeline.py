#!/usr/bin/env python3
"""
Evolution forms of a troop (TREES in game.src.html, docs/design.md "Evolution trees by grade"): one full model and sheet
per form and grade, assets/units/<id>_<grade>_<form>/sheet-v2. Drives the usual unit pipeline, a stage at a time, for
many forms at once; every stage skips a form whose output already exists, so a re-run resumes.

    python3 tools/forms-pipeline.py <stage> <unit> [<unit> ...]      e.g. concept grunt_rare_stalker grunt_rare_apex-hunter

Stages, in order:
  concept   paint the form: an edit of its grade's concept (2★) or of its 2★ form's concept (3★), text in data/concepts.json
            <troop>.variants["f-<grade>-<form>"] (gen-concept.py --edit, through OpenRouter, retried: the provider fails often)
  render    the clean 3D-style render of that concept for Meshy (gen-concept.py --meshy)
  status    its entry in data/concepts-status.json (source = the troop, approved = the variant, grade, form)
  model     Meshy image-to-3D (15 credits); the forms run in parallel
  turn      front/side/back turnaround, and the body's share of the model's height (head top / whole, front view):
            what rises above the head (dishes, racks, beacons) is in the model's height, so the rig height is set to keep
            the BODY at the form's size: rig height = body / share, body = head target x (troop rig height / troop head)
  rig       Meshy auto-rig (5 credits) at that height; marks the model approved (the owner: "ya no me preguntes")
  retarget  the troop's clips (data/bake.json <troop>.clipmap) from UAL1 (+ UAL2)
  lenses    front close-ups of the heads (tools/find-lenses.py render) into $HEAD_DIR for the lens picks; the picks go into
            data/bake.json <unit>.eyes.front by hand (a copy of the grade model's entry: weapon, field look, optics colour)
  bake      tools/bake-unit.py --look field (4 at once)
  pack      tools/pack-unit.py at the grade model's px per metre, the nameplate at the head target
  muzzle    the gun tip on the shoot frames, as the grade models' MUZZLE entries were measured

Head targets: a 2★ form stands as its grade model, at least the Common Grunt's height; a 3★ form 6% taller.
"""
import fcntl, json, os, pathlib, re, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
TROOPS = {'grunt': 'soldier', 'lancer': 'lancer', 'longshot': 'sniper', 'outrider': 'outrider', 'wasp': 'drone', 'deployer': 'hacker',
          'commander': 'commander'}   # TREES id -> unit type (the concept folder and the grade models)
GRADES = ['common', 'rare', 'epic', 'legendary', 'prismatic']   # the top grade was 'prototype' until 2026-12-15
UAL = '/mnt/echostore/frag-arena/_incoming/UAL1_extracted/Unreal-Godot/UAL1.glb,/home/miltron/EchoSSD/UAL2_Standard.glb'
HEAD_DIR = os.environ.get('HEAD_DIR', '/tmp')
# the Meshy render prompt asks for "worn olive paint" (gen-concept.py MESHY_RENDER): a grade's own colours must be restated, or the
# render turns them olive (it did to the Rare forms' steel blue, and before that to the Rare grade model)
GRADE_NOTE = {1: 'The paint is steel blue-grey (#485354) and cold ash (#898F8C), NOT olive: keep exactly the blue-grey of the reference.',
              2: 'The armour is burnt umber (#5C4838) and oxide red (#864F3B) with bare welded steel, NOT olive: keep exactly the colours of the reference.',
              3: 'The paint is aged ivory and bone white (#D4C9AD, #DDD9CE) with polished brass trim, NOT olive: keep exactly the colours of the reference.',
              4: 'The bare steel is heat-tinted in iridescent blue, violet and straw-gold bands with ceramic-white plates, NOT olive: keep exactly the colours of the reference.'}
# a troop whose grade paint differs from the shared notes: the Wasp's Rare is deep navy (the owner asked for its blue back, 2026-12-15)
GRADE_NOTE_T = {'drone': {1: 'The hull is deep navy blue with cream/bone chevron stripes and cyan optics, NOT grey and NOT bare steel: keep exactly the navy of the reference.'},
                # the Deployer and the Commander paint their grades their own way (the parallel session's pages, 2026-12-15)
                'hacker': {1: 'The paint is slate blue-grey with a cream band, NOT olive: keep exactly the colours of the reference.',
                           2: 'The shell is riveted oxide red and burnt umber, NOT olive: keep exactly the colours of the reference.',
                           3: 'The paint is cream with polished brass trim, NOT olive: keep exactly the colours of the reference.',
                           4: 'The shell is heat-tinted iridescent steel with a white dome, NOT olive: keep exactly the colours of the reference.'},
                'commander': {1: 'The armour is light steel blue-grey with a navy cloth, NOT olive: keep exactly the colours of the reference.',
                              2: 'The armour is oxide red and burnt umber, NOT olive: keep exactly the colours of the reference.',
                              3: 'The armour is ivory with polished brass and a red cloth, NOT olive: keep exactly the colours of the reference.',
                              4: 'The armour is heat-tinted iridescent steel with white pauldrons, NOT olive: keep exactly the colours of the reference.'}}
NOTE_T = {'hacker': 'keep the coloured stripes, glowing parts and markings exactly as painted; it carries NO gun: its hands stay empty or hold its tools as drawn',
          # the Commander's forms carry banners, capes, crowns, halos, crystal rings and mirrors that make each one: keep them; the hand weapon is a prop
          'commander': 'keep the coloured marks, banners, capes, crowns, halos, crystals, mirror panels and glowing parts exactly as painted; the hand weapon stays a separate prop held at the side'}
LOCK = threading.Lock()   # the stages run forms in threads: one writer of the JSON files at a time
NOTE = 'keep the coloured stencil stripes, glowing parts and markings exactly as painted; the gun stays a separate prop held at the side'
# a flying troop (concepts.json humanoid: false, the Wasp): the render must not grow it arms and a torso (gen-concept's mech wording does)
HOVER_NOTE = ('keep the coloured stripes, glowing parts and markings exactly as painted. A FLYING DRONE, NOT A ROBOT: no arms, no hands, '
              'no humanoid torso, no legs unless the drawing has them; the same hull, rotors, fins and turrets as the drawing, weapons stay turrets on the hull')


def tree(troop):
    """The troop's TREES entry from game.src.html: [(band, [(2★ id, 3★ id), ...])]."""
    src = (ROOT / 'game.src.html').read_text()
    t = TROOPS[troop]; m = re.search(r'\n ' + t + r":\{id:'" + troop + r"'.*?bands:\[(.*?)\]\]\}", src, re.S)
    if not m:   # not in the game yet: the owner-approved review page (tools/evo-review.json, review title = troop) lists its forms
        spec = next(v for v in json.loads((ROOT / 'tools/evo-review.json').read_text()).values() if v['type'] == t)
        fid = lambda f: f['n'].lower().replace(' ', '-')
        return [[(fid(a), fid(b)) for a, b in G['forms']] for G in spec['grades']]
    return [list(zip(re.findall(r"\bid:'([^']+)'", b), re.findall(r"id3:'([^']+)'", b))) for b in re.split(r'\],\s*\[', m.group(1))]


def page_variant(t, g, form):
    """The concept the owner approved for this form on its review page (tools/evo-review.json), when the page names one:
    a page may reuse a drawing under a new name (the Longshot's Epic Harpooner is n-epic-headhunter-b)."""
    spec = next((v for v in json.loads((ROOT / 'tools/evo-review.json').read_text()).values() if v['type'] == t), None)
    if not spec: return None
    for pair in spec['grades'][g]['forms']:
        for f in pair:
            if f['n'].lower().replace(' ', '-') == form: return f['v']
    return None


def info(unit):
    troop, grade, form = unit.split('_', 2); t = TROOPS[troop]; g = GRADES.index(grade)
    pairs = [p for band in tree(troop) for p in band]
    star = 3 if form in [b for a, b in pairs] else 2
    two = next(a for a, b in pairs if form in (a, b))
    # the owner-approved concept (2026-12-15): n-<grade>-<form>, or its corrected repaint n-<grade>-<form>-b when there is one
    cdir = ROOT / 'art/concepts' / t; v = page_variant(t, g, form) or f'n-{grade}-{form}'
    if not v.endswith('-b') and (cdir / f'{t}-{v}-b.png').exists(): v += '-b'
    src = None   # the n- concepts are painted from text, not edits
    model = t if g == 0 else f'{t}-g{g}'
    return dict(troop=troop, type=t, g=g, grade=grade, form=form, star=star, variant=v, src=src, model=model, dir=ROOT / 'assets/units' / unit)


def run(cmd, log=None, tries=1, env=None):
    for k in range(tries):
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, env={**os.environ, **(env or {})})
        out = (r.stdout + r.stderr)
        if log: pathlib.Path(log).write_text(out)
        if r.returncode == 0 and 'FAILED' not in out: return out
        time.sleep(10 * (k + 1))
    raise SystemExit(f'failed: {" ".join(cmd)}\n{out[-800:]}')


def sheet(key):
    return json.loads((ROOT / 'assets/units' / key / 'sheet-v2.json').read_text())


def head_m(key):
    j = sheet(key); return (j['foot'][1] - j['head']) * j['frameHeight'] / j['ppm']


SIZE = {'grenadier': .95, 'plasma-gunner': .95, 'stoker': .95}   # forms drawn shorter than their grade's body (squat, broad designs)


def head_target(i):
    base = max(head_m(i['model']), head_m(i['type']))
    return round(base * (1.06 if i['star'] == 3 else 1) * SIZE.get(i['form'], 1), 2)


def status():
    return jload(ROOT / 'data/concepts-status.json')


def jload(p):
    """Read a JSON file another process may be rewriting (writes go through jsave, so a torn read only happens with older writers)."""
    for _ in range(40):
        try: return json.loads(pathlib.Path(p).read_text())
        except json.JSONDecodeError: time.sleep(.25)
    return json.loads(pathlib.Path(p).read_text())


class jlock:
    """Read-modify-write of a shared JSON file across processes (two pipeline runs, gen-concept): an flock on <file>.lock,
    then an atomic replace, so no reader ever sees half a file (2026-12-15: a torn concepts-status.json stopped a run)."""
    def __init__(self, p): self.p = pathlib.Path(p)
    def __enter__(self):
        LOCK.acquire(); self.f = open(str(self.p) + '.lock', 'w'); fcntl.flock(self.f, fcntl.LOCK_EX); return jload(self.p)
    def save(self, d):
        tmp = self.p.with_name(self.p.name + f'.{os.getpid()}.tmp'); tmp.write_text(json.dumps(d, indent=1)); os.replace(tmp, self.p)
    def __exit__(self, *a):
        fcntl.flock(self.f, fcntl.LOCK_UN); self.f.close(); LOCK.release()


def set_status(unit, **kv):
    L = jlock(ROOT / 'data/concepts-status.json')
    with L as d:
        d.setdefault(unit, {}).update(kv, updated=int(time.time())); L.save(d)


def body_share(unit):
    """Front view of the turnaround: (feet - head top) / (feet - top of everything). The head is the top of the centre band,
    less any glowing red/violet lamp sitting there (a beacon)."""
    import numpy as np
    from PIL import Image
    im = np.asarray(Image.open(ROOT / 'assets/units' / unit / 'turn.webp').convert('RGB')).astype(int)
    W = im.shape[1] // 3; f = im[:, :W]; m = np.abs(f - f[5, 5]).sum(2) > 30
    lamp = (f[..., 0] > 140) & (f[..., 1] < 90) & (f[..., 2] < 90)
    rows = np.where(m.any(1))[0]; top, feet = rows.min(), rows.max()
    c = (m & ~lamp)[:, W // 2 - int(W * .035):W // 2 + int(W * .035)]
    ctop = np.where(c.sum(1) > 3)[0].min()
    return round((feet - ctop) / (feet - top), 3)


def muzzle(unit):
    import numpy as np
    from PIL import Image
    j = sheet(unit); im = np.asarray(Image.open(ROOT / 'assets/units' / unit / 'sheet-v2.webp').convert('RGBA'))
    fw, fh, ppm = j['frameWidth'], j['frameHeight'], j['ppm']; fx, fy = j['foot'][0] * fw, j['foot'][1] * fh
    cl = j['clips']['shoot']; best = None
    low = 0 if jload(ROOT / 'data/bake.json')[unit].get('hover') else 1.2   # a walker's gun is above its legs; a flyer's is anywhere
    for i in range(cl['n']):
        a = im[cl['row'] * fh:(cl['row'] + 1) * fh, i * fw:(i + 1) * fw, 3] > 128
        sub = a[:int(fy - low * ppm)]; cols = np.where(sub.any(0))[0]
        if len(cols) and (best is None or cols.max() > best[0]): best = (cols.max(), np.where(sub[:, cols.max()])[0].mean())
    return [round((best[0] - fx) / ppm - .04, 2), round((fy - best[1]) / ppm, 2)]


def stage(name, unit):
    i = info(unit); d = i['dir']; t = i['type']
    if name == 'concept':
        if (ROOT / f'art/concepts/{t}/{t}-{i["variant"]}.png').exists(): return 'have'
        if not i['src']: return 'paint n- concepts with gen-concept.py <troop> (text) first'
        return run(['python3', 'tools/gen-concept.py', t, '--edit', i['src'], '--as', i['variant'], '--via', 'openrouter'], tries=6).strip().splitlines()[-1]
    if name == 'render':
        if (ROOT / f'art/concepts/{t}/{t}-{i["variant"]}-meshy.png').exists(): return 'have'
        return run(['python3', 'tools/gen-concept.py', t, '--meshy', i['variant'], '--via', 'openrouter', '--note', (GRADE_NOTE_T.get(t, {}).get(i['g'], GRADE_NOTE.get(i['g'], '')) + ' ' + (NOTE_T.get(t, NOTE) if json.loads((ROOT / 'data/concepts.json').read_text())[t].get('humanoid', True) else HOVER_NOTE)).strip()], tries=6).strip().splitlines()[-1]
    if name == 'status':
        if unit in status(): return 'have'
        set_status(unit, name=f'{i["troop"].title()} {i["form"]} ({i["grade"]} form)', tier='mech', source=t, approved=i['variant'],
                   grade=i['g'], form=i['form'], star=i['star'])
        return 'added'
    if name == 'model':
        if (d / 'model.glb').exists(): return 'have'
        return run(['python3', 'tools/meshy-unit.py', unit, 'model']).strip().splitlines()[-1]
    if name == 'turn':
        if not (d / 'turn.webp').exists(): run(['python3', 'tools/turn-unit.py', unit])
        share = body_share(unit); ht = head_target(i)
        rig_t = jload(ROOT / 'data/concepts-status.json')[t].get('height', 2.6)
        h = round(ht * rig_t / head_m(t) / share, 2)
        set_status(unit, height=h, body_share=share, head_target=ht)
        return f'body share {share}, head {ht} m -> rig height {h}'
    if name == 'rig':
        if (d / 'rigged.glb').exists(): return 'have'
        set_status(unit, model=True, model_approved=True)
        return run(['python3', 'tools/meshy-unit.py', unit, 'rig']).strip().splitlines()[-1]
    if name == 'retarget':
        if (d / 'anim.glb').exists(): return 'have'
        cm = {k: v for k, v in jload(ROOT / 'data/bake.json')[t]['clipmap'].items() if k != 'note'}
        bake_entry(unit, i)
        run(['blender', '-b', '--python', 'tools/retarget.py', '--', str(d / 'rigged.glb'), UAL, str(d / 'anim.glb'), f'unit={unit}']
            + [f'{k}={v}' for k, v in cm.items()], log=f'{HEAD_DIR}/rt-{unit}.log')
        return 'anim.glb'
    if name == 'lenses':
        bake_entry(unit, i)
        out = f'{HEAD_DIR}/{unit}-head.png'
        if not pathlib.Path(out).exists():
            subprocess.run(['blender', '-b', '--python', 'tools/find-lenses.py', '--', unit, 'render'], cwd=ROOT, capture_output=True, env={**os.environ, 'HEAD_DIR': HEAD_DIR})
        return out
    if name == 'bake':
        if (d / 'frames-v2' / 'win_0.png').exists(): return 'have'
        if jload(ROOT / 'data/bake.json')[unit].get('hover'):   # a flying form (the Wasp's): no rig, procedural flight
            if not jload(ROOT / 'data/bake.json')[unit]['hover'].get('eyes3d'): return 'no lens picks yet (hover.eyes3d)'
            run(['blender', '-b', '--python', 'tools/bake-hover.py', '--', unit, '--out', 'frames-v2'], log=f'{HEAD_DIR}/bake-{unit}.log')
            return 'baked (hover)'
        if not jload(ROOT / 'data/bake.json')[unit].get('eyes', {}).get('front'): return 'no lens picks yet'
        out = run(['blender', '-b', '--python', 'tools/bake-unit.py', '--', unit, '--look', 'field', '--out', 'frames-v2'], log=f'{HEAD_DIR}/bake-{unit}.log',
                  env={'KIT': jload(ROOT / 'data/bake.json')[unit]['kit']} if jload(ROOT / 'data/bake.json')[unit].get('kit') else None)   # kit: a piece Meshy dropped (the Warlord's banner)
        return [l for l in out.splitlines() if 'LENS' in l][-1:] or 'baked'
    if name == 'pack':   # a flying form's nameplate sits over its idle's top (no head to measure), the grade models' way
        hover = bool(jload(ROOT / 'data/bake.json')[unit].get('hover'))
        return run(['python3', 'tools/pack-unit.py', unit, '--look', 'field', '--frames', 'frames-v2', '--name', 'sheet-v2',
                    '--ppm-of', f'{i["model"]}/sheet-v2.json'] + ([] if hover else ['--head-m', str(head_target(i))])).strip().splitlines()[-1]
    if name == 'muzzle':
        return f"'{unit}':{json.dumps(muzzle(unit)).replace(' ', '').replace('0.', '.')}"
    raise SystemExit(f'unknown stage {name}')


def bake_entry(unit, i):
    """data/bake.json: a copy of the grade model's entry (weapon, clips, retarget, field look, optics colour), lens picks to come."""
    L = jlock(ROOT / 'data/bake.json')
    with L as b:
        if unit not in b: _bake_entry(unit, i, b); L.save(b)


def _bake_entry(unit, i, b):
    e = json.loads(json.dumps(b[i['model']])); eyes = e.get('eyes', {})
    e['eyes'] = {'front': [], 'color': eyes.get('color', [1.0, 0.32, 0.04]), 'disc_strength': eyes.get('disc_strength', .45),
                 'disc_scale': .9, 'note': f'{i["grade"]} form: the grade model\'s optics colour; picks on tools/find-lenses.py render'}
    e['form_of'] = i['model']
    b[unit] = e


if __name__ == '__main__':
    name, units = sys.argv[1], sys.argv[2:]
    par = {'model': 4, 'rig': 4, 'retarget': 4, 'bake': 4, 'lenses': 2}.get(name, 1)
    with ThreadPoolExecutor(par) as ex:
        for u, r in zip(units, ex.map(lambda u: stage(name, u), units)):
            print(f'{u}: {r}', flush=True)
