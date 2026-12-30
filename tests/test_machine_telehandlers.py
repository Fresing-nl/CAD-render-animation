"""Task 0891d, part A: the telehandlers on a fixed frame drawn after real ones – compact, farm, an old farm one, heavy: the sheets' sizes, nothing through each other and
nothing in the air at both ends of everything that moves, forks that stay level, cylinders within their stroke, what they refuse, the limits, the smooth look."""
import functools
import math
import os
import random
import sys

import bpy  # noqa: F401 – brings mathutils
import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import machine_hits as H                                                 # noqa: E402
import smooth_check                                                      # noqa: E402
from fresing_render.core import vehicles as V                            # noqa: E402
from fresing_render.core.vehicles import kit, machine_frame as F, modular as M          # noqa: E402

STARTS = F.starts()
# (a start, the size): wheelbase, width, height, rear axle to the rear, front axle to the forks, lift: the sheets' numbers (tasks/0891/REF-telehandlers.md); None = no sheet says it
SHEET = {("compact_4m", "1_8"): (1.90, 1.56, 1.97, .62, .86, 4.0), ("compact_6m", "2_5"): (2.39, 1.84, 1.89, .60, 1.02, 6.0), ("compact_6m", "3"): (2.30, 2.00, 2.10, .62, 1.07, 7.0),
         ("farm_7m", "3_1"): (2.75, 2.23, 2.49, 1.01, 1.23, 7.0), ("farm_7m", "4_2"): (2.75, 2.34, 2.49, 1.01, 1.23, 7.0), ("farm_9m", "3_8"): (2.75, 2.36, 2.49, 1.01, None, 9.5),
         ("farm_old_6m", "2_5"): (2.54, 2.36, 2.62, None, None, 6.7), ("farm_old_6m", "3"): (2.54, 2.36, 2.62, None, None, 7.0), ("heavy_12t", "12"): (3.30, 2.50, 2.90, 1.42, 1.22, 9.62),
         ("heavy_12t", "18"): (3.65, 2.50, 2.93, 1.62, 1.33, 9.70), ("heavy_23t", "23"): (3.65, 2.66, 2.96, 1.86, 1.35, 9.70), ("heavy_23t", "30"): (4.80, 3.00, 3.61, 1.70, 1.45, 11.4)}
MINE = ("compact_4m", "compact_6m", "farm_7m", "farm_9m", "farm_old_6m", "heavy_12t", "heavy_23t")
KINDS = ("telehandler_compact", "telehandler_farm", "telehandler_farm_old", "telehandler_heavy")
SIZES = pytest.mark.parametrize("i, size", SHEET, ids=lambda q: q)


def lay(i, **choices):
    """A ready machine with these choices; a pose beyond what it can do stops at its end."""
    sp = V.change(STARTS[i][1], **{k: v for k, v in choices.items() if not k.startswith("to_")})
    moves = {"to_" + m.id: m for m in F.FRAME.layout(sp).rig.moves}
    return F.FRAME.layout(V.change(sp, **{k: max(moves[k].lo, min(moves[k].hi, v)) for k, v in choices.items() if k in moves}))


