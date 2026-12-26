"""The page on which the owner looks at a new van (task 0887b): pictures, the glass table with its drawing, the steps in depth, links to the real ones.

    ~/venv/bin/python tools/van_page.py tasks/0887_page/b

Reads ``img/*.jpg`` (made by ``tools/van_sheet.py``) and ``<van>_measures.json`` (``tools/van_measure.py``) in that folder. No picture of a real vehicle is on it, only links."""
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
@media(max-width:800px){.two,.three{grid-template-columns:1fr}h1{font-size:29px}table{font-size:14px}th,td{padding-right:6px}.d{padding:14px}}.part{margin:44px 0 6px;font-size:32px}"""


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
    path = lambda q, c: f'<polygon class="{c}" points="{" ".join(at(p) for p in q)}" fill="none" stroke="currentColor" stroke-width="{4 if c == "real" else 2.2}"{"" if c == "real" else ""}/>'       # noqa: E731
    return (f'<figure><svg viewBox="0 0 1000 {(y1 - y0 + 2 * pad) * s:.0f}" role="img" aria-label="{e(name)}: the real outline and ours laid over each other">'
            f'{path(lines[0], "real")}{"".join(path(q, "ours") for q in lines[1:])}</svg><figcaption>{e(name)}</figcaption></figure>')


def number(v, unit):
    return f"{v:.1f}°" if unit == "°" else f"{v:,.0f} mm" if abs(v) >= 10 else f"{v:.1f} mm"


def glass(m):
    body = "".join(f'<tr><td>{e(w)}</td><td class="n">{"–" if "distance" in w else number(r, u)}</td><td class="n">{number(o, u)}</td><td class="n">{"" if "distance" in w else f"{d:+.1f}"}{"" if "distance" in w else "°" if u == "°" else ""}</td></tr>'
                   for w, r, o, d, u in m["glass"])
    return f'<table><thead><tr><th>What</th><th class="n">Real</th><th class="n">Ours</th><th class="n">Off by</th></tr></thead><tbody>{body}</tbody></table>'


def steps(m):
    body = "".join(f'<tr><td>{e(w)}</td><td class="n">{e(want)}</td><td class="n">{v:.0f}</td></tr>' for w, want, v in m["steps"])
    return f'<table><thead><tr><th>Piece</th><th class="n">Aim, mm</th><th class="n">Ours, mm</th></tr></thead><tbody>{body}</tbody></table>'


def page(title, intro, sections, links):
    """``sections`` = [(id, title, one line, the content)]: each with a tick and a remark; one without a content is a heading between them."""
    numbers, n = [], 0
    for q in sections:
        n += bool(q[3])
        numbers.append(n)
    each = "".join(f'<h2 class="part" id="{i}">{e(t)}</h2><p>{more}</p>' if not body else f'<section class="d" id="{i}"><label class="h"><input type="checkbox" value="{n}" data-id="{e(t)}"><h2>{n} · {e(t)}</h2></label><p>{more}</p>{body}'
                   f'<input type="text" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}, {e(t)}"></section>' for n, (i, t, more, body) in zip(numbers, sections))
    real = "".join(f'<li><a href="{e(u)}">{e(t)}</a>{e(more)}</li>' for t, u, more in links)
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{e(title)}</title><meta name="claude:search" content="A page to judge a drawn delivery van: pictures from all sides, close-ups, grey and dusk pictures, tables of measured glass and depth, ticks, remarks and a copy bar."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{STYLE}{MORE}</style></head><body>'
            f'<header class="band top"><div class="in"><h1>{e(title)}</h1>{intro}</div></header><main class="band"><div class="in">{each}'
            f'<h2 id="real">The real ones, to look at beside ours</h2><p>Only links: pictures of a make do not go on our page.</p><ul>{real}</ul></div></main>'
            '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0887b2"))}</script></body></html>\n')


BROCHURE = "https://www.vw.co.za/idhub/content/dam/onehub_pkw/importers/za/brochures/cv/61589%20VW%20MY24%20Brochure%20Updates%20Crafter%202023_31%20JULY%20(1).pdf"
PHOTOS = "https://media.adtorqueedge.com/new-cars/vw-aus/brochures/crafter-van-brochure.pdf"
SHEET = ("https://groupcms-services-api.porsche-holding.com/dam/files/download/eb00d8d675182821774a2758e5e32657cf703224/70c9c3819e2036bacf98c0da172dcfd1/bd2db5cc-7448-4738-a20f-5d83f17c3d7f/"
         "abmessungen-vw-crafter-kastenwagen")


CADDY = "https://groupcms-services-api.porsche-holding.com/dam/files/download/5ff4555ecf5d25dbdf457f447e61e9631470d08c/88407d41a6b39287e2feea43fc145da9/0dd3443e-5960-4c95-8e9a-f98a52b2ee44/abmessungen-vw-caddy.pdf"
CARGO = "https://www.vw.co.za/idhub/content/dam/onehub_pkw/importers/za/brochures/cv/62243%20VW%20MY24%20Brochure%20Update%20Caddy%20Cargo%202023_8%20AUG%20(1).pdf"
KEY = '<div class="key"><span class="real"><i></i>the real one</span><span class="ours"><i></i>ours</span></div>'


INTRO = ("<p>Drawn after the Volkswagen Caddy Cargo of today: its proportions, glass, pillars, doors and build. Badge, name, grille and the lamps' light are ours.</p>"
         "<p>Is it right as it is? Tick what is good, write a remark where something is off, press <b>Copy my picks</b> and paste the line in the chat. The large van you said yes to is further down.</p>")


def small(folder):
    """The small city van's sections and its links."""
    with open(os.path.join(folder, "city_measures.json"), encoding="utf-8") as f:
        m = json.load(f)
    pic = lambda names, cols="two": pictures(folder, [("city_" + n, t) for n, t in names], cols)              # noqa: E731
    return [
        ("before", "Before and after", "The small van of round 1 and the new one, from the same place in the same light.", pic([("old_corner", "Before: round 1"), ("corner", "Now"), ("old_rear", "Before: round 1"), ("rear", "Now")])),
        ("sides", "From all sides", "White, 4.50 m long. Click a picture to see it large.", pic([("corner", "Front corner, sliding door's side"), ("rear", "Rear corner"), ("front", "Front"), ("back", "Rear"), ("side", "Driver's side"), ("right", "Sliding door's side")])),
        ("glass", "The glass, close", "The panes lie behind the sheet in a black printed border whose dots run out inwards; the bonnet's edge stands higher than the foot of the windscreen, and the wipers lie down behind it.", pic([("screen", "Windscreen, wipers, sensor box"), ("door", "Door window with its fixed front pane, mirror")])),
        ("face", "Lamp, face and rear, close", "Badge, grille and the lamps' lines of light are our own.", pic([("lamp", "Lamp, grille, bumper"), ("behind", "Rear lamp in its black post, hinges, bumper"), ("wheel", "Wheel and arch"), ("low", "From low down")])),
        ("small", "Handles, plate, rail", "Made the way they were mended on the large van.", pic([("handle", "Front door's handle"), ("slide", "Sliding door's handle and its rail"), ("plate", "Number plate under its visor")], "three")),
        ("grey", "The grey picture", "One grey, a low sun: only the shape speaks. The first four at Close-up, the last two at Normal.", pic([("grey_corner", "Front corner"), ("grey_rear", "Rear corner"), ("grey_lamp", "Lamp and bumper"), ("grey_door", "Door window and mirror"), ("grey_near_corner", "Front corner at Normal"), ("grey_near_rear", "Rear corner at Normal")])),
        ("dusk", "At dusk, lamps on", "", pic([("dusk_corner", "Front"), ("dusk_rear", "Rear")])),
        ("sizes", "Two lengths and its builds", "4.50 m and 4.85 m: front, doors, glass and lamps are the same pieces, only the load space grows.", pic([("sizes", "In front 4.50 m, behind it 4.85 m"), ("sizes_side", "From the side, one scale: 4.50 m above, 4.85 m below"), ("builds", "In front two rows of seats, then windows all round, at the back one flap instead of two doors"), ("builds_rear", "The same from behind")])),
        ("levels", "Near and far", "The same van at three levels: Close-up has at most 200,000 triangles, Normal 60,000, Traffic 12,000.", pic([("levels", "From the left: Close-up, Normal, Traffic")], "one")),
        ("table", "The glass, measured", "The real numbers come from the maker's sheet of dimensions (side and top) and from photos whose camera was worked out, ours from the finished van. Asked: within 30 mm, and within 2° for a slope. No straight front view was found: widths and heights seen from the front are read from a photo and may be about 10 mm off.",
         KEY + f'<div class="two">{"".join(drawing(k, v) for k, v in m["lines"].items())}</div>' + glass(m)),
        ("steps", "Steps in depth, measured", "How far one piece stands before or behind its neighbour.", steps(m))], [
        ("Volkswagen Caddy Cargo, brochure with photos", CARGO, " – the photos we compared with"), ("Volkswagen Caddy, sheet of dimensions with side and top view", CADDY, " – our numbers come from here")]


