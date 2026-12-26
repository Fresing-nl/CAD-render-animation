"""The winch lesson (task 0766): a deck winch's wire drawn over two sheaves on an A-frame that luffs, kept tight by the
winch, and a davit whose sheave hangs on a swivel head that turns to its wire as the davit slews; one lead motion
moves both and a Lead motion step builds the film. 12 steps, on two public test models side by side:
test_paths_a.step (winch drum, A-frame with SHEAVE 1 and SHEAVE 2, chute; tools/make_test_paths.py) and
test_swivel.step (deck davit, swivel head, sheave, hook block; tools/make_test_swivel.py), the davit 6 m beside the
winch (``arrange``).

Each step's ``do`` is the button's own call (``bpy.ops.fresing.…``), or for clicks on the model the function the clicks
end in (Add joint's click → ``joints.create``; Draw cable route's Enter → ``paths.draw_cable``). The test tour's set
"winch" (``tour_sets/winch.py``) runs these steps: View, Show me and Build it yourself make the same project.
"""

from __future__ import annotations

import math

import bpy

from ..lesson import Lesson, Step, lesson

SET = "winch"
PATHS_ROOT, SWIVEL_ROOT = "TEST.PATHS", "TEST.SWIVEL"
DAVIT_AT = (0.0, 6.0, 0.0)          # m: the davit model stands this far beside the winch (they share the origin)
AFRAME, DAVIT, HEAD = "A-FRAME.ASM", "DAVIT.ASM", "SWIVEL HEAD.ASM"
LUFF, DRUM_TURN, SLEW, SWIVEL = "A-frame luff", "Drum turn", "Slew", "Swivel"
WIRE = "Winch wire"                 # the drawn wire
DAVIT_WIRE = "Davit wire"
LUFF_TO = math.radians(12.0)        # the lead motion: the A-frame 12° forward …
SLEW_TO = math.radians(45.0)        # … then the davit 45° round
LEAD = "Winch and davit"
ANIM = "Winch at work"


def _tour():
    from .. import tour
    return tour


def _root(scene, name):
    from .. import build
    return next((o for o in build.model_roots(scene) if o.get(build.PROP_NAME) == name), None)


def _part(scene, name, root_name=None):
    """The first object named ``name`` (in the model ``root_name`` when given)."""
    from .. import build
    root = _root(scene, root_name) if root_name else None
    hits = sorted((o for o in scene.objects if o.get(build.PROP_NAME) == name
                   and (root is None or build.model_root_of(o) is root)),
                  key=lambda o: str(o.get(build.PROP_UID, o.name)))
    return hits[0] if hits else None


# ---------------------------------------------------------------------------------------------------------------------
# the two models side by side
# ---------------------------------------------------------------------------------------------------------------------

def arrange(scene) -> None:
    """The davit model 6 m beside the winch (both files have their origin at the same place): a new project and the
    import step call it, once (a davit already moved stays where it is)."""
    from mathutils import Vector
    root = _root(scene, SWIVEL_ROOT)
    if root is None or root.get("fr_lesson_placed"):
        return
    root.location = root.location + Vector(DAVIT_AT)
    root["fr_lesson_placed"] = True
    bpy.context.view_layer.update()


def _both(scene) -> bool:
    return _root(scene, PATHS_ROOT) is not None and _root(scene, SWIVEL_ROOT) is not None


def _import(scene):
    """Import STEP… of the winch, then of the davit (Draft), the davit put beside the winch."""
    from .. import tour
    for m in tour.SETS[SET].models:
        want = PATHS_ROOT if "paths" in m else SWIVEL_ROOT
        if _root(scene, want) is not None:
            continue
        res = bpy.ops.fresing.import_step(filepath=m, quality="draft")
        if res != {"FINISHED"}:
            raise RuntimeError(f"Import STEP returned {res}")
    arrange(scene)


# ---------------------------------------------------------------------------------------------------------------------
# joints
# ---------------------------------------------------------------------------------------------------------------------

