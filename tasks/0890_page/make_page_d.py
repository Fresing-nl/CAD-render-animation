"""Task 0890d: the cargo ships' page. Three steps, each by itself:

    ~/venv/bin/python tasks/0890_page/make_page_d.py list            # the pictures it needs, one line per run of tools/ship_pictures.py (design|folder prefix|shots|choices|level)
    ~/venv/bin/python tasks/0890_page/make_page_d.py measure         # d/numbers.json: sizes against real ships, triangles
    ~/venv/bin/python tasks/0890_page/make_page_d.py                 # d/index.html from d/img/ and d/numbers.json"""
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..")]
import make_page_b as PB  # noqa: E402
from tools.vehicle_sheet import SCRIPT, STYLE  # noqa: E402

D = os.path.join(HERE, "d")
PB.B = D
e, pair, img, table = html.escape, PB.pair, PB.img, PB.table

# (key, title, design, what the page says, the words that can be chosen, groups of pictures: (heading, [(file, shot, caption, choices, level)]), links)
C = "https://commons.wikimedia.org/wiki/"
SHIPS = [
    ("inland", "Inland ship, 110 m", "inland_ship", "For rivers and canals. Her lamps stand where the Rhine police rules (3.08) want them.",
     "Length 38 to 135 m · holds covered, or open with sand, boxes or empty, or tank pipes · wheelhouse up or down · car and its crane, or none · mast up or folded · loaded or empty",
     [("At sea and river level", [("bow", "bow", "Bow quarter", {}), ("stern", "stern", "Stern quarter", {}), ("side", "side", "Side", {}), ("above", "above", "From above", {})]),
      ("At work", [("sand", "above", "Open, with sand", {"deck_cover": "off", "load": "river_heap"}), ("boxes", "bow", "Containers, wheelhouse raised to look over them", {"deck_cover": "off", "load": "river_boxes", "house_lift": 4}),
                   ("tank", "above", "The same hull as a tank ship", {"deck": "river_tanks"}), ("small", "bow", "38.5 m: the small one", {"length": 38.5})]),
      ("Close by", [("house", "house", "House with car, crane and boat", {}), ("foredeck", "foredeck", "Bow: anchor winches and the mast that folds", {}), ("scale", "scale", "At the quay: a person of 1.75 m and a truck", {}), ("dusk", "dusk", "At dusk", {})]),
      ("Out of the water, and all in grey", [("dry_stern", "dry_stern", "Stern", {}), ("grey", "grey", "Only the shape", {})])],
     [("Inland ships on the Rhine: photos", C + "Category:Ships_on_the_Rhine"), ("The Rhine police rules", "https://www.ccr-zkr.org/police")]),
    ("feeder", "Container ship, 172 m", "container_ship", "The feeder: she carries boxes between the large ports and the small ones.",
     "Length 120 to 300 m · full, part full or empty · how high the stacks are · lashing bridges and how high · breakwater · lifeboat on the stern or at the sides · large name on her side · sign and pipes on the funnel",
     [("At sea by day", [("bow", "bow", "Bow quarter", {}), ("stern", "stern", "Stern quarter", {}), ("side", "side", "Side", {}), ("above", "above", "From above", {})]),
      ("At the quay", [("scale", "scale", "The person is 1.75 m tall, the truck an ordinary tractor unit", {}), ("ropes", "ropes", "Ropes at the bow, through the middle of their openings", {}), ("ropes_aft", "ropes_aft", "Ropes at the stern, through their rings", {}), ("empty", "bow", "Without boxes", {"load": "none"})]),
      ("Close by", [("bridge", "bridge", "The bridge", {}), ("bridge_dusk", "bridge_dusk", "The bridge at dusk, with people in it", {}), ("anchor", "anchor", "Anchor in its swelling of plate", {}), ("foredeck", "foredeck", "Foredeck and breakwater", {}),
                    ("midships", "midships", "Boxes, lashing rods and lashing bridges", {}), ("boat", "boat", "Lifeboat on its slide", {})]),
      ("At dusk, and out of the water", [("dusk", "dusk", "At dusk", {}), ("dry_bow", "dry_bow", "Bow with its bulb", {})]),
      ("All in grey, and other lengths", [("grey", "grey", "Only the shape", {}), ("grey_near", "grey", "The same at Normal", {}, "near"), ("small", "bow", "140 m", {"length": 140}), ("long", "bow", "294 m", {"length": 294})])],
     [("Drawing and sizes of a 172 m feeder", "https://knudehansen.com/wp-content/uploads/2017/10/Product_Sheet_2000_TEU_Bangkok_Max_Container_Feeder_Vessel_11019.pdf"), ("Container ships of all sizes: photos", C + "Category:Container_ships")]),
    ("large", "Container ship, 366 m", "container_ship_large", "The bridge stands forward, the funnel aft, with boxes between, before and behind them.",
     "Length 290 to 400 m · the same choices as the feeder",
     [("At sea by day", [("bow", "bow", "Bow quarter", {}), ("stern", "stern", "Stern quarter", {}), ("side", "side", "Side", {}), ("above", "above", "From above", {})]),
      ("At the quay, and close by", [("scale", "scale", "The same person and truck", {}), ("house", "house", "The bridge between the boxes", {}), ("foredeck", "foredeck", "Foredeck", {}), ("deck_near", "deck_near", "Boxes and lashing bridges", {})]),
      ("At dusk, and 400 m", [("dusk", "dusk", "At dusk", {}), ("long", "side", "400 m", {"length": 400})])],
     [("The largest, 400 m: photos", C + "Category:Ever_Ace_(ship,_2021)")]),
    ("coaster", "General cargo ship, 87 m", "general_cargo", "Small, for anything: grain, steel, machines, boxes. Longer ones get cranes.",
     "Length 60 to 150 m · covers that fold up or roll aside, shut or open · holds empty, with grain, coal or ore · goods stowed on the covers · none or two cranes · lifeboat",
     [("At sea by day", [("bow", "bow", "Bow quarter", {}), ("stern", "stern", "Stern quarter", {}), ("side", "side", "Side", {}), ("above", "above", "From above", {})]),
      ("At work", [("grain", "above", "Covers folded up, grain in the holds", {"deck_cover": "open", "deck_inside": "grain"}), ("stowed", "above", "118 m, goods on the covers", {"length": 118, "load": "stowed"}), ("long", "bow", "145 m, with two cranes", {"length": 145}), ("small", "bow", "63 m", {"length": 63})]),
      ("Close by", [("house", "house", "House", {}), ("foredeck", "foredeck", "Foredeck", {}), ("scale", "scale", "Person and truck", {}), ("dusk", "dusk", "At dusk", {})]),
      ("Out of the water, and all in grey", [("dry_stern", "dry_stern", "Stern", {}), ("grey", "grey", "Only the shape", {})])],
     [("Drawing and sizes of one of 87 m", "https://medialibrary.damen.com/m/34f1bbac6b91b7f1/original/specification-combi-freighter-5000.pdf"), ("One of 145 m with cranes", "https://medialibrary.damen.com/m/123da99b47128168/original/product-sheet-combi-freighter-12000.pdf")]),
    ("tanker", "Tanker, 183 m", "tanker", "For oil products. Up to 333 m she becomes a crude tanker.",
     "Length 85 to 335 m · number of pipes · hose crane · words on the house or none · loaded or empty",
     [("At sea by day", [("bow", "bow", "Bow quarter", {}), ("stern", "stern", "Stern quarter", {}), ("side", "side", "Side", {}), ("above", "above", "From above", {})]),
      ("Close by", [("midships", "midships", "Hose connections amidships, with drip trays and valves", {}), ("deck", "deck", "Over the deck from the bridge", {}), ("house", "house", "House", {}), ("scale", "scale", "Person and truck", {})]),
      ("At dusk, and other lengths", [("dusk", "dusk", "At dusk", {}), ("dry_stern", "dry_stern", "Out of the water", {}), ("small", "bow", "85 m", {"length": 85}), ("long", "side", "333 m", {"length": 333})])],
     [("A large crude tanker: photo", C + "File:Supertanker_AbQaiq.jpg")]),
    ("bulk", "Bulk carrier, 200 m", "bulk_carrier", "For grain, coal and ore. Five holds and four cranes; from about 230 m she has no cranes, as the real ones.",
     "Length 90 to 300 m · number of holds · covers shut or rolled aside · empty, grain, coal, ore · cranes with hook or grab, or none · boom down, or lifted and turned",
     [("At sea by day", [("bow", "bow", "Bow quarter", {}), ("stern", "stern", "Stern quarter", {}), ("side", "side", "Side", {}), ("above", "above", "From above", {})]),
      ("At work", [("coal", "above", "Covers rolled aside, coal in the holds", {"deck_cover": "open", "deck_inside": "coal"}), ("deck_near", "deck_near", "A hold with grain", {"deck_cover": "open", "deck_inside": "grain"}), ("midships", "midships", "Cranes and covers", {}), ("work", "load", "Cranes at work: booms lifted and turned", {"cranes": [["cargo_crane", {"lifted": 48, "turned": 60, "hang": 12}]] * 4}), ("scale", "scale", "Person and truck", {})]),
      ("At dusk, and without cranes", [("dusk", "dusk", "At dusk", {}), ("dry_stern", "dry_stern", "Out of the water", {}), ("house", "house", "House", {}), ("long", "side", "292 m", {"length": 292})])],
     [("Bulk carriers: photos", C + "Category:Bulk_carriers_(ships)"), ("One from above", C + "File:Bulk_carrier_ship_view_from_top.jpg")]),
    ("gas", "Gas ship, 290 m", "gas_carrier", "Liquid gas at 160 degrees below zero: under one long cover, or in balls.",
     "Length 95 to 300 m · one cover or balls · number of tanks · loaded or empty · large name",
     [("One long cover", [("bow", "bow", "Bow quarter", {}), ("stern", "stern", "Stern quarter", {}), ("side", "side", "Side", {}), ("above", "above", "From above", {}), ("deck_near", "deck_near", "Pipes, domes and the compressor house", {}), ("dusk", "dusk", "At dusk", {})]),
      ("In balls", [("balls", "bow", "Bow quarter", {"deck_kind": "balls"}), ("balls_side", "side", "Side", {"deck_kind": "balls"}), ("balls_above", "above", "From above", {"deck_kind": "balls"}), ("balls_near", "midships", "Between two covers", {"deck_kind": "balls"})]),
      ("The small one, and for scale", [("small", "bow", "95 m", {"length": 95}), ("scale", "scale", "Person and truck", {})])],
     [("Gas ships with one cover: photos", C + "Category:LNG_carriers"), ("With balls: photos", C + "Category:Arctic_Princess_(ship,_2006)")]),
]
# what every picture of a ship has beside its own choices: each her own name, a little wear
BASE = {"inland": {"name": "TESSAROND", "dirt": .35}, "feeder": {"name": "SUNDAVEER", "dirt": .35}, "large": {"name": "HALVORIEN", "dirt": .3}, "coaster": {"name": "BRELLMARIN", "length": 87, "dirt": .45},
        "tanker": {"name": "KORVENDAL", "dirt": .4}, "bulk": {"name": "MERRITHOL", "length": 200, "dirt": .5}, "gas": {"name": "OLVANDRIS", "dirt": .25}}
