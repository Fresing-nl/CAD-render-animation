"""The four straddling machines (task 0889e): every size, every way they stand, what does not go; the shapes' triangles and places measured, not asked."""
from __future__ import annotations

SECS = 61      # until a run has recorded it (task 1022)

import random
from functools import lru_cache

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                                                 # noqa: E402
from fresing_render.core.vehicles import assembly, modular, spec as SP                        # noqa: E402
from fresing_render.core.vehicles.heavy_kinds import _straddle as K                           # noqa: E402

KINDS = ("boat_lift", "straddle_container", "straddle_industry", "yard_gantry")


def lay(kind, **kw):
    sp = V.new(kind, **kw)
    got = V.design_of(sp).frame.layout(sp)
    assert not got.clashes, (kind, kw, [c.text for c in got.clashes])
    return got


def field(sp, name):
    return next(f for f in V.design_of(sp).frame.fields(sp) if f.id == name)


@lru_cache(None)
def _model(key, level):
    return modular.model_of(_PIECE[key], level, False, K.BUDGET)


_PIECE: dict = {}


def points(got, level="light", kinds=None, node=None):
    """Every point of the machine in its own metres."""
    out = []
    for p in got.pieces():
        if (kinds and not p.kind.startswith(kinds)) or (node and p.node != node):
            continue
        _PIECE[p.key] = p
        for q in _model(p.key, level).parts:
            out.append(q.V @ p.matrix[:3, :3].T + p.matrix[:3, 3])
    return np.concatenate(out) if out else np.zeros((0, 3))


def test_they_are_there_and_not_offered_yet():
    for k in KINDS:
        d = V.design_of(V.new(k))
        assert d.id == k and not d.offered and SP.get(k).title


@pytest.mark.parametrize("kind", KINDS)
def test_every_choice_works_and_costs_what_it_may(kind):
    sp, refused = V.new(kind), []
    for f in V.design_of(sp).frame.fields(sp):
        values = [o.id for o in f.options] if f.sort != "number" else [f.lo, f.hi]
        for v in values:
            try:
                t = V.change(V.new(kind), **{f.id: v})                # what does not go together gives way …
            except ValueError as e:                                   # … or is refused with a sentence that says how far it goes
                assert len(str(e)) > 20 and any(c.isdigit() for c in str(e)), e
                refused.append((f.id, v, str(e)))
                continue
            got = V.design_of(t).frame.layout(t)
            assert not got.clashes and got.value(f.id) == v, (f.id, v, [c.text for c in got.clashes])
            size = got.size()
            assert size.length > 4 and size.width > 3 and size.height > 4
    assert len(refused) <= 3, refused


@pytest.mark.parametrize("kind,choices", [("boat_lift", dict(tonnes=t, load="motor")) for t in (25, 100, 1000)] + [("boat_lift", dict(load="sail", driver="cab"))]
                         + [("straddle_container", dict(over=o, load="box40")) for o in ("one", "three")] + [("straddle_industry", dict(tonnes=100, load="box20")), ("straddle_industry", {})]
                         + [("yard_gantry", dict(tyres="sixteen", rows=10, stack=6)), ("yard_gantry", dict(use="hook", load="girder"))])
def test_triangles_and_places(kind, choices):
    got = lay(kind, **choices)
    total = {}
    for level, n in (("near", 1), ("light", 2)):
        k = 0
        for p in got.pieces():
            _PIECE[p.key] = p
            m = sum(len(q.T) for q in _model(p.key, level).parts)
            assert m <= K.BUDGET[p.kind][n], (level, p.key[:60], m)
            k += m
        total[level] = k
    assert total["near"] <= 75000 and total["light"] <= 7000
    P, z = points(got), got.size()
    assert -.03 < points(got, kinds=("corner",))[:, 2].min() < .03                        # its wheels stand on the ground
    assert P[:, 2].min() > -.03
    own = points(got, kinds=("frame", "corner", "cab"))
    assert own[:, 0].min() > z.rear - .1 and own[:, 0].max() < z.front + .1 and abs(own[:, 1]).max() < z.width / 2 + .2 and own[:, 2].max() < z.height + .1, (own.min(0), own.max(0), z)
    assert not np.isnan(P).any()


