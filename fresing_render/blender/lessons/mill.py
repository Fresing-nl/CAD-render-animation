"""The mill lesson (task 0230): the test mill cuts a slot – axes, bit, workpiece, raw steel, chips, a close-up camera,
the cut as an animation, Build and a picture of the cut, and the machine taken apart (task 0480i). 14 steps.

The test tour's set "Milling a slot" runs these steps (``tour.build_mill``): its stops (cut faces, chips) show what the
lesson made. Each ``do`` is the button's own call; a click on the model (the bit, the block) is the selection the
button reads.
"""

from __future__ import annotations

import bpy

from ...core import cnc_run
from ..lesson import METRIC_NOTE, Lesson, Step, import_model, lesson, own_jobs

STOCK = "STOCK 200x200x40"
BIT = "END MILL D10"
AXES = (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (-1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1)))
SLOT = (("Z", 0.0, 0.8, -25.0), ("X", 0.8, 1.6, 60.0))      # joint, start s, seconds, to mm: plunge, then along X
# task 0446 (B6 row 7): the cut stays 2.4 s – a lesson's video, and the set's stops count its chips and faces – and the
# card says how much faster than a real cut it is. Task 0530 (C5): the card shows the real cut's feed per tooth and
# depth per pass. A Ø10 4-flute solid carbide end mill, a full slot in steel (S235 / C45): cutting speed 120 m/min (the
# app's own steel value, core/toolpath.MATERIALS; tool makers give 150-220 m/min for coated mills in carbon steel –
# Tungaloy, GARANT / Hoffmann – a plain shop mill runs lower), 0.05 mm per tooth (GARANT's 10 mm listings: 0.05-0.065
# mm for slot milling in steel < 900 N/mm²), 5 mm per pass (0.5 x D for a general end mill; special slot mills go to
# 2 x D): 3,820 rpm, 760 mm/min, 5 passes, about 37 s.
REAL = cnc_run.lesson_cut(diameter=10.0, flutes=4, vc=120.0, fz=0.05, depth=25.0, pass_depth=5.0, length=60.0)
REAL_PASS_MM, REAL_FEED, REAL_SECONDS = REAL["pass_depth"], REAL["feed"], REAL["seconds"]
SPEED_UP = round(REAL_SECONDS / sum(seconds for _a, _s, seconds, _t in SLOT))
SCENE = "Close-up"
ANIM = "Mill a slot"


def _tour():
    from .. import tour
    return tour


def _machining():
    from .. import machining
    return machining


def _look_is(scene, look: str) -> bool:
    from .crane import _look_is as look_is
    return look_is(scene, look)


def _slides(scene) -> int:
    """How many of the three axes have a slide joint."""
    from .crane import joint_on
    return sum(1 for _n, part, _d in AXES if joint_on(scene, part, "SLIDE") is not None)


def _sign(scene, part: str, d) -> float:
    """cos of the angle between the axis joint of ``part`` and the lesson's direction ``d`` (0 without a joint)."""
    from mathutils import Vector

    from .. import joints
    from .crane import joint_on
    j = joint_on(scene, part, "SLIDE")
    return 0.0 if j is None else joints.axis_world(j)[1].dot(Vector(d))


def _axes_right(scene) -> bool:
    """The three slide joints, each pointing as the lesson says (task 0446, pilot 1: an axis across or backwards made
    the cut's steps move the wrong way)."""
    return all(_sign(scene, part, d) > 0.98 for _n, part, d in AXES)


def _covers_part(scene) -> bool:
    from .. import build, waycover
    base = waycover.TEST_MILL_COVERS[0][1]
    return any(str(o.get(build.PROP_NAME, "")).startswith(base + " ") for o in scene.objects)


def _covers(scene) -> bool:
    """The test mill's Y way covers follow the Y joint (B5 row 5: they stood still and the saddle ran into them)."""
    return len(scene.fresing.waycovers) > 0 or not _covers_part(scene)


