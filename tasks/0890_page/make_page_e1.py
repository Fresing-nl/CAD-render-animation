"""Task 0890e1: writes e1/index.html – pictures in e1/img/<c|s|w>/ (pictures_e1.py), the tables from e1/measured.json and e1/numbers.json (measure_e1.py).

    ~/venv/bin/python tasks/0890_page/make_page_e1.py"""
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..")]
import make_page_b as P  # noqa: E402  (its picture and table pieces)
from tools.vehicle_sheet import SCRIPT, STYLE  # noqa: E402

e = html.escape
P.B = E1 = os.path.join(HERE, "e1")
PHOTO = "https://commons.wikimedia.org/wiki/Category:"
SHIPS = (
    ("w", "Wind-turbine installation ship on legs", "80 to 175 m, here 140 m",
     "Four legs through jacking houses, a large crane round one leg, the house and helicopter deck at the bow, free deck behind.",
     (("ropes", "The crane’s ropes pass the leg on both sides"), ("leg", "Crane round its leg"), ("boom", "The boom passes the house"), ("house", "House, lifeboat and leg from the deck"), ("deck_low", "On deck")),
     (("work", "At work: legs down, hull out of the water, a tower part on the hook"), ("hook", "Towers, blades and machine houses on deck")),
     (("small", "95 m"), ("large", "172 m")),
     "Any length from 80 to 175 m. To choose: 4 or 6 legs, round or lattice; the crane’s lift, reach, side, turn and height of the boom; what hangs on the hook; empty, turbines or foundations on deck.",
     "The legs stand further apart than on the 139 m ship, because each jacking house stands at the deck’s edge. On the larger real ones they stand that far out too. The legs at the bow stand 12 m further aft than on the real one.",
     (("Owner’s sheet with drawing, 139 m", "https://www.vanoord.com/drupal/media/data/default/2024-09/Leaflet%20Aeolus%202023.pdf"), ("Owner’s sheet with drawing, 175 m", "https://www.vanoord.com/drupal/media/data/default/2024-09/Leaflet%20Boreas%202022.PDF"), ("Photos, 139 m", PHOTO + "Aeolus_(ship,_2014)"))),
    ("s", "Service ship with a gangway", "50 to 135 m, here 85 m",
     "The house goes with her turned-back bow; a gangway on a tower lets people step over to a turbine; a low working deck behind.",
     (("tower", "The gangway’s tower with stairs and lift, the gangway in its rest"), ("boat", "Work boat in its davits"), ("stern_deck", "Working deck and boat landing"), ("deck_low", "On deck")),
     (("work", "At work: the gangway out over the side"), ("hook", "The gangway from close by")),
     (("small", "58 m"), ("large", "120 m with helicopter deck")),
     "Any length from 50 to 135 m; under 58 m she has no gangway. To choose: the gangway’s side, turn, height and how far it is out; work boat, boat landing and helicopter deck yes or no; number of floors; deck crane; empty, cargo or containers.",
     "Her maker’s sheet has no side view with sizes, so house and gangway tower are judged by its pictures, not measured.",
     (("Maker’s sheet, 89 m", "https://medialibrary.damen.com/m/48ebb6b32ff481e6/original/product-sheet-csov-9020.pdf"), ("Photos of an 84 m one", PHOTO + "Esvagt_Froude_(ship,_2015)"))),
    ("c", "Construction ship with one large crane", "110 to 230 m, here 180 m",
     "One crane with a tall mast at the stern, its boom in a rest over the deck; house and helicopter deck at the bow.",
     (("foot", "The crane’s foot with its stairs"), ("rest", "The boom in its rest"), ("house", "House, seen from the deck"), ("deck_low", "On deck")),
     (("work", "At work: a foundation on the hook"), ("hook", "Foundations on deck")),
     (("small", "125 m"), ("large", "225 m")),
     "Any length from 110 to 230 m. To choose: the crane’s side, place, lift, reach, turn and height of the boom; what hangs on the hook; a second small crane; empty, foundations or turbines on deck.",
     "She lies between two kinds of real ones: one 211 m long and 46 m wide, one made from a heavy transport ship, 216 by 43 by 13 m (the one in the table). So she is wider and deeper than the second.",
     (("Owner’s sheet with drawing, 216 m", "https://boskalis.com/media/40chrzev/boskalis_heavy_lift_vessels_brochure.pdf"), ("Owner’s folder with the 211 m one", "https://www.heerema.com/hubfs/HMC%20Equipment%20Folder_20211108.pdf"), ("Photos, 216 m", PHOTO + "Bokalift_1_(ship,_2012)_in_Rotterdam"), ("Photos, 211 m", PHOTO + "Aegir_(ship,_2012)_in_Rotterdam"))))


