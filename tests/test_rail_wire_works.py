"""Task 0904i, point 1: the overhead line through tunnels and lattice bridges and over the others, with all kinds of line on a line of 3 km (the check of
``tasks/1007/g/REVIEW-2nd.md``): no wire goes through a roof or a frame, no post stands in a wall, a girder or a deck.

    ~/venv/bin/python -m pytest -q tests/test_rail_wire_works.py
"""

from __future__ import annotations

SECS = 108      # until a run has recorded it (task 1022)

from functools import lru_cache

import numpy as np
import pytest

pytest.importorskip("bpy")
from mathutils.bvhtree import BVHTree  # noqa: E402

from fresing_render.core import rail_beside_shapes as BS  # noqa: E402
from fresing_render.core import rail_net as N  # noqa: E402
from fresing_render.core import rail_wire as W  # noqa: E402
from fresing_render.core import rail_wire_fixed as FX  # noqa: E402
from fresing_render.core import rail_wire_parts as WP  # noqa: E402
from fresing_render.core import rail_wire_types as WT  # noqa: E402
from fresing_render.core import rail_work_kinds as WK  # noqa: E402
from fresing_render.core import rail_work_shapes as S  # noqa: E402
from fresing_render.core import rail_works as RW  # noqa: E402
from fresing_render.core.rail_work_mesh import MATS  # noqa: E402

LINES = [k for k in WT.LINES]


def low(x, y):
    return np.full(np.shape(x), -6.0)


def hill(x, y):
    return np.full(np.shape(x), -0.75)


@lru_cache(maxsize=None)
def three_km():
    works = (N.Work("w1", "truss", "t1", 400.0, 520.0, deck="timber"), N.Work("w2", "tunnel", "t1", 1000.0, 1300.0), N.Work("w3", "pit", "t1", 1600.0, 1640.0),
             N.Work("w4", "stands", "t1", 1690.0, 1720.0), N.Work("w5", "craneway", "t1", 1950.0, 2100.0))
    return N.work(N.Net("NL", (N.Track("t1", ((0, 0), (3000, 0)), use="main", heights=((0.0, 0.0), (3000.0, 0.0)), follow=False),), works=works))


@lru_cache(maxsize=None)
def one(kind, count, mouth="", country="NL"):
    b = 100.0 + {"stayed": 200.0, "swing": 60.0, "steel_arch": 110.0, "culvert": 4.0}.get(kind, 120.0)
    t = [N.Track("t1", ((-300, 0), (600, 0)), use="main", heights=((0.0, 0.0), (900.0, 0.0)), follow=False)]
    t += [N.Track("t2", (), beside=("t1", 4.0), use="main")] if count == 2 else []
    return N.work(N.Net(country, tuple(t), works=(N.Work("w1", kind, "t1", 300.0 + 100.0, 300.0 + b, mouth=mouth),)))


@lru_cache(maxsize=None)
def solids(w, everything=True):
    """The steel, stone and concrete of a net's bridges and tunnels as one tree to throw rays at."""
    V, F, n = [], [], 0
    for s in RW.sites(w):
        if s.kind.group not in ("bridge", "tunnel"):
            continue
        d = S.build(s, low if s.kind.group == "bridge" else hill, ()).data()
        V.append(d["co"])
        start = np.concatenate([[0], np.cumsum(d["counts"])])
        F += [tuple(int(v) + n for v in d["loops"][a:b]) for a, b, m in zip(start, start[1:], d["mat"]) if MATS[m] not in ("leaf", "marks")]
        n += len(d["co"])
    return BVHTree.FromPolygons(np.concatenate(V).tolist(), F)


def hits(tree, a, b, room=0.0) -> list:
    """Where the straight pieces a … b go through something."""
    from mathutils import Vector
    out = []
    for p, q in zip(a, b):
        d = q - p
        long = float(np.linalg.norm(d))
        if long < 0.02:
            continue
        got = tree.ray_cast(Vector(p + d / long * room), Vector(d / long), long - 2 * room)
        if got[0] is not None:
            out.append(tuple(round(float(v), 2) for v in got[0]))
    return out


def wires(o):
    a = WP.overhead(o, low)[1].arrays()
    at, n = a["at"], a["n"]
    first = np.concatenate([[0], np.cumsum(n)[:-1]])
    keep = np.ones(len(at), bool)
    keep[first + n - 1] = False
    i = np.flatnonzero(keep)
    return at[i], at[i + 1]


def posts(o):
    """The posts' four edges, from a hand's breadth over their feet up."""
    q = WP.overhead(o, low)[0]
    out = []
    for k, at, size in zip(q.kind, q.at, q.size):
        name = list(BS.PARTS)[k]
        if name.startswith("post_") and name != "post_ring":
            high = size[2] * (BS.LATTICE if name == "post_lattice" else 1.0)
            for x in (-0.09, 0.09):
                for y in (-0.09, 0.09):
                    out.append((np.array([at[0] + x, at[1] + y, at[2] + 0.30]), np.array([at[0] + x, at[1] + y, at[2] + high])))
    return np.array([p[0] for p in out]), np.array([p[1] for p in out])


