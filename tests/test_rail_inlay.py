"""Task 0904d: turnouts and crossings laid into the drawn track (``core/rail_inlay.py``), their parts (``core/rail_points_shapes.py``), their names
(``core/rail_kinds.py``).

    ~/venv/bin/python -m pytest -q tests/test_rail_inlay.py
"""

from __future__ import annotations

import dataclasses
import time

import numpy as np
import pytest

import rail_nets as R
from fresing_render.core import rail_ballast as B
from fresing_render.core import rail_bed as RB
from fresing_render.core import rail_inlay as I
from fresing_render.core import rail_kinds as RK
from fresing_render.core import rail_net as N
from fresing_render.core import rail_points_shapes as X
from fresing_render.core import rail_shapes as S
from fresing_render.core import rail_track as RTR
from fresing_render.core import rail_types as RT
from fresing_render.core import rail_works as RW
from fresing_render.core import terrain as T


def simple(row="NL 1:9", type_="nl_main", use="side"):
    return N.work(N.Net("NL", (N.Track("a", ((0, 0), (80, 0)), use=use, type=type_), N.Track("b", ((75, 9),), start="w1", use=use, type=type_)),
                        (N.Points("w1", row, "a", 20.0),)))


def three_way():
    K = N.Track
    return N.work(N.Net("NL", (K("a", ((0, 0), (90, 0)), use="side"), K("b", ((85, 9),), start="w1:left"), K("c", ((85, -9),), start="w1:right")),
                        (N.Points("w1", "three-way", "a", 20.0),)))


def volume(a) -> tuple:
    """(m³, open edges) of a shape's mesh, points at the same place taken as one (rounded twice: two may lie on either side of a step)."""
    v = [_volume(a, off) for off in (0.0, 0.31, 0.57)]
    return v[0][0], min(q[1] for q in v)


