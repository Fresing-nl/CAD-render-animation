"""Boats and ships put together from modules (task 0890a): the hull from numbers, what fits, what gives way, the levels, the seven boats of 0837c1 as starts."""
from __future__ import annotations

import collections
import json
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import boats as B, hull_read, vessel_kinds as VK       # noqa: E402
from fresing_render.core.boats import ship_frame as F, ship_space, spec as SP    # noqa: E402
from fresing_render.core.boats.ship_form import BOWS, STERNS                     # noqa: E402
from fresing_render.core.vehicles import kit                                     # noqa: E402

TYPES = tuple(F._TYPES)
SEVEN = json.load(open(os.path.join(os.path.dirname(__file__), "data", "boats_0837c1.json"), encoding="utf-8"))
GROUPS = 12  # test_ship_frame_01.py through _12.py


def designs(group):
    return sorted(TYPES)[group - 1::GROUPS]


def _new(design, **own):
    return B.new(F._TYPES[design].kind, design=design, **own)


def _lay(sp):
    return F.FRAME.layout(sp)


def _open_edges(V, T):
    """Edges that not exactly two triangles share, the points matched by place."""
    _u, i = np.unique(np.round(V, 4), axis=0, return_inverse=True)
    E = np.sort(i.reshape(-1)[T][:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), 1)
    E = E[E[:, 0] != E[:, 1]]
    _e, n = np.unique(E, axis=0, return_counts=True)
    return int((n % 2).sum())


# --------------------------------------------------------------------------------------------- the seven boats
@pytest.mark.parametrize("design", list(SEVEN))
def test_a_boat_of_before_comes_out_of_the_frame(design):
    was = SEVEN[design]
    one = next(iter(was.values()))
    sp = _new(design)
    L = _lay(sp)
    assert L.clashes == [] and B.problems(sp) == []
    assert L.weight == pytest.approx(was["hull"]["weight"], rel=.05)
    m = F.make(sp, "near")
    V = np.concatenate([p.V for p in m.parts])
    assert np.abs(V.min(0) - one["lo"]).max() < .02 and np.abs(V.max(0) - one["hi"]).max() < .02
    s = L.size()
    assert max(abs(s.stern - V[:, 0].min()), abs(s.bow - V[:, 0].max()), abs(s.width / 2 - V[:, 1].max()), abs(s.height - V[:, 2].max()), abs(s.deep + V[:, 2].min())) <= .0205
    assert sorted(m.moves) == sorted(one["nodes"]) and {q.name for q in m.lamps} == set(one["lamps"])
    assert not SP.design(design).offered


# --------------------------------------------------------------------------------------------- the hull
def _weighs(sp):
    L = _lay(sp)
    # The displacement mesh comes straight from the hull module. Joining the
    # whole ship also builds every cabin, drive and crane for each length.
    p = L.hull_put
    with kit.at_level("near"):
        V, T = p.module.make(p.v.at("near", False)).hull
    assert _open_edges(np.asarray(V), np.asarray(T)) == 0
    w = hull_read.Hull(V, T).at(0.0)
    assert not w.hollow and w.weight == pytest.approx(L.weight, rel=.02)
    return L, w


@pytest.mark.parametrize("bow", [b[0] for b in BOWS])
def test_every_bow_with_every_stern(bow):
    for stern in (s[0] for s in STERNS):
        sp, _ = B.change_said(_new("general_cargo", length=110), hull_bow=bow, hull_stern=stern, drive="pods" if stern == "pods" else "screws")
        assert (sp["hull_bow"], sp["hull_stern"]) == (bow, stern)
        _weighs(sp)


def test_her_side_is_smooth():
    """Light runs evenly along her: from one frame to the next the drawn normal hardly turns, at every size, and it is the surface's own."""
    for design, length in (("car_carrier", 140), ("car_carrier", 230), ("bulk_carrier", 300), ("general_cargo", 90)):
        L = _lay(_new(design, length=length))
        f = L.form
        z = -.45 * L.draught
        x = np.linspace(f.stern + .30 * L.length, f.bow - .12 * L.length, 160)
        y = np.array([f.side(float(q), z) for q in x])
        a = np.degrees(np.arctan(np.gradient(y, x)))
        assert np.abs(np.diff(a)).max() < 2.5, (design, length)
        d = np.diff(y)
        way = np.sign(d[np.abs(d) > 1e-4])
        assert (np.diff(way) != 0).sum() <= 1, (design, length)                      # no waves: out, straight, in
        for p in f.skin(f.solid((60, 160))):
            T = p.T[np.linalg.norm(np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]]), axis=1) > 1e-3]
            n = np.cross(p.V[T[:, 1]] - p.V[T[:, 0]], p.V[T[:, 2]] - p.V[T[:, 0]])
            n /= np.linalg.norm(n, axis=1, keepdims=True)
            assert (np.einsum("ij,ij->i", n, p.N[T].mean(1)) > .5).mean() > .985, (design, p.name)


