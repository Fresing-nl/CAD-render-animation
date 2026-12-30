"""Pictures of the closed bodies of task 0893b, for its page (by hand, not part of the app).

    ~/venv/bin/python tasks/0893/shots_b.py <out> [only=<text>,<text>] [part=0/2] [wide=960] [samples=20] [new]

A shot = ``shots_d.py``'s: (the truck's choices, where the camera stands, what it looks at, lens, {options}). ``whole`` = the whole truck from a corner.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shots_d as D

WHITE, BLUE, GREEN, SAND, RED = D.WHITE, D.BLUE, D.GREEN, D.SAND, D.RED


def whole(corner="rear left", L=7.3, lens=30, eye=1.9, away=1.0, up=1.35, **opt):
    """(at, to, lens, options) for the whole truck seen from that corner; places are the body's own."""
    s = 1 if "left" in corner else -1
    front = "front" in corner
    d = -5.2 * away if front else L + 6.0 * away
    if "side" in corner:
        d = L * .45
    return (d, s * (7.4 if "side" not in corner else 12.5) * away, eye), (L * (.36 if front else .52) if "side" not in corner else L * .38, 0, up - .5), lens, {"shape": .62, **opt}


def curtain():
    c = dict(body="curtain")
    out = {}
    for i, own in {"roof_shut": dict(body_roof="slides"), "roof_half": dict(body_roof="slides", body_roof_open=50, body_open="left"), "roof_front": dict(body_roof="slides", body_open="all"), "roof_both": dict(body_roof="slides", body_roof_to="both", body_open="all"),
                   "roof_lifts": dict(body_roof="lifts", body_roof_open=100, body_open="left"), "cover_shut": dict(body_roof="cover"), "cover_half": dict(body_roof="cover", body_roof_open=55), "cover_open": dict(body_roof="cover", body_open="all"),
                   "cover_rear": dict(body_roof="cover", body_open="all", body_roof_to="both"),
                   "slats": dict(body_rows=4, body_open="left", body_posts=2), "slide_posts": dict(body_open="left", body_post_kind="slide", body_cargo="pallets"), "half_side": dict(body_open="left", body_side_open=50, body_posts=3),
                   "wall": dict(body_rear="wall", body_places=[["door", {"wall": "rear"}], ["vent", {"wall": "front"}]])}.items():
        out["cu_" + i] = ({**c, **own}, *whole("rear left", eye=3.6 if "roof" in i or "cover" in i else 1.7, up=1.8, colour=BLUE))
    return out


def cars():
    c, out = dict(body="car_box", body_cargo="cars"), {}
    for i, own, eye in (("ramp", dict(body_open="rear"), 1.7), ("shut", {}, 1.7), ("three", dict(body_cars="3", body_open="rear"), 1.9), ("three_down", dict(body_cars="3", body_open="deck"), 2.6), ("lift", dict(body_way="lift", body_open="rear"), 1.7),
                        ("lift_road", dict(body_way="lift", body_open="rear", body_lift_at="road", body_cargo="none"), 1.7), ("lift_deck", dict(body_way="lift", body_decks="two", body_cars="2", body_open="rear", body_lift_at="deck", body_hold="nets"), 1.9)):
        out["cb_" + i] = ({**c, **own}, *whole("rear left", L=9 if "three" in i else 6, eye=eye, away=1.25 if own else 1, up=1.7, colour=GREEN))
    out["cb_side"] = ({**c, "body_open": "side"}, *whole("front right", L=6, eye=1.7, up=1.7, colour=GREEN))
    return out


