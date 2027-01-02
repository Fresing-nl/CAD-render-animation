"""Ready moves and ready sequences of vehicles (task 0884j), in Blender without a window: measured on the parts Blender moves."""

SECS = 86      # until a run has recorded it (task 1022)

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import tour  # noqa: E402,F401  (before a file of tour_sets)
from fresing_render.blender import (animation, ops_vehicle_moves as OM, vehicle_combos as VC,  # noqa: E402
                                    vehicle_moves as VM, vehicle_rig as VR, vehicle_scenes as VS, vehicles as V, workspaces)
from fresing_render.blender.tour_sets import trailers as T, vehicle_moves as S  # noqa: E402
from fresing_render.core import vehicle_moves as M  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    workspaces.switch(sc, "All functions")
    T.yard(sc)
    return sc


def places(scene):
    bpy.context.view_layer.update()
    return {o.name: np.array(o.matrix_world) for o in scene.objects}


def apart(a, b):
    return max(float(np.abs(a[n] - b[n]).max()) for n in a if n in b)


# ------------------------------------------------------------------------------------------------------------ the list itself

def test_every_row_of_the_table_is_plain_data():
    ids = [k.id for k in M.TABLE]
    assert len(ids) == len(set(ids))
    assert set(M.OPENS) <= set(ids)
    for q in M.SEQUENCES:
        assert q.asks in ("", "trailer", "wall", "machine") and q.id in VS._MAKE
        for n in q.needs:
            assert set(n.split("|")) <= set(ids), q.id


@pytest.mark.parametrize("node, ident", [("door_rl", "rear_doors"), ("door_fr", "cab_doors"), ("door_slide", "sliding_door"), ("ramp_l", "ramps"), ("side_rear", "tailgate"),
                                         ("curtain_l", "curtain"), ("outrigger_fl", "outriggers"), ("neck", "neck")])
def test_a_part_is_known_by_its_name(node, ident):
    assert M.known(node).id == ident


def test_an_unknown_part_still_gets_a_name():
    assert M.known("whatsit_3") is None and M.plain("whatsit_3") == "Whatsit 3"


# ---------------------------------------------------------------------------------------------------------------- one vehicle

@pytest.mark.parametrize("kind, choices, wants", [
    ("semi_tipper", {}, {"tip", "tailgate", "legs"}), ("semi_low", {}, {"ramps", "legs"}), ("semi_low", {"design": "semi_low_deep", "front": "goose_off"}, {"neck"}),
    ("semi_reefer", {"design": "semi_reefer_town"}, {"rear_doors", "tail_lift", "legs"}), ("truck", {"body": "box", "rear": ("tail_lift",)}, {"tail_lift", "rear_doors", "cab_doors"}), ("truck", {"body": "tractor"}, set())])
def test_moves_go_there_and_back(scene, kind, choices, wants):
    top = T._vehicle(scene, kind, (0, 0), **choices)
    before = places(scene)
    rig = VM.make(scene, top)
    assert apart(before, places(scene)) < 4e-4, "making them moved something"
    got = dict(VM.moves_of(scene, rig))
    assert wants <= set(got), got.keys()
    rest = {n: m.position for n, m in got.items()}
    for n, lm in got.items():
        lm.position = 100.0 if rest[n] < 50 else 0.0
        assert apart(before, places(scene)) > 0.004, f"{n} moves nothing"
        lm.position = rest[n]
        assert apart(before, places(scene)) < 4e-4, f"{n} does not come back"
    assert len({m.name for m in got.values()}) == len(got) and all(len(n) < 48 for n in (m.name for m in got.values()))


def test_made_again_keeps_the_sliders_and_adds_nothing(scene):
    rig = VM.make(scene, T._vehicle(scene, "semi_low", (0, 0)))
    VM.move(scene, rig, "ramps").position = 60.0
    n, there = (len(scene.fresing.joints), len(scene.fresing.lead_motions)), places(scene)
    rig = VM.make(scene, rig.top)
    assert (len(scene.fresing.joints), len(scene.fresing.lead_motions)) == n
    assert VM.move(scene, rig, "ramps").position == pytest.approx(60.0, abs=1e-3)
    now = places(scene)
    parts = [o.name for o in V._own_objects(rig.top)]
    assert apart({p: there[p] for p in parts}, now) < 1e-4


def test_removed_it_stands_as_it_was_made(scene):
    top = T._vehicle(scene, "semi_reefer", (0, 0), design="semi_reefer_town")
    before = places(scene)
    rig = VM.make(scene, top)
    VM.move(scene, rig, "tail_lift").position = 100.0
    VM.remove(scene, rig)
    assert not VM.moves_of(scene, VR.of_top(scene, top)) and not VM.listed(scene)
    assert apart(before, places(scene)) < 1e-4


def test_the_ram_stays_on_its_pin_while_the_body_tips(scene):
    rig = VM.make(scene, T._vehicle(scene, "semi_tipper", (0, 0)))
    far, body = S._doors(rig), S._own(rig, "tip")
    last, foot = S._own(rig, f"ram_{far['of']}"), S._own(rig, "ram")
    lengths = []
    for p in range(0, 101, 10):
        VM.move(scene, rig, "tip").position = p
        bpy.context.view_layer.update()
        a = np.array(body.matrix_world) @ [*far["on_body"], 1.0]
        b = np.array(last.matrix_world) @ [*far["head"], 1.0]
        assert np.linalg.norm(a - b) < 0.02, p
        lengths.append(np.linalg.norm(a[:3] - np.array(foot.matrix_world)[:3, 3]))
    assert all(b > a for a, b in zip(lengths, lengths[1:])) and lengths[-1] > 2.0 * lengths[0]


