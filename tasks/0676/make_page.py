"""Task 0676: write the pick page ``tasks/0676_page/`` (index.html + img/) from the renders.

    python3 tasks/0676/make_page.py <scratch folder with survey/, proto/, out/ and the *.jsonl results>

The renders themselves are not committed (only JPEG copies in the page's img/). Pictures: the survey at 960 × 540
(Final's settings, samples capped at 64), the before / after pairs at 1280 × 720 (Final's settings, samples capped at
128), the default import at the real Final (512 samples) at 2560 × 1440 with 100 % crops.
"""
from __future__ import annotations

import html
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import findings as F  # noqa: E402

PAGE = os.path.join(os.path.dirname(HERE), "0676_page")
IMG = os.path.join(PAGE, "img")
SRC = sys.argv[1] if len(sys.argv) > 1 else "."


def res(name):
    out = {}
    p = os.path.join(SRC, name)
    if os.path.exists(p):
        for line in open(p):
            d = json.loads(line)
            out[d["label"]] = d
    return out


SURVEY = res("survey.jsonl")
PROTO = res("proto.jsonl")
HERO = res("hero.jsonl")


def jpg(src, name, crop="", width=0, q=80):
    os.makedirs(IMG, exist_ok=True)
    dst = os.path.join(IMG, name)
    if not os.path.exists(src):
        return ""
    args = ["convert", src]
    if crop:
        args += ["-crop", crop, "+repage"]
    if width:
        args += ["-resize", f"{width}x"]
    args += ["-strip", "-quality", str(q), dst]
    if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
        subprocess.run(args, check=True)
    return "img/" + name


def esc(s):
    return html.escape(str(s), quote=True)


def fig(src, cap):
    if not src:
        return f'<figure class="missing">{esc(cap)} – not rendered</figure>'
    return (f'<figure><a href="{src}" class="zoom"><img src="{src}" alt="{esc(cap)}" loading="lazy"></a>'
            f'<figcaption>{esc(cap)}</figcaption></figure>')


def radios(name, options, star):
    out = [f'<div class="pick" data-name="{esc(name)}">']
    for value, label in options:
        st = " ★" if value == star else ""
        chk = " checked" if value == star else ""
        out.append(f'<label><input type="radio" name="{esc(name)}" value="{esc(value)}"{chk}> {esc(label)}{st}</label>')
    out.append("</div>")
    return "".join(out)


def secs(d):
    return f"{d['seconds']:.0f} s" if d else "–"


# the before / after pairs on the page: (fix code, scene label, before label, after label, words)
PAIRS = [
    ("V", "Default import (white, Soft studio)", "A_before", "A_view_neutral"),
    ("V", "Mill set (Product studio)", "T_before", "T_view_neutral"),
    ("V", "Factory hall set", "D_before", "D_view_neutral"),
    ("V", "Vessel deck set (sun)", "V_before", "V_view_neutral"),
    ("L", "Default import", "A_before", "A_light_product"),
    ("E", "Default import – 1 mm", "A_before", "A_edges"),
    ("E", "Default import – 3 mm", "A_before", "A_edges3"),
    ("E", "Mill set – 1 mm", "T_before", "T_edges"),
    ("E", "Mill set – 3 mm", "T_before", "T_edges3"),
    ("X", "Sky, one click", "C_before", "C_sky_exposure"),
    ("M", "Mill set", "T_before", "T_metal_greys"),
    ("D", "Default import", "A_before", "A_blur_little"),
    ("D", "Mill set", "T_before", "T_blur_little"),
]
ALL = [
    ("Default import – V + L + E (3 mm)", "A_before", "A_view_neutral+light_product+edges3"),
    ("Factory hall set – V + E (3 mm)", "D_before", "D_view_neutral+edges3"),
    ("Sky, one click – V + X + E (1 mm)", "C_before", "C_view_neutral+sky_exposure+edges"),
    ("Mill set – V + E (1 mm) + M (M is a question, not ★)", "T_before", "T_view_neutral+edges+metal_greys"),
]
STARS = {"V": "take", "L": "take", "E": "take", "X": "take", "M": "later", "D": "no"}
CROP_A = "760x430+900+330"          # a 100 % crop of the 1280 pictures: the cylinder and the trolley


