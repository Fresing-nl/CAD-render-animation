"""Task 0890c: writes c/index.html – the three platforms on pontoons; pictures in c/img/ (tools/ship_pictures.py), tables from c/measured.json and c/numbers.json (measure_ships.py platforms).

    ~/venv/bin/python tasks/0890_page/make_page_c.py"""
import json
import os

import make_page_b as P
from make_page_b import e, img, pair, table

C = P.B = os.path.join(P.HERE, "c")
REAL = (("Crane vessel", (("201.6 m, leaving Rotterdam", "https://commons.wikimedia.org/wiki/File:Thialf_(ship,_1985)_leaving_Port_of_Rotterdam_photo_1.JPG"), ("The same one: more photos", "https://commons.wikimedia.org/wiki/Category:Thialf_(ship,_1985)"),
                          ("The largest, 220 m", "https://commons.wikimedia.org/wiki/Category:Sleipnir_(ship,_2019)"), ("A small one, 137 m", "https://commons.wikimedia.org/wiki/Category:Balder_(ship,_1978)"))),
        ("Drilling platform", (("Many of them", "https://commons.wikimedia.org/wiki/Category:Semi-submersibles"), ("Sizes of one of 112 m", "https://en.wikipedia.org/wiki/Deepwater_Horizon"))),
        ("Living quarters", (("The one she is measured by", "https://www.floatel.no/fleet/floatel-endurance"), ("Sizes of another one, with its gangway", "https://www.prosafe.com/wp-content/uploads/2019/09/Spec-Sheet-Safe-Boreas.pdf"))))


def links(k):
    return "<ul>" + "".join(f'<li><a href="{u}">{e(t)}</a></li>' for t, u in REAL[k][1]) + "</ul>"


def rows(q):
    return "".join(pair(*(a, b)) if b else f'<div class="one">{img(*a)}</div>' for a, b in q)


def section(n, title, says, blocks, sizes, after=""):
    return f"""<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{e(title.lower())}"><h2>{n} · {e(title)}</h2></label>
<p>{says} Tick the box if she is good, or write what gives her away.</p>
<input type="text" data-n="{n}" placeholder="A remark on the {e(title.lower())} (optional)" aria-label="A remark on the {e(title.lower())}">
{"".join(f"<h3>{e(h)}</h3>{rows(q)}" for h, q in blocks)}{after}
<h3>Beside a real one</h3>{sizes}<p>Real ones:</p>{links(n - 1)}</section>"""


def sizes(start):
    got = [r for r in json.load(open(os.path.join(C, "measured.json"))) if r[0].startswith(start)]
    return table([(k.split(": ")[1][:1].upper() + k.split(": ")[1][1:], f"{r:.1f} m", f"{o:.1f} m", f"{(o - r) / r * 100:+.1f} %") for k, r, o in got], ("Size", "Real", "Ours", "Difference"))


