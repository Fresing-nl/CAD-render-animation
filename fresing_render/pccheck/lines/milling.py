"""PC-check lines: milling and G-code - machining, toolchanges, the toolpath.

Task 0585d1: moved here from checks.py unchanged (a pure move); the lines run in the order of their ``order=``.
New lines of this area go at the end of this file with the next free ``order=`` (CLAUDE.md section 6).
"""

from __future__ import annotations

import math
import os
import time

from ..checks import (DATA, F, GANTRY, line, MILL, WAYCOVER, _check, _cpu_still, _finish_depth, _finish_scene,
                      _mill_scene, _ob, _small_output, _top_of, _update)  # noqa: F401


MILL_CABINET = os.path.join(DATA, "test_mill_cabinet.step")
TOOLPATH = os.path.join(DATA, "test_toolpath.step")
FOUR_AXIS = os.path.join(DATA, "test_4axis.step")
FIVE_AXIS = os.path.join(DATA, "test_5axis.step")
WAYCOVER_OWNER = os.path.join(DATA, "test_waycover_a.step")
WAYCOVER_TWO = os.path.join(DATA, "test_waycover_c.step")


# task 0530: the program on the time line, travel, Look at the tool, the made program as a file - on the test mill
CNC_ROUND = """(T1 D=10. CR=0. - flat end mill)
(T2 D=6. CR=0. - flat end mill)
G21 G90 G94 G17 G54
T1 M6 G43 H1
S6000 M3
G0 X-30 Y0 Z5
G1 Z-1 F600
G1 X30 F1200
G0 Z20
T2 M6 G43 H2
G0 X-30 Y10 Z5
G1 Z-1 F600
G1 X30 F1200
G0 Z20
M5
M30
"""


@line("gcode.round", "CNC: tool-change marks, the running line, travel warning, Look at the tool, Save as…", "0.2.376",
      what="The test mill runs a program with two tool changes: the time line gets a mark at each M6, the Run "
           "G-code step shows the line that runs, Next tool change jumps to the marks, a Z travel 2 mm short gives "
           "\"Z goes 2.0 mm past its travel at line …\" at Build, Look at the tool goes close to the tool and back, "
           "and the program saves as a copy", order=750)
def gcode_round(ctx):
    import types

    import bpy
    from mathutils import Quaternion, Vector

    from ...blender import animation, gcode, tools, tour
    from ...blender import toolpath as tp
    from ...core import cnc_run
    scene = ctx.fresh(MILL)
    tour._xyz(scene)
    gcode.find_axes(scene)
    tool, stock = _ob(scene, "END MILL D10"), _ob(scene, "STOCK 200x200x40")
    gcode.use_tool(scene, tool)
    gcode.use_workpiece(scene, stock)
    _check(gcode.problem(scene) == "", f"the CNC set-up is not ready: {gcode.problem(scene)}")
    path = os.path.join(ctx.work, "pccheck cnc round.ngc")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(CNC_ROUND)
    a = scene.fresing.animations.add()
    a.name, a.tail = "CNC round", 0.0
    b = a.blocks.add()
    b.kind = "GCODE"
    b.gcode_file = path
    b.gcode_tc_time = 1.0
    gcode.tools_from_program(scene, b)
    tools.use_part(scene, tools.row_of(scene, 1), tool)
    r = animation.bake(scene, a)
    marks = gcode.run_marks(scene)
    _check([t for _f, t, _l in marks] == [1, 2], f"marks for {[t for _f, t, _l in marks]}, not T1 and T2")
    names = sorted(m.name for m in scene.timeline_markers if m.name.endswith("(M6)"))
    _check(names == ["T1 (M6)", "T2 (M6)"], f"the time line's marks: {names}")
    scene.frame_set(cnc_run.mark_frame(marks[1][0]))
    run = gcode.running(scene)
    _check(gcode.running_text(run) == "line 10: T2 M6 G43 H2", f"at T2's mark the step shows '{gcode.running_text(run)}'")
    scene.frame_set(1)
    at = [cnc_run.mark_frame(m[0]) for m in marks]
    bpy.ops.fresing.gcode_next_change()
    first = scene.frame_current
    bpy.ops.fresing.gcode_next_change()
    _check((first, scene.frame_current) == (at[1], at[0]), f"Next tool change went to {first}, then "
           f"{scene.frame_current} (the marks: {at})")
    # travel: Z 2 mm short of the lowest point (machine coordinates)
    mach = gcode.Machine(scene)
    c = scene.fresing.cnc
    low = mach.g54[2] - 1.0                              # the program's Z-1 in machine coordinates
    c.z_travel, c.z_travel_from, c.z_travel_to = True, low + 2.0, low + 5000.0
    r = animation.bake(scene, a)
    warn = [w for w in r["warnings"] if "past its travel" in w]
    _check(warn and "Z goes 2.0 mm past its travel at line 7" in warn[0], f"travel warnings: {warn or r['warnings']}")
    c.z_travel = False
    # Look at the tool, in a stand-in view (a check has no window), and back
    r3d = types.SimpleNamespace(view_location=Vector((0, 0, 0)), view_distance=5.0,
                                view_rotation=Quaternion((1, 0, 0, 0)), view_perspective="PERSP")
    sh = types.SimpleNamespace(type="SOLID", show_xray=False, xray_alpha=0.5, color_type="OBJECT", light="FLAT")
    area = types.SimpleNamespace(type="VIEW_3D", tag_redraw=lambda: None, as_pointer=lambda: 530,
                                 spaces=types.SimpleNamespace(active=types.SimpleNamespace(region_3d=r3d, shading=sh)))
    _check(gcode.look_at_tool(scene, area) and sh.show_xray and r3d.view_distance < 0.5, "Look at the tool did not")
    _check(sh.color_type == "MATERIAL", "Look at the tool kept the grey X-ray (task 0558: the parts' own colours)")
    _check(gcode.look_back(area) and not sh.show_xray and r3d.view_distance == 5.0 and sh.color_type == "OBJECT",
           "the view did not come back")
    # the made program as a file: Save as… writes a copy
    b[tp.STEP_TAG] = True
    out = tp.save_copy(scene, os.path.join(ctx.work, "for the machine"))
    with open(out, encoding="utf-8") as fh:
        _check(fh.read() == CNC_ROUND, "Save as… wrote another text")
    return f"marks T1, T2; '{gcode.running_text(run)}'; {warn[0].split(': ', 1)[1]}; Look at the tool and back; Save as…"


ACCEL_INI = """[TRAJ]
LINEAR_UNITS = mm
[AXIS_X]
MAX_VELOCITY = 100
MAX_ACCELERATION = 800
[AXIS_Y]
MAX_VELOCITY = 100
MAX_ACCELERATION = 800
[AXIS_Z]
MAX_VELOCITY = 50
MAX_ACCELERATION = 500
"""


@line("gcode.acceleration", "G-code timed with acceleration (G64 / G61, LinuxCNC INI)", "0.2.83",
      what="The test gantry reads an invented LinuxCNC .ini (speeds and accelerations), then runs 2 mm zigzag steps "
           "blended (G64) and with exact stops (G61) and one long line: the step lasts clearly longer than without "
           "acceleration and the tool's tip is on the speed profile's place at frames and between them", order=760)
