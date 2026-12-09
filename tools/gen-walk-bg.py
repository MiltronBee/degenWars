#!/usr/bin/env python3
"""
A walkable battlefield: art/field.webp extended to the right, one piece at a time, by Nano Banana 3 (through OpenRouter).

    python3 tools/gen-walk-bg.py --steps 20         # grow the strip to 20 pieces = wave 30 (resumes where it stopped)
    python3 tools/gen-walk-bg.py --redo 3           # throw away piece 3 and everything after it, then grow again
    python3 tools/gen-walk-bg.py --stitch           # only rebuild the strip from the saved pieces
    python3 tools/gen-walk-bg.py --tiles            # cut the strip into the game's tiles, art/walk/NN.webp (8 x 1700 px)

Each step hands the model two pictures:
  1. a 16:9 canvas: the left 1000 px are the actual last 1000 px of the strip, the right 600 px are solid chroma green
     (#00FF00), and the prompt describes what the green area should become (horizon landmark, sky, a ground variation);
  2. field.webp itself, the painting the strip began from, as the fixed reference for the ground and the brushwork,
     so each step goes back to the original instead of copying (and sharpening) the step before.
Every result is checked: chroma green left over, ground detail (brushstroke-scale energy in the band units stand on,
field.webp's is ~7), repetition (best correlation of the new ground with the piece before it) and a seam (the step
across the green edge against the steps elsewhere: a model that starts a fresh scene at the edge scores ~2). A result over the
limits is asked again, up to TRIES times, and the best one is kept. It is then matched back onto the strip (shift by
phase correlation, colour drift corrected) and its new part appended, cross-faded over a seam band. The horizon and the
ground band stay at the heights of field.webp, so ground.js's 'field' calibration holds anywhere along the strip.

v1 (commit 30ee6ce, share/walk/strip-v1.webp) had no reference picture and no checks: its ground doubled in detail and
from piece 3 on each piece repeated the one before.

Canvas sent -> tools/.src/walk-v2/NN-in.png ; raw model output -> NN.png ; the strip -> share/walk/strip.webp
(+ strip.json: piece sizes and checks), shown by share/walk/index.html (https://sol-pkmn.fun/degenwars/share/walk/)
The game (game.src.html, WALK) loads the strip as tiles: art/walk/NN.webp, TILE px wide plus 2 px of the next tile so no
hairline shows between them; cut from the stitched pieces, not from the lossy strip.webp.
Key: OPENROUTER_GEMINI4 in ~/.openclaw/.env, read at runtime, never printed.
"""
import base64, io, json, pathlib, sys, time
import numpy as np
import requests
from PIL import Image, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / 'tools' / '.src' / 'walk-v2'; SRC.mkdir(parents=True, exist_ok=True)
OUT = ROOT / 'share' / 'walk' / 'strip.webp'   # the preview page reads it; the game will copy it to art/ when it walks
FIELD = ROOT / 'art' / 'field.webp'
MODEL = 'google/gemini-nano-banana-3'
W, H = 1600, 893          # one screen of field.webp
CTX = 1000                # real pixels of the strip's end on the left of each canvas (5/8 of it)
ADD = W - CTX             # the green area on the right = what each step adds (600 px)
SEAM = 120                # cross-fade width at the seam
GREEN = (0, 255, 0)
TRIES = 4                 # asks per piece at most; the best is kept
DETAIL_MAX = 9.0          # ground detail limit (field.webp: 7.1 overall, 8.3 its busier left half; v1 climbed to 14)
REPEAT_MAX = 0.35         # repetition limit (v1: 0.8-0.94 from piece 3 on; unrelated ground scores ~0.0-0.2)
SEAM_MAX = 1.7            # seam limit: the step across the green edge / a typical step elsewhere (v1 0.7-1.3; a cut scene 2.2)
GY0, GY1 = .56, .97       # the ground band units stand on, as fractions of the height
TILE = 1700               # game tile width (13600 = 8 tiles); keep in step with WALK in game.src.html

