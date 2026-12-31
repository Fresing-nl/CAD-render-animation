"""The owner's page of the telehandlers and work platforms (task 0891d): pictures and ``index.html`` with a tick and a remark per kind.

    ~/venv/bin/python tools/reach_page.py --out tasks/0891_page/d [--only site,turning] [--part 1/3] [--missing] [--samples 14]
    ~/venv/bin/python tools/reach_page.py --out tasks/0891_page/d --page-only
"""
from __future__ import annotations

import argparse
import html
import json
import os
import sys

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
LYNCH = "https://l-lynch.com/uploads/Product%20Specification%20Sheets/"
FRONT, REAR = "low:corner", "low:rear"


def usual(a, b, ends, close=(), more=(), second=FRONT):
    """The pictures each kind has: ``a`` = its start, ``b`` = the second look, ``ends`` = [(words, choices, view)] of what moves."""
    return [("Front", a, {}, FRONT, False), ("The same, grey: only the shape", a, {}, FRONT, True), ("Rear", a, {}, REAR, False), *((w, a, {}, v, False) for w, v in close),
            *((w, a, g, v, False) for w, g, v in ends), ("The second look", b, {}, second, False), *more]


# (id, title, what to look at, pictures, [(what, real, ours)], [(source, link)])
KINDS = [
    ("site", "Telehandler for the site, 12 to 17 m", "The one you approved, now built from the frame's pieces, with a 12 m and a 14 m size.",
     usual("site_17m", "site_12m", [("Boom down and in, wheels turned", {"to_steer": 36}, "corner"), ("Boom up and out, legs down, forks tipped", {"to_raise": 60, "to_extend": 99, "to_legs": 100, "to_tip": -25}, "corner")], more=[("The middle size, 14 m", "site_14m", {}, FRONT, False)], second=REAR),
     [("Height (17 / 12 m)", "2,690 / 2,590", "2,690 / 2,590"), ("Width", "2,440 / 2,350", "2,440 / 2,350"), ("Wheelbase", "2,750", "2,750"), ("Lifts to", "16,700 / 13,800 / 12,300", "16,700 / 13,800 / 12,300")],
     [("JCB 535-125, 12 m", LYNCH + "Lynch_Telehandlers-JCB-535-125.pdf"), ("JCB 540-170, 17 m", "https://d1d8ii8cvb88ki.cloudfront.net/pktrucks/product-specsheets/Q00534-jcb-540-170-4x4-telehandler-brochure.pdf")]),
    ("turning", "Telehandler with a turning upper part, 16 to 30 m", "Cab, engine and boom turn over the wheels; four legs cross under it and lift it off its wheels.",
     usual("rotating_25m", "rotating_30m", [("Legs in, wheels turned", {"to_steer": 30}, "corner"), ("Legs down, turned, boom up and out", {"to_legs": 100, "to_raise": 60, "to_extend": 99, "to_slew": 60}, "corner")],
           [("The rear: two crossed legs, folded in", "-4.7 0 .75;-1 .35 .25;3.0")], [("The smallest, 16 m", "rotating_16m", {}, FRONT, False)], second=REAR),
     [("Wheelbase (25 m)", "3,050", "3,050"), ("Width", "2,490", "2,490"), ("Height", "3,050", "3,050"), ("Over the legs", "5,555", "5,520"), ("Lifts to (16 / 21 / 25 / 30 m)", "15,700 / 20,900 / 24,700 / 29,800", "15,900 / 21,100 / 24,900 / 30,000")],
     [("Manitou MRT 2150 / 2550", "https://www.colle.eu/media/8161/manitou-mrt2150-en.pdf"), ("Magni RTH 6.30", "https://www.colle.eu/media/11661/rth-630_en.pdf"), ("Manitou MRT 1645", "https://www.manitou.com/en-DK/our-machines/rotating-telehandlers/mrt-1645-115")]),
    ("compact", "Compact telehandler, 1.8 to 3 t", "Small enough for a barn door: the engine across the back or in a box on the right, the boom low beside the cab.",
     usual("compact_4m", "compact_6m", [("Boom down and in, wheels turned", {"to_steer": 30}, "corner"), ("Boom up and out, forks tipped", {"to_raise": 60, "to_extend": 99, "to_tip": -25}, "corner")]),
     [("Height (1.8 / 2.5 t)", "1,970 / 1,890", "1,970 / 1,890"), ("Width", "1,560 / 1,840", "1,560 / 1,840"), ("Wheelbase", "1,900 / 2,390", "1,900 / 2,390"), ("Lifts to", "4,000 / 6,000", "4,000 / 6,000")],
     [("JCB 520-40", LYNCH + "Lynch_Telehandlers-JCB-520-40.pdf"), ("JCB 525-60E", LYNCH + "Lynch_ElectricTelehandler-JCB-525-60E.pdf"), ("Bobcat TL30.70", "https://bobcat.com/eu/en/equipment/telehandlers/tl3070")]),
    ("farm", "Farm telehandler, today's", "The low tail between tall rear wheels, the sloping hood, steps in the tank.",
     usual("farm_7m", "farm_9m", [("Boom down and in, wheels turned", {"to_steer": 30}, "corner"), ("Boom up and out, forks tipped", {"to_raise": 65, "to_extend": 99, "to_tip": -25}, "corner")], second=REAR),
     [("Height (7 / 9.5 m)", "2,490", "2,490"), ("Width", "2,230 / 2,360", "2,230 / 2,360"), ("Wheelbase", "2,750", "2,750"), ("Lifts to", "7,000 / 9,500", "7,000 / 9,500")],
     [("JCB 531-70", LYNCH + "Lynch_Telehandlers-JCB-531-70.pdf")]),
    ("farm_old", "Farm telehandler, an old one", "About 1990: square cab, plain engine box, a tall exhaust. Its sizes are known; no drawing with sizes was found, so its shapes follow how they were built then.",
     [("Front", "farm_old_6m", {}, FRONT, False), ("The same, grey: only the shape", "farm_old_6m", {}, FRONT, True), ("Rear", "farm_old_6m", {}, REAR, False), ("Boom up and out, forks tipped, wheels turned", "farm_old_6m", {"to_raise": 60, "to_extend": 99, "to_tip": -25, "to_steer": 34}, "corner", False)],
     [("Height", "2,620", "2,620"), ("Width", "2,360", "2,360"), ("Wheelbase", "2,540", "2,540"), ("Lifts to", "6,700 to 6,800", "6,700")],
     [("JCB 525-67 (1989 to 1995)", "https://www.lectura-specs.com/en/model/forklifts/telehandlers-jcb/525-67-t-21077")]),
    ("heavy", "Heavy telehandler, 12 to 30 t", "The tail curls up round the boom's pin, a drop-shaped cab under a hood of steel. Sizes 12, 18, 23 and 30 t.",
     usual("heavy_12t", "heavy_23t", [("Boom down and in, wheels turned", {"to_steer": 30}, "corner"), ("Boom up and out, forks tipped", {"to_raise": 55, "to_extend": 99, "to_tip": -25}, "corner")], second=REAR),
     [("Height (12 / 23 t)", "2,900 / 2,960", "2,900 / 2,960"), ("Width", "2,500 / 2,660", "2,500 / 2,660"), ("Wheelbase", "3,300 / 3,650", "3,300 / 3,650"), ("Lifts to", "9,620 / 9,700", "9,620 / 9,700")],
     [("Manitou MHT 10120", "https://www.colle.eu/media/2825/manitou-mht-10120-en.pdf"), ("Magni HTH", "https://magni.kellytractor.com/src/download-resource/HTH/HTH%20Full%20Range.pdf")]),
    ("scissor", "Scissor lift, electric, 6 to 12 m", "The narrow one goes through a door; the wide ones have a ladder and a gate at the rear. The platform's end slides out.",
     usual("scissor_6m", "scissor_10m", [("Down, wheels turned", {"to_steer": 70}, "corner"), ("Up, the platform slid out", {"to_lift": 99, "to_deck": 99}, "corner")], more=[("The wide one, up", "scissor_10m", {"to_lift": 99, "to_deck": 99}, "corner", False)], second=REAR),
     [("Height with railing (6 / 10 m)", "2,000 / 2,390", "2,010 / 2,410"), ("Length", "1,880 / 2,410", "1,910 / 2,430"), ("Width", "810 / 1,170", "810 / 1,170"), ("Floor goes up to", "5,640 / 9,750", "5,640 / 9,750")],
     [("Genie GS-1932", "https://www.genielift.com/docs/default-source/product-specifications/slab-scissor-lifts-%28ansi%29-or-electric-and-bi-energy-lifts-%28ce%29/en-au/2024/next-generation/gs-1932-product-specifications-2024.pdf"), ("Genie GS-2646 to 3246", "https://www.colle.eu/media/12855/genie-gs3246_eng.pdf")]),
    ("scissor_old", "Scissor lift, an old one", "About 1990, 8 m. Only its main sizes could be read; the rest follows photographs.",
     [("Front", "scissor_old_8m", {}, FRONT, False), ("The same, grey: only the shape", "scissor_old_8m", {}, FRONT, True), ("Rear", "scissor_old_8m", {}, REAR, False), ("Up, the platform slid out", "scissor_old_8m", {"to_lift": 99, "to_deck": 99}, "corner", False)],
     [("Height with railing", "2,120", "2,120"), ("Length", "2,350", "2,360"), ("Width", "1,220", "1,220"), ("Floor goes up to", "7,900", "7,920")],
     [("UpRight X26", "https://codeready.org/scissor-lifts/upright-scissor-lifts/upright-x26-scissor-lift")]),
    ("scissor_rough", "Scissor lift for rough ground, 10 to 16 m", "Engine on one side, tanks on the other, four legs, a platform that slides out at both ends.",
     usual("scissor_rough_13m", "scissor_rough_16m", [("Down, wheels turned", {"to_steer": 30}, "corner"), ("Up on its legs, slid out at both ends", {"to_legs": 100, "to_lift": 99, "to_deck": 99, "to_deck_rear": 99}, "corner")], second=REAR),
     [("Height with railing (13 / 16 m)", "2,930 / 3,150", "2,910 / 3,130"), ("Length over the legs", "4,880", "4,840"), ("Width", "2,360", "2,360"), ("Floor goes up to", "13,110 / 16,150", "13,110 / 16,150")],
     [("Genie GS-3390 to 5390", "https://www.genielift.com/docs/default-source/product-specifications/rough-terrain-scissor-lifts/ja/spec-sheet-gsbcbf1eb8626e48a5bf6c9a829b64fef0.pdf")]),
    ("mast", "Mast lift, 4.5 and 6 m", "A tiny one for shops and halls: a mast of sections behind the platform.",
     [("Front", "mast_6m", {}, FRONT, False), ("The same, grey: only the shape", "mast_6m", {}, FRONT, True), ("Rear", "mast_6m", {}, REAR, False), ("Up, the platform slid out", "mast_6m", {"to_lift": 99, "to_deck": 99}, "corner", False)],
     [("Height", "1,980", "1,980"), ("Width", "800", "800"), ("Length", "1,350", "1,470"), ("Floor goes up to", "6,020", "6,020")],
     [("Genie GR-15 / GR-20", "https://www.genielift.com/docs/default-source/product-specifications/vertical-mast-lifts/en-au/2025/gr-15-and-gr-20-product-specifications-2025.pdf?sfvrsn=a657c70_1")]),
    ("bent", "Boom lift, bent, 11 to 18 m", "Arms that fold, a boom that slides out, a basket that stays level: up and over things.",
     usual("bent_14m", "bent_11m", [("Folded, wheels turned", {"to_steer": 34}, "corner"), ("Up and over, the upper part turned", {"to_riser": 60, "to_raise": 30, "to_extend": 99, "to_jib": 40, "to_slew": 50}, "corner")], more=[("The largest, 18 m", "bent_18m", {}, FRONT, False)], second=REAR),
     [("Length (14 / 11 m)", "6,650 / 4,170", "6,650 / 4,250"), ("Width", "2,290 / 1,500", "2,290 / 1,500"), ("Height", "2,130 / 1,980", "2,160 / 2,030"), ("Floor goes up to", "13,860 / 10,000", "13,650 / 9,820")],
     [("Genie Z-45/25J", "https://www.colle.eu/media/5999/z4525-rt-eng.pdf"), ("Genie Z-33/18", "https://www.colle.eu/media/3603/genie-z-33-18-en.pdf"), ("Genie Z-62/40", "https://www.colle.eu/media/6003/z6240_eng.pdf")]),
    ("straight", "Boom lift, straight, 14 to 40 m", "One long boom. The 40 m one slides its axles out before it goes up.",
     usual("straight_20m", "straight_40m", [("Folded, wheels turned", {"to_steer": 34}, "corner"), ("Up and out, the upper part turned", {"to_raise": 55, "to_extend": 99, "to_jib": 30, "to_slew": 50}, "corner")], second=REAR),
     [("Length (20 / 40 m)", "9,760 / 14,250", "9,870 / 14,310"), ("Width", "2,490", "2,490"), ("Height", "2,810 / 3,050", "2,830 / 3,000"), ("Floor goes up to", "19,810 / 38,100", "19,410 / 37,810")],
     [("Genie S-65 XC", "https://www.colle.eu/media/13239/genie-s65xc-en.pdf"), ("Genie SX-125 XC", "https://www.colle.eu/media/6045/sx125xc_eng.pdf")]),
    ("boom_old", "Boom lift, an old one", "About 1990, 12 m: square covers, ribs pressed into the sheet.",
     [("Front", "boom_old_12m", {}, FRONT, False), ("The same, grey: only the shape", "boom_old_12m", {}, FRONT, True), ("Rear", "boom_old_12m", {}, REAR, False), ("Up and out, the upper part turned", "boom_old_12m", {"to_raise": 50, "to_extend": 99, "to_slew": 50}, "corner", False)],
     [("Length", "7,390 to 7,670", "7,550"), ("Width", "2,300 to 2,410", "2,300"), ("Height", "2,390 to 2,490", "2,530"), ("Floor goes up to", "12,190", "12,120")],
     [("Genie S-40 (an older one)", "https://www.colle.eu/media/6040/s-40_eng.pdf")]),
    ("spider", "Spider lift on tracks, 17 to 30 m", "It drives through a narrow gate, then swings four long legs out and stands on them. Nothing goes up before all four are down.",
     usual("spider_17m", "spider_23m", [("On its legs, the arms still folded", {"to_legs": 100}, "corner"), ("All the way up", {"stand": "up"}, "corner")], more=[("The largest, 30 m", "spider_30m", {}, FRONT, False)], second=REAR),
     [("Length (17 / 23 / 30 m)", "4,480 / 6,200 / 7,200", "4,590 / 6,250 / 7,250"), ("Width without the basket", "790 / 980 / 1,580", "790 / 980 / 1,580"), ("Height", "1,990 / 1,970 / 1,980", "2,030 / 2,010 / 2,020"), ("Floor goes up to", "14,900 / 21,000 / 28,000", "14,920 / 21,240 / 28,290")],
     [("Hinowa Goldlift 17.80", "https://www.hinowa.de/wp-content/uploads/2018/07/Technische-Daten-Goldlift-1780-IIIS.pdf"), ("Teupen Leo 30 T", "https://www.luibl.eu/wp-content/uploads/2022/10/teupen_leo_30_t_datenblatt.pdf")]),
    ("trailer", "Lift on a trailer, 12 and 15 m", "Towed behind a van; its basket rides behind the axle.",
     usual("trailer_15m", "trailer_12m", [("On its legs, the arms still folded", {"to_legs": 100}, "corner"), ("All the way up", {"stand": "up"}, "corner")], second=REAR),
     [("Length (15 / 12 m)", "7,160 / 5,500", "7,230 / 5,620"), ("Width", "1,680 / 1,450", "1,680 / 1,470"), ("Height", "2,080 / 1,940", "2,140 / 1,950"), ("Between the feet", "4,370", "4,350"), ("Floor goes up to (15 / 12 m)", "15,090 / 10,360", "14,980 / 10,150")],
     [("Genie TZ-50", "https://www.genielift.com/docs/default-source/product-specifications/trailer-mountain-booms/en-au/tz-50-product-specifications-2019.pdf")]),
]
LEFT_OUT = ("Telehandlers over 35 t", "Boom lifts over 45 m", "Scissor lifts on tracks", "Platforms that climb a wall or a mast on a building", "Platforms for glass panes", "Lifts on a van or truck (road vehicles, not these machines)")


