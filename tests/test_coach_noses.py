"""The five detailed noses of passenger trains (task 0905d1): they grow out of their car, nothing comes through them, every choice is drawn."""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("bpy")

from test_coach_looks import drawn, new                                                # noqa: E402
from fresing_render.core import vehicles as V                                          # noqa: E402
from fresing_render.core.vehicles import kit, looks, modular, spec as SP, train_frame as F  # noqa: E402

SPLIT_FROM = "test_coach_looks"
NOSES = {"cab": ("rail_regional_end", 2.10), "cab_tall": ("rail_double_end", 2.10), "cab_flat": ("rail_coach_cab", 1.20), "cab_slope": ("rail_intercity_end", 3.20), "cab_fast": ("rail_fast_end", 5.20)}


@pytest.mark.parametrize("nose", list(NOSES))
def test_a_nose_grows_out_of_its_car(nose):
    """Where they meet, the two are one section: no step in the side that one would see along the train."""
    (p, m), (q, body) = drawn(new(NOSES[nose][0]), nose, "car", "car_double")[::-1][:2]
    if p.module.role != "head":
        (p, m), (q, body) = (q, body), (p, m)
    skin = np.concatenate([x.V for x in m.parts if x.name in ("CAB NOSE", "FRONT APRON")])
    side = np.concatenate([x.V for x in body.parts if x.name == "BODY SIDE"])
    end = side[:, 0].max()
    a, b = skin[(np.abs(skin[:, 0]) < .012) & (skin[:, 1] > 0)], side[(side[:, 0] > end - .02) & (side[:, 1] > 0)]
    outer = lambda P: P[[p[1] >= P[np.abs(P[:, 2] - p[2]) < .03][:, 1].max() - .002 for p in P]]                 # without the edges that turn inwards
    a, b = outer(a), outer(b)
    a, b = a[a[:, 2].argsort()], b[b[:, 2].argsort()]
    for z in np.linspace(max(a[0, 2], b[0, 2]) + .1, min(a[-1, 2], b[-1, 2], 2.9) - .1, 8):
        assert abs(np.interp(z, a[:, 2], a[:, 1]) - np.interp(z, b[:, 2], b[:, 1])) < .012, (nose, z)
    x = np.concatenate([x.V for x in m.parts if x.name == "CAB NOSE"])[:, 0].max()
    assert NOSES[nose][1] - .05 < x < NOSES[nose][1] + .30


@pytest.mark.parametrize("nose", list(NOSES))
def test_nothing_of_the_inside_comes_through_a_nose(nose):
    """The first high-speed nose had its floor and ceiling standing out like fins."""
    from fresing_render.core.vehicles.trains import cab_rail as R
    ((p, m),) = drawn(new(NOSES[nose][0]), nose, level="close")
    sheet = R.SHEETS[nose]
    B = R.nose(sheet, R.Size(sheet, p.v.wide, p.v.high), R.Facts(p.v, sheet), max(0.0, p.v.reach - .20) if p.v.reach < .5 else 0.0)
    for part in m.parts:
        if part.name in ("CAB FLOOR", "CAB CEILING", "CAB WALL", "DESK", "DESK SCREEN", "SEAT", "DISPLAY", "DISPLAY TEXT", "DRIVER"):
            assert B.field(part.V).max() < 0, (nose, part.name)


@pytest.mark.parametrize("nose", list(NOSES))
def test_every_other_choice_of_a_nose_is_drawn_inside_its_limits(nose):
    """The standard one is held by ``test_train_frame``; here what differs from it."""
    sp, n = new(NOSES[nose][0]), 0
    usual = drawn(sp, nose)[0][0].v
    for name in ("lamps", "mask", "cover"):
        for k in next(f for f in V.fields(sp) if f.id == "head_" + name).ids():
            if k == getattr(usual, name):
                continue
            ((_p, m),) = drawn(V.change(sp, **{"head_" + name: k}), nose)
            assert sum(len(q.T) for q in m.parts) <= F.BUDGET["head"][1], (name, k)
            assert all(np.isfinite(q.V).all() and q.mat in looks.KEYS for q in m.parts), (name, k)
            n += 1
    assert n >= 3


def test_the_sign_over_the_screen_says_what_is_chosen():
    seen = {k: sum(len(q.V) for q in drawn(new("rail_regional_end", head_sign=k), "cab", level="close")[0][1].parts if q.name == "DISPLAY TEXT") for k in ("regio", "special", "off")}
    assert seen["off"] == 0 and seen["regio"] > 0 and seen["special"] > 0 and seen["regio"] != seen["special"]


