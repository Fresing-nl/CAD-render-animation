"""Task 0890c: writes c/index.html – the three platforms on pontoons; pictures in c/img/ (tools/ship_pictures.py), tables from c/measured.json and c/numbers.json (measure_ships.py platforms).

    ~/venv/bin/python tasks/0890_page/make_page_c.py"""
import json
import os
import re

import make_page_b as P
from make_page_b import e, img, pair, table

C = P.B = os.path.join(P.HERE, "c")
REAL = (("Crane vessel", (("201.6 m, leaving Rotterdam", "https://commons.wikimedia.org/wiki/File:Thialf_(ship,_1985)_leaving_Port_of_Rotterdam_photo_1.JPG"), ("The same one: more photos", "https://commons.wikimedia.org/wiki/Category:Thialf_(ship,_1985)"),
                          ("The largest, 220 m", "https://commons.wikimedia.org/wiki/Category:Sleipnir_(ship,_2019)"), ("A small one, 137 m", "https://commons.wikimedia.org/wiki/Category:Balder_(ship,_1978)"))),
        ("Drilling platform", (("Many of them", "https://commons.wikimedia.org/wiki/Category:Semi-submersibles"), ("Sizes of one of 112 m", "https://en.wikipedia.org/wiki/Deepwater_Horizon"))),
        ("Living quarters", (("The one she is measured by", "https://www.floatel.no/fleet/floatel-endurance"), ("Sizes of another one, with its gangway", "https://www.prosafe.com/wp-content/uploads/2019/09/Spec-Sheet-Safe-Boreas.pdf"))))


def links(k):
    """The first round's links, and the photos the fifteen differences come from (their list stands in REF-ships.md)."""
    ref = open(os.path.join(P.HERE, "..", "0890", "REF-ships.md"), encoding="utf-8").read().split("### Photos used for round 2")[1].split("Not opened:")[0]
    mine = re.findall(r"^\d+\. \[.*?\]\((https://\S+)\) – (.+)$", re.split(r"^\*\*.+\*\*$", ref, flags=re.M)[k + 1], re.M)
    line = lambda q: "<ul>" + "".join(f'<li><a href="{e(u)}">{e(t[:1].upper() + t[1:])}</a></li>' for t, u in q) + "</ul>"      # noqa: E731
    return f"{line(REAL[k][1])}<p>The photos the last round's differences come from:</p>{line([(t, u) for u, t in mine])}"


def rows(q):
    return "".join(pair(*(a, b)) if b else f'<div class="one">{img(*a)}</div>' for a, b in q)


FOUR = ("Meant to reach", "Reached", "Not part of it", "Next")
KNOWN = "The button for these ships in the app comes with 0890f and 0890g."
NEXT = "With your OK she is tested once more in full and goes into the app."
LINES = {1: ("A crane vessel you can film from 3 metres, with cranes that work as real ones do.",
             "Your point, how the cables run: every rope runs from its drum over its wheels to its hook, and stays on them when the boom goes up, down or round. Your point, more details: the list below.",
             "The ropes that keep a hook block from swinging, the locks of a resting boom, and the winches for the anchor wires inside her. A boom has to be lifted out of its rest before you turn the crane; the button will see to that. " + KNOWN, NEXT),
         2: ("A drilling platform you can film from 3 metres.",
             "Your points: the drill line, the wires that hold the great pipe and the ropes of the deck cranes run without a gap. More details, mostly on the drill floor and in the tower.",
             "The machines on the drill floor stand still. The ends of the pipes in the racks are plain. " + KNOWN, NEXT),
         3: ("Living quarters at sea, with a gangway to the platform beside her, that you can film from 3 metres.",
             "Your points: the ropes of deck crane, gangway and lifeboats run over their wheels and follow what moves. More details at the gangway, the entrance and the galleries, and lifeboats on slides as a second choice.",
             "Furnished rooms behind the windows. The gangway reaches 28 m, the real one I measured against 38 m. " + KNOWN, NEXT)}


def four(n):
    return '<ul class="four">' + "".join(f"<li><b>{a}:</b> {e(b)}</li>" for a, b in zip(FOUR, LINES[n])) + "</ul>"


def differences(n):
    got = json.load(open(os.path.join(C, "rows.json")))[n - 1]
    line = lambda a, b, c, d: f"<li><b>{e(d)}</b> · {e(b)}" + (f" Now: {e(c)}" if d != "Not done" or not c.startswith("not built") else "") + f" <small>({e(a)})</small></li>"      # noqa: E731
    return "<h3>What stood out beside real ones, and what became of it</h3><p>The numbers are those of the lead’s list.</p><ul>" + "".join(line(*q) for q in got) + "</ul>"