def _axes_done(scene) -> bool:
    return _axes_right(scene) and _covers(scene)


def _axes_why(scene) -> str:
    from .crane import joint_on
    for name, part, d in AXES:
        j = joint_on(scene, part, "SLIDE")
        if j is None:
            continue
        c = _sign(scene, part, d)
        if c < -0.98:
            return (f"'{j.name}' points the other way: click Flip (beside Axis, 4 Motion > Joints > Set-up) – or Do "
                    "it for me")
        if c <= 0.98:
            return (f"'{j.name}' does not run along the machine's {name} axis: click a flat face square to the way "
                    f"it moves (the eyedropper beside Axis, 4 Motion > Joints > Set-up) – or Do it for me")
    return ""


def _set_up_covers(scene) -> None:
    """The Y way covers on the user's own Y joint, once the three axes are right (what ``tour._xyz`` does for the other
    mill sets; ``waycover.set_up_test_mill``)."""
    from .. import waycover
    from .crane import joint_on
    if len(scene.fresing.waycovers) or not _axes_right(scene) or not _covers_part(scene):
        return
    y = joint_on(scene, AXES[0][1], "SLIDE")
    waycover.set_up_test_mill(scene, axis=y.name)


def _axes(scene):
    """Do it for me: the three slides (a joint the user made pointing another way gets the lesson's direction), then
    the Y way covers."""
    from mathutils import Vector

    from .. import joints
    from .crane import joint_on
    t = _tour()
    for name, part, d in AXES:
        j = joint_on(scene, part, "SLIDE")
        if j is None:
            o = t._ob(scene, part)
            joints.create(scene, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
        elif _sign(scene, part, d) <= 0.98:
            joints.set_axis(scene, j, joints.axis_world(j)[0], Vector(d))
    _set_up_covers(scene)


def _need_library():
    from ...core import machining as mcore
    if not mcore.available():
        raise RuntimeError("the Manifold library did not load: run Install.bat again")


def _bit(scene):
    _need_library()
    # The exercise uses just the flat end mill. Remove an accidental second
    # cutter from the list, leaving the part itself in the model.
    m = _machining()
    for i in reversed(range(len(m.settings(scene).bits))):
        if m.settings(scene).bits[i].obj != _tour()._ob(scene, BIT):
            m.remove_bit(scene, i)
    if m.bits(scene):
        return
    res = bpy.ops.fresing.mill_add_bit()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Use as bit returned {res}")


def _workpiece(scene):
    _need_library()
    if _machining().settings(scene).workpiece != _tour()._ob(scene, STOCK):
        res = bpy.ops.fresing.mill_set_workpiece()
        if res != {"FINISHED"}:
            raise RuntimeError(f"Use as workpiece returned {res}")
    _tour()._hide_finished(scene)                     # the finished part lies on the block (the More text says so)


IN_THE_WAY = ("FINISHED PART", "BALL MILL D6")


def _in_the_way_hidden(scene) -> bool:
    from .. import build, logic
    bits = {ob.name for _it, ob in _machining().bits(scene)}
    return not any(ob.get(build.PROP_NAME) in IN_THE_WAY and ob.name not in bits and not logic.is_hidden(ob)
                   for ob in scene.objects)


def _workpiece_done(scene) -> bool:
    """The block is the workpiece and the finished part and the second bit are hidden (B6 row 3: the user's own Use as
    workpiece left FINISHED PART inside the block – stripes after the cut)."""
    return _machining().settings(scene).workpiece == _tour()._ob(scene, STOCK) and _in_the_way_hidden(scene)


def _hide_in_the_way(scene) -> None:
    """The user set the workpiece: the lesson hides the finished part and the second bit (as its More text says)."""
    if _machining().settings(scene).workpiece is not None and not _in_the_way_hidden(scene):
        _tour()._hide_finished(scene)


def _stock_group(scene):
    stock = _tour()._ob(scene, STOCK)
    return scene.fresing.groups.get(stock.get("fr_group", ""))


def _pick_group(scene) -> None:
    """The block's group picked in 3 Looks' list (B6 row 12: the step pointed at More materials… while another group
    was picked, and Raw steel went to that one)."""
    g = _stock_group(scene)
    if g is not None:
        scene.fresing.groups_index = scene.fresing.groups.find(g.name)


def _raw(scene):
    g = _stock_group(scene)
    if g is None:
        raise RuntimeError("the block has no material group")
    _pick_group(scene)                                # (the block's group picked in the list)
    g.material = "steel_raw"                          # (Ready-made material… > Raw steel, mill scale)


def _raw_why(scene) -> str:
    g = _stock_group(scene)
    s = scene.fresing
    if g is None or not 0 <= s.groups_index < len(s.groups) or s.groups[s.groups_index].name == g.name:
        return ""
    other = s.groups[s.groups_index]
    if other.material == "steel_raw":
        return f"Raw steel went to '{other.name}': pick '{g.name}' (the block's group) in the list first"
    return ""


def _chips(scene):
    _machining().settings(scene).chips = "FEW"


def _camera(scene):
    scene.fresing.view_frame = "SELECTION"            # (Frame: Selection – the block is selected)
    res = bpy.ops.fresing.camera_add(view="HIGH")
    if res != {"FINISHED"}:
        raise RuntimeError(f"Add camera returned {res}")


def _save(scene):
    res = bpy.ops.fresing.shot_save(name=SCENE)
    if res != {"FINISHED"}:
        raise RuntimeError(f"Save scene returned {res}")


def _anim_starts(scene) -> bool:
    """An animation that starts from a saved scene (task 0766, helper B: the + left Start scene "As the model is
    now" while the card said it starts from the saved scene)."""
    return any(a.start_shot for a in scene.fresing.animations)


def _pick_scene(scene):
    """ready: the saved scene is the one in use, so the + starts the new animation from it (the + takes the scene in
    use; saving a scene does not put it in use – the real-app lesson test found the + left Start scene empty)."""
    s = scene.fresing
    if s.shots.get(SCENE) is not None and s.active_shot not in s.shots:
        s.active_shot = SCENE


def _anim_why(scene) -> str:
    if len(scene.fresing.animations) and not _anim_starts(scene):
        return f"Not yet: its Start scene reads As the model is now – pick '{SCENE}' there"
    return ""


def _animation(scene):
    s = scene.fresing
    if s.shots.get(SCENE) is not None:
        s.active_shot = SCENE
    res = bpy.ops.fresing.anim_add()
    if res != {"FINISHED"}:
        raise RuntimeError(f"New animation returned {res}")
    a = s.animations[s.animations_index]
    a.name = ANIM
    a.tail, a.fps = 0.0, "25"
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _anim(scene):
    s = scene.fresing
    return s.animations.get(ANIM) or (s.animations[0] if len(s.animations) else None)


def _steps(scene):
    s = scene.fresing
    a = _anim(scene)
    s.animations_index = list(s.animations).index(a)
    from .crane import joint_on
    parts = {name: part for name, part, _d in AXES}
    dirs = {name: d for name, _part, d in AXES}
    for axis, start, seconds, to in SLOT:
        j = joint_on(scene, parts[axis], "SLIDE")          # the axis's joint, whatever the user called it
        if j is None:
            raise RuntimeError(f"no slide joint moves {parts[axis]}")
        joint = j.name
        s.joints_index = s.joints.find(joint)
        res = bpy.ops.fresing.block_add(kind="JOINT")
        if res != {"FINISHED"}:
            raise RuntimeError(f"Add step returned {res}")
        b = a.blocks[len(a.blocks) - 1]
        sign = 1.0 if _sign(scene, parts[axis], dirs[axis]) >= 0 else -1.0    # follows the joint's arrow
        b.joint, b.start, b.duration, b.easing = joint, start, seconds, "LINEAR"
        b.use_from, b.to_dist = True, sign * to * 0.001


def _joint_steps(scene) -> int:
    """Move joint steps on joints that exist."""
    names = {j.name for j in scene.fresing.joints}
    return sum(1 for a in scene.fresing.animations for b in a.blocks if b.kind == "JOINT" and b.joint in names)


def _cut_moves(scene) -> dict:
    """{axis: the world move (m, along the lesson's direction) of the cut's steps on that axis's joint}."""
    from .crane import joint_on
    out = {}
    for name, part, d in AXES:
        j = joint_on(scene, part, "SLIDE")
        if j is None:
            continue
        c = _sign(scene, part, d)
        moves = [b.to_dist * c for a in scene.fresing.animations for b in a.blocks
                 if b.kind == "JOINT" and b.joint == j.name]
        if moves:
            out[name] = moves
    return out


def _cut_done(scene) -> bool:
    """The plunge and the slot: a step that takes the head DOWN on Z and one that moves the table along X (task 0446,
    pilot 1: any two Move joint steps counted)."""
    m = _cut_moves(scene)
    return any(_plunge(v) for v in m.get("Z", ())) and any(_slot(v) for v in m.get("X", ()))


def _plunge(v: float) -> bool:
    """A plunge of about the card's 25 mm (task 0766, helper B: any move counted)."""
    return -0.040 <= v <= -0.010


def _slot(v: float) -> bool:
    """A slot of about the card's 60 mm (task 0766, helper B: To left at 390 mm counted – a cut off the block)."""
    return 0.040 <= abs(v) <= 0.090


def _cut_why(scene) -> str:
    m = _cut_moves(scene)
    if not m and _joint_steps(scene) == 0:
        return ""
    z, x = m.get("Z", ()), m.get("X", ())
    if not any(v < -0.005 for v in z):
        return "no step takes the head down on Z yet (Z −25 mm: with Z's arrow up, down is minus)"
    if not any(_plunge(v) for v in z):
        return "the Z step goes too far or not far enough: set its To to −25 mm"
    if not any(abs(v) > 0.01 for v in x):
        return "no step moves the table along X yet (X 60 mm)"
    if not any(_slot(v) for v in x):
        return "the X step goes too far or not far enough: set its To to 60 mm (the slot stays in the block)"
    return ""


def _build(scene):
    s = scene.fresing
    a = _anim(scene)
    s.animations_index = list(s.animations).index(a)
    res = bpy.ops.fresing.anim_build()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Build & play returned {res}")


STILL_LABEL = "Image: the cut (lesson, Draft)"


def _still(scene):
    """Current view in 7 Render queue at the end of the cut, as a Draft picture named as the lesson's (B1 row 7: a
    Final 1920 x 1080 picture the user never asked for held her time test up for 8 minutes)."""
    scene.frame_set(scene.frame_end)                  # the end of the cut (the time line's last frame)
    res = bpy.ops.fresing.queue_add(kind="STILL")
    if res != {"FINISHED"}:
        raise RuntimeError(f"Add to queue returned {res}")
    job = scene.fresing.queue[len(scene.fresing.queue) - 1]
    job.quality = "draft"
    job.label = STILL_LABEL


def _still_told(scene) -> str:
    jobs = [j for j in own_jobs(scene) if j.kind == "STILL"]
    if not jobs:
        return ""
    q = {"draft": "Draft", "preview": "Preview", "final": "Final", "best": "Best"}.get(jobs[-1].quality, "")
    return (f"A {q} picture of the cut is in the render queue (7 Render queue): Start queue renders it. It is "
            "the only job there – a time test you add later waits behind it.")


TAKE_APART = "Mill taken apart"    # task 0480i: the realistic take-apart the lesson makes (= tour.XV_MILL)


def _take_apart(scene):
    """Task 0480i: Fresing > Exploded views…: New, Kind Realistic take-apart, Explode – then together again (the view
    stays in the project; the window shows it again)."""
    from .. import xviews
    if bpy.ops.fresing.xv_new() != {"FINISHED"}:
        raise RuntimeError("New exploded view did not run")
    v = xviews.active_view(scene)
    v.name = TAKE_APART                               # (a double-click on its name in the window's list)
    v.kind = "REALISTIC"                              # (the Kind list)
    res = bpy.ops.fresing.xv_explode()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Explode returned {res}")
    xviews.reset(scene)                               # (Shown 0 %: together again)


def _taken_apart(scene) -> bool:
    return any(v.kind == "REALISTIC" for v in scene.fresing.exploded_views)


_SHOWN: dict = {}


def _show_take_apart(scene, t):
    """Show me: the mill comes apart piece by piece while the short move runs, then goes together again."""
    from .. import xviews
    if not _taken_apart(scene):
        return
    if t >= 1.0:
        if _SHOWN.pop("apart", False):
            xviews.reset(scene)
    else:
        xviews.show(scene, min(1.0, 2.0 * t))
        _SHOWN["apart"] = True


MILL = lesson(Lesson(
    "mill", "Milling a slot: the bit cuts the block",
    "Three slide axes, a bit and a workpiece, raw steel, chips, a close-up, the cut as an animation and a picture of it",
    [
        Step("import.step", "Import the model",
             "Import STEP… read the test mill: a table, a head, an end mill and a steel block, all standing still.",
             more="After you pick the file its import settings show – each colour as paint or material; Continue "
                  "reads it. Draft is quick for trying things; Normal for pictures.",
             do=import_model("mill"), done=lambda sc: sc.fresing.model_count > 0),
        Step("looks.light_look", "Pick a light look",
             "Product studio sets the background, the light and the floor in one click.",
             do=lambda sc: _tour()._look("PRODUCT"),
             done=lambda sc: _look_is(sc, "PRODUCT")),
        Step("joints.slide", "The axes: three slide joints",
             "Add slide joint three times, each time clicking a flat face square to the way the part moves: the "
             "saddle's front face (Y – then Flip, Y points to the back), the table's left end (X), the head's top (Z).",
             more="A flat face gives the direction straight out of it: click a face square to the way the part moves "
                  "(Flip turns an arrow round). Y points to the back, X to the left, Z up – on this machine the table "
                  "carries the block, so a positive X moves the tool to the right on the block, as on the machine. "
                  "Name them Y, X and Z: the steps of the cut move them. The way covers then follow Y by themselves. "
                  + METRIC_NOTE,
             parts=("Y.ASM", "X.ASM", "Z.ASM"), select=("Y.ASM",), do=_axes, done=_axes_done, why=_axes_why,
             nudge=_set_up_covers),
        Step("milling.cut", "The bit",
             "The end mill is selected. Use as bit (4 Motion > Milling): its shape is read from the part.",
             more="Click the bit itself, not its holder. The list shows what was read: flat end mill, 10 mm.",
             parts=(BIT,), select=(BIT,), do=_bit,
             done=lambda sc: [ob for _, ob in _machining().bits(sc)] == [_tour()._ob(sc, BIT)]),
        Step("milling.workpiece", "The workpiece",
             "The steel block is selected. Use as workpiece: from now on material disappears where the bit moves "
             "through it.",
             more="The test mill's finished part lies on the block and a second bit sits beside the first: the lesson "
                  "hides both once the block is the workpiece, or the bit would cut them too.",
             parts=(STOCK,), select=(STOCK,), do=_workpiece, done=_workpiece_done, nudge=_hide_in_the_way),
        Step("looks.materials", "Raw steel",
             "The block's group is picked in 3 Looks' list: give it Raw steel (mill scale) – the cut faces will look "
             "freshly machined.",
             more="More materials… (above Material) opens the Assets window: every look as a picture. The walls and "
                  "floor of the slot get the machined look by themselves.",
             parts=(STOCK,), do=_raw, why=_raw_why, ready=_pick_group,
             done=lambda sc: _stock_group(sc) is not None and _stock_group(sc).material == "steel_raw",
             point={"panel": "FRESING_PT_looks", "button": "fresing.materials"}),
        Step("milling.chips", "Chips",
             "Chips: Few. Chips fly off the bit while it cuts and land on the table and the block.",
             more="Few is quick; Realistic makes as many chips as the material removed would.",
             do=_chips, done=lambda sc: _machining().settings(sc).chips != "NONE"),
        Step("scene.camera", "A close-up camera",
             "The block is selected: Frame Selection, then 3/4 hero, high – a camera close on the block.",
             more="Whole model frames the whole machine; Selection only what is selected.",
             parts=(STOCK,), select=(STOCK,), do=_camera,
             done=lambda sc: sum(1 for o in sc.objects if o.get("fr_camera")) >= 2),
        Step("scene.save", "Save the scene",
             f"Save scene keeps the close-up, the look and what is hidden ('{SCENE}').",
             do=_save, done=lambda sc: len(sc.fresing.shots) > 0),
        Step("animation.add", "An animation",
             f"The + in 6 Animation makes an empty animation that starts from '{SCENE}', the scene you saved: "
             "its Start scene shows it.",
             do=_animation, done=_anim_starts, why=_anim_why, ready=_pick_scene),
        Step("animation.joint_step", "The cut: two steps",
             "Two Move joint steps: Z down 25 mm in 0.8 s (the plunge), then X 60 mm along in 1.6 s (the slot) – "
             f"about {SPEED_UP} x faster than a real cut, so the video stays short. A real cut: "
             f"{REAL['fz']:g} mm per tooth, {REAL_PASS_MM:g} mm depth per pass.",
             more=f"On a real machine a Ø10 four-flute carbide end mill in steel turns at {REAL['rpm']:,.0f} rpm "
                  f"({REAL['vc']:g} m/min) and moves {REAL['fz']:g} mm per tooth: {REAL_FEED:,.0f} mm/min. It cuts "
                  f"the 25 mm deep slot in {REAL['passes']} passes of {REAL_PASS_MM:g} mm: about {REAL_SECONDS} s. "
                  "Linear: the bit moves at one speed, as a machine does when it cuts. " + METRIC_NOTE,
             parts=(BIT,), do=_steps, done=_cut_done, why=_cut_why),
        Step("animation.build", "Build and play",
             "Build & play (top left): the bit plunges, cuts the slot, the chips fly and the block shows its cut.",
             do=_build, done=lambda sc: bool(sc.fresing.anim_baked), play=True),
        Step("queue.still", "A picture of the cut",
             "At the end of the time line: Current view in 7 Render queue adds a picture of the cut (the lesson's "
             "is a quick Draft); Start queue renders it.",
             do=_still, done=lambda sc: any(j.kind == "STILL" for j in own_jobs(sc)), told=_still_told,
             view=False,
             point={"panel": "FRESING_PT_queue", "button": "fresing.queue_add", "text": "Current view"}),
        Step("poses.realistic", "Take it apart",
             "Fresing > Exploded views…: New, Kind Realistic take-apart, Explode. Each piece finds its own way out – "
             "the screws first, then what they held – and leaves in its own part of the Shown slider.",
             more="Drag Shown from 0 % to 100 % to see the order. Click a piece: its row says its way and its part of "
                  "the slider; Leaves together with… makes two pieces leave as one, Keep in place keeps one where it "
                  "is.",
             do=_take_apart, done=_taken_apart, show=_show_take_apart,
             point={"panel": "FRESING_PT_poses", "button": "fresing.xv_window", "text": "Exploded views…"}),
    ]))
