"""Task 0858f in Blender, by the independent tester: the app's two example scenes as a user would try to break them. The drawn legs
are measured in Blender's matrices (``multi_sea_scenes.look``)."""

from __future__ import annotations

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import multi_sea_scenes as M  # noqa: E402
import sea_winch_scenes as W  # noqa: E402
from multi_sea_scenes import NEAR  # noqa: E402
from test_lifting_sea import registered  # noqa: E402,F401

SPLIT_FROM = "test_lifting_multi_sea_independent"


@pytest.mark.parametrize("mode", ["OFF", "PASSIVE", "ACTIVE"])
def test_one_ship_every_leg_in_every_picture(mode):
    from fresing_render.blender import winch_sea as WS
    sc, it = M.example(False, "OFF")
    for c in M.cranes(sc, it):
        c.winch.unit_stroke, c.winch.unit_period, c.winch.modes = 2.0, 20.0, {"passive", "active"}
    WS.set_mode(sc, M.cranes(sc, it)[1], mode)
    assert [c.sea_mode for c in M.cranes(sc, it)] == [mode, mode]
    assert M.build(sc, it) == []
    m = M.look(sc, it)
    assert np.abs(m["leg"]).max() < NEAR
    assert np.abs(np.diff(m["load"][:, 2, 3])).max() < 0.08


@pytest.mark.parametrize("fps,seconds", [("24", 12.0), ("60", 5.0), ("25", 2.0)])
def test_ship_and_quay_every_leg_in_every_picture(fps, seconds):
    sc, it = M.example(True)
    assert M.build(sc, it, seconds, fps) == []
    m, h = M.look(sc, it), M.hangs(sc, it)
    assert np.abs(m["leg"][h]).max() < NEAR, "a leg that hangs is longer or shorter than it is"
    z = m["load"]
    assert np.abs(z[:int(fps) - 2] - z[0]).max() < 1e-3, "the beam moves on the quay before it is lifted"
    assert np.abs(z[-int(fps):] - z[-1]).max() < 1e-3, "the beam moves on the quay after it was set down"


def test_propose_at_a_leaning_frame_is_the_still_sea_s():
    """Joint values, lead motions, the table and the hooks' drops: the same as with the sea off."""
    from fresing_render.blender import joints, lifting_multi as ML, lifting_multi_sea as MS, vessel_motion as VM

    def stored():
        it = M.first(sc)
        out = {"j " + j.name: [joints.get_value(j)] for j in sc.fresing.joints}
        out.update({f"m {m.name} {i}": [r.v0, r.v1, r.start, r.end] for m in sc.fresing.lead_motions for i, r in enumerate(m.rows)})
        out.update({"d " + r.crane: [r.drop] for r in it.cranes})
        for e in MS._empties(sc, it):
            for fc in e.animation_data.drivers:
                if not fc.data_path.startswith("delta"):
                    out[f"t {fc.data_path} {fc.array_index}"] = np.ravel([tuple(k.co) for k in fc.keyframe_points])
        return out

    def sea(on):
        VM.settings(sc).enabled = on
        VM.changed(sc)
        M.quiet(sc)
    sc, it = M.example(True)
    poses = ML.saved_poses(it)
    sea(False)
    ML.propose(sc, it, poses)
    want = stored()
    sea(True)
    root = M.cranes(sc, M.first(sc))[0].root

    def lean(f):
        sc.frame_set(f)
        return root.matrix_world.to_3x3().col[2].normalized().z
    M.slide(sc, M.first(sc), 50.0)
    f = min(range(1, 250, 4), key=lean)
    assert math.degrees(math.acos(lean(f))) > 2.0
    ML.propose(sc, M.first(sc), poses)
    sea(False)
    got = stored()
    assert set(got) == set(want)
    bad = {k: float(np.abs(np.subtract(got[k], want[k])).max()) for k in want if np.shape(got[k]) != np.shape(want[k])
           or np.abs(np.subtract(got[k], want[k])).max() > 1e-3}
    assert not bad


