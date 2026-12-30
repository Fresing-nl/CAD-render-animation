"""The list of pictures of ``tools/shipyard_sheet.py`` and the page they stand on (task 0900a)."""
from __future__ import annotations

import html
import json

WIDE = {"rib_console": 2.95}                      # m with her tubes, which are not in her hull
A, B = "person 0", "person 1"

# a number of a pose: itself, or lo / mid / far (four fifths) / hi of its range, float = where she just swims
# kind: title, a line, its boat, {pictures' settings for all}, {in the water}, close-up, people
KINDS = (
    ("pile_lift", "Lift on piles", "A cradle on cables between piles. A motor on each side winds her up.", "cruiser", {"cam": (140, 13)}, {"cradle": "lo"},
     {"box": ((-4.2, -3.6, -1), (-1.5, -.5, 3.4)), "cam": (150, 8)}, [(A, -3, -3.6, 0, 60)],
     [("steel", "Steel piles", {"mat": "steel"}), ("eight", "Eight concrete piles, a jetty on both sides", {"mat": "concrete", "piles": "8", "jetty": "both"})]),
    ("floating_lift", "Floating lift", "Two tanks. Let the air out and it sinks, blow it in and she stands dry.", "motor", {"cam": (140, 13)}, {"lift": "lo"},
     {"on": False, "box": ((-4.4, -3, -1), (-.5, 1.5, 2)), "cam": (150, 18)}, [(A, -2.2, -3.7, 0, 60)], []),
    ("post_lift", "Lift on one post", "Two arms on a sleeve that climbs one post. It swings her in over the jetty.", "rib_console", {"cam": (35, 13)}, {"arms": "lo"},
     {"on": False, "box": ((-1.6, -2.2, -.6), (1.8, 2.0, 2.4)), "cam": (35, 18)}, [(A, 2.4, -3.6, 0, 60)], [("in", "Swung in over the jetty", {}, {"arms": 1.2, "swing": -180})]),
    ("davits", "Davits", "Two small arms with a hand winch each. She hangs in two slings.", "motor", {"cam": (140, 13), "zoom": 1.1}, {"hooks": "lo"},
     {"box": ((-2.9, -2.6, 0), (-1.0, 1.3, 3.4)), "cam": (150, 10)}, [(A, .2, -3.0, 0, 60)],
     [("swing", "Swinging, straight arms: she is half way in", {"way": "swing", "arm": "straight"}, {"swing": .5, "hooks": .4})]),
    ("yard_crane", "Yard crane", "A crane on the quay. Its spreader keeps the slings off her sides.", "landing_craft", {"cam": (140, 16)}, {"hook": "lo"},
     {"box": ((-5, -3, 2.2), (5, 2, 7.5)), "cam": (140, 14), "on": False}, [(A, 3, -5, 0, 60)],
     [("ashore", "Swung ashore, in blue", {"colour": "blue"}, {"swing": -150, "hook": .4}), ("yacht", "A sailing yacht with her deep keel", {}, {}, "yacht")]),
    ("boat_forklift", "Forklift for boats and its rack", "Its forks reach below the quay. It puts her on any level of the rack.", "motor", {"cam": (130, 20)}, {"forks": "lo"},
     {"box": ((-7.5, -2, -1.5), (6, 2, 4)), "cam": (150, 12)}, [(A, 4, 4, 0, 60)],
     [("rack", "Four levels, some boats in it: she goes in on the third", {}, {"drive": "hi", "turn": 90, "ahead": "hi", "forks": 6.45}, None, {"berths": (0, 1, 3, 4, 6, 7, 12, 13, 15), "cam": (-150, 16)}),
      ("three", "Three levels", {"levels": "3"}, {"drive": "hi", "turn": 60}), ("five", "Five levels", {"levels": "5"}, {"drive": "hi", "turn": 60})]),
    ("stands", "Blocks and stands", "Keel blocks carry her. Stands with pads, a cradle or bilge blocks keep her upright.", "yacht", {"cam": (130, 6)}, None,
     {"box": ((-3, -2.4, 0), (3, 2.4, 2.4)), "cam": (125, 4)}, [(A, 3, -4, 0, 60)],
     [("cradle", "A motor boat on a cradle", {"sides": "cradle"}, {}, "cruiser"), ("cat", "A catamaran on a row of blocks under each hull", {}, {}, "ctv_long_foredeck"), ("ship", "A ship of 60 m on keel and bilge blocks", {}, {}, "ship 60")]),
    ("boat_ramp", "Boat slipway", "A concrete slope into the water, a cradle, and a winch that hauls her up.", "motor", {"cam": (140, 18)}, {"cradle": "float", "zoom": .98},
     {"on": False, "box": ((-6.5, -2, -1), (-1, 2, 1.4)), "cam": (145, 16)}, [(A, 1.4, -3, 0, 60)],
     [("tyres", "No rails: a cradle on tyres, a bigger boat", {"run": "tyres"}, {}, "cruiser"), ("yacht", "A yacht with a deep keel", {}, {}, "yacht")]),
    ("slipway", "Ship slipway", "Cradles on rails under her keel, hauled up by winches in their house.", "ship 60", {"cam": (140, 18)}, {"cradle": "float", "zoom": .98},
     {"box": ((-24, -7, -2), (2, 7, 3)), "cam": (125, 10), "on": False}, [(A, 1, -9, 0, 60)],
     [("berths", "Two side berths, one taken", {"berths": "2"}, {"cradle": 30}, None, {"berths": (0,), "cam": (140, 28)}), ("steep", "Steeper: 1 in 10", {"slope": 10}, {})]),
    ("ship_lift", "Ship lift", "A platform between two rows of hoists. Up, she rolls ashore on her cradles and aside to a berth.", "service", {"cam": (140, 18)}, {"platform": "lo"},
     {"box": ((-22, -15, -2), (-4, -4, 4)), "cam": (140, 16), "on": False}, [(A, 2, -12, 0, 60)],
     [("field", "Four berths ashore, two taken: she rolls aside to hers", {"field": "4"}, {"cradle": "hi", "aside": "hi"}, None, {"berths": (0, 1), "cam": (150, 26), "zoom": .8, "aim": (30, 0, 0)}), ("ashore", "Rolled ashore", {}, {"cradle": "hi"}),
      ("hoist", "New: each rope runs in four falls, over wheels that turn, to its drum", {}, {}, "ship 60", {"on": False, "cam": (35, 14), "box": ((-22, 8, -1.5), (-10, 17, 2.2))}), ("nose", "New: short rails swing down and close the gap to the shore", {}, {}, "ship 60", {"on": False, "cam": (-35, 22), "box": ((-4, -5, -1), (3, 5, 2))})]),
    ("floating_dock", "Floating dock", "Its tanks take in water and it sinks. She floats in, and the pumps lift both.", "roro", {"cam": (152, 18), "zoom": .92}, {"sink": "lo"},
     {"box": ((-80, -6, 3), (-60, 16, 10)), "cam": (165, 17), "on": False}, [(A, -47, -7, 3, 60)],
     [("both", "A crane on each wall", {"crane": "both"}, {}), ("nocrane", "No crane, a smaller ship", {"crane": "none"}, {}, "ship 60"), ("shore", "New: sunk deep. The bridge has rolled along its plate, the power cable has slack enough", {}, {"sink": -6}, "ship 60", {"on": False, "cam": (-150, 24), "box": ((-20, -24, -1), (-4, -10, 3))})]),
    ("dry_dock", "Dry dock", "She floats in, the gate shuts, and the water is pumped out.", "bulker", {"cam": (152, 24), "box": ((-135, -26, -9), (118, 26, 18))}, {"water": "hi", "gate": "mid"},
     {"box": ((-101, -7, -7.2), (-83, 9, -3)), "cam": (28, 11), "on": False}, [(A, -52, -17.5, 1, 60)],
     [("flap", "The gate hinged at its foot, half open", {"gate": "flap"}, {"water": "hi", "gate": .16}, "ship 60", {"on": False, "box": ((-48, -12, -5), (-22, 12, 3)), "cam": (150, 24)}), ("leaves", "A gate of two leaves, straight walls, one crane; half full", {"gate": "leaves", "walls": "plain", "crane": "one"}, {"water": -5.5}, "ship 60", {"on": False, "box": ((-46, -12, -7), (30, 12, 2)), "cam": (150, 28)}), ("meet", "New: the two leaves meet in a point against the water, held by struts", {"gate": "leaves"}, {}, "ship 60", {"on": False, "cam": (200, 40), "box": ((-58, -14, -6), (-38, 14, 1))})]),
    ("ways_end", "Launching ways, lengthwise", "She slides stern first down two greased ways. Heaps of chain slow her down.", "bulker", {"cam": (140, 13)}, {"launch": "float", "zoom": .98},
     {"box": ((-34, -14, -2), (4, 14, 9)), "cam": (40, 6)}, [(A, -4, -13, 0, 60)], [("poppet", "Under her stem: the steel cradle on its rocker, a ship of 60 m", {}, {}, "ship 60", {"cam": (50, 7), "box": ((-22, -7, 0), (-4, 7, 7))}), ("stern", "New: the braced cradle that holds her sharp stern", {}, {}, None, {"cam": (150, 5), "box": ((-222, -14, -8), (-196, 14, 4))}), ("small", "A ship of 60 m", {}, {}, "ship 60"), ("blocks", "With the building blocks between the ways", {"blocks": "on"}, {}, None, {"on": False, "box": ((-50, -9, -2), (0, 9, 3))})]),
    ("ways_side", "Launching ways, sideways", "She slides over the quay's edge on many short ways and drops in. The last metres of the ways tip over with her.", "inland", {"cam": (-140, 13)}, {"launch": "far"},
     {"box": ((-20, -18, 0), (20, 1, 5)), "cam": (-120, 10), "on": False}, [], [("mid", "The ways tip and she drops", {}, {"launch": 14}), ("tip", "The same, close by", {}, {"launch": 14}, None, {"cam": (-135, 11), "on": False, "box": ((-12, -10, -3), (12, 5, 3))}), ("coaster", "A coaster of 90 m", {}, {}, "cargo")]),
    ("airbags", "Airbags on a beach", "Rubber bags roll under her flat bottom. A winch lets her go.", "ship 60", {"cam": (140, 10)}, {"launch": "float", "zoom": .98},
     {"box": ((-24, -9, -2), (-4, 9, 3)), "cam": (60, 8)}, [(A, -10, -13, 0, 60)], [("big", "Bigger bags: 1.8 m", {"bag": "1.8"}, {})]),
    ("loadout", "Skids onto a barge", "Over steel tracks from the quay onto a barge. It sinks later, or sails with her.", "service", {"cam": (140, 15)}, {"skid": "hi"},
     {"box": ((20, -7, 0), (32, 2, 4)), "cam": (150, 9)}, [(A, 3, -8, 0, 60)], [("push", "Push units on the tracks, half way", {"pull": "skids"}, {"skid": 34})]),
    ("building_dock", "Building dock with a portal crane", "She is built on the floor from big pieces. Then the dock fills, the gate opens and she floats out.", "container", {"cam": (152, 20), "zoom": .82}, {"water": "hi", "gate": 1.0},
     {"box": ((-152, -8, -10), (-142, 4, -4)), "cam": (171, 3)}, [], [("over", "The crane from ahead", {}, {}, None, {"cam": (20, 9), "box": ((40, -60, -8), (190, 60, 70))}), ("tanker", "A tanker of 183 m", {}, {}, "tanker")]),
    ("side_slip", "Slipway across", "Many cradles side by side, each on its own two rails, each with its own rope. Up on the level she moves on.", "cargo", {"cam": (-140, 18)}, {"cradle": "float"},
     {"box": ((-24, -10, -1), (6, 8, 5)), "cam": (-128, 12)}, [], [("empty", "The cradles and their winches", {}, {}, None, {"on": False, "box": ((-30, -8, 0), (30, 36, 6)), "cam": (-60, 20)})]),
    ("spmt", "On transporters onto a floating dock", "Transporters drive her out of the hall onto a dock that then sinks under her.", "tanker", {"cam": (148, 18), "zoom": .62, "aim": (60, 0, 0)}, {"drive": "hi", "back": "hi", "pontoon": "float", "aim": (-60, 0, 0), "zoom": .66},
     {"box": ((28, -20, 0), (42, -6, 5)), "cam": (118, 6)}, [], [("half", "Half way over the quay", {}, {"drive": "mid"}, None, {"aim": (0, 0, 0), "zoom": .66}), ("on", "On the dock, the transporters gone", {}, {"drive": "hi", "back": "hi"}, None, {"aim": (-60, 0, 0), "zoom": .66})]),
    ("rail_bogies", "On rail bogies with jacks", "Low bogies lift her off her blocks and roll her onto the dock over four or more rails.", "carcarrier", {"cam": (148, 18), "zoom": .62, "aim": (60, 0, 0)}, {"drive": "hi", "back": "hi", "pontoon": "float", "aim": (-60, 0, 0), "zoom": .66},
     {"box": ((28, -22, 0), (42, -8, 5)), "cam": (118, 6)}, [], [("half", "Half way over the quay", {}, {"drive": "mid"}, None, {"aim": (0, 0, 0), "zoom": .66}), ("small", "A coaster of 90 m", {}, {}, "cargo")]),
)
# which side of which line the land goes on, beyond the yard's own ground
LAND = {**dict.fromkeys(("boat_forklift", "slipway", "ship_lift", "ways_end", "airbags", "loadout", "spmt", "rail_bogies"), ("x", 1, .3)), "yard_crane": ("y", -1, -3.0), "floating_dock": ("y", -1, -24.0),
        "ways_side": ("y", -1, -.3), "side_slip": ("y", -1, 0.0), "dry_dock": ("x", 1, -129.0), "building_dock": ("x", 1, -180.0)}