def joint_of(scene, part: str, upright: bool | None = None):
    """The rotate joint that turns ``part`` (by name), however it was made; ``upright``: its axis stands (True) or lies
    (False)."""
    from .. import joints
    for j in scene.fresing.joints:
        if j.kind != "ROTATE" or not any(m.obj is not None and m.obj.get("fr_name") == part for m in j.members):
            continue
        if upright is None:
            return j
        try:
            z = abs(joints.axis_world(j)[1].normalized().z)
        except Exception:  # noqa: BLE001
            continue
        if (z > 0.95) == upright:
            return j
    return None


def _make(scene, name, parts, root_name, at_mm, axis):
    """Add joint (Rotate) clicked on the round face the part turns about: the joint through that axis."""
    from mathutils import Vector

    from .. import joints
    root = _root(scene, root_name)
    obs = [_part(scene, p, root_name) for p in parts]
    if root is None or None in obs:
        raise RuntimeError(f"the model has no {', '.join(parts)}: import it first")
    m = root.matrix_world
    with joints._batch(scene, objs=obs):
        j = joints.create(scene, "ROTATE", obs, m @ (Vector(at_mm) * 0.001),
                          (m.to_3x3() @ Vector(axis)).normalized(), name=name)
    return j


def _luff(scene):
    if joint_of(scene, AFRAME, upright=False) is not None:
        return
    _make(scene, LUFF, [AFRAME], PATHS_ROOT, LUFF_AT, LUFF_AXIS)
    j = joint_of(scene, AFRAME, upright=False)
    j.rot_min, j.rot_max, j.use_limits = math.radians(-15.0), math.radians(15.0), True


LUFF_AT, LUFF_AXIS = (3750.0, 0.0, 1825.0), (0.0, 1.0, 0.0)    # model mm: the hinge pins' line
OFF_MM = 15.0                       # a luff axis further than this from the pins' line is "off the pin's centre"


def luff_off_mm(scene) -> float:
    """How far (mm) the A-frame's luff axis lies from the hinge pins' line (task 0766, the independent tester: the pin
    shows only its flat end, and a flat face puts the axis where it is clicked, not in its middle)."""
    from mathutils import Vector

    from .. import joints
    j, root = joint_of(scene, AFRAME, upright=False), _root(scene, PATHS_ROOT)
    if j is None or root is None:
        return float("inf")
    m = root.matrix_world
    p = m @ (Vector(LUFF_AT) * 0.001)
    d = (m.to_3x3() @ Vector(LUFF_AXIS)).normalized()
    o, _dir = joints.axis_world(j)
    v = o - p
    return (v - d * v.dot(d)).length * 1000.0


def _luff_ok(scene) -> bool:
    return joint_of(scene, AFRAME, upright=False) is not None and luff_off_mm(scene) <= OFF_MM


def _luff_why(scene) -> str:
    flat = _flat_why(AFRAME, False)(scene)
    if flat:
        return flat
    if joint_of(scene, AFRAME, upright=False) is not None and luff_off_mm(scene) > OFF_MM:
        return (f"the axis is {luff_off_mm(scene):.0f} mm off the pin's centre: click the eyedropper beside Axis "
                "(4 Motion > Joints > Set-up), then the very middle of a hinge pin's end")
    return ""


def _drum(scene):
    if joint_of(scene, "WINCH DRUM") is not None:
        return
    _make(scene, DRUM_TURN, ["WINCH DRUM", "WIRE ON DRUM"], PATHS_ROOT, (1125.0, 0.0, 600.0), (0.0, 1.0, 0.0))


def _slew(scene):
    if joint_of(scene, DAVIT, upright=True) is not None:
        return
    _make(scene, SLEW, [DAVIT], SWIVEL_ROOT, (0.0, 0.0, 500.0), (0.0, 0.0, 1.0))
    j = joint_of(scene, DAVIT, upright=True)
    j.rot_min, j.rot_max, j.use_limits = math.radians(-90.0), math.radians(90.0), True


def _swivel_joint(scene):
    if joint_of(scene, HEAD, upright=True) is not None:
        return
    _make(scene, SWIVEL, [HEAD], SWIVEL_ROOT, (3000.0, 0.0, 3300.0), (0.0, 0.0, 1.0))


