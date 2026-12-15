"""Task 0622c: the workshop's doors in lead motions – "Open the doors" (``blender/maker_doors_motion.py``, the button
``fresing.maker_open_doors``), rows that follow a door made again (R1), a row past its door's limits (R8), Build and a
file played with scripts off. Blender as a Python module (the last test also the real Blender with ``-Y``).
"""

from __future__ import annotations

import json
import math
import os
import subprocess

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import lead_motions as core  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_doors as D  # noqa: E402

ORDER = ["o1", "o2", "o3", "o4", "o10", "o14", "o15"]           # the example's doors, by opening id
BLENDER = os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender")


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    from fresing_render.blender import lead_motions, maker_doors, maker_doors_motion, maker_workshop
    assert maker_doors_motion.after in maker_workshop.AFTER               # the app's register() hangs it in …
    assert maker_workshop.AFTER.index(maker_doors_motion.after) == maker_workshop.AFTER.index(maker_doors.finish) + 1
    assert maker_doors_motion.note in lead_motions.NOTES                 # … behind the doors' joints
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _mods():
    from fresing_render.blender import joints, lead_motions, maker_doors, maker_doors_motion, maker_workshop
    return maker_workshop, maker_doors, maker_doors_motion, joints, lead_motions


def _example():
    from fresing_render.blender import workspaces
    MW, *_ = _mods()
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MW.forget()
    MW.new_from(sc, W.example())
    bpy.context.view_layer.update()
    return sc


def _evaluated(ob) -> np.ndarray:
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    ev.to_mesh_clear()
    return v.reshape(-1, 3)


# ----------------------------------------------------------------------------------------------------------------------

def test_open_the_doors_is_one_lead_motion_that_opens_every_door():
    MW, MD, M, joints, LM = _mods()
    sc = _example()
    assert bpy.ops.fresing.maker_open_doors.poll()
    assert bpy.ops.fresing.maker_open_doors() == {"FINISHED"}
    assert len(sc.fresing.lead_motions) == 1
    lm = sc.fresing.lead_motions[0]
    assert lm.name == M.NAME and lm.seconds == pytest.approx(M.SECONDS) and lm.description == M.DESCRIPTION
    assert sc.fresing.lead_motions[sc.fresing.lead_index] == lm
    assert [r.joint for r in lm.rows] == [MD.joint(sc, oid).name for oid in ORDER]
    n = len(ORDER)
    for i, r in enumerate(lm.rows):                                     # staggered, overlapping windows
        assert (r.start, r.end) == pytest.approx((100.0 * i / (n + 1), 100.0 * (i + 2) / (n + 1)), abs=1e-3)
        assert r.easing == "SMOOTH" and r.stage == 1 and r.v0 == 0.0
    assert LM.status(sc, lm) == ""
    lm.position = 100.0
    bpy.context.view_layer.update()
    for oid in ORDER:
        j = MD.joint(sc, oid)
        want = joints.limits(j)[1] if j.kind == "SLIDE" else math.radians(90.0)
        assert joints.get_value(j) == pytest.approx(want, abs=1e-4), oid
    assert LM.status(sc, lm) == ""
    lm.position = 0.0
    assert all(abs(joints.get_value(j)) < 1e-6 for j in sc.fresing.joints)


def test_pressed_again_it_refreshes_the_same_lead_motion():
    MW, MD, M, joints, LM = _mods()
    sc = _example()
    lm, made = M.open_doors(sc)
    assert made
    lm.name = "All doors"                                               # renamed by the user: still found
    lm.seconds = 12.0
    MW.set_opening(sc, "o5", kind="door", width=1.0, height=1.2)        # a window becomes a door
    MW.remove_opening(sc, "o14")
    assert bpy.ops.fresing.maker_open_doors() == {"FINISHED"}
    assert len(sc.fresing.lead_motions) == 1
    lm = sc.fresing.lead_motions[0]
    assert lm.name == "All doors" and lm.seconds == pytest.approx(12.0)
    assert [r.joint for r in lm.rows] == [MD.joint(sc, o).name for o in ["o1", "o2", "o3", "o4", "o5", "o10", "o15"]]
    MD.set_choices(sc, "o2", swing=60.0)                                # opens less far: the row opens it 60°
    M.open_doors(sc)
    r = next(r for r in lm.rows if r.joint == MD.joint(sc, "o2").name)
    assert r.v1 == pytest.approx(math.radians(60.0), abs=1e-5)