SIZES = (("slipway", "ctv_long_foredeck", "24.6 m, 90 t"), ("slipway", "ship 60", "60 m, 1,900 t"), ("slipway", "cargo", "90 m, 1,600 t"),
         ("ship_lift", "ctv_long_foredeck", "24.6 m, 90 t"), ("ship_lift", "ship 60", "60 m, 1,900 t"), ("ship_lift", "bulker", "229 m, 16,700 t"))


def shots():
    out = []

    def s(kind, name, boat, base, **k):
        d = {"kind": kind, "name": name, "boat": boat, **base, **k}
        if "aim" in base and ("box" in d or "box" in k):
            d["aim"] = (0, 0, 0)
        c = d.pop("cam")
        d["cam"] = (*c, d.pop("zoom", 1.0))
        out.append(d)
    for kind, _t, _l, boat, base, wet, close, _people, more in KINDS:                    # the yards bring their own people now
        people = []
        s(kind, kind + "_1", boat, base, people=people)
        s(kind, kind + "_2_empty", boat, base, on=False, people=people)
        if wet:
            wet = dict(wet)
            near = {q: wet.pop(q) for q in ("zoom", "aim") if q in wet}
            s(kind, kind + "_3_water", boat, {**base, **near}, pose=wet)
        s(kind, kind + "_4_grey", boat, {**base, **close}, grey=True)
        s(kind, kind + "_5_close", boat, {**base, **close, "zoom": 1.0}, people=people)
        for o in more:
            i, _w, choice, pose, who, extra = (*o, *({}, None, {})[len(o) - 3:])
            s(kind, f"{kind}_o_{i}", who or boat, {**base, **extra}, pose=pose, **{"with": choice})
    for i, (kind, boat, _w) in enumerate(SIZES):
        s(kind, f"size_{kind}_{i % 3 + 1}", boat, {"cam": (140, 18)})
    return out


