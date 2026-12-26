"""The page on which the owner looks at the eight cars (task 0836e3): a tick and a remark per car, pictures, the glass table, links to the real ones.

    ~/venv/bin/python tools/car_page.py tasks/0836_page/e3

Reads ``img/*.jpg`` (``tools/car_sheet.py``) and ``measures.json`` (``tools/car_measure.py``) in that folder. No picture of a real car is on it, only links."""
from __future__ import annotations

import html
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
from van_page import MORE, drawing, number, pictures  # noqa: E402
from vehicle_sheet import SCRIPT, STYLE  # noqa: E402

e = html.escape
WIKI = "https://commons.wikimedia.org/wiki/File:"
# id: (title, the real one, what is special, its set-ups' captions, the size read for the real one, links)
CARS = {
    "small": ("Small car", "Volkswagen up!", "Three doors in 3.60 m, a short nose, upright behind.", ("Driving school, sign on the roof", "Driver's door open", "Roof bars and tow ball"),
              (3600, 1645, 1910, 1489, 2420), ("Volkswagen_up!_White_(side).jpg", "Volkswagen_up!_White_(front_quarter).jpg")),
    "hatchback": ("Hatchback", "Volkswagen Golf 8", "The usual family car.", ("Driving school", "All four doors open", "Tailgate open"),
                  (4284, 1789, 2073, 1470, 2628), ("2020_Volkswagen_Golf_Style_1.5_Side.jpg", "2020_Volkswagen_Golf_Style_1.5_Front.jpg")),
    "estate": ("Estate", "Volkswagen Passat Variant (B9)", "Long roof with rails, dark rear windows.", ("Roof box", "Taxi", "Tailgate open, tow ball"),
               (4917, 1851, 2090, 1500, 2839), ("Volkswagen_Passat_Variant_B9_1X7A1965.jpg", "Volkswagen_Passat_Variant_B9_IMG_1221.jpg")),
    "saloon": ("Saloon", "BMW 3 (G20)", "Long bonnet, a boot of its own.", ("Taxi", "All four doors open", "Boot open"),
               (4709, 1827, 2068, 1440, 2851), ("BMW_G20_320i_Luxury_Line_Alpine_White_(3).jpg", "2019_BMW_330i_M_Sport_2.0_Front.jpg")),
    "electric_small": ("Small electric car", "Volkswagen ID.3", "Hardly any bonnet, a black roof and tailgate, no grille.", ("Roof bars", "Driver's door open", "Tailgate open"),
                       (4261, 1809, 2070, 1562, 2768), ("2020_Volkswagen_ID.3_1st_Side.jpg", "2020_Volkswagen_ID.3_1st_Front.jpg")),
    "electric_large": ("Large electric car, no grille", "Volkswagen ID.7", "Nearly five metres, one low bow from nose to tail.", ("Taxi", "All four doors open", "Tailgate open"),
                       (4961, 1862, 2141, 1537, 2969), ("2024_Volkswagen_ID.7_Pro_Launch_Edition_1_-_77kWh_(285PS)_Electric_-_Aquamarine_Blue_-_01-2024,_Side.jpg", "2024_Volkswagen_ID.7_77kWh_Pro_(Front).jpg")),
    "people": ("Taxi: family car with a high roof", "Volkswagen Touran", "Comes as a taxi in German taxi ivory; the sign goes off with one choice.", ("The same car without the sign", "With a roof box", "Tailgate open"),
               (4527, 1829, 2087, 1628, 2788), ("VW_Touran_2.0_TDI_Highline_(II,_Facelift)_–_f_29032026.jpg", "VW_Touran_2.0_TDI_Highline_(II,_Facelift)_–_h_29032026.jpg")),
    "old": ("Older hatchback", "Volkswagen Golf II (the eighties)", "Round lamps in a black grille, plastic bumpers, narrow tyres.", ("Roof bars", "Driver's door open", "Tailgate open, tow ball"),
            (3985, 1670, 0, 1415, 2473), ("Volkswagen_Golf_Mk2_5-door_19E_Grey_(1).jpg", "Volkswagen_Golf_II.jpg")),
}
STYLE_ = "details{margin:0 0 14px}summary{cursor:pointer;font-weight:600;padding:10px 0;font-size:17px}h3{font-size:19px;margin:18px 0 8px}.wide{overflow-x:auto}"


def table(rows):
    off = lambda d, u: f"{d:+.1f}{'°' if u == '°' else ''}"                                                   # noqa: E731
    body = "".join(f'<tr><td>{e(w)}</td><td class="n">{"–" if "outline" in w.lower() and r == 0 else number(r, u)}</td><td class="n">{number(o, u)}</td><td class="n">{"" if "outline" in w.lower() and r == 0 else off(d, u)}</td></tr>' for w, r, o, d, u in rows)
    return f'<table><thead><tr><th>What</th><th class="n">Real</th><th class="n">Ours</th><th class="n">Off by</th></tr></thead><tbody>{body}</tbody></table>'