def pair_html(b, a, cap):
    db, da = PROTO.get(b), PROTO.get(a)
    ratio = f" – {da['seconds'] / db['seconds']:.2f} × the time" if db and da else ""
    pb = jpg(os.path.join(SRC, "proto", b + ".png"), b + ".jpg")
    pa = jpg(os.path.join(SRC, "proto", a + ".png"), a + ".jpg")
    cb = jpg(os.path.join(SRC, "proto", b + ".png"), b + "_crop.jpg", crop=CROP_A)
    ca = jpg(os.path.join(SRC, "proto", a + ".png"), a + "_crop.jpg", crop=CROP_A)
    return (f'<h4>{esc(cap)}</h4><div class="row">{fig(pb, "Before – " + secs(db))}{fig(pa, "After – " + secs(da) + ratio)}'
            f'</div><div class="row">{fig(cb, "Before, 100 % crop")}{fig(ca, "After, 100 % crop")}</div>')


def page():
    h = [HEAD]
    # ---- 0 · the real Final at 2560
    h.append('<h2 id="final">1 · What a new import gives today – Final, 2560 × 1440</h2>')
    h.append('<p class="note">The test crane imported, nothing else touched: white background, the app\'s own camera, '
             'Final (512 samples, noise threshold 0.01, denoised). <b>23.7 min on the web machine\'s 4 cores</b> '
             '(no graphics card). Click for full size.</p>')
    full = os.path.join(SRC, "out", "crane_default_qhd_final.png")
    after_full = os.path.join(SRC, "out", "crane_all_qhd_final.png")
    hb, ha = HERO.get("hero_before"), HERO.get("hero_after")
    h.append('<div class="row">' + fig(jpg(full, "hero_before.jpg", q=85), "Today – 1420 s") +
             (fig(jpg(after_full, "hero_after.jpg", q=85), "With fixes V + L + E (3 mm) – " + secs(ha) +
                  (f" ({ha['seconds'] / 1420:.2f} ×)" if ha else "")) if os.path.exists(after_full) else "") +
             '</div>')
    h.append('<div class="row">' + fig(jpg(full, "hero_before_crop1.jpg", crop="1280x720+1000+330", q=88),
                                       "Today, 100 % crop: the cylinder and the trolley") +
             (fig(jpg(after_full, "hero_after_crop1.jpg", crop="1280x720+1000+330", q=88),
                  "With the fixes, 100 % crop") if os.path.exists(after_full) else "") + '</div>')
    h.append('<div class="row">' + fig(jpg(full, "hero_before_crop2.jpg", crop="1280x720+120+700", q=88),
                                       "Today, 100 % crop: the base's edge and the floor") +
             (fig(jpg(after_full, "hero_after_crop2.jpg", crop="1280x720+120+700", q=88),
                  "With the fixes, 100 % crop") if os.path.exists(after_full) else "") + '</div>')
    # ---- 2 · backgrounds
    h.append('<h2 id="bg">2 · Every ready-made background and look – defaults only</h2>')
    h.append('<p class="note">The test crane, one click on the background (or the look), the import\'s own camera. '
             '960 × 540, Final\'s settings with the samples capped at 64 (the survey – a full Final takes 24 min and '
             'more per picture here). The times compare pictures with each other only.</p>')
    for code, title, pics, faults, sure, cause, fixes in F.BACKGROUNDS:
        h.append(f'<section><h3>{esc(title)} <small>({code})</small></h3><div class="row">')
        for p in pics:
            h.append(fig(jpg(os.path.join(SRC, "survey", p + ".png"), p + ".jpg"), secs(SURVEY.get(p))))
        h.append('<div><ul>' + "".join(f"<li>{esc(f)}</li>" for f in faults) + '</ul>'
                 f'<p class="small"><b>How sure:</b> {esc(sure)} · <b>Cause:</b> {esc(cause)} · <b>Fixes:</b> '
                 f'{esc(fixes)}</p></div></div></section>')
    # ---- 3 · tour sets
    h.append('<h2 id="tour">3 · Every test-tour set\'s start view</h2>')
    h.append('<p class="note">The 71 sets as the tour builds them (their own looks and backgrounds), same survey '
             'settings. Grouped where they look alike.</p>')
    for code, title, pics, faults, sure, cause, fixes in F.TOUR:
        h.append(f'<section><h3>{esc(title)} <small>({len(pics)} sets)</small></h3><ul>'
                 + "".join(f"<li>{esc(f)}</li>" for f in faults) + '</ul>'
                 f'<p class="small"><b>How sure:</b> {esc(sure)} · <b>Cause:</b> {esc(cause)} · <b>Fixes:</b> '
                 f'{esc(fixes)}</p><div class="grid">')
        for p in pics:
            h.append(fig(jpg(os.path.join(SRC, "survey", p + ".png"), p + ".jpg", width=480, q=72),
                         p[4:] + " – " + secs(SURVEY.get(p))))
        h.append('</div></section>')
    # ---- 4 · fixes
    h.append('<h2 id="fixes">4 · The fixes, ranked – before and after</h2>')
    h.append('<p class="note">Prototypes in <code>tasks/0676/fixes.py</code>, applied to the scene the app made '
             '(nothing in the app changed). 1280 × 720, Final\'s settings with the samples capped at 128, the same '
             'camera before and after. The same picture rendered twice took 130 / 113 s (crane) and 137 / 121 s (mill '
             'set) with identical pixels, so a time ratio within about ±0.13 means the same time. '
             'Pick per fix; ★ = my recommendation (already ticked).</p>')
    for i, (code, title, what, cost, where, lane) in enumerate(F.FIXES, 1):
        h.append(f'<section class="fixbox" id="fix-{code}"><h3>{i} · {code} · {esc(title)}</h3><p>{esc(what)}</p>'
                 f'<p class="small"><b>Cost:</b> {esc(cost)} · <b>Where:</b> {esc(where)} · <b>Lane:</b> {esc(lane)}</p>')
        for c, cap, b, a in PAIRS:
            if c == code:
                h.append(pair_html(b, a, cap))
        h.append(radios(f"fix_{code}", [("take", "Take it"), ("later", "Later"), ("no", "No")], STARS[code]))
        h.append('</section>')
    h.append('<section class="fixbox" id="all"><h3>All of the ★ fixes together</h3>')
    for cap, b, a in ALL:
        h.append(pair_html(b, a, cap))
    h.append('</section>')
    h.append(QUESTIONS)
    h.append(TAIL)
    return "\n".join(h)