SAY = {
    "pile_lift": "{piles} piles, {capacity:g} t, {clear:g} m between the piles, {depth:.1f} m of water.",
    "floating_lift": "{capacity:g} t, tanks {tank[0]:.1f} x {tank[1]:.1f} x {tank[2]:.1f} m, {depth:.1f} m of water.",
    "post_lift": "{capacity:g} t, {depth:.1f} m of water.", "davits": "{capacity:g} t for the pair.", "yard_crane": "{capacity:g} t, reach {reach:g} m.",
    "boat_forklift": "{capacity:g} t, forks {forks:g} m long; the rack {rack_height:g} m high with {berths} places.", "stands": "{keel_blocks} keel blocks, {supports} stands.",
    "boat_ramp": "Slope {slope}, she rolls {travel:.0f} m, the winch pulls {pull:.0f} kN.",
    "slipway": "Slope {slope}, {cradles} cradles on {rails} rails, she rolls {travel:.0f} m, {depth:.1f} m of water at the end.",
    "ship_lift": "Platform {platform[0]:g} x {platform[1]:g} m, {hoists} hoists of {hoist:g} t, {cradles} cradles.",
    "floating_dock": "{size[0]:g} x {size[1]:g} x {size[2]:g} m, {inside:g} m between the walls, lifts {lifts:,.0f} t, {keel_blocks} keel blocks.",
    "dry_dock": "Floor {floor[0]:g} x {floor[1]:g} m, {keel_blocks} keel blocks and {bilge_blocks} beside them, {water:,.0f} m³ to pump out.",
    "ways_end": "Slope {slope}, two ways of {way[0]:g} m, {chains} heaps of chain.", "ways_side": "Slope {slope}, {ways} ways.",
    "airbags": "Slope {slope}, {bags} bags of {bag[0]:g} m, each carries about {load_each} t.", "building_dock": "Floor {floor[0]:g} x {floor[1]:g} m, {keel_blocks} keel blocks. The crane: {portal:,} t, {span:.0f} m between its legs, {under_girder:.0f} m under its beam.",
    "side_slip": "Slope {slope}, {cradles} cradles on {rails} rails, {winches} winches, she rolls {travel:.0f} m.",
    "spmt": "{transporters} rows of transporters with {lines} axle lines, {load_a_line:g} t on each; the dock {deck[0]:g} x {deck[1]:g} m.",
    "rail_bogies": "{bogies} bogies of {bogie:g} t on {rails} rails, {load_each:.0f} t on each; the dock {deck[0]:g} x {deck[1]:g} m.",
    "loadout": "Barge {barge[0]:g} x {barge[1]:g} m, {tracks} tracks, {shoes} shoes."}


