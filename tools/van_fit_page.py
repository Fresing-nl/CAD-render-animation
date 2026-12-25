"""The page on which the owner looks at what goes in and on a van (task 0887f): every choice as a picture, ten whole vans by day and at dusk.

    ~/venv/bin/python tools/van_fit_page.py jobs jobs.json [a-part-of-a-name …]        (what to draw; then tools/van_fit_sheet.py --jobs jobs.json --part 0/3 …)
    ~/venv/bin/python tools/van_fit_page.py page                                       (tasks/0887_page/f/index.html from the pictures that are there)
"""
from __future__ import annotations

import html
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
OUT = os.path.join(ROOT, "tasks", "0887_page", "f")
e = html.escape
OPEN = ["rear"]


def T(name, said, field, thing, shot, dusk=False, **kw):
    """A tile: one thing on the van. ``field`` "" = ``thing`` is a whole set."""
    return {"name": name, "said": said, "set": thing if not field else {field: thing if isinstance(thing, list) else [thing]}, "shot": shot, "both": dusk, **kw}


def th(i, **own):
    return [i, own] if own else i


FRONT = [
    T("bar_low", "Low tube, polished", "at_front", "bar_low", "front"), T("bar_low_two", "Low tube, black, two lamps", "at_front", [th("bar_low", finish="black", lamps="two")], "front"),
    T("bar_none", "Tube before the grille, polished", "at_front", [th("bar", lamps="none")], "front"), T("bar_two", "… with two lamps", "at_front", [th("bar", lamps="two")], "front"),
    T("bar_four", "… with four lamps", "at_front", [th("bar", lamps="four")], "front"), T("bar_black", "… black, four LED lamps", "at_front", [th("bar", lamps="four", finish="black", shape="led")], "front"),
    T("bar_body", "… in the body's colour", "at_front", [th("bar", lamps="two", finish="body")], "front", colour="RAL 3000"), T("guard", "Full guard with winch, black, two lamps", "", {"drive": "four", "at_front": ["guard"]}, "front"),
    T("guard_led", "Full guard, four LED lamps", "", {"drive": "four", "at_front": [th("guard", lamps="four", shape="led")]}, "front"), T("guard_body", "Full guard, body colour, no lamps", "", {"drive": "four", "at_front": [th("guard", lamps="none", finish="body")]}, "front", colour="RAL 3000"),
]
LIGHTS = [
    T("lb_led", "Light bar, one long LED", "on_roof", "light_bar", "roof_front", True, state="HIGH"), T("lb_round", "Light bar, four round lamps", "on_roof", [th("light_bar", style="round")], "roof_front", True, state="HIGH"),
    T("spots", "Driving lamps in the grille", "at_front", "spots", "front", True, state="HIGH"), T("bar_lit", "Four lamps on the front bar", "at_front", [th("bar", lamps="four")], "front", True, state="HIGH"),
    T("beacon", "Beacon, dome", "on_roof", "beacon", "roof_front", True), T("beacon_low", "Two flat LED beacons", "on_roof", [th("beacon", style="low", count="two")], "roof_front", True),
    T("amber", "Long amber bar", "on_roof", "amber_bar", "roof_front", True), T("amber_rear", "Long amber bar at the rear", "on_roof", "amber_bar_rear", "roof_rear", True),
    T("flash_front", "Flashing lamps in the grille", "at_front", "flash_front", "front", True), T("flash_rear", "Flashing lamps at the rear", "at_rear", "flash_rear", "rear", True),
    T("mark_white", "Marker lamps on the roof, two white", "on_roof", "markers", "roof_front", True, state="DRIVING"), T("mark_amber", "Marker lamps, five amber", "on_roof", [th("markers", style="amber")], "roof_front", True, state="DRIVING"),
    T("work_rear", "Work lamp over the rear doors", "at_rear", "work_rear", "rear", True), T("work_rear2", "Two work lamps over the rear doors", "at_rear", [th("work_rear", count="two")], "rear", True),
    T("side_lamps", "Work lamps along the sides", "outside", "side_lamps", "right_near", True), T("door_lamp", "Work lamp over the sliding door", "outside", "door_lamp", "right_near", True),
    T("side_step", "Lit step at the sliding door", "outside", "side_step", "side", True), T("load_light", "Light in the load space", "inside", [th("lining", kind="plastic"), "load_light"], "rear", True, open=["rear"]),
]
ROOF = [
    T("rack", "Roof rack", "on_roof", "rack", "roof"), T("rack_black", "Roof rack, black", "on_roof", [th("rack", metal="black")], "roof"), T("bars", "Roof bars", "on_roof", "roof_bars", "roof"),
    T("ladder", "Ladder, 3 m", "on_roof", ["roof_bars", th("ladder", metres=3.0)], "roof"), T("tube", "Tube for pipes", "on_roof", ["roof_bars", "pipe_tube"], "roof"), T("walkway", "Walkway on the rack", "on_roof", ["rack", th("walkway", metres=2.5)], "roof"),
    T("cooling", "Cooling unit", "on_roof", "cooling", "roof"), T("vent", "Ventilator", "on_roof", "vent", "roof"), T("solar", "Solar panel", "on_roof", "solar", "roof_rear"), T("aerials", "Aerials", "on_roof", "aerials", "roof_rear"),
]
LINED = {"inside": ["lining"]}