# sizes of real ships: tasks/0890/REF-ships.md, part 3 (length, beam, depth, draught; None = not known)
REAL = [("Inland, 110 m", "inland_ship", 110, 11.4, 3.65, 3.3), ("Container, 172 m", "container_ship", 172, 30, None, 9.5), ("Container, 300 m", "container_ship_large", 299.9, 48.2, 24.8, 15.0), ("Container, 366 m", "container_ship_large", 366, 51.25, None, 15.2),
        ("Container, 400 m", "container_ship_large", 400, 61.5, 30, 16.5), ("General cargo, 87 m", "general_cargo", 86.6, 15.2, 7.25, 6.55), ("General cargo, 145 m", "general_cargo", 144.95, 19.3, 10.95, 7.9), ("Tanker, 183 m", "tanker", 183, 32, 19.1, 13.3),
        ("Tanker, 333 m", "tanker", 333, 60, 30, 21.5), ("Bulk, 200 m", "bulk_carrier", 200, 32.24, None, 13), ("Bulk, 292 m", "bulk_carrier", 292, 45, 24.7, 18.2), ("Gas, 295 m", "gas_carrier", 295, 46, 26.2, 11.5)]
LIMITS = (400000, 80000, 8000, 400)


def lines():
    """One line per set of pictures with the same ship."""
    for key, _t, design, _s, _w, groups, _l in SHIPS:
        runs = {}
        for _h, shots in groups:
            for name, shot, _c, choices, *level in shots:
                runs.setdefault((json.dumps({**BASE[key], **choices}), level[0] if level else "close"), []).append((name, shot))
        for (choices, level), shots in runs.items():
            for i in range(0, len(shots), 4):
                yield "|".join((design, key, ",".join(f"{n}={s}" for n, s in shots[i:i + 4]), choices, level))