def _flat_why(part, upright):
    def why(scene) -> str:
        j = joint_of(scene, part)
        if j is not None and joint_of(scene, part, upright=upright) is None:
            return (f"'{j.name}' turns about the wrong axis: click the eyedropper beside Axis (4 Motion > Joints > "
                    f"Set-up), then the {'end of a hinge pin' if not upright else 'round post'} it turns about – or "
                    "Do it for me")
        return ""
    return why


def _wiggle(part, amount, upright=None):
    def show(scene, t):
        from .. import joints
        j = joint_of(scene, part, upright=upright)
        if j is not None:
            joints.set_value(j, amount * math.sin(math.pi * min(1.0, max(0.0, t))))
    return show


# ---------------------------------------------------------------------------------------------------------------------
# the winch's wire
# ---------------------------------------------------------------------------------------------------------------------

def wire(scene):
    """The cable that runs over both sheaves on the A-frame (drawn or read), or None."""
    from .. import paths
    for it in paths.items(scene):
        names = {c.name for c in it.contacts}
        if "SHEAVE 1" in names and "SHEAVE 2" in names:
            return it
    return None


def davit_wire(scene):
    """The cable that runs over the davit's sheave, or None."""
    from .. import paths
    for it in paths.items(scene):
        if any(c.name == "SHEAVE" for c in it.contacts):
            return it
    return None


def _active(scene, it) -> None:
    s = scene.fresing
    names = [c.name for c in s.cables]
    if it is not None and it.name in names:
        s.cables_index = names.index(it.name)


#: Draw cable route's clicks (model mm: where the ray starts, its direction, the part it must hit) – the wire on the
#: drum from the side, SHEAVE 1 from above, SHEAVE 2 from below, the chute from above (as the test tour's drawn rope)
CLICKS = ((((0.0, 0.0, 600.0), (1.0, 0.0, 0.0)), "WIRE ON DRUM"),
          (((4776.0, 0.0, 6000.0), (0.0, 0.0, -1.0)), "SHEAVE 1"),
          (((3750.0, 0.0, 1000.0), (0.0, 0.0, 1.0)), "SHEAVE 2"),
          (((6750.0, 0.0, 2500.0), (0.0, 0.0, -1.0)), "CHUTE"))


def clicks(scene) -> tuple:
    """The plain clicks of Draw cable route (``CLICKS``) as the tool makes them, with the CAD rope hidden meanwhile
    (the tool hides the part it will replace; the rope lies on the sheaves): ``(start, wheels)``."""
    import numpy as np
    from mathutils import Vector

    from .. import build, drawn, hover, logic, paths
    root = _root(scene, PATHS_ROOT)
    m = root.matrix_world
    rope = _part(scene, "WIRE ROPE", PATHS_ROOT)
    hidden = rope is not None and not rope.get(build.PROP_EXCLUDED) and not rope.get(drawn.REPLACED)
    if hidden:
        logic.set_visible_flags(rope, True)
    try:
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        got = []
        for (o, d), want in CLICKS:
            ray = (m @ (Vector(o) * 0.001), (m.to_3x3() @ Vector(d)).normalized())
            ob, index, loc, normal = hover.cast(scene, dg, *ray)
            if ob is None or ob.get(build.PROP_NAME) != want:
                raise paths.PathError(f"The lesson's click on '{want}' hit "
                                      f"{ob.get(build.PROP_NAME) if ob else 'nothing'}.")
            got.append((ob, index, loc, normal))
    finally:
        if hidden:
            logic.set_visible_flags(rope, False)
            bpy.context.view_layer.update()
    ob, index, loc, normal = got[0]
    return drawn.spot(ob, index, loc, normal), [(ob, np.array(loc), False) for ob, _, loc, _ in got[1:]]