def large(folder):
    """The large van's sections and its links."""
    with open(os.path.join(folder, "large_measures.json"), encoding="utf-8") as f:
        m = json.load(f)
    pic = lambda names, cols="two": pictures(folder, names, cols)                                             # noqa: E731
    out = [
        ("mended", "Mended after your answer (25 Dec)", "Left: the van you said yes to. Right: now.",
         pic([("m_handle_old", "Front door's handle, before: a flap across an oval hole"), ("m_handle", "Now: bowl and grip of one width, the grip hinged in front, a lock behind it"),
              ("m_slide_old", "Sliding door, before"), ("m_slide", "Now"), ("m_rear_old", "Rear door, before"), ("m_rear", "Now"),
              ("m_plate_old", "Number plate, before: the black lining ran through the recess"), ("m_plate", "Now: the lining is open behind every recess, the plate flat on its holder"),
              ("m_arch_old", "Front arch, before: a bow laid on the sheet"), ("m_arch", "Now: a flare that grows out of the side, 34 mm over the wheel"), ("m_arch2_old", "Rear arch, before"), ("m_arch2", "Now")])
         + pic([("m_plate_dusk", "At dusk: two lamps in the visor light the plate (Vehicle lamps at All)")], "one")),
        ("far", "From far away", "What a picture 1,920 pixels wide shows, enlarged twice. Traffic had 5,900 triangles in all and has 9,800 now; from about 70 m a shape of under 1,000 takes over (it comes into the app with task 0885a).",
         pic([("far", "Rows: 25, 60, 70 and 150 m. Columns: Normal, Traffic before, Traffic now, the shape for further away")], "one")),
        ("before", "Before and after", "The large van of round 1 and the new one, from the same place in the same light.", pic([("old_corner", "Before: round 1"), ("corner", "Now")])),
        ("sides", "From all sides", "Silver, high roof, 5.99 m long. Click a picture to see it large.", pic([("corner", "Front corner, sliding door's side"), ("rear", "Rear corner"), ("front", "Front"), ("back", "Rear"), ("side", "Driver's side"), ("right", "Sliding door's side")])),
        ("glass", "The glass, close", "The panes lie behind the sheet in a black printed border whose dots run out inwards; you look through them at seats, wheel and the wall behind.", pic([("screen", "Windscreen, wipers, sensor box"), ("door", "Door window with its fixed front pane, mirror")])),
        ("face", "Lamp, face and rear, close", "Badge, grille and the lamps' lines of light are our own.", pic([("lamp", "Lamp, grille, bumper"), ("behind", "Rear lamp, hinges, step"), ("wheel", "Wheel and arch"), ("low", "From low down")])),
        ("grey", "The grey picture", "One grey, a low sun: only the shape speaks. The first four at Close-up, the last at Normal.", pic([("grey_corner", "Front corner"), ("grey_rear", "Rear corner"), ("grey_lamp", "Lamp and bumper"), ("grey_door", "Door window and mirror"), ("grey_near_corner", "Front corner at Normal, with 60,000 triangles")])),
        ("dusk", "At dusk, lamps on", "", pic([("dusk_corner", "Front"), ("dusk_rear", "Rear")])),
        ("sizes", "Lengths and heights", "Two wheelbases, three lengths, three roofs. Doors, screen and lamps are the same pieces on all six; only the load space grows.", pic([("sizes", "Front to back: 5.99 m, 6.84 m and 7.39 m, each with its two roofs"), ("sizes_side", "5.99 m, 6.84 m and 7.39 m from the side")], "two")),
        ("levels", "Near and far", "The same van at three levels: Close-up has at most 200,000 triangles, Normal 60,000, Traffic 12,000.", pic([("levels", "From the right: Close-up, Normal, Traffic")], "one")),
        ("table", "The glass, measured", "The real numbers come from the maker's own four-view drawing, ours from the finished van. Asked: within 30 mm, and within 2° for a slope. The drawing shows the van fully loaded; ours stands 50 mm higher on its springs, as an empty one does.",
         KEY + f'<div class="two">{"".join(drawing(k, v) for k, v in m["lines"].items())}</div>' + glass(m)),
        ("steps", "Steps in depth, measured", "How far one piece stands before or behind its neighbour.", steps(m))]
    links = [("Volkswagen Crafter, brochure with the four-view drawings (page 19)", BROCHURE, " – our numbers come from here"), ("Volkswagen Crafter, brochure with photos (pages 1 and 6)", PHOTOS, " – the photos we compared with"),
             ("Volkswagen Crafter, sheet of dimensions", SHEET, " – lengths, wheelbases, heights")]
    return out, links


def main(argv=None):
    folder = (argv or sys.argv[1:])[0]
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
        a, b = small(folder), large(folder)
        f.write(page("The small van", INTRO, [*a[0], ("large", "The large van", "As you said yes to it on 25 December, with what was mended after your answer.", ""), *[("large_" + i, t + " – large van", more, body) for i, t, more, body in b[0]]], a[1] + b[1]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
