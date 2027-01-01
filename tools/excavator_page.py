"""The page on which the owner looks at the excavators put together from modules (task 0908b): pictures, sizes against the data sheet, links to the real ones.

    ~/venv/bin/python tools/excavator_page.py tasks/0908_page/b

Reads ``img/*.jpg`` (``tools/excavator_sheet.py``) in that folder. No picture of a real machine is on it, only links."""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import machine_page as P  # noqa: E402

BROCHURES = "https://www.volvoce.com/-/media/volvoce/global/products/excavators/crawler-excavators/brochures/brochure_ec220e_t4f_en_21_20044771_f.pdf"
KOMATSU = "https://www.komatsu.com/content/dam/komatsu/sales-and-marketing-documents/brochures/excavators/pc220/EN-PC220LC-LCi-12-BR01-1226-V3.pdf"
LIEBHERR = "https://www-assets.liebherr.com/media/bu-media/lhbu-emt/brochures/crawler-excavator/r938-g8-stufev-de-pi-2026-02.pdf"
# metres, from the makers' own sheet
REAL = {"Tail: from the turning middle to the rear": 2.85, "Under the counterweight": 1.025, "Upper part, wide": 2.54, "Top of the hood": 2.60, "Top of the cab": 2.955, "Wide over the tracks": 2.99, "Tracks, long": 4.46}


def sizes() -> list:
    """The finished machine's own sizes beside the sheet's: [(what, real, ours, off by, unit)], millimetres."""
    import bpy  # noqa: F401 - brings mathutils
    import numpy as np
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import machine_frame as F
    d = V.design("machine_excavator")
    sp = V.new(d.kind, design=d.id)
    parts, ring = F.make(sp, "close").parts, F.FRAME.layout(sp).plan.ring[0]

    def box(*names):
        Q = np.concatenate([p.V for p in parts if p.name.startswith(names)])
        return Q.min(0), Q.max(0)
    cw, hood, cab, shoe = box("COUNTERWEIGHT"), box("HOOD"), box("CAB"), box("TRACK SHOE", "TRACK LINK")
    ours = (ring - cw[0][0], cw[0][2], cw[1][1] - cw[0][1], hood[1][2], cab[1][2], shoe[1][1] - shoe[0][1], shoe[1][0] - shoe[0][0])
    return [(k, r * 1000, float(o) * 1000, float(o - r) * 1000, "mm") for (k, r), o in zip(REAL.items(), ours)]


def excavator(folder):
    """Round 3 (his answer of 28 December): the 22 t's right side and rails, the walking one's legs. Rounds 1 and 2 are in the history of this file."""
    pic = lambda names, cols="two": P.pictures(folder, names, cols)                                             # noqa: E731
    pair = lambda name, now: pic([("old_" + name, "Before"), (name, "Now: " + now)])                            # noqa: E731
    out = [
        ("right_side", "22 t: the right side, your first picture's camera", "One skin from the counterweight to the front: doors, covers, tank and tool box lie flush, with gaps of 7 mm, small edges, one lower line and clear steps on top. In front an open step with a grip plate.",
         pair("right_side", "one body")),
        ("rails", "22 t: the rails, your second picture's camera", "Every foot is a plate with two bolts on a flat place. The front rail stands on the open step and on the tank's top, the rear ones on the deck.",
         pair("rail_foot", "feet on flat places") + pic([("rail_step", "The front rail on the open step")], "one")),
        ("right_all", "22 t: the whole machine from the right", "", pair("right_front", "front right") + pair("right_rear", "rear right") + pair("right", "straight from the right")),
        ("left_all", "22 t: left side and rear", "The same narrow gaps and small edges as on the right.", pic([("corner", "Front left"), ("rear", "Rear left"), ("tail", "Rear right, close"), ("engine", "Deck and hood")])),
        ("stripes", "22 t: striped light and grey", STRIPED, pic([("stripes_right_front", "Striped light, front right"), ("stripes_right_rear", "Striped light, rear right")]) + pic([("grey_right_front", "Grey, a low sun")], "one")),
        ("w_leg_his", "Walking excavator: the leg, your picture's camera", "The lift cylinder lies on top now: from an ear that stands up on the turning block down into the leg's back, between two side plates. The arm that hung down under the pin is gone.", pair("w_leg_his", "cylinder on top")),
        ("w_leg_low", "Walking excavator: the leg from the side and from below", "The leg is a closed box underneath with a wear plate bolted on. The swing cylinders beside the frame got a guard plate each.", pair("w_leg_side", "from the side") + pair("w_leg_below", "from below")),
        ("w_leg_front", "Walking excavator: the leg from its end", "You look along the leg, between its two side plates.", pair("w_leg_front", "cylinder between the side plates")),
        ("w_rocks", "Walking excavator: standing on boulders", "The app set the legs itself. Upper part level, all four wheels on the ground.", pic([("w_rocks", "The whole machine"), ("w_rocks_low", "Low, between the wheels")])),
        ("w_all", "Walking excavator: the whole machine", "", pic([("w_corner", "Front corner"), ("w_side", "Side"), ("w_leg", "Leg and foot"), ("w_frame", "Frame between the legs")]))]
    intro = ("<p>Round 3, from your answer of 28 December: the right side and the rails of the 22 t excavator, and the legs of the walking one. Old pictures beside new ones, from the same camera.</p>"
             "<p>Tick what looks right to you, write a remark where something is off, press <b>Copy my picks</b> and paste the line in the chat.</p>")
    links = [("Volvo EC220E, brochure", BROCHURES, " – 22 t, right side"), ("Komatsu PC220LC, brochure", KOMATSU, " – 22 t, right side and rails"), ("Liebherr R 938, brochure", LIEBHERR, " – right side, tank steps")]
    return P.page("Excavators, round 3: right side, rails, walking legs", intro, out, links + LINKS).replace('"0891b"', '"0908b"').replace(
        "</title>", '</title><meta name="claude:search" content="Pictures of a 22-tonne tracked excavator and a 14-tonne walking excavator drawn as 3D models, third round: right side, handrails and leg cylinders, old beside new, striped light. '
        'The viewer ticks each part, writes remarks and copies the picks.">', 1)


STRIPED = ("Every surface a mirror under long stripes. On a good surface they run in even curves; a dent or a flat would bend or break them. Counterweight, hood, roof, doors and cab sides, tank and tool box: 0 faults in the check, seen close. "
           "Uneven on purpose: weld beads, the bucket's strips, grip plates, tracks, bolts and hoses; rubber seals and rims a few mm wide are drawn in few steps.")
LINKS = [("Kaiser SX, photo", "https://commons.wikimedia.org/wiki/File:Schreitbagger_Kaiser_SX_-_3.jpg", " – walking excavator, the legs"), ("Menzi Muck A91, photo", "https://commons.wikimedia.org/wiki/File:Schreitbagger_MM_A91.jpg", " – walking excavator, the legs"),
         ("Menzi Muck M5x", "https://menzimuck.com/en/product/walking-excavator/menzi-muck-m5x/", " – walking excavator"),
         ("Kaiser S10 / S12, brochure", "https://www.kaiser.li/fileadmin/user_upload/products/gallery/S12/Kaiser_Produktfolder_S10S12_EN_250206_WEB.pdf", " – walking excavator")]


def main(argv=None):
    folder = (argv or sys.argv[1:])[0]
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
        f.write(excavator(folder))
    return 0


if __name__ == "__main__":
    sys.exit(main())