def race():
    c, out = dict(body="race_team", body_cargo="cars", body_length=9.0), {}
    for i, own, eye, corner, away in (("shut", {}, 1.8, "rear right", 1.0), ("half", dict(body_open="half"), 1.8, "rear right", 1.2), ("set", dict(body_open="set"), 2.6, "rear right", 1.7), ("front", dict(body_open="set"), 2.2, "front right", 1.9),
                                      ("left", dict(body_open="set"), 2.2, "rear left", 1.25)):
        out["rt_" + i] = ({**c, **own}, *whole(corner, L=9, eye=eye, away=away, up=2.0, colour=RED))
    out["rt_shop"] = ({**c, "body_open": "set"}, (10.3, -.35, 3.0), (3, .5, 1.9), 20, {"shape": .62, "colour": RED})
    return out


def horses():
    c, out = dict(body="horse_box"), {}
    for i, own, eye, corner in (("rear", dict(body_open="all"), 1.8, "rear right"), ("side", dict(body_ramp_at="side", body_open="all"), 2.0, "front right"), ("shut", {}, 1.8, "rear left")):
        out["hb_" + i] = ({**c, **own}, *whole(corner, L=7, eye=eye, away=1.1, up=1.7, colour=SAND))
    return out


def food():
    c, out = dict(body="food_truck", body_open="all"), {}
    for i, own, corner in (("food", {}, "front right"), ("market", dict(body_kind="market"), "front right"), ("rear", dict(body_flaps="two", body_length=7.0), "rear right"), ("shut", dict(body_open="closed"), "front right")):
        out["ft_" + i] = ({**c, **own}, *whole(corner, L=5, eye=1.7, away=.85, up=1.5, colour=BLUE if i == "market" else RED))
    return out


def stage():
    c, out = dict(body="stage"), {}
    for i, own, corner in (("set", dict(body_open="set"), "front right"), ("other", dict(body_open="set", body_side="left", body_deep="one"), "rear left"), ("shut", {}, "rear right")):
        out["st_" + i] = ({**c, **own}, *whole(corner, L=8, eye=2.0, away=1.25 if own else 1, up=2.0, colour=WHITE if i != "shut" else BLUE))
    return out


def room():
    c, out = dict(body="mobile_room"), {}
    for i, own, corner in (("office", dict(body_open="set"), "front right"), ("slide", dict(body_open="set", body_use="clinic"), "rear left"), ("library", dict(body_open="set", body_use="library", body_awning="no"), "rear right"), ("shut", {}, "front right")):
        out["mr_" + i] = ({**c, **own}, *whole(corner, L=7.6, eye=1.9, away=1.1, up=1.7, colour=WHITE if i != "library" else GREEN))
    return out


def others():
    out, inside = {}, {"shape": .62}
    P, M, C, F = dict(body="parcel", body_cargo="parcels", body_rear="roller"), dict(body="money"), dict(body="catering", body_cargo="trolleys", body_rear="roller"), dict(body="reefer", body_open="rear")
    out["ot_parcel"] = ({**P, "body_open": "all"}, *whole("front right", L=5, eye=1.8, away=.9, up=1.6, colour=SAND))
    out["ot_parcel_in"] = ({**P, "body_open": "all"}, (8.6, .25, 2.6), (2, 0, 1.9), 20, {**inside, "colour": SAND})
    out["ot_money"] = ({**M, "body_open": "all"}, *whole("rear right", L=4.4, eye=1.7, away=.9, up=1.6, colour=GREEN))
    out["ot_money_shut"] = (M, *whole("front left", L=4.4, eye=1.7, away=.9, up=1.6, colour=GREEN))
    out["ot_catering"] = ({**C, "body_open": "all"}, *whole("front right", L=6, eye=2.0, away=1.25, up=2.6, colour=WHITE))
    out["ot_catering_down"] = ({**C, "body_open": "rear"}, *whole("rear left", L=6, eye=2.0, away=1.0, up=1.8, colour=WHITE))
    out["ot_two_rooms"] = ({**F, "body_rooms": "two"}, (11.5, .4, 2.7), (3, 0, 2.2), 24, {**inside, "colour": WHITE})
    out["ot_meat"] = ({**F, "body_meat": "yes"}, (9.0, .5, 1.9), (3, 0, 2.6), 24, {**inside, "colour": WHITE})
    out["ot_cages"] = (dict(body="box", body_open="rear", body_cargo="cages"), (12.0, .9, 2.6), (4, 0, 2.0), 26, {**inside, "colour": BLUE})
    return out


