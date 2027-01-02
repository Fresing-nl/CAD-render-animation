"""Task 0892f: writes f/index.html – pictures in f/img/, triangles and sizes from f/numbers.json (count_small.py), the independent look in f/review.json.

    ~/venv/bin/python tasks/0892_page/make_page_f.py"""
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", ".."), HERE]
import make_page as P  # noqa: E402
from tools.vehicle_sheet import SCRIPT, STYLE  # noqa: E402

e = html.escape
P.B = B = os.path.join(HERE, "f")
D = "https://medialibrary.damen.com/"
REEF = "https://commons.wikimedia.org/wiki/Category:"
# design, title, how she is made and what can be chosen, extra pictures [(file, what)], the real ones [(text, link)]
BOATS = (
    ("Fishing", (
        ("beam_trawler", "Beam trawler", "Beams stowed or out over the sides with the nets hanging, winches, fish boxes, with or without people.",
         (("side", "From the side, beams stowed"), ("work", "At work: beams out")),
         (("Twin boom trawler 26 m, drawings and 33 pages of photos", D + "m/1ca5a40fe0d02808/original/shrimp-trawler-2607-damen-trading-07813.pdf"), ("Beam trawlers, photos", REEF + "Beam_trawler"))),
        ("fishing_cutter", "Fishing cutter", "Two net drums, a gantry over the stern, a landing boom that swings out.", (("side", "From the side"), ("work", "Landing: boom out")),
         (("Cutter 26 m, drawing", D + "m/44844fa12f21a71a/original/seafisher-mpt-2608-specification.pdf"),)),
        ("open_boat", "Small open boat", "Tiller or console, small or large outboard, crates, one or two people.", (("work", "Console, large engine, crates, two people"),),
         (("Work boat 6.7 m, drawing", D + "m/2822f1cb8925b74b/original/HWB-602-C.pdf"), ("7.9 m, drawing", D + "m/762cbb2909b686f/original/HWB-702-C.pdf"))))),
    ("Leisure", (
        ("motor_yacht", "Motor yacht", "Teak or white decks, sun roof on the flying bridge, fenders out, with or without people.", (("dusk", "At dusk"), ("work", "15 m, sun roof, fenders out")), ()),
        ("sailing_yacht", "Sailing yacht", "Sails set or furled, one or two wheels, teak or white decks, spray hood.", (("near_bow", "Close by"), ("work", "Sails furled"), ("dry", "Out of the water: keel and rudder")),
         (("Yacht of 13 m, drawings and sizes", "https://www.hallberg-rassy.com/yachts/hallberg-rassy-40c"),)),
        ("sloop", "Sloop", "Bench all round, spray hood, up to six people.", (("work", "Hood up, six people"),), ()),
        ("harbour_launch", "Launch", "A closed cabin and an open deck aft.", (("side", "From the side"),), (("Boat of 8 m, drawing", D + "asset/2c1cdce0-c163-4e99-9f74-d00e2bdedc45/PeV-803-product-sheet.pdf"),)))),
    ("Rivers and canals", (
        ("tour_boat", "Canal and tour boat", "Tables and benches that grow with her length, some people, full, or empty.", (("near_bow", "Close by"), ("above", "From above")),
         (("Passenger boat 18 m, drawing", D + "m/639f2fde0365bcee/original/damen-ferry-1806-std-ds-damen-product-sheet.pdf"), ("Tour boats in Amsterdam, photos", REEF + "Tour_boats_in_Amsterdam"))),
        ("houseboat", "Houseboat", "Timber, dark or painted walls, solar panels, terrace, gangway to the quay.", (("side", "From the side"),), ()),
        ("river_ferry", "River ferry for cars", "Flaps up, one down or both down; empty, some cars or full.", (("near_bow", "Close by"), ("work", "34 m, full")),
         (("Ferry 24 m, drawing", D + "m/2179be0f00951dbe/original/product-sheet-modular-ferry-2412.pdf"),)),
        ("fire_boat", "Fire boat", "Four water cannons that turn and tip, running or not.", (("near_bow", "Close by"), ("work", "Cannons running")), ()))),
    ("Small craft", (
        ("rowing_boat", "Rowing boat", "Varnish or paint, someone rowing or the oars laid in, a second person.", (("work", "Painted, oars laid in"),), ()),
        ("sailing_dinghy", "Sailing dinghy", "Sail set or down, with or without someone aboard.", (("side", "From the side"),), (("A small dinghy, sizes", "https://en.wikipedia.org/wiki/Optimist_(dinghy)"),)),
        ("kayak", "Kayak", "With or without someone aboard.", (), ()),
        ("canoe", "Canoe", "Two people and their bags, or empty.", (), ()),
        ("paddle_board", "Paddle board", "With or without someone standing on her.", (), ()),
        ("jet_craft", "Jet craft", "With or without a rider; the handlebars turn the jet.", (), ()))),
)


