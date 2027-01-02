"""Hydraulic and electric cylinders (task 0013).

How a cylinder is built in Blender (all native: constraints and one simple-expression driver per
telescopic stage, so playback, background renders and files with scripts disabled need no add-on code):

    barrel carrier (the part the barrel's pin is in: machine side)
     └─ cylinder frame   empty on the barrel pin; Z = pin axis, X towards the rod pin (CAD pose)
         └─ barrel       empty, Locked Track (turns about Z so X aims at the rod pin)
             ├─ the barrel's subassemblies (re-parented, CAD parent remembered)
             ├─ rod      empty, Copy Location from the rod pin: slides along X, its eye on the pin
             │    └─ the rod's subassemblies
             └─ stage i  empty (telescopic), a driver slides it a share of the rod's travel
    rod carrier (the part the rod's pin is in: the moving part)
     └─ rod pin          empty on the rod pin (taken in the barrel pin's plane)

Follow mode is just that: whatever moves the rod carrier (a joint, a stack, a coupling, a motor), the
cylinder goes along, both eyes on their pins. Drive mode: the stroke is what the owner sets, and the
joint that moves the rod pin (the arm's) turns to match – worked out exactly from the triangle pivot,
barrel pin, rod pin (``core.cylinders.Drive``). The joint keeps its own value (angle or distance): poses,
saved scenes, the render queue and model updates need nothing new; a "Move cylinder" animation step
writes the joint's value on every frame from the stroke.

Ball ends (task 0857a, ``FRCylinder.ends`` = BALLS): the same empties, but the barrel points any way. It has no Locked
Track; a Damped Track takes its X to the other ball by the shortest turn from how it was drawn on the part its ball sits
in, so it never spins about its own line (a second one takes away the first one's 32-bit rounding: 0.005 mm on a 3 m rod
without it, below 0.001 with it). A **rod of one part** (``one_part``) is the "barrel" alone: its parts hang on the
barrel empty, the rod empty is only the mark of its other end, it has no stroke and follows only.
"""

from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Vector

from ..core import ball_ends as B
from ..core import cylinders as C
from ..core.words import plural
from . import ball_pick, build, joints, logic, own_chain
from ..core import units

KIND_FRAME, KIND_BARREL, KIND_ROD, KIND_PIN, KIND_STAGE = build.CYLINDER_KINDS
MOVERS = ("joint", KIND_BARREL, KIND_ROD, KIND_STAGE)       # empties that move what hangs on them
PROP = "fr_cylinder"


# ---------------------------------------------------------------------------
# lookups
# ---------------------------------------------------------------------------

def cylinders(scene):
    return scene.fresing.cylinders


def find(scene, name: str):
    return scene.fresing.cylinders.get(name)


def is_valid(c) -> bool:
    return (c.frame is not None and c.barrel_empty is not None and c.rod_empty is not None and c.pin is not None
            and c.barrel_empty.parent is c.frame and c.rod_empty.parent is c.barrel_empty)


def _objs(coll) -> list:
    return [r.obj for r in coll if r.obj is not None]


def barrel_objs(c) -> list:
    return _objs(c.barrel)


def rod_objs(c) -> list:
    return _objs(c.rod)


def stage_objs(c) -> list:
    return _objs(c.stages)


def members(c) -> list:
    return barrel_objs(c) + stage_objs(c) + rod_objs(c)


def empties(c) -> list:
    return [o for o in [c.rod_empty, *_objs(c.stage_empties), c.barrel_empty, c.frame, c.pin] if o is not None]


def cylinder_of_object(scene, ob):
    """The cylinder that moves ``ob`` directly (one of its barrel / rod / stage parts), or None."""
    p = ob.parent
    if p is None or p.get(build.PROP_KIND) not in (KIND_BARREL, KIND_ROD, KIND_STAGE):
        return None
    return find(scene, p.get(PROP, ""))


def cylinder_for_empty(scene, ob):
    if ob is None or ob.get(build.PROP_KIND) not in build.CYLINDER_KINDS:
        return None
    return find(scene, ob.get(PROP, ""))


def label(ob) -> str:
    return ob.get(build.PROP_NAME, ob.name)


def unique_name(scene, base: str) -> str:
    names = {c.name for c in scene.fresing.cylinders}
    if base not in names:
        return base
    n = 2
    while f"{base} {n}" in names:
        n += 1
    return f"{base} {n}"


def _update(scene=None) -> None:
    try:
        bpy.context.view_layer.update()
    except Exception:
        pass


# ---------------------------------------------------------------------------
# lengths and the stroke
# ---------------------------------------------------------------------------

def length_now(c) -> float:
    """Pin-to-pin length in the cylinder’s own metres, like its closed length and stroke."""
    if c.frame is None or c.pin is None:
        return 0.0
    frame = c.frame.matrix_world
    delta = c.pin.matrix_world.translation - frame.translation
    # The frame was rigid when the cylinder was made. Undo subsequent model scaling
    # on the difference, without subtracting two large transformed coordinates.
    return (frame.to_3x3().inverted_safe() @ delta).length


def length_cad(c) -> float:
    """Pin-to-pin length in the CAD pose (where the rod empty sits on the barrel's X axis)."""
    return float(c.rod_empty.matrix_basis.translation.x) if c.rod_empty is not None else 0.0


def stroke_now(scene, c) -> float:
    """How far the rod is out (m): pin-to-pin length minus the closed length."""
    j, _reason = arm_joint(scene, c) if c.mode == "DRIVE" else (None, "")
    if j is not None:
        try:
            return drive(scene, c, j).length_at(joints.get_value(j)) - c.closed_length
        except RuntimeError:
            pass
    return length_now(c) - (length_cad(c) if c.one_part else c.closed_length)


def reach_over(c, stroke: float) -> float:
    """Ball ends: how far the balls are out of its reach (m; > 0 too far apart, < 0 too near, 0 it fits)."""
    return B.beyond(stroke, c.full_stroke, c.one_part)


def reach_problem(c, stroke: float, at: str = "") -> str:
    """Ball ends: "'TIE ROD' is 3.2 mm too short: …" ('' when it fits)."""
    return B.reach_words(c.name, reach_over(c, stroke), c.one_part, at)


MOMENTS, MOST = 24, 96         # after a Build: moments of the film looked at – evenly spread, and at most with the steps'


def _moments(anim, frames: int) -> list[int]:
    """The frames a Build looks at: evenly spread, and every step's start, end and three between (a short move in a long
    film falls between the even ones). Past ``MOST`` the steps' own are thinned out evenly."""
    from . import animation
    n = min(MOMENTS, frames)
    even = {1 + round(i * (frames - 1) / max(1, n - 1)) for i in range(n)}
    own = {f for b in (anim.blocks if anim is not None else ()) if b.enabled and not animation.is_instant(b)
           for f in (animation.frame_of(anim, b.start + b.duration * k / 4.0) for k in range(5))
           if 1 <= f <= frames} - even
    own, room = sorted(own), MOST - len(even)
    if len(own) > room:
        own = [own[round(i * (len(own) - 1) / (room - 1))] for i in range(room)]
    return sorted(even | set(own))