STYLE = ('Expressive, gestural oil painting. Retrofuturistic military, analog science fiction, dystopian war illustration. '
         'Muted earth tones, oxidized metals, heavy painterly texture, visible loaded brushstrokes, calligraphic marks, '
         'selective detail, cinematic chiaroscuro, figurative neo-expressionism, tactile, melancholic. ')

# One per piece, as the army marches right: (on the horizon, sky, light on the ground). At a quarter screen (400 px) per
# wave, the view on wave w spans strip x 400(w-1) .. 400(w-1)+1600 and piece n spans 1600+600(n-1) .. 1600+600n, so piece n
# is wholly on screen from wave 1.5n+1 to 1.5n+3.5: the boss pieces 6, 12 and 19 are in view, right of centre, on waves
# 10, 20 and 30, and 20 pieces reach wave 30's right edge. (No word "green" in these: it is the chroma key.)
BOSS = ', large and imposing, the biggest thing on the horizon, though still far away at the horizon line'
BITS = [
    ('more broken factory chimneys and smoke columns behind a low ridge of rubble', 'the same overcast teal-grey smoke as where it meets the painting', ''),
    ('the shattered steel skeleton of a collapsed bridge and a burnt-out tank half sunk in the mud', 'grey-teal smoke drifting to the right', ''),
    ('a line of ruined concrete bunkers and leaning telegraph poles, low drifting smoke', 'overcast, slightly lighter grey', ''),
    ('the outskirts of a dead town, gutted apartment blocks and a broken water tower', 'overcast grey', ''),
    ('more gutted buildings of the dead town and a broken church steeple', 'toward the right edge the haze slowly warms to dusty ochre with the glow of distant fires', 'faintly warm'),
    ('a huge dark fortified gate in a long wall of rusted scrap and sandbags, with searchlight towers on it' + BOSS, 'an ominous red-orange glow behind the wall under dark smoke', 'catching a faint red-orange glow'),
    ('the far end of the scrap wall, then a graveyard of rusted, wrecked giant war walkers and toppled cranes in oily fog', 'the red glow fades back to cold grey-teal smoke', ''),
    ('the crashed hull of a giant cargo airship with its ribs exposed, embers and smoke rising from it', 'dark smoke with warm undersides', ''),
    ('the cooling towers and twisted pipelines of a ruined power plant', 'a sickly olive-grey murk', ''),
    ('a ruined rail yard with overturned armoured train cars and signal gantries', 'drifting ash, cold grey', ''),
    ('a dead forest of charred tree trunks', 'cold dawn-grey light', ''),
    ('the vast smouldering wreck of a colossal war machine slumped at the rim of a giant crater, thick smoke columns rising out of it' + BOSS,
     'bruised purple-grey clouds gathering above the wreck', 'faintly purple-grey'),
    ('a burning refinery with tall flare stacks pouring black smoke', 'black smoke lit orange from below, fading back to grey toward the right', 'with faint warm orange reflections'),
    ('shattered radio masts and a toppled array of satellite dishes', 'cold teal fog', ''),
    ('a row of bent electricity pylons with sagging cables', 'cold teal fog lifting to overcast grey', ''),
    ('the jagged skyline of a ruined megacity', 'dark, smoky night-grey', 'darker, night-toned'),
    ('more broken skyscrapers of the ruined megacity, pale searchlight beams sweeping through the smoke', 'dark, smoky night-grey', 'darker, night-toned'),
    ('the ruins thin out; a red fire glow rises behind the horizon', 'heavy storm smoke gathering toward the right', 'faintly lit red'),
    ('a towering dark enemy citadel of black steel spires, lit from below by fires' + BOSS, 'heavy storm smoke with lightning flickering inside it', 'lit red by distant fires'),
    ('the far flank of the black steel citadel, its walls and lower spires, fires along its base', 'heavy storm smoke with lightning flickering inside it', 'lit red by distant fires'),
]
# one quiet, large-scale variation of the ground per piece (cycled), so no two neighbours share a layout
GROUND_VAR = [
    'a wide, shallow sheet of standing water in the middle distance, softly reflecting the sky',
    'the faint, half-erased ruts of an old vehicle track curving gently through the mud',
    'long soft drifts of pale ash lying across the mud',
    'a low, gentle swell of mud running across the near ground, softly lit on its top',
    'one lone, small, shallow shell hole, softly painted',
    'a few soft clumps of dead brown grass near the bottom edge',
    'a thin low mist lying over the mud in the middle distance',
]