def test_white_in_front_red_behind_on_a_railcar_with_two_cabs():
    lay = F.FRAME.layout(new("rail_diesel_car"))
    heads = [(p, modular.model_of(p, "near", False, F.BUDGET)) for p in lay.pieces() if p.module.id == "cab"]
    assert len(heads) == 2
    for (p, m), end in zip(sorted(heads, key=lambda q: -q[0].at[0]), ("front", "rear")):
        assert {f: sum(q.function == F.LAMPS[end, f] for q in m.lamps) for f in ("white", "red")} == {"white": 3, "red": 2}


@pytest.mark.parametrize("nose", list(NOSES))
def test_the_coupler_is_inside_its_cover(nose):
    """An independent look found it: hood and guide of the coupler stood out of the closed nose."""
    from fresing_render.core.vehicles.trains import cab_rail as R
    ps = F.FRAME.layout(new(NOSES[nose][0], front="auto", head_cover="shut")).pieces()
    h, end = next(p for p in ps if p.module.id == nose), max((p for p in ps if p.module.role == "end"), key=lambda p: p.at[0])
    P = np.concatenate([q.V for q in modular.placed(modular.model_of(end, "near", False, F.BUDGET), end).parts]) - np.array(h.at)
    sheet, v = R.SHEETS[nose], h.v
    c, facts = R.Size(sheet, v.wide, v.high), R.Facts(v, sheet)
    out = R.covered(sheet, c, v)
    assert R.nose(sheet, c, facts, out).field(P).max() < 0 and out < v.reach + .5


@pytest.mark.parametrize("nose", list(NOSES))
def test_nothing_lies_across_the_glass_of_the_cab_door_at_normal(nose):
    """Made plainer, the door's panel came to lie across half of its own window; one saw a wedge of glass."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    p = next(p for p in F.FRAME.layout(new(NOSES[nose][0])).pieces() if p.module.id == nose)
    parts = modular.model_of(p, "near", False, F.BUDGET).parts
    over = [BVHTree.FromPolygons(q.V.tolist(), q.T.tolist()) for q in parts if q.name in ("CAB DOOR", "CAB NOSE")]
    n = bad = 0
    for q in (q for q in parts if q.name == "DOOR GLASS"):
        for a, b, c in q.V[q.T]:
            P, out = (a + b + c) / 3, np.cross(b - a, c - a)
            if np.linalg.norm(out) > 1e-6:
                out *= np.sign(out[1]) * np.sign(P[1]) / np.linalg.norm(out)
                n += 1
                bad += any(t.ray_cast(Vector(P + out * .001), Vector(out), .05)[0] is not None for t in over)
    assert n > 10 and bad == 0


# -- the whole car inside its limit, whatever Random draws (tasks/0976/e): two cabs on four bogies came over it with every piece inside its own
WHOLE = dict(zip(("close", "near", "light"), F.BUDGET["whole"]))


def drawn_by_random(design, seed, level):
    lay = F.FRAME.layout(SP.random_spec(seed, {"design": design}))
    alone = sum(kit.triangles(modular.model_of(p, level, False, F.BUDGET).parts) for p in lay.pieces())
    return alone, modular.joined(lay.pieces(), lay.axle_list(), level, False, F.BUDGET)


@pytest.mark.parametrize("design, seed, level", [("rail_coach", 0, "near"), ("rail_double_end", 2, "near"), ("rail_fast_mid", 5, "near"), ("rail_double_end", 2, "close")])
def test_a_car_from_random_is_inside_the_limit_of_the_whole(design, seed, level):
    alone, m = drawn_by_random(design, seed, level)
    assert alone > WHOLE[level], "no longer a case: look for another seed"
    assert .9 * WHOLE[level] < kit.triangles(m.parts) <= WHOLE[level]


def test_the_app_shows_the_same_and_a_vehicle_inside_the_limit_is_not_touched(tmp_path):
    from fresing_render.core.vehicles import assembly
    for sp, over in ((SP.random_spec(0, {"design": "rail_coach"}), True), (new("rail_coach"), False)):
        lay = F.FRAME.layout(sp)
        w = assembly.put_together(lay.pieces(), lay.axle_list(), lay.size(), *F.FRAME.limits, str(tmp_path), True)
        n = sum(len(a["T"]) for row in w.rows.values() for r in row for tag, a in w.shapes[r.shape].data.items() if tag == (f"near:{r.part}" if r.part else "near"))
        assert n <= WHOLE["near"] and (n > .9 * WHOLE["near"] or not over)
        assert all((" share " in k) == over for k in w.shapes)


def test_each_level_gives_way_by_itself():
    lay = F.FRAME.layout(new("rail_coach"))
    ps = lay.pieces()
    assert modular.fair(ps, lambda p: {"near": 59999 / len(ps)}, F.BUDGET) is ps
    got = modular.fair(ps, lambda p: {"near": 66000 / len(ps), "light": 10}, F.BUDGET)
    assert {p.share for p in got} == {(1, .89, 1)} and not {p.key for p in got} & {p.key for p in ps}

