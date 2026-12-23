"""Task 0852e: "And back again" (a film's lead motions back in one click), the proposed shots' purposes – the close one
chosen with the machine open – and "Use these in the film"."""

import math
import os
import random
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from fresing_render.core import lead_motions as LC  # noqa: E402
from fresing_render.core import shot_rules as R  # noqa: E402

DATA = os.path.join(ROOT, "tests", "data")


# ------------------------------------------------------------------------------------------------ the way back alone
def _names(plan):
    return [(n, round(to, 3), round(t, 3), round(s, 3)) for n, to, t, s, _e in plan]


def test_the_last_one_out_is_the_first_one_back():
    steps = [("Doors", 0, 100, 0, 2, "EASE"), ("Table", 0, 80, 2, 3, "EASE"), ("Spindle", 0, 100, 5, 1, "EASE")]
    assert _names(LC.there_and_back(steps)) == [("Spindle", 0, 6, 1), ("Table", 0, 7, 3), ("Doors", 0, 10, 2)]


def test_two_that_ran_together_go_back_together():
    steps = [("A", 0, 100, 0, 4, "EASE"), ("B", 0, 100, 2, 4, "EASE")]
    assert _names(LC.there_and_back(steps)) == [("B", 0, 6, 4), ("A", 0, 8, 4)]


def test_what_is_back_already_is_left_out():
    assert LC.there_and_back([("A", 0, 100, 0, 2, "EASE"), ("A", 100, 0, 2, 2, "EASE")]) == []
    assert LC.there_and_back([]) == []
    half = LC.there_and_back([("A", 0, 100, 0, 2, "EASE"), ("A", 100, 40, 2, 2, "EASE")])
    assert [(n, to) for n, to, *_ in half] == [("A", 0)]


def test_a_film_that_starts_open_goes_back_to_open():
    assert _names(LC.there_and_back([("Doors", 100, 0, 0, 2, "EASE")])) == [("Doors", 100, 2, 2)]


def test_the_way_back_waits_for_what_else_moves():
    back = LC.there_and_back([("A", 0, 100, 0, 2, "EASE")], busy=[(1.0, 7.0)])
    assert _names(back) == [("A", 0, 7, 2)]


# ------------------------------------------------------------------------------------------------ the shots' rules
def test_the_side_shot_looks_across_the_longest_movement():
    rng = random.Random(852)
    for i in range(500):
        m = R.Model(size=tuple(rng.uniform(0.5, 20) for _ in range(3)), project=f"m{i}", moves=True,
                    travel_az=rng.uniform(0, 360))
        shots = R.propose(m)
        assert not [b for s in shots for b in R.check(s, m)]
        assert [s.purpose for s in shots] == [R.PURPOSE[k][0] for k in R.KINDS]
    still = R.propose(R.Model(size=(2, 2, 2), project="x"))
    assert [s.purpose for s in still] == [R.PURPOSE[k][1] for k in R.KINDS]


def test_the_cuts():
    there_and_back = [(0, 2, False), (2, 4, False), (4, 6, True), (6, 8, True), (8, 10, False), (10, 12, False)]
    assert R.cuts(there_and_back, 12.5) == [(0.0, "hero"), (4, "detail"), (8, "other")]
    assert R.cuts(there_and_back, 12.5, ("hero", "detail")) == [(0.0, "hero"), (4, "detail"), (8, "hero")]
    assert R.cuts([], 5.0, ("hero", "detail")) == [(0.0, "hero")]
    rng = random.Random(1)
    for _ in range(2000):
        moves = [(a, a + rng.uniform(0.2, 6), rng.random() < 0.4) for a in (rng.uniform(0, 30) for _ in range(6))]
        length = max(b for _a, b, _c in moves) + 0.5
        times = [t for t, _k in R.cuts(moves, length)] + [length]
        assert times[0] == 0.0 and (len(times) == 2 or min(b - a for a, b in zip(times, times[1:])) >= R.SHORTEST - 1e-9)


# ------------------------------------------------------------------------------------------------ in Blender
bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, cameras, joints, lead_motions  # noqa: E402
from fresing_render.blender import shot_proposals as SP  # noqa: E402
from fresing_render.blender import tour  # noqa: E402,F401  (first: a set loaded before the tour registers its stops twice)
from fresing_render.blender.tour_sets import film_shots as F  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _import(name, tmp):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, name), quality="draft") == {"FINISHED"}
    SP.forget()
    return sc


