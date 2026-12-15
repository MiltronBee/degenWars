#!/usr/bin/env python3
"""
Owner review of a troop's evolution concepts, before any Meshy model (owner, 2026-12-15: "quiero verlos antes de que te
pongas a usar meshy"): one labelled image per grade (1★ base, then each 2★ class and its 3★ form) for WhatsApp, and a
page at share/evoluciones-<troop>/ (https://sol-pkmn.fun/degenwars/share/evoluciones-<troop>/).

    python3 tools/evo-review.py grunt

Reads   tools/evo-review.json   {troop: {type, title, intro, grades: [{g, name, base, colour, note, forms: [[2★, 3★], [2★, 3★]]}]}}
        a form: {v: concept variant, n: name, clan, d: one line, hab: its ability (optional)}; a grade: imprint {n, d} (optional)
        images art/concepts/<type>/<type>-<v>.webp
Writes  share/evoluciones-<troop>/<v>.webp, <troop>-<grade>.jpg (the WhatsApp images), index.html
"""
import html, json, pathlib, shutil, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
CLAN = {'gang': ('Scrapper Gang', '#e0503c'), 'bastion': ('Iron Bastion', '#e3b23c'), 'signal': ('Signal Corps', '#5cc0e8'),
        'reclaim': ('Reclaimers', '#9bd36a'), 'foundry': ('Foundry', '#b9c6d8'), 'blackbox': ('Black Box', '#b78cff')}


def wrap(d, text, font, w):
    out, line = [], ''
    for word in text.split():
        t = (line + ' ' + word).strip()
        if d.textlength(t, font=font) <= w: line = t
        else: out.append(line); line = word
    return out + [line]


