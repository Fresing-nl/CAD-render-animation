"""The page on which the owner judges the parts of the two truck cabs (task 0903b): tasks/0903_page/b/index.html with its pictures.

    ~/venv/bin/python tools/parts_page.py                      (renders what is not there yet, then writes the page)
    ~/venv/bin/python tools/parts_page.py --only site-front    (pictures whose names begin so are made again)
    ~/venv/bin/python tools/parts_page.py --text               (only the page)
"""
import argparse
import html
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]
OUT = os.path.join(ROOT, "tasks", "0903_page", "b")
KINDS = {"long_round": "Long distance, round nose", "site": "Building site"}
MAIN = {"long_round": "extra_high", "site": "day"}
SLOTS = ("bumper", "headlamps", "foglamps", "grille", "intake", "hatch", "visor", "mirrors", "steps", "arches", "deflectors")
SIZE = {("long_round", "deflectors"): "sleeper"}                                # the roof deflector stands on the low roof only
# whole fronts that go together: name, what it is for, cab size, colour, the choices
FRONTS = {
    "long_round": [
        ("Fleet", "plain and quiet", "high", "RAL 9016", "bumper=smooth bumper_colour=half headlamps=halogen headlamps_surround=smoked foglamps=fog_blank grille=grille_blades intake=low_blades hatch=hatch_smooth visor=visor_flat visor_colour=black mirrors=mirror_two steps=step_plastic arches=arch_narrow deflectors=side_short"),
        ("Owner-driver", "deep lip, chrome, lamps in the visor", "extra_high", "RAL 3004", "bumper=deep_lip headlamps=led_strip foglamps=fog_row foglamps_rim=chrome grille=grille_blades grille_colour=chrome intake=low_blades intake_colour=chrome hatch=hatch_folded visor=visor_lamps mirrors=mirror_one mirrors_caps=chrome steps=step_chequer steps_lit=yes arches=arch_wide arches_colour=body deflectors=side_long"),
        ("Electric", "closed front, cameras", "extra_high", "RAL 6027", "bumper=closed_front headlamps=led_matrix foglamps=fog_row hatch=hatch_shut hatch_band=gloss visor=none mirrors=mirror_camera steps=step_alu steps_lit=yes arches=arch_narrow arches_colour=body deflectors=side_long"),
        ("Night express", "dark and long", "extra_high", "RAL 7016", "bumper=smooth headlamps=led_matrix foglamps=fog_corner grille=grille_comb intake=low_comb hatch=hatch_folded hatch_band=gloss visor=visor_tinted mirrors=mirror_one mirrors_caps=body steps=step_alu arches=arch_narrow deflectors=side_long"),
        ("Northern winter", "high bumper, winter covers", "high", "RAL 5010", "bumper=rough_road headlamps=xenon foglamps=fog_round grille=grille_winter intake=low_winter hatch=hatch_smooth visor=visor_lamps mirrors=mirror_two steps=step_alu arches=arch_wide arches_colour=grey deflectors=side_short"),
        ("Distribution, sleeper", "low roof with the adjustable deflector", "sleeper", "RAL 1003", "bumper=smooth bumper_colour=grey headlamps=halogen foglamps=fog_square grille=grille_upright intake=low_comb hatch=hatch_smooth visor=visor_deep visor_colour=black mirrors=mirror_two mirrors_caps=body steps=step_plastic arches=arch_narrow deflectors=roof_adjustable"),
    ],
    "site": [
        ("Tipper", "steel in three, lamps behind bars", "day", "RAL 2011", "bumper=steel_three headlamps=halogen headlamps_guard=bars foglamps=fog_square grille=grille_upright intake=low_punched hatch=hatch_smooth visor=visor_flat visor_colour=black mirrors=mirror_two steps=step_alu arches=arch_wide"),
        ("Quarry", "short, free wheels, wire mesh", "day", "RAL 1007", "bumper=steel_short headlamps=xenon headlamps_guard=mesh foglamps=fog_round grille=grille_punched intake=low_punched hatch=hatch_folded visor=visor_deep visor_colour=black mirrors=mirror_two steps=step_chequer arches=arch_bolted"),
        ("Snow plough", "plate, two rows of light", "day", "RAL 2008", "bumper=plough_plate headlamps=led_strip foglamps=fog_corner grille=grille_blades intake=low_blades hatch=hatch_smooth visor=visor_lamps mirrors=mirror_two steps=step_alu steps_lit=yes arches=arch_wide arches_colour=grey"),
        ("Heavy haulage", "tow beam, long mirror arms", "sleeper", "RAL 3002", "bumper=tow_beam bumper_colour=body headlamps=led_strip headlamps_surround=clear foglamps=fog_row foglamps_rim=chrome grille=grille_blades grille_colour=chrome intake=low_blades intake_colour=chrome hatch=hatch_folded visor=visor_lamps visor_colour=chrome mirrors=mirror_long mirrors_caps=chrome steps=step_chequer arches=arch_wide arches_colour=body deflectors=side_short"),
        ("Town", "painted, step for the screen, closed front", "day", "RAL 6018", "bumper=front_step bumper_colour=half headlamps=led_matrix foglamps=fog_row intake=low_closed intake_colour=body hatch=hatch_shut visor=visor_tinted mirrors=mirror_camera mirrors_caps=body steps=step_alu arches=arch_narrow arches_colour=body"),
        ("Box body", "with the adjustable deflector", "day", "RAL 9010", "bumper=steel_three bumper_colour=alu headlamps=halogen headlamps_surround=smoked foglamps=fog_blank grille=grille_comb intake=low_comb hatch=hatch_folded hatch_band=grey visor=visor_flat mirrors=mirror_one steps=step_plastic arches=arch_narrow deflectors=roof_adjustable"),
    ]}


