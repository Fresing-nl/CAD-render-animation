"""Task 0624a – independent tests (written by an agent that did not write the code), from
``tasks/0624_prep/DESIGN.md`` §3–4, the brief (owner's answers Q1–Q8) and the numbers of EN ISO 14122-2 / -3 as the
module's docstring names them. Pure Python (no Blender): saw-tooth roofs, roof steel, mezzanines + stairs, floor
markings, the floor's wear map and 0623's crane runway reading the roof steel.

    ~/venv/bin/python -m pytest -q tests/test_workshop_0624_independent.py
"""

from __future__ import annotations

import copy
import json
import math

import pytest

from fresing_render.core import floor_wear as FW
from fresing_render.core import workshop as W
from fresing_render.core import workshop_marks as MK
from fresing_render.core import workshop_mezz as MZ
from fresing_render.core import workshop_runway as RW
from fresing_render.core import workshop_steel as ST

NEW_KINDS = ("steel", "deck", "deck_under", "handrail", "tread", "marking")
KIND_NAMES = tuple(k[0] if isinstance(k, tuple) else k for k in W.KINDS)


# --------------------------------------------------------------------------------------------------------- helpers

def hall(w=40.0, d=30.0, eaves=8.0, roof="flat", pitch=0.0):
    """One room, no doors (nothing in the way), corners at (0, 0) … (w, d)."""
    return W.rectangle(w, d, eaves, roof, pitch, doors=False)


def mezz(**kw):
    """A free-standing mezzanine in the middle of ``hall()``, turned along +x: front edge at y = 13, back at 17."""
    d = {"id": "m1", "x": 20.0, "y": 15.0, "length": 10.0, "depth": 4.0, "turn": 0.0, "deck": 3.0,
         "stairs": [{"edge": "front", "at": 0.0, "width": 1.0, "run": "out"}], "rails": "free",
         "deck_material": "", "steel_material": ""}
    d.update(kw)
    return d


def full_shop():
    """The example with everything new in it: a saw-tooth hall with trusses, a flat shop with rafters, a mezzanine in
    each, four markings."""
    ws = W.example()
    h, s = ws.room("hall"), ws.room("shop")
    h.roof, h.pitch, h.teeth, h.glazing, h.steel = "sawtooth", 22.0, 3, 72.0, "trusses"
    s.steel = "rafters"
    ws.mezzanines.append(MZ.along_wall(ws, "shop", "back", 5.0))
    ws.mezzanines.append(MZ.along_wall(ws, "hall", "front", 4.0, mid="m2"))
    ws.markings += [{"id": "mk1", "kind": "walkway", "points": [[2, 3], [20, 3], [20, 10]], "width": 1.2},
                    {"id": "mk2", "kind": "hatch", "points": [[5, 6], [9, 6], [9, 9], [5, 9]], "line": 0.1},
                    {"id": "mk3", "kind": "zone", "points": [[12, 12], [16, 12], [16, 15], [12, 15]]},
                    {"id": "mk4", "kind": "line", "points": [[1, 20], [24, 20]], "look": "marking_white"}]
    return ws


def faces(part, kind=None):
    for pts, _uv, k, _m in part.faces():
        if kind is None or k == kind:
            yield pts


def normal(pts):
    """The (unnormalised) Newell normal of a polygon."""
    n = [0.0, 0.0, 0.0]
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n[0] += (a[1] - b[1]) * (a[2] + b[2])
        n[1] += (a[2] - b[2]) * (a[0] + b[0])
        n[2] += (a[0] - b[0]) * (a[1] + b[1])
    return n


def area2(pts):
    """Signed area of a polygon seen from above."""
    return 0.5 * sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
                     for i in range(len(pts)))


def flat_face(pts, tol=1e-6):
    n = normal(pts)
    L = math.sqrt(sum(c * c for c in n))
    if L < 1e-12:
        return False
    n = [c / L for c in n]
    a = pts[0]
    return all(abs(sum(n[i] * (p[i] - a[i]) for i in range(3))) <= tol for p in pts)


def finite(part):
    return all(math.isfinite(c) for v in part.V for c in v) and all(math.isfinite(c) for v in part.UV for c in v)


def sig(part):
    return (tuple(part.N), tuple(tuple(round(c, 9) for c in v) for v in part.V),
            tuple(tuple(round(c, 9) for c in v) for v in part.UV), tuple(part.K), tuple(part.M))


def mz_codes(ws):
    return [p.code for p in W.check(ws) if p.where[0] == "mezzanine"]


def mk_codes(ws):
    return [p.code for p in W.check(ws) if p.where[0] == "marking"]


def built(ws, name, detail="full"):
    return W.parts(ws, detail)[name]


# ============================================================================================ stairs: EN ISO 14122-3

DECKS = (1.8, 2.0, 2.45, 3.0, 3.2, 3.99, 4.0, 4.01, 4.5, 5.5, 6.1, 7.3, 9.0, 10.5, 12.0)


@pytest.mark.parametrize("deck", DECKS)
@pytest.mark.parametrize("width", (0.8, 1.0, 1.6))
def test_stair_steps_follow_the_standard(deck, width):
    s = MZ.stair_steps(deck, width)
    n, h, g = s["risers"], s["rise"], s["going"]
    assert n * h == pytest.approx(deck)
    assert h <= 0.19 + 1e-9                                       # a riser at most 190 mm
    assert 0.21 - 1e-9 <= g <= 0.31 + 1e-9                         # going 210 … 310 mm
    assert 0.60 - 1e-9 <= 2 * h + g <= 0.66 + 1e-9                 # 600 ≤ G + 2R ≤ 660
    assert 20.0 <= s["angle"] <= 45.0 and s["angle"] == pytest.approx(math.degrees(math.atan2(h, g)))
    tr = s["treads"]
    assert len(tr) == n - 1                                       # the deck is the top step, the floor the last
    assert tr[0][0] == pytest.approx(0.0) and tr[-1][1] == pytest.approx(s["run"])
    for (a0, a1, za), (b0, b1, zb) in zip(tr, tr[1:]):
        assert b0 == pytest.approx(a1)                            # contiguous along the run
        assert za - zb == pytest.approx(h)                        # every riser the same
    assert tr[0][2] == pytest.approx(deck - h) and tr[-1][2] == pytest.approx(h)   # reaches the deck and the floor
    landings = [(i, t1 - t0) for i, (t0, t1, _z) in enumerate(tr) if t1 - t0 > g + 1e-9]
    if deck <= 4.0 + 1e-9:
        assert not landings                                       # one flight up to 4 m
    else:
        assert landings                                           # above it landings …
        for _i, L in landings:
            assert L >= max(0.8, width) - 1e-9                    # … at least 800 mm and as long as the stair is wide
        # … and no flight rises more than 3 m
        idx = [-1] + [i for i, _L in landings] + [n - 1]
        flights = [(b - a) * h for a, b in zip(idx, idx[1:])]
        assert max(flights) <= 3.0 + 1e-6, flights


