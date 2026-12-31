"""Task 0890e2: writes e2/index.html – pictures in e2/img/<ship>/ (pictures_e2.py), the tables from e2/measured.json and e2/numbers.json (measure_e2.py).

    ~/venv/bin/python tasks/0890_page/make_page_e2.py"""
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..")]
import make_page_b as P  # noqa: E402  (its picture and table pieces)
from tools.vehicle_sheet import SCRIPT, STYLE  # noqa: E402

e = html.escape
P.B = E2 = os.path.join(HERE, "e2")
LINKS = (("Owner’s sheet with drawing, the large one", "https://boskalis.com/media/2k5bcurs/equipment-sheet-prins-der-nederlanden-2023-01.pdf"), ("Photos of the large one", "https://commons.wikimedia.org/wiki/Category:Prins_der_Nederlanden_(ship,_2004)_in_Rotterdam"),
         ("Owner’s sheet with drawing, 92 m", "https://boskalis.com/media/xqmlnmyu/strandway.pdf"))


def rows(names, first=False):
    q = [(f"h/{n}.jpg", t, first and k < 2) for k, (n, t) in enumerate(names)]
    return "".join(P.pair(*q[i:i + 2]) for i in range(0, len(q), 2))


def one(n, t):
    return f'<div class="one">{P.img(f"h/{n}.jpg", t)}</div>'


def main():
    m, n = json.load(open(os.path.join(E2, "measured.json"))), json.load(open(os.path.join(E2, "numbers.json")))["triangles"]
    text = json.load(open(os.path.join(E2, "texts.json")))
    sizes = "".join(f"<h3>{t}</h3>" + P.table([(a, f"{r:g} m", f"{o:.1f} m") for a, r, o in m[k]], ("Size", "Real", "Ours")) for k, t in (("large", "Beside the large real one"), ("small", "Beside the small real one")))
    tri = P.table([(k, *(f"{q:,}" for q in v[:4])) for k, v in n.items()] + [("Limit", *(f"{q:,}" for q in P.LIMITS))], ("Ship", "Close-up", "Normal", "Light", "Far"))
    ul = lambda k: "<ul>" + "".join(f"<li>{e(q)}</li>" for q in text[k]) + "</ul>"      # noqa: E731
    body = f"""<section class="d" id="d1"><label class="h"><input type="checkbox" value="1" data-id="hopper dredger"><h2>1 · Hopper dredger</h2></label>
<p><b>70 to 225 m, here 201 m.</b> She sucks sand from the seabed through pipes along her sides into one long open hold, and pumps it ashore over her bow. Tick the box if she is good enough; otherwise say what still gives her away.</p>
<input type="text" data-n="1" placeholder="A remark on this ship (optional)" aria-label="A remark on the hopper dredger">
<h3>At sea by day, her hold full</h3>{rows((("bow", "Bow quarter"), ("stern", "Stern quarter"), ("side", "Side"), ("above", "From above")), True)}
<h3>At work</h3>{rows((("work", "One pipe down, the other on its rests"), ("work_near", "The pipe goes down on its ropes")))}{one("low", "The same without water: the draghead on the seabed")}
<h3>Close by</h3>{rows((("mid", "Pipes and frames"), ("pipe", "The large frame over the slide"), ("head", "The draghead"), ("hopper", "The hold, from the bridge"), ("sand", "Sand in the hold"), ("bridge", "Bridge"), ("house_aft", "Funnels and lifeboat"), ("foredeck", "Foredeck"), ("bow_pipe", "The coupling at the bow"), ("anchor", "Anchor and bow")))}
<h3>From the quay, with a person and a truck</h3>{one("scale", "The person is 1.75 m tall, the truck an ordinary tractor unit")}
<h3>At dusk</h3>{one("dusk", "Some of the cabins are lit")}
<h3>Out of the water</h3>{rows((("dry_bow", "Bow"), ("dry_stern", "Stern")))}
<h3>All in grey: only the shape</h3>{rows((("grey", "Close-up"), ("grey_near", "Normal"), ("grey_pipe", "Frame and pipe, Close-up"), ("mid_near", "In colour, Normal")))}
<h3>Other lengths</h3>{rows((("small", "92 m, full"), ("small_empty", "92 m, empty: she rises out of the water"), ("small_mid", "92 m, one pipe"), ("large", "225 m, full")))}
<p><b>To choose:</b> any length from 70 to 225 m; one or two pipes, their length and depth, each on deck, over the side or digging; the hold empty or full to any level, with sand or water and sand; a coupling or a nozzle at the bow; the crane over the hold; the number of floors.</p>
{sizes}<p>{e(text["differ"])}</p><p><b>She floats by her own weight.</b> The 201 m ship lies {m["large_draught"][0]:.1f} m deep empty and {m["large_draught"][1]:.1f} m with {m["large_sand"]:,} t of sand; the 92 m one {m["small_draught"][0]:.1f} and {m["small_draught"][1]:.1f} m.</p>
<ul>{"".join(f'<li><a href="{u}">{e(t)}</a></li>' for t, u in LINKS)}</ul></section>
<section class="d"><h2>Checked by a second AI helper</h2><p>It had not built her, compared her with photos and tried to break her. The pictures above were made after the changes.</p><p><b>Changed since:</b></p>{ul("changed")}<p><b>Still simpler than real:</b></p>{ul("simpler")}
<p>She is invented: colours, name, house and mast belong to no real ship. She is made to look right; this is no stability calculation.</p><h3>Triangles</h3>{tri}</section>
<section class="d"><h2>Still to come</h2><p>The cutter dredger, the backhoe dredger on a pontoon and the production ship are not built yet. They follow one at a time, each with a page like this one.</p></section>"""
    page = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Hopper dredger</title><meta name="claude:search" content="Pictures of an invented hopper dredger for approval: a ship that sucks up sand, in three sizes, empty, full and at work. Tick her if she is good, write a remark, copy the answer line."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{STYLE}{P.MORE}</style></head><body>'
            '<header class="band top"><div class="in"><h1>Hopper dredger</h1><p>The first of four work ships, in any length from 70 to 225 m, empty, full and at work. Pictures from the web machine’s processor; sea, sky and quay are only for these pictures. Click a picture to see it large.</p></div></header>'
            f'<main class="band"><div class="in">{body}</div></main><div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0890e2"))}</script></body></html>\n')
    open(os.path.join(E2, "index.html"), "w").write(page)


if __name__ == "__main__":
    main()
