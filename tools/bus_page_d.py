"""The page of the double-deckers and the old buses for the owner's OK (task 0888d); its parts are those of ``tools/bus_page.py``.

    ~/venv/bin/python tools/bus_page_d.py            (tasks/0888_page/d: ``img/`` from tools/bus_pictures_d.py, the ``*.json`` from tools/bus_measure_d.py)"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import bus_page as B, van_page as V  # noqa: E402

FOLDER = os.path.join(ROOT, "tasks", "0888_page", "d")
C = B.COMMONS


def table(kind, more=""):
    with open(os.path.join(FOLDER, kind + ".json"), encoding="utf-8") as f:
        m = json.load(f)
    return ("The real numbers were read from photos, so some are a range. " + B.e(B.said_of(m)) + " " + more + "We asked for 30 mm and 2°; where a photo can't be read that well, more is allowed and the table says so.",
            B.KEY + f'<div class="two">{"".join(B.drawing(k, *v) for k, v in m["lines"].items())}</div>' + B.numbers(m["glass"]) + V.steps(m))


def sections():
    pic = lambda *names, cols="two": V.pictures(FOLDER, list(names), cols)                                      # noqa: E731
    return [
        ("dc", "Double-decker coach: from all sides", "14.1 m long, 4.00 m high, three axles.",
         pic(("dc_corner", "Front, driver's side. You see: one black face over both decks, the black falling back along the upper side in a slant"), ("dc_rear", "Rear, driver's side"), ("dc_front", "Straight from the front"), ("dc_back", "Straight from behind"))
         + pic(("dc_side", "Driver's side: two rows of windows, the lower ones close to the road"), ("dc_right", "Door side, doors shut"), ("dc_right_open", "Door side, both doors open"), cols="one")),
        ("dc_close", "Double-decker coach: close by", "Does anything look drawn instead of built?",
         pic(("dc_screen", "Both screens, with wipers at the foot of the lower one and at the top of the upper one"), ("dc_door", "The front door open"), ("dc_lamp", "Head lamp and bumper"), ("dc_tail", "Rear lamp, engine cover, the grille beside the engine"),
             ("dc_flaps", "The engine cover open"), ("dc_nose", "The front flap open"))),
        ("dc_dusk", "Double-decker coach: at dusk, in grey, shorter", "The glass is dark, as on the real one: by day little of the inside shows.",
         pic(("dc_dusk", "At dusk, both decks lit"), ("dc_near", "The lighter version for further away"), ("dc_grey", "Only the shape, front"), ("dc_grey_rear", "Only the shape, rear")) + pic(("dc_l1", "The shorter one"), cols="one")),
        ("dc_table", "Double-decker coach: measured", *table("double_coach")),
        ("di", "City double-decker: from all sides", "10.9 m long, 4.30 m high, drawn here for traffic on the left: doors on the left, letters still readable.",
         pic(("di_corner", "Front, door side"), ("di_rear", "Rear, door side"), ("di_front", "Straight from the front"), ("di_back", "Straight from behind: lights, sign and air slots in one black field"))
         + pic(("di_side", "Door side, doors shut: you look through both decks and out the other side"), ("di_side_open", "Door side, both doors open"), ("di_right", "Driver's side: the pane beside the stairs"), cols="one")),
        ("di_close", "City double-decker: close by", "The stairs can be seen through the glass.",
         pic(("di_stairs_day", "The stairs through the side windows, by day"), ("di_stairs", "The same at dusk"), ("di_screen", "The upper screen, the sign and the lower screen"), ("di_door", "The front door open"), ("di_lamp", "Head lamp and front door"), ("di_dusk", "At dusk, both decks lit"))),
        ("di_shape", "City double-decker: longer, and in grey", "The longer one here is the lower kind, 4.00 m, for traffic on the right.",
         pic(("di_l2", "The longer one, 4.00 m high"), ("di_near", "The lighter version for further away"), ("di_grey", "Only the shape, front"), ("di_grey_rear", "Only the shape, rear")) + pic(("di_l2_side", "The longer one from the side"), cols="one")),
        ("di_table", "City double-decker: measured", *table("double_city")),
        ("oc", "City bus of about 1990: from all sides", "12 m long, high floor with steps at the doors, two screens in rubber.",
         pic(("oc_corner", "Front, driver's side"), ("oc_rear", "Rear, driver's side"), ("oc_front", "Straight from the front"), ("oc_back", "Straight from behind")) + pic(("oc_right", "Door side, doors shut"), ("oc_right_open", "Door side, doors open"), cols="one")),
        ("oc_close", "City bus of about 1990: close by", "Windows stand in frames, their tops slide.",
         pic(("oc_screen", "The two screens and the box for the sign"), ("oc_door", "The front door open, with the steps"), ("oc_lamp", "Square lamps, a bumper of sheet metal"), ("oc_window", "Windows with sliding tops, riveted sheets under them"))),
        ("oc_paint", "City bus of about 1990: tired paint", "In the app an old bus comes with dull paint, scratches along the lower edge and road dirt; new paint can still be chosen.",
         pic(("oc_worn", "As the app gives it"), ("oc_worn_near", "Close by"), ("oc_dusk", "At dusk"), ("oc_grey", "Only the shape"), ("oc_l2", "18 m long, with a joint"), ("oc_near", "The lighter version for further away"))),
        ("oc_table", "City bus of about 1990: measured", *table("old_city", "The front door is not where it is on the real one: up to 55 cm closer to the front axle, because all our buses share one frame. The body is 12.00 m long, both bumpers come on top. ")),
        ("oh", "Coach of about 1990: from all sides", "12 m long, screen in two halves with a bar in the middle, ribs along the sides.",
         pic(("oh_corner", "Front, driver's side"), ("oh_rear", "Rear, driver's side"), ("oh_front", "Straight from the front"), ("oh_back", "Straight from behind")) + pic(("oh_right", "Door side, doors shut"), ("oh_right_open", "Door side, doors and luggage flaps open"), cols="one")),
        ("oh_close", "Coach of about 1990: close by", "Round lamps, rubber round every pane.",
         pic(("oh_screen", "The screen in two halves"), ("oh_door", "The front door open"), ("oh_lamp", "Head lamps, bumper, fog lamps"), ("oh_ribs", "Ribs under the windows, catches of the luggage flaps"))),
        ("oh_paint", "Coach of about 1990: tired paint, dusk, shorter", "Cream with a wine-red line: one of the colour sets of that time the app picks from.",
         pic(("oh_worn", "Worn paint in the colours of the time"), ("oh_doors", "Seen from the pavement, all open"), ("oh_dusk", "At dusk"), ("oh_grey", "Only the shape")) + pic(("oh_l1", "The shorter one"), cols="one") + pic(("oh_near", "The lighter version for further away"))),
        ("oh_table", "Coach of about 1990: measured", *table("old_coach", "The front door is not where it is on the real one: about 35 cm further forward, because all our buses share one frame. The body is 12.00 m long, both bumpers come on top. "))]


LINKS = [("Van Hool TDX27 Astromega in service", C + "Qbuzz_Qliner_7684.jpg", " – the double-decker coach follows its proportions"), ("The same type, front", C + "Van_Hool_TDX27_Astromega_01.jpg", ""), ("The same type, rear", C + "Van_Hool_TDX27_Astromega_02.jpg", ""),
         ("Alexander Dennis Enviro400", C + "6529_YX17NFG_(50180756201).jpg", " – the city double-decker"), ("The same type, rears", C + "Enviro_400_Rear_Ends_(14951171283).jpg", ""),
         ("DAF SB201 with Hainje body", C + "GVU_CSA2_SB201_Stadsbus_Hainje_DAF.jpg", " – the old city bus"), ("A Den Oudsten of the same years", C + "Haags_Bus_Museum_175_BJ-PX-53.JPG", ""), ("Den Oudsten B88", C + "B88.JPG", ""),
         ("Van Hool T8 Alizée", C + "1990_Volvo_B10M-60-Van_Hool_T8_Alizee_C49F.jpg", " – the old coach"), ("The same type, front", C + "Van_Hool_T815_Alizee_in_Miechów.jpg", ""), ("The same type, rear", C + "Van_Hool_T815_Alizee_in_Miechów_-_rear.jpg", "")]


def main():
    text = V.page("Two double-deckers and two old buses",
                  "<p>Four new buses: a <b>double-decker coach</b>, a <b>city double-decker</b>, and a <b>city bus</b> and a <b>coach of about 1990</b>. Badge, front pattern and the lamps' light are ours.</p>"
                  "<p>The only question: <b>do they look like real buses?</b> Tick what is good, write a remark where something is off, press <b>Copy my picks</b> and paste the line in the chat. Click a picture to see it large. "
                  "Seats and driver's place are simple for now; task 0888e brings the real ones.</p>", sections(), LINKS).replace(json.dumps("0887b"), json.dumps("0888d"))
    with open(os.path.join(FOLDER, "index.html"), "w", encoding="utf-8") as f:
        f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
