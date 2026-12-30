"""Task 0890e3: writes e3/index.html – pictures in e3/img/c/ (pictures_e3.py), the tables from e3/measured.json and e3/numbers.json (measure_e3.py), the words from e3/texts.json.

    ~/venv/bin/python tasks/0890_page/make_page_e3.py"""
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..")]
import make_page_b as P  # noqa: E402  (its picture and table pieces)
from tools.vehicle_sheet import SCRIPT, STYLE  # noqa: E402

e = html.escape
P.B = E3 = os.path.join(HERE, "e3")
LINKS = (("Maker’s sheet with drawing, 58.8 m", "https://medialibrary.damen.com/asset/d3d41a47-5b91-45a5-affa-999352626007/product-sheet-damen-csd650-25m.pdf"), ("Maker’s sheet with drawing, 25.5 m", "https://medialibrary.damen.com/asset/1896908a-2312-4389-9252-2c3b5bdbda07/CUTTER-SUCTION-DREDGER-CSD500-Product-Sheet.pdf"),
         ("Maker’s sheet with drawing, 16.5 m", "https://medialibrary.damen.com/asset/f1df34c1-2206-4ad8-b65c-a32de47672e0/product-sheet-damen-csd350.pdf"), ("Photos of the large one", "https://www.damen.com/vessels/dredging-and-dredging-equipment/cutter-suction-dredgers/csd650-25m"))
PICTURES = (
    ("What could not work, now", (("crown", "The cutter from the front: teeth, hub and the suction mouth under it"), ("mouth", "The suction mouth"), ("side_block", "The block of a side wire. At work the wire goes on to an anchor in the ground"), ("reeving", "The rope that lifts the ladder: four times up and down"),
                                 ("pump", "Pump and motor in the ladder"), ("pump_back", "The same from behind"), ("boom_end", "The end of an anchor boom: winch, wheels, hook"), ("rest", "A boom on its post, the jaw round it"),
                                 ("grip", "A spud in its collars with wedges"), ("carriage", "The spud's carriage on its rails"), ("float", "The floating pipe begins"), ("hinge", "Where the ladder turns: wires, pipe and hoses"))),
    ("New on deck", (("hatch", "The hatch over the engine"), ("valve", "Rubber piece and gate valve"), ("drums", "The winches"), ("gate", "Where one steps aboard"), ("console", "The three screens"), ("bridge", "Control room"))),
    ("At sea by day, 58.8 m", (("bow", "Bow quarter"), ("stern", "Stern quarter"), ("side", "Side"), ("above", "From above"), ("aft_above", "From above, aft"), ("top", "Straight down"))),
    ("At work", (("dig", "Without water: she stands on one spud and digs 14 m deep; her side anchors lie on the ground"),)),
    ("At dusk", (("dusk", "Some of the cabins are lit"),)),
    ("Other lengths", (("small", "25.5 m"), ("small_aft", "25.5 m, from aft"), ("middle", "38 m"), ("smallest", "16.5 m"))),
    ("All in grey: only the shape", (("grey", "Close-up"), ("grey_near", "Normal"), ("grey_side", "Side"), ("grey_aft", "From aft"), ("near", "In colour, Normal"))),
)


def block(title, names, first):
    if len(names) == 1:
        body = f'<div class="one">{P.img(f"c/{names[0][0]}.jpg", names[0][1])}</div>'
    else:
        q = [(f"c/{n}.jpg", t, first and k < 2) for k, (n, t) in enumerate(names)]
        body = "".join(P.pair(*q[i:i + 2]) for i in range(0, len(q), 2))
    return f"<h3>{e(title)}</h3>{body}"


def main():
    m, n = json.load(open(os.path.join(E3, "measured.json"))), json.load(open(os.path.join(E3, "numbers.json")))["triangles"]
    text = json.load(open(os.path.join(E3, "texts.json")))
    unit = lambda a: "t" if a == "Weight" else "m"                          # noqa: E731
    sizes = "".join(f"<h3>{t}</h3>" + P.table([(a, f"{r:g} {unit(a)}", f"{round(o, 0 if a == 'Weight' else 2):g} {unit(a)}") for a, r, o in m[k]], ("Size", "Real", "Ours")) for k, t in (("large", "Beside a real one of 58.8 m"), ("small", "Beside a real one of 25.5 m"), ("smallest", "Beside a real one of 16.5 m")))
    tri = P.table([(k, *(f"{q:,}" for q in v[:4])) for k, v in n.items()] + [("Limit", *(f"{q:,}" for q in P.LIMITS))], ("Ship", "Close-up", "Normal", "Light", "Far"))
    ul = lambda k: "<ul>" + "".join(f"<li>{e(q)}</li>" for q in text[k]) + "</ul>"      # noqa: E731
    top = f'<section class="d"><h2>“{e(text["words"])}”</h2><p>Your words on the first round. This is the second.</p>' + "".join(f"<p><b>{e(a)}:</b> {e(b)}</p>" for a, b in text["lines"]) + "</section>"
    body = f"""{top}<section class="d" id="d1"><label class="h"><input type="checkbox" value="1" data-id="cutter dredger"><h2>1 · Cutter dredger</h2></label>
<p><b>{e(text["about"])}</b> Tick the box if she is good enough; otherwise say what still gives her away.</p>
<input type="text" data-n="1" placeholder="A remark on this ship (optional)" aria-label="A remark on the cutter dredger">
{"".join(block(t, q, i == 0) for i, (t, q) in enumerate(PICTURES))}
<p><b>To choose:</b> {e(text["choose"])}</p>
{sizes}<p>{e(text["differ"])}</p>
<ul>{"".join(f'<li><a href="{u}">{e(t)}</a></li>' for t, u in LINKS)}</ul></section>
<section class="d"><h2>What is done</h2><p><b>What could not work, and is rebuilt:</b></p>{ul("cannot")}<p><b>From the list, new on her:</b></p>{ul("done")}<p><b>Still simpler than real:</b></p>{ul("simpler")}
<p>She is invented: name, house and details belong to no real ship. She is made to look right; this is no stability calculation.</p><h3>Triangles</h3>{tri}</section>"""
    page = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Cutter dredger</title><meta name="claude:search" content="Pictures of an invented cutter dredger for approval: a pontoon with a cutter on a ladder, in four sizes, at rest and at work. Tick her if she is good, write a remark, copy the answer line."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{STYLE}{P.MORE}</style></head><body>'
            '<header class="band top"><div class="in"><h1>Cutter dredger</h1><p>The second of four work ships, in any length from 16.5 to 62 m. Pictures from the web machine’s processor; sea and sky are only for these pictures. Click a picture to see it large.</p></div></header>'
            f'<main class="band"><div class="in">{body}</div></main><div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0890e3"))}</script></body></html>\n')
    open(os.path.join(E3, "index.html"), "w").write(page)


if __name__ == "__main__":
    main()
