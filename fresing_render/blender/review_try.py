"""A try and its gate (task 0777, review RV1; study 0749 DESIGN section 4 + v2 / v3). The rules without Blender are in
``core/review_try.py``.

* **One open try at a time.** ``open_try(scene, kind, ref, field, value)`` writes the tried value with the app's own
  function for it (``joints.set_value``, a limit's own update, ``joints.flip`` / ``set_axis``, a step's or a lead row's
  field …), so the model moves exactly as it will, and stamps the scene (``fr_try``) with what it changed: the value
  itself and every side value the write dragged along (a limit clamps the pose) – each by its address (kind, lasting id,
  name, field). **Apply** keeps what stands and writes its record into the review folder with the value read back;
  **Reset** writes every ``before`` back, reads it again and says "put back" only when it is back. Opening another try
  resets the open one first, in words.
* **The gate.** ``blocked()`` = the one line while a try is open ('' = none). Asked by the app's Save, Build, render,
  the render queue and every export (each one call, as ``compat.blocked()``), and by EVERY ``fresing.*`` button that
  changes the project or writes something out (``guard``, put round the operators by ``panels.install``): a try locks
  the project's work, not only its value – Duplicate step, Copy, a pose saved, a model update would all carry the tried
  value into something that stays. A refused button says "<Button> waits. A try is open: Boom highest angle 80° – Apply
  or Reset" and offers the two buttons. A button that is safe under a try says why on its class
  (``fr_with_try = "<why>"``: looking, selecting, hiding, a pose – Reset puts the tried values back); one that writes
  something without an undo step names it (``fr_try_gate = "<what>"``). ``try_on(kind, id, name, field)`` is the
  question every writer of a value asks first (the change list, RV7): one writer at a time on a value.
* **Saving.** The app's own Save refuses (the gate). A save that cannot be refused (Blender's own File > Save, a save
  before an update, the quit dialog) never writes a try: ``save_pre`` writes every ``before`` into the project, the file
  is written, ``save_post`` – and ``save_post_fail``, when the file could not be written – puts the try back exactly as it
  stood. Nothing of a try is held from one save to the next.
* **A file that still carries a try** (Blender's timer autosave, which calls no save handler and writes the last undo
  step; a crash file; a copy made outside the app): ``load_post`` writes the ``before`` values back and says so once.
* **Undo.** Opening, Apply and Reset are one undo step each ("Try: Boom highest angle 80°"): the stamp lives in the
  scene, so Ctrl+Z takes the try and its value back together, and the timer autosave writes a file whose stamp matches
  its values.
"""

from __future__ import annotations

import contextlib
import json
import time

import bpy
from bpy.app.handlers import persistent
from bpy.props import StringProperty

from ..core import review_store as S
from ..core import review_try as C
from . import review_things as RT

STAMP = C.STAMP
SAID: list = []                      # the lines said to the user (load_post's "put back", resets) – read by tests
TIMES: dict = {}                     # the last measured times (ms), by what
_FRAMES: list = []                   # one per save in progress (a save inside another's handlers: two): the tries taken
                                     # out of the project for the moment its file is written – never to a later save
JOINT_FIELDS = ("use_limits", "rot_min", "rot_max", "slide_min", "slide_max", "couple_ratio", "couple_offset_angle",
                "couple_offset_dist")
CYL_FIELDS = ("closed_length", "full_stroke")
ROW_FIELDS = ("v0", "v1", "start", "end", "easing")
STEP_FIELDS = ("enabled", "start", "duration", "easing", "use_from", "from_angle", "to_angle", "from_dist", "to_dist",
               "from_height", "to_height")
POSES = ("value", "position")        # fields that are a pose: where the model stands, nobody's work
ID_KINDS = ("joint", "cylinder", "mechanism", "lead", "lead_row", "animation", "step")
FUNCTIONS = {"joint": "motion.joint", "mechanism": "motion.mechanism", "cylinder": "motion.cylinder",
             "lead": "motion.lead", "lead_row": "motion.lead", "step": "animation.step"}


class TryRefused(RuntimeError):
    """A try (or its Apply) that cannot be done, in words; nothing was changed."""


class TryOpen(RuntimeError):
    """Raised by ``gate`` when something that must not see a try is asked for while one is open."""


def _app():
    from . import animation, cylinders, joints, lead_motions, linkages
    return animation, cylinders, joints, lead_motions, linkages


def _say(line: str) -> None:
    SAID.append(line)
    del SAID[:-200]


# ------------------------------------------------------------------------------------------------ the values

def _flat(m) -> list:
    return [float(x) for row in m for x in row]


def _plain(v):
    """A property's value as plain data (a Blender array -> a list)."""
    if isinstance(v, (bool, int, float, str)) or v is None:
        return v
    if isinstance(v, dict):
        return {str(k): _plain(x) for k, x in v.items()}
    try:
        return [float(x) for x in v]
    except TypeError:
        return str(v)


def _things(scene, kind: str, inside=None) -> list:
    return RT.things(scene, kind, inside)


def _id_key(t, i: int) -> str:
    """A thing's key in a state: its lasting id, else its name and place (a project that may not be written)."""
    return t.id or f"~{t.name}#{i}"


def state(scene) -> dict:
    """{key: (address, value)} of every value a try may touch, read now. A key holds the thing's lasting id (or its
    name and place when it has none) and the field – never a text cut at a sign a name may hold."""
    from . import xviews
    _a, _c, joints, _l, _m = _app()
    s = scene.fresing
    out = {}

    def put(kind, t, i, f, v, ins=None, ins_key=""):
        at = C.address(kind, t.id, t.name, f, ins)
        out[(kind, _id_key(t, i), f, ins_key)] = (at, _plain(v))

    for i, t in enumerate(_things(scene, "joint")):
        j = t.ref
        put("joint", t, i, "value", float(joints.get_value(j)))
        for f in JOINT_FIELDS:
            put("joint", t, i, f, getattr(j, f))
        put("joint", t, i, "frame", _flat(xviews.own_basis(j.frame)) if j.frame is not None else [])
    for i, t in enumerate(_things(scene, "cylinder")):
        for f in CYL_FIELDS:
            put("cylinder", t, i, f, getattr(t.ref, f))
    for k, lt in enumerate(_things(scene, "lead")):
        lm = lt.ref
        put("lead", lt, k, "seconds", lm.seconds)
        put("lead", lt, k, "position", float(lm.position))
        ins = {"kind": "lead", "id": lt.id, "name": lt.name}
        for i, t in enumerate(_things(scene, "lead_row", lm)):
            for f in ROW_FIELDS:
                put("lead_row", t, i, f, getattr(t.ref, f), ins, _id_key(lt, k))
    for k, an in enumerate(_things(scene, "animation")):
        ins = {"kind": "animation", "id": an.id, "name": an.name}
        for i, t in enumerate(_things(scene, "step", an.ref)):
            for f in STEP_FIELDS:
                put("step", t, i, f, getattr(t.ref, f), ins, _id_key(an, k))
    return out


