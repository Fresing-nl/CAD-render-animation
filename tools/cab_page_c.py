"""The page on which the owner judges the cabs of task 0883c: tasks/0883_page/c/index.html with its pictures (``cab_page.py`` is 0883b's; its look and its cuts are used here).

    ~/venv/bin/python tools/cab_page_c.py [--only long_square_lamp,town_part] [--part 1/3]      (what is missing, or what starts so again; a third of it at a time)
    ~/venv/bin/python tools/cab_page_c.py --page                                                  (the cuts, the tables and the text)

One picture takes 20 – 40 s with its start; ``PARTS`` = the options made in one start, each on the cab as it comes."""
from __future__ import annotations

import argparse
import html
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE), sys.path.insert(0, os.path.dirname(HERE))
import cab_page as P  # noqa: E402

FOLDER = os.path.join(os.path.dirname(HERE), "tasks", "0883_page", "c")
V_ = "https://stpi.it.volvo.com/STPIFiles/Volvo/"
SCANIA = ("Scania: the cab sizes beside each other (page 43)", "https://www.scania.com/content/dam/scanianoe/market/au/experience-scania/spec-sheets/Tailored-for-perfect-fit.pdf")
CABS = {
    "long_square": dict(n=1, title="Long distance, square front", main="high", sizes=["day", "sleeper", "high"], cuts=(1.45, .78, 2.40),
        real=[("Volvo FH of those years, extra high sleeper: drawing with sizes", V_ + "FactSheet/FH-XHSL_Eng_03_1282249.pdf"), ("Volvo FH, high sleeper", V_ + "FactSheet/FH-HSLP5_Ger_01_312416335.pdf"),
              ("Scania 4 series, pictures", "https://en.wikipedia.org/wiki/Scania_4-series"), ("Scania R, pictures", "https://en.wikipedia.org/wiki/Scania_PRT-range"), SCANIA],
        whole=[("sleeper", "axles=4x2", "4x2 tractor, sleeper"), ("high", "axles=6x2", "6x2 tractor, high roof"), ("day", "body=box", "Box body, day cab")],
        words="A cab of 10 to 20 years ago: upright front, broad painted bars, oblong lamps in the bumper, a flat dark bumper under them."),
    "town": dict(n=2, title="Town and region, low cab", main="day", sizes=["day", "long_day", "sleeper", "crew"], cuts=(1.30, .74, 2.10),
        real=[("Volvo FL day cab: drawing with sizes", V_ + "FactSheet/FL-DAY2_Eng_03_337547153.pdf"), ("Volvo FL crew cab", V_ + "FactSheet/FL-CREW2_Eng_03_337547152.pdf"), ("Volvo FL sleeper", V_ + "FactSheet/FL-SSLP2_Eng_03_337548976.pdf"),
              ("Volvo FL 4x2, model sheet with pictures", V_ + "ModelRange/fl42r512l_gbr_eng.pdf"), ("Scania P, pictures", "https://en.wikipedia.org/wiki/Scania_PRT-range")],
        whole=[("day", "body=box", "Box body, day cab"), ("crew", "body=flat", "Flat bed, crew cab"), ("sleeper", "body=box", "Box body, sleeper")],
        words="A low cab with small wheels and a deep screen, so that the driver sees who walks beside it. The crew cab has four doors that open."),
}
# (name, arguments of ``cab_sheet.py shots``, the shot, the words under it, width)
SHOTS = [
    ("grey", "--size {main} --grey", "corner", "The test of depth: one grey, low sun. The pieces must be told apart by their shadows alone", 960),
    ("grey_face", "--size {main} --grey", "face", "The same from close by", 960),
    ("corner", "--size {main}", "corner", "Front corner, at eye height", 960),
    ("front", "--size {main}", "front", "From the front", 960),
    ("side", "--size {main}", "side", "From the side", 960),
    ("rear", "--size {main}", "rear", "Rear corner", 960),
    ("dusk", "--size {main} --dusk", "corner", "At dusk, lamps on", 960),
    ("face", "--size {main}", "face", "Close at the front", 960),
    ("door", "--size {main}", "door", "Close at the door", 960),
    ("lamp", "--size {main}", "lamp", "Close at the lamp", 960),
    ("lamp_on", "--size {main} --dusk", "lamp", "The lamp at dusk", 960),
    ("under", "--size {main} --bare", "low", "From behind and below: the cab on its springs (tanks, boxes, side panels and the wheel house taken off)", 960),
    ("beside", "--size {main} --bare", "beside", "The gap between cab, frame and wheel, from the side", 960),
    ("doorway", "--size {main} --with open_doors=door_fl", "doorway", "The driver's door open: step, floor, seats, the lining of the door", 960),
    ("lid", "--size {main} --pose hatch=1", "lid", "The front lid open, as for the daily look", 960),
    ("tilted", "--size {main} --pose tilt=1,hatch=1", "tilted", "The cab tilted forward, its front hatch open", 960),
]
SLOTS = {"bumper": "face", "headlamps": "lamp", "grille": "face", "mirrors": "door", "visor": "screen"}          # the choices of a part, and from where one sees them


