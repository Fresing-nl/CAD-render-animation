"""The page on which the owner looks at the new buses (task 0888b): pictures with one plain line each, the glass table with its drawings, links to the real ones.

    ~/venv/bin/python tools/bus_page.py tasks/0888_page/b          (the page is the folder's last name: PAGES)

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


def within(m):
    """How many numbers lie within what is allowed, and which do not."""
    off = [r for r in m["glass"] if abs(r[4]) > r[6]]
    return f"{len(m['glass']) - len(off)} of {len(m['glass'])} numbers lie within what is allowed" + (": outside is " + ", ".join(f"“{r[0]}” ({r[4]:+.0f} mm)" for r in off) if off else "") + "."


def regional_and_articulated(folder):
    m = {}
    for t in ("regional", "articulated"):
        with open(os.path.join(folder, t + "_measures.json"), encoding="utf-8") as f:
            m[t] = json.load(f)
    pic = lambda names, cols="two": V.pictures(folder, names, cols)                                             # noqa: E731
    return [
        ("r_around", "Regional bus: from all sides", "13.1 m long, diesel. The bus between villages and town. In front you step in without a stair; behind the second door the floor lies higher, over the engine, and the windows step up with it.",
         pic([("r_corner", "Front, driver's side: one large screen with the sign inside it, a low dark line from lamp to lamp"), ("r_rear", "Rear, driver's side: round lamps in a dark strip, slats for the engine's air behind the wheel"),
              ("r_front", "Straight from the front"), ("r_back", "Straight from behind: a rear window, below it the large flap over the engine")])
         + pic([("r_side", "Driver's side. The sides reach down in one piece; the windows step up towards the rear; behind the rear wheel the lower edge rises")], "one")),
        ("r_doors", "Regional bus: doors shut and open", "",
         pic([("r_right", "Door side, shut"), ("r_right_open", "Door side, both doors open")], "one") + pic([("r_doors", "Seen from the pavement, doors open"), ("r_door", "The front door close by")])),
        ("r_close", "Regional bus: close by", "Is there anything that looks drawn instead of built?",
         pic([("r_screen", "The screen, wipers, sun blind and driver's place"), ("r_lamp", "Head lamp: two round lenses deep behind clear plastic, our own line of light, the fog lamp below"),
              ("r_step", "Behind the second door: the windows begin higher"), ("r_slats", "Slats at the side: here the engine gets its air"), ("r_tail", "Rear lamps and bumper"), ("r_above", "From above: the roof with its painted edge")])),
        ("r_high", "Regional bus with a high floor", "The other kind of regional bus, for longer trips: 12.2 m, a few steps up at the door, luggage under the floor. One choice in the list changes it.",
         pic([("h_corner", "Front: the same face, the screen and the roof higher"), ("h_rear", "Rear")]) + pic([("h_right", "Door side: all windows at one height, luggage flaps below")], "one") + pic([("h_flaps", "The luggage flaps between the wheels, close by")], "one")),
        ("r_more", "Regional bus: evening, and a short one", "The short one is 10.75 m: fewer windows, not narrower ones.",
         pic([("r_dusk", "At dusk, the inside lit"), ("r_dusk_doors", "At dusk, door side"), ("r_l1_corner", "10.75 m long"), ("r_l1_side", "10.75 m long, from the side")])),
        ("r_grey", "Regional bus: only the shape", "Left in one grey, where only the shape speaks; right a striped sky, where every bump would bend the stripes.",
         pic([("r_grey", "Grey, front corner"), ("r_stripes", "Stripes, front corner"), ("r_grey_rear", "Grey, rear"), ("r_stripes_rear", "Stripes, rear"), ("r_near_grey", "The lighter version for further away (Normal), grey"), ("r_near", "The same lighter version in colour")])),
        ("a_around", "Articulated bus: from all sides", "18.75 m long, the longest bus in a town; it bends in the middle. Front, rear, doors and windows are those of the city bus you approved; new is the joint.",
         pic([("a_corner", "Front, door side, in a slight bend"), ("a_rear", "Rear, driver's side, in a slight bend")]) + pic([("a_side", "Straight, driver's side"), ("a_right_open", "Straight, door side, all doors open")], "one")),
        ("a_bend", "Articulated bus: the joint", "The folds between the halves are called a bellows: cloth with a light rib on every fold and a stronger ring in the middle. The bend and the tip are the real thing, not a drawn picture: every fold moves.",
         pic([("a_joint", "Straight"), ("a_in", "In a tight turn, the inner side: folds pushed together"), ("a_out", "The same turn, the outer side: folds pulled open"), ("a_curve", "The same turn from above")])
         + pic([("a_tip", "Over a hump: the rear half tips, the folds open more at the top than below")], "one")),
        ("a_inside", "Articulated bus: the joint from inside and below", "One stands here on a round metal plate that turns under one's feet, folds on both sides.",
         pic([("a_inside", "Looking back through the joint, straight, evening light"), ("a_inside_bent", "The same place in a bend"), ("a_table", "The turning plate from above, bent 30°; folds, roof and sides taken away"), ("a_below", "From the road: the folds go round below too, under them the frame of both halves")])),
        ("a_more", "Articulated bus: evening, other lengths, only the shape", "",
         pic([("a_dusk", "At dusk, the inside lit"), ("a_l3", "24.7 m with two joints, as some towns run them on their own lanes"), ("a_grey", "The joint in one grey"), ("a_near", "The joint in the lighter version for further away (Normal)")]) + pic([("a_l1", "The usual shorter one, 18.1 m")], "one")),
        ("table", "Measured", "The regional bus against a photo of a 13 m Iveco Crossway LE: " + e(within(m["regional"])) + " We asked for 30 mm and 2°; where a photo can't be read that well, more is allowed and the table says so.",
         KEY + f'<div class="two">{"".join(drawing(k, *v) for k, v in m["regional"]["lines"].items())}</div>' + numbers(m["regional"]["glass"])
         + "<h3>The joint of the articulated bus</h3><p>" + e(within(m["articulated"])) + "</p>" + numbers(m["articulated"]["glass"])),
        ("steps", "Depth, measured", "How far one piece stands before or behind its neighbour. Too little depth is what makes a model look printed.", "<h3>Regional bus</h3>" + V.steps(m["regional"]))]


REGIONAL = [("Iveco Crossway LE, 13 m, front corner", COMMONS + "Qbuzz_R-Net_Iveco_Crossway_LE_(13mtr)_6316_25-02-2022.jpg", " – our proportions come from this photo"), ("Iveco Crossway LE, 13 m, another colour", COMMONS + "QBuzz_StreekBuzz_Iveco_Crossway_LE_(13mtr)_6503_19-09-2021.jpg", ""),
            ("Iveco Crossway LE, 12 m", COMMONS + "Hansabuss_Iveco_Crossway_LE_(12mtr)_069_GJJ_21-09-2022.jpg", ""), ("Volvo 8900", COMMONS + "Volvo_8900_Euro6_Värmlandstrafik.jpg", " – how another maker does it"),
            ("Mercedes-Benz Intouro, high floor", COMMONS + "Rail_substitute_buses_at_Høje_Taastrup_Station_2025_03.jpg", ""), ("VDL Citea articulated", COMMONS + "GVB_VDL_Citea_LF-181_2406_24-02-2026.jpg", " – the whole bus with its joint"),
            ("A joint close by, from outside", COMMONS + "MTA_XD60_Artic_Joint_Connection_12-12-2026.jpg", ""), ("A joint from inside", COMMONS + "De_Lijn_4153_-_Van_Hool_AG500_-_bellows.jpg", "")]


def main(argv=None):
    folder = (argv or sys.argv[1:])[0]
    if os.path.basename(os.path.normpath(folder)) == "c":
        intro = ("<p>Two new buses: the <b>regional bus</b> with a front and rear of its own, and the <b>articulated bus</b> with a joint of real folds. Badge, colours and the lamps' light are ours.</p>"
                 "<p>The only question: <b>do they look like real buses?</b> Tick what is good, write a remark where something is off, press <b>Copy my picks</b> and paste the line in the chat. Click a picture to see it large. "
                 "What you asked for on every bus (kinds of mirrors, sign text, covers and flaps that open, bike rack, posters …) is being built for the city bus and comes on these too. Seats and driver's place are simple for now.</p>")
        text = V.page("Regional bus and articulated bus", intro, regional_and_articulated(folder), REGIONAL).replace(json.dumps("0887b"), json.dumps("0888c"))
        with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
            f.write(text)
        return 0
    intro = ("<p>The electric city bus, drawn after the VDL Citea: its proportions, glass, doors and build. Badge, colours and the lamps' light are ours.</p>"
             "<p>The only question: <b>does it look like a real bus?</b> Tick what is good, write a remark where something is off, press <b>Copy my picks</b> and paste the line in the chat. The touring coach comes on this page after your answer. "
             "Seats and driver's place are simple for now; they get their own round later.</p>")
    text = V.page("The city bus", intro, city(folder), CITY).replace(json.dumps("0887b"), json.dumps("0888b"))
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
        f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
