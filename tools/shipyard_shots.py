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
    ("ship_lift", "Ship lift", "A platform between two rows of hoists. Up, she rolls ashore on her cradles.", "ship 60", {"cam": (140, 18)}, {"platform": "lo"},
     {"box": ((-22, -15, -2), (-4, -4, 4)), "cam": (140, 16), "on": False}, [(A, 2, -12, 0, 60)],
     [("ashore", "Rolled ashore", {}, {"cradle": "hi"})]),
    ("floating_dock", "Floating dock", "Its tanks take in water and it sinks. She floats in, and the pumps lift both.", "ship 110", {"cam": (152, 18), "zoom": .92}, {"sink": "lo"},
     {"box": ((-54, -15, -1), (-26, 15, 11)), "cam": (165, 17), "on": False}, [(A, -47, -7, 3, 60)],
     [("both", "A crane on each wall", {"crane": "both"}, {}), ("nocrane", "No crane, a smaller ship", {"crane": "none"}, {}, "ship 60")]),
    ("dry_dock", "Dry dock", "She floats in, the gate shuts, and the water is pumped out.", "ship 110", {"cam": (152, 24), "box": ((-72, -17, -9), (62, 17, 4))}, {"water": "hi", "gate": "mid"},
     {"box": ((-70, -15, -9), (-40, 15, 0)), "cam": (32, 24), "on": False}, [(A, -52, -17.5, 1, 60)],
     [("flap", "The gate hinged at its foot, half open", {"gate": "flap"}, {"water": "hi", "gate": .16}, "ship 60", {"on": False, "box": ((-48, -12, -5), (-22, 12, 3)), "cam": (150, 24)}), ("leaves", "A gate of two leaves, straight walls, one crane; half full", {"gate": "leaves", "walls": "plain", "crane": "one"}, {"water": -5.5}, "ship 60", {"on": False, "box": ((-46, -12, -7), (30, 12, 2)), "cam": (150, 28)})]),
    ("ways_end", "Launching ways, lengthwise", "She slides stern first down two greased ways. Heaps of chain slow her down.", "ship 60", {"cam": (140, 13)}, {"launch": "float", "zoom": .98},
     {"box": ((-26, -8, -2), (0, 8, 6)), "cam": (50, 7)}, [(A, -4, -13, 0, 60)], [("blocks", "With the building blocks between the ways", {"blocks": "on"}, {}, None, {"on": False, "box": ((-50, -9, -2), (0, 9, 3))})]),
    ("ways_side", "Launching ways, sideways", "She slides over the quay's edge on many short ways and drops in.", "ship 60", {"cam": (-140, 13)}, {"launch": "far"},
     {"box": ((-20, -18, 0), (20, 1, 5)), "cam": (-120, 10), "on": False}, [(A, 24, -3, 0, 60)], [("mid", "On her way", {}, {"launch": 13})]),
    ("airbags", "Airbags on a beach", "Rubber bags roll under her flat bottom. A winch lets her go.", "ship 60", {"cam": (140, 10)}, {"launch": "float", "zoom": .98},
     {"box": ((-24, -9, -2), (-4, 9, 3)), "cam": (60, 8)}, [(A, -10, -13, 0, 60)], [("big", "Bigger bags: 1.8 m", {"bag": "1.8"}, {})]),
    ("loadout", "Skids onto a barge", "Over steel tracks from the quay onto a barge. It sinks later, or sails with her.", "ship 60", {"cam": (140, 15)}, {"skid": "hi"},
     {"box": ((4, -5, 0), (20, 5, 4)), "cam": (150, 9)}, [(A, 3, -8, 0, 60)], [("push", "Push units on the tracks, half way", {"pull": "skids"}, {"skid": 34})]),
)
SIZES = (("slipway", "ctv_long_foredeck", "24.6 m, 90 t"), ("slipway", "ship 60", "60 m, 1,900 t"), ("slipway", "ship 110", "110 m, 8,800 t"),
         ("ship_lift", "ctv_long_foredeck", "24.6 m, 90 t"), ("ship_lift", "ship 60", "60 m, 1,900 t"), ("ship_lift", "ship 110", "110 m, 8,800 t"))


def shots():
    out = []

    def s(kind, name, boat, base, **k):
        d = {"kind": kind, "name": name, "boat": boat, **base, **k}
        c = d.pop("cam")
        d["cam"] = (*c, d.pop("zoom", 1.0))
        out.append(d)
    for kind, _t, _l, boat, base, wet, close, people, more in KINDS:
        s(kind, kind + "_1", boat, base, people=people)
        s(kind, kind + "_2_empty", boat, base, on=False, people=people)
        if wet:
            wet = dict(wet)
            near = {"zoom": wet.pop("zoom")} if "zoom" in wet else {}
            s(kind, kind + "_3_water", boat, {**base, **near}, pose=wet)
        s(kind, kind + "_4_grey", boat, {**base, **close}, grey=True)
        s(kind, kind + "_5_close", boat, {**base, **close, "zoom": 1.0}, people=people)
        for o in more:
            i, _w, choice, pose, who, extra = (*o, *({}, None, {})[len(o) - 3:])
            s(kind, f"{kind}_o_{i}", who or boat, {**base, **extra}, pose=pose, **{"with": choice})
    for i, (kind, boat, _w) in enumerate(SIZES):
        s(kind, f"size_{kind}_{i % 3 + 1}", boat, {"cam": (140, 18)}, people=[(A, 1, -12 if i % 3 == 1 else -7 if not i % 3 else -17, 0, 60)])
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
    "airbags": "Slope {slope}, {bags} bags of {bag[0]:g} m, each carries about {load_each} t.", "loadout": "Barge {barge[0]:g} x {barge[1]:g} m, {tracks} tracks, {shoes} shoes."}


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
    title = "Boat lifts, slipways, docks and launching"
    script = V.SCRIPT.replace("__TASK__", json.dumps("0900a")).replace("' pick: '", "' good: '").replace("Copy my picks", "Copy my answer")
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{e(title)}</title><meta name="claude:search" content="Pictures of 16 kinds of boat lifts, slipways, docks and ways to launch a ship, each with a boat, empty, in the water and in grey. Tick what is good, write what should change and copy the answer."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{V.STYLE}:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}</style></head>'
            f'<body><header class="band top"><div class="in"><h1>{e(title)}</h1><p>16 ways to take a boat or ship out of the water, or to launch her. The app works out each one from her hull and weight. '
            "The person is 1.75 m tall. Tick what is good, write what should change, then press Copy my answer and paste the line in the chat. Click a picture to see it large.</p></div></header>"
            f'<section class="band"><div class="in"><h2>All 16</h2><div class="all">{"".join(all_)}</div></div></section><main class="band"><div class="in">{"".join(each)}</div></main>'
            '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Is something missing? (optional)" aria-label="Is something missing">'
            f'<button id="copy" type="button">Copy my answer</button></div></div><script>{script}</script></body></html>\n')