def bottles():
    c, out = dict(body="beverage", body_cargo="crates"), {}
    for i, own, corner in (("bays", dict(body_open="all"), "rear right"), ("some", dict(body_look="shutters", body_bays=5, body_bay_width="rear", body_bay1=100, body_bay2=60, body_bay3=20), "front right"), ("shut", dict(body_look="shutters", body_bays=3), "rear left")):
        out["bv_" + i] = ({**c, **own}, *whole(corner, L=7, eye=1.8, away=1.0, up=1.7, colour=BLUE))
    c = dict(body="livestock")
    for i, own, corner in (("ramp", dict(body_open="rear"), "rear right"), ("three", dict(body_decks=3, body_air="open"), "rear left"), ("front", dict(body_closed_front=2.0, body_air="lower"), "front right")):
        out["bv_live_" + i] = ({**c, **own}, *whole(corner, L=7.5, eye=1.8, away=1.0, up=1.7, colour=GREEN))
    return out


BASE = {"curtain": dict(cargo="none"), "car_box": dict(cargo="cars"), "race_team": dict(cargo="cars"), "beverage": dict(cargo="crates", look="shutters"), "parcel": dict(cargo="parcels"), "catering": dict(cargo="trolleys"), "reefer": dict(cargo="none")}
SEEN = {"reefer": ("rooms", "meat"), "box": ("cargo",)}      # of the older bodies only what is new
STATE = {"livestock": "rear", "reefer": "rear", "box": "rear"}
SIDE = {"curtain": "rear left", "beverage": "rear right", "horse_box": "rear right", "food_truck": "front right", "stage": "front right", "mobile_room": "front right", "parcel": "rear right", "money": "rear right", "race_team": "rear right", "catering": "front right"}
WITH = {("curtain", "roof_to"): dict(roof="slides"), ("curtain", "roof_open"): dict(roof="slides"), ("race_team", "awning_out"): dict(awning="yes"), ("race_team", "awning_walls"): dict(awning="yes"), ("car_box", "lift_at"): dict(way="lift"), ("beverage", "swing"): dict(look="swing"),
        ("mobile_room", "slide_out"): dict(slide="yes"), ("horse_box", "ramp_at"): {}}
KINDS = ("curtain", "beverage", "livestock", "car_box", "race_team", "horse_box", "food_truck", "stage", "mobile_room", "parcel", "money", "catering", "reefer", "box")
INNER = {"rooms", "meat", "cargo", "floor", "gates", "kick", "rings", "shelves", "shelf_deep", "edge", "hold", "middle", "winch", "partition"}