@pytest.mark.parametrize("kind", LINES)
def test_three_km_with_every_kind_of_line(kind):
    w = three_km()
    o = W.Overhead(w, W.Wire(kind=kind))
    tree = solids(w)
    assert not hits(tree, *wires(o)), kind
    assert not hits(tree, *posts(o)), kind
    m = np.arange(5.0, 2995.0, 5.0)
    off, h = o.at("t1", m)
    assert np.isfinite(h).all() and h.min() > FX.LEAST and np.abs(off).max() < W.BOW_MOST
    assert np.abs(np.diff(h)).max() < 5.0 / (150.0 if WT.LINES[kind].bearer else 70.0)                             # it comes down calmly
    under = [f for f in o.frames if f.over == "fixed"]
    assert len(under) > 40 and not any(f.posts for f in under)
    s = np.array([f.s for f in under])
    inside = s[(s > 1000.0) & (s < 1300.0)]
    assert np.diff(np.sort(inside)).max() <= FX.EVERY + 1e-6


@pytest.mark.parametrize("count", (1, 2))
@pytest.mark.parametrize("kind", [k for k in WK.OPEN if k != "tunnel"])
def test_over_every_kind_of_bridge(kind, count):
    w = one(kind, count)
    tree = solids(w)
    for line in ("nl_portal", "de_main", "us_main"):
        o = W.Overhead(w, W.Wire(kind=line))
        assert not hits(tree, *wires(o)), (kind, line)
        assert not hits(tree, *posts(o)), (kind, line)
        h = o.at("t1", np.arange(350.0, 650.0, 2.0))[1]
        assert np.isfinite(h).all() and h.min() > FX.LEAST


@pytest.mark.parametrize("count", (1, 2))
@pytest.mark.parametrize("mouth", list(WK.MOUTH))
def test_into_every_tunnel(mouth, count):
    w = one("tunnel", count, mouth)
    tree = solids(w)
    for line in ("nl_portal", "de_main", "uk_main", "us_main"):
        o = W.Overhead(w, W.Wire(kind=line))
        assert not hits(tree, *wires(o)), (mouth, line)
        assert not hits(tree, *posts(o)), (mouth, line)


def test_a_net_without_works_has_the_line_it_had():
    n = N.Net("NL", (N.Track("t1", ((0, 0), (900, 0)), use="main"),))
    o = W.Overhead(N.work(n))
    assert not any(f.over == "fixed" or f.foot for f in o.frames)


@pytest.mark.parametrize("kind", ("girder", "concrete"))
def test_detailed_feet_and_wire_with_platform_bridge_and_tunnel(kind):
    """A low valley floor must never pull a bridge mast off its seat."""
    from fresing_render.core import rail_side as side

    track = N.Track("t1", ((0, 0), (1500, 0)), use="main", heights=((0., 0.), (1500., 0.)), follow=False)
    works = (N.Work("w1", kind, "t1", 400., 550.), N.Work("w2", "tunnel", "t1", 850., 1050.))
    w = N.work(N.Net("NL", (track,), works=works))
    platform = side.Beside(w, side.Side(longs=(side.Long("p1", "platform", "t1", 100, 230, 1),)))
    assert platform.flats
    o = W.Overhead(w, W.Wire(kind="nl_portal"), flats=platform.flats)
    drawn, _ = WP.overhead(o, low)
    names = list(BS.PARTS)
    bases = [(names[k], at) for k, at in zip(drawn.kind, drawn.at) if names[k].startswith("foot_")]
    feet = np.array([at for _, at in bases])
    assert not platform.strips[0].covers(feet[:, 0], feet[:, 1], .1).any()
    bridge = [f for f in o.frames if 400 < f.s < 550]
    assert bridge and all(f.foot for f in bridge)
    for f in bridge:
        for j, (z, _, _) in f.foot.items():
            at = o.post_at(f, j)
            assert np.min(np.linalg.norm(feet - [at[0], at[1], z], axis=1)) < .001
    for name in {name for name, at in bases if 400 < at[0] < 550}:
        for level in BS.LEVELS:
            assert np.concatenate(BS.shape(name, level).v)[:, 2].min() >= 0
    inside = [f for f in o.frames if 860 < f.s < 1040]
    assert inside and all(f.over == "fixed" and not f.posts for f in inside)
    assert not np.any((feet[:, 0] > 860) & (feet[:, 0] < 1040))
    _, height = o.at("t1", np.arange(1., 1499.))
    assert np.isfinite(height).all() and height.min() > FX.LEAST
    assert np.abs(np.diff(height)).max() < .01
