"""The owner's page of the telehandlers and work platforms (task 0891d): pictures and ``index.html`` with a tick and a remark per kind.

    ~/venv/bin/python tools/reach_page.py --out tasks/0891_page/d [--only site,turning] [--part 1/3] [--missing] [--samples 14]
    ~/venv/bin/python tools/reach_page.py --out tasks/0891_page/d --page-only
"""
from __future__ import annotations

import argparse
import html
import json
import os
import sys

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
LYNCH = "https://l-lynch.com/uploads/Product%20Specification%20Sheets/"
FRONT, REAR = "low:corner", "low:rear"


def usual(a, b, ends, close=(), more=(), second=FRONT):
    """The pictures each kind has: ``a`` = its start, ``b`` = the second look, ``ends`` = [(words, choices, view)] of what moves."""
    return [("Front", a, {}, FRONT, False), ("The same, grey: only the shape", a, {}, FRONT, True), ("Rear", a, {}, REAR, False), *((w, a, {}, v, False) for w, v in close),
            *((w, a, g, v, False) for w, g, v in ends), ("The second look", b, {}, second, False), *more]


# (id, title, what to look at, pictures, [(what, real, ours)], [(source, link)])
KINDS = [
    ("site", "Telehandler for the site, 12 to 17 m", "The one you approved, now built from the frame's pieces, with a 12 m and a 14 m size.",
     usual("site_17m", "site_12m", [("Boom down and in, wheels turned", {"to_steer": 36}, "corner"), ("Boom up and out, legs down, forks tipped", {"to_raise": 60, "to_extend": 99, "to_legs": 100, "to_tip": -25}, "corner")], more=[("The middle size, 14 m", "site_14m", {}, FRONT, False)], second=REAR),
     [("Height (17 / 12 m)", "2,690 / 2,590", "2,690 / 2,590"), ("Width", "2,440 / 2,350", "2,440 / 2,350"), ("Wheelbase", "2,750", "2,750"), ("Lifts to", "16,700 / 13,800 / 12,300", "16,700 / 13,800 / 12,300")],
     [("JCB 535-125, 12 m", LYNCH + "Lynch_Telehandlers-JCB-535-125.pdf"), ("JCB 540-170, 17 m", "https://d1d8ii8cvb88ki.cloudfront.net/pktrucks/product-specsheets/Q00534-jcb-540-170-4x4-telehandler-brochure.pdf")]),
    ("turning", "Telehandler with a turning upper part, 16 to 30 m", "Cab, engine and boom turn over the wheels; four legs cross under it and lift it off its wheels.",
     usual("rotating_25m", "rotating_30m", [("Legs in, wheels turned", {"to_steer": 30}, "corner"), ("Legs down, turned, boom up and out", {"to_legs": 100, "to_raise": 60, "to_extend": 99, "to_slew": 60}, "corner")],
           [("Two legs, one above the other", "1.7 0 .75;1 .35 .25;3.0")], [("The smallest, 16 m", "rotating_16m", {}, FRONT, False)], second=REAR),
     [("Wheelbase (25 m)", "3,050", "3,050"), ("Width", "2,490", "2,490"), ("Height", "3,050", "3,050"), ("Over the legs", "5,555", "5,520"), ("Lifts to", "15,700 / 20,900 / 24,700 / 29,800", "the same")],
     [("Manitou MRT 2150 / 2550", "https://www.colle.eu/media/8161/manitou-mrt2150-en.pdf"), ("Magni RTH 6.30", "https://www.colle.eu/media/11661/rth-630_en.pdf"), ("Manitou MRT 1645", "https://www.manitou.com/en-DK/our-machines/rotating-telehandlers/mrt-1645-115")]),
]
LEFT_OUT = ()