def within(start: str, choices: dict) -> dict:
    """The choices with every pose held to what this machine can do (99 = as far as it goes), its legs first."""
    from fresing_render.core.vehicles import machine_frame as F
    moves = {"to_" + m.id: m for m in F.FRAME.layout(F.starts()[start][1]).rig.moves}
    out = {k: moves[k].on_step(max(moves[k].lo, min(moves[k].hi, v))) if k in moves else v for k, v in choices.items()}
    return dict(sorted(out.items(), key=lambda q: q[0] != "to_legs"))


MUD = {"wear": "muddy"}
CLOSE = {                                                              # {kind: close looks at what round 2 added: (words, start, choices, where; from which way; metres across)}
    "site": [("Close: the fork carriage, its lock and the couplings", "site_17m", {"to_tip": -20, "to_raise": 10}, "4.75 0 2.3;-.55 1 .35;1.7"), ("Close: the front with its legs, wheels turned", "site_17m", {"to_steer": 25, "to_raise": 60}, ".1 .35 .7;1 .15 .06;2.1"),
             ("After a wet week on the site", "site_17m", MUD, FRONT)],
    "turning": [("Close: two legs cross under the machine", "rotating_25m", {"to_legs": 100, "to_raise": 60}, "1.0 0 1.0;1 .12 .16;4.4"), ("Close: a foot on the ground", "rotating_25m", {"to_legs": 100}, "1.0 2.45 .3;.9 .8 .45;1.4"), ("After a wet week on the site", "rotating_25m", MUD, FRONT)],
    "compact": [("Close: the steering at the front axle", "compact_4m", {"to_steer": 25, "to_raise": 60}, ".05 .2 .45;1 .35 .12;1.4"), ("After a wet week", "compact_4m", MUD, FRONT)],
    "farm": [("Close: the trailer's jaw at the rear", "farm_9m", {}, "-3.55 0 .7;-1 .55 .35;1.5"), ("Close: the steering at the front axle", "farm_9m", {"to_steer": 25, "to_raise": 60}, ".05 .3 .65;1 .4 .10;1.9"), ("After a wet week", "farm_9m", MUD, REAR)],
    "farm_old": [("Close: the steering at the front axle", "farm_old_6m", {"to_steer": 25, "to_raise": 60}, ".05 .3 .65;1 .4 .10;1.9"), ("After a wet week", "farm_old_6m", MUD, FRONT)],
    "heavy": [("Close: the boom's nose, cylinder and carriage", "heavy_23t", {"to_raise": 30, "to_extend": 20}, "3.5 0 6.3;.35 1 .2;2.4"), ("Close: the steering at the front axle", "heavy_23t", {"to_steer": 25, "to_raise": 60}, ".05 .4 .75;1 .5 .10;2.2"), ("After a wet week", "heavy_23t", MUD, FRONT)],
    "scissor": [("Close: arms, pins and the cable between them", "scissor_6m", {"to_lift": 40}, "-.35 0 1.7;.55 1 .25;1.5"), ("Close: the panel on the chassis and the steering", "scissor_6m", {"to_steer": 60}, "-.6 -.4 .3;.3 -1 .25;1.3"), ("Close: the ladder and gate of the wide one", "scissor_10m", {}, "-2.0 0 1.3;-1 .5 .35;2.4")],
    "scissor_old": [("Close: arms, pins and the cable between them", "scissor_old_8m", {"to_lift": 40}, "-.4 0 2.2;.55 1 .25;1.8")],
    "scissor_rough": [("Close: the front wheel on its king pin", "scissor_rough_13m", {"to_steer": 30}, "0 .9 .45;-.6 1 .1;1.5"), ("Close: two of its legs on the ground", "scissor_rough_13m", {"to_legs": 100}, "1.0 .9 .7;.7 1 .5;2.0"), ("After a wet week on the site", "scissor_rough_13m", MUD, FRONT)],
    "mast": [("Close: the sections and the chains' wheels", "mast_6m", {"to_lift": 50}, "-.95 0 3.0;-.6 1 .35;1.6")],
    "bent": [("Close: the slides, their pads and the hoses", "bent_14m", {"to_raise": 20, "to_extend": 40}, "1.3 0 3.0;.5 1 .3;2.0"), ("Close: the way into the basket", "bent_14m", {}, "3.8 .8 1.05;.2 1 .45;2.0"), ("Close: the steered axle at full lock", "bent_14m", {"to_steer": 34}, "-2.05 0 .55;-1 .3 .25;2.4")],
    "straight": [("Close: the first slide with the hose track beside it", "straight_20m", {"to_raise": 10, "to_extend": 40}, "2.7 -.1 3.55;.5 -1 .3;2.2"), ("Close: the way into the basket", "straight_20m", {}, "5.7 1.1 1.05;.2 1 .45;2.2"), ("Close: the steered axle at full lock", "straight_20m", {"to_steer": 34}, "-2.55 0 .6;-1 .3 .25;2.6")],
    "boom_old": [("Close: the slides and the hoses", "boom_old_12m", {"to_raise": 10, "to_extend": 40}, "2.7 0 3.35;.5 1 .3;2.0"), ("After a wet week on the site", "boom_old_12m", MUD, FRONT)],
    "spider": [("Close: a foot on the ground", "spider_17m", {"to_legs": 100}, ".95 1.5 .25;.8 1 .5;1.2"), ("Close: the hoses at the folded arms", "spider_23m", {}, "-2.2 0 1.5;-.6 1 .35;1.9")],
    "trailer": [("Close: the drawbar", "trailer_15m", {}, ".7 0 .65;.6 1 .5;1.7"), ("Close: the saddle that holds the arm on the road", "trailer_15m", {}, "-1.2 0 1.2;.5 1 .4;1.6")],
}