def I(name, said, field, thing, shot="inside_l", **kw):                                       # noqa: E743
    return T(name, said, "", {**LINED, field: thing if isinstance(thing, list) else [thing]}, shot, open=OPEN, **kw)


INSIDE = [
    T("lining_ply", "Lining, wood", "inside", "lining", "inside", open=OPEN), T("lining_plastic", "Lining, plastic", "inside", [th("lining", kind="plastic")], "inside", open=OPEN), T("lining_cooled", "Lining for cooled goods, with cooler", "inside", [th("lining", kind="cooled")], "inside", open=OPEN),
    T("rails", "Lashing rails, a strap", "inside", ["lining", "lashing_rails"], "inside", open=OPEN), T("wall", "Wall behind the seats left out", "", {"wall": "none", **LINED}, "inside", open=OPEN),
    I("shelves", "Shelves: drawers, bins, cases", "left", [th("shelves", height=1.25)]), I("shelves_half", "… half full", "left", [th("shelves", height=1.25, fill="half")]), I("shelves_empty", "… empty", "left", [th("shelves", height=1.25, fill="empty")]),
    I("shelves_bins", "Shelves with bins only", "left", [th("shelves", height=1.25, kind="bins")]), I("shelves_open", "Open shelves", "left", [th("shelves", height=1.25, kind="open")]),
    I("parcels", "Shelves for parcels, full", "left", "parcel_shelves"), I("parcels_half", "… half full", "left", [th("parcel_shelves", fill="half")]), I("parcels_empty", "… empty", "left", [th("parcel_shelves", fill="empty")]),
    I("bench", "Work bench with vice and drawers", "left", "bench", cam=(("r", -1.7, -.80, 1.75), ("r", 1.15, .62, .98), 30, .74)), I("bottles", "Gas bottles in their holder", "left", "bottles", cam=(("r", -1.7, -.80, 1.75), ("r", .6, .75, 1.25), 30, .74)),
    I("board", "Board with hand tools", "left", "tool_board", cam=(("r", -1.5, -.75, 1.85), ("r", .8, .80, 1.62), 34, .74)), I("reels", "Cable reels on bars", "left", "reels", cam=(("r", -1.7, -.80, 1.75), ("r", .6, .70, 1.25), 30, .74)),
    I("reels_half", "… half used", "left", [th("reels", fill="half")], cam=(("r", -1.7, -.80, 1.75), ("r", .6, .70, 1.25), 30, .74)), I("hooks", "Harnesses, ropes, helmets", "left", "hooks", cam=(("r", -1.5, -.75, 1.85), ("r", .8, .80, 1.62), 34, .74)),
]
NEAR = (("r", -2.0, -.62, 1.85), ("r", 1.0, .02, .98), 27, .74)


def L(name, said, *things):
    """On the floor by the rear doors: something invisible keeps the front free, so the camera sees it."""
    return T(name, said, "", {**LINED, "floor": list(things), "side_door": "none"}, "inside", open=OPEN, near=True, cam=NEAR)