def main():
    n = json.load(open(os.path.join(B, "numbers.json")))
    review = json.load(open(os.path.join(B, "review.json"))) if os.path.exists(os.path.join(B, "review.json")) else {"html": ""}
    k, body, nav, rows = 0, "", "", []
    for group, boats in BOATS:
        body += f'<h2 class="g">{e(group)}</h2>'
        nav += f"<li><b>{e(group)}</b>: "
        for i, title, more, extra, real in boats:
            k += 1
            q = n[i]
            nav += f'<a href="#d{k}">{k} {e(title)}</a> · '
            shots = [("bow", "Bow"), ("stern", "Stern"), *extra]
            shots = [(f"{i}_{a}.jpg", f"{title}: {t}") for a, t in shots if os.path.exists(os.path.join(B, "img", f"{i}_{a}.jpg"))]
            pics = "".join(P.pair(*shots[j:j + 2]) for j in range(0, len(shots), 2))
            grey = [(f"{i}_{a}.jpg", f"{title}, only the shape: {t}") for a, t in (("grey", "Close-up"), ("grey_near", "Normal")) if os.path.exists(os.path.join(B, "img", f"{i}_{a}.jpg"))]
            links = " · ".join(f'<a href="{u}">{e(t)}</a>' for t, u in real)
            a, m, c = q["sizes"]
            say = f"{a[0]:g} m, <b>{m[0]:g} m</b> (shown) or {c[0]:g} m, and every length between. {e(more)}"
            tri = P.table([(w, f"{v[0]:,}", f"{v[1]:,}", f"{v[2]:,}") for w, v in q["triangles"].items()], ("Level", "As shown", "Heaviest set-up", "Limit"))
            body += (f'<section class="d" id="d{k}"><label class="h"><input type="checkbox" value="{k}" data-id="{i}"><h2>{k} · {e(title)}</h2></label><p>{say}</p>'
                     f'<input type="text" data-n="{k}" placeholder="A remark on the {e(title.lower())} (optional)" aria-label="A remark on the {e(title.lower())}">{pics}'
                     + (f"<details><summary>Only the shape, in grey</summary>{P.pair(*grey)}</details>" if grey else "")
                     + f"<details><summary>Triangles</summary>{tri}</details>" + (f"<p>The real ones: {links}</p>" if links else "") + "</section>")
            rows += [(title if j == 0 else "", f"{s[0]:g} m", f"{s[1]:g} m", f"{s[2]:g} m", f"{s[3]:,g} t") for j, s in enumerate(q["sizes"])]
        nav = nav[:-3] + "</li>"
    foot = (f'<section class="d"><h2>Sizes</h2>{P.table(rows, ("Boat", "Length", "Width", "Draught", "Weight"))}'
            "<p>The weight is what the hull pushes away: she floats at her own water line at every length.</p>"
            f"<h2>Someone who did not build them looked at the pictures</h2>{review['html']}</section>")
    page = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Fishing, leisure and inland boats</title><meta name="viewport" content="width=device-width,initial-scale=1"><style>{STYLE}{P.MORE}'
            'h2.g{font-size:30px;margin:34px 0 12px}.d input[type=text]{margin-bottom:14px}</style></head><body>'
            '<header class="band top"><div class="in"><h1>Fishing, leisure and inland boats</h1><p>Seventeen new types. Tick the ones that are good enough, write a remark where something gives a boat away, then press Copy and paste the line '
            'in the chat. All pictures are made with the web machine’s processor. Click a picture to see it large.</p></div></header>'
            f'<main class="band"><div class="in"><ul>{nav}</ul>{body}{foot}</div></main><div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0892f"))}</script></body></html>\n')
    open(os.path.join(B, "index.html"), "w").write(page)


if __name__ == "__main__":
    main()
