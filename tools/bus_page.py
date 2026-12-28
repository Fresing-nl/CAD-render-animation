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


# on a phone each row takes two lines: what it is, below it the four numbers
PHONE = ("<style>@media(max-width:700px){table.m tr{display:grid;grid-template-columns:2.1fr 1.3fr .8fr 1fr;border-bottom:1px solid var(--line);padding:6px 0}"
         "table.m td,table.m th{border:0;padding:2px 4px 2px 0}table.m td:first-child,table.m th:first-child{grid-column:1/-1}table.m td.n,table.m th.n{text-align:left;white-space:normal}}</style>")


def numbers(rows):
    body = ""
    for what, lo, hi, ours, off, unit, trust in rows:
        real = V.number(lo, unit) if lo == hi else f"{lo:,.0f} – {V.number(hi, unit)}"
        asked = f"{trust:g}{'°' if unit == '°' else ' mm'}"
        body += f'<tr><td>{e(what)}</td><td class="n">{real}</td><td class="n">{V.number(ours, unit)}</td><td class="n">{"0" if not off else f"{off:+.0f}" if unit != "°" else f"{off:+.1f}"}</td><td class="n">{asked}</td></tr>'
    return PHONE + f'<table class="m"><thead><tr><th>What</th><th class="n">Real</th><th class="n">Ours</th><th class="n">Off by</th><th class="n">Allowed</th></tr></thead><tbody>{body}</tbody></table>'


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
        ("coach_long", "A long one", "14.9 m with three axles. The windows keep their size, there are more of them.", pic([("c_long", "From the side")], "one") + pic([("c_long_corner", "The same length with the extra high floor: 18 cm higher"), ("c_near", "12.3 m, the lighter version for further away")])),
        ("coach_dusk", "At dusk", "Lamps on, the inside lit.", pic([("c_dusk", "Front"), ("c_dusk_rear", "Rear")])),
        ("coach_shape", "Only the shape", "Left in one grey; right a striped sky, where every bump would bend the stripes.",
         pic([("c_grey", "Grey, front"), ("c_stripes", "Stripes, front"), ("c_grey_rear", "Grey, rear"), ("c_stripes_rear", "Stripes, rear")])),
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


def within(m):
    """How many numbers lie within what is allowed, and which do not."""
    off = [r for r in m["glass"] if abs(r[4]) > r[6]]
    return f"{len(m['glass']) - len(off)} of {len(m['glass'])} numbers lie within what is allowed" + (": outside is " + ", ".join(f"“{r[0]}” ({r[4]:+.0f} mm)" for r in off) if off else "") + "."


def regional_and_articulated(folder):
    """The page of task 0888c."""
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
        ("r_choices", "Regional bus: what opens and what you choose", "What you asked for on every bus. Covers open from 0 to 100 %; destination and bus number are typed by you.",
         pic([("r_motor", "The large flap at the rear: diesel engine, fan, filters"), ("r_nose", "The flap under the screen: washer bottle, horns, fuses"), ("h_open", "The high-floor bus: luggage flaps open, engine flap half way"),
              ("r_choices", "White sign, bus number, dark bumper, wheel covers"), ("r_cameras", "Cameras in place of mirrors"), ("r_each", "One mirror on an arm, one on the pillar, in the bus's colour")])),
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
COACH = [("Mercedes-Benz Tourismo, front right", COMMONS + "Mercedes-Benz_Tourismo_Ollex.jpg", " – our proportions come from this coach"), ("The same, side", COMMONS + "Mercedes-Benz_E_15_RHD.jpg", ""),
         ("The same, from the front", COMMONS + "Honfleur_-_14600_-_2022.10.31_-_Grefis_-_Mercedes-Benz_Tourismo_(vue_avant)_©_Anthony_Levrot.jpg", ""),
         ("The same, from behind", COMMONS + "Honfleur_-_14600_-_2022.10.31_-_Grefis_-_Mercedes-Benz_Tourismo_(vue_arrière)_©_Anthony_Levrot.jpg", "")]


def write(folder, name, title, intro, sections, links, task="0888b"):
    text = V.page(title, intro, sections, links).replace("</title>", f'</title><meta name="claude:search" content="{e(title)}: rendered pictures of an app\'s own bus models from all sides and close by, with tables of measured sizes. The reader ticks what looks right, writes remarks and copies the line of picks.">', 1).replace(json.dumps("0887b"), json.dumps(task))
    with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
        f.write(text)


def main(argv=None):
    folder = (argv or sys.argv[1:])[0]
    if os.path.basename(os.path.normpath(folder)) == "c":
        intro = ("<p>Two new buses: the <b>regional bus</b> with a front and rear of its own, and the <b>articulated bus</b> with a joint of real folds. Badge, colours and the lamps' light are ours.</p>"
                 "<p>The only question: <b>do they look like real buses?</b> Tick what is good, write a remark where something is off, press <b>Copy my picks</b> and paste the line in the chat. Click a picture to see it large. "
                 "What you asked for on every bus (kinds of mirrors, sign text, covers and flaps that open) works on these too. Seats and driver's place are simple for now.</p>")
        write(folder, "index.html", "Regional bus and articulated bus", intro, regional_and_articulated(folder), REGIONAL, "0888c")
        return 0
    write(folder, "index.html", "The touring coach, and more to choose on the city bus",
          "<p>New: the touring coach, drawn after the Mercedes-Benz Tourismo: its proportions, glass and build. Badge, front pattern and the lamps' light are ours. Below it: the mirrors, the things that open and the other choices you asked for on the city bus.</p>"
          "<p>Tick what is good, write a remark where something is off, press <b>Copy my picks</b> and paste the line in the chat. Seats and driver's place are simple for now; they get their own round later.</p>",
          [*coach(folder), *city_more(folder)], COACH + CITY[:1])
    write(folder, "city.html", "The city bus", "<p>The electric city bus as you said OK to it on 28 December, drawn after the VDL Citea.</p>", city(folder), CITY)
    return 0


if __name__ == "__main__":
    sys.exit(main())
