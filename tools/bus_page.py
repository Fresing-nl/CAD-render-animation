"""The page on which the owner looks at the new buses (task 0888b): pictures with one plain line each, the glass table with its drawings, links to the real ones.

    ~/venv/bin/python tools/bus_page.py tasks/0888_page/b

Reads ``img/*.jpg`` (made by ``tools/bus_sheet.py``) and ``<bus>_measures.json`` (``tools/bus_measure.py``) in that folder. No picture of a real bus is on it, only links."""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import van_page as V  # noqa: E402

e = V.html.escape
COMMONS = "https://commons.wikimedia.org/wiki/File:"
KEY = '<div class="key"><span class="real"><i></i>the real one</span><span class="ours"><i></i>ours</span></div>'


def drawing(name, real, ours):
    """Outlines laid over each other: thick = the real one's, thin = ours (several each)."""
    P = [p for q in real + ours for p in q]
    x0, x1, y0, y1 = min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P)
    pad = .04 * (x1 - x0)
    s = 1000 / (x1 - x0 + 2 * pad)
    line = lambda q, c, w: f'<polygon class="{c}" points="{" ".join(f"{(p[0] - x0 + pad) * s:.1f},{(y1 - p[1] + pad) * s:.1f}" for p in q)}" fill="none" stroke="currentColor" stroke-width="{w}"/>'       # noqa: E731
    return (f'<figure><svg viewBox="0 0 1000 {(y1 - y0 + 2 * pad) * s:.0f}" role="img" aria-label="{e(name)}: the real outline and ours laid over each other">'
            f'{"".join(line(q, "real", 4) for q in real)}{"".join(line(q, "ours", 2.2) for q in ours)}</svg><figcaption>{e(name)}</figcaption></figure>')


def numbers(rows):
    body = ""
    for what, lo, hi, ours, off, unit, trust in rows:
        real = V.number(lo, unit) if lo == hi else f"{lo:,.0f} – {V.number(hi, unit)}"
        asked = f"{trust:g}{'°' if unit == '°' else ' mm'}"
        body += f'<tr><td>{e(what)}</td><td class="n">{real}</td><td class="n">{V.number(ours, unit)}</td><td class="n">{"0" if not off else f"{off:+.0f}" if unit != "°" else f"{off:+.1f}"}</td><td class="n">{asked}</td></tr>'
    return f'<table><thead><tr><th>What</th><th class="n">Real</th><th class="n">Ours</th><th class="n">Off by</th><th class="n">Allowed</th></tr></thead><tbody>{body}</tbody></table>'


def city(folder):
    with open(os.path.join(folder, "city_measures.json"), encoding="utf-8") as f:
        m = json.load(f)
    pic = lambda names, cols="two": V.pictures(folder, names, cols)                                             # noqa: E731
    off = [r for r in m["glass"] if abs(r[4]) > r[6]]
    said = f"{len(m['glass']) - len(off)} of {len(m['glass'])} numbers lie within what is allowed" + (": outside is " + ", ".join(f"“{r[0]}” ({r[4]:+.0f} mm)" for r in off) if off else "") + "."
    return [
        ("around", "The city bus from all sides", "12.2 m long, electric, two double doors. Click a picture to see it large.",
         pic([("corner", "Front, driver's side. You see: one large bent screen, the sign above it, side windows as one black band"), ("rear", "Rear, driver's side. You see: upright rear lamps, the large flap with its grille, a dark panel round the rear window"),
              ("front", "Straight from the front"), ("back", "Straight from behind")])
         + pic([("side", "Driver's side. No doors here; under the glass long smooth panels, their joints right under joints of the windows")], "one")),
        ("doors", "The doors, shut and open", "Doors are on the right, where the pavement is. Each door has two leaves that swing inwards.",
         pic([("right", "Door side, shut"), ("right_open", "Door side, both doors open")], "one") + pic([("doors", "Seen from the pavement, doors open"), ("door", "The front door close: glass in a frame, black seals, a grab bar inside")])),
        ("close", "Close by", "Here a model gives itself away first: is there anything that looks drawn instead of built?",
         pic([("screen", "The screen: wipers, sun blind, the driver's place and yellow poles behind it; cameras on arms where mirrors used to be"), ("lamp", "Head lamp: our own line of light, two lenses deep behind clear plastic"),
              ("tail", "Rear lamp and bumper"), ("wheel", "Front wheel in its arch"), ("window", "Through the side windows: seats, poles, and out at the other side"), ("above", "The roof: batteries and air conditioning between the painted edges")])),
        ("dusk", "At dusk, the inside lit", "What passengers see in the evening.", pic([("dusk_corner", "Front"), ("dusk_doors", "Door side, doors shut")])),
        ("lengths", "A shorter one", "The same front, rear, doors and windows; a shorter bus has fewer windows, not narrower ones.", pic([("l1_corner", "9.3 m long"), ("l1_side", "9.3 m long, from the side")])),
        ("grey", "Only the shape", "Left in one grey, where only the shape speaks; right a striped sky, where every bump would bend the stripes.",
         pic([("grey_corner", "Grey, near (Close-up)"), ("stripes_corner", "Stripes, front corner"), ("grey_rear", "Grey, rear"), ("stripes_rear", "Stripes, rear"), ("grey_screen", "Grey, close by"), ("stripes_screen", "Stripes, close by: the screen mirrors calmly"),
              ("near_grey_corner", "Grey, the lighter version for further away (Normal)"), ("near_corner", "The same lighter version in colour")])),
        ("table", "The glass, measured", "The real numbers were read from photos, so some are a range. " + e(said) + " We asked for 30 mm and 2°; where a photo can't be read that well, more is allowed and the table says so.",
         KEY + f'<div class="two">{"".join(drawing(k, *v) for k, v in m["lines"].items())}</div>' + numbers(m["glass"])),
        ("steps", "Depth, measured", "How far one piece stands before or behind its neighbour. Too little depth is what makes a model look printed.", V.steps(m))]


CITY = [("VDL Citea, front corner", COMMONS + "VDL,_Busworld_Europe_2023,_Brussels_(P1140263).jpg", " – our proportions come from this bus"), ("VDL Citea in service, door side", COMMONS + "De_Lijn_VDL_Citea_LF-122_2914_04-03-2025.jpg", ""),
        ("VDL Citea in service, another colour", COMMONS + "EBS_4226_te_Purmerend.jpg", ""), ("VDL Citea, rear", COMMONS + "VDL,_Busworld_Europe_2023,_Brussels_(P1140260-RR).jpg", ""),
        ("Mercedes-Benz eCitaro", COMMONS + "StadsbusHTMeCitaro.jpg", " – how another maker does it")]


def main(argv=None):
    folder = (argv or sys.argv[1:])[0]
    intro = ("<p>The electric city bus, drawn after the VDL Citea: its proportions, glass, doors and build. Badge, colours and the lamps' light are ours.</p>"
             "<p>The only question: <b>does it look like a real bus?</b> Tick what is good, write a remark where something is off, press <b>Copy my picks</b> and paste the line in the chat. The touring coach comes on this page after your answer. "
             "Seats and driver's place are simple for now; they get their own round later.</p>")
    text = V.page("The city bus", intro, city(folder), CITY).replace(json.dumps("0887b"), json.dumps("0888b"))
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
        f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