def _volume(a, off) -> tuple:
    co = np.asarray(a["co"], float)
    key = np.unique(np.floor(co / 5e-5 + off).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
    tris, k = [], 0
    edges: dict = {}
    for n in a["counts"]:
        f = a["loops"][k:k + n]
        k += n
        tris += [(f[0], f[i], f[i + 1]) for i in range(1, n - 1)]
        q = [int(key[i]) for i in f]
        for u, v in zip(q, q[1:] + q[:1]):
            if u != v:
                edges[u, v] = edges.get((u, v), 0) + 1
                edges[v, u] = edges.get((v, u), 0) - 1
    t = co[np.array(tris)]
    return float(np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6), sum(1 for v in edges.values() if v)


@pytest.mark.parametrize("level", ("close", "mid"))
@pytest.mark.parametrize("which", sorted(X._THINGS))
def test_things_are_solid_and_face_outwards(which, level):
    v, open_ = volume(X.thing(which, "54E1", level).arrays())
    assert v > 1e-4
    assert open_ <= {"stop_sand": 1000, "cabinet": 6}.get(which, 0)          # (a heap has no bottom, a sticker no back)


def test_every_row_has_a_kind_and_plain_words():
    rows = [r for k in RK.KINDS.values() for r in k.rows]
    assert sorted(rows) == sorted(RT.POINTS)
    for k in RK.KINDS.values():
        assert k.words.endswith(".") and len(k.words) < 190 and bool(k.moves) == (k.id not in ("crossing", "gauntlet", "expansion", "buffer"))
    assert RK.kind_of("three-way").id == "three_way"
    assert {*X.STOPS, "machine", "hand", "lantern", "heater"} == set(RK.THINGS)


def test_no_sleeper_lies_in_another():
    """Plain ones, long ones, those that lie askew: every pair of them has room between."""
    for w in (simple(), three_way(), N.work(R.crossed("double slip 1:9")), N.work(R.crossed("diamond", ratio=1.2)), N.work(R.crossed("diamond", ratio=0.2))):
        q = I.Inlay(w, RTR.usual_look)
        P, H, E = [], [], []
        for g in q.groups:
            s = g["sleepers"]
            P.append(s.xy)
            H.append(s.h)
            E.append(s.half)
        for tid, m in [*q.ties.items(), *((k, v) for k, vs in q.bare.items() for v in vs)]:
            t = w.tracks[tid]
            p, tan, _k = t.line.at(m)
            P.append(p)
            H.append(np.arctan2(tan[:, 0], -tan[:, 1]))
            E.append(np.full(len(m), 0.5 * t.sleeper.long))
        P, H, E = np.concatenate(P), np.concatenate(H), np.concatenate(E)
        d = np.stack([np.cos(H), np.sin(H)], 1)
        u = np.linspace(-0.93, 0.93, 15)
        for i in range(len(P)):                            # its middle line stays out of every other sleeper
            at = P[i] + d[i] * (u * E[i])[:, None]
            r = at[:, None] - P[None]
            along, off = np.abs((r * d[None]).sum(2)), np.abs(r[..., 0] * d[None, :, 1] - r[..., 1] * d[None, :, 0])
            inside = (along < E[None] - 0.02) & (off < 0.17)
            inside[:, i] = False
            assert not inside.any(), (list(w.nodes), P[i], P[np.flatnonzero(inside.any(0))])


def test_what_stands_there_is_a_choice():
    w = simple()
    assert I.usual(w, "w1") == I.Chosen("machine", False, True, I.usual(w, "w1").stop, 0)
    old = simple(type_="nl_yard_timber", use="yard")
    assert I.usual(old, "w1").drive == "hand" and I.usual(old, "w1").lantern
    for bad in (dict(drive="x"), dict(stop="x"), dict(side=2)):
        with pytest.raises(ValueError):
            I.Chosen(**bad)


def test_a_machine_stands_on_the_free_side():
    w = N.work(N.Net("NL", (N.Track("a", ((0, 0), (80, 0)), use="side"), N.Track("b", beside=("a", -3.6)), N.Track("c", ((75, 9),), start="w1")),
                     (N.Points("w1", "NL 1:9", "a", 20.0),)))
    q = I.Inlay(w, RTR.usual_look)
    at = [p for which, _t, p, *_ in q.things if which == "machine"]
    assert len(at) == 1
    m = next(m for m in q.things if m[0] == "machine")
    y = float((m[2] + m[3] @ np.array([0.0, 1.8, 0.0]))[1])      # where the box itself is
    assert y > 1.0, "between the two tracks there is no room for it"


def test_a_turntable_lies_in_a_pit():
    w = N.work(R.table("turntable", 5))
    q = RB.tables(w)
    assert len(q) == 1 and len(q[0].where) == 5
    assert q[0].out(np.array([0.0]), np.array([0.0]))[0] < -9 and abs(q[0].out(np.array([10.06]), np.array([0.0]))[0]) < 1e-6
    t = T.Terrain.new(128, 128)
    RB.put(t, w)
    assert float(np.ravel(t.height(4.0, 4.0))[0]) == pytest.approx(q[0].z - 1.70, abs=0.02)
    assert float(np.ravel(t.height(8.0, -8.0))[0]) > q[0].z - 0.6       # beside it: the ground, no pit
    RB.take_out(t)
    assert float(np.ravel(t.height(4.0, 4.0))[0]) == 0.0


def test_the_stones_run_into_the_ground():
    """The rim of a turnout's stones ends well under the ground, also beside a dam and on a terrain with a point every metre."""
    def net(q):
        return q if isinstance(q, N.Worked) else N.work(q)
    for w in (net(simple()), net(three_way()), net(R.crossed("double slip 1:9"))):
        for g in I.Inlay(w, RTR.usual_look).groups:
            co, F = g["surface"]["co"], g["surface"]["F"]
            side = np.stack([F, np.roll(F, -1, 1)], -1).reshape(-1, 2)
            _u, at, n = np.unique(np.sort(side, 1), axis=0, return_index=True, return_counts=True)
            rim = np.unique(side[at[n == 1]])
            top = float(np.ravel(g["track"].height(1.0)[0])[0])                  # (these nets lie flat)
            assert len(rim) and co[rim, 2].max() < top + B.section(g["track"].type).down - 0.35
            up = np.cross(co[F[:, 1]] - co[F[:, 0]], co[F[:, 2]] - co[F[:, 0]])
            assert (up[:, 2] > 0).mean() > 0.99                                  # … and it is seen from above


@pytest.mark.parametrize("kind", ["concrete", "girder", "truss", "tunnel", "wall", None])
def test_on_a_bridge_the_stones_stay_in_its_trough(kind):
    """With 0904g's works: no stone hangs beside or under the deck; a turnout never lies on open timbers."""
    q = simple()
    net = q.net if isinstance(q, N.Worked) else q
    pt = net.points[0]
    w = N.work(net)
    m = w.nodes[pt.id].m
    if kind:
        w = N.work(dataclasses.replace(net, works=(N.Work("b1", kind, pt.on, max(m - 10.0, 1.0), m + 45.0),)))
    worst, low = -9.0, 9.0
    a = I.Inlay(w, RTR.usual_look)
    site = RW.sites(w)[0] if kind else RW.Site(w, N.Work("b1", "concrete", pt.on, max(m - 10.0, 1.0), m + 45.0))
    for g in a.groups:
        for co in (g["surface"]["co"], g["patch"]["at"]):
            on, off, top, _out = site.beyond(co[:, 0], co[:, 1])
            worst, low = max(worst, off[on].max()), min(low, (co[on, 2] - top[on]).min())
    if kind is None:                                                             # (on the ground they do run on)
        assert worst > site.foot + 0.3 and low < -site.sec.down - 0.4
        return
    assert worst < site.foot + 0.10 + 0.5 * I.STEP and low > -site.sec.down - 0.14
    if kind in ("girder", "truss"):
        assert site.deck == "ballast" and not RW.bare(w) and any("deck with stones" in v for v in RW.problems(w, site))
        far = N.work(dataclasses.replace(net, works=(N.Work("b1", kind, pt.on, m + 80.0, m + 110.0),)))
        assert w.tracks[pt.on].length < m + 82.0 or RW.sites(far)[0].deck == "timber"


def test_quick_enough():
    w = simple()
    RTR.build(w)
    t = time.process_time()
    RTR.build(w)
    assert time.process_time() - t < 4.0                   # (0.2 s on 4 cores)


def test_materials_are_only_added_at_the_end():
    assert S.MATS[:3] == ("rail", "concrete", "timber") and S.MATS.index("box") > S.MATS.index("asphalt")
