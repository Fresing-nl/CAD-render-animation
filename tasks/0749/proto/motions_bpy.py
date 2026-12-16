"""Study 0749 – prototype piece B: review the motions, on a real scene (DESIGN.md sections 4, 5, 6). Branch only.

Calls the app's own functions from the outside; nothing in ``fresing_render/`` is changed.

- ``steps(scene)``      the review steps in order, from the base outwards (B5)
- ``card(scene, step)`` what one step shows, as plain data (B1); ``fields`` = what can be tried there
- ``open_try`` / ``apply_try`` / ``reset_try`` / ``blocked`` / ``gate`` and the save / load handlers (B2)
- ``checks(scene, step)`` the checks of one motion in words (B3)
- ``print_now`` / ``mark_checked`` / ``marks_now`` the "checked" mark that falls off by itself (B4)
- ``candidates`` / ``choose`` two proposals for one motion, the same checks on both (B6)

A *step* is plain data ({"kind", "name"[, "anim", "index"], "depth", "link"}): the scene's own items are looked up
again at every call (a reference to a collection item goes stale when its list grows – CLAUDE.md section 8).
"""
from __future__ import annotations

import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import things_bpy as TB  # noqa: E402
from review import checks as C  # noqa: E402
from review import store as S  # noqa: E402
from review import things as T  # noqa: E402

FR_TRY = "fr_try"                  # on the scene while a try is open: the Try as JSON (DESIGN section 4)
MOMENTS = 5                        # values of a motion looked at by the test move (its two ends included)
PAIR_BUDGET = 400                  # pair tests at most for one motion's "clashes on the way"
GAP_POINTS = 400                   # points of a part at most for a gap (0593)
SAID: list = []                    # the lines the prototype said to the user (load_post's "put back", resets)
TIMES: dict = {}                   # the last measured times (ms), by what


def _bpy():
    import bpy
    return bpy


def _app():
    from fresing_render.blender import animation, build, clash, cylinders, joints, lead_motions, linkages, logic
    return animation, build, clash, cylinders, joints, lead_motions, linkages, logic


# =====================================================================================================================
# looking things up (by name, every time)
# =====================================================================================================================

def ref(scene, step: dict):
    """The scene's own item of a step, looked up now (None when it is gone)."""
    s = scene.fresing
    k = step["kind"]
    if k in ("joint", "coupling"):
        return s.joints.get(step["name"])
    if k == "cylinder":
        return s.cylinders.get(step["name"])
    if k == "mechanism":
        return s.mechanisms.get(step["name"])
    if k == "lead":
        return s.lead_motions.get(step["name"])
    if k == "step":
        a = s.animations.get(step["anim"])
        if a is None or not 0 <= step["index"] < len(a.blocks):
            return None
        return a.blocks[step["index"]]
    return None


def _link_kind(step: dict) -> str:
    return {"coupling": "joint"}.get(step["kind"], step["kind"])


def link_of(scene, step: dict, give: bool = True) -> dict:
    """The step's link; ``give`` = it gets its lasting id now (rule L1: when first linked)."""
    r = ref(scene, step)
    kind = _link_kind(step)
    if r is None:
        return T.link(kind, "", step["name"])
    if give:
        if kind == "step":
            return TB.link_to(scene, "step", r, scene.fresing.animations.get(step["anim"]))
        return TB.link_to(scene, kind, r)
    inside = None
    if kind == "step":
        a = scene.fresing.animations.get(step["anim"])
        inside = T.link("animation", TB.id_of("animation", a), a.name)
    return T.link(kind, TB.id_of(kind, r), TB._name(kind, r), inside)


def step_of_link(scene, lk: dict):
    """The review step a link points at now (by id, then by name – rule L2), or None when the thing is gone."""
    r = TB.resolve(scene, lk)
    if r["thing"] is None:
        return None
    for st in steps(scene):
        if _link_kind(st) != lk["kind"]:
            continue
        x = ref(scene, st)
        if x is not None and x == r["thing"].ref:
            return st
    return None


def carrier(scene, j):
    """The joint that carries joint ``j``: the nearest joint above its arrow in Blender's own parent chain (it
    rides on that joint, or sits on a part that joint moves). None for a joint on the standing model."""
    _a, build, *_ = _app()
    p = j.frame.parent if j.frame is not None else None
    seen = 0
    while p is not None and seen < 10000:
        seen += 1
        if p.get(build.PROP_KIND) == "joint":
            name = p.get("fr_joint", "")
            k = scene.fresing.joints.get(name)
            if k is not None and k.motion == p:
                return k
            for k in scene.fresing.joints:
                if k.motion == p:
                    return k
        p = p.parent
    return None


def _step_words(scene, a, b) -> str:
    animation = _app()[0]
    try:
        return b.name or animation.block_label(b, scene)
    except Exception:  # noqa: BLE001
        return b.name or TB.step_words(b)


KIND_WORDS = {"joint": "joint", "coupling": "coupling (a joint that follows another)", "cylinder": "cylinder",
              "mechanism": "mechanism", "lead": "lead motion", "step": "animation step"}


def steps(scene) -> list:
    """The review steps in order – **from the base outwards** (B5): a joint comes after the joint that carries it
    and after the joint it follows; right after a joint come the cylinders on it and the mechanism it drives, then
    what rides on it. Then the lead motions (one that runs others after those), then every animation's motion steps
    in the film's order."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    from fresing_render.blender import steps as step_kinds
    t0 = time.perf_counter()
    s = scene.fresing
    js = list(s.joints)
    names = [j.name for j in js]
    car = {}
    for j in js:
        k = carrier(scene, j) if joints.is_valid(j) else None
        car[j.name] = k.name if k is not None else ""
    kids: dict = {}
    for n in names:
        kids.setdefault(car[n], []).append(n)
    arm: dict = {}                                    # joint name -> [cylinder names] / [mechanism names]
    loose_c = []
    for c in s.cylinders:
        try:
            aj, _why = cylinders.arm_joint(scene, c)
        except Exception:  # noqa: BLE001
            aj = None
        (arm.setdefault(aj.name, {"c": [], "m": []})["c"] if aj is not None else loose_c).append(c.name)
    loose_m = []
    for m in s.mechanisms:
        ij = linkages.input_joint(scene, m)
        (arm.setdefault(ij.name, {"c": [], "m": []})["m"] if ij is not None else loose_m).append(m.name)
    out, done = [], set()

    def emit(kind, name, depth, **more):
        out.append({"kind": kind, "name": name, "depth": depth, **more})

    def walk(n, depth):
        if n in done:
            return
        j = s.joints.get(n)
        if j.follows and j.follows in names and j.follows not in done and j.follows != n:
            return                                    # after the joint it follows (taken up again below)
        done.add(n)
        emit("coupling" if j.follows else "joint", n, depth)
        for m in arm.get(n, {}).get("m", []):
            emit("mechanism", m, depth)
        for c in arm.get(n, {}).get("c", []):
            emit("cylinder", c, depth)
        for k in kids.get(n, []):
            walk(k, depth + 1)

    def depth_of(n):
        d, seen = 0, set()
        while car.get(n) and n not in seen:
            seen.add(n)
            n = car[n]
            d += 1
        return d

    for _round in range(len(names) + 1):
        before = len(done)
        for n in names:
            if n not in done and (not car[n] or car[n] in done):
                walk(n, depth_of(n))
        if len(done) == before:
            break
    for n in names:                                   # a loop of followers (never made by the app): still listed
        if n not in done:
            done.add(n)
            emit("coupling" if s.joints[n].follows else "joint", n, depth_of(n))
    for c in loose_c:
        emit("cylinder", c, 0)
    for m in loose_m:
        emit("mechanism", m, 0)
    lead_done: set = set()
    leads = [lm.name for lm in s.lead_motions]
    for _round in range(len(leads) + 1):
        for lm in s.lead_motions:
            if lm.name in lead_done:
                continue
            need = {r.child for r in lm.rows if lead_motions.is_child(r) and r.child in leads}
            if need <= lead_done or _round == len(leads):
                lead_done.add(lm.name)
                emit("lead", lm.name, 0)
    motion = set(step_kinds.ids(motion=True)) | {"LEAD"}      # a Lead motion step moves joints too
    for a in s.animations:
        for i, b in enumerate(a.blocks):
            if b.kind in motion:
                emit("step", _step_words(scene, a, b), 0, anim=a.name, index=i, step_kind=b.kind)
    for st in out:
        st["link"] = link_of(scene, st, give=False)
        st["words"] = f'{KIND_WORDS[st["kind"]]} "{st["name"]}"' + (f' in "{st["anim"]}"' if "anim" in st else "")
    TIMES["steps_ms"] = (time.perf_counter() - t0) * 1000.0
    return out


def find_step(scene, kind: str, name: str, anim: str = "", index: int | None = None) -> dict:
    for st in steps(scene):
        if st["kind"] == kind and (st["name"] == name or (kind == "step" and index is not None)) and \
                (kind != "step" or (st["anim"] == anim and (index is None or st["index"] == index))):
            return st
    if kind == "joint":
        return find_step(scene, "coupling", name)
    raise KeyError(f"no {kind} '{name}'")


# =====================================================================================================================
# the state: every value a card can change, as flat plain data (for side effects, put-back and the tests)
# =====================================================================================================================

JOINT_FIELDS = ("use_limits", "rot_min", "rot_max", "slide_min", "slide_max", "couple_ratio", "couple_offset_angle",
                "couple_offset_dist")
STEP_FIELDS = ("enabled", "start", "duration", "easing", "use_from", "from_angle", "to_angle", "from_dist", "to_dist",
               "from_height", "to_height")
ROW_FIELDS = ("v0", "v1", "start", "end", "easing")
POSES = ("value", "position")       # fields that are a pose (who claims them: nobody – DESIGN section 3)


def _flat(m) -> list:
    return [float(x) for row in m for x in row]


def state(scene) -> dict:
    """{("joint", "Boom", "rot_max"): 1.31, …}: every setting and pose the review can touch, read now. A key is a
    tuple (kind, name, field) – a step's is ("step", animation, index, field) –, never one text cut at a sign a
    name may hold (the independent tester's joint "Boom|left")."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    s = scene.fresing
    out = {}
    for j in s.joints:
        p = ("joint", j.name)
        out[p + ("value",)] = float(joints.get_value(j))
        for f in JOINT_FIELDS:
            out[p + (f,)] = getattr(j, f)
        out[p + ("follows",)] = j.follows
        out[p + ("kind",)] = j.kind
        out[p + ("is_motor",)] = bool(j.is_motor)
        out[p + ("frame",)] = _flat(j.frame.matrix_basis) if j.frame is not None else []
    for c in s.cylinders:
        p = ("cylinder", c.name)
        out[p + ("closed_length",)] = c.closed_length
        out[p + ("full_stroke",)] = c.full_stroke
        out[p + ("mode",)] = c.mode
    for lm in s.lead_motions:
        p = ("lead", lm.name)
        out[p + ("seconds",)] = lm.seconds
        out[p + ("position",)] = float(lm.position)
        for i, r in enumerate(lm.rows):
            for f in ROW_FIELDS:
                out[p + (f"row{i}.{f}",)] = getattr(r, f)
    for a in s.animations:
        for i, b in enumerate(a.blocks):
            for f in STEP_FIELDS:
                out[("step", a.name, i, f)] = getattr(b, f)
    out[BUILT] = s.anim_baked
    return out


BUILT = ("scene", "", "built")


def read_one(scene, key: tuple):
    """One value of ``state`` read alone (Reset and Apply ask only the tried value: no pass over the project)."""
    joints = _app()[4]
    s = scene.fresing
    kind, name, f = key[0], key[1], key[-1]
    if kind == "joint":
        j = s.joints[name]
        if f == "value":
            return float(joints.get_value(j))
        if f == "frame":
            return _flat(j.frame.matrix_basis) if j.frame is not None else []
        return bool(j.is_motor) if f == "is_motor" else getattr(j, f)
    if kind == "cylinder":
        return getattr(s.cylinders[name], f)
    if kind == "lead":
        lm = s.lead_motions[name]
        if f == "position":
            return float(lm.position)
        if "." in f:
            row, ff = f.split(".")
            return getattr(lm.rows[int(row[3:])], ff)
        return getattr(lm, f)
    if kind == "step":
        return getattr(s.animations[key[1]].blocks[int(key[2])], f)
    return s.anim_baked


def _same(a, b, tol: float = 1e-7) -> bool:
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, bool) or isinstance(b, bool) or isinstance(a, str) or isinstance(b, str):
        return a == b
    return abs(float(a) - float(b)) <= tol


def diff(a: dict, b: dict, tol: float = 1e-7) -> dict:
    """{key: (in a, in b)} for every key that differs."""
    return {k: (a.get(k), b.get(k)) for k in sorted(set(a) | set(b))
            if k not in a or k not in b or not _same(a[k], b[k], tol)}


def largest(a: dict, b: dict) -> float:
    """The largest number-difference between two states (the put-back proof's figure)."""
    worst = 0.0
    for k in set(a) & set(b):
        x, y = a[k], b[k]
        if isinstance(x, (list, tuple)):
            worst = max([worst] + [abs(p - q) for p, q in zip(x, y)])
        elif not isinstance(x, (str, bool)):
            worst = max(worst, abs(float(x) - float(y)))
    return worst