def diff(a: dict, b: dict, tol: float = 1e-7) -> dict:
    """{key: (at, value in a, value in b)} for every key whose value differs (or that is in one only)."""
    out = {}
    for k in set(a) | set(b):
        va = a[k][1] if k in a else None
        vb = b[k][1] if k in b else None
        if k not in a or k not in b or not C.same(va, vb, tol):
            out[k] = ((a.get(k) or b.get(k))[0], va, vb)
    return out


def _link(at: dict) -> dict:
    lk = {"kind": at["kind"], "id": at["id"], "name": at["name"]}
    if at.get("in"):
        lk["in"] = dict(at["in"])
    return lk


def resolve(scene, at: dict):
    """The scene's own item an address names NOW: (ref, inside) or None when it is gone. Found by its lasting id –
    never written through a match by name when the address holds an id (L2b: a rename of another thing into the
    tried thing's name must not catch the put-back)."""
    if at["kind"] not in RT.LISTS and at["kind"] not in ("joint", "lead_row", "step"):
        return None
    try:
        r = RT.resolve(scene, _link(at), write=False)
    except Exception:  # noqa: BLE001 - a link that cannot be followed is a thing that is gone
        return None
    th = r.get("thing")
    if th is None:
        return None
    if at["id"] and r.get("how") != "id":
        return None
    return th.ref, th.inside


def read(scene, at: dict):
    """One value read now (Reset and Apply ask only these: no pass over the project). ``KeyError`` when gone."""
    got = resolve(scene, at)
    if got is None:
        raise KeyError(at["name"])
    ref, _ins = got
    f = at["field"]
    if at["kind"] == "joint":
        if f == "value":
            return float(_app()[2].get_value(ref))
        if f == "frame":
            from . import xviews
            return _flat(xviews.own_basis(ref.frame)) if ref.frame is not None else []
        return _plain(getattr(ref, f))
    if at["kind"] == "lead" and f == "position":
        return float(ref.position)
    return _plain(getattr(ref, f))


def set_axis_basis(scene, j, basis) -> None:
    """Put a joint's arrow back on an exact place: ``joints.set_axis``'s steps with the WHOLE frame matrix (its
    matrix on what it sits on) instead of origin + direction – a direction alone leaves the arrow's turn about itself
    open (CLAUDE.md section 8) and a put-back must be exact."""
    from mathutils import Matrix

    from . import build, cylinders, joints
    basis = Matrix([basis[i * 4:i * 4 + 4] for i in range(4)]) if not isinstance(basis, Matrix) else basis
    above_js = joints.riders(scene, j)
    with joints.cad_pose(scene, objs=[j.motion, j.frame.parent, *joints.members(j), *(r.frame for r in above_js)]):
        worlds = {ob.name: joints._place(scene, ob) for ob in joints.members(j)}
        above = [(r.frame, joints._place(scene, r.frame)) for r in above_js]
        seat = j.frame.parent
        seat_world = (joints._place(scene, seat) @ j.frame.matrix_parent_inverse if seat is not None
                      else Matrix.Identity(4))
        new_world = seat_world @ basis
        j.frame.matrix_basis = basis
        for ob in joints.members(j):
            ob.matrix_basis = new_world.inverted() @ worlds[ob.name]
            build.set_mat(ob, build.PROP_REST_BASIS, ob.matrix_basis)
        for frame, world in above:
            frame.matrix_basis = new_world.inverted() @ world
        fast = joints.chained()
        joints._settle(j.frame, new_world)
        joints._settle(j.motion, new_world)
    if not fast or joints._drives(scene):
        joints._update(scene)
    cylinders.joint_changed(scene, j)


def put(scene, at: dict, value) -> bool:
    """Write one value back with the app's own setter for it. False when its thing is gone (nothing written)."""
    _a, cylinders, joints, lead_motions, _m = _app()
    got = resolve(scene, at)
    if got is None:
        return False
    ref, _ins = got
    kind, f = at["kind"], at["field"]
    if kind == "joint":
        if f == "value":
            if not ref.follows:
                joints.set_value(ref, float(value), use_limits=False)
        elif f == "frame":
            if value:
                set_axis_basis(scene, ref, list(value))
        else:
            setattr(ref, f, value)
    elif kind == "lead":
        if f == "position":
            ref["position"] = min(max(float(value), 0.0), 100.0)   # the slider only: the joints are put back themselves
        else:
            setattr(ref, f, value)
    elif kind == "lead_row":
        with lead_motions.quiet():
            setattr(ref, f, value)
    else:
        setattr(ref, f, value)
    return True


def settle(scene) -> None:
    """Blender works the scene out; mechanisms, hoses and cables follow the joints (in a background run nothing asks
    them to – ``lead_motions.follow`` is what Go to pose and the lead slider use)."""
    lead_motions = _app()[3]
    bpy.context.view_layer.update()
    if len(scene.fresing.mechanisms) or len(scene.fresing.loops) or len(getattr(scene.fresing, "flexes", ())):
        try:
            lead_motions.follow(scene)
        except Exception as exc:  # noqa: BLE001
            print(f"Fresing Render (try): the mechanisms did not follow: {exc}")
    bpy.context.view_layer.update()


# ------------------------------------------------------------------------------------------------ what may be tried

def _joint_of(scene, kind: str, ref):
    if kind == "mechanism":
        return _app()[4].input_joint(scene, ref)
    return ref if kind == "joint" else None


def _target_field(scene, b) -> str:
    if b.kind == "JOINT":
        j = scene.fresing.joints.get(b.joint)
        return "" if j is None else ("to_angle" if j.kind == "ROTATE" else "to_dist")
    if b.kind == "MECHANISM":
        return "to_height"
    return ""


