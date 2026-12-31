"""The page on which the owner looks at a new machine (task 0891b): pictures, tables with their drawings, steps in depth, links to the real ones.

    ~/venv/bin/python tools/machine_page.py tasks/0891_page/b

Reads ``img/*.jpg`` (made by ``tools/machine_sheet.py``) and ``<machine>_measures.json`` (``tools/machine_measure.py``) in that folder. No picture of a real machine is on it, only links."""
from __future__ import annotations

import html
import json
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools.vehicle_sheet import SCRIPT, STYLE  # noqa: E402

e = html.escape
MORE = """.two{display:grid;grid-template-columns:repeat(2,1fr);gap:14px;margin-bottom:14px}.three{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-bottom:14px}.one{margin-bottom:14px}
table{border-collapse:collapse;width:100%;max-width:980px;font-size:16px;margin:0 0 14px}th,td{text-align:left;padding:7px 10px 7px 0;border-bottom:1px solid var(--line);vertical-align:top;overflow-wrap:anywhere}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap;padding-right:4px}svg{display:block;width:100%;height:auto;max-height:560px}
.key{display:flex;flex-wrap:wrap;gap:6px 22px;font-size:15px;margin:0 0 8px}.key i{display:inline-block;width:26px;height:0;border-top:4px solid;vertical-align:middle;margin-right:7px}
.real{color:light-dark(#b4420f,#ff9a5c)}.ours{color:light-dark(#1d62a8,#6db3f2)}a{color:light-dark(#1d62a8,#8cc4f5)}.top a{color:#8cc4f5}li{margin-bottom:6px}
@media(max-width:800px){.two,.three{grid-template-columns:1fr}h1{font-size:29px}table{font-size:14px}th,td{padding-right:6px}.d{padding:14px}}"""


def size_of(path):
    """A JPEG's width and height."""
    with open(path, "rb") as f:
        b = f.read()
    i = 2
    while i < len(b):
        k, n = b[i + 1], struct.unpack(">H", b[i + 2:i + 4])[0]
        if 0xC0 <= k <= 0xC3:
            h, w = struct.unpack(">HH", b[i + 5:i + 9])
            return w, h
        i += 2 + n
    raise ValueError(path)


def pictures(folder, names, cols):
    out = []
    for name, said in names:
        w, h = size_of(os.path.join(folder, "img", name + ".jpg"))
        out.append(f'<figure><a href="img/{name}.jpg"><img src="img/{name}.jpg" width="{w}" height="{h}" loading="lazy" alt="{e(said)}"></a><figcaption>{e(said)}</figcaption></figure>')
    return f'<div class="{cols}">{"".join(out)}</div>'


def drawing(name, lines):
    """Two outlines laid over each other: the real one's, ours."""
    P = [p for q in lines for p in q]
    x0, x1, y0, y1 = min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P)
    pad = .04 * (x1 - x0)
    s = 1000 / (x1 - x0 + 2 * pad)
    at = lambda p: f"{(p[0] - x0 + pad) * s:.1f},{(y1 - p[1] + pad) * s:.1f}"                                 # noqa: E731
    path = lambda q, c: f'<{"polyline" if c == "real" else "polygon"} class="{c}" points="{" ".join(at(p) for p in q)}" fill="none" stroke="currentColor" stroke-width="{4 if c == "real" else 2.2}"/>'       # noqa: E731
    return (f'<figure><svg viewBox="0 0 1000 {(y1 - y0 + 2 * pad) * s:.0f}" role="img" aria-label="{e(name)}: the real outline and ours laid over each other">'
            f'{path(lines[0], "real")}{"".join(path(q, "ours") for q in lines[1:])}</svg><figcaption>{e(name)}</figcaption></figure>')


def number(v, unit):
    return f"{v:.1f}°" if unit == "°" else f"{v:,.0f} mm" if abs(v) >= 10 else f"{v:.1f} mm"