def test_stair_width_from_the_standard():
    assert MZ.STAIR_WIDTH[0] >= 0.8                               # EN ISO 14122-3:2016: at least 800 mm
    assert MZ.RAIL[0] >= 1.1 and MZ.RAIL[2] >= 0.1                # guard rail ≥ 1.1 m, toe plate ≥ 100 mm
    assert 0.9 <= MZ.HAND <= 1.0                                  # a stair's handrail 900 … 1000 mm
    assert MZ.HEAD >= 2.1 and MZ.STAIR_HEAD >= 2.3


# ============================================================================================ mezzanine geometry

def _handrail_bars(part, top_z):
    """The handrail faces (x, y, z) that lie near the deck's guard-rail height (top rail)."""
    return [p for f in faces(part, "handrail") for p in f if top_z + 1.0 <= p[2] <= top_z + 1.12]


@pytest.mark.parametrize("deck", (2.6, 3.0, 4.6, 6.2))
@pytest.mark.parametrize("run", MZ.RUNS)
def test_mezzanine_is_sane(deck, run):
    ws = hall(eaves=12.0)
    d = mezz(deck=deck, stairs=[{"edge": "front", "at": 0.0, "width": 1.0, "run": run}])
    if run != "out":
        d["y"] = 22.0                                           # room in front for a stair along the edge
    ws.mezzanines.append(d)
    assert not [p for p in W.check(ws) if p.stops and p.where[0] == "mezzanine"], W.check(ws)
    for detail in ("simple", "full"):
        part = built(ws, "mezzanine m1", detail)
        assert finite(part)
        assert all(n >= 3 for n in part.N)
        bad = [f for f in faces(part) if not flat_face(f)]
        assert not bad, f"{len(bad)} faces not flat"
        (x0, y0, z0), (x1, y1, z1) = part.bounds()
        assert z0 == pytest.approx(0.0, abs=0.02)                 # columns and the stair stand on the floor
        assert 0.0 < x0 and x1 < 40.0 and 0.0 < y0 and y1 < 30.0  # inside the room
        decks = [f for f in faces(part, "deck")]
        assert decks and all(abs(p[2] - deck) < 1e-9 for f in decks for p in f)
        assert all(normal(f)[2] > 0 for f in decks)               # the walking side looks up
        unders = list(faces(part, "deck_under"))
        assert unders and all(normal(f)[2] < 0 for f in unders)
        kinds = set(part.K)
        assert kinds <= set(KIND_NAMES)
        if detail == "simple":
            assert "handrail" not in kinds                       # DESIGN §4: simple = deck + columns + stair
        else:
            assert z1 == pytest.approx(deck + MZ.RAIL[0], abs=0.01)   # the guard rail 1.1 m over the deck
        treads = [f for f in faces(part, "tread") if normal(f)[2] > 0 and abs(normal(f)[0]) + abs(normal(f)[1]) < 1e-9]
        tops = sorted({round(f[0][2], 6) for f in treads})
        s = MZ.stair_steps(deck, 1.0)
        assert tops[0] == pytest.approx(s["rise"], abs=1e-6)      # the lowest tread one riser over the floor
        assert tops[-1] == pytest.approx(deck if run != "out" else deck - s["rise"], abs=1e-6)


def test_guard_rail_posts_rails_and_gaps():
    ws = hall()
    ws.mezzanines.append(mezz(rails="all", stairs=[]))
    part = built(ws, "mezzanine m1")
    deck = 3.0
    # posts: handrail faces that rise more than 1 m
    posts = sorted({(round(sum(p[0] for p in f) / len(f), 2), round(sum(p[1] for p in f) / len(f), 2))
                    for f in faces(part, "handrail") if max(p[2] for p in f) - min(p[2] for p in f) > 1.0})
    front = sorted(x for x, y in posts if abs(y - 13.0) < 0.1)
    assert front and front[0] <= 15.1 and front[-1] >= 24.9
    assert max(b - a for a, b in zip(front, front[1:])) <= MZ.POST_STEP + 0.06
    # the bars along the front edge, as z intervals: clear gaps ≤ 500 mm from the deck up to the top rail
    bars = []
    for f in faces(part, "handrail"):
        xs = [p[0] for p in f]
        zs = [p[2] for p in f]
        if max(xs) - min(xs) > 1.0 and all(abs(p[1] - 13.0) < 0.1 for p in f):
            bars.append((min(zs), max(zs)))
    bars.sort()
    assert bars
    edge, gaps = deck, []
    for lo, hi in bars:
        if lo > edge:
            gaps.append(lo - edge)
        edge = max(edge, hi)
    assert edge >= deck + 1.1 - 1e-6
    assert gaps and max(gaps) <= MZ.RAIL_GAP + 1e-6
    assert any(lo <= deck + 1e-6 and hi >= deck + 0.1 - 1e-6 for lo, hi in bars)   # a toe plate ≥ 100 mm


def test_rails_free_leaves_out_the_edges_against_a_wall():
    ws = W.example()
    d = MZ.along_wall(ws, "shop", "back", 5.0)
    d["stairs"] = []
    ws.mezzanines.append(d)
    T = W._Topo(ws)
    P = MZ._Placed(T, MZ.Mezz(d))
    assert P.against["back"] and not P.against["front"]
    for rails, back_rail in (("free", False), ("all", True)):
        d["rails"] = rails
        part = built(ws, "mezzanine m1")
        (ba, bb), (ea, eb), _n = P.edge("back")
        bx0, by0, _ = P.p(ba, bb)
        bx1, by1, _ = P.p(ea, eb)
        L = math.hypot(bx1 - bx0, by1 - by0)
        on_back = [p for p in _handrail_bars(part, d["deck"])
                   if abs((p[0] - bx0) * (by1 - by0) - (p[1] - by0) * (bx1 - bx0)) / L < 0.1
                   and 0.3 < ((p[0] - bx0) * (bx1 - bx0) + (p[1] - by0) * (by1 - by0)) / L < L - 0.3]
        assert bool(on_back) == back_rail, rails
    d["rails"] = "none"
    assert "handrail" not in built(ws, "mezzanine m1").K           # no stairs, no rails: no handrail at all


def _landing_case(run):
    ws = hall()
    ws.mezzanines.append(mezz(stairs=[{"edge": "front", "at": 0.0, "width": 1.0, "run": run}]))
    return ws, built(ws, "mezzanine m1")


