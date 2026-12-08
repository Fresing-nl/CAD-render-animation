"""Task 0530 (C1–C4): on the test gantry – a mark at every M6 after Build, the line that runs at a frame, a problem on
its line, Next tool change, the travel warning at Build, Look at the tool and back, Show in folder / Save as… of a
made program."""

import os
import types

import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Quaternion, Vector  # noqa: E402

from fresing_render.blender import animation, gcode, toolpath  # noqa: E402
from test_gcode import TOOLS, addon, ob, program, scene, set_up, step  # noqa: E402,F401

PROG = """(T1 D=6. CR=0. - flat end mill)
(T2 D=4. CR=2. - ball end mill)
G21 G90
G0 X10 Y0 Z5
G1 X60 F1200
T2 M6
G0 X20
G41 D2
G1 X30 F600
M30
"""


def build(scene, tmp_path, text=PROG):
    set_up(scene)
    a, b = step(scene, program(tmp_path, text))
    b.gcode_tc_time = 2.0
    assert bpy.ops.fresing.cnc_tools_from_program() == {"FINISHED"}
    scene.fresing.cnc.tool_lengths = False
    r = animation.bake(scene, a)
    return a, b, r


def test_marks_lines_and_problems(scene, tmp_path):
    a, b, r = build(scene, tmp_path)
    marks = gcode.run_marks(scene)
    assert [(t, line) for _f, t, line in marks] == [(2, 6)]
    names = [m.name for m in scene.timeline_markers]
    assert "T2 (M6)" in names
    m = next(m for m in scene.timeline_markers if m.name == "T2 (M6)")
    from fresing_render.core import cnc_run
    assert m.frame == cnc_run.mark_frame(marks[0][0])
    scene.frame_set(m.frame)
    info = gcode.running(scene)
    assert info["line"] == 6 and info["text"] == "T2 M6"
    assert gcode.running_text(info) == "line 6: T2 M6"
    # the line with the problem says it
    frames = [f for f in range(scene.frame_start, scene.frame_end + 1)
              if gcode.running(scene, f).get("line") == 9]
    assert frames, "line 9 never runs"
    got = gcode.running(scene, frames[0])
    assert "G41" in got["problem"] or "ompensation" in got["problem"], got
    assert gcode.running(scene, scene.frame_end + 50) == {}
    # Next tool change: from the start to the M6, from it round to it again
    scene.frame_set(1)
    assert bpy.ops.fresing.gcode_next_change() == {"FINISHED"}
    assert scene.frame_current == m.frame
    # Clear keys: the marks and the rows go, the user's own mark stays
    scene.timeline_markers.new("mine", frame=3)
    animation.clear_keys(scene)
    assert [m.name for m in scene.timeline_markers] == ["mine"]
    assert gcode.run_marks(scene) == [] and gcode.running(scene, 10) == {}


def test_a_second_build_does_not_double_the_marks(scene, tmp_path):
    a, b, _r = build(scene, tmp_path)
    animation.bake(scene, a)
    assert [m.name for m in scene.timeline_markers].count("T2 (M6)") == 1
    assert len(gcode.run_marks(scene)) == 1


def test_travel_warning_at_build(scene, tmp_path):
    set_up(scene)
    c = scene.fresing.cnc
    mach = gcode.Machine(scene)
    x0 = mach.g54[0]                                    # machine X of the work zero
    c.x_travel, c.x_travel_from, c.x_travel_to = True, x0 - 100.0, x0 + 20.0
    a, b = step(scene, program(tmp_path, "G21 G90\nG0 X0 Y0 Z5\nG1 X60 F1200\nG1 X0\nM30\n"))
    r = animation.bake(scene, a)
    warn = [w for w in r["warnings"] if "past its travel" in w]
    assert warn == [f"'{animation.block_label(b)}': X goes 40 mm past its travel at line 3"], r["warnings"]
    assert gcode.travel_lines(scene) == ["X goes 40 mm past its travel at line 3"]
    scene.frame_set(scene.frame_end)
    # nothing past: no warning
    c.x_travel_to = x0 + 80.0
    r = animation.bake(scene, a)
    assert not [w for w in r["warnings"] if "past its travel" in w]
    assert gcode.travel_lines(scene) == []


def _fake_area():
    r3d = types.SimpleNamespace(view_location=Vector((1, 2, 3)), view_distance=4.0,
                                view_rotation=Quaternion((1, 0, 0, 0)), view_perspective="ORTHO")
    sh = types.SimpleNamespace(type="MATERIAL", show_xray=False, xray_alpha=0.5, color_type="OBJECT", light="FLAT")
    sp = types.SimpleNamespace(region_3d=r3d, shading=sh)
    area = types.SimpleNamespace(type="VIEW_3D", spaces=types.SimpleNamespace(active=sp), tag_redraw=lambda: None,
                                 as_pointer=lambda: 12345)
    return area, r3d, sh


def test_look_at_the_tool_and_back(scene):
    set_up(scene)
    area, r3d, sh = _fake_area()
    assert not gcode.looking(area)
    assert gcode.look_at_tool(scene, area)
    assert gcode.looking(area)
    tip = ob(scene, "TOOL T1 FLAT D6")
    want = tip.matrix_world @ gcode._rest_tip(tip)[0]
    assert (r3d.view_location - want).length < 1e-4
    assert 0.04 <= r3d.view_distance <= 0.2 and r3d.view_perspective == "PERSP"
    assert sh.type == "SOLID" and sh.show_xray and 0.5 <= sh.xray_alpha < 0.9      # task 0558: lighter, not murky
    assert (sh.color_type, sh.light) == ("MATERIAL", "STUDIO")                    # the parts' own colours
    assert gcode.look_back(area)
    assert tuple(r3d.view_location) == (1, 2, 3) and r3d.view_distance == 4.0
    assert (sh.type, sh.show_xray, sh.xray_alpha, r3d.view_perspective) == ("MATERIAL", False, 0.5, "ORTHO")
    assert (sh.color_type, sh.light) == ("OBJECT", "FLAT")
    assert not gcode.looking(area) and not gcode.look_back(area)
    scene.fresing.cnc.tool = None
    assert not gcode.look_at_tool(scene, area)


def test_the_made_program_as_a_file(scene, tmp_path):
    set_up(scene)
    assert toolpath.program_file(scene) == ""
    a, b = step(scene, program(tmp_path, "G21 G90\nG0 X0 Y0 Z5\nM30\n", name="made toolpath.ngc"))
    b[toolpath.STEP_TAG] = True
    assert toolpath.program_file(scene) == str(tmp_path / "made toolpath.ngc")
    out = toolpath.save_copy(scene, str(tmp_path / "for the machine"))
    assert out.endswith("for the machine.ngc") and open(out).read() == "G21 G90\nG0 X0 Y0 Z5\nM30\n"
    os.remove(str(tmp_path / "made toolpath.ngc"))        # the file gone: the project's copy is written
    gcode.program_text(b.gcode_file)                       # (made the copy above already)
    out2 = toolpath.save_copy(scene, str(tmp_path / "again.ngc"))
    assert open(out2).read().startswith("G21 G90")