def test_the_slider_moved_and_the_frame_changed_while_posing(tmp_path):
    from fresing_render.blender import lifting
    sc, it = M.example(True)
    for f, p in ((1, 40.0), (90, 60.0), (33, 25.0)):
        sc.frame_set(f)
        M.slide(sc, it, p)
        assert np.abs(M.look(sc, it, range(1, 200, 9))["leg"]).max() < NEAR
    was = M.look(sc, it, range(1, 200, 30))["load"]
    sc.frame_set(77)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "a.blend"))
    lifting.forget()
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "a.blend"))
    sc = bpy.context.scene
    M.quiet(sc)
    assert np.abs(M.look(sc, M.first(sc), range(1, 200, 30))["load"] - was).max() < 1e-4


def winch_of_one_fails(what):
    """Both winches Passive on one ship; then the second crane's own numbers no longer allow it."""
    from fresing_render.blender import winch_sea as WS
    sc, it = M.example(False, "OFF")
    a, b = M.cranes(sc, it)
    for c in (a, b):
        c.winch.unit_stroke, c.winch.unit_period, c.winch.modes = 2.0, 20.0, {"passive", "active"}
    WS.set_mode(sc, a, "PASSIVE")
    if what == "a number":
        b.winch.unit_stroke = 0.0
    else:
        b.winch.modes = {"active"}
    M.quiet(sc)
    return sc, it


@pytest.mark.parametrize("what", ["a number", "the mode"])
def test_build_when_only_one_winch_can_work(what):
    """FAULT: KeyError in winch_sea._together (the mate's hoist is not in _FILM: only winches that work are)."""
    sc, it = winch_of_one_fails(what)
    notes = M.build(sc, it)
    assert notes
    assert np.abs(M.look(sc, it, range(1, sc.frame_end, 10))["leg"]).max() < NEAR


def test_posing_when_only_one_winch_can_work():
    """FAULT: the first winch gives rope alone: its hook goes up to 1 m off the load, the lift's line says nothing."""
    sc, it = winch_of_one_fails("a number")
    M.slide(sc, it, 50.0)
    assert np.abs(M.look(sc, it, range(1, 200, 9))["leg"]).max() < NEAR


def test_a_refused_mode_changes_nothing():
    """FAULT (small): the other crane's Holds still against is written before the mode is refused."""
    from fresing_render.blender import winch_sea as WS
    sc, it = M.example(False, "OFF")
    a, b = M.cranes(sc, it)
    b.winch.modes = {"passive"}
    a.sea_on, a.sea_on_name = "THING:x", "x"
    with pytest.raises(ValueError, match=b.name):
        WS.set_mode(sc, a, "ACTIVE")
    assert (a.sea_mode, b.sea_mode, b.sea_on) == ("OFF", "OFF", "")


@pytest.mark.parametrize("mode", ["ACTIVE", "OFF"])
def test_the_sea_switched_off_after_build_asks_for_a_new_one(mode):
    """FAULT with Off: the ship lies still, the load goes on swinging (0.28 m off the quay's hook) and nothing asks to build again."""
    from fresing_render.blender import animation, vessel_motion as VM
    sc, it = M.example(True, mode)
    M.build(sc, it, 6.0)
    W.update()
    assert not sc.get(animation.STALE)
    VM.settings(sc).enabled = False
    VM.changed(sc)
    W.update()
    off = np.abs(M.look(sc, it, range(60, 120, 5))["leg"]).max()
    assert sc.fresing.anim_baked and (sc.get(animation.STALE) or off < NEAR), off


@pytest.mark.parametrize("what", ["speed", "sea", "mode"])
def test_a_change_after_build_asks_for_a_new_one(what):
    from fresing_render.blender import animation
    sc, it = M.example(True)
    M.build(sc, it, 4.0)
    W.update()
    assert not sc.get(animation.STALE)
    c = M.cranes(sc, it)[0]
    if what == "speed":
        c.winch.speed = 2.0
    elif what == "sea":
        sc.fresing.sea_state = "CALM"
    else:
        c.sea_mode = "OFF"
    W.update()
    assert sc.get(animation.STALE)


