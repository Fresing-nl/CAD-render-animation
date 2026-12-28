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
    narrow = '<style>@media(max-width:640px){table.num tr{display:grid;grid-template-columns:1.7fr 1fr .7fr .8fr}table.num tr>:first-child{grid-column:1/-1;border-bottom:0;padding-bottom:0}}</style>'
    return narrow + f'<table class="num"><thead><tr><th>What</th><th class="n">Real</th><th class="n">Ours</th><th class="n">Off by</th><th class="n">Allowed</th></tr></thead><tbody>{body}</tbody></table>'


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


def said_of(m, names=()):
    off = [r for r in m["glass"] if abs(r[4]) > r[6]]
    return f"{len(m['glass']) - len(off)} of {len(m['glass'])} numbers lie within what is allowed" + (": outside is " + ", ".join(f"“{r[0]}” ({r[4]:+.0f} mm)" for r in off) if off else "") + "."


def coach(folder):
    with open(os.path.join(folder, "coach_measures.json"), encoding="utf-8") as f:
        m = json.load(f)
    pic = lambda names, cols="two": V.pictures(folder, names, cols)                                             # noqa: E731
    return [
        ("coach", "The touring coach from all sides", "12.3 m long. You see: one tall leaning screen, glass high above the road as one black strip, luggage flaps right under the windows, mirrors hanging from the roof's edge.",
         pic([("c_corner", "Front, driver's side"), ("c_rear", "Rear, driver's side"), ("c_front", "Straight from the front"), ("c_back", "Straight from behind")])
         + pic([("c_side", "Driver's side. The black falls in a curve to the driver's window; every flap ends where a window ends")], "one")),
        ("coach_doors", "Its doors", "On the right, where the pavement is. They swing out and stand beside the bus.",
         pic([("c_right", "Door side, shut. The second door is in the bus's colour, flush with the flaps"), ("c_right_open", "Doors and luggage flaps open")], "one") + pic([("c_doors", "Seen from the pavement"), ("c_door", "The front door close by")])),
        ("coach_close", "The coach close by", "Is there anything that looks drawn instead of built?",
         pic([("c_screen", "The screen bends round the corner; wipers, sun blind and the driver's place behind it"), ("c_lamp", "Head lamp and the lower front in two parts"), ("c_tail", "Rear lamp, bumper, the grille beside the engine"), ("c_above", "The roof with the long housing of the air conditioning")])),
        ("coach_opens", "What opens on the coach", "Each one is a slider from 0 to 100 % in the app, with something to see behind it.",
         pic([("c_open", "Luggage flaps, front flap, driver's window, filler and roof cover, all open"), ("c_hold", "The luggage hold: a floor, walls and suitcases"), ("c_motor", "The motor cover and the engine")])),
        ("coach_mirrors", "Its mirrors", "Four kinds to choose from; these two are the most common.", pic([("c_mirror", "Hanging from the roof's edge: the usual ones on a coach"), ("c_mirror_arm", "On arms, as on the city bus")])),
        ("coach_long", "A long one", "14.9 m with three axles. The windows keep their size, there are more of them.", pic([("c_long", "14.9 m from the side")], "one") + pic([("c_long_corner", "The same length with the extra high floor: 18 cm higher"), ("c_near", "12.3 m, the lighter version for further away"), ("c_near_rear", "The same lighter version from behind")])),
        ("coach_dusk", "At dusk", "Lamps on, the inside lit.", pic([("c_dusk", "Front"), ("c_dusk_rear", "Rear")])),
        ("coach_shape", "Only the shape", "Left in one grey; right a striped sky, where every bump would bend the stripes.",
         pic([("c_grey", "Grey, front"), ("c_stripes", "Stripes, front"), ("c_grey_rear", "Grey, rear"), ("c_stripes_rear", "Stripes, rear. The one small spike above the crease is 2° off; paint does not show it")])),
        ("coach_table", "The coach, measured", "The real numbers were read from photos, so some are a range. " + e(said_of(m)) + " We asked for 30 mm and 2°; where a photo can't be read that well, more is allowed and the table says so.",
         KEY + f'<div class="two">{"".join(drawing(k, *v) for k, v in m["lines"].items())}</div>' + numbers(m["glass"]) + V.steps(m))]