def page() -> str:
    import vehicle_sheet as VS
    e = html.escape
    out = []
    for k, (i, title, about, shots, sizes, links) in enumerate(KINDS, 1):
        figs = "".join(f'<figure><a href="img/{i}_{n}.jpg"><img loading="lazy" src="img/{i}_{n}.jpg" width="760" height="570" alt="{e(title)}: {e(q[0])}"></a><figcaption>{e(q[0])}</figcaption></figure>' for n, q in enumerate(shots, 1))
        rows = "".join(f"<tr><th>{e(a)}</th><td>{e(b)}</td><td>{e(c)}</td></tr>" for a, b, c in sizes)
        src = " · ".join(f'<a href="{e(u)}">{e(t)}</a>' for t, u in links)
        out.append(f'<section class="d" id="{i}"><label class="h"><input type="checkbox" data-id="{i}" value="{k}"><h2>{k}. {e(title)}</h2></label><p>{e(about)}</p><div class="two">{figs}</div>'
                   f'<div class="wide"><table><thead><tr><th>mm</th><th>Real</th><th>Ours</th></tr></thead><tbody>{rows}</tbody></table></div>{f"<p class=src>Real ones to compare with: {src}</p>" if src else ""}'
                   f'<label>Anything to change? <input type="text" data-n="{k}" placeholder="Leave empty when it is good"></label></section>')
    if LEFT_OUT:
        out.append("<section class=\"d\"><h2>Left out</h2><ul>" + "".join(f"<li>{e(q)}</li>" for q in LEFT_OUT) + "</ul></section>")
    style = VS.STYLE + (":root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}.two{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,340px),1fr));gap:12px;margin-bottom:14px}"
                        "figure{margin:0}figcaption{font-size:.88em;opacity:.8;margin-top:3px}.two img{width:100%;height:auto;display:block}.wide{overflow-x:auto}table{border-collapse:collapse;font-size:.92em}td,th{text-align:left;padding:3px 14px 3px 0}.src{font-size:.88em}.src a{color:inherit}")
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Telehandlers and work platforms (0891d)</title><meta name="claude:search" content="Picture sheet of the telehandlers and work platforms drawn for Fresing Render, each from several sides, in grey, at both ends of what moves, beside real sizes. Tick what is good, write remarks, copy the picks."><style>{style}</style></head><body>'
            f'<div class="band top"><div class="in"><h1>Telehandlers and work platforms</h1><p>{len(KINDS)} kinds, each with what moves at both ends and a second look. Tick what is good; write what should be different. Then press Copy my picks and paste it in the chat. '
            'Our own shapes, no make. Pictures, not load charts.</p></div></div><main class="band"><div class="in">' + "".join(out) +
            '</div></main><div id="bar"><div class="in"><input type="text" id="note" placeholder="A note about all of them"><button id="copy">Copy my picks</button><div id="out"></div></div></div>'
            f'<script>{VS.SCRIPT.replace("__TASK__", json.dumps("0891d"))}</script></body></html>')


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True)
    p.add_argument("--only", default="", help="kinds, by commas")
    p.add_argument("--part", default="1/1", help="which share of the kinds: 2/3")
    p.add_argument("--width", type=int, default=760)
    p.add_argument("--samples", type=int, default=14)
    p.add_argument("--missing", action="store_true", help="only pictures that are not there yet")
    p.add_argument("--page-only", action="store_true")
    a = p.parse_args(argv)
    img = os.path.join(a.out, "img")
    os.makedirs(img, exist_ok=True)
    if not a.page_only:
        import bpy                                                     # noqa: F401
        import truck_sheet as T
        only, (k, n) = [q for q in a.only.split(",") if q], (int(q) for q in a.part.split("/"))
        for i, _t, _a, shots, _s, _l in [q for q in KINDS if not only or q[0] in only][k - 1::n]:
            for grey in (False, True):
                todo = [(f"{i}_{m}", q[1], q[2], q[3]) for m, q in enumerate(shots, 1) if q[4] == grey and not (a.missing and os.path.exists(os.path.join(img, f"{i}_{m}.jpg")))]
                if todo:
                    T.shoot(todo, img, a.width, a.samples, grey)
    with open(os.path.join(a.out, "index.html"), "w", encoding="utf-8") as f:
        f.write(page())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
