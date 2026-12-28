"""The picture page of the goods wagons (task 0905c2): ``~/venv/bin/python tasks/0905/c2_page.py [--measure]`` writes ``tasks/0905_page/c2/index.html``.
The pictures: ``c2_pictures.py``; the numbers: ``--measure`` (tests/wagon_measure.py, a minute)."""
import html
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAGE = os.path.join(ROOT, "tasks/0905_page/c2")
MEASURED = os.path.join(PAGE, "measured.json")
NAMES = {"open": "Open wagon", "open_large": "Open wagon, larger", "hopper": "Hopper for coal and ore", "hopper_ballast": "Ballast hopper", "hopper_grain": "Grain hopper", "us_hopper": "American covered hopper", "tank": "Tank wagon, oil and chemicals",
         "tank_gas": "Tank wagon, gas", "us_tank": "American tank wagon", "silo": "Cement silo wagon", "coils": "Coil wagon with hoods", "flat_stakes": "Flat wagon with stakes", "timber": "Timber wagon", "flat_six": "Heavy flat wagon, six axles",
         "sliding_four": "Sliding wall wagon, four axles", "sliding_two": "Sliding wall wagon, two axles", "box_two": "Box wagon", "box_short": "Box wagon, short", "box_four": "Box wagon, four axles"}
if "--measure" in sys.argv:
    sys.path[:0] = [os.path.join(ROOT, "tests"), ROOT]
    import wagon_measure as W
    import train_measure as T
    from fresing_render.core.vehicles import train_frame as F
    data = {}
    for sort in (q for q in W.SORTS if not q.startswith("us_")):
        lay, ps = T.loco(f"rail_{sort}")
        st = F.module("start", sort)
        data[sort] = {"rows": W.sizes(sort) if sort in W.REAL else [], "long": round(float(lay.length) * 1000), "high": round(float(max(q.V[:, 2].max() for p, m in ps if p.module.role != "load" for q in m.parts)) * 1000), "empty": st.tare,
                      "axles": len(lay.axle_list()) if len({round(float(q.x), 2) for q in lay.axle_list()}) == len(lay.axle_list()) else len({round(float(q.x), 2) for q in lay.axle_list()}), "bend": getattr(st, "bend", None), "off": len(W.ink_off(sort))}
    os.makedirs(PAGE, exist_ok=True)
    json.dump(data, open(MEASURED, "w"), indent=1)
got = json.load(open(MEASURED))
old = open(os.path.join(ROOT, "tasks/0883_page/b/index.html"), encoding="utf-8").read()                 # the same dress and the same answer bar
style, script = re.search(r"<style>.*?</style>", old, re.S)[0], re.search(r"<script>.*?</script>", old, re.S)[0].replace("0883b", "0905c2")
esc = html.escape


def pic(name, text):
    w, h = subprocess.check_output(["identify", "-format", "%w %h", os.path.join(PAGE, "img", name + ".jpg")], text=True).split()
    return f'<figure><a href="img/{name}.jpg"><img src="img/{name}.jpg" width="{w}" height="{h}" loading="lazy" alt="{esc(text)}"></a><figcaption>{esc(text)}</figcaption></figure>'


def grid(n, *pics):
    return f'<div class="g{n}">' + "".join(pic(*p) for p in pics) + "</div>"


mm = lambda x: f"{x:,}"                                                                                  # noqa: E731
WHERE = {"O": "published", "S": "maker's sheet", "P": "photo"}
ref = open(os.path.join(ROOT, "tasks/0905/REF-looks.md"), encoding="utf-8").read().split("## The goods wagons (task 0905c2)")[1]
LINK = dict(re.findall(r"\[([^\]]+)\]\((https://commons[^)]+)\)", ref))


def real(*names):
    return "Real ones to hold beside it: " + " · ".join(f'<a href="{LINK[n]}" target="_blank" rel="noopener">{n}</a>' for n in names) + "."


NO_PHOTO = "Drawn from published sizes; I found no free photo to hold beside it."
n = [0]


def section(title, text, *blocks):
    n[0] += 1
    return (f'<section class="d" id="d{n[0]}"><label class="h"><input type="checkbox" value="{esc(title.lower())}"><h2>{esc(title)}</h2></label><p>{text}</p>' + "".join(blocks)
            + f'<label class="r">What should change?<input type="text" data-n="{n[0]}"></label></section>')


