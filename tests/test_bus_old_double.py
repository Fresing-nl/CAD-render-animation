"""The double-deckers and the two buses of thirty years ago (task 0888d): stairs up through the upper floor, sliding tops, rivets and ribs, the roof's edge at both ends, the worn paint, and
their glass where it is on real ones."""
import importlib.util
import os
from functools import lru_cache

import bpy  # noqa: F401  (first: it brings mathutils)
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import bus_frame as F, bus_kit as K, kit, modular, paint

TYPES = ("double_coach", "double_city", "old_city", "old_coach")


def lay(t, **more):
    return F.FRAME.layout(V.new("bus", design="bus_" + t, **more))


@lru_cache(None)
def _shape(key, level):
    return modular.model_of(_PIECE[key], level, False, F.BUDGET)


_PIECE: dict = {}


def shape(p, level="near"):
    """The piece in its own place, drawn once for all tests of this file."""
    _PIECE.setdefault(p.key, p)
    return _shape(p.key, level)


def pieces(L, kinds, level="near"):
    for p in L.pieces():
        if p.kind in kinds:
            yield p, modular.placed(shape(p, level), p)


def points(L, kinds, *names, level="near"):
    got = [q.V for _, m in pieces(L, kinds, level) for q in m.parts if q.name in names]
    return np.concatenate(got) if got else np.zeros((0, 3))


@pytest.mark.parametrize("t", TYPES)
@pytest.mark.parametrize("level", ("close", "near", "light"))
def test_the_ends_meet_the_roof_at_every_level(t, level):
    """The skin of front and rear lies on the roof's line where they meet it, also below the painted edge: the corner glass once stood 5 cm inside it, and at the light level the edge 17 cm above."""
    L = lay(t)
    v = L.level
    top = v.roof + v.fairing
    line = K.resample(np.pad(K.shoulder(1.275, top, n=200, inner=0.0), ((0, 0), (0, 1))), 2000, False)[:, :2]
    for _, m in pieces(L, ("front", "rear"), level):
        ends = np.concatenate([p.V for p in m.parts if not p.name.endswith(("LAMP", "HOLDER"))])
        assert ends[:, 2].max() < top + .012, (t, level, ends[:, 2].max())
    for p, _ in pieces(L, ("front", "rear"), level):                                           # in the piece's own place: the joint is at x = 0
        m = shape(p, level)
        P = np.concatenate([q.V for q in m.parts if not q.name.endswith("BACK")])
        P = P[(np.abs(P[:, 0]) < .006) & (P[:, 2] > top - .34) & (np.abs(P[:, 1]) > 1.05)]
        out = np.array([np.abs(P[:, 1]).max()]) if len(P) else np.array([1.275])
        assert out.max() < 1.279
        d = np.linalg.norm(np.stack([np.abs(P[:, 1]), P[:, 2]], 1)[:, None] - line[None], axis=2).min(1)
        up = np.unique(np.round(P[:, 2] / .06)[d < .012])
        if level != "light":                                                                    # at each height the skin itself is there, on the line
            assert len(up) >= 4, (t, level, p.kind, up)


@pytest.mark.parametrize("t", TYPES)
def test_no_step_where_an_end_meets_the_side(t):
    """Cut at the joint, the skin of front and rear lies on the bus's outline all the way from the window band round the roof's edge: a corner once stood 7 mm in and 59 mm out where the other test did not look."""
    L = lay(t)
    top = L.level.roof + L.level.fairing
    c = np.array([.775, top - .70])
    line = K.shoulder(1.275, top, n=400, inner=0.0)
    turn = np.arctan2(line[:, 1] - c[1], line[:, 0] - c[0])
    order, far = np.argsort(turn), np.hypot(*(line - c).T)
    for p, _ in pieces(L, ("front", "rear"), "close"):
        cut = []
        for q in shape(p, "close").parts:
            if q.name.endswith("BACK") or q.mat not in ("body", "frit", "gloss"):
                continue
            for i, j in ((0, 1), (1, 2), (2, 0)):
                A, B = q.V[q.T[:, i]], q.V[q.T[:, j]]
                a, b = A[:, 0] - .0005 * (1 if p.kind == "front" else -1), B[:, 0] - .0005 * (1 if p.kind == "front" else -1)
                k = a * b < 0
                cut.append(A[k] + (B[k] - A[k]) * (a[k] / (a[k] - b[k]))[:, None])
        P = np.concatenate(cut)
        at = np.arctan2(P[:, 2] - c[1], np.abs(P[:, 1]) - c[0])
        off = np.hypot(np.abs(P[:, 1]) - c[0], P[:, 2] - c[1]) - np.interp(at, turn[order], far[order])
        for a in np.arange(turn.min(), 1.3, .1):
            here = off[(at >= a) & (at < a + .1)]
            assert len(here) and abs(here.max()) < .005, (t, p.kind, round(float(a), 2), here.max() if len(here) else None)