def on_top(p, x, y):
    """How high the part is at x, y."""
    A, B, C = (p.V[p.T[:, k]] for k in range(3))
    d = (B[:, 1] - C[:, 1]) * (A[:, 0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (A[:, 1] - C[:, 1])
    ok = np.abs(d) > 1e-12
    A, B, C, d = A[ok], B[ok], C[ok], d[ok]
    u = ((B[:, 1] - C[:, 1]) * (x - C[:, 0]) + (C[:, 0] - B[:, 0]) * (y - C[:, 1])) / d
    v = ((C[:, 1] - A[:, 1]) * (x - C[:, 0]) + (A[:, 0] - C[:, 0]) * (y - C[:, 1])) / d
    has = (u >= 0) & (v >= 0) & (u + v <= 1)
    return float((u * A[:, 2] + v * B[:, 2] + (1 - u - v) * C[:, 2])[has].max(initial=0.0))


def loose(q):
    return [a for a in H.loose(q) if a[0] != "BEACON FOOT / BEACON"]


@functools.lru_cache(2)
def drawn(i, level):
    return F.make(STARTS[i][1], level)


@SIZES
def test_the_sheets_sizes(i, size):
    q, (wb, width, top, behind, ahead, lift) = lay(i, size=size), SHEET[i, size]
    s = q.size()
    assert q.clashes == []
    assert abs(q.wheelbase - wb) < .001 and abs(s.width - width) < .03 * width and abs(q.top - top) < .001 and abs(dict(q.facts["n"])["lift"] - lift) < .05
    assert behind is None or abs(-s.rear - dict(q.facts["n"])["eye"] - wb - behind) < .03
    assert ahead is None or abs(q.state.at(*q.tool_at)[0] - ahead) < .03


@SIZES
def test_the_size_holds_what_is_drawn(i, size):
    """Nothing but the mirrors and lamps stands out of the size it says: not the eye for a trailer, not the roof's bars."""
    q = lay(i, size=size, things=[])
    s, P = q.size(), [p for pc in q.pieces() if pc.kind in ("body", "cab") for p in M.placed(M.model_of(pc, "near", False, F.BUDGET), pc).parts]
    assert min(p.V[:, 0].min() for p in P) > s.rear - .005 and s.height - .035 < max(p.V[:, 2].max() for p in P) < s.height + .008


def on_the_hood(i, size, **own):
    """The machine with everything small standing on its hood: its driver's place has no room on the roof."""
    place = F.FRAME.layout(STARTS[i][1]).has["place"]
    was = place.mounts
    object.__setattr__(place, "mounts", lambda v: {n: m for n, m in was(v).items() if not n.startswith("roof")})
    try:
        return F.FRAME.layout({**V.change(STARTS[i][1], size=size), **own})
    finally:
        object.__setattr__(place, "mounts", was)


@SIZES
def test_what_stands_on_the_hood_stands_on_it(i, size):
    """The smallest and the largest that this size may be: just in the skin of the hood, over all of the place's width."""
    n = dict(lay(i, size=size).facts["n"])
    for a, b, c in ((.89, .89, .94), (1.11, 1.11, 1.06)):
        q = on_the_hood(i, size, things=["beacon"], wheelbase=round(n["wheelbase"] * a, 2), width=round(n["width"] * b, 2), top=round(n["top"] * c, 2))
        assert "beacon" in {pc.module.id for pc in q.pieces()}, [t.text for t in q.clashes]
        mt, body = q.plan.mounts["hood"], next(pc for pc in q.pieces() if pc.kind == "body")
        P = [p for p in M.placed(M.model_of(body, "light", False, F.BUDGET), body).parts if p.name in ("ENGINE HOOD", "BONNET")]
        assert mt.half > .08
        for y in (-mt.half, 0.0, mt.half):
            for x in (-.05, .05):
                top = max(on_top(p, mt.at[0] + x, mt.at[1] + y) for p in P)
                assert -.008 < top - mt.at[2] < .018, (a, b, c, x, y, round(top - mt.at[2], 4))


OWN_SIZES = [("compact_6m", "2_5", dict(width=2.05)), ("compact_4m", "1_8", dict(width=1.38, to_steer=15.0)), ("heavy_23t", "23", dict(coupler="quick")), ("heavy_23t", "30", dict(coupler="quick", tool="pipe_grab"))]


@pytest.mark.parametrize("i, size, own", OWN_SIZES)
def test_own_sizes_hold_together(i, size, own):
    """A wide one's step, a narrow one's pedals and boom pin, the lock's sign and the grab's posts on a wide carriage."""
    q = F.FRAME.layout({**V.change(STARTS[i][1], size=size), **own})
    assert q.clashes == [] and H.hits(q) == [] and loose(q) == []


@pytest.mark.parametrize("i", MINE)
def test_the_small_things_hang_on_the_hood(i):
    for things in (["beacon"], ["tail"], ["work_rear"], ["camera"]):
        q = on_the_hood(i, STARTS[i][1].get("size"), things=things)
        assert {*things} <= {pc.module.id for pc in q.pieces()}, [c.text for c in q.clashes]
        assert loose(q) == [] and H.hits(q) == [], (things, [c.text for c in q.clashes])


NARROWEST = [("compact_4m", "1_8", 1.40, 1.72), ("compact_6m", "2_5", 1.65, 2.15), ("compact_6m", "3", 1.78, 2.05), ("farm_7m", "3_1", 1.97, 2.45), ("farm_9m", "3_8", 2.08, 2.45), ("farm_old_6m", "2_5", 2.08, 2.26), ("heavy_23t", "23", 2.35, 3.65), ("heavy_23t", "23", 2.35, 3.23),
             ("heavy_12t", "18", 2.21, 3.65), ("heavy_12t", "12", 2.20, 2.95), ("heavy_23t", "30", 2.65, 4.30)]


@pytest.mark.parametrize("i, size, width, wheelbase", NARROWEST)
def test_a_narrow_one_steers_less_or_says_why_not(i, size, width, wheelbase):
    """What it takes is clear of its own wheels, turned as far as they go."""
    for steer in ("all", "front"):
        sp = {**V.change(STARTS[i][1], size=size), "width": width, "wheelbase": wheelbase, "steer": steer}
        move = next(m for m in F.FRAME.layout(sp).rig.moves if m.id == "steer")
        q = F.FRAME.layout({**sp, "to_steer": move.hi})
        assert all(H.sentence(c.text) for c in q.clashes)
        assert q.clashes or [a for a in H.hits(q) if "TYRE" in a[0]] == [], (steer, move.hi)


@pytest.mark.parametrize("i", MINE)
def test_every_start_is_whole(i):
    """Everything hangs together at the levels one sees from near by, and no part's skin is broken."""
    q = lay(i)
    assert q.clashes == [] and H.hits(q) == [] and loose(q) == []
    for pc in q.pieces():
        if pc.kind in ("body", "cab"):
            m = M.model_of(pc, "near", False, F.BUDGET)
            for p in m.parts:
                assert np.isfinite(p.V).all() and np.isfinite(p.N).all(), p.name
                if p.name in ("TAIL", "BONNET", "COUNTERWEIGHT", "ENGINE HOOD", "ENGINE TUB", "CAB", "ROOF GUARD", "ROOF CAP", "SIDE BOX"):
                    assert H.solid(p).num_tri() > 0, p.name


ENDS = [dict(to_steer=99.0), dict(to_steer=-99.0), dict(to_raise=90.0, to_extend=99.0, to_tip=30.0), dict(to_raise=90.0, to_tip=-25.0), dict(to_extend=99.0, to_raise=20.0), dict(to_tip=30.0)]


@pytest.mark.parametrize("pose", ENDS, ids=lambda p: "-".join(f"{k[3:]}{v:g}" for k, v in p.items()))
@SIZES
def test_nothing_through_each_other_and_nothing_in_the_air(i, size, pose):
    q = lay(i, size=size, **pose)
    assert q.clashes == [] and H.hits(q) == [] and loose(q) == []


@SIZES
def test_it_lifts_as_high_as_it_says(i, size):
    q = lay(i, size=size, arm_height=SHEET[i, size][5], to_raise=90.0, to_extend=99.0)
    node, at = q.tool_at
    assert abs(q.state.at(node, at)[2] - SHEET[i, size][5]) < .15


@pytest.mark.parametrize("i", MINE)
def test_the_forks_stay_level_and_the_cylinders_within_their_stroke(i):
    long, ends = {}, {q.id: q for q in lay(i).rig.moves}
    for a in np.linspace(-20, 90, 6):
        for out in (0.0, 99.0):
            q = F.FRAME.layout({**STARTS[i][1], "to_raise": float(np.clip(a, ends["raise"].lo, ends["raise"].hi)), "to_extend": min(out, ends["extend"].hi)})
            if q.clashes:                                                # right down and right out they would stand in the ground
                assert all(H.sentence(c.text) for c in q.clashes)
                continue
            node = q.tool_at[0]
            assert np.allclose(q.state.M[node][:3, :3], np.eye(3), atol=1e-6)
            for r in q.rig.rams:
                if "extend" in r.part(-1):
                    continue
                A, B = (np.array(q.state.at(*end)) for end in (r.a, r.b))
                long.setdefault(r.part(-1), []).append(float(np.linalg.norm(A - B)))
    for name, L in long.items():
        assert max(L) < 1.90 * min(L), name                              # a cylinder with one rod gets not quite twice as long


CHOICES = [("compact_4m", dict(tool="bucket")), ("compact_4m", dict(steer="front", to_steer=99.0)), ("compact_4m", dict(wheelbase=2.0, width=1.65, top=2.1)), ("compact_6m", dict(coupler="quick")), ("compact_6m", dict(tool="basket")),
           ("farm_7m", dict(tool="clamp_bale")), ("farm_7m", dict(tool="bale_spikes")), ("farm_7m", dict(wheelbase=2.95, width=2.45, top=2.65)), ("farm_9m", dict(doors="open")), ("farm_old_6m", dict(tool="bucket")),
           ("farm_old_6m", dict(wheelbase=2.40, width=2.25, top=2.5)), ("heavy_12t", dict(tool="jib")), ("heavy_12t", dict(wheelbase=3.6, width=2.65, top=3.05)), ("heavy_23t", dict(tool="hook")), ("heavy_23t", dict(steer="front", to_steer=-99.0))]


@pytest.mark.parametrize("i, choices", CHOICES, ids=lambda c: c if isinstance(c, str) else "-".join(f"{k}_{v}" for k, v in c.items()))
def test_other_pieces_and_other_sizes(i, choices):
    q = lay(i, **choices)
    assert q.clashes == [] and H.hits(q) == [] and loose(q) == []
    assert kit.triangles(F.make(V.change(STARTS[i][1], **{k: v for k, v in choices.items() if not k.startswith("to_")}), "near").parts) <= 60000


def test_it_says_what_it_cannot_do():
    with pytest.raises(ValueError, match="do not reach 20 m") as e:
        V.change(STARTS["compact_4m"][1], arm_height=20.0)
    assert H.sentence(str(e.value))
    with pytest.raises(ValueError, match="tip forward") as e:
        V.change(STARTS["compact_4m"][1], to_raise=62.0, to_tip=-65.0)
    assert H.sentence(str(e.value))
    _sp, said = V.change_said(STARTS["heavy_12t"][1], arm_height=30.0)
    assert said and all(H.sentence(q) for q in said)


@pytest.mark.parametrize("k", range(4))
@pytest.mark.parametrize("kind", KINDS)
def test_any_machine_at_any_pose(kind, k):
    """Any size, tool and pose: it draws, and its body, cab, boom and wheels keep clear of each other."""
    rng = random.Random(f"{kind}-{k}")
    d = next(d for d in F.designs() if d.id == "machine_" + kind)
    for _ in range(40):
        q = F.FRAME.layout(H.anyone(rng, [d], sizes=0.0))
        assert all(H.sentence(c.text) for c in q.clashes), q.clashes
        if not q.clashes:                                                # else a pose it refuses: a tool in the ground
            break
    assert q.clashes == []
    own = [a for a in H.hits(q) if not any(w in a[0] for w in ("LOAD", "BALE", "PALLET", "FORK", "BUCKET", "BASKET", "JIB", "HOOK", "ROPE"))]
    assert own == []


@pytest.mark.parametrize("i", ("compact_6m", "farm_7m"))                   # one that is quick to make and one that is not: the others were looked at by hand (REF-telehandlers.md)
def test_its_surfaces_stay_smooth(i):
    P = drawn(i, "close").parts
    assert kit.triangles(P) <= 200000
    got, _out = smooth_check.check(P)
    painted = [q for q in got if P[q.index].mat == "body"]
    assert len(got) <= 40 and len(painted) <= 20 and max([q.much for q in painted if q.kind != "edge"] or [0]) < 10, "\n".join(q.text() for q in [*painted, *got][:20])


@pytest.mark.parametrize("i", MINE)
def test_no_maker_is_named(i):
    text = STARTS[i][0].lower()
    assert not any(w in text for w in ("jcb", "manitou", "magni", "merlo", "bobcat", "loadall"))
    assert math.isfinite(lay(i).size().height)