PROMPT = ('You are given two pictures. '
          'PICTURE 1 is a 16:9 canvas to complete. Its LEFT PART (about five eighths of its width) is a finished oil painting: a '
          'side-scrolling game backdrop of a ruined no-man\'s-land battlefield, seen side-on from ground level. Its RIGHT PART is solid '
          'pure chroma green (#00FF00): a blank area for you to paint. '
          'PICTURE 2 is the original painting this backdrop began from: the reference for the style and, above all, for the ground. '
          'Return PICTURE 1 completed. Replace ALL of the green with the continuation of the painting, exactly as if the camera had panned '
          'to the right along the same battlefield: one continuous landscape, no seam, no border, no frame, no change of light where the '
          'painting meets the new part. Do not change the painted left part. Keep the horizon and the far edge of the ground at exactly the '
          'same height, with the same eye level and perspective. '
          'THE GROUND, the lower half where small figures will stand, matters most. Paint it like the ground of PICTURE 2: a broad, flat, '
          'wet plain of churned mud and ash, laid in with long, loose, horizontal brushstrokes, with a pale misty sheen and large calm, '
          'nearly empty areas; simple and quiet, big soft shapes, few marks{light}. '
          'AT THE EDGE OF THE GREEN, the painting must carry straight on: whatever the painted part shows at its right edge (wreckage, '
          'smoke, shadow, darkness, puddles, light) continues across the edge into the new part and then ends or fades out naturally a '
          'little further right. The colours, light and darkness just right of the edge match those just left of it: no vertical line, '
          'no cut, no sudden change. '
          'Further right, the ground has {ground}, and its own new layout: do not copy or repeat the craters, puddles or marks of the '
          'painted part. Apart from what carries on across the edge, nothing lies on the new ground: no rows of craters, no scattered '
          'planks, no fences, no stakes, no sandbags, no rubble, no debris; only a few soft dead-grass tufts may touch the very bottom '
          'edge. It must stay as soft and loosely painted as the ground of PICTURE 2, never sharper, busier or more detailed. '
          'ON THE HORIZON, small and far away: {landmark}. SKY: {sky}. '
          'Match the brushwork of PICTURE 2 everywhere: the same loose, thick, rough strokes and the same low level of detail; the new part '
          'must not look sharper, cleaner or more realistic than PICTURE 2. ' + STYLE +
          'No people, no soldiers, no creatures, no figures in the foreground. No trace of the chroma green may remain. '
          'No text, no letters, no numbers, no logos, no watermark, no signature.')


def prompt_for(n):
    landmark, sky, light = BITS[(n - 1) % len(BITS)]
    return PROMPT.format(landmark=landmark, sky=sky, light=(', ' + light) if light else '', ground=GROUND_VAR[(n - 1) % len(GROUND_VAR)])


def env(path, key):
    for line in pathlib.Path(path).expanduser().read_text().splitlines():
        if line.startswith(key + '='):
            return line.split('=', 1)[1].strip().strip('"\'')
    raise SystemExit(f'{key} not found in {path}')


def png_b64(im):
    b = io.BytesIO(); im.save(b, 'PNG'); return base64.b64encode(b.getvalue()).decode()