FLOOR = [
    L("pallet", "Pallet with cartons", "pallet"), L("pallet_half", "… half full", th("pallet", fill="half")), L("pallet_empty", "… empty", th("pallet", fill="empty")), L("pallet_sacks", "Pallet with sacks", th("pallet", kind="sacks")), L("pallet_blocks", "Pallet with stones", th("pallet", kind="blocks")),
    L("cage", "Roll cage, full", "roll_cage"), L("cage_half", "… half full", th("roll_cage", fill="half")), L("cage_empty", "… empty", th("roll_cage", fill="empty")), L("sacks", "Post sacks", "sacks"), L("crates", "Crates with food", "crates"), L("crates_empty", "… empty", th("crates", fill="empty")),
    L("cases", "Tool cases on a trolley", "cases"), L("drum", "Cable drum", "cable_drum"), L("drum_half", "… half used", th("cable_drum", fill="half")), L("welder", "Welding machine", "welder"), L("paint", "Buckets of paint", "paint"), L("mower", "Lawn mower", "mower"),
    L("tank", "Water tank and pressure washer", "water_tank"), L("cones", "Traffic cones and road signs", "cones"), L("generator", "Generator", "generator"),
]
OUTSIDE = [
    T("step", "Step, two tread plates", "at_rear", "step", "tail"), T("step_tube", "Step, bent tube", "at_rear", [th("step", style="tube")], "tail"), T("step_wide", "Step, as wide as the van", "at_rear", [th("step", style="wide")], "tail"), T("towbar", "Tow bar with socket", "at_rear", "towbar", "tail"),
    T("lift", "Lift under the floor", "at_rear", "lift", "tail"), T("sensors", "Parking sensors, camera", "at_rear", "sensors", "rear"), T("rear_ladder", "Ladder on the rear door", "at_rear", "rear_ladder", "rear_r"), T("rear_ladder_b", "… black", "at_rear", [th("rear_ladder", metal="black")], "rear_r"),
    T("grilles", "Bars before the rear windows", "", {"rear_doors": "glass", "at_rear": ["grilles"]}, "rear"), T("side_bars", "Side bars, polished", "outside", "side_bars", "side"), T("side_bars_b", "Side bars, black", "outside", [th("side_bars", finish="black")], "side"),
    T("flaps", "Mud flaps", "outside", "mud_flaps", "side"),
]
MARKS = [
    T("rm_chevron", "Rear: red and yellow", "at_rear", "rear_marks", "rear"), T("rm_low", "… the lower part", "at_rear", [th("rear_marks", how="low")], "rear"), T("rm_rw", "Rear: red and white boards", "at_rear", [th("rear_marks", style="red_white")], "rear"),
    T("rm_orange", "Rear: orange and white band", "at_rear", [th("rear_marks", style="orange")], "rear"), T("sm_road", "Sides: red and yellow", "outside", "side_marks", "right_near"), T("sm_orange", "Sides: orange band", "outside", [th("side_marks", style="orange")], "right_near"),
    T("sm_line", "Sides: yellow line", "outside", [th("side_marks", style="line")], "right_near"), T("sm_white", "Sides: white line", "outside", [th("side_marks", style="white")], "right_near", colour="RAL 5010"),
    T("op_front", "Orange plate, front", "at_front", "orange_front", "front"), T("op_rear", "Orange plate, rear", "at_rear", "orange_rear", "rear"), T("op_numbers", "Orange plate with numbers", "at_rear", [th("orange_rear", text="numbers")], "rear"),
]
GREY = [("grey_front", "Front bar, light bar, side bars", {"at_front": [th("bar", lamps="four")], "on_roof": [th("light_bar", style="round"), "rack"], "outside": ["side_bars"]}, "corner", []),
        ("grey_rear", "Rear step, tow bar, ladder, rack with a tube", {"at_rear": ["towbar", "step", "rear_ladder", "work_rear"], "on_roof": ["rack", "pipe_tube"]}, "back", []),
        ("grey_inside", "Shelves, bench, parcels", {"left": ["bench", "shelves"], "right": ["parcel_shelves"], "inside": ["lining", "lashing_rails"]}, "inside", ["rear"])]
LONG = ("offshore", "parcel", "port")


def trades():
    from fresing_render.core.vehicles.van_fit._trades import TRADES
    return list(TRADES.values())


def jobs():
    out = []
    for q in FRONT + LIGHTS + ROOF + INSIDE + FLOOR + OUTSIDE + MARKS:
        j = {k: v for k, v in q.items() if k in ("set", "shot", "open", "cam", "colour", "near")}
        out.append({**j, "out": os.path.join(OUT, "img", q["name"] + ".jpg"), "width": 520})
        if q["both"]:
            out.append({**j, "out": os.path.join(OUT, "img", q["name"] + "_dusk.jpg"), "width": 520, "dusk": True, **({"state": q["state"]} if "state" in q else {})})
    for i, _s, sets, shot, op in GREY:
        out.append({"set": sets, "shot": shot, "open": op, "grey": True, "out": os.path.join(OUT, "img", i + ".jpg"), "width": 900, "samples": 16})
    for t in trades():
        base = {"trade": t.id, "set": {"length": "l4"} if t.id in LONG else {}, "width": 900, "samples": 16}
        for end, more in (("", {"shot": "corner"}), ("_open", {"shot": "back", "open": ["rear", "slide"]}), ("_dusk", {"shot": "corner", "dusk": True}), ("_inside", {"shot": "inside", "open": ["rear"], "width": 700})):
            out.append({**base, **more, "out": os.path.join(OUT, "img", f"t_{t.id}{end}.jpg")})
    return out


def main(argv):
    if argv[:1] == ["jobs"]:
        got = [j for j in jobs() if len(argv) < 3 or any(a in os.path.basename(j["out"]) for a in argv[2:])]
        json.dump(got, open(argv[1], "w"))
        print(len(got), "pictures")
        return 0
    from van_fit_html import page
    page(OUT)
    return 0


if __name__ == "__main__":
    import bpy  # noqa: F401
    sys.exit(main(sys.argv[1:]))