def _landing_x(part, deck):
    landing = [f for f in faces(part, "tread") if all(abs(p[2] - deck) < 1e-6 for p in f)]
    return min(p[0] for f in landing for p in f), max(p[0] for f in landing for p in f)


@pytest.mark.parametrize("run", ("left", "right"))
def test_a_landing_at_deck_height_has_a_guard_rail(run):
    """A stair along the edge arrives on a landing in front of the edge, at the deck's height (3 m up): its open side
    away from the deck needs a guard rail like the deck's (EN ISO 14122-3: a fall of more than 500 mm)."""
    ws, part = _landing_case(run)
    deck = 3.0
    # the landing: 1 m along the front edge (y = 13) round the stair's ``at`` = the edge's middle, x = 20 (the worker
    # corrected the tester's x = 15: ``mezz()`` stands at x = 20), y 12 … 13 in front of it; its outer side is y = 12
    lx = _landing_x(part, deck)
    assert lx == pytest.approx((19.5, 20.5), abs=1e-6)
    outer = [p for p in _handrail_bars(part, deck) if abs(p[1] - 12.0) < 0.1 and lx[0] - 0.05 <= p[0] <= lx[1] + 0.05]
    assert outer, "the landing's outer side (a 3 m drop) has no guard rail"


def _rail_spans(part, deck, y, tol=0.06):
    """The x intervals covered by top-rail faces along the line y (a rail bar has points only at its ends)."""
    out = []
    for f in faces(part, "handrail"):
        if all(abs(p[1] - y) < tol and deck + 1.0 <= p[2] <= deck + 1.12 for p in f):
            out.append((min(p[0] for p in f), max(p[0] for p in f)))
    return out


@pytest.mark.parametrize("run", ("left", "right"))
def test_the_deck_edge_beside_a_landing_is_not_left_open(run):
    """With a stair along the edge the deck's rail opens wider than the landing in front of it: no point of the
    deck's front edge may be without a rail AND without the landing in front of it (the stair runs down beside the
    edge from the landing, so the edge behind it needs its rail)."""
    ws, part = _landing_case(run)
    deck = 3.0
    spans = _rail_spans(part, deck, 13.0)
    lx = _landing_x(part, deck)
    open_ = []
    for i in range(1, 200):
        x = 20.0 - 5.0 + 10.0 * i / 200                    # the front edge: x 15 … 25 (corrected, as above)
        covered = any(a - 0.03 <= x <= b + 0.03 for a, b in spans) or lx[0] - 1e-6 <= x <= lx[1] + 1e-6
        if not covered:
            open_.append(round(x, 2))
    assert not open_, f"the deck's front edge is open over a {deck} m drop at x = {open_[:3]} … {open_[-3:]}"


def test_stair_outline_matches_the_built_stair():
    ws = hall()
    for run in MZ.RUNS:
        d = mezz(stairs=[{"edge": "right", "at": 0.5, "width": 1.2, "run": run}], y=20.0)
        ws.mezzanines[:] = [d]
        P = MZ._Placed(W._Topo(ws), MZ.Mezz(d))
        out = MZ.stair_outline(P, P.m.stairs[0])
        part = built(ws, "mezzanine m1")
        tread_pts = [p for f in faces(part, "tread") for p in f]
        xs, ys = [p[0] for p in out], [p[1] for p in out]
        # every tread lies inside the outline's box
        assert all(min(xs) - 0.02 <= p[0] <= max(xs) + 0.02 and min(ys) - 0.02 <= p[1] <= max(ys) + 0.02
                   for p in tread_pts), run
        # and the stair runs away from the deck for "out" (right edge at x = 25: all of it at x ≥ 25)
        if run == "out":
            assert min(xs) >= 25.0 - 1e-6 and max(xs) == pytest.approx(25.0 + MZ.stair_steps(3.0, 1.2)["run"])


def test_turned_and_ridge_following_mezzanines():
    ws = hall()
    for turn in (None, 0.0, 30.0, 90.0, -135.0):
        d = mezz(turn=turn, length=6.0, depth=4.0)
        ws.mezzanines[:] = [d]
        part = built(ws, "mezzanine m1")
        assert finite(part) and all(flat_face(f) for f in faces(part))
        deck = [p for f in faces(part, "deck") for p in f]
        a = sum(abs(area2(f)) for f in faces(part, "deck"))
        assert a == pytest.approx(24.0, rel=1e-6)                 # the deck's area whatever its turn
        assert sum(p[0] for p in deck) / len(deck) == pytest.approx(20.0)
    # turn None = along the room's ridge (the long side of a 40 x 30 room: x)
    d = mezz(turn=None)
    ws.mezzanines[:] = [d]
    P = MZ._Placed(W._Topo(ws), MZ.Mezz(d))
    assert abs(P.u[0]) == pytest.approx(1.0)


# ============================================================================================ mezzanine checks

def test_the_mezzanine_problems_are_said():
    ws = hall()
    ws.mezzanines.append(mezz())
    assert mz_codes(ws) == []
    ws.mezzanines[0] = mezz(x=60.0)
    assert "mezz_room" in mz_codes(ws)
    ws.mezzanines[0] = mezz(x=35.0 + 0.1)                         # its right edge at 40.1: in the wall
    assert "mezz_wall" in mz_codes(ws)
    ws.mezzanines[0] = mezz(deck=6.5)                             # 6.5 + 2.1 > 8
    assert "mezz_head" in mz_codes(ws)
    ws.mezzanines[0] = mezz(deck=2.0)                             # under 2.1 m under its beams
    assert "mezz_under" in mz_codes(ws)
    ws.mezzanines[0] = mezz(deck=5.8)                             # 2.2 m over the deck: a stair needs 2.3 m
    c = mz_codes(ws)
    assert "stair_head" in c and "mezz_head" not in c
    ws.mezzanines[0] = mezz(y=4.0)                                # its stair runs out through the front wall
    assert "stair_wall" in mz_codes(ws)
    ws.mezzanines[0] = mezz(stairs=[])
    p = [p for p in W.check(ws) if p.code == "no_stair"]
    assert p and not p[0].stops                                   # a remark only
    for p in W.check(ws):
        assert "{" not in p.sentence() and "nan" not in p.sentence().lower()


def test_head_room_under_trusses():
    ws = hall(30.0, 18.0, 8.0, "flat")
    ws.mezzanines.append(mezz(x=15.0, y=9.0, length=8.0, depth=4.0, deck=5.0))
    assert "mezz_head" not in mz_codes(ws)                        # 8.0 over a 5.0 m deck: 3 m
    ws.rooms[0].steel = "trusses"
    low = ST.ceiling(ws, "r1", 15.0, 9.0)
    assert low < 8.0 - 1.0
    assert ("mezz_head" in mz_codes(ws)) == (5.0 + MZ.HEAD > low)