def card(src, name, stars, clan, line, W=360, H=470):
    im = Image.open(src).convert('RGB'); im.thumbnail((W, H)); c = Image.new('RGB', (W, H + 150), (33, 26, 19))
    c.paste(im, ((W - im.width) // 2, 0)); d = ImageDraw.Draw(c)
    f1, f2, f3 = ImageFont.truetype(BOLD, 24), ImageFont.truetype(FONT, 17), ImageFont.truetype(FONT, 16)
    d.text((14, H + 10), name, font=f1, fill=(236, 223, 198)); d.text((14 + d.textlength(name, font=f1) + 10, H + 14), '★' * stars, font=f2, fill=(224, 176, 74))
    y = H + 44
    if clan:
        n, col = CLAN[clan]; d.text((14, y), n.upper(), font=f3, fill=col); y += 24
    for l in wrap(d, line, f3, W - 28)[:3]:
        d.text((14, y), l, font=f3, fill=(168, 151, 122)); y += 21
    return c


def main():
    troop = sys.argv[1]; spec = json.loads((ROOT / 'tools/evo-review.json').read_text())[troop]; t = spec['type']
    out = ROOT / 'share' / f'evoluciones-{troop}'; out.mkdir(parents=True, exist_ok=True)
    src = lambda v: ROOT / 'art/concepts' / t / f'{t}-{v}.webp'
    sections = []
    for G in spec['grades']:
        base = G['base']; L = lambda f: f.get('hab') or f['d']; cards = [card(src(base['v']), base['n'], 1, None, L(base))]
        for a, b in G['forms']:
            cards += [card(src(a['v']), a['n'], 2, a['clan'], L(a)), card(src(b['v']), b['n'], 3, b['clan'], L(b))]
        W = sum(c.width for c in cards) + 16 * (len(cards) + 1); H = cards[0].height + 90
        sheet = Image.new('RGB', (W, H), (20, 17, 13)); d = ImageDraw.Draw(sheet)
        d.text((16, 18), f"{spec['title']} · {G['name']}", font=ImageFont.truetype(BOLD, 34), fill=tuple(int(G['colour'][i:i + 2], 16) for i in (1, 3, 5)))
        d.text((16 + d.textlength(f"{spec['title']} · {G['name']}", font=ImageFont.truetype(BOLD, 34)) + 18, 30), G.get('note', ''), font=ImageFont.truetype(FONT, 18), fill=(168, 151, 122))
        x = 16
        for k, c in enumerate(cards):
            sheet.paste(c, (x, 74)); x += c.width + 16
            if k in (2,):   # between the two branches
                d.line([(x - 8, 90), (x - 8, H - 16)], fill=(77, 60, 41), width=2)
        name = f"{troop}-{G['g']}.jpg"; sheet.save(out / name, quality=86)
        figs = []
        for f, stars in [(base, 1)] + [(x, s) for pair in G['forms'] for x, s in zip(pair, (2, 3))]:
            Image.open(src(f['v'])).convert('RGB').save(out / f"{f['v']}.webp", 'WEBP', quality=84)
            cl = CLAN.get(f.get('clan')) if f.get('clan') else None
            figs.append(f"<figure><a href=\"{f['v']}.webp\"><img src=\"{f['v']}.webp\" alt=\"{html.escape(f['n'])}\" loading=\"lazy\"></a><figcaption>"
                        f"<h3>{html.escape(f['n'])} <span class=\"st\">{'★' * stars}</span></h3>"
                        + (f"<span class=\"tag\" style=\"color:{cl[1]}\">{cl[0]}</span>" if cl else '')
                        + f"<p>{html.escape(f['d'])}</p>"
                        + (f"<p class=\"hab{' none' if stars == 1 else ''}\"><b>{'Habilidad' if stars == 2 else 'Firma 3★' if stars == 3 else 'Habilidad'}:</b> {html.escape(f['hab'])}</p>" if f.get('hab') else '')
                        + "</figcaption></figure>")
        sections.append(f"<section><h2 style=\"color:{G['colour']}\">{html.escape(G['name'])} <small>{html.escape(G.get('note', ''))}</small></h2>"
                        + (f"<p class=\"imp\"><b>Imprint de esta rareza</b> (lo que da al ser absorbido): <b class=\"in\">{html.escape(G['imprint']['n'])}</b>: {html.escape(G['imprint']['d'])}</p>" if G.get('imprint') else '')
                        + f"<div class=\"row\">{''.join(figs)}</div><p class=\"dl\"><a href=\"{name}\">imagen completa de {html.escape(G['name'])}</a></p></section>")
    page = f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>{html.escape(spec['title'])}: evoluciones por rareza</title><style>
:root{{color-scheme:dark}}body{{margin:0;background:#14110d;color:#ecdfc6;font:16px/1.5 system-ui,'Segoe UI',sans-serif;padding:24px 16px 40px}}
main{{max-width:1500px;margin:0 auto;display:flex;flex-direction:column;gap:30px}}h1{{margin:0;font-size:28px}}header p{{color:#a8977a;max-width:80ch;margin:6px 0 0}}
h2{{margin:0 0 10px;font-size:22px}}h2 small{{font-size:14px;color:#a8977a;font-weight:400;margin-left:8px}}
.row{{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px}}
figure{{margin:0;background:#211a13;border:1px solid #4d3c29;border-radius:10px;overflow:hidden}}figure img{{display:block;width:100%;height:auto;background:#c8c6c0}}
figcaption{{padding:10px 12px 12px}}h3{{margin:0;font-size:17px}}.st{{color:#e0b04a;font-size:14px}}.tag{{font-size:12px;letter-spacing:.12em;text-transform:uppercase}}
figcaption p{{margin:4px 0 0;color:#a8977a;font-size:14px}}
figcaption p.hab{{margin-top:8px;color:#ecdfc6;background:#2c2318;border-left:3px solid #e0b04a;padding:6px 8px;border-radius:4px}}figcaption p.hab.none{{border-left-color:#5a4a36;color:#a8977a}}
.imp{{margin:0 0 10px;color:#a8977a;font-size:14px}}.imp .in{{color:#ff9dd9}}.dl{{margin:8px 0 0;font-size:14px}}.dl a{{color:#d9a441}}
@media(max-width:900px){{.row{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}
</style></head><body><main><header><h1>{html.escape(spec['title'])}: evoluciones por rareza</h1><p>{html.escape(spec['intro'])}</p></header>
{''.join(sections)}</main></body></html>"""
    (out / 'index.html').write_text(page)
    print('wrote', out, [f"{troop}-{G['g']}.jpg" for G in spec['grades']])


if __name__ == '__main__':
    main()