def options(kind):
    """[(slot, option, its own choice or "", option of it, words)] as the app names them; 0903a's plain ones are left out: 0903b takes them away."""
    import bpy  # noqa: F401
    from fresing_render.core import vehicles as V
    sp, out = V.new("truck", design="truck_" + kind), []
    for f in [f for f in V.fields(sp) if f.id in SLOTS]:
        for o in f.options:
            if o.id.startswith("plain"):
                continue
            q = V.change(sp, **{f.id: o.id})
            out.append((f"{kind}_part_{f.id}_{o.id}", f"{f.id}={o.id}", SLOTS[f.id], f"{f.label}: {o.label}"))
            for g in [g for g in V.fields(q) if g.id.startswith(f.id + "_")]:
                out += [(f"{kind}_part_{f.id}_{o.id}_{w.id}", f"{f.id}={o.id} {g.id}={w.id}", SLOTS[f.id], f"{f.label}: {o.label} – {g.label}: {w.label}") for w in g.options[1:]]
    return out


def jobs(kind):
    """{picture: (arguments, shot, words, width)}"""
    import bpy  # noqa: F401  (mathutils)
    from fresing_render.core import vehicles as V
    c = CABS[kind]
    out = {f"{kind}_{n}": (a.format(**c).split(), s, w, px) for n, a, s, w, px in SHOTS}
    names = {o.id: o.label for f in V.fields(V.new("truck", design="truck_" + kind)) if f.id == "cab" for o in f.options}
    for s in c["sizes"]:
        out[f"{kind}_size_{s}"] = (["--size", s], "corner", "Cab: " + names[s], 720)
        out[f"{kind}_side_{s}"] = (["--size", s], "side", "Cab: " + names[s] + ", from the side", 720)
    out[f"{kind}_doors_driver"] = (["--size", c["main"], "--with", "open_doors=door_fl"], "corner", "Doors: Driver's door open", 720)
    if "crew" in c["sizes"]:
        out[f"{kind}_doors_all"] = (["--size", "crew", "--with", "open_doors=door_fl,door_fr,door_rl,door_rr"], "2.6,5.2,1.8 -.5,.9,1.8 40", "Crew cab, all four doors open", 720)
    for i, (s, w, t) in enumerate(c["whole"]):
        out[f"{kind}_whole_{i + 1}"] = (["--size", s, *(["--choice", *w.split()] if w else [])], "whole", t, 960)
    for n, ch, shot, words in options(kind):
        out[n] = (["--choice", *ch.split()], shot, words, 560)
    return out


def render(name, kind, more, shot, width, out, samples):
    tmp = os.path.join(out, "tmp_" + name)
    os.makedirs(tmp, exist_ok=True)
    look = ["--shots", shot] if " " not in shot else ["--cam", shot]
    subprocess.run([sys.executable, os.path.join(HERE, "cab_sheet.py"), "shots", kind, *look, "--out", tmp, "--width", str(width), "--samples", str(samples), *more], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    f, = os.listdir(tmp)
    from PIL import Image
    Image.open(os.path.join(tmp, f)).convert("RGB").save(os.path.join(out, name + ".jpg"), quality=84, optimize=True)
    os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)