# ------------------------------------------------------------------------------------------------------------- in the way

def test_a_wall_behind_the_doors_is_named(scene):
    top = T._vehicle(scene, "semi_box", (0, 0))
    rig = VM.make(scene, top)
    lm = VM.move(scene, rig, "rear_doors")
    assert VM.in_the_way(scene, rig, lm) is None
    _f, r, _w = VC._ends(scene, rig)
    x = float((np.array(rig.top.matrix_world @ VR.frame(rig)) @ [r, 0, 0, 1])[0])
    T.boxes(scene, "Test wall", [(x - 1.1, 0.0, 0.0, 0.4, 12.0, 5.0)], (.5, .5, .5))
    bpy.context.view_layer.update()
    before = places(scene)
    got = VM.in_the_way(scene, rig, lm)
    assert got is not None and "Test wall" in got.words and "rear door" in got.words.lower() and 5 < got.at < 100
    assert apart(before, places(scene)) < 1e-6 and lm.position == 0.0


def test_ground_that_rises_under_the_ramps_is_named(scene):
    rig = VM.make(scene, T._vehicle(scene, "semi_low", (0, 0)))
    lm = VM.move(scene, rig, "ramps")
    assert VM.in_the_way(scene, rig, lm) is None
    _f, r, _w = VC._ends(scene, rig)
    x = float((np.array(rig.top.matrix_world @ VR.frame(rig)) @ [r, 0, 0, 1])[0])
    T.boxes(scene, "Test kerb", [(x - 2.0, 0.0, 0.0, 2.0, 6.0, 0.35)], (.5, .5, .5))
    bpy.context.view_layer.update()
    got = VM.in_the_way(scene, rig, lm)
    assert got is not None and "Test kerb" in got.words


def test_the_doors_wait_for_the_tail_lift(scene):
    rig = VM.make(scene, T._vehicle(scene, "semi_reefer", (0, 0), design="semi_reefer_town"))
    doors, lift = VM.move(scene, rig, "rear_doors"), VM.move(scene, rig, "tail_lift")
    assert "tail lift" in VM.in_the_way(scene, rig, doors).words
    lift.position = 52.0
    assert VM.in_the_way(scene, rig, doors) is None


def test_the_film_names_the_wall_and_the_second(scene):
    top = T._vehicle(scene, "semi_box", (0, 0))
    rig = VM.make(scene, top)
    a, b = VM.step(scene, VM.move(scene, rig, "rear_doors"), 100.0)
    animation.bake(scene, a)
    assert VM.in_the_film(scene, a) == []
    animation.clear_keys(scene)
    _f, r, _w = VC._ends(scene, rig)
    x = float((np.array(rig.top.matrix_world @ VR.frame(rig)) @ [r, 0, 0, 1])[0])
    T.boxes(scene, "Test wall", [(x - 1.1, 0.0, 0.0, 0.4, 12.0, 5.0)], (.5, .5, .5))
    animation.bake(scene, a)
    (name, at, got), = VM.in_the_film(scene, a)
    assert "Test wall" in got.words and b.start < at < b.start + b.duration


# ------------------------------------------------------------------------------------------------------------- the panel

def test_the_buttons(scene):
    top = T._vehicle(scene, "semi_low", (0, 0))
    assert [q.id for q in VS.offered(scene, top)] == ["load_low", "open"]
    op = bpy.ops.fresing
    assert op.moves_find("EXEC_DEFAULT", vehicle=top.name) == {"FINISHED"}
    rig = VM.rig_of(scene, top)
    lm = VM.move(scene, rig, "ramps")
    assert op.moves_step("EXEC_DEFAULT", vehicle=rig.top.name, move="ramps") == {"FINISHED"}
    assert op.moves_step("EXEC_DEFAULT", vehicle=rig.top.name, move="ramps") == {"FINISHED"}
    a = animation.active(scene)
    assert [(b.lead, round(b.lead_to)) for b in a.blocks] == [(lm.name, 100), (lm.name, 0)]
    assert op.moves_check("EXEC_DEFAULT", vehicle=rig.top.name) == {"FINISHED"} and OM.SAID[rig.uid][0] is False
    assert op.moves_remove("EXEC_DEFAULT", vehicle=rig.top.name) == {"FINISHED"} and not VM.listed(scene)


def test_a_street_only_the_chosen_one_works(scene):
    others = [T._vehicle(scene, "semi_box", (0, y)) for y in (20, 40)]
    pair = S._pair(scene, (0.0, 0.0), "semi_tipper")
    at = [np.array(o.matrix_world) for o in others]
    a, _said = VS.build(scene, "tip", pair[1])
    animation.bake(scene, a)
    scene.frame_set(scene.frame_end)
    assert all(np.abs(np.array(o.matrix_world) - m).max() < 1e-6 for o, m in zip(others, at))
    assert pair[0].matrix_world.translation.x > 30.0