def split(t):
    return dict(w.split("=", 1) for w in t.split())


def all_jobs():
    """{(cab, look): [job]}; look = "" by day, "dusk", "grey"."""
    import parts_sheet as P
    out = {(k, w): [] for k in KINDS for w in ("", "dusk", "grey")}
    for k in KINDS:
        for s in SLOTS:
            for slot, part, ch in P.options(k, [s], SIZE.get((k, s), MAIN[k])):
                out[k, ""].append(dict(name=f"{slot}-{part}" + "".join(f"-{v}" for n, v in ch.items() if n != slot), set=ch, shot=slot, size=SIZE.get((k, s), MAIN[k]), more={"deflectors": "none"} if part == "none" and s == "deflectors" else {}, w=400))
        for i, (_n, _w, size, colour, ch) in enumerate(FRONTS[k]):
            for w in ("", "dusk", "grey"):
                out[k, w].append(dict(name=f"front-{i + 1}", set=split(ch), shot="corner", size=size, colour=colour, w=640))
    return out


def render(only=(), at_once=3, samples=32):
    from concurrent.futures import ThreadPoolExecutor
    img = os.path.join(OUT, "img")
    os.makedirs(img, exist_ok=True)
    todo = []
    for (k, w), js in all_jobs().items():
        for width in (400, 640):
            q = [j for j in js if j["w"] == width]
            name = lambda j: f"{k}-{j['name']}{'-' + w if w else ''}.jpg"                                                                 # noqa: E731
            q = [j for j in q if (name(j).startswith(tuple(only)) if only else not os.path.exists(os.path.join(img, name(j))))]
            n = -(-len(q) // 45)
            todo += [(k, w, width, q[i::n]) for i in range(n)]

    def one(t):
        k, w, width, js = t
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(js, f)
        r = subprocess.run([sys.executable, os.path.join(HERE, "parts_sheet.py"), k, "--jobs", f.name, "--out", img, "--width", str(width), "--samples", str(samples), *(["--" + w] if w else [])], capture_output=True, text=True)
        os.unlink(f.name)
        if r.returncode:
            print(k, w, r.stderr[-1500:], flush=True)
        print(k, w or "day", width, len(js), "pictures", flush=True)
    with ThreadPoolExecutor(at_once) as ex:
        list(ex.map(one, sorted(todo, key=lambda t: -len(t[3]))))
    for k in KINDS:                                                              # the unchanged cab, taken as 0883b's page took it
        f = os.path.join(img, f"{k}-now.jpg")
        if not os.path.exists(f):
            with tempfile.TemporaryDirectory() as d:
                subprocess.run([sys.executable, os.path.join(HERE, "cab_sheet.py"), "shots", k, "--size", MAIN[k], "--shots", "corner", "--out", d, "--width", "960", "--samples", "64"], check=True, capture_output=True)
                os.replace(os.path.join(d, os.listdir(d)[0]), f)


def page():
    import parts_sheet as P
    from PIL import Image

    from cab_page import CSS, JS
    from fresing_render.core import vehicles as V
    e = html.escape

    def fig(n, words, folder="img"):
        w, h = Image.open(os.path.join(OUT, folder, n + ".jpg")).size
        return f'<figure><img src="{folder}/{n}.jpg" width="{w}" height="{h}" loading="lazy" alt="{e(words)}"><figcaption>{e(words)}</figcaption></figure>'
    main, js = [], all_jobs()
    before = "".join(f'<div class="g2">{fig(f"{k}_corner", t + ": before, one drawing", "../../0883_page/b/img")}{fig(k + "-now", t + ": now, in pieces")}</div>' for k, t in KINDS.items())
    main.append(f'<section class="d"><label class="h"><input type="checkbox" value="same as before"><h2>The two cabs look as before</h2></label><p>Nobody has to choose: a truck you do not touch looks like the one you approved.</p>{before}</section>')
    n = 0
    for k, t in KINDS.items():
        for i, (name, what, _size, _c, _ch) in enumerate(FRONTS[k]):
            n += 1
            q = f"{k}-front-{i + 1}"
            main.append(f'<section class="d"><label class="h"><input type="checkbox" value="F{n} {e(name.lower())}"><h2>F{n} · {e(name)}</h2></label><p>{e(t)}: {e(what)}.</p><div class="g3">{fig(q, "By day")}{fig(q + "-dusk", "At dusk, lamps on")}{fig(q + "-grey", "In one grey: the depth")}</div><label class="r">What should change?<input type="text" data-n="F{n}"></label></section>')
    for k, t in KINDS.items():
        for s in SLOTS:
            these = [j for j in js[k, ""] if j["shot"] == s]
            if not these:
                continue
            words, label = [], ""
            for j in these:
                sp, _s = P.text(k, j["size"], j["set"])
                fs = {f.id: f for f in V.fields(sp)}
                label = label or fs[s].label
                say = lambda f, v: next(o.label for o in fs[f].options if o.id == v)                                                      # noqa: E731
                words.append(", ".join([say(s, j["set"][s]), *(f"{fs[f].label.lower()}: {say(f, v).lower()}" for f, v in j["set"].items() if f != s)]))
            n += 1
            c = f"{'L' if k == 'long_round' else 'B'}{SLOTS.index(s) + 1}"
            pics = "".join(fig(f"{k}-{j['name']}", w) for j, w in zip(these, words))
            main.append(f'<section class="d"><label class="h"><input type="checkbox" value="{c} {e(label.lower())}"><h2>{c} · {e(t)}: {e(label.lower())}</h2></label><div class="g4">{pics}</div><label class="r">What should change?<input type="text" data-n="{c}"></label></section>')
    js_ = JS.replace("pick-0883b", "pick-0903b").replace("0883b OK: ", "0903b OK: ")
    text = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>0903b – Parts for the two cabs</title><meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS}</style></head><body>
<header class="band top"><div class="in"><h1>0903b – Parts for the two truck cabs</h1><p>First twelve whole fronts, then every part on its own. Tick what is good, write what should change, press Copy my answer and paste the line in the chat.</p><p>At dusk every lamp is switched on. The round lamps in a sun visor are main beams: they shine straight ahead, so from the corner they look dark.</p></div></header>
<main class="band"><div class="in">{''.join(main)}</div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><input type="text" id="note" aria-label="Note for all" placeholder="Anything else"><button id="copy">Copy my answer</button></div></div><script>{js_}</script></body></html>
"""
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(text)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--only", nargs="*", default=[])
    p.add_argument("--text", action="store_true")
    p.add_argument("--no-page", action="store_true")
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--at-once", type=int, default=3)
    a = p.parse_args(argv)
    import bpy                                                                                                                    # noqa: F401
    if not a.text:
        render(a.only, a.at_once, a.samples)
    if not a.no_page:
        page()


if __name__ == "__main__":
    main()
