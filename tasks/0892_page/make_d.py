"""Task 0892d: writes d/index.html – twelve harbour and towing boats, pictures in d/img/, sizes and triangles from d/numbers/ (count_d.py).

    ~/venv/bin/python tasks/0892_page/make_d.py"""
import json
import os

import make_page as P

D = P.B = os.path.join(P.HERE, "d")
e = P.html.escape
DM = "https://medialibrary.damen.com/"
REAL = "Length, width, depth of the hull, draught"
# id, title, what she is, what can be changed, words of the work / size picture, the real ones [(text, link or None)]
BOATS = (
    ("harbour_tug_pods", "Harbour tug, two pods", "Two drives under her stern turn all the way round. She works over her bow, with rubber and tyres.",
     "one or two drums on the winch, rope on deck or out, towing hook or staple, fire monitors, mast up or down, crew", "At a tow, mast laid down", "32.7 m, red and cream",
     [("18.25 x 10.23 m, roof 6.7, mast 12.4", DM + "m/7d902f159268590/original/product-sheet-asd-tug-1810.pdf"), ("22.81 x 12.03 x 4.4 m, 491 t, roof 7.7, mast 14.5", DM + "m/3af6181ffda336e0/original/product-sheet-asd-tug-2312.pdf"), ("32.7 x 12.82 x 5.35 m, 800 t", None)]),
    ("harbour_tug_old", "Old harbour tug, one screw", "Slim, high bow, low after deck, tyres on chains.",
     "push knee or a log of rubber, tyres, motor or steam with a tall funnel, wheelhouse down or up, mast up or down, rope, crew", "Wheelhouse up, towing over the stern", "25 m, a steam tug",
     [("14.56 x 4.64 x 2.03 m, draught 1.96 – 2.40, 73 t", DM + "m/6f01e9684217d3b1/original/tug-pushboat-damen-trading-06541.pdf"), ("24.8 x 5.7 m, draught 2.7, of 1927 (from a search)", None)]),
    ("harbour_tug_tractor", "Tractor tug", "Her drives stand ahead of the middle, a big fin aft. She works over her stern.",
     "tyres, one or two drums, rope, fire monitors, mast, crew", "At a tow over the stern", "35 m, blue, with tyres",
     [("24.73 x 13.13 x 4.95 m, 579 t, roof 8.7, mast 15.9", DM + "m/242dfd92d3a4c088/original/product-sheet-rsd-tug-2513.pdf"), ("29.7 x 11.5 x 4.4 m, draught 4.8; 34.6 x 12.8 m (from a search)", None)]),
    ("sea_tug", "Sea tug", "Shallow, high fore body, a low work deck with a winch, a crane and a roller in the stern.",
     "tyres or a strip, winch, a buoy and chain on deck or nothing, crane, towing wire, mast, crew", "The towing wire out over the stern", "36 m, orange",
     [("26.02 x 10.2 x 3.6 m, draught 2.8, roof 6.2, mast 14.8", DM + "m/62d42c109e9ddcc3/original/shoalbuster-2609-product-sheet.pdf"), ("35.75 x 12.48 x 4.3 m, draught 3.2", DM + "m/637296d56ce52f09/original/shoalbuster-3612-product-sheet.pdf")]),
    ("pusher", "Pusher", "Square, two tall knees at the bow, a wheelhouse that rises to look over the barges.",
     "wheelhouse down or up, coupling wires, tyres, mast, crew", "Wheelhouse up", "19.3 m, blue",
     [("19.25 x 9.08 m, draught 1.9, 140 t (from a search)", None), ("29.5 x 11.4 m, draught 1.2 (from a search)", None)]),
    ("multicat", "Multicat", "A floating work deck: a bow roller, planks, a winch and one or two cranes.",
     "one or two cranes at rest or at work, what lies on the planks, rail or gate, towing hook, tyres, mast, crew", "27.3 m, two cranes at work", "10.9 m, blue",
     [("10.9 x 4.14 m", None), ("19.05 x 8.0 x 2.75 m, roof 6.5, mast 11.1", DM + "m/49264ab4758c8b64/original/product-sheet-multi-cat-1908-standard.pdf"), ("27.27 x 12.45 x 3.9 m, roof 8.1, mast 15.8, two cranes", DM + "m/582894cc380d0cec/original/product-sheet-multi-cat-2712.pdf")]),
    ("mooring_boat", "Mooring boat, open", "Small and quick, soft all round, a console and two outboard engines.",
     "frame at the bow, towing post, six seats to one, arch with radar, a ship's line, crew", "With a ship's line", "10.4 m, orange",
     [("6.67 x 2.49 m, draught 0.34", DM + "m/2822f1cb8925b74b/original/HWB-602-C.pdf"), ("10.4 x 3.3 m, draught 0.6", DM + "m/3f4080b98d9a0f96/original/HWB-1003-C.pdf")]),
    ("line_boat", "Line boat, steel", "Takes a big ship's lines ashore: a soft nose, a hook, hoops that keep the rope off her screw.",
     "tyres, hoops, lines, mast up or down, crew", "One line ahead, one astern", "12.6 m, blue, mast down",
     [("12.1 x 4.08 x 1.7 m, draught 0.9 (not of steel)", DM + "asset/60860474-96a8-4fa9-b071-efcc68e7b5ae/HDPE-STAN-TENDER-1204.pdf")]),
    ("cutter_dredger", "Small cutter dredger", "A cutter on a ladder at the bow, two spuds aft, a floating pipe behind her.",
     "depth she digs at, which spud she stands on, floating pipe, tyres, mast, crew", "Digging, the ladder under water, on both spuds", "30 m, orange",
     [("hull 16.5 m, 26 over all, depth 1.5, draught 0.8", DM + "asset/f1df34c1-2206-4ad8-b65c-a32de47672e0/product-sheet-damen-csd350.pdf"), ("hull 23.4 x 7.35 x 1.8 m, draught 1.3", DM + "m/59e8ca0493c66bdb/original/deep-dredging-product-sheet.pdf")]),
    ("work_pontoon", "Work pontoon with spuds", "A flat deck that stands fast on two legs.",
     "spuds up or down, piles, stone or nothing on deck, rails, tyres, cabin's colour, crew", "Standing on her spuds, a heap of stone", "44 m, blue",
     [("30 x 11.2 x 2.5 m, two spuds of 610 mm (from a search)", None)]),
    ("bunker_barge", "Bunker barge", "Tanks, red pipes, a hose on a small crane.",
     "hose crane at rest or out to either side, cabin's colour, crew", "The hose out over port", "42 m, blue",
     [("63.10 x 16.50 x 3.00 m", DM + "asset/41b1639b-59a1-4727-a9a3-298c139db4e8/Bunker-Barge-6316.pdf")]),
    ("floating_crane_small", "Small floating crane", "A pontoon with a revolving crane.",
     "the boom up and down, the crane round, hook height, a block, a pile or nothing on the hook, anchor wires, what lies on deck, crew", "Setting a block, anchors out", "42 m, red",
     [("23 x 8 to 30 x 11.4 m (an estimate)", None)]),
)
REVIEW = (
    ("The crane's frame stood through its driver", "the cabin hangs beside the machine, with its own door, platform and ladder"),
    ("The tractor tug's stairs ran through her winch", "a ladder at the other side, the winch moved"),
    ("On six boats lamps stood inside a roof", "all lamps stand on the edge of the roof, free to every side the rules ask for"),
    ("Doors you could not open on the pusher, the sea tug, the multicat and the crane barge", "every door now has free floor before it"),
    ("The dredger's pipe ran through her stairs and a spud's guide", "it runs through the engine house and out between the spuds"),
)