def _draw(scene):
    """Draw cable route: the wire on the drum, SHEAVE 1, SHEAVE 2, the chute, Enter (a free end below the chute);
    then under the list a wire rope, Ø 16 mm."""
    from .. import paths
    if wire(scene) is not None:
        return
    start, wheels = clicks(scene)
    item, _notes = paths.draw_cable(scene, start, wheels, None, name=WIRE, look="ROPE", diameter=0.016)
    _active(scene, paths.find(scene, WIRE))


def _draw_why(scene) -> str:
    from .. import paths
    for it in paths.items(scene):
        names = {c.name for c in it.contacts}
        if ("SHEAVE 1" in names) != ("SHEAVE 2" in names):
            return f"'{it.name}' runs over one sheave only: Remove it and click both sheaves – or Do it for me"
    return ""


def _replaced(scene) -> bool:
    it = wire(scene)
    return it is not None and any(r.obj is not None and r.obj.get("fr_name") == "WIRE ROPE" for r in it.replaces)


def _replace(scene):
    """Click the CAD rope in the 3D view, then Replaces selected CAD part under the list."""
    _active(scene, wire(scene))
    rope = _part(scene, "WIRE ROPE", PATHS_ROOT)
    vl = bpy.context.view_layer
    for o in list(vl.objects.selected):
        o.select_set(False)
    rope.select_set(True)
    vl.objects.active = rope
    with bpy.context.temp_override(active_object=rope, object=rope, selected_objects=[rope]):
        res = bpy.ops.fresing.drawn_replace(target="CABLE")
    if res != {"FINISHED"}:
        raise RuntimeError(f"Replaces selected CAD part returned {res}")


def _tight(scene):
    from .. import paths
    it = wire(scene)
    _active(scene, it)
    paths.set_keep_tight(scene, it, True)


def _is_tight(scene) -> bool:
    it = wire(scene)
    return it is not None and bool(it.keep_tight)


# ---------------------------------------------------------------------------------------------------------------------
# the davit's wire on its swivel
# ---------------------------------------------------------------------------------------------------------------------

def _read(scene):
    """Select the davit's CAD wire, Add cable: read from the part, over the sheave into the hook block."""
    from .. import paths
    if davit_wire(scene) is not None:
        return
    ob = _part(scene, "WIRE", SWIVEL_ROOT)
    res = bpy.ops.fresing.cable_add(part=ob.name)
    if res != {"FINISHED"}:
        raise RuntimeError(f"Add cable returned {res}")
    s = scene.fresing
    it = s.cables[s.cables_index]
    if it.name != DAVIT_WIRE and paths.find(scene, DAVIT_WIRE) is None:
        it.name = DAVIT_WIRE
    it = davit_wire(scene)
    if it is not None and it.look != "ROPE":
        it.look = "ROPE"


def _sheave_row(scene):
    it = davit_wire(scene)
    return None if it is None else next((c for c in it.contacts if c.kind == "SHEAVE"), None)


def _on_swivel(scene) -> bool:
    c, it = _sheave_row(scene), davit_wire(scene)
    j = joint_of(scene, HEAD, upright=True)
    return c is not None and j is not None and c.swivel == j.name and bool(it.keep_tight)


def _swivel(scene):
    """Under the davit wire's list: the sheave's row, Swivel = the head's joint; Winch keeps it tight."""
    from .. import paths
    it = davit_wire(scene)
    _active(scene, it)
    c = _sheave_row(scene)
    c.swivel = joint_of(scene, HEAD, upright=True).name
    paths.set_keep_tight(scene, davit_wire(scene), True)


def _swivel_why(scene) -> str:
    c, it = _sheave_row(scene), davit_wire(scene)
    if c is None:
        return ""
    if c.swivel and it is not None and not it.keep_tight:
        return "tick Winch keeps it tight too: the wire's length changes by metres as the davit slews"
    if not c.swivel:
        return "pick the sheave's row in the davit wire's list, then Swivel: the swivel head's joint"
    return ""


# ---------------------------------------------------------------------------------------------------------------------
# one slider, then the film
# ---------------------------------------------------------------------------------------------------------------------