def test_head_room_in_a_sawtooth_valley():
    """A mezzanine across a saw-tooth valley: corners and middle under the slopes, the valley (the roof's lowest line,
    at the eaves) between them. The head room over the deck is the least of it."""
    ws = W.rectangle(32.0, 24.0, 5.0, "sawtooth", 25.0, doors=False)
    ws.rooms[0].teeth = 3
    fr = W._Topo(ws).shapes[0].frame
    valley = fr.vmin + fr.tw                                       # y = 8
    d = mezz(x=16.0, y=valley + 1.5, length=8.0, depth=5.0, deck=3.2)
    ws.mezzanines.append(d)
    lowest = min(fr.under(d["y"] - 2.5 + 5.0 * i / 1000) for i in range(1001))
    assert lowest + 1e-6 < d["deck"] + MZ.HEAD                    # the case: too little head room in the valley
    assert ST.lowest(ws, "r1", d["y"] - 2.5, d["y"] + 2.5) == pytest.approx(lowest, abs=1e-6)
    assert "mezz_head" in mz_codes(ws), "the valley's 1.78 m of head room over the deck is not said"


def test_along_wall_fits_its_room():
    """``along_wall`` is what "Add mezzanine" puts down: in every kind of room it stands in the room with no problem
    that stops it (its deck lowered where the roof or steel leaves less room)."""
    for roof, pitch in (("flat", 0.0), ("pitched", 10.0), ("mono", 8.0), ("sawtooth", 25.0), ("open", 0.0)):
        for steel in ("none", "rafters", "trusses"):
            for eaves in (5.0, 7.0):
                ws = W.rectangle(30.0, 20.0, eaves, roof, pitch)
                ws.rooms[0].steel = steel
                for side in ("back", "front"):
                    d = MZ.along_wall(ws, "r1", side, 5.0)
                    assert MZ.DECK_RANGE[0] <= d["deck"] <= 3.2
                    ws.mezzanines[:] = [d]
                    stops = [p.code for p in W.check(ws) if p.stops and p.where[0] == "mezzanine"
                             and p.code not in ("mezz_under",)]
                    # (the worker:) a room too low for any mezzanine – 3.35 m under the trusses of a 20 m flat roof
                    # at 5 m eaves – cannot be fitted: there the head room must be SAID, not left out
                    room = ST.lowest(ws, "r1", -1e3, 1e3) if roof != "open" else 1e3
                    if room < MZ.DECK_RANGE[0] + max(MZ.HEAD, MZ.STAIR_HEAD) and d["deck"] == MZ.DECK_RANGE[0] \
                            and stops:
                        assert "mezz_head" in stops or "stair_head" in stops, (roof, steel, eaves, side, stops)
                        continue
                    assert not stops, (roof, steel, eaves, side, stops)


def test_a_stair_beyond_its_edge_is_said():
    """A stair whose ``at`` puts it past the end of its edge stands on the floor next to the deck, reaching nothing
    (it still lies in the room)."""
    ws = hall()
    ws.mezzanines.append(mezz(stairs=[{"edge": "front", "at": 8.0, "width": 1.0, "run": "out"}]))
    assert [p for p in W.check(ws) if p.where[0] == "mezzanine" and p.stops], \
        "a stair 3 m past the end of a 10 m edge is not said"


def test_crane_over_a_mezzanine_is_said():
    ws = hall(30.0, 18.0, 8.0, "flat")
    ws.rooms[0].columns = "walls"
    ws.cranes.append(RW.new_entry(ws, "r1", capacity_t=5))
    p = [p for p in RW.plan(ws) if p.made]
    assert p
    xs, ys = [a[0] for a in p[0].area], [a[1] for a in p[0].area]
    d = mezz(x=(min(xs) + max(xs)) / 2, y=(min(ys) + max(ys)) / 2 + 3.0, length=6.0, depth=4.0, deck=5.0,
             stairs=[{"edge": "back", "at": 0.0, "width": 1.0, "run": "left"}])
    ws.mezzanines.append(d)
    assert "mezz_runway" in mz_codes(ws)
    d["rails"] = "none"                                          # its top at 5.0: under the hook with room to spare
    assert "mezz_runway" not in mz_codes(ws)
    d["rails"], d["deck"] = "free", 3.0
    assert "mezz_runway" not in mz_codes(ws)


def test_the_runway_reads_the_roof_steel():
    ws = hall(30.0, 18.0, 8.0, "flat")
    ws.rooms[0].columns = "walls"
    ws.cranes.append(RW.new_entry(ws, "r1", capacity_t=5))
    plain = RW.plan(ws)[0].rail_fit
    ws.rooms[0].steel = "trusses"
    under = RW.plan(ws)[0].rail_fit
    drop = 8.0 - ST.lowest(ws, "r1", 0.0, 18.0)
    assert drop > 1.0
    assert plain - under == pytest.approx(drop, abs=0.02)


# ============================================================================================ roof steel

ROOFS = (("flat", 0.0), ("pitched", 12.0), ("mono", 8.0), ("sawtooth", 25.0))


@pytest.mark.parametrize("roof,pitch", ROOFS)
@pytest.mark.parametrize("steel", ("rafters", "trusses"))
def test_nothing_of_the_steel_hangs_below_the_ceiling(roof, pitch, steel):
    ws = W.rectangle(30.0, 24.0, 8.0, roof, pitch, doors=False)
    ws.rooms[0].steel = steel
    sh = W._Topo(ws).shapes[0]
    fr = sh.frame
    part = built(ws, "steel r1")
    assert finite(part) and all(flat_face(f) for f in faces(part)) and set(part.K) == {"steel"}
    worst = 0.0
    for f in faces(part):
        for x, y, z in f:
            v = x * fr.vx + y * fr.vy
            c = ST.ceiling(ws, "r1", x, y)
            worst = max(worst, c - z)
            assert z <= fr.under(v) + 0.02                         # under the roof
    assert worst <= 0.02, f"steel {worst:.3f} m below the ceiling"
    # lowest over the room = the least ceiling across it, the breaks included
    vs = [fr.vmin + (fr.vmax - fr.vmin) * i / 2000 for i in range(2001)]
    least = min(ST.ceiling(ws, "r1", v * fr.vx, v * fr.vy) for v in vs[5:-5])
    assert ST.lowest(ws, "r1", vs[5], vs[-6]) == pytest.approx(least, abs=0.01)
    if steel == "trusses":                                        # a level bottom chord: one ceiling all across
        assert ST.ceiling(ws, "r1", 15.0, 3.0) == pytest.approx(ST.ceiling(ws, "r1", 15.0, 12.0))
    # the lamps hang under the steel
    ws.rooms[0].lamps = "highbay"
    lamps = built(ws, "lamps r1")
    for x, y, z in (p for f in faces(lamps) for p in f):
        if z < ws.rooms[0].eaves - 0.5 and z > 1.0:
            pass
    low = [min(p[2] for p in f) for f in faces(lamps)]
    assert min(low) < ST.lowest(ws, "r1", vs[5], vs[-6])