def test_a_level_crane_and_one_that_is_not():
    """The words must name a way out that works. FAULT: "let … hold still against the vessel" – her own vessel is refused there."""
    from fresing_render.blender import lifting_multi_sea as MS, vessel_motion as VM, winch_sea as WS
    sc, it = M.example(False, "OFF")
    a, b = M.cranes(sc, it)
    VM.add_marks(sc, [a.root], "LEVEL")
    M.quiet(sc)
    M.build(sc, it, 6.0)
    m, h = M.look(sc, it), M.hangs(sc, it)
    assert np.abs(m["leg"][h]).max() < NEAR
    WS.set_mode(sc, a, "ACTIVE")
    text, red = MS.line(sc, it)
    assert red and "hold still against the vessel" not in text, text


def test_a_second_lift_of_the_same_cranes():
    """FAULT: while the first lift's load stands on deck, the winches wait for it – also while they hold the second lift's load."""
    from fresing_render.blender import lifting, lifting_multi as ML, lifting_rig as RG, vessel_motion as VM, winch_sea as WS
    from fresing_render.core import lifting_multi as MM
    sc, it = M.example(False)

    def swing(i):
        M.slide(sc, M.first(sc, i), 50.0)
        j = WS.hoist(sc, M.cranes(sc, M.first(sc, i))[0])
        return float(np.ptp([sc.frame_set(f) or j.motion.matrix_world.translation.z for f in range(1, 200, 6)]))
    want = swing(0)
    M.slide(sc, it, 0.0)
    VM.settings(sc).enabled = False
    VM.changed(sc)
    ld = lifting.new_box(sc, (9.4, 0.5, 0.6), 2.4, location=(-2.35, 0.2, 0.0), name="Beam two")
    ld.clearance = 0.0
    W.update()
    for x in (1.9, -6.6):
        RG.add_point(sc, ld, ld.box, (x, 0.2, 0.6))
    for p in ld.points:
        p.length = 1.2
    both = M.cranes(sc, M.first(sc))
    it = ML.add(sc, ld, both, "Second")
    for p, c in zip(ld.points, both):
        ML.hold(it, p.name, c.name)
    ML.propose(sc, it, MM.tandem_poses(ML.core_lift(sc, it, with_motions=False), lift_by=1.3, travel=(0.0, -0.8)))
    VM.settings(sc).enabled = True
    VM.changed(sc)
    got = swing(1)
    assert want < 0.2 and got == pytest.approx(want, abs=0.1), (want, got)


def test_the_sheet_and_the_check_sign_nothing_off():
    from fresing_render.blender import lifting_multi as ML, lifting_multi_plan as MP, lifting_multi_sea as MS
    from fresing_render.core import lifting as L
    sc, it = M.example(True, "OFF")
    ck = ML.check(sc, it)
    d = MP._data(sc, it, False)
    out = [str(w) for w in d.words] + ck.problems + ck.notes + [r.words for v in ck.rows.values() for r in v] + [MS.line(sc, it)[0]]
    assert sum("against each other" in str(w) for w in d.words) == 1
    assert not [(w, t) for t in out for w in L.FORBIDDEN_WORDS if w.lower() in L.without_signoff(t).lower()]
    assert not [r for v in ck.rows.values() for r in v if r.id in ("SEA", "BETWEEN") and r.status not in (L.AMBER, L.RED)]


@pytest.mark.parametrize("what", ["lift", "crane"])
def test_deleted_while_built(what):
    """Nothing of the load's own curves is left and the beam stands where it stood."""
    from fresing_render.blender import animation, lifting, lifting_multi as ML, vessel_motion as VM
    sc, it = M.example(True)
    was = np.array(M.look(sc, it, [1])["load"][0])
    M.build(sc, it, 4.0)
    sc.frame_set(60)
    if what == "lift":
        ML.remove(sc, it)
    else:
        lifting.plan(sc).crane_index = 0
        assert bpy.ops.fresing.lifting_remove("EXEC_DEFAULT", True) == {"FINISHED"}
    M.quiet(sc)
    assert not [o.name for o in bpy.data.objects if o.animation_data is not None and
                any(f.data_path == "delta_rotation_quaternion" for f in o.animation_data.drivers)]
    animation.clear_keys(sc)
    VM.settings(sc).enabled = False
    VM.changed(sc)
    M.quiet(sc)
    ld = next(x for x in lifting.plan(sc).loads if x.name == "Beam")
    assert np.abs(np.array(ld.box.matrix_world) - was).max() < 2e-3
