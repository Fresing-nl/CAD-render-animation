"""Animations: a list of timed blocks, turned into ordinary Blender keyframes.

Block kinds
    JOINT   move one joint from a value to a value
    POSE    move every joint and free-moved subassembly to a saved pose (exploded view...)
    CAMERA  cut to a saved camera, move to it, or orbit around the model; ride along a moving part, fly a path,
            or keep a part in the middle (task 0087, camera_path.py)
    SHOW / HIDE   make a subassembly appear or disappear (assembly sequences)
    FADE_OUT / FADE_IN  fade a subassembly away (to nothing or to the X-ray look) or back in (task 0073, fade.py)
    MOTOR   run a motor at a speed (rpm, or mm/s for a slide) for a while, with a ramp
            up and down; joints that follow it move along (their drivers read its keys)
    CYLINDER  move a cylinder's rod from a stroke to a stroke: the arm's joint gets a key on
            every frame, worked out from the stroke (the rod moves at the step's own pace)
    MECHANISM raise a scissor lift's platform from a height to a height
    GCODE   run a CNC program on the machine's X/Y/Z joints and spindle (task 0026, gcode.py); its
            length follows from the program; tool changes can play the tool changer's animation
    WEATHER  change the weather and the time of day over the step (task 0109, weather.py): keys on the scene's
             weather channels
    LEAD     move one of the machine's lead motions from a slider position to another (task 0309, lead_motions.py):
             every joint of it gets a key per frame, the same values the slider gives
    VESSEL   change what the vessel does (still, ahead, sideways, turning; task 0154, vessel_work.py): keys on the
             scene's ``fr_vw_*`` channels, the propellers' and the azimuths' steer joints
    SEQUENCE take a subassembly apart part by part, or put it together (task 0100, sequence.py); its length
            follows from the number of parts, the time per part and the overlap
    CAD     back to CAD (task 0129): every joint of the model (or of one subassembly) to its CAD value – a motor to
            its nearest whole turn – and every moved part to its CAD place, eased as Go to pose (``cad_targets``).
            Right after a Take apart of that subassembly it plays that Take apart backwards first (task 0132,
            ``apart_before``): the same ways, the last part out first in, so no bolt flies through a cover

"Build" turns the blocks into keys (joint values, part positions, an animation
camera, visibility). Keys are owned by the app: building again replaces them,
and editing the joint structure clears them (the panel offers to rebuild).
Before building, the current pose, visibility and camera are saved so clearing
the keys puts the model back the way it was.
"""

from __future__ import annotations

import json
import math
import os
import time

import bpy
from mathutils import Matrix, Quaternion, Vector

from . import build, joints, logic, states
from ..core import hand_keys as HK
from ..core import units

TAG = "fr_anim"
ANIM_CAMERA = "Animation camera"

EASING = {
    # block easing -> (Blender interpolation, easing)
    "SMOOTH": ("SINE", "EASE_IN_OUT"),
    "LINEAR": ("LINEAR", "AUTO"),
    "EASE_IN": ("SINE", "EASE_IN"),
    "EASE_OUT": ("SINE", "EASE_OUT"),
}


XVIEW_TURN_KEYS = 400       # task 0480j: keys at most for one screw's turn out in an Explode to view step


def ease(kind: str, p: float) -> float:
    p = min(max(p, 0.0), 1.0)
    if kind == "LINEAR":
        return p
    if kind == "EASE_IN":
        return 1.0 - math.cos(p * math.pi / 2)
    if kind == "EASE_OUT":
        return math.sin(p * math.pi / 2)
    return 0.5 - 0.5 * math.cos(math.pi * p)


def fps_of(anim) -> int:
    return int(anim.fps)


def frame_of(anim, seconds: float) -> int:
    return 1 + int(round(max(0.0, seconds) * fps_of(anim)))


def is_instant(b) -> bool:
    return b.kind in ("SHOW", "HIDE", "SCREEN") or (b.kind == "CAMERA" and b.camera_mode == "CUT")


def block_end(b) -> float:
    return b.start if is_instant(b) else b.start + b.duration


def length_seconds(anim) -> float:
    ends = [block_end(b) for b in anim.blocks if b.enabled]
    base = 1.0 if not ends else max(1.0 / fps_of(anim), max(ends) + anim.tail)
    scene = anim.id_data
    if isinstance(scene, bpy.types.Scene):
        from . import people
        base = max(base, people.length(scene))       # people walking and acting (task 0157) count too
    return base


def block_label(b, scene=None) -> str:
    if b.name:
        return b.name
    if b.kind == "JOINT":
        return b.joint or "Joint"
    if b.kind == "MOTOR":
        return f"Run {b.joint}" if b.joint else "Run motor"
    if b.kind == "CYLINDER":
        return f"Move {b.cylinder}" if b.cylinder else "Move cylinder"
    if b.kind == "MECHANISM":
        return f"Lift {b.mechanism}" if b.mechanism else "Lift height"
    if b.kind == "GCODE":
        f = os.path.basename(bpy.path.abspath(b.gcode_file)) if b.gcode_file else ""
        return f"Run {f}" if f else "Run G-code program"
    if b.kind == "POSE":
        return f"To pose {b.pose}" if b.pose else "To pose"
    if b.kind == "CAMERA":
        if b.camera_mode in ("RIDE", "PATH", "AIM"):
            from . import camera_path
            return camera_path.label(b)
        cam = b.camera.name if b.camera else "?"
        return {"CUT": f"Cut to {cam}", "MOVE": f"Camera to {cam}",
                "ORBIT": f"Orbit {units.show(b.orbit_angle, 'angle', mdec=0)}"}.get(b.camera_mode, "Camera")
    if b.kind == "WEATHER":
        from . import weather
        return weather.step_label(b)
    if b.kind == "VESSEL":
        from . import vessel_work
        return vessel_work.step_label(b)
    if b.kind == "LEAD":
        from . import lead_motions
        return lead_motions.step_label(b)
    target = b.target_name or "?"
    if b.kind == "FADE_OUT":
        return f"Fade {target} to X-ray" if b.fade_xray else f"Fade out {target}"
    if b.kind == "FADE_IN":
        return f"Fade in {target}"
    if b.kind == "SEQUENCE":
        from . import sequence
        return sequence.label(b)
    if b.kind == "CAD":
        return "Back to CAD" if b.cad_whole or not b.target_name else f"Back to CAD: {b.target_name}"
    if b.kind == "SCREEN":                          # prep 0579d
        from . import screen_step
        return screen_step.label(b, scene)
    if b.kind == "XVIEW":
        from ..core import xview_play
        return xview_play.step_label(b.xview, b.xview_from, b.xview_to)
    return f"{'Show' if b.kind == 'SHOW' else 'Hide'} {target}"


def cad_targets(scene, b, jstate: dict, ostate: dict, tree=None, uids=None):
    """What a Back to CAD step moves (task 0129): ({joint name: value}, [object names]) – every joint that is not a
    follower and every moved part of the whole model (``cad_whole``), else those of the picked subassembly (a joint
    belongs to it when it moves a part of it). A motor goes to its nearest whole turn (it looks the same as CAD and
    does not spin back through every turn it made). None when the subassembly is not found."""
    s = scene.fresing
    scope = None
    if not b.cad_whole:
        uids = uids if uids is not None else states.by_uid(scene)
        sub = uids.get(b.target_uid) if b.target_uid else None
        if sub is None:
            return None
        tree = tree or logic.Tree(scene)
        scope = {sub.name} | {o.name for o in tree.descendants(sub)}
    values = {}
    for j in s.joints:
        if j.follows or j.name not in jstate:
            continue
        if scope is not None and not any(m.obj is not None and m.obj.name in scope for m in j.members):
            continue
        v = 0.0
        if joints.is_motor(j):
            turn = 2.0 * math.pi
            v = round(jstate[j.name] / turn) * turn
        values[j.name] = v
    objs = [n for n in ostate if scope is None or n in scope]
    return values, objs


XVIEW_STATS: dict = {}       # task 0480f: the last Explode to view step's pieces and seconds (tests, the report)
JUMPS = "fr_jumps"           # on the scene: {frame: [part names]} a step puts elsewhere at once (task 0132, JSON)


def jumps(scene) -> dict:
    """{frame: set of object names} that the built animation puts somewhere else at once at that frame (a Put together
    whose parts are not out yet): a cut between that frame and the one before, not a motion (task 0132)."""
    try:
        return {int(f): set(n) for f, n in json.loads(scene.get(JUMPS, "{}")).items()}
    except (TypeError, ValueError):
        return {}


MOTION_KINDS = ("JOINT", "MOTOR", "CYLINDER", "MECHANISM", "GCODE", "POSE", "SEQUENCE", "CAD", "XVIEW")


def apart_before(anim, b, inside=None):
    """The Take apart step a Back to CAD step ``b`` plays backwards (task 0132), or None: the step that moves things
    right before ``b`` (camera, weather, show / hide and fade steps do not count) when it is a Take apart of the
    subassembly ``b`` brings back – the same one, any one for Whole model, or (``inside(uid)``, Build) one inside it."""
    if b.kind != "CAD":
        return None
    before = [x for x in anim.blocks
              if x.enabled and x.kind in MOTION_KINDS and x != b and x.start <= b.start + 1e-9]
    if not before:
        return None
    last = max(enumerate(before), key=lambda ix: (ix[1].start, ix[0]))[1]
    if last.kind != "SEQUENCE" or last.seq_mode != "APART" or not last.target_uid or last.duration <= 0.0:
        return None
    if b.cad_whole or last.target_uid == b.target_uid or (inside is not None and inside(last.target_uid)):
        return last
    return None


class _Reversed:
    """A Take apart step played backwards as a Put together over another step's time (task 0132): every setting of
    the Take apart, its times scaled to ``duration`` (the same lines, the same order backwards)."""

    def __init__(self, apart, start: float, duration: float):
        for p in apart.bl_rna.properties:
            if p.identifier != "rna_type":
                setattr(self, p.identifier, getattr(apart, p.identifier))
        k = duration / max(1e-9, float(apart.duration))
        self.kind, self.seq_mode, self.seq_trails = "SEQUENCE", "TOGETHER", False
        self.start, self.duration = float(start), float(duration)
        self.seq_part_time = float(apart.seq_part_time) * k


REVERSE_SHARE = 0.7          # of a Back to CAD step that also moves joints: the Take apart backwards first, then those


def fade_ends(b) -> tuple[float, float]:
    """(fade at the start, fade at the end) of a Fade step: 0 = the part as it is, 1 = gone (or fully X-ray)."""
    rest = 1.0 - min(max(float(b.fade_stop), 0.0), 100.0) / 100.0      # where the faded end lies
    return (0.0, rest) if b.kind == "FADE_OUT" else (rest, 0.0)


# ---------------------------------------------------------------------------
# Run motor: speed profile
# ---------------------------------------------------------------------------

def motor_ramps(b) -> tuple[float, float]:
    """(ramp up, ramp down) in seconds for a Run motor step; together never longer than the step."""
    r = max(0.0, float(b.ramp))
    up = r if b.easing in ("SMOOTH", "EASE_IN") else 0.0
    down = r if b.easing in ("SMOOTH", "EASE_OUT") else 0.0
    total = max(0.0, float(b.duration))
    if up + down > total > 0.0:                 # ramps longer than the step: shrink both in proportion
        k = total / (up + down)
        up, down = up * k, down * k
    elif total <= 0.0:
        up = down = 0.0
    return up, down


def motor_speed(j, b) -> float:
    """Speed of a Run motor step in internal units per second (rad/s for a rotate joint, m/s for a slide)."""
    if j.kind == "ROTATE":
        return float(b.speed_rpm) * joints.TURN / 60.0
    return float(b.speed_mms) / 1000.0


def motor_distance(speed: float, duration: float, up: float, down: float, t: float) -> float:
    """How far a motor has gone ``t`` seconds into the step: the speed rises evenly during ``up``,
    stays, and falls evenly during ``down`` (internal units)."""
    t = min(max(t, 0.0), duration)
    if up > 0.0 and t <= up:
        return speed * t * t / (2.0 * up)
    gone = speed * up / 2.0
    cruise_end = duration - down
    if t <= cruise_end:
        return gone + speed * (t - up)
    gone += speed * (cruise_end - up)
    left = duration - t
    return gone + speed * (down / 2.0 - left * left / (2.0 * down))


def motor_total(j, b) -> float:
    """How far a Run motor step takes its joint (rad / m)."""
    up, down = motor_ramps(b)
    d = max(0.0, float(b.duration))
    return motor_distance(motor_speed(j, b), d, up, down, d)


# ---------------------------------------------------------------------------
# keyframe plumbing (Blender 4.4+ layered actions)
# ---------------------------------------------------------------------------


USER_ACTION = "fr_user_action"     # on an ID block: the action of its own a Build put aside (bug hunt 0118 row 18c)
USER_SLOT = "fr_user_slot"         # … and the identifier of its slot


def _channelbag(id_block, id_type: str):
    from bpy_extras import anim_utils
    ad = id_block.animation_data or id_block.animation_data_create()
    act = ad.action
    if act is None or not act.get(TAG):
        if act is not None and id_block.get(USER_ACTION) is None:   # someone's own keys: kept aside, put back
            id_block[USER_ACTION] = act            # at Clear keys (an ID property holds it: it is never lost)
            id_block[USER_SLOT] = ad.action_slot.identifier if ad.action_slot is not None else ""
        act = bpy.data.actions.new(f"FR {id_block.name}")
        act[TAG] = True
        ad.action = act
    slot = ad.action_slot
    if slot is None:
        slot = act.slots.new(id_type=id_type, name=id_block.name)
        ad.action_slot = slot
    id_block[TAG] = True
    _note(id_block)
    return anim_utils.action_ensure_channelbag_for_slot(act, slot)


def _shared_visibility(objs, rows, n: int, fade_rows=None) -> None:
    """One action + slot with hide keys (and fade keys, task 0073), assigned to every object in ``objs``."""
    from bpy_extras import anim_utils
    act = bpy.data.actions.new(f"FR visibility {n + 1}")
    act[TAG] = True
    slot = act.slots.new(id_type="OBJECT", name=f"Visibility {n + 1}")
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)
    if rows:
        _write(cb, "hide_viewport", 0, rows)
        _write(cb, "hide_render", 0, rows)
    if fade_rows:
        _write(cb, '["fr_fade"]', 0, list(fade_rows))
    for ob in objs:
        ad = ob.animation_data or ob.animation_data_create()
        ad.action = act
        ad.action_slot = slot
        ob[TAG] = True
        _note(ob)


# ---------------------------------------------------------------------------
# what Build tagged (task 0498): Stop and the next Build clear and put back only those objects
# ---------------------------------------------------------------------------
#
# Study 0468: a Build of one joint step took 12 s on a 100k-part model, most of it passes over every object (the keys'
# owners, every part's free move and visibility saved and put back). Build now notes every object it gives keys or a
# look (``_channelbag``, ``_shared_visibility``, the faded parts) and keeps the list on the scene; without a start scene
# that sets a pose or visibility for the whole model, only the places and visibility of the parts it keys are saved.
# An unsure list (a name gone, another object count, keys made outside a Build) falls back to the pass over every
# object, as does a project built before this version.

BUILT = "fr_anim_built"            # on the scene while built: JSON {"obs": [object names Build tagged], "cams": [camera
#                                    data names], "n": the scene's object count after the Build, "sure": the list is
#                                    whole, "light": the restore needs only "bases" {name: its matrix_basis before the
#                                    Build, 16 numbers} and "vis" {name: hidden before the Build}, "uids" {name: part
#                                    id} of those, "fade": [faded names]}
CLEAN = "fr_anim_clean"            # on the scene: no object of it carries a Build's tag (set by Clear keys)
GRAPH_LIST = "fr_graph_shown_list"  # on the scene: JSON [names] the Graph Editor's helpers shown (``show_for_graph``)
CLEAR_STATS: dict = {}             # the last Clear keys: objects looked at, from a record, light restore (tests)
_NOTED: list = []                  # while a Build runs: [{"obs": set, "cams": set}]
FEW = 16                           # up to this many names are looked up one by one; more: one map of the scene