@pytest.fixture
def mill(tmp_path, monkeypatch):
    monkeypatch.setattr(SP, "taste_path", lambda: str(tmp_path / "taste.json"))
    sc = _import("test_mill_cabinet.step", tmp_path)
    F.set_up(sc)
    yield sc
    SP.forget()


def _film(sc):
    return sc.fresing.animations[F.FILM_ANIM]


def _places(sc):
    bpy.context.view_layer.update()
    return {o.name: [round(v, 6) for row in o.matrix_world for v in row] for o in sc.objects
            if not o.name.startswith("Shot ")}


def test_one_click_brings_the_film_back(mill):
    a = _film(mill)
    assert bpy.ops.fresing.lead_and_back() == {"FINISHED"}
    assert [(b.lead, b.start) for b in a.blocks] == [(F.DOORS, 0.0), (F.TABLE, 2.0), (F.SPINDLE, 4.0),
                                                     (F.SPINDLE, 6.0), (F.TABLE, 8.0), (F.DOORS, 10.0)]
    animation.bake(mill, a)
    F._check_back(mill)                  # ends where it began, no "jumps" line
    assert bpy.ops.fresing.lead_and_back() == {"CANCELLED"} and len(a.blocks) == 6
    a.blocks[0].start, a.blocks[0].duration = 0.5, 1.0     # an edit of the way out leaves the way back
    assert [b.start for b in a.blocks][3:] == [6.0, 8.0, 10.0]


def test_the_close_shot_sees_the_part_with_the_machine_open(mill):
    """Judged on the machine as it stands the doors are shut and hide the spindle."""
    before = _places(mill)
    values = [joints.get_value(j) for j in mill.fresing.joints]
    cams = SP.propose(mill)
    assert _places(mill) == before and [joints.get_value(j) for j in mill.fresing.joints] == values
    assert [SP.kind_of(c) for c in cams] == list(R.KINDS)
    close = cams[2]
    assert "what moves" in close.name and SP._close_joint(mill, close) == "Spindle"
    for lm in mill.fresing.lead_motions:
        lead_motions.set_position(lm, 100.0)
    bpy.context.view_layer.update()
    mark = cameras.focus_marker(close).matrix_world.translation
    assert SP.shares(mill, close, [tuple(mark)])[2] <= 1.0
    eye = close.matrix_world.translation
    way = mark - eye
    hit, _p, _n, _i, ob, _m = mill.ray_cast(bpy.context.evaluated_depsgraph_get(), eye, way.normalized())
    assert hit
    chain = []
    while ob is not None:
        chain.append(ob.name)
        ob = ob.parent
    assert any(n.startswith("Z.ASM") for n in chain), chain


def test_these_shots_in_the_film(mill):
    a = _film(mill)
    assert bpy.ops.fresing.lead_and_back() == {"FINISHED"}
    SP.propose(mill)
    assert bpy.ops.fresing.shots_to_film() == {"FINISHED"}
    F._check_cuts(mill)
    n = len(a.blocks)
    assert n == 9
    with_replace = [b.start for b in a.blocks if b.kind == "CAMERA"]
    try:
        again = bpy.ops.fresing.shots_to_film()
    except RuntimeError:
        again = {"CANCELLED"}
    assert again == {"CANCELLED"} and len(a.blocks) == n
    assert bpy.ops.fresing.shots_to_film(replace=True) == {"FINISHED"}
    assert [b.start for b in a.blocks if b.kind == "CAMERA"] == with_replace and len(a.blocks) == n


def test_two_shots_do_and_one_does_not(mill):
    cams = SP.propose(mill)
    cameras.remove_camera(cams[1])
    assert bpy.ops.fresing.shots_to_film() == {"FINISHED"}
    assert [SP.kind_of(b.camera) for b in _film(mill).blocks if b.kind == "CAMERA"][:2] == ["hero", "detail"]
    cameras.remove_camera(cams[2])
    assert not bpy.ops.fresing.shots_to_film.poll() or len(SP.film_shots(mill)) < 2


def test_the_names_say_the_purpose_after_a_reopen(mill, tmp_path):
    SP.propose(mill)
    path = str(tmp_path / "p.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    SP.forget()
    bpy.ops.wm.open_mainfile(filepath=path)
    assert set(SP.film_shots(bpy.context.scene)) == set(R.KINDS)
