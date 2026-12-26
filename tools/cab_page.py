"""The page on which the owner judges the first two cabs (task 0883b): tasks/0883_page/b/index.html with its pictures. Called by ``cab_sheet.py page``.

``pictures(out, only)`` renders what is missing, one Blender per call of ``cab_sheet.py shots``; ``drawings`` = the cuts; ``page`` writes the text."""
import html
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STEP = 960
PAPER = "https://stpi.it.volvo.com/STPIFiles/Volvo/"
SCANIA = "https://www.scania.com/content/dam/"
CABS = {
    "long_round": dict(n=1, title="Long distance, round nose", sizes=["high", "sleeper", "extra_high"], main="extra_high", photo="photo",
        real=[("Volvo FH Aero, drawing with sizes", PAPER + "FactSheet/FH-AXHSL_Eng_03_339811898.pdf"), ("Volvo FH 4x2, model sheet with pictures", PAPER + "ModelRange/fh42t3a_gbr_eng.pdf"),
              ("Scania S and its cab sizes", SCANIA + "scanianoe/market/au/experience-scania/spec-sheets/Tailored-for-perfect-fit.pdf")],
        springs="on four air springs with a damper beside each, as such cabs have"),
    "site": dict(n=2, title="Building site", sizes=["day", "short_day", "sleeper_low"], main="day", photo="photo4",
        real=[("Volvo FMX day cab, drawing with sizes", PAPER + "FactSheet/FMX-DAY6_Eng_02_339811877.pdf"), ("Volvo FMX 6x4, model sheet with pictures", PAPER + "ModelRange/fmx64t3a_gbr_eng.pdf"),
              ("Scania XT, brochure with pictures", SCANIA + "group/press-and-media/exhibitions---events/bauma-2025/xt-trucks-brochure.pdf")],
        springs="on four steel coil springs with a damper beside each, as such cabs have"),
}
# (picture's name, arguments of ``cab_sheet.py shots``, the shot, the words under it); {main} = the size shown most
SHOTS = [
    ("grey", "--size {main} --grey", "corner", "The test of depth: one grey, low sun. The pieces must be told apart by their shadows alone"),
    ("grey_face", "--size {main} --grey", "face", "The same from close by"),
    ("grey_near", "--size {main} --grey --level near", "corner", "The same test at Normal (5 – 25 m)"),
    ("photo", "--size {main}", "{photo}", "From the corner and distance of the maker's picture"),
    ("corner", "--size {main}", "corner", "Front corner, at eye height"),
    ("front", "--size {main}", "front", "From the front"),
    ("side", "--size {main}", "side", "From the side"),
    ("rear", "--size {main}", "rear", "Rear corner"),
    ("door", "--size {main}", "door", "Close at the door"),
    ("lamp", "--size {main}", "lamp", "Close at the lamp"),
    ("under", "--size {main} --bare", "low", "From behind and below: the cab on its springs (tanks, boxes, side panels and the wheel house taken off)"),
    ("beside", "--size {main} --bare", "beside", "The gap between cab, frame and wheel house, from the side"),
    ("tilted", "--size {main} --pose tilt=1,hatch=1", "tilted", "The cab tilted forward, its front hatch open"),
    ("dusk", "--size {main} --dusk", "corner", "At dusk, lamps on"),
]
WHOLE = {"long_round": [("high", "axles=4x2", "4x2 tractor, high roof"), ("sleeper", "body=box", "Sleeper, box body"), ("extra_high", "axles=6x2", "6x2 tractor, extra high roof")],
         "site": [("day", "", "6x4 tipper, day cab"), ("sleeper_low", "axles=8x4", "8x4 tipper, sleeper"), ("short_day", "body=flat", "Flat bed, short day cab")]}
EDGES = (("corner", "Front corner"), ("hatch", "Hatch and grille"), ("door", "Door"))
FILM = ((25, "Traffic"), (60, "Traffic"), (70, "Traffic, further away"), (150, "Traffic, further away"))


def app_names():
    """What the app calls each cab size."""
    import bpy  # noqa: F401  (mathutils)
    from fresing_render.core import vehicles as V
    return {o.id: o.label for d in ("truck_long_round", "truck_site") for f in V.fields(V.new("truck", design=d)) if f.id == "cab" for o in f.options}


