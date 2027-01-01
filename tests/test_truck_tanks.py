"""Tanks, cleaning and waste trucks (task 0894e): what is asked for together, what is refused with a sentence, the poses, the colours."""
from __future__ import annotations

import sys
from pathlib import Path

import bpy  # noqa: F401  (brings mathutils)
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import truck_special_sheet as sheet  # noqa: E402
from fresing_render.core.vehicles import truck_frame as F  # noqa: E402
from test_truck_bodies_special import draw, span  # noqa: E402

MADE = ("tank_fuel", "tank_milk", "tank_water", "silo", "vacuum", "sweeper", "gritter", "suction_dig", "glass_bank", "food_waste", "feed", "tank_gas", "refuse_side", "refuse_front", "refuse_crane", "refuse_drum")
AT_WORK = "crane_pose=work crane_turn=0 "


@pytest.mark.parametrize("i", MADE)
def test_ready_ones_and_zones(i):
    """At least six ready ones, each with choices the body has; every zone it names is on a piece in one of its states."""
    m = F.module("body", i)
    assert len(m.ready) >= 6 and len({r.id for r in m.ready}) == len(m.ready)
    known = {f.id: {o.id for o in f.options} for f in m.fields if f.sort == "one"}
    for r in m.ready:
        for k, x in r.choose.items():
            assert k in known and x in known[k], (i, r.id, k, x)
    seen = set()
    for own in [{}] + [dict(r.choose) for r in m.ready] + [{f.id: o.id} for f in m.fields if f.sort == "one" for o in f.options[1:]]:
        seen |= {p.zone for p in draw(m, own, m.length[3], "near")[1].parts}
    assert {{"vessel": 4, "second": 5, "works": 6}[k] for k in m.painted} <= seen, (i, sorted(seen))


@pytest.mark.parametrize("i", MADE)
def test_every_choice_shows(i):
    """A choice nobody can see is no choice: each option changes what is drawn, at the usual length."""
    m = F.module("body", i)
    memo = {}

    def look(own, level="near"):
        k = (level, *sorted(own.items()))
        if k not in memo:
            memo[k] = [(p.name, p.mat, p.zone, len(p.T), round(float(p.V.sum()), 3)) for p in draw(m, own, m.length[3], level)[1].parts]
        return memo[k]
    fields = [f for f in m.fields if f.sort == "one" and f.options[0].id != "auto"]
    for f in fields:
        for o in f.options[1:]:
            if look({f.id: o.id}) != look({}) or look({f.id: o.id}, "close") != look({}, "close"):
                continue
            others = [{g.id: q.id} for g in fields if g.id != f.id for q in g.options[1:]]                        # shown only together with another choice
            assert any(look({**w, f.id: o.id}) != look(w) for w in others), (i, f.id, o.id)


def says(text):
    with pytest.raises(ValueError) as e:
        sheet.spec(text)
    return str(e.value)


def test_a_container_hangs_from_the_trucks_own_crane():
    assert "crane" in says("refuse_crane pose=work crane=none")
    sheet.spec(f"refuse_crane pose=work crane_size=l {AT_WORK}crane_reach=5.3 crane_lift=9")
    assert "middle" in says(f"refuse_crane pose=work crane_size=l {AT_WORK}crane_reach=7.5 crane_lift=9")
    assert "crane" in says("glass_bank pose=work crane=none")
    sheet.spec(f"glass_bank pose=work {AT_WORK}crane_reach=5 crane_lift=7")


def test_the_hook_above_the_frame_includes_the_cranes_mount():
    from fresing_render.core.vehicles.cranes import _numbers as N
    sp, _ = sheet.spec(f"glass_bank pose=work {AT_WORK}crane_reach=5 crane_lift=7")
    lay = F.FRAME.layout(sp)
    v = lay.crane_v
    assert lay.crane_z > 0
    assert lay.body_values().hook[2] + lay.frame_z == pytest.approx(N.plan(v).tip[1] - N.hang(v) + v.frame_z, abs=.0001)


def test_a_stiff_crane_on_a_tipping_body_is_refused():
    assert "tipper" in says("glass_bank crane=stiff crane_pose=work")


