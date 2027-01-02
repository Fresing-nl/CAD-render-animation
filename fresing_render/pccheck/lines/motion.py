"""PC-check lines: motion - joints, couplings, cables and hoses, tracks, spools, states.

Task 0585d1: moved here from checks.py unchanged (a pure move); the lines run in the order of their ``order=``.
New lines of this area go at the end of this file with the next free ``order=`` (CLAUDE.md section 6).
"""

from __future__ import annotations

import math
import os
import time

from ..checks import (CRANE_A, DATA, F, GANTRY, line, MILL, MILL_CABINET, PATHS, Q, SEA_CABLE, SEQUENCE, SPOOL, _boom_joint,
                      _check, _cpu_still, _ob, _small_output, _tip, _update)  # noqa: F401


LUFFER = os.path.join(DATA, "test_cylinder_a.step")
LINKAGES = os.path.join(DATA, "test_linkage_a.step")
ATC = os.path.join(DATA, "test_atc.step")
FLEX_HOSES = os.path.join(DATA, "test_flex_hoses_a.step")
FLEX_CHAINS = os.path.join(DATA, "test_flex_chains_a.step")
FLEX_AVOID = os.path.join(DATA, "test_flex_avoid_a.step")
TRACKS = os.path.join(DATA, "test_tracks.step")
LAY_LINE = os.path.join(DATA, "test_lay.step")
MOVING_CABLE = os.path.join(DATA, "test_moving.step")
SWIVEL = os.path.join(DATA, "test_swivel.step")
WINCH = os.path.join(DATA, "test_winch.step")


@line("joints.rotate", "Joint: rotate", "0.2.0", (Q, F), requires=("import.crane",),
      what="The crane's boom turns about its pin and comes back", order=520)
def joints_rotate(ctx):
    from ...blender import joints
    scene = ctx.scene_of("import.crane")
    j = _boom_joint(scene)
    before = _tip(scene).copy()
    joints.set_value(j, math.radians(30))
    _update()
    moved = (_tip(scene) - before).length
    joints.set_value(j, 0.0)
    _update()
    back = (_tip(scene) - before).length
    _check(moved > 2.5 and back < 1e-4, f"the boom did not turn as expected (tip moved {moved * 1000:.0f} mm, "
                                        f"back {back * 1000:.2f} mm)")
    joints.remove(scene, j)
    return f"tip moved {moved * 1000:.0f} mm at 30°"


@line("joints.stack", "Joints: slide riding on a rotate (stack)", "0.2.10",
      what="The trolley slides along the boom while the boom turns: the moves add up", order=530)
def joints_stack(ctx):
    from mathutils import Matrix, Vector

    from ...blender import joints
    scene = ctx.fresh(CRANE_A)
    jb = _boom_joint(scene)
    trolley = _ob(scene, "TROLLEY.ASM")
    cad = trolley.matrix_world.translation.copy()
    jt = joints.create(scene, "SLIDE", [trolley], cad, Vector((1, 0, 0)), base=_ob(scene, "BOOM.ASM"), name="Trolley")
    sign = 1 if joints.axis_world(jb)[1].y > 0 else -1
    joints.set_value(jb, math.radians(30))
    joints.set_value(jt, 1.0)
    _update()
    from ...blender import tour
    pivot = Vector(tour.CRANE_PIVOT)
    want = pivot + Matrix.Rotation(sign * math.radians(30), 3, "Y") @ (cad - pivot + Vector((1.0, 0, 0)))
    err = (trolley.matrix_world.translation - want).length
    _check(err < 1e-3, f"the trolley is {err * 1000:.1f} mm off where boom + slide put it")
    return "boom 30° + trolley 1000 mm"


@line("joints.find", "Find joints: the app looks for what can move", "0.2.623",
      what="The crane without joints: the boom's joint and the luffing cylinder are found from the shapes, the "
           "trolley from its name (not ticked by itself); made in one go, move right (the boom goes up, the cylinder follows) and are not proposed twice", order=525)
def joints_find(ctx):
    from ...blender.tour_sets.findjoints import check_crane
    return check_crane(ctx.fresh(CRANE_A))


@line("joints.find_left", "Find joints: what touches nothing, and how far each one goes", "0.2.662",
      what="The mill in its enclosure: the release button goes along with the spindle, both sliding doors are proposed as a "
           "guess, five parts that touch nothing are listed, and the spindle goes down until its end mill meets the table",
      order=527)
def joints_find_left(ctx):
    from ...blender.tour_sets.free_way import check_found
    return check_found(ctx.fresh(MILL_CABINET))


@line("joints.limits", "Joints: Find the limits", "0.2.662",
      what="How far the mill's Z goes until something touches becomes its Min and Max (−92 … 420 mm), with 5 mm left when "
           "that is ticked", order=528)
def joints_limits(ctx):
    from ...blender.tour_sets.free_way import check_limits
    return check_limits(ctx.fresh(MILL_CABINET))


@line("joints.sits_on", "Joints: a new trolley joint is offered to sit on the boom", "0.2.543",
      what="A trolley slide joint made on its own says it rests on the boom; its Sits on button makes it ride the boom",
      order=535)
def joints_sits_on(ctx):
    from mathutils import Vector

    from ...blender import joints
    scene = ctx.fresh(CRANE_A)
    jb = _boom_joint(scene)
    trolley = _ob(scene, "TROLLEY.ASM")
    jt = joints.create(scene, "SLIDE", [trolley], trolley.matrix_world.translation.copy(), Vector((1, 0, 0)),
                       name="Trolley")
    hints = joints.note_rests(scene, jt)
    _check(len(hints) == 1 and hints[0]["sitter"] == "Trolley", f"no 'rests on the boom' line for the trolley: {hints}")
    boom_asm = _ob(scene, "BOOM.ASM")
    _check(hints[0]["onto"] == boom_asm.name, f"it offers to sit on {hints[0]['onto']!r}, not on BOOM.ASM")
    import bpy
    r = bpy.ops.fresing.joint_sits_on(joint=hints[0]["sitter"], onto=hints[0]["onto"])
    _check(r == {"FINISHED"} and jt.base == boom_asm, f"Sits on did not take: {r}, base {jt.base}")
    _check(not joints.rest_hints_for(scene, jt), "the line still shows after Sits on")
    part = _ob(scene, "TROLLEY")
    _update()
    p0 = part.matrix_world.translation.copy()
    joints.set_value(jb, math.radians(10))
    _update()
    moved = (part.matrix_world.translation - p0).length
    joints.set_value(jb, 0.0)
    _update()
    _check(moved > 0.05, f"the boom 10° up moved the trolley only {moved * 1000:.0f} mm")
    return f"trolley rides the boom: {moved * 1000:.0f} mm at 10°"


@line("joints.show", "Joints: a clicked joint shows what it moves", "0.2.224",
      what="Clicking the boom's joint in 4 Motion > Joints lights up the boom, the trolley riding on it lighter", order=540)
def joints_show(ctx):
    from mathutils import Vector

    from ...blender import joint_show, joints
    scene = ctx.fresh(CRANE_A)
    jb = _boom_joint(scene)
    boom = jb.name
    trolley_ob = _ob(scene, "TROLLEY.ASM")
    joints.create(scene, "SLIDE", [trolley_ob], trolley_ob.matrix_world.translation.copy(), Vector((1, 0, 0)),
                  base=_ob(scene, "BOOM.ASM"), name="Trolley")
    s = scene.fresing
    names = [j.name for j in s.joints]
    s.joints_index = names.index(boom)                  # as a click on the list row
    shown = joint_show.active()
    joint_show.clear()
    trolley = {o.name for o in _ob(scene, "TROLLEY.ASM").children_recursive if o.type == "MESH"}
    _check(shown["name"] == boom and shown["main"], f"nothing shown for '{boom}': {shown}")
    _check(trolley and trolley <= set(shown["riders"]) and not trolley & set(shown["main"]),
           "the trolley riding on the boom is not shown in the lighter shade")
    _check(not [o for o in scene.objects if o.select_get()], "showing a joint selected parts")
    return f"{len(shown['main'])} parts lit, {len(shown['riders'])} riding on it"


@line("motion.joint_arrows", "Joints: the arrow styles of a clicked joint", "0.2.379",
      what="The boom's and a trolley's joint shown in each arrow style of Settings > Colours > Joint arrows (curved + "
           "limits, curved, axis + ring, solid curved; both ways + limits, line, solid, travel bar): each has its "
           "shapes, the range and the mark at the value now where it has limits, and the label reads the joint's "
           "name and value", order=550)
def joint_arrows(ctx):
    import math

    from mathutils import Vector

    from ...blender import joint_show, joints, prefs
    scene = ctx.fresh(CRANE_A)
    jb = _boom_joint(scene)
    boom = jb.name
    trolley_ob = _ob(scene, "TROLLEY.ASM")
    joints.create(scene, "SLIDE", [trolley_ob], trolley_ob.matrix_world.translation.copy(), Vector((1, 0, 0)),
                  base=_ob(scene, "BOOM.ASM"), name="Trolley")
    s = scene.fresing
    jb, jt = s.joints[boom], s.joints["Trolley"]
    jb.use_limits, jt.use_limits = True, True
    jb.rot_min, jb.rot_max = math.radians(-10), math.radians(60)
    jt.slide_min, jt.slide_max = 0.0, 1.5
    joints.set_value(jb, math.radians(30))
    joints.set_value(jt, 0.6)
    p = prefs.get()
    keys = ("joint_arrow_slide", "joint_arrow_rotate", "joint_arrow_label")
    was = {k: getattr(p, k) for k in keys} if p is not None else {}
    styles = {}

    def use(kind, st):
        if p is not None:
            setattr(p, "joint_arrow_" + kind, st)
            p.joint_arrow_label = "NAME_VALUE"
            return joint_show._arrow()
        from ...core import joint_arrows as A               # no preferences (Blender as a module): the shapes alone
        j = joint_show.shown_joint()
        m = j.frame.matrix_world
        return A.shapes(m.translation, tuple(tuple(m.col[k][:3]) for k in range(3)), joint_show._arrow_size(),
                        j.kind, joints.get_value(j), joint_show._limits(j),
                        A.Style(**{("rotate" if kind == "rotate" else "slide"): st}))
    try:
        names = [j.name for j in s.joints]
        for name, kind, sts, label in ((boom, "rotate", ("LIMITS", "CURVED", "RING", "SOLID"), f"{boom} · 30.0°"),
                                       ("Trolley", "slide", ("LIMITS", "LINE", "SOLID", "BAR"),
                                        "Trolley · 600.0 mm")):
            s.joints_index = names.index(name)               # as a click on the list row
            _check(joint_show.active()["name"] == name, f"'{name}' is not shown")
            for st in sts:
                sh = use(kind, st)
                _check(sh is not None and (sh.lines or sh.light), f"{name}: the style {st} draws nothing")
                if st == "LIMITS":
                    _check(sh.dots and (sh.fill if kind == "rotate" else True),
                           f"{name}: the range or the mark at now is missing")
                styles[f"{kind} {st}"] = sh.points()
            if p is not None:
                _check(joint_show.label() == label, f"the label reads {joint_show.label()!r}, not {label!r}")
    finally:
        joint_show.clear()
        for k, v in was.items():
            setattr(p, k, v)
    return f"{len(styles)} styles drawn, {max(styles.values())} points at most; label '{boom} · 30.0°'"


@line("joints.cylinder", "Cylinder: follows the arm, the stroke drives it", "0.2.25",
      what="The luffer's arm turns: the cylinder's rod eye stays on its pin; a set stroke turns the arm to the "
           "angle of the triangle pivot – barrel pin – rod pin", order=580)
def joints_cylinder(ctx):
    from mathutils import Matrix, Vector

    from ...blender import build, cylinders, joints
    scene = ctx.fresh(LUFFER)

    def at_y(name, y):              # the cylinder at y = 240 mm (there are two side by side)
        hits = [o for o in scene.objects if o.get(build.PROP_NAME) == name]
        _check(bool(hits), f"the test model has no part '{name}'")
        return min(hits, key=lambda o: abs(o.matrix_world.translation.y - y))

    along_y = Vector((0, 1, 0))
    pivot, barrel_pin, rod_pin = Vector((0.3, 0.24, 1.8)), Vector((1.5, 0.24, 0.45)), Vector((2.4, 0.24, 1.35))
    arm = joints.create(scene, "ROTATE", [_ob(scene, "ARM.ASM")], Vector((0.3, 0.6, 1.8)), along_y, name="Luff")
    c, _notes = cylinders.create(scene, [at_y("CYL.BARREL", 0.24)], [at_y("CYL.ROD", 0.24)],
                                 (barrel_pin, along_y, _ob(scene, "BASE.PIN")),
                                 (rod_pin, along_y, _ob(scene, "ARM.ROD.PIN")))
    _update()
    eye = at_y("ROD.EYE", 0.24)
    eye_centre = eye.matrix_world.inverted() @ rod_pin
    joints.set_value(arm, math.radians(20))
    _update()
    want = pivot + Matrix.Rotation(math.radians(20), 3, "Y") @ (rod_pin - pivot)
    err = (eye.matrix_world @ eye_centre - want).length
    _check(err < 1e-4, f"the rod's eye is {err * 1000:.2f} mm off its pin with the arm at 20°")
    cylinders.set_mode(scene, c, "DRIVE")
    cylinders.set_stroke(scene, c, 0.3)
    a, b = (barrel_pin - pivot).length, (rod_pin - pivot).length
    length0, length = (rod_pin - barrel_pin).length, c.closed_length + 0.3
    expected = (math.acos((a * a + b * b - length0 * length0) / (2 * a * b))
                - math.acos((a * a + b * b - length * length) / (2 * a * b)))
    got = joints.get_value(arm)
    _check(abs(got - expected) < 1e-4, f"stroke 300 mm turned the arm to {math.degrees(got):.2f}°, "
                                       f"not {math.degrees(expected):.2f}°")
    return f"eye on its pin to {err * 1000:.3f} mm; stroke 300 mm → arm {math.degrees(got):.2f}°"


@line("joints.ball_ends", "Ball ends: cylinders and rods that point any way", "0.2.655",
      what="A platform tilts two ways on three cylinders with ball ends (one telescopic), a steering works a drag link and "
           "a tie rod of one part: every ball stays in its socket, and a rod that does not fit is said in mm", order=585)
def joints_ball_ends(ctx):
    import math

    from ...blender import ball_pick, cylinders, joints
    from ..checks import BALL_ENDS
    scene = ctx.fresh(BALL_ENDS)
    ball_pick.set_up_test_model(scene)
    worst = 0.0
    for side, fwd, steer in ((12, 9, 20), (-12, 10, -20), (0, -13, 25)):
        for name, a in (("Tilt sideways", side), ("Tilt forward", fwd), ("Steer", steer)):
            joints.set_value(joints.find(scene, name), math.radians(a))
        _update()
        got = ball_pick.test_errors(scene)
        _check(len(got) == 5, f"{len(got)} cylinders and rods, not 5")
        worst = max(worst, max(got.values()))
    _check(worst < 0.01, f"a ball is {worst:.3f} mm out of its socket")
    c = cylinders.find(scene, "Tie rod")
    _check(not cylinders.reach_problem(c, cylinders.stroke_now(scene, c)), "the tie rod does not fit, but it should")
    joints.set_follows(scene, joints.find(scene, "Knuckle right"), "Knuckle left")     # one to one: it cannot fit
    joints.set_value(joints.find(scene, "Steer"), math.radians(25))
    _update()
    c = cylinders.find(scene, "Tie rod")
    said = cylinders.reach_problem(c, cylinders.stroke_now(scene, c))
    _check("'Tie rod' is" in said and "mm too" in said, f"a rod that does not fit is not said ({said!r})")
    return f"balls in their sockets to {worst:.4f} mm; {said.split(':')[0]} when it cannot fit"


@line("motion.platform", "A platform on six cylinders, kept still at sea", "0.2.671",
      what="A gangway platform is set up from two clicks: its six cylinders are found and follow its sliders; in a rough sea it "
           "stays in its place while the ship moves, every ball stays in its socket, and a stroke that is too short is said "
           "with its time. A table on three cylinders beside it (one telescopic)", order=586)
def motion_platform(ctx):
    import time

    from ...blender import animation, cylinders, joints, platforms
    from ..checks import PLATFORMS
    scene = ctx.fresh(PLATFORMS)
    t0 = time.time()
    a = platforms.set_up_test(scene)
    ctx.metric("find and set up two platforms", time.time() - t0, "s")
    gang, table = list(platforms.platforms(scene))
    _check([len(platforms.cylinders_of(scene, i)) for i in (gang, table)] == [6, 3], "not six and three cylinders found")
    table.tilt_x = 1.4                                    # further than any cylinder reaches: it stops by itself
    _update()
    said = platforms.state_words(scene, table)[0]
    _check(said.startswith("Stops here") and platforms.margin(scene, table)[0] > -1e-4, f"the slider did not stop: {said}")
    platforms.back_to_start(scene, table)
    info = animation.bake(scene, a)
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    got = platforms.test_check(scene)
    _check(got["ball"] < 0.01, f"a ball is {got['ball']:.3f} mm out of its socket")
    _check(got["still"] < 0.05, f"the platform moves {got['still']:.3f} mm while it is kept still")
    _check(got["ship"] > 100, f"the ship moved only {got['ship']:.0f} mm")
    c = platforms.cylinders_of(scene, gang)[0]
    name = c.name
    c.full_stroke = c.full_stroke * 0.55
    animation.bake(scene, a)
    lines = platforms.film_words(platforms.platforms(scene)[0])[0]
    _check(len(lines) == 1 and f"'{name}' runs out of stroke at" in lines[0], f"a stroke too short is not said: {lines}")
    return (f"ship {got['ship']:.0f} mm, platform {got['still']:.4f} mm, balls to {got['ball']:.4f} mm; {lines[0]}")


@line("joints.closed_ring", "Closed rings: the app works out what follows", "0.2.665",
      what="A scissor lift pushed by a lever and a rod: the lever moves arms and platform, and out of reach is said in mm. "
           "A helicopter's swashplate: the rotor turns while the plate tilts, built and read between the frames too",
      order=588)
def joints_closed_ring(ctx):
    import math

    from ...blender import animation, joints, loops
    from ...blender import loops_examples as X
    from ..checks import RING_LIFT, SWASHPLATE
    scene = ctx.fresh(RING_LIFT)
    X.set_up_test_lift(scene)
    worst = 0.0
    for deg in (-20, 20, 7):
        joints.set_value(joints.find(scene, "Lever"), math.radians(deg))
        _update()
        worst = max(worst, X.test_lift_errors(scene)["worst"])
    _check(worst < 0.01, f"the lift's ring is {worst:.3f} mm open")
    joints.set_value(joints.find(scene, "Lever"), math.radians(80), use_limits=False)
    _update()
    said = scene.fresing.loops_note
    _check("mm too" in said, f"out of reach is not said ({said!r})")
    scene = ctx.fresh(SWASHPLATE)
    X.set_up_test_swashplate(scene)
    n = sum(loops.is_worked(j) for j in scene.fresing.joints)
    _check(n == 8, f"{n} joints worked out, not 8")
    a = scene.fresing.animations.add()
    for kind, joint, field, to in (("MOTOR", "Rotor", "speed_rpm", 60.0), ("JOINT", "Tilt X", "to_angle", 0.12),
                                   ("JOINT", "Height", "to_dist", 0.03)):
        b = a.blocks.add()
        b.kind, b.joint, b.duration = kind, joint, 1.0
        setattr(b, field, to)
    animation.bake(scene, a)
    film = 0.0
    for k in range(20):
        t = 1 + k * 1.25
        scene.frame_set(int(t), subframe=t - int(t))
        _update()
        film = max(film, X.test_swash_errors(scene)["worst"])
    _check(film < 0.2, f"the swashplate's ring opens {film:.2f} mm in the film")
    return f"closed to {worst:.4f} mm by hand, {film:.3f} mm in a film also between its frames; {said.split(' to get')[0]}"


@line("motion.swashplate", "A helicopter's swashplate from five clicks", "0.2.699",
      what="Housing, mast, two rings and one blade are given: the links, cylinders, scissor and the other three blades are found "
           "and set up. Every link keeps its length at 40 slider places while the rotor turns, a slider stops where a cylinder ends "
           "and says which, and in a film too", order=589)
def motion_swashplate(ctx):
    import random
    import time

    from ...blender import animation, loops_examples, swashplate
    from ..checks import SWASHPLATE
    scene = ctx.fresh(SWASHPLATE)
    t0 = time.time()
    a = swashplate.set_up_test(scene)
    ctx.metric("find and set up a swashplate", time.time() - t0, "s")
    item = swashplate.active(scene)
    n = {k: len(swashplate.used(swashplate.made(item), k)) for k in ("LINK", "LEG", "SCISSOR", "PIN")}
    _check(n == {"LINK": 4, "LEG": 3, "SCISSOR": 1, "PIN": 1}, f"not everything was found: {n}")
    rnd, worst = random.Random(5), 0.0
    for _ in range(40):
        item.height, item.tilt_x, item.tilt_y = (rnd.uniform(-0.04, 0.04), rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2))
        item.rotor = rnd.uniform(-7.0, 7.0)
        _update()
        worst = max(worst, loops_examples.test_swash_errors(scene)["worst"])
    _check(worst < 0.01, f"a link is {worst:.3f} mm off")
    swashplate.back_to_start(scene, item)
    item.height = 0.5                                     # further than any cylinder reaches: it stops by itself
    said = swashplate.state_words(scene, item)[0]
    _check(said.startswith("Stops here"), f"the slider did not stop: {said}")
    swashplate.back_to_start(scene, item)
    info = animation.bake(scene, a)
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    film = 0.0
    for k in range(24):
        scene.frame_set(1 + round(k * (scene.frame_end - 1) / 23))
        _update()
        film = max(film, loops_examples.test_swash_errors(scene)["worst"])
    _check(film < 0.05, f"a link is {film:.3f} mm off in the film")
    return f"links to {worst:.4f} mm by the sliders, {film:.4f} mm in the film; {said}"


@line("joints.follow_curve", "Follow by a curve, by two joints, and stop at a limit", "0.2.659",
      what="One shaft lifts a tappet by a cam and turns a Geneva wheel, a carrier turns with a sun and a ring together, a "
           "bolt stops while its pusher goes on: every part stands where its real machine would hold it, over ten turns",
      order=587)
def joints_follow_curve(ctx):
    from ...blender import follow_example, joints
    from ..checks import CAMS
    scene = ctx.fresh(CAMS)
    follow_example.set_up_test_model(scene)
    worst = {}
    for shaft, sun, ring, push in ((45, 90, 0, 30), (205, -300, 80, 60), (1165, 500, -120, 95), (3600, 0, 0, 0),
                                   (-3435, -720, 160, 100)):
        for name, v in (("Shaft", shaft), ("Sun", sun), ("Ring", ring), ("Pusher", push)):
            j = joints.find(scene, name)
            joints.set_value(j, joints.from_display(j.kind, v))
        _update()
        for name, off in follow_example.test_errors(scene).items():
            worst[name] = max(worst.get(name, 0.0), off)
    _check(len(worst) == 7, f"{len(worst)} followers, not 7")
    _check(max(worst.values()) < 0.02, f"a follower stands beside its place (° / mm): {worst}")
    try:
        joints.set_second(scene, joints.find(scene, "Ring"), "Carrier", 1.0)
        said = ""
    except RuntimeError as exc:
        said = str(exc)
    _check(bool(said), "a circle of joints that follow each other was not refused")
    return (f"tappet to {worst['Tappet']:.4f} mm, Geneva wheel to {worst['Geneva wheel']:.4f}°, carrier to "
            f"{worst['Carrier']:.5f}°; a circle is refused")


@line("joints.ready", "Ready joints: ball, universal, screw, shaft, flat face, pin in a slot", "0.2.688",
      what="The six ready joints are made on the test model from the clicks a user makes and put in 40 positions: every part "
           "stands where its real machine would hold it; one is taken apart and one removed, nothing jumps", order=589)
def joints_ready(ctx):
    import math

    from ...blender import joint_sets, joints, ready_joints_example as X
    from ...core import joint_sets as J
    from ..checks import READY_JOINTS
    scene = ctx.fresh(READY_JOINTS)
    names = X.set_up_test_model(scene)
    _check(len(joint_sets.every(scene)) == 6, f"{len(joint_sets.every(scene))} ready joints, not 6")
    worst = {}
    for k in range(40):
        s = lambda m, n, k=k: m * math.sin(n * k + 0.3)                                         # noqa: E731
        X.put(scene, J.BALL, tilt1=s(170, 0.7), tilt2=s(170, 1.1), turn=s(180, 1.9))
        X.put(scene, J.UNIVERSAL, **{"in": 27.0 * k - 500})
        X.put(scene, J.SCREW, turn=s(3600, 1.3))
        X.put(scene, J.CYLINDRICAL, along=s(100, 0.9), turn=s(360, 1.7))
        X.put(scene, J.FLAT, x=s(100, 0.8), y=s(100, 1.2), turn=s(180, 0.5))
        X.put(scene, J.SLOT, along=s(120, 1.0), turn=s(90, 0.6))
        _update()
        for kind, off in X.test_errors(scene).items():
            worst[kind] = max(worst.get(kind, 0.0), off)
    _check(len(worst) == 6 and max(worst.values()) < 0.02, f"a part stands beside its joint (mm): {worst}")
    hook = _ob(scene, "HOOK")
    before = hook.matrix_world.copy()
    joint_sets.take_apart(scene, joint_sets.find(scene, names[J.BALL]))
    joint_sets.remove(scene, joint_sets.find(scene, names[J.FLAT]))
    _update()
    _check((hook.matrix_world.translation - before.translation).length < 1e-6, "the hook jumped when its joint was taken apart")
    _check(len(joint_sets.every(scene)) == 4 and len(scene.fresing.joints) == 12
           and joints.find(scene, "Hook: tilt 1") is not None, "taking apart or removing went wrong")
    return "every part to " + ", ".join(f"{J.KINDS[k].name.lower()} {v:.4f}" for k, v in worst.items()) + " mm in 40 positions"


@line("joints.mechanism", "Mechanisms: scissor lift height, slider-crank", "0.2.26",
      what="A 3-stage scissor lift is made from its arms (pins found by themselves): the platform goes to 1.5 m "
           "and every arm follows; a slider-crank's piston sits where the formula says", order=590)
def joints_mechanism(ctx):
    import time

    from ...blender import linkages
    scene = ctx.fresh(LINKAGES)

    def axis_xz(name):
        part = _ob(scene, name)
        p = part.matrix_world @ __import__("mathutils").Vector(part.data["fr_axes"][0:3])
        return p.x, p.z

    arms = [_ob(scene, f"LIFT.ARM.{s}.{i}") for i in (1, 2, 3) for s in ("IN", "OUT")]
    t0 = time.time()
    m = linkages.create(scene, "SCISSOR", [[a] for a in arms] + [[_ob(scene, "LIFT.PLATFORM.ASM")]],
                        base=_ob(scene, "LIFT.BASE.ASM"))
    ctx.metric("mechanism set-up", time.time() - t0, "s")
    t0 = time.time()
    m.height = 1.5
    ctx.metric("scissor 0.78 → 1.5 m", (time.time() - t0) * 1000.0, "ms")
    _update()
    _update()
    x, z = axis_xz("LIFT.PLATFORM.PIN")
    _check(abs(z - 1.6) < 1e-4, f"the platform's pin is at {z * 1000:.1f} mm, not 1600 mm")
    from ...blender import build
    rollers = [o for o in scene.objects if o.get(build.PROP_NAME) == "LIFT.ROLLER"]
    low = min(rollers, key=lambda o: o.matrix_world.translation.z)          # the bottom one, on the base
    p = low.matrix_world @ __import__("mathutils").Vector(low.data["fr_axes"][0:3])
    rx, rz = p.x, p.z
    want = math.cos(math.asin(0.5))                                  # 3 stages of 1 m at 30°: the roller at cos 30°
    _check(abs(rx - want) < 1e-4 and abs(rz - 0.1) < 1e-4,
           f"the bottom roller is at ({rx * 1000:.1f}, {rz * 1000:.1f}) mm, not ({want * 1000:.1f}, 100.0)")
    s = linkages.create(scene, "SLIDER", [[_ob(scene, n)] for n in ("CRANK.CRANK.ASM", "CRANK.ROD.ASM",
                                                                         "CRANK.PISTON.ASM")],
                        base=_ob(scene, "CRANK.BASE.ASM"))
    j = linkages.input_joint(scene, s)
    from ...blender import joints
    joints.set_value(j, math.radians(100))
    _update()
    _update()
    bx, bz = axis_xz("CRANK.CRANK.PIN")
    t = math.atan2(bz - 0.3, bx - 3.2)
    want = 3.2 + 0.1 * math.cos(t) + math.sqrt(0.09 - (0.1 * math.sin(t) - 0.02) ** 2)
    px, _pz = axis_xz("CRANK.ROD.PIN")
    _check(abs(px - want) < 1e-4, f"the piston's pin is at x {px * 1000:.2f} mm, not {want * 1000:.2f} mm")
    return f"platform 1500 mm, roller on its line; piston to {abs(px - want) * 1000:.3f} mm"


GCODE_TEST = """(T1 D=6. CR=0. - flat end mill)
(T2 D=4. CR=2. - ball end mill)
G21 G90 G94 G17
T1 M6
S8000 M3
G0 X-40 Y-30 Z5
G1 Z-2 F600
G1 X40 F1500
G2 X40 Y30 I0 J30
G18 G3 X20 Z-2 I-10 K0
G17 G0 Z10
T2 M6
G98 G81 X-60 Y60 Z-5 R2 F300
X-40
G80
G53 G0 Z0
M30
"""


@line("motion.flex", "Hoses, a cable and drag chains follow the motion", "0.2.78",
      what="A luffing arm with three hydraulic hoses and a hanging cable, a gantry with a drag chain on each axis: "
           "posed and in a built animation the hose ends stay on their fittings, the hoses keep their length, the "
           "chains' links keep their length and the moving ends stay on their parts; the same frame always gives "
           "the same shape", order=600)