def _row_joint(scene, row):
    return scene.fresing.joints.get(row.joint) if not _app()[3].is_child(row) else None


def fields(scene, kind: str, ref) -> list:
    """What may be tried on this thing now: [{"field", "words", "unit", "sort", "now"}] (0779's card shows them)."""
    out = []
    if kind not in C.FIELDS or ref is None:
        return out
    joints, linkages = _app()[2], _app()[4]

    def add(f, now, jk=""):
        fd = C.FIELDS[kind][f]
        out.append({"field": f, "words": fd.words, "unit": C.unit_of(fd, jk), "sort": fd.sort, "now": _plain(now)})

    if kind in ("joint", "mechanism"):
        j = _joint_of(scene, kind, ref)
        if j is None or j.motion is None:
            return out
        lo, hi = ("rot_min", "rot_max") if j.kind == "ROTATE" else ("slide_min", "slide_max")
        if not j.follows:
            add("value", joints.get_value(j), j.kind)
        add("use_limits", bool(j.use_limits))
        add(lo, getattr(j, lo))
        add(hi, getattr(j, hi))
        if kind == "joint":
            from . import joint_sets                              # task 0857c: a ready joint keeps its axes and its follows
            fixed = joint_sets.why_not(scene, j) != ""
            if linkages.drives(scene, j) is None and not fixed:
                add("flip", False)
                o, d = joints.axis_world(j)
                add("axis", {"origin": list(o), "direction": list(d)})
            if j.follows and joint_sets.is_worked(scene, j):
                return out
            if j.follows and not joints.by_curve(j):              # (a curve has no ratio, task 0857b)
                add("couple_ratio", j.couple_ratio)
            if j.follows:
                add("couple_offset_angle" if j.kind == "ROTATE" else "couple_offset_dist",
                    j.couple_offset_angle if j.kind == "ROTATE" else j.couple_offset_dist)
    elif kind == "cylinder" and not ref.one_part:           # (task 0857a: a rod of one part has one length, its own)
        add("full_stroke", ref.full_stroke)
        add("closed_length", ref.closed_length)
    elif kind == "lead":
        add("seconds", ref.seconds)
    elif kind == "lead_row":
        j = _row_joint(scene, ref)
        if j is not None:
            add("v0", ref.v0, j.kind)
            add("v1", ref.v1, j.kind)
        add("start", ref.start)
        add("end", ref.end)
        if not _app()[3].is_child(ref):
            add("easing", ref.easing)
    elif kind == "step":
        tf = _target_field(scene, ref)
        if tf:
            jk = "ROTATE" if tf == "to_angle" else "SLIDE"
            add("to", getattr(ref, tf), jk)
        if ref.start_rule == "AT":
            add("start", ref.start)
        if ref.length_rule == "OWN":
            add("duration", ref.duration)
        add("easing", ref.easing)
        add("enabled", bool(ref.enabled))
    return out


def _why_not(scene, kind: str, ref, field: str) -> str:
    """Why ``field`` cannot be tried on this thing, in words."""
    if kind not in C.FIELDS:
        return f"A {C.KIND_WORDS.get(kind, kind)} has nothing to try here"
    nh = C.NOT_HERE.get(kind, {})
    if field in nh:
        return f"'{field}' is not tried here: {nh[field]}"
    if field not in C.FIELDS[kind]:
        return f"'{field}' cannot be tried on a {C.KIND_WORDS[kind]}"
    j = _joint_of(scene, kind, ref)
    if kind in ("joint", "mechanism") and j is not None:
        if field == "value" and j.follows:
            return f"'{j.name}' follows '{j.follows}': its leader decides where it stands"
        if field in ("rot_min", "rot_max") and j.kind != "ROTATE" or field in ("slide_min", "slide_max") \
                and j.kind != "SLIDE":
            return f"'{j.name}' {'turns' if j.kind == 'ROTATE' else 'slides'}: that limit is not its own"
        if field in ("flip", "axis") and _app()[4].drives(scene, j) is not None:
            return f"'{j.name}' drives a mechanism: its axis and way round belong to the mechanism (the Set-up window)"
        if field.startswith("couple_") and not j.follows:
            return f"'{j.name}' follows no other joint: it has no ratio or offset"
    if kind == "step":
        if field == "start" and ref.start_rule != "AT":
            return "Nothing to try: this step starts after / with another step (its Starts rule) – the app works its start out"
        if field == "duration" and ref.length_rule != "OWN":
            return "Nothing to try: this step's length follows from other steps or the real machine (its Lasts rule)"
        if field == "to" and not _target_field(scene, ref):
            return "This kind of step has no target to try"
    if kind == "lead_row" and field in ("v0", "v1", "easing") and _app()[3].is_child(ref):
        return "This row runs another lead motion: try that lead motion's own rows"
    return f"'{field}' cannot be tried here"


def _offered(scene, kind: str, ref, field: str) -> dict | None:
    return next((f for f in fields(scene, kind, ref) if f["field"] == field), None)


def _check_value(field: str, value) -> None:
    if not C.finite(value):
        raise TryRefused(f"'{value}' is not a number")
    if field == "axis":
        ok = isinstance(value, dict) and all(isinstance(value.get(k), (list, tuple)) and len(value[k]) == 3
                                            for k in ("origin", "direction"))
        if not ok or sum(float(x) ** 2 for x in value["direction"]) < 1e-12:
            raise TryRefused("An axis is a point and a direction that is not zero")


def _write(scene, kind: str, ref, field: str, value) -> None:
    """The tried value goes in through the app's own function for it."""
    _a, _c, joints, lead_motions, _m = _app()
    if kind in ("joint", "mechanism"):
        j = _joint_of(scene, kind, ref)
        if field == "value":
            joints.set_value(j, float(value))                        # inside its limits, as the slider
        elif field == "flip":
            if value:
                joints.flip(scene, j)
        elif field == "axis":
            from mathutils import Vector
            joints.set_axis(scene, j, Vector(value["origin"]), Vector(value["direction"]))
        else:
            setattr(j, field, value)
    elif kind == "lead_row":
        j = _row_joint(scene, ref)
        if field in ("v0", "v1") and j is not None:
            setattr(ref, field + ("_dist" if j.kind == "SLIDE" else "_angle"), float(value))
        else:
            setattr(ref, field, value)
    elif kind == "step":
        setattr(ref, _target_field(scene, ref) if field == "to" else field, value)
    else:
        setattr(ref, field, value)