def test_no_steel_is_the_roof_itself():
    for roof, pitch in ROOFS:
        ws = W.rectangle(30.0, 24.0, 8.0, roof, pitch, doors=False)
        fr = W._Topo(ws).shapes[0].frame
        assert "steel r1" not in W.part_names(ws)
        for y in (2.0, 7.3, 12.0, 19.9):
            assert ST.ceiling(ws, "r1", 15.0, y) == pytest.approx(fr.under_at(15.0, y))
    ws = W.rectangle(30.0, 24.0, 8.0, "sawtooth", 25.0, doors=False)
    fr = W._Topo(ws).shapes[0].frame
    assert ST.lowest(ws, "r1", fr.vmin + 1.0, fr.vmin + fr.tw + 1.0) == pytest.approx(fr.base)   # the valley


def test_steel_only_in_full_detail_and_never_over_the_glass():
    ws = W.rectangle(32.0, 24.0, 7.0, "sawtooth", 25.0, doors=False)
    ws.rooms[0].teeth, ws.rooms[0].steel = 3, "rafters"
    assert "steel r1" in W.part_names(ws, "full") and "steel r1" not in W.part_names(ws, "simple")   # Q8
    fr = W._Topo(ws).shapes[0].frame
    part = built(ws, "steel r1")
    # purlins: long members along the room (u); none under a glazed face
    for f in faces(part):
        us = [p[0] * fr.ux + p[1] * fr.uy for p in f]
        if max(us) - min(us) > 20.0:
            v = sum(p[0] * fr.vx + p[1] * fr.vy for p in f) / len(f)
            _a, s = fr.tooth(v)
            assert s <= fr.tw - fr.gw + 0.15, f"a purlin under the glass at v = {v:.2f}"


@pytest.mark.parametrize("w,d,roof,want", [
    (30.0, 18.0, "flat", "trusses"), (30.0, 12.0, "flat", "none"), (16.0, 40.0, "flat", "trusses"),
    (30.0, 18.0, "pitched", "rafters"), (30.0, 18.0, "mono", "rafters"), (30.0, 18.0, "sawtooth", "rafters"),
    (30.0, 18.0, "open", "none")])
def test_what_a_new_room_starts_with(w, d, roof, want):
    ws = W.rectangle(w, d, 8.0, roof, 10.0 if roof != "sawtooth" else 25.0)
    assert ST.default_steel(ws, "r1") == want                     # Q2
    assert ws.rooms[0].steel == "none"                            # never put on a room that exists


def test_trusses_too_low_are_said():
    ws = W.rectangle(30.0, 18.0, 3.5, "flat", 0.0)
    ws.rooms[0].steel = "trusses"
    p = [p for p in W.check(ws) if p.code == "steel_low"]
    assert p and p[0].where == ("room", "r1")
    ws.rooms[0].steel = "rafters"
    assert not [p for p in W.check(ws) if p.code == "steel_low"]


# ============================================================================================ saw-tooth roof

@pytest.mark.parametrize("flip", (False, True))
@pytest.mark.parametrize("glazing", (60.0, 70.0, 85.0))
def test_sawtooth_glass_angle_and_side(flip, glazing):
    ws = W.rectangle(32.0, 24.0, 7.0, "sawtooth", 25.0, doors=False)
    r = ws.rooms[0]
    r.teeth, r.glazing, r.saw_flip = 3, glazing, flip
    fr = W._Topo(ws).shapes[0].frame
    roof = built(ws, "roof r1")
    glass = [f for f in faces(roof, "roof_light")]
    assert glass
    for f in glass:
        n = normal(f)
        L = math.sqrt(sum(c * c for c in n))
        assert math.degrees(math.acos(abs(n[2]) / L)) == pytest.approx(glazing, abs=0.05)
        if n[2] > 0:                                              # the outside face: it looks +v, or -v when flipped
            side = n[0] * fr.vx + n[1] * fr.vy
            assert (side < 0) == flip
    # the saw-tooth glass is clear (Q1): its own surface kind, not the roof sheets'
    assert "roof" in roof.K or "roof_sheet" in roof.K or len(set(roof.K)) > 1


def test_sawtooth_teeth_count_and_heights():
    for teeth, want in ((0, 3), (1, 1), (5, 5)):
        ws = W.rectangle(32.0, 24.0, 7.0, "sawtooth", 25.0, doors=False)
        ws.rooms[0].teeth = teeth
        fr = W._Topo(ws).shapes[0].frame
        assert fr.teeth == want
        assert fr.tw * fr.teeth == pytest.approx(fr.vmax - fr.vmin)
        assert (fr.tw - fr.gw) * fr.tp == pytest.approx(fr.gw * fr.tg)     # the slope and the glass meet at the peak
        assert fr.under(fr.vmin + 0.001) == pytest.approx(fr.base, abs=0.01)


# ============================================================================================ markings

def test_marking_ids_and_mezzanine_ids():
    ws = W.example()
    assert MK.new_id(ws) == "mk1" and MZ.new_id(ws) == "m1"
    ws.markings += [{"id": "mk1"}, {"id": "mk3"}, "junk"]
    ws.mezzanines += [{"id": "m1"}, {"id": "m2"}, None]
    assert MK.new_id(ws) == "mk2" and MZ.new_id(ws) == "m3"
    ws.markings, ws.mezzanines = "junk", None
    assert MK.new_id(ws) == "mk1" and MZ.new_id(ws) == "m1"


@pytest.mark.parametrize("d", [
    {"kind": "line", "points": [[2, 2], [10, 2], [10, 8]], "line": 0.1},
    {"kind": "walkway", "points": [[2, 2], [20, 2], [20, 10]], "width": 1.2},
    {"kind": "walkway", "points": [[2, 2], [10, 2], [10, 8], [2, 8]], "closed": True},
    {"kind": "zone", "points": [[2, 2], [8, 2], [8, 6], [2, 6]]},
    {"kind": "hatch", "points": [[2, 2], [10, 2], [10, 10], [6, 4], [2, 10]], "line": 0.1},
    {"kind": "hatch", "points": [[2, 2], [2, 10], [10, 10], [10, 2]]},              # clockwise
    {"kind": "line", "points": [[2, 2], [10, 2], [3, 3], [10, 4]], "line": 0.3},  # sharp bends
])
def test_markings_lie_flat_on_the_floor(d):
    ws = hall(30.0, 20.0)
    ws.markings.append(dict(d, id="mk1"))
    part = built(ws, "markings")
    assert finite(part) and set(part.K) == {"marking"}
    for f in faces(part):
        assert all(p[2] == pytest.approx(0.002) for p in f)       # 2 mm over the floor (z = 0)
        assert area2(f) > 1e-9                                    # facing up, no empty face
    assert "markings" in W.part_names(ws, "simple")
    assert mk_codes(ws) == []


