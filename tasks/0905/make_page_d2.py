"""The picture page of the metro and trams (task 0905d2): ``~/venv/bin/python tasks/0905/make_page_d2.py`` reads ``tasks/0905_page/d2/img`` and ``measured.json`` and writes ``index.html``.
The pictures: ``bash tasks/0905/city_pictures.sh``; the numbers: ``--measure`` (tests/city_measure.py, a minute)."""
import html
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAGE = os.path.join(ROOT, "tasks/0905_page/d2")
MEASURED = os.path.join(PAGE, "measured.json")
if "--measure" in sys.argv:
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import city_measure as T
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import modular, train_frame as F

    def count(design, level):
        lay = F.FRAME.layout(V.new(V.design(design).kind, design=design))
        return sum(len(q.T) for p in lay.pieces() for q in modular.model_of(p, level, False, F.BUDGET).parts)
    json.dump({"sizes": {d: T.table(d) for d in T.CARS}, "triangles": {d: [count(d, k) for k in ("close", "near", "light")] for d in ("rail_metro_end", "rail_metro_mid", "rail_metro_tube", "rail_tram_end", "rail_tram_mid", "rail_tram_short", "rail_tram_old")}},
              open(MEASURED, "w"), indent=1)
got = json.load(open(MEASURED))
old = open(os.path.join(ROOT, "tasks/0883_page/b/index.html"), encoding="utf-8").read()                 # the same dress and the same answer bar
style, script = re.search(r"<style>.*?</style>", old, re.S)[0], re.search(r"<script>.*?</script>", old, re.S)[0].replace("0883b", "0905d2")
esc = html.escape


def pic(name, text):
    w, h = subprocess.check_output(["identify", "-format", "%w %h", os.path.join(PAGE, "img", name + ".jpg")], text=True).split()
    return f'<figure><a href="img/{name}.jpg"><img src="img/{name}.jpg" width="{w}" height="{h}" loading="lazy" alt="{esc(text)}"></a><figcaption>{esc(text)}</figcaption></figure>'


def grid(n, *pics):
    return f'<div class="g{n}">' + "".join(pic(*p) for p in pics) + "</div>"


mm = lambda x: f"{x:,}"                                                                                  # noqa: E731
WHERE = {"O": "published", "S": "standard", "P": "by eye"}
NAMES = {"rail_metro_end": "Metro, end car", "rail_metro_mid": "Metro, middle car", "rail_metro_tube": "Metro for a round tunnel", "rail_tram_mid": "Tram, body with doors", "rail_tram_end": "Tram, end body", "rail_tram_short": "Tram, short body",
         "rail_tram_old": "Old tram"}


def table(rows):
    """Real and drawn sizes beside one another."""
    out = ""
    for n, real, ours, off, src, _good in rows:
        r = mm(real) if isinstance(real, int) else f"at least {mm(real[0])}" if real[1] == 9999 else f"{real[0]} – {real[1]}" if n.startswith(("Windows", "Doors")) else f"{mm(real[0])} – {mm(real[1])}"
        out += f"<tr><td>{esc(n)}</td><td class=n>{r}</td><td class=n>{mm(ours)}</td><td class=n>{'inside' if not isinstance(real, int) else f'{off:+d}' if off else '0'}</td><td>{WHERE[src]}</td></tr>"
    return f'<div class="t"><table><tr><th>Size</th><th class=n>Real</th><th class=n>Ours</th><th class=n>Off by</th><th>From</th></tr>{out}</table></div>'


def lines(meant, reached, out, then, new=""):
    """The four lines of tasks/OWNER-PAGES.md, in a second round with what is new."""
    rows = [("Meant to reach", meant), ("Reached", reached), *([("New since the last time", new)] if new else []), ("Not part of it", out), ("Next", then)]
    return '<div class="t"><table>' + "".join(f"<tr><td><b>{a}</b></td><td>{esc(b)}</td></tr>" for a, b in rows) + "</table></div>"


def train(k, value, title, four, *grids):
    return f"""<section class="d" id="d{k}"><label class="h"><input type="checkbox" value="{value}" id="ok{k}"><h2>{title}</h2></label>{lines(*four)}{''.join(grids)}
<label class="r">What should change?<input type="text" data-n="{value}" id="say{k}"></label></section>"""


TEXT = json.load(open(os.path.join(PAGE, "text.json"), encoding="utf-8"))                       # the four lines of every part, written by hand
FIELDS = (("Windows", "single panes or one dark band; width free"), ("Doors", "how many, where, how wide; on the metro sliding into the wall or along the outside"), ("Inside", "seats along the walls, mixed, two and two, single seats one behind the other, empty"), ("People", "a few, many, nobody"),
          ("Under the floor (metro)", "boxes in sight, or skirts"), ("Wheels (tram)", "covered, or in sight"), ("Length, width, height, floor", "free; what does not fit is refused with a sentence"), ("Bodies in a tram", "end, hanging and short bodies in any number"),
          ("Front", "metro, round tunnel, modern tram, old round one; on one end, both or none"), ("Lamps", "round, points or lines of light"), ("Face of the old tram", "two lamps under a bent screen, or one lamp in the middle"), ("Coupling (tram)", "behind a flap, or a rod with a pin"), ("Round the screen", "a dark cap up to the roof, or only the screen dark"), ("Way out in the front (metro)", "with or without a door in the middle"),
          ("Looks back with (tram)", "mirrors or cameras"), ("Sign over the screen", "Line 5, Line 11, ring line, school, dark; the metro has its own"), ("Shoe for the third rail", "with or without"), ("On the roof", "air conditioning (high or flat), electric cabinets, brake resistors, pantograph with one arm or four, cooler"), ("Bogies", "four sorts, driven or not"),
          ("Number and name", "typed; numbers count up along a train"), ("Mark on the side", "Fr, your own logo, a word, nothing"), ("Paint", "twelve schemes, every colour free, wear, dirt"))