def jobs(kind):
    c = CABS[kind]
    out = {f"{kind}_{n}": (a.format(**c).split(), s.format(**c), w) for n, a, s, w in SHOTS}
    names = app_names()
    for s in c["sizes"]:
        out[f"{kind}_size_{s}"] = (["--size", s], "corner", "Cab: " + names.get({"sleeper_low": "sleeper"}.get(s, s), s))
    out[f"{kind}_doors_driver"] = (["--size", c["main"], "--with", "open_doors=door_fl"], "corner", "Doors: Driver's door open")
    for i, (s, w, t) in enumerate(WHOLE[kind]):
        out[f"{kind}_whole_{i + 1}"] = (["--size", s, *(["--choice", *w.split()] if w else [])], "whole", t)
    return out


def sheet(*a):
    subprocess.run([sys.executable, os.path.join(HERE, "cab_sheet.py"), *a], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def compared(kind, out):
    """The pictures that stand beside those from before part 2 (``*_before_*``: made once, with the cabs of that day): edges in grey and under a striped sky, and the size a film shows."""
    c = CABS[kind]
    if not os.path.exists(os.path.join(out, f"{kind}_edge_after_corner_grey.jpg")):
        tmp = os.path.join(out, "tmp_edge_" + kind)
        sheet("round", kind, "--size", c["main"], "--shots", ",".join(n for n, _t in EDGES), "--out", tmp, "--width", "420")
        for f in os.listdir(tmp):
            if f.endswith(("_grey.jpg", "_stripes.jpg")):
                n, look = f[:-4].split("_")[-2:]
                os.replace(os.path.join(tmp, f), os.path.join(out, f"{kind}_edge_after_{n}_{look}.jpg"))
            else:
                os.remove(os.path.join(tmp, f))
        os.rmdir(tmp)
    size = {"long_round": "high", "site": "day"}[kind]
    if not os.path.exists(os.path.join(out, f"{kind}_film_after_150.jpg")):
        sheet("film", kind, "--size", size, "--level", "light:25,light:60,distant:70,distant:150", "--out", out, "--samples", "24")
    if not os.path.exists(os.path.join(out, f"{kind}_film_near_by_70.jpg")):
        sheet("film", kind, "--size", size, "--level", "light:60,distant:70", "--out", out, "--samples", "24", "--wide")


def render(job, out, width=STEP, samples=64):
    name, kind, (more, shot, _w) = job
    tmp = os.path.join(out, "tmp_" + name)
    os.makedirs(tmp, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(HERE, "cab_sheet.py"), "shots", kind, *more, "--shots", shot, "--out", tmp, "--width", str(width), "--samples", str(samples)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    f, = os.listdir(tmp)
    os.replace(os.path.join(tmp, f), os.path.join(out, name + ".jpg"))
    os.rmdir(tmp)


def pictures(out, only=(), width=STEP, samples=64, at_once=3):
    """Renders every picture that is not there yet (``only`` = names that start so are made again)."""
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs(out, exist_ok=True)
    todo = [(n, k, j) for k in CABS for n, j in jobs(k).items() if (n.startswith(tuple(only)) if only else not os.path.exists(os.path.join(out, n + ".jpg")))]
    with ThreadPoolExecutor(at_once) as ex:
        for (n, _k, _j), _r in zip(todo, ex.map(lambda t: render(t, out, width, samples), todo)):
            print(n, flush=True)
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(lambda k: compared(k, out), CABS))
    return len(todo)


GROUPS = (("HATCH", "GRILLE", "CORNER VANE", "VANE"), ("BUMPER", "INTAKE", "HEAD LAMP", "FOG", "LOWER LIP", "SKID", "PLATE", "NUMBER", "TOW", "LAMP GUARD", "DAY LIGHT", "INDICATOR"), ("WINDSCREEN", "DOOR GLASS", "QUARTER", "COWL", "HEADER", "PILLAR", "SUN VISOR", "NAME"), ("COOLER", "FRONT WALL", "JOINT", "STEP", "WHEEL"))
INK = ("#2a78d6", "#c2571a", "#2f7d32", "#6b6f76", "#1d1f23")


def drawing(kind, parts, axis, at, x, y, scale=420):
    """A cut as an SVG: the lines where a plane meets the parts, coloured by the kind of piece. ``x`` and ``y`` = the window (from, to), metres."""
    from cab_measure import cut
    w, h = (x[1] - x[0]) * scale, (y[1] - y[0]) * scale
    out = [[] for _ in INK]
    for name, _m, seg in cut(parts, axis, at):
        k = next((i for i, g in enumerate(GROUPS) if name.startswith(g)), 4)
        s = seg[(seg[:, :, 0].max(1) > x[0]) & (seg[:, :, 0].min(1) < x[1]) & (seg[:, :, 1].max(1) > y[0]) & (seg[:, :, 1].min(1) < y[1])]
        out[k] += [f"M{(a[0] - x[0]) * scale:.1f} {(y[1] - a[1]) * scale:.1f}L{(b[0] - x[0]) * scale:.1f} {(y[1] - b[1]) * scale:.1f}" for a, b in s]
    p = "".join(f'<path d="{"".join(d)}" stroke="{c}"/>' for d, c in zip(out, INK) if d)
    bar = f'<path d="M12 {h - 12:.0f}h{.1 * scale:.0f}" stroke="#1d1f23" stroke-width="3"/><text x="12" y="{h - 18:.0f}" font-size="13" fill="#1d1f23">100 mm</text>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}"><rect width="100%" height="100%" fill="#fff"/><g fill="none" stroke-width="1.6" stroke-linecap="round">{p}</g>{bar}</svg>'


def drawings(out):
    """The front cut through its middle, seen from the side, and three cuts from above; the tables as ``measured.json``."""
    import cab_measure as M
    got = {}
    for kind in CABS:
        m = M.model(kind, M.SIZED[kind])
        z = (1.45, .88, 2.55) if kind == "long_round" else (1.42, .96, 2.30)
        with open(os.path.join(out, f"{kind}_cut_middle.svg"), "w") as f:
            f.write(drawing(kind, m.parts, 1, .02, (.95, 1.72), (.22, m.high + .02) if kind == "site" else (.22, 3.95), 300))
        for i, q in enumerate(z):
            with open(os.path.join(out, f"{kind}_cut_{i + 1}.svg"), "w") as f:
                f.write(drawing(kind, [turn(p) for p in m.parts], 2, q, (-.05, 1.32), (.75, 1.72)))
        got[kind] = [*M.tables(kind), z]
    with open(os.path.join(out, "measured.json"), "w") as f:
        json.dump(got, f, indent=0)
    return got


def turn(p):
    """A part with x and y changed over: a cut from above is then drawn with the front upwards."""
    from copy import copy
    q = copy(p)
    q.V = p.V[:, [1, 0, 2]]
    return q


CSS = """:root{color-scheme:light dark;--bg:light-dark(#fff,#12171c);--ink:light-dark(#252e36,#e9edf0);--soft:light-dark(#55606a,#a9b4bd);--line:light-dark(#ccd3d9,#36424c);--green:light-dark(#2f6a1b,#7ed65b);--fill:light-dark(#e8f4e2,#1d3117);--deep:#1a2027}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 "IBM Plex Sans",system-ui,"Segoe UI",Arial,sans-serif;padding-bottom:170px}
.band{padding:28px max(4vw,16px)}.in{max-width:1500px;margin:auto}.top{background:var(--deep);color:#e9edf0}h1{font-size:36px;line-height:1.1;margin:0 0 10px}h2{font-size:27px;margin:0}h3{font-size:20px;margin:28px 0 10px}p{margin:0 0 10px;max-width:75ch}
img{display:block;width:100%;height:auto;border-radius:4px;background:#1a2027}img.w{max-height:640px;object-fit:contain;background:#fff;border:1px solid var(--line)}figure{margin:0}figcaption{font-size:15px;color:var(--soft);margin-top:4px}
.d{border:2px solid var(--line);border-radius:8px;padding:18px;margin:0 0 28px}.d:has(input[type=checkbox]:checked){border-color:var(--green);background:var(--fill)}
.d label.h{display:flex;gap:14px;align-items:center;cursor:pointer;margin-bottom:12px}.d input[type=checkbox]{width:28px;height:28px;flex:none;accent-color:#479b29}
.g2{display:grid;grid-template-columns:repeat(2,1fr);gap:14px}.g3{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}.g4{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}a{color:inherit}
table{border-collapse:collapse;width:100%;font-size:15px}th,td{text-align:left;padding:5px 10px 5px 0;border-bottom:1px solid var(--line)}td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}.t{overflow-x:auto}
label.r{display:block;margin-top:18px;font-weight:600}input[type=text]{font:16px "IBM Plex Sans",system-ui,sans-serif;padding:10px 12px;border:1px solid #55606a;border-radius:4px;background:#fff;color:#252e36;width:100%;margin-top:4px}
input:focus-visible,button:focus-visible{outline:3px solid #2a7fd0;outline-offset:3px}
#bar{position:fixed;inset:auto 0 0 0;background:var(--deep);color:#e9edf0;padding:10px 16px;border-top:3px solid #479b29}#bar .in{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px 10px;align-items:center}#bar input{margin:0}
#out{font:14px/1.4 "IBM Plex Mono",ui-monospace,Consolas,monospace;max-height:2.8em;overflow:auto;overflow-wrap:anywhere;grid-column:1/-1}
button{font:600 16px "IBM Plex Sans",system-ui,sans-serif;min-height:44px;padding:0 20px;border-radius:4px;border:1px solid #479b29;background:#479b29;color:#0c1408;cursor:pointer}
@media(max-width:800px){.g2,.g3{grid-template-columns:1fr}.g4{grid-template-columns:1fr 1fr}#bar .in{grid-template-columns:1fr}}"""
JS = """const $=s=>[...document.querySelectorAll(s)],K='pick-0883b',out=document.getElementById('out'),note=document.getElementById('note'),btn=document.getElementById('copy'),ins=$('input');
function line(){const on=$('.d input[type=checkbox]').filter(i=>i.checked).map(i=>i.value),say=$('.d input[type=text]').filter(i=>i.value.trim()).map(i=>i.dataset.n+': '+i.value.trim()),n=note.value.trim();
return '0883b OK: '+(on.join(', ')||'none')+(say.length?' · '+say.join(' · '):'')+(n?' · note: '+n:'')}
function show(){out.textContent=line()}
function save(){show();try{localStorage.setItem(K,JSON.stringify(ins.map(i=>i.type=='checkbox'?i.checked:i.value)))}catch(_){}}
try{const s=JSON.parse(localStorage.getItem(K));if(s&&s.length==ins.length)ins.forEach((i,k)=>{if(i.type=='checkbox')i.checked=s[k];else i.value=s[k]})}catch(_){}
document.addEventListener('input',save);show();
btn.onclick=()=>{const ok=()=>{btn.textContent='Copied';setTimeout(()=>btn.textContent='Copy my answer',1800)};
const sel=()=>{const r=document.createRange();r.selectNodeContents(out);const s=getSelection();s.removeAllRanges();s.addRange(r);btn.textContent='Now press Ctrl+C'};
try{navigator.clipboard.writeText(line()).then(ok,sel)}catch(_){sel()}};"""


def page(folder, got):
    from PIL import Image
    e = html.escape

    def fig(n, words, ext="jpg"):
        size = "" if ext == "svg" else ' width="%d" height="%d"' % Image.open(os.path.join(folder, "img", f"{n}.{ext}")).size
        return f'<figure><img src="img/{n}.{ext}"{size} loading="lazy" alt="{e(words)}"{" class=w" if ext == "svg" else ""}><figcaption>{e(words)}</figcaption></figure>'
    main = []
    for kind, c in CABS.items():
        J = jobs(kind)
        f = lambda n: fig(f"{kind}_{n}", J[f"{kind}_{n}"][2])
        a, b, z = got[kind]
        real = " · ".join(f'<a href="{u}" target="_blank" rel="noopener">{e(t)}</a>' for t, u in c["real"])
        edges = "".join(fig(f"{kind}_edge_{w}_{n}_{k}", f"{t}, {'before' if w == 'before' else 'now'}") for n, t in EDGES for w in ("before", "after") for k in ("grey", "stripes"))
        far = "".join(fig(f"{kind}_film_before_{d}", f"Before, from {d} m") for d, _t in FILM) + "".join(fig(f"{kind}_film_after_{d}", f"Now, from {d} m: {t}") for d, t in FILM)
        close = fig(f"{kind}_film_before_close", "Before: Traffic") + fig(f"{kind}_film_near_by_60", "Now: Traffic") + fig(f"{kind}_film_near_by_70", "Now: Traffic, further away")
        bad = sum(abs(d) > 30 for *_q, d in a)
        sizes = "".join(f"<tr><td>{e(n)}</td><td class=n>{q}</td><td class=n>{o}</td><td class=n>{d:+d}</td></tr>" for n, q, o, d in a)
        steps = "".join(f"<tr><td>{e(n)}</td><td>{e(q)}</td><td class=n>{'–' if o is None else o}</td></tr>" for n, q, o in b)
        main.append(f"""<section class="d" id="d{c['n']}"><label class="h"><input type="checkbox" value="{c['n']} {e(c['title'].lower())}"><h2>{c['n']} · {e(c['title'])}</h2></label>
<p>The real ones to hold beside it (they open at the maker): {real}</p>
<h3>Depth, in one grey</h3><div class="g2">{f('grey')}{f('grey_face')}</div>
<h3>The edges, before and now</h3><p>From 1.5 m, in grey and under a striped sky: a stripe that runs on smoothly means an even surface, a kink in it is a bump.</p><div class="g4">{edges}</div>
<h3>Traffic, before and now, as large as a film shows it</h3><p>Each picture is the piece of a 1920 x 1080 film in which the cab stands, enlarged. Up to 70 m Traffic is used, beyond it the new, still lighter shape.</p><div class="g4">{far}</div>
<h3>The two far shapes from close by</h3><p>So you see what they are made of; a film never comes this near.</p><div class="g3">{close}</div>
<h3>Whole trucks</h3><div class="g3">{''.join(f(f'whole_{i + 1}') for i in range(3))}</div>
<h3>From every side</h3><div class="g3">{f('corner')}{f('photo')}{f('front')}{f('side')}{f('rear')}{f('dusk')}{f('grey_near')}</div>
<h3>Close by</h3><div class="g2">{f('door')}{f('lamp')}</div>
<h3>The cab on its springs</h3><p>It hangs {e(c['springs'])}: two at the front beside the tilting hinge, two behind on a cross member, with the two cab locks, a roll bar, the tilt cylinder and a loop of hoses.
Springs, dampers and hoses follow when the cab moves; the moving itself comes with task 0886. How far it moves up, down and sideways is our own assumption: no maker gives a number.</p><div class="g3">{f('under')}{f('beside')}{f('tilted')}</div>
<h3>Everything you can choose on this cab, named as in the app</h3><div class="g4">{''.join(f('size_' + s) for s in c['sizes'])}{f('doors_driver')}</div>
<h3>Cut through</h3><p>Blue: the front hatch and its grille. Orange: bumper and lamps. Green: windscreen, band and visor. Grey: what stands dark behind. Black: the rest.</p>
<div class="g2">{fig(kind + '_cut_1', f'From above, {z[0]:.2f} m over the road: through the hatch', 'svg')}{fig(kind + '_cut_2', f'From above, {z[1]:.2f} m over the road: through bumper and lamp', 'svg')}{fig(kind + '_cut_3', f'From above, {z[2]:.2f} m over the road: through the windscreen', 'svg')}{fig(kind + '_cut_middle', 'Through the middle, seen from the side', 'svg')}</div>
<details><summary><b>Measured: {len(a)} sizes, {'all within 30 mm of the real one' if not bad else f'{bad} more than 30 mm off'}; {len(b)} steps in depth</b></summary><div class="g2"><div class="t"><table><tr><th>Size</th><th class=n>Real, mm</th><th class=n>Ours</th><th class=n>Difference</th></tr>{sizes}</table></div>
<div class="t"><table><tr><th>Step in depth</th><th>Real, mm</th><th class=n>Ours</th></tr>{steps}</table></div></div></details>
<label class="r">What should change on this cab?<input type="text" data-n="{c['n']}"></label></section>""")
    t = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>0883b – Two cabs</title><meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS}</style></head><body>
<header class="band top"><div class="in"><h1>0883b – Two cabs</h1><p>You said OK to both; this is what was mended since. Nothing waits for an answer. If you still see something, write it under the cab, press Copy my answer and paste the line in the chat: it goes into the next round (0903b). Badge, name, grille and lamps are our own on purpose.</p></div></header>
<main class="band"><div class="in">{''.join(main)}</div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><input type="text" id="note" aria-label="Note for both cabs" placeholder="Anything else"><button id="copy">Copy my answer</button></div></div><script>{JS}</script></body></html>
"""
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(t)


def make(folder, width=STEP, samples=64, only=()):
    sys.path.insert(0, HERE)
    img = os.path.join(folder, "img")
    pictures(img, only, width, samples)
    page(folder, drawings(img))