PARTS = (
    ("Small boats", 1, 8, (
        ("Meant to reach", "The eight ways a marina or a jetty takes a small boat out of the water, right when you stand 3 m away."),
        ("Reached", "All eight. Slings lie against her sides, every rope ends where it is held, and she rests on what carries her until the water lifts her."),
        ("Not part of it", "The lift on wheels with slings (0889e) and boat trailers (0884h). The oil-driven version of the lift on one post is not drawn."),
        ("Next", "After your OK: into the app with buttons (0900b)."))),
    ("Slipways, docks and launching", 9, 16, (
        ("Meant to reach", "Real yards for ships, built so that an engineer sees how each one works."),
        ("Reached", "All eight. New are the ropes and drums of the ship lift, the three dock gates, the triggers and the cradle of the lengthwise launch, and the bridge and the power cable of the floating dock."),
        ("Not part of it", "No splash and no wave when she drops in: the launch as a film is 0900b. The pumps of the docks are not drawn below the floor."),
        ("Next", "After your OK: into the app with buttons (0900b)."))),
    ("Large ships", 17, 20, (
        ("Meant to reach", "The ways yards use today for ships of 100 to 350 m."),
        ("Reached", "All four. The portal crane's two hoists can no longer run into each other, and transporters and bogies set her down before they drive away."),
        ("Not part of it", "Ships that sink themselves to take a load (0890f). The sizes of the bogies are my estimate."),
        ("Next", "After your OK: into the app with buttons (0900b)."))))
