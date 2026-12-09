#!/usr/bin/env python3
"""
A walkable battlefield: art/field.webp extended to the right, one piece at a time, by Nano Banana 3 (through OpenRouter).

    python3 tools/gen-walk-bg.py --steps 8          # grow the strip to 8 extensions (resumes where it stopped)
    python3 tools/gen-walk-bg.py --redo 3           # throw away extension 3 and everything after it, then grow again
    python3 tools/gen-walk-bg.py --stitch           # only rebuild art/field-walk.webp from the saved pieces

Each step hands the model a 16:9 canvas: the left 1000 px are the actual last 1000 px of the strip, the right 600 px
are solid chroma green (#00FF00), and the prompt describes what the green area should become (GREEN_BITS). The model
returns the whole canvas; a result with green left in it is asked again. Its painted part is matched back onto the strip
(shift found by phase correlation, colour drift corrected) and its new part is appended, cross-faded over a seam band.
The next step starts from the last pixels of that result. The horizon and the ground band stay at the heights of
field.webp, so ground.js's 'field' calibration holds anywhere along the strip.

Canvas sent -> tools/.src/walk/NN-in.png ; raw model output -> NN.png ; the strip -> share/walk/strip.webp
(+ strip.json: piece sizes), shown by share/walk/index.html (https://sol-pkmn.fun/degenwars/share/walk/)
Key: OPENROUTER_GEMINI4 in ~/.openclaw/.env, read at runtime, never printed.
"""
import base64, io, json, pathlib, sys, time
import numpy as np
import requests
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / 'tools' / '.src' / 'walk'; SRC.mkdir(parents=True, exist_ok=True)
OUT = ROOT / 'share' / 'walk' / 'strip.webp'   # the preview page reads it; the game will copy it to art/ when it walks
MODEL = 'google/gemini-nano-banana-3'
W, H = 1600, 893          # one screen of field.webp
CTX = 1000                # real pixels of the strip's end on the left of each canvas (5/8 of it)
ADD = W - CTX             # the green area on the right = what each step adds (600 px)
SEAM = 120                # cross-fade width at the seam
GREEN = (0, 255, 0)

STYLE = ('Expressive, gestural oil painting. Retrofuturistic military, analog science fiction, dystopian war illustration. '
         'Muted earth tones, oxidized metals, heavy painterly texture, visible loaded brushstrokes, calligraphic marks, '
         'selective detail, cinematic chiaroscuro, figurative neo-expressionism, tactile, melancholic. ')

# What each green area should become, one per step, as the army marches right. Every one keeps the open ground in the
# lower half (units stand on it) and puts the new landmark small on the horizon. At a quarter screen (400 px) per wave, the
# view on wave w spans strip x 400(w-1) .. 400(w-1)+1600 and piece n spans 1600+600(n-1) .. 1600+600n, so pieces 6, 13 and
# 20 are fully in view, at the right of the screen, on the boss waves 10, 20 and 30. 21 pieces reach wave 30's right edge.
# (No word "green" in these: it is the chroma key.)
GROUND = ('The same broad, flat, open expanse of churned mud, ash and shallow puddles continues across the whole lower half at the same '
          'level and perspective, calm and low in detail so small figures can stand on it')