def pictures(only=(), part=(1, 1), samples=32):
    out = os.path.join(FOLDER, "img")
    os.makedirs(out, exist_ok=True)
    todo = [(n, k, j) for k in CABS for n, j in jobs(k).items() if (n.startswith(tuple(only)) if only else not os.path.exists(os.path.join(out, n + ".jpg")))][part[0] - 1::part[1]]
    for n, k, (more, shot, _w, px) in todo:
        render(n, k, more, shot, px, out, samples)
        print(n, flush=True)


def drawings():
    import cab_measure as M
    got, out = {}, os.path.join(FOLDER, "img")
    for kind, c in CABS.items():
        m = M.model(kind, M.SIZED[kind])
        with open(os.path.join(out, f"{kind}_cut_middle.svg"), "w") as f:
            f.write(P.drawing(kind, m.parts, 1, .02, (.80, 1.55), (.22, m.high + .02), 300))
        for i, q in enumerate(c["cuts"]):
            with open(os.path.join(out, f"{kind}_cut_{i + 1}.svg"), "w") as f:
                f.write(P.drawing(kind, [P.turn(p) for p in m.parts], 2, q, (-.05, 1.32), (.60, 1.50)))
        got[kind] = M.tables(kind)
    with open(os.path.join(out, "measured.json"), "w") as f:
        json.dump(got, f, indent=0)
    return got