def settle(scene, mechanisms: bool = True) -> None:
    """Blender works the scene out; mechanisms, hoses and cables follow the joints (in a background run nothing
    asks them to – ``lead_motions.follow`` is what Go to pose and the lead slider use)."""
    bpy = _bpy()
    lead_motions = _app()[5]
    bpy.context.view_layer.update()
    if mechanisms and (len(scene.fresing.mechanisms) or getattr(scene.fresing, "flexes", None)):
        try:
            lead_motions.follow(scene)
        except Exception as exc:  # noqa: BLE001
            SAID.append(f"(follow: {exc})")
    bpy.context.view_layer.update()


def set_axis_basis(scene, j, basis) -> None:
    """Put a joint's arrow back on an exact place: ``joints.set_axis`` with the WHOLE frame matrix (the arrow's
    matrix on what it sits on) instead of origin + direction – a direction alone leaves the arrow's turn about
    itself open (CLAUDE.md section 8). Same steps as the app's ``set_axis``; the app has no such entry yet (v2)."""
    from mathutils import Matrix

    from fresing_render.blender import build, cylinders, joints
    basis = Matrix([basis[i * 4:i * 4 + 4] for i in range(4)]) if not isinstance(basis, Matrix) else basis
    above_js = joints.riders(scene, j)
    ref_ob = j.frame.parent
    with joints.cad_pose(scene, objs=[j.motion, ref_ob, *joints.members(j), *(r.frame for r in above_js)]):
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


def put(scene, key: tuple, value) -> None:
    """Write one value of ``state`` back with the app's own setter for it (``key`` as ``state`` gives it now)."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    s = scene.fresing
    kind, name, rest = key[0], key[1], key[-1]
    if kind == "joint":
        j = s.joints.get(name)
        if j is None:
            return
        if rest == "value":
            if not j.follows:
                joints.set_value(j, float(value), use_limits=False)
        elif rest == "frame":
            set_axis_basis(scene, j, list(value))
        elif rest == "follows":
            j.follows = value
        elif rest in JOINT_FIELDS:
            setattr(j, rest, value)
    elif kind == "cylinder":
        c = s.cylinders.get(name)
        if c is None:
            return
        if rest == "mode":
            cylinders.set_mode(scene, c, value)
        else:
            setattr(c, rest, value)
    elif kind == "lead":
        lm = s.lead_motions.get(name)
        if lm is None:
            return
        if rest == "position":
            lm["position"] = min(max(float(value), 0.0), 100.0)      # the slider only: the joints are put back
        elif rest == "seconds":                                       # themselves
            lm.seconds = value
        else:
            row, f = rest.split(".")
            with lead_motions.quiet():
                setattr(lm.rows[int(row[3:])], f, value)
    elif kind == "step":
        setattr(s.animations[key[1]].blocks[int(key[2])], key[3], value)


# ---- lasting addresses: what a try's stamp holds instead of names and places in a list ----

AT_WORDS = {"joint": "joint", "cylinder": "cylinder", "lead": "lead motion", "step": "step", "mechanism": "mechanism",
            "coupling": "joint", "scene": "project"}


def at_of(scene, key: tuple) -> dict:
    """The lasting address of one ``state`` value: kind, the thing's id (given NOW – rule L1), its name at this
    moment, the field – separate items. A step is its ``fr_step_id`` inside its animation's id, never its index."""
    s = scene.fresing
    kind = key[0]
    if kind == "scene":
        return {"kind": "scene", "id": "", "name": "", "field": key[-1]}
    if kind == "step":
        a = s.animations[key[1]]
        b = a.blocks[int(key[2])]
        return {"kind": "step", "id": TB.give_id("step", b), "name": TB._name("step", b), "field": key[3],
                "anim_id": TB.give_id("animation", a), "anim": a.name}
    r = {"joint": s.joints, "cylinder": s.cylinders, "lead": s.lead_motions}[kind][key[1]]
    return {"kind": kind, "id": TB.give_id(kind, r), "name": r.name, "field": key[-1]}


def key_now(scene, at: dict):
    """The ``state`` key an address has NOW, found by its id: a rename or a move in the list changes nothing.
    None = the thing is gone. (Only a thing that could get no id is looked up by its name.)"""
    s = scene.fresing
    kind = at["kind"]
    if kind == "scene":
        return ("scene", "", at["field"])
    if kind == "step":
        for a in s.animations:
            if (TB.id_of("animation", a) != at["anim_id"]) if at.get("anim_id") else (a.name != at.get("anim")):
                continue
            for i, b in enumerate(a.blocks):
                if (TB.id_of("step", b) == at["id"]) if at["id"] else (TB._name("step", b) == at["name"]):
                    return ("step", a.name, i, at["field"])
        return None
    for r in {"joint": s.joints, "cylinder": s.cylinders, "lead": s.lead_motions}[kind]:
        if (TB.id_of(kind, r) == at["id"]) if at["id"] else (r.name == at["name"]):
            if "." in at["field"] and kind == "lead" and int(at["field"].split(".")[0][3:]) >= len(r.rows):
                return None                                  # the row itself is gone
            return (kind, r.name, at["field"])
    return None


def at_words(at: dict) -> str:
    """An address as a line for a list ("joint 'Boom' rot_max") – to read, never to look anything up with."""
    inside = f" in '{at['anim']}'" if at.get("anim") else ""
    return f"{AT_WORDS[at['kind']]} '{at['name']}'{inside} {at['field']}".strip()


# =====================================================================================================================
# B1 – the card
# =====================================================================================================================

FIELD_WORDS = {"value": "test value", "rot_min": "lowest angle", "rot_max": "highest angle",
               "slide_min": "shortest position", "slide_max": "furthest position", "use_limits": "limits",
               "flip": "the other way round", "axis": "axis and pivot", "couple_ratio": "ratio",
               "couple_offset_angle": "offset", "couple_offset_dist": "offset", "full_stroke": "full stroke",
               "closed_length": "closed length", "seconds": "seconds", "to": "target", "duration": "seconds",
               "start": "start", "easing": "motion", "enabled": "on / off", "v0": "value at 0 %",
               "v1": "value at 100 %", "end": "ends at", "stroke": "test stroke"}

# what must NOT be changed on a card, and why (B1) – corrected against the app's functions (results/b_notes.md)
NOT_HERE = {
    "joint": [("which parts move", "that is picking parts in the model (2 Structure / Add to joint), not a number"),
              ("turn or slide", "changing the kind resets every coupling's ratio (joints.set_kind): a new joint")],
    "coupling": [("the joint it follows", "changing who drives rebuilds the coupling (joints.set_follows checks "
                                         "loops): 4 Motion")],
    "cylinder": [("the two pins", "a click on the model; the cylinder is built again (cylinders.rebuild)"),
                 ("follows / drives the arm", "drive mode rewrites the arm joint's limits (cylinders.sync_limits)")],
    "mechanism": [("pins and links", "the Set-up window; the mechanism is built again"),
                  ("the driving joint's axis or way round", "the app refuses it: the axis belongs to the mechanism")],
    "lead": [("adding or removing rows", "its own editor (the bars)")],
    "step": [("the kind of step", "another kind is another step"),
             ("which joint it moves", "pick it in 6 Animation: the step's other fields mean something else then")],
}


def _vec(v, digits: int = 3) -> str:
    return "(" + ", ".join(f"{round(float(x), digits):g}" for x in v) + ")"


def _dir_words(d) -> str:
    """A direction as a person reads it: 'along +X', 'along −Y', or the numbers."""
    for i, ax in enumerate("XYZ"):
        if abs(abs(d[i]) - 1.0) < 1e-3:
            return f"{'+' if d[i] > 0 else '−'}{ax}"
    return _vec(d, 2)


def _label(ob) -> str:
    return ob.get("fr_name") or ob.name


def _moved_parts(scene, j) -> list:
    """The mesh parts joint ``j`` moves by its own parenting (members, what is under them, what rides on it)."""
    joints = _app()[4]
    out, seen = [], set()
    for ob in joints.moved_objects(scene, j):
        for x in [ob, *ob.children_recursive]:
            if x.type == "MESH" and x.get("fr_uid") and x.name not in seen:
                seen.add(x.name)
                out.append(x)
    return out


def fields(scene, step: dict) -> list:
    """What can be tried and applied on this step's card: [{"field", "words", "now", "unit", "sort"}]."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    r = ref(scene, step)
    if r is None:
        return []
    k = step["kind"]
    out = []

    def add(field, now, unit="", sort="setting", words=None):
        out.append({"field": field, "words": words or FIELD_WORDS.get(field.split(".")[-1], field), "now": now,
                    "unit": unit, "sort": sort})

    if k in ("joint", "coupling"):
        unit = "deg" if r.kind == "ROTATE" else "mm"
        lo, hi = ("rot_min", "rot_max") if r.kind == "ROTATE" else ("slide_min", "slide_max")
        drives = linkages.drives(scene, r)
        if k == "joint":
            add("value", joints.get_value(r), unit, "pose")
        add("use_limits", bool(r.use_limits))
        add(lo, getattr(r, lo), unit)
        add(hi, getattr(r, hi), unit)
        if drives is None:
            add("flip", False)
            o, d = joints.axis_world(r)
            add("axis", {"origin": list(o), "direction": list(d)}, "m")
        elif mechanism_way(scene, drives).startswith("The wrong way round"):
            add("flip", False, words="the other way round (back to its mechanism's)")     # only as the repair
        if k == "coupling":
            add("couple_ratio", r.couple_ratio, joints.ratio_unit(joints.leader(scene, r).kind, r.kind)
                if joints.leader(scene, r) is not None else "")
            off = "couple_offset_angle" if r.kind == "ROTATE" else "couple_offset_dist"
            add(off, getattr(r, off), unit)
    elif k == "cylinder":
        add("full_stroke", r.full_stroke, "mm")
        add("closed_length", r.closed_length, "mm")
    elif k == "mechanism":
        j = linkages.input_joint(scene, r)
        if j is not None:
            for f in fields(scene, {"kind": "joint", "name": j.name}):
                if f["field"] in ("use_limits", "rot_min", "rot_max", "slide_min", "slide_max", "value"):
                    f["words"] = f"the driving joint's {f['words']}"
                    out.append(f)
    elif k == "lead":
        add("seconds", r.seconds, "s")
        for i, row in enumerate(r.rows):
            if lead_motions.is_child(row):
                add(f"row{i}.start", row.start, "%", words=f"'{row.child}' starts at")
                add(f"row{i}.end", row.end, "%", words=f"'{row.child}' ends at")
                continue
            j = scene.fresing.joints.get(row.joint)
            unit = "mm" if j is not None and j.kind == "SLIDE" else "deg"
            for f in ROW_FIELDS:
                add(f"row{i}.{f}", getattr(row, f), unit if f in ("v0", "v1") else ("%" if f != "easing" else ""),
                    words=f"'{row.joint}' {FIELD_WORDS.get(f, f)}")
    elif k == "step":
        tf = _target_field(scene, r)
        if tf:
            add("to", getattr(r, tf), {"to_angle": "deg", "to_dist": "mm", "to_height": "mm"}[tf])
        if r.start_rule == "AT":                         # else the app works the start out from the step above
            add("start", r.start, "s")
        if r.length_rule == "OWN":                       # else it lasts as long as the step above / the whole film
            add("duration", r.duration, "s")
        add("easing", r.easing)
        add("enabled", bool(r.enabled))
    return out


def _target_field(scene, b) -> str:
    if b.kind == "JOINT":
        j = scene.fresing.joints.get(b.joint)
        return "" if j is None else ("to_angle" if j.kind == "ROTATE" else "to_dist")
    if b.kind == "MECHANISM":
        return "to_height"
    return ""


def card(scene, step: dict, measure: bool = True) -> dict:
    """What one review step shows, as plain data a person can read (B1). ``measure`` = also the test move's
    answers ("+ lifts", how far the parts go) – taken from the motion's sweep, made once and kept."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    t0 = time.perf_counter()
    r = ref(scene, step)
    k = step["kind"]
    out = {"kind": k, "kind_words": KIND_WORDS[k], "name": step["name"], "depth": step.get("depth", 0),
           "gone": r is None, "fields": [], "not_here": NOT_HERE.get(k, [])}
    if r is None:
        out["says"] = f'The {KIND_WORDS[k]} "{step["name"]}" is no longer in the project'
        return out
    out["fields"] = fields(scene, step)
    if k in ("joint", "coupling"):
        j = r
        turn = j.kind == "ROTATE"
        v = joints.get_value(j)
        o, d = joints.axis_world(j)
        parts = _moved_parts(scene, j)
        car = carrier(scene, j)
        seat = j.frame.parent
        out.update({
            "kind_words": ("joint – turns" if turn else "joint – slides") if k == "joint" else
            f"coupling – {'turns' if turn else 'slides'} with '{j.follows}'",
            "value": C.show(j.kind, v), "unit": "°" if turn else "mm",
            "axis": (f"turns about a line through {_vec(o)} m, pointing {_dir_words(d)}" if turn else
                     f"slides along {_dir_words(d)}"),
            "limits": (f"{C.show(j.kind, joints.limits(j)[0])} … {C.show(j.kind, joints.limits(j)[1])}"
                       if j.use_limits and not joints.is_motor(j) else
                       ("a motor: turns without end" if joints.is_motor(j) else "no limits")),
            "min": joints.limits(j)[0] if j.use_limits else None, "max": joints.limits(j)[1] if j.use_limits else None,
            "moves": {"n": len(parts), "names": sorted({_label(p) for p in parts})[:5]},
            "sits_on": (f"rides on joint '{car.name}'" if car is not None and seat is not None
                        and seat.get(build.PROP_KIND) == "joint" else
                        (f"'{_label(seat)}', which joint '{car.name}' moves" if car is not None else
                         (f"'{_label(seat)}' (stands still)" if seat is not None else "nothing"))),
        })
        if k == "coupling":
            lead = joints.leader(scene, j)
            out["follows"] = (f"'{j.follows}' × {j.couple_ratio:g} "
                              f"{joints.ratio_unit(lead.kind, j.kind) if lead is not None else ''}").strip()
        m = linkages.drives(scene, j)
        if m is not None:
            out["drives"] = f"drives mechanism '{m.name}' (its axis and way round belong to the mechanism)"
        if measure and parts and not j.follows:
            sw = sweep(scene, j.name)
            out["plus"] = sw["plus_words"]
            out["travel"] = sw["travel_words"]
    elif k == "cylinder":
        c = r
        aj, why = cylinders.arm_joint(scene, c)
        st = cylinders.stroke_now(scene, c)
        out.update({
            "kind_words": "cylinder – " + ("drives the arm" if c.mode == "DRIVE" else "follows the arm"),
            "value": f"{round(st * 1000):g} mm out", "unit": "mm",
            "stroke": f"{round(st * 1000):g} of {round(c.full_stroke * 1000):g} mm",
            "closed_length": f"{round(c.closed_length * 1000):g} mm between the pins, rod in",
            "moves": {"n": len(cylinders.members(c)), "names": [_label(o) for o in cylinders.members(c)][:5]},
            "sits_on": (f"barrel pin on '{_label(c.frame.parent)}', rod pin on '{_label(c.pin.parent)}'"
                        if c.frame is not None and c.pin is not None and c.frame.parent is not None
                        and c.pin.parent is not None else "its pins are gone"),
            "arm": f"its arm is joint '{aj.name}'" if aj is not None else why,
        })
    elif k == "mechanism":
        m = r
        j = linkages.input_joint(scene, m)
        out.update({
            "kind_words": f"mechanism – {linkages.kind_label(m.kind).lower()}",
            "value": C.show(j.kind, joints.get_value(j)) if j is not None else "", "unit": "",
            "moves": {"n": len(linkages.all_link_objs(m)), "names": [x.name for x in m.links][:6]},
            "sits_on": f"'{_label(m.base)}'" if m.base is not None else "nothing",
            "driven_by": f"joint '{j.name}'" if j is not None else "no joint",
            "status": m.status or "fits together",
        })
        if j is not None and linkages.has_height(m):
            lo, hi = linkages.height_range(scene, m)
            out["height"] = f"platform {round(lo * 1000):g} … {round(hi * 1000):g} mm"
    elif k == "lead":
        lm = r
        rows = []
        for row in lm.rows:
            if lead_motions.is_child(row):
                rows.append(f"runs '{row.child}' from {row.start:g} % to {row.end:g} %")
            else:
                j = scene.fresing.joints.get(row.joint)
                kind = j.kind if j is not None else "ROTATE"
                rows.append(f"'{row.joint}' {C.show(kind, row.v0)} → {C.show(kind, row.v1)} "
                            f"({row.start:g} … {row.end:g} %)")
        out.update({"kind_words": "lead motion – one slider for " + C.plural(len(lm.rows), "row"),
                    "value": f"slider at {lm.position:g} %", "unit": "%", "rows": rows,
                    "seconds": f"{lm.seconds:g} s",
                    "moves": {"n": len(lead_motions.leaf_joints(scene, lm)),
                              "names": [getattr(x, "name", x) for x in lead_motions.leaf_joints(scene, lm)][:5]}})
    elif k == "step":
        b = r
        a = scene.fresing.animations.get(step["anim"])
        tf = _target_field(scene, b)
        j = scene.fresing.joints.get(b.joint) if b.kind == "JOINT" else None
        to = ""
        if tf == "to_height":
            to = f"platform to {round(b.to_height * 1000):g} mm"
        elif j is not None:
            to = f"'{j.name}' to {C.show(j.kind, getattr(b, tf))}"
        moves = [j.name] if j is not None else []
        if b.kind == "MECHANISM":
            m = linkages.find(scene, b.mechanism) if b.mechanism else None
            ij = linkages.input_joint(scene, m) if m is not None else None
            moves = [ij.name] if ij is not None else []
        elif b.kind == "LEAD":
            lm = scene.fresing.lead_motions.get(b.lead)
            moves = list(lead_motions.leaf_joints(scene, lm)) if lm is not None else []
            to = f"lead motion '{b.lead}' to {b.lead_stop or f'{b.lead_to:g} %'}"
        elif b.kind == "GCODE":
            try:
                from fresing_render.blender import gcode
                axes = gcode.Machine(scene).joints
                moves = [x.name for x in axes]
                ends = []
                for letter, x in zip("XYZ", axes):
                    tr = _program_travel(scene, a, b, x)
                    if tr:
                        ends.append(f"{letter} {C.show('SLIDE', tr[0][0])} … {C.show('SLIDE', tr[1][0])}")
                to = "the program takes " + ", ".join(ends) if ends else "a program"
            except Exception as exc:  # noqa: BLE001
                to = f"a program (the machine is not set up: {exc})"
        out.update({"kind_words": f"animation step – {animation.block_label(b, scene)}",
                    "in": f"animation '{a.name}'", "value": to, "unit": "",
                    "when": f"starts at {b.start:g} s, lasts {b.duration:g} s, {b.easing.lower().replace('_', ' ')}",
                    "on": bool(b.enabled), "moves": {"n": len(moves), "names": moves[:5]}})
    TIMES["card_ms"] = (time.perf_counter() - t0) * 1000.0
    return out