def main(argv=None):
    folder = (argv or sys.argv[1:])[0]
    with open(os.path.join(folder, "measures.json"), encoding="utf-8") as f:
        M = json.load(f)
    has = lambda n: os.path.exists(os.path.join(folder, "img", n + ".jpg"))                                    # noqa: E731
    pic = lambda names, cols: pictures(folder, [q for q in names if has(q[0])], cols)                          # noqa: E731
    key = '<div class="key"><span class="real"><i></i>the real one</span><span class="ours"><i></i>ours</span></div>'
    each, sizes, links = [], [], []
    for n, (i, (title, real, said, ups, size, photos)) in enumerate(CARS.items(), 1):
        m = M[i]
        a, b = m["size"], size
        worst = max((abs(r[3]) for r in m["rows"] if r[4] == "mm"), default=0)
        each.append(
            f'<section class="d" id="{i}"><label class="h"><input type="checkbox" value="{n}" data-id="{e(title)}"><h2>{n} · {e(title)}</h2></label>'
            f'<p>{e(said)} Measured from the {e(real)}: {a[0] / 1000:.2f} m long, {a[1] / 1000:.2f} m wide, {a[3] / 1000:.2f} m high.</p>'
            + pic([(f"{i}_grey_front", "Grey: front corner"), (f"{i}_grey_side", "Grey: side"), (f"{i}_grey_rear", "Grey: rear corner"),
                   (f"{i}_colour_front", "In its colour, by day, from 5 m"), (f"{i}_colour_side", "Side"), (f"{i}_colour_rear", "Rear corner")], "three")
            + "<h3>Set-ups, by day from 5 m</h3>" + pic([(f"{i}_setup{k}", t) for k, t in enumerate(ups, 1)], "three")
            + "<h3>At dusk, lamps on</h3>" + pic([(f"{i}_dusk_front", "Front"), (f"{i}_dusk_rear", "Rear")], "two")
            + f'<details><summary>The glass, measured beside the real one (farthest off: {worst:.0f} mm)</summary>{key}<div class="two">{"".join(drawing(k, v) for k, v in m["lines"].items())}</div>{table(m["rows"])}</details>'
            f'<input type="text" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}, {e(title)}"></section>')
        t = m["triangles"]
        sizes.append(f'<tr><td>{n} · {e(title)}</td>' + "".join(f'<td class="n">{f"{x:,}" if x else "–"}<br><span class="ours">{y:,}</span></td>' for x, y in zip((b[0], b[1], b[2], b[3], b[4]), a))
                     + f'<td class="n">{t["close"]:,}</td><td class="n">{t["near"]:,}</td><td class="n">{t["light"]:,}</td></tr>')
        links.append(f"<li>{n} · {e(real)}: " + ", ".join(f'<a href="{e(WIKI + q)}">{w}</a>' for q, w in zip(photos, ("side", "corner") if i != "people" else ("front corner", "rear corner"))) + "</li>")
    intro = ("<p>Eight cars, each measured from one real car. Badge, grille and the light in the lamps are our own.</p>"
             "<p><b>Tick every car that may go into the app</b>, write a remark where something is off, press <b>Copy my picks</b> and paste the line in the chat.</p>")
    page = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Cars: eight designs</title><meta name="claude:search" content="Eight designed cars to choose from: small car, hatchback, estate, saloon, two electric cars, a taxi and an older car. Pictures of each in grey, in colour, with its set-ups and at dusk, with measurements. Tick the cars to keep, write remarks and copy the picks. A pick page or choice sheet."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{STYLE}{MORE}{STYLE_}</style></head><body>'
            f'<header class="band top"><div class="in"><h1>Cars: eight designs</h1>{intro}</div></header><main class="band"><div class="in">'
            + "<h2>All eight side by side</h2>" + pic([("line_up", "In their colours: 1 to 8 from the right"), ("line_up_grey", "In one grey: only the shape speaks")], "one") + "".join(each)
            + '<h2>Sizes and triangles</h2><p>Sizes in mm: the real one above, <span class="ours">ours</span> below. Triangles with wheels; the limits are 200,000 at Close-up, 60,000 at Normal and 12,000 at Traffic.</p>'
            '<div class="wide"><table><thead><tr><th>Car</th><th class="n">Length</th><th class="n">Width</th><th class="n">With mirrors</th><th class="n">Height</th><th class="n">Wheelbase</th><th class="n">Close-up</th><th class="n">Normal</th><th class="n">Traffic</th></tr></thead>'
            f'<tbody>{"".join(sizes)}</tbody></table></div>'
            '<h2>The real ones, to look at beside ours</h2><p>Only links: pictures of a make do not go on our page. The numbers for the glass were read from such photos, good to about 15 mm.</p>'
            f'<ul>{"".join(links)}</ul></div></main>'
            '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0836e3"))}</script></body></html>\n')
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    return 0


if __name__ == "__main__":
    sys.exit(main())