QUESTIONS = """<h2 id="questions">5 · Choices for you</h2>
<section><h3>Q1 · The colour pipeline (fix V) – for new projects only, or for every project at its next render?</h3>
<p>Fix V changes how every picture turns light into colour. Old projects would render a little more saturated the next
time. ★ New projects only: CLAUDE.md says a project never changes its look by itself.</p>
""" + radios("q1", [("new", "New projects only"), ("all", "Every project"), ("switch", "A switch in Settings, new = on")],
             "new") + """</section>
<section><h3>Q2 · Do your grey CAD colours mean bare metal (fix M)?</h3>
<p>In Inventor a part with a steel or aluminium material shows a grey; today the app paints that grey on. On the test
mills this turns the table and the workpiece into plastic. Only your own models can tell how often a grey in your
files is really paint. ★ Ask on one of your own models first (a check task with numbers, no pictures of it here).</p>
""" + radios("q2", [("check", "Check it on one of my models first"), ("metal", "Yes – greys are metal"),
                    ("paint", "No – greys are paint")], "check") + """</section>
<section><h3>Q3 · Rounded edges (fix E) – in every picture, or a switch?</h3>
<p>It costs render time (see fix E). ★ On for Final and Best, off for Draft and Preview (where speed matters).</p>
""" + radios("q3", [("final", "Final and Best only"), ("always", "Always"), ("switch", "A switch in Looks")],
             "final") + """</section>
<section><h3>Q4 · The other faults belong to running or planned tasks – add them to their briefs as notes?</h3>
<p>Sky / 360° ground and the hull (0638), the sea foam (0646 / 0578), the workshop outside in the white void (0639,
0621f), the glowing seabed in the cut-away (Sea lane), the hall light (0570 F1, left out at 1.8 ×). ★ Yes.</p>
""" + radios("q4", [("yes", "Yes, as notes"), ("no", "No")], "yes") + """</section>
"""