def test_the_arm_reaches_the_kerb_on_the_side_asked_for():
    m = F.module("body", "refuse_side")
    for kerb, s in (("right", -1), ("left", 1)):
        mo = draw(m, {"pose": "grab", "kerb": kerb}, 6.6, "near")[1]
        bin_ = np.concatenate([p.V for p in mo.parts if p.name.startswith("WASTE BIN")])
        assert 1.8 < s * bin_[:, 1].mean() < 3.6, kerb


def test_the_bin_and_the_container_stand_on_the_road_and_empty_into_the_hopper():
    m = F.module("body", "refuse_side")
    v, mo = draw(m, {"pose": "grab"}, 6.6, "near")
    z = min(p.V[:, 2].min() for p in mo.parts if p.name.startswith("WASTE BIN"))
    assert -1.30 < z < -.80                                                        # the road lies about 1.05 m under the frame's top
    mo = draw(m, {"pose": "lift"}, 6.6, "near")[1]
    assert min(p.V[:, 2].min() for p in mo.parts if p.name.startswith("WASTE BIN")) > 1.5
    m = F.module("body", "refuse_front")
    for pose, lo, hi in (("grab", -1.15, -.95), ("lift", 3.0, 5.0)):
        mo = draw(m, {"pose": pose}, 7.0, "near")[1]
        z = min(p.V[:, 2].min() for p in mo.parts if p.name == "DUMPSTER SIDE")
        assert lo < z < hi, (pose, z)


def test_the_front_loaders_arms_pass_over_the_cab():
    sp, _ = sheet.spec("refuse_front")
    la = F.FRAME.layout(sp)
    v = la.body_values()
    from fresing_render.core.vehicles.bodies.refuse_more import front_shape
    assert front_shape(v).over - .14 > v.cab_roof - v.frame_z and front_shape(v).x < -v.nose
    assert la.size().height <= 4.0


@pytest.mark.parametrize("i", ("suction_dig", "food_waste", "refuse_side", "refuse_drum"))
def test_tipped_goes_up_and_clears_the_road(i):
    m = F.module("body", i)
    pose = next(o.id for f in m.fields if f.id == "pose" for o in f.options if o.id in ("tipped", "tip"))
    down, up = (span(draw(m, own, m.length[3], "near")[1]) for own in ({}, {"pose": pose}))
    assert up[1][2] > down[1][2] + .8 and up[0][2] > -1.05


# ---------------------------------------------------------------- the second AI's findings (0976/b)
KINDS = ("tank_fuel", "tank_milk", "tank_water", "silo", "vacuum", "sweeper", "gritter", "suction_dig", "glass_bank", "food_waste", "feed", "tank_gas",
         "refuse_side", "refuse_front", "refuse_crane", "refuse_drum", "refuse")


def the_body(kind):
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import truck_frame as F
    from truck_special_sheet import spec
    lay = F.FRAME.layout(spec(kind)[0])
    return F, V, next(p for p in lay.pieces() if p.kind == "body")


@pytest.mark.parametrize("kind", KINDS)
def test_the_body_stands_there_far_away_too(kind):
    """The refuse truck with crane was a bare chassis at Far. A few boxes: at most 44 triangles."""
    from fresing_render.core.vehicles import bake
    F, _V, p = the_body(kind)
    got = bake.bake_piece(p, F.BUDGET, F.FAR["body"], levels=("near",))
    assert "far" in got, "nothing is left of it far away"
    assert 12 <= len(got["far"]["V"]) // 3 <= F.FAR["body"] == 44
    far = np.asarray(got["far"]["V"], float).reshape(-1, 3)
    assert np.ptp(far[:, 0]) > .75 * p.v.length and np.ptp(far[:, 1]) > 1.4 and np.ptp(far[:, 2]) > .9              # nearly as long as it is, and no plate


@pytest.mark.parametrize("kind", KINDS)
def test_on_the_road_nothing_is_wider_than_the_body_says(kind):
    """The suction excavator's feet stood 2.63 m wide; levers and bolts of the rear loaders stood out too."""
    F, V, p = the_body(kind)
    m = F.module("body", kind)
    wide = {q.name: round(2 * float(np.abs(q.V[:, 1]).max()), 3) for q in V.modular.model_of(p, "close", False, F.BUDGET).parts}
    assert m.width(p.v) <= 2.55 and {n: w for n, w in wide.items() if w > m.width(p.v) + .008} == {}