# =====================================================================================================================
# the test move: one motion taken through a few values, everything read, the pose put back (never recorded)
# =====================================================================================================================

_SWEEPS: dict = {}
_LOADS = [0]                       # counts the files opened (a sweep holds objects of the file it was made in)


def forget() -> None:
    """Drop what was worked out for another file (call after opening one when the handlers are not on)."""
    _SWEEPS.clear()
    _PROG.clear()
    _LOADS[0] += 1


class Geo:
    """The parts the clash check compares, with their boxes and meshes, read in bulk."""

    def __init__(self, scene):
        clash = _app()[2]
        self.scene = scene
        self.parts = clash.objects(scene)
        self.names = [o.name for o in self.parts]
        index = {ob.name: i for i, ob in enumerate(scene.objects)}
        self.sel = np.array([index[n] for n in self.names], dtype=np.int64)
        self.n_all = len(scene.objects)
        self._box: dict = {}
        lo, hi = [], []
        for o in self.parts:
            b = self._box.get(o.data.name)
            if b is None:
                me = o.data
                v = np.empty(len(me.vertices) * 3, dtype=np.float32)
                me.vertices.foreach_get("co", v)
                v = v.reshape(-1, 3)
                b = (v.min(axis=0).astype(np.float64), v.max(axis=0).astype(np.float64))
                self._box[o.data.name] = b
            lo.append(b[0])
            hi.append(b[1])
        self.lo = np.array(lo).reshape(-1, 3)
        self.hi = np.array(hi).reshape(-1, 3)
        self.labels = {o.name: _label(o) for o in self.parts}
        self.shown = np.array([not o.hide_render for o in self.parts], dtype=bool)
        self._mesh: dict = {}
        self._buf = np.empty(self.n_all * 16, dtype=np.float64)

    def mats(self) -> np.ndarray:
        """Every part's world matrix now, (P, 4, 4)."""
        self.scene.objects.foreach_get("matrix_world", self._buf)
        return self._buf.reshape(self.n_all, 4, 4)[self.sel].transpose(0, 2, 1).copy()

    def boxes(self, mats: np.ndarray, idx=None) -> tuple:
        """World boxes of the parts ``idx`` (all) under ``mats``: (lo, hi)."""
        lo, hi = (self.lo, self.hi) if idx is None else (self.lo[idx], self.hi[idx])
        m = mats if idx is None else mats[idx]
        c = np.stack([np.where(np.array([(k >> a) & 1 for k in range(8)])[None, :, None] > 0,
                               hi[:, None, a:a + 1], lo[:, None, a:a + 1])[..., 0] for a in range(3)], axis=-1)
        w = np.einsum("pij,pkj->pki", m[:, :3, :3], c) + m[:, None, :3, 3]
        return w.min(axis=1), w.max(axis=1)

    def mesh(self, i: int):
        clash = _app()[2]
        me = self.parts[i].data
        m = self._mesh.get(me.name)
        if m is None:
            m = clash._mesh_from(me)
            self._mesh[me.name] = m
        return m

    def verts(self, i: int, most: int = 0) -> np.ndarray:
        m = self.mesh(i)
        v = m.v
        if most and len(v) > most:
            v = v[::max(1, len(v) // most)]
        return v


def _asks(scene, j) -> list:
    """[(who asks, value, link or None)] – what the film and the lead motions ask of joint ``j``: Move joint steps'
    targets, lead rows' ends, a scissor lift step's height as the drive joint's value, a program's travel."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    s = scene.fresing
    out = []
    for a in s.animations:
        for i, b in enumerate(a.blocks):
            if not b.enabled:
                continue
            who = f"the step '{_step_words(scene, a, b)}' of '{a.name}'"
            st = {"kind": "step", "name": _step_words(scene, a, b), "anim": a.name, "index": i}
            if b.kind == "JOINT" and b.joint == j.name:
                frm, to = animation._block_values(j, b)
                out.append((who, float(to), st))
                if not b.use_from:
                    out.append((who + " (its From)", float(frm), st))
            elif b.kind == "MECHANISM" and b.mechanism:
                m = linkages.find(scene, b.mechanism)
                if m is not None and linkages.is_valid(m) and linkages.has_height(m):
                    ij = linkages.input_joint(scene, m)
                    if ij is not None and ij.name == j.name:
                        v = _height_value(scene, m, b.to_height)
                        if v is not None:
                            out.append((who, v, st))
            elif b.kind == "GCODE":
                for v, line in _program_travel(scene, a, b, j):
                    out.append((f"the program of '{a.name}' (line {line})", v, st))
    for lm in s.lead_motions:
        for r in lm.rows:
            if not lead_motions.is_child(r) and r.joint == j.name:
                st = {"kind": "lead", "name": lm.name}
                out.append((f"the lead motion '{lm.name}'", float(r.v0), st))
                out.append((f"the lead motion '{lm.name}'", float(r.v1), st))
    return out


def _height_value(scene, m, height: float):
    """The drive joint's value for a platform height, WITHOUT the joint's limits (what the step asks; the limits
    are the question). None when the mechanism cannot reach it at all."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    from fresing_render.core import linkages as K
    try:
        lk, h, sign = linkages.linkage_of(m)
        lo, hi = linkages.reach(lk, h)
        sol = linkages.solver(m).copy()
        margin = 1e-4
        return sign * sol.value_for(h, height, lo + margin, hi - margin)
    except (K.Unreachable, K.SetupError, RuntimeError, ValueError, TypeError):
        return None


_PROG: dict = {}


def mechanism_way(scene, m) -> str:
    """'' or the sentence: the driving joint no longer agrees with the mechanism it drives (its axis was turned
    round or moved after the mechanism was made – the app's buttons refuse that, a script or an old file may not).
    The mechanism keeps solving for the way round it was set up with, so the driven link and the others come
    apart."""
    from mathutils import Vector

    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    j = linkages.input_joint(scene, m)
    if j is None or not linkages.is_valid(m) or m.frame is None:
        return ""
    try:
        lk, _h, sign = linkages.linkage_of(m)
        fw = m.frame.matrix_world
        origin, direction, kind = linkages._input_axis_world(fw, lk, fw.to_3x3() @ Vector((0.0, 0.0, 1.0)))
    except Exception:  # noqa: BLE001
        return ""
    o, d = joints.axis_world(j)
    if d.dot(direction) * sign < 0:
        return (f"The wrong way round: '{j.name}' {'turns' if j.kind == 'ROTATE' else 'slides'} the other way "
                f"than its mechanism '{m.name}' was set up for – its links no longer meet")
    if kind == "ROTATE":
        off = (origin - o) - d * (origin - o).dot(d)
        if off.length > 1e-4:
            return (f"The pivot of '{j.name}' was moved {round(off.length * 1000, 1):g} mm away from the pin of its "
                    f"mechanism '{m.name}' – its links no longer meet")
    return ""


def _program_travel(scene, a, b, j) -> list:
    """[(joint value, program line)] – the two ends of what a Run G-code step asks of CNC axis joint ``j``, read
    from the program with the app's own reader and machine (no Build)."""
    from fresing_render.blender import gcode
    key = (scene.name, a.name, b.gcode_file, b.get("fr_program_abs", ""))
    hit = _PROG.get(key)
    try:
        mach = gcode.Machine(scene)
    except Exception:  # noqa: BLE001 – no machine set up: nothing to say
        return []
    names = [x.name for x in mach.joints]
    if j.name not in names:
        return []
    sig = (tuple(round(x, 6) for x in mach.g54), tuple(mach.sign), tuple(round(x, 6) for x in mach.home))
    if hit is None or hit[0] != sig:
        try:
            start, rot0 = gcode.step_start_of(b, mach)
            prog, _note = gcode.read_program(scene, b, mach, start=start, rot=rot0)
            sch = gcode.core.Schedule(prog, gcode.timing(scene, a, b, mach))
        except Exception:  # noqa: BLE001
            return []
        ends = [[math.inf, 0, -math.inf, 0] for _ in range(3)]
        for p in sch.pieces:
            m = p.move
            pts = [m.b] + ([m.at(k / 8) for k in range(1, 8)] if m.kind == "ARC" else [])
            for pt in pts:
                vals = mach.values_for(pt)
                for i in range(3):
                    if vals[i] < ends[i][0]:
                        ends[i][0], ends[i][1] = vals[i], m.line
                    if vals[i] > ends[i][2]:
                        ends[i][2], ends[i][3] = vals[i], m.line
        hit = (sig, ends)
        _PROG[key] = hit
    e = hit[1][names.index(j.name)]
    if not math.isfinite(e[0]):
        return []
    return [(float(e[0]), e[1]), (float(e[2]), e[3])]


def sweep_values(scene, j) -> tuple:
    """(reference value, [values looked at], words): the joint's limits when it has them, else what the film and
    the lead motions ask of it, else a small move."""
    joints = _app()[4]
    now = float(joints.get_value(j))
    said = ""
    if j.use_limits and not joints.is_motor(j):
        lo, hi = joints.limits(j)
        said = "its limits"
    else:
        vals = [v for _w, v, _t in _asks(scene, j)] + [0.0, now]
        lo, hi = min(vals), max(vals)
        said = "what the film asks of it"
        if hi - lo < 1e-6:
            lo, hi = (0.0, math.radians(30)) if j.kind == "ROTATE" else (0.0, 0.1 * max(0.1, joints._model_size(scene)))
            said = "a small move (it has no limits and nothing asks for it)"
        if j.kind == "ROTATE" and hi - lo > 2 * math.pi:
            lo, hi = lo, lo + 2 * math.pi
            said = "one full turn"
    n = MOMENTS if not (j.kind == "ROTATE" and hi - lo >= 2 * math.pi - 1e-6) else 8
    vals = [lo + (hi - lo) * i / (n - 1) for i in range(n)]
    for v in asked_range(scene, j):                   # the ends of what the film asks are looked at too
        if lo < v < hi and min(abs(v - x) for x in vals) > 0.02 * (hi - lo):
            vals.append(v)
    return now, sorted(vals), said


def asked_range(scene, j) -> tuple:
    """(lowest, highest) value the film and the lead motions ask of joint ``j`` – with where it stands now and
    its CAD place (0). A remark inside this range is a problem; one only beyond it (the limits allow more than
    the film uses) is something to look at."""
    joints = _app()[4]
    vals = [v for _w, v, _t in _asks(scene, j)] + [0.0, float(joints.get_value(j))]
    if j.use_limits and not joints.is_motor(j):
        a, b = joints.limits(j)
        vals = [min(max(v, a), b) for v in vals]
    return min(vals), max(vals)


def _inside(v: float, rng: tuple, span: float) -> bool:
    return rng[0] - 1e-6 - 1e-3 * span <= v <= rng[1] + 1e-6 + 1e-3 * span


def _beyond(c: dict, kind: str, rng: tuple) -> dict:
    """A remark that only holds beyond what the film asks: something to look at, said so."""
    c = dict(c)
    c["level"] = C.LOOK
    if abs(rng[1] - rng[0]) < 1e-9:
        c["says"] += " – no film or lead motion moves it yet; its limits allow it"
    else:
        c["says"] += (f" – only beyond what the film and the lead motions use ({C.show(kind, rng[0])} … "
                      f"{C.show(kind, rng[1])}); its limits allow it")
    return c


def sweep(scene, jname: str, values=None, fresh: bool = False) -> dict:
    """The test move of joint ``jname``: the model is taken through a few values with ``joints.set_value`` (so
    couplings, cylinders and mechanisms follow as they will), every part's place is read, then the pose is put
    back. Nothing is recorded – a pose belongs to nobody. The result is kept until the motion's print, the values
    or the number of objects change."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    j = scene.fresing.joints.get(jname)
    ref_v, vals, said = sweep_values(scene, j)
    if values is not None:
        vals, said = list(values), "the values asked"
    sig = (print_now(scene, {"kind": "joint", "name": jname})["print"], tuple(round(v, 7) for v in vals),
           round(ref_v, 7), len(scene.objects), state_sig(scene, jname), scene.as_pointer(), _bpy().data.filepath,
           _LOADS[0])
    hit = _SWEEPS.get((scene.name, jname))
    if hit is not None and hit["sig"] == sig and not fresh:
        return hit
    t0 = time.perf_counter()
    before = {x.name: float(joints.get_value(x)) for x in scene.fresing.joints if not x.follows}
    with logic.awake(scene):
        geo = Geo(scene)
        settle(scene)
        m_ref = geo.mats()
        mats, strokes, status = [], [], []
        try:
            for v in vals:
                joints.set_value(j, v, use_limits=False)
                settle(scene)
                mats.append(geo.mats())
                strokes.append({c.name: float(cylinders.length_now(c) - c.closed_length)
                                for c in scene.fresing.cylinders if cylinders.is_valid(c)})
                status.append({m.name: m.status for m in scene.fresing.mechanisms})
        finally:
            for name, v in before.items():
                x = scene.fresing.joints.get(name)
                if x is not None and abs(joints.get_value(x) - v) > 0:
                    joints.set_value(x, v, use_limits=False)
            settle(scene)
    mats = np.array(mats) if mats else np.zeros((0, len(geo.names), 4, 4))
    moved = (np.abs(mats - m_ref[None]).max(axis=(0, 2, 3)) > joints.MOVE_EPS) if len(vals) else \
        np.zeros(len(geo.names), dtype=bool)
    out = {"sig": sig, "joint": jname, "kind": j.kind, "ref": ref_v, "values": vals, "said": said, "geo": geo,
           "m_ref": m_ref, "mats": mats, "moved": moved, "strokes": strokes, "status": status,
           "read_ms": (time.perf_counter() - t0) * 1000.0}
    _measure_way(scene, j, out)
    _SWEEPS[(scene.name, jname)] = out
    return out


def state_sig(scene, jname: str) -> tuple:
    """What else a sweep's result depends on: the other free joints' values and the cylinders' lengths."""
    joints = _app()[4]
    return tuple((x.name, round(float(joints.get_value(x)), 6)) for x in scene.fresing.joints
                 if not x.follows and x.name != jname) + \
        tuple((c.name, round(c.full_stroke, 6), round(c.closed_length, 6)) for c in scene.fresing.cylinders)


def _centre(geo: Geo, mats: np.ndarray, idx: np.ndarray) -> np.ndarray:
    lo, hi = geo.boxes(mats, idx)
    return ((lo + hi) / 2.0).mean(axis=0)


def _measure_way(scene, j, sw: dict) -> None:
    """What "+" does, measured on the sweep: how far the moved parts' middle goes, and whether it gets further
    from what the joint sits on."""
    joints = _app()[4]
    idx = np.flatnonzero(sw["moved"])
    sw["done"] = C.way_done((0.0, 0.0, 0.0), 0.0)
    sw["plus_words"] = "+ moves nothing that can be measured"
    sw["travel_words"] = ""
    if not len(idx) or not len(sw["values"]):
        return
    vals = sw["values"]
    k_lo, k_hi = int(np.argmin(vals)), int(np.argmax(vals))
    if vals[k_hi] - vals[k_lo] < 1e-9:
        return
    # a small step first (a turn's direction is only clear for a small angle), the whole way for the words
    k_near = min((k for k in range(len(vals)) if vals[k] > vals[k_lo] + 1e-9), key=lambda k: vals[k])
    c0 = _centre(sw["geo"], sw["mats"][k_lo], idx)
    c1 = _centre(sw["geo"], sw["mats"][k_near], idx)
    c2 = _centre(sw["geo"], sw["mats"][k_hi], idx)
    car = carrier(scene, j)
    if car is not None:
        seat = np.array(joints.axis_world(car)[0])
    else:
        still = np.flatnonzero(~sw["moved"])
        seat = _centre(sw["geo"], sw["m_ref"], still) if len(still) else np.zeros(3)
    d = c1 - c0
    away = float(np.linalg.norm(c1 - seat) - np.linalg.norm(c0 - seat))
    sw["done"] = C.way_done(d, away)
    sw["d"], sw["away"] = [float(x) for x in d], away
    sw["plus_words"] = C.plus_words(j.kind, sw["done"], d, away)
    full = c2 - c0
    sw["travel_words"] = (f"from {C.show(j.kind, vals[k_lo])} to {C.show(j.kind, vals[k_hi])} the parts' middle goes "
                          f"{round(float(np.linalg.norm(full)) * 1000):g} mm "
                          f"(up {round(float(full[2]) * 1000):g} mm)")


# =====================================================================================================================
# B3 – the checks
# =====================================================================================================================

def _box_gap(lo_a, hi_a, lo_b, hi_b) -> np.ndarray:
    """Gap between boxes a (N, 3) and one box b (3,), 0 when they meet: (N,)."""
    g = np.maximum(0.0, np.maximum(lo_a - hi_b, lo_b - hi_a))
    return np.linalg.norm(g, axis=1)


def _gaps(geo: Geo, mats: np.ndarray, moved: np.ndarray, cands: np.ndarray) -> dict:
    """{part index: nearest distance (m) from the part to the moved parts}, 0593's way: up to 400 points of the
    part against the moved parts' surfaces (only the moved parts whose boxes are near it are put in the tree)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    if not len(cands) or not len(moved):
        return {}
    mlo, mhi = geo.boxes(mats, moved)
    clo, chi = geo.boxes(mats, cands)
    out = {}
    reach = max(C.NEAR * 4.0, 1.0)
    keep = np.zeros(len(moved), dtype=bool)
    for a in range(len(cands)):
        keep |= _box_gap(mlo, mhi, clo[a], chi[a]) < reach
    use = moved[keep] if keep.any() else moved
    verts, polys = [], []
    for i in use:
        m = geo.mesh(int(i))
        w = m.v @ mats[i][:3, :3].T + mats[i][:3, 3]
        n = len(verts)
        verts += [Vector(p) for p in w]
        polys += [[n + int(t[0]), n + int(t[1]), n + int(t[2])] for t in m.t]
    if not polys:
        return {int(c): math.inf for c in cands}
    tree = BVHTree.FromPolygons(verts, polys)
    for c in cands:
        v = geo.verts(int(c), GAP_POINTS)
        w = v @ mats[c][:3, :3].T + mats[c][:3, 3]
        best = math.inf
        for p in w:
            hit = tree.find_nearest(Vector(p))
            if hit[3] is not None and hit[3] < best:
                best = hit[3]
        out[int(c)] = best
    return out


def check_left_behind(scene, j, sw: dict) -> dict:
    """0593's rule on the sweep: a part within 150 mm of the moved parts at the start that is more than 3 x + 100 mm
    away at the far end stayed behind."""
    t0 = time.perf_counter()
    geo, moved = sw["geo"], np.flatnonzero(sw["moved"])
    if not len(moved):
        return C.fine("left_behind", "Nothing moves, so nothing can stay behind")
    vals = sw["values"]
    far = int(np.argmax([abs(v - sw["ref"]) for v in vals]))
    still = np.flatnonzero(~sw["moved"])
    mlo, mhi = geo.boxes(sw["m_ref"], moved)
    ulo, uhi = mlo.min(axis=0), mhi.max(axis=0)
    slo, shi = geo.boxes(sw["m_ref"], still) if len(still) else (np.zeros((0, 3)), np.zeros((0, 3)))
    near = still[_box_gap(slo, shi, ulo, uhi) < C.NEAR] if len(still) else still
    g0 = _gaps(geo, sw["m_ref"], moved, near)
    close = np.array([c for c in near if g0.get(int(c), math.inf) < C.NEAR], dtype=np.int64)
    g1 = _gaps(geo, sw["mats"][far], moved, close)
    name = geo.names
    out = C.left_behind(j.name, {name[c]: g0[int(c)] for c in close}, {name[c]: g1[int(c)] for c in close},
                        geo.labels)
    out["numbers"]["ms"] = round((time.perf_counter() - t0) * 1000.0, 1)
    out["numbers"]["at"] = C.show(j.kind, vals[far])
    return out


def clash_pairs_on_the_way(scene, j, sw: dict, depth: float = C.CLASH_DEPTH, budget: int = PAIR_BUDGET) -> tuple:
    """([(moving part, standing part, value, depth, depth at the start)], pair tests made, cut short?) – the
    clash check's own pair test (``core.clash_pairs.narrow``) on this motion's parts only, against what does not
    move with them, at the sweep's moments. The start depth (a pin in its bore) is taken at the reference pose."""
    from fresing_render.core import clash_pairs
    geo, moved, still = sw["geo"], np.flatnonzero(sw["moved"] & sw["geo"].shown), \
        np.flatnonzero(~sw["moved"] & sw["geo"].shown)
    rows, tests, cut = [], 0, False
    if not len(moved) or not len(still):
        return rows, tests, cut
    start: dict = {}
    names = geo.names
    clash = _app()[2]
    try:                                               # milling: a tool in its workpiece is meant to cut (the
        wps, tools = clash.workpieces(scene), set(clash.tools_of(scene))    # full check knows the flutes' length;
    except Exception:  # noqa: BLE001                  # this quick one leaves the pair out and says so)
        wps, tools = set(), set()
    sw["cutting_left_out"] = 0

    def rel(mats, a, b):
        return np.linalg.inv(mats[a]) @ mats[b]

    todo = []
    for k, v in enumerate(sw["values"]):
        mats = sw["mats"][k]
        mlo, mhi = geo.boxes(mats, moved)
        slo, shi = geo.boxes(mats, still)
        for a in range(len(moved)):
            over = np.all((slo <= mhi[a] + 1e-6) & (shi >= mlo[a] - 1e-6), axis=1)
            for b in np.flatnonzero(over):
                na, nb = names[moved[a]], names[still[b]]
                if (na in tools and nb in wps) or (nb in tools and na in wps):
                    sw["cutting_left_out"] += 1
                    continue
                lo = np.maximum(slo[b], mlo[a])
                hi = np.minimum(shi[b], mhi[a])
                todo.append((-float(np.prod(np.maximum(hi - lo, 1e-6))), k, int(moved[a]), int(still[b])))
    todo.sort()
    for _vol, k, a, b in todo:
        if tests >= budget:
            cut = True
            break
        ma, mb = geo.mesh(a), geo.mesh(b)
        tests += 1
        d, _gap = clash_pairs.narrow(ma, mb, rel(sw["mats"][k], a, b))
        if d <= depth:
            continue
        if (a, b) not in start:
            tests += 1
            start[(a, b)] = clash_pairs.narrow(ma, mb, rel(sw["m_ref"], a, b), fine=True)[0]
        rows.append((names[a], names[b], sw["values"][k], float(d), float(start[(a, b)])))
    return rows, tests, cut


def check_clash(scene, j, sw: dict) -> dict:
    t0 = time.perf_counter()
    clash = _app()[2]
    depth = float(clash.settings(scene).depth)
    rows, tests, cut = clash_pairs_on_the_way(scene, j, sw, depth)
    rng = asked_range(scene, j)
    span = max(sw["values"]) - min(sw["values"]) if sw["values"] else 0.0
    inside = [r for r in rows if _inside(r[2], rng, span)]
    out = C.clash_on_the_way(j.name, j.kind, inside, len(sw["values"]), sw["geo"].labels, depth)
    if out["level"] == C.FINE and len(inside) < len(rows):
        full = C.clash_on_the_way(j.name, j.kind, rows, len(sw["values"]), sw["geo"].labels, depth)
        if full["level"] != C.FINE:
            out = _beyond(full, j.kind, rng)
    if sw.get("cutting_left_out"):
        out["numbers"]["cutting_left_out"] = sw["cutting_left_out"]
    out["numbers"].update({"pair_tests": tests, "cut_short": cut, "ms": round((time.perf_counter() - t0) * 1000.0, 1),
                           "moved_parts": int(sw["moved"].sum())})
    if cut and out["level"] == C.FINE:
        out["level"] = C.LOOK
        out["says"] = (f"Not all of the way was looked at ({tests} pair tests): run Check for clashes on an "
                       "animation of this motion")
    return out


def check_rod(scene, c, sw: dict | None, jname: str = "") -> dict:
    """The rod over the arm joint's sweep (``sw``), or where it stands now when nothing moves it."""
    cylinders = _app()[3]
    if sw is None:
        return C.rod_stroke(c.name, c.full_stroke, [(0.0, cylinders.stroke_now(scene, c))])
    pts = [(v, st[c.name]) for v, st in zip(sw["values"], sw["strokes"]) if c.name in st]
    j = scene.fresing.joints.get(jname)
    rng = asked_range(scene, j) if j is not None else (-math.inf, math.inf)
    span = max(sw["values"]) - min(sw["values"]) if sw["values"] else 0.0
    out = C.rod_stroke(c.name, c.full_stroke, [p for p in pts if _inside(p[0], rng, span)], jname, sw["kind"])
    if out["level"] == C.FINE:
        full = C.rod_stroke(c.name, c.full_stroke, pts, jname, sw["kind"])
        if full["level"] != C.FINE:
            out = _beyond(full, sw["kind"], rng)
    return out


def _status_checks(scene, j, sw: dict, only: str = "") -> list:
    """A mechanism that stops short somewhere on its driving joint's way – a problem inside what the film asks,
    something to look at when only the limits allow it."""
    rng = asked_range(scene, j)
    span = max(sw["values"]) - min(sw["values"]) if sw["values"] else 0.0
    seen, out = set(), []
    for v, st in zip(sw["values"], sw["status"]):
        for m, s in st.items():
            if not s or (only and m != only) or (m, s) in seen:
                continue
            seen.add((m, s))
            c = C.check("limits", C.PROBLEM, f"The mechanism '{m}' cannot follow '{j.name}' all the way: at "
                                             f"{C.show(j.kind, v)} {s}")
            out.append(c if _inside(v, rng, span) else _beyond(c, j.kind, rng))
    return out[:3]


def _step_windows(scene) -> dict:
    """{animation name: [(joint, who, t0, t1, step)]} – when each enabled motion step has which joint."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    out = {}
    for a in scene.fresing.animations:
        rows = []
        try:
            times = animation.step_times_of(a)
        except Exception:  # noqa: BLE001
            times = None
        for i, b in enumerate(a.blocks):
            if not b.enabled:
                continue
            t0 = times[i].start if times else b.start
            t1 = t0 + (times[i].duration if times else b.duration)
            who = f"'{_step_words(scene, a, b)}' (step {i + 1})"
            st = {"kind": "step", "name": _step_words(scene, a, b), "anim": a.name, "index": i}
            js = []
            if b.kind == "JOINT" and b.joint:
                js = [b.joint]
            elif b.kind == "MECHANISM" and b.mechanism:
                m = linkages.find(scene, b.mechanism)
                ij = linkages.input_joint(scene, m) if m is not None else None
                js = [ij.name] if ij is not None else []
            elif b.kind == "MOTOR" and b.joint:
                js = [b.joint]
            elif b.kind == "CYLINDER" and getattr(b, "cylinder", ""):
                c = scene.fresing.cylinders.get(b.cylinder)
                aj = cylinders.arm_joint(scene, c)[0] if c is not None else None
                js = [aj.name] if aj is not None else []
            elif b.kind == "LEAD":
                lm = scene.fresing.lead_motions.get(getattr(b, "lead", ""))
                if lm is not None:
                    js = [getattr(x, "name", x) for x in lead_motions.leaf_joints(scene, lm)]
            elif b.kind == "GCODE":
                try:
                    from fresing_render.blender import gcode
                    js = [x.name for x in gcode.Machine(scene).joints]
                except Exception:  # noqa: BLE001
                    js = []
            for jn in js:
                rows.append((jn, who, float(t0), float(t1), st))
        out[a.name] = rows
    return out


def _against_for_joint(scene, j) -> list:
    out = []
    for aname, rows in _step_windows(scene).items():
        mine = [(jn, who, t0, t1) for jn, who, t0, t1, _st in rows if jn == j.name]
        for c in C.against_steps(mine):
            c["says"] += f" (animation '{aname}')"
            out.append(c)
    return out


def _promises(scene, j) -> list:
    """Who says where "+" of joint ``j`` should go: its role on a crane, its own name, a Move joint step's label, a
    one-row lead motion's name – each with the sign of its move."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    out = []
    role = getattr(j, "role", "NONE")
    if role in C.ROLE_WAYS:
        out.append((f"the crane's {role} joint '{j.name}'", C.ROLE_WAYS[role], None, 1))
    way = C.way_in_words(j.name)
    if way:
        out.append((f"'{j.name}' (by its name)", way, None, 1))
    for a in scene.fresing.animations:
        last = 0.0
        for i, b in enumerate(a.blocks):
            if b.kind != "JOINT" or b.joint != j.name or not b.enabled:
                continue
            frm, to = animation._block_values(j, b)
            start = last if b.use_from else frm
            last = to
            way = C.way_in_words(b.name)
            if way and abs(to - start) > 1e-9:
                st = {"kind": "step", "name": _step_words(scene, a, b), "anim": a.name, "index": i}
                out.append((f"the step '{b.name}' of '{a.name}'", way, st, 1 if to > start else -1))
    for lm in scene.fresing.lead_motions:
        rows = [r for r in lm.rows if not lead_motions.is_child(r)]
        if len(lm.rows) == 1 and len(rows) == 1 and rows[0].joint == j.name:
            way = C.way_in_words(lm.name)
            if way and abs(rows[0].v1 - rows[0].v0) > 1e-9:
                out.append((f"the lead motion '{lm.name}'", way, {"kind": "lead", "name": lm.name},
                            1 if rows[0].v1 > rows[0].v0 else -1))
    return out


def _cnc_way(scene, j) -> list:
    """A CNC axis: does the joint's + go the program's + way? (The app turns a program round by itself –
    ``gcode.Machine.sign`` – so programs still run right; limits, steps and lead rows typed by hand do not.)"""
    try:
        from fresing_render.blender import gcode
        mach = gcode.Machine(scene)
    except Exception:  # noqa: BLE001
        return []
    for letter, x, auto in zip("XYZ", mach.joints, mach.auto):
        if x.name == j.name and auto < 0:
            return [C.check("way_round", C.PROBLEM,
                            f"The wrong way round: '{j.name}' is the machine's {letter} axis, but its + goes the "
                            f"program's −{letter} way. Programs still run right (the app turns them round); limits, "
                            "steps and lead motions typed by hand go the other way", (), {"axis": letter})]
    return []


def checks(scene, step: dict, deep: bool = True) -> list:
    """The checks of one review step, in words (B3). ``deep`` = also the ones that need the test move (left
    behind, clashes on the way, the way round, the rod); without it only what the settings say."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    t0 = time.perf_counter()
    r = ref(scene, step)
    k = step["kind"]
    out: list = []
    if r is None:
        return out
    if k in ("joint", "coupling"):
        j = r
        lo, hi = (j.rot_min, j.rot_max) if j.kind == "ROTATE" else (j.slide_min, j.slide_max)
        lim = [] if joints.is_motor(j) else C.limits_settings(j.name, j.kind, j.use_limits, lo, hi,
                                                              joints.get_value(j) if not j.follows else None)
        asks = _asks(scene, j)
        if not j.follows and not joints.is_motor(j):
            lim += C.limits_wanted(j.name, j.kind, j.use_limits, lo, hi,
                                   [(w, v, _thing(scene, st)) for w, v, st in asks])
        if j.follows:
            top, f = joints.chain_map(scene, j)
            if top is not None and top.use_limits:
                a, b = joints.limits(top)
                lim += C.follower_limits(j.name, j.kind, j.use_limits, lo, hi, (float(f(a)), float(f(b))))
            for w, _v, st in asks:
                if st["kind"] == "step":
                    out.append(C.against_follower(w[0].upper() + w[1:], j.name, j.follows, _thing(scene, st)))
        out += lim or [C.fine("limits", "Inside its limits, and they are enough for what the film asks"
                              if j.use_limits else "No limits set")]
        ag = _against_for_joint(scene, j)
        out += ag
        parts = _moved_parts(scene, j)
        shown = sum(1 for p in parts if not p.hide_render)
        out.append(C.nothing_moves(j.name, len(parts), shown))
        if deep and parts and not j.follows:
            sw = sweep(scene, j.name)
            asked = asked_range(scene, j)
            if sw.get("kept_for") != asked:                  # kept with the test move: next / back costs nothing
                sw["kept"] = [check_left_behind(scene, j, sw), check_clash(scene, j, sw)]
                sw["kept_for"] = asked
            out += [dict(c) for c in sw["kept"]]
            mw = linkages.drives(scene, j)
            mw = mechanism_way(scene, mw) if mw is not None else ""
            wr = ([C.check("way_round", C.PROBLEM, mw)] if mw else []) or _cnc_way(scene, j) or C.way_round(j.name, [(w, way, _thing(scene, st) if st else None, sg)
                                                            for w, way, st, sg in _promises(scene, j)], sw["done"])
            out += wr or [C.fine("way_round", sw["plus_words"][0].upper() + sw["plus_words"][1:]
                                 + (" – as its name and steps say" if _promises(scene, j) else
                                    " – nothing says which way it should go: look at it"))]
            for c in scene.fresing.cylinders:
                aj, _why = cylinders.arm_joint(scene, c)
                if aj is not None and aj.name == j.name:
                    rc = check_rod(scene, c, sw, j.name)
                    if rc["level"] != C.FINE:
                        out.append(rc)
            out += _status_checks(scene, j, sw)
    elif k == "cylinder":
        c = r
        aj, why = cylinders.arm_joint(scene, c)
        if aj is None:
            out.append(check_rod(scene, c, None))
            out.append(C.check("nothing_moves", C.LOOK, f"Nothing moves the rod of '{c.name}': {why}"))
        else:
            out.append(check_rod(scene, c, sweep(scene, aj.name) if deep else None, aj.name))
    elif k == "mechanism":
        m = r
        j = linkages.input_joint(scene, m)
        if not linkages.is_valid(m):
            out.append(C.check("nothing_moves", C.PROBLEM, f"'{m.name}' is broken: "
                                                           f"{linkages.broken_reason(scene, m)}"))
        elif m.status:
            out.append(C.check("limits", C.PROBLEM, f"'{m.name}' does not fit together where it stands: {m.status}"))
        mw = mechanism_way(scene, m)
        if mw:
            out.append(C.check("way_round", C.PROBLEM, mw))
        if j is not None and deep and linkages.is_valid(m):
            out += _status_checks(scene, j, sweep(scene, j.name), only=m.name)
        if not out:
            out.append(C.fine("limits", f"'{m.name}' fits together all the way of its driving joint"))
    elif k == "lead":
        lm = r
        lib = lead_motions.lib_of(scene)
        core_lm = lead_motions.to_core(lm)
        from fresing_render.core import lead_motions as LC
        for o in LC.overlaps(core_lm, lib):
            out.append(C.check("against", C.PROBLEM, "Two rows work against each other: " + o.text))
        for jp in LC.jumps(core_lm, lib, unit_of=lambda jn, v: lead_motions.unit_text(scene, jn, v)):
            out.append(C.check("against", C.LOOK, jp.text))
        for p in lead_motions.problems(scene, lm):
            out.append(C.check("nothing_moves", C.PROBLEM, str(p)))
        for row in lm.rows:
            if lead_motions.is_child(row):
                continue
            j = scene.fresing.joints.get(row.joint)
            if j is None:
                continue
            lo, hi = (j.rot_min, j.rot_max) if j.kind == "ROTATE" else (j.slide_min, j.slide_max)
            out += C.limits_wanted(j.name, j.kind, j.use_limits and not joints.is_motor(j), lo, hi,
                                   [(f"the lead motion '{lm.name}'", float(row.v0), None),
                                    (f"the lead motion '{lm.name}'", float(row.v1), None)])
            if j.follows:
                out.append(C.against_follower(f"The lead motion '{lm.name}'", j.name, j.follows))
        if not out:
            out.append(C.fine("against", "Its rows do not get in each other's way and stay inside the limits"))
    elif k == "step":
        b = r
        a = scene.fresing.animations.get(step["anim"])
        who = f"the step '{_step_words(scene, a, b)}' of '{a.name}'"
        if not b.enabled:
            return [C.fine("nothing_moves", "This step is switched off")]
        if b.kind == "JOINT":
            j = scene.fresing.joints.get(b.joint)
            if j is None:
                out.append(C.check("nothing_moves", C.PROBLEM, f"{who[0].upper() + who[1:]} moves the joint "
                                                               f"'{b.joint}', which is no longer in the project"))
            else:
                lo, hi = (j.rot_min, j.rot_max) if j.kind == "ROTATE" else (j.slide_min, j.slide_max)
                frm, to = animation._block_values(j, b)
                wants = [(who, float(to), None)] + ([] if b.use_from else [(who + " (its From)", float(frm), None)])
                if j.follows:
                    out.append(C.against_follower(who[0].upper() + who[1:], j.name, j.follows))
                else:
                    out += C.limits_wanted(j.name, j.kind, j.use_limits and not joints.is_motor(j), lo, hi, wants)
        elif b.kind == "MECHANISM":
            m = linkages.find(scene, b.mechanism) if b.mechanism else None
            j = linkages.input_joint(scene, m) if m is not None else None
            if m is None or j is None:
                out.append(C.check("nothing_moves", C.PROBLEM, f"{who[0].upper() + who[1:]} has no mechanism"))
            elif linkages.has_height(m):
                v = _height_value(scene, m, b.to_height)
                if v is None:
                    out.append(C.check("limits", C.PROBLEM,
                                       f"{who[0].upper() + who[1:]} wants the platform at "
                                       f"{round(b.to_height * 1000):g} mm: the mechanism cannot reach that"))
                else:
                    lo, hi = (j.rot_min, j.rot_max) if j.kind == "ROTATE" else (j.slide_min, j.slide_max)
                    out += C.limits_wanted(j.name, j.kind, j.use_limits, lo, hi, [(who, v, None)])
        elif b.kind == "GCODE":
            try:
                from fresing_render.blender import gcode
                for x in gcode.Machine(scene).joints:
                    lo, hi = x.slide_min, x.slide_max
                    out += C.limits_wanted(x.name, x.kind, x.use_limits, lo, hi,
                                           [(f"the program of '{a.name}' (line {line})", v, None)
                                            for v, line in _program_travel(scene, a, b, x)])
            except Exception as exc:  # noqa: BLE001
                out.append(C.check("nothing_moves", C.LOOK, f"The machine is not set up: {exc}"))
        mine = [w for w in _step_windows(scene).get(a.name, [])]
        me = {w[0] for w in mine if w[4]["index"] == step["index"]}
        for jn, wa, wb, lo, hi in C.overlapping([(w[0], w[1], w[2], w[3]) for w in mine if w[0] in me]):
            tag = f"(step {step['index'] + 1})"
            if tag in wa or tag in wb:
                out.append(C.check("against", C.PROBLEM,
                                   f"Two motions work against each other: {wa} and {wb} both move '{jn}' between "
                                   f"{round(lo, 2):g} s and {round(hi, 2):g} s – the later one takes over"))
        if not out:
            out.append(C.fine("limits", "Inside the limits, and nothing else moves the same joint at that time"))
    out = merged(out)
    TIMES["checks_ms"] = (time.perf_counter() - t0) * 1000.0
    return out


def merged(cs: list) -> list:
    """Several remarks of one kind and level on one card become one line ("– and 8 more remarks like it"); the
    others stay readable in its numbers."""
    out, at = [], {}
    for c in cs:
        key = (c["id"], c["level"])
        if c["level"] == C.FINE or c["id"] not in ("limits", "way_round", "against") or key not in at:
            at.setdefault(key, len(out))
            out.append(dict(c, numbers=dict(c.get("numbers") or {})))
            continue
        out[at[key]]["numbers"].setdefault("more", []).append(c["says"])
    for c in out:
        more = c["numbers"].get("more")
        if more:
            c["says"] += f" – and {C.plural(len(more), 'more remark')} like it"
    return out


def _thing(scene, st):
    return link_of(scene, st, give=False) if st else None


# =====================================================================================================================
# B2 – the try
# =====================================================================================================================

_HELD: dict = {}                   # scene name -> the try taken out of the project for the moment a file is written
                                   # (between save_pre and save_post / save_post_fail only – never to a later save)
FAR_TURN = 2.0 * math.pi           # a tried angle beyond a full turn gets a remark
FAR_SLIDE = 100.0                  # … a tried distance beyond 100 m too


def read_try(scene) -> dict | None:
    raw = scene.get(FR_TRY)
    if not isinstance(raw, str) or not raw:
        return None
    try:
        t = json.loads(raw)
    except ValueError:
        return None
    return t if isinstance(t, dict) and isinstance(t.get("at"), dict) else None


def _unit_show(unit: str, kind_hint: str, v) -> str:
    if isinstance(v, bool):
        return "on" if v else "off"
    if isinstance(v, str):
        return v.lower().replace("_", " ")
    if isinstance(v, (dict, list)):
        return "moved"
    if unit == "deg":
        return C.show("ROTATE", v)
    if unit == "mm":
        return C.show("SLIDE", v)
    return f"{round(float(v), 3):g} {unit}".strip()


def _show_two(unit: str, a, b) -> tuple:
    """Two values in words; two numbers that differ are never printed the same (the tester's B9)."""
    if all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (a, b)) and unit in ("deg", "mm"):
        return C.show_pair("ROTATE" if unit == "deg" else "SLIDE", a, b)
    return _unit_show(unit, "", a), _unit_show(unit, "", b)


def _key_of(scene, step: dict, field: str) -> tuple:
    """(the ``state`` key the field is written through, the thing's key without the field) – valid at this moment."""
    r = ref(scene, step)
    k = step["kind"]
    if k in ("joint", "coupling"):
        return ("joint", r.name, "frame" if field in ("flip", "axis") else field), ("joint", r.name)
    if k == "cylinder":
        return ("cylinder", r.name, field), ("cylinder", r.name)
    if k == "mechanism":
        linkages = _app()[6]
        j = linkages.input_joint(scene, r)
        return ("joint", j.name, "frame" if field in ("flip", "axis") else field), ("joint", j.name)
    if k == "lead":
        return ("lead", r.name, field), ("lead", r.name)
    if k == "step":
        f = _target_field(scene, r) if field == "to" else field
        return ("step", step["anim"], step["index"], f), ("step", step["anim"], step["index"])
    raise KeyError(k)


def try_words(scene, step: dict, field: str, value) -> str:
    """'Boom highest angle 80°' – the one line a try is called by."""
    f = next((x for x in fields(scene, step) if x["field"] == field), None)
    words = f["words"] if f else FIELD_WORDS.get(field, field)
    if field == "flip":
        return f"{step['name']} {words}"
    name = step["name"] if step["kind"] != "step" else f"'{step['name']}'"
    return f"{name} {words} {_unit_show(f['unit'] if f else '', '', value)}".strip()


def _name_now(scene, t: dict) -> str:
    """The tried thing's name at this moment (found by its id; its name at open when it is gone)."""
    try:
        r = TB.resolve(scene, t["thing"])
        if r["thing"] is not None:
            return TB._name(t["thing"]["kind"], r["thing"].ref)
    except Exception:  # noqa: BLE001
        pass
    return t["step"]["name"]


def _words(t: dict, name: str, value) -> str:
    if t["field"] == "flip":
        return f"{name} {t['field_words']}"
    nm = f"'{name}'" if t["step"]["kind"] == "step" else name
    return f"{nm} {t['field_words']} {_unit_show(t['unit'], '', value)}".strip()


def _try_line(scene, t: dict) -> str:
    name = _name_now(scene, t)
    return t["words"] if name == t["step"]["name"] else _words(t, name, t["value"])


def blocked(scene) -> str:
    """The one line while a try is open ("" = none): what a save, a render, Build, the queue, Quick look and an
    export ask first (as they ask ``compat.blocked()`` today)."""
    if _HELD:
        _after_save()
    t = read_try(scene)
    return f"A try is open: {_try_line(scene, t)} – Apply or Reset" if t else ""


def try_on(scene, kind: str, thing_id: str = "", thing_name: str = "", field: str = "") -> str:
    """A short text when a try is open on that value ("Boom highest angle is being tried (80°)"), else "" – what
    the change list (piece A) asks before it applies or takes back a record: while the text is not empty it
    refuses. ``field`` "" = any value of the thing. The thing is matched by its id; by its name only when the
    asker or the try has no id for it."""
    t = read_try(scene)
    if t is None:
        return ""
    kind = {"coupling": "joint", "lead_motion": "lead"}.get(kind, kind)
    name = _name_now(scene, t)
    if t["field"] == "flip":
        line = f"{name} {t['field_words']} is being tried"
    else:
        line = f"{name} {t['field_words']} is being tried ({_unit_show(t['unit'], '', t['value'])})"

    def same_thing(tkind, tid, tname) -> bool:
        if tkind != kind:
            return False
        if thing_id and tid:
            return thing_id == tid
        return bool(thing_name) and thing_name in (tname, name)

    def same_field(f) -> bool:
        if not field or field == f:
            return True
        if f == "frame":
            return field in ("flip", "axis", "origin", "direction", "pivot")
        return {field, f} <= {"to", "to_angle", "to_dist", "to_height"} or f.endswith("." + field)

    lk = t["thing"]
    if same_thing(lk["kind"], lk.get("id", ""), lk.get("name", "")) and (same_field(t["field"])
                                                                          or same_field(t["at"]["field"])):
        return line
    rows = [(t["at"], True)] + [(a["at"], False) for a in t.get("also", []) if a["sort"] == "setting"]
    for at, main in rows:
        if same_thing(at["kind"], at["id"], at["name"]) and same_field(at["field"]):
            return line if main else f"{line} – this value changed with it"
    return ""


class TryOpen(RuntimeError):
    """Raised by ``gate`` when something that must not see a try is asked for while one is open."""


def gate(scene, what: str, fn, *args, **kw):
    """Run ``fn`` (a render, Build, an export) only when no try is open; else refuse with the one line."""
    line = blocked(scene)
    if line:
        raise TryOpen(f"{what} waits. {line}")
    return fn(*args, **kw)


def _finite(value) -> bool:
    if isinstance(value, (bool, str)) or value is None:
        return True
    if isinstance(value, (int, float)):
        return math.isfinite(value)
    if isinstance(value, dict):
        return all(_finite(v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return all(_finite(v) for v in value)
    return True


def _remarks(f: dict, value, written) -> list:
    """What is said about a tried value that is far outside what its field is for (the try still opens)."""
    out = []
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return out
    unit = f["unit"]
    if unit == "deg" and abs(value) > FAR_TURN + 1e-9:
        out.append(f"{C.show('ROTATE', value)} is more than a full turn – check the number")
    if unit == "mm" and abs(value) > FAR_SLIDE:
        out.append(f"{C.show('SLIDE', value)} is more than 100 m – check the number")
    if isinstance(written, (int, float)) and not isinstance(written, bool) \
            and abs(written - value) > 1e-5 * max(1.0, abs(value)):
        a, b = _show_two(unit, written, value)
        out.append(f"The app holds '{f['words']}' at {a} (asked: {b})")
    return out


def _write(scene, step: dict, field: str, value) -> None:
    """The tried value goes in through the app's own function for it."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    r = ref(scene, step)
    k = step["kind"]
    if k == "mechanism":
        j = linkages.input_joint(scene, r)
        return _write(scene, {"kind": "joint", "name": j.name}, field, value)
    if k in ("joint", "coupling"):
        if field == "value":
            joints.set_value(r, float(value))                # inside its limits, as the slider
        elif field == "flip":
            m = linkages.drives(scene, r)
            if m is not None and not mechanism_way(scene, m).startswith("The wrong way round"):
                raise RuntimeError(f"'{r.name}' drives a mechanism: its way round belongs to the mechanism")
            joints.flip(scene, r)
        elif field == "axis":
            from mathutils import Vector
            if linkages.drives(scene, r) is not None:
                raise RuntimeError(f"'{r.name}' drives a mechanism: its axis belongs to the mechanism")
            joints.set_axis(scene, r, Vector(value["origin"]), Vector(value["direction"]))
        else:
            setattr(r, field, value)
    elif k == "cylinder":
        setattr(r, field, value)
    elif k == "lead":
        if field == "seconds":
            r.seconds = value
        else:
            row, f = field.split(".")
            item = r.rows[int(row[3:])]
            if f in ("v0", "v1") and not lead_motions.is_child(item):
                j = scene.fresing.joints.get(item.joint)
                setattr(item, f + ("_dist" if j is not None and j.kind == "SLIDE" else "_angle"), value)
            else:
                setattr(item, f, value)
    elif k == "step":
        f = _target_field(scene, r) if field == "to" else field
        setattr(r, f, value)


def _show_end(scene, step: dict, field: str) -> None:
    """The tried value drives the model: a step's new target and a lead row's new end are shown as the pose they
    lead to (a pose – put back at Reset AND at Apply; a limit's or an axis' try moves the model by itself)."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    r = ref(scene, step)
    if step["kind"] == "step" and field == "to":
        if r.kind == "JOINT":
            j = scene.fresing.joints.get(r.joint)
            if j is not None and not j.follows:
                joints.set_value(j, animation._block_values(j, r)[1])
        elif r.kind == "MECHANISM":
            m = linkages.find(scene, r.mechanism)
            if m is not None:
                linkages.set_height(scene, m, r.to_height)
    elif step["kind"] == "lead" and "." in field:
        f = field.split(".")[1]
        if f in ("v0", "v1", "start", "end"):
            lead_motions.set_position(r, 0.0 if f == "v0" else 100.0)
    elif step["kind"] in ("joint", "coupling", "mechanism") and field in ("rot_max", "slide_max", "rot_min",
                                                                           "slide_min"):
        j = r if step["kind"] != "mechanism" else linkages.input_joint(scene, r)
        if not j.follows and j.use_limits:
            joints.set_value(j, getattr(j, field))           # the model stands at the tried limit


def open_try(scene, step: dict, field: str, value, show: bool = True, _opened: str = "") -> dict:
    """Open the one try: ``value`` drives the model, the old value is kept and stamped on the scene. An open try
    is reset first (and said). Refuses in words when the film is built (its keys hold every joint), and a value
    that is not a finite number – before anything is touched."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    if _HELD:
        _after_save()
    if not _finite(value):
        raise RuntimeError(f"'{value}' is not a number: nothing was tried on {step['name']}")
    said = reset_try(scene) if read_try(scene) else ""
    if animation.has_keys(scene):
        raise RuntimeError(f"The animation '{scene.fresing.anim_baked}' is built: its keys hold the joints. Stop it "
                           "first (the review of the motions works on the model as it stands)")
    if ref(scene, step) is None:
        raise RuntimeError(f'The {KIND_WORDS[step["kind"]]} "{step["name"]}" is no longer in the project')
    f = next((x for x in fields(scene, step) if x["field"] == field), None)
    if f is None:
        why = next((w for what, w in NOT_HERE.get(step["kind"], []) if field in what), "")
        if step["kind"] == "step" and field == "start":
            why = "this step starts after / with the step above it (its Starts rule): the app works the time out"
        if step["kind"] == "step" and field == "duration":
            why = "this step lasts as long as the step above it or the whole animation (its Lasts rule)"
        raise RuntimeError(f"'{field}' cannot be tried on this card" + (f": {why}" if why else ""))
    t0 = time.perf_counter()
    key, _prefix = _key_of(scene, step, field)
    s0 = state(scene)
    words = try_words(scene, step, field, value)
    lk = link_of(scene, step)
    _write(scene, step, field, value)
    settle(scene)
    s_mid = state(scene)
    if _same(s_mid[key], s0[key]):                       # the app kept its own value (a rule, a clamp): no try
        for k, (b, _a) in diff(s0, s_mid).items():
            put(scene, k, b)
        settle(scene)
        raise RuntimeError(f"Nothing to try: the app keeps '{f['words']}' of {step['name']} at "
                           f"{_unit_show(f['unit'], '', s0[key])}")
    if show:
        _show_end(scene, step, field)
        settle(scene)
    s1 = state(scene)
    also = []
    for k, (b, _a) in diff(s0, s1).items():
        if k == key or k[0] == "scene":
            continue
        fld = k[-1]
        sort = "pose" if fld in POSES else "setting"
        preview = sort == "pose" and (k not in s_mid or _same(s0[k], s_mid[k]))     # moved only by "show the end"
        at = at_of(scene, k)
        also.append({"at": at, "key": at_words(at), "thing": {"kind": at["kind"], "id": at["id"], "name": at["name"]},
                     "field": fld, "before": b, "sort": sort, "preview": preview})
    at = at_of(scene, key)
    t = {"thing": lk, "at": at, "key": at_words(at),
         "step": {x: step[x] for x in ("kind", "name", "anim", "index") if x in step},
         "field": field, "field_words": f["words"], "before": s0[key], "value": value, "unit": f["unit"],
         "sort": f["sort"], "written": s1[key], "also": also, "opened": _opened or S.now(), "words": words,
         "remarks": _remarks(f, value, s_mid[key])}
    scene[FR_TRY] = json.dumps(t)
    t["said"] = said
    TIMES["try_open_ms"] = (time.perf_counter() - t0) * 1000.0
    return t


def _put_back(scene, t: dict, poses_only: bool = False) -> tuple:
    """Every ``before`` written back: the tried field first, then the settings it dragged along, the poses last
    (a limit put back first could clamp them again). Every row is found by its lasting id at this moment.
    Returns (the addresses that are gone, what could not be written – in words)."""
    rows = [] if poses_only else [(t["at"], t["before"], "setting")]
    rows += [(a["at"], a["before"], a["sort"]) for a in t.get("also", [])
             if not poses_only or (a["sort"] == "pose" and a.get("preview"))]
    gone, found, errors = [], [], []
    for at, before, sort in rows:
        k = key_now(scene, at)
        if k is None:
            gone.append(at)
        else:
            found.append((k, before, sort, at))

    def one(k, before, at):
        try:
            put(scene, k, before)
        except Exception as exc:  # noqa: BLE001 – say it, go on with the rest
            errors.append(f"{at_words(at)}: {exc}")

    for sort in ("setting", "pose"):
        for k, before, srt, at in found:
            if srt == sort and k[-1] != "position":
                one(k, before, at)
    for k, before, _srt, at in found:                       # the sliders last: only the number, nothing moves
        if k[-1] == "position":
            one(k, before, at)
    settle(scene)
    return gone, errors


def _gone_line(t: dict, what: str = "put back") -> str:
    return f"The {AT_WORDS[t['step']['kind']]} is gone – there is nothing to {what}"


def _hand_words(t: dict, now) -> str:
    """'' when the tried value still stands, else what was done to it under the open try."""
    if _same(now, t["written"], 1e-6):
        return ""
    if t["field"] in ("flip", "axis") or isinstance(now, (list, dict)):
        return "the axis was changed by hand while the try was open"
    return f"the value was changed by hand to {_show_two(t['unit'], now, t['written'])[0]} while the try was open"


def reset_try(scene) -> str:
    """Reset: every old value back, the stamp off. Returns the one line ("put back: Boom highest angle 75°").
    The thing gone: "The joint is gone – there is nothing to put back" (the try closes; what else it moved is
    put back). A value changed under the open try is said – the old value still goes back."""
    if _HELD:
        _after_save()
    t = read_try(scene)
    if t is None:
        return ""
    t0 = time.perf_counter()
    k = key_now(scene, t["at"])
    hand = _hand_words(t, read_one(scene, k)) if k is not None else ""
    _gone, errors = _put_back(scene, t)
    if FR_TRY in scene:
        del scene[FR_TRY]
    if k is None:
        line = _gone_line(t)
    else:
        line = f"put back: {_before_words(scene, t)}"
        if hand:
            line += f" – {hand}"
    if errors:
        line += " – could not put back " + "; ".join(errors)
    SAID.append(line)
    TIMES["try_reset_ms"] = (time.perf_counter() - t0) * 1000.0
    return line


def _before_words(scene, t: dict) -> str:
    name = _name_now(scene, t)
    if t["field"] in ("flip", "axis"):
        return f"{name} axis as it was"
    return _words(t, name, t["before"])


def apply_try(scene, store=None, who: dict | None = None, checks_now=None) -> dict:
    """Apply: what stands in the project at this moment stays, and THAT is what the record holds (a value typed by
    hand under the open try counts: ``tried`` = what the try asked, ``proposed`` = ``written`` = what stands, the
    title says the written one). The record is appended to the review folder when ``store`` is given; the stamp
    goes; what was only shown (a pose) is put back. The thing gone: the try closes, in words."""
    if _HELD:
        _after_save()
    t = read_try(scene)
    if t is None:
        raise RuntimeError("No try is open")
    k = key_now(scene, t["at"])
    if k is None:
        _put_back(scene, t)
        del scene[FR_TRY]
        line = _gone_line(t, "apply")
        SAID.append(line)
        raise RuntimeError(line)
    _put_back(scene, t, poses_only=True)
    written = read_one(scene, k)
    hand = _hand_words(t, written)
    name = _name_now(scene, t)
    step = t["step"]
    title = _words(t, name, written) if hand and t["field"] not in ("flip", "axis") else _try_line(scene, t)
    also = []
    for a in t.get("also", []):
        if a.get("preview"):
            continue
        ak = key_now(scene, a["at"])
        also.append({"thing": a["thing"], "field": a["field"], "before": a["before"],
                     "written": read_one(scene, ak) if ak is not None else None})
    rec = {"id": S.new_id("c"), "run": "", "step": 0, "title": title, "system": "motion",
           "function": {"joint": "motion.joint", "coupling": "motion.coupling", "cylinder": "motion.cylinder",
                        "mechanism": "motion.mechanism", "lead": "motion.lead", "step": "animation.step"}[step["kind"]],
           "op": "set", "thing": dict(t["thing"], name=name), "field": t["field"], "unit": t["unit"],
           "before": t["before"], "tried": t["value"], "proposed": written if hand else t["value"],
           "written": written, "by": (who or {}).get("name", "review"), "state": "changed", "also": also,
           "checks": checks_now if checks_now is not None else []}
    if hand:
        rec["says"] = f"tried: {_unit_show(t['unit'], '', t['value'])} – {hand}; the record holds what stands"
    if t["sort"] == "pose":
        rec["state"] = "pose"                         # a pose is never claimed by a record (DESIGN section 3)
    elif store is not None:
        store.append("record", rec["id"], {k2: v for k2, v in rec.items() if k2 != "id"})
    del scene[FR_TRY]
    line = f"applied: {title}"
    SAID.append(line)
    return rec


def go(scene, to_step: dict | None = None) -> str:
    """Next / back / closing the review: an open try is reset, said in one line."""
    return reset_try(scene)


# ---- saving: the file never holds a tried value; the try itself stands unchanged in memory, whatever the save did ----

class SaveRefused(RuntimeError):
    """Raised by ``save`` when a try cannot be kept out of the file: the save waits, in words."""


def save_refusal(scene) -> str:
    """What the app's own Save asks first (as it asks ``compat.blocked()``): "" = go on – the handlers write the
    old value into the file and put the tried one back after –, else why this save must wait. A handler cannot
    stop Blender's own write; the app's Save button can."""
    t = read_try(scene)
    if t is None:
        return ""
    animation = _app()[0]
    if animation.has_keys(scene):
        return (f"Save waits: an animation was built while a try was open ({_try_line(scene, t)}) – its keys hold "
                "the joints, so the old value cannot be put into the file. Reset the try first")
    if key_now(scene, t["at"]) is None:
        return f"Save waits: {_gone_line(t)}. Reset the try first"
    return ""


def save(scene, filepath: str, **kw):
    """The app's Save as the review mode would have it: asks ``save_refusal`` first, then Blender's own save."""
    line = save_refusal(scene)
    if line:
        SAID.append(line)
        raise SaveRefused(line)
    return _bpy().ops.wm.save_as_mainfile(filepath=filepath, **kw)


def _restore(scene, target: dict) -> list:
    """The project back to a state read a moment ago (same things, same names): settings, then poses, then the
    sliders. Returns what could not be written."""
    rows = [(k, a) for k, (_b, a) in diff(state(scene), target).items() if k[0] != "scene"]
    errors = []
    for want in ("setting", "value", "position"):
        for k, a in rows:
            sort = k[-1] if k[-1] in POSES else "setting"
            if sort != want:
                continue
            try:
                put(scene, k, a)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{k}: {exc}")
    settle(scene)
    return errors


def _each_scene_with_try():
    bpy = _bpy()
    return [sc for sc in bpy.data.scenes if read_try(sc) is not None]


def _on_save_pre(*_args):
    _after_save()                                           # a save whose end was never told: its try first
    for sc in _each_scene_with_try():
        t = read_try(sc)
        raw = sc[FR_TRY]
        tried = state(sc)
        _gone, errors = _put_back(sc, t)
        if errors:                                          # the old value cannot go in: leave everything as it
            _restore(sc, tried)                             # was – the file then carries the stamp, and opening
            line = (f"This save holds a try ({t['words']}): the old value could not be put into the file "  # it
                    f"({errors[0]}). The file carries the try's mark – the old value is put back when it is opened")
            SAID.append(line)                               # puts the old value back (load_post)
            continue
        del sc[FR_TRY]
        _HELD[sc.name] = {"raw": raw, "state": tried, "t": t}


def _after_save(*_args):
    """After the file was written – or could NOT be written: the try stands again exactly as it stood."""
    bpy = _bpy()
    for name, h in list(_HELD.items()):
        _HELD.pop(name, None)
        sc = bpy.data.scenes.get(name)
        if sc is None:
            continue
        errors = _restore(sc, h["state"])
        if errors:                                          # never a stamp over values that are not the try's:
            _put_back(sc, h["t"])                           # the try is closed, and said
            SAID.append(f"The try ({h['t']['words']}) was closed by this save – the old value stands ({errors[0]})")
            continue
        sc[FR_TRY] = h["raw"]


_on_save_post = _after_save


def _on_save_fail(*_args):
    _after_save()
    SAID.append("The file could not be written – the open try stands as it was")


def _on_load_post(*_args):
    _HELD.clear()                                           # another file: nothing of the last one is held
    forget()
    for sc in _each_scene_with_try():
        t = read_try(sc)
        k = key_now(sc, t["at"])
        _gone, errors = _put_back(sc, t)
        del sc[FR_TRY]
        if k is None:
            line = f"This file was saved while a try was open ({t.get('words', '')}): {_gone_line(t)}"
        else:
            line = (f"This file was saved while a try was open ({t.get('words', '')}): the old value was put back – "
                    f"{_before_words(sc, t)}")
        if errors:
            line += " – could not put back " + "; ".join(errors)
        SAID.append(line)
        try:
            sc.fresing.last_message = line
        except Exception:  # noqa: BLE001
            pass


_HANDLERS = (("save_pre", "_on_save_pre"), ("save_post", "_on_save_post"), ("save_post_fail", "_on_save_fail"),
             ("load_post", "_on_load_post"))


def register() -> None:
    bpy = _bpy()
    from bpy.app.handlers import persistent
    for where, name in _HANDLERS:
        fn = globals()[name]
        if not getattr(fn, "_fr_persistent", False):
            inner = fn

            def fn(*args, _inner=inner):
                return _inner(*args)
            fn = persistent(fn)
            fn._fr_persistent = True
            globals()[name] = fn
        lst = getattr(bpy.app.handlers, where)
        if fn not in lst:
            lst.append(fn)


def unregister() -> None:
    bpy = _bpy()
    for where, name in _HANDLERS:
        lst = getattr(bpy.app.handlers, where)
        fn = globals()[name]
        while fn in lst:
            lst.remove(fn)
    _HELD.clear()


# =====================================================================================================================
# B4 – the "checked" mark
# =====================================================================================================================

def _cad_children(scene) -> dict:
    """{parent object name: [children in the CAD structure]} – one pass over the scene (never ``ob.children``
    per part: it searches the whole file at every call, CLAUDE.md section 8)."""
    build = _app()[1]
    kids: dict = {}
    for ob in scene.objects:
        if not ob.get(build.PROP_UID):
            continue
        p = build.logical_parent(ob)
        if p is not None:
            kids.setdefault(p.name, []).append(ob)
    return kids


def _places(members, kids: dict) -> list:
    """The CAD places of the parts under ``members``: [(part id, its CAD matrix on its CAD parent, corners)]."""
    build = _app()[1]
    out, todo, seen = [], list(members), set()
    while todo:
        ob = todo.pop()
        if ob is None or ob.name in seen:
            continue
        seen.add(ob.name)
        basis = build.get_mat(ob, build.PROP_CAD_BASIS)
        out.append((ob.get(build.PROP_UID) or "@" + ob.name,
                    _flat(basis if basis is not None else ob.matrix_basis),
                    len(ob.data.vertices) if ob.type == "MESH" and ob.data is not None else 0))
        todo += kids.get(ob.name, [])
    return sorted(out, key=lambda r: r[0])


def _axis_print(scene, j) -> list:
    build = _app()[1]
    seat = j.frame.parent if j.frame is not None else None
    on = ""
    if seat is not None:
        on = seat.get(build.PROP_UID) or ("joint:" + TB.id_of("joint", scene.fresing.joints.get(seat.get("fr_joint", "")))
                                          if seat.get(build.PROP_KIND) == "joint" and
                                          scene.fresing.joints.get(seat.get("fr_joint", "")) is not None else seat.name)
    return [j.kind, _flat(j.frame.matrix_basis) if j.frame is not None else [], on]


def print_inputs(scene, step: dict, kids: dict | None = None) -> dict:
    """What makes the motion what it is (DESIGN section 6), as plain data – never its value right now."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    r = ref(scene, step)
    k = step["kind"]
    if r is None:
        return {"kind": "gone"}
    kids = kids if kids is not None else _cad_children(scene)
    if k in ("joint", "coupling"):
        j = r
        lead = joints.leader(scene, j) if j.follows else None
        below, x, seen = [], carrier(scene, j), set()
        while x is not None and x.name not in seen:
            seen.add(x.name)
            below.append(_axis_print(scene, x))
            x = carrier(scene, x)
        return {"kind": "joint", "axis": _axis_print(scene, j),
                "limits": [bool(j.use_limits), j.rot_min, j.rot_max, j.slide_min, j.slide_max, bool(j.is_motor)],
                "follows": [TB.id_of("joint", lead) or lead.name if lead is not None else "", j.couple_ratio,
                            j.couple_offset_angle, j.couple_offset_dist, j.couple_table],
                "parts": sorted(m.get(build.PROP_UID) or "@" + m.name for m in joints.members(j)),
                "places": _places(joints.members(j), kids), "below": below}
    if k == "cylinder":
        c = r
        aj, _why = cylinders.arm_joint(scene, c)
        return {"kind": "cylinder",
                "axis": [_flat(c.frame.matrix_basis) if c.frame is not None else [],
                         _flat(c.pin.matrix_basis) if c.pin is not None else [],
                         (c.frame.parent.get(build.PROP_UID) or c.frame.parent.name) if c.frame is not None and
                         c.frame.parent is not None else "",
                         (c.pin.parent.get(build.PROP_UID) or c.pin.parent.name) if c.pin is not None and
                         c.pin.parent is not None else ""],
                "limits": [c.closed_length, c.full_stroke, c.mode],
                "parts": sorted(o.get(build.PROP_UID) or "@" + o.name for o in cylinders.members(c)),
                "places": _places(cylinders.members(c), kids),
                "below": [_axis_print(scene, aj)] if aj is not None else []}
    if k == "mechanism":
        m = r
        j = linkages.input_joint(scene, m)
        try:
            setup = json.loads(m.setup) if m.setup else {}
        except ValueError:
            setup = m.setup
        return {"kind": "mechanism", "axis": [m.kind, setup],
                "limits": [bool(j.use_limits), j.rot_min, j.rot_max, j.slide_min, j.slide_max] if j is not None else [],
                "parts": sorted(o.get(build.PROP_UID) or "@" + o.name for o in linkages.all_link_objs(m)),
                "places": _places(linkages.all_link_objs(m), kids),
                "below": [_axis_print(scene, j)] if j is not None else []}
    if k == "lead":
        lm = r
        rows = []
        for row in lm.rows:
            if lead_motions.is_child(row):
                ch = scene.fresing.lead_motions.get(row.child)
                rows.append(["lead", (TB.id_of("lead", ch) or row.child) if ch is not None else row.child, row.start,
                             row.end, row.child_from, row.child_to])
            else:
                j = scene.fresing.joints.get(row.joint)
                rows.append(["joint", (TB.id_of("joint", j) or row.joint) if j is not None else row.joint, row.v0,
                             row.v1, row.start, row.end, row.easing])
        return {"kind": "lead", "values": [lm.seconds, rows]}
    if k == "step":
        b = r
        j = scene.fresing.joints.get(b.joint) if b.joint else None
        return {"kind": "step", "values": [b.kind, (TB.id_of("joint", j) or b.joint) if j is not None else b.joint,
                                           bool(b.enabled), b.start_rule, b.length_rule, b.start, b.duration,
                                           b.easing, bool(b.use_from), b.from_angle, b.to_angle, b.from_dist,
                                           b.to_dist, b.from_height, b.to_height,
                                           getattr(b, "mechanism", ""), getattr(b, "pose", "")]}
    return {"kind": k}


def print_now(scene, step: dict, kids: dict | None = None) -> dict:
    """{"print", "parts"} of a step, worked out now (about one hash per motion)."""
    return C.print_of(print_inputs(scene, step, kids))


def mark_checked(scene, store, step: dict, who: dict | None = None) -> dict:
    """"Checked by <who> on <date>": one ``mark`` line in the review folder (never in the project). The ids the
    print holds on to are given first (rule L1), so a later rename of a leader or a row's joint changes nothing."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    r = ref(scene, step)
    if step["kind"] in ("joint", "coupling") and r is not None and r.follows:
        lead = joints.leader(scene, r)
        if lead is not None:
            TB.give_id("joint", lead)
    if step["kind"] == "lead" and r is not None:
        for row in r.rows:
            x = (scene.fresing.lead_motions.get(row.child) if lead_motions.is_child(row)
                 else scene.fresing.joints.get(row.joint))
            if x is not None:
                TB.give_id("lead" if lead_motions.is_child(row) else "joint", x)
    if step["kind"] == "step" and r is not None and r.joint and scene.fresing.joints.get(r.joint) is not None:
        TB.give_id("joint", scene.fresing.joints.get(r.joint))
    x = carrier(scene, r) if step["kind"] in ("joint", "coupling") and r is not None else None
    while x is not None:
        TB.give_id("joint", x)
        x = carrier(scene, x)
    lk = link_of(scene, step)
    p = print_now(scene, step)
    mark = {"thing": lk, "print": p["print"], "parts": p["parts"], "by": (who or store.who), "when": S.now()}
    store.append("mark", "m-" + (lk["id"] or lk["name"]), mark)
    return mark


def marks_now(scene, store) -> list:
    """Every mark in the review folder against the project as it is NOW: [{"thing", "state": stands | fell |
    gone, "says", "by", "when", "step"}]. Nothing in any button: the print is worked out when the list is read."""
    t0 = time.perf_counter()
    latest: dict = {}
    for ln in store.lines():
        if ln.get("e") == "mark":
            latest[ln["id"]] = ln
    kids = _cad_children(scene) if latest else {}
    out = []
    for ln in latest.values():
        lk = ln["thing"]
        st = step_of_link(scene, lk)
        who = ln.get("by", "")
        who = who.get("name", "") if isinstance(who, dict) else who
        row = {"thing": lk, "by": who, "when": ln.get("when", ln.get("t", "")), "step": st}
        if st is None:
            row.update(state="gone", says=f"{T.words(lk)} is no longer in the project – its mark went with it")
        else:
            p = print_now(scene, st, kids)
            if p["print"] == ln["print"]:
                row.update(state="stands", says=f"checked by {who}")
            else:
                why = C.why_fell(ln.get("parts", {}), p["parts"])
                row.update(state="fell", says=f"{T.words(link_of(scene, st, give=False))} is no longer checked: "
                                              + " and ".join(why))
        out.append(row)
    TIMES["marks_ms"] = (time.perf_counter() - t0) * 1000.0
    return out


def unchecked(scene, store) -> list:
    """The filter "only what is not checked yet": the steps without a standing mark."""
    stands = []
    for m in marks_now(scene, store):
        if m["state"] == "stands":
            stands.append((m["step"]["kind"], m["step"]["name"], m["step"].get("anim"), m["step"].get("index")))
    return [st for st in steps(scene)
            if (st["kind"], st["name"], st.get("anim"), st.get("index")) not in stands]


def review(scene, store=None, deep: bool = True) -> list:
    """Everything the list shows, worked out once: [{"step", "card", "checks", "says" (a check says something)}]."""
    t0 = time.perf_counter()
    out = []
    for st in steps(scene):
        cs = checks(scene, st, deep)
        out.append({"step": st, "card": card(scene, st, measure=deep), "checks": cs, "says": C.says_something(cs)})
    TIMES["review_ms"] = (time.perf_counter() - t0) * 1000.0
    return out


def says_something(scene, deep: bool = True) -> list:
    """The filter "only where a check says something"."""
    return [r for r in review(scene, deep=deep) if r["says"]]


# =====================================================================================================================
# B6 – two candidates for one motion
# =====================================================================================================================

def candidates(scene, step: dict, field: str, values, labels=("A", "B", "C", "D")) -> dict:
    """Each proposal tried in turn, the SAME checks on each, the project back at ``before`` after every one. Returns
    a record in state "choose" (DESIGN section 3, A5) – no copy of the project."""
    out = []
    before = None
    for lab, v in zip(labels, values):
        t0 = time.perf_counter()
        t = open_try(scene, step, field, v)
        before = t["before"]
        cs = checks(scene, step)
        reset_try(scene)
        out.append({"label": lab, "value": v, "words": t["words"], "checks": cs,
                    "says": [c["says"] for c in cs if c["level"] != C.FINE],
                    "ms": round((time.perf_counter() - t0) * 1000.0, 1)})
    return {"id": S.new_id("c"), "op": "set", "thing": link_of(scene, step), "field": field, "before": before,
            "state": "choose", "candidates": out, "step": {x: step[x] for x in ("kind", "name", "anim", "index")
                                                           if x in step}}


def choose(scene, record: dict, label: str, store=None, who: dict | None = None) -> dict:
    """One candidate chosen = a try with its value, applied; the other stays readable in the record."""
    cand = next(c for c in record["candidates"] if c["label"] == label)
    open_try(scene, record["step"], record["field"], cand["value"])
    rec = apply_try(scene, store, who, checks_now=cand["checks"])
    rec["candidates"] = [{"label": c["label"], "value": c["value"], "says": c["says"]} for c in record["candidates"]]
    rec["chosen"] = label
    return rec