def _show_end(scene, kind: str, ref, field: str) -> None:
    """The tried value drives the model: a step's new target and a lead row's new end are shown as the pose they lead
    to, a tried limit as the model standing at it (a pose – put back at Reset AND at Apply)."""
    animation, _c, joints, lead_motions, linkages = _app()
    if kind == "step" and field == "to":
        if ref.kind == "JOINT":
            j = scene.fresing.joints.get(ref.joint)
            if j is not None and not j.follows:
                joints.set_value(j, animation._block_values(j, ref)[1])
        elif ref.kind == "MECHANISM":
            m = linkages.find(scene, ref.mechanism)
            if m is not None:
                linkages.set_height(scene, m, ref.to_height)
    elif kind == "lead_row" and field in ("v0", "v1", "start", "end"):
        lm = next((lm for lm in scene.fresing.lead_motions if any(r == ref for r in lm.rows)), None)
        if lm is not None:
            lead_motions.set_position(lm, 0.0 if field == "v0" else 100.0)
    elif kind in ("joint", "mechanism") and field in ("rot_min", "rot_max", "slide_min", "slide_max"):
        j = _joint_of(scene, kind, ref)
        if j is not None and not j.follows and j.use_limits:
            joints.set_value(j, getattr(j, field))                   # the model stands at the tried limit


def _stored_at(scene, kind: str, ref, inside, field: str) -> dict:
    """The address of the stored value a field is written through (its thing given its lasting id now)."""
    give = RT.may_write()
    if kind in ("joint", "mechanism"):
        j = _joint_of(scene, kind, ref)
        lk = RT.link_to(scene, "joint", j, give=give)
        return C.address("joint", lk["id"], lk["name"], "frame" if field in ("flip", "axis") else field)
    lk = RT.link_to(scene, kind, ref, inside, give=give)
    f = _target_field(scene, ref) if kind == "step" and field == "to" else field
    return C.address(kind, lk["id"], lk["name"], f, lk.get("in"))


# ------------------------------------------------------------------------------------------------ the try

def read_try(scene) -> dict | None:
    return C.read(scene.get(STAMP)) if scene is not None else None


def _name_now(scene, t: dict) -> str:
    """The tried thing's name at this moment (found by its id; its name at open when it is gone)."""
    try:
        r = RT.resolve(scene, _link(t["thing"]), write=False)
        if r.get("thing") is not None and (not t["thing"]["id"] or r.get("how") == "id"):
            return r["thing"].name
    except Exception:  # noqa: BLE001
        pass
    return t["thing"]["name"]


def _open_one(scene) -> dict | None:
    """The open try – also in the moment a file is written, when its stamp is out of the project (``_FRAMES``). A
    pure question: reads only."""
    for f in reversed(_FRAMES):
        h = _live(f, scene.name)
        if h is not None:
            return h["t"]
    if STAMP not in scene:
        return None
    return read_try(scene)


_SHARED: dict = {}                   # (the try's mark, a scene's session id) -> does that scene show the tried thing


def _shares(owner, scene, raw) -> bool:
    """Does ``scene`` show the objects a try of the scene ``owner`` moves (Blender's New Scene > Linked Copy)? The
    joints' helpers, the cylinders' and mechanisms' frames; a try has one answer per scene, looked up once."""
    key = (raw, scene.session_uid, len(scene.objects))      # (parts linked in or taken out: looked up again)
    if key not in _SHARED:
        s = owner.fresing
        mine = [x for j in s.joints for x in (j.frame, j.motion)] + \
               [getattr(c, "frame", None) for lst in (s.cylinders, s.mechanisms) for c in lst]
        names = {o.name for o in mine if o is not None}
        if len(_SHARED) > 50:
            _SHARED.clear()
        _SHARED[key] = any(o.name in names and o.library is None for o in scene.objects)
    return _SHARED[key]


def _seen_from(scene) -> tuple:
    """(the scene that holds the open try, the try) as ``scene`` sees it: its own, or one of another scene that shares
    the parts – they stand at the tried value here too (task 0835h). (None, None) = no try to wait for."""
    t = _open_one(scene)
    if t is not None:
        return scene, t
    if len(bpy.data.scenes) > 1:
        for other in _scenes_with_try():
            if other != scene and hasattr(other, "fresing") and _shares(other, scene, other[STAMP]):
                return other, read_try(other)
    return None, None


def _no_save_running(scene) -> None:
    """A try is never opened, applied or reset while its project is being written (another add-on's save handler)."""
    _drop_stale()
    if any(_live(f, scene.name) for f in _FRAMES):
        raise TryRefused("The project is being saved – try again in a moment")


def _drop_stamp(scene) -> None:
    if STAMP in scene:
        del scene[STAMP]


def blocked(scene=None) -> str:
    """The one line while a try is open ('' = none): what Save, Build, a render, the queue and an export ask first –
    as they ask ``compat.blocked()``."""
    scene = scene if scene is not None else getattr(bpy.context, "scene", None)
    if scene is None:
        return ""
    owner, t = _seen_from(scene)
    if t is None:
        return ""
    there = "" if owner == scene else f" in the scene '{owner.name}'"
    if t.get("broken"):
        return f"A try is open{there} whose mark cannot be read – Reset it"
    if there:
        return f"A try is open{there}, which shares these parts: {C.line(t, _name_now(owner, t))} – Apply or Reset it there"
    return C.blocked_line(t, _name_now(scene, t))


def try_on(scene, kind: str, id: str = "", name: str = "", field: str = "") -> str:
    """'Boom highest angle is being tried (80°)' when a try is open on that value (``field`` '' = on ANY value of that
    thing), else '' – the question every other writer asks before it writes, makes, removes or copies the thing."""
    owner, t = _seen_from(scene) if scene is not None else (None, None)
    if t is None:
        return ""
    if t.get("broken"):
        return "A try is open whose mark cannot be read – Reset it"
    return C.on(t, kind, id, name, field, _name_now(owner, t))


def gate(scene, what: str) -> None:
    """Raise ``TryOpen`` ("<what> waits. A try is open: … – Apply or Reset") when a try is open."""
    line = blocked(scene)
    if line:
        raise TryOpen(f"{what} waits. {line}")


