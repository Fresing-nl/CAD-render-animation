"""Task 0890b: writes b/index.html – pictures in b/img/ (tools/ship_pictures.py), the tables from b/measured.json and b/numbers.json (measure_ships.py).

    ~/venv/bin/python tasks/0890_page/make_page_b.py"""
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from tools.vehicle_sheet import SCRIPT, STYLE  # noqa: E402

e = html.escape
B = os.path.join(HERE, "b")
MORE = """.two{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:18px}.two figure{margin:0}.one{margin-bottom:18px}h3{font-size:19px;margin:26px 0 10px}
.wide{overflow-x:auto;margin-bottom:18px}table{border-collapse:collapse;font-size:15px;width:100%;max-width:900px}th,td{text-align:left;padding:6px 10px 6px 0;border-bottom:1px solid var(--line);vertical-align:top}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}a{color:light-dark(#1a5fa0,#8cc4f5)}details{margin-bottom:14px}summary{cursor:pointer;font-weight:600;min-height:32px}
ol,ul{margin:0 0 14px;padding-left:22px;max-width:75ch}li{margin-bottom:5px}.top a{color:#a9d3f7}
@media(max-width:800px){.two{grid-template-columns:1fr}body{padding-bottom:210px}h1{font-size:28px}td,th{padding-right:8px;font-size:14px}}"""

SIZES = {}


def size(name):
    from struct import unpack
    d = open(os.path.join(B, "img", name), "rb").read()
    i = 2
    while True:
        k, n = d[i + 1], unpack(">H", d[i + 2:i + 4])[0]
        if 0xC0 <= k <= 0xC3:
            h, w = unpack(">HH", d[i + 5:i + 9])
            return w, h
        i += 2 + n


def img(name, says, first=False):
    w, h = size(name)
    return f'<figure><a href="img/{name}"><img src="img/{name}" width="{w}" height="{h}" {"" if first else "loading=lazy "}alt="{e(says)}"></a><figcaption>{e(says)}</figcaption></figure>'


def pair(*q):
    return f'<div class="two">{"".join(img(*x) for x in q)}</div>'


def table(rows, head):
    return ('<div class="wide"><table><thead><tr>' + "".join(f'<th{" class=n" if k else ""}>{e(h)}</th>' for k, h in enumerate(head)) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f'<td{" class=n" if k else ""}>{e(str(c))}</td>' for k, c in enumerate(r)) + "</tr>" for r in rows) + "</tbody></table></div>")


LINKS = (("The one she is measured by, 217 m: the owner's sheet with drawings and photos", "https://boskalis.com/media/rxyd110d/heavy_transport_vessel_forte.pdf"),
         ("Another one, 218 m, side and top view", "https://boskalis.com/media/0b4awccq/black-marlin.pdf"),
         ("The small one, 173 m", "https://boskalis.com/media/kwzhptp5/transshelf.pdf"),
         ("The largest, 275 m, with its house at the side: 40 photos", "https://commons.wikimedia.org/wiki/Category:Dockwise_Vanguard_(ship,_2012)"),
         ("A tower from close by", "https://commons.wikimedia.org/wiki/File:Dockwise_Vanguard_buoyancy_casings.jpg"),
         ("Loaded ships: 30 photos", "https://commons.wikimedia.org/wiki/Category:Blue_Marlin_(ship,_2000)"))
CAR_LINKS = (("Car carriers by night and day: photos", "https://commons.wikimedia.org/wiki/Category:Car_carriers"),)
REVIEW = """<p>It compared them with a photo and listed what gave her away. This was done before the last changes; the pictures above are from after them.</p>
<ul><li><b>Changed since:</b> the anchor stands out on a thick rim with rust, instead of lying in a neat hole; galleries, stairs and pipes on the bare house behind the wing; rope on the drums and more gear on the foredeck; rust on deck in hard-edged squares where loads stood; matt side instead of a shiny one; smaller figures, signs and windows; fittings on the low side; lashings and stronger supports under the load; mooring lines to the quay; calmer sea with less foam, clearer light.</li>
<li><b>Found by us afterwards:</b> at Normal the bow was crumpled and the cabin windows were closed. Normal is now drawn on its own; the pictures show it.</li>
<li><b>Still less than real:</b> the lifeboat and the towers are smoother and cleaner than real ones, and a real foredeck and house side carry still more small gear.</li></ul>"""
WIDE = 10.0
CAR_REVIEW = """<p>It compared her with three photos. The pictures above are from after the changes.</p>
<ul><li><b>Mended:</b> bow openings with a plate behind them, so that no rope could pass; posts in both doorways; the bow thruster in the bulb; the ramp on a flat wall instead of in a niche; plates too different from each other; letters that touched; a small anchor; wings that did not stand out over her side; a bare top deck.</li>
<li><b>Still less than real:</b> the top edge along her side is sharp, real ones are rounded near the bow; the cars are simple from close by; no winches behind the mooring openings.</li></ul>"""
LIMITS = (400000, 80000, 8000, 400)