def boat(k, n, title, what, can, work, size, real):
    q = json.load(open(os.path.join(D, "numbers", n + ".json")))
    tri = q["triangles"]
    rows = [(f"{r[0]:g} m", f"{r[1]:.2f} m", f"{r[2]:.2f} m", f"{r[3]:.2f} m", f"{r[4]:,} t", f"{r[5]:.1f} m" if r[5] else "–", f"{r[6]:.1f} m") for r in q["sizes"]]
    links = "".join(f'<li>{f"""<a href="{u}">{e(t)}</a>""" if u else e(t)}</li>' for t, u in real)
    i = lambda s: f"{n}_{s}.jpg"                                                                      # noqa: E731
    return f"""<section class="d" id="d{k}"><label class="h"><input type="checkbox" value="{k}" data-id="{e(title.lower())}"><h2>{k} · {e(title)}</h2></label>
<p>{e(what)}</p>
<input type="text" data-n="{k}" placeholder="A remark (optional)" aria-label="A remark on {e(title.lower())}">
{P.pair((i("bow"), "Bow", k == 1), (i("stern"), "Stern"))}{P.pair((i("above"), "From above"), (i("work"), work))}{P.pair((i("size"), size), (i("dusk"), "Dusk, lamps on"))}{P.pair((i("grey"), "Only the shape: Close-up"), (i("grey_near"), "Only the shape: Normal"))}
<p><b>You can change:</b> length, width, {e(can)}, colours, wear.</p>
<details><summary>Sizes and triangles</summary>{P.table(rows, ("Length", "Width", "Depth", "Draught", "Weight", "Roof over water", "Mast top"))}
<p>Real ones ({REAL.lower()}):</p><ul>{links}</ul>
{P.table([(a, f"{tri[b][0]:,}", f"{tri[b][1]:,}", f"{c:,}") for a, b, c in (("Close-up", "close", 200000), ("Normal", "near", 80000), ("Light", "light", 8000), ("Far", "far", 400))], ("Triangles", "As usual", "Heaviest here", "Limit"))}</details></section>"""


def main():
    body = "".join(boat(k + 1, *b) for k, b in enumerate(BOATS))
    said = "".join(f"<li><b>{e(a)}.</b> Now: {e(b)}.</li>" for a, b in REVIEW)
    body += f"""<section class="d"><h2>Someone who did not build them looked for faults</h2><p>The five worst of about eighty points, all repaired:</p><ul>{said}</ul>
<p><b>Still not perfect:</b> round rubber fenders show flat facets when you come very close; the long bare side of the tractor tug's house could carry more small things.</p>
<p>The names, the colours and the harbour are invented. The shapes are mixed from several real boats, so nobody can name one.</p></section>"""
    page = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Harbour and towing boats</title><meta name="viewport" content="width=device-width,initial-scale=1"><style>{P.STYLE}{P.MORE}.d>input[type=text]{{margin-bottom:14px}}</style></head><body>'
            '<header class="band top"><div class="in"><h1>Harbour and towing boats</h1><p>Twelve boats. Tick each one that is good enough; write a remark at one that is not. Then press “Copy my picks” and paste it in the chat. '
            'All pictures are made with the web machine’s processor. Click a picture to see it large. The steel work boat is on the page with the crew vessel.</p></div></header>'
            f'<main class="band"><div class="in">{body}</div></main><div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><script>{P.SCRIPT.replace("__TASK__", json.dumps("0892d"))}</script></body></html>\n')
    open(os.path.join(D, "index.html"), "w").write(page)


if __name__ == "__main__":
    main()