def glass(rows):
    body = "".join(f'<tr><td>{e(w)}</td><td class="n">{"–" if "distance" in w else number(r, u)}</td><td class="n">{number(o, u)}</td><td class="n">{"" if "distance" in w else f"{d:+.1f}"}{"" if "distance" in w else "°" if u == "°" else ""}</td></tr>'
                   for w, r, o, d, u in rows)
    return f'<table><thead><tr><th>What</th><th class="n">Real</th><th class="n">Ours</th><th class="n">Off by</th></tr></thead><tbody>{body}</tbody></table>'


def steps(m):
    body = "".join(f'<tr><td>{e(w)}</td><td class="n">{e(want)}</td><td class="n">{v:.0f}</td></tr>' for w, want, v in m["steps"])
    return f'<table><thead><tr><th>Piece</th><th class="n">Aim, mm</th><th class="n">Ours, mm</th></tr></thead><tbody>{body}</tbody></table>'


def page(title, intro, sections, links):
    """``sections`` = [(id, title, one line, the content)]: each with a tick and a remark."""
    each = "".join(f'<section class="d" id="{i}"><label class="h"><input type="checkbox" value="{n}" data-id="{e(t)}"><h2>{n} · {e(t)}</h2></label><p>{more}</p>{body}'
                   f'<input type="text" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}, {e(t)}"></section>' for n, (i, t, more, body) in enumerate(sections, 1))
    real = "".join(f'<li><a href="{e(u)}">{e(t)}</a>{e(more)}</li>' for t, u, more in links)
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{e(title)}</title><meta name="viewport" content="width=device-width,initial-scale=1"><style>{STYLE}{MORE}</style></head><body>'
            f'<header class="band top"><div class="in"><h1>{e(title)}</h1>{intro}</div></header><main class="band"><div class="in">{each}'
            f'<h2 id="real">The real ones, to look at beside ours</h2><p>Only links: pictures of a make do not go on our page.</p><ul>{real}</ul></div></main>'
            '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0891b"))}</script></body></html>\n')


SHEET = "https://www.linde-mh.com/media/Datasheets/EN_ds_h35_h50_1204_en_b_0724_view.pdf"
BROCHURE = "https://www.linde-mh.com/media/Brochures/EN_p_h20_h35_1202_01_en_a_1019.pdf"


