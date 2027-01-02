"""Truck winch playback, repeated lifts and refusal before Build (1048b)."""

SECS = 71      # until a run has recorded it (task 1022)
import bpy
import numpy as np
import pytest

import loader_scenes as S
from test_loader_crane import app, at, bones, scene  # noqa: F401 - Blender fixtures
from fresing_render.blender import animation as AN, loader_crane as LC, ops_loader_crane as O, vehicles as B


def test_winch_on_a_straight_truck_checks_first_then_winds_and_resets(scene, monkeypatch):
    from dataclasses import replace
    from fresing_render.core import vehicles as V

    sp = V.change(V.new("truck", design="truck_site"), axles="8x4", body="flat", crane="stiff",
                  crane_at="behind_cab", crane_size="s25", crane_extensions=3)
    root = B.add(scene, sp)
    LC.make_ready(scene, root)
    bpy.context.view_layer.update()
    ob = S.box("Crate", S.beside(root, -1.6, 5.4), (1.2, .8, 1.), .2)
    to = S.on_bed(scene, root, ob, 4.2)
    truck = LC.of(root)
    with monkeypatch.context() as patch:
        short = replace(truck, crane=replace(truck.crane, stock=10.))
        patch.setattr(LC, "of", lambda root: short)
        _, step, why = O.lift(scene, root, ob, to)
        assert "rope" in why and step is None
        assert not len(scene.fresing.animations) and not AN.has_keys(scene)
    have = LC.pieces_of(root)
    slot = B._slot(have["coil"].modifiers[LC.TUBE], "Length")
    full = slot.value
    a, b, why = O.lift(scene, root, ob, to)
    assert not why and len(a.blocks) == 1
    m = LC.work_out(scene, a, b, AN.fps_of(a)).motion
    assert LC.L.is_folded(truck.crane, m.last)
    start = AN.frame_of(a, b.start)
    assert not AN.bake(scene, a)["warnings"]
    i = start + m.marks["there"]
    at(scene, i)
    length = slot.value
    head = np.array(have["head"].matrix_world)
    block = have["block"].matrix_world.translation.copy()
    at(scene, start + m.marks["leaves"] + 70)
    rise = have["block"].matrix_world.translation.z - block.z
    assert rise > 1 and np.allclose(head, have["head"].matrix_world, atol=1e-5)
    assert slot.value - length == pytest.approx(4 * rise, abs=.015)
    for f in range(i, start + m.marks["stands"], 25):
        at(scene, f)
        head, block = (have[k].matrix_world.translation for k in ("head", "block"))
        assert (head.xy - block.xy).length < .001
        assert np.min(np.linalg.norm(bones(have["coil"]) - have["leave"].matrix_world.translation, axis=1)) < .012
    at(scene, scene.frame_end)
    assert np.allclose(S.middle(ob), to, atol=.005)
    at(scene, i)
    AN.clear_keys(scene)
    bpy.context.view_layer.update()
    assert slot.value == pytest.approx(full, abs=.001)


def test_loader_with_winch_stays_open_between_two_picks(scene):
    root = S.truck(scene, "m", crane_tool="winch")
    t = LC.of(root)
    assert t.crane.winch.falls == 1
    ob = S.box("Pump", S.beside(root, -1.6, 4.5), (.7, .6, .7))
    to = S.on_bed(scene, root, ob, 3.4)
    a, _, why = O.lift(scene, root, ob, to)
    assert not why and len(a.blocks) == 1, why
    final = S.beside(root, -2., 4.8)
    a, _, why = O.lift(scene, root, ob, final)
    assert not why and len(a.blocks) == 2, why
    first = LC.work_out(scene, a, a.blocks[0], AN.fps_of(a))
    assert not LC.L.is_folded(t.crane, first.motion.last)
    assert not AN.bake(scene, a)["warnings"]
    at(scene, AN.frame_of(a, a.blocks[1].start))
    assert np.allclose(S.middle(ob), to, atol=.005)
    at(scene, scene.frame_end)
    assert np.allclose(S.middle(ob), final, atol=.005)
    AN.clear_keys(scene)