HEAD = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>0676 · Looks with no set-up – pick page</title>
<style>
:root{color-scheme:light}html,body{background:#fff}
body{font:16px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;color:#1d232a;margin:0;padding:0 16px 120px}
main{max-width:1240px;margin:0 auto}
h1{font-size:26px;margin:24px 0 4px}h2{margin-top:40px;border-bottom:2px solid #e2e6ea;padding-bottom:4px}
h3 small{font-weight:400;color:#6a737d}h4{margin:14px 0 4px}
.note,.small{color:#4b545c;font-size:14px}
.row{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:8px}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
figure{margin:0}figure img{width:100%;height:auto;display:block;border:1px solid #d8dde2;border-radius:4px}
figcaption{font-size:13px;color:#4b545c;margin-top:2px}
section{padding:6px 0 14px;border-bottom:1px solid #eef0f2}
.pick{display:flex;flex-wrap:wrap;gap:6px 14px;background:#f5f7f9;border:1px solid #e2e6ea;border-radius:6px;
padding:8px 10px;margin:8px 0}.pick label{white-space:nowrap}
#bar{position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:2px solid #0b6bcb;padding:8px 12px;
display:flex;gap:10px;align-items:center}
#bar code{flex:1;font-size:13px;overflow:auto;white-space:nowrap;background:#f5f7f9;padding:6px;border-radius:4px}
#bar button{font:inherit;padding:6px 14px;background:#0b6bcb;color:#fff;border:0;border-radius:4px;cursor:pointer}
#zoom{position:fixed;inset:0;background:rgba(255,255,255,.97);display:none;overflow:auto;z-index:9;cursor:zoom-out}
#zoom img{display:block;margin:0 auto;max-width:none}.missing{color:#a33}
@media (max-width:800px){.row{grid-template-columns:1fr}.grid{grid-template-columns:1fr 1fr}.pick label{white-space:normal}
body{padding:0 10px 140px}#bar{flex-wrap:wrap}}
</style></head><body><main>
<h1>0676 · Looks with no set-up – pick page</h1>
<p>Your standard: a sales person imports a model and the first Final picture already looks real. Every ready-made
background and every test-tour set rendered with the defaults only, judged against what a photo of such a scene shows,
and six fixes tried. Pick per fix and answer the four questions; ★ is my recommendation (already ticked). The bar at
the bottom copies your picks for the lead chat.</p>
<p class="note">Measured on the web machine: 4 cores, no graphics card, Cycles on the processor, Blender 5.2.3. Your
RTX 3090 is many times faster – the times only compare pictures with each other. All models are the app's invented
test models.</p>
<p><a href="#final">1 · Final at 2560</a> · <a href="#bg">2 · Backgrounds</a> · <a href="#tour">3 · Tour sets</a> ·
<a href="#fixes">4 · Fixes</a> · <a href="#questions">5 · Questions</a></p>
"""

TAIL = """<div id="zoom"><img alt=""></div>
<div id="bar"><code id="pickline"></code><button id="copy" type="button">Copy</button></div>
</main><script>
const line=document.getElementById('pickline');
function upd(){const parts=[];document.querySelectorAll('.pick').forEach(p=>{const n=p.dataset.name;
const c=p.querySelector('input:checked');parts.push(n+'='+(c?c.value:'-'));});line.textContent='0676 picks: '+parts.join(' ');}
document.addEventListener('change',upd);upd();
document.getElementById('copy').onclick=async()=>{const t=line.textContent;try{await navigator.clipboard.writeText(t);}
catch(e){const r=document.createRange();r.selectNode(line);getSelection().removeAllRanges();getSelection().addRange(r);
document.execCommand('copy');}document.getElementById('copy').textContent='Copied';
setTimeout(()=>document.getElementById('copy').textContent='Copy',1500);};
const z=document.getElementById('zoom');document.querySelectorAll('a.zoom').forEach(a=>a.onclick=e=>{e.preventDefault();
z.querySelector('img').src=a.getAttribute('href');z.style.display='block';});z.onclick=()=>z.style.display='none';
</script></body></html>
"""

if __name__ == "__main__":
    os.makedirs(PAGE, exist_ok=True)
    with open(os.path.join(PAGE, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page())
    print("wrote", os.path.join(PAGE, "index.html"))