KINDS = [(i, t, about, shots + [(*q, False) for q in CLOSE.get(i, ())], z, src) for i, t, about, shots, z, src in KINDS]
SAID = "More details, look at real ones."                              # the owner on the first page, 30 Dec 2026
NEW: dict = {                                                         # {kind: [what is new since then, a line each]}
    "site": ["Inside the boom: chains over wheels that push the sections out and pull them back, hoses that fold and keep their length.", "A carriage you can look through: bright saddles on the rail, a locking bar with its lever, two couplings with red and blue caps.",
             "Its front legs stand on their soles; they stood upside down before.", "Steering that really pushes, on both axles, each wheel on upright pins. It can steer like a crab too.", "Both axles lie in cradles in the frame; one stood loose before.", "The fork carriage with its tipping cylinder clear at both ends of its way.", "Treads with holes, a rail to climb in by, lamps on yokes, a cooler behind the grille.",
             "In the cab: dials with needles, a level, signs on the switches, a chart that turns over, runners under the seat."],
    "turning": ["Four legs in their own lanes, with yellow ends; the feet stay where they first touch while the machine is lifted.", "A ring with two races, a seal and a guard under the upper part.", "The lifting cylinder lies clear under the boom; the hoses at its head go round without touching.", "Steering, carriage and cab as on the site ones."],
    "compact": ["Steering that really pushes: a cylinder across each axle, a rod to an arm on each wheel. When it drives, the rods go along.",
                "The gear in the middle of each axle, a yoke with upright pins at each end, the shaft between the axles in its own lane.",
                "The lift cylinder's pin goes from one side plate to the other. Cylinders are hollow, with a piston on the rod.",
                "Bright lanes on the boom where the pads rub, a plate on each pin that keeps it from walking out, hoses that end on fittings.",
                "In the cab: the steering column comes out of the dash, the clocks sit in a hood on it, the pedals reach the floor."],
    "farm": ["The same steering, axles, boom and cab as the compact ones.", "A forked drawbar jaw with its upright pin at the rear.", "The valve block that holds the load on the large cylinders."],
    "farm_old": ["Steering rods to the front wheels, a plain axle behind.", "Two boom hoses that end on a bracket; they hung in the air before.", "The forked jaw at the rear."],
    "heavy": ["The same steering, in its own sizes; it turns a little less so that the rods stay clear of the rims.", "The valve block that holds the load on each large cylinder, with room for it in the boom's nose.", "The tail is open over the rear axle."],
    "scissor": ["A cable and oil hoses that go from arm to arm in loops and keep their length.", "Pins with a plate that keeps them, a gap you can see between the arms.", "Steering with a cylinder and two rods.", "A panel on the chassis with key, red button and meter."],
    "scissor_old": ["The same cable, hoses and pins.", "Its steering rod clear of the tyres."],
    "scissor_rough": ["Cable, hoses and pins as on the electric one.", "Handrails that go on above the ladder, treads with teeth on the upper steps.", "Oil lines along the four legs.", "Each front wheel turns on a king pin inside its rim, with a fork that holds it; nothing held it before."],
    "mast": ["A cap round each wheel the chains run over.", "Yokes, cylinder and cover each have their room."],
    "bent": ["Slides that really fit in each other: pads with a gap you can measure, no section stands in the next one.", "A cylinder in the boom that pushes the first slide.", "Steel pipes along the arms, hose bows round each knuckle, all with fittings at both ends.", "Steering that really pushes: a cylinder across the axle, two rods, each wheel on upright pins.",
             "A basket with a real way in: a gate, or a bar that slides up. Eyes for the belt, a foot switch on the floor."],
    "straight": ["Slides, pads, cylinder, pipes, steering and basket as on the bent one.", "The large ones have a cylinder with tubes in tubes: one tube would not fit in the boom."],
    "boom_old": ["Slides, hoses, steering and basket as on the others."],
    "spider": ["Its feet stand still on the ground while the legs lift it. The 17 m one has a shoe that slides, as the real one.", "Hoses to each leg with clamps and lamps.", "The arms and the basket as on the boom lifts."],
    "trailer": ["A saddle with rubber and a pin that holds the arm on the road.", "Feet that stand still, on a sliding shoe.", "The arms and the basket as on the boom lifts."],
}