FAR = '. On the horizon, small and far away: '
GREEN_BITS = [
    # 1-5: the march out
    GROUND + ', with a few shell craters and tufts of dead grass along the very bottom edge' + FAR + 'more broken factory chimneys and '
    'smoke columns behind a low ridge of rubble. Sky: the same overcast teal-grey smoke as where it meets the painting.',
    GROUND + ', with a few broken planks and a half-buried helmet along the very bottom edge' + FAR + 'the shattered steel skeleton of a '
    'collapsed bridge and a burnt-out tank half sunk in the mud. Sky: grey-teal smoke drifting to the right.',
    GROUND + ', with faint tyre ruts and a coil of barbed wire along the very bottom edge' + FAR + 'a line of ruined concrete bunkers and '
    'leaning telegraph poles, low drifting smoke. Sky: overcast, slightly lighter grey.',
    GROUND + ', ash-grey, with puddles reflecting the sky' + FAR + 'the outskirts of a dead town, gutted apartment blocks and a broken '
    'water tower. Sky: overcast grey.',
    GROUND + ', with a few scattered sandbags along the very bottom edge' + FAR + 'more gutted buildings of the dead town and a broken church '
    'steeple. Sky: toward the right edge the haze slowly warms to dusty ochre with the glow of distant fires.',
    # 6: boss wave 10
    GROUND + ', with a toppled sandbag barricade along the very bottom edge' + FAR + 'a huge dark fortified gate in a long wall of rusted '
    'scrap and sandbags, with searchlight towers on it. Sky: an ominous red-orange glow behind the wall under dark smoke.',
    # 7-12
    GROUND + ', with oily rainbow sheens on the puddles' + FAR + 'the far end of the scrap wall, then a graveyard of rusted, wrecked giant '
    'war walkers and toppled cranes in oily fog. Sky: the red glow fades back to cold grey-teal smoke.',
    GROUND + ', scorched black near the bottom edge with a few glowing embers' + FAR + 'the crashed hull of a giant cargo airship with its '
    'ribs exposed, embers and smoke rising from it. Sky: dark smoke with warm undersides.',
    GROUND + ', with dead grass tufts along the very bottom edge' + FAR + 'the cooling towers and twisted pipelines of a ruined power plant. '
    'Sky: a sickly olive-grey murk.',
    GROUND + ', with a bent rail track running into the mud at the very bottom edge' + FAR + 'a ruined rail yard with overturned armoured '
    'train cars and signal gantries. Sky: drifting ash, cold grey.',
    GROUND + ', with a line of barbed-wire stakes along the very bottom edge' + FAR + 'a dead forest of charred tree trunks. '
    'Sky: cold dawn-grey light.',
    GROUND + ', cratered along the very bottom edge' + FAR + 'the land beyond dips toward a giant crater, thick smoke columns rising out of it. '
    'Sky: darkening toward the right to bruised purple-grey clouds.',
    # 13: boss wave 20
    GROUND + ', cratered along the very bottom edge' + FAR + 'the vast smouldering wreck of a colossal war machine slumped at the rim of '
    'a giant crater. Sky: bruised purple-grey clouds above the wreck.',
    # 14-19
    GROUND + ', with warm orange light reflecting in the puddles' + FAR + 'a burning refinery with tall flare stacks pouring black smoke. '
    'Sky: black smoke lit orange from below, fading back to grey toward the right.',
    GROUND + ', frosted with pale ash' + FAR + 'shattered radio masts and a toppled array of satellite dishes. Sky: cold teal fog.',
    GROUND + ', with collapsed trench lines and timber revetments only along the very bottom edge' + FAR + 'a row of bent electricity pylons '
    'with sagging cables. Sky: cold teal fog lifting to overcast grey.',
    GROUND + ', with debris along the very bottom edge' + FAR + 'the jagged skyline of a ruined megacity. Sky: dark, smoky night-grey.',
    GROUND + ', with broken concrete slabs along the very bottom edge' + FAR + 'more broken skyscrapers of the ruined megacity, pale '
    'searchlight beams sweeping through the smoke. Sky: dark, smoky night-grey.',
    GROUND + ', lit faintly red' + FAR + 'the ruins thin out; a red fire glow rises behind the horizon. '
    'Sky: heavy storm smoke gathering toward the right.',
    # 20: boss wave 30
    GROUND + ', lit red by distant fires' + FAR + 'a towering dark enemy citadel of black steel spires, lit from below by fires. '
    'Sky: heavy storm smoke with lightning flickering inside it.',
    # 21: past wave 30's right edge
    GROUND + ', lit red by distant fires' + FAR + 'the far flank of the black steel citadel, its walls and lower spires, fires along its base. '
    'Sky: heavy storm smoke with lightning flickering inside it.',
]