def section(n, title, says, blocks, sizes, after=""):
    return f"""<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{e(title.lower())}"><h2>{n} · {e(title)}</h2></label>
{four(n)}<p>{says} Tick the box if she is good, or write what gives her away.</p>
<input type="text" data-n="{n}" placeholder="A remark on the {e(title.lower())} (optional)" aria-label="A remark on the {e(title.lower())}">
{"".join(f"<h3>{e(h)}</h3>{rows(q)}" for h, q in blocks)}{after}{differences(n)}
<h3>Beside a real one</h3>{sizes}<p>Real ones:</p>{links(n - 1)}</section>"""


def sizes(start):
    got = [r for r in json.load(open(os.path.join(C, "measured.json"))) if r[0].startswith(start)]
    return table([(k.split(": ", 1)[1][:1].upper() + k.split(": ", 1)[1][1:], f"{r:.1f} m", f"{o:.1f} m", f"{(o - r) / r * 100:+.1f} %") for k, r, o in got], ("Size", "Real", "Ours", "Difference"))


def main():
    n = json.load(open(os.path.join(C, "numbers.json")))
    review = open(os.path.join(C, "review.html")).read()
    tri = table([(k, *(f"{q:,}" for q in v[:4])) for k, v in n["triangles"].items()] + [("Limit for these three", "500,000", *(f"{q:,}" for q in P.LIMITS[1:]))], ("Platform", "Close-up", "Normal", "Light", "Far"))
    fig = table([(k, f"{t:.1f} m", f"{w:,} t", f"{g:.1f} m", f"{a:.0f} m") for k, t, w, g, a in n["figures"]], ("Platform", "Draught", "Weight", "Stability (GM)", "Highest point over the water"))
    crane = section(1, "Crane vessel", "201.6 m long and 88 m wide, two cranes of 7,000 t.", (
        ("Your point: how the cables run", ((("crane_r_fan.jpg", "Boom up: the wires that hold it, from the mast to the boom"), ("crane_r_up.jpg", "One boom up, the other in its rest")), (("crane_r_deck.jpg", "Drums, and the ropes on their way up"), ("crane_r_heads.jpg", "Boom heads in their rests: two main hooks, a smaller one, a single rope")), (("crane_works.jpg", "Both booms up, a module of a platform hanging in the hooks", True), None), (("crane_r_sling.jpg", "Slings and shackles on the load"), ("crane_hook.jpg", "Hooks, ropes and the module")))),
        ("Your point: more details", ((("crane_r_rest.jpg", "Both cranes at rest over the free deck"), None), (("crane_c_deck.jpg", "The free deck, from 25 m"), None), (("crane_c_column.jpg", "A column: rust, timbers, an air-filled fender, ladders with cages"), ("crane_c_bay.jpg", "The open places in her side")), (("crane_c_house.jpg", "A great crane: machines, cabin, yellow rails"), ("crane_c_heli.jpg", "Helicopter deck, bridge and cranes")), (("crane_c_foot.jpg", "The foot of a great crane, with the rail along the edge"), ("crane_c_hoses.jpg", "Under the edge of the deck")))),
        ("Clean, worn and other colours", ((("crane_l_clean.jpg", "New: wear at 0 %"), ("crane_l_worn.jpg", "Many years at sea: wear at 100 %")), (("crane_l_red.jpg", "Red and cream, wear as in the other pictures (35 %)"), ("crane_l_black.jpg", "Black and white")))),
        ("At sea, booms in their rests", ((("crane_bow.jpg", "Bow quarter", True), ("crane_stern.jpg", "Stern quarter", True)), (("crane_side.jpg", "Side"), ("crane_above.jpg", "From above")))),
        ("Her anchor wires", ((("crane_anchors.jpg", "Over their wheels, down the stern column and out"), None),)),
        ("Close by", ((("crane_crane.jpg", "One of the great cranes"), ("crane_crane_house.jpg", "Its machine house on the ring")), (("crane_crane_cabin.jpg", "The driver's cabin"), ("crane_gallery.jpg", "Gallery and open places in her side")),
                      (("crane_bridge.jpg", "Bridge"), ("crane_wheelhouse.jpg", "Inside of the bridge")), (("crane_helideck.jpg", "Helicopter deck on its struts"), ("crane_lifeboat.jpg", "Lifeboats")), (("crane_deck_low.jpg", "On the free deck"), ("crane_under.jpg", "Between the columns, under the deck")))),
        ("At dusk", ((("crane_dusk.jpg", "Lamps and cabins lit"), None),)),
        ("Beside a quay, with a person and a truck", ((("crane_scale.jpg", "The person is 1.75 m tall, the truck an ordinary tractor unit"), None),)),
        ("Out of the water, and all in grey", ((("crane_dry_bow.jpg", "Pontoons, columns and braces"), ("crane_dry_stern.jpg", "Thrusters under the pontoons")), (("crane_grey.jpg", "Only the shape"), ("crane_grey_crane.jpg", "The crane")))),
        ("The smallest and the largest, and at Normal", ((("crane_small.jpg", "130 m"), ("crane_large.jpg", "225 m")), (("crane_near.jpg", "201.6 m, drawn at Normal"), ("crane_one.jpg", "With one crane"))))), sizes("Crane vessel"))
    drill = section(2, "Drilling platform", "112 m long and 78 m wide on four columns.", (
        ("Your point: how the cables run", ((("drill_r_wires.jpg", "Under the drill floor: the wires that hold the great pipe"), ("drill_r_tower.jpg", "The wheels in the top of the tower")), (("drill_post_crane.jpg", "Deck crane"), None))),
        ("Your point: more details", ((("drill_r_table.jpg", "On the drill floor"), ("drill_r_mud.jpg", "Where the mud comes back")), (("drill_c_roof.jpg", "The roofs beside the drill floor"), None), (("drill_c_floor.jpg", "Pipe racks and the house"), ("drill_c_walk.jpg", "The walk round the tower")), (("drill_c_side.jpg", "Her side, with reels and hoses for supply ships"), ("drill_c_deck.jpg", "Along the edge of the deck")))),
        ("Clean, worn and other colours", ((("drill_l_clean.jpg", "New: wear at 0 %"), ("drill_l_worn.jpg", "Many years at sea: wear at 100 %")), (("drill_l_sky.jpg", "Light blue and cream, wear as in the other pictures (35 %)"), ("drill_l_white.jpg", "All white")))),
        ("At sea", ((("drill_bow.jpg", "Bow quarter"), ("drill_stern.jpg", "Stern quarter")), (("drill_side.jpg", "Side"), ("drill_above.jpg", "From above")))),
        ("Sunk deep and at work", ((("drill_works.jpg", "The pipe hangs through her into the sea, the arms that burn off oil and gas are out"), None), (("drill_moonpool.jpg", "The hole goes right through her: seen from the water"), ("drill_burner.jpg", "Burner arm")))),
        ("Close by", ((("drill_derrick.jpg", "Tower"), ("drill_drill_floor.jpg", "Drill floor")), (("drill_pipes.jpg", "Pipe racks and slide"), None), (("drill_bridge.jpg", "Bridge"), ("drill_wheelhouse.jpg", "Inside of the bridge")),
                      (("drill_column.jpg", "Column: draught marks, ladder, fenders"), ("drill_lifeboat.jpg", "Lifeboats")))),
        ("At dusk", ((("drill_dusk.jpg", "Every lamp of the tower lit"), None),)),
        ("Beside a quay, out of the water, and all in grey", ((("drill_scale.jpg", "With a person and a truck"), ("drill_dry_bow.jpg", "Pontoons and columns")), (("drill_grey.jpg", "Only the shape"), ("drill_grey_deck.jpg", "Tower and deck")))),
        ("The smallest and the largest", ((("drill_small.jpg", "92 m"), ("drill_large.jpg", "135 m")),))), sizes("Drilling platform"))
    living = section(3, "Living quarters", "106 m long, cabins for hundreds of people, a gangway to the platform beside her.", (
        ("Your point: how the cables run", ((("living_r_falls.jpg", "Lifeboats on their ropes"), ("living_r_mouth.jpg", "The gangway: ropes, rollers and rams")),)),
        ("Your point: more details", ((("living_r_gate.jpg", "The end of the gangway"), ("living_r_door.jpg", "The way in from the deck")), (("living_r_slides.jpg", "The other choice: lifeboats on slides"), None), (("living_c_side.jpg", "Her side: open places, hoses, lifeboats"), None), (("living_c_gallery.jpg", "The galleries along the cabins"), ("living_c_roof.jpg", "On the roof")), (("living_c_deck.jpg", "On deck"), ("living_c_wing.jpg", "Air plant beside the upper floors")))),
        ("Clean, worn and other colours", ((("living_l_clean.jpg", "New: wear at 0 %"), ("living_l_worn.jpg", "Many years at sea: wear at 100 %")), (("living_l_green.jpg", "Green and cream, wear as in the other pictures (35 %)"), ("living_l_orange.jpg", "Orange and white")))),
        ("At sea", ((("living_bow.jpg", "Bow quarter"), ("living_stern.jpg", "Stern quarter")), (("living_side.jpg", "Side"), ("living_above.jpg", "From above")))),
        ("Sunk deep and at work", ((("living_gangway.jpg", "The gangway slid out over the side"), ("living_gangway_in.jpg", "On the gangway")),)),
        ("Close by", ((("living_lifeboat.jpg", "Lifeboats in a row"), ("living_deck_low.jpg", "On deck")), (("living_stores.jpg", "Stores: containers, tanks, baskets"), ("living_helideck.jpg", "Helicopter deck")), (("living_bridge.jpg", "Bridge"), ("living_column.jpg", "Column with its boat landing")))),
        ("At dusk", ((("living_dusk_bow.jpg", "Cabins lit"), None),)),
        ("Beside a quay, out of the water, and all in grey", ((("living_scale.jpg", "With a person and a truck"), ("living_dry_stern.jpg", "Thrusters under the pontoons")), (("living_grey.jpg", "Only the shape"), ("living_grey_house.jpg", "The house")))),
        ("The smallest and the largest", ((("living_small.jpg", "92 m"), ("living_large.jpg", "125 m")),))), sizes("Living quarters"))
    body = f"""<section class="d"><h2>New since the last time</h2><p>You wrote: <b>“More details, look at real ones”</b> and <b>“And check how the cables run for the cranes”</b>.</p><ul>
<li><b>The cables:</b> you were right, many did not work. The wires that hold a great boom up ended in the air once it was lifted, and the hoist ropes stopped half way. Now each rope runs from its drum over its wheels to its hook, for all cranes, the drilling tower, the gangway and the lifeboats. When you lift or turn a boom, ropes, hooks and load follow by themselves.</li>
<li><b>More details:</b> a list was made from photos and drawings of real ones. What could not work came first, then what changes the picture most. Each platform below shows what is done and what is not.</li>
<li><b>Something new to choose:</b> lifeboats on slides, for the living quarters.</li></ul></section>{crane}{drill}{living}
<section class="d"><h2>What you can choose</h2><ul>
<li><b>Any length:</b> crane vessel 130 to 225 m, drilling platform 92 to 135 m, living quarters 92 to 125 m; breadth, depth, floors, columns, height of the tower, length of boom and gangway follow, or you set them.</li>
<li><b>High as she travels, or sunk deep to work.</b> Drill pipe, burner arms and gangway follow by themselves, or you set each one. You lift the booms of the great cranes yourself; ropes, hooks and load follow.</li>
<li><b>What stands on deck:</b> one or two great cranes, what hangs in the hooks, deck cranes, lifeboats on ropes or on slides, stores, helicopter deck, and a jacket, stores or a part of a plant as load.</li>
<li><b>Colours and wear:</b> eight sets of colours, the company's or your own; new and clean, worn, or anything between.</li>
<li><b>What moves:</b> the great cranes and deck cranes turn and lift, the gangway turns, lifts and slides out. A test turns and lifts every crane and finds it free of everything else.</li></ul>
<p>Longer ones get more columns, plates, windows and boats; nothing is stretched. How she floats is worked out from her shape and weight; this is no stability calculation.</p></section>
<section class="d"><h2>How they float</h2>{fig}<p>Weight at each draught is what she and the water in her tanks weigh together.</p>
<h3>Someone who did not build them tried to find fault</h3>{review}
<h3>Triangles</h3>{tri}<p>Rails, doors, windows and lamps are drawn once and repeated up to {max(v[4] for v in n["triangles"].values()):,} times; they are not in this table.</p></section>"""
    page = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Big ships: platforms on pontoons</title><meta name="claude:search" content="Pictures of three invented semi-submersible platforms for approval: a crane vessel, a drilling platform and living quarters; at sea, sunk to work, at dusk, out of the water and in grey, with measured sizes beside real ones. Tick a box or write a remark, then copy the answer."><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<style>{P.STYLE}{P.MORE}.four{{background:var(--card,rgba(127,127,127,.10));border-radius:8px;padding:12px 16px 12px 32px}}</style></head><body>"
            '<header class="band top"><div class="in"><h1>Big ships: platforms on pontoons</h1><p>A crane vessel, a drilling platform and living quarters, all invented. The pictures are made with the web machine’s processor; sea, sky and quay are only for these pictures. Click a picture to see it large.</p></div></header>'
            f'<main class="band"><div class="in">{body}</div></main><div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><script>{P.SCRIPT.replace("__TASK__", json.dumps("0890c"))}</script></body></html>\n')
    open(os.path.join(C, "index.html"), "w").write(page)


if __name__ == "__main__":
    main()