def after_build(scene, anim, frames: int) -> list[str]:
    """What a Build says about ball ends: a rod too long or too short somewhere in the film, and one turned nearly right
    round, with the name, how much and at which frame (the worst of ``_moments``). Nothing at all is read in a project
    without ball ends."""
    names = [c.name for c in scene.fresing.cylinders if c.ends == "BALLS" and is_valid(c)]
    if not names or frames < 1:
        return []
    from . import clash
    here = (scene.frame_current, scene.frame_subframe)
    worst, turn = {}, {}
    with clash._Guard():
        try:
            for f in _moments(anim, frames):
                scene.frame_set(f)
                for name in names:
                    c = find(scene, name)
                    over = reach_over(c, length_now(c) - (length_cad(c) if c.one_part else c.closed_length))
                    if abs(over) > abs(worst.get(name, (0.0, 0))[0]):
                        worst[name] = (over, f)
                    a = ball_pick.turned_now(c)
                    if a > turn.get(name, (0.0, 0))[0]:
                        turn[name] = (a, f)
        finally:
            scene.frame_set(here[0], subframe=here[1])
    out = [B.reach_words(name, over, find(scene, name).one_part, f" at frame {f}") for name, (over, f) in worst.items()]
    out += [f"{B.turn_words(name, a)} (frame {f})" for name, (a, f) in turn.items() if B.turn_words(name, a)]
    return out


def outside_stroke(c, stroke: float) -> bool:
    if c.ends == "BALLS":
        return reach_over(c, stroke) != 0.0
    return stroke < -1e-5 or stroke > c.full_stroke + 1e-5


# ---------------------------------------------------------------------------
# drive mode: the arm's joint follows the stroke
# ---------------------------------------------------------------------------

def _mover_above(ob):
    """The nearest empty above ``ob`` (``ob`` itself included) that moves things: a joint's motion or a
    cylinder's barrel / rod / stage. None when nothing moves it."""
    p = ob
    seen = set()
    while p is not None and p.name not in seen:
        seen.add(p.name)
        if p.get(build.PROP_KIND) in MOVERS:
            return p
        p = p.parent
    return None


def _moved_by_above(ob):
    """``_mover_above`` with a mechanism's links too (task 0857a: an end on a four-bar's coupler)."""
    p = ob
    while p is not None:
        if p.get(build.PROP_KIND) in (*MOVERS, *build.LINKAGE_KINDS):
            return p
        p = p.parent
    return None


def tops_above(scene, c) -> list:
    """The names of the joints whose values move an end of ``c`` (followers as their leader), each once (task 0857a)."""
    out = []
    for ob in (c.frame.parent, c.pin.parent):
        m = _mover_above(ob)
        while m is not None:
            j = next((x for x in scene.fresing.joints if x.motion == m), None)
            if j is not None:
                out += [n for n in ([t.name for t in joints.tops(scene, j)] or [j.name]) if n not in out]
            m = _mover_above(m.parent)
    return out


def arm_joint(scene, c):
    """(joint, '') – the joint the stroke drives: the one that moves the rod pin – or (None, reason)."""
    if not is_valid(c):
        return None, "This cylinder is broken (one of its markers was deleted): remove it and add it again"
    if c.one_part:
        return None, "A rod of one part has no stroke: it only follows the two parts its ends sit in"
    from . import linkages
    mech = linkages.cylinder_mechanism(scene, c)
    if mech is not None:                      # pins on a mechanism's links (task 0014): drive its input joint
        j = linkages.input_joint(scene, mech)
        if j.follows:
            return None, f"'{j.name}' (drives '{mech.name}') follows '{j.follows}': it cannot be driven by the cylinder"
        if joints.is_motor(j):
            return None, f"'{j.name}' (drives '{mech.name}') is a motor: it cannot be driven by a cylinder"
        from . import loops
        if loops.is_worked(j):                # task 0857f
            return None, loops.why_not(scene, j) + ": this cylinder only follows"
        return j, ""
    mover = _mover_above(c.pin.parent)
    if mover is None:
        return None, ("Nothing moves the rod's pin yet: add a joint for the arm (Add rotate joint above), "
                      "then the cylinder follows it")
    if mover.get(build.PROP_KIND) != "joint":
        other = find(scene, mover.get(PROP, ""))
        who = f"cylinder '{other.name}'" if other is not None else "another cylinder"
        return None, f"The rod's pin moves with {who}: this cylinder can only follow"
    j = next((x for x in scene.fresing.joints if x.motion is mover), None)
    if j is None or not joints.is_valid(j):
        return None, "The joint that moves the rod's pin is broken: remove it and add it again"
    if j.follows:
        return None, f"'{j.name}' follows '{j.follows}': it cannot be driven by the cylinder too"
    from . import loops
    if loops.is_worked(j):                    # task 0857f
        return None, loops.why_not(scene, j) + ": this cylinder only follows"
    if joints.is_motor(j):
        return None, f"'{j.name}' is a motor: it cannot be driven by a cylinder"
    if _mover_above(c.frame.parent) is not _mover_above(j.frame.parent):
        return None, (f"The barrel's pin does not stay put relative to '{j.name}': drive mode needs the barrel's "
                      "pin on the part the arm turns on")
    if c.ends == "BALLS":                     # balls point any way: the triangle need not be flat (core Drive's dz)
        return j, ""
    _o, pin_axis = frame_axis(c)
    _jo, j_axis = joints.axis_world(j)
    if j.kind == "ROTATE" and not C.parallel(pin_axis, j_axis):
        return None, f"'{j.name}' does not turn about the pins' direction: drive mode needs that"
    if j.kind == "SLIDE" and abs(pin_axis.dot(j_axis)) > math.sin(C.PARALLEL_TOL):
        return None, f"'{j.name}' slides along the pins' direction: the cylinder cannot push it"
    return j, ""


def frame_axis(c) -> tuple[Vector, Vector]:
    m = c.frame.matrix_world
    return m.translation.copy(), (m.to_3x3() @ Vector((0, 0, 1))).normalized()


def drive(scene, c, j=None) -> C.Drive:
    """The stroke-to-joint geometry, read from the model (any pose: what it uses moves rigidly)."""
    if j is None:
        j, reason = arm_joint(scene, c)
        if j is None:
            raise RuntimeError(reason)
    from . import linkages
    mech = linkages.cylinder_mechanism(scene, c)
    if mech is not None and linkages.input_joint(scene, mech) == j:
        return linkages.Drive(scene, mech, c.frame.matrix_world.translation.copy(), c.frame.parent,
                              c.pin.matrix_world.translation.copy(), c.pin.parent, aside=c.ends == "BALLS")
    fw = j.frame.matrix_world.inverted()
    mw = j.motion.matrix_world.inverted()
    b = fw @ c.frame.matrix_world.translation               # barrel pin: fixed relative to the joint's frame
    r0 = mw @ c.pin.matrix_world.translation                 # rod pin: fixed on the joint's motion (= frame at 0)
    try:
        return C.Drive(j.kind, tuple(b), tuple(r0))
    except ValueError as exc:
        raise RuntimeError(f"Drive mode is not possible: {exc}") from exc


def joint_value_for_stroke(scene, c, stroke: float, j=None) -> float:
    d = drive(scene, c, j)
    return d.value_for(c.closed_length + stroke)