WHOLE = (
    ("Meant to reach", "Everything that takes a boat or a ship out of the water or launches her, for any hull from 5 to 350 m, right to the eye at 3 m."),
    ("Reached", "20 of 20 kinds are made again after the drawing list: first what could not work, then its ten most important points, then what shows most at 3 m."),
    ("Not part of it", "Buttons in the app and the launch as a film (0900b). Some small points of the list are still open, named below."),
    ("Next", "Your OK, then the full test and the merge, then 0900b."))
NEW = ("Your words: \u201cMore details, look at real ones\u201d", (
    ("What could not work: done", "She no longer sinks through her blocks when the water lifts her. The ship lift's ropes, wheels and drums run as they should. Dock gates close against a seat all round. Way triggers let go. Nobody stays standing where the water comes."),
    ("The ten most important points: done", "Among them the rails over the gap of the ship lift, the turning ends of the launching ways, the bridge to the floating dock, and walls with a ragged green edge and dark patches above it."),
    ("From the list after that: done", "Gratings and a sump in the dry dock, guides and screws under the side blocks, a grated walk beside the boat slipway, guide rails on the floating lift, screws on the stands, water posts, power from the shore, worn boards on the ship lift."),
    ("Still open from the list", "Steel seats that lock the ship lift at the top (here the ropes hold her), the oil-driven version of the lift on one post, floodlights on the quay, a mooring winch at the dock's head, hoist brakes and gauges, and pumps below the floor."),
    ("Parts in each other", "The checker found 307 places before. Now it finds none on the 20 kinds as shown.")))