def open_try(scene, kind: str, ref, field: str, value, inside=None, show: bool = True, opened: str = "") -> dict:
    """Open the one try: ``value`` drives the model, the old value is kept and stamped on the scene. An open try is
    reset first (said in ``t["said"]``). Refused in words – before anything is touched – when the value is not a
    finite number, the film is built (its keys hold the joints), the thing is gone or the field cannot be tried; and,
    with every change undone, when the app keeps its own value."""
    animation = _app()[0]
    _no_save_running(scene)
    t0 = time.perf_counter()
    if ref is None:
        raise TryRefused(f"The {C.KIND_WORDS.get(kind, kind)} is no longer in the project")
    name = RT._name(kind, ref) if kind in RT.LISTS or kind in ("joint", "lead_row", "step") else str(ref)
    try:
        _check_value(field, value)
    except TryRefused as exc:
        raise TryRefused(f"{exc}: nothing was tried on {name}") from None
    f = _offered(scene, kind, ref, field)
    if f is None:
        raise TryRefused(_why_not(scene, kind, ref, field))
    if animation.has_keys(scene):
        raise TryRefused(f"The animation '{scene.fresing.anim_baked}' is built: its keys hold the joints. Stop it "
                         "first (a try works on the model as it stands)")
    if field in ("flip", "axis"):
        from . import xviews
        if xviews.shown_now(scene):
            raise TryRefused("An exploded view is shown: its places would go into the joint's axis. Take the view off "
                             "first (6 Animation > Exploded views)")
    said = reset_try(scene) if STAMP in scene else ""
    for other in _scenes_with_try():                 # one open try in the whole project, not one per scene
        if other != scene:
            said = "; ".join(x for x in (said, f"{other.name}: {reset_try(other)}") if x)
    if kind in C.KINDS and kind in ("step", "lead_row") and inside is None:
        inside = _inside_of(scene, kind, ref)
    thing = RT.link_to(scene, kind, ref, inside, give=RT.may_write())
    if RT.may_write():
        RT.give_all(scene, ID_KINDS)                 # every value the try may touch gets a lasting address now
    at = _stored_at(scene, kind, ref, inside, field)
    s0 = state(scene)
    key = next((k for k, (a, _v) in s0.items() if a == at), None)
    if key is None:
        raise TryRefused(f"'{field}' of {name} cannot be read back – nothing was tried")
    words = C.line({"thing": thing, "at": at, "field": field, "field_words": f["words"], "unit": f["unit"],
                    "value": value})
    places = _places() if field in ("flip", "axis") else None
    try:
        return _open(scene, kind, ref, field, value, f, name, thing, at, key, s0, words, show, opened, said, t0)
    except TryRefused:
        raise
    except Exception as exc:  # noqa: BLE001 - the app's own refusal or a value that cannot be kept: all put back
        _restore(scene, s0)
        if places is not None:
            _put_places(places)
            settle(scene)
        if STAMP in scene:
            del scene[STAMP]
        raise TryRefused(f"Nothing was tried: {exc}") from None


def _open(scene, kind, ref, field, value, f, name, thing, at, key, s0, words, show, opened, said, t0) -> dict:
    _write(scene, kind, ref, field, value)
    settle(scene)
    s_mid = state(scene)
    if key not in s_mid or C.same(s_mid[key][1], s0[key][1]):         # the app kept its own value (a rule, a clamp)
        _restore(scene, s0)
        raise TryRefused(f"Nothing to try: the app keeps '{f['words']}' of {name} at {C.show(f['unit'], s0[key][1])}")
    if show:
        _show_end(scene, kind, ref, field)
        settle(scene)
    s1 = state(scene)
    also = []
    for k, (a, before, _after) in sorted(diff(s0, s1).items(), key=lambda kv: str(kv[0])):
        if k == key or k not in s0:
            continue
        sort = "pose" if a["field"] in POSES else "setting"
        preview = sort == "pose" and (k not in s_mid or C.same(s0[k][1], s_mid[k][1]))   # moved only to show the end
        also.append({"at": a, "before": before, "sort": sort, "preview": preview})
    t = C.make(at, field, words, f["words"], f["unit"], f["sort"], s0[key][1], _plain(value), s1[key][1], also,
               opened or S.now(), C.remarks(f["unit"], f["words"], value if field != "flip" else None, s_mid[key][1]))
    t["thing"] = {k: v for k, v in thing.items() if k in ("kind", "id", "name", "in")}
    scene[STAMP] = C.dumps(t)
    t["said"] = said
    TIMES["try_open_ms"] = (time.perf_counter() - t0) * 1000.0
    return t


def _inside_of(scene, kind: str, ref):
    if kind == "step":
        return next((a for a in scene.fresing.animations if any(b == ref for b in a.blocks)), None)
    if kind == "lead_row":
        return next((lm for lm in scene.fresing.lead_motions if any(r == ref for r in lm.rows)), None)
    return None


def _put_back(scene, t: dict, poses_only: bool = False) -> tuple:
    """Every ``before`` written back: the tried value first, then the settings it dragged along, the poses last (a
    limit put back first could clamp them again), the sliders' numbers at the very end. Every row is found by its
    lasting id at this moment. Returns (the addresses gone, what could not be written – in words)."""
    rows = [] if poses_only else [(t["at"], t["before"], "setting")]
    rows += [(a["at"], a["before"], a["sort"]) for a in t.get("also", [])
             if not poses_only or (a["sort"] == "pose" and a.get("preview"))]
    gone, errors = [], []
    found = []
    for at, before, sort in rows:
        if resolve(scene, at) is None:
            gone.append(at)
        else:
            found.append((at, before, sort))

    def one(at, before):
        try:
            put(scene, at, before)
        except Exception as exc:  # noqa: BLE001 – say it, go on with the rest
            errors.append(f"{at['name']} {at['field']}: {exc}")

    for want in ("setting", "pose"):
        for at, before, sort in found:
            if sort == want and at["field"] != "position":
                one(at, before)
    for at, before, _sort in found:
        if at["field"] == "position":
            one(at, before)
    settle(scene)
    return gone, errors


def _not_back(scene, t: dict) -> str:
    """'' when the tried value reads back as its ``before``, else what it reads (put back is only said when true)."""
    try:
        now = read(scene, t["at"])
    except KeyError:
        return ""
    if C.same(now, t["before"], 1e-6):
        return ""
    return f"it reads {C.show(t['unit'], now)}"