def test_walkway_is_two_lines_width_apart():
    ws = hall(30.0, 20.0)
    ws.markings.append({"id": "mk1", "kind": "walkway", "points": [[2, 5], [22, 5]], "width": 1.5, "line": 0.1})
    part = built(ws, "markings")
    ys = sorted({round(p[1], 6) for f in faces(part) for p in f})
    assert ys == pytest.approx([5 - 0.75 - 0.1, 5 - 0.75, 5 + 0.75, 5 + 0.75 + 0.1])   # the lane 1.5 m clear
    assert sum(area2(f) for f in faces(part)) == pytest.approx(2 * 20.0 * 0.1)


def test_hatch_stays_in_its_area():
    ws = hall(30.0, 20.0)
    poly = [[2, 2], [10, 2], [10, 10], [6, 4], [2, 10]]
    ws.markings.append({"id": "mk1", "kind": "hatch", "points": poly, "line": 0.1})
    part = built(ws, "markings")
    inside_area = abs(area2([(x, y, 0) for x, y in poly]))
    total = sum(area2(f) for f in faces(part))
    assert 0.35 * inside_area < total < 0.7 * inside_area          # stripes as wide as their gaps, + the outline
    sh = [tuple(p) for p in poly]
    for f in faces(part):
        for x, y, _z in f:
            dist = min(W._seg_dist(x, y, *sh[i], *sh[(i + 1) % len(sh)]) for i in range(len(sh)))
            assert W._point_in(sh, x, y) or dist <= 0.1 + 1e-6


@pytest.mark.parametrize("points", ([[2, 2], [2, 2]], [[2, 2], [2, 2], [8, 2]], [[2, 2], [5, 2], [8, 2]]))
def test_a_marking_with_no_length_or_area_makes_no_empty_face(points):
    """Two points in one place (a double click) or a zone through three points on one line: no face without area
    (the Part's contract: every face flat and convex); if nothing can be drawn, a problem says so."""
    ws = hall(30.0, 20.0)
    kind = "zone" if len(points) == 3 and points[1] != points[0] else "line"
    ws.markings.append({"id": "mk1", "kind": kind, "points": points})
    part = W.parts(ws).get("markings")
    empty = [f for f in faces(part) if abs(area2(f)) < 1e-9] if part else []
    assert not empty or mk_codes(ws), f"{len(empty)} faces without area and no problem"
    assert not empty, f"{len(empty)} faces without area"


def test_marking_problems():
    ws = hall(30.0, 20.0)
    ws.markings.append({"id": "mk1", "kind": "zone", "points": [[2, 2], [8, 2]]})
    assert mk_codes(ws) == ["mark_points"]
    ws.markings[0] = {"id": "mk1", "kind": "line", "points": [[100, 100], [105, 100]]}
    p = [p for p in W.check(ws) if p.code == "mark_floor"]
    assert p and not p[0].stops
    assert "markings" in W.part_names(ws)                          # still drawn


# ============================================================================================ the floor's wear map

def test_walkways_are_people_lanes_and_other_markings_are_not():
    base_ws = W.example()
    base = FW.wear_map(base_ws)
    for d in ({"id": "mk1", "kind": "line", "points": [[2, 14], [20, 14]]},
              {"id": "mk1", "kind": "zone", "points": [[3, 12], [8, 12], [8, 16], [3, 16]]},
              {"id": "mk1", "kind": "hatch", "points": [[3, 12], [8, 12], [8, 16], [3, 16]]},
              {"id": "mk1", "kind": "walkway", "points": [[2, 14]]},                 # too few points: nothing
              {"id": "mk1", "kind": "walkway", "points": [[60, 60], [80, 60]]}):     # outside every room
        ws = W.example()
        ws.markings.append(d)
        m = FW.wear_map(ws)
        assert (m.px == base.px).all(), d
    ws = W.example()
    ws.markings.append({"id": "mk1", "kind": "walkway", "points": [[2, 19], [20, 19]], "width": 1.2})
    m = FW.wear_map(ws)
    for x in (5.0, 10.0, 15.0):
        assert m.at(x, 19.0)[0] > base.at(x, 19.0)[0] + 0.2       # traffic along its middle
        assert m.at(x, 19.0)[0] >= FW.WALKWAY - 0.05
    assert (m.px[..., 3] == base.px[..., 3]).all()                # people, no trucks: no tyre marks
    assert m.at(10.0, 16.0)[0] == pytest.approx(base.at(10.0, 16.0)[0], abs=1e-6)   # 3 m beside it: as before


# ============================================================================================ saved data

def test_round_trip_keeps_everything():
    ws = full_shop()
    ws.mezzanines[0]["lift"] = {"kind": "goods", "at": [1, 2]}         # unknown keys are kept (0618's rule)
    ws.mezzanines[0]["stairs"][0]["nosing"] = "yellow"
    ws.markings[0]["symbol"] = "arrow"
    ws.rooms[0].more["roof_fans"] = 3
    data = W.to_data(ws)
    text = json.dumps(data, allow_nan=False)
    back = W.from_data(json.loads(text))
    assert W.to_data(back) == json.loads(text)
    r = back.room("hall")
    assert (r.roof, r.teeth, r.glazing, r.saw_flip, r.steel) == ("sawtooth", 3, 72.0, False, "trusses")
    assert back.mezzanines[0]["lift"] == {"kind": "goods", "at": [1, 2]}
    assert back.mezzanines[0]["stairs"][0]["nosing"] == "yellow" and back.markings[0]["symbol"] == "arrow"
    a, b = W.parts(ws), W.parts(back)
    assert set(a) == set(b) and all(sig(a[n]) == sig(b[n]) for n in a)


def test_a_dict_without_the_new_keys_builds_as_before():
    ws = W.example()
    data = W.to_data(ws)
    for r in data["rooms"]:
        for k in ("teeth", "glazing", "saw_flip", "steel"):
            r.pop(k)
    for k in ("mezzanines", "markings"):
        data.pop(k)
    old = W.from_data(data)
    r = old.room("hall")
    assert (r.teeth, r.glazing, r.saw_flip, r.steel) == (0, 70.0, False, "none")
    assert old.mezzanines == [] and old.markings == []
    for detail in ("simple", "full"):
        a, b = W.parts(ws, detail), W.parts(old, detail)
        assert set(a) == set(b)
        assert not [n for n in a if n.startswith(("steel ", "mezzanine ", "markings"))]
        assert all(sig(a[n]) == sig(b[n]) for n in a)
        assert not [k for p in a.values() for k in p.K if k in NEW_KINDS]
    assert W.check(old) == W.check(ws)


