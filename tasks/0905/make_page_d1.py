"""The picture page of the passenger trains (task 0905d1): ``~/venv/bin/python tasks/0905/make_page_d1.py`` reads ``tasks/0905_page/d1/img`` and ``measured.json`` and writes ``index.html``.
The pictures: ``bash tasks/0905/coach_pictures.sh``; the numbers: ``--measure`` (tests/coach_measure.py, a minute)."""
import html
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAGE = os.path.join(ROOT, "tasks/0905_page/d1")
MEASURED = os.path.join(PAGE, "measured.json")
if "--measure" in sys.argv:
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import coach_measure as T
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import modular, train_frame as F

    def count(design, level):
        lay = F.FRAME.layout(V.new(V.design(design).kind, design=design))
        return sum(len(q.T) for p in lay.pieces() for q in modular.model_of(p, level, False, F.BUDGET).parts)
    json.dump({"sizes": {d: T.table(d) for d in T.CARS}, "triangles": {d: [count(d, k) for k in ("close", "near", "light")] for d in ("rail_regional_end", "rail_intercity_end", "rail_double_end", "rail_fast_end", "rail_coach", "rail_sleeper")}},
              open(MEASURED, "w"), indent=1)
got = json.load(open(MEASURED))
old = open(os.path.join(ROOT, "tasks/0883_page/b/index.html"), encoding="utf-8").read()                 # the same dress and the same answer bar
style, script = re.search(r"<style>.*?</style>", old, re.S)[0], re.search(r"<script>.*?</script>", old, re.S)[0].replace("0883b", "0905d1")
esc = html.escape


def pic(name, text):
    w, h = subprocess.check_output(["identify", "-format", "%w %h", os.path.join(PAGE, "img", name + ".jpg")], text=True).split()
    return f'<figure><a href="img/{name}.jpg"><img src="img/{name}.jpg" width="{w}" height="{h}" loading="lazy" alt="{esc(text)}"></a><figcaption>{esc(text)}</figcaption></figure>'


def grid(n, *pics):
    return f'<div class="g{n}">' + "".join(pic(*p) for p in pics) + "</div>"


mm = lambda x: f"{x:,}"                                                                                  # noqa: E731
WHERE = {"O": "published", "S": "standard", "P": "photo"}
NAMES = {"rail_regional_end": "Regional train, end car", "rail_intercity_end": "Intercity, end car", "rail_double_end": "Double deck, end car", "rail_double_mid": "Double deck, middle car", "rail_fast_end": "High speed, end car",
         "rail_coach": "Coach", "rail_sleeper": "Sleeping car"}


def table(rows):
    """Real and drawn sizes beside one another."""
    out = ""
    for n, real, ours, off, src, _good in rows:
        r = mm(real) if isinstance(real, int) else f"at least {mm(real[0])}" if real[1] == 9999 else f"{real[0]} – {real[1]}" if n.startswith("Windows") else f"{mm(real[0])} – {mm(real[1])}"
        out += f"<tr><td>{esc(n)}</td><td class=n>{r}</td><td class=n>{mm(ours)}</td><td class=n>{'inside' if not isinstance(real, int) else f'{off:+d}' if off else '0'}</td><td>{WHERE[src]}</td></tr>"
    return f'<div class="t"><table><tr><th>Size</th><th class=n>Real</th><th class=n>Ours</th><th class=n>Off by</th><th>From</th></tr>{out}</table></div>'


def train(k, value, title, text, *grids):
    return f"""<section class="d" id="d{k}"><label class="h"><input type="checkbox" value="{value}" id="ok{k}"><h2>{title}</h2></label><p>{text}</p>{''.join(grids)}
<label class="r">What should change?<input type="text" data-n="{value}" id="say{k}"></label></section>"""


FIELDS = (("Windows", "separate, one dark band, small and high, or none with air grilles; width 0.55 to 2.20 m"), ("Inside", "seats two and two, first class, restaurant, sleeping compartments, empty"), ("People", "a few, many, nobody"),
          ("Doors", "how many, where, how wide; one or two leaves by themselves"), ("Decks and floor", "one or two decks, low floor at the doors or not"), ("Length, width, height", "free; what does not fit is refused with a sentence"),
          ("Nose", "five shapes, on one end, both or none"), ("Lamps", "round or lines of light"), ("Round the screen", "a dark cap up to the roof, or only the screen dark"), ("Coupling", "open, or closed by a cover; automatic, buffers or both"),
          ("Sign over the screen", "Regio 905, Intercity 905, Night 905, Special, dark"), ("Under the floor", "boxes and tanks, or smooth skirts"), ("Toilet window", "none or a white pane"), ("On the roof", "pantographs, air conditioning, cooler, main switch"),
          ("Bogies", "four sorts; one shared between two cars; driven or not"), ("Number and name", "typed; numbers count up along a train"), ("Mark on the side", "Fr, your own logo, a word, nothing"),
          ("Paint", "twelve schemes, every colour free, wear, dirt"))