def reset_try(scene) -> str:
    """Reset: every old value back, the stamp off. Returns the one line ("put back: Boom highest angle 75°"). The
    thing gone: "The joint is gone – there is nothing to put back" (the try closes; what else it moved is put back).
    A value changed by hand under the open try is said – the old value still goes back."""
    _no_save_running(scene)
    t = read_try(scene)
    if t is None:
        return ""
    t0 = time.perf_counter()
    if t.get("broken"):
        _drop_stamp(scene)
        line = "The open try's mark could not be read – it was taken off; check the values by hand"
        _say(line)
        return line
    name = _name_now(scene, t)
    try:
        hand = C.hand_words(t, read(scene, t["at"]))
        there = True
    except KeyError:
        hand, there = "", False
    raw = scene.get(STAMP)
    _gone, errors = _put_back(scene, t)
    _drop_stamp(scene)
    for other in _scenes_with_try():                 # the same try on a Linked Copy of the scene: closed with it
        if other.get(STAMP) == raw:
            del other[STAMP]
    if not there:
        line = C.gone_line(t)
    else:
        miss = _not_back(scene, t)
        if miss:
            line = f"Not put back: {C.line(t, name, t['before'])} – {miss}"
        else:
            line = f"put back: {C.line(t, name, t['before'])}" + (f" – {hand}" if hand else "")
    if errors:
        line += " – could not put back " + "; ".join(errors)
    _say(line)
    TIMES["try_reset_ms"] = (time.perf_counter() - t0) * 1000.0
    return line


def apply_try(scene, store=None) -> dict:
    """Apply: what stands in the project at this moment stays, and THAT is what the record holds (a value typed by
    hand under the open try counts: ``tried`` = what the try asked, ``proposed`` = ``written`` = what stands, the
    title says the written one). What was only shown (a pose) is put back; the stamp goes; the record and its
    ``record.set`` line with the value read back go into the review folder (``store``, or the project's own – a
    project never saved has none yet: said in ``rec["says"]``). The thing gone: the try closes, in words."""
    _no_save_running(scene)
    t = read_try(scene)
    if t is None:
        raise TryRefused("No try is open")
    if t.get("broken"):
        reset_try(scene)
        raise TryRefused("The open try's mark could not be read – it was taken off; nothing was applied")
    try:
        read(scene, t["at"])
    except KeyError:
        _put_back(scene, t)
        _drop_stamp(scene)
        line = C.gone_line(t, "apply")
        _say(line)
        raise TryRefused(line) from None
    _put_back(scene, t, poses_only=True)
    written = read(scene, t["at"])
    hand = C.hand_words(t, written)
    name = _name_now(scene, t)
    title = C.line(t, name, written) if hand and t["field"] not in ("flip", "axis") else C.line(t, name)
    also = []
    for a in t.get("also", []):
        if a.get("preview"):
            continue
        try:
            now = read(scene, a["at"])
        except KeyError:
            now = None
        also.append({"at": a["at"], "sort": a["sort"], "before": a["before"], "written": now})
    thing = dict(t["thing"], name=name)
    rec = {"title": title, "thing": thing, "field": t["field"], "unit": t["unit"], "sort": t["sort"],
           "before": t["before"], "tried": t["value"], "proposed": written if hand else t["value"], "written": written,
           "also": also, "says": ""}
    if hand:
        rec["says"] = f"tried: {C.show(t['unit'], t['value'])} – {hand}; the record holds what stands"
    _drop_stamp(scene)
    rec.update(_write_record(scene, rec, store))
    line = f"applied: {title}" + (f" – {rec['not_written']}" if rec.get("not_written") else "")
    _say(line)
    return rec


def _write_record(scene, rec: dict, store) -> dict:
    """The record + its ``record.set`` line (the value read back) appended to the review folder."""
    try:
        st = store if store is not None else RT.store(scene)
        body = S.record_body("", 0, rec["title"], rec["thing"], "set", rec["field"], system="motion",
                             function=FUNCTIONS.get(rec["thing"]["kind"], "motion"), unit=rec["unit"],
                             sort=rec["sort"], proposed=rec["proposed"], before=rec["before"], why=rec["says"],
                             state="applied")
        rid = S.new_id("c")
        st.append("record", rid, body)
        st.append("record.set", rid, S.set_body(rec["written"], st.who.get("name", "") or "review", "applied",
                                                [{"at": a["at"], "before": a["before"], "written": a["written"]}
                                                 for a in rec["also"]], tried=rec["tried"]))
        return {"id": rid, "not_written": ""}
    except (S.Refused, OSError) as exc:
        return {"id": "", "not_written": f"not written into the review notes: {exc}"}


# ------------------------------------------------------------------------------------------------ saving and opening

def _restore(scene, target: dict) -> list:
    """The project back to a state read a moment ago (same things): settings, then poses, then the sliders. Returns
    what could not be written."""
    rows = [(a, target[k][1]) for k, (a, _x, _y) in diff(state(scene), target).items() if k in target]
    errors = []
    for want in ("setting", "value", "position"):
        for a, v in rows:
            sort = a["field"] if a["field"] in POSES else "setting"
            if sort != want:
                continue
            try:
                put(scene, a, v)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{a['name']} {a['field']}: {exc}")
    settle(scene)
    return errors


def _scenes_with_try():
    return [sc for sc in bpy.data.scenes if getattr(sc, "library", None) is None and STAMP in sc]


SAVING = "fr_try_saving"             # on a scene for the moment its file is written: which save took its try out


def _has_frame(t: dict) -> bool:
    return t["at"]["field"] == "frame" or any(a["at"]["field"] == "frame" for a in t.get("also", []))


def _places() -> dict:
    """Every object's own place and rest place, exactly (an axis put back and tried again by its setter lands a
    fraction of a micrometre off, and that added up save after save – the independent tester of 0777)."""
    from . import build
    out = {}
    for ob in bpy.data.objects:
        if getattr(ob, "library", None) is not None:
            continue
        rest = ob.get(build.PROP_REST_BASIS)
        out[ob.name] = (ob.matrix_basis.copy(), list(rest) if rest is not None else None)
    return out


