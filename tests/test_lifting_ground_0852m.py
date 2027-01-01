"""Task 0852m in the app: a proposed lift starts and ends with the load standing, its slings slack; Hang it level; Film
length; a lift proposed before keeps its film. Before this task the first test failed at its first line: the load hung
0.4 m and more above the ground at the first frame."""

from __future__ import annotations

import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_path_app as A  # noqa: E402
import test_lifting_rigging as T  # noqa: E402

registered = T.registered


def _gap(sc, ld):
    from fresing_render.blender import lifting_rig as RG
    return RG.ground_gap(sc, ld, pose=RG.rest_matrix(ld))["gap"]


def _tilt(ld):
    from fresing_render.blender import lifting_rig as RG
    return math.degrees(math.acos(min(1.0, RG.rest_matrix(ld)[2, 2])))


def _lift(short: float = 0.0, film: float = 0.0):
    """The skid on the AT-40, one leg ``short`` m shorter; the lift proposed to a spot beside it."""
    BL, RG, LP, joints, animation = A._mods()
    sc = T._new()
    sc.fresing.lift_film_s = film
    c = T._crane(sc)
    ld = T._skid(sc)
    base = RG.lengths(ld, RG.sling_of(ld))[0]
    if short:
        ld.points[0].length = base - short
    BL._update()
    assert BL.hook_to(sc, c, BL.above_load(sc, ld, rigging=True, crane=c), ld).ok
    RG.hang(sc, c, ld)
    hook = BL.hook_world(sc, c)
    pr = LP.propose(sc, point=(hook[0] + 3.0, hook[1] - 5.0, 0.0))
    assert pr.ok, pr.reason
    return sc, c, ld, pr


def _sling_ends(sc, ld):
    """{sling: its drawn points (world)} as the picture shows them."""
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for r in ld.rig_objects:
        if r.obj is not None and r.obj.name.startswith("FR sling"):
            ev = r.obj.evaluated_get(dg)
            me = ev.to_mesh()
            V = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", V)
            M = np.array(ev.matrix_world)
            out[r.obj.name] = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
            ev.to_mesh_clear()
    return out


@pytest.mark.parametrize("short", [0.0, 0.3])
def test_it_starts_and_ends_standing_and_never_sinks_in(registered, short):
    BL, RG, LP, joints, animation = A._mods()
    from fresing_render.blender import lifting_landing as LG
    sc, c, ld, _pr = _lift(short)
    hung = RG.rest_matrix(ld)
    tilted = _tilt(ld)
    assert tilted > 2.0 if short else tilted < 6.0
    animation.bake(sc, LP.path_anim(sc))
    first, last = sc.frame_start, sc.frame_end
    a, b = LG.span(sc, c)
    for f in (first, last):
        sc.frame_set(f)
        assert abs(_gap(sc, ld)) < 0.005 and _tilt(ld) < 0.1, f
        assert LG.standing(ld)
    # the way between: off the ground only once the crane carries it, never in the ground
    before = None
    for f in sorted({*range(first, int(a) + 12, 6), *range(int(b) - 12, last + 1, 6)}):
        sc.frame_set(f)
        gap = _gap(sc, ld)
        assert gap > -0.01, (f, gap)
        if f < a - 2 or f > b + 2:
            assert gap < 0.02, (f, gap)
        here = RG.rest_matrix(ld)[:3, 3]
        if before is not None and f - before[0] == 6:
            assert np.linalg.norm(here - before[1]) < 0.35, f             # no jump
        before = (f, here)
    # slack at the start: the slings hang lower than a straight line, and keep to hook and shackles
    sc.frame_set(int(a) + 2)
    free = _sling_ends(sc, ld)
    hook = BL.hook_world(sc, c)
    sc.frame_set(first)
    slack = _sling_ends(sc, ld)
    assert BL.hook_world(sc, c)[2] < hook[2] - 0.03
    points = RG.load_points(ld)
    for name, V in slack.items():
        assert np.linalg.norm(points[:, None] - V[None], axis=2).min(axis=1).min() < 0.15, name
        assert np.abs(V - free[name]).max() > 0.02, name
    # Stop: the load hangs as it was hung
    animation.clear_keys(sc)
    BL._update()
    assert np.abs(RG.rest_matrix(ld) - hung).max() < 2e-3
    assert not LG.standing(ld) and all(r.obj.type != "MESH" or r.obj.data.shape_keys is None for r in ld.rig_objects if r.obj)