def test_without_doors_the_button_is_grey_and_refuses():
    MW, MD, M, joints, LM = _mods()
    bpy.ops.wm.read_homefile(use_empty=True)
    assert not bpy.ops.fresing.maker_open_doors.poll()
    with pytest.raises(ValueError):
        M.open_doors(bpy.context.scene)


def test_a_door_made_again_keeps_its_rows_as_a_share_of_travel():
    """R1: roller → sectional (another joint – the same name since task 0699 –, another travel), a double door → one
    leaf, a hand change: every row follows the door's new joint, fully open stays fully open, half stays half."""
    MW, MD, M, joints, LM = _mods()
    sc = _example()
    lm, _ = M.open_doors(sc)
    j1 = MD.joint(sc, "o1")
    half = LM.add(sc, "Half", [core.Row(j1.name, 0.0, 0.5 * joints.limits(j1)[1]),
                               core.Row(MD.joint(sc, "o15").name, 0.0, math.radians(45.0)),
                               core.Row(MD.joint(sc, "o2").name, math.radians(10.0), math.radians(80.0))])
    assert "Roller door o1" == j1.name
    MW.set_opening(sc, "o1", kind="sectional")                          # roller → sectional
    j = MD.joint(sc, "o1")
    assert j.name == "Roller door o1" and j.kind == "SLIDE"             # task 0699: the name is kept
    assert lm.rows[0].joint == j.name and lm.rows[0].v1 == pytest.approx(joints.limits(j)[1], abs=1e-5)
    assert half.rows[0].joint == j.name and half.rows[0].v1 == pytest.approx(0.5 * joints.limits(j)[1], abs=1e-5)
    MW.set_opening(sc, "o15", kind="door", width=1.0)                    # a double door → one leaf
    j = MD.joint(sc, "o15")
    assert half.rows[1].joint == j.name
    assert half.rows[1].v1 == pytest.approx(math.radians(45.0), abs=1e-5)         # same swing: same angle
    MD.set_choices(sc, "o2", hand="right")                                # made again, same name
    j = MD.joint(sc, "o2")
    assert half.rows[2].joint == j.name and half.rows[2].v0 == pytest.approx(math.radians(10.0), abs=1e-5)
    for x in (lm, half):
        assert all(not LM.row_problem(sc, r, x) for r in x.rows), [LM.row_problem(sc, r, x) for r in x.rows]
    lm.position = 100.0                                                   # and the lead motion still opens them
    bpy.context.view_layer.update()
    assert joints.get_value(MD.joint(sc, "o1")) == pytest.approx(joints.limits(MD.joint(sc, "o1"))[1], abs=1e-4)
    MW.remove_opening(sc, "o3")                                           # a door that went: its row says "missing"
    assert any(LM.row_problem(sc, r, lm) for r in lm.rows)


def test_a_row_past_a_smaller_doors_limits_says_so_in_the_status():
    """R8: the door got lower, its joint kept (a size change): the row reaches past the new limit – one line."""
    MW, MD, M, joints, LM = _mods()
    sc = _example()
    lm, _ = M.open_doors(sc)
    name = MD.joint(sc, "o1").name
    h = MW.get(sc).opening("o1").height
    MW.set_opening(sc, "o1", height=h - 1.0)
    assert MD.joint(sc, "o1").name == name                                # the same joint (R1 left it alone)
    assert LM.status(sc, lm) == f"past the limits of {name}"
    M.open_doors(sc)                                                      # refreshed: fits again
    assert LM.status(sc, lm) == ""


def _build(sc, lm):
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    a = sc.fresing.animations[sc.fresing.animations_index]
    a.fps = "25"
    from fresing_render.blender import animation, lead_motions
    b = lead_motions.add_step(sc, a, lm, 0.0, 100.0, start=0.0, seconds=lm.seconds)
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    return animation.frame_of(a, b.start), animation.frame_of(a, b.start + b.duration)