def test_the_new_kinds_are_at_the_end():
    names = KIND_NAMES
    assert len(names) >= 28 and tuple(names[22:28]) == NEW_KINDS          # (task 0820a's come after them)
    assert W.ROOFS[4] == "sawtooth" and W.STEELS[:3] == ("none", "rafters", "trusses")


# ============================================================================================ changes never too few

def _edit(name):
    def room_teeth(ws):
        ws.room("hall").teeth = 4
        return {"room": "hall"}

    def room_glazing(ws):
        ws.room("hall").glazing = 80.0
        return {"room": "hall"}

    def room_flip(ws):
        ws.room("hall").saw_flip = True
        return {"room": "hall"}

    def room_steel(ws):
        ws.room("shop").steel = "trusses"
        return {"room": "shop"}

    def room_steel_off(ws):
        ws.room("hall").steel = "none"
        return {"room": "hall"}

    def room_roof(ws):
        ws.room("shop").roof = "sawtooth"
        ws.room("shop").pitch = 20.0
        return {"room": "shop"}

    def room_eaves(ws):
        ws.room("shop").eaves = 7.5
        return {"room": "shop"}

    def node(ws):
        ws.move_node("D", 41.0, 23.0)
        return {"node": "D"}

    def node_shared(ws):
        ws.move_node("E", 27.5, 22.0)
        return {"node": "E"}

    def wall(ws):
        ws.wall("wBE").thickness = 0.45
        return {"wall": "wBE"}

    def mz_deck(ws):
        MZ.entry(ws, "m1")["deck"] = 2.9
        return {"mezzanine": "m1"}

    def mz_move(ws):
        MZ.entry(ws, "m1")["x"] = 10.0                           # into the other room (its ridge, its walls)
        return {"mezzanine": "m1"}

    def mz_stair(ws):
        MZ.entry(ws, "m1")["stairs"].append({"edge": "right", "at": 0.0, "width": 1.2, "run": "left"})
        return {"mezzanine": "m1"}

    def mz_rails(ws):
        MZ.entry(ws, "m2")["rails"] = "all"
        return {"mezzanine": "m2"}

    def mz_remove(ws):
        ws.mezzanines.remove(MZ.entry(ws, "m2"))
        return {"mezzanine": "m2"}

    def mz_add(ws):
        ws.mezzanines.append(MZ.along_wall(ws, "shop", "front", 4.0, mid="m3"))
        return {"mezzanine": "m3"}

    def mk_width(ws):
        ws.markings[0]["width"] = 2.0
        return {"marking": "mk1"}

    def mk_points(ws):
        ws.markings[1]["points"] = [[5, 6], [12, 6], [12, 12], [5, 12]]
        return {"marking": "mk2"}

    def mk_remove_all(ws):
        ws.markings[:] = []
        return {"marking": "mk1"}

    def opening(ws):
        ws.opening("o1").width = 3.0
        return {"opening": "o1"}
    return locals()[name]


CHANGES = ("room_teeth", "room_glazing", "room_flip", "room_steel", "room_steel_off", "room_roof", "room_eaves", "node",
           "node_shared", "wall", "mz_deck", "mz_move", "mz_stair", "mz_rails", "mz_remove", "mz_add", "mk_width",
           "mk_points", "mk_remove_all", "opening")


@pytest.mark.parametrize("detail", ("full", "simple"))
@pytest.mark.parametrize("what", CHANGES)
def test_changes_never_names_too_few(what, detail):
    ws = full_shop()
    before = {n: sig(p) for n, p in W.parts(ws, detail).items()}
    was = W.topology(ws)
    kw = _edit(what)(ws)
    named = W.changes(ws, detail=detail, was=was, **kw)
    fresh = W.parts(ws, detail)
    after = {n: sig(p) for n, p in fresh.items()}
    missed = sorted(n for n in after if n in before and after[n] != before[n] and n not in named)
    assert not missed, f"{what}: changed but not named: {missed}"
    rebuilt = W.parts(ws, detail, only=named)
    assert all(sig(rebuilt[n]) == after[n] for n in rebuilt)
    assert named <= set(after)


# ============================================================================================ junk never crashes

JUNK = ("x", None, math.nan, math.inf, -math.inf, 1e300, -1e300, -5.0, 0.0, [], {}, True, 10 ** 30, [1, 2], "", -0.0)


def _never_crashes(ws, mezzanine=None, marking=None, broken_ok=False):
    for detail in ("full", "simple"):
        probs: list = []
        P = W.parts(ws, detail, problems=probs)
        assert not [p for p in probs if p.code == "build"], [p.text for p in probs]
        for p in P.values():
            assert finite(p), p.name
        W.changes(ws, detail=detail, mezzanine=mezzanine, marking=marking)
    probs = W.check(ws)
    if not broken_ok:
        assert not [p for p in probs if p.code == "broken"]
    for p in probs:
        s = p.sentence()
        assert "nan" not in s.lower() and "inf" not in s.lower() and "{" not in s, s
    FW.wear_map(ws)
    if isinstance(ws.mezzanines, list) and isinstance(ws.markings, list):   # to_data of a non-list: 0618's, as cranes
        json.dumps(W.to_data(ws))
    return probs


def test_junk_in_a_mezzanine_never_crashes():
    base = MZ.along_wall(W.example(), "shop", "back", 5.0)
    failed = []
    for k in list(MZ.KEYS) + ["id"]:
        for j in JUNK:
            ws = W.example()
            d = copy.deepcopy(base)
            d[k] = j
            ws.mezzanines.append(d)
            try:
                _never_crashes(ws, mezzanine="m1")
            except Exception as e:                               # noqa: BLE001 – collect them all
                failed.append((k, repr(j), type(e).__name__, str(e)[:60]))
    for st in ({"edge": "front", "at": math.nan}, {"edge": "front", "width": "x"}, {"edge": "front", "at": 1e300},
               {"edge": "front", "width": math.inf}, None, "x", {"edge": "up"}, {"edge": "front", "run": 5},
               {"edge": ["front"]}, {"edge": "front", "at": 1e6}, {}, {"edge": "left", "width": -3, "run": "right"},
               {"edge": "back", "at": [], "width": {}}):
        ws = W.example()
        d = copy.deepcopy(base)
        d["stairs"] = [st]
        ws.mezzanines.append(d)
        try:
            _never_crashes(ws, mezzanine="m1")
        except Exception as e:                                   # noqa: BLE001
            failed.append(("stairs", repr(st), type(e).__name__, str(e)[:60]))
    for whole in ("junk", None, 5, [None, "x", 3, [], {}], [{"id": "m1"}], [{"id": "m1", "stairs": None}]):
        ws = W.example()
        ws.mezzanines = whole if not isinstance(whole, list) else list(whole)
        try:
            _never_crashes(ws, mezzanine="m1")
        except Exception as e:                                   # noqa: BLE001
            failed.append(("mezzanines", repr(whole), type(e).__name__, str(e)[:60]))
    assert not failed, failed