def every():
    """One small picture for every choice of every field, in the state that shows most: (body, field, choice) -> shot."""
    import bpy                                                               # noqa: F401  (first: the shapes need its mathutils)
    from fresing_render.core.vehicles import truck_frame as F
    out = {}
    for k in KINDS:
        m = F.module("body", k)
        last = STATE.get(k) or next(f for f in m.fields if f.id == "open").ids()[-1]
        for f in m.fields:
            if f.id == "places" or k in SEEN and f.id not in SEEN[k]:
                continue
            for x in (f.ids() if f.sort == "one" else sorted({f.lo, f.hi})):
                own = {**BASE.get(k, {}), "open": last, **WITH.get((k, f.id), {}), f.id: x}
                corner = "rear left" if f.id in INNER and k != "food_truck" else SIDE.get(k, "rear left")
                if (k, f.id, x) in (("beverage", "look", "swing"),):
                    own["swing"] = 100
                if k == "beverage" and f.id[:3] == "bay" and f.id[3:].isdigit():
                    own.update(bays=6, length=9.0, open="closed")
                if (k, f.id) == ("catering", "cargo"):
                    own.update(open="rear", rear="roller")
                if (k, f.id, x) == ("catering", "height", 2.6):
                    x = own["height"] = 2.5                                  # (2.60 on this truck is over 4.00 m: refused)
                if x == "left" and f.id in ("side", "hatch") or f.id in ("slide", "slide_out") and k == "mobile_room":
                    corner = corner.replace("right", "left") if "right" in corner else corner
                L = m.length[3]
                shot = whole(corner, L=L, eye=3.2 if "roof" in f.id else 1.9, away=1.25 if k in ("stage", "race_team", "car_box", "catering") else 1.0, up=2.4 if k == "catering" else 1.7, colour=BLUE)
                if f.id in INNER and k in ("reefer", "box", "parcel", "livestock", "horse_box", "beverage", "catering"):
                    shot = (L + 4.6, .5, 2.6), (L * .45, 0, 1.9), 24, {"shape": .62, "colour": BLUE}
                if (k, f.id) == ("reefer", "meat"):
                    shot = (L + 2.2, .5, 2.0), (L * .45, 0, 2.6), 24, shot[3]
                out[f"o_{k}__{f.id}__{x:g}" if f.sort != "one" else f"o_{k}__{f.id}__{x}"] = (dict(body=k, **{"body_" + n: q for n, q in own.items()}), *shot)
    return out


def within():
    """Seen from inside, the lamps on: (what stands at the rear wall is behind the camera)."""
    out, opt = {}, {"shape": .62, "colour": WHITE, "brighter": 1.5}
    dim = {**opt, "brighter": 5.0}
    for i in ("office", "clinic", "library"):
        out["in_" + i] = (dict(body="mobile_room", body_open="set", body_use=i, body_slide="yes", body_length=7.6), (7.35, -.35, 2.05), (2.0, .25, 1.10), 17, dim)
    out["in_food"] = (dict(body="food_truck", body_open="all", body_length=4.8), (4.55, -.1, 2.0), (1.2, .25, 1.0), 16, opt)
    out["in_horse"] = (dict(body="horse_box", body_open="all", body_length=7.0), (9.4, -.5, 2.3), (4.0, .1, 1.1), 26, opt)
    out["in_tack"] = (dict(body="horse_box", body_open="all", body_length=7.0), (.40, -.55, 2.35), (1.9, .75, 1.75), 17, {**opt, "brighter": 5.0})
    out["in_catering"] = (dict(body="catering", body_open="rear", body_cargo="trolleys"), (8.0, -.1, 2.3), (4.0, .0, 1.6), 20, opt)
    out["in_race"] = (dict(body="race_team", body_open="set", body_length=9.0), (8.4, .4, 2.1), (4.0, -.3, 1.1), 17, opt)
    out["in_money"] = (dict(body="money", body_open="all", body_length=4.8), (4.55, .0, 1.75), (1.5, 0, 1.0), 16, {**dim, "brighter": 6.0})
    out["in_tyres"] = (dict(body="race_team", body_open="set", body_length=9.0), (8.0, .5, 1.6), (5.5, -.9, .6), 26, opt)
    return out


def shots() -> dict:
    if "every" in sys.argv:
        return every()
    return {**curtain(), **cars(), **race(), **horses(), **food(), **stage(), **room(), **others(), **bottles(), **within()}


def main():
    A = dict(a.split("=", 1) if "=" in a else (a, "1") for a in sys.argv[2:])
    S = shots()
    names = [i for i in S if not A.get("only") or any(t in i for t in A["only"].split(","))]
    if "new" in A:
        names = [i for i in names if not os.path.exists(os.path.join(sys.argv[1], i + ".jpg"))]
    k, n = (int(q) for q in A.get("part", "0/1").split("/"))
    D.shoot({i: S[i] for i in names[k::n]}, sys.argv[1], int(A.get("wide", 960)), int(A.get("samples", 20)))


if __name__ == "__main__":
    main()