def measure():
    import bpy  # noqa: F401  (mathutils)
    import numpy as np
    from fresing_render.core import boats as B
    from fresing_render.core.boats import ship_frame as F
    from fresing_render.core.vehicles import kit
    sizes, tri = [], {}
    for name, design, length, beam, depth, draught in REAL:
        lay = F.FRAME.layout(B.new(B.design(design).kind, design=design, length=float(length)))
        m = {}
        for k in ("close", "near", "light", "far"):
            with kit.at_level(k):
                m[k] = F.joined(lay, k)
        V = np.concatenate([np.asarray(p.V) for p in m["close"].parts if p.name.startswith("HULL")])
        ours = (float(np.ptp(V[:, 0])), float(np.ptp(V[:, 1])), float(lay.areas["main"].z - V[:, 2].min()), float(lay.size().deep))
        sizes.append([name, *[[r, round(o, 2)] for r, o in zip((length, beam, depth, draught), ours)]])
        tri[name] = [kit.triangles(m[k].parts) for k in m] + [sum(len(q[2]) for q in m["close"].many or [])]
        print(sizes[-1], tri[name], flush=True)
    json.dump({"sizes": sizes, "triangles": tri}, open(os.path.join(D, "numbers.json"), "w"), indent=1)


HEAD = """<p>None of them is in the menus yet; that comes with a later task. They are made to look right. How deep a ship lies is worked out from her shape and weight, but this is a picture, not a stability calculation.</p>"""


