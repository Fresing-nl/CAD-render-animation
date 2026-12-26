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
    pic = lambda names, cols="two": P.pictures(folder, names, cols)                                             # noqa: E731
    pair = lambda name, now: pic([("old_" + name, "Before: round 1"), (name, "Now: " + now)])                   # noqa: E731
    out = [
        ("metres", "From 3 m and from 10 m", "At a person's eye height. Click a picture to see it large.", pic([("metres_3", "3 m away"), ("metres_10", "10 m away")])),
        ("bucket", "The bucket", "Wear plates and strips with their welds, beads round every rib and ear, hard blocks low on the side, the lifting eye, the cutting edge with teeth on adapters and their pins. The fold beside the ears is a rolled plate now, not paper.",
         pair("links", "welds, wear plates, blocks") + pic([("teeth", "Cutting edge, teeth, side cutters")], "one")),
        ("arm", "The arm", "Weld seams, bolted inspection covers, grease lines to the pins from one block, lifting eyes, guards round the hoses, and the lines for a hammer and a rotator with their taps and couplings.", pair("joint", "taps, couplings, grease lines") + pic([("arm", "The stick, close")], "one")),
        ("tracks", "The tracks", "Four bolts on every shoe, mud holes, the sprocket's teeth between the links, the tensioner's grease valve, bolted roller guards, the drive motor behind its bolted cover.", pair("tracks", "bolts, guards, valve, mud holes") + pic([("drive", "Rollers, links, roller guards")], "one")),
        ("under", "Under and between", "The turning ring with its bolts and seal, the swivel in the middle, hoses from there to both motors, bolted plates below.", pair("foot", "hoses, pins, turning motor") + pic([("under", "Seen from low down")], "one")),
        ("upper", "The upper part", "Rubber in the gaps of the doors, hinges, locks, a cooler behind the grille, caps, fire extinguisher, cameras, a raised edge along the walkway, battery switch, plates and our own warning signs.",
         pair("tail", "reflectors, plates, camera") + pic([("upper", "Left side"), ("right_side", "Right side")])),
        ("cab", "The cab", "Wiper with arm and motor, roof hatch on two struts with a blind, a lit screen, levers with buttons, red belt, ribbed mat, foot rests, heater vents.", pair("cab", "wiper, hatch, handles") + pic([("front_pane", "Through the front window"), ("seat", "From the driver's seat")])),
        ("wear", "New, used, worn", "Wear and dirt are numbers, not part of the drawing: at 0 the machine is brand new. The other pictures on this page show it nearly new. The sliders in the app come with another task.",
         pic([("new_corner", "New"), ("used_corner", "Used"), ("worn_corner", "Worn")], "three") + pic([("new_links", "New"), ("used_links", "Used"), ("worn_links", "Worn")], "three")),
        ("sides", "From all sides", "", pair("corner", "front corner") + pic([("rear", "Rear corner"), ("side", "Side"), ("above", "From above"), ("engine", "Hood, walkway, exhaust")])),
        ("poses", "Reaching far, folded for the lorry", "Everything follows: cylinders, links, hoses. It is a picture, not a load chart.", pic([("reach", "Reaching far"), ("lorry", "Folded for transport")])),
        ("grey", "The grey picture", "One grey, a low sun: only the shape speaks.", pic([("grey_corner", "Front corner"), ("grey_rear", "Rear corner")])),
        ("stripes", "Striped light", STRIPED, pic([("stripes_tail", "Counterweight and hood"), ("stripes_cab", "Cab and roof"), ("stripes_side", "Side and arm"), ("stripes_rear", "Rear corner")])),
        ("levels", "Near and far", "Close-up has at most 350,000 triangles, Normal 60,000. The new details are only in Close-up.", pic([("near_corner", "The same corner at Normal")], "one")),
        ("sizes", "The sizes, against the data sheet", "Ours measured on the finished machine.", P.glass(sizes()))]
    if os.path.exists(os.path.join(folder, "img", "w_corner.jpg")):
        out += walker(pic)
    intro = ("<p>Round 2 of the 22 t excavator: your list from 26 December, point by point, with the old picture beside the new one. Below it, for the first time, the walking excavator. Name, badge, colours and face are ours.</p>"
             "<p>Tick what looks right to you, write a remark where something is off, press <b>Copy my picks</b> and paste the line in the chat.</p>")
    links = [("Volvo EC220E, brochure and data sheet", BROCHURES, " – our sizes and side view come from here"), ("Komatsu PC220LC, brochure", KOMATSU, " – boom, stick, pipes and hoses"), ("Liebherr R 938, brochure", LIEBHERR, " – tracks and counterweight")]
    two = os.path.exists(os.path.join(folder, "img", "w_corner.jpg"))
    return P.page("The 22 t excavator, round 2" + (", and the walking one" if two else ""), intro, out, links + LINKS).replace('"0891b"', '"0908b"').replace(
        "</title>", '</title><meta name="claude:search" content="Pictures of a 22-tonne tracked excavator drawn as a 3D model, second round: old beside new, close-ups, new, used and worn, a grey picture and striped light. '
        'The viewer ticks each part, writes remarks and copies the picks.">', 1)


