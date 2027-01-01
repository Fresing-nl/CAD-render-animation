"""Scissor lifts and the mast lift (task 0891d, part C): as big as the real ones (``tasks/0891/REF-scissors.md``), whole at both ends of every move, rollers on their rails."""
import os
import random
import sys

import machine_hits as H
import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import kit, machine_frame as F, modular as M
from fresing_render.core.vehicles.machine_kinds import scissors as KIND

STARTS = {i: (m.id, more) for m in KIND.MODULES for i, (label, more) in m.starts.items()}
KINDS = ("scissor", "scissor_old", "scissor_rough", "mast_lift")
# design, size -> width, height with the railing up, height of the floor when it is up, the platform's length (makers' data sheets; the mast lift's own height)
REAL = {("scissor", "6"): (.81, 2.00, 5.64, 1.88), ("scissor", "8"): (1.17, 2.26, 7.92, 2.26), ("scissor", "10"): (1.17, 2.39, 9.75, 2.26), ("scissor", "12"): (1.19, 2.54, 11.75, 2.26), ("scissor_old", "8"): (1.22, 2.12, 7.92, 2.21),
        ("scissor_rough", "10"): (2.36, 2.71, 10.06, 3.80), ("scissor_rough", "13"): (2.36, 2.93, 13.11, 3.80), ("scissor_rough", "16"): (2.36, 3.15, 16.15, 3.80), ("mast_lift", "4"): (.75, 1.78, 4.47, .89), ("mast_lift", "6"): (.80, 1.98, 6.02, .89)}


def new(design, **more):
    return V.new("scissor", design="machine_" + design, **more)


def lay(sp, **pose):
    return F.FRAME.layout({**sp, **{f"to_{k}": v for k, v in pose.items()}})


def most(q, move):
    return next(m.hi for m in q.rig.moves if m.id == move)


def start(name):
    design, more = STARTS[name]
    return new(design, **more)


def drawn(q, level="near"):
    return [(pc, M.placed(M.model_of(pc, level, False, F.BUDGET), pc).parts) for pc in q.pieces()]


def test_the_starts_are_there_and_not_offered_yet():
    assert list(STARTS) == ["scissor_6m", "scissor_10m", "scissor_old_8m", "scissor_rough_13m", "scissor_rough_16m", "mast_6m"]
    for name in STARTS:
        assert V.problems(start(name)) == [] and not V.design_of(start(name)).offered


@pytest.mark.parametrize("design,size", REAL)
def test_as_big_as_the_real_one(design, size):
    w, h, up, long = REAL[design, size]
    q = lay(new(design, size=size))
    s = q.size()
    assert q.clashes == [] and abs(q.width / w - 1) < .005 and abs(s.width / w - 1) < .01 and abs(s.height / h - 1) < .03, s
    floor = q.state.at(*q.rig.head)[2]
    assert abs(floor + most(q, "lift") - up) < .02
    pc = next(p for p in q.pieces() if p.module.id in ("scissor_deck", "scissor_old_deck", "scissor_rough_deck", "mast_deck"))
    assert abs((pc.v.long + (.034 if design == "mast_lift" else 0)) / long - 1) < .03                 # (that one is measured with its front plate)


@pytest.mark.parametrize("name", STARTS)
def test_whole_at_both_ends_of_every_move(name):
    sp = start(name)
    q = lay(sp)
    for m in q.rig.moves:
        for x in (m.lo, m.hi):
            one = lay(sp, **{m.id: x})
            assert H.hits(one) == [] and H.loose(one) == [], (m.label, x)


@pytest.mark.parametrize("design,size", [k for k in REAL if k not in {("scissor", "6"), ("scissor", "10"), ("scissor_old", "8"), ("scissor_rough", "13"), ("scissor_rough", "16"), ("mast_lift", "6")}])
def test_the_other_sizes_are_whole_down_and_up(design, size):
    sp = new(design, size=size)
    up = {m.id: m.hi for m in lay(sp).rig.moves if m.id != "steer"}
    for pose in ({}, up):
        q = lay(sp, **pose)
        assert q.clashes == [] and H.hits(q) == [] and H.loose(q) == [], pose


@pytest.mark.parametrize("name", STARTS)
def test_triangles(name):
    q = lay(start(name))
    for level, top in (("close", 200000), ("near", 60000), ("light", 6000)):
        assert sum(kit.triangles(M.model_of(pc, level, False, F.BUDGET).parts) for pc in q.pieces()) < top, level


@pytest.mark.parametrize("name", [s for s in STARTS if s != "mast_6m"])
def test_the_rollers_stay_on_their_rails(name):
    """At every height: the low rollers on the chassis, the high ones under the platform, on the same line, level."""
    sp = start(name)
    seen = []
    for share in np.linspace(0, 1, 9):
        q = lay(sp, lift=share * most(lay(sp), "lift"), **({"legs": 0.0} if "rough" in name else {}))
        deck, got = q.state.at("platform", (0, 0, 0))[2], []
        for pc in q.pieces():
            if pc.module.id == "scissor_roller":
                x, y, z = (lambda V_: (V_.min(0) + V_.max(0)) / 2)(M.placed(M.model_of(pc, "close", False, F.BUDGET), pc).parts[0].V)
                got.append((0.0 if pc.node == "scissor_1b" else 1.0, y, z - (0 if pc.node == "scissor_1b" else deck)))
        assert len(got) == 4 and abs(q.state.at("platform", (1.0, 0, 0))[2] - deck) < 1e-6
        seen.append(sorted(got, key=lambda t: t[:2]))
    assert all(np.allclose(s, seen[0], atol=.002) for s in seen), seen