HOT = """<script type="module">const h=self.claude?.hot,$=i=>document.getElementById(i),v=e=>/checkbox|radio/.test(e.type)?e.checked:e.value,was={},t={},L=new Promise(r=>addEventListener('DOMContentLoaded',r)).then(()=>document.querySelectorAll('input,textarea,select').forEach(e=>{was[e.id]=v(e)}));let n=0;for(const x of['keydown','pointerdown'])addEventListener(x,e=>e.isTrusted&&(n=0),true);addEventListener('input',e=>{t[e.target.id]=1;h?.snapshot(()=>({_:Object.keys(t).filter(i=>i in was&&$(i)).map(i=>[i,was[i],v($(i))]),n:n+1}))},true);h?.ready(async d=>{await L;if((n=d.n|0)<9)d._?.forEach(([i,a,b])=>{const e=$(i),c=e&&v(e);if(e&&was[i]===a&&c!==b)if(b===!!b)e.click();else if(e.value=b,e.value!==b)e.value=c;else for(const x of['input','change'])e.dispatchEvent(new Event(x,{bubbles:true}))})})</script>"""        # (a new version of the page keeps what he ticked and wrote)


def main():
    n = json.load(open(os.path.join(D, "numbers.json")))
    text = json.load(open(os.path.join(D, "texts.json")))                 # {"asked": [...], "review": {"mended": [...], "left": [...]}, "limits": [...]}
    li = lambda q: "<ul>" + "".join(f"<li>{e(t)}</li>" for t in q) + "</ul>"                                            # noqa: E731
    body = []
    for i, (key, title, _d, says, words, groups, links) in enumerate(SHIPS, 1):
        s = [f'<section class="d" id="d{i}"><label class="h"><input type="checkbox" id="tick{i}" value="{i}" data-id="{e(title)}"><h2>{i} · {e(title)}</h2></label><p>{e(says)}</p>'
             f'<input type="text" id="remark{i}" data-n="{i}" placeholder="A remark on this ship (optional)" aria-label="A remark on: {e(title)}">']
        for j, (head, shots) in enumerate(groups):
            got = [(f"{key}_{q[0]}.jpg", q[2]) + ((True,) if i == 1 and j == 0 else ()) for q in shots]
            s.append(f"<h3>{e(head)}</h3>" + "".join(pair(*got[k:k + 2]) for k in range(0, len(got), 2)))
        s.append(f"<p><b>You can choose:</b> {e(words)}.</p><p>The real ones: " + " · ".join(f'<a href="{u}">{e(t)}</a>' for t, u in links) + "</p></section>")
        body.append("".join(s))
    num = lambda q: "–" if q is None else f"{q:g}"                       # noqa: E731
    sizes = table([(k, *(f"{num(r)} / {o:.1f}" for r, o in q)) for k, *q in n["sizes"]], ("Real / ours, metres", "Length", "Beam", "Depth", "Draught"))
    tri = table([(k, *(f"{q:,}" for q in v[:4])) for k, v in n["triangles"].items()] + [("Limit", *(f"{q:,}" for q in LIMITS))], ("Ship", "Close-up", "Normal", "Light", "Far"))
    jump = " · ".join(f'<a href="#d{i}">{e(s[1])}</a>' for i, s in enumerate(SHIPS, 1))
    tail = (f'<section class="d"><h2>What you asked for on the first ship, done here at once</h2>{li(text["asked"])}</section>'
            f'<section class="d"><h2>What is not as real</h2>{li(text["limits"])}</section>'
            f'<section class="d"><h2>Someone who did not build them looked at the pictures</h2><p>It compared them with photos of real ships. The pictures above are from after the changes.</p><h3>Mended</h3>{li(text["review"]["mended"])}<h3>Still less than real</h3>{li(text["review"]["left"])}</section>'
            f'<section class="d"><h2>Sizes and triangles</h2><p>Real sizes come from makers’ sheets where one was found, else from encyclopedias; ours are measured in the finished model.</p>{sizes}{tri}</section>')
    page = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Cargo ships</title><meta name="claude:search" content="Pictures of seven kinds of invented cargo ships for approval: inland ship, container ships, general cargo ship, tanker, bulk carrier and gas ship, at sea, at the quay and close by. Tick each ship or write a remark, then copy the picks.">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><style>{STYLE}{PB.MORE}</style></head><body>'
            f'<header class="band top"><div class="in"><h1>Cargo ships</h1><p>Seven kinds, each in several lengths, empty and at work. Tick the ones that are good; write what gives the others away. Then “Copy my picks” and paste it into the chat.</p><p>{jump}</p></div></header>'
            f'<main class="band"><div class="in">{HEAD}{"".join(body)}{tail}</div></main><div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0890d"))}</script>{HOT}</body></html>\n')
    open(os.path.join(D, "index.html"), "w").write(page)


if __name__ == "__main__":
    if sys.argv[1:] == ["list"]:
        print("\n".join(lines()))
    elif sys.argv[1:] == ["measure"]:
        measure()
    else:
        main()