def test_junk_in_a_marking_never_crashes():
    base = {"id": "mk1", "kind": "walkway", "points": [[2, 3], [20, 3], [20, 10]], "width": 1.2, "line": 0.1,
            "closed": False, "look": "marking_yellow"}
    failed = []
    for k in list(MK.KEYS) + ["id"]:
        for j in JUNK:
            ws = W.example()
            ws.markings.append(dict(base, **{k: j}))
            try:
                _never_crashes(ws, marking="mk1")
            except Exception as e:                               # noqa: BLE001
                failed.append((k, repr(j), type(e).__name__, str(e)[:60]))
    for pts in ([[1, 2, 3], [4, 5]], [[math.nan, 1], [2, 2], [3, 3]], [["a", 1], [2, 2], [5, 5]], [[1e6, 1e6], [-1e6, 1]],
                [None, None, None], "abc", [[0, 0]] * 50):
        for kind in MK.KINDS:
            ws = W.example()
            ws.markings.append(dict(base, kind=kind, points=pts))
            try:
                _never_crashes(ws, marking="mk1")
            except Exception as e:                               # noqa: BLE001
                failed.append((kind, repr(pts)[:30], type(e).__name__, str(e)[:60]))
    for whole in ("junk", None, 5, [None, "x", 3, [], {}]):
        ws = W.example()
        ws.markings = whole if not isinstance(whole, list) else list(whole)
        try:
            _never_crashes(ws, marking="mk1")
        except Exception as e:                                   # noqa: BLE001
            failed.append(("markings", repr(whole), type(e).__name__, str(e)[:60]))
    assert not failed, failed


def test_junk_in_the_new_room_settings_never_crashes():
    failed = []
    for k in ("teeth", "glazing", "saw_flip", "steel"):
        for j in JUNK:
            if j is None or isinstance(j, (list, dict)):
                continue                                         # 0618's rule: only text / numbers in a field
            ws = W.rectangle(32.0, 24.0, 7.0, "sawtooth", 25.0)
            ws.rooms[0].steel = "trusses"
            setattr(ws.rooms[0], k, j)
            try:
                # a number in a choice ("steel": 5) gives 0618's "cannot be checked" – as "roof": 5 does on main
                _never_crashes(ws, broken_ok=k == "steel" and not isinstance(j, str))
                W.changes(ws, room="r1")
            except Exception as e:                               # noqa: BLE001
                failed.append((k, repr(j), type(e).__name__, str(e)[:60]))
    assert not failed, failed


@pytest.mark.parametrize("bad", [
    {"rooms": [{"teeth": 2.5}]}, {"rooms": [{"teeth": "x"}]}, {"rooms": [{"glazing": "x"}]},
    {"rooms": [{"saw_flip": "yes"}]}, {"rooms": [{"steel": 5}]}, {"mezzanines": "x"}, {"markings": {"a": 1}}])
def test_from_data_refuses_in_words(bad):
    data = W.to_data(W.rectangle(20.0, 12.0, 6.0, "sawtooth", 20.0))
    for k, v in bad.items():
        if k == "rooms":
            data["rooms"][0].update(v[0])
        else:
            data[k] = v
    with pytest.raises(W.WorkshopError) as e:
        W.from_data(data)
    assert str(e.value) and "Traceback" not in str(e.value)


# ============================================================================================ wrong values are said

def _mz_room():
    ws = hall()
    return ws


@pytest.mark.parametrize("change", [
    {"deck": -5.0}, {"deck": 40.0}, {"length": -3.0}, {"length": 0.0}, {"depth": 500.0},
    {"stairs": [{"edge": "front", "at": 0.0, "width": 0.3, "run": "out"}]}, {"rails": "glass"},
    {"stairs": "lots"}, {"id": 7}, {"id": None},
], ids=lambda c: json.dumps(c)[:40])
def test_a_wrong_mezzanine_value_is_said(change):
    """DESIGN §4: ``number`` – a value out of range: a safe value is used AND said; an entry that cannot be read at
    all is said too, never dropped without a word."""
    ws = _mz_room()
    d = mezz()
    d.update(change)
    ws.mezzanines.append(d)
    probs = [p for p in W.check(ws) if p.where[0] == "mezzanine" or p.code == "number"]
    assert probs, f"{change}: used as a safe value / left out without a word"


def test_two_mezzanines_with_one_id_are_said():
    ws = _mz_room()
    ws.mezzanines += [mezz(x=12.0, length=6.0), mezz(x=30.0, length=6.0)]
    shown = [n for n in W.part_names(ws) if n.startswith("mezzanine")]
    assert len(shown) == 2 or [p for p in W.check(ws) if p.where[0] == "mezzanine" and p.stops], \
        "one of two mezzanines called m1 vanishes without a word"


@pytest.mark.parametrize("change", [{"kind": "arrow"}, {"width": 0.05}, {"line": 2.0}, {"look": "marking_pink"},
                                    {"id": 5}], ids=lambda c: json.dumps(c))
def test_a_wrong_marking_value_is_said(change):
    ws = hall(30.0, 20.0)
    d = {"id": "mk1", "kind": "walkway", "points": [[2, 3], [20, 3]], "width": 1.2, "line": 0.1}
    d.update(change)
    ws.markings.append(d)
    probs = [p for p in W.check(ws) if p.where[0] == "marking" or p.code == "number"]
    assert probs, f"{change}: used as a safe value without a word"
    for p in probs:
        assert "None" not in p.sentence()


@pytest.mark.parametrize("setting,value", [("steel", "steel beams"), ("glazing", 20.0), ("glazing", 95.0),
                                           ("teeth", -2), ("teeth", 500)])
def test_a_wrong_sawtooth_or_steel_setting_is_said(setting, value):
    """As the roof angle is said ("a saw-tooth roof takes 10° to 35°"), so are the glass's angle (60–85°), the teeth
    and an unknown roof steel."""
    ws = W.rectangle(32.0, 24.0, 7.0, "sawtooth", 25.0)
    setattr(ws.rooms[0], setting, value)
    assert [p for p in W.check(ws) if p.where == ("room", "r1")], f"{setting} = {value!r} is used without a word"