@pytest.mark.parametrize("name", STARTS)
def test_the_height_said_is_the_height_drawn(name):
    sp = start(name)
    for share in (0.0, .5, 1.0):
        q = lay(sp, lift=share * most(lay(sp), "lift"))
        assert abs(max(p.V[:, 2].max() for pc, ps in drawn(q) for p in ps) - q.size().height) < .08, share


@pytest.mark.parametrize("name", STARTS)
def test_the_cylinders_can_be_built(name):
    """Every cylinder is longer closed than one of its tubes, and no longer open than they reach together."""
    q = lay(start(name))
    for c in q.mechanism()["cylinders"]:
        assert 0 < c["shortest"] < c["longest"] < c["shortest"] * (1 + .93 * max(c["tubes"] - 1, 1)), c


def test_the_plates_come_down_as_soon_as_it_goes_up():
    for name in ("scissor_6m", "scissor_10m", "mast_6m"):
        sp = start(name)
        low = [min(p.V[:, 2].min() for pc, ps in drawn(lay(sp, lift=x)) for p in ps if p.name == "POTHOLE PLATE") for x in (0.0, .2, 2.0)]
        assert low[0] > .05 and .010 < low[1] < .035 and abs(low[1] - low[2]) < 1e-6, (name, low)


@pytest.mark.parametrize("name", ("scissor_rough_13m", "scissor_rough_16m"))
def test_the_legs_lift_it_off_its_wheels(name):
    sp = start(name)
    for share, up in ((0.0, False), (60.0, False), (100.0, True)):
        q = lay(sp, legs=share)
        got = drawn(q)
        feet = min(p.V[:, 2].min() for pc, ps in got if pc.module.id == "scissor_leg_foot" for p in ps)
        tyres = min(p.V[:, 2].min() for pc, ps in got if pc.kind in ("wheel", "tyre") for p in ps)
        assert (abs(feet) < .002 and .10 < tyres < .20) if up else (feet > .03 and abs(tyres) < .02), (share, feet, tyres)


def test_the_tallest_goes_up_on_its_legs_only():
    sp = start("scissor_rough_16m")
    said = [c.text for c in lay(sp, lift=12.0, legs=0.0).clashes]
    assert any("legs" in t for t in said) and all(H.sentence(t) for t in said)
    assert lay(sp, lift=12.0, legs=100.0).clashes == [] and lay(sp, lift=6.0, legs=0.0).clashes == []
    assert lay({**sp, "stand": "up"}).clashes == []


@pytest.mark.parametrize("design,high", [("scissor", 20.0), ("mast_lift", 12.0)])
def test_too_high_is_refused_in_words(design, high):
    with pytest.raises(ValueError, match="goes up to") as e:
        new(design, arm_height=high)
    assert H.sentence(str(e.value))


@pytest.mark.parametrize("design", KINDS)
def test_a_wider_longer_one_is_whole_too(design):
    sp = new(design)
    q = lay(sp)
    for k, x in (("wheelbase", .90), ("wheelbase", 1.12), ("width", 1.12)):
        try:
            one = V.change(sp, **{k: round(getattr(q, k) * x, 2)})
        except ValueError as e:
            assert H.sentence(str(e)), e
            continue
        L = lay(one)
        assert H.hits(L) == [] and H.loose(L) == [], (k, x)


@pytest.mark.parametrize("design", KINDS)
def test_poses_by_chance(design):
    rng = random.Random(891)
    for _ in range(4):
        L = F.FRAME.layout(H.anyone(rng, [d for d in F.designs() if d.id == "machine_" + design]))
        if L.clashes:
            assert all(H.sentence(c.text) for c in L.clashes)
            continue
        assert H.hits(L) == [], L.pose


def test_the_mast_s_sections_all_go_the_same_way():
    sp = start("mast_6m")
    q = lay(sp, lift=5.0)
    z = [q.state.at(f"mast_{k}", (0, 0, 0))[2] for k in range(2, 6)] + [q.state.at("platform", (0, 0, 0))[2]]
    assert np.allclose(np.diff([0.0, *z]), 1.0, atol=1e-6)
    chains = [ln for ln in lay(sp).mechanism()["lines"] if ln["name"].startswith("Chain")]
    assert len(chains) == 4 and all(c["keeps"] for c in chains)


@pytest.mark.parametrize("name", [s for s in STARTS if s != "scissor_rough_16m"])                       # (that one has the shapes of the 13 m one)
def test_smooth_close_up(name):
    """No more than a few places where the light breaks, no hard one (``tools/smooth_check.py`` looks at the whole machine; here every shape once)."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
    import smooth_check
    once = {id(m): (pc, m) for pc in lay(start(name)).pieces() if pc.kind not in ("line", "tyre") for m in [M.model_of(pc, "close", False, F.BUDGET)]}
    faults, _out = smooth_check.check([p for pc, m in once.values() for p in M.placed(m, pc).parts])
    assert len(faults) < 20 and not [f.text() for f in faults if f.kind == "light" and f.much > 10], [f.text() for f in faults[:6]]