@pytest.mark.parametrize("t", ("double_coach", "double_city"))
def test_the_stairs_lead_up(t):
    """From the lower floor to the upper one, no step higher than 30 cm, behind a window."""
    L = lay(t)
    S = points(L, ("inside",), "STAIR", level="close")
    upper = L.level.upper
    assert len(S) and S[:, 2].min() < L.level.floor + .45 and S[:, 2].max() > upper - .45, (S.min(0), S.max(0), upper)
    z = np.unique(np.round(S[:, 2], 2))
    assert np.diff(z).max() < .30
    G = points(L, ("side",), "SIDE GLASS")
    beside = G[(G[:, 0] > S[:, 0].min() - .2) & (G[:, 0] < S[:, 0].max() + .2) & (G[:, 1] * S[:, 1].mean() > 0)]
    assert len(beside)
    seats = [p for p in L.pieces() if p.kind == "seat"]
    high = [p for p in seats if p.at[2] > upper - .1] if hasattr(seats[0], "at") else seats
    assert len(high) > len(seats) / 3


def test_the_windows_of_the_old_city_bus_slide_and_its_sides_are_riveted():
    L = lay("old_city")
    frame = points(L, ("side",), "WINDOW FRAME")
    glass = points(L, ("side",), "SIDE GLASS")
    bar = frame[(frame[:, 2] > glass[:, 2].min() + .3) & (frame[:, 2] < glass[:, 2].max() - .1)]
    assert len(bar) > 50                                                                        # the bar under the sliding panes
    assert len(points(L, ("side",), "RIVET", level="close")) > 500 and not len(points(L, ("side",), "SIDE RIB", level="close"))
    C = lay("old_coach")
    assert len(points(C, ("side",), "SIDE RIB")) > 100


@pytest.mark.parametrize("t", TYPES)
def test_plate_and_sign_read_the_right_way_where_traffic_keeps_left(t):
    """The whole bus is mirrored for it, its letters are not."""
    for way in ("right", "left"):
        L = lay(t, traffic=way)
        front = next(m for p, m in pieces(L, ("front",)))
        q = next(p for p in front.parts if p.name == "NUMBER PLATE")
        y, u = q.V[:, 1], q.uv[:, 0]
        assert np.corrcoef(y, u)[0, 1] > .99, (t, way)                                          # from the front, the left of the plate is the bus's right side (−y)


def test_an_old_bus_wears_its_years():
    for t, colour in (("old_city", "RAL 2004"), ("old_coach", "RAL 9001")):
        sp = V.new("bus", design="bus_" + t)
        assert sp["paint"] == {"scheme": "one", "c1": colour, "wear": "worn"} and sp["dirt"] == .40
        got = [paint.random_paint(i, sp) for i in range(200)]
        assert {q["scheme"] for q in got} == {"one", "line"} and all(q["wear"] in ("worn", "faded", "dusty") for q in got) and sum(q["wear"] == "worn" for q in got) > 120
        assert len({q["c1"] for q in got}) > 5 and not any("name" in q for q in got)
        assert V.new("bus", design="bus_" + t, dirt=0.0)["dirt"] == 0.0 and V.new("bus", design="bus_" + t, paint={"scheme": "white"})["paint"] == {"scheme": "white"}
    assert "wear" not in V.new("bus", design="bus_city")["paint"] and "wear" not in paint.random_paint(3, V.new("bus", design="bus_double_city"))


@pytest.mark.parametrize("t", TYPES)
def test_the_glass_is_where_it_is_on_a_real_one(t):
    """``tools/bus_measure_d.py``: every number about glass within what the photo can say; the four places left out are the frame's own (its joint behind the front door, bumpers in the length)."""
    here = os.path.join(os.path.dirname(__file__), "..", "tools", "bus_measure_d.py")
    spec = importlib.util.spec_from_file_location("bus_measure_d", here)
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)
    rows, deep = M.one(t)
    off = [r[0] for r in rows if abs(r[4]) > r[6]]
    known = {"old_city": 3, "old_coach": 4}.get(t, 0)
    assert len(rows) > 14 and len(off) <= known and not any(w in n for n in off for w in ("creen", "window", "Sign", "Black")), off
    for what, want, ours in deep:
        lo, _, hi = want.replace("≥ ", "").partition(" – ")
        assert float(lo) <= ours <= float(hi or 1e9), (what, want, ours)


@pytest.mark.parametrize("t", TYPES)
def test_two_lengths_of_each(t):
    sizes = [lay(t, length=s.id).size().length for s in F.module("bus", t).steps]
    assert len(sizes) >= 2 and np.diff(sizes).min() > .4
    assert not V.design_of(V.new("bus", design="bus_" + t)).offered
    assert kit is not None