LIST = ("The lead held every kind beside real ones and wrote down 74 points. 56 are done, 1 is solved another way, 9 are done in part, 8 are not done.", (     # tasks/1024/d/REF.md, its rows
    ("Done", "What could not work came first: steering, sliding booms, chains and hoses, cylinders, legs and feet, ways into the baskets."),
    ("Another way", "The straight boom lift's cylinder lies inside the boom, not on top of it."),
    ("In part", "Tow pockets on the heavy ones; small signs instead of the second large name; the joint inside the wheel and the shafts to the axles on all but the site ones; oil and fuel caps; the emergency pull on the scissor lifts; the bending cable at the basket's turning head; pedals on some; a camera screen."),
    ("Not done", "What lies behind covers that do not open: the turning drive and its oil joint, switches on the legs, fan, air filter and exhaust, battery, hood hinges, and the inside of the scissor lift's two side trays.")))


def page() -> str:
    import vehicle_sheet as VS
    e = html.escape
    out = []
    for k, (i, title, about, shots, sizes, links) in enumerate(KINDS, 1):
        figs = "".join(f'<figure><a href="img/{i}_{n}.jpg"><img loading="lazy" src="img/{i}_{n}.jpg" width="760" height="570" alt="{e(title)}: {e(q[0])}"></a><figcaption>{e(q[0])}</figcaption></figure>' for n, q in enumerate(shots, 1))
        rows = "".join(f"<tr><th>{e(a)}</th><td>{e(b)}</td><td>{e(c)}</td></tr>" for a, b, c in sizes)
        src = " · ".join(f'<a href="{e(u)}">{e(t)}</a>' for t, u in links)
        out.append(f'<section class="d" id="{i}"><label class="h"><input type="checkbox" data-id="{i}" value="{k}"><h2>{k}. {e(title)}</h2></label><p>{e(about)}</p>{"<p><b>New since your last look</b></p><ul>" + "".join(f"<li>{e(q)}</li>" for q in NEW[i]) + "</ul>" if NEW.get(i) else ""}<div class="two">{figs}</div>'
                   f'<div class="wide"><table><thead><tr><th>mm</th><th>Real</th><th>Ours</th></tr></thead><tbody>{rows}</tbody></table></div>{f"<p class=src>Real ones to compare with: {src}</p>" if src else ""}'
                   f'<label>Anything to change? <input type="text" data-n="{k}" placeholder="Leave empty when it is good"></label></section>')
    out.append(f'<section class="d"><h2>The list of details</h2><p>{e(LIST[0])}</p><ul>' + "".join(f"<li><b>{e(a)}:</b> {e(q)}</li>" for a, q in LIST[1]) + "</ul></section>")
    if LEFT_OUT:
        out.append("<section class=\"d\"><h2>Left out</h2><ul>" + "".join(f"<li>{e(q)}</li>" for q in LEFT_OUT) + "</ul></section>")
    style = VS.STYLE + (":root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}.two{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,340px),1fr));gap:12px;margin-bottom:14px}"
                        "figure{margin:0}figcaption{font-size:.88em;opacity:.8;margin-top:3px}.two img{width:100%;height:auto;display:block}.wide{overflow-x:auto}table{border-collapse:collapse;font-size:.92em}td,th{text-align:left;padding:3px 14px 3px 0}.src{font-size:.88em}.src a{color:inherit}")
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Telehandlers and work platforms (0891d)</title><meta name="claude:search" content="Fifteen kinds of telehandlers and lifts for people, drawn after real ones: pictures from the front, the rear and at both ends of what moves, real and drawn sizes side by side. Tick what is good, write what to change, copy the picks."><meta name="claude:search" content="Picture sheet of the telehandlers and work platforms drawn for Fresing Render, each from several sides, in grey, at both ends of what moves, beside real sizes. Tick what is good, write remarks, copy the picks."><style>{style}</style></head><body>'
            f'<div class="band top"><div class="in"><h1>Telehandlers and work platforms</h1><p>You said: <b>“{e(SAID)}”</b> Under each kind stands what is new.</p><p>{len(KINDS)} kinds, each with what moves at both ends and a second look. Tick what is good; write what should be different. Then press Copy my picks and paste it in the chat. '
            'Our own shapes, no make. Pictures, not load charts.</p></div></div><main class="band"><div class="in">' + "".join(out) +
            '</div></main><div id="bar"><div class="in"><input type="text" id="note" placeholder="A note about all of them"><button id="copy">Copy my picks</button><div id="out"></div></div></div>'
            f'<script>{VS.SCRIPT.replace("__TASK__", json.dumps("0891d"))}</script></body></html>')


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True)
    p.add_argument("--only", default="", help="kinds, by commas")
    p.add_argument("--part", default="1/1", help="which share of the kinds: 2/3")
    p.add_argument("--width", type=int, default=760)
    p.add_argument("--samples", type=int, default=14)
    p.add_argument("--missing", action="store_true", help="only pictures that are not there yet")
    p.add_argument("--page-only", action="store_true")
    a = p.parse_args(argv)
    img = os.path.join(a.out, "img")
    os.makedirs(img, exist_ok=True)
    if not a.page_only:
        import bpy                                                     # noqa: F401
        import truck_sheet as T
        only, (k, n) = [q for q in a.only.split(",") if q], (int(q) for q in a.part.split("/"))
        for i, _t, _a, shots, _s, _l in [q for q in KINDS if not only or q[0] in only][k - 1::n]:
            for grey in (False, True):
                todo = [(f"{i}_{m}", q[1], within(q[1], q[2]), q[3]) for m, q in enumerate(shots, 1) if q[4] == grey and not (a.missing and os.path.exists(os.path.join(img, f"{i}_{m}.jpg")))]
                if todo:
                    T.shoot(todo, img, a.width, a.samples, grey)
    with open(os.path.join(a.out, "index.html"), "w", encoding="utf-8") as f:
        f.write(page())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