def _lead(scene):
    """Edit lead motions…: a new lead motion, the A-frame's luff and the davit's slew as its joints, their values typed,
    in two stages (the A-frame first, then the davit)."""
    s = scene.fresing
    res = bpy.ops.fresing.lead_new()
    if res != {"FINISHED"}:
        raise RuntimeError(f"New lead motion returned {res}")
    lm = s.lead_motions[s.lead_index]
    lm.name = LEAD
    lm.description = "The A-frame goes forward, then the davit slews out"
    for part, upright in ((AFRAME, False), (DAVIT, True)):
        s.lead_pick = joint_of(scene, part, upright=upright).name
        res = bpy.ops.fresing.lead_row_add()
        if res != {"FINISHED"}:
            raise RuntimeError(f"Add joint returned {res}")
    luff, slew = lm.rows[0], lm.rows[1]
    luff.v0_angle, luff.v1_angle, luff.stage = 0.0, LUFF_TO, 1
    slew.v0_angle, slew.v1_angle, slew.stage = 0.0, SLEW_TO, 2
    s.lead_overlap = 20.0
    res = bpy.ops.fresing.lead_stages()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Order by stages returned {res}")


def lead(scene):
    """The lead motion that moves both the A-frame and the davit (however it was named), or None."""
    luff, slew = joint_of(scene, AFRAME, upright=False), joint_of(scene, DAVIT, upright=True)
    if luff is None or slew is None:
        return None
    for lm in scene.fresing.lead_motions:
        names = {r.joint for r in lm.rows}
        if luff.name in names and slew.name in names:
            return lm
    return None


def _rows(scene):
    """(luff row, slew row) of the lesson's lead motion, either None."""
    lm = lead(scene)
    if lm is None:
        return None, None
    luff, slew = joint_of(scene, AFRAME, upright=False), joint_of(scene, DAVIT, upright=True)
    find = lambda j: next((r for r in lm.rows if r.joint == j.name), None)    # noqa: E731
    return find(luff), find(slew)


def _travel(r) -> float:
    return abs(r.v1_angle - r.v0_angle)


def _lead_ok(scene) -> bool:
    """Both joints, their travel as the card says (±1°), the slew in a later stage than the luff (task 0766, the
    independent tester: any lead motion with both joints counted)."""
    luff, slew = _rows(scene)
    return (luff is not None and slew is not None and slew.stage > luff.stage
            and abs(_travel(luff) - LUFF_TO) < math.radians(1.0) and abs(_travel(slew) - SLEW_TO) < math.radians(1.0))


def _lead_why(scene) -> str:
    luff, slew = _rows(scene)
    if luff is not None and slew is not None:
        if abs(_travel(luff) - LUFF_TO) >= math.radians(1.0):
            return f"the A-frame's row: from 0° to {math.degrees(LUFF_TO):g}°"
        if abs(_travel(slew) - SLEW_TO) >= math.radians(1.0):
            return f"the davit's row: from 0° to {math.degrees(SLEW_TO):g}°"
        if slew.stage <= luff.stage:
            return "give the davit's row stage 2: the A-frame goes first, then the davit slews"
        return ""
    for lm in scene.fresing.lead_motions:
        if len(lm.rows):
            return (f"'{lm.name}' needs both joints: pick the A-frame's luff and the davit's slew under Joints, each "
                    "with Add")
    return ""


def _slide(scene, t):
    lm = lead(scene)
    if lm is not None:
        lm.position = 0.0 if t >= 1.0 else 100.0 * math.sin(math.pi * max(0.0, t))


def film_step(scene):
    """(animation, step) of a Lead motion step of the lesson's lead motion, or None."""
    lm = lead(scene)
    if lm is None:
        return None
    for a in scene.fresing.animations:
        for b in a.blocks:
            if b.kind == "LEAD" and getattr(b, "lead", "") == lm.name:
                return a, b
    return None