def test_a_lift_from_before_keeps_its_film(registered, monkeypatch):
    """A lift as a version before this task wrote it: it starts where the load hangs; the film length says why not."""
    BL, RG, LP, joints, animation = A._mods()
    from fresing_render.blender import lifting_film as LF, lifting_landing as LG

    def before(scene, crane, load, rig, point, way):
        hook = LP.hook_target(scene, crane, load, point)
        return way(BL.values(scene, crane), hook), LG.Ends()
    monkeypatch.setattr(LG, "work_out", before)
    sc, c, ld, _pr = _lift()
    a = LP.path_anim(sc)
    assert a.blocks[0].name == "Lift · Hoist clear" and a.blocks[0].lift_ground == ""
    for b in a.blocks:
        b.lift_base, b.lift_least = 0.0, 0.0
    hung = _gap(sc, ld)
    times = [(b.start, b.duration) for b in a.blocks]
    animation.bake(sc, a)
    sc.frame_set(sc.frame_start)
    assert _gap(sc, ld) == pytest.approx(hung, abs=0.02) and hung > 0.2 and not LG.standing(ld)
    sc.fresing.lift_film_s = 90.0
    assert [(b.start, b.duration) for b in a.blocks] == times
    assert LF.state(sc) == ("Propose again to use it.", True)


def test_hung_again_since_it_was_proposed_is_said(registered):
    BL, RG, LP, joints, animation = A._mods()
    sc, c, ld, _pr = _lift()
    ld.points[0].length = 3.6
    RG.hang(sc, c, ld)
    from fresing_render.blender import lifting_landing as LG
    notes = LG.prepare(sc, LP.path_anim(sc), 50)
    assert notes and "Propose again" in notes[0]


def test_hang_it_level_with_one_click(registered):
    BL, RG, LP, joints, animation = A._mods()
    from fresing_render.blender import lifting_level as LV
    sc, c, ld, _pr = _lift(0.3)
    was = LV.tilt_of(ld)
    before = np.array(RG.lengths(ld, RG.sling_of(ld)))
    assert was > 2.0
    assert bpy.ops.fresing.lifting_level() == {"FINISHED"}
    now = np.array(RG.lengths(ld, RG.sling_of(ld)))
    assert LV.tilt_of(ld) <= 1.0 and (now <= before + 1e-6).all()
    d = 3.0 * RG.sling_of(ld).diameter
    assert np.allclose((before - now) / d, np.round((before - now) / d), atol=0.02)      # whole links of its chain
    assert "off level now" in BL.plan(sc).message and "proposed again" in BL.plan(sc).message
    assert not bpy.ops.fresing.lifting_level.poll()       # level: nothing to do
    animation.bake(sc, LP.path_anim(sc))
    sc.frame_set(sc.frame_end)
    assert abs(_gap(sc, ld)) < 0.005


def test_no_lengths_level_a_load_that_hangs_beside_its_points(registered):
    BL, RG, LP, joints, animation = A._mods()
    from fresing_render.blender import lifting_level as LV
    sc, c, ld, _pr = _lift()
    keep = [p.length for p in ld.points]
    for i in reversed(range(1, len(ld.points))):
        ld.points.remove(i)
    with pytest.raises(ValueError, match="One sling cannot level"):
        LV.lengths(sc, c, ld)
    assert ld.points[0].length == keep[0]


def test_film_length_is_one_number_for_the_whole_lift(registered):
    BL, RG, LP, joints, animation = A._mods()
    from fresing_render.blender import lifting_film as LF
    sc, c, ld, _pr = _lift(film=80.0)                                      # (set before the first proposal)
    a = LP.path_anim(sc)
    s = sc.fresing
    own, least, now = LF.numbers(a)
    assert now == pytest.approx(80.0, abs=0.3)
    s.lift_film_s = 5.0
    words, short = LF.state(sc)
    assert short and words == f"Too short for the crane: {math.ceil(least - 0.05)} s is the shortest."
    assert LF.numbers(a)[2] == pytest.approx(least, abs=0.3) and least < own
    for b in a.blocks:
        assert b.duration >= b.lift_least - 1e-3                           # no step faster than the crane can
    # the steps still follow each other without a hole
    ends = sorted({(round(b.start, 2), round(b.start + b.duration, 2)) for b in a.blocks})
    for (_s0, e0), (s1, _e1) in zip(ends, ends[1:]):
        assert s1 == pytest.approx(e0, abs=0.02)
    s.lift_film_s = 0.0
    assert LF.numbers(a)[2] == pytest.approx(own, abs=0.3) and not LF.state(sc)[1]
    s.lift_film_s = 60.0
    animation.bake(sc, a)
    fps = sc.render.fps / sc.render.fps_base
    assert (sc.frame_end - sc.frame_start + 1) / fps == pytest.approx(60.0, abs=0.3)