def _note(idb) -> None:
    """An ID got a Build's keys: note it for the record. Outside a Build (task 0551d: a hand key with I, the camera
    path re-keyed) it is added to the record of each scene that holds it, which stays sure; only when that scene cannot
    be told do the scenes' records become unsure (the next Stop / Build then looks at every object)."""
    if isinstance(idb, bpy.types.Object):
        kind = "obs"
    elif isinstance(idb, bpy.types.Camera):
        kind = "cams"
    else:
        return
    if _NOTED:
        _NOTED[-1][kind].add(idb.name)
        return
    holders = _holders(idb, kind)
    for sc in bpy.data.scenes:
        if holders is not None and sc.name not in holders:
            continue
        if CLEAN in sc:
            del sc[CLEAN]
        rec = _record(sc)
        if not rec or not rec.get("sure"):
            continue
        if holders is None:
            rec["sure"] = False                  # (cannot tell where it belongs: the scenes' lists are unsure)
        elif idb.name in rec.get(kind, ()):
            continue                             # (already in the record: nothing to write)
        else:
            rec[kind] = sorted(set(rec.get(kind, ())) | {idb.name})
        sc[BUILT] = json.dumps(rec)
        _NAMED.pop(sc.name, None)


def _holders(idb, kind: str):
    """The names of the scenes an ID keyed outside a Build belongs to (task 0551d), or None when it cannot be told
    cheaply. An object: the scenes that hold it (Blender's own list). A camera's data: the scenes of the camera object
    keyed just before it (the re-key writes the object, then its data) or whose camera uses it – never a walk over
    every object."""
    try:
        if kind == "obs":
            got = {sc.name for sc in idb.users_scene}
            if isinstance(idb, bpy.types.Object) and idb.type == "CAMERA":
                _LAST_CAM[0] = idb
            return got
        out = {sc.name for sc in bpy.data.scenes if sc.camera is not None and sc.camera.data == idb}
        last = _LAST_CAM[0]
        if last is not None and _alive(last) and last.data == idb:
            out |= {sc.name for sc in last.users_scene}
        return out or None
    except (ReferenceError, AttributeError):
        return None


_LAST_CAM: list = [None]           # the camera object last keyed outside a Build (its data is keyed right after it)


def _record(scene) -> dict:
    try:
        rec = json.loads(scene.get(BUILT) or "{}")
    except (TypeError, ValueError):
        return {}
    return rec if isinstance(rec, dict) else {}


def object_count(scene) -> int:
    return len(scene.objects)


_NAMED: dict = {}                  # scene name -> (record text, {name: object}): the panel asks every second


def _named(scene, names) -> dict:
    """{name: object} of ``names`` that are objects of the scene: joints' helpers from the joint list, a few one by one,
    many from one map of the scene's objects."""
    want = set(names)
    out = {}
    for j in scene.fresing.joints:
        m = j.motion
        if m is not None and m.name in want:
            out[m.name] = m
    rest = [n for n in want if n not in out]
    if len(rest) > FEW:
        by_name = {o.name: o for o in scene.objects}
        for n in rest:
            if n in by_name:
                out[n] = by_name[n]
    else:
        objs = scene.objects
        for n in rest:
            ob = objs.get(n)
            if ob is not None:
                out[n] = ob
    return out


def _alive(ob) -> bool:
    try:
        ob.name
        return True
    except ReferenceError:
        return False


def built_objects(scene, rec=None):
    """(objects, cameras) the Build of ``scene`` tagged, from its record; None when the record is missing or unsure
    (then every object is looked at)."""
    text = scene.get(BUILT) or ""
    if not text:
        return None
    rec = rec if rec is not None else _record(scene)
    if not rec or not rec.get("sure"):
        return None
    hit = _NAMED.get(scene.name)
    if hit is not None and hit[0] == text and all(_alive(o) and o.name == n for n, o in hit[1].items()):
        named = hit[1]
    else:
        names = list(rec.get("obs", ()))
        named = _named(scene, names)
        if len(named) != len(set(names)):
            return None                          # a name is gone (renamed, deleted): look at every object
        _NAMED[scene.name] = (text, named)
    cams = []
    for n in rec.get("cams", ()):
        c = bpy.data.cameras.get(n)
        if c is None:
            return None
        cams.append(c)
    return list(named.values()), cams


def _write_record(scene, light: bool, bases: dict, vis: dict, fade_names, by_name: dict) -> None:
    noted = _NOTED[-1] if _NOTED else {"obs": set(), "cams": set()}
    uids = {n: by_name[n][build.PROP_UID] for n in set(bases) | set(vis)
            if n in by_name and isinstance(by_name[n].get(build.PROP_UID), str)}
    rec = {"obs": sorted(noted["obs"] | set(fade_names)), "cams": sorted(noted["cams"]), "sure": True,
           "n": object_count(scene), "light": bool(light), "bases": bases, "vis": vis, "uids": uids,
           "fade": sorted(fade_names)}
    scene[BUILT] = json.dumps(rec)
    _NAMED.pop(scene.name, None)


# ---------------------------------------------------------------------------
# the user's own keys (bug hunt 0328 rows 2 and 3)
# ---------------------------------------------------------------------------

PRINT = "fr_anim_print"            # on the scene: JSON {curve key: fingerprint} of the keys the last Build wrote
KEPT = "fr_anim_kept"              # on the scene: the names whose own keys this Build kept (6 Animation says it)
_KEY_ARRAYS = (("co", 2, "f"), ("handle_left", 2, "f"), ("handle_right", 2, "f"), ("interpolation", 1, "i"),
               ("easing", 1, "i"), ("handle_left_type", 1, "i"), ("handle_right_type", 1, "i"))


def _bag(id_block, act=None, slot_id=None):
    """The channelbag of ``id_block``'s action (or ``act`` with the slot named ``slot_id``), or None."""
    from bpy_extras import anim_utils
    ad = id_block.animation_data
    if act is None:
        act = ad.action if ad is not None else None
        slot = ad.action_slot if ad is not None else None
    else:
        slot = next((sl for sl in act.slots if sl.identifier == slot_id), None) or \
            (act.slots[0] if len(act.slots) else None)
    if act is None or slot is None:
        return None
    try:
        return anim_utils.action_get_channelbag_for_slot(act, slot)
    except Exception:  # noqa: BLE001
        return None


def _keys_of(fc) -> dict:
    """Every keyframe number of an F-curve, as plain arrays (a copy that outlives the curve)."""
    import numpy as np
    pts = fc.keyframe_points
    n = len(pts)
    out = {"n": n}
    for name, k, t in _KEY_ARRAYS:
        a = np.zeros(n * k, dtype=np.float32 if t == "f" else np.int32)
        pts.foreach_get(name, a)
        out[name] = a
    return out


def _print_of(keys: dict) -> str:
    import hashlib
    h = hashlib.blake2b(digest_size=12)
    h.update(str(keys["n"]).encode())
    for name, _k, _t in _KEY_ARRAYS:
        h.update(keys[name].tobytes())
    return h.hexdigest()


KEY_PRINTS = "fr_anim_key_prints"   # on the scene: JSON {curve key: base64 of one 32-bit print per key (its frame,
#                                     value and interpolation)} of the curves of up to KEY_PRINT_MAX keys (0380 row 2)
KEY_PRINT_MAX = 2000


def _key_prints(keys: dict):
    """One 32-bit print per key (NumPy, all keys at once): frame, value, interpolation, easing – not the handles,
    which follow the neighbouring keys."""
    import numpy as np
    n = keys["n"]
    co = keys["co"].view(np.uint32).astype(np.uint64).reshape(n, 2)
    h = (co[:, 0] * np.uint64(0x9E3779B1)) ^ (co[:, 1] * np.uint64(0x85EBCA77))
    h ^= keys["interpolation"].astype(np.uint64) * np.uint64(0xC2B2AE3D)
    h ^= keys["easing"].astype(np.uint64) * np.uint64(0x27D4EB2F)
    h ^= h >> np.uint64(29)
    return (h & np.uint64(0xFFFFFFFF)).astype(np.uint32)


def _prints_text(prints) -> str:
    import base64
    return base64.b64encode(prints.tobytes()).decode("ascii")


def _prints_read(text: str):
    import base64
    import numpy as np
    try:
        return np.frombuffer(base64.b64decode(text or ""), dtype=np.uint32)
    except (ValueError, TypeError):
        return np.zeros(0, dtype=np.uint32)


def _time_map(old, new):
    """Task 0422 (0455 row 7): (old frames, new frames) of the step windows that move a joint – the steps' starts and
    ends, last Build -> this Build – or None when they are the same or cannot be matched one to one (another count, a
    window that runs backwards). Frames between two windows are spread evenly; after the last they shift with it."""
    if not old or not new or len(old) != len(new):
        return None
    old, new = sorted(old), sorted(new)
    # frame 1 stays frame 1 – unless a step starting there moved (its keys go with it; the start key stays put)
    xs, ys = ([1.0], [1.0]) if old[0][0] > 1 and new[0][0] > 1 else ([], [])
    for (a, b), (c, d) in zip(old, new):
        for x, y in ((float(a), float(c)), (float(b), float(d))):
            if xs and x == xs[-1] and y == ys[-1]:
                continue
            if xs and (x <= xs[-1] or y <= ys[-1]):
                return None
            xs.append(x)
            ys.append(y)
    if xs == ys:
        return None
    return xs, ys


def _mapped(frames, xs, ys):
    """Frames carried along a time map (``_time_map``); a frame within 1/1000 of a whole frame is that frame (the steps
    key whole frames)."""
    import numpy as np
    f = np.asarray(frames, dtype=np.float64)
    out = np.interp(f, xs, ys)
    out = np.where(f > xs[-1], f + (ys[-1] - xs[-1]), out)
    out = np.where(f < xs[0], f, out)
    r = np.round(out)
    return np.where(np.abs(out - r) < 1e-3, r, out)


def _prints_at(keys: dict, frames):
    """The per-key prints of ``keys`` as if they sat at ``frames``."""
    import numpy as np
    n = keys["n"]
    co = keys["co"].reshape(n, 2).copy()
    co[:, 0] = np.asarray(frames, dtype=np.float32)
    return _key_prints(dict(keys, co=co.reshape(-1)))


def _merge_keys(fc, edited: dict, was, old_win=None, new_win=None) -> tuple[bool, bool, str]:
    """Put the keys the user changed back key by key, matched by frame (task 0422, hunt 10 row 15): where the steps
    now give a key that is the same as the one they gave before (frame, value, interpolation), the user's version of
    it counts – a changed key, a key deleted, a key added –; where the steps' key changed (a lead slider or a saved
    scene moved the joint before the Build: its first keys), the steps win there and only there. A step that got
    another start or length (0455 row 7) carries the keys inside it along (``old_win`` / ``new_win``: the windows of
    the steps that move this joint, last Build and now). ``was``: the per-key prints of the keys the steps gave
    before. Returns (something kept, something lost, why: "start" – the joint stood elsewhere at the start, "time" –
    a step's time changed, "" – the steps changed)."""
    import numpy as np
    from collections import Counter
    now = _keys_of(fc)
    nn, ne = now["n"], edited["n"]
    if not len(was) or not nn:
        return False, True, ""
    tm = _time_map(old_win, new_win)
    timed = bool(old_win) and bool(new_win) and [list(w) for w in old_win] != [list(w) for w in new_win]

    def fwd(f):
        return _mapped(f, *tm) if tm else np.asarray(f, dtype=np.float64)

    def back(f):
        return _mapped(f, tm[1], tm[0]) if tm else np.asarray(f, dtype=np.float64)

    pool = Counter(was.tolist())                  # the keys the steps gave last time …
    ed_p = _key_prints(edited) if ne else np.zeros(0, dtype=np.uint32)
    untouched = np.zeros(ne, dtype=bool)
    for i, p in enumerate(ed_p.tolist()):         # … the ones the user left as they were
        if pool[p] > 0:
            pool[p] -= 1
            untouched[i] = True
    same = Counter(ed_p[untouched].tolist())      # (what is left in ``pool``: the keys the user changed or deleted)
    now_f = now["co"].reshape(nn, 2)[:, 0].astype(np.float64)
    keep_now, changed, dropped = [], [], 0
    for i, p in enumerate(_prints_at(now, back(now_f)).tolist()):
        if same[p] > 0:                           # the steps still give it, the user left it: stays
            same[p] -= 1
            keep_now.append(i)
        elif pool[p] > 0:                         # the steps still give it, the user changed or deleted it: goes
            pool[p] -= 1
            dropped += 1
        else:                                     # the steps give another key now: theirs
            keep_now.append(i)
            changed.append(i)
    lost = sum(pool.values()) > 0                 # a key the user changed that the steps changed too
    ed_f = edited["co"].reshape(ne, 2)[:, 0].astype(np.float64) if ne else np.zeros(0)
    user = np.nonzero(~untouched)[0]
    user_f = fwd(ed_f[user]) if len(user) else np.zeros(0)
    at = {round(float(now_f[i]), 3): i for i in keep_now}
    changed_at = {round(float(now_f[i]), 3) for i in changed}
    placed = []
    for i, f in zip(user.tolist(), np.asarray(user_f).tolist()):
        r = round(f, 3)
        if r in changed_at:                       # on a key the steps changed: theirs
            lost = True
            continue
        if r in at:
            keep_now.remove(at.pop(r))
        placed.append((i, f))
    why = ""
    if lost:
        first = float(now_f.min())
        if any(abs(now_f[i] - first) < 1e-6 for i in changed):
            why = "start"
        elif timed:
            why = "time"
    if not placed and not dropped:
        return False, lost, why
    rows = {}
    for name, k, _t in _KEY_ARRAYS:
        a = now[name].reshape(nn, k)[keep_now]
        if placed:
            b = edited[name].reshape(ne, k)[[i for i, _f in placed]].copy()
            if name in ("co", "handle_left", "handle_right"):
                shift = np.array([f - ed_f[i] for i, f in placed], dtype=np.float64)
                b[:, 0] = (b[:, 0].astype(np.float64) + shift).astype(b.dtype)
            a = np.concatenate([a, b])
        rows[name] = a
    order = np.argsort(rows["co"][:, 0], kind="stable")
    out = {"n": len(order)}
    for name, _k, _t in _KEY_ARRAYS:
        out[name] = np.ascontiguousarray(rows[name][order]).reshape(-1)
    _put_keys(fc, out)
    fc.keyframe_points.handles_recalc()
    return True, lost, why


def _put_keys(fc, keys: dict) -> None:
    """Replace the keys of ``fc`` with ``keys`` (from ``_keys_of``)."""
    pts = fc.keyframe_points
    if len(pts) != keys["n"]:
        pts.clear()
        pts.add(keys["n"])
    for name, _k, _t in _KEY_ARRAYS:
        pts.foreach_set(name, keys[name])


def _label(scene, idb) -> str:
    """A curve owner's name as the owner knows it: the joint for a joint's motion empty."""
    for j in scene.fresing.joints:
        if j.motion is not None and j.motion == idb:
            return f"joint '{j.name}'"
    return f"'{idb.name}'"


def _built_ids_all(scene):
    """(prefix, ID) of every object / camera whose action Build made for it alone (a pass over every object)."""
    for ob in scene.objects:
        for idb, kind in ((ob, "OB"), (ob.data if ob.type == "CAMERA" else None, "CA")):
            if idb is None or not idb.get(TAG):
                continue
            ad = idb.animation_data
            act = ad.action if ad is not None else None
            if act is None or not act.get(TAG) or act.users > 1:
                continue
            yield kind, idb


def _built_ids(scene):
    """(prefix, ID) of every object / camera whose action Build made for it alone – from the Build's record when it
    is sure (task 0498), else from every object."""
    got = built_objects(scene)
    if got is None:
        yield from _built_ids_all(scene)
        return
    obs, cams = got
    for kind, idb in [("OB", ob) for ob in obs] + [("CA", c) for c in cams]:
        if not idb.get(TAG):
            continue
        ad = idb.animation_data
        act = ad.action if ad is not None else None
        if act is None or not act.get(TAG) or act.users > 1:
            continue
        yield kind, idb


JOINT_ID = "fr_joint_id"           # on a joint's motion helper (task 0422, hunt 10 row 4): the id its kept edits,
#                                    prints and step windows go by – a renamed joint keeps them


def _joint_ids(scene, make: bool = False) -> dict:
    """{motion helper's pointer: (id, joint)}; ``make`` (Build only – never while drawing) gives a helper without one
    (or with another joint's, a copy) its own."""
    import uuid
    out, seen = {}, set()
    for j in scene.fresing.joints:
        m = j.motion
        if m is None:
            continue
        uid = m.get(JOINT_ID)
        if make and (not isinstance(uid, str) or not uid or uid in seen):
            uid = uuid.uuid4().hex[:12]
            m[JOINT_ID] = uid
        if isinstance(uid, str) and uid and uid not in seen:
            seen.add(uid)
            out[m.as_pointer()] = (uid, j)
    return out


def _head(idb, kind: str, ids: dict) -> str:
    """The first part of a curve key: ``J:<id>`` for a joint's motion helper, else ``OB:<name>`` / ``CA:<name>``."""
    jid = ids.get(idb.as_pointer()) if kind == "OB" else None
    return f"J:{jid[0]}" if jid else f"{kind}:{idb.name}"