def forklift(folder):
    with open(os.path.join(folder, "forklift_measures.json"), encoding="utf-8") as f:
        m = json.load(f)
    pic = lambda names, cols="two": pictures(folder, names, cols)                                             # noqa: E731
    key = '<div class="key"><span class="real"><i></i>the real one</span><span class="ours"><i></i>ours</span></div>'
    out = [
        ("back", "The bumps at the back, before and after", "The counterweight has its lines drawn anew: one long curve round the back, one shoulder, one line over the fins, one arch. In the third and fourth row the truck is black gloss under "
         "striped lights (on a good surface the stripes run in even curves) and grey with the places our new check found in red.", pic([("before_weight", "Before"), ("weight", "Now"), ("before_rear", "Before"), ("rear", "Now"), ("stripes_before", "Before, striped lights"),
         ("stripes_after", "Now, striped lights"), ("map_before", f"Before: {m['places'][0]} places not smooth"), ("map_after", f"Now: {m['places'][1]} small ones, on dark parts and edges")])),
        ("before", "Before and after", "The forklift of round 1 and the new one, from the same place in the same light.", pic([("old_corner", "Before: round 1"), ("corner", "Now")])),
        ("sides", "From all sides", "Click a picture to see it large.", pic([("corner", "Front corner"), ("rear", "Rear corner"), ("side", "Side"), ("front", "Front"), ("back", "Rear"), ("low", "From low down")])),
        ("mast", "The mast, close", "Two rails running in each other on rollers, chains over their wheels with their anchors, hoses, lift and tilt cylinders. The paint is worn where rollers run and pallets slide.", pic([("mast", "Rails, chains, hoses"), ("wheel", "Forks' carriage, wheel, fender")])),
        ("cab", "The cab, close", "The door in its rubber, two panes that slide, hinges, handle; inside the seat, wheel, levers, pedals and a screen.", pic([("door", "Cab door and guard"), ("inside", "Seen into the cab")])),
        ("weight", "The counterweight, close", "One heavy casting: shoulder, fins before the radiator, the pocket with its tow pin, the weight cast in.", pic([("weight", "Counterweight and lamps"), ("roof", "From above: guard bars, roof pane, beacon")])),
        ("up", "Mast low, half way and up", "Everything follows: inner rails, chains, hoses, cylinders. It is a picture, not a load chart: what a machine may lift stands on its own plate.", pic([("up_low", "Low"), ("up_half", "Half way, 1.55 m"), ("up_full", "Up, 3.10 m, leaning 5° forward")], "three")),
        ("grey", "The grey picture", "One grey, a low sun: only the shape speaks. The last one at Normal, with 60,000 triangles.", pic([("grey_corner", "Front corner"), ("grey_rear", "Rear corner"), ("grey_mast", "Mast"), ("grey_near", "Front corner at Normal")])),
        ("levels", "Near and far", "The same truck at three levels: Close-up has at most 200,000 triangles, Normal 60,000, Traffic 6,000.", pic([("levels", "From the right: Close-up, Normal, Traffic")], "one")),
        ("sizes", "The sizes, against the data sheet", "The raised mast ends 52 mm lower than on the sheet; everything else is within 5 mm.", glass(m["sizes"])),
        ("table", "Glass, guard and counterweight, measured", "The real numbers were read from the maker's own side and top view, ours from the finished truck. Asked: outlines within 20 mm, glass within 30 mm, slopes within 2°. One spot of the counterweight's back is 1 mm over; the windscreen is 24 to 30 mm narrower.",
         key + f'<div class="two">{"".join(drawing(k, v) for k, v in m["lines"].items())}</div>' + glass(m["glass"])),
        ("steps", "Steps in depth, measured", "How far one piece stands before or behind its neighbour.", steps(m))]
    if os.path.exists(os.path.join(folder, "telehandler_measures.json")):
        new, more = telehandler(folder)
        out = new + [(i, "Forklift (you have seen it): " + t[0].lower() + t[1:], a, b) for i, t, a, b in out]
        intro = ("<p>New: the telehandler, sections 1 to 10. Drawn after a real 4 t, 17 m machine (JCB 540-170): its proportions, cab, boom and build. Colour, badge, name, lamps and engine cover are ours.</p>"
                 "<p>Tick what looks right to you, write a remark where something is off, press <b>Copy my picks</b> and paste the line in the chat. The forklift you liked follows below it, unchanged.</p>")
        return page("The telehandler, and the diesel forklift", intro, out, more + [("Linde H35 – H50, data sheet", SHEET, " – the forklift's sizes and views"), ("Linde H20 – H35, brochure", BROCHURE, " – the forklift's photos")])
    intro = ("<p>Drawn after a real 3.5 t diesel truck of today (Linde H35): its proportions, posts, glass, mast and build. Colour, badge, name, fins and lamps are ours.</p>"
             "<p>Tick what looks right to you, write a remark where something is off, press <b>Copy my picks</b> and paste the line in the chat. You liked this truck; new are the smooth back, the check for smooth surfaces and that it now comes in pieces: other masts, a roof guard instead of the cab, gas or electric fit on it.</p>")
    links = [("Linde H35 – H50, data sheet", SHEET, " – our sizes, the side view and the top view come from here"), ("Linde H20 – H35, brochure", BROCHURE, " – the photos we compared with")]
    return page("The diesel forklift", intro, out, links)


JCB = "https://d1d8ii8cvb88ki.cloudfront.net/pktrucks/product-specsheets/Q00534-jcb-540-170-4x4-telehandler-brochure.pdf"
MANITOU = "https://l-lynch.com/uploads/Product%20Specification%20Sheets/Lynch_Telehandlers-Manitou-MT1840.pdf"