def _put_places(places: dict) -> None:
    from . import build
    for name, (basis, rest) in places.items():
        ob = bpy.data.objects.get(name)
        if ob is None or getattr(ob, "library", None) is not None:
            continue
        if ob.matrix_basis != basis:
            ob.matrix_basis = basis
        if rest is not None and list(ob.get(build.PROP_REST_BASIS) or []) != rest:
            ob[build.PROP_REST_BASIS] = rest                # (the same length: as build.set_mat writes it)


def _live(frame: dict, name: str):
    """The frame's held try of scene ``name`` while that scene still carries the frame's mark (a save in progress);
    None for a save whose end Blender never told and whose scene has since been undone or opened anew."""
    h = frame["scenes"].get(name)
    sc = bpy.data.scenes.get(name)
    if h is None or sc is None or sc.get(SAVING) != frame["token"]:
        return None
    return h


def _drop_stale() -> None:
    _FRAMES[:] = [f for f in _FRAMES if not f["scenes"] or any(_live(f, n) for n in f["scenes"])]


@persistent
def _on_save_pre(*_args):
    """Every try out of the project for the moment the file is written. All tried states are read FIRST (two scenes
    may share objects: a Linked Copy), then each try is put back. A save started inside another save's handlers finds
    the stamps already out: its own frame holds nothing."""
    _drop_stale()
    frame = {"token": S.new_id("s"), "scenes": {}, "places": None}
    _FRAMES.append(frame)
    try:
        found = []
        for sc in _scenes_with_try():
            t = read_try(sc)
            if t is None or t.get("broken"):
                continue                                    # cannot be put back: the file carries the mark
            found.append((sc, t, sc[STAMP], state(sc)))
        if not found:
            return
        if any(_has_frame(t) for _sc, t, _r, _s in found):
            frame["places"] = _places()
        for sc, t, raw, tried in found:
            _gone, errors = _put_back(sc, t)
            if errors:                                      # the old value cannot go in: leave it all as it was –
                _restore(sc, tried)                         # the file carries the stamp, opening it puts it right
                _say(f"This save holds a try ({t['words']}): the old value could not be put into the file "
                     f"({errors[0]}). The file carries the try's mark – the old value is put back when it is opened")
                continue
            del sc[STAMP]
            sc[SAVING] = frame["token"]
            frame["scenes"][sc.name] = {"raw": raw, "state": tried, "t": t}
    except Exception as exc:  # noqa: BLE001 - never stop a save; the file then carries the mark
        print(f"Fresing Render (try): the try was not taken out of the file: {exc}")


def _after_save(failed: bool = False) -> None:
    """After the file was written – or could NOT be written: the tries of THIS save stand again exactly as they
    stood (the last frame: a save inside another save ends first)."""
    if not _FRAMES:
        return
    frame = _FRAMES.pop()
    live = [(n, h) for n, h in frame["scenes"].items() if _live(frame, n) is not None]
    for name, h in reversed(live):
        sc = bpy.data.scenes[name]
        del sc[SAVING]
        try:
            errors = _restore(sc, h["state"])
        except Exception as exc:  # noqa: BLE001
            errors = [str(exc)]
        if errors:                                          # never a stamp over values that are not the try's:
            _put_back(sc, h["t"])                           # the try is closed, and said
            _say(f"The try ({h['t']['words']}) was closed by this save – the old value stands ({errors[0]})")
            continue
        sc[STAMP] = h["raw"]
    if live and frame["places"] is not None:
        _put_places(frame["places"])
        for name, _h in live:
            settle(bpy.data.scenes[name])
    if live and failed:
        _say("The file could not be written – the open try stands as it was")


@contextlib.contextmanager
def taken_out():
    """For a file the app writes past Blender's save (a Copy for another project, task 0835h): every open try out of the
    project while it is written, exactly as at a save, and standing again after it. ``TryRefused`` when an old value
    cannot be put back: then nothing is to be written."""
    if not _scenes_with_try():
        yield
        return
    _on_save_pre()
    try:
        if _scenes_with_try():
            raise TryRefused("a try is open whose old value cannot be put back: Apply or Reset it, then copy again")
        yield
    finally:
        _after_save()


@persistent
def _on_save_post(*_args):
    _after_save()


@persistent
def _on_save_fail(*_args):
    _after_save(failed=True)


@persistent
def _on_load_pre(*_args):
    _FRAMES.clear()                                         # another file: nothing of the last one is held


@persistent
def _on_load_post(*_args):
    _FRAMES.clear()
    for sc in bpy.data.scenes:
        if getattr(sc, "library", None) is None and SAVING in sc:
            del sc[SAVING]                                  # (a mark a crash during a save left in the file)
    for sc in _scenes_with_try():
        try:
            repair(sc)
        except Exception as exc:  # noqa: BLE001 - never stop a file from opening
            print(f"Fresing Render (try): a file's try was not put right: {exc}")


def repair(scene) -> str:
    """A file that still carries a try (an autosave, a crash file, an old build): the values before the try go back,
    said once (``scene.fresing.last_message`` and the console)."""
    t = read_try(scene)
    if t is None:
        return ""
    if t.get("broken"):
        _drop_stamp(scene)
        line = ("This file carries the mark of a try that cannot be read – it was taken off; the values stand as they "
                "were saved")
    else:
        name = _name_now(scene, t)
        there = resolve(scene, t["at"]) is not None
        _gone, errors = _put_back(scene, t)
        _drop_stamp(scene)
        line = C.saved_with_try_line(t, name, gone=not there)
        if errors:
            line += " – could not put back " + "; ".join(errors)
        elif there and _not_back(scene, t):
            line += f" (not exactly: {_not_back(scene, t)})"
    _say(line)
    print("Fresing Render:", line)
    try:
        scene.fresing.last_message = line
    except Exception:  # noqa: BLE001
        pass
    return line


_HANDLERS = (("save_pre", _on_save_pre), ("save_post", _on_save_post), ("save_post_fail", _on_save_fail),
             ("load_pre", _on_load_pre), ("load_post", _on_load_post))


def register_handlers() -> None:
    for where, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, where)
        if fn not in lst:
            lst.append(fn)


def unregister_handlers() -> None:
    for where, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, where)
        while fn in lst:
            lst.remove(fn)
    _FRAMES.clear()


# ------------------------------------------------------------------------------------------------ the gate on buttons

