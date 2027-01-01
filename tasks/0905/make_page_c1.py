"""The picture page of the locomotives (task 0905c1): ``~/venv/bin/python tasks/0905/make_page_c1.py`` reads ``tasks/0905_page/c1/img`` and ``measured.json`` and writes ``index.html``.
The pictures: ``tools/train_sheet.py``; the numbers: ``--measure`` (tests/train_measure.py, half a minute)."""
import html
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAGE = os.path.join(ROOT, "tasks/0905_page/c1")
MEASURED = os.path.join(PAGE, "measured.json")
if "--measure" in sys.argv:
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import train_measure as T
    json.dump({n: {"sizes": T.table(m(f"rail_{n}"), rows), "steps": T.steps(f"rail_{n}", deep)} for n, (m, rows, deep) in T.SHEETS.items() if n in ("electric_six", "diesel_six", "shunter_new")}, open(MEASURED, "w"), indent=1)
got = json.load(open(MEASURED))
old = open(os.path.join(ROOT, "tasks/0883_page/b/index.html"), encoding="utf-8").read()                 # the same dress and the same answer bar
style, script = re.search(r"<style>.*?</style>", old, re.S)[0], re.search(r"<script>.*?</script>", old, re.S)[0].replace("0883b", "0905c1")
esc = html.escape


def pic(name, text):
    w, h = subprocess.check_output(["identify", "-format", "%w %h", os.path.join(PAGE, "img", name + ".jpg")], text=True).split()
    return f'<figure><a href="img/{name}.jpg"><img src="img/{name}.jpg" width="{w}" height="{h}" loading="lazy" alt="{esc(text)}"></a><figcaption>{esc(text)}</figcaption></figure>'


def grid(n, *pics):
    return f'<div class="g{n}">' + "".join(pic(*p) for p in pics) + "</div>"


mm = lambda x: f"{x:,}"                                                                                  # noqa: E731
WHERE = {"O": "published", "S": "standard", "P": "photo"}


def table(rows):
    """Real and drawn sizes beside one another."""
    out = ""
    for n, real, ours, off, src, _good in rows:
        r = mm(real) if isinstance(real, int) else f"at least {mm(real[0])}" if real[1] == 9999 else f"{mm(real[0])} – {mm(real[1])}"
        out += f"<tr><td>{esc(n)}</td><td class=n>{r}</td><td class=n>{mm(ours)}</td><td class=n>{'inside' if not isinstance(real, int) else f'{off:+d}' if off else '0'}</td><td>{WHERE[src]}</td></tr>"
    return f'<div class="t"><table><tr><th>Size</th><th class=n>Real</th><th class=n>Ours</th><th class=n>Off by</th><th>From</th></tr>{out}</table></div>'


def links(*rows):
    return " · ".join(f'<a href="{u}" target="_blank" rel="noopener">{t}</a>' for u, t in rows)


C = "https://commons.wikimedia.org/wiki/File:"
E = ((C + "Baureihe_151_144-3.JPG", "corner"), (C + "151-129.jpg", "corner, another one"), ("https://commons.wikimedia.org/wiki/Category:DB_Class_151", "many more"))
D = ((C + "Classe_66_-_52648031937.jpg", "corner"), (C + "6613_%28Class_66%29_der_ERS-Railways_zwischen_Wiesbaden-Schierstein_und_Niederwalluf.jpg", "side"))
S = ((C + "Vossloh_G6_Dresden_Hauptbahnhof.jpg", "corner"), (C + "Schweerbau_650_110_Nienburg_2107270602.jpg", "corner, another one"), (C + "G6_0650_076-9_1.jpg", "side"))


def section(n, value, title, text, real, top, *rest):
    """One locomotive: a box to tick, its large picture, its groups of pictures, a line to write in."""
    return f"""<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{value}"><h2>{title}</h2></label>
<p>{text} Photos of the real one to hold beside it: {links(*real)}.</p>
{pic(*top)}{"".join(f"<h3>{h}</h3>" + (f"<p>{t}</p>" if t else "") + grid(k, *pics) for h, t, k, *pics in rest)}
<label class="r">What should change?<input type="text" data-n="{n}"></label></section>"""


def lighter(k):
    return ("Lamps on, and the lighter shapes", "", 2, (f"{k}_dusk", "Dusk: three white in front"), (f"{k}_near", "Normal shape, used from about 15 m"), (f"{k}_light", "Traffic shape, used from about 70 m"), (f"{k}_grey", "In one grey, to judge the depth"))


body = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>0905c1 – Locomotives</title><meta name="claude:search" content="Pictures of three locomotives built for trains one puts together: a heavy electric one, a diesel for the line and a shunter, with their choices and measured sizes. Tick the good ones, write what should change and copy the answer."><meta name="viewport" content="width=device-width,initial-scale=1">{style}</head><body>
<header class="band top"><div class="in"><h1>0905c1 – Three locomotives</h1><p>A heavy electric one, a diesel for the line and a shunter. Tick the ones that are good, or write what should change, and press Copy my answer. A two-way locomotive for a yard and an old one are still to come.</p></div></header>
<main class="band"><div class="in">
{section(1, "heavy electric", "Heavy electric locomotive, six axles", "The 1970s kind: rounded cabs, windows and air filters high in the side.", E, ("e_corner", "The standard"),
  ("From all sides", "", 2, ("e_side", "From the side"), ("e_face", "From the front"), ("e_cab", "Cab"), ("e_bogie_near", "Bogie with three axles"), ("e_coupling", "Buffers and coupling"), ("e_roof", "Roof"), ("e_rear", "The other end"), ("e_high", "From above")),
  ("To choose", "Number, your own logo or a word on the side, twelve paint schemes with every colour free, two sides, buffers or automatic coupler, one or both pantographs up, ploughs, boxes under the floor, length, dirt.", 2,
   ("e_filters", "Side with air filters all along"), ("e_auto", "Automatic coupler"), ("e_p1", "Stripe along"), ("e_p2", "Cabs in another colour"), ("e_p3", "Two halves")), lighter("e"))}
{section(2, "diesel", "Diesel locomotive for the line, six axles", "Flat cabs under a low round roof, a ribbed side, a radiator at one end and a big fuel tank below.", D, ("d_corner", "The standard"),
  ("From all sides", "", 2, ("d_side", "From the side"), ("d_face", "From the front"), ("d_cab", "Cab"), ("d_bogie_near", "Bogie with three axles"), ("d_coupling", "Buffers and coupling"), ("d_roof", "Roof with fans and hatches"), ("d_rear", "The other end"), ("d_high", "From above")),
  ("To choose", "Number, a name under the cab window, your own logo or a word on the side, twelve paint schemes, air conditioning on the cab, size of the fuel tank, other boxes under the floor, buffers or automatic coupler, length, dirt.", 2,
   ("d_box", "Air conditioning on the cab"), ("d_p1", "Cabs in another colour, with a name typed in"), ("d_p2", "Stripe along"), ("d_p3", "Works locomotive: one colour, worn")), lighter("d"))}
{section(3, "shunter", "Shunter with a hood, three axles", "A cab across the whole width, a long and a short hood, a walkway with rails all round. The diesel and the battery locomotive use the same parts.", S, ("s_corner", "The standard"),
  ("From all sides", "", 2, ("s_side", "From the side"), ("s_face", "From the front"), ("s_cab", "Cab"), ("s_steps", "Steps, rails, lamps"), ("s_hood", "Radiator and fan"), ("s_door", "Cab door, short hood"), ("s_frame", "Frame and axles"), ("s_top", "From above"), ("s_rear", "The other end")),
  ("To choose", "Where the cab stands and how long it is, height and width of the hoods, two to six axles or two bogies, deep or shallow frame, number, your own logo or a word, twelve paint schemes, buffers or automatic coupler, length, dirt.", 2,
   ("s_p1", "Cab in another colour"), ("s_p2", "Cab in the middle"), ("s_p3", "Cab at the rear, worn"), ("s_four", "The same parts as a four-axle diesel on bogies")), lighter("s"))}
<section class="d" id="d4"><h2>Measured</h2><p>All in millimetres. "Photo" means measured by us in a photo, good to about 50 mm.</p>
<div class="g2"><div><h3>Heavy electric</h3>{table(got["electric_six"]["sizes"])}</div><div><h3>Diesel</h3>{table(got["diesel_six"]["sizes"])}</div></div><h3>Shunter</h3>{table(got["shunter_new"]["sizes"])}</section></div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><input type="text" id="note" aria-label="Anything else" placeholder="Anything else"><button id="copy">Copy my answer</button></div></div>{script}</body></html>
"""
open(os.path.join(PAGE, "index.html"), "w", encoding="utf-8").write(body)
print(len(body), "characters")