PROMPT = ('The LEFT PART of this 16:9 picture (about five eighths of its width) is a finished oil painting: a side-scrolling game backdrop '
          'of a ruined no-man\'s-land battlefield, seen side-on from ground level. The RIGHT PART is solid pure chroma green (#00FF00): '
          'a blank area for you to paint. Replace ALL of the green with the continuation of the painting, exactly as if the camera had '
          'panned to the right along the same battlefield: one continuous landscape, no seam, no border, no frame, no change of light where '
          'the painting meets the new part. Do not change the painted left part. Keep the horizon and the far edge of the ground at exactly '
          'the same height as in the painted part, with the same eye level and perspective. '
          'What the green area should become: {bit} '
          'Use the same palette and light as the painted part where they meet. Match its brushwork exactly: the same loose, thick, rough '
          'strokes and the same low level of detail and softness; the new part must not look sharper, cleaner, more detailed or more '
          'realistic than the painted part. ' + STYLE +
          'No people, no soldiers, no robots or creatures in the foreground. No trace of the chroma green may remain. '
          'No text, no letters, no numbers, no logos, no watermark, no signature.')


def env(path, key):
    for line in pathlib.Path(path).expanduser().read_text().splitlines():
        if line.startswith(key + '='):
            return line.split('=', 1)[1].strip().strip('"\'')
    raise SystemExit(f'{key} not found in {path}')


def png_b64(im):
    b = io.BytesIO(); im.save(b, 'PNG'); return base64.b64encode(b.getvalue()).decode()


def ask(canvas, prompt, key):
    body = {'model': MODEL, 'modalities': ['image', 'text'], 'image_config': {'aspect_ratio': '16:9'},
            'messages': [{'role': 'user', 'content': [
                {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + png_b64(canvas)}},
                {'type': 'text', 'text': prompt}]}]}
    for attempt in range(4):
        try:
            r = requests.post('https://openrouter.ai/api/v1/chat/completions', headers={'Authorization': f'Bearer {key}'}, json=body, timeout=300)
            j = r.json()
            imgs = ((j.get('choices') or [{}])[0].get('message') or {}).get('images') or []
            if imgs:
                cost = (j.get('usage') or {}).get('cost')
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


def stitch(pieces):
    strip = np.asarray(Image.open(ROOT / 'art' / 'field.webp').convert('RGB').resize((W, H)), np.float32)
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
    im.save(OUT, 'WEBP', quality=86, method=6)
    OUT.with_suffix('.json').write_text(json.dumps({'screen': [W, H], 'add': ADD, 'ctx': CTX, 'width': im.width, 'pieces': len(pieces)}) + '\n')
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
    if '--stitch' in a:
        stitch(pieces); return
    key = env('~/.openclaw/.env', 'OPENROUTER_GEMINI4')
    strip = stitch(pieces)
    for n in range(len(pieces) + 1, steps + 1):
        ctx = strip.crop((strip.width - CTX, 0, strip.width, H))
        canvas = Image.new('RGB', (W, H), GREEN); canvas.paste(ctx, (0, 0))
        canvas.save(SRC / f'{n:02d}-in.png')       # exactly what the model is given
        bit = GREEN_BITS[(n - 1) % len(GREEN_BITS)]
        print(f'step {n}: {bit[len(GROUND):].split(FAR)[-1][:90]}...', flush=True)
        for tries in range(3):
            raw, cost = ask(canvas, PROMPT.format(bit=bit), key)
            left = chroma_left(raw)
            if left < 0.001: break
            print(f'  {left:.2%} of the new half is still chroma green; asking again', flush=True)
        else:
            raise SystemExit('green left after 3 tries')
        raw.save(SRC / f'{n:02d}.png')
        g, rep = piece(raw, ctx)
        Image.fromarray(g.round().astype(np.uint8)).save(SRC / f'{n:02d}-fit.png')
        print(f'  model {raw.size[0]}x{raw.size[1]}, shift {rep["dx"]},{rep["dy"]}, context error {rep["err"]} (0-255), cost {cost}', flush=True)
        pieces.append(SRC / f'{n:02d}-fit.png')
        strip = stitch(pieces)


if __name__ == '__main__':
    main()