def main():
    m, n = json.load(open(os.path.join(B, "measured.json"))), json.load(open(os.path.join(B, "numbers.json")))
    sizes = table([(k, f"{r:.2f} m", f"{o:.2f} m", f"{(o - r) / r * 100:+.1f} %") for k, r, o in m], ("Size", "Real", "Ours", "Difference"))
    tri = table([(k, *(f"{q:,}" for q in v[:4])) for k, v in n["triangles"].items()] + [("Limit", *(f"{q:,}" for q in LIMITS))], ("Ship", "Close-up", "Normal", "Light", "Far"))
    extra = max(v[4] for v in n["triangles"].values())
    links = "".join(f'<li><a href="{u}">{e(t)}</a></li>' for t, u in LINKS)
    car_links = "".join(f'<li><a href="{u}">{e(t)}</a></li>' for t, u in CAR_LINKS)
    body = f"""<section class="d" id="d1"><label class="h"><input type="checkbox" value="1" data-id="heavy transport ship"><h2>3 · Heavy transport ship, 217 m: all pictures</h2></label>
<p>You approved her on 28 December, with the points above. These pictures are new. Tick the box if nothing is left to do.</p>
<input type="text" data-n="1" placeholder="A remark on the heavy transport ship (optional)" aria-label="A remark on the heavy transport ship">
<h3>At sea by day</h3>
{pair(("bow.jpg", "Bow quarter", True), ("stern.jpg", "Stern quarter", True))}{pair(("side.jpg", "Side"), ("above.jpg", "From above"))}
<h3>Bow quarter from the quay, with a person and a truck</h3>
<div class="one">{img("scale.jpg", "On the quay: the person is 1.75 m tall, the truck an ordinary tractor unit")}</div>
<h3>With a load</h3>
{pair(("loaded.jpg", "A platform's steel jacket on her deck"), ("deck_low.jpg", "On deck: timber, steel beams, tubes welded to the deck, wires"))}
<h3>Close by</h3>
{pair(("bridge.jpg", "Bridge"), ("anchor.jpg", "Anchor in its pocket"))}{pair(("foredeck.jpg", "Foredeck: anchor chains and mooring lines"), ("house_side.jpg", "House, galleries and lifeboat"))}{pair(("deck.jpg", "The free deck"), ("tower.jpg", "Tower at the stern"))}
<h3>At dusk</h3>
<div class="one">{img("dusk.jpg", "Cabins and lamps lit")}</div>
<h3>Out of the water</h3>
{pair(("dry_bow.jpg", "Bow with its bulb and thruster tunnels"), ("dry_stern.jpg", "Stern with propellers and rudders"))}
<h3>All in grey: only the shape</h3>
{pair(("grey.jpg", "Close-up"), ("grey_near.jpg", "Normal"))}{pair(("grey_house.jpg", "House, Close-up"), ("grey_house_near.jpg", "House, Normal"))}
<h3>The same in colour</h3>
{pair(("bow.jpg", "Close-up"), ("bow_near.jpg", "Normal"))}
<h3>Other lengths</h3>
{pair(("small.jpg", "173 m, house at the bow"), ("open.jpg", "275 m, open from end to end, house at the side, four towers"))}{pair(("open_house.jpg", "The house at the side, built out over the water"), ("open_above.jpg", "275 m from above"))}
<p>Any length from 140 to 300 m. A longer ship gets more plates, more bollards and more windows; nothing is stretched. Doors, rails and steps keep the size of people. She is made to look right: how she floats is worked out from her shape and weight, but this is no stability calculation.</p>
</section>
<section class="d"><h2>How close she is to the real one</h2><p>Measured in the finished model against the drawings of the real 217 m ship.</p>{sizes}
<p>Her beam lies between those of six real ships, so it is a little larger than that of this one.</p>
<p><b>Different on purpose</b>, so that nobody can name her: colours, name, towers, windows, mast, crane and what stands on deck.</p>
<h3>Someone who did not build her looked at the pictures</h3>{REVIEW}
<h3>Triangles</h3>{tri}<p>Rails, doors, bollards and the like are drawn once and repeated up to {extra:,} times; they are not in this table.</p>
<h3>The real ones</h3><ul>{links}{car_links}</ul></section>"""
    c = table([(k, f"{r:.2f} m", f"{o:.2f} m", f"{(o - r) / r * 100:+.1f} %") for k, r, o in json.load(open(os.path.join(B, "measured_car.json")))], ("Size", "Real", "Ours", "Difference"))
    body = f"""<section class="d" id="d2"><label class="h"><input type="checkbox" value="2" data-id="car carrier"><h2>1 · Car carrier, 200 m and 148 m</h2></label>
<p>New. Tick the box if she is good, or write what gives her away. The work goes on without waiting for your answer; what you write is mended afterwards. The big ships are not in the menus yet.</p>
<input type="text" data-n="2" placeholder="A remark on the car carrier (optional)" aria-label="A remark on the car carrier">
<h3>At sea by day</h3>
{pair(("car_bow.jpg", "Bow quarter", True), ("car_quarter.jpg", "Stern quarter, both ramps folded up", True))}{pair(("car_side.jpg", "Side"), ("car_above.jpg", "From above"))}
<h3>At the quay, both ramps down</h3>
<div class="one">{img("car_ramp_down.jpg", "The big ramp over her quarter lies on the quay, on its wires")}</div>
{pair(("car_side_ramp.jpg", "The small ramp in her side"), ("car_scale.jpg", "The person is 1.75 m tall, the truck an ordinary tractor unit"))}{pair(("car_ropes.jpg", "Ropes at the bow, through their openings"), ("car_ropes_stern.jpg", "Stern from the water side"))}
<h3>A look inside</h3>
{pair(("car_car_deck.jpg", "Through the open door onto the car deck"), ("car_car_deck_in.jpg", "Between the cars"))}
<h3>Close by</h3>
{pair(("car_bridge.jpg", "Bridge over her whole beam"), ("car_bridge_dusk.jpg", "The bridge at dusk"))}{pair(("car_fans.jpg", "Top deck with the housings of the fans"), ("car_lifeboat.jpg", "Lifeboat on its slide"))}
<h3>At dusk, and all in grey</h3>
{pair(("car_dusk.jpg", "Ramps folded, at dusk"), ("car_grey.jpg", "Only the shape"))}
<h3>Out of the water, and the small one</h3>
{pair(("car_dry_bow.jpg", "Bow with its bulb"), ("car_small.jpg", "148 m"))}
<p>Any length from 100 to 270 m. You choose: ramps up, down or none; full of cars, half full or empty; lifeboat; the line between her two paints; the large name. The cars inside are those of the car park for now; they become the new ones when those are ready.</p>
<h3>How close she is to the real ones</h3>{c}<p>The width of the stern ramp is read from photos, not from a drawing: ours is {WIDE} m between its side beams.</p>
<h3>Someone who did not build her looked at the pictures</h3>{CAR_REVIEW}</section>
<section class="d"><h2>2 · What you asked for on the heavy transport ship</h2><ul>
<li><b>Ropes:</b> every rope runs through the middle of its opening. A test measures it on twelve ships from 142 to 299 m, on both sides.</li>
<li><b>Deck crane:</b> new, and it can move now: its boom no longer lies under the wing of the bridge. A test lifts it and turns it all the way round.</li>
<li><b>Lifeboat:</b> new, with its hatches, windows, propeller and davits.</li>
<li><b>Bridge:</b> desks, screens, chairs and people behind the glass, lit from dusk.</li>
<li><b>My own look round:</b> no bare walls on house and towers any more (rain pipes, ribs, lamps, landings, valves), anchors as they are stowed, lamps along the deck, and the thin black strips under the bridge are gone.</li></ul>
{pair(("deck_crane.jpg", "Deck crane, its boom free of the wing"), ("lifeboat.jpg", "Lifeboat"))}{pair(("ropes.jpg", "Ropes through their openings"), ("ropes_on.jpg", "The same from above the rail"))}{pair(("wheelhouse.jpg", "Inside of the bridge, day"), ("wheelhouse_dusk.jpg", "The same at dusk"))}{pair(("house_side.jpg", "House side"), ("tower.jpg", "Tower at the stern"))}
</section>""" + body
    page = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Big ships: the look, proven on two</title><meta name="claude:search" content="Pictures of an invented car carrier and heavy transport ship for approval: at sea, on the quay, with a load, at dusk, out of the water and in grey, with her measured sizes beside a real one. Tick the box if she is good enough or write a remark, then copy the answer line."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{STYLE}{MORE}</style></head><body>'
            '<header class="band top"><div class="in"><h1>Big ships: the look, proven on two</h1><p>The car carrier is new; below her what you asked for on the heavy transport ship. All pictures are made with the web machine’s processor; sea, sky and quay are only for these pictures. Click a picture to see it large.</p></div></header>'
            f'<main class="band"><div class="in">{body}</div></main><div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0890b"))}</script></body></html>\n')
    open(os.path.join(B, "index.html"), "w").write(page)


if __name__ == "__main__":
    main()