def motion_flex(ctx):
    import numpy as np

    from ...blender import animation, cameras, flex, joints, render, tour
    scene = ctx.fresh(FLEX_HOSES)
    s = scene.fresing
    t0 = time.time()
    made = flex.set_up_test_hoses(scene)
    ctx.metric("add 4 hoses", time.time() - t0, "s")
    _check(len(made["items"]) == 4, f"only {len(made['items'])} of the 4 hoses were made")
    # posed by hand (no animation): the hoses follow at once
    joints.set_value(joints.find(scene, "Luff"), math.radians(15.0))
    joints.set_value(joints.find(scene, "Slide"), 0.3)
    _update()
    flex.refresh(scene)
    end, stretch, _chord = tour.flex_errors(scene)
    _check(end < 1e-4, f"posed by hand, a hose end is {end * 1000:.2f} mm off its fitting")
    _check(stretch < 0.005, f"posed by hand, a hose changed its length by {stretch * 100:.2f} %")
    joints.set_value(joints.find(scene, "Luff"), 0.0)
    joints.set_value(joints.find(scene, "Slide"), 0.0)
    _update()
    # a built animation: every frame's shape is worked out at Build
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "Hoses view")
    a = s.animations.add()
    a.name, a.tail, a.fps = tour.HOSES_ANIM, 0.0, "25"
    tour.hoses_motion(a)
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build with hoses", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour._check_hoses(scene)
    item = flex.find(scene, made["items"][0])
    shapes = []
    for before in (10, 90):                       # the same frame after another frame: the same shape
        scene.frame_set(before)
        scene.frame_set(50)
        _update()
        shapes.append(np.array(flex.shape_now(scene, item)))
    _check(float(np.abs(shapes[0] - shapes[1]).max()) == 0.0, "frame 50 looks different after frame 10 than after "
                                                              "frame 90")
    _small_output(s)
    s.use_gpu = False
    scene.frame_set(50)
    path = os.path.join(ctx.work, "flex_hoses.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "flex_hoses", "Arm up: three hoses and the cable bent along (processor, draft)")

    scene = ctx.fresh(FLEX_CHAINS)
    s = scene.fresing                             # (the first project is closed: its settings are gone)
    made = flex.set_up_test_chains(scene)
    _check(len(made["items"]) == 3, f"only {len(made['items'])} of the 3 drag chains were made")
    worst_end = worst_link = 0.0
    for x, y, z in ((0.14, 0.0, 0.0), (-0.14, 0.09, 0.05), (0.0, -0.09, -0.04)):
        for name, v in (("X", x), ("Y", y), ("Z", z)):
            joints.set_value(joints.find(scene, name), v)
        _update()
        flex.refresh(scene)
        end, _stretch, chord = tour.flex_errors(scene)
        worst_end, worst_link = max(worst_end, end), max(worst_link, chord)
        for it in s.flex:
            _check(not it.problem, f"'{it.name}': {it.problem}")
    _check(worst_end < 1e-5, f"a chain's moving end is {worst_end * 1000:.3f} mm off its part")
    _check(worst_link < 1e-5, f"a chain link is {worst_link * 1000:.3f} mm off its link length")
    return f"{note}; 3 chains: moving ends to {worst_end * 1000:.3f} mm"


@line("motion.drawn", "Hoses, a drag chain and a cable route drawn by clicking", "0.2.180",
      what="Task 0240: on the hoses model a hose is drawn by four clicks (two fittings, two clips) in place of a CAD "
           "hose, which is hidden; posed at three luff angles its ends and clips stay on their parts and it keeps its "
           "length. On the gantry a drag chain is drawn between the X chain's two brackets: its links stay one pitch "
           "apart and its moving end on its bracket as X travels. On the cable model a route is drawn by clicking the "
           "drum, two sheaves and the chute: it reads the same six contacts as the CAD rope and its sheaves turn with it", order=610)
def motion_drawn(ctx):
    import numpy as np

    from ...blender import build, drawn, flex, joints, paths, tour
    scene = ctx.fresh(FLEX_HOSES)
    flex.set_up_test_hoses(scene)
    root = build.model_roots(scene)[0]
    t0 = time.time()
    name = tour.drawn_hose_setup(scene, root)
    ctx.metric("draw a hose through two clips", time.time() - t0, "s")
    it = flex.find(scene, name)
    _check(it is not None and len(it.clips) == 2, "the drawn hose or its clips are missing")
    cad = next(o for o in scene.objects if o.get(build.PROP_NAME) == "HYDRAULIC HOSE ARM")
    _check(cad.get(build.PROP_EXCLUDED) and cad.hide_render, "the CAD hose it replaces still shows")
    worst = 0.0
    for deg in (0.0, 15.0, -12.0):
        joints.set_value(joints.find(scene, "Luff"), math.radians(deg))
        _update()
        flex.refresh(scene)
        it = flex.find(scene, name)
        line = flex.shape_now(scene, it)
        stops = [drawn.world_spot(it.a_part, it.a_point, it.a_dir)[0]]
        stops += [drawn.world_spot(c.part, c.point, c.dir)[0] for c in it.clips]
        stops.append(drawn.world_spot(it.b_part, it.b_point, it.b_dir)[0])
        worst = max([worst] + [float(np.linalg.norm(line - p, axis=1).min()) for p in stops])
        _check(not it.problem, f"at {deg:.0f}°: {it.problem}")
    _check(worst < 1e-4, f"the drawn hose is {worst * 1000:.3f} mm off an end or a clip")

    scene = ctx.fresh(FLEX_CHAINS)
    flex.set_up_test_chains(scene)
    name = tour.drawn_chain_setup(scene, build.model_roots(scene)[0])
    chord = end = 0.0
    for x in (0.14, -0.14, 0.0):
        joints.set_value(joints.find(scene, "X"), x)
        _update()
        flex.refresh(scene)
        it = flex.find(scene, name)
        pins = flex.pins_now(scene, it)
        chord = max(chord, float(np.abs(np.linalg.norm(np.diff(pins, axis=0), axis=1) - it.pitch).max()))
        end = max(end, float(np.linalg.norm(pins[-1] - drawn.world_spot(it.b_part, it.b_point, (1, 0, 0))[0])))
        _check(not it.problem, f"X at {x * 1000:.0f} mm: {it.problem}")
    _check(chord < 1e-5 and end < 1e-4, f"the drawn chain: links {chord * 1000:.4f} mm off, end {end * 1000:.3f} mm off")

    scene = ctx.fresh(PATHS)
    name = tour.drawn_cable_setup(scene, build.model_roots(scene)[0])
    it = paths.find(scene, name)
    kinds = [c.kind for c in it.contacts]
    _check(kinds == ["SHEAVE", "SHEAVE", "SHEAVE", "ROLLER", "ROLLER", "CHUTE"], f"the drawn route reads {kinds}")
    lead = joints.find(scene, it.joint)
    turning = [joints.find(scene, c.joint) for c in it.contacts if c.kind in paths.TURNING and c.joint]
    _check(len(turning) == 5 and all(j is not None and j.follows == lead.name for j in turning),
           "not every sheave and roller turns with the drawn cable")
    return (f"hose through 2 clips on its parts to {worst * 1000:.3f} mm; chain links to {chord * 1000:.4f} mm; "
            "cable route: 6 contacts, 5 turning")


@line("motion.flex_avoid", "A hose avoids other parts; a route shaped by a via point", "0.2.225",
      what="Task 0298: on the avoid model (a block in a Ø20 hose's way, a lift that goes 400 mm down) the hose with "
           "'Avoid other parts' on stays out of the block at five lift heights (without it, it sags 85 mm into it), "
           "and in a built animation at every frame. Then a via point is set beside the block: the hose runs through "
           "it and it rides with the lift; the clash check with 'Check hoses' lists nothing for it", order=620)
def motion_flex_avoid(ctx):
    import numpy as np

    from ...blender import animation, build, clash, flex, flex_avoid, flex_route, joints, tour
    from ...core import flex as fcore
    scene = ctx.fresh(FLEX_AVOID)
    made = flex.set_up_test_avoid(scene, avoid=False)
    it = flex.find(scene, made["items"][0])
    block = next(o for o in scene.objects if o.get(build.PROP_NAME) == "BLOCK")
    body = flex_avoid.body_of(block)

    def gap():
        inv = np.linalg.inv(flex_avoid._rigid(np.array(block.matrix_world)))
        pts = fcore.resample(flex.shape_now(scene, it), 400)
        return float(body.distance(pts @ inv[:3, :3].T + inv[:3, 3])[0].min()) - 0.5 * it.diameter

    def lift(v):
        joints.set_value(joints.find(scene, "Lift"), v)
        _update()
        flex.refresh(scene)
    lift(-0.4)
    off = gap()
    _check(off < -0.05, f"without 'Avoid other parts' the hose should sag into the block (it is {off * 1000:.0f} mm off)")
    it.avoid = True
    t0 = time.time()
    worst = 1.0
    for v in (-0.4, -0.3, -0.15, 0.0, 0.1):
        lift(v)
        worst = min(worst, gap())
    ctx.metric("a hose that avoids a block, five lift heights", time.time() - t0, "s")
    _check(worst > -0.0025, f"with 'Avoid other parts' the hose still goes {-worst * 1000:.1f} mm into the block")
    lift(0.0)
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = "Lift", 0.0, "25"
    tour.avoid_motion(a)
    t0 = time.time()
    r = animation.bake(scene, a)
    ctx.metric("build the avoid animation", time.time() - t0, "s")
    _check(not r["warnings"], "; ".join(r["warnings"]))
    built = 1.0
    for f in range(scene.frame_start, scene.frame_end + 1, 5):
        scene.frame_set(f)
        built = min(built, gap())
    _check(built > -0.0025, f"in the built animation the hose goes {-built * 1000:.1f} mm into the block")
    scene.fresing.clash.check_hoses = True
    run = clash.check(scene, store=False)
    _check(not [x for x in run.rows if it.part.name in x.names], "the clash check lists the hose that avoids parts")
    tour._route_on(scene)
    it = flex.find(scene, made["items"][0])
    _check(flex_route.count(it) == 1, "the via point was not set")
    miss = 0.0
    for f in range(scene.frame_start, scene.frame_end + 1, 10):
        scene.frame_set(f)
        via = flex_route.stops_now(it)[1][0]
        miss = max(miss, float(np.linalg.norm(flex.shape_now(scene, it) - via, axis=1).min()))
    _check(miss < 1e-4, f"the hose misses its via point by {miss * 1000:.2f} mm")
    return (f"off: {-off * 1000:.0f} mm in the block; on: at most {max(-worst, -built, 0.0) * 1000:.2f} mm (live and "
            f"built); through its via point to {miss * 1000:.3f} mm")


@line("motion.flex_kinds", "Hose and cable kinds, chain types and standard sizes", "0.2.182",
      what="Task 0243: on the hoses model six hoses are drawn and each gets a kind – hydraulic, steel-braided, "
           "pneumatic, protective sleeve, machine cable, power cable: a size pick sets its diameter and smallest bend, "
           "the tube is drawn that thick, each kind has its own look (one shared material per kind and colour), a "
           "number typed by hand makes the size Custom. On the gantry a drawn drag chain is open, closed, half-open and "
           "steel in turn: links one pitch apart, its moving end on its bracket as X travels. A small processor render "
           "of the six hoses. Task 0376: the hydraulic hose gets a red ID band near each end (its look draws it, the "
           "tube knows its length); open, half-open and steel chains have cables inside, a closed one none", order=630)
def motion_flex_kinds(ctx):
    import numpy as np

    from ...blender import build, cameras, drawn, flex, joints, render, tour
    from ...core import flex_kinds
    scene = ctx.fresh(FLEX_HOSES)
    flex.set_up_test_hoses(scene)
    root = build.model_roots(scene)[0]
    t0 = time.time()
    names = tour.kind_row_setup(scene, root)
    ctx.metric("six hoses drawn and given a kind", time.time() - t0, "s")
    looks = set()
    worst = 0.0
    for name, kid in zip(names, tour.KIND_ROW):
        it = flex.find(scene, name)
        sz = flex_kinds.size(kid, it.size_id)
        _check(sz is not None and abs(it.diameter - sz.od) < 1e-6 and abs(it.min_radius - sz.bend) < 1e-6,
               f"'{name}' does not have its standard size's numbers")
        worst = max(worst, abs(2.0 * tour._tube_radius(scene, it) - sz.od))
        looks.add(it.part.material_slots[0].material.name)
        _check(not it.problem, f"'{name}': {it.problem}")
    _check(worst < 1e-4, f"a hose is drawn {worst * 1000:.2f} mm off its size's diameter")
    _check(len(looks) == len(names), "two kinds share one look")
    band = tour._band_check(scene, _banded(scene, names))          # task 0376: the ID band
    it = flex.find(scene, names[2])
    it.diameter = it.diameter + 0.001
    _check(it.size == "CUSTOM", "a diameter typed by hand did not make the size Custom")
    it.size = "OD8"
    _check(abs(it.diameter - 0.008) < 1e-6, "the size 8 mm did not set the diameter")
    m = root.matrix_world
    from mathutils import Vector
    cam = cameras.add_camera(scene, "ISO", 32.0, name="PC check kinds")
    at, target = m @ Vector((2.15, 2.23, 1.05)), m @ Vector((2.15, 1.17, 0.3))
    from mathutils import Matrix
    cam.matrix_world = Matrix.Translation(at) @ (target - at).normalized().to_track_quat("-Z", "Y").to_matrix().to_4x4()
    scene.camera = cam
    s = scene.fresing
    _small_output(s)
    s.use_gpu = False
    path = os.path.join(ctx.work, "flex_kinds.png")
    info = render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "flex_kinds", "Hose and cable kinds (processor, draft)", model_check=False)

    scene = ctx.fresh(FLEX_CHAINS)
    flex.set_up_test_chains(scene)
    name = tour.drawn_chain_setup(scene, build.model_roots(scene)[0])
    chord = end = 0.0
    for kid in ("OPEN", "CLOSED", "HALF", "STEEL"):
        it = flex.find(scene, name)
        it.chain_kind = kid
        _check(flex_kinds.size(kid, it.size_id) is not None, f"the {kid.lower()} chain got no standard size")
        for x in (0.14, -0.14):
            joints.set_value(joints.find(scene, "X"), x)
            _update()
            flex.refresh(scene)
            it = flex.find(scene, name)
            pins = flex.pins_now(scene, it)
            chord = max(chord, float(np.abs(np.linalg.norm(np.diff(pins, axis=0), axis=1) - it.pitch).max()))
            end = max(end, float(np.linalg.norm(pins[-1] - drawn.world_spot(it.b_part, it.b_point, (1, 0, 0))[0])))
            _check(not it.problem, f"{kid.lower()} chain, X at {x * 1000:.0f} mm: {it.problem}")
            faces = tour._fill_faces(scene, it)        # task 0376: cables inside an open chain
            _check((faces > 0) == (kid != "CLOSED"), f"the {kid.lower()} chain has {faces} cable faces inside")
    _check(chord < 1e-5 and end < 1e-4, f"chain types: links {chord * 1000:.4f} mm off, end {end * 1000:.3f} mm off")
    return (f"6 kinds, Ø to {worst * 1000:.3f} mm, {len(looks)} looks; {band}; 4 chain types: links to "
            f"{chord * 1000:.4f} mm, cables inside the open ones; render {info['seconds']} s")


def _banded(scene, names):
    """Task 0376: the kind row's hydraulic hose with the tour's red ID band."""
    from ...blender import flex, tour
    it = flex.find(scene, tour.KIND_BAND[0])
    _check(it is not None and it.name in names, "the hydraulic hose of the kind row is missing")
    it.id_band = tour.KIND_BAND[1]
    return it


@line("motion.paths", "A cable runs over sheaves, rollers and a chute", "0.2.80",
      what="A winch drum full of wire rope, an A-frame with two grooved sheaves, a V-roller cradle and a chute (task "
           "0263: real size): the wire rope is read from its CAD solid and comes off the drum, a winch drum of Drums "
           "and carousels, layer by layer; it lies in the grooves; a Run motor step moves it at 10 m/min, the "
           "sheaves and the rollers turn exactly with it and the drum as far as that on its layer; the rope follows "
           "the luffing A-frame, and its strands have moved by the length that ran", order=640)
def motion_paths(ctx):
    from ...blender import animation, cable_looks, cameras, joints, paths, render, tour
    scene = ctx.fresh(PATHS)
    s = scene.fresing
    t0 = time.time()
    made = paths.set_up_test_model(scene, winch=True)
    ctx.metric("read the cable", time.time() - t0, "s")
    item = paths.find(scene, made["cable"])
    kinds = [c.kind for c in item.contacts]
    _check(kinds == ["SHEAVE", "SHEAVE", "ROLLER", "ROLLER", "CHUTE"] and item.a_kind == "SPOOL",
           f"the rope should come off the winch drum and touch 2 sheaves, 2 rollers and a chute; found: "
           f"{', '.join(kinds) or 'nothing'}")
    _check(abs(item.diameter - 0.024) < 0.0005, f"the rope's diameter was read as {item.diameter * 1000:.1f} mm (24)")
    # posed by hand (no animation): the rope follows the A-frame at once
    before = paths.shape_now(scene, item).copy()
    joints.set_value(joints.find(scene, "Luff"), math.radians(10.0))
    _update()
    paths.refresh(scene)
    item = paths.find(scene, made["cable"])
    _check(paths.status(scene, item)[1] == "OK", f"posed by hand, the cable says: {paths.status(scene, item)[0]}")
    after = paths.shape_now(scene, item)
    _check(after.shape != before.shape or float(abs(after - before).max()) > 0.02,
           "posed by hand, the rope did not follow the A-frame")
    joints.set_value(joints.find(scene, "Luff"), 0.0)
    _update()
    paths.refresh(scene)
    # a built animation: 6 s at 10 m/min while the A-frame luffs
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "Cable view")
    a = s.animations[made["animation"]]
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build with the cable", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour._check_cables(scene)
    scene.frame_set(scene.frame_end)
    _update()
    item = paths.find(scene, made["cable"])
    ran = joints.get_value(joints.find(scene, item.joint))
    shown = float(item.part[cable_looks.PAY]) - cable_looks.PAY_BIAS
    _check(abs(ran - 1.0) < 0.01, f"{ran:.3f} m of rope ran in 6 s at 10 m/min (1.000 m expected)")
    _check(abs(shown - ran) < 1e-3, f"the rope's strands are {abs(shown - ran) * 1000:.1f} mm off the rope itself")
    _small_output(s)
    s.use_gpu = False
    scene.frame_set(60)
    path = os.path.join(ctx.work, "cable_paths.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "cable_paths", "The rope over drum, sheaves, V rollers and chute, the A-frame leaning forward "
                                     "(processor, draft)")
    return note


@line("motion.spool", "A drum and a carousel spool their cable layer by layer", "0.2.85",
      what="A winch drum with a level wind and a carousel with a slewing arm: each cable comes off its spool layer by "
           "layer; the drum and the carousel turn by table with the cable speed, the level wind and the arm follow "
           "the layer, and the cable leaves its spool on the circle of its layer. Every layer is cable (task 0174): "
           "the drum is wound fully in and out again, the carousel emptied and filled, one cable from the anchor to "
           "where it leaves", order=650)