tri = "".join(f"<tr><td>{NAMES[d]}</td>" + "".join(f"<td class=n>{mm(n)}</td>" for n in ns) + "</tr>" for d, ns in got["triangles"].items())
body = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>0905d2 – Metro and trams</title>
<meta name="claude:search" content="Picture page of metro trains and trams drawn for Fresing Render: metro, metro for a round tunnel, low-floor tram, old tram. Tick what is good, type what should change, copy the answer.">
<meta name="viewport" content="width=device-width,initial-scale=1">{style}</head><body>
<header class="band top"><div class="in"><h1>0905d2 – Metro and trams</h1><p>Tick what is good, write what should change, then press "Copy my answer" at the bottom and paste it in the chat. All pictures: our own drawings, made with
Blender on a test machine without a graphics card. Colours, numbers and names are invented.</p></div></header>
<main class="band"><div class="in">
<section class="d" id="d0"><h2>Round 2: more details, after photos</h2>{lines(*TEXT["all"])}</section>
{train(1, "metro", "Metro", TEXT["metro"], pic("metro", "Three cars") + pic("metro_side", "Middle car from the side"),
       grid(2, ("metro_nose", "The front"), ("metro_roof", "The roof from above"), ("metro_cab", "The driver's desk"), ("metro_in", "Inside"), ("metro_door", "Doors and window"), ("metro_bogie", "Bogie with the shoe for the third rail"), ("metro_couple", "The coupling"), ("metro_dusk", "Dusk: light inside")))}
{train(2, "round tunnel", "Metro for a round tunnel", TEXT["tube"], pic("tube", "Two cars"),
       grid(2, ("tube_nose", "The front, with a way out in the middle"), ("tube_cab", "The driver's desk"), ("tube_in", "Inside"), ("tube_bogie", "The bogie"), ("tube_side", "From the side"), ("tube_dusk", "Dusk: light inside")))}
{train(3, "tram", "Tram", TEXT["tram"], pic("tram", "Five bodies"),
       grid(2, ("tram_nose", "The front, with the flap over the coupling"), ("tram_cab", "The driver's desk"), ("tram_in", "Inside"), ("tram_roof", "On the roof"), ("tram_pan", "Pantograph raised, with its cable"), ("tram_labels", "Hatches and small labels"), ("tram_side", "From the side"), ("tram_bellows", "Bellows between two bodies"), ("tram_bogie", "Bogie, wheels in sight"), ("tram_dusk", "Dusk: light inside")))}
{train(4, "old tram", "Old tram", TEXT["old"], pic("old", "One car") + pic("old_pair", "Two coupled with a rod"),
       grid(2, ("old_nose", "The front, pantograph raised"), ("old_cab", "The driver's desk"), ("old_in", "Inside"), ("old_pan", "The pantograph with four arms"), ("old_side", "From the side"), ("old_bogie", "The bogie"), ("old_dusk", "Dusk: light inside")))}
<section class="d" id="d8"><h2>What you can choose</h2><div class="t"><table>{"".join(f"<tr><td><b>{a}</b></td><td>{b}</td></tr>" for a, b in FIELDS)}</table></div>
<h3>Metro</h3>{grid(3, ("m_mask", "Round lamps, only the screen dark, another sign, a way out in the middle"), ("m_doors", "Doors that slide along the outside"), ("m_inside", "Mixed seats, many people"))}
<h3>Tram</h3>{grid(3, ("t_mask", "Lines of light, only the screen dark, cameras"), ("t_wheels", "Wheels in sight, single panes"), ("t_inside", "Seats along the walls, many people"))}
<h3>Paint</h3>{grid(4, ("p_one", "One colour"), ("p_swoosh", "Swoosh"), ("p_halves", "Two halves"), ("p_works", "Worn, with dirt"))}</section>
<section class="d" id="d9"><h2>Lighter shapes, and the shape in one grey</h2>{grid(3, ("near", "Normal, used from about 15 m"), ("traffic", "Traffic, used from about 70 m"), ("grey", "Depth without colour"))}
<div class="t"><table><tr><th>Triangles of one car</th><th class=n>Close-up</th><th class=n>Normal</th><th class=n>Traffic</th></tr>{tri}</table></div></section>
<section class="d" id="d10"><h2>Measured</h2><p>All in millimetres. "Published" sizes come from descriptions of real trains of each kind; "by eye" means the range we saw in photos, not measured in them.</p>
<div class="g2">{"".join(f"<div><h3>{NAMES[d]}</h3>{table(rows)}</div>" for d, rows in got["sizes"].items())}</div></section>
{{REST}}</div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><input type="text" id="note" aria-label="Anything else" placeholder="Anything else"><button id="copy">Copy my answer</button></div></div>{script}</body></html>
"""
rest = os.path.join(PAGE, "rest.html")                                                                   # what is still open, written by hand
body = body.replace("{REST}", open(rest, encoding="utf-8").read() if os.path.exists(rest) else "")
open(os.path.join(PAGE, "index.html"), "w", encoding="utf-8").write(body)
print(len(body), "characters")