def city_more(folder):
    """What the owner asked for on the city bus after his OK (28 Dec 2026)."""
    pic = lambda names, cols="two": V.pictures(folder, names, cols)                                             # noqa: E731
    return [
        ("mirrors", "City bus: four kinds of mirrors", "You asked for normal mirrors besides the cameras. Each kind also with housings in black or in the bus's colour.",
         pic([("m_cameras", "Cameras, as you saw them"), ("m_arm", "Large mirrors on arms that hang forward"), ("m_pillar", "Mirrors on the side pillars"), ("m_each", "One on an arm, one on the pillar")])),
        ("opens", "City bus: what opens", "Rear motor cover, flaps along the sill, covers of batteries and air conditioning, the charging socket's lid, front flap and driver's window: each from 0 to 100 %.",
         pic([("o_left", "Flaps along the sill, front flap, driver's window, charging lid and roof covers open"), ("o_motor", "The motor cover: electric drive, cables, cooling"), ("o_roof", "Batteries and air conditioning with their covers up"), ("o_nose", "The front flap: washer bottle, heater, fuses")])),
        ("more", "City bus: what else you choose", "Destination sign and bus number are typed by you; the sign's lamps in amber, white or green. Also: roof units with or without covers, four kinds of doors, bumpers, wheel covers, side windows with a small sliding pane, a bicycle rack, an advertising frame on the side, and every paint scheme of the trucks, your own logo too.",
         pic([("w_sign", "White sign, number 318, wheel covers, sliding panes, dark bumper"), ("w_rear", "Bicycle rack at the rear, an advertising frame on the side"), ("w_paint", "A paint scheme with an invented company's name"), ("w_logo", "Your own colours and name (your logo, once your brand kit has one)")]))]


CITY = [("VDL Citea, front corner", COMMONS + "VDL,_Busworld_Europe_2023,_Brussels_(P1140263).jpg", " – our proportions come from this bus"), ("VDL Citea in service, door side", COMMONS + "De_Lijn_VDL_Citea_LF-122_2914_04-03-2025.jpg", ""),
        ("VDL Citea in service, another colour", COMMONS + "EBS_4226_te_Purmerend.jpg", ""), ("VDL Citea, rear", COMMONS + "VDL,_Busworld_Europe_2023,_Brussels_(P1140260-RR).jpg", ""),
        ("Mercedes-Benz eCitaro", COMMONS + "StadsbusHTMeCitaro.jpg", " – how another maker does it")]


COACH = [("Mercedes-Benz Tourismo, front right", COMMONS + "Mercedes-Benz_Tourismo_Ollex.jpg", " – our proportions come from this coach"), ("The same, side", COMMONS + "Mercedes-Benz_E_15_RHD.jpg", ""),
         ("The same, from the front", COMMONS + "Honfleur_-_14600_-_2022.10.31_-_Grefis_-_Mercedes-Benz_Tourismo_(vue_avant)_©_Anthony_Levrot.jpg", ""),
         ("The same, from behind", COMMONS + "Honfleur_-_14600_-_2022.10.31_-_Grefis_-_Mercedes-Benz_Tourismo_(vue_arrière)_©_Anthony_Levrot.jpg", "")]


def write(folder, name, title, intro, sections, links):
    text = V.page(title, intro, sections, links).replace(json.dumps("0887b"), json.dumps("0888b"))
    with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
        f.write(text)


def main(argv=None):
    folder = (argv or sys.argv[1:])[0]
    write(folder, "index.html", "The touring coach, and more to choose on the city bus",
          "<p>New: the touring coach, drawn after the Mercedes-Benz Tourismo: its proportions, glass and build. Badge, front pattern and the lamps' light are ours. Below it: the mirrors, the things that open and the other choices you asked for on the city bus.</p>"
          "<p>Tick what is good, write a remark where something is off, press <b>Copy my picks</b> and paste the line in the chat. Seats and driver's place are simple for now; they get their own round later.</p>",
          [*coach(folder), *city_more(folder)], COACH + CITY[:1])
    write(folder, "city.html", "The city bus", "<p>The electric city bus as you said OK to it on 28 December, drawn after the VDL Citea.</p>", city(folder), CITY)
    return 0


if __name__ == "__main__":
    sys.exit(main())