def _built_curves(scene) -> dict:
    """{curve key: (ID, F-curve)} of the keys Build wrote."""
    ids = _joint_ids(scene)
    out = {}
    for kind, idb in _built_ids(scene):
        cb = _bag(idb)
        if cb is None:
            continue
        head = _head(idb, kind, ids)
        for fc in cb.fcurves:
            out[f"{head}:{fc.data_path}:{fc.array_index}"] = (idb, fc)
    return out


def _aliases(scene, now: dict) -> dict:
    """{other key: key of ``now``}: a joint's curve is also found by its helper's name (a key stored before task 0422)
    and by ``N:<joint name>`` (a joint made again by a model update has a new helper, no id)."""
    ids = _joint_ids(scene)
    out = {}
    for key, (idb, _fc) in now.items():
        if not key.startswith("J:"):
            continue
        rest = key.split(":", 2)[2]
        jid = ids.get(idb.as_pointer())
        out[f"OB:{idb.name}:{rest}"] = key
        if jid is not None:
            out[f"N:{jid[1].name}:{rest}"] = key
    return out


def _alt(scene, key: str, idb) -> str:
    """The ``N:<joint name>:…`` key of a joint's curve (``_aliases``), '' for other curves."""
    if not key.startswith("J:"):
        return ""
    for j in scene.fresing.joints:
        if j.motion is not None and j.motion == idb:
            return f"N:{j.name}:{key.split(':', 2)[2]}"
    return ""


def _find(now: dict, aliases: dict, key: str, info: dict) -> str:
    """The key of ``now`` a kept edit's key stands for, '' when none."""
    for k in (key, aliases.get(key), aliases.get(info.get("alt") or "")):
        if k and k in now:
            return k
    return ""


def _read_print(scene) -> dict:
    try:
        return json.loads(scene.get(PRINT) or "{}")
    except (TypeError, ValueError):
        return {}


def edited_keys(scene) -> dict:
    """{curve key: (ID, F-curve)} of built keys changed by hand since the Build (the Graph Editor, the Dope Sheet)."""
    old = _read_print(scene)
    if not old or not has_keys(scene):
        return {}
    return {k: v for k, v in _built_curves(scene).items() if k in old and _print_of(_keys_of(v[1])) != old[k]}


def refresh_prints(scene, skip=()) -> None:
    """A re-bake (task 0493: the sea / vessel motion changed) wrote new keys on curves Build keyed: take them as the
    built keys, so the next Build does not read them as the user's own change (0422's rule). Curves in ``skip`` (the
    user's edits found before the re-bake) keep their old print: Build still names them."""
    old = _read_print(scene)
    if not old or not has_keys(scene):
        return
    try:
        per_key = json.loads(scene.get(KEY_PRINTS) or "{}")
    except (TypeError, ValueError):
        per_key = {}
    changed = False
    for k, (_i, fc) in _built_curves(scene).items():
        if k not in old or k in skip:
            continue
        keys = _keys_of(fc)
        p = _print_of(keys)
        if p == old[k]:
            continue
        old[k] = p
        if keys["n"] <= KEY_PRINT_MAX:
            per_key[k] = _prints_text(_key_prints(keys))
        else:
            per_key.pop(k, None)
        changed = True
    if changed:
        scene[PRINT] = json.dumps(old)
        scene[KEY_PRINTS] = json.dumps(per_key)
        _EDITED_NOW.clear()


_EDITED_NOW: dict = {}             # (scene, animation) -> (time, answer): the panel asks at every redraw


def edited_now(scene) -> bool:
    """Are built keys changed by hand right now (hunt 10 row 18: right after an edit 6 Animation still said "Space
    plays it again")? Worked out at most once a second: a G-code animation has many keys."""
    import time
    key = (scene.name, scene.fresing.anim_baked)
    t, ans = _EDITED_NOW.get(key, (0.0, False))
    now = time.monotonic()
    if now - t > 1.0:
        try:
            ans = bool(edited_keys(scene))
        except Exception:  # noqa: BLE001 - a panel line never fails
            ans = False
        _EDITED_NOW.clear()
        _EDITED_NOW[key] = (now, ans)
    return ans


def edited_text(scene) -> str:
    """One line about keys changed by hand, '' when there are none: Stop animation's tooltip says they go (0380
    row 27); the next Build of the same animation keeps them while the steps that made them stay the same."""
    ed = edited_keys(scene)
    if not ed:
        return ""
    names = sorted({_label(scene, idb) for idb, _fc in ed.values()})
    return f"Your own change to the keys of {', '.join(names)} goes too"


def _aside_curves(scene, warnings: list) -> None:
    """Keys of the user's own that Build set aside (``USER_ACTION``): those on channels Build does not key play along
    (copied into the built action; the user's action itself comes back at Stop), the others are named (row 3)."""
    if _NOTED:                                     # (task 0498: only what this Build gave keys can have set keys aside)
        noted = _NOTED[-1]
        obs = _named(scene, noted["obs"]).values()
        ids = [scene] + list(obs) + [c for c in (bpy.data.cameras.get(n) for n in noted["cams"]) if c is not None]
    else:
        ids = [scene] + [x for ob in scene.objects for x in (ob, ob.data if ob.type == "CAMERA" else None)]
    for idb in ids:
        if True:
            if idb is None or idb.get(USER_ACTION) is None:
                continue
            own = idb.get(USER_ACTION)
            if not isinstance(own, bpy.types.Action):
                continue
            src = _bag(idb, own, idb.get(USER_SLOT) or "")
            dst = _bag(idb)
            if src is None or dst is None:
                continue
            clash = []
            for fc in src.fcurves:
                if dst.fcurves.find(fc.data_path, index=fc.array_index) is not None:
                    clash.append(fc.data_path)
                    continue
                new = dst.fcurves.new(fc.data_path, index=fc.array_index)
                _put_keys(new, _keys_of(fc))
            if clash:
                what = ", ".join(sorted(set(p.strip('[]"') for p in clash)))
                warnings.append(f"{_label(scene, idb)} has keys of your own on {what}: the built steps move it "
                                f"there while built; your keys come back at Stop animation")


# ---------------------------------------------------------------------------
# the edits kept per animation (bug hunt 0380 rows 2 and 3): whatever takes the Build off (a lead slider, Make
# turntable, Hide, Go to a saved scene, Fit camera, a Build of another animation …) keeps the keys changed by hand and
# the curves added by hand for the next Build of that animation; only Stop animation lets them go
# ---------------------------------------------------------------------------

LOST_LINE = "Build replaced"         # the start of the line that says a kept edit went (anim_build's message row)
WINDOWS = "fr_anim_windows"        # on the scene: JSON {curve key: [[first, last frame], …]} of the steps that moved
#                                    each joint in the last Build (task 0422): a step's new time carries the edits along
EDITS = "fr_anim_edits"            # on the scene: JSON {animation: {"edits": {key: [label, keys, print]},
#                                    "extra": {key: [label, keys]}}} – kept while the animation is not built