def _film(scene):
    """6 Animation: New animation (named), Add step > Lead motion (your lead motion is picked), then Build & play."""
    s = scene.fresing
    lm = lead(scene)
    if film_step(scene) is None:
        if s.animations.get(ANIM) is None:
            res = bpy.ops.fresing.anim_add()
            if res != {"FINISHED"}:
                raise RuntimeError(f"New animation returned {res}")
            a = s.animations[s.animations_index]
            a.name = ANIM
            a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
        s.animations_index = list(s.animations).index(s.animations[ANIM])
        s.lead_index = list(s.lead_motions).index(lm)
        res = bpy.ops.fresing.block_add(kind="LEAD")
        if res != {"FINISHED"}:
            raise RuntimeError(f"Add step returned {res}")
        a = s.animations[ANIM]
        a.blocks[len(a.blocks) - 1].lead = lm.name
    a, _b = film_step(scene)
    s.animations_index = list(s.animations).index(a)
    res = bpy.ops.fresing.anim_build()
    if res != {"FINISHED"}:
        raise RuntimeError(f"Build & play returned {res}")


def _built(scene) -> bool:
    got = film_step(scene)
    return got is not None and scene.fresing.anim_baked == got[0].name


WINCH = lesson(Lesson(
    "winch", "Winch, sheaves and a moving end",
    "A deck winch's wire drawn over two sheaves on a luffing A-frame and kept tight, a davit sheave on a swivel, one "
    "lead motion that moves them, built into a film",
    [
        Step("import.step", "The winch and the davit",
             "Two models are in: a deck winch with an A-frame (two sheaves on it, a chute at the end) and, 6 m beside "
             "it, a small davit whose sheave hangs on a swivel head.",
             more="The winch's CAD wire is a simplified, stiff copy of the route: you draw a real one that runs. The "
                  "davit's wire you read from its CAD part. Draft quality is enough to learn on.",
             do=_import, done=_both),
        Step("joints.rotate", "The A-frame luffs: a rotate joint",
             "The A-frame is selected. Add rotate joint (4 Motion > Joints), then click the middle of a hinge pin's "
             "end – the round disc at the foot of a leg, seen from the side (zoom in): the A-frame tips forward and "
             "back with its two sheaves.",
             more="The pin itself is hidden in the leg; its end is a flat disc, and a flat face puts the axis where you "
                  "click – so click its middle. The limits (±15° here) keep the A-frame from tipping into the deck.",
             parts=(AFRAME, "HINGE PIN"), select=(AFRAME,), do=_luff, done=_luff_ok,
             why=_luff_why, show=_wiggle(AFRAME, math.radians(10.0), upright=False)),
        Step("joints.rotate", "The drum turns: a rotate joint",
             "The winch drum and the wire wound on it are selected. Add rotate joint, then click the drum's round "
             "barrel: the drum and its wire turn together.",
             more="The drawn wire starts on the wire on the drum: as the wire pays out, the drum turns with it.",
             parts=("WINCH DRUM", "WIRE ON DRUM"), select=("WINCH DRUM", "WIRE ON DRUM"), do=_drum,
             done=lambda sc: joint_of(sc, "WINCH DRUM") is not None),
        Step("paths.draw_cable", "Draw the wire's route",
             "Draw cable route (4 Motion > Cables and paths), then click the wire on the drum, SHEAVE 1 at the top of "
             "the A-frame, SHEAVE 2 low between its legs, the chute, and press Enter: the wire runs over both sheaves "
             "and hangs free past the chute.",
             more="Click a sheave on its rim, on the side the wire passes (on top of SHEAVE 1, under SHEAVE 2) – its "
                  "middle is its pin, which the wire does not touch. Click it again for "
                  "the other side. Under the list: Wire rope, Ø 16 mm (a thicker wire would bend tighter round SHEAVE 2 "
                  "than it may). The sheaves turn as it pays out.",
             parts=("WIRE ON DRUM", "SHEAVE 1", "SHEAVE 2", "CHUTE"), do=_draw, done=lambda sc: wire(sc) is not None,
             why=_draw_why),
        Step("flex.replace_cad", "The drawn wire replaces the CAD rope",
             "The old CAD wire rope is selected (the drawn wire lies over it, so a click would take the drawn one): "
             "click Replaces selected CAD part under the list – it hides for good, the drawn wire takes its place.",
             more="It stays hidden in pictures, the clash check and the web model; Show it again brings it back. Your "
                  "own CAD cable: select it in 2 Structure.",
             parts=("WIRE ROPE",), select=("WIRE ROPE",), do=_replace, done=_replaced,
             point={"panel": "FRESING_PT_cables", "button": "fresing.drawn_replace"}),
        Step("offshore.moving_cable", "The winch keeps it tight",
             "Tick Winch keeps it tight under the list: as the A-frame luffs, the drum pays out or hauls in, so the "
             "wire stays as long as drawn between drum and chute.",
             more="Without it the wire's length is fixed and the A-frame would pull it. The cable's speed joint then "
                  "follows the A-frame by itself – nothing to animate.",
             do=_tight, done=_is_tight, point={"panel": "FRESING_PT_cables", "prop": "keep_tight"}),
        Step("joints.rotate", "The davit slews: a rotate joint",
             "The davit is selected. Add rotate joint, then click the round post where it stands on the pedestal: "
             "the davit turns about the standing post.",
             parts=(DAVIT,), select=(DAVIT,), do=_slew, done=lambda sc: joint_of(sc, DAVIT, True) is not None,
             why=_flat_why(DAVIT, True), show=_wiggle(DAVIT, math.radians(30.0), upright=True)),
        Step("joints.rotate", "The swivel head turns: a rotate joint",
             "The swivel head is selected. Add rotate joint, then click the round shaft at the arm's tip it hangs on: "
             "the head turns about the standing shaft and rides along with the davit.",
             more="You never move this joint yourself: the wire turns it (two steps on). A click on the head selects "
                  "the whole davit (its sub-assembly): select the head in 2 Structure, or let the lesson do it.",
             parts=(HEAD,), select=(HEAD,), do=_swivel_joint, done=lambda sc: joint_of(sc, HEAD, True) is not None,
             why=_flat_why(HEAD, True)),
        Step("offshore.cables", "Read the davit's wire",
             "Click the davit's wire in the 3D view, then Add cable (Cables and paths): the app reads it from the CAD "
             "part – from the fairlead on the deck over the sheave into the hook block.",
             more="A cable read from CAD lays itself on everything it touches and turns its sheaves.",
             parts=("WIRE",), do=_read, done=lambda sc: davit_wire(sc) is not None,
             point={"panel": "FRESING_PT_cables", "button": "fresing.cable_add"}),
        Step("offshore.swivel", "The sheave turns to its wire",
             "In Cables and paths pick the davit's cable (named after the part it was read from), then the SHEAVE row "
             "in its list: Swivel = the swivel head's joint. Tick Winch keeps it tight too.",
             more="As the davit slews, the fairlead is seen from another side: the head turns so the wire comes in in "
                  "the sheave's plane. Keep it tight: the run from the fixed fairlead to the arm's tip changes by "
                  "metres.",
             parts=("SHEAVE",), do=_swivel, done=_on_swivel, why=_swivel_why,
             point={"panel": "FRESING_PT_cables", "prop": "swivel"}),
        Step("motion.lead_motions", "One slider moves both",
             "Lead motions on the top bar > Make one… (or Edit lead motions… once there is one): a new one, the "
             f"A-frame's luff and the davit's slew as its joints – luff 0 → {math.degrees(LUFF_TO):g}°, slew 0 → "
             f"{math.degrees(SLEW_TO):g}° – the slew's row in stage 2.",
             more="Drag its slider: the A-frame tips forward, the drum pays out, then the davit slews and its head "
                  "turns to the wire. Anyone can drag it later – also in the Client view.",
             parts=(AFRAME, DAVIT), do=_lead, done=_lead_ok, why=_lead_why, show=_slide),
        Step("animation.lead_motion_step", "Into a film: Build and play",
             f"In 6 Animation: + beside the animations (double-click its name and call it {ANIM}), then Add step > "
             "Lead motion – under Lead your slider is picked. Then Build & play.",
             more="The step plays the slider from 0 to 100 % over its seconds. The + beside the slider in the Lead "
                  "motions menu does the same in one click.",
             do=_film, done=_built, play=True),
    ], arrange=arrange))
