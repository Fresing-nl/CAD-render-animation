"""The page of the electric cab and the old one with a bonnet (task 0883d): tasks/0883_page/d/index.html with its pictures.

    ~/venv/bin/python tools/cab_page_d.py tasks/0883_page/d                 renders what is missing (about 20 min), measures, writes the page
    ~/venv/bin/python tools/cab_page_d.py tasks/0883_page/d electric_door   makes the pictures again whose names start so

Every part one can choose is asked of the app itself (``choices``): a part made later is on the page the next time it is made."""
import html
import json
import os
import subprocess
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import cab_page as P  # noqa: E402

HERE = P.HERE
COMMONS = "https://commons.wikimedia.org/wiki/"
CABS = {
    "electric": dict(n=1, title="Electric, closed face", sizes=["sleeper", "day", "high", "low_entry"], main="sleeper", photo="photo",
        real=[("Volvo FM Electric, drawing with sizes and pictures", P.PAPER + "ModelRange/fm42te_gbr_eng.pdf"), ("Volvo FM Low Entry", P.PAPER + "ModelRange/fml42re_swe_swe.pdf"),
              ("Volvo FM Electric, high sleeper", P.PAPER + "FactSheet/FME-HSL6_Eng_02_338876022.pdf"), ("Scania L, low entry", "https://www.scania.com/group/en/home/products-and-services/trucks/l-series.html")],
        whole=[("sleeper", "", "Tractor, sleeper"), ("low_entry", "body=box", "Low entry, box body"), ("high", "body=box", "High roof, box body")], z=(1.42, .92, 2.30), cut=((.90, 1.72), (.22, 3.05)), top=(-.05, 1.32)),
    "old_bonnet": dict(n=2, title="Old, with a bonnet", sizes=["day", "sleeper"], main="day", photo="photo4",
        real=[("Scania 111", COMMONS + "Category:Scania_L111"), ("Scania-Vabis L76", COMMONS + "Category:Scania-Vabis_L76"), ("Volvo N10", COMMONS + "Category:Volvo_N10"), ("Volvo N7", COMMONS + "Category:Volvo_N7")],
        whole=[("day", "", "Tractor, day cab"), ("sleeper", "body=flat", "Flat bed, sleeper"), ("day", "bonnet=short body=box", "Box body, short bonnet")], z=(1.30, 1.05, 2.16), cut=((-.95, 1.50), (.22, 2.70)), top=(-.05, 1.32)),
}
# the picture of a part: the camera (at, to, lens) for the electric cab and for the old one
SEEN = {"bumper": ("4.6,2.5,1.25 1.2,.12,.72 42", "4.6,2.5,1.25 1.1,.12,.85 42"), "intake": ("4.0,1.6,1.0 1.3,.1,.62 50", ""), "headlamps": ("2.9,2.0,1.1 1.22,.96,.82 55", "2.5,2.1,1.25 .80,1.0,1.06 55"),
        "hatch": ("4.4,2.1,1.7 1.2,.1,1.45 46", ""), "grille": ("4.4,1.9,1.6 1.2,.1,1.42 50", "3.9,1.7,1.6 1.15,.05,1.30 48"), "visor": ("4.2,2.6,2.9 1.0,.15,2.60 42", "2.6,2.6,2.7 -.65,.15,2.30 42"),
        "mirrors": ("4.3,3.4,2.2 .95,.95,2.2 46", "2.6,3.6,2.3 -.55,.95,2.10 46"), "arches": ("1.7,4.6,1.3 .05,1.2,.85 46", ""), "steps": ("2.0,4.0,1.4 .80,1.15,.60 60", "-.1,4.2,1.5 -1.0,1.1,.60 55"),
        "markers": ("-.4,3.2,1.5 -.40,1.2,1.25 50", "-.9,3.4,1.7 -1.3,1.1,1.45 50")}