def set_stroke(scene, c, stroke: float) -> float:
    """Move the arm so the rod is out by ``stroke`` (m): never beyond 0 … full stroke (also when the arm joint has
    no limits), and within the arm joint's limits. Returns the stroke."""
    j, reason = arm_joint(scene, c)
    if j is None:
        raise RuntimeError(reason)
    stroke = min(max(float(stroke), 0.0), max(0.0, c.full_stroke))
    joints.set_value(j, joint_value_for_stroke(scene, c, stroke, j))
    _update(scene)
    return drive(scene, c, j).length_at(joints.get_value(j)) - c.closed_length


def sync_limits(scene, c) -> str:
    """Drive mode: the arm joint's limits become what the cylinder allows (closed … fully out).
    Returns a message for the owner ('' when nothing changed)."""
    if c.mode != "DRIVE":
        return ""
    j, _reason = arm_joint(scene, c)
    if j is None:
        return ""
    try:
        lo, hi = drive(scene, c, j).values_for_range(c.closed_length, c.closed_length + c.full_stroke)
    except RuntimeError:
        return ""
    if j.kind == "ROTATE":
        j.rot_min, j.rot_max = lo, hi
    else:
        j.slide_min, j.slide_max = lo, hi
    j.use_limits = True
    joints.apply_limits(j, joints._model_size(scene))
    lo_t, hi_t = (joints.to_display(j.kind, v) for v in (lo, hi))
    unit = joints.unit_label(j.kind)
    return f"'{j.name}' now stops where the cylinder does: {lo_t:.1f}{unit} … {hi_t:.1f}{unit}"


def joint_changed(scene, j) -> None:
    """A joint's axis was flipped or moved, or its type changed: every cylinder that drives it sets the joint's
    limits again (the old ones were for the old direction)."""
    for c in scene.fresing.cylinders:
        if c.mode != "DRIVE" or not is_valid(c):
            continue
        jj, _reason = arm_joint(scene, c)
        if jj is not None and jj.name == j.name:
            sync_limits(scene, c)


def set_mode(scene, c, mode: str) -> str:
    """Follow the arm, or drive it by the stroke. Returns a message; RuntimeError when not possible."""
    if mode == "DRIVE":
        j, reason = arm_joint(scene, c)
        if j is None:
            raise RuntimeError(reason)
        drive(scene, c, j)                                   # raises with the reason when not possible
    c["mode"] = 1 if mode == "DRIVE" else 0                  # (no update callback: it would call us again)
    return sync_limits(scene, c)


# ---------------------------------------------------------------------------
# picking: pins and what they sit on
# ---------------------------------------------------------------------------

def _inside(ob, objs) -> bool:
    """True when ``ob`` is one of ``objs`` or inside one of them (CAD tree or real parents)."""
    names = {o.name for o in objs}
    p = ob
    while p is not None:
        if p.name in names:
            return True
        p = build.logical_parent(p)
    return any(joints._moved_by(ob, o) for o in objs)


def _round_face_on(ob, point: Vector, axis: Vector, tol: float) -> bool:
    """True when ``ob``'s mesh has a round face (hole or shaft) on the line through ``point`` along ``axis``."""
    me = ob.data if ob.type == "MESH" else None
    if me is None or "fr_axes" not in me:
        return False
    axes = me["fr_axes"]
    mw = ob.matrix_world
    for k in range(0, len(axes) - 6, 7):
        o = mw @ Vector(axes[k:k + 3])
        d = (mw.to_3x3() @ Vector(axes[k + 3:k + 6]))
        if d.length < 1e-9 or not C.parallel(d, axis):
            continue
        d.normalize()
        off = (point - o) - d * (point - o).dot(d)
        if off.length < tol:
            return True
    return False


def find_carrier(scene, point: Vector, axis: Vector, exclude: list):
    """The part a pin sits in when the click hit the cylinder itself: parts around the pin point with a hole
    or shaft on the pin's axis, the biggest one first (the bracket or arm rather than the pin)."""
    size = joints._model_size(scene)
    tol = max(1e-4, size * 0.002)
    best, best_vol = None, -1.0
    for ob in build.iter_parts(scene):
        if ob.type != "MESH" or not ob.visible_get():
            continue
        corners = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        lo = Vector(tuple(min(v[i] for v in corners) for i in range(3)))
        hi = Vector(tuple(max(v[i] for v in corners) for i in range(3)))
        if any(point[i] < lo[i] - tol or point[i] > hi[i] + tol for i in range(3)):
            continue
        if _inside(ob, exclude) or not _round_face_on(ob, point, axis, tol):
            continue
        mover = _mover_above(ob)
        if mover is not None and mover.get(build.PROP_KIND) != "joint":
            continue                                       # part of another cylinder: it moves itself
        vol = (hi - lo).x * (hi - lo).y * (hi - lo).z
        if vol > best_vol:
            best, best_vol = ob, vol
    return best


def joint_conflict(scene, objs, base, joint=None) -> str:
    """'' when a joint moving ``objs`` and sitting on ``base`` leaves every cylinder working, else the reason:
    - a subassembly that holds a cylinder's parts in CAD, while the cylinder hangs on pins outside it: the
      joint would not move the cylinder at all (its parts hang on the cylinder's markers);
    - a joint sitting on a cylinder's barrel or rod that moves that cylinder's own pin: a circle (Blender
      cannot work out which comes first)."""
    for c in scene.fresing.cylinders:
        if not is_valid(c):
            continue
        parts = members(c)
        carriers = [c.frame.parent, c.pin.parent]
        for ob in objs:
            if any(joints._is_cad_ancestor(ob, m) for m in parts) and not any(
                    p is not None and _inside(p, [ob]) for p in carriers):
                return (f"'{label(ob)}' holds cylinder '{c.name}', which hangs on its pins outside it: a joint on "
                        f"'{label(ob)}' would not move the cylinder. Give the arm the joint: the cylinder follows")
        if base is not None and (_inside(base, parts) or any(joints._moved_by(base, e) for e in empties(c))):
            moved = list(objs) + ([joint.motion] if joint is not None and joint.motion is not None else [])
            if any(p is not None and (_inside(p, list(objs)) or any(joints._moved_by(p, m) for m in moved))
                   for p in carriers):
                return (f"This joint would sit on cylinder '{c.name}' and move that cylinder's own pin: a circle. "
                        "Let it sit on the part the cylinder's barrel is pinned to")
    return ""


def check_parts(scene, barrel, rod, stages=(), cylinder=None, one_part: bool = False) -> str:
    """'' when these can make a cylinder (``one_part``: ``barrel`` is a rod of one part), else the reason."""
    if not barrel:
        return "Click the rod first" if one_part else "Pick the barrel first: select it, then press Barrel"
    if one_part and (rod or stages):
        return "A rod of one part has no barrel and no stages"
    if not rod and not one_part:
        return "Pick the rod first: select it, then press Rod"
    groups = (("rod" if one_part else "barrel", barrel), ("rod", rod), ("stage", stages))
    seen = {}
    for role, objs in groups:
        for ob in objs:
            if ob.get(build.PROP_KIND) not in build.MODEL_KINDS:
                return f"{ob.name} is not part of the model"
            if build.logical_parent(ob) is None:
                return "The whole model cannot be part of a cylinder: pick its barrel and rod inside it"
            if ob.name in seen:
                return f"'{label(ob)}' is picked as {seen[ob.name]} and as {role}: pick it once"
            seen[ob.name] = role
            j = joints.joint_of_object(scene, ob)
            if j is not None:
                return (f"'{label(ob)}' moves with joint '{j.name}': remove it from that joint first "
                        "(the cylinder moves it now)")
            other = cylinder_of_object(scene, ob)
            if other is not None and (cylinder is None or other.name != cylinder.name):
                return f"'{label(ob)}' is already part of cylinder '{other.name}'"
            from . import linkages
            mech = linkages.mechanism_of_object(scene, ob)
            if mech is not None:
                return (f"'{label(ob)}' is a link of mechanism '{mech.name}': pick the cylinder's own barrel and "
                        "rod (its pins go on the mechanism's arms)")
    every = [ob for _r, objs in groups for ob in objs]
    for ob in every:
        for other in every:
            if other is not ob and joints._is_cad_ancestor(other, ob):
                return (f"'{label(ob)}' is inside '{label(other)}': pick the barrel and the rod as separate "
                        "subassemblies (or parts)")
    return ""