facts = "".join(f"<tr><td>{esc(NAMES[s])}</td><td class=n>{mm(d['long'])}</td><td class=n>{mm(d['high'])}</td><td class=n>{d['axles']}</td><td class=n>{d['empty']:g}</td></tr>" for s, d in got.items())
sizes = "".join(f"<tr><td>{esc(NAMES[s])}</td><td>{esc(r[0])}</td><td class=n>{mm(r[1])}</td><td class=n>{mm(r[2])}</td><td class=n>{f'{r[3]:+d}' if r[3] else '0'}</td><td>{WHERE[r[4]]}</td></tr>" for s, d in got.items() for r in d["rows"])
wrong = sum(d["off"] for d in got.values())
assert not wrong, "writing off the metal"
parts = [
    section("Open wagon", real("open wagon", "larger open wagon"), pic("open_corner", "Empty, worn from use"), grid(2, ("open_side", "From the side"), ("open_end", "The end: buffers, coupling, handles"), ("open_door", "Doors and writing"), ("new_corner", "Another colour, new and straight sheets")),
            "<h3>What lies in it</h3>", grid(3, ("open_coal_high", "Coal"), ("open_scrap_high", "Scrap"), ("open_large_high", "Sand, in the larger wagon"))),
    section("Hopper", "Your remark is fixed: the mark now leans with the flap it is on. " + real("coal hopper"), pic("hopper_corner", "Coal and ore: empties itself to both sides"), grid(2, ("hopper_mark", "The mark lies on the leaning flap"), ("hopper_side", "From the side"), ("hopper_end", "The end"), ("hopper_high", "From above")),
            "<h3>Other hoppers</h3><p>" + NO_PHOTO + "</p>", grid(3, ("ballast_corner", "Ballast"), ("grain_corner", "Grain, with a roof"), ("grain_outlet", "Its outlets"))),
    section("Tank wagon", real("tank wagon", "gas tank wagon"), pic("tank_corner", "Oil and chemicals"), grid(2, ("tank_side", "From the side"), ("tank_end", "Ladder, platform and end"), ("tank_plate", "Orange danger plate; it follows what is inside"), ("gas_corner", "Gas: sun shield and orange line"), ("gas_end", "Its platform")),
            "<h3>Other tanks</h3><p>" + NO_PHOTO + "</p>", grid(2, ("silo_corner", "Cement silo"), ("silo_cones", "Its three cones and the pipe under them"))),
    section("Coil wagon", real("coil wagon from the corner", "coil wagon from the side"), pic("coils_corner", "Hoods closed"), grid(3, ("coils_end", "The end"), ("coils_open_corner", "Front hood pushed back"), ("coils_open_coil", "The steel coils under it"))),
    section("Flat wagon", real("flat wagon", "timber wagon") + " Stakes up, down or none.", pic("flat_corner", "Stakes up, with pipes"), grid(2, ("flat_beam", "Stakes, floor, number on the beam"), ("timber_corner", "Timber wagon with logs"), ("six_corner", "Heavy flat wagon with a covered machine, stakes down"), ("six_bogie", "Its bogie with three axles"))),
    section("Closed wagon", real("sliding wall wagon") + " No free photo was found for the box wagon.", pic("sliding_corner", "Sliding walls, four axles"), grid(2, ("sliding_two_corner", "Sliding walls, two axles"), ("sliding_two_end", "Its end and axle"), ("box_corner", "Box wagon with one door"), ("box_end", "Its boards and end"), ("box_short_corner", "The short box wagon"))),
]
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>0905c2 – Goods wagons</title><meta name="viewport" content="width=device-width,initial-scale=1">{style}</head><body>
<header class="band top"><div class="in"><h1>0905c2 – Goods wagons</h1><p>{len(got)} goods wagons in six families, in the look of the container wagon. Tick a family when it is good, or write what should change, and press Copy my answer.</p></div></header>
<main class="band"><div class="in">{"".join(parts)}
<section class="d"><h2>To choose on every wagon</h2><p>Number (typed, or counting up along a train), owner's name, mark (the Fr emblem, your own logo, a word or nothing), paint scheme and colours, wear and dirt, buffers and screw coupling or automatic coupler, bogies, length and height. 
On top of that, what each family shows above: goods, doors, hoods, stakes, ladder, sun shield, roof, straight or dented sheets.</p>
<h3>The lighter shapes</h3>{grid(2, ("open_near_corner", "Normal, used from about 15 m"), ("open_light_corner", "Traffic, used from about 70 m"), ("tank_near_corner", "Normal"), ("tank_light_corner", "Traffic"))}
<h3>Depth, in one grey</h3>{grid(2, ("hopper_grey_end", "Hopper"), ("tank_grey_end", "Tank wagon"))}</section>
<section class="d"><h2>Every wagon</h2><div class="t"><table><tr><th>Wagon</th><th class=n>Length, mm</th><th class=n>Height, mm</th><th class=n>Axles</th><th class=n>Empty, t</th></tr>{facts}</table></div>
<h3>Measured beside the real ones</h3><p>All in millimetres. "Photo" means measured by us in a photo, good to about 50 mm. Every mark, number and text on all {len(got)} wagons was also measured: none stands more than 6 mm off its metal.</p>
<div class="t"><table><tr><th>Wagon</th><th>Size</th><th class=n>Real</th><th class=n>Ours</th><th class=n>Off by</th><th>From</th></tr>{sizes}</table></div>
<h3>Not drawn yet</h3><p>Pocket wagon for trailers, car carrier, self-tipping wagon, low bed wagons, the halves for a very heavy load, tender, field railway tub: they still have the plain shape. The American hopper and tank wagon are half done: they need an American coupler and bogie first, so they are not shown here.</p></section></div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><input type="text" id="note" aria-label="Anything else" placeholder="Anything else"><button id="copy">Copy my answer</button></div></div>{script}</body></html>
"""
open(os.path.join(PAGE, "index.html"), "w", encoding="utf-8").write(page)
print(len(page), "characters")