def main():
    n = json.load(open(os.path.join(C, "numbers.json")))
    review = open(os.path.join(C, "review.html")).read()
    tri = table([(k, *(f"{q:,}" for q in v[:4])) for k, v in n["triangles"].items()] + [("Limit", *(f"{q:,}" for q in P.LIMITS))], ("Platform", "Close-up", "Normal", "Light", "Far"))
    fig = table([(k, f"{t:.1f} m", f"{w:,} t", f"{g:.1f} m", f"{a:.0f} m") for k, t, w, g, a in n["figures"]], ("Platform", "Draught", "Weight", "Stability (GM)", "Highest point over the water"))
    crane = section(1, "Crane vessel", "201.6 m long and 88 m wide, two cranes of 7,000 t.", (
        ("At sea, booms in their rests", ((("crane_bow.jpg", "Bow quarter", True), ("crane_stern.jpg", "Stern quarter", True)), (("crane_side.jpg", "Side"), ("crane_above.jpg", "From above")))),
        ("Sunk deep and at work", ((("crane_works.jpg", "Both booms up, a module of a platform hanging in the hooks"), None), (("crane_hook.jpg", "Hooks, ropes and the module"), ("crane_anchors.jpg", "Anchor wires at the stern column")))),
        ("Close by", ((("crane_crane.jpg", "One of the great cranes"), ("crane_crane_house.jpg", "Its machine house on the ring")), (("crane_crane_cabin.jpg", "The driver's cabin"), ("crane_gallery.jpg", "Gallery and open places in her side")),
                      (("crane_bridge.jpg", "Bridge"), ("crane_wheelhouse.jpg", "Inside of the bridge")), (("crane_helideck.jpg", "Helicopter deck on its struts"), ("crane_lifeboat.jpg", "Lifeboats")), (("crane_deck_low.jpg", "On the free deck"), ("crane_under.jpg", "Between the columns, under the deck")))),
        ("At dusk", ((("crane_dusk.jpg", "Lamps and cabins lit"), None),)),
        ("Beside a quay, with a person and a truck", ((("crane_scale.jpg", "The person is 1.75 m tall, the truck an ordinary tractor unit"), None),)),
        ("Out of the water, and all in grey", ((("crane_dry_bow.jpg", "Pontoons, columns and braces"), ("crane_dry_stern.jpg", "Thrusters under the pontoons")), (("crane_grey.jpg", "Only the shape"), ("crane_grey_crane.jpg", "The crane")))),
        ("The smallest and the largest, and at Normal", ((("crane_small.jpg", "130 m"), ("crane_large.jpg", "225 m")), (("crane_near.jpg", "201.6 m, drawn at Normal"), ("crane_one.jpg", "With one crane"))))), sizes("Crane vessel"))
    drill = section(2, "Drilling platform", "112 m long and 78 m wide on four columns.", (
        ("At sea", ((("drill_bow.jpg", "Bow quarter"), ("drill_stern.jpg", "Stern quarter")), (("drill_side.jpg", "Side"), ("drill_above.jpg", "From above")))),
        ("Sunk deep and at work", ((("drill_works.jpg", "The pipe hangs through her into the sea, the arms that burn off oil and gas are out"), None), (("drill_moonpool.jpg", "The hole goes right through her: seen from the water"), ("drill_burner.jpg", "Burner arm")))),
        ("Close by", ((("drill_derrick.jpg", "Tower"), ("drill_drill_floor.jpg", "Drill floor")), (("drill_pipes.jpg", "Pipe racks and slide"), ("drill_post_crane.jpg", "Deck crane")), (("drill_bridge.jpg", "Bridge"), ("drill_wheelhouse.jpg", "Inside of the bridge")),
                      (("drill_column.jpg", "Column: draught marks, ladder, fenders"), ("drill_lifeboat.jpg", "Lifeboats")))),
        ("At dusk", ((("drill_dusk.jpg", "Every lamp of the tower lit"), None),)),
        ("Beside a quay, out of the water, and all in grey", ((("drill_scale.jpg", "With a person and a truck"), ("drill_dry_bow.jpg", "Pontoons and columns")), (("drill_grey.jpg", "Only the shape"), ("drill_grey_deck.jpg", "Tower and deck")))),
        ("The smallest and the largest", ((("drill_small.jpg", "92 m"), ("drill_large.jpg", "135 m")),))), sizes("Drilling platform"))
    living = section(3, "Living quarters", "106 m long, cabins for hundreds of people, a gangway to the platform beside her.", (
        ("At sea", ((("living_bow.jpg", "Bow quarter"), ("living_stern.jpg", "Stern quarter")), (("living_side.jpg", "Side"), ("living_above.jpg", "From above")))),
        ("Sunk deep and at work", ((("living_gangway.jpg", "The gangway slid out over the side"), ("living_gangway_in.jpg", "On the gangway")),)),
        ("Close by", ((("living_lifeboat.jpg", "Lifeboats in a row"), ("living_deck_low.jpg", "On deck")), (("living_stores.jpg", "Stores: containers, tanks, baskets"), ("living_helideck.jpg", "Helicopter deck")), (("living_bridge.jpg", "Bridge"), ("living_column.jpg", "Column with its boat landing")))),
        ("At dusk", ((("living_dusk_bow.jpg", "Cabins lit"), None),)),
        ("Beside a quay, out of the water, and all in grey", ((("living_scale.jpg", "With a person and a truck"), ("living_dry_stern.jpg", "Thrusters under the pontoons")), (("living_grey.jpg", "Only the shape"), ("living_grey_house.jpg", "The house")))),
        ("The smallest and the largest", ((("living_small.jpg", "92 m"), ("living_large.jpg", "125 m")),))), sizes("Living quarters"))
    body = f"""{crane}{drill}{living}
<section class="d"><h2>What you can choose</h2><ul>
<li><b>Any length:</b> crane vessel 130 to 225 m, drilling platform 92 to 135 m, living quarters 92 to 125 m; breadth, depth, floors, columns, height of the tower, length of boom and gangway follow, or you set them.</li>
<li><b>High as she travels, or sunk deep to work.</b> Drill pipe, burner arms and gangway follow by themselves, or you set each one. You lift the booms of the great cranes yourself.</li>
<li><b>What stands on deck:</b> one or two great cranes, what hangs in the hooks, deck cranes, lifeboats, stores, helicopter deck, and a jacket, stores or a part of a plant as load.</li>
<li><b>What moves:</b> the great cranes and deck cranes turn and lift, the gangway turns, lifts and slides out. A test turns and lifts every crane and finds it free of everything else.</li></ul>
<p>Longer ones get more columns, plates, windows and boats; nothing is stretched. How she floats is worked out from her shape and weight; this is no stability calculation.</p></section>
<section class="d"><h2>How they float</h2>{fig}<p>Weight at each draught is what she and the water in her tanks weigh together. Air draught for the smallest and largest differs.</p>
<h3>Someone who did not build them tried to find fault</h3>{review}
<h3>Triangles</h3>{tri}<p>Rails, doors, windows and lamps are drawn once and repeated up to {max(v[4] for v in n["triangles"].values()):,} times; they are not in this table.</p></section>"""
    page = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Big ships: platforms on pontoons</title><meta name="claude:search" content="Pictures of three invented semi-submersible platforms for approval: a crane vessel, a drilling platform and living quarters; at sea, sunk to work, at dusk, out of the water and in grey, with measured sizes beside real ones. Tick a box or write a remark, then copy the answer."><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<style>{P.STYLE}{P.MORE}</style></head><body>"
            '<header class="band top"><div class="in"><h1>Big ships: platforms on pontoons</h1><p>A crane vessel, a drilling platform and living quarters, all invented. The pictures are made with the web machine’s processor; sea, sky and quay are only for these pictures. Click a picture to see it large.</p></div></header>'
            f'<main class="band"><div class="in">{body}</div></main><div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><script>{P.SCRIPT.replace("__TASK__", json.dumps("0890c"))}</script></body></html>\n')
    open(os.path.join(C, "index.html"), "w").write(page)


if __name__ == "__main__":
    main()