tri = "".join(f"<tr><td>{NAMES[d]}</td>" + "".join(f"<td class=n>{mm(n)}</td>" for n in ns) + "</tr>" for d, ns in got["triangles"].items())
body = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>0905d1 – Passenger trains</title>
<meta name="claude:search" content="Picture page of passenger trains drawn for Fresing Render: regional, intercity, double deck, high speed, coaches behind a locomotive, night train. Tick what is good, type what should change, copy the answer.">
<meta name="viewport" content="width=device-width,initial-scale=1">{style}</head><body>
<header class="band top"><div class="in"><h1>0905d1 – Passenger trains</h1><p>All six kinds are drawn, each with seats, people and light inside. Tick what is good, write what should change, then press "Copy my answer" at the bottom and paste it in the chat. All pictures: our own drawings, made with
Blender on a test machine without a graphics card. Colours, numbers and names are invented.</p></div></header>
<main class="band"><div class="in">
{train(1, "regional", "Regional train", "Low floor at the doors, two bogies under the end car, one shared between two cars.", pic("regional", "Three cars"),
       grid(2, ("nose", "The nose, with the driver, desk and sign"), ("door", "Door in the low part: two leaves, button, lamp over it"), ("window", "Through the windows"), ("bogie_power", "Driven bogie"), ("roof", "On the roof, and the bellows between two cars"), ("dusk", "Dusk: light inside")))}
{train(2, "intercity", "Intercity", "Long slope of the nose, one dark band of windows, doors at the ends.", pic("intercity", "Three cars"), grid(2, ("nose_slope", "The nose"), ("side", "Middle car from the side"), ("dusk_window", "Second class at dusk"), ("c_dining", "The same car as a restaurant")))}
{train(3, "double deck", "Double deck", "The driver sits half a floor up. Two floors with seats, stairs at the bogies.", pic("double", "Three cars"), grid(2, ("nose_tall", "The nose"), ("double_side", "Middle car from the side")))}
{train(4, "high speed", "High speed", "One train with motors under every car, and one with a power car in front of double deck cars on shared bogies.", pic("fast", "With passengers in the first car"),
       grid(2, ("nose_fast", "The nose, coupling open"), ("c_cover", "The coupling closed, lines of light"), ("fast_power", "Power car with air grilles, double deck cars behind it")))}
{train(5, "coaches", "Coaches behind a locomotive", "Your goods locomotive of 28 December with two coaches. The buffers on the coaches are still the plain ones: the detailed ones come with 0905c1.", pic("hauled", "Locomotive and two coaches"),
       grid(2, ("c_single", "Coach from the side"), ("bogie", "Bogie of a coach"), ("between", "Between two coaches"), ("nose_flat", "Coach with a cab, for pushing a train")))}
{train(6, "night train", "Night train", "Sleeping cars: compartments with three beds, curtains, a corridor on the other side.", pic("night", "Cab car and two sleeping cars"), grid(2, ("dusk_night", "Compartments at dusk")))}
<section class="d" id="d7"><h2>Two more that came with them</h2>{grid(2, ("diesel", "Diesel railcar with a cab at both ends"), ("light", "Light train with a short engine room in the middle"))}</section>
<section class="d" id="d8"><h2>What you can choose</h2><div class="t"><table>{"".join(f"<tr><td><b>{a}</b></td><td>{b}</td></tr>" for a, b in FIELDS)}</table></div>
<h3>Windows and skirts, on the same coach</h3>{grid(3, ("c_small", "Small and high"), ("c_skirt", "Band of glass, smooth skirts"), ("c_grilles", "No windows: air grilles"))}
<h3>Inside, on the same car</h3>{grid(3, ("dusk_window", "Second class"), ("c_first", "First class"), ("c_dining", "Restaurant"))}
<h3>The nose</h3>{grid(2, ("nose", "Round lamps, dark cap"), ("c_mask", "Lines of light, only the screen dark, another sign"))}
<h3>Paint</h3>{grid(4, ("p_one", "One colour"), ("p_swoosh", "Swoosh"), ("p_halves", "Two halves"), ("p_works", "Worn, with dirt"))}</section>
<section class="d" id="d9"><h2>Lighter shapes, and the shape in one grey</h2>{grid(3, ("near", "Normal, used from about 15 m"), ("traffic", "Traffic, used from about 70 m"), ("grey", "Depth without colour"))}
<div class="t"><table><tr><th>Triangles of one car</th><th class=n>Close-up</th><th class=n>Normal</th><th class=n>Traffic</th></tr>{tri}</table></div></section>
<section class="d" id="d10"><h2>Measured</h2><p>All in millimetres. "Photo" means measured by us in a photo, good to about 50 mm. Where the real trains differ among each other, ours lies inside the range. The curves of the noses and the inside are drawn by eye, on purpose like no maker's.</p>
<div class="g2">{"".join(f"<div><h3>{NAMES[d]}</h3>{table(rows)}</div>" for d, rows in got["sizes"].items())}</div></section>
{{REST}}</div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><input type="text" id="note" aria-label="Anything else" placeholder="Anything else"><button id="copy">Copy my answer</button></div></div>{script}</body></html>
"""
rest = os.path.join(PAGE, "rest.html")                                                                   # what is still open, written by hand
body = body.replace("{REST}", open(rest, encoding="utf-8").read() if os.path.exists(rest) else "")
open(os.path.join(PAGE, "index.html"), "w", encoding="utf-8").write(body)
print(len(body), "characters")