def rows(k, names, first=False):
    q = [(f"{k}/{n}.jpg", t, first) for n, t in names]
    return "".join(P.pair(*q[i:i + 2]) for i in range(0, len(q), 2))


def ship(i, k, name, sizes, what, close, work, other, choose, differ, links, m):
    return f"""<section class="d" id="d{i}"><label class="h"><input type="checkbox" value="{i}" data-id="{e(name.lower())}"><h2>{i} · {e(name)}</h2></label>
<p><b>{e(sizes)}.</b> {e(what)} Tick the box if she is good enough; otherwise say what still gives her away.</p>
<input type="text" data-n="{i}" placeholder="A remark on this ship (optional)" aria-label="A remark on the {e(name.lower())}">
<h3>At sea by day</h3>{rows(k, (("bow", "Bow quarter"), ("stern", "Stern quarter"), ("side", "Side"), ("above", "From above")), i == 1)}
<h3>At work</h3>{rows(k, work)}
<h3>From the quay, with a person and a truck</h3><div class="one">{P.img(f"{k}/scale.jpg", "The person is 1.75 m tall, the truck an ordinary tractor unit")}</div>
<h3>Close by</h3>{rows(k, (("bridge", "Bridge"), ("anchor", "Anchor and bow"), *close))}
<h3>At dusk</h3><div class="one">{P.img(f"{k}/dusk.jpg", "Cabins and lamps lit")}</div>
<h3>Out of the water</h3>{rows(k, (("dry_bow", "Bow"), ("dry_stern", "Stern")))}
<h3>All in grey: only the shape</h3>{rows(k, (("grey", "Close-up"), ("grey_near", "Normal")))}
<h3>Other lengths</h3>{rows(k, other)}<p>{e(choose)}</p>
<h3>Beside a real one</h3>{P.table([(n, f"{r:g} m", f"{o:.1f} m") for n, r, o in m[k]], ("Size", "Real", "Ours"))}<p>{e(differ)}</p>
<ul>{"".join(f'<li><a href="{u}">{e(t)}</a></li>' for t, u in links)}</ul></section>"""


def main():
    m, n = json.load(open(os.path.join(E1, "measured.json"))), json.load(open(os.path.join(E1, "numbers.json")))["triangles"]
    tri = P.table([(k, *(f"{q:,}" for q in v[:4])) for k, v in n.items()] + [("Limit", *(f"{q:,}" for q in P.LIMITS))], ("Ship", "Close-up", "Normal", "Light", "Far"))
    body = """<section class="d"><h2>What you missed on the first ship</h2><p>Here from the start: ropes through the middle of the fairleads, lifeboats with their small parts, cranes with cylinders, hoses, rope, hook block, cab, ladders and a rest for the boom, a bridge you can look into, fewer bare walls.</p>
<p><b>The 2D drawings.</b> The real sizes come from the owners’ and makers’ sheets linked below. Three of them have a side and top view; against those the cranes changed: a thinner foot, a higher mast, booms of the right length.</p>
<p><b>The crane cable through the leg.</b> You were right: it ran straight through. The ropes now pass the leg on both sides and meet ahead of it. A test measures this at four lengths, with round and lattice legs, the boom down and up.</p></section>"""
    body += "".join(ship(i, *q, m) for i, q in enumerate(SHIPS, 1))
    body += f"""<section class="d"><h2>For all three</h2><p>Someone who did not build them looked at the pictures and listed what gave them away. Changed since: mirrored numbers on the legs, black lines under the roofs, stairs that ended under a closed platform, doors without a landing, pipes and ladders in front of windows, a missing rail at the stern, a stern lamp on the ship’s name, no rest for the boom.</p>
<p><b>Still simpler than real:</b> the jacking houses carry less gear outside, the thruster tunnels are plain, and all three are cleaner than a ship after a season at work. They are invented: colours, name, house, mast and crane belong to no real ship. They are made to look right; this is no stability or lifting calculation.</p>
<h3>Triangles</h3>{tri}</section>"""
    page = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Offshore work ships</title><meta name="claude:search" content="Pictures of three invented offshore work ships for approval: on legs for wind turbines, with a gangway, with one large crane. Tick the good ones, write remarks, copy the answer line."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{STYLE}{P.MORE}</style></head><body>'
            '<header class="band top"><div class="in"><h1>Offshore work ships</h1><p>Three kinds, each in any length, empty and at work. Pictures from the web machine’s processor; sea, sky and quay are only for these pictures. Click a picture to see it large.</p>'
            '<p><a href="#d1">1 · On legs</a> &nbsp; <a href="#d2">2 · With a gangway</a> &nbsp; <a href="#d3">3 · With a large crane</a></p></div></header>'
            f'<main class="band"><div class="in">{body}</div></main><div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0890e1"))}</script></body></html>\n')
    open(os.path.join(E1, "index.html"), "w").write(page)


if __name__ == "__main__":
    main()