def test_a_longer_ship_gets_more_not_larger():
    def count(length):
        many = collections.Counter()
        own = set()
        for i, c, P in F.make(_new("container_ship", length=length)).many:
            many[i] += len(P)
            own.add((i, str(sorted(c.items()))))
        return many, {o for o in own if o[0] in ("rail", "door", "hoop")}
    a, b = count(170), count(295)
    assert b[0]["rail"] > a[0]["rail"] * 1.2 and b[0]["cargo_box"] > a[0]["cargo_box"] * 1.5 and b[0]["rib"] > a[0]["rib"]
    assert a[1] == b[1]                                                 # the same rail and the same door


# --------------------------------------------------------------------------------------------- levels and rooms
def _outside(p, level):
    """How far a module's shape stands out of the rooms it declares and the openings it has cut out of the hull: (metres, part)."""
    with kit.at_level(level):
        parts = [q for q in p.module.make(p.v.at(level, False)).parts if "COVER" in q.name or not any(w in q.name for w in ("WATER JET", "SPLASH", "RAIL", "BOOM ROPE", "CRANE STAY", "CRANE TUB", "CRANE BED", "CRANE DECK", "CRANE RING", "LEG RING"))]   # (ropes run right above their boom; tub and rings go round a leg or lie in the hull)
    if not parts:
        return 0.0, ""
    V = np.concatenate([q.V for q in parts])
    out = np.min([np.max([a - V[:, 0], V[:, 0] - b, c - V[:, 1], V[:, 1] - d, e - .12 - V[:, 2], V[:, 2] - f], 0) for a, b, c, d, e, f in (*ship_space.boxes_of(p.module, p.v), *p.module.holes(p.v))], 0)
    k = int(out.argmax())
    return float(out[k]), np.concatenate([[q.name] * len(q.V) for q in parts])[k]


@pytest.mark.parametrize("part", (0, 2))
def test_nothing_stands_out_of_its_room(part):
    check_rooms(part)


def check_rooms(part):
    seen = set()
    ships = [_new(d) for d in TYPES[part::4]] + [B.random_spec(s, {"design": TYPES}) for s in range(700 + 10 * part, 706 + 10 * part)]
    for sp in ships:
        for p in _lay(sp).puts:
            key = p.module.id, str(p.v._got)
            if key not in seen:
                seen.add(key)
                far, what = _outside(p, "near")
                assert far < .2, (p.module.id, what, round(far, 2), sp["design"])


def test_shapes_are_shared():
    L = _lay(_new("wind_installer"))
    pieces = L.pieces()
    legs = [p for p in pieces if p.module.id == "work_legs"]
    assert len(legs) == 4 and len({p.key for p in legs}) == 1
    assert {p.key for p in _lay(_new("wind_installer", paint={"scheme": "RED"})).pieces()} == {p.key for p in pieces}


class HullChecks:
    def test_the_hull_is_closed_and_weighs_what_is_said(self, design):
        for length in (None, F._TYPES[design].length[0], F._TYPES[design].length[1]):
            sp = _new(design, **({"length": length} if length else {}))
            L, w = _weighs(sp)
            assert L.clashes == []
            assert VK.problems(B.floats(sp)) == []
            fin = max(0.0, w.draught + w.below - L.draught)                     # (a tug's fin and guard hang under what she is said to draw)
            assert w.kb + w.below - fin == pytest.approx(L.water.kb, rel=.08) and w.bm == pytest.approx(L.water.bm, rel=.06)

    def test_a_ship_keeps_its_triangles(self, design):
        for level, most in zip(F.LEVELS, F.WHOLE):
            if level == "close" and design not in ("heavy_transport", "ctv_large"):
                continue
            n = kit.triangles(F.make(_new(design), level).parts)
            assert 60 < n <= most, (design, n)