FIXED_GAP = 0.004          # m: a part this close to the barrel (boxes) counts as fixed to it
FIXED_SMALL = 0.5          # a fixed part is at most this share of the barrel's own size (a ring, a fitting)


def fixed_parts(scene, barrel, rod) -> list:
    """Task 0495: the parts that sit fixed to the picked barrel in the same sub-assembly (a ring, a hose fitting) and
    would stay behind when the arm moves. Siblings of a barrel pick that are small beside it, touch it (or each other
    in a chain from it), are not picked, not on a joint, a cylinder or a mechanism, and not touching the rod."""
    from . import linkages, logic, tree_maps
    if not barrel:
        return []
    tree = logic.Tree()                                    # once: it walks the whole scene

    def box(objs):
        parts = []
        for ob in objs:
            if ob.get(build.PROP_KIND) == "part":
                parts.append(ob)
            parts += [d for d in tree.descendants(ob) if d.get(build.PROP_KIND) == "part"]
        lo_, hi_ = build.world_bounds(parts) if parts else ((0, 0, 0), (0, 0, 0))
        return Vector(lo_), Vector(hi_)

    taken = {o.name for o in list(barrel) + list(rod)}
    out: list = []
    with tree_maps.operation():
        for parent in {build.logical_parent(b) for b in barrel if build.logical_parent(b) is not None}:
            sibs = [o for o in tree_maps.children_recursive(parent)
                    if o.get(build.PROP_KIND) in build.MODEL_KINDS and build.logical_parent(o) is parent
                    and o.name not in taken and o.type in {"MESH", "EMPTY"}]
            mine = [b for b in barrel if build.logical_parent(b) is parent]
            lo, hi = box(mine)
            size = max((hi - lo).length, 1e-6)
            rod_box = box(list(rod)) if rod else None
            boxes = {}
            for o in sibs:
                boxes[o.name] = box([o])
            reach = [(lo, hi)]
            todo = list(sibs)
            grew = True
            while grew:
                grew = False
                for o in list(todo):
                    a, b = boxes[o.name]
                    if (b - a).length > FIXED_SMALL * size or not any(_touch(a, b, r0, r1) for r0, r1 in reach):
                        continue
                    if rod_box is not None and _touch(a, b, rod_box[0], rod_box[1]):
                        continue
                    if (joints.joint_of_object(scene, o) is not None or cylinder_of_object(scene, o) is not None
                            or linkages.mechanism_of_object(scene, o) is not None):
                        continue
                    todo.remove(o)
                    reach.append((a, b))
                    out.append(o)
                    grew = True
    return out


def _touch(a0, a1, b0, b1) -> bool:
    return all(a0[i] <= b1[i] + FIXED_GAP and b0[i] <= a1[i] + FIXED_GAP for i in range(3))


# ---------------------------------------------------------------------------
# building
# ---------------------------------------------------------------------------

def _frame_matrix(barrel_pin: Vector, rod_pin: Vector, pin_axis: Vector) -> Matrix:
    x, y, z = C.axis_frame(tuple(barrel_pin), tuple(rod_pin), tuple(pin_axis))
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = barrel_pin
    return m


def _place(ob, parent, world: Matrix, parent_world: Matrix | None = None) -> None:
    """Parent ``ob`` and put it at ``world``. A parent made a moment ago has no world matrix yet (Blender
    works it out at the next update): pass ``parent_world`` for it."""
    ob.parent = parent
    ob.matrix_parent_inverse = Matrix.Identity(4)
    pw = parent_world if parent_world is not None else (parent.matrix_world if parent is not None
                                                        else Matrix.Identity(4))
    ob.matrix_basis = pw.inverted() @ world


def _front_along(objs, frame_world: Matrix) -> float:
    """How far along the cylinder's axis the parts reach (the front end of a telescopic stage)."""
    inv = frame_world.inverted()
    tree_parts = _parts_of(objs)
    best = -math.inf
    for ob in tree_parts:
        for corner in ob.bound_box:
            best = max(best, (inv @ (ob.matrix_world @ Vector(corner))).x)
    return best


def _parts_of(objs) -> list:
    from . import logic
    tree = logic.cached_tree()                  # task 0488a: the kept part tree, not a walk of the whole scene
    out = []
    for ob in objs:
        if ob.get(build.PROP_KIND) == "part":
            out.append(ob)
        out += [d for d in tree.descendants(ob) if d.get(build.PROP_KIND) == "part"]
    return out


def _triangles(objs, frame_world: Matrix):
    """The parts' triangles in the cylinder's frame (numpy (n, 3, 3), metres)."""
    import numpy as np

    from . import logic
    inv = np.array(frame_world.inverted())
    out = []
    for ob in _parts_of(objs):
        me = ob.data if ob.type == "MESH" else None
        if me is None or not len(me.polygons):
            continue
        me.calc_loop_triangles()
        co = np.empty(len(me.vertices) * 3, dtype=np.float64)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        idx = np.empty(len(me.loop_triangles) * 3, dtype=np.int64)
        me.loop_triangles.foreach_get("vertices", idx)
        m = inv @ np.array(logic.world(ob))          # (also for a part disabled in viewports)
        pts = co @ m[:3, :3].T + m[:3, 3]
        out.append(pts[idx.reshape(-1, 3)])
    return np.concatenate(out) if out else np.zeros((0, 3, 3))


def _stage_driver(stage, frame, pin, share: float, length: float) -> None:
    """A telescopic stage slides ``share`` of the rod's travel: ``d * share - share * cad length`` with ``d`` the
    distance between the pins (a simple expression: no Python needed)."""
    for p, i in (("location", 0),):
        try:
            stage.driver_remove(p, i)
        except TypeError:
            pass
    fc = stage.driver_add("location", 0)
    for m in list(fc.modifiers):
        fc.modifiers.remove(m)
    drv = fc.driver
    drv.type = "SCRIPTED"
    var = drv.variables.new()
    var.name = "d"
    var.type = "LOC_DIFF"
    var.targets[0].id = frame
    var.targets[1].id = pin
    drv.expression = f"d * {share!r} - {share * length!r}"


def _new_empty(name, kind, collection, size, display, cyl_name):
    ob = joints._new_empty(name, kind, collection, size, display)
    ob[PROP] = cyl_name
    return ob