def _read_windows(scene) -> dict:
    try:
        d = json.loads(scene.get(WINDOWS) or "{}")
    except (TypeError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def _pack(keys: dict) -> dict:
    import base64
    out = {"n": int(keys["n"])}
    for name, _k, _t in _KEY_ARRAYS:
        out[name] = base64.b64encode(keys[name].tobytes()).decode("ascii")
    return out


def _unpack(data: dict) -> dict:
    import base64
    import numpy as np
    out = {"n": int(data["n"])}
    for name, k, t in _KEY_ARRAYS:
        a = np.frombuffer(base64.b64decode(data[name]), dtype=np.float32 if t == "f" else np.int32).copy()
        if a.size != out["n"] * k:
            raise ValueError(name)
        out[name] = a
    return out


def _read_edits(scene) -> dict:
    try:
        d = json.loads(scene.get(EDITS) or "{}")
    except (TypeError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def _write_edits(scene, store: dict) -> None:
    store = {k: v for k, v in store.items() if v.get("edits") or v.get("extra")}
    if store:
        scene[EDITS] = json.dumps(store)
    elif EDITS in scene:
        del scene[EDITS]


def kept_edits(scene, name: str, hand: bool = True) -> list[str]:
    """The names (joint 'Boom', 'Animation camera' …) whose own keys the animation ``name`` keeps for its next Build
    (it is not built now), [] when none. ``hand``: with the joints that have keys set with I (task 0527) – Build's
    note on switching animations leaves them out: they are kept by design, nothing to warn about."""
    e = _read_edits(scene).get(name) or {}
    by_id = {uid: j for uid, j in _joint_ids(scene).values()}
    out = set()
    for part in ("edits", "extra"):
        for key, v in (e.get(part) or {}).items():
            j = by_id.get(key.split(":", 2)[1]) if key.startswith("J:") else None
            out.add(f"joint '{j.name}'" if j is not None else v[0])     # its name now (task 0422: a rename)
    if hand:
        out.update(hand_names(scene, name))                             # task 0527: the keys set with I
    return sorted(out)


def forget_edits(scene, name: str | None = None) -> None:
    """Let the kept edits of the animation ``name`` go (every animation's when None): Stop animation, Remove."""
    store = _read_edits(scene)
    if name is None:
        store = {}
    else:
        store.pop(name, None)
    _write_edits(scene, store)


def rename_edits(scene, old: str, new: str) -> None:
    _rename_hand(scene, old, new)                  # task 0527: the keys set with I go with the animation's name
    store = _read_edits(scene)
    if old in store:
        store[new] = store.pop(old)
        _write_edits(scene, store)


def _stash(scene) -> None:
    """Keep the built animation's hand-changed keys and hand-added curves under its name (``clear_keys``)."""
    name = scene.fresing.anim_baked
    old = _read_print(scene)
    if not name or not old:
        return
    try:
        per_key = json.loads(scene.get(KEY_PRINTS) or "{}")
    except (TypeError, ValueError):
        per_key = {}
    windows = _read_windows(scene)
    edits, extra = {}, {}
    for key, (idb, fc) in _built_curves(scene).items():
        keys = _keys_of(fc)
        info = {"alt": _alt(scene, key, idb)}
        if key not in old:
            if keys["n"]:
                extra[key] = [_label(scene, idb), _pack(keys), info]
        elif _print_of(keys) != old[key]:
            if key in windows:
                info["win"] = windows[key]
            edits[key] = [_label(scene, idb), _pack(keys), old[key], per_key.get(key, ""), info]
    store = _read_edits(scene)
    store[name] = {"edits": edits, "extra": extra}
    _write_edits(scene, store)


def _id_of(scene, key: str, alt: str = ""):
    """The object / camera of a curve key ``OB:<name>:…`` / ``CA:<name>:…`` / ``J:<joint id>:…``, or None."""
    kind, rest = key.split(":", 1)
    if kind in ("J", "N"):
        head, curve = rest.split(":", 1)
        for j in scene.fresing.joints:
            m = j.motion
            if m is not None and (m.get(JOINT_ID) == head if kind == "J" else j.name == head):
                return m, "OBJECT", curve
        return _id_of(scene, alt) if alt else None
    for ob in scene.objects:
        if kind == "OB" and rest.startswith(ob.name + ":"):
            return ob, "OBJECT", rest[len(ob.name) + 1:]
        if kind == "CA" and ob.type == "CAMERA" and ob.data is not None and rest.startswith(ob.data.name + ":"):
            return ob.data, "CAMERA", rest[len(ob.data.name) + 1:]
    return None


LOST_WHY = {
    "start": "the joint stood elsewhere when Build started (a lead motion, a saved scene or a hand move put it "
             "there), so the steps give other keys there",
    "time": "a step that moves it got another start or length, and those keys could not be moved along with it",
    "": "the steps that make those keys changed",
}


def _keep_edits(scene, kept: dict, warnings: list) -> list[str]:
    """Put the kept edits of this animation back on its new Build (rows 2 and 3 of 0328 and 0380): a changed key where
    the steps gave the same keys as last time (matched by frame, carried along a step that got another time: task
    0422), a curve of its own on a channel the Build does not key. Both said, with the reason when something goes.
    Returns the names kept."""
    if not kept:
        return []
    now = _built_curves(scene)
    aliases = _aliases(scene, now)
    windows = _read_windows(scene)
    keep, lost = set(), {}
    for key, (name, packed, was, *more) in (kept.get("edits") or {}).items():
        info = more[1] if len(more) > 1 and isinstance(more[1], dict) else {}
        now_key = _find(now, aliases, key, info)
        hit = now.get(now_key)
        if hit is not None:
            name = _label(scene, hit[0])                 # the joint's name now (it may have been renamed)
        try:
            keys = _unpack(packed)
        except (KeyError, ValueError, TypeError):
            lost.setdefault(name, "")
            continue
        if hit is None:
            lost.setdefault(name, "")
        elif _print_of(_keys_of(hit[1])) == was:
            _put_keys(hit[1], keys)
            keep.add(name)
        else:                                    # the steps' keys changed somewhere: key by key
            got, gone, why = _merge_keys(hit[1], keys, _prints_read(more[0] if more else ""), info.get("win"),
                                         windows.get(now_key))
            if got:
                keep.add(name)
            if gone:
                lost[name] = why
    for key, (name, packed, *more) in (kept.get("extra") or {}).items():
        info = more[0] if more and isinstance(more[0], dict) else {}
        try:
            keys = _unpack(packed)
            idb, id_type, curve = _id_of(scene, key, info.get("alt") or "")
            path, index = curve.rsplit(":", 1)
            index = int(index)
        except (TypeError, ValueError, KeyError):
            lost.setdefault(name, "")
            continue
        name = _label(scene, idb)
        if _find(now, aliases, key, info):       # the steps key that channel now: theirs win, and it is said
            lost.setdefault(name, "")
            continue
        ad = idb.animation_data
        act = ad.action if ad is not None else None
        if act is not None and act.get(TAG) and act.users > 1:
            lost.setdefault(name, "")            # (a key shared with other parts, as visibility: not its own)
            continue
        cb = _bag(idb) if act is not None and act.get(TAG) else None
        if cb is None:
            cb = _channelbag(idb, id_type)
        if cb.fcurves.find(path, index=index) is not None:
            lost.setdefault(name, "")
            continue
        try:
            fc = cb.fcurves.new(path, index=index)
        except (RuntimeError, TypeError):
            lost.setdefault(name, "")
            continue
        _put_keys(fc, keys)
        keep.add(name)
    if keep:
        warnings.append(f"Kept your own change to the keys of {', '.join(sorted(keep))}. To go back to the keys the "
                        "steps make: Stop animation (it lets your changes go), then Build again")
    for why in sorted(set(lost.values())):
        names = sorted(n for n, w in lost.items() if w == why)
        part = "part of " if all(n in keep for n in names) else ""
        warnings.append(f"{LOST_LINE} {part}your own change to the keys of {', '.join(names)}: {LOST_WHY[why]}")
    return sorted(keep)


# ---------------------------------------------------------------------------
# the animator's own keys (task 0527, user tests M1): I on a joint's value field while an animation is built sets a
# key at the playhead; Build lays the steps' keys and then these on top (``core/hand_keys.py``); Stop animation keeps
# them, Forget (6 Animation) and Alt+I let them go
# ---------------------------------------------------------------------------


def hand_store(scene) -> dict:
    return HK.read(scene.get(HK.KEY))


def _hand_write(scene, store: dict) -> None:
    text = HK.dump(store)
    if text:
        scene[HK.KEY] = text
    elif HK.KEY in scene:
        del scene[HK.KEY]


def _json_of(scene, key: str) -> dict:
    try:
        d = json.loads(scene.get(key) or "{}")
    except (TypeError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def joint_uid(scene, j, make: bool = False) -> str:
    """The id a joint's hand keys go by (its motion helper's ``JOINT_ID``, task 0422); ``make``: give it one."""
    for uid, x in _joint_ids(scene, make=make).values():
        if x == j:
            return uid
    return ""


def _hand_from_curves(scene, name: str) -> int:
    """Stop (task 0551d, 0550 row 25): a hand key whose value was changed in the Graph Editor keeps that value – the
    key is the animator's own, while Stop lets every other Graph Editor change go. Only a key still on its frame is
    read (one dragged to another frame stays where I put it). Returns how many keys took a new value."""
    import numpy as np
    store = hand_store(scene)
    mine = store.get(name) or {}
    if not mine:
        return 0
    by_id = {uid: j for uid, j in _joint_ids(scene).values()}
    path = f'["{joints.VALUE}"]'
    n = 0
    for uid, e in mine.items():
        j = _hand_joint(scene, uid, e, by_id)
        ad = j.motion.animation_data if j is not None else None
        if ad is None or ad.action is None or not ad.action.get(TAG):
            continue
        cb = _bag(j.motion)
        fc = cb.fcurves.find(path, index=0) if cb is not None else None
        if fc is None or not len(fc.keyframe_points):
            continue
        co = np.zeros(len(fc.keyframe_points) * 2, dtype=np.float32)
        fc.keyframe_points.foreach_get("co", co)
        fr, val = co[0::2], co[1::2]
        keys = []
        for f, v in e["keys"]:
            at = np.nonzero(np.abs(fr - f) < 1e-4)[0]
            if len(at) and abs(float(val[at[0]]) - v) > 1e-6:
                v = float(val[at[0]])
                n += 1
            keys.append([f, v])
        e["keys"] = keys
    if n:
        _hand_write(scene, store)
    return n


def _hand_joint(scene, uid: str, entry: dict, by_id: dict):
    """The joint of a hand-key entry: by its id, else by its name (a joint a model update made again)."""
    j = by_id.get(uid)
    if j is None and entry.get("name"):
        j = scene.fresing.joints.get(entry["name"])
    return j if j is not None and j.motion is not None else None


def hand_keys_of(scene, anim_name: str, j) -> list:
    """[[frame, value], …] of the joint ``j``'s own keys in the animation ``anim_name``."""
    mine = hand_store(scene).get(anim_name) or {}
    uid = joint_uid(scene, j)
    e = mine.get(uid) if uid else None
    if e is None:
        e = next((x for x in mine.values() if x.get("name") == j.name), None)
    return list(e["keys"]) if e else []


def hand_count(scene, anim_name: str) -> int:
    return HK.count(hand_store(scene), anim_name)


def hand_names(scene, anim_name: str) -> list[str]:
    """"joint 'Boom'" … of the joints with own keys in ``anim_name`` (their names now)."""
    mine = hand_store(scene).get(anim_name) or {}
    by_id = {uid: j for uid, j in _joint_ids(scene).values()}
    out = set()
    for uid, e in mine.items():
        j = _hand_joint(scene, uid, e, by_id)
        out.add(f"joint '{j.name if j is not None else e.get('name', '?')}'")
    return sorted(out)


def forget_hand(scene, name: str | None = None) -> None:
    """Let the hand keys of the animation ``name`` go (every animation's when None): Forget, Remove animation."""
    store = hand_store(scene)
    if name is None:
        store = {}
    else:
        store.pop(name, None)
    _hand_write(scene, store)
    wins = _json_of(scene, HK.STEP_WINDOWS)
    if name is None or wins.pop(name, None) is not None:
        if name is None or not wins:
            if HK.STEP_WINDOWS in scene:
                del scene[HK.STEP_WINDOWS]
        else:
            scene[HK.STEP_WINDOWS] = json.dumps(wins)


def _rename_hand(scene, old: str, new: str) -> None:
    store = hand_store(scene)
    if old in store:
        store[new] = store.pop(old)
        _hand_write(scene, store)
    wins = _json_of(scene, HK.STEP_WINDOWS)
    if old in wins:
        wins[new] = wins.pop(old)
        scene[HK.STEP_WINDOWS] = json.dumps(wins)


def _step_ids(anim) -> None:
    """Every step of ``anim`` gets its own id (``HK.STEP_ID``; a copied step's is made new). Build only."""
    import uuid
    seen = set()
    for b in anim.blocks:
        sid = b.get(HK.STEP_ID)
        if not isinstance(sid, str) or not sid or sid in seen:
            sid = uuid.uuid4().hex[:12]
            b[HK.STEP_ID] = sid
        seen.add(sid)


def _step_id(b) -> str:
    try:
        sid = b.get(HK.STEP_ID)
    except (AttributeError, TypeError):           # (a tool change Build makes for itself: no step of the user's)
        return ""
    return sid if isinstance(sid, str) else ""


def _new_windows(anim) -> dict:
    """{step id: (first, last frame)} of the switched-on steps of ``anim`` with their times now (not written)."""
    out = {}
    for b, t in zip(anim.blocks, step_times_of(anim)):
        sid = _step_id(b)
        if not sid or not b.enabled:
            continue
        f0, f1 = frame_of(anim, t.start), frame_of(anim, t.start + t.duration)
        out[sid] = (f0, max(f1, f0 + 1))
    return out


def _lay_hand(scene, anim, jkeys: dict, jstate: dict, jwin: dict, jsid: dict, warnings: list) -> float:
    """Build's part (task 0527): the hand keys of ``anim`` on top of the steps' keys in ``jkeys`` (a key that a
    re-timed step carries along goes with it, and it is said), the windows of this Build kept for the next one.
    Returns the frame of the last hand key (0 when none)."""
    ids = _joint_ids(scene, make=True)
    by_id = {uid: j for uid, j in ids.values()}
    uid_of = {j.name: uid for uid, j in ids.values()}
    wins = _json_of(scene, HK.STEP_WINDOWS)
    old_wins = wins.get(anim.name) or {}
    now = {}
    for name, w in jwin.items():
        uid = uid_of.get(name)
        sids = jsid.get(name) or []
        if uid and len(sids) == len(w):
            now[uid] = [[sid, int(a), int(b)] for sid, (a, b) in zip(sids, w)]
    store = hand_store(scene)
    mine = store.get(anim.name) or {}
    last = 0.0
    moved, gone, idle = [], [], []
    for uid, e in list(mine.items()):
        j = _hand_joint(scene, uid, e, by_id)
        if j is None:
            gone.append(e.get("name") or "?")
            del mine[uid]
            continue
        new_uid = uid_of.get(j.name, uid)
        if new_uid != uid:                         # a joint made again: its keys go by its new id
            mine.pop(uid)
            mine[new_uid] = e
            old_wins[new_uid] = old_wins.pop(uid, None) or []
            uid = new_uid
        e["name"] = j.name
        if j.follows or j.name not in jstate:
            idle.append(j.name)
            continue
        frames = [f for f, _v in e["keys"]]
        new = {sid: tuple(w) for sid, w in zip(jsid.get(j.name) or [], jwin.get(j.name) or [])}
        to = HK.carry(frames, old_wins.get(uid) or [], new)
        if to is not None and any(abs(a - b) > 1e-6 for a, b in zip(frames, to)):
            pairs = [(a, b) for a, b in zip(frames, to) if abs(a - b) > 1e-6]
            moved.append(f"Moved your own key{'s' if len(pairs) > 1 else ''} of joint '{j.name}' with its step: frame "
                         + ", ".join(f"{a:g} → {b:g}" for a, b in pairs))
            e["keys"] = sorted([b, v] for b, (_f, v) in zip(to, e["keys"]))
        base = jkeys.get(j.name) or [(1, jstate[j.name], "CONSTANT", "AUTO")]
        jkeys[j.name] = HK.lay(base, e["keys"])
        last = max(last, max(f for f, _v in e["keys"]))
    if mine:
        store[anim.name] = mine
    else:
        store.pop(anim.name, None)
    _hand_write(scene, store)
    now[HK.SPANS] = {sid: [int(a), int(b)] for sid, (a, b) in _new_windows(anim).items()}   # task 0551d
    wins[anim.name] = now
    scene[HK.STEP_WINDOWS] = json.dumps(wins)
    warnings += moved
    if gone:
        warnings.append(f"Your own keys of joint {', '.join(repr(n) for n in sorted(set(gone)))} are let go: the "
                        "joint is not in the project any more")
    if idle:
        warnings.append(f"Your own keys of joint {', '.join(repr(n) for n in sorted(set(idle)))} are not used: it "
                        "follows another joint now (Moves by itself uses them again)")
    return last


def hand_moves(scene, anim) -> list[str]:
    """What the next Build of ``anim`` would do to its hand keys (task 0527: said before the Build): keys a re-timed
    step carries along, keys of a joint that is gone. [] when nothing moves. Task 0551d: a joint's window inside a step
    (a Back to CAD after a Take apart moves the joints only in its last part) is compared with where the same share of
    the step lies now – a step that kept its time moves no key."""
    mine = hand_store(scene).get(anim.name) or {}
    if not mine:
        return []
    old_wins = (_json_of(scene, HK.STEP_WINDOWS).get(anim.name) or {})
    by_id = {uid: j for uid, j in _joint_ids(scene).values()}
    new = _new_windows(anim)
    out = []
    for uid, e in sorted(mine.items(), key=lambda x: x[1].get("name", "")):
        j = _hand_joint(scene, uid, e, by_id)
        if j is None:
            out.append(f"joint '{e.get('name', '?')}': your keys are let go (the joint is not in the project any "
                       "more)")
            continue
        old = old_wins.get(uid) or []
        frames = [f for f, _v in e["keys"]]
        to = HK.carry(frames, old, HK.predict(old, old_wins.get(HK.SPANS), new))
        if to is None:
            continue
        pairs = [(a, b) for a, b in zip(frames, to) if abs(a - b) > 1e-6]
        if pairs:
            out.append(HK.moves_text(j.name, pairs))
    return out


def _one_print(frame: float, value: float, interp: int, easing: int) -> int:
    import numpy as np
    keys = {"n": 1, "co": np.array([frame, value], dtype=np.float32),
            "interpolation": np.array([interp], dtype=np.int32), "easing": np.array([easing], dtype=np.int32)}
    return int(_key_prints(keys)[0])


def set_hand_key(scene, j, delete: bool = False) -> tuple[bool, str]:
    """I (``delete`` False) or Alt+I on the joint ``j``'s value while an animation is built (task 0527): its own key at
    the playhead with the value the field shows now – into the store, and into the built curve exactly as the next
    Build lays it (so the key plays at once and is not taken for a change in the Graph Editor). Returns (done, the
    message)."""
    import numpy as np
    s = scene.fresing
    name = s.anim_baked
    if not name:
        return False, f"'{j.name}': I keys the built animation – Build & play first (6 Animation)"
    if j.follows:
        return False, f"'{j.name}' follows '{j.follows}': key that joint instead"
    if j.motion is None:
        return False, f"'{j.name}' is broken: no key"
    frame = float(scene.frame_current)
    value = float(j.motion.get(joints.VALUE, 0.0))
    uid = joint_uid(scene, j, make=True)
    store = hand_store(scene)
    mine = store.setdefault(name, {})
    e = mine.get(uid) or next((mine.pop(k) for k, x in list(mine.items()) if x.get("name") == j.name), None) \
        or {"name": j.name, "keys": []}
    e["name"] = j.name
    path = f'["{joints.VALUE}"]'
    ckey = f"J:{uid}:{path}:0"
    ad = j.motion.animation_data
    act = ad.action if ad is not None else None
    cb = _bag(j.motion) if act is not None and act.get(TAG) else None
    fc = cb.fcurves.find(path, index=0) if cb is not None else None
    prints = _read_print(scene)
    try:
        per_key = json.loads(scene.get(KEY_PRINTS) or "{}")
    except (TypeError, ValueError):
        per_key = {}
    edited = fc is not None and ckey in prints and _print_of(_keys_of(fc)) != prints[ckey]
    was = list(_prints_read(per_key.get(ckey, "")).tolist()) if edited else []

    def drop_print(p):
        if p in was:
            was.remove(p)

    if delete:
        e["keys"], had = HK.drop(e["keys"], frame)
        if not had:
            return False, f"'{j.name}' has no key of yours at frame {frame:g}"
        mine[uid] = e
        _hand_write(scene, store)
        if fc is not None:
            pts = fc.keyframe_points
            co = np.zeros(len(pts) * 2, dtype=np.float32)
            pts.foreach_get("co", co)
            at = np.nonzero(np.abs(co[0::2] - frame) < 1e-4)[0]
            if len(at):
                k = pts[int(at[0])]
                drop_print(_one_print(k.co[0], k.co[1], _INTERP[k.interpolation], _EASING_I[k.easing]))
                pts.remove(k, fast=True)
                pts.handles_recalc()
    else:
        e["keys"] = HK.put(e["keys"], frame, value)
        mine[uid] = e
        _hand_write(scene, store)
        if fc is None:                             # no step moves it: the curve as Build will make it
            base = next((v.value for v in s.anim_restore_pose.joints if v.joint == j.name), value)
            cb = cb or _channelbag(j.motion, "OBJECT")
            _write(cb, path, 0, HK.lay([(1, base, "CONSTANT", "AUTO")], e["keys"]))
            fc = cb.fcurves.find(path, index=0)
            edited = False
        else:
            pts = fc.keyframe_points
            co = np.zeros(len(pts) * 2, dtype=np.float32)
            pts.foreach_get("co", co)
            fr = co[0::2]
            at = np.nonzero(np.abs(fr - frame) < 1e-4)[0]
            if len(at):
                k = pts[int(at[0])]
                drop_print(_one_print(k.co[0], k.co[1], _INTERP[k.interpolation], _EASING_I[k.easing]))
                k.co = (frame, value)
            else:
                k = pts.insert(frame, value, options={"FAST"})
            k.interpolation = HK.SMOOTH
            k.easing = "AUTO"
            k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
            before = np.nonzero(fr < frame - 1e-4)[0]
            if len(before):
                p = pts[int(before[-1])]
                if p.interpolation == HK.HOLD:
                    drop_print(_one_print(p.co[0], p.co[1], _INTERP[p.interpolation], _EASING_I[p.easing]))
                    p.interpolation = HK.SMOOTH
                    was.append(_one_print(p.co[0], p.co[1], _INTERP[p.interpolation], _EASING_I[p.easing]))
            was.append(_one_print(frame, value, _INTERP[HK.SMOOTH], _EASING_I["AUTO"]))
            pts.sort()
            pts.handles_recalc()
    if fc is not None:
        keys = _keys_of(fc)
        if edited:                                 # changed in the Graph Editor too: only the steps' key prints move
            if keys["n"] <= KEY_PRINT_MAX:
                per_key[ckey] = _prints_text(np.array(sorted(was), dtype=np.uint32))
        else:                                      # as Build would have made it
            prints[ckey] = _print_of(keys)
            if keys["n"] <= KEY_PRINT_MAX:
                per_key[ckey] = _prints_text(_key_prints(keys))
            else:
                per_key.pop(ckey, None)
        scene[PRINT] = json.dumps(prints)
        scene[KEY_PRINTS] = json.dumps(per_key)
    _EDITED_NOW.clear()
    if not scene.get(STALE):
        scene[STALE] = True                        # hoses, cables, mechanisms and trail lines follow at Build & play
    j.motion.update_tag(refresh={"OBJECT"})
    scene.frame_set(scene.frame_current)
    if delete:
        return True, (f"'{j.name}': your key at frame {frame:g} is gone. Build & play makes the steps' keys there "
                      "again")
    shown = (units.show(value, "angle", mdec=1) if j.kind == "ROTATE"
             else units.show(value, "size", mdec=1))
    return True, (f"'{j.name}': your key at frame {frame:g} ({shown}). Build & play keeps it – and brings hoses, "
                  "cables and mechanisms along")


GRAPH_SHOWN = "fr_graph_shown"     # on a joint's motion helper shown for the Graph Editor (0380 row 17): hidden again


def graph_targets(scene, selected) -> list:
    """The motion helpers whose keys the Graph Editor should show (0380 row 17): the joints that move the selected
    parts (a part, or anything under one), else every joint the Build keyed. Built keys sit on these hidden helpers."""
    built = [j for j in scene.fresing.joints if j.motion is not None and j.motion.get(TAG)]
    mine = []
    for ob in selected or ():
        x = ob
        while x is not None:
            j = joints.joint_for_empty(scene, x) or joints.joint_of_object(scene, x)
            if j is not None and j in built and j.motion not in mine:
                mine.append(j.motion)
                break
            x = x.parent
    return mine or [j.motion for j in built]


def graph_cameras(scene) -> list:
    """The cameras Build keyed (task 0422, 0455 row 14: an animation that only moves the camera)."""
    got = built_objects(scene)                     # (task 0498: the Build's record when it is sure)
    obs = got[0] if got is not None else scene.objects
    return [ob for ob in obs if ob.type == "CAMERA" and ob.get(TAG) and ob.animation_data is not None
            and ob.animation_data.action is not None and ob.animation_data.action.get(TAG)]


def show_for_graph(scene, motions) -> None:
    """Show and select ``motions`` (Blender selects no hidden object): hidden again when the Build comes off
    (``clear_keys``). A helper the app keeps disabled in the view (task 0381a) is shown for the while too."""
    vl = bpy.context.view_layer
    for ob in scene.objects:
        if ob.select_get(view_layer=vl):
            ob.select_set(False, view_layer=vl)
    for ob in motions:
        if ob.hide_viewport:
            ob.hide_viewport = False
            ob[GRAPH_SHOWN] = 2
        if ob.hide_get(view_layer=vl):
            ob.hide_set(False, view_layer=vl)
            ob[GRAPH_SHOWN] = ob.get(GRAPH_SHOWN) or 1
        ob.select_set(True, view_layer=vl)
    if motions:
        vl.objects.active = motions[0]
    try:
        had = json.loads(scene.get(GRAPH_LIST) or "[]")
    except (TypeError, ValueError):
        had = []
    scene[GRAPH_LIST] = json.dumps(sorted(set(had) | {ob.name for ob in motions if ob.get(GRAPH_SHOWN)}))


def _hide_graph_helpers(scene, every: bool = True) -> None:
    """The helpers ``show_for_graph`` showed are hidden again: those it listed on the scene, or (``every``: no sure
    record of the Build) every object that carries its mark."""
    try:
        listed = json.loads(scene.get(GRAPH_LIST) or "[]")
    except (TypeError, ValueError):
        listed, every = [], True
    if GRAPH_LIST in scene:
        del scene[GRAPH_LIST]
    obs = scene.objects if every else _named(scene, listed).values()
    for ob in obs:
        how = ob.get(GRAPH_SHOWN)
        if how:
            del ob[GRAPH_SHOWN]
            if how == 2:
                ob.hide_viewport = True
            try:
                ob.hide_set(True)
            except RuntimeError:
                pass


_INTERP = {e.identifier: e.value for e in bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items}
_EASING_I = {e.identifier: e.value for e in bpy.types.Keyframe.bl_rna.properties["easing"].enum_items}
_FREE = bpy.types.Keyframe.bl_rna.properties["handle_left_type"].enum_items["FREE"].value
_AUTO_CLAMPED = bpy.types.Keyframe.bl_rna.properties["handle_left_type"].enum_items["AUTO_CLAMPED"].value


def _write(cb, path: str, index: int, keys) -> None:
    """keys: list of (frame, value, interpolation, easing)."""
    fc = cb.fcurves.find(path, index=index)
    if fc is not None:
        cb.fcurves.remove(fc)
    fc = cb.fcurves.new(path, index=index)
    pts = fc.keyframe_points
    pts.add(len(keys))
    co = [c for k in keys for c in (float(k[0]), float(k[1]))]
    pts.foreach_set("co", co)
    # task 0103: everything in one go (a long G-code program has hundreds of thousands of keys); free handles where
    # they are given (a G-code move speeding up / slowing down), else automatic (worked out by handles_recalc)
    pts.foreach_set("interpolation", [_INTERP.get(k[2], 1) for k in keys])
    types = [_FREE if len(k) > 4 and k[4] else _AUTO_CLAMPED for k in keys]
    pts.foreach_set("handle_left_type", types)
    pts.foreach_set("handle_right_type", types)
    if _FREE in types:
        hl, hr = list(co), list(co)
        for n, k in enumerate(keys):
            if len(k) > 4 and k[4]:
                (hl[2 * n], hl[2 * n + 1]), (hr[2 * n], hr[2 * n + 1]) = k[4]
        pts.foreach_set("handle_left", hl)
        pts.foreach_set("handle_right", hr)
    for n, k in enumerate(keys):
        if k[2] not in ("CONSTANT", "LINEAR", "BEZIER"):
            pts[n].easing = k[3]
    # not fc.update(): it merges keys less than 0.01 frame apart, and a G-code program played fast has moves that
    # short - a lift, a move over and the way down became one straight cut through the part (task 0029)
    pts.sort()
    pts.handles_recalc()


def _merge(keys: list, frame: int, value, interp: str, easing: str = "AUTO", handles=None) -> None:
    """Add a key; a key on the same frame is replaced. ``handles``: ((frame, value), (frame, value)) of its left and
    right Bezier handles (free handles, task 0103), else automatic."""
    k = (frame, value, interp, easing, handles) if handles else (frame, value, interp, easing)
    if keys and keys[-1][0] == frame:
        keys[-1] = k
    elif keys and keys[-1][0] > frame:
        keys[:] = [x for x in keys if x[0] < frame]
        keys.append(k)
    else:
        keys.append(k)


def has_keys(scene) -> bool:
    return bool(scene.fresing.anim_baked)


STALE = "fr_anim_stale"            # on the scene: a step of the built animation got another start, length or motion
#                                    since its Build (task 0422, 0456 row 4): "changed – Build & play"
TEST_OLD = "fr_test_old"           # on an animation: the id of its time test made before such a change (it goes)
_BAKING = [0]                      # Build itself sets the length of G-code and sequence steps: no change of the user's


def is_stale(scene) -> bool:
    return bool(scene.fresing.anim_baked) and bool(scene.get(STALE))


def anim_of_block(scene, b):
    for a in scene.fresing.animations:
        for x in a.blocks:
            if x == b:
                return a
    return None


_RESOLVING = [0]                   # task 0480b: resolve_times is writing the worked-out times (no second pass)


def _step_of(b):
    from ..core import step_times
    return step_times.Step(start=b.start, duration=b.duration, start_rule=b.start_rule, length_rule=b.length_rule,
                           enabled=b.enabled, instant=is_instant(b), own_length=b.kind in ("GCODE", "SEQUENCE"))


def step_times_of(anim) -> list:
    """Task 0480b: every step's worked-out start and length (``core.step_times.Times``), in the list's order."""
    from ..core import step_times
    return step_times.work_out([_step_of(b) for b in anim.blocks])


def follows_rules(b) -> tuple[bool, bool]:
    """(start set by a rule, length set by a rule) of a step: its typed fields show the numbers greyed."""
    from ..core import step_times
    return step_times.follows(_step_of(b))


def resolve_times(anim) -> bool:
    """Task 0480b: write every step's start and length worked out from its rules (Starts / Lasts) into its typed Start
    and Duration, top to bottom. Each write is a change like a typed one (``timing_changed``: the built animation is
    out of date, and the next Build carries the user's own keys along, task 0422). Returns True when a time changed."""
    if _RESOLVING[0]:
        return False
    changed = False
    _RESOLVING[0] += 1
    try:
        for b, t in zip(list(anim.blocks), step_times_of(anim)):
            by_start, by_length = follows_rules(b)
            if by_start and abs(b.start - t.start) > 1e-6:
                b.start = t.start
                changed = True
            if by_length and abs(b.duration - t.duration) > 1e-6:
                b.duration = t.duration
                changed = True
    finally:
        _RESOLVING[0] -= 1
    return changed


def time_problem(anim, b) -> str:
    """Task 0480b: why a step's rule could not be worked out ("" when it could), for the red line under its times."""
    for x, t in zip(anim.blocks, step_times_of(anim)):
        if x == b:
            return t.problem
    return ""


def timing_changed(scene, b) -> None:
    """A step's start, length or motion changed (the ``update`` of ``FRAnimBlock``'s timing, task 0422): a Build of
    its animation is out of date, and so is its time test. Task 0480b: the steps whose times follow by a rule follow
    at once (``resolve_times``)."""
    if scene is None:
        return
    a = anim_of_block(scene, b)
    if a is None:
        return
    if not _RESOLVING[0] and any(x.start_rule != "AT" or x.length_rule != "OWN" for x in a.blocks):
        resolve_times(a)
    if _BAKING[0]:
        return
    if b.kind == "SCREEN":
        from . import screen_step
        screen_step.changed(scene, b)              # prep 0579d: its screen follows at once
    from . import queue
    test = queue.last_time_test(scene, a.name)
    if test is not None and test.status == "DONE" and a.get(TEST_OLD) != test.job_id:
        a[TEST_OLD] = test.job_id
    if scene.fresing.anim_baked == a.name and not scene.get(STALE):
        scene[STALE] = True


def clear_keys(scene, restore: bool = True, forget: bool = False, update: bool = True) -> None:
    """Remove every key made by 'Build animation' and put the model back as it was. Keys changed and curves added by
    hand are kept for the next Build of the same animation (0380 row 2); ``forget`` (Stop animation) lets them go.
    Task 0498: only the objects in the Build's record are looked at and put back (see ``BUILT``); ``update`` False
    (Build: it updates the scene itself a moment later) leaves the scene update to the caller."""
    s = scene.fresing
    was_baked = bool(s.anim_baked)
    rec = _record(scene)
    got = built_objects(scene, rec) if rec else None
    if got is not None and rec.get("n") != object_count(scene):
        got = None                                 # objects came or went since the Build: look at every object
    if was_baked:
        try:
            if forget:
                _hand_from_curves(scene, s.anim_baked)   # task 0551d (0550 row 25): a hand key's new value stays
                forget_edits(scene, s.anim_baked)
            else:
                _stash(scene)
        except Exception:  # noqa: BLE001 - keeping an edit must never stop the Build coming off
            import traceback
            traceback.print_exc()
    from . import sequence
    sequence.end_preview(scene)                    # an Assembly sequence preview ends too (task 0121)
    if got is not None:
        tagged, cams = got
    elif rec or was_baked or not scene.get(CLEAN):
        tagged, cams = list(scene.objects), None   # (no sure record: every object, as before task 0498)
    else:
        tagged, cams = [], []                      # nothing of this scene carries a Build's tag
    CLEAR_STATS.update(looked=len(tagged), record=got is not None, light=bool(rec.get("light")))
    for ob in tagged:
        if ob.get(TAG):
            _drop_action(ob)
            del ob[TAG]
            if ob.get("fr_anim_hide"):
                if ob.hide_viewport:
                    ob.hide_viewport = False
                del ob["fr_anim_hide"]
        if cams is None and ob.type == "CAMERA" and ob.data is not None and ob.data.get(TAG):
            _drop_action(ob.data)
            del ob.data[TAG]
    for c in cams or ():
        if c.get(TAG):
            _drop_action(c)
            del c[TAG]
    _hide_graph_helpers(scene, every=got is None)  # the joints' helpers shown for the Graph Editor (row 17)
    orphans = [a for a in bpy.data.actions if a.get(TAG) and a.users == 0]
    if orphans:
        bpy.data.batch_remove(orphans)          # one by one is slow with thousands of actions
    s.anim_baked = ""
    for k in (BUILT,):
        if k in scene:
            del scene[k]
    if rec or was_baked:
        scene[CLEAN] = 1                           # (only after a Build: a scene never built gets no new key)
    _NAMED.pop(scene.name, None)
    if PRINT in scene:
        del scene[PRINT]
    if KEPT in scene:
        del scene[KEPT]
    if KEY_PRINTS in scene:
        del scene[KEY_PRINTS]
    for k in (WINDOWS, STALE):
        if k in scene:
            del scene[k]
    if JUMPS in scene:
        del scene[JUMPS]
    if was_baked:
        for m in [m for m in scene.timeline_markers if m.name.startswith("▸ ")]:
            scene.timeline_markers.remove(m)
    if restore and was_baked and s.anim_restore_saved:
        s.anim_restore_saved = False
        # values first, straight into the joints (no cad_pose here: it calls clear_keys)
        if rec.get("light"):                       # task 0498: only what the Build keyed is put back
            values = {v.joint: v.value for v in s.anim_restore_pose.joints}
            for j in s.joints:
                if j.name in values:
                    joints.set_value(j, values[j.name], use_limits=False)
            _put_back(scene, rec)
        else:
            values, deltas = states.pose_targets(scene, s.anim_restore_pose)
            for j in s.joints:
                if j.name in values:
                    joints.set_value(j, values[j.name], use_limits=False)
            joints.apply_free_moves(scene, deltas, reset_others=True)
            states.apply_visibility_data(scene, s.anim_restore_visibility)
        cam = bpy.data.objects.get(s.anim_restore_camera)
        if cam is not None:
            scene.camera = cam
    from . import fade, gcode, trails
    if got is not None:                            # faded parts look as without the animation (task 0073)
        faded = set(rec.get("fade", ()))
        fade.after_clear(scene, objs=[o for o in tagged if o.name in faded])
    else:
        fade.after_clear(scene)
    trails.after_clear(scene)
    gcode.after_clear(scene)                       # tool copies shown at tool changes (task 0026)
    from . import flex
    flex.after_clear(scene)                        # hoses and drag chains follow the parts live again (task 0058)
    from . import paths
    paths.after_clear(scene)                       # cables follow their sheaves live again (task 0078)
    from . import weather
    weather.after_clear(scene)                     # the weather of the panel again (task 0109)
    from . import people
    people.after_clear(scene)                      # people and items back where they stand (task 0157)
    from . import tc_person
    tc_person.after_clear(scene)                   # the operator back where it stood (task 0156)
    from . import vessel_work
    vessel_work.after_clear(scene)                 # what the vessel does: the panel's setting again (task 0154)
    if was_baked:
        from . import screen_step
        screen_step.after_clear(scene)             # prep 0579d: every screen back to its start alone
    if was_baked:
        from . import linkages
        linkages.refresh_all(scene, force=True)    # the links kept the place of the last frame shown
    if restore and was_baked and update:
        try:
            bpy.context.view_layer.update()
        except Exception:
            pass


def _put_back(scene, rec: dict) -> None:
    """The places and visibility the Build's keyed parts had before it (a light record, task 0498)."""
    bases, vis = rec.get("bases") or {}, rec.get("vis") or {}
    named = _named(scene, set(bases) | set(vis)) if bases or vis else {}
    uids = rec.get("uids") or {}
    gone = [n for n in set(bases) | set(vis) if n not in named and n in uids]
    if gone:                                       # a keyed part renamed while built: found by its part id
        by_uid = states.by_uid(scene)
        for n in gone:
            ob = by_uid.get(uids[n])
            if ob is not None:
                named[n] = ob
    for name, m in bases.items():
        ob = named.get(name)
        if ob is not None and len(m) == 16:
            mat = Matrix([m[0:4], m[4:8], m[8:12], m[12:16]])
            if not joints._same(ob.matrix_basis, mat):
                ob.matrix_basis = mat
    for name, hidden in vis.items():
        ob = named.get(name)
        if ob is not None:
            logic.set_visible_flags(ob, bool(hidden))


def _drop_action(id_block) -> None:
    ad = id_block.animation_data
    if ad is not None:
        ad.action = None                     # the action itself is removed in one batch afterwards
    own = id_block.get(USER_ACTION)
    if own is None:
        return
    slot = id_block.get(USER_SLOT) or ""
    del id_block[USER_ACTION]
    if USER_SLOT in id_block:
        del id_block[USER_SLOT]
    if not isinstance(own, bpy.types.Action):
        return
    ad = id_block.animation_data or id_block.animation_data_create()
    ad.action = own                          # the keys of its own the Build had put aside
    for sl in own.slots:
        if sl.identifier == slot:
            ad.action_slot = sl
            break


# ---------------------------------------------------------------------------
# camera state
# ---------------------------------------------------------------------------


class CamState:
    def __init__(self, matrix: Matrix, lens: float, ortho_scale: float, focus: float, cam_type: str):
        self.matrix = matrix.copy()
        self.lens = lens
        self.ortho_scale = ortho_scale
        self.focus = focus
        self.type = cam_type

    @classmethod
    def of(cls, ob) -> CamState:
        d = ob.data
        return cls(ob.matrix_world, d.lens, d.ortho_scale, d.dof.focus_distance, d.type)

    def blend(self, other: CamState, p: float) -> CamState:
        la, ra, _ = self.matrix.decompose()
        lb, rb, _ = other.matrix.decompose()
        loc = la.lerp(lb, p)
        rot = ra.slerp(rb, p)
        m = Matrix.Translation(loc) @ rot.to_matrix().to_4x4()
        # lens: interpolate the field of view, which looks like a natural zoom
        fa, fb = math.atan(18.0 / self.lens), math.atan(18.0 / other.lens)
        lens = 18.0 / math.tan(fa + (fb - fa) * p)
        t = self.type if p < 1.0 else other.type
        return CamState(m, lens, self.ortho_scale + (other.ortho_scale - self.ortho_scale) * p,
                        self.focus + (other.focus - self.focus) * p, t)

    def orbited(self, centre: Vector, angle: float) -> CamState:
        rot = Matrix.Translation(centre) @ Matrix.Rotation(angle, 4, "Z") @ Matrix.Translation(-centre)
        out = CamState(rot @ self.matrix, self.lens, self.ortho_scale, self.focus, self.type)
        return out


def _camera_track(anim, segs, start: CamState, centre: Vector, f_end: int, ctx=None,
                  warnings: list | None = None) -> list[CamState]:
    """Camera state for every frame 1..f_end. ``ctx`` (camera_path.Context) is needed by the steps that ride along,
    fly a path or keep a part in the middle (task 0087); without it they are left out."""
    plan = []                     # (f0, f1, state at a frame of the step, end state)
    cur = start
    for b in segs:
        f0, f1 = frame_of(anim, b.start), frame_of(anim, b.start + b.duration)
        if b.camera_mode in ("RIDE", "PATH", "AIM"):
            if ctx is None:
                continue
            from . import camera_path
            got = camera_path.plan(ctx, anim, b, cur, f0, f1, warnings if warnings is not None else [])
            if got is None:
                continue
            at, end = got
            plan.append((f0, max(f1, f0), at, end))
            cur = end
            continue
        if b.camera_mode == "ORBIT":
            end = cur.orbited(centre, b.orbit_angle)
        elif b.camera is not None and b.camera.type == "CAMERA":
            end = CamState.of(b.camera)
        else:
            continue
        if b.camera_mode == "CUT":
            f1 = f0
        f1 = max(f1, f0)

        def at(f, a=cur, b_end=end, f0=f0, f1=f1, mode=b.camera_mode, angle=b.orbit_angle, easing=b.easing):
            p = ease(easing, (f - f0) / max(1, f1 - f0))
            return a.orbited(centre, angle * p) if mode == "ORBIT" else a.blend(b_end, p)
        plan.append((f0, f1, at, end))
        cur = end
    out = []
    for f in range(1, f_end + 1):
        st = start
        for f0, f1, at, b_end in plan:
            if f < f0:
                break
            if f >= f1:
                st = b_end
                continue
            st = at(f)
        out.append(st)
    return out


def _cameras_of(scene, anim) -> list:
    """The start camera and every camera a Move to / Cut step goes to."""
    out = [scene.camera] if scene.camera is not None and scene.camera.type == "CAMERA" else []
    for b in anim.blocks:
        cam = b.ride_camera if b.camera_mode == "RIDE" else b.camera if b.camera_mode in ("CUT", "MOVE") else None
        if b.enabled and b.kind == "CAMERA" and cam is not None and cam.type == "CAMERA" and cam not in out:
            out.append(cam)
    return out


def _fresh_blur(scene, anim) -> None:
    """The sharp distance of every camera of the animation, worked out again now that the start scene's pose is on:
    the copy stored on the camera was made where its sharp-spot part was then (bug hunt row 10)."""
    from . import cameras
    for cam in _cameras_of(scene, anim):
        if not cam.get("fr_anim_camera"):
            cameras.update_blur(cam, scene)


def _one_marker(start_cam, cam_blocks):
    """The sharp-spot marker every camera of the move shares, or None (no spot, or cameras with different ones)."""
    from . import cameras
    cams = [start_cam] + [b.camera for b in cam_blocks if b.camera_mode in ("CUT", "MOVE") and b.camera is not None
                          and b.camera.type == "CAMERA"]
    cams += [b.ride_camera for b in cam_blocks if b.camera_mode == "RIDE" and b.ride_camera is not None
             and b.ride_camera.type == "CAMERA"]
    markers = {cameras.focus_marker(c) for c in cams}
    return markers.pop() if len(markers) == 1 else None


def _anim_camera(scene, like) -> bpy.types.Object:
    from . import cameras
    ob = next((o for o in bpy.data.objects if o.get("fr_anim_camera")), None)
    if ob is None:
        data = bpy.data.cameras.new(ANIM_CAMERA)
        ob = bpy.data.objects.new(ANIM_CAMERA, data)
        ob["fr_anim_camera"] = True
        cameras.collection(scene).objects.link(ob)
    elif ob.name not in scene.objects:
        cameras.collection(scene).objects.link(ob)
    d, src = ob.data, like.data
    d.type = src.type
    d.display_size = src.display_size
    d.sensor_width, d.sensor_height, d.sensor_fit = src.sensor_width, src.sensor_height, src.sensor_fit
    d.clip_start, d.clip_end = src.clip_start, src.clip_end
    d.dof.use_dof = src.dof.use_dof
    d.dof.aperture_fstop = src.dof.aperture_fstop
    ob.rotation_mode = "QUATERNION"
    return ob


# ---------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------


def _model_centre(scene) -> Vector:
    """The middle of the model a camera step orbits or looks at. Task 0551d (0552 F3): the scene's kept bounds when
    they are up to date (every joint change, pose, hide and import marks them out of date) – a whole-model pass over
    every part's box only when they are not (6.3 s of a 17.7 s Build at 100k parts)."""
    mn, mx = logic.cached_bounds(scene)
    return Vector(((mn + mx) / 2).tolist())


def _block_values(j, b) -> tuple[float, float]:
    if j.kind == "ROTATE":
        return b.from_angle, b.to_angle
    return b.from_dist, b.to_dist


def _weather_note(shot: str, before: str, after: str) -> str:
    """A Build warning when the start scene switched the panel's weather off (bug hunt 0118 row 16): Build puts the
    start scene's weather back by design, but silently it looked as if the weather was lost. A start scene with
    weather of its own (the tour's "Clear day") is meant, and gets no warning."""
    import json
    if before == after:
        return ""
    b, a = json.loads(before).get("weather", {}), json.loads(after).get("weather", {})
    if b.get("enabled") and not a.get("enabled"):
        return (f"The start scene '{shot}' has no weather, so Build switched the weather off. To keep it: set the "
                f"weather, then save the scene '{shot}' again")
    return ""                     # a start scene with weather of its own: that weather is the scene's point


def bake(scene, anim) -> dict:
    """Turn the blocks of ``anim`` into keyframes. Returns {'frames', 'seconds', 'warnings'}."""
    _BAKING[0] += 1
    _NOTED.append({"obs": set(), "cams": set()})
    from . import clamps
    try:
        info = _bake(scene, anim)
        clamps.after_bake(scene, anim, info)     # task 0558: a value cut by its joint's limit, said in words
        return info
    finally:
        clamps.drop_pending()
        _BAKING[0] -= 1
        noted = _NOTED.pop()
        if (noted["obs"] or noted["cams"]) and BUILT not in scene:
            if CLEAN in scene:                     # (a Build that failed half way: the next clear looks everywhere)
                del scene[CLEAN]


class _Lazy(dict):
    """A dict filled by ``fill()`` the first time it is read (task 0498): a Build of joint steps never needs the
    whole model's free moves or part ids. Entries set before that stay (``setdefault``)."""

    def __init__(self, fill):
        super().__init__()
        self._fill_fn, self._done = fill, False

    def _f(self):
        if not self._done:
            self._done = True
            for k, v in self._fill_fn().items():
                dict.setdefault(self, k, v)

    def get(self, k, d=None):
        self._f()
        return dict.get(self, k, d)

    def __getitem__(self, k):
        self._f()
        return dict.__getitem__(self, k)

    def __contains__(self, k):
        self._f()
        return dict.__contains__(self, k)

    def __iter__(self):
        self._f()
        return dict.__iter__(self)

    def __len__(self):
        self._f()
        return dict.__len__(self)

    def keys(self):
        self._f()
        return dict.keys(self)

    def values(self):
        self._f()
        return dict.values(self)

    def items(self):
        self._f()
        return dict.items(self)

    def copy(self):
        self._f()
        return dict(dict.items(self))

    def setdefault(self, k, d=None):
        self._f()
        return dict.setdefault(self, k, d)

    def pop(self, k, *d):
        self._f()
        return dict.pop(self, k, *d)


class _LazyTree:
    """``logic.cached_tree`` made the first time a step asks (task 0498)."""

    def __init__(self, scene):
        self._scene, self._t = scene, None

    def __getattr__(self, name):
        if self._t is None:
            self._t = logic.cached_tree(self._scene)
        return getattr(self._t, name)


def _whole_start(scene, anim) -> bool:
    """Does the animation's start scene set a pose or visibility for the whole model (then Build saves and puts back
    every part's place and visibility, as before task 0498)?"""
    shot = scene.fresing.shots.get(anim.start_shot) if anim.start_shot else None
    return shot is not None and bool(shot.pose or shot.visibility)


def _joints_only(scene, anim, light: bool) -> bool:
    """Does this Build read nothing but joint values (task 0551d, 0552 F3)? A light Build without a start scene whose
    switched-on steps all move a joint, in a project with no mechanism, cable, hose, drum or trail (each of those reads
    places while it is built). Then nothing is read from the scene's evaluated places before the keys are written:
    the update after the old keys came off (Build again) moves to the end – on a big model each such update is a whole
    relations rebuild (~2 s at 25k parts, ~4 s at 100k), done there once instead of twice. The update at the end still
    runs the scene's update handlers with the new keys (the clash check's "no longer fits", ``clash._on_depsgraph``)."""
    if not light or anim.start_shot:
        return False
    if any(b.kind != "JOINT" for b in anim.blocks if b.enabled):
        return False
    s = scene.fresing
    return not any(len(c) for c in (s.mechanisms, s.cables, s.spools, s.flex, s.trails, s.tracks))


def _capture_joints(scene, pose) -> None:
    """The joints' values into ``pose`` (no free moves): what a light Build saves to put back (task 0498)."""
    pose.joints.clear()
    pose.places.clear()
    for j in scene.fresing.joints:
        if j.follows:
            continue
        v = pose.joints.add()
        v.joint = j.name
        v.value = joints.get_value(j)


def _bake(scene, anim) -> dict:
    s = scene.fresing
    from . import people
    people.keep_moved(scene)             # a built person moved by hand keeps the move (0455 row 12, task 0362)
    # Build reads everything at the animation's first frame, whatever frame is shown (task 0138): let go and the
    # clock (vessel motion, a seabed that sails) follow the frame even after Clear keys. Build ends there anyway.
    if scene.frame_current != 1 or scene.frame_subframe:
        scene.frame_set(1)
    from . import people, sequence
    sequence.end_preview(scene)          # parts an Assembly sequence preview moved go back first (task 0100)
    people.end_preview(scene)            # people a preview moved go back too (task 0157)
    from . import xviews
    xviews.reset(scene)                  # task 0480f: a view shown in the window is no free move – a step or the start
    #                                      scene plays it (0480c open point 4)
    was = s.anim_baked
    clear_keys(scene, update=False)      # keeps the keys changed by hand per animation (0328 row 2, 0380 rows 2 + 3)
    if CLEAN in scene:                   # (the scene is updated below, after the start scene)
        del scene[CLEAN]                 # this Build tags objects again
    warnings: list[str] = []
    if was and was != anim.name and kept_edits(scene, was, hand=False):
        warnings.append(f"Your own change to the keys of '{was}' is kept for its next Build")
    from . import tc_person
    tc_person.begin(scene)               # the operator's tool changes are collected while the steps are built (0156)

    # remember the static state so 'Clear keys' can put it back (task 0498: a light Build saves the joints here and
    # the places and visibility of the parts it keys when it writes their keys, ``_write_record``)
    light = not _whole_start(scene, anim)
    if light:
        _capture_joints(scene, s.anim_restore_pose)
        s.anim_restore_visibility.hidden.clear()
    else:
        states.capture_pose(scene, s.anim_restore_pose)
        states.capture_visibility(scene, s.anim_restore_visibility)
    s.anim_restore_camera = scene.camera.name if scene.camera else ""
    s.anim_restore_saved = True

    if anim.start_shot:
        before = states.settings_json(s, ("weather",))
        # never silently (task 0160): what the owner set since the last Build or scene switch and the start scene
        # puts back is named in the warnings
        changes = states.set_since_seen(scene, states.start_scene_changes(scene, anim.start_shot))
        warnings += states.apply_shot(scene, anim.start_shot, output=False)    # Quality / Size stay (0380 row 7)
        note = _weather_note(anim.start_shot, before, states.settings_json(s, ("weather",)))
        if note:
            warnings.append(note)
            changes = [c for c in changes if c[0] != "weather.enabled"]
        if changes:
            warnings.append(states.start_scene_note(anim.start_shot, changes))
    states.remember_seen(scene)
    late = _joints_only(scene, anim, light)  # task 0551d: a Build of joint steps only reads no place – its one
    if not late:                             # update comes once its keys are written (Build again: one relations
        bpy.context.view_layer.update()      # rebuild, not two)
    _fresh_blur(scene, anim)

    from . import gcode
    resolve_times(anim)                                  # task 0480b: the steps' times from their rules …
    atc_blocks = gcode.prepare(scene, anim, warnings)    # G-code steps: their length from the program
    sequence.prepare(scene, anim)                        # Assembly sequence steps: their length from the parts
    resolve_times(anim)                                  # … again, now that programs and sequences have a length
    sequence.tidy_trails(scene)
    fps = fps_of(anim)
    scene.render.fps = fps
    scene.render.fps_base = 1.0
    seconds = length_seconds(anim)
    f_end = frame_of(anim, seconds)
    scene.frame_start = 1
    scene.frame_end = f_end

    # joints that follow another one get their place from it (drivers): no keys, no state of their own
    jstate = {j.name: joints.get_value(j) for j in s.joints if not j.follows}
    ostate = _Lazy(lambda: joints.free_moves(scene))     # (task 0498: read only when a step needs the free moves)
    jkeys: dict[str, list] = {}
    okeys: dict[str, list] = {}
    vkeys: dict[str, list] = {}
    fkeys: dict[str, list] = {}          # fade (task 0073): name -> [(frame, fade, interp, easing)]
    fxray: dict[str, tuple] = {}         # name -> (X-ray on, colour, strength)
    tree = _LazyTree(scene)
    uids = _Lazy(lambda: states.by_uid(scene))
    ident = Matrix.Identity(4)

    busy_until: dict[str, int] = {}
    jwin: dict[str, list] = {}           # task 0422: joint -> [(first, last frame)] of the steps that move it
    jsid: dict[str, list] = {}           # task 0527: joint -> the step id of each of those windows
    cur_step = [""]                      # (the step the loop below is at)
    seq_home: dict = {}                  # Assembly sequence: per part a stack of its places before Take apart steps
    jumps: dict = {}                     # frame -> parts a step puts elsewhere at once (task 0132): JUMPS, clash check

    def joint_move(j, v_from, v_to, f0, f1, easing):
        if busy_until.get(j.name, 0) > f0:
            warnings.append(f"Two steps move '{j.name}' at the same time; the later one takes over")
        busy_until[j.name] = max(f1, f0 + 1)
        jwin.setdefault(j.name, []).append((f0, max(f1, f0 + 1)))
        jsid.setdefault(j.name, []).append(cur_step[0])
        keys = jkeys.setdefault(j.name, [(1, jstate[j.name], "CONSTANT", "AUTO")])
        interp, ez = EASING.get(easing, EASING["SMOOTH"])
        _merge(keys, f0, v_from, interp, ez)
        _merge(keys, max(f1, f0 + 1), v_to, "CONSTANT")
        jstate[j.name] = v_to

    def object_move(name, d_from, d_to, f0, f1, easing):
        keys = okeys.setdefault(name, [(1, ostate.get(name, ident), "CONSTANT", "AUTO")])
        interp, ez = EASING.get(easing, EASING["SMOOTH"])
        _merge(keys, f0, d_from, interp, ez)
        _merge(keys, max(f1, f0 + 1), d_to, "CONSTANT")
        ostate[name] = d_to

    def motor_run(j, b, f0, f1):
        """Keys for a Run motor step: one per frame while the speed changes, two for the even part."""
        if busy_until.get(j.name, 0) > f0:
            warnings.append(f"Two steps move '{j.name}' at the same time; the later one takes over")
        busy_until[j.name] = max(f1, f0 + 1)
        jwin.setdefault(j.name, []).append((f0, max(f1, f0 + 1)))
        jsid.setdefault(j.name, []).append(cur_step[0])
        keys = jkeys.setdefault(j.name, [(1, jstate[j.name], "CONSTANT", "AUTO")])
        v0 = jstate[j.name]
        speed, total = motor_speed(j, b), max(0.0, float(b.duration))
        up, down = motor_ramps(b)
        span = max(1, f1 - f0)
        fps = fps_of(anim)
        frames = {f0, f0 + span}
        if up > 0.0 or down > 0.0:
            n_up, n_down = int(math.ceil(up * fps)) + 1, int(math.ceil(down * fps)) + 1
            frames |= {f for f in range(f0, f0 + span + 1) if f - f0 <= n_up or f0 + span - f <= n_down}
        lo, hi = joints.limits(j)

        def value_at(f):
            t = (f - f0) / span * total             # the step ends exactly on its last frame
            return v0 + motor_distance(speed, total, up, down, t)

        stopped = any(not lo <= value_at(f) <= hi for f in frames)
        if stopped:                                 # a key on every frame: it really stops at the limit
            frames = set(range(f0, f0 + span + 1))
        rows = [(f, min(max(value_at(f), lo), hi)) for f in sorted(frames)]
        for f, v in rows[:-1]:
            _merge(keys, f, v, "LINEAR")
        _merge(keys, rows[-1][0], rows[-1][1], "CONSTANT")
        jstate[j.name] = rows[-1][1]
        if stopped:
            hint = " (tick 'Motor' on it in 4 Motion to let it turn without end)" if j.kind == "ROTATE" else ""
            warnings.append(f"'{block_label(b)}': '{j.name}' reaches its limit and stops there{hint}")

    def cylinder_move(b, f0, f1):
        """Keys for a Move cylinder step: the stroke eases from -> to, the arm's joint gets its value on
        every frame (exact: the joint's angle is not a straight line of the stroke)."""
        from . import cylinders
        c = cylinders.find(scene, b.cylinder) if b.cylinder else None
        if c is None:
            warnings.append(f"'{block_label(b)}': cylinder '{b.cylinder}' not found" if b.cylinder else
                            f"'{block_label(b)}': pick a cylinder")
            return
        j, reason = cylinders.arm_joint(scene, c)
        if j is None:
            warnings.append(f"'{block_label(b)}': {reason}")
            return
        try:
            d = cylinders.drive(scene, c, j)
        except RuntimeError as exc:
            warnings.append(f"'{block_label(b)}': {exc}")
            return
        if busy_until.get(j.name, 0) > f0:
            warnings.append(f"Two steps move '{j.name}' at the same time; the later one takes over")
        span = max(1, f1 - f0)
        busy_until[j.name] = max(busy_until.get(j.name, 0), f0 + span)
        jwin.setdefault(j.name, []).append((f0, f0 + span))
        jsid.setdefault(j.name, []).append(cur_step[0])
        closed, full = c.closed_length, c.full_stroke
        s0 = d.length_at(jstate[j.name]) - closed if b.use_from else b.from_stroke
        s1 = b.to_stroke
        if outside(s0, full) or outside(s1, full):
            warnings.append(f"'{block_label(b)}': the stroke goes beyond 0 … {units.show(full, 'size', mdec=0)}; it stops "
                            "at the end of the cylinder")
        s0, s1 = min(max(s0, 0.0), full), min(max(s1, 0.0), full)
        keys = jkeys.setdefault(j.name, [(1, jstate[j.name], "CONSTANT", "AUTO")])
        v = jstate[j.name]
        for f in range(f0, f0 + span + 1):
            stroke = s0 + (s1 - s0) * ease(b.easing, (f - f0) / span)
            v = joints.clamp(j, d.value_for(closed + stroke))
            _merge(keys, f, v, "LINEAR" if f < f0 + span else "CONSTANT")
        jstate[j.name] = v

    def mechanism_move(b, f0, f1):
        """Keys for a Lift height step: the platform's height eases from -> to, the drive joint gets its value
        on every frame (worked out by the mechanism's solver, walking along)."""
        from ..core import linkages as K
        from . import linkages
        m = linkages.find(scene, b.mechanism) if b.mechanism else None
        if m is None:
            warnings.append(f"'{block_label(b)}': mechanism '{b.mechanism}' not found" if b.mechanism else
                            f"'{block_label(b)}': pick a mechanism")
            return
        if not linkages.is_valid(m) or not linkages.has_height(m):
            warnings.append(f"'{block_label(b)}': '{m.name}' has no platform height (only scissor lifts do)"
                            if linkages.is_valid(m) else f"'{block_label(b)}': '{m.name}' is broken")
            return
        j = linkages.input_joint(scene, m)
        if j.follows:
            warnings.append(f"'{block_label(b)}': '{j.name}' follows another joint: move that one instead")
            return
        if busy_until.get(j.name, 0) > f0:
            warnings.append(f"Two steps move '{j.name}' at the same time; the later one takes over")
        span = max(1, f1 - f0)
        busy_until[j.name] = max(busy_until.get(j.name, 0), f0 + span)
        jwin.setdefault(j.name, []).append((f0, f0 + span))
        jsid.setdefault(j.name, []).append(cur_step[0])
        _lk, h, sign = linkages.linkage_of(m)
        lo, hi = sorted(sign * x for x in joints.limits(j))
        sol = linkages.solver(m).copy()
        try:
            sol.solve(sign * jstate[j.name])
        except K.Unreachable:
            pass
        h0 = h.of(sol.poses) if b.use_from else b.from_height
        keys = jkeys.setdefault(j.name, [(1, jstate[j.name], "CONSTANT", "AUTO")])
        short = ""
        v = sign * sol.value
        for f in range(f0, f0 + span + 1):
            target = h0 + (b.to_height - h0) * ease(b.easing, (f - f0) / span)
            try:
                v = sign * sol.value_for(h, target, lo, hi)
            except K.Unreachable as exc:
                short = short or str(exc)
                v = sign * sol.value
            _merge(keys, f, v, "LINEAR" if f < f0 + span else "CONSTANT")
        jstate[j.name] = v
        if short:
            warnings.append(f"'{block_label(b)}': the platform cannot reach "
                            f"{units.show(b.to_height, 'size', mdec=0)} ({short}); it stops at "
                            f"{units.show(h.of(sol.poses), 'size', mdec=0)}")

    def outside(stroke, full):
        return stroke < -1e-6 or stroke > full + 1e-6

    def free_joint(b):
        """The joint a JOINT or MOTOR step moves, or None (with a warning) when it cannot."""
        j = s.joints.get(b.joint)
        if j is None:
            warnings.append(f"'{block_label(b)}': joint '{b.joint}' not found" if b.joint else
                            f"'{block_label(b)}': pick a joint")
            return None
        if j.follows:
            top = joints.driver_of(scene, j)
            who = f"'{top.name}'" if top is not None else "the joint it follows"
            warnings.append(f"'{block_label(b)}': '{j.name}' follows another joint and moves with it: "
                            f"move {who} instead")
            return None
        return j

    def place_now(ob):
        """Where ``ob`` stands (its delta) when the step starts, without reading the whole model's free moves
        (task 0498 / 0480f: an Explode to view step reads only its own pieces)."""
        if dict.__contains__(ostate, ob.name):
            return dict.__getitem__(ostate, ob.name)
        if getattr(ostate, "_done", True) or ob.get(build.PROP_ROOT):
            return ident
        try:
            d = build.rest_basis(ob).inverted() @ ob.matrix_basis
        except ValueError:
            return ident
        return d if differs(d, ident) else ident

    def differs(a, z, eps=1e-9):
        return any(abs(a[r][c] - z[r][c]) > eps for r in range(4) for c in range(4))

    def xview_step(b, f0, f1):
        """Keys of an Explode to view step (task 0480f): each piece of the view from its place at From % to its place
        at To %, as Go to pose writes a move (``rest @ delta``); a piece the view does not move gets no key. A piece
        that stands elsewhere when the step starts goes to its From place at once (said to the clash check). A piece
        with its own part of the slider (task 0480i: a realistic take-apart's rounds, a row's From / To) moves only
        in the frames of that part. A screw or nut that turns out along its thread (task 0480j) gets a key every frame
        of its part – more where it turns fast (``unscrew.STEPS_PER_TURN`` per turn) – each at its eased place."""
        from ..core import xview_play
        from ..core import xviews as XV
        from . import xviews
        view = xviews.views(scene).get(b.xview) if b.xview else None
        if view is None:
            warnings.append(f"'{block_label(b)}': " + (xview_play.gone_words(b.xview) + "; this step moves nothing"
                                                       if b.xview else "pick an exploded view"))
            return
        t = time.perf_counter()
        a, z = xview_play.shares(b.xview_from, b.xview_to)
        by_uid = xviews.model(scene).by_uid
        interp, ez = EASING.get(b.easing, EASING["SMOOTH"])
        n = 0
        wins: dict = {}
        spins: dict = {}
        for uid, (off, _why) in xviews.plan_of(scene, view, wins, spins).items():
            ob = by_uid.get(uid)
            if ob is None or ob.get(build.PROP_ROOT) or not xview_play.moves(off):
                continue
            try:
                rinv = build.rest_basis(ob).inverted()
            except ValueError:
                continue
            w = wins.get(uid)
            sp = spins.get(uid)
            d0 = rinv @ xviews.placed(ob, off, XV.share_at(w, a), sp)
            d1 = rinv @ xviews.placed(ob, off, XV.share_at(w, z), sp)
            fa, fb = f0, max(f1, f0 + 1)
            if w is not None and abs(z - a) > 1e-9:         # its part of the slider: the frames of that part
                lo, hi = max(w[0], min(a, z)), min(w[1], max(a, z))
                if hi > lo:
                    ta, tb = sorted(((lo - a) / (z - a), (hi - a) / (z - a)))
                    fa = f0 + int(round(ta * (fb - f0)))
                    fb = max(fa + 1, f0 + int(round(tb * (fb - f0))))
            now = place_now(ob)
            keys = okeys.get(ob.name) or okeys.setdefault(ob.name, [(1, now, "CONSTANT", "AUTO")])
            if differs(now, d0, 1e-7):
                jumps.setdefault(f0, set()).add(ob.name)        # (a cut, not a motion: the clash check)
            if fa > f0:
                _merge(keys, f0, d0, "CONSTANT")
            if sp is not None:                              # task 0480j: it turns out – keyed along its turn
                from ..core import unscrew
                sa, sz = XV.share_at(w, a), XV.share_at(w, z)
                n = min(XVIEW_TURN_KEYS, max(fb - fa, int(math.ceil(sp[2].turns * unscrew.STEPS_PER_TURN))))
                for i in range(n):
                    e = ease(b.easing if b.easing in EASING else "SMOOTH", i / n)
                    d = rinv @ xviews.placed(ob, off, sa + (sz - sa) * e, sp)
                    _merge(keys, fa + (fb - fa) * i / n if i else fa, d, "LINEAR", "AUTO")
            else:
                _merge(keys, fa, d0, interp, ez)
            _merge(keys, fb, d1, "CONSTANT")
            ostate[ob.name] = d1
            n += 1
        XVIEW_STATS.update(pieces=n, seconds=time.perf_counter() - t)
        if not n:
            warnings.append(f"'{block_label(b)}': the view '{view.name}' moves no piece – press Explode in its "
                            "window")

    def fade_step(b, f0, f1):
        """Keys for a Fade step: the fade of every part of the subassembly (and its decals) eases from -> to; a
        part faded out fully is hidden from the last frame on, a part faded in shows from the first."""
        from . import fade
        ob = uids.get(b.target_uid)
        if ob is None:
            warnings.append(f"'{block_label(b)}': subassembly not found" if b.target_uid else
                            f"'{block_label(b)}': pick a subassembly")
            return
        v0, v1 = fade_ends(b)
        f1 = max(f1, f0 + 1)
        interp, ez = EASING.get(b.easing, EASING["SMOOTH"])
        xray = (bool(b.fade_xray), tuple(b.fade_color), float(b.fade_strength))
        gone = not b.fade_xray and max(v0, v1) >= 1.0 - 1e-9
        from . import tree_maps
        maps = tree_maps.Maps()                 # task 0431: one children map per Fade block, not one walk per part
        for t in [ob] + tree.descendants(ob):
            if t.get(build.PROP_EXCLUDED) or t.type != "MESH":
                continue
            for o in fade.prepare(t, maps):
                if o.name in fxray and fxray[o.name][0] != xray[0]:
                    warnings.append(f"'{block_label(b)}': '{o.get(build.PROP_NAME, o.name)}' fades to X-ray in one "
                                    "step and to nothing in another: the last one counts")
                fxray[o.name] = xray
                start = float(o.get(fade.FADE, 0.0)) if not o.get(fade.LOOK) else 0.0
                if b.kind == "FADE_IN":
                    start = v0                       # (before the step it is faded, or hidden)
                keys = fkeys.setdefault(o.name, [(1, start, "CONSTANT", "AUTO")])
                _merge(keys, f0, v0, interp, ez)
                _merge(keys, f1, v1, "CONSTANT")
            if not gone:
                if b.kind == "FADE_IN":
                    keys = vkeys.setdefault(t.name, [(1, bool(t.hide_render), "CONSTANT", "AUTO")])
                    _merge(keys, f0, False, "CONSTANT")
                continue
            if b.kind == "FADE_OUT":
                keys = vkeys.setdefault(t.name, [(1, bool(t.hide_render), "CONSTANT", "AUTO")])
                _merge(keys, f1, True, "CONSTANT")
            else:                                    # it was not there before: hidden until the fade starts
                keys = vkeys.setdefault(t.name, [(1, True, "CONSTANT", "AUTO")])
                _merge(keys, f0, False, "CONSTANT")

    cam_blocks = []
    wx_blocks = []                           # Weather & time steps (task 0109): keyed after the loop
    vw_blocks = []                           # Vessel at work steps (task 0154): keyed after the loop
    scr_blocks = []                          # Screen steps (prep 0579d): every screen's keys after the loop
    lead_pos: dict = {}                      # Lead motion steps (task 0309): each lead motion's slider along the way
    blocks = sorted((b for b in anim.blocks if b.enabled), key=lambda b: b.start)
    last_key = 0.0
    _step_ids(anim)                          # task 0527: each step its own id (hand keys move along with it)
    for b in sorted(blocks + atc_blocks, key=lambda b: b.start):
        f0, f1 = frame_of(anim, b.start), frame_of(anim, b.start + b.duration)
        cur_step[0] = _step_id(b)
        if b.kind == "JOINT":
            j = free_joint(b)
            if j is None:
                continue
            a, z = _block_values(j, b)
            v_from = jstate[j.name] if b.use_from else joints.clamp(j, a)
            joint_move(j, v_from, joints.clamp(j, z), f0, f1, b.easing)
        elif b.kind == "MOTOR":
            j = free_joint(b)
            if j is None or b.duration <= 0.0:          # (a run of 0 s does nothing)
                continue
            motor_run(j, b, f0, f1)
        elif b.kind == "CYLINDER":
            cylinder_move(b, f0, f1)
        elif b.kind == "LEAD":
            from . import lead_motions
            lead_motions.bake_step(scene, anim, b, f0, f1, jstate, jkeys, busy_until, warnings, _merge, lead_pos)
        elif b.kind == "MECHANISM":
            mechanism_move(b, f0, f1)
        elif b.kind == "GCODE":
            last_key = max(last_key, gcode.bake_step(scene, anim, b, f0, jstate, jkeys, vkeys, busy_until, warnings,
                                                     _merge))
        elif b.kind == "POSE":
            pose = s.poses.get(b.pose)
            if pose is None:
                warnings.append(f"'{block_label(b)}': pose '{b.pose}' not found")
                continue
            values, deltas = states.pose_targets(scene, pose)
            for j in s.joints:
                if j.follows:                       # (a pose saved before it followed another joint)
                    continue
                if j.name in values and abs(values[j.name] - jstate[j.name]) > 1e-9:
                    joint_move(j, jstate[j.name], joints.clamp(j, values[j.name]), f0, f1, b.easing)
            for name in (() if pose.joints_only else set(ostate) | set(deltas)):   # a crane's pose: joints only
                d_from, d_to = ostate.get(name, ident), deltas.get(name, ident)
                if any(abs(d_from[r][c] - d_to[r][c]) > 1e-9 for r in range(4) for c in range(4)):
                    object_move(name, d_from, d_to, f0, f1, b.easing)
        elif b.kind == "CAMERA":
            cam_blocks.append(b)
        elif b.kind in ("SHOW", "HIDE"):
            ob = uids.get(b.target_uid)
            if ob is None:
                warnings.append(f"'{block_label(b)}': subassembly not found")
                continue
            hidden = b.kind == "HIDE"
            for t in [ob] + tree.descendants(ob):
                if t.get(build.PROP_EXCLUDED):
                    continue
                keys = vkeys.setdefault(t.name, [(1, bool(t.hide_render), "CONSTANT", "AUTO")])
                _merge(keys, f0, hidden, "CONSTANT")
        elif b.kind in ("FADE_OUT", "FADE_IN"):
            fade_step(b, f0, f1)
        elif b.kind == "WEATHER":
            wx_blocks.append(b)
        elif b.kind == "VESSEL":
            vw_blocks.append(b)
        elif b.kind == "SCREEN":
            scr_blocks.append(b)                 # prep 0579d: keyed once, after the markers
        elif b.kind == "SEQUENCE":
            sequence.bake_step(scene, b, f0, sequence.Keys(anim, jstate, ostate, okeys, vkeys, fkeys, fxray,
                                                            seq_home, _merge, warnings, uids, tree, jumps))
        elif b.kind == "XVIEW":
            xview_step(b, f0, f1)
        elif b.kind == "CAD":
            got = cad_targets(scene, b, jstate, ostate, tree, uids)
            if got is None:
                warnings.append(f"'{block_label(b)}': pick a subassembly (or tick Whole model)" if not b.target_uid
                                else f"'{block_label(b)}': subassembly not found")
                continue
            values, objs = got
            scope = None if b.cad_whole else uids.get(b.target_uid)

            def inside(uid, scope=scope):
                ob = uids.get(uid)
                while ob is not None and scope is not None:
                    if ob == scope:
                        return True
                    ob = ob.parent
                return False
            apart = apart_before(anim, b, inside)
            if apart is not None:
                # the Take apart right before it, backwards (task 0132); joints and other parts after it
                in_seq = {o.name for o in sequence.movers(scene, sequence.target(scene, apart, uids), tree).parts}
                rest = any(abs(v - jstate[n]) > 1e-9 for n, v in values.items()) or any(
                    any(abs(d[r][c] - ident[r][c]) > 1e-9 for r in range(4) for c in range(4))
                    for n in objs for d in [sequence.home_top(seq_home, n, ostate.get(n, ident)) if n in in_seq
                                            else ostate.get(n, ident)])
                d_rev = b.duration * (REVERSE_SHARE if rest else 1.0)
                sequence.bake_step(scene, _Reversed(apart, b.start, d_rev), f0,
                                   sequence.Keys(anim, jstate, ostate, okeys, vkeys, fkeys, fxray, seq_home, _merge,
                                                 warnings, uids, tree, jumps))
                f0 = min(frame_of(anim, b.start + d_rev), f1)
            for name, v in values.items():
                if abs(v - jstate[name]) > 1e-9:
                    joint_move(s.joints[name], jstate[name], v, f0, f1, b.easing)
            for name in objs:
                d_from = ostate.get(name, ident)
                if any(abs(d_from[r][c] - ident[r][c]) > 1e-9 for r in range(4) for c in range(4)):
                    object_move(name, d_from, ident, f0, f1, b.easing)
                # a part an Assembly sequence took apart is home again: the Take aparts inside this step's scope
                # are undone; one round it, still open, now finds it at its CAD place (task 0162)
                stack = seq_home.get(name)
                if stack and scope is not None:
                    stack[:] = [(u, ident.copy()) for u, _d in stack if not inside(u)]
                if not stack:
                    seq_home.pop(name, None)

    if wx_blocks or s.weather.enabled:      # (task 0299: lightning flashes also without a Weather & time step)
        from . import weather
        warnings += weather.bake(scene, anim, wx_blocks, lambda t: frame_of(anim, t), ease, f_end)
    if vw_blocks or len(s.vessel_work.thrusters):
        from . import vessel_work            # task 0154: the propellers turn, the channels follow the steps
        warnings += vessel_work.bake(scene, anim, vw_blocks, lambda t: frame_of(anim, t), ease, jkeys, jstate,
                                     f_end, fps)

    if last_key > f_end + 1e-6:             # a program step ran a little longer than worked out first
        f_end = int(math.ceil(last_key - 1e-6))
        scene.frame_end = f_end
        seconds = (f_end - 1) / fps

    # ---- joints that follow: their limits only warn ---------------------------
    # A follower is a straight-line function of the joint at the top of its chain, so its extremes
    # are at that joint's keys (the motion between two keys never turns back).
    for f in s.joints:
        if not f.follows or not f.use_limits:
            continue
        top = joints.driver_of(scene, f)
        if top is None or top.name not in jstate:
            continue
        seen = [k[1] for k in jkeys.get(top.name, [])] or [jstate[top.name]]
        if any(joints.outside_limits(f, joints.driven_value(scene, f, {top.name: v})) for v in seen):
            warnings.append(f"'{f.name}' follows '{top.name}' and goes beyond its own limits "
                            "(check the ratio, or the limits of either joint)")

    # ---- the animator's own keys (task 0527): laid on the steps' keys, carried along a step that got another time
    hand_last = _lay_hand(scene, anim, jkeys, jstate, jwin, jsid, warnings)
    if hand_last > f_end + 1e-6:               # (before mechanisms, hoses and cables are worked out to the end)
        f_end = int(math.ceil(hand_last - 1e-6))
        warnings.append(f"Your own key at frame {hand_last:g} is past the end of the steps: the animation now runs "
                        f"to frame {f_end}")
        scene.frame_end = f_end
        seconds = (f_end - 1) / fps

    # ---- write keys ----------------------------------------------------------
    want = set(okeys) | set(vkeys) | set(fkeys) | set(fxray)
    by_name = ({o.name: o for o in scene.objects} if len(want) > FEW   # objects.get() searches every time
               else _named(scene, want))
    bases, vis = {}, {}                                  # task 0498: what the keyed parts had before the Build
    for name, keys in jkeys.items():
        j = s.joints.get(name)
        if j is None or j.motion is None:
            continue
        cb = _channelbag(j.motion, "OBJECT")
        _write(cb, f'["{joints.VALUE}"]', 0, keys)
    if jumps:
        scene[JUMPS] = json.dumps({str(f): sorted(n) for f, n in sorted(jumps.items())})
    elif JUMPS in scene:
        del scene[JUMPS]
    warnings += _mechanism_keys(scene, jkeys, f_end)
    for name, keys in okeys.items():
        ob = by_name.get(name)
        if ob is None:
            continue
        bases[name] = [v for row in ob.matrix_basis for v in row]
        rest = build.rest_basis(ob)
        q_prev = None
        rows = []
        for f, delta, interp, ez in keys:
            loc, rot, _sc = (rest @ delta).decompose()
            if q_prev is not None and q_prev.dot(rot) < 0:
                rot = Quaternion((-rot.w, -rot.x, -rot.y, -rot.z))
            q_prev = rot
            rows.append((f, loc, rot, interp, ez))
        ob.rotation_mode = "QUATERNION"
        cb = _channelbag(ob, "OBJECT")
        for i in range(3):
            _write(cb, "location", i, [(f, loc[i], it, ez) for f, loc, _r, it, ez in rows])
        for i in range(4):
            _write(cb, "rotation_quaternion", i, [(f, rot[i], it, ez) for f, _l, rot, it, ez in rows])
    # Parts that only appear/disappear (or fade), all at the same moments, share ONE action and slot:
    # a subassembly of 1,000 parts then costs one action instead of 1,000.
    from . import fade
    shared: dict[tuple, list] = {}
    for name, (on, color, strength) in fxray.items():
        ob = by_name.get(name)
        if ob is not None:
            fade.set_xray(ob, on, color, strength)
            ob[fade.ANIM] = True
    for name in set(vkeys) | set(fkeys):
        ob = by_name.get(name)
        if ob is None:
            continue
        rows, frows = None, None
        if name in vkeys:
            vis[name] = bool(ob.hide_render)
            try:
                if ob.hide_get():          # the viewport follows the keys from now on (hide_set is slow)
                    ob.hide_set(False)
            except RuntimeError:
                pass
            ob["fr_anim_hide"] = True
            rows = [(f, 1.0 if h else 0.0, "CONSTANT", "AUTO") for f, h, _i, _e in vkeys[name]]
        if name in fkeys:
            ob[fade.ANIM] = True
            frows = fkeys[name]
        own = ob.animation_data.action if ob.animation_data is not None else None
        if name in okeys or (own is not None and not own.get(TAG)):
            # it also moves, or it has keys of its own (set aside and put back at Stop, row 3): its own action
            cb = _channelbag(ob, "OBJECT")
            if rows:
                _write(cb, "hide_viewport", 0, rows)
                _write(cb, "hide_render", 0, rows)
            if frows:
                _write(cb, f'["{fade.FADE}"]', 0, frows)
        else:
            sig = (tuple((r[0], r[1]) for r in rows) if rows else None, tuple(frows) if frows else None)
            shared.setdefault(sig, []).append(ob)
    for n, ((sig, fsig), obs) in enumerate(shared.items()):
        _shared_visibility(obs, [(f, v, "CONSTANT", "AUTO") for f, v in sig] if sig else None, n, fsig)

    # ---- camera -------------------------------------------------------------
    start_cam = scene.camera
    if cam_blocks:
        if start_cam is None or start_cam.type != "CAMERA":
            first = next((b.camera for b in cam_blocks if b.camera is not None), None)
            start_cam = first
        if start_cam is None:
            warnings.append("Camera blocks need a start camera: pick one in the start scene or add a cut")
        else:
            centre = _model_centre(scene)
            ctx = None
            if any(b.camera_mode in ("RIDE", "PATH", "AIM") for b in cam_blocks):
                from . import camera_path
                ctx = camera_path.Context(scene, anim, cam_blocks, uids, centre, warnings)
            track = _camera_track(anim, cam_blocks, CamState.of(start_cam), centre, f_end, ctx, warnings)
            cam = _anim_camera(scene, start_cam)
            cb = _channelbag(cam, "OBJECT")
            rows = []
            q_prev = None
            for f, st in enumerate(track, start=1):
                loc, rot, _sc = st.matrix.decompose()
                if q_prev is not None and q_prev.dot(rot) < 0:
                    rot = Quaternion((-rot.w, -rot.x, -rot.y, -rot.z))
                q_prev = rot
                rows.append((f, loc, rot, st))
            for i in range(3):
                _write(cb, "location", i, [(f, loc[i], "LINEAR", "AUTO") for f, loc, _r, _s in rows])
            for i in range(4):
                _write(cb, "rotation_quaternion", i, [(f, rot[i], "LINEAR", "AUTO") for f, _l, rot, _s in rows])
            dcb = _channelbag(cam.data, "CAMERA")
            _write(dcb, "lens", 0, [(f, st.lens, "LINEAR", "AUTO") for f, _l, _r, st in rows])
            _write(dcb, "ortho_scale", 0, [(f, st.ortho_scale, "LINEAR", "AUTO") for f, _l, _r, st in rows])
            # one sharp spot for the whole move: the camera keeps it in focus on every frame, also while its
            # part moves (bug hunt row 10); otherwise the sharp distance goes from one camera's to the next
            marker = _one_marker(start_cam, cam_blocks)
            if ctx is not None and any(camera_path.looks_at_part(b) or (b.camera_mode == "PATH" and
                                                                         b.path_look == "MODEL")
                                       for b in cam_blocks if b.camera_mode in camera_path.MODES):
                marker = None           # the sharp distance follows the part the camera watches (task 0087)
            cam.data.dof.focus_object = marker
            if cam.data.dof.use_dof and marker is None:
                _write(dcb, "dof.focus_distance", 0, [(f, st.focus, "LINEAR", "AUTO") for f, _l, _r, st in rows])
            scene.camera = cam

    for b in blocks:
        scene.timeline_markers.new("▸ " + block_label(b), frame=frame_of(anim, b.start))
    s.anim_baked = anim.name
    from . import screen_step
    screen_step.bake_all(scene, anim, scr_blocks, warnings)    # prep 0579d: every screen, from its whole plan
    from . import trails
    warnings += trails.update_all(scene, anim)     # trail lines (task 0073): read along the built motion
    from . import flex
    warnings += flex.bake(scene, anim)             # hoses and drag chains (task 0058): every frame's shape
    from . import paths
    warnings += paths.bake(scene, anim)            # cables over sheaves that move (task 0078): every frame's shape
    from . import spool
    warnings += spool.bake(scene, anim)            # drums and carousels (task 0080): empty, full, fleet angle
    warnings += people.bake(scene, anim)           # people walk and act (task 0157): keys per frame
    from . import tc_person
    warnings += tc_person.bake(scene, anim)        # the operator who changes the tools (task 0156): keys per frame
    _aside_curves(scene, warnings)                 # the user's own keys play along where Build keys nothing (row 3)
    _write_record(scene, light, bases, vis, set(fkeys) | set(fxray), by_name)   # task 0498: what this Build tagged
    ids = _joint_ids(scene, make=True)             # task 0422: kept edits go by the joint's id, not its name
    by_joint = {j.name: uid for uid, j in ids.values()}
    scene[WINDOWS] = json.dumps({f'J:{by_joint[n]}:["{joints.VALUE}"]:0': sorted(w) for n, w in jwin.items()
                                 if n in by_joint})
    prints, per_key = {}, {}
    for k, (_i, fc) in _built_curves(scene).items():
        keys = _keys_of(fc)
        prints[k] = _print_of(keys)
        if keys["n"] <= KEY_PRINT_MAX:
            per_key[k] = _prints_text(_key_prints(keys))
    scene[PRINT] = json.dumps(prints)
    scene[KEY_PRINTS] = json.dumps(per_key)
    store = _read_edits(scene)
    keep = _keep_edits(scene, store.pop(anim.name, None), warnings)
    _write_edits(scene, store)
    if keep:
        scene[KEPT] = ", ".join(keep)     # 6 Animation says it while built (0380 row 27)
        last = _last_key(scene)
        if last > f_end + 1e-6:           # task 0422 (hunt 10 row 16, 0456 row 6): a kept key past the steps' end
            warnings.append(f"Your own key at frame {last:g} is past the end of the steps (frame {f_end}): the "
                            f"animation now runs to frame {int(math.ceil(last - 1e-6))}")
            f_end = int(math.ceil(last - 1e-6))
            scene.frame_end = f_end
            seconds = (f_end - 1) / fps
    if late:
        bpy.context.view_layer.update()   # (its handlers see the new keys: the clash check drops a result that no longer
    #                                       fits, as after the update a Build does before its steps)
    scene.frame_set(1)
    fit_timeline(scene)
    return {"frames": f_end, "seconds": seconds, "warnings": warnings}


def _last_key(scene) -> float:
    """The frame of the last key Build left (with the kept edits)."""
    last = 0.0
    for _idb, fc in _built_curves(scene).values():
        pts = fc.keyframe_points
        if len(pts):
            last = max(last, max(pts[0].co[0], pts[-1].co[0]))
    return last


def fit_timeline(scene) -> None:
    """Show the whole new animation in every timeline (bug hunt 0328 row 35: 526 frames, the timeline kept 0-250).
    From a timer: the operator that built may still hold the window."""
    if bpy.app.background:
        return

    def run():
        try:
            wm = bpy.context.window_manager
            for win in wm.windows:
                if win.scene != scene:
                    continue
                for area in win.screen.areas:
                    if area.type != "DOPESHEET_EDITOR" or getattr(area, "ui_type", "") != "TIMELINE":
                        continue
                    region = next((r for r in area.regions if r.type == "WINDOW"), None)
                    if region is None:
                        continue
                    with bpy.context.temp_override(window=win, area=area, region=region):
                        bpy.ops.action.view_all()
        except Exception as exc:  # noqa: BLE001 - a view, never worth an error
            print("Fresing Render: fit timeline:", exc)
        return None

    bpy.app.timers.register(run, first_interval=0.05)


def _mechanism_keys(scene, jkeys: dict, f_end: int) -> list[str]:
    """Mechanisms (task 0014): every link gets its place on every frame its drive joint moves (the solver walks
    along the frames, so it never jumps to another assembly mode). Returns warnings."""
    from ..core import linkages as K
    from . import linkages
    warnings = []
    for m in scene.fresing.mechanisms:
        if not linkages.is_valid(m):
            continue
        j = linkages.input_joint(scene, m)
        top, k, c = joints.chain_affine(scene, j)
        if top is None or top.name not in jkeys or top.motion is None:
            continue                                   # its drive joint does not move: the links stay put
        fc = None
        ad = top.motion.animation_data
        if ad is not None and ad.action is not None:
            cb = _channelbag(top.motion, "OBJECT")
            fc = cb.fcurves.find(f'["{joints.VALUE}"]', index=0)
        if fc is None:
            continue
        _lk, _h, sign = linkages.linkage_of(m)
        sol = linkages.solver(m).copy()
        rows = []
        stuck = ""
        for f in range(1, f_end + 1):
            v = sign * (k * fc.evaluate(f) + c)
            try:
                sol.solve(v)
            except K.Unreachable as exc:
                stuck = stuck or f"frame {f}: {exc}"
            rows.append((f, list(sol.poses)))
        if stuck:
            warnings.append(f"Mechanism '{m.name}' cannot follow its drive joint everywhere ({stuck}); it stops at "
                            "the last position it can reach")
        for idx, ln in enumerate(m.links):
            e = ln.empty
            if e is None:
                continue
            cb = _channelbag(e, "OBJECT")
            for path, i, comp in (("location", 0, 1), ("location", 1, 2), ("rotation_euler", 2, 0)):
                vals = [(f, p[idx][comp]) for f, p in rows]
                keys = [(f, val, "LINEAR", "AUTO") for n, (f, val) in enumerate(vals)
                        if n in (0, len(vals) - 1) or not (abs(val - vals[n - 1][1]) < 1e-12
                                                           and abs(val - vals[n + 1][1]) < 1e-12)]
                _write(cb, path, i, keys)
    return warnings


def active(scene):
    s = scene.fresing
    if 0 <= s.animations_index < len(s.animations):
        return s.animations[s.animations_index]
    return None


def unique_name(scene, base: str = "Animation") -> str:
    names = {a.name for a in scene.fresing.animations}
    if base not in names:
        return base
    n = 2
    while f"{base} {n}" in names:
        n += 1
    return f"{base} {n}"