def ask(images, prompt, key):
    content = [{'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + png_b64(im)}} for im in images]
    body = {'model': MODEL, 'modalities': ['image', 'text'], 'image_config': {'aspect_ratio': '16:9'},
            'messages': [{'role': 'user', 'content': content + [{'type': 'text', 'text': prompt}]}]}
    for attempt in range(4):
        try:
            r = requests.post('https://openrouter.ai/api/v1/chat/completions', headers={'Authorization': f'Bearer {key}'}, json=body, timeout=300)
            j = r.json()
            imgs = ((j.get('choices') or [{}])[0].get('message') or {}).get('images') or []
            if imgs:
                cost = (j.get('usage') or {}).get('cost') or 0
                return Image.open(io.BytesIO(base64.b64decode(imgs[0]['image_url']['url'].split(',', 1)[1]))).convert('RGB'), cost
            print('  no image in response:', str((j.get('error') or {}).get('message', ''))[:200], flush=True)
        except Exception as e:
            print('  retry after error:', type(e).__name__, flush=True)
        time.sleep(5 * (attempt + 1))
    raise SystemExit('the model gave no image after 4 tries')


def gray(a):
    return a[..., :3].astype(np.float32) @ np.array([.299, .587, .114], np.float32)


def shift_of(ref, img):
    """(dx, dy) that moves img onto ref, by phase correlation (whole pixels)."""
    a, b = gray(ref), gray(img)
    a -= a.mean(); b -= b.mean()
    win = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1])).astype(np.float32)
    F = np.fft.fft2(a * win) * np.conj(np.fft.fft2(b * win))
    c = np.abs(np.fft.ifft2(F / (np.abs(F) + 1e-6)))
    dy, dx = np.unravel_index(np.argmax(c), c.shape)
    if dy > a.shape[0] // 2: dy -= a.shape[0]
    if dx > a.shape[1] // 2: dx -= a.shape[1]
    return int(dx), int(dy)


def chroma_left(raw):
    """Share of the new (right) part that is still chroma green."""
    a = np.asarray(raw.convert('RGB'), np.int16)[:, round(raw.width * CTX / W):]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return float(((g > 160) & (g > r + 90) & (g > b + 90)).mean())


def highpass(a):
    """Brushstroke-scale detail of an RGB array: grey minus its 4 px Gaussian blur."""
    L = Image.fromarray(np.clip(gray(a), 0, 255).astype(np.uint8))
    return np.asarray(L, np.float32) - np.asarray(L.filter(ImageFilter.GaussianBlur(4)), np.float32)


def seam_of(raw):
    """How much stronger the left/right step is at the green edge than at other columns (1 = no different)."""
    a = np.asarray(raw.resize((W, H), Image.LANCZOS).convert('L').filter(ImageFilter.GaussianBlur(2)), np.float32)
    bands = [a[i:i + 40] for i in range(0, H - 40, 40)]
    step = lambda x: np.mean([abs(b[:, x - 16:x].mean() - b[:, x:x + 16].mean()) for b in bands])
    at = max(step(x) for x in range(CTX - 6, CTX + 7, 3))
    typical = np.median([step(x) for x in list(range(200, CTX - 60, 37)) + list(range(CTX + 60, W - 40, 37))])
    return round(float(at / (typical + 1e-6)), 2)


def checks(g, c):
    """(ground detail of the new part, its best correlation with the piece before) for an aligned canvas g and context c."""
    y0, y1 = int(GY0 * H), int(GY1 * H)
    hg, hc = highpass(g), highpass(c)
    detail = float(np.abs(hg[y0:y1, CTX:W]).mean())
    A = hg[y0:y1, CTX:W]; A = A - A.mean(); best = 0.0
    for dy in range(-12, 13, 4):
        for dx in range(-80, 81, 8):
            a, b = CTX - ADD + dx, CTX + dx                      # the previous piece = the last ADD px of the context
            if a < 0 or b > CTX: continue
            B = hc[y0 + dy:y1 + dy, a:b]; n = min(A.shape[0], B.shape[0])
            x, y = A[:n], B[:n] - B[:n].mean()
            best = max(best, float((x * y).sum() / (np.sqrt((x * x).sum() * (y * y).sum()) + 1e-6)))
    return round(detail, 2), round(best, 2)