def _circle(scene, parts, carriers) -> str:
    """The cylinder that closes a circle: what ``carriers`` hang on, up through other cylinders, is one of ``parts``
    ('' none). Blender could not work out which of the two comes first."""
    names = {o.name for o in parts}
    todo, seen = [(ob, "") for ob in carriers], set()
    while todo:
        ob, via = todo.pop()
        while ob is not None and ob.name not in seen:
            seen.add(ob.name)
            if ob.name in names:
                return via
            if ob.get(build.PROP_KIND) in (KIND_BARREL, KIND_ROD, KIND_STAGE):
                other = find(scene, ob.get(PROP, ""))
                if other is not None:
                    via = other.name
                    todo.append((other.pin, via))
            ob = ob.parent
    return ""


def _check_circle(scene, parts, carriers) -> None:
    other = _circle(scene, parts, carriers)
    if other:
        raise RuntimeError(f"A circle: one end would sit on '{other}', and '{other}' sits on this one. Let one of the "
                           "two sit on a part that does not move with the other")


def _aim(aim, pin, ends: str) -> None:
    """What points the barrel at the other end."""
    if ends == "BALLS":
        for text in ("Aim at the rod pin", "Aim at the rod pin (what is left)"):
            con = aim.constraints.new("DAMPED_TRACK")
            con.name = text
            con.target = pin
            con.track_axis = "TRACK_X"
        return
    con = aim.constraints.new("LOCKED_TRACK")
    con.name = "Aim at the rod pin"
    con.target = pin
    con.track_axis = "TRACK_X"
    con.lock_axis = "LOCK_Z"


def _ball_frames(pb: Vector, pr: Vector) -> tuple[Matrix, Matrix]:
    """Where the two ends of a ball-ended cylinder stand (world): X from ball to ball."""
    if (pr - pb).length < 1e-3:
        raise RuntimeError("Both ends are at the same place: click the ball at one end, then the ball at the other")
    fw = Matrix(B.frame(tuple(pb), tuple(pr))).transposed().to_4x4()
    fw.translation = pb
    pw = fw.copy()
    pw.translation = pr
    return fw, pw


def _build(scene, name: str, barrel, rod, stages, frame_world: Matrix, pin_world: Matrix, barrel_carrier,
           rod_carrier, ends: str = "PINS", one_part: bool = False):
    """Make the empties and hang the parts on them (call in the CAD pose). Returns the new item."""
    s = scene.fresing
    show = s.show_joints
    size = joints._model_size(scene) * 0.02
    collection = (barrel_carrier.users_collection[0] if barrel_carrier.users_collection
                  else barrel[0].users_collection[0])
    length = (pin_world.translation - frame_world.translation).length
    frame = _new_empty(f"Cylinder {name}", KIND_FRAME, collection, size, "SPHERE", name)
    _place(frame, barrel_carrier, frame_world)
    pin = _new_empty(f"Cylinder {name} (rod pin)", KIND_PIN, collection, size, "SPHERE", name)
    _place(pin, rod_carrier, pin_world)
    aim = _new_empty(f"Cylinder {name} (barrel)", KIND_BARREL, collection, size * 3, "SINGLE_ARROW", name)
    _place(aim, frame, frame_world, frame_world)
    rod_e = _new_empty(f"Cylinder {name} (rod)", KIND_ROD, collection, size * 2, "PLAIN_AXES", name)
    _place(rod_e, aim, frame_world @ Matrix.Translation((length, 0.0, 0.0)), frame_world)
    _aim(aim, pin, ends)
    con = rod_e.constraints.new("COPY_LOCATION")
    con.name = "Eye on the rod pin"
    con.target = pin
    order = sorted(stages, key=lambda ob: _front_along([ob], frame_world))
    stage_es = []
    for i, (ob, share) in enumerate(zip(order, C.stage_shares(len(order)))):
        e = _new_empty(f"Cylinder {name} (stage {i + 1})", KIND_STAGE, collection, size, "PLAIN_AXES", name)
        _place(e, aim, frame_world, frame_world)
        _stage_driver(e, frame, pin, share, length)
        stage_es.append(e)
    for ob in (aim, rod_e, *stage_es):
        try:
            ob.hide_set(True)
        except RuntimeError:
            pass
    for ob in (frame, pin):
        try:
            ob.hide_set(not show)
        except RuntimeError:
            pass
    _update(scene)
    rod_world = frame_world @ Matrix.Translation((length, 0.0, 0.0))
    c = s.cylinders.add()
    c["name"] = name
    c["_old_name"] = name
    c.frame, c.pin, c.barrel_empty, c.rod_empty = frame, pin, aim, rod_e
    if ends == "BALLS":                       # (an older cylinder and one on pins store nothing new)
        c.ends = "BALLS"
        c.one_part = bool(one_part)
    for ob in barrel:
        joints._attach(ob, aim, frame_world)
        c.barrel.add().obj = ob
    for ob in rod:
        joints._attach(ob, rod_e, rod_world)
        c.rod.add().obj = ob
    for ob, e in zip(order, stage_es):
        joints._attach(ob, e, frame_world)
        c.stages.add().obj = ob
        c.stage_empties.add().obj = e
    s.cylinders_index = len(s.cylinders) - 1
    return c


def create(scene, barrel, rod, barrel_pin, rod_pin, name: str = "", stages=(), barrel_carrier=None,
           rod_carrier=None, ends: str = "PINS", one_part: bool = False):
    """A new cylinder. ``barrel_pin`` / ``rod_pin``: (origin, direction, clicked object) in the current pose,
    world space – the clicks on the two pins. ``ends`` "BALLS": the origins are the balls' middles (the directions do
    not matter); ``one_part``: ``barrel`` is a rod of one part, ``rod`` stays empty (always with ball ends).
    Returns (cylinder, notes); RuntimeError with the reason."""
    barrel = [ob for ob in barrel if ob is not None]
    rod = [ob for ob in rod if ob is not None]
    stages = [ob for ob in stages if ob is not None]
    reason = check_parts(scene, barrel, rod, stages, one_part=one_part)
    if reason:
        raise RuntimeError(reason)
    (ob_, db_, ref_b), (or_, dr_, ref_r) = barrel_pin, rod_pin
    return create_local(scene, barrel, rod, (joints._local_axis(ref_b, ob_, db_), ref_b),
                        (joints._local_axis(ref_r, or_, dr_), ref_r), name=name, stages=stages,
                        barrel_carrier=barrel_carrier, rod_carrier=rod_carrier, ends=ends, one_part=one_part)


def create_rod(scene, objs, end_a, end_b, name: str = ""):
    """A rod of one part (a tie rod, a stabiliser) between two ball ends. ``end_a`` / ``end_b``: (its middle, the part
    it sits in, or None: looked for), world space, the pose shown. The end on the part that stands still comes first:
    how the rod is drawn there says which way up it stays. Returns (cylinder, notes)."""
    ends = [end_a, end_b]
    if end_a[1] is not None and end_b[1] is not None and _mover_above(end_a[1]) is not None and _mover_above(end_b[1]) is None:
        ends.reverse()
    up = Vector((0, 0, 1))
    a, b = ((Vector(p), up, on if on is not None else objs[0]) for p, on in ends)
    return create(scene, objs, [], a, b, name=name, ends="BALLS", one_part=True, barrel_carrier=ends[0][1],
                  rod_carrier=ends[1][1])