def choices(kind):
    """[(choice, its name, [(option, its name)])]: what the app offers on this cab in its main size, the standard first."""
    import bpy  # noqa: F401  (mathutils)
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import slots
    sp = V.new("truck", design="truck_" + kind)
    got = [(f.id, f.label, [(o.id, o.label) for o in f.options if not V.why_not(sp, f.id, o.id)]) for f in V.fields(sp) if f.id in slots.SLOTS]
    names = {o.id: o.label for f in V.fields(sp) if f.id == "cab" for o in f.options}
    return [g for g in got if len(g[2]) > 1 and SEEN.get(g[0], ("", ""))[kind == "old_bonnet"]], names


def jobs(kind):
    """{picture: (arguments of ``cab_sheet.py shots``, the words under it, width, samples)}"""
    c, k = CABS[kind], kind == "old_bonnet"
    got, names = choices(kind)
    out = {}
    for n, a, s, w in P.SHOTS:
        if n == "tilted" and k:
            a, s, w = "--size {main} --pose hatch=1", "corner", "The bonnet open: engine, air filter, cooler and fan"
        if n == "under" and k:
            w = "From behind and below: the cab on its rubber blocks (tanks and boxes taken off)"
        out[n] = ([*a.format(**c).split(), "--shots", s.format(**c)], w, P.STEP, 48)
    for s in c["sizes"]:
        out["size_" + s] = (["--size", s, "--shots", "corner"], "Cab: " + names.get(s, s), 640, 32)
    if k:
        for b in ("long", "short"):
            out["bonnet_" + b] = (["--size", c["main"], "--choice", "bonnet=" + b, "--shots", "side"], "Bonnet: " + b.capitalize(), 640, 32)
    out["doors_driver"] = (["--size", c["main"], "--with", "open_doors=door_fl", "--shots", "corner"], "Doors: Driver's door open", 640, 32)
    for i, (s, w, t) in enumerate(c["whole"]):
        out[f"whole_{i + 1}"] = (["--size", s, *(["--choice", *w.split()] if w else []), "--shots", "whole"], t, 640, 32)
    for i, label, options in got:
        for o, name in options:
            out[f"part_{i}_{o}"] = (["--size", c["main"], "--choice", f"{i}={o}", "--shots", "", "--cam", SEEN[i][k]], f"{label}: {name}", 480, 24)
    return {f"{kind}_{n}": q for n, q in out.items()}