def piece(raw, ctx):
    """The model's canvas -> (aligned full canvas W x H, report). ctx is the context we sent."""
    g = np.asarray(raw.resize((W, H), Image.LANCZOS), np.float32)
    c = np.asarray(ctx, np.float32)
    dx, dy = shift_of(c[:, :CTX - 40], g[:, :CTX - 40])
    if abs(dx) > 40 or abs(dy) > 40:
        print(f'  shift {dx},{dy} looks wrong; ignored', flush=True); dx = dy = 0
    if dx or dy:  # move the model's canvas so its copy of the context sits on ours (edges padded by repeating)
        g = np.roll(g, (dy, dx), axis=(0, 1))
        if dy > 0: g[:dy] = g[dy]
        if dy < 0: g[dy:] = g[dy - 1]
        if dx > 0: g[:, :dx] = g[:, dx:dx + 1]
        if dx < 0: g[:, dx:] = g[:, dx - 1:dx]
    # colour drift: per-channel gain/offset fitted on the context band next to the seam, applied fading out to the right
    band = slice(CTX - 260, CTX - 20)
    m_c, s_c = c[:, band].reshape(-1, 3).mean(0), c[:, band].reshape(-1, 3).std(0) + 1e-3
    m_g, s_g = g[:, band].reshape(-1, 3).mean(0), g[:, band].reshape(-1, 3).std(0) + 1e-3
    fixed = (g - m_g) * (s_c / s_g) + m_c
    ramp = np.clip(1 - (np.arange(W) - CTX) / ADD, 0, 1)[None, :, None]   # full fix up to the seam, none at the far right
    g = np.clip(g + (fixed - g) * ramp, 0, 255)
    err = float(np.abs(g[:, :CTX - 20] - c[:, :CTX - 20]).mean())
    return g, dict(dx=dx, dy=dy, err=round(err, 1))


def stitch(pieces, save=True):
    strip = np.asarray(Image.open(FIELD).convert('RGB').resize((W, H)), np.float32)
    for p in pieces:
        g = np.asarray(Image.open(p).convert('RGB'), np.float32)
        x0 = strip.shape[1] - CTX                # where this canvas's left edge sits on the strip
        new = np.zeros((H, x0 + W, 3), np.float32); new[:, :strip.shape[1]] = strip
        a = np.clip((np.arange(W) - (CTX - SEAM)) / SEAM, 0, 1)[None, :, None]   # 0 = keep strip, 1 = take the model
        a = a * a * (3 - 2 * a)
        new[:, x0:x0 + W] = new[:, x0:x0 + W] * (1 - a) + g * a
        new[:, x0 + CTX:] = g[:, CTX:]
        strip = new
    im = Image.fromarray(strip.round().astype(np.uint8))
    if not save:
        return im
    im.save(OUT, 'WEBP', quality=86, method=6)
    log = json.loads((SRC / 'checks.json').read_text()) if (SRC / 'checks.json').exists() else {}
    OUT.with_suffix('.json').write_text(json.dumps({'version': 2, 'stamp': int(time.time()), 'screen': [W, H], 'add': ADD, 'ctx': CTX, 'width': im.width, 'pieces': len(pieces),
                                                    'checks': [log.get(p.name[:2]) for p in pieces]}) + '\n')
    print(f'strip {im.width}x{im.height} -> {OUT.relative_to(ROOT)}', flush=True)
    return im