def pose_objs(c):
    """Task 0488a: what an edit of the cylinder ``c`` reads – its pin carriers and the CAD parents of its parts – for
    ``own_chain.cad_pose``. Its own empties and parts are not given: they hang on the cylinder (``chain_reason`` would
    send every such edit the old way); with both carriers in their CAD pose the cylinder stands in its own. None (the
    whole model, the old way) in Drive mode: the arm's joint then follows the stroke."""
    if c is None or c.mode == "DRIVE" or c.frame is None or c.pin is None:
        return None
    objs = [c.frame.parent, c.pin.parent]
    objs += [build.logical_parent(ob) for ob in members(c)]
    return [ob for ob in objs if ob is not None]


def _new_pose_objs(parts, ref_b, ref_r, barrel_carrier, rod_carrier):
    """Task 0488a: what a new cylinder reads – its parts (and every part below them), the clicked parts and the pin
    carriers. None (the whole model) when a carrier has to be looked for among all parts (``find_carrier``: a click on
    the cylinder itself): those parts must stand in their CAD places too."""
    for given, ref in ((barrel_carrier, ref_b), (rod_carrier, ref_r)):
        if given is None and (ref is None or _inside(ref, parts)):
            return None
    return own_chain.parts_below([*parts, ref_b, ref_r, barrel_carrier, rod_carrier])


def pin_click(origin, direction, ref):
    """A click on a pin, kept on the part that was clicked (it stays right when that part moves later)."""
    return joints._local_axis(ref, origin, direction), ref


def create_local(scene, barrel, rod, barrel_pin, rod_pin, name: str = "", stages=(), barrel_carrier=None,
                 rod_carrier=None, ends: str = "PINS", one_part: bool = False):
    """As create(), the pins given as (axis matrix in the clicked part's own coordinates, clicked part)."""
    barrel = [ob for ob in barrel if ob is not None]
    rod = [ob for ob in rod if ob is not None]
    stages = [ob for ob in stages if ob is not None]
    reason = check_parts(scene, barrel, rod, stages, one_part=one_part)
    if reason:
        raise RuntimeError(reason)
    balls = one_part or ends == "BALLS"
    parts = barrel + rod + stages
    (local_b, ref_b), (local_r, ref_r) = barrel_pin, rod_pin
    notes = []
    own_chain.ensure_bases(scene)
    with own_chain.cad_pose(scene, _new_pose_objs(parts, barrel_pin[1], rod_pin[1], barrel_carrier, rod_carrier)):
        wb, wr = joints._world_axis(ref_b, local_b), joints._world_axis(ref_r, local_r)
        pb, nb = wb.translation.copy(), (wb.to_3x3() @ Vector((0, 0, 1))).normalized()
        pr, nr = wr.translation.copy(), (wr.to_3x3() @ Vector((0, 0, 1))).normalized()

        def carrier(given, ref, point, axis, role):
            if given is not None:
                ob = given
            elif ref is not None and not _inside(ref, parts):
                ob = ref
            elif balls:
                own = ball_pick.of_objs(parts)
                k = B.nearest(tuple(point), own, B.SAME)
                ob = ball_pick.sits_in(scene, tuple(point), own[k].radius if k >= 0 else 0.0, parts)
                if ob is None:
                    which = "one end of the rod" if one_part else f"the {role}'s ball"
                    raise RuntimeError(f"Could not tell which part holds {which}: click the socket or the hole in the "
                                       "part it sits in (not the ball itself)")
            else:
                ob = find_carrier(scene, point, axis, parts)
            if ob is None and role == "barrel":
                ob = build.logical_parent(barrel[0])
                notes.append(f"Could not tell which part holds the barrel's pin: it sits on '{label(ob)}' "
                             "(change it under Set-up)")
            if ob is None:
                raise RuntimeError("Could not tell which part holds the rod's pin: click the pin, or the hole in "
                                   "the part the rod is fixed to (not the rod's own eye)")
            if balls:
                _check_circle(scene, parts, (ob,))
            if balls and _inside(ob, parts):
                raise RuntimeError(f"An end cannot sit on '{label(ob)}': that is part of the "
                                   f"{'rod' if one_part else 'cylinder'} itself, or rides on it")
            if _inside(ob, parts):
                raise RuntimeError(f"The {role}'s pin cannot sit on '{label(ob)}': that is part of the cylinder")
            return ob

        bc = carrier(barrel_carrier, ref_b, pb, nb, "barrel")
        rc = carrier(rod_carrier, ref_r, pr, nb, "rod")
        if balls:
            _check_circle(scene, parts, (bc, rc))
            fw, pw = _ball_frames(pb, pr)
            names = f"'{label(rc)}'" + (f" or '{label(bc)}'" if label(bc) != label(rc) else "")
            name = unique_name(scene, name or (label(barrel[0]) if one_part else default_name(barrel, rod)))
            c = _build(scene, name, barrel, rod, stages, fw, pw, bc, rc, ends="BALLS", one_part=one_part)
            estimate(scene, c)
            if _moved_by_above(rc) is _moved_by_above(bc):
                notes.append(f"Nothing moves it yet: add a joint for {names}, the {'rod' if one_part else 'cylinder'} "
                             "then follows it")
            return c, notes
        angle = math.degrees(C.angle_between_lines(nb, nr))
        if angle > math.degrees(C.PARALLEL_TOL):
            notes.append(f"The two pins are {units.show(math.radians(angle), 'angle', mdec=1)} out of parallel: the cylinder follows, but its eyes "
                         "may not sit square on the pins")
        # the pins' centres in the barrel's mid-plane (where its eye is), wherever along the pin it was clicked
        mn, mx = build.world_bounds(_parts_of(barrel))
        mid = Vector(((mn + mx) / 2).tolist())
        pb = pb + nb * (mid - pb).dot(nb)
        pr = Vector(C.into_plane(tuple(pr), tuple(pb), tuple(nb)))
        if (pr - pb).length < 1e-3:
            raise RuntimeError("Both pins are at the same place: click the barrel's pin, then the rod's pin")
        fw = _frame_matrix(pb, pr, nb)
        pw = fw.copy()
        pw.translation = pr
        name = unique_name(scene, name or default_name(barrel, rod))
        c = _build(scene, name, barrel, rod, stages, fw, pw, bc, rc)
        estimate(scene, c)
    if _mover_above(rc) is _mover_above(bc):
        notes.append("Nothing moves it yet: add a joint for the arm, the cylinder then follows it")
    return c, notes


def default_name(barrel, rod) -> str:
    """The CAD subassembly that holds both the barrel and the rod (the cylinder's own assembly), when there is
    one below the model's top; else '<barrel> cylinder'."""
    shared = build.logical_parent(barrel[0])
    if (shared is not None and build.logical_parent(shared) is not None
            and all(build.logical_parent(o) is shared for o in barrel + rod)):
        return label(shared)
    return f"{label(barrel[0])} cylinder"