def gcode_acceleration(ctx):
    from mathutils import Vector

    from ...blender import animation, gcode, joints, tour
    from ...core import gcode as core
    scene = ctx.fresh(GANTRY)
    for name, asm, d in (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1))):
        o = _ob(scene, asm)
        joints.create(scene, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
    gcode.find_axes(scene)
    tool = _ob(scene, "TOOL T1 FLAT D6")
    gcode.use_tool(scene, tool)
    gcode.use_workpiece(scene, _ob(scene, "STOCK 300x200x30"))
    c = scene.fresing.cnc
    _check(c.use_accel, "Speed up and slow down is off for a new machine")
    ini = os.path.join(ctx.work, "pccheck_machine.ini")
    with open(ini, "w", encoding="utf-8") as fh:
        fh.write(ACCEL_INI)
    got = gcode.read_ini(scene, ini)
    _check(set(got) == {"x", "y", "z"}, f"the .ini gave the axes {sorted(got)} (X, Y, Z expected)")
    _check(abs(c.accel_x - 800) < 1e-6 and abs(c.accel_z - 500) < 1e-6 and abs(c.rapid_x - 6000) < 1e-6,
           f"the .ini's values were not filled in (X {c.rapid_x:.0f} mm/min, {c.accel_x:.0f} mm/s²)")
    path = os.path.join(ctx.work, "pccheck_accel.ngc")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(tour.ACCEL_TOUR)
    a = scene.fresing.animations.add()
    a.name, a.tail = "Acceleration", 0.0
    b = a.blocks.add()
    b.kind = "GCODE"
    b.gcode_file = path
    gcode.step_changed(scene, b)
    info = gcode.info(scene, b)
    with_s, plain = info.get("machine_s", 0.0), info.get("plain_s", 0.0)
    _check(info.get("accel") and with_s > 1.2 * plain, f"with acceleration {with_s:.2f} s, without {plain:.2f} s: "
           "not clearly longer")
    t0 = time.time()
    r = animation.bake(scene, a)
    ctx.metric("bake", time.time() - t0, "s")
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    mach = gcode.Machine(scene)
    prog = gcode.read_program(scene, b, mach, start=gcode.start_point(mach))[0]
    sch = core.Schedule(prog, gcode.timing(scene, a, b))
    tip = gcode._rest_tip(tool)[0]
    zero = c.zero_empty
    worst = 0.0
    for f in range(1, r["frames"] + 1, 2):
        for sub in (0.0, 0.5):
            scene.frame_set(f, subframe=sub)
            here = zero.matrix_world.inverted() @ (tool.matrix_world @ tip) / 0.001
            want = Vector(sch.point_at((f + sub - 1) / 25.0)) - Vector(mach.g54)
            worst = max(worst, (here - want).length)
    _check(worst < 0.01, f"the tool's tip is {worst:.3f} mm away from the speed profile's place")
    c.use_accel = False
    off = gcode.info(scene, b)
    _check(not off.get("accel") and abs(b.duration - plain) < 1e-3, f"switched off the step lasts {b.duration:.2f} s, "
           f"{plain:.2f} s expected")
    return (f"{gcode.fmt_time(with_s)} – {gcode.fmt_time(plain)} without acceleration; tip on the profile to "
            f"{worst:.4f} mm")


def _rotary_why(scene, home, me) -> str:
    """What to look at when the 4th axis' cut is not where it should be (task 0127: seen on 3 GitHub runs out of
    many, never on a chat machine in 36 runs): did the bits' path read from the motion come into the bar (then the
    cut went wrong), or not (then the motion was read wrong); how long the reading and the cut took; where the bar
    and the A axis were; the machine's processors."""
    import numpy as np

    from ...blender import joints, machining, rotary
    out = []
    try:
        m = np.array(home, dtype=float)
        for c in machining.cut_items(scene):
            o = np.asarray(c.path.o, dtype=float).reshape(-1, 3)
            if not len(o):
                out.append("path: no samples")
                continue
            w = o @ m[:3, :3].T + m[:3, 3]
            r = np.hypot(w[:, 1], w[:, 2] - rotary.TEST_A_4[2]) / 0.001
            out.append(f"path: {len(o)} samples, the tip comes {r.min():.2f} mm near the bar's axis")
    except Exception as exc:                    # (the reason is wanted even if this goes wrong)
        out.append(f"path not read: {exc}")
    rt = machining.runtime(scene)
    ja = scene.fresing.joints.get("Rotary A")
    a1 = math.degrees(joints.get_value(ja)) if ja is not None else float("nan")
    out.append(f"read in {rt.get('sample_s', 0.0):.1f} s; {machining.status(scene)}; cut mesh {len(me.polygons)} faces")
    out.append(f"bar at frame {scene.frame_current}: turned {math.degrees(home.to_euler().x):.1f}°, A {a1:.1f}°")
    out.append(f"{os.cpu_count()} processors")
    return "[" + "; ".join(out) + "]"


@line("milling.rotary", "4th and 5th axis: rotary table and trunnion", "0.2.52",
      what="The 4-axis test mill turns its round bar while a slot is milled wrapped round it and two flats are cut "
           "(Plain); the 5-axis trunnion tilts and turns its block while the tool follows the part (TCP); the cut "
           "depths are measured, the tool tip stays on its point of the part within 0.01 mm; rendered", order=790)
def milling_rotary(ctx):
    import math

    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    from ...blender import animation, cameras, gcode, machining, rotary
    from ...core import gcode as core

    def program(scene, name, text):
        path = os.path.join(ctx.work, f"pccheck_{name}.ngc")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        a = scene.fresing.animations.add()
        a.name, a.tail = name, 0.0
        b = a.blocks.add()
        b.kind = "GCODE"
        b.gcode_file = path
        b.gcode_speed, b.gcode_fit = "FIT", 6.0
        return a, b

    # 5 axes first (no render): the tool tip on its point of the turning block
    scene = ctx.fresh(FIVE_AXIS)
    a, b = program(scene, "5axis", rotary.TEST_PROGRAM_5AXIS)
    rotary.set_up_test_model(scene, b, five=True, milling=False)
    bad = [t for ok, t in rotary.check(scene) if not ok]
    _check(not bad, "; ".join(bad[:2]))
    r = animation.bake(scene, a)
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    mach = gcode.Machine(scene)
    sch = core.Schedule(gcode.read_program(scene, b, mach, start=gcode.start_point(mach))[0],
                        gcode.timing(scene, a, b, mach))
    tip_l = gcode._rest_tip(mach.tool)[0]
    wp = mach.workpiece
    scene.frame_set(1)
    home_inv = wp.matrix_world.inverted()
    worst = 0.0
    for k in range(60):
        t = sch.duration * (k + 0.5) / 60
        if any(c.start <= t <= c.start + c.length for c in sch.changes):
            continue
        fr = 1 + t * 25
        scene.frame_set(int(fr), subframe=fr - int(fr))
        want = wp.matrix_world @ (home_inv @ (mach.zero + mach.rot @ (Vector(sch.point_at(t)) - Vector(mach.g54))
                                              * 0.001))
        worst = max(worst, ((mach.tool.matrix_world @ tip_l) - want).length / 0.001)
    _check(worst < 0.01, f"with TCP the tool tip strays {worst:.3f} mm from its point on the turning block")
    ctx.metric("tcp", worst * 1000.0, "µm")

    # 4 axes, Plain: the wrapped slot and the flats are cut into the bar
    scene = ctx.fresh(FOUR_AXIS)
    a, b = program(scene, "4axis", rotary.TEST_PROGRAM_4AXIS)
    rotary.set_up_test_model(scene, b)
    t0 = time.time()
    r = animation.bake(scene, a)
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    scene.frame_set(1)
    home = machining.workpiece(scene).matrix_world.copy()
    machining.sample(scene)
    end = scene.frame_end
    _check(machining.refresh(scene, frame=end, force=True), machining.status(scene))
    ctx.metric("cut", time.time() - t0, "s")
    me = machining.settings(scene).cut_mesh
    me.calc_loop_triangles()
    w = home
    verts = [w @ v.co for v in me.vertices]
    bvh = BVHTree.FromPolygons(verts, [tuple(t.vertices) for t in me.loop_triangles], all_triangles=True)

    def radius(x, ang):
        d = Vector((0.0, -math.sin(math.radians(ang)), math.cos(math.radians(ang))))
        start = Vector((x * 0.001, 0.0, rotary.TEST_A_4[2])) + d * 0.06
        hit = bvh.ray_cast(start, -d)[0]
        return 60.0 - ((hit - start).length / 0.001) if hit is not None else 0.0
    got = [radius(-90.0 + 80.0 * th / 360.0, th) for th in (90.0, 270.0)] + [radius(35.0, 0.0), radius(35.0, 180.0)]
    want = [23.0, 23.0, 22.0, 22.0]
    err = max(abs(g - w_) for g, w_ in zip(got, want))
    _check(err < 0.05, "the cuts on the bar are not where the program puts them: radius "
           + ", ".join(f"{g:.2f}" for g in got) + " mm (should be 23, 23, 22, 22) " + _rotary_why(scene, home, me))
    scene.frame_set(int(end * 0.3))
    pts = [(-0.12, -0.03, 0.18), (0.12, 0.03, 0.26)]         # round the bar (its axis at z 0.21, task 0250)
    import numpy as np
    cam = cameras.add_camera(scene, "ISO", 50.0, "PC check rotary", points=np.array(pts))
    scene.camera = cam
    _small_output(scene.fresing, 480, 360)
    _cpu_still(ctx, scene, "rotary", "4th axis: the bar turns, the slot wraps round it (processor, draft)")
    return f"cut depths within {err:.3f} mm; TCP tip within {worst:.4f} mm"


def _ob_v(scene, name):
    """A part by name, also when CAD added a version ("Section 1 v8")."""
    from ...blender import build
    for o in scene.objects:
        n = o.get(build.PROP_NAME, "")
        if o.get(build.PROP_KIND) == "part" and (n == name or n.startswith(name + " v")):
            return o
    raise RuntimeError(f"the test model has no part '{name}'")


@line("machining.waycover", "Way covers follow a machine axis", "0.2.28", modes=(F,),
      what="Five cover sections follow a 1000 mm slide axis: 200, 400, 600, 800, 1000 mm (drawn at 400 mm: on their "
           "CAD place there, 120 ... 600 mm at 1000 mm); the 5-section "
           "way-cover model with its housing counting: 105 mm steps", order=800)
def machining_waycover(ctx):
    from mathutils import Vector

    from ...blender import joints, waycover
    scene = ctx.fresh(WAYCOVER)

    def min_x(o):
        return min((o.matrix_world @ Vector(c)).x for c in o.bound_box)

    names = [["COVER.1.PLATE", "COVER.1.FLANGE"], ["COVER.2"], ["COVER.3.PLATE", "COVER.3.FLANGE"], ["COVER.4"],
             ["COVER.5"]]
    rest = [min_x(_ob(scene, g[0])) for g in names]
    axis = joints.create(scene, "SLIDE", [_ob(scene, "CARRIAGE")], Vector((0.2, 0.3, 0.2)), Vector((1, 0, 0)),
                         name="X axis")
    axis.use_limits = True
    axis.slide_min, axis.slide_max = 0.0, waycover.TEST_TRAVEL
    c = waycover.settings(scene)
    c.axis, c.total = "X axis", waycover.TEST_TRAVEL
    for g in names:
        waycover.add_section(scene, [_ob(scene, n) for n in g])
    built, problems = waycover.make(scene)
    c = waycover.settings(scene)                       # (adding sections may move the list)
    _check(built == 5 and not problems, f"the way cover was not made: {problems}")
    joints.set_value(joints.find(scene, "X axis"), 1.0)
    _update()
    _update()
    got = [(min_x(_ob(scene, g[0])) - r) * 1000.0 for g, r in zip(names, rest)]
    for k, mm in enumerate(got, start=1):
        _check(abs(mm - 200.0 * k) < 0.05, f"section {k} moved {mm:.2f} mm, not {200 * k} mm")
    _check(joints.couplings_simple(scene), "the cover couplings need Python scripts (they must not)")
    # "Drawn at" (task 0090): drawn with the axis at 400 mm, the sections stand on their CAD place there
    c.drawn_at = 0.4
    joints.set_value(joints.find(scene, "X axis"), 0.4)
    _update()
    _update()
    off = max(abs(min_x(_ob(scene, g[0])) - r) * 1000.0 for g, r in zip(names, rest))
    _check(off < 0.05, f"drawn at 400 mm, a section is {off:.2f} mm off its CAD place at 400 mm")
    joints.set_value(joints.find(scene, "X axis"), 1.0)
    _update()
    _update()
    got_d = [(min_x(_ob(scene, g[0])) - r) * 1000.0 for g, r in zip(names, rest)]
    for k, mm in enumerate(got_d, start=1):
        _check(abs(mm - 120.0 * k) < 0.05, f"drawn at 400 mm, section {k} moved {mm:.2f} mm at 1000 mm, not {120 * k}")
    # the 5-section way-cover model: the housing counts as the first section, 420 mm in 4 steps of 105 mm
    scene = ctx.fresh(WAYCOVER_OWNER)
    plate = _ob_v(scene, "Mounting plate")
    ax = joints.create(scene, "SLIDE", [], Vector((0, 0, 0)), Vector((0, 0, 1)), name="Axis", base=plate,
                       allow_empty=True)
    ax.use_limits = True
    ax.slide_min, ax.slide_max = -0.21, 0.21
    c = waycover.settings(scene)
    c.axis, c.housing_counts = "Axis", True
    _check(waycover.read_total(scene) == "", "the travel could not be read from the axis")
    for k in range(1, 6):
        waycover.add_section(scene, [_ob_v(scene, f"Section {k}")])
    built, problems = waycover.make(scene)
    _check(built == 5 and not problems, f"the way-cover model was not set up: {problems}")
    joints.set_value(joints.find(scene, "Axis"), 0.21)
    _update()
    _update()
    z = [min((o.matrix_world @ Vector(cc)).z for cc in o.bound_box) for o in
         (_ob_v(scene, f"Section {k}") for k in range(1, 6))]
    gaps = [(b - a) * 1000.0 for a, b in zip(z, z[1:])]
    _check(all(abs(g - 115.0) < 0.05 for g in gaps), "the sections are not 115 mm apart when fully open: "
           + ", ".join(f"{g:.1f}" for g in gaps))
    return f"5 sections to {got[-1]:.1f} mm; way-cover model open: gaps {gaps[0]:.1f} mm"


@line("machining.waycover_two", "Two way covers on one axis", "0.2.61", modes=(F,),
      what="A cover each side of the carriage on one 1000 mm axis, the plate next to the carriage bolted to it (the "
           "carriage section): the left cover opens and the right one closes, section k by k/5 of the axis; a Build "
           "gives no warning", order=810)
def machining_waycover_two(ctx):
    from mathutils import Vector

    from ...blender import animation, joints, waycover
    scene = ctx.fresh(WAYCOVER_TWO)

    def min_x(o):
        return min((o.matrix_world @ Vector(c)).x for c in o.bound_box)

    rest = {f"{s}{k}": min_x(_ob(scene, f"COVER.{s}.{k}")) for s in "LR" for k in range(1, 6)}
    covers = waycover.set_up_test_model(scene, carriage=True)
    _check(len(covers) == 2 and all(waycover.is_made(scene, x) for c in covers for x in c.sections),
           "the two covers were not made")
    _check(all(c.sections[4].carriage for c in covers), "the sections next to the carriage are not carriage sections")
    worst = 0.0
    for axis in (1.0, 0.4):
        joints.set_value(joints.find(scene, "X axis"), axis)
        _update()
        _update()
        for key, r in rest.items():
            k = int(key[1:])
            mm = (min_x(_ob(scene, f"COVER.{key[0]}.{k}")) - r) * 1000.0
            worst = max(worst, abs(mm - axis * 1000.0 * k / 5))
            _check(abs(mm - axis * 1000.0 * k / 5) < 0.05,
                   f"section {k} of the {'left' if key[0] == 'L' else 'right'} cover moved {mm:.2f} mm, not "
                   f"{axis * 1000.0 * k / 5:.1f} mm")
    a = scene.fresing.animations.add()
    a.name, a.fps = "Covers", "25"
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.use_from, b.to_dist = "JOINT", "X axis", 0, 2, False, 0.0
    res = animation.bake(scene, a)
    _check(not res["warnings"], "Build warns: " + "; ".join(res["warnings"]))
    return f"2 covers, 10 sections, worst {worst:.3f} mm off; no warning at Build"


@line("toolchange.person", "A person changes the tool", "0.2.132",
      what="The test mill in its enclosure (task 0156; task 0249: the larger VMC): the operator walks up before the "
           "tool change, opens the sliding doors, takes T1 out, lays it on the trolley, puts T2 in, closes the doors "
           "and walks away. Build, the pause "
           "grown to what the person needs, the hand on the holder, the frame time, a small render (processor, draft)", order=1470)
def toolchange_person(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, cameras, gcode, tc_person
    from ...core import gcode as core
    from ...core import toolchange as TC
    scene = ctx.fresh(MILL_CABINET)
    a = tc_person.set_up_test_model(scene, os.path.join(ctx.work, "pccheck_operator.ngc"))
    t0 = time.time()
    res = animation.bake(scene, a)
    ctx.metric("build", time.time() - t0, "s")
    _check(not res["warnings"], "Build warned: " + "; ".join(res["warnings"][:3]))
    words = tc_person.check_test_model(scene)
    scene.frame_set(1)
    b = a.blocks[0]
    mach = gcode.Machine(scene)
    sch = core.Schedule(gcode.read_program(scene, b, mach, start=gcode.start_point(mach))[0],
                        gcode.timing(scene, a, b, mach))
    c = next((x for x in sch.changes if x.person), None)
    _check(c is not None, "no tool change done by the person")
    _check(c.hand[1] >= TC.person_min(c.door) - 1e-6, f"the pause is {c.hand[1]:.1f} s, shorter than the person "
           f"needs ({TC.person_min(c.door):.1f} s)")
    keys = {n: (x, y) for x, y, n in TC.person_keys(*c.hand, c.door)}
    f_grip = 1 + keys["grip"][1] * 25.0
    scene.frame_set(int(round(f_grip)))
    op = tc_person.operator(scene)
    from ...blender import person_rig
    hand = person_rig.bone_world(op, "r_hand").translation
    spindle = mach.tool
    tip = tc_person._world(spindle) @ gcode.tool_frame(spindle).translation
    d = float(np.hypot(hand.x - tip.x, hand.y - tip.y))
    _check(d < 0.15, f"the right hand is {d * 100:.0f} cm beside the tool at the grip")
    t0 = time.time()
    n = 40
    for f in range(int(f_grip) - 20, int(f_grip) + 20):
        scene.frame_set(f)
    ctx.metric("frame time with the operator", (time.time() - t0) / n * 1000.0, "ms")
    cameras.add_camera(scene, "ISO", 40.0, "PC check operator", points=tc_person.test_camera_points())
    scene.frame_set(int(f_grip))
    bpy.context.view_layer.update()
    _small_output(scene.fresing)
    info = _cpu_still(ctx, scene, "operator", "The operator takes the tool out (processor, draft)",
                      model_check=False)
    return f"{words}; render {info['seconds']} s"


@line("milling.cut", "Milling: material disappears where the bit cuts", "0.2.19",
      what="The mill's bit cuts a slot into the block over a few frames", order=1590)
def milling_cut(ctx):
    from ...blender import machining
    scene, frames, stock = _mill_scene(ctx)
    t0 = time.time()
    machining.sample(scene)
    for f in range(1, frames + 1, max(1, frames // 6)):
        scene.frame_set(f)
    scene.frame_set(frames)
    ctx.metric("read motion + 7 frames", time.time() - t0, "s")
    me = machining.settings(scene).cut_mesh
    _check(me is not None and stock.data is me, "the block does not show its cut")
    _check(len(me.polygons) > 12, "nothing was cut out of the block")
    return f"{len(me.polygons)} faces after the cut"


@line("milling.cut_look", "Milling: cut faces look freshly cut", "0.2.43",
      what="A slot in a mill-scale steel block: its walls and floor get machined steel, the outside keeps mill scale", order=1610)
def milling_cut_look(ctx):
    import numpy as np

    from ...blender import machining
    scene, frames, stock = _mill_scene(ctx)
    g = scene.fresing.groups.get(stock.get("fr_group", ""))
    _check(g is not None, "the block has no material group in 3 Looks")
    g.material = "steel_raw"
    machining.sample(scene)
    scene.frame_set(frames)
    machining.refresh(scene, force=True)
    me = machining.settings(scene).cut_mesh
    _check(me is not None and stock.data is me, "the block does not show its cut")
    n = int(me.get(machining.CUT_SLOT, -1))
    _check(0 < n < len(stock.material_slots), "the milled block has no material slot for cut faces")
    mi = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", mi)
    cut, outside = int((mi == n).sum()), int((mi != n).sum())
    _check(cut > 0, "no face of the slot has the cut look")
    _check(outside > 0, "the block's outside lost its own look")
    mat = stock.material_slots[n].material
    _check(mat is not None and mat.get("fr_material") == "steel_machined",
           f"cut faces show '{mat.name if mat else 'nothing'}', not machined steel")
    _check(stock.material_slots[0].material.get("fr_material") == "steel_raw", "the outside is not mill scale")
    return f"{cut} cut faces: {mat.name[len(machining.CUT_MAT_PREFIX):]}; {outside} faces keep the block's look"


@line("milling.chips", "Milling: chips fly", "0.2.22",
      what="Aluminium chips appear while the bit cuts the slot and land on the machine", order=1620)
def milling_chips(ctx):
    import bpy

    from ...blender import chips, machining
    chips.forget()
    scene, frames, _stock = _mill_scene(ctx)
    machining.sample(scene)
    t0 = time.time()
    machining.settings(scene).chips = "FEW"
    scene.frame_set(frames)
    ctx.metric("work out", time.time() - t0, "s")
    n = sum(len(o.data.vertices) for o in (bpy.data.objects.get(chips.OBJ_RIDE), bpy.data.objects.get(chips.OBJ_WORLD))
            if o is not None)
    _check(n > 0, "no chips at the end of the cut")
    return f"{n} chips; {chips.family_text(scene)}"


AIR_POCKET = """(T1 D=10. CR=0. - flat end mill)
G21 G90 G94 G17
S9000 M3
G0 X-30 Y-20 Z5
M7
G1 Z-4 F900
G1 X30 F2400
G1 Y-6
G1 X-30
G1 Y8
G1 X30
G1 Y20
G1 X-30
M9
G0 Z20
M5
M30
"""


@line("milling.air", "Milling: air blast blows the chips away", "0.2.34",
      what="The test mill cuts a pocket with air on (M7 ... M9) through the spindle and blows the part clean at the "
           "end; chips on the block at the last frame without and with air, and the time per frame", order=1630)
def milling_air(ctx):
    import bpy
    import numpy as np

    from ...blender import air, animation, chips, gcode, machining
    chips.forget()
    machining._RUNTIME.clear()
    scene = ctx.fresh(MILL)
    from mathutils import Vector

    from ...blender import joints
    for name, asm, d in (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (-1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1))):
        o = _ob(scene, asm)
        joints.create(scene, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
    gcode.find_axes(scene)
    tool, stock = _ob(scene, "END MILL D10"), _ob(scene, "STOCK 200x200x40")
    gcode.use_tool(scene, tool)
    gcode.use_workpiece(scene, stock)
    _check(gcode.problem(scene) == "", f"the CNC set-up is not ready: {gcode.problem(scene)}")
    for ob, op in ((tool, bpy.ops.fresing.mill_add_bit), (stock, bpy.ops.fresing.mill_set_workpiece)):
        for o in bpy.context.selected_objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        _check(op() == {"FINISHED"}, f"'{ob.name}' could not be picked for milling")
    path = os.path.join(ctx.work, "pccheck_air.ngc")
    a = scene.fresing.animations.add()
    a.name, a.tail = "Air", 0.0
    b = a.blocks.add()
    b.kind = "GCODE"
    b.gcode_speed, b.gcode_fit, b.gcode_path = "FIT", 3.0, False

    def run(text, clean):
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        b.gcode_clean, b.gcode_clean_time = clean, 1.0
        b.gcode_file = path
        gcode.step_changed(scene, b)
        frames = animation.bake(scene, a)["frames"]
        machining.sample(scene)
        machining.settings(scene).chips = "FEW"
        t0 = time.time()
        bk = chips.bake(scene, force=True)
        work = time.time() - t0
        _check(bk is not None and bk.count > 0, "no chips were worked out")
        t0 = time.time()
        shown = list(range(frames - 9, frames + 1))
        for f in shown:
            scene.frame_set(f)
        per = (time.time() - t0) / len(shown) * 1000.0
        s = machining.settings(scene)
        m0 = np.array(s["fr_wp_m"][:16]).reshape(4, 4)
        me = s.stock_mesh
        v = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", v)
        w = v.reshape(-1, 3) @ m0[:3, :3].T + m0[:3, 3]
        lo, hi = w.min(axis=0), w.max(axis=0)
        p = bk.at(frames)[0]["pos"]
        on = int(((p[:, 0] > lo[0]) & (p[:, 0] < hi[0]) & (p[:, 1] > lo[1]) & (p[:, 1] < hi[1])
                  & (p[:, 2] > hi[2] - 0.006)).sum())
        animation.clear_keys(scene)
        return on, per, work, bk

    off, per_off, work_off, _bk = run(AIR_POCKET.replace("M7\n", "").replace("M9\n", ""), False)
    on, per_on, work_on, bk = run(AIR_POCKET, True)
    ctx.metric("frame without air", per_off, "ms")
    ctx.metric("frame with air", per_on, "ms")
    ctx.metric("chips worked out, with air", work_on, "s")
    _check(off > 20, f"only {off} chips on the block without air: the test cut makes too few")
    _check(on <= max(2, off // 20), f"{on} of {off} chips still on the block at the end with air on")
    _check(bk.stats.get("air_s", 0) > 1.0, "the air did not blow (no M7 seen)")
    return (f"chips on the block at the end: {off} without air, {on} with air (blown clean 1 s); "
            f"{per_off:.0f} / {per_on:.0f} ms per frame; {air.codes_text(scene)}")


COOLANT_POCKET = """(T1 D=10. CR=0. - flat end mill)
G21 G90 G94 G17
S9000 M3
G0 X-30 Y-20 Z5
M8
G1 Z-4 F900
G1 X30 F2400
G1 Y-6
G1 X-30
G1 Y8
G1 X30
M9
G0 Z20
G4 P2
M5
M30
"""


@line("milling.coolant", "Milling: coolant floods the tool", "0.2.48",
      what="The test mill cuts a pocket with flood coolant (M8 ... M9) from two automatic hoses: jets and splash "
           "while it cuts, the block gets wet and dries after M9, a frame looks the same whatever frame came "
           "before; the spindle speed sets the splash (task 0257: rim speed, a film on a slow tool, the jets turned "
           "away at speed); the time per frame with and without coolant and a Cycles picture of the flood", order=1640)
def milling_coolant(ctx):
    import bpy
    import numpy as np
    from mathutils import Vector

    from ...blender import animation, coolant, gcode, joints, machining
    machining._RUNTIME.clear()
    scene = ctx.fresh(MILL)
    for name, asm, d in (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (-1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1))):
        o = _ob(scene, asm)
        joints.create(scene, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
    gcode.find_axes(scene)
    tool, stock = _ob(scene, "END MILL D10"), _ob(scene, "STOCK 200x200x40")
    gcode.use_tool(scene, tool)
    gcode.use_workpiece(scene, stock)
    _check(gcode.problem(scene) == "", f"the CNC set-up is not ready: {gcode.problem(scene)}")
    path = os.path.join(ctx.work, "pccheck_coolant.ngc")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(COOLANT_POCKET)
    a = scene.fresing.animations.add()
    a.name, a.tail = "Coolant", 0.0
    b = a.blocks.add()
    b.kind = "GCODE"
    b.gcode_speed, b.gcode_fit, b.gcode_path = "FIT", 3.0, False
    b.gcode_file = path
    gcode.step_changed(scene, b)

    def per_frame(frames):
        shown = list(range(max(1, frames - 30), frames - 10))
        t0 = time.time()
        for f in shown:
            scene.frame_set(f)
        return (time.time() - t0) / len(shown) * 1000.0

    frames = animation.bake(scene, a)["frames"]
    off = per_frame(frames)
    scene.fresing.coolant.enabled = True
    r = animation.bake(scene, a)
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    sp = coolant.spans()
    _check(len(sp) == 1, f"{len(sp)} coolant spans, not 1 (M8 ... M9 not seen)")
    on = per_frame(frames)
    ctx.metric("frame without coolant", off, "ms")
    ctx.metric("frame with coolant", on, "ms")
    mid = int((sp[0, 0] + sp[0, 1]) / 2)

    def liquid(before):
        scene.frame_set(before)
        scene.frame_set(mid)
        jets = bpy.data.objects[coolant.JETS].data
        drops = bpy.data.objects[coolant.DROPS].data
        a_ = np.empty(len(jets.vertices) * 3)
        jets.vertices.foreach_get("co", a_)
        b_ = np.empty(len(drops.vertices) * 3)
        drops.vertices.foreach_get("co", b_)
        return a_, b_
    j1, d1 = liquid(10)
    j2, d2 = liquid(frames)
    _check(len(j1) > 0, "no jets while the coolant flows")
    _check(len(d1) > 0, "no splash at the tool while it cuts")
    _check(np.array_equal(j1, j2) and np.array_equal(d1, d2), "the same frame looks different after another frame")
    root = coolant.root()
    scene.frame_set(int(sp[0, 1]) - 1)
    wet = float(root[coolant.WET_PROP])
    _check(wet > 0.8, f"the block is only {wet:.2f} wet at the end of the flood")
    scene.frame_set(frames)
    later = float(root[coolant.WET_PROP])
    _check(later < wet, "the block does not dry after M9")
    n_wet = len(coolant.wet_parts(scene))
    _check(n_wet >= 1, "no part gets wet")
    # task 0257: the spindle's speed (S9000) is read per frame and sets the look
    from ...core import coolant as core
    rpm = coolant.rpm_at(root, mid)
    _check(rpm == 9000, f"the coolant reads {rpm} rpm at the middle of the flood, not the program's 9000")
    _z, radius = coolant._tool_at(scene, root, mid)
    v = core.rim_speed(rpm, radius)
    _check(4.0 < v < 5.5, f"the D10 at 9000 rpm turns at {v:.2f} m/s at its rim, not about 4.7")
    flow = scene.fresing.coolant.flow
    on1 = lambda t: np.ones_like(np.asarray(t, float))       # noqa: E731
    g = np.array([0.0, 0.0, -core.G])
    slow = core.splash(np.zeros(3), radius, 0.008, 300.0, 25.0, on1, flow, g, rpm=1000)
    fast = core.splash(np.zeros(3), radius, 0.008, 300.0, 25.0, on1, flow, g, rpm=15000)
    film = int((np.linalg.norm(slow.drops[:, :2], axis=1) < radius + 1.2 * core.MM).sum())
    _check(film > 30, f"at 1000 rpm only {film} drops lie on the tool: no film")
    _check(np.median(fast.sizes) < 0.5 * np.median(slow.sizes), "the fast tool's drops are not finer")
    share = core.deflect_share(core.rim_speed(15000, radius), flow)
    _check(share > 0.1 and core.deflect_share(v, flow) == 0.0,
           f"the air layer turns away {share:.0%} at 15000 rpm (expected some) and "
           f"{core.deflect_share(v, flow):.0%} at 9000 (expected none)")
    # a picture of the flood: a camera close to the tool
    scene.frame_set(mid)
    cam = bpy.data.cameras.new("PC check coolant")
    co = bpy.data.objects.new("PC check coolant", cam)
    scene.collection.objects.link(co)
    tip = tool.matrix_world @ gcode._rest_tip(tool)[0]
    co.location = tip + Vector((0.12, -0.24, 0.09))
    co.rotation_euler = ((tip + Vector((0, 0, 0.012))) - co.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = co
    scene.fresing.out_resolution = "preview"
    info = _cpu_still(ctx, scene, "coolant", "Flood coolant at the tool (processor, draft)", model_check=False)
    ctx.metric("still with coolant", info["seconds"], "s")
    return (f"{len(j1) // 3} jet points, {len(d1) // 3} drops; wet {wet:.2f} at M9, {later:.2f} at the end; "
            f"{n_wet} wet parts; {v:.1f} m/s at the rim, {film} film drops at 1000 rpm, {share:.0%} of the jets "
            f"turned away at 15000; {off:.0f} / {on:.0f} ms per frame without / with coolant")


TOOLS_PROGRAM = """(TWO TOOLS)
G21 G90 G94 G17 G54
T1 M6
S3000 M3
G0 X-130 Y-50 Z5
G1 Z-1 F4000
G1 X130
G0 Z10
T2 M6
S6000 M3
G0 X40 Y40 Z5
G1 Z-8 F300
G0 Z10
M5
M30
"""


@line("milling.tools", "Milling: each tool of the tool list cuts with its own shape", "0.2.36",
      what="The test mill runs a program with a tool change: a Ø50 face mill on a BT40 arbor faces a strip 1 mm deep, "
           "then a Ø6 drill in a BT40 chuck (25 mm longer, tip to gauge line) drills a hole 8 mm deep; both are read "
           "back from the milled block, with the length offset and the time per frame", order=1650)
def milling_tools(ctx):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    from ...blender import animation, gcode, joints, machining, tools
    machining._RUNTIME.clear()
    scene = ctx.fresh(MILL)
    for name, asm, d in (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (-1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1))):
        o = _ob(scene, asm)
        joints.create(scene, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
    gcode.find_axes(scene)
    tool, stock = _ob(scene, "END MILL D10"), _ob(scene, "STOCK 200x200x40")
    gcode.use_tool(scene, tool)
    gcode.use_workpiece(scene, stock)
    _check(gcode.problem(scene) == "", f"the CNC set-up is not ready: {gcode.problem(scene)}")
    for ob, op in ((tool, bpy.ops.fresing.mill_add_bit), (stock, bpy.ops.fresing.mill_set_workpiece)):
        for o in bpy.context.selected_objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        _check(op() == {"FINISHED"}, f"'{ob.name}' could not be picked for milling")
    machining.settings(scene).detail = "FINE"
    face = tools.add_row(scene, "FACE", 1)
    face.diameter, face.lead_angle = 0.05, 1.5707963
    face.length, face.holder, face.holder_length = 0.04, "BT40", 0.045      # an arbor (task 0049; BT40: task 0249)
    drill = tools.add_row(scene, "DRILL", 2)
    drill.diameter = 0.006
    drill.length, drill.holder, drill.holder_length = 0.05, "BT40", 0.06    # in a chuck: 25 mm longer
    path = os.path.join(ctx.work, "pccheck_tools.ngc")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(TOOLS_PROGRAM)
    a = scene.fresing.animations.add()
    a.name, a.tail = "Tools", 0.0
    b = a.blocks.add()
    b.kind = "GCODE"
    b.gcode_speed, b.gcode_fit, b.gcode_path, b.gcode_tc_time = "FIT", 4.0, False, 0.5
    b.gcode_file = path
    gcode.step_changed(scene, b)
    r = animation.bake(scene, a)
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    lift = gcode.length_offsets(scene, gcode.Machine(scene), [1, 2], 1).get(2, 0.0) * 1000.0
    _check(abs(lift - 25.0) < 0.01, f"the drill's length offset is {lift:.2f} mm, not 25 mm (tip to gauge line: "
                                    "110 against 85 mm)")
    _check(len(gcode.corners(scene)) >= 2, "milling does not know the program's corners")
    frames = r["frames"]
    t0 = time.time()
    machining.sample(scene)
    ctx.metric("read motion", time.time() - t0, "s")
    t0 = time.time()
    shown = list(range(max(1, frames - 9), frames + 1))
    for f in shown:
        scene.frame_set(f)
    per = (time.time() - t0) / len(shown) * 1000.0
    ctx.metric("frame", per, "ms")
    _check(machining.refresh(scene, force=True), machining.status(scene) or "the block does not show its cut")
    me = stock.data
    mw = stock.matrix_world
    bvh = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    zero = gcode.settings(scene).zero_empty.matrix_world.translation

    def depth(x, y):
        hit = bvh.ray_cast(zero + Vector((x, y, 0.1)), Vector((0, 0, -1)))
        _check(hit[0] is not None, f"nothing under ({x * 1000:.0f}, {y * 1000:.0f}) mm")
        return (zero.z - hit[0].z) * 1000.0

    d_face, d_edge, d_drill = depth(0.0, -0.05), depth(0.0, -0.0245), depth(0.04, 0.04)
    _check(abs(d_face - 1.0) < 0.05, f"the face mill cut {d_face:.2f} mm deep, not 1 mm")
    _check(abs(d_edge) < 0.05, f"the face mill cut wider than Ø50 ({d_edge:.2f} mm deep 25.5 mm from its path)")
    _check(abs(d_drill - 8.0) < 0.05, f"the drill went {d_drill:.2f} mm deep, not 8 mm")
    return (f"face mill 1.00 → {d_face:.2f} mm, drill 8.00 → {d_drill:.2f} mm, BT40 length offset 25.00 → "
            f"{lift:.2f} mm; {per:.0f} ms per frame")


@line("milling.marks", "Milling: tool marks on the cut faces", "0.2.73",
      what="The test mill runs the test tour's three-tool program: a Ø50 face mill faces a strip, a Ø10 end mill "
           "cuts a pocket in two depths, a drill makes a hole. Every cut face must know the tool that made it "
           "(arcs on the floors, lines on the walls, rings in the hole; the face mill's arcs as far apart as the "
           "program's feed and speed say) and the cut faces' material must draw the marks; the Tool marks tick takes "
           "them off and puts them back. A close-up of the cut (processor, draft) and the time to rebuild the "
           "milled block for a frame, with and without marks", order=1660)
def milling_marks(ctx):
    import statistics

    from ...blender import animation, machining, render, toolmarks, tour
    from ...core import toolmarks as tm
    machining._RUNTIME.clear()
    scene = ctx.fresh(MILL)
    tour.build_marks(tour.Build(scene, ctx.work, "pccheck"))
    a = scene.fresing.animations.get(tour.MARKS_ANIM)
    _check(a is not None, "the animation with the program is missing")
    r = animation.bake(scene, a)
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    frames = r["frames"]
    machining.sample(scene)
    note = tour._check_marks(scene)          # arcs, lines and rings are there; the face mill's arcs are F / S apart
    source = machining.marks_source(scene)
    _check("program" in source and not source.startswith("No program"),
           f"the Milling panel does not say the marks come from the program: '{source}'")
    m = machining.settings(scene)
    stock = _ob(scene, "STOCK 200x200x40")

    def has_marks():
        """(the milled mesh knows the moves, the cut faces' material draws marks) as they are now."""
        me = m.cut_mesh
        n = int(me.get(machining.CUT_SLOT, -1))
        _check(0 < n < len(stock.material_slots), "the milled block has no material slot for cut faces")
        return (all(k in me.attributes for k in tm.ATTRS),
                toolmarks.group_node(stock.material_slots[n].material) is not None)

    def rebuild():
        """Median time to write the milled block again for a frame, ms (six frames across the program, each
        three times)."""
        shown = sorted({max(1, round(frames * k / 8)) for k in range(3, 9)})
        for f in shown:                                      # once without the clock: every cut is worked out
            machining.refresh(scene, frame=f, force=True)
        times = []
        for f in shown * 3:
            t1 = time.perf_counter()
            _check(machining.refresh(scene, frame=f, force=True), machining.status(scene) or "no milled block")
            times.append((time.perf_counter() - t1) * 1000.0)
        return statistics.median(times)

    _check(has_marks() == (True, True), "the cut faces have no tool marks although Tool marks is ticked")
    with_marks = rebuild()
    m.marks = False
    _check(has_marks() == (False, False), "Tool marks is switched off, but the cut faces still carry the marks")
    without = rebuild()
    m.marks = True
    _check(has_marks() == (True, True), "Tool marks switched on again did not bring the marks back")
    ctx.metric("rebuild with marks", with_marks, "ms")
    ctx.metric("rebuild without marks", without, "ms")
    # the picture: the tour stop's close-up of the faced strip, the pocket and the hole at the end of the program
    scene.frame_set(scene.frame_end)
    machining.refresh(scene, force=True)
    s = scene.fresing
    s.use_gpu = False
    s.out_resolution = "preview"
    path = os.path.join(ctx.work, "marks.png")
    info = render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "marks", f"Tool marks: faced strip, pocket, drilled hole; drawn x{m.marks_size:g} "
                               "(processor, draft)", model_check=False, width=480)
    ctx.metric("still with marks", info["seconds"], "s")
    return f"{note}; rebuilt in {with_marks:.0f} ms per frame ({without:.0f} ms without marks)"


@line("milling.shows_program", "Milling: the block shows what the program does", "0.2.171",
      what="The test gantry runs the test tour's G-code program (a 2 mm slot with an arc, a tool change, two drilled "
           "holes) with Milling using the CNC machine's tool and workpiece. Every cut face must have tool marks and "
           "every move through the block must take material away (the tool's tip, 0.3 mm up its axis, tested every "
           "0.5 mm along the program); the block is painted, as imported, so its cuts must show bare machined metal. "
           "Then Milling is taken off: the check must find the program running through a block nothing cuts, and Use "
           "the CNC machine's tool and workpiece must put it right", order=1670)
def milling_shows_program(ctx):
    from ...blender import animation, machining, tour
    machining._RUNTIME.clear()
    scene = ctx.fresh(GANTRY)
    tour.build_gantry(tour.Build(scene, ctx.work, "pccheck"))
    a = scene.fresing.animations.get("G-code")
    _check(a is not None, "the animation with the program is missing")
    r = animation.bake(scene, a)
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    t0 = time.time()
    note = tour.check_milling(scene)
    ctx.metric("check", time.time() - t0, "s")
    mat = machining.cut_material(scene, machining.workpiece(scene))
    _check(mat is not None and mat.get("fr_material") == "aluminium_machined",
           f"the painted block's cuts show '{mat.name if mat else 'its paint'}', not bare machined aluminium")
    machining.stop(scene)                             # Milling off: the program still runs through the block
    _check(machining.cnc_unused(scene), "the panels do not offer Use the CNC tool and workpiece")
    a_ = machining.audit(scene)
    _check(a_.get("through", 0) > 0, "the program runs through the block that nothing cuts, but the check does not "
                                     "find it")
    why = machining.use_cnc(scene)
    _check(not why, why)
    r = animation.bake(scene, a)
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    tour.check_milling(scene)
    return note + f"; without Milling: {a_['through']} points of the program inside the uncut block found"


@line("milling.toolpath", "Milling: the app makes the toolpath", "0.2.55",
      what="The toolpath test model: a block and the finished part (pocket, rounded boss, dome, a cap that hangs "
           "over, a hole). The app makes the roughing (flat Ø10) and finishing (ball Ø10) program at Draft, adds its "
           "step, builds it and cuts to the end; the block is measured against the part from above", order=1680)
def milling_toolpath(ctx):
    import numpy as np
    from mathutils import Vector

    from ...blender import animation, machining, toolpath
    machining._RUNTIME.clear()
    scene = ctx.fresh(TOOLPATH, "normal")
    toolpath.set_up_test_model(scene, detail="DRAFT")
    _check(toolpath.problem(scene) == "", toolpath.problem(scene))
    t0 = time.time()
    out = toolpath.make(scene)
    ctx.metric("make", time.time() - t0, "s")
    ctx.metric("moves", out["moves"])
    _check(not out["problems"], "; ".join(out["problems"][:2]))
    _check("Undercut" in out["undercut"], "the cap that hangs over was not reported as an undercut")
    a, _b = toolpath.step(scene)
    r = animation.bake(scene, a)
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    t0 = time.time()
    machining.sample(scene)
    scene.frame_set(scene.frame_end)
    _check(machining.refresh(scene, force=True), machining.status(scene) or "the block does not show its cut")
    ctx.metric("cut to the end", time.time() - t0, "s")
    wp = machining.settings(scene).workpiece
    me = wp.data
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])

    def top(x, y):                          # mm, in the block's own space (the model's: base top at 55)
        hit = bvh.ray_cast(Vector((x * 0.001, y * 0.001, 0.2)), Vector((0, 0, -1)))
        _check(hit[0] is not None, f"nothing under ({x}, {y}) mm")
        return hit[0].z * 1000.0

    got = {"base top": (top(0.0, -30.0), 55.0), "pocket floor": (top(30.0, -21.0), 47.0),
           "boss top": (top(-40.0, -20.0), 65.0), "dome top": (top(-22.0, 18.0), 65.0)}
    for name, (z, want) in got.items():
        _check(z >= want - 0.01, f"the {name} was cut {want - z:.3f} mm too deep")
        _check(z <= want + 0.15, f"the {name} kept {z - want:.3f} mm of stock")
    worst = max(z - want for z, want in got.values())
    del np
    return (f"{out['moves']:,} moves made in {out['seconds']:.1f} s; base, pocket, boss and dome within "
            f"{worst:.3f} mm of the part; undercut reported")


@line("milling.fast_map", "Milling: a long finishing program as a height map", "0.2.117",
      what="The test mill runs a finishing program of 1,500 short moves (a Ø10 ball follows a wavy surface, passes "
           "0.5 mm apart). "
           "The block is worked out as a height map (Fast 3-axis passes, on by itself) and, for comparison, with an "
           "exact cut per move: both must show the same surface, at the depth the program says. The time and the "
           "number of faces of both", order=1690)
def milling_fast_map(ctx):
    from ...blender import machining
    xs = [-30.0 + 1.0 * k for k in range(61)]
    ys = [-6.0 + 0.5 * k for k in range(25)]      # (0.6 mm apart was just below the map's density limit, task 0249)
    scene, frames, stock = _finish_scene(ctx, xs, ys)
    machining.sample(scene)
    m = machining.settings(scene)
    _check(m.fast_map, "Fast 3-axis passes is not on in a new project")
    probes = [(xs[i], ys[j]) for i in (6, 18, 30, 42, 54) for j in (3, 10, 17)]
    got = {}
    for fast in (True, False):
        m.fast_map = fast
        t0 = time.time()
        _check(machining.refresh(scene, frame=float(frames), force=True),
               machining.status(scene) or "the block does not show its cut")
        seconds = time.time() - t0
        used = "height map" in machining.status(scene)
        _check(used == fast, ("the long program was not worked out as a height map" if fast else
                              "Fast 3-axis passes is off, but the height map was still used")
               + f": '{machining.status(scene)}'")
        depth = _top_of(scene, stock)
        got[fast] = (seconds, len(stock.data.polygons), [depth(x, y) for x, y in probes])
    m.fast_map = True
    ctx.metric("height map", got[True][0], "s")
    ctx.metric("exact cuts", got[False][0], "s")
    ctx.metric("faces, height map", got[True][1], "")
    ctx.metric("faces, exact", got[False][1], "")
    apart = max(abs(a - b) for a, b in zip(got[True][2], got[False][2]))
    _check(apart < 0.03, f"the height map and the exact cut are {apart:.3f} mm apart (more than 0.03 mm)")
    off = max(abs(d - _finish_depth(x, y)) for d, (x, y) in zip(got[True][2], probes))
    _check(off < 0.05, f"the cut is {off:.3f} mm away from the depth the program says")
    return (f"{got[True][0]:.1f} s and {got[True][1]:,} faces as a height map, {got[False][0]:.1f} s and "
            f"{got[False][1]:,} faces cut exactly; the two surfaces {apart:.3f} mm apart at most")


@line("milling.liquid", "Milling: coolant collects on the machine", "0.2.263",
      what="The test mill cuts a pocket and an open slot with flood coolant and 'Liquid on the machine' ticked "
           "(Detail Draft): the liquid is worked out with the helper processes, fills the pocket, runs over the "
           "table into the chip tray and down the drain; the same frame twice gives the same liquid, an unchanged "
           "project reads its bake again, a Cycles picture", order=1700)
def milling_liquid(ctx):
    import bpy
    import numpy as np

    from ...blender import coolant, liquid, machining
    machining._RUNTIME.clear()
    liquid.forget()
    scene = ctx.fresh(MILL)
    _a, r = liquid.set_up_test_model(scene, os.path.join(ctx.work, "liquid"))
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    _check(liquid.problem(scene) == "", liquid.problem(scene))
    t0 = time.time()
    info = liquid.bake_now(scene)
    bake = time.time() - t0
    _check(info is not None and "frames" in info, "the liquid was not worked out")
    ctx.metric("liquid bake", bake, "s")
    ctx.metric("liquid per frame", bake * 1000.0 / max(1, info["frames"]), "ms/frame")
    ctx.metric("liquid helpers", info["helpers"], "")
    ctx.metric("liquid cells", sum(info["cells"]), "")
    rd, beds = liquid._open(scene)
    _check(rd is not None, "the bake cannot be read back")
    tot = rd.read(rd.frames[-1])[3]
    on_table = float(rd.read(rd.frames[-1])[0][0].sum()) * beds.geom[0][0] ** 2 * 1e3
    in_tray = float(rd.read(rd.frames[-1])[0][1].sum()) * beds.geom[1][0] ** 2 * 1e3
    _check(on_table > 0.01, f"only {on_table:.3f} l on the table")
    _check(in_tray > 0.01, f"only {in_tray:.3f} l in the chip tray")
    _check(tot["drained"] > 0.0, "nothing went down the drain")
    m9 = int(coolant.spans()[-1, 1])

    def drawn(before):
        scene.frame_set(before)
        scene.frame_set(m9 - 5)
        out = []
        for name in (liquid.OBJ_TABLE, liquid.OBJ_TRAY):
            me = bpy.data.objects[name].data
            co = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", co)
            out.append(co)
        return out
    a1, a2 = drawn(scene.frame_start), drawn(scene.frame_end)
    _check(len(a1[0]) > 0, "no liquid drawn on the table")
    _check(all(np.array_equal(x, y) for x, y in zip(a1, a2)), "the same frame shows other liquid after another frame")
    t0 = time.time()
    for f in range(m9 - 20, m9):
        scene.frame_set(f)
    ctx.metric("liquid shown per frame", (time.time() - t0) * 50.0, "ms/frame")
    liquid.forget()
    t0 = time.time()
    again = liquid.bake_now(scene)
    _check(again is not None and time.time() - t0 < 0.5 * bake + 1.0, "an unchanged project worked the liquid out again")
    # a picture: the block, the table's end and the tray
    from mathutils import Vector
    scene.frame_set(m9 - 5)
    cam = bpy.data.cameras.new("PC check liquid")
    co = bpy.data.objects.new("PC check liquid", cam)
    scene.collection.objects.link(co)
    co.location = Vector((0.55, -1.05, 0.55))
    co.rotation_euler = (Vector((0.05, 0.0, -0.05)) - co.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = co
    scene.fresing.out_resolution = "preview"
    pic = _cpu_still(ctx, scene, "liquid", "Coolant on the table and in the tray (processor, draft)", model_check=False)
    ctx.metric("still with the liquid", pic["seconds"], "s")
    return (f"{info['frames']} frames, {sum(info['cells']):,} cells, {bake:.1f} s with {info['helpers']} helpers; "
            f"{on_table:.2f} l on the table, {in_tray:.2f} l in the tray, {tot['drained']:.2f} l down the drain")
