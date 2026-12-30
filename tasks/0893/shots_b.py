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
    return (d, s * (7.4 if "side" not in corner else 12.5) * away, eye), (L * (.36 if front else .52) if "side" not in corner else L * .38, 0, up - .5), lens, {"level": "near", "shape": .62, **opt}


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


def shots() -> dict:
    return {**curtain(), **cars()}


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