@pytest.mark.parametrize("tonnes", (25, 60, 150, 420, 1000))
def test_the_boat_hangs_in_its_slings(tonnes):
    """The slings lie against the hull: never inside it, and at the bilges they touch it."""
    from fresing_render.core.vehicles import slings
    from fresing_render.core.vehicles.heavy_kinds import _loads
    got = lay("boat_lift", tonnes=tonnes, load="motor")
    b = got.boat
    H, T = _loads.hull_mesh(b["long"], b["wide"], b["deep"], b["kind"])
    H = H + np.array(got.at)
    assert len(got.lines) == got.value("slings")
    assert abs(H[:, 1]).max() < got.value("width") / 2 - .15                                # it fits between the legs
    for q in got.lines:
        P, L = slings.section(H, T, q["x"] - .05, q["x"] + .05), np.array(q["line"])
        inside = 0.0
        for a, c in zip(L, L[1:]):
            d = (c - a) / np.linalg.norm(c - a)
            inside = max(inside, float(((P - a) @ np.array([-d[1], d[0]])).max()))
        assert inside < .02 and q["touches"]


def test_what_does_not_go_says_so():
    for kind, bad, word in (("boat_lift", dict(lift=11.5), "at most"), ("boat_lift", dict(slings=16, wheelbase=5.0, tonnes=100), "sling"), ("straddle_container", dict(load="box40", over="one", lift=6.0), "lifts"),
                            ("straddle_industry", dict(load="box20", lift=5.9), "lift"), ("yard_gantry", dict(trolley=16.0, rows=5), "trolley"), ("yard_gantry", dict(stack=3, lift=22.0), "lifts")):
        sp = {**V.new(kind), **bad}
        c = V.design_of(sp).frame.layout(sp).clashes
        assert c and word in " ".join(q.text.lower() for q in c), (kind, bad, c)
        assert all(not q.text[0].islower() and len(q.text) > 15 for q in c)
        with pytest.raises(ValueError):
            from fresing_render.blender import vehicles as B
            B._check(sp)


@pytest.mark.parametrize("kind", KINDS)
def test_anything_random_stands(kind):
    g = random.Random(5)
    for i in range(60):
        sp = V.new(kind)
        for f in g.sample(list(V.design_of(sp).frame.fields(sp)), 4):
            v = g.choice([o.id for o in f.options]) if f.sort != "number" else round(f.lo + f.step * g.randint(0, round((f.hi - f.lo) / f.step)), 4)
            try:
                sp = V.change(sp, **{f.id: v})
            except ValueError as e:
                assert len(str(e)) > 20, e
            got = V.design_of(sp).frame.layout(sp)
            assert not got.clashes, (sp, [c.text for c in got.clashes])
        seeded = V.design_of(sp).frame.random(sp, i, lambda n: None)
        assert not V.design_of(seeded).frame.layout(seeded).clashes, seeded


def test_wheels_stand_square_to_one_point():
    for kind in KINDS:
        got = lay(kind, wheels="left", radius=25)
        cx, cy = got.middle[0], 25.0
        for c in got.corners:
            a = np.radians(c.turn)
            to = np.array([cx - c.x, cy - c.y])
            assert abs(np.cos(a) * to[0] + np.sin(a) * to[1]) / np.linalg.norm(to) < 1e-4
    a = {round(abs(c.turn), 3) for c in lay("yard_gantry", wheels="cross").corners}
    assert a == {90.0}


def test_what_moves_stays_in_its_way():
    for kind, kw in (("boat_lift", dict(load="motor")), ("straddle_container", {}), ("straddle_industry", {}), ("yard_gantry", {})):
        got = lay(kind, **kw)
        ways = got.ways()
        assert all(lo <= 0 <= hi for _a, lo, hi in ways.values()) and ways["hoist"][0] == "z"
        P, up = points(got, node="hoist"), ways["hoist"][2]
        top = points(got, kinds=("frame",))[:, 2].max()
        assert kind == "straddle_industry" or P[:, 2].max() + up < top + .7     # (its masts come out above the frame)
    y = lay("yard_gantry", rows=6)
    T = points(y, node="trolley")
    legs = y.y - .4
    for v in y.ways()["trolley"][1:]:
        assert abs(T[:, 1] + v).max() < legs + .1                    # at both ends it stands clear of the legs


def test_load_numbers_say_what_they_are_worth():
    for kind in KINDS:
        n, words = lay(kind).per_wheel(30.0)
        assert n > 1 and words.endswith(K.SAID)


def test_parts_share_their_shapes():
    got = lay("boat_lift", tonnes=1000)
    w = assembly.put_together(got.pieces(), got.axle_list(), got.size(), K.BUDGET, K.FAR, "", True)
    assert len(w.shapes) <= 14 and {"hoist", "rope", "body"} <= set(w.rows) and sum(1 for k in w.rows if ".wheel" in k) == 32
    assert w.meta["doors"]["hoist"]["how"] == "slide"