def render(kind, name, job, out):
    a, _words, width, samples = job
    tmp = os.path.join(out, "tmp_" + name)
    os.makedirs(tmp, exist_ok=True)
    more = [q for i, q in enumerate(a) if q or a[i - 1] != "--shots"]
    if "--cam" in more:                                                                 # nothing but this camera
        more = [q for q in more if q != "--shots"] + ["--no-shot"]
    subprocess.run([sys.executable, os.path.join(HERE, "cab_sheet.py"), "shots", kind, *more, "--out", tmp, "--width", str(width), "--samples", str(samples)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    f, = os.listdir(tmp)
    os.replace(os.path.join(tmp, f), os.path.join(out, name + ".jpg"))
    os.rmdir(tmp)


def edges(kind, out):
    """Edges in grey and under a striped sky; the truck as a film shows it from far away, and those shapes from close by."""
    c = CABS[kind]
    if not os.path.exists(os.path.join(out, f"{kind}_edge_corner_grey.jpg")):
        tmp = os.path.join(out, "tmp_edge_" + kind)
        P.sheet("round", kind, "--size", c["main"], "--shots", ",".join(n for n, _t in P.EDGES), "--out", tmp, "--width", "480")
        for f in os.listdir(tmp):
            if f.endswith(("_grey.jpg", "_stripes.jpg")):
                n, look = f[:-4].split("_")[-2:]
                os.replace(os.path.join(tmp, f), os.path.join(out, f"{kind}_edge_{n}_{look}.jpg"))
            else:
                os.remove(os.path.join(tmp, f))
        os.rmdir(tmp)
    if not os.path.exists(os.path.join(out, f"{kind}_film_after_150.jpg")):
        P.sheet("film", kind, "--size", c["main"], "--level", "light:25,light:60,distant:70,distant:150", "--out", out, "--samples", "24")
    if not os.path.exists(os.path.join(out, f"{kind}_film_near_by_70.jpg")):
        P.sheet("film", kind, "--size", c["main"], "--level", "light:60,distant:70", "--out", out, "--samples", "24", "--wide")


def pictures(out, only=()):
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs(out, exist_ok=True)
    todo = [(k, n, j) for k in CABS for n, j in jobs(k).items() if (n.startswith(tuple(only)) if only else not os.path.exists(os.path.join(out, n + ".jpg")))]
    with ThreadPoolExecutor(3) as ex:
        for (_k, n, _j), _r in zip(todo, ex.map(lambda t: render(*t, out), todo)):
            print(n, flush=True)
    if not only:
        with ThreadPoolExecutor(2) as ex:
            list(ex.map(lambda k: edges(k, out), CABS))


def measured(out):
    """The cuts as drawings and the tables of ``cab_measure.py``."""
    import cab_measure as M
    got = {}
    for kind, c in CABS.items():
        m = M.model(kind, M.SIZED[kind])
        with open(os.path.join(out, f"{kind}_cut_middle.svg"), "w") as f:
            f.write(P.drawing(kind, m.parts, 1, .10, *c["cut"], 300))
        for i, q in enumerate(c["z"]):
            with open(os.path.join(out, f"{kind}_cut_{i + 1}.svg"), "w") as f:
                f.write(P.drawing(kind, [P.turn(p) for p in m.parts], 2, q, c["top"], (.55, 1.55) if kind == "electric" else ((-1.1, 1.35) if i < 2 else (-1.9, -.35))))
        a, b = M.tables(kind)
        got[kind] = [*a, *(('Low entry. ' + n, *q) for n, *q in M.tables('electric/low_entry')[0])] if kind == 'electric' else a, b
    return got


def page(folder, got):
    from PIL import Image
    e = html.escape
    main = []
    for kind, c in CABS.items():
        J, (parts, _names) = jobs(kind), choices(kind)

        def fig(n, words, ext="jpg", kind=kind):
            n = f"{kind}_{n}"
            size = "" if ext == "svg" else ' width="%d" height="%d"' % Image.open(os.path.join(folder, "img", f"{n}.{ext}")).size
            return f'<figure><img src="img/{n}.{ext}"{size} loading="lazy" alt="{e(words)}"{" class=w" if ext == "svg" else ""}><figcaption>{e(words)}</figcaption></figure>'
        f = lambda n: fig(n, J[f"{kind}_{n}"][1])                                        # noqa: E731,B023
        a, b = got[kind]
        real = " · ".join(f'<a href="{u}" target="_blank" rel="noopener">{e(t)}</a>' for t, u in c["real"])
        choice = "".join(f'<h3>{e(label)}</h3><div class="g4">{"".join(f(f"part_{i}_{o}") for o, _n in options)}</div>' for i, label, options in parts)
        off = [n for n, *_q, d in a if abs(d) > 30]
        sizes = "".join(f"<tr><td>{e(n)}</td><td class=n>{q}</td><td class=n>{o}</td><td class=n>{d:+d}</td></tr>" for n, q, o, d in a)
        steps = "".join(f"<tr><td>{e(n)}</td><td>{e(q)}</td><td class=n>{'–' if o is None else o}</td></tr>" for n, q, o in b)
        lamp = "" if kind == "electric" else "<p>The headlamps sit 6 cm lower than on the real one: today a headlamp may end 1.20 m high at most, and such trucks are from before that rule.</p>"
        main.append(f"""<section class="d" id="d{c['n']}"><label class="h"><input type="checkbox" value="{c['n']} {e(c['title'].lower())}"><h2>{c['n']} · {e(c['title'])}</h2></label>
<p>The real ones to hold beside it (they open at the maker or the photographer): {real}</p>
<h3>From every side</h3><div class="g3">{f('corner')}{f('photo')}{f('front')}{f('side')}{f('rear')}{f('dusk')}</div>
<h3>Whole trucks</h3><div class="g3">{''.join(f(f'whole_{i + 1}') for i in range(3))}</div>
<h3>Close by</h3><div class="g2">{f('door')}{f('lamp')}</div>
<h3>Depth, in one grey</h3><div class="g3">{f('grey')}{f('grey_face')}{f('grey_near')}</div>
<h3>The edges</h3><p>From 1.5 m, in grey and under a striped sky: a stripe that runs on smoothly means an even surface, a kink in it is a bump.</p><div class="g4">{''.join(fig(f'edge_{n}_{k}', t) for n, t in P.EDGES for k in ('grey', 'stripes'))}</div>
<h2>Everything you can choose, named as in the app</h2>
<h3>Cab{', bonnet' if kind == 'old_bonnet' else ''} and door</h3><div class="g4">{''.join(f('size_' + s) for s in c['sizes'])}{f('bonnet_long') + f('bonnet_short') if kind == 'old_bonnet' else ''}{f('doors_driver')}</div>
{choice}
<h3>Under the cab, and {'its bonnet open' if kind == 'old_bonnet' else 'tilted'}</h3><div class="g3">{f('under')}{f('beside')}{f('tilted')}</div>
<h3>As large as a film shows it</h3><p>Each picture is the piece of a 1920 x 1080 film in which the cab stands, enlarged. Up to 70 m the shape for traffic is used, beyond it a still lighter one. The last two show those shapes from close by; a film never comes this near.</p>
<div class="g3">{''.join(fig(f'film_after_{d}', f'From {d} m') for d, _t in P.FILM)}{fig('film_near_by_60', 'For traffic')}{fig('film_near_by_70', 'For traffic further away')}</div>
<h3>Cut through</h3><div class="g2">{fig('cut_1', f"From above, {c['z'][0]:.2f} m over the road", 'svg')}{fig('cut_2', f"From above, {c['z'][1]:.2f} m over the road", 'svg')}{fig('cut_3', f"From above, {c['z'][2]:.2f} m over the road", 'svg')}{fig('cut_middle', 'From the side, 10 cm beside the middle', 'svg')}</div>
{lamp}<details><summary><b>Measured: {len(a)} sizes, {'all within 30 mm of the real one' if not off else f'{len(a) - len(off)} within 30 mm of the real one'}; {len(b)} steps in depth</b></summary><div class="g2"><div class="t"><table><tr><th>Size</th><th class=n>Real, mm</th><th class=n>Ours</th><th class=n>Off</th></tr>{sizes}</table></div>
<div class="t"><table><tr><th>Step in depth</th><th>Real, mm</th><th class=n>Ours</th></tr>{steps}</table></div></div></details>
<label class="r">What should change on this cab?<input type="text" data-n="{c['n']}"></label></section>""")
    t = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>0883d – Two more cabs</title><meta name="viewport" content="width=device-width,initial-scale=1"><style>{P.CSS}</style></head><body>
<header class="band top"><div class="in"><h1>0883d – Two more cabs: electric, and old with a bonnet</h1><p>Made the way you said OK to for the first two. Nothing waits for an answer. If you see something, write it under the cab, press Copy my answer and paste it to me.</p></div></header>
<main class="band"><div class="in">{''.join(main)}</div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><input type="text" id="note" aria-label="Note for both cabs" placeholder="Anything else"><button id="copy">Copy my answer</button></div></div><script>{P.JS.replace('0883b', '0883d')}</script></body></html>
"""
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(t)


def main(argv):
    folder, only = argv[0], argv[1:]
    img = os.path.join(folder, "img")
    pictures(img, only)
    got = measured(img)
    page(folder, got)
    print(json.dumps({k: [n for n, *_q, d in a if abs(d) > 30] for k, (a, _b) in got.items()}))


if __name__ == "__main__":
    main(sys.argv[1:])