def motion_spool(ctx):
    from ...blender import animation, cameras, render, spool, tour
    scene = ctx.fresh(SPOOL)
    s = scene.fresing
    t0 = time.time()
    made = spool.set_up_test_model(scene)
    spool.add_full_range_steps(scene, made["animation"])      # task 0174: a full spool emptied and filled
    ctx.metric("set up the drum and the carousel", time.time() - t0, "s")
    for name in made["spools"]:
        sp = spool.find(scene, name)
        _check(sp is not None and not sp.problem, f"'{name}': {sp.problem if sp is not None else 'missing'}")
    scene.camera = cameras.add_camera(scene, "ISO", 35.0, "Spool view")
    a = s.animations[made["animation"]]
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build with two spools", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour._check_spool(scene)
    _small_output(s)
    s.use_gpu = False
    scene.frame_set(scene.frame_end)
    path = os.path.join(ctx.work, "spool.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "spool", "The drum with its layers and level wind, the carousel with its arm (processor, draft)")
    return note


@line("motion.sea_cable", "A cable hangs into the sea and a CPS set rides down on it", "0.2.91",
      what="A cable over rollers and a stern horn hangs into 15 m of water in a catenary to the seabed and lies on it; "
           "a Run motor step pays it out at 60 m/min: the touch-down stays 20 m behind the horn, the seabed and the "
           "cable's end on it move aft, the CPS set goes over the horn and down the catenary; seen through the "
           "cut-away behind the stern, the box grown at Build so the camera sees all of it under water (task 0532d); "
           "a label shows its top tension, layback and speed (task 0173)", order=660)
def motion_sea_cable(ctx):
    from ...blender import animation, paths, paths_sea, render, tour
    scene = ctx.fresh(SEA_CABLE)
    s = scene.fresing
    s.background, s.env_detail, s.sea_state, s.water_level = "SEA", "SIMPLE", "CALM", 2.0
    s.sea_depth = 15.0
    t0 = time.time()
    made = paths_sea.set_up_test_model(scene)
    ctx.metric("set up the cable into the sea", time.time() - t0, "s")
    item = paths.find(scene, made["cable"])
    _check(item.b_kind == "SEA" and not item.problem, f"the cable into the sea: {item.problem or 'no sea end'}")
    n = paths_sea.numbers(scene, item)
    _check(abs(n.get("layback", 0.0) - 20.0) < 0.01, f"the layback is {n.get('layback', 0.0):.2f} m (20 m set)")
    s.sea_cutaway = True
    tour.add_lay_label(scene, item)                 # task 0173: the cable's live numbers in a label
    from ...blender import cameras
    scene.camera = cameras.add_camera(scene, "ISO", 30.0, "Sea view")
    scene.camera.matrix_world = paths_sea.view_matrix(scene, item)
    a = s.animations[made["animation"]]
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build with the cable into the sea", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    from ...blender import sea_cut              # task 0532d: Build fitted the cut-away to the camera
    seen = sea_cut.seen(scene)
    _check(seen is not None and seen > 0.999, f"the camera sees {0.0 if seen is None else seen:.0%} of the cable "
                                              "under water through the cut-away (Keep the touch-down in view)")
    note = tour._check_sea_cable(scene)
    times = []
    for f in range(scene.frame_start, scene.frame_end + 1, 4):
        t0 = time.perf_counter()
        scene.frame_set(f)
        times.append(time.perf_counter() - t0)
    times.sort()
    ctx.metric("frame change with the sea cable", 1000.0 * times[len(times) // 2], "ms")
    _small_output(s)
    s.use_gpu = False
    scene.frame_set(scene.frame_end)
    path = os.path.join(ctx.work, "sea_cable.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "sea_cable", "The cable from the horn down to the seabed through the cut-away, the CPS set on "
                                   "it (processor, draft)")
    return note


@line("motion.sea_cable_current", "A sea cable leans in the ocean type's current", "0.2.479",
      what="The sea cable test model on the ocean type North Sea (current 0.6 m/s): Build hangs the cable in the "
           "current at every frame – it keeps its length, leans downstream, the cable row says 'Current 1.2 kn …' (knots, task 0536f) – "
           "and with the current across the lay it leans further; Custom again hangs it in still water as before "
           "(task 0403)", order=665)
def motion_sea_cable_current(ctx):
    import numpy as np

    from ...blender import animation, paths, paths_sea, sea_settings
    from ...core import sea_types as T
    scene = ctx.fresh(SEA_CABLE)
    s = scene.fresing
    s.background, s.env_detail, s.sea_state, s.water_level = "SEA", "SIMPLE", "CALM", 2.0
    s.sea_depth = 15.0
    made = paths_sea.set_up_test_model(scene)
    a = s.animations[made["animation"]]

    def built():
        t0 = time.time()
        info = animation.bake(scene, a)
        took = time.time() - t0
        _check(not info["warnings"], "; ".join(info["warnings"][:2]))
        item = paths.find(scene, made["cable"])
        scene.frame_set(scene.frame_start)
        line = np.array(paths.shape_now(scene, item))
        return item, line, paths_sea._STATE["sea"][paths._k(scene, item)], took

    def length(p):
        return float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())

    item0, line0, got0, still = built()
    ctx.metric("build in still water", still, "s")
    _check(not got0["cur"].any(), "the cable hangs in a current on a Custom sea")
    sea_settings.apply_type(scene, "NORTH_SEA")
    item, line, got, took = built()
    ctx.metric("build in the North Sea's current", took, "s")
    words = paths_sea.numbers(scene, item).get("current", "")
    _check(got["cur"].all() and words.startswith("Current 1.2 kn"), f"the cable row says '{words}'")
    _check(abs(length(line) - length(line0)) < 0.01, f"the cable is {length(line):.3f} m, {length(line0):.3f} m still")
    lean = float(got["lean"].max())
    _check(lean > 0.05, f"the cable leans {lean:.2f} m in the current")
    across = dict(sea_settings.values(scene))
    best = (lean, words)
    for frm in (0.0, 90.0, 180.0, 270.0):            # the current from every side: the most across the lay leans most
        across["current_from"] = frm
        sea_settings.set_values(scene, across)
        it, _line, g, _t = built()
        w = paths_sea.numbers(scene, it).get("current", "")
        if float(g["lean"].max()) > best[0]:
            best = (float(g["lean"].max()), w)
    _check("across" in best[1], f"the cable leans most ({best[0]:.2f} m) with '{best[1]}'")
    sea_settings.apply_type(scene, T.CUSTOM)
    _it, line1, got1, _t = built()
    _check(not got1["cur"].any() and float(np.abs(line1 - line0).max()) < 1e-6,
           "back on Custom the cable does not hang as before")
    return f"{words}; the most across the lay: {best[1]} ({best[0]:.2f} m)"


@line("motion.sea_bends", "Sea cable in metres, the sea state's Hs / Tp, bend radii and the MBR warning", "0.2.381",
      what="The cable end of the moving-part model hung into 15 m of water: its sea box reads water depth, layback and "
           "the cable on the seabed in metres, names the sea with Hs and Tp, shows the bend at the tightest sheave and "
           "at the touch-down, and warns at once that the 0.5 m sheave is under the cable's MBR (10 × Ø = 1.2 m, said "
           "as such); a typed MBR of 0.4 m takes the warning away (task 0531)", order=670)
def motion_sea_bends(ctx):
    from ...blender import paths, paths_sea, sea_settings, ui_paths
    scene = ctx.fresh(MOVING_CABLE)
    s = scene.fresing
    s.background, s.env_detail, s.sea_state, s.water_level = "SEA", "SIMPLE", "CALM", 2.0
    s.sea_depth = 15.0
    t0 = time.time()
    paths.set_up_moving_model(scene)
    ctx.metric("set up the cable on a moving part", time.time() - t0, "s")
    item = paths.find(scene, paths.MOVING_CABLE)
    _check(abs(item.sea_depth_m - 15.0) < 1e-4 and abs(item.sea_layback_m - 20.0) < 1e-4
           and abs(item.sea_laid_m - item.sea_laid) < 1e-6,
           f"water depth {item.sea_depth_m} m, layback {item.sea_layback_m} m (15 and 20 set)")
    _check(abs(s.sea_depth_m - 15.0) < 1e-4, f"the sea's water depth shows {s.sea_depth_m} m")
    line = sea_settings.state_line(scene)
    _check(line.startswith("Calm – Hs ") and ", Tp " in line, f"the sea's line is '{line}'")
    b = paths_sea.bends(scene, item)
    _check(b["default"] and abs(b["mbr"] - 1.2) < 0.01, f"the MBR is {b['mbr']:.2f} m (10 × Ø = 1.2 m)")
    _check(b["wheel"] == "SHEAVE" and b["wheel_low"], f"the bend at '{b['wheel']}' is {b['wheel_r']} m, not flagged")
    _check(b["tdp_r"] is not None and b["tdp_r"] > b["mbr"], f"the bend at the touch-down is {b['tdp_r']}")
    _check(paths_sea.default_mbr_note(item.problem) and "'SHEAVE'" in item.problem,
           f"the cable does not warn at the sheave: '{item.problem}'")
    lines = [t for t, _low in ui_paths.bend_lines(b)]
    item.mbr_m = 0.4
    item = paths.find(scene, paths.MOVING_CABLE)
    _check("SHEAVE" not in item.problem, f"with an MBR of 0.4 m typed it still says: '{item.problem}'")
    return "; ".join(lines) + f"; {line}"


@line("cables.lay_line", "A lay line drawn with plain clicks: carousel, arm, tensioners, chute, into the sea", "0.2.403",
      what="The lay-line test model: the loading arm's slew joint, then Draw cable route clicked on the carousel's coil, "
           "the arm's guide sheave, the four tensioner rollers, two deck rollers and the stern chute, and Enter: one "
           "cable from the carousel's top layer (the carousel turns as a whole, the arm follows) over every station "
           "to a free end over the chute; Into the sea hangs it to the seabed 30 m aft; a 10 s lay at 12 m/min is "
           "built and the cable keeps every station (task 0532b)", order=680)
def cables_lay_line(ctx):
    import numpy as np

    from ...blender import animation, joints, paths, paths_sea, spool
    scene = ctx.fresh(LAY_LINE)
    t0 = time.time()
    made = paths.set_up_lay_line(scene)
    ctx.metric("draw the lay line and hang it into the sea", time.time() - t0, "s")
    item = paths.find(scene, made["cable"])
    names = [c.name for c in item.contacts]
    _check(names == ["GUIDE SHEAVE"] + ["CABLE ROLLER"] * 4 + ["DECK ROLLER"] * 2 + ["STERN CHUTE"],
           f"the cable runs over {names}")
    _check(item.a_kind == "SPOOL" and item.b_kind == "SEA", f"it starts on '{item.a_kind}', ends at '{item.b_kind}'")
    left = paths_sea.without_default_mbr([item.problem] if item.problem else [])
    _check(not left, f"the cable says: {left[0] if left else ''}")
    sp = spool.find(scene, made["spools"][0])
    _check(sp is not None and sp.kind == "CAROUSEL" and not sp.problem
           and [f.joint for f in sp.followers] == [made["arm"]],
           "the carousel has no layers, or the loading arm does not follow it")
    n = paths_sea.numbers(scene, item)
    _check(abs(n.get("layback", 0.0) - 30.0) < 0.05 and n.get("hang_off") == "STERN CHUTE",
           f"layback {n.get('layback', 0.0):.2f} m from '{n.get('hang_off')}' (30 m from the chute set)")
    t0 = time.time()
    info = animation.bake(scene, scene.fresing.animations[made["animation"]])
    ctx.metric("build the 10 s lay", time.time() - t0, "s")
    warn = paths_sea.without_default_mbr(info.get("warnings", []))
    _check(not warn, "; ".join(warn[:2]))
    worst = 0.0
    arm = []
    for f in (scene.frame_start, scene.frame_end):
        scene.frame_set(f)
        pts = paths.shape_now(scene, item)
        a, b = pts[:-1], pts[1:]
        ab = b - a
        for x in (14.2, 11.4, 10.4, 7.6, 2.0):          # over each tensioner roller and the chute's top (m)
            p = np.array([x, 0.0, 4.5])
            t = np.clip(np.einsum("ij,ij->i", p - a, ab) / np.maximum(np.einsum("ij,ij->i", ab, ab), 1e-18), 0, 1)
            worst = max(worst, float(np.linalg.norm(a + ab * t[:, None] - p, axis=1).min()))
        arm.append(joints.get_value(joints.find(scene, made["arm"])))
    _check(worst < 0.002, f"the cable is {worst * 1000:.1f} mm off a station (2 mm allowed)")
    paid = joints.get_value(joints.find(scene, made["joint"]))
    _check(abs(paid - 2.0) < 1e-3, f"{paid:.3f} m paid out (12 m/min for 10 s = 2 m)")
    _check(abs(arm[1] - arm[0]) > 1e-5, "the loading arm did not swing while the cable was paid out")
    return (f"{len(names)} stations, layback {n['layback']:.2f} m, top tension {n.get('top') or 0.0:.2f} kN, "
            f"layer {sp.layer} of the carousel, {worst * 1000:.2f} mm off a station at most")


@line("cables.wheels_at_sea", "A lay line's wheels turn the same on a moving ship as on a still one", "0.2.643",
      what="The lay-line test model set up as in 'cables.lay_line' and built twice, without and with 'Move with the sea' "
           "at 100 %: at every frame each roller, the guide sheave and the carousel stand at the same angle, within 0.1° "
           "(before task 0845a the rollers turned up to 445° too little)", order=681)
def cables_wheels_at_sea(ctx):
    import numpy as np

    from ...blender import animation, build, joints, paths, vessel_motion
    scene = ctx.fresh(LAY_LINE)
    made = paths.set_up_lay_line(scene)
    s = scene.fresing
    s.env_detail, s.background = "SIMPLE", "SEA"
    anim = s.animations[made["animation"]]
    root = build.model_root_of(paths.find(scene, made["cable"]).contacts[0].part)
    got, moved = [], []
    for strength in (0.0, 100.0):
        animation.clear_keys(scene)
        s.vessel.enabled = strength > 0.0
        s.vessel.strength = strength or 100.0
        vessel_motion.sync(scene)
        t0 = time.time()
        animation.bake(scene, anim)
        if strength:
            ctx.metric("build the lay on a moving ship", time.time() - t0, "s")
        turns, heights = {}, []
        for f in range(scene.frame_start, scene.frame_end + 1):
            scene.frame_set(f)
            for j in s.joints:
                if j.kind == "ROTATE":
                    turns.setdefault(j.name, []).append(joints.get_value(j))
            heights.append(root.matrix_world.translation.z)
        got.append({n: np.degrees(v) for n, v in turns.items()})
        moved.append(float(np.ptp(heights)))
    _check(moved[0] < 1e-6 and moved[1] > 0.03, f"the ship moved {moved[0]:.3f} m without and {moved[1]:.3f} m with it")
    most = max(float(np.ptp(v)) for v in got[0].values())
    _check(most > 1000.0, f"the rollers turn only {most:.0f}° for 2 m of cable")
    off = {n: float(np.abs(got[1][n] - v).max()) for n, v in got[0].items()}
    worst = max(off, key=off.get)
    _check(off[worst] < 0.1, f"'{worst}' is {off[worst]:.1f}° off on the moving ship (0.1° allowed)")
    return f"{len(off)} wheels and joints, up to {most:.0f}° of turning: at most {off[worst]:.3f}° apart, " \
           f"the ship moving {moved[1]:.2f} m"


@line("cables.lay_route", "Draw cable route on the lay line: a tensioner in one click, a skipped one refused in words",
      "0.2.552",
      what="The lay-line test model: one click on each tensioner's frame takes its two cable rollers in the cable's "
           "order, and carousel, guide sheave, both tensioners, deck rollers and chute can be drawn; the same route "
           "without the tensioners runs through a tensioner's track and is refused in a sentence that names the "
           "tensioner and says to go back with Backspace and click it (task 0715)", order=682)
def cables_lay_route(ctx):
    import numpy as np

    from ...blender import drawn, paths
    scene = ctx.fresh(LAY_LINE)
    start, wheels = paths.lay_clicks(scene)
    ws, before = [wheels[0]], np.asarray(wheels[0][1], dtype=float)
    t0 = time.time()
    for frame in ("BASE FRAME", "BASE FRAME.001"):
        ob = scene.objects.get(frame)
        _check(ob is not None, f"the test model has no '{frame}'")
        got = drawn.tensioner_rollers(scene, ob, before, 0.06)
        names = [o.name.split(".")[0] for o, _h in got]
        _check(names == ["CABLE ROLLER"] * 2, f"a click on '{frame}' takes {names} (two cable rollers)")
        ws += [(o, np.asarray(h, dtype=float), False) for o, h in got]
        before = ws[-1][1]
    ctx.metric("one click on each tensioner", time.time() - t0, "s")
    ws += wheels[5:]
    t0 = time.time()
    why = paths.check_route(scene, start, ws, None, 0.12)
    ctx.metric("check the clicked route", time.time() - t0, "s")
    _check(why == "", f"the route over both tensioners is refused: {why}")
    why = paths.check_route(scene, start, [wheels[0]] + wheels[5:], None, 0.12)
    _check("'TENSIONER'" in why and "Backspace" in why, f"the route without the tensioners says: '{why}'")
    return why[:120]


@line("cables.wheel_side", "Draw cable route: the wheel on the wrong side is found, a sheave's side is that sheave", "0.2.685",
      what="The lay-line test model with its guide sheave clicked on its top, two clicks before the place where the "
           "cable then runs into a tensioner: the app names the guide sheave, and on its other side the route goes free. A "
           "click on the sheave's flat side takes the sheave, not the end of the cable (task 0851e)", order=689)
def cables_wheel_side(ctx):
    import numpy as np

    import bpy
    from mathutils import Vector

    from ...blender import drawn, hover, ops_drawn, paths, route_help
    from ...blender.lessons import lay
    scene = ctx.fresh(os.path.join(DATA, "test_lay_lesson.step"))

    def cast(o, d):
        _update()
        return hover.cast(scene, bpy.context.evaluated_depsgraph_get(), Vector(o) * 0.001, Vector(d))
    got = [cast(o, d) for (o, d), _name in lay.CLICKS[:9]]
    start, wheels = drawn.spot(*got[0]), [(g[0], np.array(g[2]), False) for g in got[1:]]
    ob = wheels[0][0]
    c, d, reach = drawn._round_about(ob)
    top = cast((1000 * c[0], 1000 * c[1], 9000.0), (0, 0, -1))
    _check(top[0] == ob, f"the click for the guide sheave's top lands on '{top[0].name}'")
    t0 = time.time()
    why, fix = paths.route_check(scene, start, [(ob, np.array(top[2]), False)] + wheels[1:], None, 0.02)
    ctx.metric("find the wheel on the wrong side", time.time() - t0, "s")
    _check(fix is not None and fix["part"] == ob.name, f"the wheel on the wrong side is not found: '{why}'")
    _check(paths.check_route(scene, start, [(ob, np.array(top[2]), True)] + wheels[1:], None, 0.02) == "",
           "with the guide sheave on its other side the route is still refused")
    u = np.cross(d, (0.0, 0.0, 1.0))
    clicks = [(start["part"].name, 0, tuple(start["point"]), tuple(start["dir"]))]
    near = c + 0.6 * reach * u / np.linalg.norm(u)
    side = route_help.meant_wheel(scene, ob, near)
    _check(side[0] == ob and abs(np.linalg.norm(side[1] - c) - reach) < 0.2 * reach, "the sheave's side is not its rim")
    turn = np.array(ob.matrix_world, dtype=float)[:3, :3]
    flat = next((p.index for p in ob.data.polygons if abs(float((turn @ np.array(p.normal)) @ d)) > 0.999), None)
    _check(flat is not None, "the guide sheave has no flat side")
    what = ops_drawn.click_does(scene, clicks, ob, flat, tuple(near), tuple(d))[0]
    _check(what == "wheel", f"a click on the sheave's flat side is taken as '{what}'")
    return why[:120]


@line("cables.whole_winch", "A wire drawn from a winch turns the whole drum, and Add drum keeps one angle", "0.2.652",
      what="A small hoist whose wound wire is a part of its own: the wire is drawn from it over a sheave to the load, and "
           "drum, flanges, shaft, bolts and wire turn the same angle when the load goes up, frame and motor stand still; "
           "Add drum afterwards keeps one joint and one angle, off the top and off the underside; a failure on purpose "
           "leaves the winch as it was (task 0845b)", order=683)
def cables_whole_winch(ctx):
    import bpy
    import numpy as np
    from mathutils import Vector

    from ...blender import build, drawn, hover, joints, paths, spool
    wx, wz, hz = 3.0, 0.8, 3.5                      # the drum's axle, the sheave's height (m; tools/make_test_winch.py)
    turning = ("BARREL", "DRUM FLANGE", "DRUM SHAFT", "FLANGE BOLT", "HOIST ROPE")
    still = ("DRIVE", "MOTOR 22 KW", "BEARING BLOCK", "WINCH FRAME")
    said = []
    for under in (False, True):
        scene = ctx.fresh(WINCH)

        def cast(o, d):
            _update()
            return hover.cast(scene, bpy.context.evaluated_depsgraph_get(), Vector(o), Vector(d))
        a = cast((wx, 0.1, wz - 0.33), (0, 0, 1)) if under else cast((wx + 1.0, 0.1, wz), (-1, 0, 0))
        s, e = cast((0.0, 0.0, hz + 1.0), (0, 0, -1)), cast((-0.25, 0.0, 2.0), (0, 0, -1))
        _check(a[0].get(build.PROP_NAME) == "HOIST ROPE", f"the click for the wire lands on '{a[0].name}'")
        t0 = time.time()
        paths.draw_cable(scene, drawn.spot(*a), [(s[0], np.array(s[2]), False)], drawn.spot(*e), name="Hoist",
                         look="ROPE", diameter=0.02, wind=False)
        ctx.metric("draw the wire and find the drum", time.time() - t0, "s")
        joints.create(scene, "SLIDE", [e[0]], Vector((-0.25, 0.0, 0.7)), Vector((0, 0, 1)), name="Load")
        paths.set_keep_tight(scene, paths.find(scene, "Hoist"), True)

        def turned(when):
            parts = [o for o in scene.objects if o.get(build.PROP_NAME) in turning + still]
            joints.set_value(joints.find(scene, "Load"), 0.0)
            _update()
            was = {o.name: np.array(o.matrix_world) for o in parts}
            joints.set_value(joints.find(scene, "Load"), 0.2)
            _update()
            _update()
            got = {}
            for o in parts:
                m = (np.array(o.matrix_world) @ np.linalg.inv(was[o.name]))[:3, :3]
                got[o.name] = math.degrees(math.atan2(0.5 * (m[0, 2] - m[2, 0]), 0.5 * (np.trace(m) - 1.0)))
            drum = [got[o.name] for o in parts if o.get(build.PROP_NAME) in turning]
            rest = [got[o.name] for o in parts if o.get(build.PROP_NAME) in still]
            _check(max(drum) - min(drum) < 0.02, f"{when}: drum and wire turn {min(drum):.1f}° and {max(drum):.1f}°")
            _check((drum[0] < -20.0) if under else (drum[0] > 20.0), f"{when}: the drum turns {drum[0]:.1f}° (the wrong way)")
            _check(max(map(abs, rest)) < 0.02, f"{when}: the frame or the motor turns {max(map(abs, rest)):.1f}°")
            joints.set_value(joints.find(scene, "Load"), 0.0)
            _update()
            return drum[0]
        first = turned("drawn")
        count = len(scene.fresing.joints)
        barrel = next(o for o in scene.objects if o.get(build.PROP_NAME) == "BARREL")
        axis = (Vector((wx, 0.0, wz)), Vector((0.0, 1.0, 0.0)))
        real = spool._read

        def fault(*_a, **_k):
            raise spool.SpoolError("on purpose")
        try:
            spool._read = fault
            spool.add(scene, "DRUM", barrel, "Hoist", axis=axis)
        except spool.SpoolError:
            pass
        finally:
            spool._read = real
        _check(len(scene.fresing.joints) == count and not len(scene.fresing.spools), "a failed Add drum left something behind")
        _check(abs(turned("after a failed Add drum") - first) < 0.02, "a failed Add drum changed the winch")
        spool.add(scene, "DRUM", barrel, "Hoist", axis=axis)
        _check(len(scene.fresing.joints) == count, "Add drum made a second joint")
        said.append(f"{'underside' if under else 'top'} {first:.1f}°, with its layers {turned('after Add drum'):.1f}°")
    return "load 0.2 m up: " + "; ".join(said)


@line("motion.lay_window", "Lay line window: the stations found, a forgotten tensioner marked, the cable made", "0.2.624",
      what="The lay-line test model: Find stations lists carousel, guide sheave, both tensioners, two deck rollers and the "
           "chute, Into the sea adds the seabed. Without the tensioners the list marks the two rows the cable runs into "
           "the machine between and one button puts the tensioner back. Make the cable gives ONE cable of 119.5 m from "
           "the carousel to the seabed (task 0532e)", order=684)
def motion_lay_window(ctx):
    import bpy

    from ...blender import lay_window as W
    from ...blender import paths, ui_lay_window
    scene = ctx.fresh(LAY_LINE)
    ops = bpy.ops.fresing
    t0 = time.time()
    ops.lay_find("EXEC_DEFAULT")
    ctx.metric("Find stations", time.time() - t0, "s")
    ops.lay_sea("EXEC_DEFAULT")
    p = W.plan(scene)
    names = [r.name for r in p.rows]
    _check(names == ["CABLE COIL", "GUIDE SHEAVE", "TENSIONER", "TENSIONER", "DECK ROLLER", "DECK ROLLER", "STERN CHUTE",
                     "Into the sea"], f"the list reads {names}")
    v = ui_lay_window.view(scene)
    _check(v["state"] == "tight", f"the line fits but bends tighter than allowed; the window says: {v['sentence']}")
    for _ in range(2):
        p.picked = 2
        ops.lay_remove("EXEC_DEFAULT")
    t0 = time.time()
    v = ui_lay_window.view(scene)
    ctx.metric("the check after a change", time.time() - t0, "s")
    marked = [r[0] for r in v["rows"] if r[6]]
    _check(v["state"] == "wrong" and marked == [2, 3] and "'TENSIONER'" in v["sentence"],
           f"without the tensioners rows {marked} are marked: {v['sentence']}")
    ops.lay_fix("EXEC_DEFAULT")
    _check([r.name for r in p.rows].count("TENSIONER") == 1, "the button did not put the tensioner back")
    ops.lay_find("EXEC_DEFAULT")
    ops.lay_sea("EXEC_DEFAULT")
    t0 = time.time()
    ops.lay_make("EXEC_DEFAULT")
    ctx.metric("Make the cable", time.time() - t0, "s")
    item = paths.find(scene, "Lay cable")
    _check(item is not None and item.a_kind == "SPOOL" and item.b_kind == "SEA" and len(scene.fresing.cables) == 1,
           "Make the cable did not give one cable from the carousel into the sea")
    _check(abs(float(item.length) - 119.50) < 0.02, f"the cable is {float(item.length):.2f} m (119.50 m expected)")
    return f"{len(names)} stations, {float(item.length):.2f} m; " + ui_lay_window.view(scene)["lengths"]


@line("cables.big_part", "Draw cable route on one very big part: the mouse never waits", "0.2.595",
      what="An invented frame plate with ~1,150 bored holes and rounded edges – ONE part of ~200,000 triangles with 400 "
           "round face axes – and two sheaves over it are made and imported. Draw cable route: a click on the frame, "
           "then the mouse over a dozen of its faces (each move short: what a click there does is worked out in short "
           "steps, once for the frame), a click on each sheave, the end on the frame; the route is checked and drawn "
           "over the two sheaves. Before task 0761 the first mouse move after the first click took minutes "
           "(task 0761)", order=686)
def cables_big_part(ctx):
    import subprocess
    import sys

    import bpy
    import numpy as np
    from mathutils import Vector

    from ...blender import drawn, hover, ops_drawn, paths, round_parts
    from ...importer import runner as import_runner
    step = os.path.join(ctx.work, "big_part.step")
    env = dict(os.environ)
    for var in ("PYTHONHOME", "PYTHONSTARTUP", "PYTHONUSERBASE"):
        env.pop(var, None)
    env["PYTHONPATH"] = os.pathsep.join(p for p in sys.path if p and os.path.isdir(p))
    t0 = time.time()
    r = subprocess.run([import_runner.python_executable(), os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "big_part.py"), step, "34", "1"], capture_output=True, text=True,
        encoding="utf-8", errors="replace", env=env, timeout=1800,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    _check(r.returncode == 0 and os.path.isfile(step),
           "the big part could not be made: " + (r.stderr or r.stdout).strip()[-300:])
    ctx.metric("make the big part", time.time() - t0, "s")
    t0 = time.time()
    scene = ctx.fresh(step, quality="normal")
    ctx.metric("import it (normal)", time.time() - t0, "s")
    from ...blender import build

    def part(name):
        got = [o for o in scene.objects if o.get(build.PROP_NAME) == name and o.type == "MESH"]
        _check(len(got) == 1, f"the test model has {len(got)} parts '{name}'")
        return got[0]

    frame = part("BIG FRAME")
    frame.data.calc_loop_triangles()
    tris = len(frame.data.loop_triangles)
    _check(tris > 150_000, f"the big part has only {tris} triangles")
    ctx.metric("triangles of the big part", tris, "")
    pts = [frame.matrix_world @ Vector(c) for c in frame.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    cell = (hi.x - lo.x) / 35.0                    # (34 holes along: a cell's middle lies between two)
    dg = bpy.context.evaluated_depsgraph_get()

    def cast(x, y, z):
        got = hover.cast(scene, dg, Vector((x, y, z)), Vector((0.0, 0.0, -1.0)))
        _check(got[1] >= 0, f"a click at ({x:.2f}, {y:.2f}) hits nothing")
        return got

    def on_frame(k, row=17.5):                     # the frame's top between its holes (17.5: on the sheaves' line)
        return cast(lo.x + cell * (k + 0.5), lo.y + 1.5 * row / 35.0, hi.z + 1.0)

    round_parts.forget()
    first = on_frame(1)
    _check(first[0] == frame, "the first click does not hit the frame")
    clicks = [(frame.name, first[1], tuple(first[2]), tuple(first[3]))]
    hover._mesh(frame.data)                        # (read by the hover's own look before any move in the app)
    moves, answers = [], []
    for k in range(3, 33, 3):                      # the mouse over other faces of the frame (beside the sheaves)
        ob, i, loc, nrm = on_frame(k, 14.5)
        t0 = time.perf_counter()
        answers.append(ops_drawn.click_does(scene, clicks, ob, i, tuple(loc), tuple(nrm),
                                            budget=ops_drawn.HOVER_BUDGET)[0])
        moves.append(time.perf_counter() - t0)
    steps = []
    while True:                                    # the pick's timer: the frame worked out in short steps
        t0 = time.perf_counter()
        done = round_parts.advance(frame.data, ops_drawn.STEP_BUDGET)
        steps.append(time.perf_counter() - t0)
        if done or len(steps) > 5000:
            break
    _check(round_parts.ready(frame.data), "the frame was not worked out in steps")
    after = []
    for k in range(3, 33, 3):
        ob, i, loc, nrm = on_frame(k, 14.5)
        t0 = time.perf_counter()
        answers.append(ops_drawn.click_does(scene, clicks, ob, i, tuple(loc), tuple(nrm),
                                            budget=ops_drawn.HOVER_BUDGET)[0])
        after.append(time.perf_counter() - t0)
    ctx.metric("a mouse move, frame not known yet (longest)", max(moves), "s")
    ctx.metric("a step of working the frame out (longest)", max(steps), "s")
    ctx.metric("working the frame out (all steps)", sum(steps), "s")
    ctx.metric("a mouse move, frame known (longest)", max(after), "s")
    _check(max(moves + after) < 1.0, f"a mouse move took {max(moves + after):.2f} s (it took minutes before 0761)")
    _check(max(steps) < 1.0, f"a step of working the frame out took {max(steps):.2f} s")
    _check(set(answers[len(moves):]) == {"end"}, f"a click on the frame's top: {answers[len(moves):]} (it ends the cable)")
    round_parts.forget()                           # a click with nothing known: it works out what it can …
    ob, i, loc, nrm = on_frame(32)
    t0 = time.perf_counter()
    what = ops_drawn.click_does(scene, clicks, ob, i, tuple(loc), tuple(nrm), budget=ops_drawn.CLICK_BUDGET)[0]
    ctx.metric("a click on the frame, nothing known", time.perf_counter() - t0, "s")
    _check(what in ("end", "wait"), f"a click on the frame's top: {what}")
    wheels = []
    for name in ("SHEAVE 1", "SHEAVE 2"):
        s = part(name)
        sp = [s.matrix_world @ Vector(c) for c in s.bound_box]
        got = cast(sum(p.x for p in sp) / 8.0, sum(p.y for p in sp) / 8.0, max(p.z for p in sp) + 1.0)
        _check(got[0] == s, f"the click on '{name}' hits '{got[0].name}'")
        wheels.append((s, np.asarray(got[2], dtype=float), False))
    start, end = drawn.spot(*first), drawn.spot(*on_frame(33))
    t0 = time.perf_counter()
    why = paths.check_route(scene, start, wheels, end, paths.DRAWN_DIAMETER)
    ctx.metric("check the route over two sheaves", time.perf_counter() - t0, "s")
    _check(why == "", f"the route over the two sheaves is refused: {why}")
    t0 = time.perf_counter()
    item, _notes = paths.draw_cable(scene, start, wheels, end)
    took = time.perf_counter() - t0
    ctx.metric("finish: draw the route over two sheaves", took, "s")
    _check(len(item.contacts) == 2, f"the drawn route reads {len(item.contacts)} contacts (two sheaves)")
    return (f"{tris:,} triangles: a mouse move ≤ {max(moves + after) * 1000:.0f} ms, the frame worked out in "
            f"{len(steps)} steps, the route drawn in {took:.1f} s")


@line("cables.grip", "Tensioners grip the cable: pads closed on its Ø, cable straight between them, tension steps",
      "0.2.477",
      what="The lay-line test model set up as in 'cables.lay_line' and its four tensioner tracks added (4 Motion > "
           "Tracks and belts > Add track, twice per tensioner): each tensioner grips the cable (a GRIP in its list), "
           "the cable made Ø 100 mm – the pads close on it –, the cable straight between the pads, live and at three "
           "frames of the built 10 s lay, the tension stepping down at each grip to the Back tension (task 0532c)",
      order=685)
def cables_grip(ctx):
    import bpy

    from ...blender import animation, grips, paths
    scene = ctx.fresh(LAY_LINE)
    t0 = time.time()
    made = paths.set_up_lay_line(scene, tracks=True)
    ctx.metric("draw the lay line, add its four tracks and hang it into the sea", time.time() - t0, "s")
    _check(made["grips"] == ["Tensioner 1", "Tensioner 2"], f"the grips are {made['grips']} (two tensioners)")
    item = paths.find(scene, made["cable"])
    item.diameter = 0.10
    item = paths.find(scene, made["cable"])

    def held(when):
        bpy.context.view_layer.update()
        got = grips.measure(scene, paths.find(scene, made["cable"]))
        _check(len(got) == 2, f"{when}: {len(got)} grips hold the cable")
        for name, gap, off, _n in got:
            _check(abs(gap - 0.10) < 1e-4, f"{when}: the pads of '{name}' are {gap * 1000:.2f} mm apart (Ø 100)")
            _check(off <= 1e-4, f"{when}: the cable is {off * 1000:.2f} mm off the grip line of '{name}'")
        return max(off for _name, _gap, off, _n in got)

    worst = held("live")
    t0 = time.time()
    info = animation.bake(scene, scene.fresing.animations[made["animation"]])
    ctx.metric("build the 10 s lay with two grips", time.time() - t0, "s")
    from ...blender import paths_sea
    warn = paths_sea.without_default_mbr(info.get("warnings", []))
    _check(not warn, "; ".join(warn[:2]))
    for f in (scene.frame_start, (scene.frame_start + scene.frame_end) // 2, scene.frame_end):
        scene.frame_set(f)
        worst = max(worst, held(f"frame {f}"))
    steps = grips.tensions(scene, paths.find(scene, made["cable"]))
    _check(len(steps) == 2 and steps[0][1] >= 2.0 - 1e-6        # the back tension + the rise from the carousel
           and steps[0][1] < steps[0][2] < steps[1][2] and abs(steps[0][3] - steps[1][3]) < 1e-6,
           f"the tension steps are {steps}")
    return (f"2 grips, pads 100.00 mm apart, the cable {worst * 1000:.3f} mm off the grip line at most; tension "
            + " → ".join(f"{a:.2f}" for a in [steps[0][1]] + [s[2] for s in steps]) + " kN")


@line("cables.along", "The bend and the pull along the whole cable: every station, the tightest first", "0.2.588",
      what="The lay-line test model set up as in 'cables.lay_line' (Ø 120 cable, no Min. bend typed: 10 × Ø = 1.2 m): "
           "4 Motion > Cables and paths > Along the cable lists every station from the carousel's inner turns to the "
           "touch-down with its bend and pull; the three under 1.2 m – the carousel's inner turns, the guide sheave and "
           "the inlet roller – are named, the tightest (the roller, R 0.16 m) first and the others in one 'also' line "
           "in order along the cable; the pulls at the start, the chute's top, the hang-off and the touch-down are "
           "worked out; a 10 s lay is built; a Min. bend of 1.0 m typed leaves the guide sheave and the roller "
           "(task 0532d)", order=687)
def cables_along(ctx):
    from ...blender import animation, lay_stations, paths
    scene = ctx.fresh(LAY_LINE)
    made = paths.set_up_lay_line(scene)
    item = paths.find(scene, made["cable"])
    t0 = time.time()
    row = lay_stations.now(scene, item)
    ctx.metric("read the stations along the cable", time.time() - t0, "s")
    _check(row is not None, "the cable has no stations")
    rows = row["stations"]
    _check(rows[0]["kind"] == "SPOOL" and rows[-1]["kind"] == "TDP",
           f"the stations run from '{rows[0]['label']}' to '{rows[-1]['label']}'")
    low = [r["label"] for r in rows if r["low"]]
    _check(low == ["the inner turns on 'Carousel'", "'GUIDE SHEAVE'", "'CABLE ROLLER'"],
           f"the stations under the MBR are {low}")
    _check("'CABLE ROLLER'" in item.problem, f"the cable's warning: '{item.problem}'")
    v = lay_stations.values(scene, item)
    hang = next(r for r in rows if r["kind"] == "HANG")
    tdp = rows[-1]
    for name, got, want in (("start", v["start"], 6.48), ("chute top", v["chute"], 6.83),
                            ("hang-off", hang["pull"], 6.46), ("touch-down", tdp["pull"], 3.04)):
        _check(got is not None and abs(got - want) < 0.05, f"the pull at the {name} is {got} kN ({want} expected)")
    _check(abs(v["bend"] - 0.16) < 0.002 and v["bendat"] == "CABLE ROLLER", f"the label fields read {v}")
    t0 = time.time()
    info = animation.bake(scene, scene.fresing.animations[made["animation"]])
    ctx.metric("build the 10 s lay with the stations checked", time.time() - t0, "s")
    also = [w for w in info.get("warnings", []) if " also bends tighter" in w]
    _check(len(also) == 1 and also[0].index("Carousel") < also[0].index("GUIDE SHEAVE"),
           f"the 'also' line: {also}")
    kept = lay_stations.along_info(paths.find(scene, made["cable"]))
    _check(kept.get("tightest", {}).get("name") == "CABLE ROLLER" and kept["tightest"]["frame"] is not None,
           f"the cable keeps {kept.get('tightest')}")
    item = paths.find(scene, made["cable"])
    item.mbr = 1.0
    row = lay_stations.now(scene, paths.find(scene, made["cable"]))
    low = [r["label"] for r in row["stations"] if r["low"]]
    _check(low == ["'GUIDE SHEAVE'", "'CABLE ROLLER'"], f"with a Min. bend of 1.0 m: {low}")
    return (f"{len(rows)} stations; tightest R {v['bend']:.2f} m at '{v['bendat']}'; pull start {v['start']:.2f}, "
            f"chute top {v['chute']:.2f}, hang-off {hang['pull']:.2f}, touch-down {tdp['pull']:.2f} kN")


@line("cables.second_end", "One cable to its second end: off the carousel, over the quadrant, down and let go", "0.2.646",
      what="The workboat with its lay line: after 5 m paid out the cable's second end comes off the carousel, which then "
           "stands still; it runs through the line, the quadrant comes up under the cable, holds the end at 27.9 m paid "
           "out, takes it down 20 m of water and lets it go; it settles in 3 s. One cable all the way: a path at every "
           "frame, its length the same from the off on, the end on one spot of the quadrant, no jump, and the app moves "
           "the vessel on by itself so nothing piles up or is pulled straight (task 0532g)", order=688)
def cables_second_end(ctx):
    import bpy
    import numpy as np

    from ...blender import lesson, paths, paths_sea, second_end
    from ...blender.lessons import second_end as L
    from ...blender.tour_sets import second_end as T
    scene = ctx.fresh(LAY_LINE)
    lesson.run(scene, "second_end")
    t0 = time.time()
    _check(bpy.ops.fresing.anim_build() == {"FINISHED"}, "Build & play stopped")
    ctx.metric("build the 26 s film of the second end", time.time() - t0, "s")
    item = L.cable(scene)
    _check("short" not in item.problem and "piles" not in item.problem and "no path" not in item.problem,
           f"the cable's warning: '{item.problem}'")
    note = T._check_second_end(scene)
    before = None
    for f in range(L.LET_GO_FRAME - 3, scene.frame_end + 1, 1):         # the let go and the settling: no jump of the end
        scene.frame_set(f)
        at = np.array(paths.shape_now(scene, L.cable(scene)), dtype=float)[0]
        _check(before is None or float(np.linalg.norm(at - before)) < 0.15, f"the end jumps at frame {f}")
        before = at
    _check(paths_sea.numbers(scene, L.cable(scene)).get("top") is None, "a cable lying on the seabed still shows a pull")
    try:
        second_end.comes_off(scene, L.cable(scene), 1.0e6)
    except paths.PathError as e:
        _check("wound" in str(e), f"too many metres: '{e}'")
    else:
        raise RuntimeError("more metres than there are on the carousel were taken")
    return note


@line("motion.ground_cables", "Five cables from the ground into the ground", "0.2.682",
      what="The invented machine with five lanes: five cables of three thicknesses set up by clicks on their wheels and one guide, "
           "a drive over a beach with a bend while the guide goes to two depths; every cable lies still on the ground and in its "
           "slot, is drawn on its line, turns its wheel, and Stop lays them over the machine where it stands",
      order=717)
def motion_ground_cables(ctx):
    import bpy

    from ...blender import animation, build, cameras, ground_cable_example as EX, paths, paths_ground as PG, render
    scene = ctx.fresh(os.path.join(DATA, EX.MODEL))
    s = scene.fresing
    t0 = time.time()
    a = EX.set_up_test(scene, build.model_roots(scene)[0])["animation"]
    ctx.metric("set up five cables, the ground and the drive", time.time() - t0, "s")
    its = PG.cables_of(scene, PG.lays(scene)[0])
    _check(len(its) == 5, f"{len(its)} cables in the guide, expected 5")
    bad = [paths.status(scene, it)[0] for it in its if paths.status(scene, it)[1] != "OK"]
    _check(not bad, "; ".join(bad[:2]))
    before = {it.name: PG.shape_now(scene, it)[0].copy() for it in its}
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build the film with five cables", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    got = EX.test_check(scene)
    _check(got["still"] < 0.02, f"a cable on the ground or in its slot moves {got['still'] * 1000:.0f} mm: it must lie still")
    _check(got["drawn"] < 0.002, f"a cable is drawn {got['drawn'] * 1000:.1f} mm beside its line")
    _check(0.7 < got["deep"] < 1.3, f"the deepest cable lies {got['deep']:.2f} m under the ground, expected 0.7 to 1.3 m")
    scene.frame_set(int(scene.frame_end * 0.6))
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "Machine view")
    _small_output(s)
    s.use_gpu = False
    path = os.path.join(ctx.work, "test_ground_cables.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "ground_cables", "Five cables over a machine into the ground (processor, draft)")
    animation.clear_keys(scene)
    bpy.context.view_layer.update()
    PG.rebuild_all(scene)
    off = 0.0
    for it in its:
        now = PG.shape_now(scene, it)[0]
        off = max(off, abs(float(now[:, 2].max()) - float(before[it.name][:, 2].max())))
    _check(off < 0.01, f"after Stop a cable's highest place is {off * 1000:.0f} mm off")
    return (f"{got['went']:.1f} m laid, at most {got['deep']:.2f} m deep, a laid cable moves {got['still'] * 1000:.1f} mm")


@line("motion.cable_lift", "A crane lifts three cables from a rack over a machine", "0.2.716",
      what="An invented rack with three cables, the invented machine and the AT-40 crane: the step set up as by clicks – cable, rack, "
           "hook, quadrant, then one click for each further cable –, Build; the slings stay on the hook, no cable jumps as it is let go, and "
           "Stop puts everything back",
      order=718)
def motion_cable_lift(ctx):
    import bpy
    from mathutils import Vector

    from ...blender import animation, build, cable_lift, cable_lift_example as EX, cameras, render
    scene = ctx.fresh(os.path.join(DATA, EX.MODEL))
    s = scene.fresing
    t0 = time.time()
    machine = build.model_roots(scene)[0]
    rack, crane = EX.place(bpy.context)
    a = EX.set_up_test(scene, machine, rack, crane, short=True)["animation"]
    ctx.metric("set up the rack, the crane and three cables", time.time() - t0, "s")
    item = cable_lift.sets(scene)[0]
    parts = [r.part for r in item.rows]
    _check([p is not None for p in parts] == [True] * 3, "a cable on the rack was not read")
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build the film with three lifted cables", time.time() - t0, "s")
    bad = [w for w in info["warnings"] if "in the guide" not in w]          # (as tight in the guide as the short way down makes it)
    _check(not bad, "; ".join(bad[:2]))
    got = EX.test_check(scene)
    _check(got["cables"] == 3 and got["off"] < 0.002, f"the slings are {got['off'] * 1000:.0f} mm beside the hook")
    _check(got["seam"] < 0.03, f"a cable jumps {got['seam'] * 1000:.0f} mm as it is let go")
    _check(all(p.hide_render for p in parts), "a cable of the rack shows twice")
    scene.frame_set(int(item.rows[1].until) - 70)
    cam = cameras.add_camera(scene, "ISO", 28.0, "Lift view")
    m = (Vector((4.0, -3.0, 2.6)) - Vector((17.0, -19.0, 10.0))).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = (17.0, -19.0, 10.0)
    cam.matrix_world = m
    scene.camera = cam
    _small_output(s)
    s.use_gpu = False
    path = os.path.join(ctx.work, "test_cable_lift.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "cable_lift", "A crane lifts a cable over a machine (processor, draft)")
    animation.clear_keys(scene)
    bpy.context.view_layer.update()
    _check(not cable_lift.gear_of(scene) and not any(p.hide_render for p in parts), "Stop left a sling, or a cable of the rack hidden")
    return f"3 cables lifted up to {got['high']:.1f} m high, {scene.frame_end} frames"


@line("motion.track_sets", "A machine on track sets over a ramp and a beach", "0.2.662",
      what="The invented machine on four sets of two tracks: sets, tracks and pins found from a click on its deck, set up as the "
           "Set-up window does; Forward runs the tracks and Back to start puts it back; then it drives up a ramp and over a "
           "rough beach, no track more than 3 cm in or off the ground, and Stop puts it back",
      order=716)
def motion_track_sets(ctx):
    import bpy

    from ...blender import animation, build, cameras, ops_track_ride, render, track_ride
    scene = ctx.fresh(os.path.join(DATA, "test_tracksets.step"))
    s = scene.fresing
    t0 = time.time()
    rig, _item, a, _b = ops_track_ride.set_up_test(scene, build.model_roots(scene)[0])
    ctx.metric("set up the machine, its ground and its drive", time.time() - t0, "s")
    sets = track_ride.spec(rig)["sets"]
    _check([(len(q["tracks"]), q["from"]) for q in sets] == [(2, "pin")] * 4, f"found: {track_ride.S.count_words(track_ride.spec(rig))}")
    start = rig.top.matrix_world.copy()
    rig.forward = 1.0
    bpy.context.view_layer.update()
    went = (rig.top.matrix_world.translation - start.translation).length
    _check(abs(went - 1.0) < 1e-4, f"Forward 1 m moved it {went:.3f} m")
    track_ride.back_to_start(scene, rig)
    bpy.context.view_layer.update()
    back = (rig.top.matrix_world.translation - start.translation).length
    _check(back < 1e-5, f"Back to start leaves it {back * 1000:.2f} mm off")
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build the drive", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    got = ops_track_ride.test_check(scene, rig)
    _check(got["sinks"] < 0.03 and got["hangs"] < 0.03,
           f"a track sinks {got['sinks'] * 1000:.0f} mm or hangs {got['hangs'] * 1000:.0f} mm: at most 30 mm")
    _check(got["went"] > 18.0 and got["tilt"] > 4.0, f"it went {got['went']:.1f} m, its sets tilt {got['tilt']:.1f}°")
    scene.frame_set(int(scene.frame_end * 0.6))
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "Machine view")
    _small_output(s)
    s.use_gpu = False
    path = os.path.join(ctx.work, "test_tracksets.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "track_sets", "A machine on four track sets on a rough beach (processor, draft)")
    animation.clear_keys(scene)
    bpy.context.view_layer.update()
    back = (rig.top.matrix_world.translation - start.translation).length
    _check(back < 1e-4, f"Stop leaves it {back * 1000:.2f} mm off")
    return (f"went {got['went']:.1f} m, sets tilt up to {got['tilt']:.1f}°, tracks at most {got['sinks'] * 1000:.0f} mm in and "
            f"{got['hangs'] * 1000:.0f} mm off the ground")


@line("motion.track_stones", "Tracks over a stone and a plank", "0.2.694",
      what="The invented machine with two tracks fast in its frame, the tracks made by the app: it is set up as a machine without "
           "pivots, drives over a stone, a plank and two small stones – the shoes give between the rollers, the machine climbs, "
           "balances and tips over without a jump – and Stop puts it back",
      order=717)
def motion_track_stones(ctx):
    import bpy

    from ...blender import animation, cameras, render, track_chain, track_ride, track_stones
    scene = ctx.fresh(os.path.join(DATA, track_stones.MODEL))
    s = scene.fresing
    rig, _item, a, _b = track_stones.set_up(scene)
    _check(track_ride.spec(rig)["mode"] == track_ride.S.FIXED, "two tracks fast in a frame are not taken as a machine without pivots")
    start = rig.top.matrix_world.copy()
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build the drive over the stones", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    got = track_stones.check(scene, rig)
    _check(got["went"] > track_stones.WAY - 0.1, f"it went {got['went']:.1f} m")
    _check(3.0 < got["leans"] < 15.0 and got["turns"] < 1.8,
           f"it leans {got['leans']:.1f}° and turns {got['turns']:.1f}° within three pictures")
    _check(got["gives"] > 0.02, "the shoes do not give")
    t0 = time.time()
    frames = range(int(scene.frame_end * 0.4), int(scene.frame_end * 0.4) + 50)
    for f in frames:
        scene.frame_set(f)
    ctx.metric("one picture while playing", (time.time() - t0) / len(frames) * 1000.0, "ms")
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "Machine view")
    _small_output(s)
    s.use_gpu = False
    path = os.path.join(ctx.work, "test_track_stones.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "track_stones", "Two tracks over a stone and a plank (processor, draft)")
    animation.clear_keys(scene)
    bpy.context.view_layer.update()
    back = (rig.top.matrix_world.translation - start.translation).length
    _check(back < 1e-4, f"Stop leaves it {back * 1000:.2f} mm off")
    _check(not [o for o in bpy.data.objects if track_chain.GIVES in o], "Stop leaves the tracks' tables behind")
    return f"leans up to {got['leans']:.1f}°, rises {got['rises'] * 100:.0f} cm, at most {got['turns']:.1f}° in three pictures"


@line("motion.track_tension", "A hydraulic track tensioner", "0.2.753",
      what="The invented carrier whose front wheels sit on a fork, a rod and a cylinder of its model: it drives over a stone under its "
           "left track – the front wheel gives way with its fork and rod, comes back, and the barrel stays – and Stop puts it back",
      order=717)
def motion_track_tension(ctx):
    import bpy

    from ...blender import animation, cameras, render, track_chain, track_ride, track_tension
    scene = ctx.fresh(os.path.join(DATA, track_tension.MODEL))
    s = scene.fresing
    rig, _item, a, _b = track_tension.set_up(scene)
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build the drive with the tensioners", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    got = track_tension.check(scene, rig)
    _check(0.015 < got["in"] <= track_tension.STROKE, f"the wheel gives way {got['in'] * 1000:.0f} mm")
    _check(got["end"] < 1e-3, f"at the end it still stands {got['end'] * 1000:.0f} mm in")
    _check(got["apart"] < 1e-3 and got["barrel"] < 1e-3, "wheel, fork and rod do not slide together, or the barrel moves")
    far = scene.frame_start + int(got["slide"].argmax())
    t0 = time.time()
    for f in range(far - 25, far + 25):
        scene.frame_set(f)
    ctx.metric("one picture while playing", (time.time() - t0) / 50 * 1000.0, "ms")
    scene.frame_set(far)
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "Machine view")
    _small_output(s)
    s.use_gpu = False
    path = os.path.join(ctx.work, "test_track_tension.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "track_tension", "The front wheel furthest in over a stone (processor, draft)")
    animation.clear_keys(scene)
    bpy.context.view_layer.update()
    _check(not [o for o in bpy.data.objects if track_chain.GIVES in o or track_chain.SLID in o or o.delta_location.length > 0.0],
           "Stop leaves a wheel in, or the tracks' tables behind")
    return f"the wheel gives way up to {got['in'] * 1000:.0f} mm, at most {got['jump'] * 1000:.1f} mm in one picture"


@line("motion.transporters", "A modular transporter takes a section round a corner, level", "0.2.703",
      what="A transporter of two trains of 8 lines drives under a steel section, lifts it off its stands, takes it round a corner and sets it "
           "down; every wheel pair rolls without sliding, the section stays level, a wheel stands where the sums say, and Stop puts "
           "everything back", order=719)
def motion_transporters(ctx):
    import bpy

    from ...blender import animation, cameras, render, transporter, transporter_example, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    scene = bpy.context.scene
    s = scene.fresing
    t0 = time.time()
    a, it, load = transporter_example.yard(scene)
    ctx.metric("put the transporter down and add its steps", time.time() - t0, "s")
    start = load.matrix_world.copy()
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build the film", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    got = transporter_example.measure(scene, it, load)
    _check(got["lean"] < .02 and got["hangs"] < .001, f"the section leans {got['lean']:.2f}°, a pair hangs {got['hangs'] * 1000:.0f} mm")
    _check(got["slide"] < .5, f"a wheel slides {got['slide']:.2f}°: at most 0.5°")
    _check(got["up"] > .14 and got["went"] > 25.0, f"the section rose {got['up'] * 1000:.0f} mm and went {got['went']:.1f} m")
    scene.frame_set(int(scene.frame_end * .62))
    scene.camera = cameras.add_camera(scene, "ISO", 35.0, "Yard view")
    _small_output(s)
    s.use_gpu = False
    path = os.path.join(ctx.work, "transporter.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "transporters", "A modular transporter with a section on it, in a corner (processor, draft)")
    animation.clear_keys(scene)
    bpy.context.view_layer.update()
    back = (load.matrix_world.translation - start.translation).length
    _check(back < 1e-4 and transporter.HOME not in load, f"Stop leaves the section {back * 1000:.2f} mm off")
    return f"the section went {got['went']:.1f} m, level to {got['lean']:.2f}°, wheels roll to {got['slide']:.2f}°"


@line("motion.big_ships", "A big ship sinks, takes a load that floats in and brings it up", "0.2.756",
      what="A heavy transport ship goes 11 m deeper, four tugs tow a pontoon in over her deck, she rises, the pontoon lands on its timber and stays "
           "there; the water runs off her deck, and Stop puts everything back", order=720)
def motion_big_ships(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, cameras, render, ship_example, ship_moves, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    scene = bpy.context.scene
    s = scene.fresing
    t0 = time.time()
    it, load = ship_example.float_on(bpy.context)
    ctx.metric("put the ship down and add her steps", time.time() - t0, "s")
    bpy.context.view_layer.update()
    root, start = it.top, load.matrix_world.copy()
    t0 = time.time()
    info = ship_example.built(bpy.context)
    ctx.metric("build the film", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    lim, got, times, low = ship_moves.limits(root), ship_moves.STATS[it.name], [], 0.0
    for f in range(1, scene.frame_end + 1, 25):
        t0 = time.perf_counter()
        scene.frame_set(f)
        times.append(time.perf_counter() - t0)
        low = min(low, root.matrix_world.translation.z)
    times.sort()
    ctx.metric("frame change with ship, tugs and load", 1000.0 * times[len(times) // 2], "ms")
    _check(-low > lim.deck + 5.0, f"she went {-low:.1f} m deeper, her deck lies {lim.deck:.1f} m over the water")
    scene.frame_set(scene.frame_end)
    bpy.context.view_layer.update()
    rose = load.matrix_world.translation.z - start.translation.z
    _check(bool(got["rides"][-1]) and abs(rose) < .02, f"the pontoon stands {rose * 100:.0f} cm off its place on the deck")
    s.background, s.sea_state = "SEA", "CALM"
    scene.frame_set(int(got["rides_from"]) + 60)
    scene.camera = cameras.add_camera(scene, "ISO", 35.0, "Ship view", points=np.array([(-100, -40, -5), (60, 40, 30)], float))
    _small_output(s)
    s.use_gpu = False
    path = os.path.join(ctx.work, "big_ship.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "big_ships", "A heavy transport ship comes up with a pontoon on her deck, the water runs off (processor, draft)")
    animation.clear_keys(scene)
    bpy.context.view_layer.update()
    back = (load.matrix_world.translation - start.translation).length
    _check(back < 1e-4 and abs(root.matrix_world.translation.z) < 1e-4, f"Stop leaves the pontoon {back * 1000:.2f} mm off")
    return f"she went {-low:.1f} m deeper and came up with the pontoon standing on its timber"


@line("motion.carry_model", "Your model on a heavy transporter, on stools and tied down", "0.2.759",
      what="The test crane is put on a transporter by the button's own function: it is only lifted, every stool ends under a face of it, chains "
           "hold it, the tonnes on a line are said; one stool is moved by hand and made of blocks and keeps both; it rides 20 m along with its supports, and Take it off puts it back to the millimetre", order=721)
def motion_carry_model(ctx):
    import bpy

    from ...blender import animation, build, cameras, render, vehicle_supports, vehicle_supports_example, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    scene = bpy.context.scene
    s = scene.fresing
    bpy.ops.fresing.import_step(filepath=CRANE_A)
    root = build.model_roots(scene)[0]
    start = root.matrix_world.copy()
    t0 = time.time()
    s.vehicle_support.tonnes = 40.0
    top = vehicle_supports.carry(scene, root)
    ctx.metric("carry it", time.time() - t0, "s")
    got = vehicle_supports_example.measure(scene, top)
    _check(got["gap"] < .012, f"a stool ends {got['gap'] * 1000:.0f} mm under the model")
    _check(got["lines"] >= 4 and not got["said"], f"{got['lines']} chains; {got['said']}")
    one = next(o for o, p in vehicle_supports.pieces_of(top) if p.kind == "stool")        # one moved by hand and made of blocks: it stays, and reaches the model there
    pull = vehicle_supports.Pull(scene, top, [one])
    t0 = time.time()
    for k in range(1, 11):
        pull.to(.01 * k, 0.0)
    ctx.metric("one step of moving a support", (time.time() - t0) / 10, "s")
    pull.done()
    vehicle_supports.set_one(scene, top, [one], body="blocks")
    vehicle_supports.fit(scene, top)
    mine = [q for _t, _o, q in vehicle_supports.listed(top) if q["mine"]]
    _check(len(mine) == 1 and mine[0]["size"]["body"] == "blocks", f"{len(mine)} supports are the user's own, not 1")
    moved = vehicle_supports_example.measure(scene, top)["gap"]
    _check(moved < .012, f"after moving one by hand a stool ends {moved * 1000:.0f} mm under the model")
    a = vehicle_supports_example.away(scene, top, 20.0)
    info = animation.bake(scene, a)
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    off = vehicle_supports_example.loose(scene, top)
    _check(off < .002, f"the model moves {off * 1000:.1f} mm on its supports")
    scene.frame_set(int(scene.frame_end * .5))
    scene.camera = cameras.add_camera(scene, "ISO", 35.0, "Carried view")
    _small_output(s)
    s.use_gpu = False
    path = os.path.join(ctx.work, "carried.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "carried", "The test crane on a heavy transporter (processor, draft)")
    vehicle_supports.take_off(scene, top)
    bpy.context.view_layer.update()
    back = (root.matrix_world.translation - start.translation).length
    _check(back < 1e-4, f"Take it off leaves it {back * 1000:.2f} mm off")
    return f"{got['pieces']} supports, {got['lines']} chains, about {got['tonnes']:.0f} t on a line, still on its supports to {off * 1000:.1f} mm"


@line("motion.moving_cable", "A cable on a moving part: kept tight, hung on, let go, settles", "0.2.95",
      what="A trolley carries a block with a sheave aft over the stern, its hanger tilts and the block is lowered: the "
           "lift wire stays tight over one sheave and shows the length change, the cable end on the "
           "block leaves the stern horn and hangs from the block's sheave, and is let go near the seabed – its start "
           "and its turn round the sheave stay behind while the block is lifted away and settle onto the seabed in "
           "2 s (task 0125)", order=690)
def motion_moving_cable(ctx):
    from ...blender import animation, cameras, paths, paths_sea, render, tour
    scene = ctx.fresh(MOVING_CABLE)
    s = scene.fresing
    s.background, s.env_detail, s.sea_state, s.water_level = "SEA", "SIMPLE", "CALM", 2.0
    s.sea_depth = 15.0
    t0 = time.time()
    made = paths.set_up_moving_model(scene)
    wire = paths.find(scene, made["wire"])
    _check(paths.tight_label(scene, wire) == "Keep it tight" and "Length change" in paths.tight_words(scene, wire),
           "A rope from a fairlead over one wheel should show the length change without a winch")
    ctx.metric("set up the cable on a moving part", time.time() - t0, "s")
    for name in (made["cable"], made["wire"]):
        item = paths.find(scene, name)
        _check(item is not None and (not item.problem or paths_sea.default_mbr_note(item.problem)),
               f"'{name}': {item.problem if item is not None else 'missing'}")   # (task 0531: its 0.5 m sheave)
    s.sea_cutaway = True
    scene.camera = cameras.add_camera(scene, "ISO", 30.0, "Moving view", points=paths.moving_view_points(scene))
    a = s.animations[made["animation"]]
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build with a cable on a moving part", time.time() - t0, "s")
    warnings = paths_sea.without_default_mbr(info["warnings"])
    _check(not warnings, "; ".join(warnings[:2]))
    note = tour._check_moving_cable(scene)
    times = []
    for f in range(scene.frame_start, scene.frame_end + 1, 6):
        t0 = time.perf_counter()
        scene.frame_set(f)
        times.append(time.perf_counter() - t0)
    times.sort()
    ctx.metric("frame change with the moving cable", 1000.0 * times[len(times) // 2], "ms")
    _small_output(s)
    s.use_gpu = False
    scene.frame_set(scene.frame_end)
    path = os.path.join(ctx.work, "moving_cable.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "moving_cable", "The block lifted away from the cable end it let go on the seabed, the lift wire "
                                      "tight over the head sheave (processor, draft)")
    return note


@line("motion.swivel", "A sheave on a swivel turns to follow its wire", "0.2.138",
      what="A deck davit slews ±45° while its wire runs from a fixed fairlead over a sheave on a swivel head at the "
           "arm's tip and down into the hook block: Build turns the swivel at every frame so the wire comes into the "
           "sheave in its plane (task 0172)", order=700)
def motion_swivel(ctx):
    from ...blender import animation, cameras, paths_swivel, render, tour
    scene = ctx.fresh(SWIVEL)
    s = scene.fresing
    t0 = time.time()
    made = paths_swivel.set_up_test_model(scene)
    ctx.metric("set up the swivel", time.time() - t0, "s")
    scene.camera = cameras.add_camera(scene, "ISO", 35.0, "Swivel view")
    a = s.animations[made["animation"]]
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build with a swivel", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour._check_swivel(scene)
    _small_output(s)
    s.use_gpu = False
    scene.frame_set(scene.frame_start + int(0.3 * (scene.frame_end - scene.frame_start)))
    path = os.path.join(ctx.work, "swivel.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "swivel", "The davit slewed, its swivel head turned so the wire runs straight into the sheave "
                                "(processor, draft)")
    return note


@line("motion.tracks", "Tensioner tracks and a belt run with the cable", "0.2.87",
      what="The tensioner test model: the cable runs, the pads of both tracks run round their sprockets with it (the "
           "pads holding the cable as fast as the cable), the top track lifts and squeezes, the tensioner tilts 6° on "
           "its hinge and back, a belt of separate links "
           "runs round three pulleys; every link's two hinges on its loop, one pitch apart", order=710)
def motion_tracks(ctx):
    from ...blender import animation, cameras, render, tour, tracks
    scene = ctx.fresh(TRACKS)
    s = scene.fresing
    t0 = time.time()
    made = tracks.set_up_test_model(scene)
    ctx.metric("set up three tracks", time.time() - t0, "s")
    for it in tracks.items(scene):
        text, level = tracks.status(scene, it)
        _check(level == "OK", f"'{it.name}': {text}")
    scene.camera = cameras.add_camera(scene, "ISO", 35.0, "Tracks view")
    a = s.animations[made["animation"]]
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build with three tracks", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    t0 = time.time()
    frames = list(range(scene.frame_start, scene.frame_end + 1, 4))
    for f in frames:
        scene.frame_set(f)
    ctx.metric("frame change with 146 track parts running", (time.time() - t0) / len(frames) * 1000.0, "ms")
    note = tour._check_tracks(scene)
    _small_output(s)
    s.use_gpu = False
    scene.frame_set(100)
    path = os.path.join(ctx.work, "tracks.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "tracks", "The tensioner with its pads running and the top track lifted, the belt behind "
                                "(processor, draft)")
    return note


@line("motion.vehicles", "A car and a truck set up on their wheels", "0.2.649",
      what="The invented test car and test truck, each set up from its shapes alone as the Set-up window does: four wheels on two "
           "axles, double wishbones, trailing arms and rigid axles found; the car drives 5 m along a curve with its wheels "
           "rolling and goes back to where it stood; then an animation steers and lifts the wheels, every wheel in its place",
      order=715)
def motion_vehicles(ctx):
    import bpy

    from ...blender import animation, build, cameras, joints, ops_vehicle_rig, render, vehicle_rig
    from ...blender.tour_sets import vehicles as tour_vehicles
    notes = []
    for name, model, kinds in (("Test car", "test_car.step", ["DOUBLE_WISHBONE", "TRAILING_ARM"]),
                               ("Test truck", "test_truck.step", ["RIGID", "RIGID"])):
        scene = ctx.fresh(os.path.join(DATA, model))
        s = scene.fresing
        t0 = time.time()
        rig = ops_vehicle_rig.example(scene, build.model_roots(scene)[0])
        rig.name = name
        ctx.metric(f"set up the {name.lower()}", time.time() - t0, "s")
        got = [a["suspension"] for a in vehicle_rig.spec(rig)["axles"]]
        _check(got == kinds, f"{name}: the suspension read as {got}")
        start = rig.top.matrix_world.copy()
        joints.set_value(vehicle_rig.joint(scene, rig, "steer"), 0.3)
        t0 = time.time()
        for k in range(1, 51):
            rig.forward = 0.1 * k
        ctx.metric(f"drive the {name.lower()} by hand, per step", (time.time() - t0) / 50 * 1000.0, "ms")
        bpy.context.view_layer.update()
        went = (rig.top.matrix_world.translation - start.translation).length
        roll = joints.get_value(vehicle_rig.joint(scene, rig, "1R.roll"))
        _check(3.0 < went < 6.0 and roll > 8.0, f"{name}: it went {went:.2f} m, its wheel turned {roll:.1f} rad")
        vehicle_rig.at_rest(scene, rig)
        bpy.context.view_layer.update()
        back = (rig.top.matrix_world.translation - start.translation).length
        _check(back < 1e-5, f"{name}: Back to start leaves it {back * 1000:.2f} mm off")
        a = tour_vehicles.animate_scene(scene, rig, name)
        info = animation.bake(scene, a)
        _check(not info["warnings"], "; ".join(info["warnings"][:2]))
        notes.append(f"{name}: " + tour_vehicles.check_vehicle(scene, name))
        scene.camera = cameras.add_camera(scene, "ISO", 50.0, "Vehicle view")
        scene.frame_set(16)
        _small_output(s)
        s.use_gpu = False
        path = os.path.join(ctx.work, model.replace(".step", ".png"))
        render.render_still(scene, s, "draft", filepath=path)
        ctx.picture(path, model.replace(".step", ""), f"{name}: steered left, a wheel up, a wheel down (processor, draft)")
    return "; ".join(notes)


@line("motion.vehicle_presets", "A vehicle preset, and a crane ready for the road", "0.2.682",
      what="The app's own preset set up on the test truck, saved as a preset of your own and read back; the 50 t all-terrain crane made "
           "ready for the road with one button (legs in, boom down), set to On site and driven 2 m slantwise with crab steering",
      order=717)
def motion_vehicle_presets(ctx):
    import bpy

    from ...blender import animation, build, cameras, joints, lifting, render, vehicle_presets, vehicle_rig, workspaces
    from ...blender.tour_sets import vehicle_presets as tour_presets, vehicles as tour_vehicles
    scene = ctx.fresh(os.path.join(DATA, "test_truck.step"))
    s = scene.fresing
    root = build.model_roots(scene)[0]
    t0 = time.time()
    rig = tour_presets.use_brought(scene, root, "Test truck")
    ctx.metric("use a preset on the test truck", time.time() - t0, "s")
    rig.name, rig.speed_top = "Truck", 60.0
    own = vehicle_presets.load(vehicle_presets.save(rig, "PC check truck", ctx.work))
    _check(own.name == "PC check truck" and abs(own.spec["speeds"]["top"] * 3.6 - 60.0) < 0.1, "the saved preset reads back differently")
    info = animation.bake(scene, tour_vehicles.animate_scene(scene, rig, "Truck"))
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    notes = [tour_vehicles.check_vehicle(scene, "Truck")]

    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    scene = bpy.context.scene
    s = scene.fresing
    crane = lifting.place(bpy.context, os.path.join(DATA, "lifting", tour_presets.CRANE))
    lifting.apply_pose(scene, crane, "Working")
    t0 = time.time()
    _check(bpy.ops.fresing.crane_road() == {"FINISHED"}, "Ready for the road did not run")
    ctx.metric("crane ready for the road", time.time() - t0, "s")
    rig = vehicle_rig.rigs(scene)[0]
    vehicle_presets.set_mode(scene, rig, vehicle_presets.SITE)
    rig = vehicle_rig.rigs(scene)[0]
    joints.set_value(vehicle_rig.joint(scene, rig, "crab"), math.radians(tour_presets.CRAB))
    at = rig.top.matrix_world.translation.copy()
    rig.forward = 2.0
    bpy.context.view_layer.update()
    went = rig.top.matrix_world.translation - at
    slant = math.degrees(math.atan2(went.y, went.x))
    _check(abs(went.length - 2.0) < 1e-3 and abs(slant - tour_presets.CRAB) < 0.05, f"it went {went.length:.2f} m at {slant:.1f}°")
    vehicle_rig.at_rest(scene, rig)
    tour_presets.pose_crane(scene, rig)
    notes.append(tour_presets.check_crane(scene))
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "Crane view")
    _small_output(s)
    s.use_gpu = False
    path = os.path.join(ctx.work, "crane_road.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "crane road", "The all-terrain crane ready for the road, its wheels crabbing (processor, draft)")
    return "; ".join(notes)


@line("motion.crane_arrival", "A crane drives onto site and sets itself up", "0.2.753",
      what="Task 0847f: Drives in and sets up… for the 50 t all-terrain crane, with a hut on its left: it comes from the right, all steps are "
           "ordinary ones; built, it ends where it stood, then its legs, jacks and boom come in turn; the time to make and to build it",
      order=718)
def motion_crane_arrival(ctx):
    import bpy

    from ...blender import animation, cameras, crane_arrival, lifting, render, workspaces
    from ...blender.tour_sets import crane_arrival as tour_arrival
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    scene = bpy.context.scene
    s = scene.fresing
    crane = lifting.place(bpy.context, os.path.join(DATA, "lifting", tour_arrival.CRANE))
    bpy.ops.mesh.primitive_cube_add(size=6.0, location=(-22.0, 22.0, 3.0))
    bpy.context.object["fr_prop"] = "box"
    bpy.context.view_layer.update()
    t0 = time.time()
    _check(bpy.ops.fresing.crane_arrive(side="AUTO", far=15.0, how="Working") == {"FINISHED"}, "Drives in and sets up did not run")
    ctx.metric("make the arrival", time.time() - t0, "s")
    crane = lifting.crane_named(scene, tour_arrival.CRANE)
    a = crane_arrival.find(scene, crane)
    _check(a is not None, "there is no animation")
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build the arrival", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour_arrival.check_arrival(scene)
    scene.frame_set(1)
    side = "right" if crane.root.matrix_world.translation.y < 0 else "left"
    _check(side == "right", "it comes from the left, through the hut")
    scene.frame_set(scene.frame_end)
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "Arrival view")
    _small_output(s)
    s.use_gpu = False
    path = os.path.join(ctx.work, "crane_arrival.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "crane arrival", "The all-terrain crane at the end of its arrival: on its legs, the boom up (processor, draft)")
    return f"from the {side}; {note}"


@line("motion.made_chains", "Made tracks and digging chains, a boom that gets longer", "0.2.675",
      what="Task 0868b: a concept machine with plain blocks and discs gets two tracks in place of its blocks, a rubber track "
           "round two discs and two digging chains; built, they run, the boom tilts and slides 1 m out and its chain gets "
           "more links; every link is where the formula says at three frames; the time of a picture", order=715)
def motion_made_chains(ctx):
    from ...blender import animation, chain_make, joints, ops_tracks, tracks
    from ...blender.tour_sets import made_chains
    from ..checks import CHAINS
    scene = ctx.fresh(CHAINS)
    s = scene.fresing
    t0 = time.time()
    chain_make.set_up_test_model(scene)
    ctx.metric("make 3 tracks and 2 digging chains", time.time() - t0, "s")
    a = s.animations.add()
    a.name, a.tail, a.fps = chain_make.TEST_ANIMATION, 0.0, "25"
    s.animations_index = len(s.animations) - 1
    for name in chain_make.TEST_MADE:
        a, b = ops_tracks.add_motor_step(scene, tracks.find(scene, name))
        b.start, b.duration = 0.0, 2.0
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.use_from, b.to_dist = "JOINT", chain_make.TEST_LENGTH, 0.0, 2.0, True, 1.0
    info = animation.bake(scene, a)
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    made_chains._check_made(scene, ("Track left", "Track right", "Spare track", "Arm chain"))
    said = made_chains._check_made(scene, ("Boom chain",), longer=True)
    t0 = time.time()
    frames = range(1, scene.frame_end + 1)
    for f in frames:
        scene.frame_set(f)
    ctx.metric("a picture's work with 5 made chains", (time.time() - t0) / len(frames) * 1000.0, "ms")
    animation.clear_keys(scene)
    joints.set_value(joints.find(scene, chain_make.TEST_LENGTH), 0.0)
    return said


@line("motion.track_drive", "A belt that follows a motor", "0.2.374",
      what="Task 0529: on the tensioner test model the belt follows a motor on a shaft of its own (Follows, its radius "
           "taken from pulley A with From wheel); a Run motor step on the motor (added by the panel's button, 10 m/min "
           "of chain) is built: the belt runs radius x the motor's turn at every frame, pulley A turns as the motor, "
           "every link's hinges on its loop; cleared, the belt runs on its own speed joint again", order=720)
def motion_track_drive(ctx):
    import bpy

    from ...blender import animation, joints, ops_tracks, tour, tracks
    scene = ctx.fresh(TRACKS)
    s = scene.fresing
    tracks.set_up_test_model(scene)
    tracks.add_test_motor(scene)
    it = tracks.find(scene, "Belt")
    own = it.joint
    it.drive = tracks.TEST_MOTOR
    it = tracks.find(scene, "Belt")
    s.tracks_index = list(s.tracks).index(it)
    it.wheels_index = next(k for k, w in enumerate(it.wheels) if w.name == "BELT PULLEY A")
    with bpy.context.temp_override(scene=scene):
        _check(bpy.ops.fresing.track_drive_radius() == {"FINISHED"}, "From wheel did not take pulley A's radius")
    it = tracks.find(scene, "Belt")
    text, level = tracks.status(scene, it)
    _check(level == "OK", f"the belt: {text}")
    a = s.animations.add()
    a.name, a.tail, a.fps = tour.TRACK_DRIVE_ANIM, 0.0, "25"
    s.animations_index = len(s.animations) - 1
    _a, b = ops_tracks.add_motor_step(scene, it)
    a = s.animations[s.animations_index]                # (again: the call may add to the list, task 0809)
    _check(b.joint == tracks.TEST_MOTOR, f"the Run motor step is on '{b.joint}', not on the motor")
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build a belt that follows a motor", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour._check_track_drive(scene)
    animation.clear_keys(scene)
    joints.set_value(joints.find(scene, tracks.TEST_MOTOR), 0.0)
    tracks.find(scene, "Belt").drive = ""
    it = tracks.find(scene, "Belt")
    _check(tracks.lead_name(it) == own and tracks.status(scene, it)[1] == "OK",
           "cleared, the belt does not run on its own speed joint again")
    return note


@line("motion.hose_clash", "Every hose in the clash check", "0.2.374",
      what="Task 0529: on the avoid model the hose with 'Avoid other parts' off sags through the block while the lift "
           "is down; the built animation's clash check (Check hoses ticked) lists one row, hose × BLOCK, with the "
           "frames, not its fittings. With Avoid on and built again, nothing is listed for the hose", order=730)
def motion_hose_clash(ctx):
    from ...blender import animation, clash, flex, tour
    scene = ctx.fresh(FLEX_AVOID)
    made = flex.set_up_test_avoid(scene, avoid=False)
    it = flex.find(scene, made["items"][0])
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = tour.AVOID_ANIM, 0.0, "25"
    tour.avoid_motion(a)
    info = animation.bake(scene, a)
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    _check(clash.settings(scene).check_hoses, "'Check hoses' is not on by default")
    t0 = time.time()
    run = clash.check(scene)
    ctx.metric("clash check with the hose", time.time() - t0, "s")
    ctx.metric("the hose's part of it", float(run.stats.get("hoses", {}).get("seconds", 0.0)), "s")
    note = tour.check_hose_clash(scene)
    it = flex.find(scene, made["items"][0])
    it.avoid = True
    animation.bake(scene, a)
    run = clash.check(scene, store=False)
    _check(not [r for r in run.rows if it.part.name in r.names], "with 'Avoid other parts' the hose is still listed")
    return note


@line("motion.gcode", "G-code program drives X, Y, Z and the tool change", "0.2.30",
      what="The test gantry runs a short LinuxCNC program (lines, arcs in two planes, a tool change, drilling): "
           "the tool's tip follows the program, the new tool shows in the spindle, the toolpath is drawn", order=740)
def motion_gcode(ctx):
    import bpy
    from mathutils import Vector

    from ...blender import animation, gcode, joints
    from ...core import gcode as core
    scene = ctx.fresh(GANTRY)
    for name, asm, d in (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1))):
        o = _ob(scene, asm)
        joints.create(scene, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
    gcode.find_axes(scene)
    tool = _ob(scene, "TOOL T1 FLAT D6")
    gcode.use_tool(scene, tool)
    gcode.use_workpiece(scene, _ob(scene, "STOCK 300x200x30"))
    _check(gcode.problem(scene) == "", f"the CNC set-up is not ready: {gcode.problem(scene)}")
    path = os.path.join(ctx.work, "pccheck_gcode.ngc")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(GCODE_TEST)
    a = scene.fresing.animations.add()
    a.name, a.tail = "G-code", 0.0
    b = a.blocks.add()
    b.kind = "GCODE"
    b.gcode_file = path
    from ...blender import tools
    gcode.tools_from_program(scene, b)                 # as the owner does: Tools from the program (task 0040)
    t1 = tools.row_of(scene, 1)
    _check(t1 is not None and tools.row_of(scene, 2) is not None, "Tools from the program did not add T1 and T2")
    tools.use_part(scene, t1, tool)                    # T1 is the tool in the spindle
    t0 = time.time()
    r = animation.bake(scene, a)
    ctx.metric("bake", time.time() - t0, "s")
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    mach = gcode.Machine(scene)
    prog = gcode.read_program(scene, b, mach, start=gcode.start_point(mach))[0]
    sch = core.Schedule(prog, gcode.timing(scene, a, b))
    tip = gcode._rest_tip(tool)[0]
    zero = scene.fresing.cnc.zero_empty
    worst = 0.0
    for f in range(1, r["frames"] + 1, 5):
        scene.frame_set(f)
        got = zero.matrix_world.inverted() @ (tool.matrix_world @ tip) / 0.001
        want = Vector(sch.point_at((f - 1) / 25.0)) - Vector(mach.g54)
        if not tool.hide_render:
            worst = max(worst, (got - want).length)
    _check(worst < 0.01, f"the tool's tip is {worst:.3f} mm away from the program's path")
    copy = next((o for o in bpy.data.objects if o.get(gcode.TAG) == "tool" and o.get("fr_cnc_t") == 2), None)
    scene.frame_set(r["frames"])
    _check(copy is not None and not copy.hide_render and tool.hide_render, "T2 does not show in the spindle "
           "after the tool change")
    _check(gcode.path_object() is not None, "no toolpath drawn")
    fusion = _gcode_fusion_g43(ctx, scene, a, b, t1)
    return f"tip on the path to {worst:.4f} mm, {r['frames']} frames, T1 → T2; {fusion}"


# task 0461: Fusion's layout - the G43 for the new tool two lines after its M6
GCODE_FUSION = """(T1 D=6. CR=0. - flat end mill)
(T2 D=4. CR=2. - ball end mill)
G21 G90 G94 G17
T1 M6 G43 H1
S8000 M3
G0 X-40 Y-30 Z5
G1 Z-2 F600
G1 X40 F1500
G0 Z10
T2 M6
S12000 M3
G0 X-60 Y60
G43 Z5 H2
G1 Z-1 F300
G1 X-40
G0 Z10
M30
"""


def _gcode_fusion_g43(ctx, scene, a, b, t1) -> str:
    """Task 0461 (motion.gcode): Fusion's ``T2 M6`` / ``G0 X Y`` / ``G43 Z H2`` with T2 12 mm longer than T1 - no "has
    no G43" warning, no clash row, T2 cuts at its own length."""
    from mathutils import Vector

    from ...blender import animation, clash, gcode, tools
    from ...core import gcode as core
    animation.clear_keys(scene)
    scene.fresing.cnc.tool_lengths = True
    t2 = tools.row_of(scene, 2)
    t1.length, t2.length = 0.030, 0.042
    path = os.path.join(ctx.work, "pccheck_gcode_fusion.ngc")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(GCODE_FUSION)
    b.gcode_file = path
    gcode.step_changed(scene, b)
    r = animation.bake(scene, a)
    said = [w for w in r["warnings"] if "G43" in w]
    _check(not said, "Fusion's G43 after the M6: " + "; ".join(said[:1]))
    rows = [x for x in clash.check(scene, store=False).rows if "G43" in x.a]
    _check(not rows, f"Fusion's G43 after the M6: a clash row '{rows[0].a}'" if rows else "")
    mach = gcode.Machine(scene)
    sch = core.Schedule(gcode.read_program(scene, b, mach, start=gcode.start_point(mach))[0],
                        gcode.timing(scene, a, b, mach))
    copy = gcode.copies(scene).get(2)
    _check(copy is not None, "no copy of T2 in the spindle")
    tip = Vector(copy["fr_tip"])
    zero = scene.fresing.cnc.zero_empty
    fps = animation.fps_of(a)
    worst = 0.0
    for p in sch.pieces:
        if p.move.kind != "FEED" or p.move.tool != 2 or p.vd <= 0:
            continue
        t = p.v0 + p.vd / 2
        f = animation.frame_of(a, b.start) + t * fps
        scene.frame_set(int(f), subframe=f - int(f))
        got = zero.matrix_world.inverted() @ (copy.matrix_world @ tip) / 0.001
        want = Vector(sch.point_at(t)) - Vector(mach.g54)
        worst = max(worst, abs(got.z - want.z))
    _check(worst < 0.01, f"Fusion's G43 after the M6: T2's tip is {worst:.2f} mm off the program (T1's length "
                         "kept?)")
    return f"Fusion's G43 after the M6: T2 at its own length to {worst:.4f} mm"


TOOLCHANGE_TEST = """(T1 D=6. CR=0. - flat end mill)
(T2 D=4. CR=2. - ball end mill)
(T3 D=5. CR=0. TAPER=118deg - drill)
(T4 D=8. CR=1. - bullnose end mill)
G21 G90
G0 X10 Y0 Z5
T2 M6
G1 X20 F600
T3 M6
G0 X30 Y10 Z5
T4 M6
G0 X40 Y20 Z5
T1 M6
G0 X0 Y0 Z5
M30
"""


@line("motion.toolchange", "Tool changes: by hand, and a tool changer with 8 pockets", "0.2.45",
      what="The test gantry changes tools by hand (short pause, the gloved hand, rendered as it takes the tool) and "
           "with a carousel of 8 pockets and 4 tools: every tool in its pocket from the first frame, the right "
           "pocket at the spindle at every change, the old tool back in its own pocket", order=770)
def motion_toolchange(ctx):
    import bpy
    from mathutils import Vector

    from ...blender import animation, cameras, gcode, joints, toolchange, tools
    from ...core import gcode as core
    scene = ctx.fresh(GANTRY)
    for name, asm, d in (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1))):
        o = _ob(scene, asm)
        joints.create(scene, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
    gcode.find_axes(scene)
    tool = _ob(scene, "TOOL T1 FLAT D6")
    gcode.use_tool(scene, tool)
    gcode.use_workpiece(scene, _ob(scene, "STOCK 300x200x30"))
    _check(gcode.problem(scene) == "", f"the CNC set-up is not ready: {gcode.problem(scene)}")
    path = os.path.join(ctx.work, "pccheck_toolchange.ngc")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(TOOLCHANGE_TEST)
    a = scene.fresing.animations.add()
    a.name, a.tail = "Tool changes", 0.0
    b = a.blocks.add()
    b.kind = "GCODE"
    b.gcode_file = path
    gcode.tools_from_program(scene, b)
    rows = {n: tools.row_of(scene, n) for n in (1, 2, 3, 4)}
    _check(all(rows.values()), "Tools from the program did not add T1 … T4")
    tools.use_part(scene, rows[1], tool)
    tools.use_part(scene, rows[2], _ob(scene, "TOOL T2 BALL D4"))
    tools.use_part(scene, rows[3], _ob(scene, "TOOL T3 DRILL D5"))
    for n, length in ((1, 30), (2, 30), (3, 40), (4, 30)):
        rows[n].length = length * 0.001

    # by hand, with the hand
    _check(abs(b.gcode_tc_time - 1.0) < 1e-6 and not b.gcode_hand, "the pause is not 1 s / the hand is not off "
           "by default")
    b.gcode_hand = True
    r = animation.bake(scene, a)
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    mach = gcode.Machine(scene)
    sch = core.Schedule(gcode.read_program(scene, b, mach, start=gcode.start_point(mach))[0],
                        gcode.timing(scene, a, b, mach))
    c = sch.changes[0]
    hand = bpy.data.objects.get(toolchange.HAND_NAME)
    _check(hand is not None and c.hand is not None, "no hand at the manual tool change")
    out_t, _in_t = toolchange.TC.hand_events(*c.hand)
    f = 1 + (out_t + 0.15) * 25
    scene.frame_set(int(f))
    carried = next((o for o in bpy.data.objects if o.get("fr_cnc_carry") == 1), None)
    _check(not hand.hide_render and carried is not None and not carried.hide_render and tool.hide_render,
           "the hand does not hold the old tool after taking it out of the spindle")
    tip = tool.matrix_world @ gcode._rest_tip(tool)[0]
    pts = __import__("numpy").array([tuple(tip + Vector(d)) for d in ((-0.12, -0.3, -0.1), (0.12, 0.08, 0.12))])
    cam = cameras.add_camera(scene, "ISO", 50.0, "PC check hand", points=pts)
    scene.camera = cam
    _small_output(scene.fresing, 480, 360)
    _cpu_still(ctx, scene, "toolchange_hand", "Manual tool change: the hand takes T1 out (processor, draft)")
    hand_s = c.length

    # the tool changer: 8 pockets round the carousel, T1 in pocket 7, T2 and T3 in their CAD places
    animation.clear_keys(scene)
    car = _ob(scene, "CAROUSEL.ASM")
    joints.create(scene, "ROTATE", [car], Vector((1.25, 0, 0)), Vector((0, 0, 1)), name="Carousel")
    cnc = scene.fresing.cnc
    cnc.changer = "ATC"
    cnc.carousel_joint = "Carousel"
    rows[1].pocket = 7
    station = Vector((1.40, 0, 0.35))
    toolchange.add_pocket(scene, _ob(scene, "CAROUSEL DISC"), station)
    cnc.pocket_count = 8
    why = toolchange.fill_carousel(scene)
    _check(not why, why)
    _check(not toolchange.problems(scene), "; ".join(toolchange.problems(scene)))
    t0 = time.time()
    r = animation.bake(scene, a)
    ctx.metric("bake", time.time() - t0, "s")
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    mach = gcode.Machine(scene)
    sch = core.Schedule(gcode.read_program(scene, b, mach, start=gcode.start_point(mach))[0],
                        gcode.timing(scene, a, b, mach))
    changes = [x for x in sch.changes if x.length > 0]
    _check([(x.old_pocket, x.new_pocket) for x in changes] == [(7, 1), (1, 3), (3, 4), (4, 7)],
           "the tools go to the wrong pockets: " + ", ".join(f"{x.old_pocket}->{x.new_pocket}" for x in changes))
    scene.frame_set(1)
    in_pocket = {o["fr_cnc_pocket"]: o for o in bpy.data.objects if "fr_cnc_pocket" in o}
    _check(sorted(in_pocket) == [1, 4] and in_pocket[1].hide_render and not in_pocket[4].hide_render,
           "the tools are not shown in their pockets on the first frame")
    pockets = {p.number: p for p in cnc.pockets}
    worst = 0.0
    for x in changes:
        for when, pk in ((x.drop, x.old_pocket), (x.swap, x.new_pocket)):
            fr = 1 + when * 25
            scene.frame_set(int(fr), subframe=fr - int(fr))
            got = toolchange.pocket_world(pockets[pk])[0]
            worst = max(worst, (got - station).length / 0.001)
    _check(worst < 0.01, f"a pocket is {worst:.3f} mm away from the spindle when the tool is swapped")
    t3 = _ob(scene, "TOOL T3 DRILL D5")
    fr = 1 + (changes[2].drop + 0.1) * 25
    scene.frame_set(int(fr))
    _check(not t3.hide_render, "T3 is not back in its pocket after the change")
    return f"hand {hand_s:.1f} s per change; ATC: 4 changes, pockets at the spindle to {worst:.4f} mm"


@line("motion.doublearm", "Double-arm tool changer: grip, pull, half turn, push", "0.2.51",
      what="The test mill with a double-arm changer and a 24-pot side magazine changes three BT40 tools: the pot tips "
           "down, the arm grips both tools, pulls, turns 180° and pushes; every hand-over within 0.01 mm, the old "
           "tool in the pot the new one came from; rendered at the half turn", order=780)
def motion_doublearm(ctx):
    import bpy
    import numpy as np
    from mathutils import Vector

    from ...blender import animation, cameras, doublearm, gcode
    from ...core import gcode as core
    scene = ctx.fresh(ATC)
    path = os.path.join(ctx.work, "pccheck_doublearm.ngc")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(doublearm.TEST_PROGRAM)
    a = scene.fresing.animations.add()
    a.name, a.tail = "Double-arm", 0.0
    b = a.blocks.add()
    b.kind = "GCODE"
    b.gcode_file = path
    doublearm.set_up_test_model(scene, b)
    bad = [t for ok, t in doublearm.check(scene) if not ok]
    _check(not bad, "; ".join(bad[:2]))
    t0 = time.time()
    r = animation.bake(scene, a)
    ctx.metric("bake", time.time() - t0, "s")
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    mach = gcode.Machine(scene)
    sch = core.Schedule(gcode.read_program(scene, b, mach, start=gcode.start_point(mach))[0],
                        gcode.timing(scene, a, b, mach))
    arm = [x for x in sch.changes if x.kind == "arm"]
    _check([(x.tool, x.new_pocket) for x in arm] == [(2, 2), (3, 5), (1, 2)],
           "the tools go to the wrong pots: " + ", ".join(f"T{x.tool} from {x.new_pocket}" for x in arm))
    rows = {p.number: p for p in scene.fresing.cnc.pockets}

    def world(o):
        return o.parent.matrix_world @ o.matrix_parent_inverse @ o.matrix_basis

    def gap(p, q):
        me = p.data
        idx = range(0, len(me.vertices), max(1, len(me.vertices) // 6))
        mp, mq = world(p), world(q)
        return max((mp @ me.vertices[i].co - mq @ me.vertices[i].co).length for i in idx) / 0.001

    def held(n, tag, parent=None):
        return next(o for o in bpy.data.objects if o.get(tag) == n and (parent is None or o.parent is parent)
                    and not o.hide_render)

    def spindle_of(n):
        return mach.tool if n == 1 else gcode.copies()[n]

    worst = 0.0
    fps = 25
    for x in arm:
        times = x.arm_times()
        pot = rows[x.new_pocket].obj
        for when, pairs in ((times["grip"][1] + 1e-4, ((x.old, "spindle"), (x.tool, "pot"))),
                            (times["push"][1] - 1e-4, ((x.tool, "spindle"), (x.old, "pot")))):
            fr = 1 + when * fps
            scene.frame_set(int(fr), subframe=fr - int(fr))
            for n, other in pairs:
                on_arm = held(n, "fr_cnc_carry")
                there = spindle_of(n) if other == "spindle" else next(
                    o for o in bpy.data.objects if o.get("fr_cnc_pocket") == n and o.parent is pot)
                worst = max(worst, gap(on_arm, there))
    _check(worst < 0.01, f"a tool jumps {worst:.3f} mm when it goes from one holder to the next")
    ctx.metric("handover", worst * 1000.0, "µm")
    first = arm[0]
    t = first.arm_times()
    ctx.metric("change", t["back"][1] - t["grip"][0], "s")
    mid = (t["swap"][0] + t["swap"][1]) / 2
    fr = 1 + mid * fps
    scene.frame_set(int(fr), subframe=fr - int(fr))
    centre = Vector((-0.23, 0.0, 0.5))                      # the arm's hub, the tools pulled down (task 0250)
    pts = np.array([tuple(centre + Vector(d)) for d in ((-0.3, -0.26, -0.16), (0.3, 0.26, 0.14))])
    cam = cameras.add_camera(scene, "ISO", 50.0, "PC check arm", points=pts)
    scene.camera = cam
    _small_output(scene.fresing, 480, 360)
    _cpu_still(ctx, scene, "doublearm", "Double-arm changer at its half turn (processor, draft)")
    return (f"3 changes, T1 back from pot 2; hand-overs within {worst:.4f} mm; arm {t['back'][1] - t['grip'][0]:.2f} "
            "s per change")


@line("couplings.motor", "Coupling + motor + Run motor step", "0.2.18",
      what="A motor drives the trolley and the trolley turns its wheel; the Run motor step bakes", order=890)
def couplings_motor(ctx):
    from mathutils import Vector

    from ...blender import animation, joints
    scene = ctx.fresh(CRANE_A)
    X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))
    tr = _ob(scene, "TROLLEY.ASM")
    joints.create(scene, "SLIDE", [tr], tr.matrix_world.translation.copy(), X, name="Trolley")
    w = _ob(scene, "WHEEL", 0)
    joints.create(scene, "ROTATE", [w], w.matrix_world.translation.copy(), Y, name="Wheel")
    cover = _ob(scene, "COVER")
    joints.create(scene, "ROTATE", [cover], cover.matrix_world.translation.copy(), X, name="Motor")
    joints.set_motor(scene, joints.find(scene, "Motor"), True)
    joints.set_follows(scene, joints.find(scene, "Trolley"), "Motor", ratio=50.0)      # 50 mm per turn
    joints.set_follows(scene, joints.find(scene, "Wheel"), "Trolley", ratio=360.0 / (math.pi * 50))
    joints.set_value(joints.find(scene, "Motor"), 2 * 2 * math.pi)
    _update()
    trolley = joints.get_value(joints.find(scene, "Trolley"))
    wheel = joints.get_value(joints.find(scene, "Wheel"))
    _check(abs(trolley - 0.1) < 1e-4, f"2 motor turns moved the trolley {trolley * 1000:.1f} mm, not 100 mm")
    _check(abs(wheel - 4.0) < 1e-3, f"the wheel turned {math.degrees(wheel):.0f}°, not {math.degrees(4.0):.0f}°")
    joints.set_value(joints.find(scene, "Motor"), 0.0)
    a = scene.fresing.animations.add()
    a.name, a.fps, a.tail = "Run", "25", 0.0
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.speed_rpm, b.easing = "MOTOR", "Motor", 0.0, 5.0, 12.0, "LINEAR"
    info = animation.bake(scene, a)
    scene.frame_set(info["frames"])
    turns = joints.get_value(joints.find(scene, "Motor")) / (2 * math.pi)
    animation.clear_keys(scene)
    _check(abs(turns - 1.0) < 0.01, f"12 rpm for 5 s gave {turns:.2f} turns, not 1")
    return "motor → trolley → wheel; 12 rpm × 5 s = 1 turn"


@line("motion.lead_motion", "Lead motions: one slider per function", "0.2.236",
      what="A lead motion of two joints in two stages: its slider at 50 % gives the joints the values the plan says, "
           "the slider is quick, a Lead motion step gives the same values half way through, and a step From where it "
           "is after a Move joint step starts where the boom is (no jump; task 0460)", order=920)
def lead_motion(ctx):
    import time

    import bpy

    from ...blender import animation, joints, lead_motions
    from ...blender.lessons import crane
    from ...core import lead_motions as core
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    _boom_joint(scene)
    crane._trolley(scene)
    lm = lead_motions.add(scene, "Boom up and out", [core.Row("Boom", 0.0, math.radians(30), 0, 60),
                                                     core.Row("Trolley", 0.0, 1.5, 40, 100, "LINEAR")])
    times = []
    for pct in (10.0, 25.0, 50.0):
        t0 = time.perf_counter()
        lm.position = pct
        _update()
        times.append((time.perf_counter() - t0) * 1000.0)
    want = core.values(lead_motions.to_core(lm), 50.0)
    for name, v in want.items():
        got = joints.get_value(joints.find(scene, name))
        _check(abs(got - v) < 1e-6, f"at 50 % '{name}' is at {got:.5f}, the lead motion says {v:.5f}")
    _check(abs(joints.get_value(joints.find(scene, "Trolley")) - 0.25) < 1e-6,
           "the trolley did not wait for its part of the slider (40 … 100 %)")
    ctx.metric("slider", max(times), "ms")
    lm.position = 0.0
    _check(bpy.ops.fresing.anim_add() == {"FINISHED"}, "New animation failed")
    a = s.animations[s.animations_index]
    a.fps = "25"
    b = lead_motions.add_step(scene, a, lm, 0.0, 100.0)
    _check(bpy.ops.fresing.anim_build() == {"FINISHED"}, "Build & play failed")
    f0, f1 = animation.frame_of(a, b.start), animation.frame_of(a, b.start + b.duration)
    scene.frame_set((f0 + f1) // 2)
    p = core.step_position(0.0, 100.0, b.easing, ((f0 + f1) // 2 - f0) / (f1 - f0))
    want = core.values(lead_motions.to_core(lm), p)
    err = max(abs(joints.get_value(joints.find(scene, n)) - v) for n, v in want.items())
    _check(err < 1e-5, f"half way through the step the joints are {err:.6f} off the slider's values")
    # task 0460 (B4 row 3): after a Move joint step that takes the boom past the lead motion (33°, it goes to 30°), a
    # step From where it is starts where the joints are – no jump – and the line under it names that step
    j = a.blocks.add()
    j.kind, j.joint, j.start, j.duration, j.to_angle = "JOINT", "Boom", 0.0, 2.0, math.radians(33)
    b.start = 2.0
    b.lead_use_from = True
    note, warn = lead_motions.start_note(scene, a, b)
    _check(warn and animation.block_label(j) in note, f"the step's line does not name the earlier step: {note!r}")
    _check(bpy.ops.fresing.anim_build() == {"FINISHED"}, "Build & play failed (with the Move joint step)")
    f0 = animation.frame_of(a, b.start)
    boom = joints.find(scene, "Boom")
    scene.frame_set(f0)
    at0 = joints.get_value(boom)
    scene.frame_set(f0 + 1)
    step = abs(joints.get_value(boom) - at0)
    _check(abs(at0 - math.radians(33)) < 1e-5 and step < math.radians(1),
           f"the boom jumped when the step started: {math.degrees(at0):.1f}° then a step of "
           f"{math.degrees(step):.1f}°")
    return f"slider {max(times):.1f} ms; the step half way = the slider at {p:.0f} %; from where it is: no jump"


@line("states.poses", "Poses, explode, visibility, saved scenes", "0.2.0",
      what="Save a pose, explode, hide a part, save a scene; each comes back exactly", order=970)
def states_all(ctx):
    from ...blender import build, cameras, joints, logic, states
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    j = _boom_joint(scene)
    joints.set_value(j, math.radians(20))
    _update()
    want = _tip(scene).copy()
    states.save_pose(scene, "Up")
    states.reset_pose(scene)
    _update()
    _check((_tip(scene) - want).length > 0.05, "Reset pose did not move the boom back")
    _check(states.apply_pose(scene, "Up"), "the pose could not be applied")
    _update()
    _check((_tip(scene) - want).length < 1e-4, "the pose did not bring the boom back")
    states.reset_pose(scene)
    root = build.model_roots(scene)[0]
    n = states.explode(scene, root, 0.5)
    _check(n >= 3, f"explode moved only {n} subassemblies")
    states.reset_pose(scene)
    cover = _ob(scene, "COVER")
    logic.set_hidden(cover, True)
    states.save_visibility(scene, "No cover")
    states.show_all(scene)
    _check(states.apply_visibility(scene, "No cover") and cover.hide_render, "the visibility set did not hide the cover")
    joints.set_value(j, math.radians(25))
    s.background = "TRANSPARENT"
    cam_a = scene.camera
    states.save_shot(scene, "Hero")
    cameras.add_camera(scene, "FRONT")
    joints.set_value(j, 0.0)
    states.show_all(scene)
    s.background = "COLOR"
    warnings = states.apply_shot(scene, "Hero")
    _check(not warnings, "; ".join(warnings))
    _check(scene.camera is cam_a and abs(math.degrees(joints.get_value(j)) - 25) < 1e-6 and cover.hide_render
           and s.background == "TRANSPARENT", "the saved scene did not bring camera, pose, visibility and background back")
    return f"explode moved {n}"


@line("motion.exploded_views", "Exploded views: Explode, move a piece, Save + reopen", "0.2.380",
      what="Fresing > Exploded views…'s work on the test crane: Explode in one click (a view by assembly level), the "
           "same places when pressed again, a click on a wheel picks the trolley, the trolley moved 0.3 m stays there "
           "through Explode and grows with a bigger Spread (task 0551b), Shown 0 % = every part where the CAD file "
           "has it; the boom joint moved, then saved and opened again: the view shows again at load with the same "
           "places, and put away every part is where the CAD file has it; Trail lines make a line for each moved "
           "piece and none stay after the render (task 0480h); Drag in the view holds no mouse, a press in another "
           "window ends a drag (kept) and Reset this part works after it (task 0600); rendered small (processor, draft): judge "
           "the crane taken apart, the trolley lifted off its boom", order=980)
def motion_exploded_views(ctx):
    import bpy
    import numpy as np
    from mathutils import Vector

    from ...blender import cameras, pick, render, xviews
    scene = ctx.fresh(CRANE_A)

    def places():
        _update()
        return {o.get("fr_uid"): np.array(o.matrix_world) for o in bpy.context.scene.objects
                if o.get("fr_kind") in ("part", "assembly") and o.get("fr_uid")}

    def off(a, b):
        return max(float(np.abs(a[k] - b[k]).max()) for k in a)

    cad = places()
    t = time.perf_counter()
    _check(bpy.ops.fresing.xv_explode() == {"FINISHED"}, "Explode did not run")
    ms = (time.perf_counter() - t) * 1000.0
    ctx.metric("explode_ms", ms, "ms")
    views = scene.fresing.exploded_views
    n = xviews.STATS.get("show_pieces", 0)
    _check(len(views) == 1 and views[0].kind == "LEVELS" and n >= 10,
           f"Explode made {len(views)} views ({views[0].kind if views else '-'}), {n} pieces moved")
    first = places()
    _check(off(first, cad) > 0.05, "Explode moved nothing")
    bpy.ops.fresing.xv_explode()
    _check(off(places(), first) < 1e-6, "Explode pressed again moved the parts further (it must start from CAD)")
    wheel, trolley = _ob(scene, "WHEEL"), _ob(scene, "TROLLEY.ASM")
    old = pick.row_id()                      # the user's own level (the row Pick: Part · Sub · 1 …) may be another
    try:
        pick.set_row("L1", create=True)
        pick.forget()
        xviews.clicked(scene, wheel)
    finally:
        pick.set_row(old, create=True)
    st = xviews.state()
    _check(st.current == trolley.get("fr_uid"), f"a click on a wheel picked {st.current!r}, not the trolley")
    at = xviews.current_offset(scene) + Vector((0.0, 0.0, 0.3))
    xviews.move_piece(scene, st.current, at)
    _update()
    moved = trolley.matrix_world.translation.copy()
    bpy.ops.fresing.xv_explode()
    _update()
    _check((trolley.matrix_world.translation - moved).length < 1e-5,
           "the trolley moved by hand did not stay where it was put after Explode")
    uid = trolley.get("fr_uid")
    views[0].spread = 2.0                    # task 0551b (0550 row 23): a hand move grows with Spread like the others
    bpy.ops.fresing.xv_explode()
    _check((xviews.plan(scene)[uid][0] - at * 2.0).length < 1e-5,
           "the trolley moved by hand did not move twice as far at Spread 2")
    views[0].spread = 1.0
    bpy.ops.fresing.xv_explode()
    st.shown = 0.0
    _check(off(places(), cad) < 1e-5, "Shown 0 % did not put every part back where the CAD file has it")
    jb = _boom_joint(scene)                  # task 0551b (review 0551 #1): a joint moved while the view is away
    from ...blender import joints
    joints.set_value(jb, math.radians(20.0))
    _update()
    at_joint = places()
    st.shown = 100.0
    shown = places()
    path = os.path.join(ctx.work, "PC check exploded views.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    _check(off(places(), shown) < 1e-5, "after a save the exploded view no longer showed")
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    _check(len(scene.fresing.exploded_views) == 1, "the exploded view is gone after opening the project again")
    _check(xviews.shown_now(scene), "a view shown at save did not show again when the project was opened")
    _check(off(places(), shown) < 1e-5, "opened again, the view does not show the same places (after the boom moved)")
    xviews.reset(scene)
    _check(off(places(), at_joint) < 1e-5, "the saved file holds exploded places (they must be worked out again)")
    xviews.show(scene, 1.0)
    _check(off(places(), shown) < 1e-5, "shown again, the view does not show the same places")
    from ...blender import xview_trails              # task 0480h: trail lines – real geometry only while a render runs
    scene.fresing.exploded_views[0].trail = True
    n_dash = xview_trails.begin(scene)
    _check(n_dash >= 3 and xview_trails.active(), "Trail lines made no lines for the moved pieces")
    xview_trails.end()
    _check(not xview_trails.leftovers(), "the trail lines were not taken away after the render")
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "PC check exploded")
    _small_output(scene.fresing, 640, 360)
    scene.fresing.use_gpu = False
    pic = os.path.join(ctx.work, "exploded_views.png")
    info = render.render_still(scene, scene.fresing, "draft", filepath=pic)
    ctx.picture(pic, "exploded_views", "Exploded view of the crane, the trolley lifted (processor, draft)",
                model_check=False)
    drag = _xv_drag_from_window(scene)
    return (f"{n} pieces in {ms:.0f} ms, the trolley's move kept, reopened the same; render {info['seconds']} s; "
            f"{drag}")


def _xv_drag_from_window(scene) -> str:
    """Task 0600: Drag in the view never holds the mouse – no BLOCKING / GRAB_CURSOR; and the rule of a press in another
    window while a drag runs, on the real trolley: the drag's own keys go to it, any other press ends it, kept, and the
    window's Reset this part works after it. (The PC check runs in the background, without windows: a drag stands in
    for the modal; the real-app test ui_test_xviews.py presses the button in the window.)"""
    import bpy
    from mathutils import Vector

    from ...blender import ops_xviews, xviews
    opts = set(bpy.types.FRESING_OT_xv_drag.bl_options)
    _check(not opts & {"BLOCKING", "GRAB_CURSOR", "GRAB_CURSOR_X", "GRAB_CURSOR_Y"},
           f"Drag in the view holds the mouse in its window ({sorted(opts)})")
    xviews.clicked(scene, _ob(scene, "WHEEL"))
    uid = _ob(scene, "TROLLEY.ASM").get("fr_uid")
    view = xviews.active_view(scene)

    class _Stand:                                # the drag's own end, without its modal: what is drawn is stored
        def keep(self, context):
            xviews.move_piece(scene, uid, Vector(xviews.current_offset(scene)) + Vector((0.0, 0.0, 0.1)))
            ops_xviews._DRAG["end"] = "keep"
            xviews._S["drag"] = None

        def back(self, context):
            ops_xviews._DRAG["end"] = "back"
            xviews._S["drag"] = None

    saved = dict(ops_xviews._DRAG)
    ops_xviews._DRAG.update(op=_Stand(), end=None, keys=[], out=False)
    try:
        _check(ops_xviews.press_elsewhere("X", "x") == "key" and ops_xviews.dragging(),
               "X pressed in the window did not go to the drag")
        _check(ops_xviews.press_elsewhere("LEFTMOUSE") == "keep" and not ops_xviews.dragging()
               and xviews._S["drag"] is None, "a press in the window did not end the drag")
        _check(xviews.row_of(view, uid) is not None, "the drag ended by a press in the window was not kept")
        ok = bpy.ops.fresing.xv_reset_part.poll() and bpy.ops.fresing.xv_reset_part() == {"FINISHED"}
        _check(ok and xviews.row_of(view, uid) is None, "after the drag, the window's Reset this part did not work")
    finally:
        ops_xviews._DRAG.clear()
        ops_xviews._DRAG.update(saved)
    return "the drag holds no mouse, a press in the window ends it (kept), Reset this part works"


@line("motion.realistic", "Exploded views: realistic take-apart (each piece its own way out, in order)", "0.2.402",
      what="Fresing > Exploded views…'s kind Realistic take-apart on the spindle unit: Explode works out each piece's "
           "own free way and the order (the bolts and the nut first, head first along their axes, turning out along "
           "their thread – task 0480j –, the housing stays), "
           "each piece leaves in its own part of the Shown slider, Keep in place on the cover leaves what it holds in "
           "with no way out (said in words), Leaves together with makes the nut leave with the pulley, saved and opened "
           "again the same places; the test mill's take-apart worked out by 2 helper programs gives the same answer as "
           "without them; rendered small (processor, draft): judge the spindle taken apart along its axis", order=1010)
def motion_realistic(ctx):
    import bpy
    import numpy as np

    from ...blender import cameras, freeways, render, xviews
    from ...core import freeways_pool
    scene = ctx.fresh(SEQUENCE)

    def places():
        _update()
        return {o.get("fr_uid"): np.array(o.matrix_world) for o in bpy.context.scene.objects
                if o.get("fr_kind") in ("part", "assembly") and o.get("fr_uid")}

    def off(a, b, keys=None):
        return max(float(np.abs(a[k] - b[k]).max()) for k in (keys or a))

    def realistic(sc, target):
        _check(bpy.ops.fresing.xv_new() == {"FINISHED"}, "a new exploded view could not be made")
        v = sc.fresing.exploded_views[sc.fresing.exploded_views_index]
        v.target, v.kind = target, "REALISTIC"
        return v

    cad = places()
    unit = _ob(scene, "SPINDLE.UNIT")
    v = realistic(scene, unit.get("fr_uid"))
    t = time.perf_counter()
    _check(bpy.ops.fresing.xv_explode() == {"FINISHED"}, "Explode did not run")
    ms = (time.perf_counter() - t) * 1000.0
    ctx.metric("work out + explode", ms, "ms")
    st = dict(freeways.STATS)
    _check(st.get("pieces") == 12 and st.get("out") == 11 and st.get("stays") == 0,
           f"the spindle unit: {st.get('pieces')} pieces, {st.get('out')} with a way out, {st.get('stays')} stay "
           "(expected 12, 11 and 0)")
    res = freeways.result(scene, v)
    meta = freeways._C["meta"]
    by = {}
    for a in res.answers:
        by.setdefault(meta.names[a.uid], []).append(a)
    bolts = [a for k, al in by.items() if k.startswith("ISO 4762") for a in al]
    _check(len(bolts) == 4 and all(a.round == 0 and "head first" in a.text for a in bolts),
           "the 4 cap screws do not leave first, head first along their axes")
    _check(by["HOUSING"][0].status == "base", "the housing does not stay")
    pul = _ob(scene, "PULLEY")
    _check(0 < by["PULLEY"][0].round < by["SHAFT"][0].round, "the pulley does not leave before the shaft")
    full = places()
    xv = xviews.state()
    xv.shown = bolts[0].window[1] * 100.0
    now = places()
    bolt = meta.members[bolts[0].uid][0]
    _check(off(now, full, [bolt]) < 1e-5 and off(now, cad, [pul.get("fr_uid")]) < 1e-6,
           "at the end of the screws' part of the slider the screws are not out, or the pulley has moved already")
    # task 0480j: the screws turn out along their thread – 53 % into their part of the slider a bolt has made 53 % of
    # its 8 turns (M8: pitch 1.25 mm, 30 mm threaded = 24 turns, capped at 8), about its own axis, head first
    from ...core import unscrew
    w0, w1 = bolts[0].window
    xv.shown = (w0 + 0.53 * (w1 - w0)) * 100.0
    now = places()
    sp = xviews._S["spins"].get(bolt)
    _check(sp is not None and sp[2].turns == unscrew.CAP and abs(sp[2].pitch - 0.00125) < 1e-9,
           "a cap screw M8x30 does not unscrew (8 turns of 1.25 mm)")
    r = now[bolt][:3, :3] @ cad[bolt][:3, :3].T
    got = math.degrees(math.acos(max(-1.0, min(1.0, (float(np.trace(r)) - 1.0) / 2.0))))
    want = math.degrees(unscrew.angle(sp[2], 0.53)) % 360.0
    want = min(want, 360.0 - want)
    _check(abs(got - want) < 0.5, f"halfway out a cap screw has turned {got:.1f}°, expected {want:.1f}°")
    turned = len(xviews._S["spins"])
    _check(turned == 5, f"{turned} screws and nuts turn out (expected the 4 cap screws and the lock nut)")
    xv.shown = 100.0
    xv.shown = 100.0
    # Keep in place on the cover: what it holds in stays, and says why
    cov = _ob(scene, "COVER")
    xv.current = cov.get("fr_uid")
    _check(bpy.ops.fresing.xv_keep() == {"FINISHED"}, "Keep in place did not run")
    xviews.explode(scene, v)
    stays = [a for a in freeways.result(scene, v).answers if a.status == "stays"]
    _check(off(places(), cad, [cov.get("fr_uid")]) < 1e-6, "the cover kept in place moved")
    _check(stays and all(a.blocked_by for a in stays), "with the cover kept in place nothing stays behind it")
    a, name, blockers = freeways.answer_of(scene, v, meta.members[stays[0].uid][0])
    said = freeways.words(a, name, blockers)
    _check("no way out" in said, f"a piece that cannot leave says {said!r}")
    bpy.ops.fresing.xv_keep()
    # Leaves together with: the nut with the pulley
    nut = _ob(scene, "SKF KM 5 Locknut M25x1.5")
    freeways.set_together(scene, v, nut.get("fr_uid"), pul.get("fr_uid"))
    xviews.explode(scene, v)
    _check(xviews.window_of(scene, nut.get("fr_uid")) == xviews.window_of(scene, pul.get("fr_uid"))
           and freeways.STATS.get("pieces") == 11, "the nut does not leave together with the pulley")
    shown = places()
    path = os.path.join(ctx.work, "PC check realistic take-apart.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    _check([x.kind for x in scene.fresing.exploded_views] == ["REALISTIC"], "the view's kind is not kept")
    _check(xviews.shown_now(scene) and off(places(), shown) < 1e-5,   # task 0551b: shown at save = shown at load
           "opened again, the take-apart shown at save does not show the same places")
    xviews.reset(scene)
    _check(off(places(), cad) < 1e-5, "the saved file holds exploded places (they must be worked out again)")
    xviews.explode(scene, scene.fresing.exploded_views[0])
    _check(off(places(), shown) < 1e-5, "opened again, the take-apart does not give the same places")
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "PC check realistic")
    _small_output(scene.fresing, 640, 360)
    scene.fresing.use_gpu = False
    pic = os.path.join(ctx.work, "realistic_take_apart.png")
    info = render.render_still(scene, scene.fresing, "draft", filepath=pic)
    ctx.picture(pic, "realistic_take_apart", "The spindle unit taken apart along its axis (processor, draft)",
                model_check=False)
    # the helpers: the test mill worked out by 2 helper programs = without them
    scene = ctx.fresh(MILL)
    v = realistic(scene, "")
    alone = freeways.result(scene, v)
    want = {a.uid: (a.status, a.round, a.text, round(a.distance, 7)) for a in alone.answers}
    keep = (freeways_pool.MIN_PIECES, freeways_pool.WAIT)
    freeways_pool.MIN_PIECES, freeways_pool.WAIT = 1, True
    try:
        freeways.forget()
        t = time.perf_counter()
        gen = freeways.steps(scene, v, helpers=2)
        while True:
            try:
                next(gen)
            except StopIteration as e:
                res = e.value
                break
        ctx.metric("mill with 2 helpers", time.perf_counter() - t, "s")
    finally:
        freeways_pool.MIN_PIECES, freeways_pool.WAIT = keep
    errs = res.stats.get("pool_errors") or []
    _check(res.stats.get("by_helpers", 0) >= 1, "the helper programs did no work" + (f": {errs[0]}" if errs else ""))
    got = {a.uid: (a.status, a.round, a.text, round(a.distance, 7)) for a in res.answers}
    _check(got == want, f"with helpers {sum(got[k] != want.get(k) for k in got)} pieces got another answer")
    c = res.counts()
    return (f"spindle 12 pieces in {ms:.0f} ms, reopened the same; mill {c['out']} out, {c['stays']} stay, "
            f"{res.stats.get('helpers', 0)} helpers; render {info['seconds']} s")


@line("motion.apart_on_the_way", "Take-apart: joints stand still, nothing goes through anything on the way", "0.2.735",
      what="A scissor lift on its mechanism (test model), a Realistic take-apart played 0 -> 100 % and back: no joint moves "
           "while the view plays, every piece comes home, Build names no pair; a pin pushed sideways through its bracket is "
           "named with the frame by Build and in the window; Starts with: the app fills in the base, another piece picked "
           "is the one that stays", order=1015)
def motion_apart_on_the_way(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, freeways, joints, linkages, xview_touch, xviews
    scene = ctx.fresh(LINKAGES)
    arms = [_ob(scene, f"LIFT.ARM.{s}.{i}") for i in (1, 2, 3) for s in ("IN", "OUT")]
    linkages.create(scene, "SCISSOR", [[a] for a in arms] + [[_ob(scene, "LIFT.PLATFORM.ASM")]],
                    base=_ob(scene, "LIFT.BASE.ASM"), name="Scissor lift")
    _update()

    def places():
        _update()
        return {o.get("fr_uid"): np.array(o.matrix_world) for o in scene.objects if o.get("fr_kind") == "part"}

    def off(a, b):
        return max(float(np.abs(a[k] - b[k]).max()) for k in a)

    cad = places()
    _check(bpy.ops.fresing.xv_new() == {"FINISHED"}, "a new exploded view could not be made")
    v = xviews.active_view(scene)
    v.target, v.kind = _ob(scene, "LIFT.ASM").get("fr_uid"), "REALISTIC"
    freeways.result(scene, v)
    _check(freeways.start_text(scene, v) == "Starts with: LIFT.BASE", freeways.start_text(scene, v))
    a = scene.fresing.animations.add()
    a.name, a.tail = "Take apart", 0.0
    for start, frm, to in ((0.0, 0.0, 100.0), (2.0, 100.0, 0.0)):
        b = a.blocks.add()
        b.kind, b.xview, b.start, b.duration, b.xview_from, b.xview_to = "XVIEW", v.name, start, 2.0, frm, to
    t = time.perf_counter()
    res = animation.bake(scene, a)
    ctx.metric("build_ms", (time.perf_counter() - t) * 1000.0, "ms")
    _check(not res["warnings"], "Build warns: " + "; ".join(res["warnings"]))
    rest = None
    for f in np.linspace(scene.frame_start, scene.frame_end, 9).round().astype(int):
        scene.frame_set(int(f))
        now = [round(joints.get_value(j), 5) for j in scene.fresing.joints]
        rest = rest or now
        _check(now == rest, f"a joint moves while the view plays (frame {f})")
    _check(off(places(), cad) < 1e-4, "together again a piece is not in its place")
    # a pin pushed sideways: named, with the frame and in the window
    pin = xviews.uid_of(_ob(scene, "LIFT.PLATFORM.PIN"))
    r = xviews.row_of(v, pin, make=True)
    r.offset, r.spread_at = (0.5, 0.0, 0.0), v.spread
    said = [w for w in animation.bake(scene, a)["warnings"] if "through each other" in w]
    _check(said and "LIFT.PLATFORM.PIN" in said[0] and "at frame" in said[0], f"Build does not name the pin: {said}")
    animation.clear_keys(scene)
    xview_touch.of_view(scene, v)
    line_now, _icon = freeways.touch_line(scene, v)
    _check("LIFT.PLATFORM.PIN" in line_now, f"the window says '{line_now}'")
    # another piece to start with
    arm = _ob(scene, "LIFT.ARM.IN")
    _check(bpy.ops.fresing.xv_start(pick=xviews.uid_of(arm)) == {"FINISHED"}, "Starts with did not take the arm")
    freeways.result(scene, v)
    _check(freeways.start_text(scene, v) == "Starts with: LIFT.ARM.IN", freeways.start_text(scene, v))
    return "no joint moves, every piece home, the pushed pin named with its frame, Starts with picks the base"


@line("motion.fade", "Fade to X-ray and a trail line", "0.2.59",
      what="The crane's cover fades to X-ray while the boom turns up and the trolley runs out; a line draws the "
           "trolley's path. A frame half way is rendered small (processor, draft), and its time compared with the "
           "same frame without the fade", order=1100)
def motion_fade(ctx):
    import bpy
    from mathutils import Vector

    from ...blender import animation, joints, render, tour
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    tour._boom_joint(scene)
    trolley = _ob(scene, "TROLLEY.ASM")
    joints.create(scene, "SLIDE", [trolley], trolley.matrix_world.translation.copy(), Vector((1, 0, 0)),
                  base=_ob(scene, "BOOM.ASM"), name="Trolley")
    a = s.animations.add()
    a.name, a.tail, a.fps = tour.FADE_ANIM, 0.0, "25"
    tour.fade_and_trail(scene, a)
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build with trail line", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour._check_fade(scene)
    _small_output(s)
    s.use_gpu = False
    mid = 1 + round(1.25 * 25)                     # half way through the fade
    times = {}
    for key, fading in (("plain", False), ("fade", True)):
        if not fading:
            a.blocks[2].enabled = False
            animation.bake(scene, a)
        else:
            a.blocks[2].enabled = True
            animation.bake(scene, a)
        scene.frame_set(mid)
        path = os.path.join(ctx.work, f"fade_{key}.png")
        t1 = time.time()
        render.render_still(scene, s, "draft", filepath=path)
        times[key] = time.time() - t1
    ctx.picture(path, "fade", "Cover half way to X-ray, the trolley's trail (processor, draft)")
    epath = os.path.join(ctx.work, "fade_eevee.png")
    render.render_still(scene, s, "eevee", filepath=epath)            # the same frame in EEVEE
    ctx.picture(epath, "fade_eevee", "Cover half way to X-ray (EEVEE)")
    ctx.metric("render fading frame", times["fade"], "s")
    ratio = times["fade"] / max(times["plain"], 1e-3)
    bpy.context.view_layer.update()
    return f"{note}; fading frame {times['fade']:.1f} s vs {times['plain']:.1f} s without ({ratio:.2f}x)"


@line("motion.hover", "Hover highlight when picking", "0.2.63",
      what="20 spots on the test crane (holes, shafts, flat faces) worked out as the mouse would: the face that lights "
           "up is the CAD face the click then uses, with the same axis; the time per mouse move", order=1110)
def motion_hover(ctx):
    import statistics

    import bpy
    from mathutils import Vector

    from ...blender import build, faces, hover, joints
    scene = ctx.fresh(CRANE_A)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    parts = sorted((o for o in scene.objects if o.get(build.PROP_KIND) == "part"), key=lambda o: o.name)
    spots, times, kinds = 0, [], set()
    for ob in parts * 3:
        if spots >= 20:
            break
        me = ob.data
        starts = faces.face_starts(me)
        face = (spots * 7 + len(ob.name)) % (len(starts) - 1)
        poly = me.polygons[int(starts[face])]
        mw = ob.matrix_world
        at = mw @ poly.center
        n = (mw.to_3x3().inverted().transposed() @ poly.normal).normalized()
        origin, direction = at + n * 0.0005, -n
        part, index, loc, normal = hover.cast(scene, dg, origin, direction)
        if part is not ob or index != poly.index:
            continue                               # another part lies in front of this spot
        t0 = time.perf_counter()
        h = hover.look(scene, dg, origin, direction)
        times.append((time.perf_counter() - t0) * 1000.0)
        o, d, _desc = joints.axis_from_hit(part, index, loc, normal)
        _check(h.part == ob.name and h.face == face,
               f"{ob.name}: the highlight shows face {h.face} of '{h.part}', the click uses face {face}")
        _check((h.origin - o).length < 1e-9 and (h.direction - d).length < 1e-9,
               f"{ob.name}: the highlighted axis is not the axis the click gives")
        kinds.add(h.kind)
        spots += 1
    _check(spots >= 20, f"only {spots} spots on the crane could be reached")
    _check("flat" in kinds and kinds & {"hole", "shaft"}, f"not every kind of face was tried: {sorted(kinds)}")
    h = hover.look(scene, dg, Vector((0, 0, 50)), Vector((0, 0, 1)))
    _check(not h.part, "empty space lit up as a part")
    # the point pickers (task 0089): same part and face as the click, a dot where it lands
    pts = 0
    for ob in parts[:12]:
        starts = faces.face_starts(ob.data)
        poly = ob.data.polygons[int(starts[0])]
        n = (ob.matrix_world.to_3x3().inverted().transposed() @ poly.normal).normalized()
        origin, direction = ob.matrix_world @ poly.center + n * 0.0005, -n
        part, index, loc, _nrm = hover.cast(scene, dg, origin, direction)
        if part is not ob or index != poly.index:
            continue
        hp = hover.look_point(scene, dg, origin, direction, lambda o, name, *_a: f"Spot on {name}")
        _check(hp.part == ob.name and hp.face == faces.face_of_polygon(ob.data, index) and hp.point is not None
               and (hp.point - loc).length < 1e-9 and hp.text.startswith("Spot on "),
               f"{ob.name}: the point highlight is not where the click lands")
        pts += 1
    _check(pts >= 3, f"only {pts} point spots could be reached")
    ctx.metric("time per mouse move (median)", round(statistics.median(times), 2), "ms")
    ctx.metric("time per mouse move (slowest)", round(max(times), 2), "ms")
    return f"{spots} spots right ({', '.join(sorted(kinds))}); {statistics.median(times):.2f} ms per mouse move"


@line("motion.lead_bars", "Lead motions: bars on the slider", "0.2.478",
      what="A lead motion made of two lead motions (Boom up 6 s, Trolley out 4 s): One after another at each one's own "
           "pace gives 0–60 % and 60–100 %, the slider at 30 % has the boom half way up; a bar dragged in the strip "
           "moves the model, the warning line names two bars that move one joint and Put it after clears it; Make the "
           "way back runs it backwards (task 0572c)", order=925)
def lead_bars(ctx):
    import bpy

    from ...blender import joints, lead_motions, lead_strip, ops_lead_strip
    from ...blender.lessons import crane
    from ...core import lead_motions as core
    from ...core import lead_strip as S
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    _boom_joint(scene)
    crane._trolley(scene)
    _update()
    lead_motions.add(scene, "Boom up", [core.Row("Boom", 0.0, math.radians(30))], seconds=6.0)
    lead_motions.add(scene, "Trolley out", [core.Row("Trolley", 0.0, 1.5, easing="LINEAR")], seconds=4.0)
    lm = lead_motions.add(scene, "Set up")
    for child in ("Boom up", "Trolley out"):
        lead_motions.add_child_row(scene, lm, child)
    s.lead_index = list(s.lead_motions).index(lm)
    s.lead_overlap = 0.0
    _check(bpy.ops.fresing.lead_bars(do="SEQ", pace=True) == {"FINISHED"}, "One after another failed")
    wins = [(round(r.start, 1), round(r.end, 1)) for r in lm.rows]
    _check(wins == [(0.0, 60.0), (60.0, 100.0)], f"at each one's own pace the bars are {wins}, not 0–60 / 60–100 %")
    lm.position = 30.0
    want = core.values(lead_motions.to_core(lm), 30.0, lead_motions.lib_of(scene))
    err = max(abs(joints.get_value(joints.find(scene, n)) - v) for n, v in want.items())
    _check(err < 1e-5, f"at 30 % the joints are {err:.6f} off what the bars give")
    # a drag of the second bar's start back to 50 % (as the mouse does in the strip); the model follows
    lay = S.layout(lead_strip.bars_of(scene, lm), 700, 230, 1.0, [])
    p = lay.placed[1]
    times = []
    d = ops_lead_strip.Drag(scene, lm, lay, p.x0, S.START, 1)
    d.start()
    for k in range(1, 21):
        t0 = time.perf_counter()
        d.move(p.x0 - k * 10 * lay.px_per_pct() / 20)
        times.append((time.perf_counter() - t0) * 1000.0)
    _check(abs(lm.rows[1].start - 50.0) < 0.6 and abs(lm.rows[1].end - 100.0) < 1e-6,
           f"the dragged bar is {lm.rows[1].start:.1f}–{lm.rows[1].end:.1f} %, not 50–100 %")
    # a joint row beside the children that moves the boom too: the warning line names both, Put it after clears it
    with lead_motions.quiet():
        r = lm.rows.add()
        r.joint = "Boom"
        r["v0"], r["v1"] = math.radians(30), math.radians(10)
        r.start, r.end = 40.0, 100.0
    lead_motions.row_changed(r)
    from ...blender import ui_lead_motions
    text, red, _tip, after = ui_lead_motions.warning_line(scene, lm)
    _check(red and "both move Boom" in text and after, f"no warning for two bars that move the boom at once: {text!r}")
    _check(bpy.ops.fresing.lead_bars(do="AFTER", i=after[0], j=after[1]) == {"FINISHED"}, "Put it after failed")
    text, red, _tip, after = ui_lead_motions.warning_line(scene, lm)
    _check(not red and not after, f"Put it after left a warning: {text!r}")
    # Make the way back: at its 0 % the joints are where Set up leaves them at 100 %
    lm.position = 100.0
    at_end = {n: joints.get_value(joints.find(scene, n)) for n in ("Boom", "Trolley")}
    lm.position = 0.0
    _check(bpy.ops.fresing.lead_way_back() == {"FINISHED"}, "Make the way back failed")
    back = [m for m in s.lead_motions if m.name not in ("Boom up", "Trolley out", "Set up")]
    _check(len(back) == 1, f"Make the way back made {len(back)} lead motions")
    back = back[0]
    lead_motions.apply(scene, back, 0.0)
    off = max(abs(joints.get_value(joints.find(scene, n)) - v) for n, v in at_end.items())
    _check(off < 1e-5, f"the way back does not start where '{lm.name}' ends ({off:.6f} off)")
    ctx.metric("a bar drag step (slowest)", round(max(times), 2), "ms")
    return f"bars 0–60 / 60–100 %; a drag step {max(times):.2f} ms; the way back starts where it ends"


@line("motion.there_and_back", "And back again: a film's way back in one click", "0.2.649",
      what="Three lead motions out on the enclosed test mill, one click for the way back: the last one out is the first "
           "one back, nothing jumps, the built film ends where it began, a second click adds nothing", order=924)
def there_and_back(ctx):
    import bpy

    from ...blender import animation
    from ...blender.tour_sets import film_shots as F
    scene = ctx.fresh(os.path.join(DATA, "test_mill_cabinet.step"))
    F.set_up(scene)
    a = scene.fresing.animations[F.FILM_ANIM]
    _check(bpy.ops.fresing.lead_and_back() == {"FINISHED"} and len(a.blocks) == 6, "And back again did not add 3 steps")
    _check(bpy.ops.fresing.lead_and_back() == {"CANCELLED"} and len(a.blocks) == 6, "a second click added more steps")
    animation.bake(scene, a)
    return F._check_back(scene)


@line("motion.review", "Review: the motions checked one by one", "0.2.631",
      what="The crane's motions in the review's order; the Boom's card opened, its test move run (the model exactly back), "
           "another highest angle tried and put back, every motion checked, the Boom marked – and the mark falls off "
           "with its reason when a limit changes", order=925)
def review(ctx):
    import tempfile
    import time

    import bpy

    from ...blender import joints
    from ...blender import review_marks as M
    from ...blender import review_try as RT
    from ...blender.lessons import crane
    scene = ctx.fresh(CRANE_A)
    _boom_joint(scene)
    crane._trolley(scene)
    j = joints.find(scene, "Boom")
    j.use_limits, j.rot_min, j.rot_max = True, 0.0, math.radians(35)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "review.blend"))   # the marks lie beside the project
        scene = bpy.context.scene
        _update()
        t0 = time.perf_counter()
        M.refresh(scene)
        ctx.metric("list", (time.perf_counter() - t0) * 1000.0, "ms")
        _check(not M.S["no_store"], f"the marks cannot be kept: {M.S['no_store']}")
        names = [r["name"] for r in M.S["rows"]]
        _check(names[:1] == ["Boom"] and "Trolley" in names, f"the list is {names}, not Boom, then what rides on it")
        key = M.S["rows"][0]["key"]
        _check(bpy.ops.fresing.review_go("EXEC_DEFAULT", key=key) == {"FINISHED"}, "the card did not open")
        was = [round(x, 6) for o in scene.objects for r in o.matrix_world for x in r]
        _check(bpy.ops.fresing.review_move("EXEC_DEFAULT") == {"FINISHED"}, f"Test move: {M.S['said']}")
        _update()
        _check(was == [round(x, 6) for o in scene.objects for r in o.matrix_world for x in r],
               "the model is not back exactly after the test move")
        field = next(f["id"] for f in M.S["card"]["fields"] if f["field"] == "rot_max")
        _check(bpy.ops.fresing.review_card_try("EXEC_DEFAULT", field=field, text="30") == {"FINISHED"}
               and abs(joints.find(scene, "Boom").rot_max - math.radians(30)) < 1e-6, f"the try: {M.S['said']}")
        _check(bpy.ops.fresing.review_card_end("EXEC_DEFAULT", keep=False) == {"FINISHED"} and RT.STAMP not in scene
               and abs(joints.find(scene, "Boom").rot_max - math.radians(35)) < 1e-6, "Reset did not put 35° back")
        t0 = time.perf_counter()
        _check(bpy.ops.fresing.review_check("EXEC_DEFAULT") == {"FINISHED"}, f"Check all motions: {M.S['said']}")
        ctx.metric("check all", time.perf_counter() - t0, "s")
        _check(bpy.ops.fresing.review_mark("EXEC_DEFAULT") == {"FINISHED"} and M.find(key)["mark"] == "stands",
               f"Checked – next: {M.S['said']}")
        joints.find(scene, "Boom").rot_max = math.radians(20)
        M.refresh(scene)
        row = M.find(key)
        _check(row["mark"] == "fell" and "limits changed" in row["why"],
               f"another limit, but the mark is '{row['mark']}': {row['why']}")
        M.close()
        n = len(M.S["rows"])
        bpy.ops.wm.read_homefile(use_empty=True)           # nothing of the folder stays open
    return f"{n} motions; test move back exactly; a try put back; the mark fell off: its limits changed"


@line("motion.proposals", "Review: proposed changes accepted and skipped", "0.2.636",
      what="A helper's three proposed changes on the crane: each waits on its card with the value that stands now, one is "
           "accepted (read back from the project, its record in the change list), one skipped, and a joint on a part "
           "that a cylinder moves already is refused in words", order=927)
def proposals(ctx):
    import tempfile
    import time

    import bpy

    from ...blender import helper, joints
    from ...blender import review_proposals as P
    from ...blender import review_things as R
    from ...blender.lessons import crane
    from ...core import helper_tools as H
    scene = ctx.fresh(CRANE_A)
    _boom_joint(scene)
    crane._trolley(scene)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "proposals.blend"))
        scene = bpy.context.scene
        _update()
        cover = helper.objects(scene, "COVER")[0]
        run = P.example(scene)
        hide, label, limit = P.waiting(run)
        _check(not cover.hide_render, "the cover is hidden before Accept")
        _check(bpy.ops.fresing.proposal_accept("EXEC_DEFAULT", card=hide["id"]) == {"FINISHED"}, P.S["said"])
        _check(cover.hide_render and hide["state"] == P.DONE, "Accept did not hide the cover")
        _check(bpy.ops.fresing.proposal_skip("EXEC_DEFAULT", card=label["id"]) == {"FINISHED"}
               and not len(scene.fresing.callouts), "Skip wrote the label")
        _check(bpy.ops.fresing.proposal_accept("EXEC_DEFAULT", card=limit["id"]) == {"FINISHED"}, P.S["said"])
        _check(abs(joints.find(scene, "Trolley").slide_max - 1.5) < 1e-6, "the trolley's stop is not 1500 mm")
        states = [ln["state"] for ln in R.store(scene, make=False).lines() if ln["e"] == "record.set"]
        _check(states == ["applied", "skipped", "applied"], f"the change list says {states}")
        run = H.Run("the boom to 20 degrees, and the cylinder turned", helper="rules")
        t0 = time.perf_counter()
        card = P.Sink(scene).propose(run, [H.proposal("'Boom': highest 20°", "Boom", "rot_max", math.radians(20), "asked")])
        ctx.metric("a card tried on the model and checked", (time.perf_counter() - t0) * 1000.0, "ms")
        _check(P.S["cards"][card]["checks"], "the card of a limit says nothing about it")
        out = helper.call(helper.session(scene, run), "add_joint",
                          {"name": "Barrel", "kind": "ROTATE", "parts": ["HYDRAULIC CYLINDER.BARREL"],
                           "axis": "pin:PEDESTAL.LUFF.PIN", "plus": "up"})
        _check("part of cylinder" in out.get("refused", ""), f"the cylinder moves its barrel, but the answer is {out}")
        bpy.ops.wm.read_homefile(use_empty=True)           # nothing of the folder stays open
    return "accepted, skipped, read back; a joint on a cylinder's barrel is refused in words"


@line("motion.vehicle_road", "Vehicles on the terrain: along a road over a speed bump, over potholes, through ruts and a ford", "0.2.753",
      what="The test site: a street with a speed bump and potholes, a gravel yard full of potholes, a muddy track with ruts through "
           "water. The test car takes the street – in its lane, left at the crossing – and the yard, the test truck the track. Rays "
           "from above measure every wheel against the ground as it is drawn; the street is moved and the path must follow; "
           "rendered small (processor, draft): judge the wheels in the potholes", order=717)
def motion_vehicle_road(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, build, drive, drive_road, maker_roads, render
    from ...blender.tour_sets import vehicle_road as T
    from ...blender.tour_sets.vehicle_ride import side_camera
    notes = []
    for key, stands in (("car", (30.0, 10.0)), ("truck", (-44.0, 34.0))):
        scene = ctx.fresh(os.path.join(DATA, f"test_{key}.step"))
        s = scene.fresing
        t0 = time.time()
        T.site(scene)
        if key == "car":
            ctx.metric("vehicle site: ground, roads, yard, ford, marks", time.time() - t0, "s")
        t = drive_road.terrain(scene)
        root = build.model_roots(scene)[0]
        root.location = (*stands, float(t.height(*(np.array([v]) for v in stands))[0]) + 0.1)
        bpy.context.view_layer.update()
        made = T.set_up(scene, *((root, None) if key == "car" else (None, root)))
        for name, a in made.items():
            t0 = time.time()
            info = animation.bake(scene, a)
            said = [w for w in info["warnings"] if "bends slow it" not in w]
            ctx.metric(f"vehicle on the {name}: Build", time.time() - t0, "s")
            _check(not said, "Build says: " + "; ".join(said[:2]))
            if name == "track":
                _check(any("goes through water up to" in w for w in info["notes"]), "Build does not say how deep the water is")
                notes.append(T.check_ford(scene))
            notes.append(f"{name}: " + T.check(scene, f"Test {key}", 0.02))
            if name == "yard":
                scene.frame_set(75)
                side_camera(_Scene(scene), "PC check yard", *T.VIEWS["yard"], 30.0)
                _small_output(s)
                s.use_gpu = False
                path = os.path.join(ctx.work, "vehicle_road.png")
                render.render_still(scene, s, "draft", filepath=path)
                ctx.picture(path, "vehicle_road", "The test car on a yard with potholes (processor, draft)")
            animation.clear_keys(scene)
        if key == "car":
            item = drive.items(scene)[0]
            a = np.array(drive.read(item).pieces[0].points[0], float)
            maker_roads.drag_point(scene, maker_roads.roads(scene)[0].id, 0, (-58.0, -26.0))
            b = np.array(drive.read(item).pieces[0].points[0], float)
            _check(b[1] - a[1] > 1.0, "the path did not move along with the road")
            notes.append(f"the road moved, the path went {b[1] - a[1]:.1f} m along")


@line("motion.vehicle_drive", "A car drives a figure of eight: its wheels steer and roll without slipping", "0.2.682",
      what="The test car is set up on its wheels and drives along a painted eight. Every wheel is followed picture by picture: its "
           "rim must go exactly as far as its middle, its front wheels must steer both ways, Stop puts everything back; rendered "
           "small (processor, draft): judge the turned front wheels", order=717)
def motion_vehicle_drive(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, build, render, vehicle_drive
    from ...blender.tour_sets import vehicle_drive as T
    from ...blender.tour_sets.vehicle_ride import side_camera
    scene = ctx.fresh(os.path.join(DATA, "test_car.step"))
    s = scene.fresing
    T.yard(scene, ("car",))
    a = T.set_up(scene, build.model_roots(scene)[0], None)["car"]
    bpy.context.view_layer.update()
    home = {o.name: np.array(o.matrix_world) for o in scene.objects}
    t0 = time.time()
    said = animation.bake(scene, a)["warnings"]
    ctx.metric("figure of eight: Build", time.time() - t0, "s")
    ctx.metric("figure of eight: of which the wheels", vehicle_drive.STATS["seconds"] * 1000.0, "ms")
    _check(not said, "Build says: " + "; ".join(said[:2]))
    note = "Test car: " + T.check_drive(scene, "Test car")
    scene.frame_set(150)
    at = s.vehicle_rigs[0].top.matrix_world.translation
    side_camera(_Scene(scene), "PC check drive", (at.x + 5.0, at.y - 5.0, 2.2), (at.x, at.y, 0.5), 40.0)
    _small_output(s)
    s.use_gpu = False
    path = os.path.join(ctx.work, "vehicle_drive.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "vehicle_drive", "The test car in a bend (processor, draft)")
    animation.clear_keys(scene)
    bpy.context.view_layer.update()
    off = max(float(np.abs(np.array(scene.objects[n].matrix_world) - m).max()) for n, m in home.items())
    _check(off < 1e-5, f"Stop leaves something {off * 1000:.2f} mm off")
    return note


@line("motion.trailers", "Trailers: a long one round a corner stiff and steered, one backed to a dock, one fetched", "0.2.697",
      what="Two trucks take the same corner with the same pole trailer, one held straight, one that steers: the strip on the ground must be narrower "
           "for the one that steers and red for the other, which meets a post. A semi-trailer is backed to a dock and must stand square before it. A "
           "truck fetches a trailer that stands on its legs. King pins must stay on their plates, Stop puts everything back; rendered small "
           "(processor, draft): judge the trailer before the dock and the hoses behind the cab", order=719)
def motion_trailers(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, render, workspaces
    from ...blender.tour_sets import trailers as T
    from ...blender.tour_sets.vehicle_ride import side_camera
    notes = []
    for key, make, check in (("corner", T.corner, T.check_corner), ("fetch", T.fetches, T.check_fetch), ("dock", T.dock, T.check_dock)):
        bpy.ops.wm.read_homefile(use_empty=True)
        workspaces.use_all(bpy.context.scene)
        scene = bpy.context.scene
        s = scene.fresing
        T.yard(scene)
        t0 = time.time()
        a = make(scene)
        ctx.metric(f"trailers, {key}: set up", time.time() - t0, "s")
        bpy.context.view_layer.update()
        home = {o.name: np.array(o.matrix_world) for o in scene.objects if not o.hide_viewport}
        t0 = time.time()
        animation.bake(scene, a)
        ctx.metric(f"trailers, {key}: Build", time.time() - t0, "s")
        notes.append(check(scene))
        if key == "dock":
            scene.frame_set(int(scene.frame_end * 0.55))
            x, y = T.DOCK_AT
            side_camera(_Scene(scene), "PC check dock", (x + 34.0, y - 22.0, 12.0), (x + 17.0, y + 3.0, 1.5), 28.0)
            _small_output(s)
            s.use_gpu = False
            path = os.path.join(ctx.work, "trailers.png")
            render.render_still(scene, s, "draft", filepath=path)
            ctx.picture(path, "trailers", "A semi-trailer backed to a dock (processor, draft)")
        animation.clear_keys(scene)
        bpy.context.view_layer.update()
        off = max(float(np.abs(np.array(scene.objects[n].matrix_world) - m).max()) for n, m in home.items())
        _check(off < 1e-5, f"Stop leaves something {off * 1000:.2f} mm off ({key})")
    return "; ".join(notes)


@line("motion.truck_crane", "Truck cranes: a small one sets a machine down, a large one unloads pallets over a wall", "next",
      what="A small truck's crane puts its legs down, unfolds, fetches the slings of a pump set, lifts it off the bed and sets it on a slab; a large one "
           "takes three pallets over a wall. Every thing must end where it was sent, hang in the hook on the way and pass over the wall; a place too far "
           "away is refused with a sentence; Stop puts everything back; rendered small (processor, draft): judge the crane with the pallet over the wall",
      order=719)
def motion_truck_crane(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, ops_loader_crane as O, render, workspaces
    from ...blender.tour_sets import trailers, truck_crane as T
    from ...blender.tour_sets.vehicle_ride import side_camera
    notes = []
    for key, make, name in (("small", T.small, T.SMALL), ("large", T.large, T.LARGE)):
        bpy.ops.wm.read_homefile(use_empty=True)
        workspaces.use_all(bpy.context.scene)
        scene = bpy.context.scene
        s = scene.fresing
        trailers.yard(scene)
        t0 = time.time()
        a = make(scene)
        ctx.metric(f"truck crane, {key}: set up", time.time() - t0, "s")
        bpy.context.view_layer.update()
        n = len(a.blocks)
        ob = scene.objects[next(b.crane_thing for b in a.blocks if b.crane_job == "LIFT")]
        root = scene.objects[a.blocks[0].crane_truck]
        far = O.lift(scene, root, ob, (root.matrix_world.translation.x, root.matrix_world.translation.y + 40.0, 0.0))[2]
        _check("Too far" in far and len(a.blocks) == n, f"a place 40 m away: '{far}', {len(a.blocks)} steps")
        home = {o.name: np.array(o.matrix_world) for o in scene.objects if not o.hide_viewport and o.type not in ("LIGHT", "CAMERA")}
        t0 = time.time()
        animation.bake(scene, a)
        ctx.metric(f"truck crane, {key}: Build", time.time() - t0, "s")
        notes.append(T.check(scene, name))
        if key == "large":
            scene.frame_set(int(scene.frame_end * 0.26))
            y = T.LARGE_AT[1]
            side_camera(_Scene(scene), "PC check truck crane", (6.0, y + 17.0, 7.0), (-3.0, y + 2.0, 2.3), 30.0)
            _small_output(s)
            s.use_gpu = False
            path = os.path.join(ctx.work, "truck_crane.png")
            render.render_still(scene, s, "draft", filepath=path)
            ctx.picture(path, "truck_crane", "A truck crane unloads pallets over a wall (processor, draft)")
        animation.clear_keys(scene)
        scene.frame_set(1)
        bpy.context.view_layer.update()
        off, what = max((float(np.abs(np.array(scene.objects[n].matrix_world) - m).max()), n) for n, m in home.items()
                        if "Beacon" not in n and n != "FR lamp eye")       # (it turns by itself; it goes with the camera)
        _check(off < 1e-5, f"Stop leaves '{what}' {off * 1000:.2f} mm off ({key})")
    return "; ".join(notes)


@line("motion.vehicle_ride", "A car over a rough deck, a truck that brakes: wheels on the ground, bodies on springs", "0.2.664",
      what="The test car drives up a ramp, over a deck of planks that do not lie level and down again; the test truck speeds up "
           "and brakes. Every wheel is measured against the ground at every third picture, the body must dip and come to rest, "
           "Stop puts everything back; a 1 km drive over made-up bumps is timed; rendered small (processor, draft): judge the "
           "car on the planks", order=718)
def motion_vehicle_ride(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, build, render, vehicle_ride
    from ...blender.tour_sets import vehicle_ride as T
    from ...core import vehicle_ride as core
    notes = []
    for key in ("car", "truck"):
        scene = ctx.fresh(os.path.join(DATA, f"test_{key}.step"))
        s = scene.fresing
        root = build.model_roots(scene)[0]
        if key == "truck":
            root.location = (-6.0, T.BESIDE, 0.0)
        T.ground(scene)
        bpy.context.view_layer.update()
        home = {o.name: np.array(o.matrix_world) for o in scene.objects}
        a = T.set_up(scene, *((root, None) if key == "car" else (None, root)))[key]
        home = {o.name: np.array(o.matrix_world) for o in scene.objects}
        t0 = time.time()
        said = animation.bake(scene, a)["warnings"]
        ctx.metric(f"ride of the test {key}: Build", time.time() - t0, "s")
        _check(not said, "Build says: " + "; ".join(said[:2]))
        notes.append(f"Test {key}: " + T.check_ride(scene, f"Test {key}"))
        if key == "car":
            scene.frame_set(100)
            T.side_camera(_Scene(scene), "PC check ride", (15.0, -11.0, 2.4), (14.0, 0.0, 0.8), 30.0)
            _small_output(s)
            s.use_gpu = False
            path = os.path.join(ctx.work, "vehicle_ride.png")
            render.render_still(scene, s, "draft", filepath=path)
            ctx.picture(path, "vehicle_ride", "The test car on the planks (processor, draft)")
            spec = vehicle_ride.VR.spec(vehicle_ride.VR.rigs(scene)[0])
        animation.clear_keys(scene)
        bpy.context.view_layer.update()
        off = max(float(np.abs(np.array(scene.objects[n].matrix_world) - m).max()) for n, m in home.items())
        _check(off < 1e-5, f"Stop leaves something {off * 1000:.2f} mm off")
    t0 = time.time()
    n = 2501                                                           # 1 km at 10 m/s, 25 pictures a second
    x = np.arange(n) * 0.4
    way = core.Way(x, 0 * x, 0 * x, 0 * x, 0 * x, 0 * x, 0.0, 25.0)
    bumps = vehicle_ride.VG.Fine([(np.stack([x + q, 0 * x], -1), 0 * x) for q in (0.0, -2.8)], 1.6, 0.5)
    bumps.function(lambda u, v: 0.02 * np.sin(1.7 * u + 0.8 * v) + 0.01 * np.sin(4.1 * u - v))
    ride = core.solve(spec, way, bumps)
    ctx.metric("ride of 1 km", time.time() - t0, "s")
    _check(np.abs(core.planted(spec, ride, bumps, way)).max() < 0.07, "a wheel left the made-up bumps")
    return "; ".join(notes)


@line("motion.vehicle_cab", "A truck's cab on its own springs: a bump, a bend, hard braking, the engine idling, the cab tilted", "0.2.756",
      what="One of the app's tractors drives over a speed bump, round a bend and brakes hard: its cab must bob, lean and nod, then its front hatch "
           "opens and the cab tilts forward with nothing in its way. Stop puts everything back; the cab's share of Build is timed; rendered small "
           "(processor, draft): judge the tilted cab, its cylinder and hoses", order=720)
def motion_vehicle_cab(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, render, vehicle_cab, workspaces
    from ...blender.tour_sets import vehicle_cab as T
    from ...blender.tour_sets.vehicle_ride import side_camera
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    scene = bpy.context.scene
    s = scene.fresing
    a, rig = T.set_up(scene)
    bpy.context.view_layer.update()
    way = vehicle_cab.in_the_way(scene, rig)
    _check(not way, f"the cab would go through: {', '.join(way[:3])}")
    home = {o.name: np.array(o.matrix_world) for o in scene.objects}
    t0 = time.time()
    animation.bake(scene, a)
    ctx.metric("cab on its springs: Build", time.time() - t0, "s")
    ctx.metric("cab on its springs: of which the cab", vehicle_cab.STATS["seconds"] * 1000.0, "ms")
    note = T.check_cab(scene)
    scene.frame_set(scene.frame_end)
    at = rig.top.matrix_world.translation
    side_camera(_Scene(scene), "PC check cab", (at.x + 9.0, at.y - 1.5, 3.0), (at.x, at.y + 0.8, 1.7), 35.0)
    _small_output(s)
    s.use_gpu = False
    path = os.path.join(ctx.work, "vehicle_cab.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "vehicle_cab", "The tractor with its cab tilted (processor, draft)")
    animation.clear_keys(scene)
    bpy.context.view_layer.update()
    off = max(float(np.abs(np.array(scene.objects[n].matrix_world) - m).max()) for n, m in home.items())
    _check(off < 1e-5, f"Stop leaves something {off * 1000:.2f} mm off")
    return note


@line("motion.vehicle_tyres", "A truck on soft tyres: a flat under each tyre, motion blur while it drives", "0.2.691",
      what="The test truck drives past on soft tyres and brakes. Every tyre is read back from Blender: it must stand flat on the road and "
           "not in it. One picture is made without and one with the motion blur (processor, draft) and timed; Stop must leave nothing "
           "behind. Judge the flats, the walls beside them and the rims", order=719)
def motion_vehicle_tyres(ctx):
    import bpy

    from ...blender import animation, build, render, vehicle_blur, vehicle_ride, vehicle_tyres
    from ...blender.tour_sets import vehicle_ride as R
    from ...blender.tour_sets import vehicle_tyres as T
    scene = ctx.fresh(os.path.join(DATA, "test_truck.step"))
    s = scene.fresing
    root = build.model_roots(scene)[0]
    root.location = (-6.0, R.BESIDE, 0.0)
    R.ground(scene)
    bpy.context.view_layer.update()
    a = T.set_up(scene, root)
    said = animation.bake(scene, a)["warnings"]
    _check(not said, "Build says: " + "; ".join(said[:2]))
    ctx.metric("tyres of the test truck: of the Build", vehicle_tyres.STATS["seconds"] * 1000.0, "ms")
    note = T.check_tyres(scene)
    t0 = time.perf_counter()
    for f in range(40, 60):
        scene.frame_set(f)
    ctx.metric("a picture's move with 6 soft tyres", (time.perf_counter() - t0) * 50.0, "ms")
    R.side_camera(_Scene(scene), "PC check tyres", (15.5, -13.0, 1.0), (17.5, R.BESIDE, 0.75), 32.0)
    _small_output(s)
    s.use_gpu = False
    f0, ride = vehicle_ride.LAST[vehicle_ride.VR.rigs(scene)[0].uid]
    scene.frame_set(f0 + next(i for i, m in enumerate(ride.place) if m[0, 3] > 19.0))      # it passes the camera
    took = {}
    for key, words in (("without", "without motion blur"), ("with", "with motion blur")):
        kept = scene.get(vehicle_blur.BLUR)
        if key == "without":
            del scene[vehicle_blur.BLUR]
        path = os.path.join(ctx.work, f"vehicle_tyres_{key}.png")
        t0 = time.perf_counter()
        render.render_still(scene, s, "draft", filepath=path)
        took[key] = time.perf_counter() - t0
        _check(scene.render.use_motion_blur == (key == "with"), f"a picture {words} has it the other way round")
        scene[vehicle_blur.BLUR] = kept
        ctx.metric(f"a picture {words}", took[key], "s")
        ctx.picture(path, f"vehicle_tyres_{key}", f"The test truck on soft tyres, {words} (processor, draft)")
    animation.clear_keys(scene)
    _check(not vehicle_tyres.dressed(scene) and not scene.render.use_motion_blur and vehicle_blur.BLUR not in scene,
           "Stop leaves tyres or motion blur behind")
    return note


class _Scene:
    """What ``tour._camera`` asks of a tour build."""

    def __init__(self, scene):
        self.scene = scene


@line("motion.drive", "Drive along a path: a trolley over the terrain, its stop, its lean, the Drive step", "0.2.652", (F,),
      requires=("import.crane",),
      what="The tool trolley drives off the crane's pad and up a made-up hillside: 2 s at its stop, faster from a speed dot "
           "on, leaning with the slope, at the end of its path at the last frame; Stop puts it back where it stood; a "
           "point moved in the view's own way; rendered small (processor, draft): judge the trolley on the slope", order=929)
def motion_drive(ctx):
    import time as _t

    import bpy
    import numpy as np

    from ...blender import animation, cameras, drive, drive_dots, render
    from mathutils import Matrix, Vector
    scene = ctx.fresh(CRANE_A, quality="draft")
    item, a, b = drive.set_up_test(scene)
    ob = item.thing
    _update()
    home = np.array(ob.matrix_world)
    t0 = _t.perf_counter()
    said = animation.bake(scene, a)["warnings"]
    ctx.metric("drive.build", _t.perf_counter() - t0, "s")
    _check(not said, "Build says: " + "; ".join(said))
    got = drive.test_check(scene, item, a, b)
    _check(got["end"] < 0.05, f"the trolley ends {got['end']:.2f} m from the end of its path")
    _check(got["lean"] > 2.0, f"it leans {got['lean']:.1f} degrees on the hillside: it must lean with the ground")
    _check(got["stands"] > 1.9, f"it stands {got['stands']:.1f} s at its stop, not 2 s")
    _check(got["step"] < 0.05, "the Drive step is not as long as the drive")
    at = Vector(ob.matrix_world.translation)
    eye = at + Vector((3.5, -4.5, 2.2))
    cam = cameras.add_camera(scene, "FRONT", 35.0, "PC check drive")
    cam.matrix_world = Matrix.LocRotScale(eye, (at + Vector((0.0, 0.0, 0.4)) - eye).to_track_quat("-Z", "Y"), None)
    s = scene.fresing
    _small_output(s)
    s.use_gpu = False
    pic = os.path.join(ctx.work, "drive.png")
    render.render_still(scene, s, "draft", filepath=pic)
    ctx.picture(pic, "drive", "The trolley at the end of its path, on the slope (processor, draft)", model_check=False)
    animation.clear_keys(scene)
    _update()
    _check(np.abs(np.array(ob.matrix_world) - home).max() < 1e-4, "Stop did not put the trolley back where it stood")
    ln = drive_dots.line_of(scene, item, True)
    w = drive_dots.SOURCE.work(bpy.context, ln)
    dot = next(d for d in ln.dots if d.kind == "point" and d.id[2] == 1)
    w.move(dot, (dot.at[0] + 1.0, dot.at[1], dot.at[2]))
    w.keep(bpy.context)
    now = drive.read(item).pieces[dot.id[1]].points[1]
    _check(abs(float(now[0]) - dot.at[0] - 1.0) < 1e-4, "a point of the path did not move")
    return f"{drive.summary(scene, item)}; leans {got['lean']:.1f}°, stands {got['stands']:.1f} s"


@line("motion.drive_device", "Drive with a controller: a made-up one drives and is pulled out; is a real one there?", "0.2.682", (F,),
      requires=("import.crane",),
      what="A made-up game controller drives the tool trolley and is pulled out on the way: its axes go to 0 and the arrow keys go "
           "on. Then says which real controllers this PC has – none is no fault",
      order=931)
def motion_drive_device(ctx):
    from ...blender import devices, drive
    scene = ctx.fresh(CRANE_A, quality="draft")
    item, _a, _b = drive.set_up_test(scene)
    _update()
    got = devices.test_check(scene, item)
    _check(got["waited"], "the drive began before the controller was touched")
    _check(got["metres"] > 2.0 and got["turned"] > 20.0, f"it drove {got['metres']:.1f} m and turned {got['turned']:.0f}°")
    _check(got["gone"] and got["keys"] > 0.5, "with the controller pulled out the arrow keys did not go on")
    return f"{devices.found()}; a made-up one drove {got['metres']:.1f} m and was pulled out, the arrow keys went on"


@line("motion.drive_live", "Drive it yourself: made keys drive a trolley, the take plays as driven, a stretch driven again", "0.2.667", (F,),
      requires=("import.crane",),
      what="Made arrow keys drive the tool trolley: Enter keeps it as Take 1 beside the drawn path, Build plays it exactly as "
           "driven; a stretch driven again is Take 2; Esc puts everything back; also with the stand-in a big machine gets",
      order=930)
def motion_drive_live(ctx):
    import numpy as np

    import bpy

    from ...blender import animation, drive
    from ...blender import drive_live as L
    scene = ctx.fresh(CRANE_A, quality="draft")
    item, a, b = drive.set_up_test(scene)
    ob = item.thing
    _update()
    home = np.array(ob.matrix_world)
    for real in (False, True):
        live = L.Live(scene, item=item, real=real)
        ms = 1000.0 * float(np.median(L.drive_with(live)))
        ctx.metric("drive_live.tick" if real else "drive_live.stand_in", ms, "ms")
        _check(live.metres > 3.0, f"the keys drove it only {live.metres:.1f} m")
        if not real:
            live.close()
    way = np.array([r[:3] for r in live.trail])
    item, words = live.keep()
    _update()
    _check(np.abs(np.array(ob.matrix_world) - home).max() < 1e-4, "the trolley did not go back to its place")
    _check([t.name for t in item.takes] == ["Drawn path", "Take 1"] and drive.read(item).as_driven, f"it was not kept as a take: {words}")
    said = animation.bake(scene, a)["warnings"]
    _check(not said, "Build says: " + "; ".join(said))
    f0, fps = animation.frame_of(a, b.start), animation.fps_of(a)
    N = np.linalg.inv(drive.standing(item, home))
    off = 0.0
    n = int(b.duration * fps)
    for i in range(0, n, 10):
        scene.frame_set(f0 + i)
        G = np.array(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world, float) @ N
        off = max(off, *(abs(float(np.interp(i / fps, way[:, 0], way[:, k])) - G[k - 1, 3]) for k in (1, 2)))
    _check(off < 0.02, f"the film runs {off:.3f} m beside the drive")
    animation.clear_keys(scene)
    first = item.data
    live = L.Live(scene, item=item, again=(0, 0.5))
    L.drive_with(live, ((1.0, ("UP", "RIGHT")), (1.0, ("UP",)), (1.5, ("SPACE",))))
    live.keep()
    _check(len(item.takes) == 3 and item.data != first, "the stretch driven again is no take of its own")
    item.take = 1
    _check(item.data == first, "picking Take 1 again did not bring it back")
    return f"{words}; {off * 1000.0:.0f} mm beside the drive at most, {ms:.2f} ms a tick"


@line("motion.train", "Trains on tracks: a goods train into a yard and back out, a stop moved, driven with made keys", "0.2.757", (F,),
      what="A made line with a yard of three tracks: a goods train goes over the turnouts into the last one, stands there 2 s and comes out; every "
           "wheel is measured against the rails and against the way it rolled; a stop dragged to another track; Stop puts it back; made keys drive "
           "it over the turnout to the left; rendered small close at a bogie (processor, draft): judge the wheels on the rails", order=931)
def motion_train(ctx):
    import time as _t

    import bpy
    import numpy as np
    from mathutils import Matrix, Vector

    from ...blender import animation, cameras, rail_drive as T, rail_drive_view as TV, rail_live, render
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    t0 = _t.perf_counter()
    item, a, _b = T.set_up_test(scene)
    ctx.metric("train.put", _t.perf_counter() - t0, "s")
    _update()
    front = T.cars(scene, item)[0]
    home = np.array(front.matrix_world)
    t0 = _t.perf_counter()
    said = animation.bake(scene, a)["warnings"]
    ctx.metric("train.build", _t.perf_counter() - t0, "s")
    _check(not said, "Build says: " + "; ".join(said))
    got = T.test_check(scene, item)
    _check(got["beside"] < 0.003 and got["over"] < 0.003, f"a wheel stands {1000 * got['beside']:.1f} mm beside and {1000 * got['over']:.1f} mm over its rail")
    _check(got["rolled"] < 0.02, f"a wheel is turned {got['rolled']:.3f} rad beside the way it rolled")
    ride, fps = T.ride_of(scene, item), animation.fps_of(a)
    toe = T.worked(scene).tracks["t1"].at(np.array([105.0])).mid[0]
    way = np.array([ride.on([t]).body(0)[0][0] for t in np.arange(0.0, 40.0, 0.25)])
    scene.frame_set(1 + int(0.25 * fps * int(np.linalg.norm(way - toe, axis=1).argmin())))
    s = scene.fresing
    _small_output(s)
    s.use_gpu = False
    look = Vector(toe) + Vector((5.5, 0.0, 0.7))
    eye = look + Vector((-2.5, -5.5, 1.0))
    cam = cameras.add_camera(scene, "FRONT", 35.0, "PC check train")
    cam.matrix_world = Matrix.LocRotScale(eye, (look - eye).to_track_quat("-Z", "Y"), None)
    pic = os.path.join(ctx.work, "train.png")
    render.render_still(scene, s, "draft", filepath=pic)
    ctx.picture(pic, "train", "The locomotive's bogie on the first turnout (processor, draft)", model_check=False)
    animation.clear_keys(scene)
    _update()
    _check(np.abs(np.array(front.matrix_world) - home).max() < 1e-4, "Stop did not put the train back where it stood")
    ln = TV.line_of(scene, item, True)
    w = TV.SOURCE.work(bpy.context, ln)
    dot = next(d for d in ln.dots if d.id == ("goal", 0))
    at = T.worked(scene).tracks["t3"].at(np.array([150.0])).mid[0]
    w.ground(at + (0.0, 0.0, 80.0), np.array([0.0, 0.0, -1.0]))       # (the mouse over the other track)
    w.move(dot, tuple(float(c) for c in at))
    w.keep(bpy.context)
    _check(T.read(item).goals[0].track == "t3", "the stop did not move to the other track")
    live = rail_live.test_check(scene, item)
    ctx.metric("train.tick", live["ms"], "ms")
    _check(live["metres"] > 5.0 and live["branch"] and live["back"] < 1e-5, f"made keys: {live['metres']:.1f} m, turnout {live['branch']}")
    return (f"{T.summary(scene, item)}; {got['wheels']} wheels, at most {1000 * got['beside']:.1f} mm beside the rail; by hand {live['metres']:.0f} m, "
            f"{live['ms']:.1f} ms a tick")


SOIL = os.path.join(DATA, "test_soil.step")


@line("motion.test_drive", "Test drive: every vehicle on a drive ground, driven with made keys and a made-up controller", "0.2.693", (F,),
      requires=("import.crane",),
      what="Each vehicle of Test drive… in a new project (the first on the drive ground, the others on the flat yard): it stands at "
           "the start and drives 20 m, half with keys and half with a made-up controller; the seconds until one can drive",
      order=933)
def motion_test_drive(ctx):
    from ...blender import test_drive as TD
    said = []
    for i, v in enumerate(TD.vehicles()):
        scene = TD.new(v.key, "yard" if i else "drive")
        ctx.metric(f"test_drive.{v.key}", TD.STATS["all"], "s")
        got = TD.test_check(scene)
        _check(got["keys"] > 9.0 and got["controller"] > 9.0,
               f"{v.title}: keys {got['keys']:.1f} m, controller {got['controller']:.1f} m of 10 m each")
        _check(got["high"] < 0.01, f"{v.title} left the flat lane by {got['high'] * 1000.0:.0f} mm")
        said.append(f"{v.title} {TD.STATS['all']:.1f} s")
    return "ready after: " + ", ".join(said)


SOIL = os.path.join(DATA, "test_soil.step")
GROUND_CUT = os.path.join(DATA, "test_ground_cut.step")


@line("motion.soil", "Live ground: a trencher and an excavator dig, by hand and in a film, nothing of it saved", "0.2.676", (F,),
      what="The invented trencher and excavator: a bed of wet sand made itself under them; the share dragged down and along "
           "digs (with the time a drag step takes); the film is worked out ahead, jumps to any picture and shows there what "
           "playing shows; no soil is lost; the saved project stays small and gives the same ground when it is opened "
           "again; rendered small (processor, draft): judge the trench and its heaps", order=932)
def motion_soil(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, cameras, joints, live_made, render, soil, soil_example
    from mathutils import Matrix, Vector
    scene = ctx.fresh(SOIL, quality="draft")
    soil_example.add_joints(scene)
    soil_example.add_parts(scene)
    scene.fresing.soil.kind = "WET"
    soil.refresh(scene)
    steps = []
    for k in range(1, 31):
        joints.set_value(scene.fresing.joints["Share"], soil_example.DOWN * min(k, 10) / 10)
        joints.set_value(scene.fresing.joints["Trencher"], 0.1 * max(k - 10, 0))
        _update()
        t0 = time.perf_counter()
        with live_made.updating():
            soil.sync(scene, soil.BUDGET)
        steps.append(1000.0 * (time.perf_counter() - t0))
    ctx.metric("soil.drag_step", float(np.median(steps)), "ms")
    got = soil_example.result(scene)
    _check(0.5 < got["deep"] < 1.0, f"dug by hand the trench is {got['deep']:.2f} m deep, not about 0.8 m")
    joints.set_value(scene.fresing.joints["Share"], 0.0)
    joints.set_value(scene.fresing.joints["Trencher"], 0.0)
    a = soil_example.add_animation(scene, 4.0)
    said = animation.bake(scene, a)["warnings"]
    _check(not said, "Build says: " + "; ".join(said))
    t0 = time.perf_counter()
    soil.prepare(scene)
    n = soil.run_of(scene).pictures()
    ctx.metric("soil.picture", 1000.0 * (time.perf_counter() - t0) / max(n, 1), "ms")

    def ground():
        return {q: np.stack(t[:2]).copy() for q, t in soil.run_of(scene).sim.f.tiles.items()}

    def same(p, q):
        return p.keys() == q.keys() and all(np.array_equal(p[k], q[k]) for k in p)
    first = scene.frame_start
    scene.frame_set(first + 70)
    want = ground()
    for f in (first + 5, first + 95, *range(first + 60, first + 71)):
        scene.frame_set(f)
    _check(same(ground(), want), "after jumping about, a picture shows another ground than before")
    scene.frame_set(scene.frame_end)
    got = soil_example.result(scene)
    _check(got["lost"] < 1e-4, f"{got['lost']:.4f} m3 of soil was lost")
    _check(got["deep"] > 0.5 and got["high"] > 0.1, f"the trench is {got['deep']:.2f} m deep, its heaps {got['high']:.2f} m high")
    look, eye = Vector((3.4, 1.2, -0.1)), Vector((9.5, -6.0, 5.0))
    cam = cameras.add_camera(scene, "FRONT", 35.0, "PC check live ground")
    cam.matrix_world = Matrix.LocRotScale(eye, (look - eye).to_track_quat("-Z", "Y"), None)
    s = scene.fresing
    _small_output(s)
    s.use_gpu = False
    pic = os.path.join(ctx.work, "soil.png")
    render.render_still(scene, s, "draft", filepath=pic)
    ctx.picture(pic, "soil", "The trencher at the end of its trench (processor, draft)", model_check=False)
    path = os.path.join(ctx.work, "live ground.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    size = os.path.getsize(path) / 1e6
    ctx.metric("soil.file", size, "MB")
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    soil.prepare(scene)
    scene.frame_set(first + 70)
    _check(same(ground(), want), "opened again, the project shows another ground")
    return (f"trench {got['deep']:.2f} m deep, {got['out']:.1f} m3 dug, none lost; a drag step {np.median(steps):.0f} ms; "
            f"{n} pictures worked out, the same after jumps and after opening again; project {size:.1f} MB")


@line("motion.drive_live_wheels", "Drive the car yourself: its wheels move while it is driven, and the film shows the same", "0.2.691", (F,),
      what="Made arrow keys drive the test car over a deck of planks that do not lie level: its wheels roll, steer and follow the planks at once. The "
           "take is built and every wheel compared with what was seen: within 5 mm and 1°. How long a picture takes is measured", order=933)
def motion_drive_live_wheels(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, drive, ops_vehicle_rig
    from ...blender import build as B
    from ...blender import drive_live as L
    from ...blender.tour_sets import vehicle_drive as T
    from ...blender.tour_sets import vehicle_ride as TR
    scene = ctx.fresh(os.path.join(DATA, "test_car.step"))
    TR.ground(scene)
    rig = ops_vehicle_rig.example(scene, B.model_roots(scene)[0])
    _update()
    rest = T.hubs(rig)

    def seen():
        dg = bpy.context.evaluated_depsgraph_get()
        out = []
        for ob, hub, axle, _r in rest.values():
            M = np.array(ob.evaluated_get(dg).matrix_world, float)
            mark = np.cross(axle, [0.3, 0.1, 1.0])
            out.append(((M @ hub)[:3], M[:3, :3] @ axle / np.linalg.norm(axle), M[:3, :3] @ mark / np.linalg.norm(mark)))
        return out
    live = L.Live(scene, rig.top, real=True)
    was, ticks = {}, []
    for seconds, held in ((1.4, ("UP",)), (3.0, ()), (0.4, ("LEFT",)), (0.8, ("RIGHT",)), (0.4, ("LEFT",)), (2.0, ("SPACE",))):
        ticks += L.drive_with(live, ((seconds, held),), 0.02)
        _update()
        was[round(live.seconds * 25.0)] = seen()
    ctx.metric("drive_live.wheels", 1000.0 * float(np.median(ticks)), "ms")
    item, words = live.keep()
    a = scene.fresing.animations.add()
    a.name, a.fps = "PC check: driven", "25"
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    drive.add_step(scene, item)
    said = animation.bake(scene, scene.fresing.animations[scene.fresing.animations_index])["warnings"]
    _check(not said, "Build says: " + "; ".join(said[:2]))
    mm = deg = 0.0
    for f, one in was.items():
        scene.frame_set(1 + min(f, scene.frame_end - 1))
        for (p, *u), (q, *v) in zip(one, seen()):
            mm = max(mm, 1000.0 * float(np.linalg.norm(p - q)))
            deg = max(deg, *(math.degrees(math.atan2(float(np.linalg.norm(np.cross(x, y))), float(x @ y))) for x, y in zip(u, v)))
    animation.clear_keys(scene)
    _check(mm < 5.0 and deg < 1.0, f"the film shows a wheel {mm:.1f} mm and {deg:.2f}° from where it was seen")
    return f"{words}: the film shows every wheel within {mm:.1f} mm and {deg:.2f}° of what was seen, {1000.0 * float(np.median(ticks)):.1f} ms a picture"


@line("motion.soil_look", "Live ground: how it looks – crumbs, track prints, wet clay, dust in the wind", "0.2.698", (F,),
      what="The same machines in clay with ground water 35 cm down, the excavator driving: crumbs on the heaps, a print for every shoe "
           "of the tracks, wet soil that came up from below the water, dust that goes with the wind; jumping about gives the "
           "same picture to the bit; rendered small with and without dust (processor, draft): judge clay, prints and dust", order=934)
def motion_soil_look(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, cameras, render, soil, soil_example
    from mathutils import Matrix, Vector
    scene = ctx.fresh(SOIL, quality="draft")
    soil_example.set_up_test(scene, 4.0, drives=3.0)
    s = scene.fresing.soil
    s.kind, s.water_on, s.water, s.dust = "CLAY", True, -0.35, 60.0
    said = animation.bake(scene, scene.fresing.animations[0])["warnings"]
    _check(not said, "Build says: " + "; ".join(said))
    soil.prepare(scene)
    run, first = soil.run_of(scene), scene.frame_start

    def shown():
        out = []
        for im in (*(run.pool.pics[i] for _q, i in sorted(run.pool.of.items())), run.bits.im, run.dust.im):
            p = np.empty(len(im.pixels), np.float32)
            im.pixels.foreach_get(p)
            out.append(p)
        return out
    scene.frame_set(first + 90)
    want = shown()
    got = soil_example.look(scene)
    _check(got["prints"] > 300, f"only {got['prints']} spots carry a print")
    _check(got["crumbs"] > 200, f"only {got['crumbs']} crumbs lie on the ground")
    _check(got["wet"] > 20, "no wet soil lies on the heaps")
    _check(got["puffs"] > 50 and got["thick"] > 0.05, "there is no dust")
    for f in (first + 10, first + 98, first + 90):
        scene.frame_set(f)
    now = shown()
    _check(len(now) == len(want) and all(np.array_equal(a, b) for a, b in zip(now, want)), "after jumping about the picture is another one")
    look, eye = Vector((1.4, 2.4, 0.0)), Vector((-4.6, -4.4, 3.4))
    cam = cameras.add_camera(scene, "FRONT", 32.0, "PC check look of the ground")
    cam.matrix_world = Matrix.LocRotScale(eye, (look - eye).to_track_quat("-Z", "Y"), None)
    f = scene.fresing
    _small_output(f)
    f.use_gpu = False
    took = []
    for name, dust, words in (("soil_look", 60.0, "Clay with ground water, track prints and dust"), ("soil_no_dust", 0.0, "The same, Dust on 0 %")):
        s.dust = dust
        soil.refresh(scene)
        pic = os.path.join(ctx.work, name + ".png")
        t0 = time.perf_counter()
        render.render_still(scene, f, "draft", filepath=pic)
        took.append(time.perf_counter() - t0)
        ctx.picture(pic, name, words + " (processor, draft)", model_check=False)
    _check(soil_example.look(scene)["puffs"] == 0 or run.dust.air is None or not run.dust.air.on(), "Dust on 0 % still makes dust")
    ctx.metric("soil.look_dust", took[0] - took[1], "s")
    bpy.context.view_layer.update()
    return (f"{got['prints']} spots with a print, {got['crumbs']} crumbs, {got['puffs']} puffs; a small render {took[1]:.1f} s, "
            f"with dust {took[0]:.1f} s")


@line("motion.wading", "Into the sea: a machine drives from the beach into the water and digs there", "0.2.698", (F,),
      what="A plain box on two tracks drives from the app's beach into the sea: the tracks stay on the ground under water, "
           "the sea moves round them, the share leaves a trench on the sea bed, what came under water is wet, and the line says how "
           "deep it gets and how much room is left under its lid; a jump shows what playing shows; the cut-away is put round "
           "the machine; rendered small (processor, draft): judge that the water shows no edge round the machine", order=935)
def motion_wading(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, cameras, moving_water, render, wading, wading_example, wading_machine
    scene = ctx.fresh(os.path.join(DATA, wading_example.MODEL), quality="draft")
    s = scene.fresing
    t0 = time.time()
    got = wading_example.set_up(scene, seconds=6.0, before=-0.6)
    ctx.metric("wading.set_up", time.time() - t0, "s")
    t0 = time.time()
    info = animation.bake(scene, got["animation"])
    ctx.metric("wading.build", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    t0 = time.time()
    r = wading_example.result(scene)
    ctx.metric("wading.water_and_ground", 1000 * (time.time() - t0) / scene.frame_end, "ms per picture")
    _check(r["gap"] < 0.08, f"a track is {r['gap'] * 1000:.0f} mm off the ground or in it")
    _check(r["deep"] > 0.4 and r["trench"] > 0.2, f"{r['deep']:.2f} m of water, trench {r['trench']:.2f} m deep")
    _check(r["moved"] > 0.004 and r["wet"] > 5, f"the sea moves {r['moved'] * 100:.1f} cm, {r['wet']} parts are wet")

    def water():
        moving_water.prepare(scene)
        scene.frame_set(scene.frame_end)
        return np.array(next(a for a in moving_water.runtime(scene).areas if a.win.body == wading.SEA).pic["z"], float)
    want = water()
    scene.frame_set(scene.frame_start + 5)
    _check(np.array_equal(want, water()), "after a jump the last picture shows another water than before")
    cam = cameras.add_camera(scene, "FRONT", 32.0, "PC check into the sea")
    wading_example.camera(scene, got, cam)
    _small_output(s)
    s.use_gpu = False
    pic = os.path.join(ctx.work, "wading.png")
    render.render_still(scene, s, "draft", filepath=pic)
    ctx.picture(pic, "wading", "The machine in the sea (processor, draft)", model_check=False)
    wading_machine.cut_open(scene, got["machine"])
    _check(s.sea_cutaway, "the sea was not cut open")
    animation.clear_keys(scene)
    _check(not any(wading_machine.FILM in o for o in scene.objects), "Stop leaves parts wet")
    bpy.context.view_layer.update()
    return (f"{r['deep']:.1f} m of water, trench {r['trench']:.2f} m deep, the sea moves up to {r['moved'] * 100:.0f} cm round it, "
            f"{r['wet']} parts wet; {r['words']}")


@line("motion.ground_cut", "Look into the ground: the earth cut open along a trencher, layers, depth line, in a film", "0.2.694", (F,),
      what="The invented cable trencher on a terrain: the ground beside it slides open in the film, no piece of it hangs over the "
           "opening, the chain and the cables stand whole in front of the cut, the slot is as deep as the chain went; the saved "
           "project shows the same when it is opened again; rendered small (processor, draft): judge the layers, the scale "
           "and the line to the cable", order=936)
def motion_ground_cut(ctx):
    import bpy

    from ...blender import animation, cameras, ground_cut_example as X, render
    from mathutils import Matrix
    scene = ctx.fresh(GROUND_CUT, quality="draft")
    a = X.set_up_test(scene, 3.0)
    said = animation.bake(scene, a)["warnings"]
    _check(not said, "Build says: " + "; ".join(said))
    first, last = scene.frame_start, scene.frame_end
    scene.frame_set(first)
    _check(X.result(scene)["open"] < 0.05, "the ground is open at the film's start")
    t0 = time.perf_counter()
    for f in range(last - 24, last + 1):
        scene.frame_set(f)
    ctx.metric("ground_cut.picture", 1000.0 * (time.perf_counter() - t0) / 25, "ms")
    got = X.result(scene)
    _check(abs(got["open"] - 11.0) < 0.5, f"the ground is {got['open']:.1f} m open, not 11 m")
    _check(got["over"] == 0 and got["cut"] > 20, f"{got['over']} pieces of the ground hang over the opening")
    _check(got["behind"] > 0.05, "the cut goes through a cable or the chain")
    _check(1.7 < got["line"] < 1.9, f"the depth line says {got['line']:.2f} m for the cable, not about 1.8 m")
    _check(abs(got["deep"] + X.FOOT) < 0.06, f"the slot is {got['deep']:.2f} m deep, not {-X.FOOT:.2f} m")
    cam = cameras.add_camera(scene, "FRONT", 32.0, "PC check look into the ground")
    eye, look = X.camera_place()
    cam.matrix_world = Matrix.LocRotScale(eye, (look - eye).to_track_quat("-Z", "Y"), None)
    s = scene.fresing
    _small_output(s)
    s.use_gpu = False
    pic = os.path.join(ctx.work, "ground cut.png")
    render.render_still(scene, s, "draft", filepath=pic)
    ctx.picture(pic, "ground_cut", "The ground cut open beside the trencher (processor, draft)", model_check=False)
    path = os.path.join(ctx.work, "look into the ground.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    from ...blender import ground_cut
    scene.frame_set(last)
    ground_cut.refresh(scene)
    again = X.result(scene)
    _check(abs(again["open"] - got["open"]) < 0.01 and again["over"] == 0 and abs(again["deep"] - got["deep"]) < 0.01,
           "opened again, the project shows another cut")
    return f"open {got['open']:.1f} m, slot {got['deep']:.2f} m deep, everything in it whole, the same after opening again"


@line("motion.slot", "Live ground: a chain digs a deep, narrow slot, a cable lies on its bottom", "0.2.725", (F,),
      what="A plain box on two tracks drives over the app's beach: its digging chain, made by the app, goes down on a tilting boom and "
           "cuts a slot 4 m deep; its walls stand upright, the cable lies on its bottom; a jump shows what playing shows; "
           "rendered small (processor, draft): judge the straight walls and the cable going in", order=937)
def motion_slot(ctx):
    import numpy as np

    from ...blender import animation, cameras, render, slot_example, soil
    from ...blender.tour_sets import slot as tour
    scene = ctx.fresh(os.path.join(DATA, slot_example.MODEL), quality="draft")
    s = scene.fresing
    t0 = time.time()
    got = slot_example.set_up(scene, **slot_example.DRY)
    ctx.metric("slot.set_up", time.time() - t0, "s")
    t0 = time.time()
    animation.bake(scene, got["animation"])
    ctx.metric("slot.build", time.time() - t0, "s")
    t0 = time.time()
    r = slot_example.result(scene)
    ctx.metric("slot.picture", 1000 * (time.time() - t0) / scene.frame_end, "ms")
    wrong = tour.say(r)
    _check(not wrong, wrong)

    def ground():
        f = soil.run_of(scene).sim.f
        return {q: np.stack(t[:2]).copy() for q, t in f.tiles.items()}
    want = ground()
    scene.frame_set(scene.frame_start + 60)
    scene.frame_set(scene.frame_end)
    now = ground()
    _check(want.keys() == now.keys() and all(np.array_equal(want[q], now[q]) for q in want), "after a jump the slot is another one")
    cam = cameras.add_camera(scene, "FRONT", 28.0, "PC check deep slot")
    slot_example.camera(scene, got, cam)
    _small_output(s)
    s.use_gpu = False
    pic = os.path.join(ctx.work, "slot.png")
    render.render_still(scene, s, "draft", filepath=pic)
    ctx.picture(pic, "slot", "The deep, narrow slot (processor, draft)", model_check=False)
    animation.clear_keys(scene)
    return (f"slot {r['deep']:.1f} m deep and {r['wide']:.2f} m wide, the shoe {r['mouth'] * 100:.0f} cm over its bottom, "
            f"{len(r['lies'])} places of the cable checked")


@line("motion.cable_run", "A cable run: two cables from the beach to an open pit", "0.2.741", (F,),
      what="A plain box on two tracks goes from the app's beach through the dunes into the grass: it digs a narrow slot, lays two cables, lifts its "
           "tool and turns on the spot, and opens a pit at the end. A bend that is too tight is found, said with its radius and rounded; "
           "the film is in pieces, the ground and the cables are there after a jump as after playing; rendered small (processor, draft): "
           "judge the two cable ends in the open pit", order=938)
def motion_cable_run(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, cable_run as R, cable_run_example as X, cameras, ops_cable_run, render, soil
    scene = ctx.fresh(os.path.join(DATA, X.MODEL), quality="draft")
    s = scene.fresing
    t0 = time.time()
    got = X.set_up(scene, short=True)
    ctx.metric("cable_run.set_up", time.time() - t0, "s")
    w = R.worked(scene)
    _check(w is not None and w.run is not None, w.why if w is not None else "no run")
    _check(ops_cable_run.tight(scene) is None, "the line is too tight before it was changed")
    # a bend too tight: found, said, rounded
    q, rows, line_ = R.read(scene), R.rows_of(scene), s.cable_run.line
    P = np.array(q["points"], float)
    P[-2] += (-2.0, -5.0)
    R.put(scene, P, q["own"], q["marks"], q["back"], q["z"])
    R.apply(scene, was=q)
    f = ops_cable_run.tight(scene)
    _check(f is not None and f.needs > 10.0, "a bend far too tight was not found")
    for _i in range(6):
        if ops_cable_run.tight(scene) is None:
            break
        bpy.ops.fresing.run_mend(how="round")
    _check(ops_cable_run.tight(scene) is None, "Round it left the bend too tight")
    s.cable_run.line = line_
    R.keep_rows(scene, rows)
    R.apply(scene, sections=False)
    t0 = time.time()
    info = animation.bake(scene, got["animation"])
    ctx.metric("cable_run.build", time.time() - t0, "s")
    t0 = time.time()
    r = X.result(scene)
    ctx.metric("cable_run.ground", 1000 * (time.time() - t0) / scene.frame_end, "ms per picture")
    _check(r["ends"] == 2, f"{r['ends']} cables end in the pit, expected 2")
    _check(r["pit"] > 1.8 and r["slot"] > 0.8, f"pit {r['pit']:.2f} m, slot {r['slot']:.2f} m deep")
    _check(r["air"] < 0.01 and r["sunk"] < 0.06, f"the cables' ends stand {r['air'] * 100:.0f} cm over the pit's floor, {r['sunk'] * 100:.0f} cm in it")
    _check(r["turf"] > 50 and r["marks"] > 0.03, f"{r['turf']} pieces of torn grass, marks {r['marks'] * 100:.0f} cm high")
    _check(r["jump"] < 0.5, f"the machine jumps {r['jump']:.2f} m inside a piece")

    def ground():
        scene.frame_set(scene.frame_end)
        soil.sync_for_render(scene)
        pit = R.kept(scene)[0]["pit"]
        x, y = np.meshgrid(pit[0] + np.linspace(-6, 6, 25), pit[1] + np.linspace(-6, 6, 25))
        return np.array(soil.dug(scene, x.ravel(), y.ravel(), scene.frame_end))
    want = ground()
    scene.frame_set(scene.frame_start + 5)
    _check(np.array_equal(want, ground()), "after a jump the pit looks other than before")
    cam = cameras.add_camera(scene, "ISO", 32.0, "PC check cable run")
    X.camera(scene, got, cam)
    scene.camera = cam
    _small_output(s)
    s.use_gpu = False
    pic = os.path.join(ctx.work, "cable_run.png")
    render.render_still(scene, s, "draft", filepath=pic)
    ctx.picture(pic, "cable_run", "Two cables in the open pit (processor, draft)", model_check=False)
    animation.clear_keys(scene)
    _check(R.kept(scene) is None, "Stop leaves the run's film")
    bpy.context.view_layer.update()
    return (f"{w.run.length:.0f} m of line, {r['pieces']} pieces of film, {info['frames']} pictures; pit {r['pit']:.1f} m deep with "
            f"{r['ends']} cable ends, {r['turf']} pieces of torn grass")


@line("joints.fit", "Find joints on the gantry", "0.2.758",
      what="The three slides on rails start ticked, the tight spindle mount waits for a decision.", order=526)
def joints_fit(ctx):
    from ...blender import auto_joints
    scene = ctx.fresh(GANTRY)
    try:
        auto_joints.look(scene)
        rows = auto_joints.rows()
        _check([r.kind for r in rows if r.ticked] == ["slide"] * 3 and
               any(r.kind == "turn" and not r.ticked and "tight fit" in r.doubts for r in rows),
               "Check the slides and the spindle mount in Find joints on the gantry")
        return "3 slides, spindle left unticked"
    finally:
        auto_joints.forget()


@line("motion.track_pairs", "More wheel pairs like these two", "0.2.758",
      what="Make one track. Look at the other seven pairs before making them and check that every wheel runs in just one loop.",
      order=529)
def motion_track_pairs(ctx):
    import bpy
    from ...blender import build, chain_make, tracks
    scene = ctx.fresh(os.path.join(DATA, "test_tracksets.step"))
    first = "TEST.TRACKSETS#1/TRACK SET.ASM#1/TRACK.ASM#1/"
    by = {o.get(build.PROP_UID): o for o in scene.objects}
    wheels = [by[first + "TRACK " + what + " WHEEL#1"] for what in ("DRIVE", "IDLER")]
    bpy.ops.fresing.track_make(wheels=";".join(o.name for o in wheels))
    pairs = chain_make.more_pairs(scene, tracks.active(scene))
    _check(len(pairs) == 7, "Choose the first track and check the seven free wheel pairs")
    bpy.ops.fresing.track_more_pairs()
    _check(len({w.part.name for t in scene.fresing.tracks for w in t.wheels}) == 16, "Check the wheels on the eight loops")
    return "7 more loops, 16 wheels"


@line("motion.cable_list", "Several cables in one list through one guide", "0.2.759", (F,),
      what="Five wheels picked in order, the guide's top and foot once, five sizes and kinds pasted together. "
           "Each cable has its own wheel, kind and thickness", order=939)
def motion_cable_list(ctx):
    import json

    import bpy
    from mathutils import Vector

    from ...blender import build, ground_cable_example as EX, paths, paths_ground
    scene = ctx.fresh(os.path.join(DATA, EX.MODEL), quality="draft")
    root = build.model_roots(scene)[0]

    def click(ob, p):
        return ob.name, tuple(root.matrix_world @ Vector(p))

    x, z, radius = EX.WHEEL
    picks = [click(EX.wheel(scene, y), (x, y, z + radius)) for y, _, _ in EX.LANES]
    picks += [click(EX.named(scene, "CABLE GUIDE"), p) for p in (EX.TOP, EX.FOOT)]
    sizes = "100 Power; 120 Power; 60 Data; 120 Power; 100 Power"
    result = bpy.ops.fresing.ground_bundle(picks=json.dumps(picks), sizes=sizes)
    _check("FINISHED" in result and len(paths_ground.lays(scene)) == 1, "The list did not make one guide")
    its = paths_ground.cables_of(scene, paths_ground.lays(scene)[0])
    _check(len(its) == 5, "The guide did not get all five cables")
    for it, (y, diameter, kind) in zip(its, EX.LANES):
        _check(it.cable_kind == kind and abs(it.diameter - diameter) < 1e-6 and paths._wheels(it)[0].part == EX.wheel(scene, y),
               f"Check the wheel, kind and diameter of {it.name} in the list")
    return "Five cables through one guide in wheel order"


@line("motion.film_notes", "Film notes follow the boom", "0.2.759", (F,),
      what="Leave a note halfway through the lift, lengthen the step, find the note and answer it", order=926)
def film_notes(ctx):
    import tempfile

    import bpy

    from ...blender import animation, review_notes
    from ...blender.lessons import crane

    sc = ctx.fresh(CRANE_A)
    _boom_joint(sc)
    crane._animation(sc)
    crane._step(sc)
    crane._build(sc)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "lift.blend"))
        sc = bpy.context.scene
        sc.frame_set(26)
        a = animation.active(sc)
        _check(bpy.ops.fresing.film_note(text="Too fast here") == {"FINISHED"}, "Could not keep a film note")
        note = review_notes.read(sc)[0]
        animation.clear_keys(sc)
        a.blocks[0].duration = 4
        animation.bake(sc, a)
        for action in ("open", "fix", "start", "fixed", "close"):
            result = bpy.ops.fresing.film_answer(key=note["id"], action=action, who="me" if action == "fix" else "")
            _check(result == {"FINISHED"}, f"Could not {action} the film note")
        _check(sc.frame_current == 51, f"The note moved to frame {sc.frame_current}, expected 51")
        _check(review_notes.read(sc)[0]["state"] == "closed", "The note is still open")
        bpy.ops.wm.read_homefile(use_empty=True)
    return "Note moved from frame 26 to 51 and closed"


@line("motion.changes", "Review changes on the crane", "0.2.759", (F,), order=928,
      what="Accept a limit, try the old value, take the change back and put it back again")
def changes(ctx):
    import tempfile
    import bpy
    from ...blender import review_proposals as P, ui_review_changes as tab
    from ...blender.lessons import crane

    sc = ctx.fresh(CRANE_A)
    _boom_joint(sc)
    crane._trolley(sc)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "changes.blend"))
        sc = bpy.context.scene
        card = P.waiting(P.example(sc))[-1]
        old = sc.fresing.joints["Trolley"].slide_max
        _check(bpy.ops.fresing.proposal_accept(card=card["id"]) == {"FINISHED"}, P.S["said"])
        rid = card["records"][0]["id"]

        def press(action, key=""):
            result = bpy.ops.fresing.review_changes(action=action, key=key)
            _check(result == {"FINISHED"}, tab.S["said"] or action)
            return sc.fresing.joints["Trolley"].slide_max

        _check(abs(press("open") - 1.5) < 1e-6, "The new limit is missing")
        _check(abs(press("before", rid) - old) < 1e-6, "Before did not show the old limit")
        press("back")
        press("take", rid)
        _check(abs(press("yes") - old) < 1e-6, "Take back lost the old limit")
        press("put", rid)
        _check(abs(press("yes") - 1.5) < 1e-6, "Put back lost the new limit")
        bpy.ops.wm.read_homefile(use_empty=True)
    return "The old and new trolley limits both came back"


@line("motion.film_ai", "Ask my AI to look", "next", (F,),
      what="Read a local answer twice on the practice crane and keep one film note", order=923)
def film_ai(ctx):
    import tempfile
    import bpy
    from ...blender import review_ai, review_notes
    from ...blender.lessons import crane
    from ...core import review_ai as question

    sc = ctx.fresh(CRANE_A)
    _boom_joint(sc)
    crane._animation(sc)
    crane._step(sc)
    if not review_ai.available(sc):
        return "Film AI is switched off"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "lift.blend"))
        for _ in range(2):
            q = review_ai.prepare(sc)
            _check(not q["pictures"], "Pictures need separate permission")
            review_ai.receive(sc, question.encode(dict(request=q["data"]["request"], remarks=[
                dict(frame=1, thing="film", what="Check the boom", why="Is the start visible?")])))
        _check(len([n for n in review_notes.read(sc) if n["source"] == "ai:film"]) == 1, "Expected one AI note")
        bpy.ops.wm.read_homefile(use_empty=True)
    return "Two local answers left one note"


@line("motion.film_remarks", "Look through my film", "0.2.759", (F,),
      what="Check a crane film twice and make sure its long pause gets just one note", order=928)
def film_remarks(ctx):
    import tempfile
    import bpy
    from ...blender import animation, review_notes, review_remarks
    from ...blender.lessons import crane

    sc = ctx.fresh(CRANE_A)
    _boom_joint(sc)
    crane._animation(sc)
    crane._step(sc)
    a = animation.active(sc)
    a.tail = 5
    animation.bake(sc, a)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "check.blend"))
        sc = bpy.context.scene
        sc.frame_set(12)
        for _ in range(2):
            list(review_remarks.scan(sc))
        rows = [n for n in review_notes.read(sc) if n["source"] == "app:pause"]
        _check(len(rows) == 1 and abs(rows[0]["end"] - rows[0]["start"] - 5) < .05, "Expected one five-second pause")
        _check(sc.frame_current == 12, "The film did not return to its starting frame")
        bpy.ops.wm.read_homefile(use_empty=True)
    return "One pause, one note in two passes"


@line("motion.colleague_notes", "Film notes in a shared folder", "next", (F,),
      what="Two writers add notes at the same time. Read them back, including a note after an interrupted write.",
      order=928)
def colleague_notes(ctx):
    import tempfile
    from concurrent.futures import ThreadPoolExecutor

    from ...core import review_notes as notes, review_store as store

    # Only the review store runs on the two threads. No Blender calls.
    share = os.environ.get("FRESING_REVIEW_SHARE")
    with tempfile.TemporaryDirectory(prefix="Film Å ", dir=share or ctx.work) as folder:
        writers = [store.Store(folder, dict(store.new_writer(), name=name)) for name in ("Åsa", "Zoë")]
        writers[0].make()
        moment = notes.anchor([], .4)
        at = dict(anim=None, t0=.4, t1=.4, a=moment, b=moment)

        def write(st):
            for i in range(12):
                if i == 6:
                    with open(st.my_file, "ab") as f:
                        f.write(b'{"e":"note"')
                key = store.new_id("n-" + st.who["id"])
                st.append("note", key, dict(scene="demo", source="me", text=f"Check {i}", at=at, links=[]))

        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(write, writers))
        for st in writers:
            result = st.read()
            rows = notes.fold(result.lines, st.owner().get("id"), "demo")
            expected = {(w.who["name"], f"Check {i}") for w in writers for i in range(12)}
            _check(len(rows) == 24 and {(n["by"], n["text"]) for n in rows} == expected,
                   "A writer lost a film note in the shared folder")
            _check(len(result.left_out) == 2, "Expected two incomplete lines to be left out")
    where = "chosen share folder" if share else "local disk only"
    return f"Two writers, 24 notes, two broken lines left out ({where})"


@line("motion.train_work", "Leave two wagons, draw clear and couple again", "0.2.759", (F,),
      what="Check that the wagons stay put, the locomotive comes back to the buffers and Stop removes the moving parts", order=939)
def motion_train_work(ctx):
    import bpy
    from ...blender import animation, rail_drive, rail_work, rail_work_parts
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    item, _, _ = rail_drive.set_up_test(scene, wagons=2)
    a = rail_work.tour_example(scene, item)
    scene.fresing.animations_index = len(scene.fresing.animations)-1
    _, wagon = rail_drive.cars(scene, item)[:2]
    _update()
    before = wagon.matrix_world.translation.copy()
    warnings = animation.bake(scene, a)["warnings"]
    _check(not warnings, " ".join(warnings))
    away, back = rail_work.check_example(scene)
    scene.frame_set(animation.frame_of(a, a.blocks[-1].start))
    _check((wagon.matrix_world.translation-before).length < .003, "The standing wagon moved")
    _check(away > 5.9 and back < .003, "The locomotive missed its wagon")
    animation.clear_keys(scene)
    _check(not any(rail_work_parts.BASE in ob for ob in scene.objects), "The coupling stayed on after Stop")
    return f"Drew clear by {away:.2f} m and came back within {back*1000:.1f} mm"