def main():
    a = sys.argv[1:]
    steps = int(a[a.index('--steps') + 1]) if '--steps' in a else 1
    if '--redo' in a:
        k = int(a[a.index('--redo') + 1])
        for p in sorted(SRC.glob('[0-9][0-9]-fit.png')):
            if int(p.name[:2]) >= k: p.unlink()
    pieces = sorted(SRC.glob('[0-9][0-9]-fit.png'))
    assert [p.name[:2] for p in pieces] == [f'{i:02d}' for i in range(1, len(pieces) + 1)], 'pieces are not 01..N in order'
    if '--stitch' in a:
        stitch(pieces); return
    if '--tiles' in a:
        im = stitch(pieces, save=False); d = ROOT / 'art' / 'walk'; d.mkdir(exist_ok=True)
        for f in d.glob('*.webp'): f.unlink()
        n = -(-im.width // TILE)
        for i in range(n):
            x0 = i * TILE
            im.crop((x0, 0, min(im.width, x0 + TILE + 2), H)).save(d / f'{i:02d}.webp', 'WEBP', quality=86, method=6)
        print(f'{n} tiles of {TILE} px (+2 overlap) from a {im.width}x{H} strip -> art/walk/', flush=True); return
    key = env('~/.openclaw/.env', 'OPENROUTER_GEMINI4')
    ref = Image.open(FIELD).convert('RGB').resize((W, H))
    log_path = SRC / 'checks.json'
    log = json.loads(log_path.read_text()) if log_path.exists() else {}
    strip = stitch(pieces); spent = 0.0
    for n in range(len(pieces) + 1, steps + 1):
        ctx = strip.crop((strip.width - CTX, 0, strip.width, H))
        canvas = Image.new('RGB', (W, H), GREEN); canvas.paste(ctx, (0, 0))
        canvas.save(SRC / f'{n:02d}-in.png')       # exactly what the model is given (with field.webp as picture 2)
        print(f'step {n}: {BITS[(n - 1) % len(BITS)][0][:70]} | ground: {GROUND_VAR[(n - 1) % len(GROUND_VAR)][:50]}', flush=True)
        best = None
        for t in range(1, TRIES + 1):
            raw, cost = ask([canvas, ref], prompt_for(n), key); spent += cost
            left = chroma_left(raw)
            if left >= 0.001:
                print(f'  try {t}: {left:.2%} of the new part is still chroma green', flush=True); continue
            g, rep = piece(raw, ctx)
            detail, repeat = checks(g, np.asarray(ctx, np.float32)); seam = seam_of(raw)
            score = max(0, detail - DETAIL_MAX + 1) + 4 * max(0, repeat - REPEAT_MAX + .1) + 3 * max(0, seam - SEAM_MAX + .3)
            ok = detail <= DETAIL_MAX and repeat <= REPEAT_MAX and seam <= SEAM_MAX
            print(f'  try {t}: detail {detail} repeat {repeat} seam {seam} shift {rep["dx"]},{rep["dy"]} ctx-err {rep["err"]} {"OK" if ok else "over"}', flush=True)
            if best is None or score < best[0]:
                best = (score, raw, g, dict(detail=detail, repeat=repeat, seam=seam, tries=t, ok=ok))
            if ok: break
        if best is None:
            raise SystemExit('green left on every try')
        _, raw, g, info = best
        raw.save(SRC / f'{n:02d}.png')
        Image.fromarray(g.round().astype(np.uint8)).save(SRC / f'{n:02d}-fit.png')
        log[f'{n:02d}'] = info; log_path.write_text(json.dumps(log, indent=1))
        print(f'  kept: detail {info["detail"]} repeat {info["repeat"]} seam {info["seam"]} ({"within limits" if info["ok"] else "best of " + str(TRIES)}); spent ${spent:.2f}', flush=True)
        pieces.append(SRC / f'{n:02d}-fit.png')
        strip = stitch(pieces)


if __name__ == '__main__':
    main()
