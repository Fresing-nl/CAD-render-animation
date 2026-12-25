"""The list of pictures of ``tools/shipyard_sheet.py`` and the page they stand on (task 0900a)."""
from __future__ import annotations

WIDE = {"rib_console": 2.95}                      # m with her tubes, which are not in her hull
MAN, CREW = "person 0", "person 1"


def shots():
    out = []

    def s(kind, name, boat, **k):
        out.append({"kind": kind, "name": name, "boat": boat, **k})
    for k, b, w, p in (("pile_lift", "cruiser", {}, (-3, -3.6, 0)), ("floating_lift", "motor", {}, (-1, -3.3, 0)), ("post_lift", "rib_console", {}, (1.5, -3.3, 0)), ("davits", "motor", {}, (0, -2.9, 0))):
        s(k, k, b, people=[(MAN, *p, 60)])
    s("yard_crane", "yard_crane", "landing_craft", people=[(MAN, 3, -5, 0, 60)])
    s("boat_forklift", "boat_forklift", "motor", people=[(MAN, 3, 3, 0, 60)], cam=(130, 22, 1.0))
    s("boat_forklift", "boat_forklift_rack", "motor", cam=(60, 16, 1.0), pose={"drive": "hi", "turn": 90, "ahead": "hi", "forks": 3.0})
    s("stands", "stands", "yacht", people=[(MAN, 3, -4, 0, 60)], cam=(130, 6, 1.0))
    s("stands", "stands_cradle", "cruiser", people=[(MAN, 3, -4, 0, 60)], cam=(130, 6, 1.0), **{"with": {"sides": "cradle"}})
    s("stands", "stands_ship", "ship 60", people=[(MAN, 3, -9, 0, 60)], cam=(130, 5, 1.0))
    s("boat_ramp", "boat_ramp", "motor", people=[(MAN, 2.4, -3, 0, 60)], cam=(140, 18, 1.0))
    s("boat_ramp", "boat_ramp_water", "cruiser", people=[(MAN, 2.4, -3, 0, 60)], cam=(140, 18, 1.0), pose={"cradle": "hi"}, **{"with": {"run": "tyres"}})
    s("slipway", "slipway", "ship 60", people=[(MAN, 2, -12, 0, 60)], cam=(140, 20, 1.0), **{"with": {"berths": "1"}})
    s("slipway", "slipway_water", "ship 60", people=[(MAN, 2, -12, 0, 60)], cam=(40, 16, 1.0), pose={"cradle": "hi"}, **{"with": {"berths": "1"}})
    s("ship_lift", "ship_lift", "ship 60", people=[(MAN, 2, -12, 0, 60)], cam=(140, 20, 1.0))
    s("ship_lift", "ship_lift_empty", "ship 110", people=[(MAN, 2, -14, 0, 60)], cam=(140, 20, .8), on=False)
    s("floating_dock", "floating_dock", "ship 110", people=[(MAN, 2, -14, 0, 60)], cam=(155, 20, 1.0))
    s("floating_dock", "floating_dock_sunk", "ship 110", cam=(155, 20, 1.0), pose={"sink": "lo"})
    s("dry_dock", "dry_dock", "ship 110", people=[(MAN, 2, -14, 0, 60)], cam=(150, 28, 1.0))
    s("dry_dock", "dry_dock_flap", "ship 60", cam=(150, 28, 1.0), pose={"gate": "hi", "water": "hi"}, **{"with": {"gate": "flap"}})
    s("dry_dock", "dry_dock_leaves", "ship 60", cam=(150, 28, 1.0), on=False, pose={"water": -5.0}, **{"with": {"gate": "leaves", "walls": "plain", "crane": "one"}})
    s("ways_end", "ways_end", "ship 60", cam=(140, 14, 1.0))
    s("ways_side", "ways_side", "ship 60", cam=(-140, 14, 1.0))
    s("ways_side", "ways_side_mid", "ship 60", cam=(-140, 14, 1.0), pose={"launch": 14})
    s("airbags", "airbags", "ship 60", cam=(140, 10, 1.0))
    s("loadout", "loadout", "ship 60", cam=(140, 16, 1.0))
    s("loadout", "loadout_on", "ship 60", cam=(140, 16, 1.0), pose={"skid": "hi"}, **{"with": {"pull": "skids"}})
    return out


def page(width):
    return ""