def gated(cls) -> bool:
    """Does this ``fresing.*`` button wait while a try is open? Every one that changes the project (``UNDO``) or
    writes something out (``fr_try_gate``), unless it says why it is safe (``fr_with_try``)."""
    if not getattr(cls, "bl_idname", "").startswith("fresing."):
        return False
    if getattr(cls, "fr_with_try", ""):
        return False
    return "UNDO" in set(getattr(cls, "bl_options", ()) or ()) or bool(getattr(cls, "fr_try_gate", ""))


def _what(op) -> str:
    try:
        return op.bl_label or "This button"
    except Exception:  # noqa: BLE001
        return "This button"


def refuse(op, context) -> bool:
    """True (said, with Apply / Reset offered) when a try is open – the call the app's own buttons make first."""
    scene = getattr(context, "scene", None)
    if not isinstance(scene, bpy.types.Scene) or not (_FRAMES or _scenes_with_try()):
        return False
    line = blocked(scene)
    if not line:
        return False
    text = f"{_what(op)} waits. {line}"
    try:
        op.report({"WARNING"}, text)
    except Exception:  # noqa: BLE001
        pass
    _say(text)
    offer(context, text)
    return True


def offer(context, text: str) -> None:
    """A small window with the refusal and the two buttons (not in a background run)."""
    if bpy.app.background or getattr(context, "window", None) is None:
        return

    def draw(menu, _ctx):
        col = menu.layout.column()
        col.label(text=text)
        if STAMP not in _ctx.scene:                          # (another scene's try: applied or reset there)
            return
        row = col.row()
        row.operator("fresing.review_try_apply", text="Apply")
        row.operator("fresing.review_try_reset", text="Reset")
    try:
        context.window_manager.popup_menu(draw, title="A try is open", icon="INFO")
    except Exception:  # noqa: BLE001
        pass


def _wrap(fn, invoke: bool):
    if invoke:
        def call(self, context, event):
            if refuse(self, context):
                return {"CANCELLED"}
            return fn(self, context, event)
    else:
        def call(self, context):
            if refuse(self, context):
                return {"CANCELLED"}
            return fn(self, context)
    call.__doc__ = fn.__doc__
    call._fr_try = True
    for k in ("_fr_usage",):
        if getattr(fn, k, False):
            setattr(call, k, True)
    return call


def guard(cls) -> None:
    """Put the gate round a button's ``invoke`` and ``execute`` (before it is registered; ``panels.install`` calls
    it for every ``fresing.*`` operator)."""
    if not (isinstance(cls, type) and issubclass(cls, bpy.types.Operator)) or not gated(cls):
        return
    from . import usage
    for attr in ("invoke", "execute"):
        if attr not in usage._own_methods(cls):              # never give a button an invoke it does not have
            continue
        fn = getattr(cls, attr, None)
        if fn is None or getattr(fn, "_fr_try", False):
            continue
        setattr(cls, attr, _wrap(fn, attr == "invoke"))


# ------------------------------------------------------------------------------------------------ the buttons

def _undo_step(message: str) -> None:
    from . import ops_panels
    ops_panels.undo_step(message[:60])


class FRESING_OT_review_try(bpy.types.Operator):
    """Tries a value on the model: it drives the model at once, but nothing counts until Apply – Reset puts the old
    value back. Save, Build, a render, the queue and every export wait while a try is open"""

    bl_idname = "fresing.review_try"
    bl_label = "Try"
    bl_options = {"REGISTER", "INTERNAL"}
    fr_with_try = "it opens a try (an open one is reset first, in words)"

    thing: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The link of the thing to try a value on")
    field: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The value to try")
    value: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The tried value, as JSON")

    def execute(self, context):
        scene = context.scene
        try:
            lk = json.loads(self.thing)
            value = json.loads(self.value)
        except ValueError:
            self.report({"ERROR"}, "The try could not be read")
            return {"CANCELLED"}
        from ..core import review_things as T
        if not T.is_link(lk):
            self.report({"ERROR"}, "The thing to try could not be read")
            return {"CANCELLED"}
        r = RT.resolve(scene, lk, write=False)
        if r.get("thing") is None:
            self.report({"WARNING"}, T.says(r) or "The thing is no longer in the project")
            return {"CANCELLED"}
        try:
            t = open_try(scene, lk["kind"], r["thing"].ref, self.field, value, r["thing"].inside)
        except TryRefused as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        if t.get("said"):
            self.report({"INFO"}, t["said"])
        for x in t.get("remarks", []):
            self.report({"WARNING"}, x)
        _undo_step(f"Try: {t['words']}")
        return {"FINISHED"}


class FRESING_OT_review_try_apply(bpy.types.Operator):
    """Keeps the tried value: it counts from now on, and a record of the change goes into the project's review notes
    (beside the project) with the value read back"""

    bl_idname = "fresing.review_try_apply"
    bl_label = "Apply"
    bl_options = {"REGISTER", "INTERNAL"}
    fr_with_try = "it closes the try"

    @classmethod
    def poll(cls, context):
        return context.scene is not None and STAMP in context.scene

    def execute(self, context):
        try:
            rec = apply_try(context.scene)
        except TryRefused as exc:
            self.report({"WARNING"}, str(exc))
            _undo_step("Try closed")
            return {"FINISHED"}
        self.report({"INFO"}, f"Applied: {rec['title']}" + (f" – {rec['not_written']}" if rec.get("not_written")
                                                            else ""))
        _undo_step(f"Apply: {rec['title']}")
        return {"FINISHED"}


class FRESING_OT_review_try_reset(bpy.types.Operator):
    """Puts the value from before the try back (and everything the try moved with it): nothing of the try counts"""

    bl_idname = "fresing.review_try_reset"
    bl_label = "Reset"
    bl_options = {"REGISTER", "INTERNAL"}
    fr_with_try = "it closes the try"

    @classmethod
    def poll(cls, context):
        return context.scene is not None and STAMP in context.scene

    def execute(self, context):
        try:
            line = reset_try(context.scene)
        except TryRefused as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, line[:1].upper() + line[1:] if line else "No try was open")
        _undo_step(f"Reset: {line[10:]}" if line.startswith("put back: ") else "Reset the try")
        return {"FINISHED"}


CLASSES = (FRESING_OT_review_try, FRESING_OT_review_try_apply, FRESING_OT_review_try_reset)