def estimate(scene, c) -> bool:
    """Closed length and full stroke read from the parts (call in the CAD pose). True when measured."""
    if c.one_part:                            # no travel: its own length, as drawn
        c["closed_length"], c["full_stroke"], c["measured"] = length_cad(c), 0.0, True
        return True
    fw = c.frame.matrix_world.copy()
    t = C.estimate_travel(_triangles(barrel_objs(c) + stage_objs(c), fw), _triangles(rod_objs(c), fw),
                          length_cad(c))
    c["closed_length"] = t.closed
    c["full_stroke"] = t.full
    c["measured"] = t.measured
    return t.measured


def remove(scene, c) -> None:
    """Remove a cylinder: its parts go back to their CAD place."""
    s = scene.fresing
    name = c.name
    with own_chain.cad_pose(scene, pose_objs(c)):
        c = find(scene, name)
        for ob in members(c):
            joints._detach(ob)
        for ob in empties(c):
            bpy.data.objects.remove(ob, do_unlink=True)
        idx = next(i for i, x in enumerate(s.cylinders) if x.name == name)
        s.cylinders.remove(idx)
    s.cylinders_index = min(s.cylinders_index, len(s.cylinders) - 1)


def rename(scene, c, old: str) -> None:
    for ob in empties(c):
        ob[PROP] = c.name
    for ob, suffix in ((c.frame, ""), (c.pin, " (rod pin)"), (c.barrel_empty, " (barrel)"), (c.rod_empty, " (rod)")):
        if ob is not None:
            ob.name = f"Cylinder {c.name}{suffix}"
    for i, r in enumerate(c.stage_empties):
        if r.obj is not None:
            r.obj.name = f"Cylinder {c.name} (stage {i + 1})"
    for anim in scene.fresing.animations:
        for b in anim.blocks:
            if b.cylinder == old:
                b.cylinder = c.name
    for t in scene.fresing.loops:                        # task 0857f: a rod in a closed ring
        if t.rod == old:
            t.rod = c.name


def show(scene, visible: bool) -> None:
    for c in scene.fresing.cylinders:
        for ob in (c.frame, c.pin):
            if ob is not None:
                try:
                    ob.hide_set(not visible)
                except RuntimeError:
                    pass


# ---------------------------------------------------------------------------
# changes and model updates: a cylinder as plain data
# ---------------------------------------------------------------------------

def to_spec(c, root=None) -> dict:
    """A cylinder as plain data (parts by their stable ID; parts outside the model under ``root`` by name,
    ``joints.spec_key``). Call in the CAD pose."""
    def uids(objs):
        return [joints.spec_key(ob, root) for ob in objs]
    held = [False, False]                     # task 0857a: the part each end sits in has a ball (its socket) there
    on_ball = [-1.0, -1.0]                    # task 0857a: how far each end is from the ball it was found on (m; -1 none)
    if c.ends == "BALLS":
        for i, (e, objs) in enumerate(((c.frame, barrel_objs(c)), (c.pin, barrel_objs(c) if c.one_part else rod_objs(c)))):
            p, found = tuple(logic.world(e).translation), ball_pick.of_objs(objs)
            k = B.nearest(p, found, B.SAME)
            if k >= 0:
                on_ball[i] = float((Vector(tuple(found[k].centre)) - Vector(p)).length)
            held[i] = B.nearest(p, ball_pick.of_objs([e.parent]), B.SAME) >= 0
    return {
        "name": c.name, "mode": c.mode, "closed": c.closed_length, "full": c.full_stroke,
        "measured": bool(c.measured), "ends": c.ends, "one_part": bool(c.one_part), "on_ball": on_ball,
        "held": held,
        "barrel": uids(barrel_objs(c)), "rod": uids(rod_objs(c)), "stages": uids(stage_objs(c)),
        "barrel_carrier": joints.spec_key(c.frame.parent, root),
        "rod_carrier": joints.spec_key(c.pin.parent, root),
        "frame_local": build.mat_to_list(c.frame.matrix_basis),
        "pin_local": build.mat_to_list(c.pin.matrix_basis),
        "frame_world": build.mat_to_list(c.frame.matrix_world),
        "pin_world": build.mat_to_list(c.pin.matrix_world),
        "id": c.get(ID_KEY) if isinstance(c.get(ID_KEY), str) else "",     # task 0776: its lasting id
    }


ID_KEY = "fr_id"                 # task 0776: a cylinder's lasting id (review_things.FR_ID)


def _carry_id(scene, c, wanted) -> None:
    """Task 0776: a cylinder built again (a model update, ``rebuild``) keeps its id – unless another holds it now."""
    if not wanted or not isinstance(wanted, str):
        return
    if any(x.get(ID_KEY) == wanted for x in scene.fresing.cylinders if x != c):
        return
    c[ID_KEY] = wanted


def _dissolve(scene, c) -> None:
    """Take a cylinder apart, no CAD pose of its own (the caller is in it)."""
    s = scene.fresing
    for ob in members(c):
        joints._detach(ob)
    for ob in empties(c):
        bpy.data.objects.remove(ob, do_unlink=True)
    idx = next(i for i, x in enumerate(s.cylinders) if x == c)
    s.cylinders.remove(idx)


def _belongs(c, root) -> bool:
    if root is None:
        return True
    objs = members(c) + [o for o in (c.frame.parent if c.frame else None, c.pin.parent if c.pin else None)
                         if o is not None]
    if not objs:
        return True                          # nothing left to tell: take it apart with this model
    return any(joints._root(o) is root for o in objs)


def before_model_update(scene, root=None) -> list[dict]:
    """Model update: the cylinders of the model under ``root`` come apart (parts back in the CAD tree);
    their specs are returned to build them again on the new revision."""
    with joints.cad_pose(scene):
        return dissolve_in_pose(scene, root)


def dissolve_in_pose(scene, root) -> list[dict]:
    """Take apart the model's cylinders while the caller holds its CAD pose."""
    specs = []
    for name in [c.name for c in scene.fresing.cylinders]:
        c = find(scene, name)
        if not _belongs(c, root):
            continue
        if is_valid(c):
            specs.append(to_spec(c, root))
        else:                   # a marker deleted by hand: its parts still come back; the report says so
            specs.append({"name": c.name, "broken": True})
        _dissolve(scene, c)
    scene.fresing.cylinders_index = max(0, min(scene.fresing.cylinders_index, len(scene.fresing.cylinders) - 1))
    return specs


def _new_ball(p: Vector, was: float, objs, on, held: bool, length: float, name: str, notes: list) -> Vector:
    """A model update: the ball of ``objs`` that was at ``p`` in the old revision (``was`` m beside it; < 0: that end was
    no ball of its own) and sat in ``on`` (``held``: in a socket), where the new one draws it. Whatever does not fit any
    more is said."""
    end = label(on)
    socks = ball_pick.of_objs([on])
    q = p
    if was >= 0:
        found = ball_pick.of_objs(objs)
        k = B.nearest(tuple(p), found, 0.25 * length)
        if k < 0:                                         # further away: the one that sits in the same part
            far = [b for b in found if b.sure and B.partner(b.centre, b.radius, socks) >= 0]
            k = B.nearest(tuple(p), far, math.inf)
            found = far if k >= 0 else found
        if k < 0:
            notes.append(f"'{name}': no ball found at its end in '{end}' in the new revision: it turns about the old "
                         "place. Check it, or click its ends again (4 Motion > Cylinders > Set-up)")
            return p
        new = Vector(tuple(found[k].centre))
        if (new - p).length > was + 1e-5:
            notes.append(f"'{name}': its ball in '{end}' moved {B.mm((new - p).length)} in the new revision: it turns "
                         "about the new place")
            q = new
    if held:
        k = B.nearest(tuple(q), socks, math.inf)
        off = float((Vector(tuple(socks[k].centre)) - q).length) if k >= 0 else math.inf
        if off > B.SAME:
            notes.append(f"'{name}': its ball does not sit in '{end}' any more in the new revision ("
                         + (f"{B.mm(off)} beside its socket" if k >= 0 else "no socket found there") + "). Check the "
                         "model, or click its ends again (4 Motion > Cylinders > Set-up)")
    return q