STRIPED = ("Every surface a mirror under long stripes. On a good surface they run in even curves; a dent or a flat would bend or break them. Counterweight, hood, roof, doors and cab sides: 0 faults in the check at Close-up. "
           "Uneven on purpose: weld beads, the bucket's strips, grip plates, tracks, bolts and hoses; rubber seals and rims a few mm wide are drawn in few steps.")
LINKS = [("Menzi Muck M5x", "https://menzimuck.com/en/product/walking-excavator/menzi-muck-m5x/", " – walking excavator"),
         ("Kaiser S10 / S12, brochure", "https://www.kaiser.li/fileadmin/user_upload/products/gallery/S12/Kaiser_Produktfolder_S10S12_EN_250206_WEB.pdf", " – walking excavator")]


def walker(pic) -> list:
    """The walking excavator, 14 t: the first round of it."""
    return [
        ("w_all", "The walking excavator: from all sides", "New on this page. 14 t, four legs that move by themselves, feet in front for a slope, a stick that slides out.",
         pic([("w_corner", "Front corner"), ("w_rear", "Rear corner"), ("w_side", "Side"), ("w_above", "From above")])),
        ("w_legs", "The walking excavator: legs and wheels", "Each leg is a welded box on two pins with its own cylinders to lift and swing it; a motor in every wheel, hoses to all of them.",
         pic([("w_leg", "A leg"), ("w_wheel", "Wheel and tyre"), ("w_frame", "Frame between the legs"), ("w_bucket", "Foot and bucket")])),
        ("w_upper", "The walking excavator: cab, body, arm", "", pic([("w_cab", "Cab"), ("w_inside", "Seen into the cab"), ("w_engine", "Hood"), ("w_tank", "Tank side"), ("w_joint", "Sliding stick with its hoses")])),
        ("w_poses", "The walking excavator: legs spread, reaching far", "", pic([("w_wide", "Legs swung out"), ("w_reach", "Stick slid out, reaching far")])),
        ("w_wear", "The walking excavator: used, worn, grey, striped light", "Counterweight, hood, engine door and cab body: 0 faults in the smooth check at Close-up; one faint line on a grab rail.",
         pic([("w_used_corner", "Used"), ("w_worn_corner", "Worn"), ("w_grey_corner", "Grey"), ("w_stripes_tail", "Striped light: rear"), ("w_stripes_cab", "Striped light: cab")]))]


def main(argv=None):
    folder = (argv or sys.argv[1:])[0]
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
        f.write(excavator(folder))
    return 0


if __name__ == "__main__":
    sys.exit(main())