def page(width, facts):
    import vehicle_sheet as V
    e, size = html.escape, (width, round(width * .625))

    def img(name, alt, cap=""):
        i = f'<a href="img/{name}.jpg"><img src="img/{name}.jpg" width="{size[0]}" height="{size[1]}" loading="lazy" alt="{e(alt)}"></a>'
        return f"<figure>{i}<figcaption>{e(cap or alt)}</figcaption></figure>"

    def said(name, kind):
        b, f, n = facts[name]
        return f"Worked out for a boat of {b.length:.0f} m, {b.weight:,.0f} t: " + SAY[kind].format(**f)
    all_, each = [], []
    for n, (kind, title, line, _b, _base, wet, _c, _p, more) in enumerate(KINDS, 1):
        all_.append(f'<a href="#d{n}"><img src="img/{kind}_1.jpg" width="{size[0]}" height="{size[1]}" loading="lazy" alt="{e(title)}"><b>{n} · {e(title)}</b></a>')
        pics = [(kind + "_1", "With her on it"), (kind + "_2_empty", "Empty")] + ([(kind + "_3_water", "She floats")] if wet else []) + [(kind + "_5_close", "Close by"), (kind + "_4_grey", "The shape alone, in grey")]
        pics += [(f"{kind}_o_{o[0]}", o[1]) for o in more]
        each.append(f'<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{kind}"><h2>{n} · {e(title)}</h2></label><p>{e(line)} {e(said(kind + "_1", kind))}</p>'
                    f'<div class="six">{"".join(img(p, title + ": " + c.lower(), c) for p, c in pics)}</div>'
                    f'<input type="text" data-n="{n}" placeholder="What should change on {n}? (optional)" aria-label="What should change on {n}"></section>')
        if kind in ("slipway", "ship_lift"):
            rows = "".join(img(f"size_{kind}_{i % 3 + 1}", f"{title}, {w}", f"{w}. {said(f'size_{kind}_{i % 3 + 1}', kind).split(': ', 1)[1]}") for i, (k, _b2, w) in enumerate(SIZES) if k == kind)
            each[-1] = each[-1].replace('<input type="text"', f"<h2>Three sizes of ship</h2><div class=\"six\">{rows}</div><input type=\"text\"", 1)
    lines = lambda q: "".join(f"<li><b>{e(a)}:</b> {e(b)}</li>" for a, b in q)                       # noqa: E731
    parts = "".join(f'<h2 class="part">{e(name)}</h2><ul>{lines(what)}</ul>' + "".join(each[a - 1:z]) for name, a, z, what in PARTS)
    title = "Boat lifts, slipways, docks and launching"
    script = V.SCRIPT.replace("__TASK__", json.dumps("0900a")).replace("' pick: '", "' good: '").replace("Copy my picks", "Copy my answer")
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{e(title)}</title><meta name="claude:search" content="Pictures of 20 kinds of boat lifts, slipways, docks and ways to launch a ship, each with a boat, empty, in the water and in grey. Tick what is good, write what should change and copy the answer."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{V.STYLE}:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}</style></head>'
            f'<body><header class="band top"><div class="in"><h1>{e(title)}</h1><p>20 ways to take a boat or ship out of the water, or to launch her. The app works out each one from her hull and weight. '
            "The people are 1.75 m tall. Tick what is good, write what should change, then press Copy my answer and paste the line in the chat. Click a picture to see it large.</p></div></header>"
            f'<section class="band"><div class="in"><ul>{lines(WHOLE)}</ul><h2>New since the last time</h2><p>{e(NEW[0])}:</p><ul>{lines(NEW[1])}</ul></div></section>'
            f'<section class="band"><div class="in"><h2>All 20</h2><div class="all">{"".join(all_)}</div></div></section><main class="band"><div class="in">{parts}</div></main>'
            '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Is something missing? (optional)" aria-label="Is something missing">'
            f'<button id="copy" type="button">Copy my answer</button></div></div><script>{script}</script></body></html>\n')