def rebuild_from_specs(scene, specs: list[dict], by_uid: dict, new_revision: bool = False) -> list[str]:
    """Build the cylinders again on the new revision (after the joints). Returns notes for the report.
    ``new_revision``: the parts were read from a new file, so a ball may be drawn at another place."""
    notes = []
    for sp in specs:
        if sp.get("broken"):
            notes.append(f"Cylinder '{sp['name']}' was broken (one of its markers had been deleted): it was removed, "
                         "its parts are back in their place. Add it again in 4 Motion > Cylinders")
            continue

        def objs(key):
            return [o for o in (by_uid.get(u) for u in sp.get(key, [])) if o is not None]
        barrel, rod, stages = objs("barrel"), objs("rod"), objs("stages")
        one_part = bool(sp.get("one_part"))
        balls = one_part or sp.get("ends") == "BALLS"
        if one_part and not barrel:
            notes.append(f"Rod '{sp['name']}' removed: it is no longer in the model")
            continue
        if not one_part and (not barrel or not rod):
            notes.append(f"Cylinder '{sp['name']}' removed: its barrel or rod is no longer in the model")
            continue
        lost = len(sp["barrel"]) + len(sp["rod"]) + len(sp.get("stages", [])) - len(barrel) - len(rod) - len(stages)
        if lost:
            notes.append(f"Cylinder '{sp['name']}': {plural(lost, 'part')} no longer in the model")
        try:
            with joints.cad_pose(scene):
                bc = by_uid.get(sp["barrel_carrier"]) if sp.get("barrel_carrier") else None
                rc = by_uid.get(sp["rod_carrier"]) if sp.get("rod_carrier") else None
                fw = (bc.matrix_world @ build.list_to_mat(sp["frame_local"]) if bc is not None
                      else build.list_to_mat(sp["frame_world"]))
                pw = (rc.matrix_world @ build.list_to_mat(sp["pin_local"]) if rc is not None
                      else build.list_to_mat(sp["pin_world"]))
                if bc is None:
                    bc = build.logical_parent(barrel[0])
                    notes.append(f"Cylinder '{sp['name']}': the part its barrel's pin was in is gone; it now sits "
                                 f"on '{label(bc)}'")
                if rc is None:
                    notes.append(f"Cylinder '{sp['name']}' removed: the part its rod's pin was in is gone")
                    continue
                reason = check_parts(scene, barrel, rod, stages, one_part=one_part)
                if reason:
                    raise RuntimeError(reason)
                if balls:
                    pb, pr = fw.translation.copy(), pw.translation.copy()
                    if new_revision:
                        L, was = (pr - pb).length, sp.get("on_ball") or (-1.0, -1.0)
                        held = sp.get("held") or (False, False)
                        pb = _new_ball(pb, was[0], barrel, bc, held[0], L, sp["name"], notes)
                        pr = _new_ball(pr, was[1], barrel if one_part else rod, rc, held[1], L, sp["name"], notes)
                    _check_circle(scene, barrel + rod + stages, (bc, rc))
                    fw, pw = _ball_frames(pb, pr)
                else:
                    # the pins may have moved in the new revision: aim the frame at the rod pin again
                    axis = fw.to_3x3() @ Vector((0, 0, 1))
                    pr = Vector(C.into_plane(tuple(pw.translation), tuple(fw.translation), tuple(axis)))
                    fw = _frame_matrix(fw.translation.copy(), pr, axis)
                    pw = fw.copy()
                    pw.translation = pr
                name = unique_name(scene, sp["name"])
                c = _build(scene, name, barrel, rod, stages, fw, pw, bc, rc, "BALLS" if balls else "PINS", one_part)
                c["closed_length"] = sp["closed"]
                c["full_stroke"] = sp["full"]
                c["measured"] = sp.get("measured", False)
                if one_part:
                    estimate(scene, c)                    # its own length in this revision
                _carry_id(scene, c, sp.get("id"))         # task 0776
        except RuntimeError as exc:
            notes.append(f"Cylinder '{sp['name']}' could not be rebuilt: {exc}")
            continue
        if sp.get("mode") == "DRIVE":
            try:
                set_mode(scene, find(scene, name), "DRIVE")
            except RuntimeError as exc:
                notes.append(f"Cylinder '{sp['name']}' follows its arm now: {exc}")
    return notes


def rebuild(scene, c, **changes) -> object:
    """Build a cylinder again with other parts or pin carriers (``barrel``, ``rod``, ``stages``,
    ``barrel_carrier``, ``rod_carrier``: objects). Keeps its name, mode and lengths."""
    name = c.name
    new = [ob for key in ("barrel", "rod", "stages") for ob in changes.get(key, ())]
    new += [changes.get(k) for k in ("barrel_carrier", "rod_carrier")]
    objs = pose_objs(c)
    with own_chain.cad_pose(scene, None if objs is None else objs + own_chain.parts_below(new)):
        c = find(scene, name)
        sp = to_spec(c)
        barrel = changes.get("barrel", barrel_objs(c))
        rod = changes.get("rod", rod_objs(c))
        stages = changes.get("stages", stage_objs(c))
        bc = changes.get("barrel_carrier", c.frame.parent)
        rc = changes.get("rod_carrier", c.pin.parent)
        fw, pw = logic.world(c.frame), logic.world(c.pin)
        idx = next(i for i, x in enumerate(scene.fresing.cylinders) if x.name == name)
        # check before taking it apart (its own parts may be picked again)
        reason = check_parts(scene, barrel, rod, stages, cylinder=c, one_part=c.one_part)
        if reason:
            raise RuntimeError(reason)
        if sp["ends"] == "BALLS":
            _check_circle(scene, barrel + rod + stages, (bc, rc))
        for ob, role in ((bc, "barrel"), (rc, "rod")):
            if ob is None or _inside(ob, barrel + rod + stages):
                raise RuntimeError(f"The {role}'s pin cannot sit on '{label(ob) if ob else '-'}': pick a part "
                                   "outside the cylinder")
        _dissolve(scene, c)
        c = _build(scene, name, barrel, rod, stages, fw, pw, bc, rc, sp["ends"], sp["one_part"])
        c["closed_length"] = sp["closed"]
        c["full_stroke"] = sp["full"]
        c["measured"] = sp["measured"]
        _carry_id(scene, c, sp.get("id"))                 # task 0776: built again, the same cylinder
        n = len(scene.fresing.cylinders)
        scene.fresing.cylinders.move(n - 1, idx)
        scene.fresing.cylinders_index = idx
    c = find(scene, name)
    if sp["mode"] == "DRIVE":
        try:
            set_mode(scene, c, "DRIVE")
        except RuntimeError:
            pass
    return c