def telehandler(folder):
    """The sections of the telehandler: they stand first, the forklift he has seen comes after them."""
    with open(os.path.join(folder, "telehandler_measures.json"), encoding="utf-8") as f:
        m = json.load(f)
    pic = lambda names, cols="two": pictures(folder, [("t_" + n, w) for n, w in names], cols)                 # noqa: E731
    key = '<div class="key"><span class="real"><i></i>the real one</span><span class="ours"><i></i>ours</span></div>'
    out = [
        ("t_sides", "Telehandler: from all sides", "4 t, 17 m, with stabilisers. Click a picture to see it large.", pic([("corner", "Front corner"), ("rear", "Rear corner"), ("side", "Left side"), ("right", "Right side"), ("front", "Front"), ("back", "Rear")])),
        ("t_up", "Telehandler: low, half way and up", "Stabilisers down on their feet, the four sections out, cylinders and hoses follow, the forks stay level. It is a picture, not a load chart: what a machine may lift stands on its own plate.",
         pic([("low", "Low, as it drives"), ("half", "Half way"), ("top", "Fully up: forks at 16.7 m")], "three")),
        ("t_boom", "Telehandler: boom and head, close", "Four sections in each other, each with its collar, white wear pads and screws; the cylinder that pushes them out on top; the head with its coupler, the forks on their shaft.",
         pic([("head", "Head, carriage and forks"), ("collars", "Collars and wear pads")])),
        ("t_legs", "Telehandler: stabilisers and wheels, close", "Folded up while driving, down on a flat foot while lifting.", pic([("legs", "Stabilisers folded up"), ("legs_down", "Stabiliser down"), ("wheel", "Wheel, hub, mudguard"), ("under", "The lifting cylinder under the boom")])),
        ("t_cab", "Telehandler: the cab, close", "Door in its rubber with two panes, hinges, handle, steps; inside the seat, wheel, levers and the load display.", pic([("door", "Cab door and steps"), ("inside", "Seen into the cab")])),
        ("t_back", "Telehandler: engine side and tower, close", "Engine box beside the boom with its grille, exhaust and air filter; the tower with the boom's pin and hoses; the counterweight with its tow pin.", pic([("engine", "Engine side"), ("tower", "Tower, tank and counterweight")])),
        ("t_grey", "Telehandler: the grey picture and the smooth check", f"One grey, a low sun: only the shape speaks. The check finds {m['places'][0]} small places at Close-up (the forklift has 63): most on seals, dark edges and where nobody looks, a few small ones at the edges of the counterweight and the engine box.",
         pic([("grey_corner", "Front corner"), ("grey_rear", "Rear corner"), ("stripes", "Black gloss under striped lights: even stripes = smooth"), ("near", "In colour at Normal, 60,000 triangles")])),
        ("t_sizes", "Telehandler: the sizes, against the data sheet", "All within 25 mm. The reach is measured to the middle of a load, 0.6 m out on the forks; the sheet does not say to where it measures.", glass(m["sizes"])),
        ("t_table", "Telehandler: outlines and glass, measured", "The real numbers were read from the maker's own side and front view (± 5 mm), ours from the finished machine. Asked: outlines within 20 mm, glass within 30 mm. One is over: the folded stabiliser, 22.5 mm at one corner of its foot.",
         key + f'<div class="two">{"".join(drawing(k, v) for k, v in m["lines"].items())}</div>' + glass(m["glass"])),
        ("t_steps", "Telehandler: steps in depth, measured", "How far one piece stands before or behind its neighbour.", steps(m))]
    return out, [("JCB 540-170, brochure with sizes and views", JCB, " – the telehandler's sizes, side view and front view come from here"), ("Manitou MT 1840, data sheet", MANITOU, " – the photo we compared details with")]


def main(argv=None):
    folder = (argv or sys.argv[1:])[0]
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
        f.write(forklift(folder))
    return 0


if __name__ == "__main__":
    sys.exit(main())