def page(got, first=""):
    from PIL import Image
    e, img = html.escape, os.path.join(FOLDER, "img")

    def fig(n, words, ext="jpg"):
        size = "" if ext == "svg" else ' width="%d" height="%d"' % Image.open(os.path.join(img, f"{n}.{ext}")).size
        return f'<figure><img src="img/{n}.{ext}"{size} loading="lazy" alt="{e(words)}"{" class=w" if ext == "svg" else ""}><figcaption>{e(words)}</figcaption></figure>'
    main = []
    for kind, c in CABS.items():
        J, (a, b), z = jobs(kind), got[kind], c["cuts"]
        f = lambda n: fig(f"{kind}_{n}", J[f"{kind}_{n}"][2])                                                            # noqa: E731
        real = " · ".join(f'<a href="{u}" target="_blank" rel="noopener">{e(t)}</a>' for t, u in c["real"])
        bad = sum(abs(d) > 30 for *_q, d in a)
        sizes = "".join(f"<tr><td>{e(n)}</td><td class=n>{q}</td><td class=n>{o}</td><td class=n>{d:+d}</td></tr>" for n, q, o, d in a)
        steps = "".join(f"<tr><td>{e(n)}</td><td>{e(q)}</td><td class=n>{'–' if o is None else o}</td></tr>" for n, q, o in b)
        parts = [n for n in J if "_part_" in n]
        choices = "".join(f'<h4>{e(J[g[0]][2].split(":")[0])}</h4><div class="g4">{"".join(fig(n, J[n][2]) for n in g)}</div>' for g in ([n for n in parts if n.startswith(f"{kind}_part_{s}_")] for s in SLOTS) if g)
        before = fig(f"{kind}_before", "Before: the first drawing") + fig(f"{kind}_corner", "Now") if os.path.exists(os.path.join(img, f"{kind}_before.jpg")) else ""
        main.append(f"""<section class="d" id="d{c['n']}"><label class="h"><input type="checkbox" value="{c['n']} {e(c['title'].lower())}"><h2>{c['n']} · {e(c['title'])}</h2></label>
<p>{e(c['words'])}</p><p>The real ones to hold beside it (they open at the maker or on Wikipedia): {real}</p>
<h3>Before and now</h3><div class="g2">{before}</div>
<h3>From every side</h3><div class="g3">{f('front')}{f('side')}{f('rear')}</div><div class="g2">{f('face')}{f('dusk')}</div>
<h3>Every size of the cab</h3><div class="g{len(c['sizes'])}">{''.join(f('size_' + s) for s in c['sizes'])}{''.join(f('side_' + s) for s in c['sizes'])}</div>
<h3>Close by</h3><div class="g3">{f('door')}{f('lamp')}{f('lamp_on')}</div>
<h3>Doors and lid</h3><div class="g3">{f('doors_driver')}{f('doorway')}{f('lid')}{f('doors_all') if kind + '_doors_all' in J else ''}</div>
<h3>Other parts, named as in the app</h3><p>Each on the cab as it comes. They fit both cabs, and each choice changes the lamps with it.</p>{choices}
<h3>Depth, in one grey</h3><div class="g2">{f('grey')}{f('grey_face')}</div>
<h3>The cab on its springs</h3><p>Four air springs with a damper beside each, the tilting hinge in front, two locks behind, a roll bar, the tilt cylinder and a loop of hoses. The moving itself comes with task 0886. How far it moves is our own assumption: no maker gives a number.</p><div class="g3">{f('under')}{f('beside')}{f('tilted')}</div>
<h3>Whole trucks</h3><div class="g3">{''.join(f(f'whole_{i + 1}') for i in range(3))}</div>
<h3>Cut through</h3><p>Blue: the front hatch and its grille. Orange: bumper and lamps. Green: windscreen, band and visor. Grey: what stands dark behind. Black: the rest.</p>
<div class="g2">{fig(kind + '_cut_1', f'From above, {z[0]:.2f} m over the road: through the hatch', 'svg')}{fig(kind + '_cut_2', f'From above, {z[1]:.2f} m over the road: through bumper and lamp', 'svg')}{fig(kind + '_cut_3', f'From above, {z[2]:.2f} m over the road: through the windscreen', 'svg')}{fig(kind + '_cut_middle', 'Through the middle, seen from the side', 'svg')}</div>
<details><summary><b>Measured: {len(a)} sizes, {'all within 30 mm of the real one' if not bad else f'{bad} more than 30 mm off'}; {len(b)} steps in depth</b></summary><div class="g2"><div class="t"><table><tr><th>Size</th><th class=n>Real, mm</th><th class=n>Ours</th><th class=n>Difference</th></tr>{sizes}</table></div>
<div class="t"><table><tr><th>Step in depth</th><th>Real, mm</th><th class=n>Ours</th></tr>{steps}</table></div></div></details>
<label class="r">What should change on this cab?<input type="text" data-n="{c['n']}"></label></section>""")
    css = P.CSS.replace("@media(max-width:800px){", "h4{font-size:16px;margin:18px 0 8px}@media(max-width:800px){")
    text = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>0883c – Two more cabs</title><meta name="viewport" content="width=device-width,initial-scale=1"><style>{css}</style></head><body>
<header class="band top"><div class="in"><h1>0883c – Two more cabs</h1><p>Made the way you said OK to in 0883b. Tick a cab when it is right. If something should change, write it under the cab, press Copy my answer and paste the line in the chat. Badge, name, grille and lamps are our own on purpose.</p></div></header>
<main class="band"><div class="in">{''.join(main)}</div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><input type="text" id="note" aria-label="Note for both cabs" placeholder="Anything else"><button id="copy">Copy my answer</button></div></div><script>{P.JS.replace('0883b', '0883c')}</script></body></html>
"""
    with open(os.path.join(FOLDER, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(text)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--only", default="")
    a.add_argument("--part", default="1/1")
    a.add_argument("--samples", type=int, default=32)
    a.add_argument("--page", action="store_true")
    a.add_argument("--list", action="store_true")
    a = a.parse_args()
    if a.list:
        for k in CABS:
            print(k, len(jobs(k)), *jobs(k), sep="\n  ")
    elif a.page:
        page(drawings())
    else:
        pictures([q for q in a.only.split(",") if q], tuple(map(int, a.part.split("/"))), a.samples)