def test_build_plays_open_the_doors_with_keys_on_the_joints_only():
    MW, MD, M, joints, LM = _mods()
    sc = _example()
    lm, _ = M.open_doors(sc)
    f0, f1 = _build(sc, lm)
    motions = {j.motion for j in sc.fresing.joints}
    for ob in MD.collection(sc).objects:                                  # keys on the joints only: the doors'
        ad = ob.animation_data                                            # parts and empties have none
        assert ob in motions or ad is None or ad.action is None, ob.name
    c = lead_motions_core(sc, lm)
    cur = MD.objects(sc, "o1")["curtain"]
    pan = MD.objects(sc, "o3")["panels"]
    rest = _evaluated(pan)[:, 2].min()
    for f in (f0, (f0 + f1) // 2, f1):
        sc.frame_set(f)
        p = core.step_position(0.0, 100.0, "SMOOTH", (f - f0) / (f1 - f0))
        want = core.values(c, p)
        for oid in ORDER:
            j = MD.joint(sc, oid)
            assert joints.get_value(j) == pytest.approx(want[j.name], abs=1e-4), (f, oid)
        lift = want[MD.joint(sc, "o1").name]
        assert _evaluated(cur)[:, 2].min() == pytest.approx(0.08 + lift, abs=1e-3)    # the curtain rides on the bar
    h = W.opening_spec(MW.get(sc), "o3")["height"]
    assert rest < 0.1 and _evaluated(pan)[:, 2].min() >= h - 1e-3        # the panels went up: the opening is clear


def lead_motions_core(sc, lm):
    from fresing_render.blender import lead_motions
    return lead_motions.to_core(lm)


def test_a_saved_file_plays_the_doors_with_scripts_off(tmp_path):
    """The built "Open the doors" in the real Blender with "Auto Run Python Scripts" off (``-Y``): every joint's
    keys, the curtain and the panels (drivers are simple expressions) give what the app gives."""
    MW, MD, M, joints, LM = _mods()
    sc = _example()
    lm, _ = M.open_doors(sc)
    f0, f1 = _build(sc, lm)
    for ob in MD.collection(sc).objects:
        if ob.animation_data:
            assert all(fc.driver.type == "AVERAGE" or fc.driver.is_simple_expression
                       for fc in ob.animation_data.drivers), ob.name
    if not os.path.exists(BLENDER):
        pytest.skip("no real Blender here")
    names = [MD.objects(sc, oid)[k].name for oid, k in (("o1", "curtain"), ("o3", "panels"), ("o2", "leaf 1"))]
    frames = [f0, (f0 + f1) // 2, f1]
    want = []
    for f in frames:
        sc.frame_set(f)
        row = []
        for n in names:
            ob = bpy.data.objects[n]
            row.append([float(x) for x in _evaluated(ob).mean(axis=0)] + [x for r in ob.matrix_world for x in r])
        want.append(row)
    path = str(tmp_path / "doors.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    script = tmp_path / "check.py"
    script.write_text(
        "import bpy, sys, json\n"
        "a = sys.argv[sys.argv.index('--') + 1:]\n"
        "frames, names = json.loads(a[0]), json.loads(a[1])\n"
        "out = []\n"
        "for f in frames:\n"
        "    bpy.context.scene.frame_set(f)\n"
        "    dg = bpy.context.evaluated_depsgraph_get()\n"
        "    row = []\n"
        "    for n in names:\n"
        "        ob = bpy.data.objects[n]\n"
        "        me = ob.evaluated_get(dg).to_mesh()\n"
        "        k = len(me.vertices)\n"
        "        s = [sum(v.co[i] for v in me.vertices) / k for i in range(3)]\n"
        "        row.append(s + [x for r in ob.matrix_world for x in r])\n"
        "    out.append(row)\n"
        "print('RESULT' + json.dumps(out))\n")
    r = subprocess.run([BLENDER, "-b", "-Y", "--factory-startup", path, "--python", str(script), "--",
                        json.dumps(frames), json.dumps(names)], capture_output=True, text=True, timeout=300)
    line = next((x for x in r.stdout.splitlines() if x.startswith("RESULT")), None)
    assert line is not None, r.stdout[-2000:] + r.stderr[-2000:]
    got = json.loads(line[len("RESULT"):])
    assert np.allclose(np.array(got), np.array(want), atol=1e-4), (got, want)
    assert not np.allclose(np.array(got[0]), np.array(got[-1]), atol=1e-2)       # and they did move
