# GDD to PDF: python3 tools/gdd-pdf.py docs/gdd.md out.html, then
# google-chrome --headless=new --no-pdf-header-footer --print-to-pdf=out.pdf file://$PWD/out.html
# [[LOOP_DIAGRAM]] in the markdown becomes the turn-loop diagram.
import markdown,sys,pathlib,re
src=pathlib.Path(sys.argv[1]).read_text()
out=pathlib.Path(sys.argv[2])
W,H=150,56; rowA,rowB=110,214; c=[99,286,473,660]
def box(cx,cy,main,title,note):
    fill='fill="#2f6fb3" fill-opacity="0.12" stroke="#2f6fb3" stroke-width="2"' if main else 'fill="none" stroke="#8a8f98" stroke-width="1.25"'
    return (f'<rect x="{cx-W/2}" y="{cy-H/2}" width="{W}" height="{H}" rx="8" {fill}/>'
            f'<text x="{cx}" y="{cy-4}" text-anchor="middle" font-weight="600" fill="#1d2129">{title}</text>'
            f'<text x="{cx}" y="{cy+14}" text-anchor="middle" font-size="11.5" fill="#5b6270">{note}</text>')
svg=(f'<svg viewBox="0 0 760 266" role="img" aria-label="Every wave runs five steps, and only the spin creates units" font-size="13" font-family="inherit" style="width:100%;max-width:640px;display:block;margin:6px auto">'
 '<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#8a8f98"/></marker></defs>'
 '<text x="24" y="34" font-size="15" font-weight="600" fill="#1d2129">Every wave runs five steps, and only the spin creates units</text>'
 '<g fill="none" stroke="#8a8f98" stroke-width="1.25">'
 f'<path d="M{c[0]+W/2} {rowA}H{c[1]-W/2}" marker-end="url(#arr)"/><path d="M{c[1]+W/2} {rowA}H{c[2]-W/2}" marker-end="url(#arr)"/>'
 f'<path d="M{c[2]+W/2} {rowA}H{c[3]-W/2}" marker-end="url(#arr)"/><path d="M{c[3]} {rowA+H/2}V{rowB-H/2}" marker-end="url(#arr)"/>'
 f'<path d="M{c[3]-W/2} {rowB}H{c[0]}V{rowA+H/2}" marker-end="url(#arr)"/></g>'
 +box(c[0],rowA,True,'1. Spin','up to 6, pin, nudge, blast')
 +box(c[1],rowA,False,'2. Manage','absorb, shop, cores')
 +box(c[2],rowA,False,'3. Deploy','place the army')
 +box(c[3],rowA,False,'4. Battle','automatic fight')
 +box(c[3],rowB,False,'5. Reward','credits, core cache')
 +f'<text x="{c[3]-10}" y="{rowA+56}" text-anchor="end" font-size="11.5" fill="#5b6270">wave won</text>'
 +f'<text x="{(c[0]+c[3]-W/2)/2}" y="{rowB-8}" text-anchor="middle" font-size="11.5" fill="#5b6270">next wave: +25 energy, the army returns at full HP</text></svg>')
src=src.replace('[[LOOP_DIAGRAM]]','<div class="fig">'+svg+'<div class="cap">Turn loop · 5 steps</div></div>')
html=re.sub(r'\b(\d{1,2}) (Dec|Nov)\b',lambda m:m.group(1)+'\u00a0'+m.group(2),markdown.markdown(src,extensions=['tables']))
css='''
@page{size:letter;margin:16mm 14mm 16mm 14mm}
body{font-family:"Inter","Segoe UI","Helvetica Neue",Arial,sans-serif;color:#1d2129;font-size:10.5pt;line-height:1.45}
h1{font-size:22pt;margin:0 0 4px;letter-spacing:-.01em}
h1+p{color:#5b6270;margin-top:0}
h2{font-size:15pt;margin:22px 0 6px;padding-bottom:4px;border-bottom:2px solid #2f6fb3;break-after:avoid}
h2:not(:first-of-type){break-before:page}
h3{font-size:12pt;margin:16px 0 4px;color:#2f4d73;break-after:avoid}
p{margin:6px 0}
em{color:#5b6270}
table{border-collapse:collapse;width:100%;margin:8px 0 10px;font-size:8.8pt;line-height:1.35}
th{background:#eef2f7;text-align:left;font-weight:600}
th,td{border:1px solid #cfd5de;padding:3px 6px;vertical-align:top}
tr{break-inside:avoid}
ol,ul{margin:6px 0 6px 20px;padding:0}
li{margin:2px 0}
a{color:#2f6fb3;text-decoration:none}
.fig{break-inside:avoid;margin:8px 0}
.cap{text-align:center;font-size:8.5pt;color:#5b6270}
'''
out.write_text(f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>degenWars — Game Design Document</title><style>{css}</style></head><body>{html}</body></html>')
