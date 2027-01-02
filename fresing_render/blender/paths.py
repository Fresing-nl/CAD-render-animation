"""Cables and paths: a cable or wire rope laid over rollers, sheaves and chutes, moved by one cable speed (task 0078).

A cable in a CAD model is one stiff solid, drawn along its route. This file makes it a *path*: straight runs and
round bends over the things it touches (``core/paths.py`` has the maths), drawn by the app, with a look whose
pattern runs along the cable, and with every roller and sheave it touches turning at the cable's speed.

**The cable speed is a joint.** Every cable has a slide joint that moves nothing: its value is the metres of cable
paid out. "Add cable" makes it ("Cable <name>") or takes one that is there (the demo's "Cable travel"). The
existing Move joint and Run motor steps animate it; a Run motor step on it shows its speed in m/min.

**Contacts** (``FRCableContact``, in order along the cable): a ``SHEAVE`` (the cable bends round it and turns it),
a ``ROLLER`` (the cable only rests on it or runs past it: it turns, but does not shape the path), a ``CHUTE`` (a
bend on a part that does not turn) and a ``BEND`` (a bend no single part carries). "From CAD cable" reads them:
the CAD cable's centreline, the round parts near it, and ``core.paths.read_cable``; a bend that lies on one part for
most of its length is a chute on that part; a reading whose path lies beside the CAD cable is refused. Everything is
read in the CAD pose, whatever pose the model is in. Each contact keeps its centre and axis in the coordinates of
its **carrier**: the arrow of the joint that turns it (it does not turn along; so too for a bend on a part that
turns about the bend's own axis, a coil on a carousel), the part itself for another chute, the cable part's parent
for a bend. The two ends are a point on a part, a free end (a point that stays with the last contact's carrier) or
the place on its first wheel where the cable starts (a drum).

**Everything it touches turns.** A sheave or roller that already has a rotate joint on its axis keeps it: the app
makes it follow the cable's joint (or leaves it alone when it follows something already, and says so when its
ratio differs). Else the app makes the joint (tagged ``TAG`` on its motion empty, like the double arm's joints,
so a model update keeps it). The ratio is 360 / (pi x 2 x radius) degrees per mm with its sign
(``core.paths.wheel_ratio``): the cable's middle on a sheave, the cable's skin on a roller.

**The cable is drawn on the part itself.** The CAD cable part gets a Geometry Nodes modifier (``MOD``) that draws a
round tube through the points of the cable's own hidden mesh ("FR cable shapes <name>", in flex's hidden
collection). The points are in the cable part's own coordinates, so moving the whole model (a vessel at sea)
costs nothing. Materials, paint schemes, hiding and fades keep working; item off = modifier off = the CAD shape.
Two node trees: *still* has no Scene Time node and reads the first moment only – a frame change does not work the
tube out again; *moving* picks the frame's slice of ``frames x points``.

* A cable whose carriers all move alike is **still**: solved once, when something about it changes.
* One whose carriers can move against each other (a sheave on a luffing frame) is **moving**: while posing, a
  handler solves it again when a carrier moved against the cable part; ``bake`` (the end of every Build) reads the
  carriers' places at every frame (only when something that moves them is animated), solves all frames at once
  with the same number of points and writes them; playing and rendering then cost no Python. What was read is
  kept, so a setting changed after Build solves again without stepping through the frames (with hoses in the
  project too, their pass through the frames reads for the cables: ``flex.READ_HOOKS``). A sheave of such a
  cable that is dragged out of its place by hand (a free move of its part) takes the cable along as well.
* A cable set to **stay as drawn** (``still``) keeps the path of the CAD pose whatever moves – joints, poses
  and free moves alike. It is never watched and never solved along an animation.

A cable that is still costs nothing while nothing about it changes, so it is not watched either: something on
its path dragged by hand is only noticed at the next change to the cable (or ``refresh(scene, force=True)``).

Every solve is given each wheel's wrap in the CAD pose (``wrap_cad``). With it the solver tells a wheel the
cable has **lifted off** (wrap 0: the cable is drawn straight past it, with a warning that names the wheel and
the first frame) from one it goes round; a wheel it goes much further round than in the CAD pose (a wrong side,
contacts in the wrong order) gives a warning too. A frame without any path keeps the last good shape.

**The look moves by a driver, not by geometry** (``blender/cable_looks.py`` has the materials). The tube carries a
point attribute ``fr_cable`` = (cos phi, sin phi, s): the angle round the cable and the metres along it. The part
has ``fr_cable_pay`` (metres paid out + 2.0, written by a simple-expression driver on the cable joint) and
``fr_cable_look`` (pitch, starts, width, kind). Look = Power cable / Steel wire rope puts the part into the manual
group "Power cables" / "Wire ropes"; Plain takes it out again.

Units: metres, radians. Module-level caches hold names and numbers only and are dropped at undo, redo and file
load. With no cable in the project nothing here costs time or makes data.
"""

from __future__ import annotations

import functools
import json
import math
import re
import threading

import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils import Matrix, Vector

from ..core import catenary as C
from ..core import paths as P
from ..core import units_text as ut
from ..core.words import plural
from . import build, cable_looks, flex, idprops, joints, round_parts

TAG = "fr_cable"                        # on the motion empty of a joint this module made: the cable's name
PART = "fr_cable_part"                  # on a cable part, the shapes objects and meshes, the node trees
MOD = "FR cable"                        # the modifier's name on a cable part
SHAPES = "FR cable shapes"              # + the cable's name: its hidden mesh of points
TREES = {False: "FR cable still", True: "FR cable moving"}
VERSION = 1                             # of the node trees: an older tree is made again
SIDES = 20                              # of the tube's cross-section
S_ATTR = "fr_s"                         # on the shapes mesh's points: the exact length along the cable (m)
GROUPS = {"POWER": "Power cables", "ROPE": "Wire ropes", "SERVED": "Served cables"}
REMOVED = "fr_removed"                  # on the cable item: JSON list of the read contacts the user took off (0192)
WAS = "group_was"                       # on the cable item: the group its part was in by hand before its look put
#                                         it into a cable group ('' = none)
SHAPING = ("SHEAVE", "CHUTE", "BEND")   # the kinds the cable bends round
TURNING = ("SHEAVE", "ROLLER")          # the kinds that turn with the cable
HAND = -1.0                             # the tube's phi turns right-handed about the way s grows (measured, see
#                                         tests/test_paths.py), and a look's positive angle lets phi fall along a
#                                         strand: a left-hand lay. So the angle goes to the look with this sign:
#                                         the usual right-hand lay (and stripes that climb like a right-hand thread)
SAG = 0.0003                            # an arc's points lie so close that the tube is at most this far inside it
ROPE_LAY = 6.5                          # a wire rope's lay length in diameters, when none was typed
POWER_PITCH = 2.5                       # a power cable's stripe distance in diameters, when none was typed
MOVE_TOL = 5e-6                         # a carrier moved against the cable part when a number differs this much
RATIO_TOL = 0.005                       # a sheave's own coupling this far off the app's ratio is reported …
RATIO_ROLLER = 0.02                     # … a roller's from here on (a roller's distance is read from two meshes'
#                                         facets: 1 % at Draft); between the two, rollers are only counted
NOT_KNOWN = math.pi                     # task 0762: a known wrap that tells the solver nothing (it lifts a wheel only
#                                         when its wrap would come out more than half a turn above the known one)
LOOP = math.radians(120.0)              # a wrap this much wider than in the CAD pose: the cable loops round a wheel
GAP_NOTE = 0.001                        # a cable drawn this far off a surface is reported
HUGE = 400_000                          # triangles: a part bigger than this is not looked at as a roller or sheave
UNDER = 0.7                             # a bend lies on a part when this share of it is on that part's surface
USER_CHANGE = 0.002                    # a diameter that differs this much from the CAD one was typed

_FRAMES, _PER, _FIRST = "fr_cable_frames", "fr_cable_per", "fr_cable_first"       # on a shapes object: its layout
_PLACES, _PLACES_OBS, _PLACES_FIRST = "fr_cable_places", "fr_cable_places_obs", "fr_cable_places_first"
_INPUTS = (("Shapes", "NodeSocketObject"), ("First", "NodeSocketInt"), ("Frames", "NodeSocketInt"),
           ("Per frame", "NodeSocketInt"), ("Offset", "NodeSocketInt"), ("Count", "NodeSocketInt"),
           ("Radius", "NodeSocketFloat"))

# runtime only: nothing here outlives undo, redo or a file load, and no Blender object is kept
_STATE = {"busy": 0, "last": {}, "arrays": {}, "inputs": {}, "rest": {}, "solves": 0, "steps": 0, "no_grips": 0}


class PathError(RuntimeError):
    """Something about a cable cannot be done; the text says why, in plain words."""


# ---------------------------------------------------------------------------
# the list
# ---------------------------------------------------------------------------

def items(scene):
    return scene.fresing.cables


def active(scene):
    s = scene.fresing
    return s.cables[s.cables_index] if 0 <= s.cables_index < len(s.cables) else None


def find(scene, name: str):
    for it in scene.fresing.cables:
        if it.name == name:
            return it
    return None


def index_of(scene, item) -> int:
    for i, it in enumerate(scene.fresing.cables):
        if it == item:
            return i
    return -1


def _cable(scene, i: int):
    """The cable at a place in the list (how a function finds its cable again after changing joints or contacts:
    by its place, not its name – two cables may have been given one name)."""
    return scene.fresing.cables[i]


def _k(scene, item) -> tuple:
    """The key of a cable in this module's caches."""
    return scene.name, index_of(scene, item)


_part_name = flex._part_name
_quiet = flex._quiet
_alive = flex._alive


def label(item) -> str:
    if item.name:
        return item.name
    if item.part is not None:
        return _part_name(item.part)
    return "Cable"


def _unique(scene, base: str) -> str:
    names = {it.name for it in scene.fresing.cables}
    name, n = base, 2
    while name in names:
        name, n = f"{base} {n}", n + 1
    return name


def parts_of(scene, item) -> list:
    """The model part the item draws (the clash check leaves it out, as it does hoses)."""
    return [item.part] if _alive(scene, item.part) else []


def cable_parts(scene) -> list:
    out = []
    for it in scene.fresing.cables:
        out += parts_of(scene, it)
    return out


def is_cable_joint(scene, j) -> bool:
    """True when ``j`` is the slide joint of a cable (its value = metres paid out)."""
    return j is not None and any(c.joint == j.name for c in scene.fresing.cables)


def cable_of_joint(scene, j):
    """The cable whose speed joint ``j`` is, or None."""
    if j is None:
        return None
    for c in scene.fresing.cables:
        if c.joint == j.name:
            return c
    return None


def _owner(scene, contact):
    """(cable, index) of a contact."""
    for it in scene.fresing.cables:
        for k, c in enumerate(it.contacts):
            if c == contact:
                return it, k
    return None, -1


def _wheels(item) -> list:
    """The contacts the cable bends round, in order."""
    return [c for c in item.contacts if c.kind in SHAPING]


def broken(scene, item) -> str:
    """'' when the cable can be drawn, else what is missing (plain words, for a list row)."""
    if item.a_kind == "GROUND":                 # from the ground into the ground (task 0870b)
        from . import paths_ground
        return paths_ground.broken(scene, item)
    if not _alive(scene, item.part):
        return "its part is gone" if item.part_uid else "no path yet: use 'From CAD cable'"
    again = "draw the cable again or take it out of the list" if item.drawn else "use 'From CAD cable' again"
    for c in _wheels(item):
        if not _alive(scene, c.carrier):
            return f"what '{c.name}' sat on is gone: {again}"
    if not _alive(scene, item.a_part) or (item.b_kind != "SEA" and not _alive(scene, item.b_part)):
        return "the part an end sat on is gone: " + ("pick another part for that end or draw the cable again" if
                                                     item.drawn else again)
    return ""


def _baked(scene) -> bool:
    return bool(scene.fresing.anim_baked)


def _mmu(metres: float) -> str:
    """A length in the user's Sizes unit; "12 mm" / "4.5 mm" on the Metric standard (task 0536f)."""
    return ut.mm(metres, 1 if abs(metres * 1000.0) < 10.0 else 0)


# ---------------------------------------------------------------------------
# places
# ---------------------------------------------------------------------------

_np = flex._np
_at = flex._at


def _unit(v) -> np.ndarray:
    v = np.asarray(v, dtype=float)
    n = float(np.linalg.norm(v))
    return v / n if n > 0.0 else np.array([0.0, 0.0, 1.0])


def _scale(m: np.ndarray) -> float:
    """The part's units to metres. Six digits: read from a world matrix that vessel motion turns, the 7th digit
    changes with the frame and picked another catenary for a D hanging just over the seabed (task 0138)."""
    return float(f"{float(np.cbrt(abs(np.linalg.det(m[:3, :3])))):.6g}") or 1.0


def _world(ob) -> np.ndarray:
    return _np(flex._world(ob))


def _cad(ob, memo: dict) -> np.ndarray:
    """Where an object is in the CAD pose (4 x 4, world): a model object (``flex._cad_world``), or a joint's arrow
    or motion empty – in the CAD pose every joint is at 0, so a motion empty sits on its arrow and the arrow where
    it was put on what carries it."""
    if ob.get(build.PROP_KIND) in build.MODEL_KINDS:
        return flex._cad_world(ob, memo)
    m = memo.get(ob.name)
    if m is None:
        p = ob.parent
        up = _cad(p, memo) if p is not None else np.eye(4)
        m = up if ob.get(build.PROP_KIND) == "joint" else up @ _np(ob.matrix_parent_inverse) @ _np(ob.matrix_basis)
        memo[ob.name] = m
    return m


def _uid(ob) -> str:
    return ob.get(build.PROP_UID, "") if ob is not None and ob.get(build.PROP_KIND) in build.MODEL_KINDS else ""


def radius_of(item, c) -> float:
    """From a contact's axis to the cable's middle (m): as read, moved by half of what the user made the cable
    thicker or thinner (a bend in the air stays as drawn)."""
    r = float(c.radius)
    if c.kind != "BEND" and item.cad_diameter > 0.0:
        r += 0.5 * (float(item.diameter) - float(item.cad_diameter))
    return max(r, 1e-6)


def _ratio_radius(item, c, radius=None) -> float:
    """Where the cable's speed is the wheel's rim speed: the cable's middle on a sheave, its skin (as CAD drew
    it) on a roller."""
    if radius is not None:
        return radius if c.kind == "SHEAVE" else max(radius - 0.5 * float(item.diameter), 1e-6)
    if c.kind == "SHEAVE":
        return radius_of(item, c)
    cad = float(item.cad_diameter) if item.cad_diameter > 0.0 else float(item.diameter)
    return max(float(c.radius) - 0.5 * cad, 1e-6)


class _Slot:
    """What a wheel or an end goes with: its carrier – and, for a sheave on its joint's arrow, the sheave's part
    and the joint's motion empty, so that a sheave dragged out of its place by hand takes the cable along (the
    arrow does not move then, and the joint's own turn must not count)."""
    __slots__ = ("name", "carrier", "part", "motion", "live", "role")

    def __init__(self, carrier, part=None, motion=None, live: bool = False, role: str = ""):
        self.carrier, self.part, self.motion = carrier, part, motion
        self.name = carrier.name + ("|" + part.name if part is not None else "") + ("|" + role if role else "")
        self.live = live            # read where it is now even when the cable stays as drawn (a spool, task 0080)
        self.role = role            # "" or, for a spool: "spool" (its turn), "pay_frame", "pay_motion" (the payout)

    def objects(self) -> list:
        return [o for o in (self.carrier, self.part, self.motion) if o is not None]


def _inputs_of(item):
    """(wheels, slots, slot of each wheel, slot of end A, of end B): what a solve reads."""
    wheels = _wheels(item)
    slots, index = [], {}
    scene = item.id_data

    def slot(carrier, c=None):
        part = motion = None
        if c is not None and c.kind == "SHEAVE" and c.joint and c.part is not None:
            j = joints.find(scene, c.joint)
            if j is not None and j.frame == carrier and j.motion is not None and _alive(scene, c.part):
                part, motion = c.part, j.motion
        new = _Slot(carrier, part, motion)
        if new.name not in index:
            index[new.name] = len(slots)
            slots.append(new)
        return index[new.name]

    w_slots = [slot(c.carrier, c) for c in wheels]
    from . import spool as _spool
    live = _spool.live_carriers(scene, item)          # carried by a joint that follows a spool's layer (task 0080)
    if live:
        for sl in slots:
            sl.live = sl.carrier.name in live
    ends = []
    for key, k in (("a", 0), ("b", -1)):        # an end on its wheel goes with that wheel
        ob = getattr(item, key + "_part")
        if key == "a" and item.a_kind == "SPOOL":
            ends.append(len(slots))             # the start is where the cable leaves the spool (task 0080)
            for ob_, role in _spool.slot_objects(scene, item):
                slots.append(_Slot(ob_, live=True, role=role))
            continue
        if key == "b" and item.b_kind == "SEA":     # the end lies on the seabed (task 0081)
            ends.append(w_slots[-1] if wheels else slot(item.part))
            from . import paths_sea as _sea
            for ob_, role in _sea.slot_objects(scene, item):
                slots.append(_Slot(ob_, live=True, role=role))
            continue
        on = getattr(item, key + "_kind") == "WHEEL" and wheels and wheels[k].carrier == ob
        ends.append(w_slots[k] if on else slot(ob))
    for _k, c in grip_contacts(scene, item):    # a tensioner's grip goes with its standing track (task 0532c)
        slot(c.carrier)
    return wheels, slots, w_slots, ends[0], ends[1]


def grip_contacts(scene, item) -> list:
    """[(k, contact)]: each GRIP that grips the cable (its standing track's carrier still there), with the number of
    wheels before it (task 0532c)."""
    out, k = [], 0
    if _STATE["no_grips"]:
        return out                              # (task 0762: the route without its grips, ``route_order``)
    for c in item.contacts:
        if c.kind in SHAPING:
            k += 1
        elif c.kind == "GRIP" and c.grips and _alive(scene, c.carrier):
            out.append((k, c))
    return out


def grips_of(scene, item, rel: np.ndarray, slots, scale: float, W: int | None = None) -> list:
    """Task 0532c: the grips as ``core.paths.solve_frames(grips=)`` takes them – [(k, entry (F, 3), exit (F, 3))] in
    the cable part's coordinates: the cable's middle half a diameter off the standing track's pad faces, along the
    grip's length. ``W``: only the grips before that many wheels (a cable into the sea: up to its hang-off)."""
    index = {sl.name: i for i, sl in enumerate(slots)}
    out = []
    half_d = 0.5 * float(item.diameter) / scale
    for k, c in grip_contacts(scene, item):
        i = index.get(c.carrier.name)
        if i is None or (W is not None and k >= W):
            continue
        R, T = rel[:, i, :3, :3], rel[:, i, :3, 3]

        def turn(v):
            a = np.einsum("fij,j->fi", R, np.asarray(v, dtype=float))
            return a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12)

        centre = np.einsum("fij,j->fi", R, np.asarray(c.centre, dtype=float)) + T
        mid = centre + turn(c.normal) * half_d
        along = turn(c.axis) * (0.5 * float(c.length) / scale)
        out.append((k, mid - along, mid + along))
    return out


def _rest_of(item, sl: _Slot) -> np.ndarray:
    """A sheave's part in its CAD place, seen from its joint's arrow, turned inside out (kept between calls)."""
    key = (item.id_data.name, sl.name)
    k = _STATE["rest"].get(key)
    if k is None:
        memo: dict = {}
        k = np.linalg.inv(_cad(sl.part, memo)) @ _cad(sl.carrier, memo)
        _STATE["rest"][key] = k
    return k


def _place(item, sl: _Slot, world) -> np.ndarray:
    """Where a slot is (4 x 4, world): its carrier's place – for a sheave times how far its part was moved out of
    its CAD place on the joint (nothing, unless it was dragged there by hand). ``world``: object -> matrix."""
    m = world(sl.carrier)
    if sl.part is None:
        return m
    moved = np.linalg.inv(world(sl.motion)) @ world(sl.part) @ _rest_of(item, sl)
    if float(np.abs(moved - np.eye(4)).max()) < 4.0 * joints.MOVE_EPS:
        return m                                # where CAD put it: the arrow's own place, to the last digit
    return m @ moved


def _rel_now(item, slots) -> np.ndarray:
    """(K, 4, 4): where the slots are now, as the cable part sees them (for a cable that stays as drawn: where
    they are in the CAD pose)."""
    if item.still:
        memo: dict = {}
        inv = np.linalg.inv(_cad(item.part, memo))
        now = np.linalg.inv(_world(item.part)) if any(sl.live for sl in slots) else None
        return np.stack([now @ _place(item, sl, _world) if sl.live else inv @ _cad(sl.carrier, memo)
                         for sl in slots]) if slots else np.zeros((0, 4, 4))
    inv = np.linalg.inv(_world(item.part))
    return np.stack([inv @ _place(item, sl, _world) for sl in slots]) if slots else np.zeros((0, 4, 4))


def _can_move(item) -> bool:
    """Can the things that shape the cable move against each other or against the cable part? (Not: do they.)
    Never for a cable set to stay as drawn."""
    if item.a_kind in ("SPOOL", "GROUND") or item.b_kind == "SEA":
        return True                             # the start / the sea end moves with the payout (tasks 0080, 0081)
    if item.still:
        return False
    _wheels_, slots, _w, _a, _b = _inputs_of(item)
    from . import vessel_motion                 # (a cable drawn in the app does not ride on the ship: task 0845a)
    return len({(flex._movers(ob), vessel_motion.ride(ob)[1]) for ob in [item.part] + [sl.carrier for sl in slots]}) > 1


def _fcurves(ob) -> list:
    ad = ob.animation_data
    if ad is None or ad.action is None or ad.action_slot is None:
        return []
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return list(cb.fcurves) if cb is not None else []


_MOVING_PATHS = ("location", "rotation", "scale", "delta_", f'["{joints.VALUE}"]')


def _keys_vary(ob) -> bool:
    for fc in _fcurves(ob):
        if not fc.data_path.startswith(_MOVING_PATHS):
            continue
        n = len(fc.keyframe_points)
        if n < 2:
            continue
        co = np.empty(2 * n, np.float32)
        fc.keyframe_points.foreach_get("co", co)
        if float(np.ptp(co[1::2])) > 1e-9:
            return True
    return False


def _varies(ob, depth: int = 0) -> bool:
    """Is this object moved along the time line: keys on its place or its joint value, a driver that reads
    something with keys, or a constraint?"""
    if len(ob.constraints) or _keys_vary(ob):
        return True
    ad = ob.animation_data
    if ad is None or depth > 3:
        return False
    for fc in ad.drivers:
        if not fc.data_path.startswith(_MOVING_PATHS):
            continue                            # (a driver on a look's number does not move it)
        for var in fc.driver.variables:
            for t in var.targets:
                tid = t.id
                if isinstance(tid, bpy.types.Object) and tid != ob and _varies(tid, depth + 1):
                    return True
    return False


def _animated(item) -> bool:
    """Does anything that can move the cable's carriers against each other move along the time line (or is a
    sheave's part itself moved out of its place along it)?"""
    if item.b_kind == "SEA":
        from . import paths_sea as _sea
        if _sea.moves_by_time(item.id_data, item):
            return True                         # the seabed moves with the clock (task 0081)
    _wheels_, slots, _w, _a, _b = _inputs_of(item)
    chains = []
    for ob in [item.part] + [sl.carrier for sl in slots]:
        chain, p = {}, ob
        while p is not None:
            chain[p.name] = p
            p = p.parent
        chains.append(chain)
    common = set(chains[0])
    for ch in chains[1:]:
        common &= set(ch)
    seen = {}
    for ch in chains:
        for name, ob in ch.items():
            if name not in common:
                seen[name] = ob
    return any(_varies(ob) for ob in seen.values()) or any(_keys_vary(sl.part) for sl in slots if sl.part is not None)


# ---------------------------------------------------------------------------
# the cable's joint, and the joints of what it turns
# ---------------------------------------------------------------------------

def _joint_names(scene) -> dict:
    """Motion empty name -> joint name (names: a joint item is not kept across changes of the list)."""
    return {j.motion.name: j.name for j in scene.fresing.joints if j.motion is not None}


def _new_cable_joint(scene, name: str, joint_name: str = ""):
    """The slide joint of a cable: it moves nothing, sits on the first model and counts the metres paid out."""
    roots = build.model_roots(scene)
    if not roots:
        raise PathError("There is no model yet: import one first (1 Import).")
    base = roots[0]
    jname = joint_name or (name if name.lower().startswith("cable") else f"Cable {name}")
    with joints._batch(scene, objs=[base]):          # task 0532b: the model's top only (it moves nothing)
        w = joints.world_of(scene, base)
        try:
            j = joints.create(scene, "SLIDE", [], w.translation.copy(),
                              (w.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized(), name=jname, base=base,
                              allow_empty=True)
        except RuntimeError as exc:
            raise PathError(str(exc)) from exc
        j.motion[TAG] = name
        jname = j.name
    j = joints.find(scene, jname)
    if j.use_limits:
        j.use_limits = False
    joints.apply_limits(j, joints._model_size(scene))
    return j


def place_joint(scene, item, line) -> bool:
    """Task 0532d (0550 row 22): the speed joint the app made for a cable sits on the model the cable starts on (the
    first station's model: a spool's, the start part's, the CAD cable's), at the cable's start point with its arrow
    along the cable's first direction – so its arrow stands where the cable begins, and a second model's cable never
    hangs its joint on the first model. ``line``: the cable's middle line (world, start first). A cable with no model
    under it keeps its joint where it is. True when the joint was placed."""
    if not item.made_joint or not item.joint or line is None or len(line) < 2:
        return False
    j = joints.find(scene, item.joint)
    if j is None or j.frame is None or len(j.members):
        return False
    root = None
    for ob in (item.a_part, item.part):
        if _alive(scene, ob):
            root = build.model_root_of(ob)
            if root is not None:
                break
    if root is None:
        return False
    pts = np.asarray(line, dtype=float)
    gone = np.linalg.norm(pts - pts[0], axis=1)
    k = int(np.argmax(gone > 1e-3)) if (gone > 1e-3).any() else 0
    if k == 0:
        return False
    world = joints.axis_matrix(Vector(pts[0]), Vector(_unit(pts[k] - pts[0])))
    if j.frame.parent != root:
        name = j.name
        joints.set_base(scene, j, root)           # (may change the joint list)
        j = joints.find(scene, name)
    name = j.name
    at = joints.world_of(scene, root)
    j = joints.find(scene, name)
    joints._set_world(j.frame, world, at)
    joints._settle(j.frame, world)
    joints.tag_moved(j.frame)
    return True


def add_cable(scene, name: str = "", joint: str = ""):
    """A new cable. ``joint``: the slide joint whose value is its metres paid out ('' = the app makes one,
    "Cable <name>"). Raises PathError when that joint is missing or no slide joint, or there is no model."""
    s = scene.fresing
    if joint:
        j = joints.find(scene, joint)
        if j is None:
            raise PathError(f"There is no joint called '{joint}'.")
        if j.kind != "SLIDE":
            raise PathError(f"'{joint}' is a rotate joint: a cable's speed needs a slide joint (its value is the "
                            "metres of cable paid out).")
        other = cable_of_joint(scene, j)
        if other is not None:
            raise PathError(f"'{joint}' is the speed of cable '{label(other)}' already.")
    name = _unique(scene, name or "Cable")
    made = ""
    if not joint:
        made = _new_cable_joint(scene, name).name
    item = s.cables.add()
    item["name_was"] = name                    # (first: the rename callback sees nothing renamed, task 0160)
    with _quiet(item):
        item.name = name
        item.joint = joint or made
        item.made_joint = bool(made)
    s.cables_index = len(s.cables) - 1
    return s.cables[len(s.cables) - 1]


def _own_joint(scene, part, centre, axis, radius: float, memo: dict, names: dict) -> str:
    """The name of the rotate joint that already turns ``part`` about this axis ('' = none): the nearest joint
    above the part, when its arrow lies on the axis."""
    ob = part
    while ob is not None:
        p = ob.parent
        if p is None:
            return ""
        kind = p.get(build.PROP_KIND)
        if kind == "joint":
            j = joints.find(scene, names.get(p.name, ""))
            if j is None or j.kind != "ROTATE" or j.frame is None:
                return ""
            f = _cad(j.frame, memo)
            d = _unit(f[:3, 2])
            if abs(float(d @ axis)) < math.cos(math.radians(1.0)):
                return ""
            off = float(np.linalg.norm(np.cross(np.asarray(centre) - f[:3, 3], d)))
            return j.name if off <= max(0.001, 0.02 * radius) else ""
        if kind in build.JOINT_KINDS:
            return ""                           # a cylinder or a mechanism moves it
        ob = p
    return ""


def _make_joints(scene, item, rows: list, memo: dict) -> None:
    """Every sheave and roller of ``rows`` (dicts, places in the CAD pose) gets the joint that turns it: its own
    when it has one on that axis, else a new one (made together, in one CAD pose). Fills ``joint``, ``made``,
    ``carrier`` and ``note``."""
    names = _joint_names(scene)
    todo, by_part = [], {}
    for d in rows:
        if d["kind"] not in TURNING or d.get("part") is None or d.get("joint"):
            continue
        own = _own_joint(scene, d["part"], d["centre"], d["axis"], d["radius"], memo, names)
        if own:
            d["joint"], d["made"] = own, False
        else:
            todo.append(d)
    if todo:
        with joints._batch(scene, objs=[d["part"] for d in todo]):   # task 0532b: the chains of the wheels only
            for d in todo:
                key = d["part"].name
                if key in by_part:              # the cable passes the same part twice: one joint
                    d["joint"], d["made"] = by_part[key], False
                    continue
                try:
                    j = joints.create(scene, "ROTATE", [d["part"]], Vector(d["centre"]), Vector(d["axis"]))
                except RuntimeError as exc:
                    d["note"] = f"it cannot turn: {exc}"
                    continue
                j.motion[TAG] = item.name
                d["joint"], d["made"], d["coupled"] = j.name, True, True
                by_part[key] = j.name
        memo.clear()                            # (parts under a new joint have a new parent)
    for d in rows:
        j = joints.find(scene, d.get("joint", "")) if d.get("joint") else None
        if j is not None and j.frame is not None:
            d["carrier"] = j.frame
        elif d["kind"] == "CHUTE" and d.get("part") is not None and "carrier" not in d:
            # a bend on a part that turns about the bend's own axis (the coil on a carousel): the bend stays on
            # that joint's arrow – it does not go round with the part
            own = _own_joint(scene, d["part"], d["centre"], d["axis"], d["radius"], memo, _joint_names(scene))
            j = joints.find(scene, own) if own else None
            if j is not None and j.frame is not None:
                d["carrier"] = j.frame


def _starts_on_drum(item, geo: dict) -> None:
    """Task 0845b: a drawn cable that leaves its drum after a few degrees was read as a touch on the drum and a bend in
    the air right on it (its layers then left at 90°, its speed was the wire's skin's). The bend whose arc lies on the
    first part is that part's: one sheave the cable starts on."""
    rows = geo["rows"]
    if not item.drawn or not rows:
        return
    first = rows[0]
    if not geo["on0"] and first["kind"] == "SHEAVE" and first["full"]:
        # (its start read as a point fixed beside the drum: the cable starts on it – where it lies says so)
        rel = geo["start"] - first["centre"]
        rho = float(np.linalg.norm(rel - first["axis"] * float(rel @ first["axis"])))
        geo["on0"] = abs(rho - first["radius"]) < 0.25 * geo["diameter"]
    if not geo["on0"] or len(rows) < 2:
        return
    k = next((i for i, d in enumerate(rows) if d["kind"] == "BEND"), -1)
    on = rows[:k]
    if k < 1 or any(d["kind"] != "ROLLER" or d["part"] != on[0]["part"] or not d["full"] for d in on):
        return
    drum, bend, start = on[0], rows[k], geo["start"]
    rel = start - drum["centre"]
    rho = float(np.linalg.norm(rel - drum["axis"] * float(rel @ drum["axis"])))
    if abs(float(drum["axis"] @ bend["axis"])) < 0.98 or bend["wrap"] > math.radians(30.0) or \
            abs(rho - drum["radius"]) > 0.25 * geo["diameter"] or bend["s"] > drum["radius"]:
        return
    same = 1 if float(drum["axis"] @ bend["axis"]) > 0.0 else -1
    drum.update(kind="SHEAVE", side=int(bend["side"]) * same, wrap=float(bend["wrap"]), s=float(bend["s"]))
    del rows[1:k + 1]
    bends = 0
    for d in rows:
        if d["kind"] == "BEND":
            bends += 1
            d["name"] = f"Bend {bends}"


def _whole_winch(scene, item, geo: dict) -> list:
    """Task 0845b: a cable drawn from a drum turns the whole drum, not the clicked part alone (often the wire wound on
    it, a part of its own): ``winch.look`` finds barrel, flanges and shaft on the same axis, ``winch.take`` gives them
    one joint – the drum's own when it has one. Fills the first row; returns notes. Left to ``_make_joints`` when only
    the clicked part turns, on a carousel, and when the row has its joint already (read again)."""
    from . import winch
    d = geo["rows"][0] if geo["rows"] else None
    if d is None or not item.drawn or not geo["on0"] or d["kind"] not in TURNING or d.get("part") is None or \
            d.get("joint") or abs(float(d["axis"][2])) > CAROUSEL_UP:
        return []
    memo, part, names = geo["memo"], d["part"], _joint_names(scene)
    found = winch.look(scene, part, d["centre"], d["axis"], lambda ob: _cad(ob, memo))

    def turning(ob) -> str:
        return _own_joint(scene, ob, d["centre"], d["axis"], d["radius"], memo, names)
    name, members, gone, geo["undo"], notes = winch.take(scene, part, found, turning, item.name)
    geo["gone"] = gone
    if name:
        memo.clear()
        j = joints.find(scene, name)
        mine = j.motion.get(TAG) == item.name
        d["joint"], d["made"] = name, mine
        d["coupled"] = mine
        return notes
    if members == [part]:
        return notes
    base = winch.name_of(found.barrel or part)
    try:
        j = joints.create(scene, "ROTATE", members, Vector(d["centre"]), Vector(d["axis"]),
                          name=joints.unique_name(scene, f"{base} turn"))
    except RuntimeError as exc:                 # (a part of it another joint, a cylinder or a mechanism moves)
        return notes + [f"Only '{winch.name_of(part)}' turns, not the whole drum: {exc}"]
    j.motion[TAG] = item.name
    memo.clear()
    d["joint"], d["made"], d["coupled"] = j.name, True, True
    parts = winch.turns_with(scene, j)
    return notes + ([f"{winch.names_text(parts)} turn as one with joint '{j.name}'"] if len(parts) > 1 else [])


def _joint_axis(c, j, memo: dict) -> tuple:
    """(the contact's axis, the joint's axis), both in the CAD pose (world)."""
    a = _unit(_cad(c.carrier, memo)[:3, :3] @ np.array(c.axis, dtype=float))
    return a, _unit(_cad(j.frame, memo)[:3, 2])


def ratio_of(scene, item, c) -> float:
    """Degrees the contact's joint should turn per mm of cable, with its sign (0.0: it has no joint)."""
    j = joints.find(scene, c.joint) if c.joint else None
    if j is None or j.frame is None or not _alive(scene, c.carrier):
        return 0.0
    a, ja = _joint_axis(c, j, {})
    return P.wheel_ratio(_ratio_radius(item, c), int(c.side), a, ja, bool(item.reverse))


def _start_object(scene, item):
    """The object the cable's start goes with: its spool's barrel, its first wheel's carrier or its end part."""
    if item.a_kind == "SPOOL":
        from . import spool as _spool
        sp = _spool.of_cable(scene, item)
        return sp.part if sp is not None else None
    if item.a_kind == "WHEEL":
        wheels = _wheels(item)
        if wheels:
            return wheels[0].carrier
    return item.a_part


def carried(scene, item) -> bool:
    """Task 0768 (0757 gap 4): the cable's speed joint (the top of its chain) moves the cable's start – "Speed from"
    the slide joint of the carriage the cable is clamped on. Its travel then carries the cable already (the drawn path
    from the start moves along); counted as payout too it was counted twice (a cable into the sea ran out at twice
    the speed and its layback fell to 0). Such a cable pays nothing out: its speed is the carriage's own motion. Either
    end counts (a drawn cable with a free end is read from that end)."""
    j = joints.find(scene, item.joint) if item.joint else None
    top = joints.driver_of(scene, j) if j is not None else None
    if top is None or top.motion is None:
        return False
    for ob in (_start_object(scene, item), _end_object(scene, item)):
        if ob is not None and _alive(scene, ob) and top.motion.name in flex._movers(ob):
            return True
    return False


def _end_object(scene, item):
    """The part the cable's end is on (task 0768): its fixed point's part, or the last wheel's carrier; None at sea."""
    if item.b_kind == "SEA":
        return None
    if item.b_kind == "WHEEL":
        wheels = _wheels(item)
        return wheels[-1].carrier if wheels else None
    return item.b_part


def pay_map(scene, item) -> tuple:
    """(top joint, k, c, sign): metres paid out = sign x (k x top's value + c) – every reader of the payout asks this
    (the sea end, the seabed, the look's stripes, the rollers at Build). (top, 0, 0, sign) for a cable its speed joint
    carries (``carried``, task 0768): the joint's travel is not paid out again."""
    j = joints.find(scene, item.joint) if item.joint else None
    if j is None or item.a_kind == "GROUND":    # (it lies still in the world: its metres stay on it, task 0870b)
        return None, 1.0, 0.0, 1.0
    top, k, c = joints.chain_affine(scene, j)
    sign = -1.0 if item.reverse else 1.0
    if top is not None and carried(scene, item):
        return top, 0.0, 0.0, sign
    return top, k, c, sign


def _own_ratio(scene, item, j):
    """Degrees per mm of the cable's joint that ``j`` turns by its own coupling; None when it does not follow the
    cable's joint (also not through other joints)."""
    top, k, _c = joints.chain_affine(scene, j)
    if top is None or top.name != item.joint or not j.follows:
        return None
    return math.degrees(k) / 1000.0


_ROLLER_WAS, _ROLLER_STILL = "fr_roller_was", "fr_roller_still"     # = paths_rollers.WAS / STILL (a test says so)


def _couple(scene, item) -> None:
    """The couplings the app made, as the settings are now: a contact that turns follows the cable's joint at its
    ratio; one switched off (or a cable switched off) moves by itself. Couplings the user made stay."""
    lead = joints.find(scene, item.joint) if item.joint else None
    todo = []
    for c in item.contacts:
        if c.kind not in TURNING or not c.joint:
            continue
        j = joints.find(scene, c.joint)
        if j is None:
            continue
        ratio = ratio_of(scene, item, c)
        if abs(c.ratio - ratio) > 1e-9:
            with _quiet(c):
                c.ratio = ratio
        if not (c.coupled or c.made_joint):
            continue
        if j.motion is not None and (_ROLLER_WAS in j.motion or _ROLLER_STILL in j.motion):
            continue                            # task 0768: Build keys it (its coupling put aside); Clear keys puts
            #                                     it back – re-coupling it here took the built animation off
        want = bool(item.enabled and c.turns and lead is not None and ratio != 0.0)
        if want:
            if j.follows != item.joint or joints.offset(j) != 0.0:
                todo.append((c.joint, item.joint, ratio))
            elif abs(j.couple_ratio - ratio) > 1e-5 * abs(ratio):
                # only its ratio (a thicker cable, the other way round): the driver's number, nothing else – a
                # built animation stays (the follower has no keys of its own)
                joints._set_raw(j, couple_ratio=float(ratio))
                joints.write_coupling(scene, j)
                joints.apply_limits(j, joints._model_size(scene))
        elif j.follows == item.joint:
            todo.append((c.joint, "", None))

    def run():
        for name, follows, ratio in todo:
            j = joints.find(scene, name)
            try:
                if follows:
                    joints.set_follows(scene, j, follows, ratio=ratio, offset_value=0.0)
                else:
                    joints.set_follows(scene, j, "")
            except RuntimeError as exc:
                print("Fresing Render: cable coupling:", exc)

    if not todo:
        return
    _STATE["busy"] += 1
    try:
        if joints.in_batch(scene) or len(todo) <= 1:
            run()
        else:
            with joints._batch(scene, objs=[]):     # task 0532b: a coupling reads no place: one update for them all
                run()
    finally:
        _STATE["busy"] -= 1


def _remove_joints(scene, names: list) -> None:
    """Take these joints out together, in one CAD pose (``joints.remove`` one by one takes a CAD pose each)."""
    names = [n for n in names if joints.find(scene, n) is not None]
    if not names:
        return
    if len(names) == 1:
        joints.remove(scene, joints.find(scene, names[0]))
        return
    s = scene.fresing
    # task 0532b: the chains of the parts these joints move (they go back to their CAD parents)
    with joints._batch(scene, objs=[ob for n in names for ob in joints.members(joints.find(scene, n))]):
        for name in names:
            for f in [x.name for x in joints.followers(scene, joints.find(scene, name))]:
                joints._free(scene, joints.find(scene, f))
            j = joints.find(scene, name)
            pair = (j.motion, j.frame)
            joints._take_out(scene, j)
            for ob in pair:
                if ob is not None:
                    bpy.data.objects.remove(ob, do_unlink=True)
            s.joints.remove(next(i for i, x in enumerate(s.joints) if x.name == name))
        for r in s.joints:
            if r.frame is not None:
                joints.sync_base(r)
    s.joints_index = max(0, min(s.joints_index, len(s.joints) - 1))
    joints.refresh_couplings(scene)


# ---------------------------------------------------------------------------
# reading a CAD cable
# ---------------------------------------------------------------------------

def _check_part(scene, item, part) -> None:
    name = _part_name(part) or "Nothing"
    if part is None or part.type != "MESH" or part.data is None or not len(part.data.vertices):
        raise PathError(f"'{name}' is not a cable: it has no shape to read.")
    if part.get(build.PROP_KIND) != "part":
        raise PathError(f"'{name}' is not a part of the model.")
    for it in scene.fresing.cables:
        if it != item and it.part == part:
            raise PathError(f"'{name}' is cable '{label(it)}' already.")
    if any(ob == part for ob in flex.flex_parts(scene)):
        raise PathError(f"'{name}' follows the motion as a hose already (4 Motion > Hoses and drag chains): "
                        "remove it there first.")


def _rounds(scene, part, pts: np.ndarray, radius: float, memo: dict, skip: set) -> tuple:
    """The round parts near the cable's centreline, as ``core.paths.Round`` (world, CAD pose): every round face
    axis of every part the cable comes close to. Returns (rounds, {object name: object})."""
    reach = max(P.TOUCH_TOL[0], P.TOUCH_TOL[1] * radius)
    margin = radius + reach + 0.002
    parts = [ob for ob in build.iter_parts(scene)
             if ob.name not in skip and not ob.get(build.PROP_EXCLUDED) and ob.data is not None
             and "fr_axes" in ob.data and len(ob.data.vertices) and not ob.get("fr_drawn")]
    if not parts:
        return [], {}
    world = np.stack([flex._cad_world(ob, memo) for ob in parts])
    box = np.array([[tuple(c) for c in ob.bound_box] for ob in parts], dtype=float).reshape(-1, 8, 3)
    corners = np.einsum("kij,kcj->kci", world[:, :3, :3], box) + world[:, None, :3, 3]
    lo, hi = corners.min(axis=1) - margin, corners.max(axis=1) + margin
    maybe = np.nonzero(((lo <= pts.max(axis=0)) & (hi >= pts.min(axis=0))).all(axis=1))[0]
    meshes, rounds, obs = {}, [], {}
    for k in maybe:
        inside = ((pts >= lo[k]) & (pts <= hi[k])).all(axis=1)
        if not inside.any():
            continue
        ob = parts[k]
        if len(ob.data.loop_triangles) > HUGE or len(ob.data.polygons) > HUGE:
            continue                            # a hull, a deck: no roller
        if ob.data.name not in meshes:
            meshes[ob.data.name] = flex._mesh_arrays(ob.data)
        verts, tris = meshes[ob.data.name]
        vw = _at(world[k], verts)
        near = pts[inside]
        axes = np.array(ob.data["fr_axes"], dtype=float).reshape(-1, 7)
        # task 0761: round all the way and how far the part reaches, as its own mesh says (once per mesh, all axes)
        e = round_parts.of(ob.data)
        scale = round_parts.similar(world[k])
        kept = dict(zip(e.rows.tolist(), e.full.tolist())) if scale > 0.0 else {}
        reach_of = dict(zip(e.rows.tolist(), (round_parts.reaches(ob.data, verts) * scale).tolist())) if scale else {}
        for i, a in enumerate(axes):
            d = world[k][:3, :3] @ a[3:6]
            n = float(np.linalg.norm(d))
            if n < 1e-9:
                continue
            d = d / n
            o = _at(world[k], a[:3])
            rel = near - o
            rho = float(np.linalg.norm(rel - np.outer(rel @ d, d), axis=1).min())
            far = reach_of.get(i)
            if far is None or abs(rho - (far + margin)) <= 1e-6 * (1.0 + far):
                vrel = vw - o                   # (no kept reach, or the cable just at its edge: the plain sum)
                far = float(np.linalg.norm(vrel - np.outer(vrel @ d, d), axis=1).max())
            if rho > far + margin:
                continue                        # the cable never comes near anything round about this axis
            rounds.append(P.Round((ob.name, i), o, d, vw, tris, kept.get(i)))
            obs[ob.name] = ob
    return rounds, obs


def _under(near, pts: np.ndarray, reach: float, but: set):
    """The part a bend lies on: the one whose surface is within ``reach`` of at least ``UNDER`` of the bend's
    points (the most of them, then the smallest part). None when no single part carries it."""
    if not len(near.parts) or not len(pts):
        return None
    lo, hi = pts.min(axis=0) - reach, pts.max(axis=0) + reach
    found = []
    for k in np.nonzero(((near.lo <= hi) & (near.hi >= lo)).all(axis=1))[0]:
        ob = near.parts[k]
        if ob.name in but:
            continue
        if ob.data.name not in near.meshes:
            near.meshes[ob.data.name] = flex._mesh_arrays(ob.data)
        verts, tris = near.meshes[ob.data.name]
        if len(tris) > HUGE:
            continue
        on = _points_on(_at(near.world[k], verts), tris, pts, reach)
        if on >= UNDER * len(pts):
            found.append((-on, float(near.size[k]), ob.name, ob))
    return min(found)[3] if found else None


def _points_on(verts: np.ndarray, tris: np.ndarray, pts: np.ndarray, reach: float) -> int:
    """How many of the points lie within ``reach`` of the mesh's surface."""
    lo, hi = pts.min(axis=0) - reach, pts.max(axis=0) + reach
    a, b, c = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    tlo, thi = np.minimum(np.minimum(a, b), c), np.maximum(np.maximum(a, b), c)
    keep = ((tlo <= hi) & (thi >= lo)).all(axis=1)
    if not keep.any():
        return 0
    a, b, c, tlo, thi = a[keep], b[keep], c[keep], tlo[keep], thi[keep]
    on = 0
    for p in pts:
        near_p = ((tlo <= p + reach) & (thi >= p - reach)).all(axis=1)
        if near_p.any() and flex._distance(p[None], a[near_p], b[near_p], c[near_p]) <= reach:
            on += 1
    return on


def _flip_rows(geo: dict) -> None:
    """The same path read from its other end."""
    length = geo["length"]
    geo["rows"].reverse()
    for d in geo["rows"]:
        d["side"] = -d["side"]
        d["s"] = length - d["s"]
    geo["start"], geo["end"] = geo["end"], geo["start"]
    geo["on0"], geo["on1"] = geo["on1"], geo["on0"]
    geo["line"] = geo["line"][::-1]
    bends = 0
    for d in geo["rows"]:
        if d["kind"] == "BEND":
            bends += 1
            d["name"] = f"Bend {bends}"


def _end_face(verts: np.ndarray, tris: np.ndarray, point, along, radius: float):
    """The middle of the flat end face of a cable near ``point`` (the centreline's end, which is a little off
    where the cable ends in a bend): the centre of the triangles there that look along the cable. None when
    there is no such face."""
    a, b, c = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    near = (np.linalg.norm(a - point, axis=1) < 1.6 * radius) & (np.linalg.norm(b - point, axis=1) < 1.6 * radius) \
        & (np.linalg.norm(c - point, axis=1) < 1.6 * radius)
    if not near.any():
        return None
    a, b, c = a[near], b[near], c[near]
    n = np.cross(b - a, c - a)
    area = np.linalg.norm(n, axis=1)
    flat = (area > 0.0) & (np.abs(n @ np.asarray(along)) > 0.985 * area)
    if not flat.any() or float(area[flat].sum()) < 0.5 * math.pi * radius * radius:
        return None
    centre = ((a[flat] + b[flat] + c[flat]) / 3.0 * area[flat, None]).sum(axis=0) / area[flat].sum()
    return centre if float(np.linalg.norm(centre - point)) < 0.5 * radius else None


def _read(scene, item, part) -> dict:
    """What the CAD cable says: its contacts (rows, places in the CAD pose, world), its two ends, its diameter.
    Raises PathError with a plain reason."""
    _check_part(scene, item, part)
    name = _part_name(part)
    memo: dict = {}
    w = flex._cad_world(part, memo)
    verts, tris = flex._mesh_arrays(part.data)
    vw = _at(w, verts)
    from . import tracks as _tracks                 # (task 0532c: a track's links and pads grip it – never a contact)
    skip = {ob.name for ob in flex.flex_parts(scene)} | {ob.name for ob in cable_parts(scene)} | {part.name} | \
        {ob.name for ob in _tracks.track_parts(scene)}
    tube = P.centreline(vw, tris)
    if not tube.ok:
        why = tube.problem.replace("a hose is", "a cable is").replace("A hose is", "A cable is")
        raise PathError(f"This part is not a cable: {why}")
    rounds, obs = _rounds(scene, part, tube.points, float(tube.radius), memo, skip)
    rd, why = None, ""
    for wider in (1.0, 2.0):                    # (facets of a coarse mesh: once more, less strict)
        tol = None if wider == 1.0 else wider * max(P.FIT_TOL[0], P.FIT_TOL[1] * float(tube.radius))
        rd = P.read_cable(tube.points, float(tube.radius), rounds, fit_tol=tol)
        if rd.ok:                               # (a path that lies beside the cable is refused by the reader)
            break
        why = why or _named(rd.problem, [_row_name(c, obs) for c in rd.contacts])
    if not rd.ok:
        raise PathError(f"The path of '{name}' cannot be read: {why}")
    pts, radius = tube.points, float(tube.radius)
    for k, along in ((0, tube.t0), (-1, tube.t1)):         # the ends: the middle of the cable's end faces
        face = _end_face(vw, tris, pts[k], along, radius)
        if face is not None:
            if k == 0:
                rd.start = face
            else:
                rd.end = face
    if not rd.contacts:
        raise PathError(f"The cable touches nothing: no roller, sheave or chute lies on the path of '{name}' "
                        "(within a few mm of it). Is it the right part?")
    near = flex._Near(scene, memo)
    reach = radius + max(P.TOUCH_TOL[0], P.TOUCH_TOL[1] * radius)
    path = rd.path
    turning = {c.key[0] for c in rd.contacts if c.kind != "BEND" and c.full}
    rows, wheel, bends = [], 0, 0
    for c in rd.contacts:
        d = {"centre": np.array(c.centre, dtype=float), "axis": _unit(c.axis), "radius": float(c.radius),
             "surface": float(c.surface), "side": 1 if c.side >= 0 else -1, "s": float(c.s), "wrap": float(c.wrap),
             "gap": float(c.gap), "full": bool(c.full), "part": None, "note": ""}
        if c.kind == "BEND":
            lo = int(path.first[wheel])
            arc = path.points[lo:lo + int(path.counts[wheel])]
            take = arc[np.unique(np.linspace(0, len(arc) - 1, min(len(arc), 9)).round().astype(int))]
            on = _under(near, take[1:-1] if len(take) > 4 else take, reach, skip | turning)
            if on is not None:
                d.update(kind="CHUTE", part=on, name=_part_name(on))
            else:
                bends += 1
                d.update(kind="BEND", name=f"Bend {bends}")
        else:
            ob = obs[c.key[0]]
            kind = "ROLLER" if c.kind == "TOUCH" else ("SHEAVE" if c.full else "CHUTE")
            d.update(kind=kind, part=ob, name=_part_name(ob))
        if c.kind != "TOUCH":
            wheel += 1
        rows.append(d)
    geo = {"rows": rows, "start": np.array(rd.start, dtype=float), "end": np.array(rd.end, dtype=float),
           "on0": bool(rd.start_on_wheel), "on1": bool(rd.end_on_wheel), "diameter": 2.0 * radius,
           "length": float(path.length), "deviation": float(rd.deviation), "memo": memo, "line": pts,
           "near": near, "skip": skip, "notes": []}
    return geo


def _row_name(c, obs: dict) -> str:
    return _part_name(obs[c.key[0]]) if c.key is not None and c.key[0] in obs else "a bend"


def _named(text: str, names: list) -> str:
    """The solver's reason with its "contact 3" replaced by that contact's name."""
    def name(m):
        k = int(m.group(1)) - 1
        return f"'{names[k]}'" if 0 <= k < len(names) else m.group(0)
    out = re.sub(r"[Cc]ontact (\d+)", name, text)
    return out[:1].upper() + out[1:] if out else out


def _direction(scene, item, geo: dict) -> int:
    """Which end is the start. Rollers that already follow the cable's joint know: when most of them turn the
    other way than the path as read would turn them, the path is read from its other end. A wheel whose side was set
    by hand (Flip, "Only when the cable reaches it") has no vote: its joint turns for the side set, not the side read
    (task 0762: laid again, the cable was read from its other end and went round the pulley's other side).
    Returns how many wheels voted."""
    names = _joint_names(scene)
    users = {c.part for c in item.contacts if c.user and c.part is not None}
    votes = voters = 0
    for d in geo["rows"]:
        if d["kind"] not in TURNING or d["part"] is None or d["part"] in users:
            continue
        own = _own_joint(scene, d["part"], d["centre"], d["axis"], d["radius"], geo["memo"], names)
        j = joints.find(scene, own) if own else None
        mine = _own_ratio(scene, item, j) if j is not None else None
        if not mine:
            continue
        app = P.wheel_ratio(1.0, d["side"], d["axis"], _unit(_cad(j.frame, geo["memo"])[:3, 2]), bool(item.reverse))
        votes += 1 if app * mine > 0.0 else -1
        voters += 1
    if votes < 0:
        _flip_rows(geo)
    return voters


def _start_was(item):
    """Where a cable read before starts, on what holds that end (world, CAD pose; task 0845a), or None."""
    if not len(item.contacts) or item.a_kind == "SPOOL":
        return None
    _wheels_, slots, _w, a, _b = _inputs_of(item)
    if not 0 <= a < len(slots) or slots[a].carrier is None:
        return None
    return (_cad(slots[a].carrier, {}) @ np.r_[np.array(item.a_point, dtype=float), 1.0])[:3]


def last_touched(contacts, first: bool = False):
    """What a free end stays with (task 0835d): the last wheel or chute the cable bends round, else – it only lies on
    rollers – the last of those (``first``: the first, for the cable's start); None: it touches nothing."""
    for kinds in (SHAPING, ("ROLLER", "GRIP")):
        some = [c for c in contacts if c.kind in kinds and c.carrier is not None]
        if some:
            return some[0 if first else -1]
    return None


def _free_with(item, first: bool):
    """The object a free end of ``item`` goes with: ``last_touched``'s carrier, else the part's place in the tree."""
    c = last_touched(item.contacts, first)
    return c.carrier if c is not None else flex._stay_part(item.part)


def _ends(scene, item, part, geo: dict, keep_user: bool) -> None:
    """The two ends: on its first / last wheel (a drum), on the part it touches, or a free end that stays with
    the last thing the cable touches (its nearest bend, else its nearest roller: ``last_touched``)."""
    radius = 0.5 * geo["diameter"]
    near, memo = geo["near"], geo["memo"]
    wheels = [d for d in geo["rows"] if d["kind"] in SHAPING]
    but = geo["skip"] | {d["part"].name for d in geo["rows"] if d["part"] is not None and d["kind"] in TURNING}
    for key, point, on, k in (("a", geo["start"], geo["on0"], 0), ("b", geo["end"], geo["on1"], -1)):
        if keep_user and item.get(key + "_user") and _alive(scene, getattr(item, key + "_part")):
            ob, kind, free = getattr(item, key + "_part"), "FIXED", False
        elif on and wheels:
            ob, kind, free = wheels[k]["carrier"], "WHEEL", False
        else:
            was = getattr(item, key + "_part") if keep_user else None
            if was is not None and was.name in but and was != part and _alive(scene, was) and \
                    getattr(item, key + "_kind") == "FIXED" and not getattr(item, key + "_free_end") and \
                    was.name not in {d["part"].name for d in geo["rows"] if d["part"] is not None}:
                # the part it rested on is still there, but is a cable itself by now (the demo's tipping wire on its
                # winch's lead, made a cable later): a model update leaves the end on it (task 0192)
                ob, _dist = near.touching(point[None], radius + 0.002, but=but - {was.name})
            else:
                ob, _dist = near.touching(point[None], radius + 0.002, but=but)
            kind, free = "FIXED", ob is None
            if ob is None:
                rollers = [d for d in geo["rows"] if d["kind"] in ("ROLLER", "GRIP")]       # (task 0835d)
                ob = (wheels or rollers)[k]["carrier"] if wheels or rollers else flex._stay_part(part)
        with _quiet(item):
            setattr(item, key + "_kind", kind)
            setattr(item, key + "_part", ob)
            setattr(item, key + "_uid", _uid(ob))
            setattr(item, key + "_point", tuple(_at(np.linalg.inv(_cad(ob, memo)), point)))
            setattr(item, key + "_free_end", free)
        if free and wheels:                     # how far it runs straight on, as drawn: the tangent's length
            rel = point - wheels[k]["centre"]
            flat = rel - wheels[k]["axis"] * float(rel @ wheels[k]["axis"])
            item[key + "_cad_free"] = math.sqrt(max(float(flat @ flat) - wheels[k]["radius"] ** 2, 0.0))
            item[key + "_cad_point"] = [float(v) for v in getattr(item, key + "_point")]
        else:
            for extra in ("_cad_free", "_cad_point"):
                if key + extra in item:
                    del item[key + extra]


_CONTACT_FIELDS = ("name", "kind", "part", "part_uid", "carrier", "carrier_uid", "centre", "axis", "radius", "surface",
                   "side", "wrap", "wrap_cad", "wrap_user", "gap", "s", "full", "turns", "joint", "made_joint", "coupled", "ratio",
                   "user", "note", "let_go_frame", "swivel", "grips", "normal", "length", "tracks", "closes", "squeeze",
                   "squeeze_made", "gap_cad", "holds_at", "holds_point", "holds_pull")
_END_FIELDS = tuple(k + f for k in ("a", "b") for f in ("_kind", "_part", "_uid", "_point", "_free_end",
                                                         "_let_go_frame"))
_ITEM_FIELDS = ("part", "part_uid", "diameter", "cad_diameter", "pitch", "length", "moving", "problem",
                "problem_frame", "contacts_index", "a_off_at") + _END_FIELDS
GRIPS_WAS = "fr_grips_was"               # task 0532c: the grips' choices while a model update makes the tracks again
_CUSTOM = ("a_user", "b_user", "a_cad_free", "b_cad_free", "a_cad_point", "b_cad_point", "look_was", WAS,
           "fr_let_go", REMOVED, "fr_second_ahead", "fr_second_early")


def _values(group, fields) -> dict:
    out = {}
    for f in fields:
        v = getattr(group, f)
        out[f] = tuple(v) if hasattr(v, "__len__") and not isinstance(v, str) else v
    return out


def _snapshot(item) -> dict:
    """The cable's contacts and ends as plain data (to put them back when a change gives no path)."""
    return {"contacts": [_values(c, _CONTACT_FIELDS) for c in item.contacts], "item": _values(item, _ITEM_FIELDS),
            "custom": {k: (list(item[k]) if hasattr(item[k], "__len__") and not isinstance(item[k], str) else item[k])
                       for k in _CUSTOM if k in item}}


def _restore(item, snap: dict) -> None:
    with _quiet(item):
        item.contacts.clear()
        for row in snap["contacts"]:
            c = item.contacts.add()
            with _quiet(c):
                for k, v in row.items():
                    setattr(c, k, v)
        for k, v in snap["item"].items():
            setattr(item, k, v)
        for k in _CUSTOM:
            if k in snap["custom"]:
                item[k] = snap["custom"][k]
            elif k in item:
                del item[k]


def _write_contact(c, d: dict, memo: dict) -> None:
    carrier = d["carrier"]
    inv = np.linalg.inv(_cad(carrier, memo))
    with _quiet(c):
        c.name, c.kind = d["name"], d["kind"]
        c.part = d.get("part")
        c.part_uid = _uid(d.get("part"))
        c.carrier = carrier
        c.carrier_uid = _uid(carrier)
        c.centre = tuple(_at(inv, d["centre"]))
        c.axis = tuple(_unit(inv[:3, :3] @ d["axis"]))
        c.radius, c.surface, c.side = d["radius"], d["surface"], int(d["side"])
        c.wrap, c.gap, c.s, c.full = d["wrap"], d["gap"], d["s"], bool(d["full"])
        c.wrap_cad = float(d.get("wrap_cad", -1.0))
        c.wrap_user = bool(d.get("wrap_user", False))
        c.turns = bool(d.get("turns", True))
        c.joint = d.get("joint", "") or ""
        c.made_joint = bool(d.get("made", False))
        c.coupled = bool(d.get("coupled", False))
        c.user = bool(d.get("user", False))
        c.note = d.get("note", "") or ""
        c.swivel = d.get("swivel", "") or ""                    # (task 0137: kept through every rewrite)
        c.let_go_frame = int(d.get("let_go_frame", -1))
        c.holds_at, c.holds_pull = float(d.get("holds_at", -1.0)), float(d.get("holds_pull", 0.0))    # (task 0532g)
        c.holds_point = tuple(_at(inv, d["holds_point"])) if c.holds_at >= 0.0 else (0.0, 0.0, 0.0)
        if d["kind"] == "GRIP":                                 # (task 0532c: a tensioner's grip)
            c.normal = tuple(_unit(inv[:3, :3] @ np.asarray(d["normal"], dtype=float)))
            c.length = float(d["length"])
            c.tracks, c.closes, c.squeeze = d["tracks"], d["closes"], d["squeeze"]
            c.squeeze_made, c.gap_cad = bool(d["squeeze_made"]), float(d["gap_cad"])
            c.grips = bool(d.get("grips", True))


def _row_of(c, memo: dict) -> dict:
    """A stored contact as a row (places in the CAD pose, world)."""
    m = _cad(c.carrier, memo)
    return {"kind": c.kind, "name": c.name, "part": c.part, "carrier": c.carrier,
            "centre": _at(m, np.array(c.centre, dtype=float)), "axis": _unit(m[:3, :3] @ np.array(c.axis, dtype=float)),
            "radius": float(c.radius), "surface": float(c.surface), "side": int(c.side), "s": float(c.s),
            "wrap": float(c.wrap), "wrap_cad": float(c.wrap_cad), "wrap_user": bool(c.wrap_user), "gap": float(c.gap),
            "full": bool(c.full),
            "turns": bool(c.turns),
            "joint": c.joint, "made": bool(c.made_joint), "coupled": bool(c.coupled), "user": bool(c.user),
            "note": c.note, "swivel": c.swivel, "let_go_frame": int(c.let_go_frame),
            "holds_at": float(c.holds_at), "holds_pull": float(c.holds_pull),
            "holds_point": _at(m, np.array(c.holds_point, dtype=float)),
            "normal": _unit(m[:3, :3] @ np.array(c.normal, dtype=float)) if c.kind == "GRIP" else np.zeros(3),
            "length": float(c.length), "tracks": c.tracks, "closes": c.closes, "squeeze": c.squeeze,
            "squeeze_made": bool(c.squeeze_made), "gap_cad": float(c.gap_cad), "grips": bool(c.grips)}


def removed_of(item) -> list:
    """The read contacts the user took off the list (task 0192): [{"uid", "name", "kind", "carrier", "centre",
    "radius"}], centre in the carrier's coordinates."""
    try:
        out = json.loads(item.get(REMOVED, "") or "[]")
    except (TypeError, ValueError):
        return []
    return [r for r in out if isinstance(r, dict)] if isinstance(out, list) else []


def _set_removed(item, rows: list) -> None:
    if rows:
        item[REMOVED] = json.dumps(rows)
    elif REMOVED in item:
        del item[REMOVED]


def _remember_removed(scene, item, c) -> None:
    """Contact ``c`` goes off the list: a model update reads the cable again and must not bring it back."""
    rows = removed_of(item)
    rows.append({"uid": c.part_uid if c.part is not None else "", "name": c.name, "kind": c.kind,
                 "carrier": c.carrier_uid, "carrier_name": c.carrier.name if c.carrier is not None else "",
                 "centre": [float(v) for v in c.centre], "radius": float(c.radius)})
    from . import route_help                    # task 0851e: Add puts it back there
    k = next((i for i, o in enumerate(item.contacts) if o == c), -1)
    if k >= 0:
        rows[-1].update(route_help.place_of(item, k))
    _set_removed(item, rows)


def _is_removed(scene, d: dict, gone: list, memo: dict) -> bool:
    """Is the read row ``d`` one the user took off the list? A part's by its ID, a bend by its place."""
    for r in gone:
        if r.get("uid"):
            if d["part"] is not None and _uid(d["part"]) == r["uid"]:
                return True
            continue
        if d["part"] is not None or d["kind"] != r.get("kind", "BEND"):
            continue
        carrier = next((o for o in scene.objects if r.get("carrier") and o.get(build.PROP_UID) == r["carrier"]),
                       None) or scene.objects.get(r.get("carrier_name", ""))
        if carrier is None:
            continue
        centre = _at(_cad(carrier, memo), np.array(r["centre"], dtype=float))
        if np.linalg.norm(centre - d["centre"]) < 0.5 * max(float(d["radius"]), float(r.get("radius", 0.0))):
            return True
    return False


def _merge(scene, item, geo: dict, keep_removed: bool = False) -> list:
    """What the list had that a new reading of the same part must keep: a contact the user added or changed takes
    the place of the reading's contact on the same part (or goes in by its place along the cable); a contact
    switched off stays off; the joint a contact has is found again; with ``keep_removed`` (a model update, task
    0192) a contact the user took off stays off. Returns the joints the app made that no contact needs any more."""
    memo = geo["memo"]
    rows = geo["rows"]
    if keep_removed:
        gone = removed_of(item)
        if gone:
            rows[:] = [d for d in rows if not _is_removed(scene, d, gone, memo)]
    used = set()

    def match(c, row):
        for k, d in enumerate(rows):
            if k in used:
                continue
            if c.part is not None and d["part"] == c.part:
                return k
            if c.part is None and d["part"] is None and np.linalg.norm(row["centre"] - d["centre"]) < 0.5 * d["radius"]:
                return k
        return -1

    left = []
    was = [{"tracks": c.tracks, "name": c.name, "closes": c.closes, "grips": bool(c.grips), "squeeze": c.squeeze,
            "squeeze_made": bool(c.squeeze_made)} for c in item.contacts if c.kind == "GRIP"
           and (not _alive(scene, c.carrier) or (c.part_uid and not _alive(scene, c.part)))]
    if was:                                     # (a model update: the grips are found again on the new tracks,
        item[GRIPS_WAS] = json.dumps(was)       # with these choices – task 0532c, grips.find_on)
    loose = []                                  # couplings to take off once the contacts are all read
    for c in item.contacts:
        if not _alive(scene, c.carrier) or (c.part_uid and not _alive(scene, c.part)):
            if c.made_joint and c.joint:
                left.append(c.joint)
            continue
        row = _row_of(c, memo)
        k = match(c, row)
        if c.user:
            if k >= 0:
                rows[k] = row
            else:
                k = next((i for i, d in enumerate(rows) if d["s"] > row["s"]), len(rows))
                rows.insert(k, row)
                used = {u + 1 if u >= k else u for u in used}
            used.add(k)
        elif k >= 0:
            used.add(k)
            d = rows[k]
            d["turns"] = bool(c.turns)
            d["swivel"], d["let_go_frame"] = c.swivel, int(c.let_go_frame)       # (task 0137)
            d.update({key: row[key] for key in ("holds_at", "holds_pull", "holds_point")})     # (task 0532g)
            if c.joint and joints.find(scene, c.joint) is not None and d["kind"] in TURNING:
                d["joint"], d["made"], d["coupled"] = c.joint, bool(c.made_joint), bool(c.coupled)
        elif c.made_joint and c.joint:
            left.append(c.joint)
        elif c.coupled and c.joint:
            loose.append(c.joint)
    lead = item.joint
    for name in loose:
        j = joints.find(scene, name)
        if j is not None and j.follows == lead:
            joints.set_follows(scene, j, "")
    return left


def read_cad(scene, item, part, update: bool = False, starts=None) -> list[str]:
    """"From CAD cable": read the cable ``part`` – its centreline, its diameter, what it touches, its ends –, give
    everything it touches its joint, and draw the cable on its path. Contacts the user added or changed stay.
    ``update`` (a model update, task 0192): what the user took off the list stays off; else (the button "From CAD
    cable again") removed contacts come back. A CAD-pose wrap set by hand (``wrap_user``) is kept either way.
    ``starts`` (task 0845a): the point (world) the user clicked first for a cable drawn in the app: it is read from
    there. Returns notes for the report. Raises PathError (nothing is changed then)."""
    if index_of(scene, item) < 0:
        raise PathError("This cable is not in the list.")
    if item.a_kind == "GROUND":
        raise PathError("This cable comes from the ground: the app lays it, there is no CAD cable to read.")
    name = index_of(scene, item)
    was_sea = item.b_kind == "SEA"
    _STATE["busy"] += 1
    try:
        first_read = item.part is None and not len(item.contacts)
        geo = _read(scene, item, part)
        item = _cable(scene, name)
        voters = _direction(scene, item, geo)
        if starts is None and not voters and item.drawn:
            starts = _start_was(item)           # (laid or read again: it keeps starting where it did)
        if starts is not None and not voters:
            # task 0845a: a hoist wire drawn from its drum to the load came back starting at the load: its wheels then
            # turned the wrong way, and stood still after a Build
            if np.linalg.norm(geo["start"] - starts) > np.linalg.norm(geo["end"] - starts):
                _flip_rows(geo)
        elif first_read and not voters and geo["on1"] and not geo["on0"]:
            # task 0768 (item 8): a wire wound on a wheel at one end only comes off that wheel – its drum or winch –,
            # whichever end of the CAD tube the reading met first: paying out moves it away from there
            _flip_rows(geo)
        from . import spool as _spool
        from . import paths_sea as _sea
        if _spool.wants_flip(scene, item, geo["line"]) or _sea.wants_flip(scene, item, geo["line"]):
            _flip_rows(geo)                     # it starts on its spool (0080) / it ends in the sea (0081)
        _starts_on_drum(item, geo)
        snap = _snapshot(item)
        old_part = item.part if _alive(scene, item.part) else None
        same = old_part == part
        left = _merge(scene, item, geo, keep_removed=update) if same else \
            [c.joint for c in item.contacts if c.made_joint and c.joint]
        before = {j.name for j in scene.fresing.joints}
        try:
            memo = geo["memo"]
            whole = _whole_winch(scene, item, geo)      # task 0845b: drum, flanges and wire turn as one
            item = _cable(scene, name)
            _make_joints(scene, item, geo["rows"], memo)
            item = _cable(scene, name)
            for d in geo["rows"]:
                if "carrier" not in d:
                    d["carrier"] = d["part"] if d["part"] is not None else flex._stay_part(part)
            with _quiet(item):
                item.part = part
                item.part_uid = _uid(part)
                typed = item.cad_diameter > 0.0 and \
                    abs(item.diameter - item.cad_diameter) > USER_CHANGE * item.cad_diameter
                fresh = item.cad_diameter <= 0.0
                item.cad_diameter = geo["diameter"]
                if not typed:
                    item.diameter = geo["diameter"]
                if fresh and abs(item.pitch - 0.5) < 1e-9:
                    item.pitch = _default_pitch(item)
                item.contacts.clear()
                for d in geo["rows"]:
                    _write_contact(item.contacts.add(), d, memo)
                item.contacts_index = 0
            item["look_was"] = item.look
            _ends(scene, item, part, geo, keep_user=same)
            geo["slightly"] = _notes_of_joints(scene, item, memo)
            res = cad_solve(scene, item, memo)
            if not res["ok"].all():
                raise PathError(f"The path of '{_part_name(part)}' cannot be drawn: {res['problems'][0]}")
            for i, c in enumerate(_wheels(item)):
                if c.wrap_user:
                    continue                    # (set by hand: the demo's top pulley, drawn not touching, task 0192)
                with _quiet(c):
                    c.wrap_cad = float(res["wrap"][0, i])
            if not (update and same):
                _set_removed(item, [])          # (read again by hand: what was taken off is back)
        except Exception:
            item = _cable(scene, name)
            _remove_joints(scene, [j.name for j in scene.fresing.joints if j.name not in before])
            if geo.get("undo") is not None:
                geo["undo"].back(scene)
            _restore(_cable(scene, name), snap)
            raise
        if old_part is not None and not same:
            _strip(scene, item, old_part)
        left += [geo["gone"]] if geo.get("gone") else []
        _remove_joints(scene, [n for n in dict.fromkeys(left) if n not in {c.joint for c in item.contacts}])
        _couple(scene, _cable(scene, name))
        item = _cable(scene, name)
        part[PART] = True
        _apply_look(scene, item)
        _pay_driver(scene, item)
        with _quiet(item):
            item.moving = _can_move(item)
        notes = _summary(scene, item, geo) + whole
    finally:
        _STATE["busy"] -= 1
    forget()
    from . import spool as _spool
    notes += _spool.after_read(scene, _cable(scene, name))     # a spool takes the start again (task 0080)
    if was_sea and _wheels(_cable(scene, name)):                # the end goes into the sea again (task 0081)
        from . import paths_sea as _sea
        notes += _sea.add_sea_end(scene, _cable(scene, name))
    notes += _rebuild(scene, _cable(scene, name))
    from . import grips as _grips                               # its tensioners grip it (task 0532c)
    notes += _grips.find_on(scene, _cable(scene, name))
    if not update:                              # task 0532d (0550 row 22): its joint on its own model, at its start
        try:                                    # (as drawn now: a spool has taken the start – the line read is not it)
            line = shape_now(scene, _cable(scene, name))
            place_joint(scene, _cable(scene, name), line if len(line) > 1 else geo["line"])
        except Exception as exc:                # noqa: BLE001 - the cable stands; its joint stays where it was made
            print("Fresing Render: the cable's joint not placed:", exc)
    return notes


# ---------------------------------------------------------------------------
# a cable route drawn in the app by clicking (task 0240)
# ---------------------------------------------------------------------------

DRAWN_DIAMETER = 0.02                   # m: a drawn cable's diameter when none is given
FREE_DROP = 0.5                         # m: a free end hangs this far straight down from its last wheel


def _wheel_at(scene, ob, hit, cable_r: float) -> dict:
    """The round part ``ob`` clicked at ``hit`` (world) as a wheel for a drawn route: {"part", "centre", "axis",
    "radius" (to the cable's middle), "surface", "full" (round all the way: it may turn), "hit"}. Raises PathError."""
    name = _part_name(ob) or "Nothing"
    if ob is None or ob.type != "MESH" or ob.get(build.PROP_KIND) != "part" or ob.get("fr_drawn"):
        raise PathError(f"'{name}' is not a part the cable can run over.")
    got = _axis_k(ob, hit)
    if got is None:
        raise PathError(f"'{name}' has no round face: the cable needs a roller, a sheave, a drum or a round chute.")
    e, k = got
    found = e.axes[k, :3], e.d[k]
    w = _world(ob)
    origin, axis = _at(w, found[0]), _unit(w[:3, :3] @ found[1])
    verts, tris = flex._mesh_arrays(ob.data)
    vw = _at(w, verts)
    hit = np.asarray(hit, dtype=float)
    at = float((hit - origin) @ axis)
    place, seat = P.seat(vw, tris, origin, axis, at, cable_r, search=2.0 * cable_r)
    here = float(P.surface_radius(vw, tris, origin, axis, at, 0.5 * cable_r))
    if here <= 0.0:
        raise PathError(f"'{name}' has no round surface where it was clicked: click its groove or barrel.")
    if seat <= 0.0 or seat > here + cable_r - max(0.0002, 0.02 * cable_r):
        place, seat = at, here + cable_r        # no groove there: the cable lies on the surface
    centre = origin + axis * float(place)
    return {"part": ob, "centre": centre, "axis": axis, "radius": float(seat),
            "full": round_parts.full_about(ob, k, w, origin, axis), "hit": hit, "flip": False}


def _turned(p, centre, axis, angle: float) -> np.ndarray:
    """The point ``p`` turned by ``angle`` (rad, right hand) about the axis through ``centre``."""
    k = _unit(np.asarray(axis, dtype=float))
    v = np.asarray(p, dtype=float) - centre
    c, s = math.cos(angle), math.sin(angle)
    return centre + v * c + np.cross(k, v) * s + k * float(k @ v) * (1.0 - c)


START_WRAP = math.radians(15.0)         # task 0845b: a drawn cable lies on its drum at least this far: a wire clicked near
#                                         where it leaves (4° of wrap) was read back as a bend in the air beside the drum
BACK = (0.0, math.radians(10.0), math.radians(25.0))   # task 0532b: a start on a drum turned back this far (F3)


def _route(start, wheels: list, end, on_drum: bool, grips=None) -> tuple:
    """(the path, the wheels with their sides) of a drawn route; tries the side a click asks for, the drum's both
    ways (the shorter wrap first). A wheel the cable only just misses on the side clicked (its top in line with its
    neighbours': a roller highway, a tensioner's rollers) is lifted off, not refused (task 0532b, F2); a start on a
    drum clicked just where the cable leaves it (an underwound reel clicked on its underside) is turned back a little
    so the cable wraps it (F3). ``grips`` (task 0532c): [(k, entry, exit)] – a tensioner's grip clicked after k
    wheels: the cable runs straight through it. Raises PathError with the solver's words."""
    grips = list(grips or [])
    stops, at = [start], []
    for k, w in enumerate(wheels):              # (each wheel's neighbours: a grip's mouth counts as one)
        stops += [0.5 * (np.asarray(a_, float) + np.asarray(b_, float)) for kk, a_, b_ in grips if kk == k]
        at.append(len(stops))
        stops.append(w["centre"])
    stops += [0.5 * (np.asarray(a_, float) + np.asarray(b_, float)) for kk, a_, b_ in grips if kk == len(wheels)]
    stops.append(end)
    sides = []
    for k, w in enumerate(wheels):
        a, b = np.asarray(stops[at[k] - 1], dtype=float), np.asarray(stops[at[k] + 1], dtype=float)
        heading = _unit(b - a)
        side = P._side(w["hit"], w["centre"], w["axis"], heading) or 1
        if k == 0 and on_drum:
            side = 0                            # decided below: the shorter wrap
        if "side" in w:                         # (fixed by the free end's place: F1)
            sides.append(int(w["side"]))
            continue
        sides.append(-side if w["flip"] else side)

    def solve(sd, a):
        ws = [P.Wheel(w["centre"], w["axis"], w["radius"], int(x)) for w, x in zip(wheels, sd)]
        # held: every arc in its wheel's plane (a groove holds the cable), a straight that leaves it meets it with a
        # kink of the fleet angle – as a CAD cable is drawn, so the route reads back the same (a helix would not)
        return P.solve(a, ws, end, start_on_wheel=on_drum, held=True, ease=EASE, lift_near=True, grips=grips or None)

    tries = [(sides, start)]
    if on_drum:
        w0 = wheels[0]
        tries = [([x] + sides[1:], _turned(start, w0["centre"], w0["axis"], -x * back))
                 for x in (1, -1) for back in BACK]
    results = []
    for t, a in tries:
        if on_drum and any(r.ok and t[0] == tt[0] for r, tt, _a in results):
            continue                            # (this way round already has a path: turned no further)
        results.append((solve(t, a), t, a))
    good = [(r, t, a) for r, t, a in results if r.ok]
    if not good:
        r = results[0][0]
        raise PathError(f"The route cannot be drawn: {r.problem}")
    if on_drum:
        good.sort(key=lambda rta: float(rta[0].wrap[0]))
        if wheels[0]["flip"]:
            good = good[::-1]
    r, t, a = good[0]
    if on_drum and float(r.wrap[0]) < START_WRAP:       # (it must be seen to lie on the drum: see START_WRAP)
        w0 = wheels[0]
        a2 = _turned(a, w0["centre"], w0["axis"], -t[0] * (START_WRAP - float(r.wrap[0])))
        r2 = solve(t, a2)
        if r2.ok and float(r2.wrap[0]) < math.pi:
            return r2, t, a2
    return r, t, a


def _lay(scene, start: dict, wheels: list, end, cable_r: float) -> tuple:
    """The route of clicked stops (see ``draw_cable``): (the path, the wheel rows, starts on a drum). Raises
    PathError."""
    if start is None or start.get("part") is None:
        raise PathError("Click where the cable starts: a drum, the top of a carousel's coil, or a point on a part.")
    wheels = list(wheels or [])
    on_drum = False
    rows = []
    s_ob = start["part"]
    s_hit = np.asarray(start.get("hit", start["point"]), dtype=float)       # where it was clicked
    found = _axis_of(s_ob, s_hit) if start.get("round") else None
    w0 = None
    if found is None:
        w0 = _coil_top(scene, s_ob, start, cable_r)
    if found is not None:                       # a drum or carousel: the cable starts wrapped on it
        try:
            w0 = _wheel_at(scene, s_ob, s_hit, cable_r)
        except PathError:
            w0 = None
    if w0 is not None:
        if w0["full"]:
            on_drum = True
            w0["flip"] = bool(start.get("flip"))
            rows.append(w0)
    grip_at = []                                # (k, part, hit): a click on a tensioner's track (task 0532c)
    from . import grips as _grips
    for ob, hit, flip in wheels:
        if ob is None:
            continue
        if _grips.is_track_part(scene, ob):
            if not any(g[1] == ob for g in grip_at):
                grip_at.append((len(rows), ob, hit))
            continue
        if rows and rows[-1]["part"] == ob:     # the same part again: the other side
            rows[-1]["flip"] = not rows[-1]["flip"]
            continue
        try:
            w = _wheel_at(scene, ob, hit, cable_r)
        except PathError:
            if _grips.looks_like_track(ob):     # (a tensioner whose tracks are not made: say what to do)
                raise PathError(f"'{_part_name(ob)}' is part of a tensioner's track, which is not made yet. "
                                f"{_grips.ADD_TRACKS_FIRST}.") from None
            raise
        w["flip"] = bool(flip)
        rows.append(w)
    if on_drum:
        c, ax, r = rows[0]["centre"], rows[0]["axis"], rows[0]["radius"]
        rel = s_hit - c
        rel = rel - ax * float(rel @ ax)
        if float(np.linalg.norm(rel)) < 1e-9:
            rel = np.cross(ax, (0.0, 0.0, 1.0)) if abs(ax[2]) < 0.9 else np.cross(ax, (1.0, 0.0, 0.0))
        a_point = c + _unit(rel) * r
    else:
        a_point = np.asarray(start["point"], dtype=float) + np.asarray(start["dir"], dtype=float) * cable_r
    if end is not None:
        if end.get("part") is None:
            raise PathError("Click where the cable ends on a part, or press Enter for a free end.")
        b_point = np.asarray(end["point"], dtype=float) + np.asarray(end["dir"], dtype=float) * cable_r
    elif rows or grip_at:
        b_point = None                          # a free end: placed once the grips' rollers are in (task 0762)
    else:
        raise PathError("Click where the cable ends, or a wheel it runs over first.")
    if b_point is not None and not rows and float(np.linalg.norm(b_point - a_point)) < 0.01:
        raise PathError("The cable's start and end are the same place: click two places apart.")
    grips, done = [], 0
    for k0, ob, _hit in grip_at:
        k = k0 + done                           # (rollers put in before it move it on)
        before = rows[k - 1]["centre"] if k > 0 else a_point
        try:
            entry, exit_, inlet, outlet = _grips.route_station(scene, ob, before, cable_r)
        except ValueError as exc:
            raise PathError(str(exc)) from None
        clicked = {w["part"] for w in rows}
        ins = [_wheel_at(scene, o, hit, cable_r) for o, hit in inlet if o not in clicked]
        outs = [_wheel_at(scene, o, hit, cable_r) for o, hit in outlet if o not in clicked]
        for w in ins + outs:                    # (owner's answer 4: the tensioner's own rollers join the route)
            w["flip"] = False
            w["tensioner"] = True               # (task 0762: a free end runs straight on off them)
        rows[k:k] = ins
        k += len(ins)
        grips.append((k, entry, exit_))
        nxt = rows[k:]
        rows[k:k] = [w for w in outs if not any(w["part"] == n["part"] for n in nxt)]
        done += len(ins) + len(outs)
    if end is None:
        return _free_route(scene, rows, a_point, on_drum, grips, cable_r), rows, on_drum
    path, _sides, _a = _route(a_point, rows, b_point, on_drum, grips)
    return path, rows, on_drum


def _tube_points(path) -> np.ndarray:
    """The drawn route's points as the tube is made from them: without repeats – a wheel the cable does not go round
    (lifted off, or a wrap of nothing: a roller in line) keeps its points in one place (task 0532b)."""
    pts = np.asarray(path.points, dtype=float)
    if len(pts) < 2:
        return pts
    keep = np.r_[True, np.linalg.norm(np.diff(pts, axis=0), axis=1) > 1e-7]
    return pts[keep]


CUT_DEPTH = 0.001                       # m: a drawn route that runs deeper than this into a part nobody clicked is
#                                         refused, naming that part (task 0715)
TENSIONER_WORDS = ("TENSIONER", "SPANNER", "SPANNVORRICHTUNG", "LINEAR WINCH")   # an assembly named so


def _home_of(ob):
    """The nearest assembly above ``ob`` in the CAD structure – the empties a joint puts in between are skipped (None:
    it sits right under its model's root)."""
    p = build.logical_parent(ob) if ob is not None else None
    if p is None or p.get(build.PROP_KIND) != "assembly" or p.get(build.PROP_ROOT):
        return None
    return p


def _below(home, maps=None) -> list:
    """Every object below ``home`` (joint empties and what they carry included), from one parent map."""
    from . import tree_maps
    return (maps or tree_maps.reading()).children_recursive(home)


def _tensioner_of(ob):
    """The assembly above ``ob`` named like a tensioner (None: it is in none)."""
    p = build.logical_parent(ob) if ob is not None else None
    while p is not None and p.get(build.PROP_KIND) in ("part", "assembly"):
        if p.get(build.PROP_ROOT):
            return None
        name = str(p.get(build.PROP_NAME, p.name) or "").upper()
        if any(w in name for w in TENSIONER_WORDS):
            return p
        p = build.logical_parent(p)
    return None


def _parts_near(scene, lo, hi) -> list:
    """The model parts whose box may reach the box ``lo`` – ``hi`` (world, m; 1 cm of room), in the scene's order: all
    boxes read in one go – a part by part look at 11,800 parts cost 0.3 s at every changed row of the Lay line window
    (task 0532e). A hidden part's place may be old here: ``cuts_into`` leaves hidden parts out anyway."""
    objs = scene.objects
    n = len(objs)
    if not n:
        return []
    m, box = np.empty(16 * n, np.float32), np.empty(24 * n, np.float32)
    objs.foreach_get("matrix_world", m)
    objs.foreach_get("bound_box", box)
    m, box = m.reshape(n, 4, 4).astype(float), box.reshape(n, 8, 3).astype(float)       # (m: column by column)
    corners = np.einsum("nij,nki->nkj", m[:, :3, :3], box) + m[:, None, 3, :3]
    room = 0.01
    near = ((corners.min(axis=1) <= np.asarray(hi) + room) & (corners.max(axis=1) >= np.asarray(lo) - room)).all(axis=1)
    return [ob for ob in (objs[int(i)] for i in np.flatnonzero(near))
            if ob.get(build.PROP_KIND) == "part" and ob.type == "MESH"]


def cuts_into(scene, path, rows: list, clicked: set, cable_r: float, mounts: dict | None = None,
              free_end: bool = False) -> tuple | None:
    """Task 0715: the first part nobody clicked that a drawn route runs into – (part, how deep (m), how far along the
    route (m)) – or None. The route's middle line is looked at every half radius; a part counts when the cable's skin
    reaches more than ``CUT_DEPTH`` into its mesh. ``clicked``: the names of the parts the route was clicked on (they
    carry it; ``route_clicked``). ``mounts``: name -> [(centre, reach)] – the frames that hold a clicked wheel, left
    alone that near it, and touching up to half the cable's thickness between the wheels on either side
    (``route_mounts``). Hoses, cables, chains, tracks that are made, parts named like a cable,
    drawn objects and hidden parts are not looked at. ``free_end``: the end hangs free – its drop after the last wheel
    only stands for "it goes on from here" and is not looked at."""
    from mathutils.bvhtree import BVHTree
    pts = np.asarray(path.points, dtype=float)
    if free_end and len(path.first) and len(path.counts) == len(path.first):
        pts = pts[:int(path.first[-1]) + max(1, int(path.counts[-1]))]
    if len(pts) < 2:
        return None
    step = max(0.5 * float(cable_r), 0.002)
    seg = np.diff(pts, axis=0)
    length = np.linalg.norm(seg, axis=1)
    out, s_out, s0 = [pts[:1]], [np.zeros(1)], 0.0
    for a, d, n in zip(pts[:-1], seg, length):
        k = max(1, int(math.ceil(n / step)))
        t = np.arange(1, k + 1, dtype=float) / k
        out.append(a + d * t[:, None])
        s_out.append(s0 + n * t)
        s0 += float(n)
    samples, along = np.concatenate(out), np.concatenate(s_out)
    lo, hi = samples.min(axis=0) - cable_r, samples.max(axis=0) + cable_r
    from . import drawn as _drawn
    from . import tracks as _tracks
    skip = set(clicked) | {ob.name for ob in flex.flex_parts(scene)} | {ob.name for ob in cable_parts(scene)} | \
        {ob.name for ob in _tracks.track_parts(scene)} | {ob.name for ob in candidates(scene)}
    mounts = mounts or {}
    worst = None
    for ob in _parts_near(scene, lo, hi):
        if ob.name in skip or ob.get(build.PROP_EXCLUDED) or _drawn.is_drawn(ob) or not len(ob.data.vertices):
            continue
        try:
            if not ob.visible_get():
                continue
        except (AttributeError, ReferenceError, RuntimeError):
            continue
        w = _world(ob)
        box = _at(w, np.array([tuple(c) for c in ob.bound_box], dtype=float))
        blo, bhi = box.min(axis=0) - cable_r, box.max(axis=0) + cable_r
        if not ((blo <= hi) & (bhi >= lo)).all():
            continue
        near = np.flatnonzero(((samples >= blo) & (samples <= bhi)).all(axis=1))
        if not len(near):
            continue
        verts, tris = flex._mesh_arrays(ob.data)
        if not len(tris) or len(tris) > HUGE:
            continue
        tree = BVHTree.FromPolygons([tuple(v) for v in verts], [tuple(t) for t in tris], all_triangles=True)
        inv = np.linalg.inv(w)
        local = _at(inv, samples[near])
        held = mounts.get(ob.name, ())
        for k, q in zip(near, local):
            if any(float(np.linalg.norm(samples[k] - c)) < reach for c, reach, _s0, _s1 in held):
                continue
            limit = max(CUT_DEPTH, 0.5 * cable_r) if any(s0 <= along[k] <= s1 for _c, _r, s0, s1 in held) \
                else CUT_DEPTH
            hit, normal, _i, _d = tree.find_nearest(Vector(q))
            if hit is None:
                continue
            at = _at(w, np.array(hit, dtype=float))
            d = float(np.linalg.norm(samples[k] - at))
            if d >= cable_r:
                continue
            rel = np.asarray(q, dtype=float) - np.array(hit, dtype=float)
            facing = float(rel @ np.array(normal, dtype=float)) / max(float(np.linalg.norm(rel)), 1e-12)
            # inside only when the point lies straight below a face (beside a sharp edge the nearest face's normal
            # can point away: CLAUDE.md §8, the clash check's knife edge)
            depth = cable_r + d if facing < -0.999 else cable_r - d
            if depth > limit and (worst is None or along[k] < worst[2]):
                worst = (ob, depth, float(along[k]))
                break
    return worst


def route_clicked(rows: list, start_part, end_part, on_drum: bool) -> set:
    """The names of the parts a drawn route rests on (``cuts_into`` leaves them alone): every wheel's, the start's and
    the end's – and when it starts on a drum or carousel, the parts of the assembly that turns with it (its flanges,
    rim fence and core: the cable leaves over them)."""
    out = {r["part"].name for r in rows if r.get("part") is not None}
    for ob in (start_part, end_part):
        if ob is not None:
            out.add(ob.name)
    home = _home_of(start_part) if on_drum and start_part is not None else None
    if home is not None:
        out.update(o.name for o in _below(home))
    return out


MOUNT_ROOM = 1.0          # m beyond a clicked wheel's diameter where the frame holding it may come near the cable


def route_mounts(rows: list, path=None) -> dict:
    """The parts of the assembly that holds each clicked wheel (an A-frame's cheeks round its sheave) -> [(the wheel's
    centre, how near it they are left alone, the stretch along the route (m) from the wheel before to the wheel after
    it, where they may touch the cable up to half its thickness)]: the cable comes close to them near the wheel."""
    out: dict = {}
    first = np.asarray(getattr(path, "first", ()), dtype=int)
    s = np.asarray(getattr(path, "s", ()), dtype=float)
    span = len(first) == len(rows) and len(s)
    from . import tree_maps
    maps = tree_maps.Maps()
    for i, r in enumerate(rows):
        ob, home = r.get("part"), _home_of(r.get("part")) if r.get("part") is not None else None
        if home is None or r.get("centre") is None:
            continue
        reach = 2.0 * float(r.get("radius") or 0.0) + MOUNT_ROOM
        s0 = float(s[first[i - 1]]) if span and i > 0 else 0.0
        s1 = float(s[first[i + 1]]) if span and i + 1 < len(rows) else (float(s[-1]) if span else 0.0)
        for o in _below(home, maps):
            if o is not ob:
                out.setdefault(o.name, []).append((np.asarray(r["centre"], dtype=float), reach, s0, s1))
    return out


def check_route(scene, start: dict, wheels: list, end=None, diameter: float = 0.0, replace=None) -> str:
    """Task 0715: what ``draw_cable`` would refuse for these clicks, worked out without making anything ('' = it can
    be drawn as far as the route goes; the read-back of the drawn cable may still refuse). Draw cable route asks it
    before it ends the pick, so a refused route keeps its clicks."""
    return route_check(scene, start, wheels, end, diameter, replace)[0]


def route_check(scene, start: dict, wheels: list, end=None, diameter: float = 0.0, replace=None) -> tuple:
    """(``check_route``'s words, None or the way out) – {"index", "part", "name"} (``route_help.other_side``): the one
    wheel that is passed on the wrong side (task 0851e). The words then name that wheel, not the part the cable runs
    into because of it."""
    from . import route_help
    cable_r = 0.5 * float(diameter or DRAWN_DIAMETER)
    wheels = list(wheels or [])

    def lay(start_, wheels_):
        """(the route's length, its rows, path, starts on a drum, what it runs into)."""
        path, rows, on_drum = _lay(scene, dict(start_), wheels_, end, cable_r)
        clicked = route_clicked(rows, start_["part"], (end or {}).get("part"), on_drum)
        clicked |= {replace.name} if replace is not None else set()     # the simplified CAD part it replaces
        return path, rows, on_drum, cuts_into(scene, path, rows, clicked, cable_r, route_mounts(rows, path),
                                              free_end=end is None)

    def solve(start_, wheels_):
        try:
            path, _rows, _on, cut_ = lay(start_, wheels_)
        except PathError:
            return None
        return float(path.length) if cut_ is None else None

    try:
        path, rows, on_drum, cut = lay(start, wheels)
    except PathError as exc:
        fix = route_help.other_side(scene, start, wheels, end, solve) if start and start.get("part") is not None else None
        return (f"{str(exc).rstrip('.')}. With the cable on the other side of '{fix['name']}' it can.", fix) if fix \
            else (str(exc), None)
    if cut is None:
        return "", None
    words = cut_words(scene, cut, path, rows, _part_name(start["part"]), on_drum)
    ob, depth, s = cut
    tens = _tensioner_of(ob)
    before, _after, _off = _between(path, rows, s, _part_name(start["part"]))
    inside = {o.name for o in _below(tens)} if tens is not None else set()
    if any(r.get("flip") and _part_name(r["part"]) == before for r in rows) or \
            (tens is not None and not any(r["part"].name in inside for r in rows)):
        return words, None                      # (a wheel clicked twice, a tensioner whose rollers were not clicked)
    at = {r["part"].name: float(path.s[int(path.first[i])]) for i, r in enumerate(rows)} \
        if len(path.first) == len(rows) else {}
    fix = route_help.other_side(scene, start, wheels, end, solve, s,
                                [at.get(w[0].name, math.inf) if w[0] is not None else math.inf for w in wheels])
    if fix is None:
        return words, None
    return (f"The cable passes '{fix['name']}' on the wrong side: it would run {ut.mm(depth, 0)} into "
            f"'{_part_name(ob)}'. On the other side of '{fix['name']}' it goes free.", fix)


def cut_words(scene, cut: tuple, path, rows: list, start_name: str, on_drum: bool) -> str:
    """The refusal of a route that runs into a part nobody clicked (``cuts_into``): which part, between which two
    clicks, and what to click there (task 0715)."""
    ob, depth, s = cut
    name = _part_name(ob)
    tens = _tensioner_of(ob)
    home = tens if tens is not None else _home_of(ob)
    hname = _bare(_part_name(home)) if home is not None else ""
    where = f"'{name}'" + (f" (in '{hname}')" if hname and hname != name else "")
    before, after, off = _between(path, rows, s, start_name)
    between = f"{ut.m(off, 1)} after '{before}'" + (f", before '{after}'" if after else "")
    if any(r.get("flip") and _part_name(r["part"]) == before for r in rows):
        # the same wheel clicked twice in a row: the cable passes it on its other side
        return (f"The cable would run {ut.mm(depth, 0)} into {where}, {between}: '{before}' was clicked twice in a "
                f"row, so the cable passes it on its other side. Take the second click on '{before}' back with Backspace, "
                "then go on from there.")
    inside = {o.name for o in _below(tens)} if tens is not None else set()
    if tens is not None and not any(r["part"].name in inside for r in rows):    # (task 0851e: not when they are in)
        what = (f"click the cable rollers between the tracks of '{hname}' – one click on the tensioner takes them "
                "all –")
    else:
        what = f"click the roller or sheave that carries it past '{name}' (or '{before}' again: its other side)"
    return (f"The cable would run {ut.mm(depth, 0)} into {where}, {between}. Go back to '{before}' with Backspace, "
            f"{what} and go on from there.")


def _between(path, rows: list, s: float, start_name: str) -> tuple:
    """(the click before the place ``s`` m along a drawn route, the click after it or '', how far after the first)."""
    starts = [float(path.s[int(path.first[i])]) for i in range(len(rows))] if len(path.first) == len(rows) else []
    before, after, s_before = start_name, "", 0.0
    for i, si in enumerate(starts):
        if si <= s:
            before, s_before = _part_name(rows[i]["part"]), si
        elif not after:
            after = _part_name(rows[i]["part"])
    return before, after, max(0.0, s - s_before)


def _read_back_words(why: str, path, rows: list, start_name: str) -> str:
    """Task 0715 (0665 F1 rows 1, 4): the read-back of a drawn route refused it – say where between the user's clicks
    and what to do, before the read-back's own words ("'a bend' …" are its names, not hers)."""
    m = re.search(r"([\d.]+) m from its start", why)
    where = ""
    if m:
        before, after, off = _between(path, rows, float(m.group(1)), start_name)
        where = f" {ut.m(off, 1)} after '{before}'" + (f", before '{after}'" if after else "")
    names = [_part_name(r["part"]) for r in rows]
    twice = next((n for n in names if f"'{n}' and '{n}' overlap" in why), "")
    # task 0762: "clicked twice" only when it was (a second click on a part passes it on its other side: ``flip``)
    clicked_twice = twice and any(r.get("flip") and _part_name(r["part"]) == twice for r in rows)
    if clicked_twice:
        what = f"'{twice}' was clicked twice in a row with too little room between: take the second click back"
    elif twice:
        what = (f"the cable as drawn reads as two pieces of '{twice}' – it runs on where '{twice}' has no surface: "
                f"click the roller or chute that carries it on after '{twice}', or end it on a part")
    elif "'a bend'" in why or "bend" in why:
        what = ("click each roller or sheave the cable rests on there, in order – rollers in one straight line, a "
                "tensioner (one click on it takes its cable rollers) – or fewer of the rollers that lie in line")
    else:
        what = "click the roller or sheave the cable rests on there, or take the click before it back"
    return f"The route cannot be drawn{where}: {what}. (The app's reason: {why})"


def _bare(name: str) -> str:
    """An assembly's name as the user says it: 'TENSIONER.ASM' -> 'TENSIONER'."""
    return re.sub(r"\.(ASM|IAM|SLDASM)$", "", str(name or ""), flags=re.IGNORECASE)


STRAIGHT_ROUNDS = 4             # task 0762: a free end straight on from a roller: the heading read again this often
DRUM_WORDS = ("DRUM", "TROMMEL", "REEL", "HASPEL", "WINCH", "LIER", "WINDE", "CAPSTAN", "KAAPSTANDER", "SPOOL")
SURFACE_GAP = math.radians(30.0)  # task 0762: a gap this wide between a chute's surface points ends its curve


def _drum_named(ob) -> bool:
    """``ob`` or an assembly above it is named like a drum, reel or winch (a free end hangs off it as off a sheave)."""
    p = ob
    while p is not None and p.get(build.PROP_KIND) in ("part", "assembly"):
        name = str(p.get(build.PROP_NAME, p.name) or "").upper()
        if any(w in name for w in DRUM_WORDS):
            return True
        p = p.parent
    return False


def _grooved(ob, centre, radius: float, cable_r: float) -> bool:
    """A wall or flange beside the cable on both sides of where it sits on ``ob`` (``centre`` = the point on the axis
    in the cable's plane, ``radius`` = the cable's middle there): a sheave's groove – then a free end hangs off it as off
    a sheave (task 0762). A plain barrel (a roller, a drum) has none. The walls are looked for as far out as a groove
    goes on a wheel of that size (a sixth of its radius, at least 1.5 cable radii): a thin cable in a wide groove is
    still in a groove, a roller's flanges at its far ends are not one."""
    got = _axis_k(ob, centre)
    if got is None:
        return False
    e, k = got
    w = _world(ob)
    origin, axis = _at(w, e.axes[k, :3]), _unit(w[:3, :3] @ e.d[k])
    verts, tris = flex._mesh_arrays(ob.data)
    vw = _at(w, verts)
    at = float((np.asarray(centre, dtype=float) - origin) @ axis)
    here = float(P.surface_radius(vw, tris, origin, axis, at, 0.5 * cable_r))
    if here <= 0.0:
        here = float(radius) - cable_r
    rise = max(0.3 * cable_r, 0.002)
    reach = max(1.5 * cable_r, float(radius) / 6.0)
    offs = np.linspace(1.5 * cable_r, reach, 6) if reach > 1.5 * cable_r else np.array([1.5 * cable_r])
    for s in (-1.0, 1.0):
        if not any(float(P.surface_radius(vw, tris, origin, axis, at + s * d, 0.5 * cable_r)) > here + rise
                   for d in offs):
            return False
    return True


def leave_kind(w: dict, on_drum: bool = False) -> str:
    """Task 0762: how a free end leaves the wheel ``w`` (a row of ``_lay``): "hang" – off a sheave (a groove), a drum or
    a wheel lying flat it hangs straight down, a quarter turn round it, as before –; "chute" – off a curve that is not
    round all the way it follows the surface as far as it goes, at most that quarter turn, then runs straight on –;
    "straight" – off a roller (round all the way, no groove: a deck roller, a tensioner's cable roller) it runs
    straight on in the line of the cable."""
    if on_drum or abs(float(np.asarray(w["axis"], float)[2])) > 0.9:
        return "hang"
    if not w.get("full"):
        return "hang" if w.get("flip") else "chute"     # (clicked twice: passed on the side it has no surface)
    if w.get("tensioner") or _tensioner_of(w.get("part")) is not None:
        return "straight"
    if w.get("grooved", True) or _drum_named(w.get("part")):
        return "hang"
    return "straight"


def _plane(w: dict, side: int) -> tuple:
    """(e0, sigma) of a free end's wheel: e0 = the unit vector from the centre to where the cable hangs straight down
    off it (on ``side``), sigma = the cable's way round the axis there (+1 / -1: travel = sigma * axis x e)."""
    up = np.array((0.0, 0.0, 1.0))
    axis = _unit(np.asarray(w["axis"], dtype=float))
    across = np.cross(axis, up)
    if float(np.linalg.norm(across)) < 1e-6:
        across = np.cross(axis, (1.0, 0.0, 0.0))
    e0 = _unit(across) * side
    sigma = 1.0 if float(np.cross(axis, e0) @ -up) >= 0.0 else -1.0
    return e0, sigma


def _psi(w: dict, e0, sigma: float, v) -> float:
    """The angle (rad) of the radial direction ``v`` past ``e0`` in the cable's way round (negative: before it)."""
    axis = _unit(np.asarray(w["axis"], dtype=float))
    v = np.asarray(v, dtype=float)
    v = v - axis * float(v @ axis)
    return math.atan2(sigma * float(axis @ np.cross(e0, v)), float(e0 @ v))


def _at_psi(w: dict, e0, sigma: float, psi: float) -> tuple:
    """(the cable's middle, its way on (unit)) at ``psi`` past ``e0`` round the wheel ``w``."""
    axis = _unit(np.asarray(w["axis"], dtype=float))
    e = _turned(e0, np.zeros(3), axis, sigma * psi)
    return np.asarray(w["centre"], dtype=float) + e * float(w["radius"]), _unit(sigma * np.cross(axis, e))


def surface_end(w: dict, e0, sigma: float, cable_r: float):
    """Task 0762: how far (rad past ``e0``, in the cable's way round) the clicked part's surface carries the cable –
    the furthest point of its round surface, in one piece with where it was clicked, at the cable's place along the
    axis. None when the part's mesh shows no such surface."""
    ob = w.get("part")
    if ob is None or getattr(ob, "data", None) is None:
        return None
    verts, tris = flex._mesh_arrays(ob.data)
    if not len(verts) or not len(tris):
        return None
    vw = _at(_world(ob), verts)
    centre, axis = np.asarray(w["centre"], dtype=float), _unit(np.asarray(w["axis"], dtype=float))
    rel = vw - centre
    along = rel @ axis
    flat = rel - np.outer(along, axis)
    rho = np.linalg.norm(flat, axis=1)
    floor = float(w["radius"]) - float(cable_r)
    on = np.abs(rho - floor) < max(0.35 * cable_r, 0.004)
    a = along[tris]
    # the faces of the surface under the cable: all three corners on its radius, across the cable's place on the axis
    faces = on[tris].all(axis=1) & (a.min(axis=1) <= 1e-6) & (a.max(axis=1) >= -1e-6)
    near = np.unique(tris[faces].reshape(-1))
    if len(near) < 2:
        return None
    psi = np.array([_psi(w, e0, sigma, v) for v in flat[near]])
    hit = _psi(w, e0, sigma, np.asarray(w.get("hit", centre), dtype=float) - centre)
    d = np.sort(np.mod(psi - hit + math.pi, 2.0 * math.pi) - math.pi)       # from the click, -pi .. pi
    k = int(np.searchsorted(d, 0.0))
    reach = 0.0
    for v in d[k:]:
        if v - reach > SURFACE_GAP:
            break
        reach = float(v)
    if k > 0 and -float(d[k - 1]) > SURFACE_GAP and reach == 0.0:
        return None                             # (nothing round on either side of the click)
    return hit + reach


def _free_end(rows: list, a_point, on_drum: bool, before=None, heading=None, cable_r: float = 0.0) -> np.ndarray:
    """Where a free end lies after the last wheel. Task 0532b (F1): the side the cable passes comes from the way the
    cable arrives (the stop before it) and the click, and ``flip`` turns only it. Task 0762: the end goes on the way
    the cable runs there (``leave_kind``): off a sheave or a drum ``FREE_DROP`` below the wheel, straight down from
    where it leaves it (as before); off a chute whose curve stops before that, straight on from where its surface ends;
    off a roller straight on in the line of the cable (``heading``: the way it comes in, else from ``before`` – the
    stop before the wheel)."""
    last = rows[-1]
    up = np.array((0.0, 0.0, 1.0))
    if len(rows) == 1 and on_drum:                      # off a drum alone: the drum decides its way round itself
        side = -1 if last["flip"] else 1
    else:
        if before is None:
            before = rows[-2]["centre"] if len(rows) > 1 else np.asarray(a_point, dtype=float)
        come = np.asarray(last["centre"], dtype=float) - np.asarray(before, dtype=float)
        side = P._side(last["hit"], last["centre"], last["axis"], _unit(come)) or 1
        if last["flip"]:
            side = -side
        last["side"] = side                             # (``_route`` takes this side: it is where the end hangs)
    e0, sigma = _plane(last, side)
    hang = last["centre"] - up * (last["radius"] + FREE_DROP) + e0 * last["radius"]
    if "grooved" not in last and last.get("full") and last.get("part") is not None:
        last["grooved"] = _grooved(last["part"], last["centre"], last["radius"], cable_r or 0.5 * DRAWN_DIAMETER)
    kind = leave_kind(last, on_drum and len(rows) == 1)
    if kind == "hang":
        return hang
    come = np.asarray(heading if heading is not None else
                      np.asarray(last["centre"], dtype=float) - np.asarray(before, dtype=float), dtype=float)
    axis = _unit(np.asarray(last["axis"], dtype=float))
    flat = come - axis * float(come @ axis)
    if float(np.linalg.norm(flat)) < 1e-9:
        return hang
    psi_in = _psi(last, e0, sigma, sigma * np.cross(_unit(flat), axis))     # where the incoming straight touches
    if kind == "straight":
        psi = psi_in
    else:
        end = surface_end(last, e0, sigma, cable_r or 0.5 * DRAWN_DIAMETER)
        if end is None or end >= -1e-6:
            return hang                                 # (the chute carries it the whole quarter turn: as before)
        psi = max(psi_in, end)
    p, t = _at_psi(last, e0, sigma, psi)
    return p + t * FREE_DROP


def _free_route(scene, rows: list, a_point, on_drum: bool, grips: list, cable_r: float):
    """Task 0762: the path of a drawn route that ends free – after a tensioner's grip straight on from its exit, after
    a roller straight on in the line the cable comes in (read from the path and solved again until it stands), else as
    ``_free_end`` says. Raises PathError."""
    if grips and grips[-1][0] >= len(rows):             # the grip is the last stop: on out of its mouth
        _k, entry, exit_ = grips[-1]
        u = _unit(np.asarray(exit_, dtype=float) - np.asarray(entry, dtype=float))
        return _route(a_point, rows, np.asarray(exit_, dtype=float) + u * FREE_DROP, on_drum, grips)[0]
    before = None
    if grips and grips[-1][0] == len(rows) - 1:         # (a grip just before the last wheel: its exit comes before it)
        before = np.asarray(grips[-1][2], dtype=float)
    b_point = _free_end(rows, a_point, on_drum, before=before, cable_r=cable_r)
    path = _route(a_point, rows, b_point, on_drum, grips)[0]
    if leave_kind(rows[-1], on_drum and len(rows) == 1) == "hang":
        return path
    for _round in range(STRAIGHT_ROUNDS):
        heading = _incoming(path)
        if heading is None:
            break
        again = _free_end(rows, a_point, on_drum, before=before, heading=heading, cable_r=cable_r)
        if float(np.linalg.norm(again - b_point)) < 1e-6:
            break
        b_point = again
        path = _route(a_point, rows, b_point, on_drum, grips)[0]
    return path


def _incoming(path):
    """The way a solved path comes in to its last wheel (unit), or None."""
    first = np.asarray(getattr(path, "first", ()), dtype=int)
    pts = np.asarray(path.points, dtype=float)
    if not len(first) or int(first[-1]) < 1:
        return None
    k = int(first[-1])
    d = pts[k] - pts[k - 1]
    j = k - 1
    while float(np.linalg.norm(d)) < 1e-9 and j > 0:   # (repeated points where a wheel is only touched)
        j -= 1
        d = pts[k] - pts[j]
    return _unit(d) if float(np.linalg.norm(d)) > 1e-9 else None


CAROUSEL_UP = math.cos(math.radians(25.0))      # task 0532b: a carousel's axis is this close to straight up
CAROUSEL_WORDS = ("CAROUSEL", "CARROUSEL", "KARUSSELL", "TURNTABLE", "DRAAITAFEL", "DREHTELLER", "COIL", "SPOOL",
                  "HASPEL", "WOUND")   # in the clicked part's name or an assembly above it: a flat top click starts on it


def _carousel_named(ob) -> bool:
    p = ob
    while p is not None and p.get(build.PROP_KIND) in ("part", "assembly"):
        name = str(p.get(build.PROP_NAME, p.name) or "").upper()
        if any(w in name for w in CAROUSEL_WORDS):
            return True
        p = p.parent
    return False


def _coil_top(scene, ob, start: dict, cable_r: float):
    """Task 0532b: a click on the flat top of a carousel's coil (or turntable) starts the cable on it, at the turn
    clicked: a wheel row as ``_wheel_at`` gives it – the cable's middle half a diameter below the face, at the
    click's distance from the axis – or None when ``ob`` is no part round all the way about an axis that stands up
    along the clicked face's normal, or neither it nor an assembly above it is named like a carousel or a coil
    (``CAROUSEL_WORDS``: a flat face of a round post stays a plain start)."""
    if ob is None or ob.type != "MESH" or ob.get(build.PROP_KIND) != "part" or ob.get("fr_drawn"):
        return None
    if not _carousel_named(ob):
        return None
    normal = np.asarray(start.get("dir", (0.0, 0.0, 0.0)), dtype=float)
    if float(np.linalg.norm(normal)) < 1e-9 or float(_unit(normal)[2]) < CAROUSEL_UP:
        return None
    got = _axis_k(ob, None)
    if got is None:
        return None
    e, k = got
    found = e.axes[k, :3], e.d[k]
    w = _world(ob)
    origin, axis = _at(w, found[0]), _unit(w[:3, :3] @ found[1])
    if abs(float(axis @ _unit(normal))) < CAROUSEL_UP:
        return None
    if not e.full[k]:
        return None
    hit = np.asarray(start.get("hit", start["point"]), dtype=float)
    mid = hit - _unit(normal) * cable_r
    rel = mid - origin
    along = float(rel @ axis)
    rho = float(np.linalg.norm(rel - axis * along))
    if rho < 2.0 * cable_r:
        return None
    return {"part": ob, "centre": origin + axis * along, "axis": axis, "radius": rho, "full": True, "hit": mid,
            "flip": False}


EASE = 8                                # task 0409: points on each end of a straight where it eases into a groove

ROUTE = "fr_route"                      # on a drawn cable item: its clicks, each in its part's coordinates (json)


def _route_local(ob, p) -> list:
    m = np.linalg.inv(np.array(ob.matrix_world, dtype=float))
    return [float(x) for x in m[:3, :3] @ np.asarray(p, dtype=float) + m[:3, 3]]


def _route_local_dir(ob, d) -> list:
    m = np.linalg.inv(np.array(ob.matrix_world, dtype=float))
    return [float(x) for x in m[:3, :3] @ np.asarray(d, dtype=float)]


def _route_world(ob, p, direction=False) -> np.ndarray:
    m = np.array(ob.matrix_world, dtype=float)
    v = m[:3, :3] @ np.asarray(p, dtype=float)
    return v if direction else v + m[:3, 3]


def _store_route(item, start: dict, wheels: list, end) -> None:
    """Keep the clicks of a drawn route in their parts' own coordinates (task 0298: a model update lays it again)."""
    def spot(sp):
        ob = sp["part"]
        return {"uid": _uid(ob), "point": _route_local(ob, sp["point"]), "dir": _route_local_dir(ob, sp["dir"]),
                "hit": _route_local(ob, sp.get("hit", sp["point"])), "round": bool(sp.get("round")),
                "flip": bool(sp.get("flip")), "diameter": float(sp.get("diameter", 0.0))}
    data = {"start": spot(start), "end": spot(end) if end is not None else None,
            "wheels": [{"uid": _uid(ob), "hit": _route_local(ob, hit), "flip": bool(flip)} for ob, hit, flip in wheels
                       if ob is not None]}
    if all(x["uid"] for x in [data["start"]] + data["wheels"] + ([data["end"]] if data["end"] else [])):
        item[ROUTE] = json.dumps(data)


def route_clicks(data, find_part):
    """Turn a drawn route's stored clicks back into the picks accepted by draw_cable."""
    def spot(d):
        ob = find_part(d["uid"])
        if ob is None:
            return None
        return {"part": ob, "point": _route_world(ob, d["point"]), "dir": _route_world(ob, d["dir"], True),
                "hit": _route_world(ob, d["hit"]), "round": d["round"], "flip": d["flip"], "diameter": d["diameter"]}
    start = spot(data["start"])
    end = spot(data["end"]) if data.get("end") else None
    wheels = []
    for w in data["wheels"]:
        ob = find_part(w["uid"])
        if ob is None:
            return None
        wheels.append((ob, _route_world(ob, w["hit"]), w["flip"]))
    if start is None or (data.get("end") and end is None):
        return None
    return start, wheels, end


def relay(scene, item, find_part=None) -> bool:
    """Lay a drawn cable's route again from its clicks, on the parts as they are now (task 0298: after a model update
    moved a sheave, the route goes over it where it is now; 0240 kept it as clicked). ``find_part(uid)``: the part of
    a click (default: by its part ID in the scene). Its tube is drawn anew and read again as at drawing; the cable's
    settings stay. False when it has no clicks kept (drawn before) or a clicked part is gone. Raises PathError."""
    raw = item.get(ROUTE)
    if not raw or not _alive(scene, item.part):
        return False
    data = json.loads(raw)
    find_part = find_part or (lambda uid: next((o for o in scene.objects if o.get(build.PROP_UID) == uid), None))

    picked = route_clicks(data, find_part)
    if not picked:
        return False
    start, wheels, end = picked
    from . import drawn
    r = 0.5 * float(item.diameter or DRAWN_DIAMETER)
    path, _rows, _on = _lay(scene, start, wheels, end, r)
    drawn.set_tube(item.part, _tube_points(path), r)
    read_cad(scene, item, item.part, update=True)
    return True


def draw_cable(scene, start: dict, wheels: list, end: dict | None = None, name: str = "", joint: str = "",
               look: str = "ROPE", diameter: float = 0.0, replace=None, wind: bool = False) -> tuple:
    """A cable whose route the user clicked: ``start`` (``drawn.spot`` of the click: on a drum or carousel – a part
    round all the way – the cable starts on it and wraps it; else at that point), ``wheels`` = [(part, the point
    clicked (world), flip)] in order – sheaves, rollers, drums, chutes; the cable passes on the side clicked, ``flip``
    the other –, ``end`` (a spot: the cable ends there; None: a free end hanging ``FREE_DROP`` below the last wheel).
    The route is solved as a tight cable (``core/paths.solve``), drawn as the app's own object and read like a CAD
    cable (``read_cad``): it runs, turns its wheels and pays out as one. ``wind``: a drum at the start also gets its
    layers (4 Motion > Drums and carousels); a carousel always does (task 0532b: clicked on its coil's top, it turns as
    a whole, and a loading arm whose guide the cable runs over follows the turn paid out). Returns (item, notes).
    Raises PathError; nothing stays."""
    cable_r = 0.5 * float(diameter or DRAWN_DIAMETER)
    from . import drawn
    if start is None or start.get("part") is None:
        raise PathError("Click where the cable starts: a drum, the top of a carousel's coil, or a point on a part.")
    path, rows, on_drum = _lay(scene, start, wheels, end, cable_r)
    clicked = route_clicked(rows, start["part"], (end or {}).get("part"), on_drum)
    clicked |= {replace.name} if replace is not None else set()     # the simplified CAD part it replaces
    cut = cuts_into(scene, path, rows, clicked, cable_r, route_mounts(rows, path), free_end=end is None)
    if cut is not None:                         # task 0715: through a part nobody clicked (a tensioner's track)
        raise PathError(cut_words(scene, cut, path, rows, _part_name(start["part"]), on_drum))
    if on_drum and abs(float(rows[0]["axis"][2])) > CAROUSEL_UP:
        wind = True                             # task 0532b: a carousel clicked first always gets its layers
    item = add_cable(scene, name or "Cable 1", joint)
    iname = item.name
    with _quiet(item):
        item.look = look
        item.drawn = True
    item["look_was"] = look
    _store_route(item, start, list(wheels or []), end)
    part = drawn.make_object(scene, "CABLE", iname, _tube_points(path), cable_r)
    with _quiet(find(scene, iname)):
        find(scene, iname).part = part          # (so that removing it on a failure takes the object too)
    early = []
    made = _carousel_joint(scene, rows[0]) if on_drum and wind else ""
    if made:
        early.append(f"Joint '{made}' made: the carousel turns as a whole")
    if replace is not None:                     # first: the CAD cable lies where the drawn one is read
        try:
            drawn.replace(scene, find(scene, iname), replace)
        except drawn.DrawError as exc:
            early.append(str(exc))
    try:
        notes = read_cad(scene, find(scene, iname), part, starts=_tube_points(path)[0])
    except Exception as exc:
        it = find(scene, iname)
        if it is not None:
            remove(scene, index_of(scene, it))
        drawn.delete_object(part)
        if made and joints.find(scene, made) is not None:
            joints.remove(scene, joints.find(scene, made))
        if isinstance(exc, PathError):          # task 0715: say it between the clicks, not the read-back's contacts
            raise PathError(_read_back_words(str(exc), path, rows, _part_name(start["part"]))) from None
        raise
    notes = notes + early
    item = find(scene, iname)
    if on_drum and wind:
        from . import spool as _spool
        kind = "CAROUSEL" if abs(float(rows[0]["axis"][2])) > 0.9 else "DRUM"
        spool_part, coil = _spool_parts(scene, kind, rows[0]["part"])
        # task 0532b: the spool's tables and the loading arm's in one scene update (each table alone updates the
        # whole scene); only the spool's chain is read, in its CAD pose
        with joints._batch(scene, objs=[spool_part] + ([coil] if coil is not None else [])):
            try:
                sp = _spool.add(scene, kind, spool_part, iname, coil=coil)
            except Exception as exc:            # noqa: BLE001 - the cable stays; the drum turns with it as a wheel
                notes.append(_spool.no_layers(scene, rows[0]["part"], exc))
            else:
                notes += _spool_followers(scene, sp, iname)
        # task 0532d: drawn again on its spool – the joint at the cable's start, and the bend notes with the
        # spool's inner turns (read before the spool took the start they missed them)
        item = find(scene, iname)
        again = _rebuild(scene, item)
        notes = [n for n in notes if "smallest bend" not in n] + [n for n in again if "smallest bend" in n]
        try:
            place_joint(scene, find(scene, iname), shape_now(scene, find(scene, iname)))
        except Exception as exc:                # noqa: BLE001 - the cable stands; its joint stays where it was made
            print("Fresing Render: the cable's joint not placed:", exc)
    return find(scene, iname), notes


def ask_what_turns(context, item) -> bool:
    """Task 0845b: a cable was just drawn from a drum whose joint the app made: asks what the app is not sure of."""
    from . import ops_winch, spool as _spool
    scene = context.scene
    sp = _spool.of_cable(scene, item)
    if sp is not None:
        name = sp.joint if sp.made_joint and sp.kind == "DRUM" else ""
    else:
        first = item.contacts[0] if len(item.contacts) and item.a_kind == "WHEEL" else None
        name = first.joint if first is not None and first.made_joint else ""
    return bool(name) and ops_winch.ask_later(context, name)


def _carousel_joint(scene, row: dict) -> str:
    """Task 0532b: a carousel the cable starts on turns as a whole – turntable, core, rim and coil. When no rotate
    joint turns the clicked part yet, one is made on the assembly it is in (not on the clicked coil alone, as a
    sheave's own joint would be); a drum (axis lying) keeps the old way (its joint is made with the cable's other
    joints). Returns the new joint's name ('' = none made)."""
    from . import spool as _spool
    ob = row["part"]
    if abs(float(row["axis"][2])) <= 0.9 or _spool._turning_joint(scene, ob) is not None:
        return ""
    asm = ob.parent if ob.parent is not None and ob.parent.get(build.PROP_KIND) == "assembly" and \
        not ob.parent.get(build.PROP_ROOT) else None
    if asm is None:
        return ""
    base = str(asm.get(build.PROP_NAME, asm.name) or "Carousel").replace(".ASM", "").strip().capitalize()
    name = joints.unique_name(scene, f"{base} turn")
    try:
        with joints._batch(scene, objs=[asm]):
            joints.create(scene, "ROTATE", [asm], Vector(row["centre"]), Vector(row["axis"]), name=name)
    except RuntimeError:
        return ""
    return name


def _spool_parts(scene, kind: str, ob) -> tuple:
    """(the part the spool is set up on, its coil): a click on a carousel's coil sets the carousel up on its
    turntable – the lowest other part that turns with it – with the clicked part as its coil (task 0532b)."""
    from . import spool as _spool
    if kind != "CAROUSEL" or not _spool._is_coil(ob):
        return ob, None
    j = _spool._turning_joint(scene, ob)
    if j is None:
        return ob, None
    up = _unit(_world(j.frame)[:3, 2]) if j.frame is not None else np.array((0.0, 0.0, 1.0))
    best = None
    for o in _spool._turning_parts(scene, j):
        if o == ob or _spool._is_coil(o) or o.type != "MESH" or not len(o.data.vertices):
            continue
        v, _t = flex._mesh_arrays(o.data)
        top = float((_at(_world(o), v) @ up).max())
        if best is None or top < best[0]:
            best = (top, o)
    return (best[1], ob) if best is not None else (ob, None)


def _spool_followers(scene, sp, iname: str) -> list[str]:
    """Task 0532b: a loading arm (or a level wind) that carries the cable's first guide after the spool follows the
    layer by itself – a rotate joint about an axis parallel to the carousel's (or a slide joint along the drum),
    above the guide's part, not the guide's own turning joint. Returns notes."""
    from . import spool as _spool
    it = find(scene, iname)
    sj = _spool._joint(scene, sp)
    if it is None or sj is None or sj.frame is None:
        return []
    turning = {o.name for o in _spool._turning_parts(scene, sj)}
    on = set(_spool._on_spool(scene, it, sj, turning))
    first = next((c for i, c in enumerate(it.contacts) if i not in on and c.part is not None), None)
    if first is None:
        return []
    axis = _unit(_world(sj.frame)[:3, 2])
    chain = []
    p = first.part.parent
    while p is not None:
        chain.append(p)
        p = p.parent
    have = {f.joint for f in sp.followers}
    notes = []
    guide = first.joint
    for name in [x.name for x in scene.fresing.joints]:     # (add_follower may change the list)
        j = joints.find(scene, name)
        if j is None or j.motion is None or j.frame is None or j.motion not in chain or name in have or name == guide:
            continue
        if j.kind not in ("ROTATE", "SLIDE") or (j.kind == "SLIDE" and sp.kind != "DRUM"):
            continue
        if abs(float(_unit(_world(j.frame)[:3, 2]) @ axis)) < 0.999:
            continue
        try:
            mode = _spool.add_follower(scene, _spool.find(scene, sp.name), name)
        except _spool.SpoolError as exc:
            notes.append(f"'{name}' carries the cable's guide but cannot follow the layer: {exc}")
            continue
        word = {"ARM": "swings its guide over the turn being paid out", "ALONG": "keeps its guide along the turn",
                "ACROSS": "moves along the drum with the wrap"}.get(mode, "follows the layer")
        notes.append(f"'{name}' {word}")
        break
    return notes


def _usual_pitch(look: str, diameter: float) -> float:
    """A look's pitch when none was typed: a rope's lay length, a power cable's stripe distance, a served cable's band
    distance (task 0158: the library's, whatever the diameter)."""
    if look == "SERVED":
        return float(cable_looks.defaults("SERVED")["pitch"])
    return ROPE_LAY * diameter if look == "ROPE" else max(0.1, round(POWER_PITCH * diameter, 2))


def _default_pitch(item) -> float:
    return _usual_pitch(item.look, float(item.diameter))


def _cad_rel(item, memo: dict) -> np.ndarray:
    """(1, K, 4, 4): the carriers as the cable part sees them in the CAD pose."""
    _wheels_, slots, _w, _a, _b = _inputs_of(item)
    inv = np.linalg.inv(_cad(item.part, memo))
    return np.stack([inv @ _cad(sl.carrier, memo) for sl in slots])[None] if slots else np.zeros((1, 0, 4, 4))


def _notes_of_joints(scene, item, memo: dict) -> list:
    """Each turning contact's note: what its own joint does, when the app left it alone. A joint of its own that
    follows nothing yet is the app's to couple. A sheave's own coupling is reported from 0.5 % off the app's
    ratio, a roller's from 2 % (a roller's distance from the cable is read from the facets of two meshes: about
    1 % at Draft). Returns how far off the rollers in between are (shares), for one line of the summary."""
    slightly = []
    for c in item.contacts:
        if c.kind not in TURNING:
            continue
        note = c.note
        j = joints.find(scene, c.joint) if c.joint else None
        if j is None:
            if not note:
                note = "it has no joint: it does not turn"
        elif not c.made_joint:
            a, ja = _joint_axis(c, j, memo)
            ratio = P.wheel_ratio(_ratio_radius(item, c), int(c.side), a, ja, bool(item.reverse))
            mine = _own_ratio(scene, item, j)
            if not j.follows:
                with _quiet(c):
                    c.coupled = True            # its own joint, free: the app makes it follow the cable
                note = ""
            elif c.coupled and mine is not None:
                note = ""                       # task 0768 (item 8): the app's own coupling – _couple keeps its ratio
            elif mine is None:
                top = joints.driver_of(scene, j)
                other = _sharing(scene, item, c, top)
                if other is not None:
                    note = _shared_note(item, c, other, memo)
                else:
                    note = (f"its joint '{j.name}' follows '{top.name if top is not None else j.follows}', not "
                            "this cable: left as it is")
            else:
                tol = RATIO_ROLLER if c.kind == "ROLLER" else RATIO_TOL
                off = abs(abs(mine) - abs(ratio)) / abs(ratio)
                if mine * ratio < 0.0 and off <= tol:
                    note = f"its joint '{j.name}' turns the other way than the cable runs over it: left as it is"
                elif mine * ratio < 0.0 or off > tol:
                    note = (f"its joint '{j.name}' turns {abs(mine):.4f}° per mm of cable, the cable's surface "
                            f"gives {abs(ratio):.4f}° ({(abs(mine) / abs(ratio) - 1.0) * 100.0:+.1f} %): left as "
                            "it is")
                else:
                    note = ""
                    if off > RATIO_TOL:
                        slightly.append(off)
        # task 0768: a cable drawn in the app has no CAD cable – the app lays its line itself, so no gap is said
        if abs(c.gap) > max(GAP_NOTE, 0.02 * item.cad_diameter) and c.kind != "BEND" and not item.drawn:
            gap = f"the CAD cable is drawn {_mmu(abs(c.gap))} {'off' if c.gap > 0.0 else 'into'} it"
            note = f"{note}; {gap}" if note else gap
        if note != c.note:
            with _quiet(c):
                c.note = note
    return slightly


SHARED = "it also carries cable"          # the start of a shared sheave's note (task 0374)


def _sharing(scene, item, c, top):
    """(cable, its contact): the other cable whose speed joint ``top`` turns the part of the contact ``c`` – two
    cables over one sheave (task 0374) –, or None."""
    if top is None:
        return None
    for it in scene.fresing.cables:
        if it.name == item.name or it.joint != top.name:
            continue
        for oc in it.contacts:
            if oc.joint == c.joint and oc.kind in TURNING:
                return it, oc
    return None


def _shared_note(item, c, other, memo: dict) -> str:
    """The note of a sheave or roller two cables run over (task 0374): it turns with the first one; when the two lie
    in one groove (their middles closer along its axis than half their diameters together) they lie in each other."""
    it, oc = other
    note = f"{SHARED} '{it.name}' and turns with it"
    try:
        a = _cad(c.carrier, memo)
        b = _cad(oc.carrier, memo)
        pa = a[:3, :3] @ np.array(c.centre, dtype=float) + a[:3, 3]
        pb = b[:3, :3] @ np.array(oc.centre, dtype=float) + b[:3, 3]
        axis = _unit(a[:3, :3] @ np.array(c.axis, dtype=float))
        apart = abs(float((pa - pb) @ axis))
    except Exception:                           # (a carrier gone: no groove check)
        return note
    if apart < 0.5 * (float(item.diameter) + float(it.diameter)) - 1e-4:
        note += (f"; the two lie in ONE groove ({_mmu(apart)} apart): give each cable its own groove (draw it "
                 "over another groove or sheave)")
    return note


def _hand_over(scene, item) -> None:
    """Before ``item`` is removed: a joint it made that another cable's contact also uses goes to that cable (made
    by it, coupled to its speed) instead of being deleted with it (task 0374: two cables over one sheave)."""
    mine = {c.joint for c in item.contacts if c.joint and (c.made_joint or c.coupled)}
    if not mine:
        return
    for it in scene.fresing.cables:
        if it.name == item.name:
            continue
        took = False
        for oc in it.contacts:
            if oc.joint in mine and oc.kind in TURNING and not (oc.made_joint or oc.coupled):
                made = any(c.made_joint for c in item.contacts if c.joint == oc.joint)
                with _quiet(oc):
                    oc.made_joint, oc.coupled = made, True
                    oc.note = ""
                j = joints.find(scene, oc.joint)
                if j is not None and j.motion is not None and made:
                    j.motion[TAG] = it.name
                for c in item.contacts:         # (not deleted, not uncoupled with the cable that goes)
                    if c.joint == oc.joint:
                        with _quiet(c):
                            c.made_joint = c.coupled = False
                took = True
        if took:
            _couple(scene, it)
        mine = {c.joint for c in item.contacts if c.joint and (c.made_joint or c.coupled)}
        if not mine:
            return


def _summary(scene, item, geo: dict) -> list[str]:
    kinds = {}
    for c in item.contacts:
        kinds[c.kind] = kinds.get(c.kind, 0) + 1
    words = {"BEND": "bend", "ROLLER": "roller", "SHEAVE": "sheave", "CHUTE": "chute", "GRIP": "grip"}
    counts = ", ".join(plural(kinds[k], words[k]) for k in ("SHEAVE", "ROLLER", "CHUTE", "BEND", "GRIP")
                       if kinds.get(k))
    name = label(item)
    drew = "the route as drawn" if item.drawn else "the cable as drawn in CAD"      # task 0768: no CAD cable when drawn
    notes = [f"Cable '{name}': {counts}; Ø {_mmu(item.cad_diameter)}, {ut.m(geo['length'], 2)}; the path is at most "
             f"{_mmu(geo['deviation'])} off {drew}"]
    made = sum(1 for c in item.contacts if c.made_joint)
    took = sum(1 for c in item.contacts if c.coupled and not c.made_joint)
    mine = [c for c in item.contacts if c.kind in TURNING and c.joint and not c.made_joint and not c.coupled]
    with_it = sum(1 for c in mine if _own_ratio(scene, item, joints.find(scene, c.joint)) is not None)
    own = len(mine) - with_it
    if made:
        notes.append(f"Cable '{name}': {plural(made, 'new joint')} so that what it touches turns with it")
    if took:
        notes.append(f"Cable '{name}': {plural(took, 'joint')} you had made now {'follows' if took == 1 else 'follow'} "
                     "the cable")
    if with_it:
        notes.append(f"Cable '{name}': {plural(with_it, 'part')} already {'turns' if with_it == 1 else 'turn'} with "
                     f"'{item.joint}': {'its joint is' if with_it == 1 else 'their joints are'} kept as "
                     f"{'it is' if with_it == 1 else 'they are'}")
    if own:
        notes.append(f"Cable '{name}': {plural(own, 'part')} already had a joint that follows something else: left "
                     f"as {'it is' if own == 1 else 'they are'}")
    slightly = geo.get("slightly") or []
    if slightly:
        n = len(slightly)
        notes.append(f"Cable '{name}': {plural(n, 'roller')} {'turns' if n == 1 else 'turn'} up to "
                     f"{max(slightly) * 100.0:.1f} % off the cable's speed by "
                     f"{'its own joint' if n == 1 else 'their own joints'}: left as "
                     f"{'it is' if n == 1 else 'they are'} (as near as the facets of this import quality let a "
                     "roller be read)")
    if item.moving:
        movers = sorted({c.name for c in _wheels(item) if flex._movers(c.carrier) != flex._movers(item.part)})
        if movers:
            which = ", ".join(repr(m) for m in movers[:4]) + (" …" if len(movers) > 4 else "")
            notes.append(f"Cable '{name}' follows what it lies on when that moves ({which}): Build & play works "
                         "out a shape for every frame")
    odd = [c for c in item.contacts if c.note and not c.note.startswith("the CAD cable is drawn")]
    for c in odd[:8]:
        notes.append(f"Cable '{name}', '{c.name}': {c.note}")
    if len(odd) > 8:
        notes.append(f"Cable '{name}': {plural(len(odd) - 8, 'more contact')} with a note (see the list)")
    gaps = [c for c in item.contacts if "the CAD cable is drawn" in c.note]
    if gaps and not item.drawn:                 # task 0768: only a cable read from CAD has a CAD cable
        worst = max(gaps, key=lambda c: abs(c.gap))
        notes.append(f"Cable '{name}': the CAD cable does not lie exactly on {plural(len(gaps), 'contact')} (at most "
                     f"{_mmu(abs(worst.gap))} {'off' if worst.gap > 0.0 else 'into'} '{worst.name}'); the app "
                     "draws it where CAD drew it")
    return notes


# ---------------------------------------------------------------------------
# the node trees (shared by all cables)
# ---------------------------------------------------------------------------

def _float_at(b, geometry, index, attribute: str):
    """A number attribute of the shapes mesh at a point index."""
    s = b.new("GeometryNodeSampleIndex", data_type="FLOAT", domain="POINT")
    b.link(geometry, s.inputs["Geometry"])
    b.link(index, s.inputs["Index"])
    src = b.new("GeometryNodeInputNamedAttribute", data_type="FLOAT")
    src.inputs["Name"].default_value = attribute
    b.link(flex._sock(src.outputs, "Attribute"), flex._sock(s.inputs, "Value"))
    return flex._sock(s.outputs, "Value")


def _capture(b, geometry, value):
    """Keep a number per point of a curve (it goes along onto the tube made from it)."""
    cap = b.new("GeometryNodeCaptureAttribute", domain="POINT")
    cap.capture_items.new("FLOAT", "Value")
    b.link(geometry, cap.inputs["Geometry"])
    b.link(value, cap.inputs["Value"])
    return cap.outputs["Geometry"], cap.outputs["Value"]


def _build(ng, moving: bool) -> None:
    """The part's shape is replaced by a round tube through its points of the shapes mesh (which are in the
    part's own coordinates), with the attribute the cable looks read. ``moving``: the points of the frame shown;
    else the first ``Count`` points – no Scene Time node, so a frame change does not work the tube out again."""
    b = flex._Nodes(ng)
    gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
    shapes = flex._shapes_geometry(b, gin)
    if moving:
        line, index = flex._line(b, gin, flex._moment(b, gin))
    else:
        mesh = b.new("GeometryNodeMeshLine")
        b.link(gin.outputs["Count"], mesh.inputs["Count"])
        mesh.inputs["Offset"].default_value = (0.0, 0.0, 0.0)
        line, index = mesh.outputs["Mesh"], b.new("GeometryNodeInputIndex").outputs[0]
    place = b.new("GeometryNodeSetPosition")
    b.link(line, place.inputs["Geometry"])
    b.link(flex._sample(b, shapes, index), place.inputs["Position"])
    curve = b.new("GeometryNodeMeshToCurve")                      # a poly line: arcs come as points, lines as two
    b.link(place.outputs[0], curve.inputs["Mesh"])
    path, along = _capture(b, curve.outputs[0], _float_at(b, shapes, index, S_ATTR))
    circle = b.new("GeometryNodeCurvePrimitiveCircle")
    circle.inputs["Resolution"].default_value = SIDES
    b.link(gin.outputs["Radius"], circle.inputs["Radius"])
    profile, share = _capture(b, circle.outputs["Curve"], b.new("GeometryNodeSplineParameter").outputs["Factor"])
    tube = b.new("GeometryNodeCurveToMesh")
    b.link(path, tube.inputs["Curve"])
    b.link(profile, tube.inputs["Profile Curve"])
    tube.inputs["Fill Caps"].default_value = True
    b.link(flex._slot(b, flex._shade(b, store_look_attribute(b, tube.outputs[0], share, along))), gout.inputs[0])


def store_look_attribute(b, geometry, share, along):
    """The tube's point attribute ``fr_cable`` = (cos φ, sin φ, s) from the profile's share of the turn and the
    metres along (the cable looks read it; hoses too since task 0243). Returns the geometry socket."""
    phi = b.new("ShaderNodeMath", operation="MULTIPLY")
    b.link(share, phi.inputs[0])
    phi.inputs[1].default_value = 2.0 * math.pi
    cos, sin = b.new("ShaderNodeMath", operation="COSINE"), b.new("ShaderNodeMath", operation="SINE")
    b.link(phi.outputs[0], cos.inputs[0])
    b.link(phi.outputs[0], sin.inputs[0])
    xyz = b.new("ShaderNodeCombineXYZ")
    b.link(cos.outputs[0], xyz.inputs["X"])
    b.link(sin.outputs[0], xyz.inputs["Y"])
    b.link(along, xyz.inputs["Z"])
    store = b.new("GeometryNodeStoreNamedAttribute", data_type="FLOAT_VECTOR", domain="POINT")
    store.inputs["Name"].default_value = cable_looks.ATTR
    b.link(geometry, store.inputs["Geometry"])
    b.link(xyz.outputs[0], flex._sock(store.inputs, "Value"))
    return store.outputs[0]


def _tree(moving: bool):
    """The shared node tree (still or moving); made (again) when missing or of an older version."""
    name = TREES[bool(moving)]
    ng = bpy.data.node_groups.get(name)
    if ng is not None and ng.get(PART) == VERSION:
        return ng
    if ng is not None:
        ng.name = name + " old"
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng[PART] = VERSION
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for label_, kind_ in _INPUTS:
        ng.interface.new_socket(label_, in_out="INPUT", socket_type=kind_)
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    _build(ng, bool(moving))
    _STATE["inputs"].pop(name, None)
    return ng


def _tree_inputs(ng) -> dict:
    out = _STATE["inputs"].get(ng.name)
    if out is None:
        out = {s.name: s.identifier for s in ng.interface.items_tree
               if getattr(s, "item_type", "SOCKET") == "SOCKET" and s.in_out == "INPUT"}
        _STATE["inputs"][ng.name] = out
    return out


def _drop_unused_trees() -> None:
    for ng in [g for g in bpy.data.node_groups if g.get(PART) is not None and g.users == 0]:
        bpy.data.node_groups.remove(ng)
    _STATE["inputs"].clear()


# ---------------------------------------------------------------------------
# the shapes mesh (one per cable)
# ---------------------------------------------------------------------------

def _shapes(scene, item, create: bool = False):
    ob = item.shapes
    if ob is not None and not _alive(scene, ob):
        ob = None
    if ob is None and create:
        me = bpy.data.meshes.new(f"{SHAPES} {label(item)}")
        me[PART] = True
        ob = bpy.data.objects.new(f"{SHAPES} {label(item)}", me)
        ob[PART] = True
        ob.hide_viewport = ob.hide_render = ob.hide_select = True
        flex._collection(scene).objects.link(ob)
        with _quiet(item):
            item.shapes = ob
    return ob


def _remove_shapes(scene, item) -> None:
    ob = item.shapes
    with _quiet(item):
        item.shapes = None
    if ob is not None and _alive(scene, ob):
        me = ob.data
        bpy.data.objects.remove(ob)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    col = bpy.data.collections.get(flex.COLLECTION)
    if col is not None and not len(col.objects) and not len(col.children):
        bpy.data.collections.remove(col)
    _STATE["arrays"].clear()


def _layout_of(sh) -> tuple:
    """(frames, points per frame, first frame) a shapes mesh holds."""
    if sh is None:
        return 0, 0, 0
    return int(sh.get(_FRAMES, 0)), int(sh.get(_PER, 0)), int(sh.get(_FIRST, 0))


def _write_shapes(scene, item, pts: np.ndarray, s: np.ndarray, first: int) -> None:
    """pts (F, n, 3) in the cable part's coordinates, s (F, n) metres."""
    frames, per = pts.shape[0], pts.shape[1]
    if _shapes(scene, item) is None:
        flex._made_live()                       # (made by a live update: an undo step follows it, task 0682)
    sh = _shapes(scene, item, create=True)
    me = sh.data
    flex.fit_points(me, frames * per, ((S_ATTR, "FLOAT"),))   # the same mesh, never a new one (task 0682, 0670 C4)
    co = np.ascontiguousarray(pts, np.float32)
    along = np.ascontiguousarray(s, np.float32)
    if frames * per:
        me.vertices.foreach_set("co", co.reshape(-1))
        me.attributes[S_ATTR].data.foreach_set("value", along.reshape(-1))
    me.update_tag()
    for key, value in ((_FRAMES, frames), (_PER, per), (_FIRST, int(first))):
        if sh.get(key) != value:
            sh[key] = value
    if sh.parent is not None:
        sh.parent = None
    if sh.matrix_basis != Matrix.Identity(4):
        sh.matrix_basis = Matrix.Identity(4)
    _STATE["arrays"][_k(scene, item)] = (co, along)


def _arrays(scene, item):
    """(points (F, n, 3), s (F, n)) of the cable's shapes mesh, or None."""
    sh = _shapes(scene, item)
    frames, per, _first = _layout_of(sh)
    if sh is None or not frames * per or len(sh.data.vertices) != frames * per or S_ATTR not in sh.data.attributes:
        return None
    hit = _STATE["arrays"].get(_k(scene, item))
    if hit is not None and hit[0].shape == (frames, per, 3):
        return hit
    co = np.empty(frames * per * 3, np.float32)
    sh.data.vertices.foreach_get("co", co)
    along = np.empty(frames * per, np.float32)
    sh.data.attributes[S_ATTR].data.foreach_get("value", along)
    _STATE["arrays"][_k(scene, item)] = (co.reshape(frames, per, 3), along.reshape(frames, per))
    return _STATE["arrays"][_k(scene, item)]


def _sync(scene, item) -> None:
    """The cable part has its modifier with the inputs of its shapes mesh; a cable that is off, broken or has no
    path shows its CAD shape (modifier off)."""
    part = item.part
    if item.a_kind == "GROUND":
        from . import paths_ground
        return paths_ground.sync(scene, item)
    if not _alive(scene, part):
        return
    sh = _shapes(scene, item)
    frames, per, first = _layout_of(sh)
    on = bool(item.enabled) and not broken(scene, item) and sh is not None and frames >= 1 and per >= 2
    mod = part.modifiers.get(MOD)
    if not on:
        if mod is not None and (mod.show_viewport or mod.show_render):
            mod.show_viewport = mod.show_render = False
        return
    tree = _tree(frames > 1)
    ins = _tree_inputs(tree)
    if mod is None or mod.type != "NODES":
        if mod is not None:
            part.modifiers.remove(mod)
        mod = part.modifiers.new(MOD, "NODES")
        if len(part.modifiers) > 1:               # first: what comes after works on the shape drawn
            part.modifiers.move(len(part.modifiers) - 1, 0)
    changed_ = False
    if mod.node_group != tree:
        mod.node_group = tree
        changed_ = True
    values = {"Shapes": sh, "First": first, "Frames": frames, "Per frame": per, "Offset": 0, "Count": per,
              "Radius": 0.5 * float(item.diameter) / _scale(_world(part))}
    for name, value in values.items():
        changed_ |= flex._put(mod, ins[name], value)
    if not (mod.show_viewport and mod.show_render):
        mod.show_viewport = mod.show_render = True
    if changed_:
        part.update_tag()
    old = [g for g in bpy.data.node_groups if g.get(PART) is not None and g.get(PART) != VERSION and g.users == 0]
    for ng in old:
        bpy.data.node_groups.remove(ng)


# ---------------------------------------------------------------------------
# solving
# ---------------------------------------------------------------------------

def _counts(radii, wrap) -> list:
    """Points per arc: one every 4 degrees, closer on a wide bend so the tube stays within ``SAG`` of it."""
    out = []
    for r, w in zip(radii, np.atleast_1d(wrap)):
        step = min(P.STEP, 2.0 * math.acos(max(0.0, 1.0 - SAG / max(float(r), 1e-9))))
        out.append(P.point_counts([w], max(step, math.radians(0.25)))[0])
    return out


def _solve_parts(scene, item, rel: np.ndarray, _slots=None, known: bool = True, ref=None, first=None,
                 let_go: bool = True) -> tuple:
    """What a solve of the cable needs at F moments, worked out from ``rel`` (F, K, 4, 4: where its slots are, as
    the cable part sees them): (starts, centres, axes, radii, sides, on0, wraps0, scale) in the cable part's
    coordinates (``radii`` in its units, ``scale`` its units to metres). ``known`` / ``ref``: see ``_solve_item``.
    ``first``: the frame of moment 0 (None: the pose shown, at the frame shown); ``let_go`` False: every end and
    contact with its carrier, also one that was let go (the CAD pose, task 0082)."""
    wheels, _slots, w_slots, a_slot, _b_slot = _inputs_of(item)
    scale = _scale(_world(item.part))
    F, W = rel.shape[0], len(wheels)
    R, T = rel[:, :, :3, :3], rel[:, :, :3, 3]

    def point(slot, p):
        return np.einsum("fij,j->fi", R[:, slot], np.asarray(p, dtype=float)) + T[:, slot]

    centres, axes = np.zeros((F, W, 3)), np.zeros((F, W, 3))
    for k, c in enumerate(wheels):
        centres[:, k] = point(w_slots[k], c.centre)
        a = np.einsum("fij,j->fi", R[:, w_slots[k]], np.array(c.axis, dtype=float))
        axes[:, k] = a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12)
    radii = np.array([radius_of(item, c) / scale for c in wheels])
    sides = np.array([float(c.side) for c in wheels])
    if item.a_kind == "SPOOL":                  # where it leaves the spool at each moment (task 0080)
        from . import spool as _spool
        starts = _spool.starts(scene, item, rel, _slots, scale)
        if W:       # no free span (a guide right at the coil): a start a hair inside the first wheel sits on it
            c0, n0 = centres[:, 0], axes[:, 0]
            v = starts - c0
            h = np.einsum("fi,fi->f", v, n0)
            flat = v - h[:, None] * n0
            rho = np.linalg.norm(flat, axis=1)
            want = radii[0] + 2.0 * P.TOUCH / scale
            near = (rho < want) & (rho > radii[0] - max(0.5 * float(item.diameter), 0.005) / scale) & (rho > 0.0)
            if near.any():
                starts = np.where(near[:, None], c0 + h[:, None] * n0 + flat * (want / np.maximum(rho, 1e-12))[:, None],
                                  starts)
    else:
        starts = point(a_slot, item.a_point)
    if item.a_kind == "SPOOL" and _held_start(item):                # (task 0532g: the quadrant holds the second end)
        from . import second_end
        starts = second_end.starts(item, w_slots, rel, _slots, scene, starts, point, first, let_go)
    if let_go and _let_goes(item):              # ends and contacts let go stay where they were (task 0082)
        values = {"a": starts}
        for k, i in enumerate(_wheel_indices(item)):
            values[str(i)] = np.concatenate([centres[:, k], axes[:, k]], axis=1)
        _apply_let_go(scene, item, rel, _slots, first, values)
        for k, i in enumerate(_wheel_indices(item)):
            centres[:, k], axes[:, k] = values[str(i)][:, :3], values[str(i)][:, 3:]
    on0 = item.a_kind == "WHEEL" and W > 0
    if let_go:                                  # (task 0532g: a quadrant beside the line is not on the cable yet)
        from . import second_end
        held = None
        if item.a_kind == "SPOOL" and _held_start(item):
            from . import paths_sea as _sea
            held = second_end.held_mask(scene, item, _sea._pay_of(scene, item, rel, _sea._roles(_slots)), first)
        second_end.set_aside(item, wheels, centres, axes, radii, sides, scale, held)
    wraps0 = None
    if known and W and all(c.wrap_cad >= 0.0 for c in wheels):
        wraps0 = [float(c.wrap_cad) for c in wheels] if ref is None or len(ref) != W else [float(w) for w in ref]
    elif W and (ref is None or len(ref) != W) and any(c.wrap_user and c.wrap_cad >= 0.0 for c in wheels):
        # task 0762: a CAD-pose wrap set by hand ("Only when the cable reaches it") is known also to the solves that
        # read the others' (``known`` off) – the cable then passes such a wheel straight where it does not reach it
        wraps0 = [float(c.wrap_cad) if c.wrap_cad >= 0.0 and (known or c.wrap_user) else NOT_KNOWN for c in wheels]
    return starts, centres, axes, radii, sides, on0, wraps0, scale


def _solve_item(scene, item, rel: np.ndarray, known: bool = True, ref=None, first=None, let_go: bool = True) -> dict:
    """The cable's shape at F moments. ``rel`` (F, K, 4, 4): where its slots are, as the cable part sees them.
    Returns core.paths.solve_frames' result (points in the cable part's coordinates) + "scale" (part units to
    metres), "names" (the wheels' names) and "problems" with those names in them.

    ``known``: the solver is told each wheel's wrap in the CAD pose (``wrap_cad``), so it can tell a wheel the
    cable has left (lifted: wrap 0, the cable runs straight past) from one it goes far round. Off for the solve
    that finds those wraps. ``ref``: other wraps to measure by – while posing, the wraps of the pose solved a
    moment ago (as one frame of an animation is measured by the frame before it: a wheel that was left stays left
    while the cable would have to loop round it).

    A cable into the sea (task 0081): ``paths_sea.solve`` draws it from where it arrives on its last wheel.
    ``first`` / ``let_go``: see ``_solve_parts``."""
    wheels, slots, w_slots, a_slot, b_slot = _inputs_of(item)
    starts, centres, axes, radii, sides, on0, wraps0, scale = _solve_parts(scene, item, rel, slots, known, ref, first,
                                                                           let_go)
    F, W = rel.shape[0], len(wheels)
    if item.b_kind == "SEA":
        from . import paths_sea as _sea
        from . import second_end
        if let_go and not math.isinf(second_end.off_at(item)):       # (task 0532g: a cable with a second end)
            res = second_end.solve(scene, item, rel, slots, (starts, centres, axes, radii, sides, on0, wraps0, scale),
                                   first)
        else:
            res = _sea.solve(scene, item, rel, slots, starts, centres, axes, radii, sides, on0, wraps0, scale,
                             first=first)
    else:
        ends = _end_points(scene, item, rel, slots, b_slot, first, let_go)
        on1 = item.b_kind == "WHEEL" and W > 0
        s_dir, s_rad = start_ease(scene, item, rel, slots, scale)
        grips = grips_of(scene, item, rel, slots, scale) or None
        res = P.solve_frames(starts, centres, axes, radii, sides, ends, on0, on1, held=True, wraps0=wraps0,
                             ease=EASE, start_dir=s_dir, start_radius=s_rad, grips=grips)
        _STATE["solves"] += F
        if res["ok"].any() and W:
            counts = _counts(radii * scale, res["wrap"][res["ok"]].max(axis=0))
            if list(counts) != [int(n) for n in res["counts"]]:
                res = P.solve_frames(starts, centres, axes, radii, sides, ends, on0, on1, counts=counts, held=True,
                                     wraps0=wraps0, ease=EASE, start_dir=s_dir, start_radius=s_rad, grips=grips)
    names = [c.name for c in wheels]
    res["problems"] = {f: _named(t, names) for f, t in res["problems"].items()}
    res["scale"], res["names"] = scale, names
    res["rel"] = rel                            # (task 0532d: lay_stations reads the seabed's and the spool's places)
    res["ease"] = EASE if item.b_kind != "SEA" else 0
    _spread_lifted(res)
    return res


def start_ease(scene, item, rel: np.ndarray, slots, scale: float) -> tuple:
    """(dirs (F, 3), radius (F,)) where the cable starts on a spool: the free span eases off the wound rope (task 0409,
    ``spool.start_ease``); else (None, None) – it starts at a point and has no direction of its own there."""
    if item.a_kind != "SPOOL":
        return None, None
    from . import spool as _spool
    return _spool.start_ease(scene, item, rel, slots, scale)


def _spread_lifted(res: dict) -> None:
    """A lifted wheel keeps its points (every frame has the same number), all in one place on the straight that
    passes it. Points on top of each other make a tube with a crease: they are spread evenly along that straight."""
    lifted = res.get("lifted")
    if lifted is None or not np.asarray(lifted).any():
        return
    first, counts, pts, along = res["first"], res["counts"], res["points"], res["s"]
    n = pts.shape[1]
    K = int(res.get("ease", 0))
    for f in np.flatnonzero(np.asarray(lifted).any(axis=1)):
        mask = np.zeros(n, dtype=bool)
        for i in np.flatnonzero(lifted[f]):
            # (task 0409: with the eased points of the straights on both sides – they sit where the lifted wheel's
            # point is, which moves along the straight with the wheel)
            lo = int(first[i]) - (K if int(first[i]) - K >= 0 else 0)
            mask[lo:min(int(first[i]) + int(counts[i]) + K, n)] = True
        idx = np.flatnonzero(mask)
        for run in np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1):
            lo, hi = int(run[0]) - 1, int(run[-1]) + 1
            if lo < 0 or hi >= n:
                continue                        # (the cable's own end: nothing to lay them between)
            t = np.arange(1, len(run) + 1) / (len(run) + 1.0)
            pts[f, run] = pts[f, lo] + t[:, None] * (pts[f, hi] - pts[f, lo])
            along[f, run] = along[f, lo] + t * (along[f, hi] - along[f, lo])


def _later_last(item):
    """The last wheel of a cable into the sea when the cable only reaches it later (the quadrant), else None."""
    wheels = _wheels(item)
    return wheels[-1] if len(wheels) > 1 and item.b_kind == "SEA" and reaches_later(wheels[-1]) else None


def cad_solve(scene, item, memo: dict | None = None) -> dict:
    """The solve of the CAD pose with nothing known of the wraps. A quadrant reached later is no part of that path and is
    left out (the result has one wheel less): with it in, the chute before it read 305° instead of 60° (task 0532g)."""
    last = _later_last(item)
    kind = last.kind if last is not None else ""
    try:
        if last is not None:
            with _quiet(last):
                last.kind = "ROLLER"
        return _solve_item(scene, item, _cad_rel(item, {} if memo is None else memo), known=False, let_go=False)
    finally:
        if last is not None:
            with _quiet(last):
                last.kind = kind


def _set_cad_wraps(scene, item, memo: dict | None = None) -> bool:
    """Each wheel's wrap in the CAD pose (``wrap_cad``; -1 = not known): what the solver measures a lifted wheel
    and the app a loop against. Written when the contacts or their sides change. True when the CAD pose has a path."""
    res = cad_solve(scene, item, memo) if _wheels(item) else None
    wheels = _wheels(item)
    last = _later_last(item)
    good = res is not None and bool(res["ok"].all())
    for i, c in enumerate(wheels):
        wrap = float(res["wrap"][0, i]) if good and (last is None or i < len(wheels) - 1) else -1.0
        if c.wrap_user and c.wrap_cad >= 0.0:
            continue                            # (set by hand: kept, task 0192)
        if abs(c.wrap_cad - wrap) > 1e-9:
            with _quiet(c):
                c.wrap_cad = wrap
    return good or not wheels


def _shown(item, first, F: int) -> np.ndarray:
    """(F,) bool: the cable's part is shown at each moment (an animation's Show / Hide steps key its hide_render;
    task 0125: a cable is only warned about where it can be seen). All True in the pose shown."""
    if first is None or item.part is None:
        return np.ones(F, dtype=bool)
    fc = next((c for c in _fcurves(item.part) if c.data_path == "hide_render"), None)
    if fc is None:
        return np.full(F, not bool(item.part.hide_render))
    return np.array([fc.evaluate(float(first + k)) < 0.5 for k in range(F)], dtype=bool)


def _laid_down(scene, item, sea: dict, first, F: int) -> np.ndarray:
    """(F,) bool: the wheel a sea cable hangs from has been let go at that moment (it settles onto the seabed)."""
    out = np.zeros(F, dtype=bool)
    hang = np.asarray(sea.get("hang", ()))
    if len(hang) != F:
        return out
    frames = np.full(F, int(scene.frame_current)) if first is None else int(first) + np.arange(F)
    idx = _wheel_indices(item)
    for h in np.unique(hang):
        if 0 <= int(h) < len(idx):
            f0 = int(item.contacts[idx[int(h)]].let_go_frame)
            if f0 >= 0:
                out |= (hang == h) & (frames >= f0)
    return out


def _note(scene, item, res: dict, first) -> list[str]:
    """Write the cable's problem (or clear it) and what the contacts show; returns the warning sentences.
    ``first``: the frame of moment 0, None for the pose shown. In this order: a frame without a path (it keeps
    the last good shape), a wheel the cable no longer touches (drawn: the cable runs straight past it), a wheel
    it goes much further round than in the CAD pose, a bend tighter than its smallest bend."""
    wheels = _wheels(item)
    name = label(item)
    ok = res["ok"]
    found = []                                  # (text for the list, its frame)
    vis = _shown(item, first, len(ok))

    def when(k):
        return "in this pose" if first is None else f"at frame {first + k}"

    def frame(k):
        return 0 if first is None else first + int(k)

    from . import second_end
    above = second_end.above_words(item, res, vis)          # (task 0532g: a quadrant higher than the chute before it)
    if above is not None:
        found.append((f"{above[0]} {when(above[1])}", frame(above[1])))
    if (~ok & vis).any() and above is None:
        k = int(np.argmax(~ok & vis))
        bad = int(res["bad"][k])
        what = f"cannot go round '{wheels[bad].name}'" if 0 <= bad < len(wheels) else "has no path"
        found.append((f"{what} {when(k)}: {res['problems'].get(k, '')}", frame(k)))
    late = []                                   # found after every other note (task 0531)
    rows = np.flatnonzero(ok & vis)
    lifted = np.asarray(res.get("lifted", np.zeros((len(ok), len(wheels)), dtype=bool)), dtype=bool)
    if len(rows) and wheels:
        wrap = res["wrap"][rows]
        off = lifted[rows]
        for i in np.flatnonzero(off.any(axis=0)):
            if 0.0 <= float(wheels[i].wrap_cad) < 1e-6:
                continue                        # (it does not touch it in CAD either: it comes onto it later, 0125)
            k = int(rows[int(np.argmax(off[:, i]))])
            found.append((f"no longer touches '{wheels[i].name}' {when(k)}", frame(k)))
        for i, c in enumerate(wheels):
            if c.wrap_cad < 0.0:
                continue
            wide = (wrap[:, i] > float(c.wrap_cad) + LOOP) & ~off[:, i]
            if above is not None:
                wide &= ~np.asarray(res["above"], bool)[rows]
            if wide.any():
                k = int(rows[int(np.argmax(wide))])
                at = "" if first is None else f" at frame {first + k}"
                found.append((f"goes {ut.deg(math.degrees(float(wrap[int(np.argmax(wide)), i])), 0)} round '{c.name}'{at} "
                              f"(drawn: {ut.deg(math.degrees(float(c.wrap_cad)), 0)}): check its side and the order of the "
                              "contacts", frame(k)))
    # task 0532d: the bend along the WHOLE cable – the spool's inner turns, every wheel, a tensioner's mouth, the chute's
    # end, the touch-down – over every moment counted; the tightest under the MBR first, the others in one line
    tab = along = None
    try:
        from . import lay_stations
        tab = lay_stations.table(scene, item, res, first=first, shown=vis)
        along = lay_stations.notes(item, tab, when)
    except Exception as exc:                    # noqa: BLE001 - the stations never stop a draw or a Build
        print(f"Fresing Render: the bend along cable '{name}' not read:", exc)
    if np.size(res.get("grip_kink", ())):       # a kink at a tensioner's mouth (task 0532c): its own sentence
        from . import grips as _grips
        for c, words, k in _grips.kinked(item, res, ok & vis):
            found.append((words, frame(k)))
    if along is not None and along["main"] is not None:
        text, k = along["main"]
        kink = tab["stations"][tab["tightest"].station].kind == "KINK" if tab["tightest"].station >= 0 else False
        if float(item.mbr) > 0.0 or kink:
            found.append((text, frame(k)))
        else:                                   # (the 10 x Ø default: after every other note, task 0531)
            late.append((text, frame(k)))
    sea_notes = res.get("sea_notes", ())
    if res.get("sea") is not None:              # only where the cable is shown; a hang-off let go lies (task 0125)
        from . import paths_sea as _sea
        sea_notes = _sea._notes(item, res["sea"], ok & vis, _laid_down(scene, item, res["sea"], first, len(ok)))
    for words, k in second_end.words_of(scene, item, res, first, ok & vis):       # (task 0532g)
        found.append((f"{words} {when(k)}", frame(k)))
    for k, words in sea_notes:                  # the cable into the sea (task 0081)
        found.append((f"{words} {when(k)}", frame(k)))
    if along is not None and along["also"] is not None:     # (owner's answer 7: one line, in order along the cable)
        (late if float(item.mbr) <= 0.0 else found).append((along["also"][0], frame(along["also"][1])))
    found += late
    if tab is not None:
        lay_stations.remember(scene, item, tab)
        if first is not None or not _baked(scene):     # (a Build's table is kept over the frame shown's)
            lay_stations.write_info(item, tab)
    text, at_frame = found[0] if found else ("", 0)
    if item.problem != text or item.problem_frame != at_frame:
        with _quiet(item):
            item.problem, item.problem_frame = text, at_frame
    if ok.any():
        k = int(np.argmax(ok))
        scale = res["scale"]
        s = res["s"][k] * scale
        with _quiet(item):
            item.length = float(res["length"][k] * scale)
        for i, c in enumerate(wheels):
            lo, n = int(res["first"][i]), int(res["counts"][i])
            mid = 0.5 * float(s[lo] + s[lo + n - 1])
            wrap = float(res["wrap"][k, i])
            if abs(c.wrap - wrap) > 1e-7 or abs(c.s - mid) > 1e-6:
                with _quiet(c):
                    c.wrap, c.s = wrap, mid
    return [f"Cable '{name}' {t}" for t, _f in found]


def _usable(scene, item) -> bool:
    return bool(item.enabled) and not broken(scene, item)


def _draw(scene, item, rel: np.ndarray, first, ref=None) -> list[str]:
    """Solve for these places and write the shapes mesh (a pose without a path keeps the shape it had)."""
    res = _solve_item(scene, item, rel, ref=ref, first=first)
    if first is not None:                       # (Build: what the rollers the cable has left read, task 0125)
        _STATE.setdefault("drawn", {})[item.name] = (rel, int(first), res)
    warnings = _note(scene, item, res, first)
    if res["ok"].any():
        scale = res["scale"]
        _write_shapes(scene, item, res["points"], res["s"] * scale, 0 if first is None else first)
    _sync(scene, item)
    if item.a_kind == "SPOOL":
        from . import spool as _spool
        _spool.after_draw(scene, item)          # its spool's state (on it, layer) follows (task 0080)
    if len(item.riders):
        from . import paths_riders as _riders
        _riders.after_draw(scene, item)         # things on the cable ride its new shape (task 0081)
    return warnings


def _places_key(item, slots) -> str:
    return json.dumps([sl.name for sl in slots])


def _store_places(scene, item, rel: np.ndarray, obs, first: int) -> None:
    sh = _shapes(scene, item, create=True)
    idprops.store_array(sh, _PLACES, rel[:, :, :3, :], dtype=np.float32)
    sh[_PLACES_OBS] = _places_key(item, obs)
    sh[_PLACES_FIRST] = int(first)


def _drop_places(scene, item) -> None:
    sh = _shapes(scene, item)
    if sh is not None:
        for key in (_PLACES, _PLACES_OBS, _PLACES_FIRST):
            if key in sh:
                del sh[key]


def _stored_places(scene, item, obs):
    """(rel (F, K, 4, 4), first frame) read at the last Build for these carriers, or None."""
    sh = _shapes(scene, item)
    if sh is None or _PLACES not in sh or sh.get(_PLACES_OBS) != _places_key(item, obs) or not obs:
        return None
    data = np.array(sh[_PLACES], dtype=float)
    if data.size % (len(obs) * 12):
        return None
    data = data.reshape(-1, len(obs), 3, 4)
    rel = np.zeros((len(data), len(obs), 4, 4))
    rel[:, :, :3, :] = data
    rel[:, :, 3, 3] = 1.0
    return rel, int(sh.get(_PLACES_FIRST, 1))


def _rebuild(scene, item) -> list[str]:
    """The cable's shape again for how it is set now: the pose shown, or every frame read at the last Build."""
    if item is None:
        return []
    if item.a_kind == "GROUND":                 # with the others of its guide (task 0870b)
        from . import paths_ground
        return paths_ground.rebuild(scene, paths_ground.lay_of(scene, item))
    _STATE["busy"] += 1
    try:
        if not _usable(scene, item):
            if item.problem:
                with _quiet(item):
                    item.problem, item.problem_frame = "", 0
            _sync(scene, item)
            return []
        _wheels_, slots, _w, _a, _b = _inputs_of(item)
        stored = _stored_places(scene, item, slots) if _baked(scene) else None
        if stored is not None:
            rel = stored[0]
            if item.b_kind == "SEA":
                from . import second_end
                rel = second_end.rebuilt(scene, item, rel, slots, stored[1])       # (task 0532g)
            return _draw(scene, item, rel, stored[1])
        if not _baked(scene):
            _drop_places(scene, item)
        rel = _tight_now(scene, item, _rel_now(item, slots), slots)      # (the winch keeps it tight, task 0082)
        _STATE["last"][_k(scene, item)] = rel
        return _draw(scene, item, rel[None], None)
    finally:
        _STATE["busy"] -= 1


# ---------------------------------------------------------------------------
# a cable on a moving part (task 0082): the winch keeps it tight; ends and contacts let go
# ---------------------------------------------------------------------------

TIGHT_TOL = 0.0005                      # m: the payout that keeps a cable tight is worked out to this
TIGHT_ROUNDS = 4                        # … in at most this many rounds (a start on a spool moves with the payout)
TIGHT = "fr_cable_tight"                # on a speed joint's motion empty while Build's keys keep it tight: the cable
LET_GO = "fr_let_go"                    # on a cable item: JSON {which: [frame, sea, place]} – the places let go
LAY = "fr_let_go_lay"                   # on a cable item: JSON {frame: [slide x, y, z, keep, span, extra]} – how a sea
#                                         cable let go at that frame lies down (task 0248, ``_lay_down``)
LAY_BIGHT = 0.04                        # the share of the freed cable left over for one bight (the rest slides)
LAY_ROUNDS = 3                          # rounds of the slide forward (exact in one when the whole hang-off is let go)
END_TURN = 1.5                          # a held second end let go lies its quadrant down flat ahead of sinking (task 0532g:
#                                         let go high over the seabed, a quadrant still tilted when it came down bent the
#                                         cable round its low side, which left it too short to lie down)
LAY_HALVES = 10                         # halvings when a slide that far would make it hang from a wheel before


def _held_start(item) -> bool:
    """A spool's cable whose second end a wheel holds (task 0532g): that end can be let go."""
    from . import second_end
    return second_end.holder(item)[1] is not None


def _let_goes(item) -> list:
    """[(which, frame)]: the ends ("a", "b") and contacts (their index, as text) let go, and from which frame."""
    out = []
    from . import second_end
    held = _held_start(item)
    holder = second_end.holder_index(item) if held else -1
    if item.a_let_go_frame >= 0 and (item.a_kind != "SPOOL" or (held and second_end.let_go_frame(item) >= 0)):
        out.append(("a", int(item.a_let_go_frame)))
    if item.b_let_go_frame >= 0 and item.b_kind != "SEA":
        out.append(("b", int(item.b_let_go_frame)))
    for i, c in enumerate(item.contacts):
        if c.let_go_frame >= 0 and c.kind in SHAPING and (i != holder or item.a_let_go_frame < 0 or
                                                          second_end.let_go_frame(item) >= 0):
            out.append((str(i), int(c.let_go_frame)))
    return out


def _wheel_indices(item) -> list:
    """The index in ``item.contacts`` of each wheel of ``_wheels``, in order."""
    return [i for i, c in enumerate(item.contacts) if c.kind in SHAPING]


def _hold_frame(item, rel, slots):
    """(F, 4, 4) or None: what a place let go stays in, as the cable part sees it – the seabed for a cable into the
    sea (it passes aft with the seabed), else the cable part itself (None)."""
    if item.b_kind != "SEA" or slots is None:
        return None
    for k, sl in enumerate(slots):
        if sl.role == "sea_bed":
            return rel[:, k]
    return None


def _to_hold(v, m) -> np.ndarray:
    """A place (a point, or a centre + axis) in the cable part's coordinates -> in the holding frame ``m``."""
    v = np.array(v, dtype=float)
    if m is None:
        return v
    inv = np.linalg.inv(m)
    out = v.copy()
    out[:3] = inv[:3, :3] @ v[:3] + inv[:3, 3]
    if len(v) > 3:
        out[3:] = _unit(inv[:3, :3] @ v[3:])
    return out


def _from_hold(v, m, n: int) -> np.ndarray:
    """(n, d): a place in the holding frames ``m`` (n, 4, 4; None: the cable part) -> the cable part's coordinates."""
    v = np.asarray(v, dtype=float)
    if m is None:
        return np.tile(v, (n, 1))
    out = np.empty((n, len(v)))
    out[:, :3] = np.einsum("fij,j->fi", m[:, :3, :3], v[:3]) + m[:, :3, 3]
    if len(v) > 3:
        a = np.einsum("fij,j->fi", m[:, :3, :3], v[3:])
        out[:, 3:] = a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12)
    return out


def _stored_let_go(item) -> dict:
    try:
        got = json.loads(item.get(LET_GO, "") or "{}")
    except (TypeError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def _store_let_go(item, which: str, frame: int, sea: bool, v) -> None:
    got = _stored_let_go(item)
    got[which] = [int(frame), bool(sea), [float(x) for x in v]]
    item[LET_GO] = json.dumps(got)


def _stored_lay(item) -> dict:
    try:
        got = json.loads(item.get(LAY, "") or "{}")
    except (TypeError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def _store_lay(item, frame: int, lay) -> None:
    got = _stored_lay(item)
    if lay is None:
        if str(int(frame)) not in got:
            return
        del got[str(int(frame))]
    else:
        got[str(int(frame))] = [float(x) for x in lay]
    item[LAY] = json.dumps(got)


def _lay_down(scene, item, rel1, slots, f0: int):
    """[slide x, y, z, keep, span, extra] (task 0248) – how a cable into the sea lies down once what was let go at
    ``f0`` settles,
    worked out from that frame's places ``rel1`` (1, K, 4, 4); None when nothing of it settles (Settles in 0).

    ``keep``: the metres from its end S that lay straight on the seabed at ``f0`` (``paths_sea.straight_laid``) – they
    stay where they lay (``core.catenary.bight`` never reaches into them); ``span`` / ``extra``: the bight it lay in
    next to the touch-down then (a cable piled up already, a warned case; 0 / 0: none) – it stays where it lay too, and
    only extra length beyond its own goes into a bight next to the touch-down. ``slide``: when the cable
    hangs from a wheel let go then, the group settling with it also goes on **forward along the lay line** (seabed
    coordinates, m), by as much as the cable would otherwise pile up, less ``LAY_BIGHT`` of the freed cable: that rest
    lies in one gentle bight next to the touch-down (the owner: "it should stay straight – probably not fully straight
    at the end"). Worked out by solving the moment once as it is (share 0) and once settled (share 1); the excess falls
    one for one with the slide while everything before the hang-off settles with it, else a few rounds."""
    from . import paths_sea as _sea
    if float(getattr(item, "sea_settle", 0.0)) <= 0.0:
        return None
    group = [w for w, f in _let_goes(item) if f == f0]
    wi = _wheel_indices(item)
    forward = -_sea._flat(item.sea_dir)

    def numbers(share, slide):
        _STATE["probe"] = (f0, share, slide)
        try:
            res = _solve_item(scene, item, rel1, first=f0)
        finally:
            _STATE.pop("probe", None)
        return res.get("sea") or {}

    keep_state = _sea._STATE["sea"].pop(_k(scene, item), None)   # (not steered by the pose solved last: the same
    try:                                                            # answer from Let go, Build and a re-bake)
        at = numbers(0.0, None)
        if not at or "laid" not in at:
            return None
        keep = float(at["straight"][0])
        piled0 = int(at["kind"][0]) == C.PILED
        span0 = float(at["bight_span"][0]) if piled0 else 0.0
        extra0 = float(at["excess"][0]) if piled0 else 0.0

        def piles(d):
            """(it still hangs from what was let go and piles up, metres more than the bight keeps) slid by d."""
            end = numbers(1.0, d * forward)
            if not end or "hang" not in end:
                return False, 0.0
            h = int(end["hang"][0])
            if not (0 <= h < len(wi) and str(wi[h]) in group) or int(end["kind"][0]) != C.PILED:
                return False, 0.0
            freed = float(end["length"][0]) - keep - span0 - extra0       # (beyond what lay on the seabed)
            return True, float(end["excess"][0]) - extra0 - LAY_BIGHT * max(freed, 0.0)

        lo, hi = 0.0, None                      # slid this far it still piles up / it no longer does
        good, more = piles(0.0)
        d = 0.0
        for _round in range(LAY_ROUNDS if good else 0):
            if more <= 1e-4:
                break
            d = lo + more                       # (one for one while all before the hang-off settles with it)
            good, more = piles(d)
            if not good:
                hi = d
                break
            lo = d
        if hi is not None:                      # too far (it hangs from a wheel before, or lifts): the most that works
            for _round in range(LAY_HALVES):
                mid = 0.5 * (lo + hi)
                if piles(mid)[0]:
                    lo = mid
                else:
                    hi = mid
        slide = lo * forward
    finally:
        if keep_state is None:
            _sea._STATE["sea"].pop(_k(scene, item), None)
        else:
            _sea._STATE["sea"][_k(scene, item)] = keep_state
    return [float(slide[0]), float(slide[1]), float(slide[2]), keep, span0, extra0]


def let_go_keep(scene, item, h: int, idx, first, gone: int = 0) -> dict:
    """For the moments ``idx`` that hang a sea cable from wheel ``h`` (task 0248): what of the cable on the seabed stays
    where it lay when that wheel was let go – ``keep`` (len(idx),) the metres from its end S that lay straight then,
    ``frozen_span`` / ``frozen_extra`` the span and extra length of the bight it lay in next to the touch-down then
    (NaN / 0: none) – for ``core.catenary.bight``. NaN before the let-go, for a wheel not let go, or when nothing is
    stored. ``gone``: that many wheels are off the cable, h counts from the one after them (task 0532g)."""
    idx = np.asarray(idx, dtype=np.int64)
    out = {"keep": np.full(len(idx), np.nan), "frozen_span": np.full(len(idx), np.nan),
           "frozen_extra": np.zeros(len(idx))}
    wi = _wheel_indices(item)[gone:]
    if not 0 <= int(h) < len(wi):
        return out
    f0 = int(item.contacts[wi[int(h)]].let_go_frame)
    probe = _STATE.get("probe")
    if f0 < 0 or (probe is not None and probe[0] == f0):    # (``_lay_down`` asks how it lies without them)
        return out
    lay = _stored_lay(item).get(str(f0))
    if not lay or len(lay) < 6:
        return out
    frames = np.full(len(idx), int(scene.frame_current)) if first is None else int(first) + idx
    after = frames >= f0
    out["keep"][after] = float(lay[3])
    if float(lay[5]) > 0.0:
        out["frozen_span"][after] = float(lay[4])
        out["frozen_extra"][after] = float(lay[5])
    return out


def _apply_let_go(scene, item, rel, slots, first, values: dict) -> None:
    """``values``: which -> (F, d) places in the cable part's coordinates (an end's point; a wheel's centre + axis),
    changed in place: from its let-go frame on, an end or contact stays where it was at that frame. Along a Build
    that frame's place comes from the places read (a frame before the first one read: from the first one – it is
    let go from the animation's start); in the pose shown (``first`` None: the frame shown) from the place stored
    when it was let go (or by Build). A cable into the sea: what is let go then **settles onto the seabed** over
    ``item.sea_settle`` seconds (task 0125, ``settle``)."""
    F = rel.shape[0]
    hold = _hold_frame(item, rel, slots)
    sea = hold is not None
    frames = np.full(F, int(scene.frame_current)) if first is None else int(first) + np.arange(F)
    stored = None
    kept_all = {}                               # which -> (f0, place in the holding frame)
    for which, f0 in _let_goes(item):
        v = values.get(which)
        if v is None:
            continue
        if not (frames >= f0).any():
            continue
        if first is not None and f0 < int(first) + F and (f0 >= int(first) or int(first) <= int(scene.frame_start)):
            m0 = max(f0 - int(first), 0)
            kept = _to_hold(v[m0], None if hold is None else hold[m0])
        else:
            stored = _stored_let_go(item) if stored is None else stored
            got = stored.get(which)
            if not got or int(got[0]) != f0 or bool(got[1]) != sea or len(got[2]) != v.shape[1]:
                continue                        # (nothing stored for this frame: it stays with its carrier)
            kept = np.array(got[2], dtype=float)
        kept_all[which] = (f0, kept)
    seconds = float(getattr(item, "sea_settle", 0.0)) if sea else 0.0
    fps = scene.render.fps / max(float(scene.render.fps_base), 1e-9)
    probe = _STATE.get("probe")                 # (frame, share, slide): ``_lay_down`` works out how it lies down
    lays = _stored_lay(item) if seconds > 0.0 else {}
    for which, (f0, kept) in kept_all.items():
        after = frames >= f0
        n = int(after.sum())
        if seconds > 0.0:
            group = {w: k for w, (f, k) in kept_all.items() if f == f0}
            e = settle_share((frames[after] - f0) / fps, seconds)
            slide = lays.get(str(f0))
            slide = None if not slide else np.array(slide[:3], dtype=float)
            if probe is not None and probe[0] == f0:
                e, slide = np.full(len(e), float(probe[1])), probe[2]
            bottom = _sea_bottom(scene, item)
            if "a" in group or "b" in group:    # an end with a CPS on it: the CPS lies on the seabed, not in it
                bottom += _rider_lift(scene, item, "a" in group and item.a_kind == "SPOOL")
            place = settle(kept, group, bottom, e, slide,
                           END_TURN if "a" in group and item.a_kind == "SPOOL" else 1.0)
            v = values[which]
            v[after] = _from_hold_each(place, hold[after])
        else:
            values[which][after] = _from_hold(kept, None if hold is None else hold[after], n)


NEAR_END = 1.0                          # m: a thing this near the second end keeps that end off the seabed


def _rider_lift(scene, item, second: bool = False) -> float:
    """m: how much higher the middle of a cable lies where a thing fitted on it (a CPS set, task 0081) rests on the
    seabed: its widest part's radius less the height of the middle of the bare cable lying there (0 without one).
    ``second``: at its second end, the one that came off the spool (task 0532g) – only what sits there counts."""
    from . import paths_sea as _sea
    on = [r for r in item.riders if r.enabled]
    if second:
        from . import paths_riders
        on = [r for r in on if r.parts and paths_riders.mark_of(scene, item, r)
              - max(float(p.at) + float(p.length) for p in r.parts) < NEAR_END - float(item.a_off_at)]
    parts = [p.part for r in on for p in r.parts if p.part is not None and p.part.data]
    if not parts or item.part is None:
        return 0.0
    key = ("lift", item.name, tuple(sorted(o.name for o in parts)))
    got = _STATE.setdefault("lift", {}).get(key)
    if got is None:
        memo: dict = {}
        inv = np.linalg.inv(_cad(item.part, memo))
        scale = _scale(_cad(item.part, memo))
        reach = 0.0
        for r in on:
            o, a = np.array(r.origin, dtype=float), _unit(np.array(r.axis, dtype=float))
            for rp in r.parts:
                ob = rp.part
                if ob is None or ob.data is None or not hasattr(ob.data, "vertices"):
                    continue
                co = np.empty(len(ob.data.vertices) * 3)
                ob.data.vertices.foreach_get("co", co)
                M = inv @ _cad(ob, memo)
                v = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3] - o
                d = v - np.outer(v @ a, a)
                if len(d):
                    reach = max(reach, float(np.linalg.norm(d, axis=1).max()) * scale)
        got = max(0.0, reach - (_sea.bottom_z(scene, item) + _sea.depth(scene, item)))
        _STATE["lift"][key] = got
    return got


def _sea_bottom(scene, item) -> float:
    from . import paths_sea as _sea
    return _sea.bottom_z(scene, item)


def settle_share(t, seconds: float) -> np.ndarray:
    """How far (0 … 1) a stretch let go has sunk ``t`` seconds after it was let go (smoothstep over ``seconds``)."""
    x = np.clip(np.asarray(t, dtype=float) / max(float(seconds), 1e-9), 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def _turn_to(n, target) -> tuple:
    """(axis k, angle): the shortest turn that takes the unit n to the unit target."""
    k = np.cross(n, target)
    s, c = float(np.linalg.norm(k)), float(np.clip(n @ target, -1.0, 1.0))
    if s < 1e-12:
        return np.array([1.0, 0.0, 0.0]), 0.0 if c > 0 else math.pi
    return k / s, math.atan2(s, c)


def _rodrigues(v, k, angle):
    """(n, 3): v (3,) turned about the unit k by each angle (n,)."""
    a = np.asarray(angle, dtype=float)[:, None]
    return v * np.cos(a) + np.cross(k, v) * np.sin(a) + k * (k @ v) * (1.0 - np.cos(a))


def settle(kept, group: dict, bottom: float, share, slide=None, turn: float = 1.0) -> np.ndarray:
    """(n, d): the place ``kept`` (holding frame = the seabed's coordinates, m: a point, or a wheel's centre + axis)
    on its way down to the seabed, at each ``share`` (0 … 1) of the way (task 0125). Everything let go at the same
    moment (``group``: which -> place) moves as one: when a wheel is among them (the quadrant's gutter the cable lies
    round), it is turned flat about its centre and lowered until its circle – the cable's middle – lies at ``bottom``
    (the height of the middle of a cable lying on the seabed), and the ends let go with it go along; without a wheel
    each end sinks straight down to ``bottom``. ``slide`` (3,): where the group goes on along the seabed meanwhile
    (task 0248: forward along the lay line, so the cable that hung lies down in line) – at the same share: the group
    goes down and forward together, the cable that hung lies down behind it in line as it goes (a steep cable stays
    just slack: none is lifted off the seabed, little piles up on the way). ``turn`` > 1: the wheel lies down flat ahead of
    sinking (``END_TURN``)."""
    kept = np.asarray(kept, dtype=float)
    share = np.asarray(share, dtype=float)
    out = _settle(kept, group, bottom, share, turn)
    if slide is not None:
        out[:, :3] += share[:, None] * np.asarray(slide, dtype=float)[None, :3]
    return out


UPRIGHT = 1e-3                          # a wheel whose axis leans less than this stands upright: the one a second
#                                         end lies on (task 0532g) always falls to the same side, where rounding noise
#                                         decided and a model update turned it over (others keep the side they had)


def _settle(kept, group: dict, bottom: float, share, turn: float = 1.0) -> np.ndarray:
    wheel = next((np.asarray(g, dtype=float) for g in group.values() if len(g) == 6), None)
    if wheel is None:
        out = np.tile(kept, (len(share), 1))
        out[:, 2] = kept[2] + (bottom - kept[2]) * share
        return out
    c, n = wheel[:3], wheel[3:] / max(float(np.linalg.norm(wheel[3:])), 1e-12)
    up = np.array([0.0, 0.0, 1.0 if n[2] >= (0.0 if turn == 1.0 else -UPRIGHT) else -1.0])
    k, angle = _turn_to(n, up)
    ang = angle * (share if turn == 1.0 else 1.0 - (1.0 - share) ** turn)
    drop = (bottom - c[2]) * share
    out = np.empty((len(share), len(kept)))
    out[:, :3] = c + _rodrigues(kept[:3] - c, k, ang)
    out[:, 2] += drop
    if len(kept) > 3:
        out[:, 3:] = _rodrigues(kept[3:], k, ang)
    return out


def _from_hold_each(v, m) -> np.ndarray:
    """(n, d): places (n, d) in the holding frames ``m`` (n, 4, 4) -> the cable part's coordinates."""
    v = np.asarray(v, dtype=float)
    out = np.empty_like(v)
    out[:, :3] = np.einsum("fij,fj->fi", m[:, :3, :3], v[:, :3]) + m[:, :3, 3]
    if v.shape[1] > 3:
        a = np.einsum("fij,fj->fi", m[:, :3, :3], v[:, 3:])
        out[:, 3:] = a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12)
    return out


def _end_points(scene, item, rel, slots, b_slot, first=None, let_go: bool = True) -> np.ndarray:
    """(F, 3): the end point (not into the sea) at each moment, in the cable part's coordinates."""
    ends = np.einsum("fij,j->fi", rel[:, b_slot, :3, :3], np.asarray(item.b_point, dtype=float)) + rel[:, b_slot, :3, 3]
    if let_go and item.b_let_go_frame >= 0 and item.b_kind != "SEA":
        values = {"b": ends}
        _apply_let_go(scene, item, rel, slots, first, values)
        ends = values["b"]
    return ends


def _places_now(scene, item, rel1, slots) -> dict:
    """which -> the place of every end and contact at the one moment ``rel1`` (1, K, 4, 4), as its carrier has it,
    in the holding frame (``_hold_frame``)."""
    starts, centres, axes, _r, _s, _o, _w, _sc = _solve_parts(scene, item, rel1, slots, let_go=False)
    hold = _hold_frame(item, rel1, slots)
    m = None if hold is None else hold[0]
    out = {"a": _to_hold(starts[0], m)}
    for k, i in enumerate(_wheel_indices(item)):
        out[str(i)] = _to_hold(np.concatenate([centres[0, k], axes[0, k]]), m)
    if item.b_kind != "SEA":
        b_slot = _inputs_of(item)[4]
        out["b"] = _to_hold(_end_points(scene, item, rel1, slots, b_slot, let_go=False)[0], m)
    return out


def _refresh_let_go(scene, item, rel, slots, first: int) -> None:
    """Build: the places let go within the frames read (or before them: at the first one) are stored again from
    those frames."""
    sea = _hold_frame(item, rel, slots) is not None
    for which, f0 in _let_goes(item):
        if f0 < first + rel.shape[0]:
            m0 = max(f0 - first, 0)
            got = _places_now(scene, item, rel[m0:m0 + 1], slots)
            if which in got:
                _store_let_go(item, which, f0, sea, got[which])
    if sea:
        for f0 in sorted({f for _w, f in _let_goes(item)}):
            if f0 < first + rel.shape[0]:
                m0 = max(f0 - first, 0)
                _store_lay(item, f0, _lay_down(scene, item, rel[m0:m0 + 1], slots, f0))


def _which_of(item, which) -> str:
    """'a', 'b' or a contact's index as text; raises PathError when that cannot be let go."""
    w = str(which).lower()
    if w == "a":
        if item.a_kind == "SPOOL" and not _held_start(item):
            raise PathError("The start comes off a drum or carousel: it cannot be let go")
        return w
    if w == "b":
        if item.b_kind == "SEA":
            raise PathError("The end hangs into the sea: it lies on the seabed already")
        return w
    try:
        i = int(w)
    except ValueError:
        raise PathError(f"'{which}' is no end or contact of the cable") from None
    if not 0 <= i < len(item.contacts):
        raise PathError(f"The cable has no contact number {i + 1}")
    if item.contacts[i].kind == "GRIP":
        raise PathError(f"'{item.contacts[i].name}' grips the cable: untick its Grips to let the cable run free "
                        "through it")
    if item.contacts[i].kind not in SHAPING:
        raise PathError(f"'{item.contacts[i].name}' is a roller: the cable only rests on it, so there is nothing "
                        "to let go")
    return str(i)


def _drop_let_go_contacts(item) -> None:
    """The places stored for contacts let go are forgotten (the list of contacts changed); Build reads them again."""
    got = _stored_let_go(item)
    keep = {k: v for k, v in got.items() if k in ("a", "b")}
    if keep != got:
        item[LET_GO] = json.dumps(keep)
    if item.get(LAY):
        item[LAY] = "{}"


def _set_let_go_frame(item, which: str, frame: int) -> None:
    if which in ("a", "b"):
        with _quiet(item):
            setattr(item, which + "_let_go_frame", int(frame))
    else:
        c = item.contacts[int(which)]
        with _quiet(c):
            c.let_go_frame = int(frame)


def let_go_frame(item, which) -> int:
    """The frame from which the end or contact ``which`` stays where it was (-1: it stays with its carrier)."""
    w = str(which).lower()
    if w in ("a", "b"):
        return int(getattr(item, w + "_let_go_frame"))
    i = int(w)
    return int(item.contacts[i].let_go_frame) if 0 <= i < len(item.contacts) else -1


def _rel_at(scene, item, slots, frame: int) -> np.ndarray:
    """(1, K, 4, 4): the slots at ``frame`` – from the places read at Build when it is among them, else as they are
    now (the pose shown)."""
    stored = _stored_places(scene, item, slots) if _baked(scene) else None
    if stored is not None and stored[1] <= frame < stored[1] + len(stored[0]):
        return stored[0][frame - stored[1]][None]
    return _rel_now(item, slots)[None]


def let_go(scene, item, which, frame=None) -> None:
    """From ``frame`` on (default: the frame shown) the end ``which`` ("a", "b") or the contact with that index no
    longer moves with its carrier: it stays where it was at that frame – in the seabed's coordinates for a cable
    into the sea (it passes aft with the seabed), else in the cable part's. Its place is read at that frame and
    stored (Build reads it again): from the frames of a built animation, or the pose shown at the frame shown. A
    frame of an animation not built yet only sets the frame – its place is read when the animation is built (the
    pose shown is not that frame's). Raises PathError when it cannot be let go."""
    if item.a_kind == "GROUND":
        raise PathError("A cable into the ground lies still already: nothing of it needs letting go")
    from . import second_end
    w = _which_of(item, which)
    group = second_end.together(item, w)        # (task 0532g: a held second end and its wheel)
    name = index_of(scene, item)
    frame = int(scene.frame_current if frame is None else frame)
    _wheels_, slots, _w, _a, _b = _inputs_of(item)
    stored = _stored_places(scene, item, slots) if _baked(scene) else None
    known = frame == int(scene.frame_current) or \
        (stored is not None and stored[1] <= frame < stored[1] + len(stored[0]))
    rel1 = _rel_at(scene, item, slots, frame) if known else None
    item = _cable(scene, name)
    if len(group) > 1 and not second_end.let_go(scene, item, rel1, slots, frame, stored is not None):
        rel1 = None                             # (nothing holds it in the pose shown: Build works the places out)
    for w in group:
        _set_let_go_frame(item, w, frame)
    if rel1 is not None:
        sea = _hold_frame(item, rel1, slots) is not None
        places = _places_now(scene, item, rel1, slots)
        for w in group:
            _store_let_go(item, w, frame, sea, places[w])
        if sea:
            _store_lay(item, frame, _lay_down(scene, item, rel1, slots, frame))
    else:
        got = _stored_let_go(item)
        if any(w in got for w in group):
            item[LET_GO] = json.dumps({k: v for k, v in got.items() if k not in group})
        _store_lay(item, frame, None)
    changed(scene, item)


def hold(scene, item, which) -> None:
    """The end or contact ``which`` moves with its carrier again (undoes ``let_go``)."""
    w = str(which).lower()
    if w not in ("a", "b"):
        w = str(int(w))
    if let_go_frame(item, w) < 0:
        return
    f0 = let_go_frame(item, w)
    from . import second_end
    group = second_end.together(item, w)        # (task 0532g: a held second end and its wheel)
    for w in group:
        _set_let_go_frame(item, w, -1)
    got = _stored_let_go(item)
    if any(w in got for w in group):
        item[LET_GO] = json.dumps({k: v for k, v in got.items() if k not in group})
    if f0 not in {f for _w, f in _let_goes(item)}:
        _store_lay(item, f0, None)
    changed(scene, item)


def _tight_joint(scene, item) -> tuple:
    """(the cable's speed joint, '') when the winch can keep the cable tight with it, else (None, why)."""
    j = joints.find(scene, item.joint) if item.joint else None
    if j is None or j.motion is None or j.frame is None:
        return None, "its speed joint is gone"
    if j.follows:
        return None, (f"its speed joint '{j.name}' follows '{j.follows}': only a joint that moves by itself can "
                      "keep it tight")
    return j, ""


def _keyed(j) -> bool:
    """Is the joint's value moved by keys that are not the winch's own (an animation step, keys made by hand)?"""
    if j.motion.get(TIGHT):
        return False
    return any(fc.data_path == joints.COUPLING_PATH for fc in _fcurves(j.motion))


def _roles(slots) -> dict:
    return {sl.role: k for k, sl in enumerate(slots) if sl.role}


_PAY_ROLES = (("pay_frame", "pay_motion"), ("sea_pay_frame", "sea_pay_motion"))


def _value_read(item, rel, slots, j) -> np.ndarray:
    """(F,): the speed joint's value at each moment, as the slots show it."""
    roles = _roles(slots)
    for fr, mo in _PAY_ROLES:
        if fr in roles and mo in roles:
            return (np.linalg.inv(rel[:, roles[fr]]) @ rel[:, roles[mo]])[:, 2, 3]
    return np.full(rel.shape[0], joints.get_value(j))


def _with_value(scene, item, rel, slots, j, value) -> np.ndarray:
    """``rel`` as it is with the speed joint at ``value`` (F,) instead of where it was read: the payout's slots, the
    spool's turn and a seabed that moves with the payout go along. (A carrier that a spool's layer follower moves
    does not: Build reads those again.)"""
    value = np.asarray(value, dtype=float)
    old = _value_read(item, rel, slots, j)
    d = value - old
    if not len(d) or float(np.abs(d).max()) == 0.0:
        return rel
    roles = _roles(slots)
    out = rel.copy()
    for fr, mo in _PAY_ROLES:
        if fr in roles and mo in roles:
            local = np.linalg.inv(rel[:, roles[fr]]) @ rel[:, roles[mo]]
            local[:, 2, 3] = value
            out[:, roles[mo]] = rel[:, roles[fr]] @ local
    if "spool" in roles:
        from . import spool as _spool
        sp = _spool.of_cable(scene, item)
        js = _spool._joint(scene, sp) if sp is not None else None
        if js is not None:
            top, f = joints.chain_map(scene, js)
            if top is not None and top.name == j.name:
                turn = np.asarray(f(value), dtype=float) - np.asarray(f(old), dtype=float)
                rz = np.tile(np.eye(4), (len(turn), 1, 1))
                rz[:, 0, 0] = rz[:, 1, 1] = np.cos(turn)
                rz[:, 1, 0] = np.sin(turn)
                rz[:, 0, 1] = -np.sin(turn)
                out[:, roles["spool"]] = rel[:, roles["spool"]] @ rz
    if "sea_bed" in roles:
        from . import paths_sea as _sea
        sea = _sea.decider(scene)
        if sea is not None and not _sea.moves_by_time(scene, sea):
            top, k, _c, sign = _sea._pay_map(scene, sea)
            if top is not None and top.name == j.name:
                u = np.array(sea.sea_dir, dtype=float)
                u[2] = 0.0
                u = u / max(float(np.linalg.norm(u)), 1e-12)
                kb = roles["sea_bed"]
                out[:, kb, :3, 3] += np.einsum("fij,fj->fi", rel[:, kb, :3, :3], (sign * k * d)[:, None] * u[None])
    return out


def _free_of(scene, item, rel, slots, first=None, let_go: bool = True, hangs=None) -> np.ndarray:
    """(F,) metres: the cable's free length at each moment – the drawn path from its start (where it leaves its
    spool) to its end, or to where it arrives on the wheel it hangs from into the sea; NaN where it has no path."""
    parts = _solve_parts(scene, item, rel, slots, first=first, let_go=let_go)
    starts, centres, axes, radii, sides, on0, wraps0, scale = parts
    F = rel.shape[0]
    out = np.full(F, np.nan)
    if item.b_kind == "SEA":
        if not len(radii):
            return out
        from . import paths_sea as _sea
        ar = _sea._Arrive(scene, item, rel, slots, *parts)
        _hang, groups = _sea._hang_offs(scene, item, rel, slots, parts, ar)
        if hangs is not None:                   # (which wheel it hangs from, per moment: task 0125)
            hangs.append(np.asarray(_hang))
        for _h, (idx, a, _hr) in groups.items():
            out[idx] = np.where(a.res["ok"], a.s_arrive, np.nan)
        return out
    ends = _end_points(scene, item, rel, slots, _inputs_of(item)[4], first, let_go)
    res = P.solve_frames(starts, centres, axes, radii, sides, ends, on0, item.b_kind == "WHEEL" and len(radii) > 0,
                         held=True, wraps0=wraps0, grips=grips_of(scene, item, rel, slots, scale) or None)
    return np.where(res["ok"], res["length"] * scale, np.nan)


def free_length(scene, item, cad: bool = False) -> float:
    """The cable's free length (m) in the pose shown – or, with ``cad``, in the CAD pose (every joint at 0, nothing
    paid out): the drawn path from its start, or where it leaves its spool, to its end, or to where it arrives on
    the wheel it hangs from into the sea. NaN when it has no path."""
    slots = _inputs_of(item)[1]
    if cad:
        return float(_free_of(scene, item, _cad_rel(item, {}), slots, let_go=False)[0])
    return float(_free_of(scene, item, _rel_now(item, slots)[None], slots)[0])


def _tighten(scene, item, rel, slots, first, notes=None) -> tuple:
    """(rel, values): the speed joint's value at each moment that keeps the cable tight – the free length as in the
    CAD pose: pay = free length now − free length in CAD – and ``rel`` as it is with the joint there. (rel, None)
    when the cable is not kept tight, or cannot be (the reason goes into ``notes``)."""
    if not item.keep_tight:
        return rel, None
    j, why = _tight_joint(scene, item)
    say = notes.append if notes is not None else (lambda _t: None)
    if j is None:
        say(f"Cable '{label(item)}' cannot be kept tight: {why}")
        return rel, None
    if _keyed(j):
        say(f"Cable '{label(item)}' is not kept tight because an animation step moves its speed '{j.name}'. "
            f"Remove the step in 6 Animation or switch '{tight_label(scene, item)}' off.")
        return rel, None
    L0 = float(_free_of(scene, item, _cad_rel(item, {}), slots, let_go=False)[0])
    if not np.isfinite(L0):
        say(f"Cable '{label(item)}' cannot be kept tight: it has no path in the CAD pose")
        return rel, None
    sign = -1.0 if item.reverse else 1.0
    F = rel.shape[0]
    v = _value_read(item, rel, slots, j)
    hangs: list = []
    for _ in range(TIGHT_ROUNDS if item.a_kind == "SPOOL" else 1):
        hangs.clear()
        new = sign * (_free_of(scene, item, _with_value(scene, item, rel, slots, j, v), slots, first, hangs=hangs)
                      - L0)
        good = np.isfinite(new)
        if not good.all():                      # a moment without a path keeps the value of the one before
            last = np.maximum.accumulate(np.where(good, np.arange(F), -1))
            new = np.where(last >= 0, new[np.maximum(last, 0)], v) if good.any() else v.copy()
        done = float(np.abs(new - v).max(initial=0.0)) <= TIGHT_TOL
        v = new
        if done:
            break
    if hangs and F > 2:                         # a sea cable whose hang-off changes: no step in the payout (task 0125)
        fps = scene.render.fps / max(float(scene.render.fps_base), 1e-9)
        v = ramp_steps(v, hangs[0], max(2, int(round(RAMP * fps))))
    lo, hi = joints.limits(j)
    if (v < lo).any() or (v > hi).any():
        say(f"Cable '{label(item)}': keeping it tight would pay out more than its speed joint '{j.name}' allows")
        v = np.clip(v, lo, hi)
    return _with_value(scene, item, rel, slots, j, v), v


RAMP = 1.0                              # s: a keep-tight sea cable's winch takes this long over a hang-off change


def ramp_steps(v, hang, n: int) -> np.ndarray:
    """(F,): the payout ``v`` with its step where the wheel the cable hangs from changes (``hang`` (F,)) spread over
    the ``n`` frames after it (smoothstep): where the cable leaves a horn and hangs from the quadrant, the free
    length up to the hang-off jumps, the winch does not (task 0125). The trend of the frames around it is kept."""
    v = np.array(v, dtype=float)
    hang = np.asarray(hang)
    F = len(v)
    ks = np.flatnonzero(hang[1:] != hang[:-1]) + 1
    if not len(ks):
        return v
    # the trend is read from frame pairs with no change between them (task 0137: changes 1–2 frames apart counted
    # the next one's step in the trend), and every step from the payout as it came in (they add up, not compound)
    clean = np.ones(F, dtype=bool)              # clean[i]: no change between frames i-1 and i
    clean[0] = False
    clean[ks] = False
    d = np.diff(v, prepend=v[:1])
    steps = []
    for k in ks:
        lo = np.flatnonzero(clean[:k])
        hi = np.flatnonzero(clean[k + 1:]) + k + 1
        before = float(d[lo[-1]]) if len(lo) else None
        after = float(d[hi[0]]) if len(hi) else None
        if before is None and after is None:
            trend = 0.0
        elif before is None or after is None:
            trend = before if after is None else after
        else:
            trend = 0.5 * (before + after)
        steps.append((k, float(d[k]) - trend))
    out = v.copy()
    for k, step in steps:
        if abs(step) < 1e-9:
            continue
        j = np.arange(F - k)
        t = np.clip((j + 1) / float(n), 0.0, 1.0)
        out[k:] -= step * (1.0 - t * t * (3.0 - 2.0 * t))
    return out


def _tight_now(scene, item, rel, slots) -> np.ndarray:
    """The pose shown (``rel``: K, 4, 4): the speed joint set where it keeps the cable tight, when that is more
    than ``TIGHT_TOL`` from where it is. Returns the slots as they are then."""
    if item.b_kind == "SEA":                    # (task 0532g: the vessel goes on while a held end goes down)
        from . import second_end
        rel = second_end.carry_now(scene, item, rel, slots)
    if not item.keep_tight or _baked(scene):
        return rel
    got, v = _tighten(scene, item, rel[None], slots, None)
    if v is None:
        return rel
    j = joints.find(scene, item.joint)
    if abs(joints.get_value(j) - float(v[0])) <= TIGHT_TOL:
        return rel
    joints.set_value(j, float(v[0]), use_limits=False)
    return got[0]


def _write_tight(scene, item, values, first: int) -> None:
    """Build: one key per frame on the speed joint (tagged ``TIGHT``; 'Clear keys' removes them with the others)."""
    j = joints.find(scene, item.joint)
    if j is None or j.motion is None:
        return
    if len(values) == 1:
        joints.set_value(j, float(values[0]), use_limits=False)
        return
    from . import animation
    cb = animation._channelbag(j.motion, "OBJECT")
    animation._write(cb, joints.COUPLING_PATH, 0, [(first + f, float(v), "LINEAR", "AUTO")
                                                   for f, v in enumerate(values)])
    j.motion[TIGHT] = item.name


def set_keep_tight(scene, item, on: bool) -> list[str]:
    """"Winch keeps it tight" on or off (``FRCable.keep_tight``). On: the speed joint is set so the cable's free
    length stays as in the CAD pose (live, and one key per frame at Build). A built animation is taken off first.
    Returns warnings (why it cannot be kept tight)."""
    with _quiet(item):
        item.keep_tight = bool(on)
    return keep_tight_changed(scene, item)


def keep_tight_changed(scene, item) -> list[str]:
    """``keep_tight`` was switched (props.py calls this)."""
    if index_of(scene, item) < 0:
        return []
    name = index_of(scene, item)
    if _baked(scene):
        from . import animation
        animation.clear_keys(scene)             # (its keys were made for the other setting: Build again)
    item = _cable(scene, name)
    notes: list = []
    if item.keep_tight:
        j, why = _tight_joint(scene, item)
        if j is None:
            notes.append(f"Cable '{label(item)}' cannot be kept tight: {why}")
    else:                                       # off: the speed goes back to 0, unless something else moves it
        j, _why = _tight_joint(scene, item)
        if j is not None and not _keyed(j) and not _stepped(scene, item) and joints.get_value(j) != 0.0:
            joints.set_value(j, 0.0, use_limits=False)
    changed(scene, item)
    return notes


def _stepped(scene, item) -> str:
    """The name of the chosen animation when one of its steps moves the cable's speed joint, else ''."""
    s = scene.fresing
    if not item.joint or not 0 <= s.animations_index < len(s.animations):
        return ""
    a = s.animations[s.animations_index]
    return a.name if any(b.joint == item.joint for b in a.blocks) else ""


def tight_label(scene, item) -> str:
    """A wire from a fixed point over a sheave needs no drum."""
    from . import spool
    sp = spool.of_cable(scene, item)
    if (sp is not None and sp.kind == "DRUM") or (item.a_kind == "WHEEL" and _drum_named(item.a_part)):
        return "Winch keeps it tight"
    return "Keep it tight"


def tight_words(scene, item) -> str:
    amount = ut.m(tight_payout(scene, item), 2)
    if tight_label(scene, item) == "Keep it tight":
        return f"Length change {amount}"
    return f"The winch pays out {amount}"


def tight_skipped(scene, item) -> str:
    """'' when "Winch keeps it tight" is off or works; else why the winch does not keep the cable tight (plain
    words: its speed joint follows another one, or a step of the animation moves it)."""
    if not item.keep_tight:
        return ""
    j, why = _tight_joint(scene, item)
    if j is None:
        return why
    if _keyed(j) or _stepped(scene, item):
        return f"a step in 6 Animation moves its speed '{j.name}': that step decides"
    return ""


def tight_payout(scene, item) -> float:
    """Metres the winch has paid out to keep the cable tight, at the frame shown (0 when it is not kept tight)."""
    if not item.keep_tight:
        return 0.0
    j = joints.find(scene, item.joint) if item.joint else None
    if j is None:
        return 0.0
    return (-1.0 if item.reverse else 1.0) * joints.get_value(j)


# ---------------------------------------------------------------------------
# the look: what the material reads, and the group
# ---------------------------------------------------------------------------

def look_of(item) -> list:
    """The four numbers of ``fr_cable_look`` for the cable's settings (pitch m, starts, width, kind); [] for the
    plain look."""
    if item.look not in cable_looks.KINDS:
        return []
    if item.look == "SERVED":
        return look_props(item)[cable_looks.LOOK]
    return cable_looks.look_values(item.look, float(item.diameter), float(item.pitch), HAND * float(item.angle),
                                   float(item.stripe))


def look_props(item) -> dict:
    """Every property the cable's look puts on its part: {name: numbers} (task 0158; {} for the plain look)."""
    if item.look not in cable_looks.KINDS:
        return {}
    if item.look == "SERVED":
        return cable_looks.served_props(
            float(item.diameter), float(item.pitch), float(item.band_width), 2 if item.band_count == "PAIR" else 1,
            float(item.band_gap), float(item.yarn_pitch), HAND * float(item.yarn_angle), float(item.wear),
            float(item.band_wear), tuple(item.yarn_color), tuple(item.band_color),
            0 if item.band_style == "RINGS" else (-1 if item.band_hand == "RIGHT" else 1))
    return {cable_looks.LOOK: cable_looks.look_values(item.look, float(item.diameter), float(item.pitch),
                                                      HAND * float(item.angle), float(item.stripe))}


def _apply_look(scene, item) -> None:
    part = item.part
    if not _alive(scene, part):
        return
    want = look_props(item)
    for key in cable_looks.PROPS:
        values = want.get(key)
        if values:
            have = list(part[key]) if key in part else []
            if len(have) != len(values) or any(abs(a - b) > 1e-9 for a, b in zip(have, values)):
                idprops.store_array(part, key, values)
                part.update_tag()
        elif key in part:
            del part[key]
            part.update_tag()
    _group(scene, item)
    from . import spool as _spool
    _spool.follow_look(scene, item)             # the coil on its drum or carousel too (task 0158)


def _group(scene, item) -> None:
    """Look = Power cable / Steel wire rope: the part goes into the manual group of that name (made with the
    look's material when it is new). Plain: back to where it was – if the app put it there and it is still there."""
    from . import logic
    part = item.part
    s = scene.fresing
    want = GROUPS.get(item.look)
    from . import kinds
    spec = kinds.cable_group(item)              # task 0243: a kind and colour picks the group (shared material)
    if spec is not None:
        want = spec[0]
    cur = part.get("fr_group_manual", "") or ""
    if want:
        if cur == want:
            return
        if WAS not in item:
            item[WAS] = cur
        new = s.groups.get(want) is None
        part["fr_group_manual"] = want
        g = logic.ensure_group(s, want)
        if new:
            g.material = spec[1] if spec is not None else cable_looks.MATERIALS[item.look]
            if spec is not None and spec[2]:
                g.color = spec[2]
    else:
        if WAS not in item:
            return
        was = item[WAS]
        del item[WAS]
        if cur not in GROUPS.values() and cur not in kinds._kind_groups():
            return                              # the user put it somewhere else since: it stays there
        if was:
            part["fr_group_manual"] = was
        else:
            del part["fr_group_manual"]
    # task 0687: only the cable's own part changed group – sort and paint only it (the whole project: 13 s at 100k)
    logic.apply_rules(scene, objs=[part])
    logic.refresh_group_materials(scene, objs=[part])


def _pay_driver(scene, item) -> None:
    """``fr_cable_pay`` on the part = metres paid out x direction + 2.0, by a driver that needs no Python."""
    part = item.part
    if not _alive(scene, part):
        return
    top, k, c, sign = pay_map(scene, item)        # (task 0768: a carried cable pays nothing out)
    path = f'["{cable_looks.PAY}"]'
    ad = part.animation_data
    fc = ad.drivers.find(path) if ad is not None else None
    if top is None or top.motion is None:
        if fc is not None:
            part.driver_remove(path)
        part[cable_looks.PAY] = cable_looks.PAY_BIAS
        return
    expr = joints.expression(k * sign, c * sign + cable_looks.PAY_BIAS)
    if fc is not None and fc.driver.type == "SCRIPTED" and fc.driver.expression == expr and \
            len(fc.driver.variables) == 1 and fc.driver.variables[0].targets[0].id == top.motion:
        return
    if cable_looks.PAY not in part:
        part[cable_looks.PAY] = cable_looks.PAY_BIAS
    part.id_properties_ui(cable_looks.PAY).update(min=-1.0e7, max=1.0e7, soft_min=-1.0e7, soft_max=1.0e7,
                                                  description="Metres of cable paid out + 2 (the cable looks read it)")
    if fc is not None:
        part.driver_remove(path)
    joints._scripted(part.driver_add(path), top.motion, expr)
    part.update_tag()


def _strip(scene, item, part) -> None:
    """A part is no cable any more: modifier, properties, driver and the look's group off."""
    try:
        mod = part.modifiers.get(MOD)
        if mod is not None:
            part.modifiers.remove(mod)
        try:
            part.driver_remove(f'["{cable_looks.PAY}"]')
        except TypeError:
            pass
        for key in (cable_looks.PAY, *cable_looks.PROPS, PART):
            if key in part:
                del part[key]
        if WAS in item:
            from . import logic
            was = item[WAS]
            del item[WAS]
            if (part.get("fr_group_manual", "") or "") in GROUPS.values():
                if was:
                    part["fr_group_manual"] = was
                else:
                    del part["fr_group_manual"]
                logic.apply_rules(scene)
                logic.refresh_group_materials(scene)
        part.update_tag()
    except ReferenceError:
        pass


# ---------------------------------------------------------------------------
# what the rest of the app calls
# ---------------------------------------------------------------------------

def _cad_path(scene, item, memo: dict) -> tuple:
    """The cable's path with everything in the CAD pose: (points (n, 3) world, the metres along it (n,), the
    solve's result). No points when it has no path there."""
    res = _solve_item(scene, item, _cad_rel(item, memo), let_go=False)
    if not res["ok"].all():
        return np.zeros((0, 3)), np.zeros(0), res
    return _at(_cad(item.part, memo), res["points"][0]), res["s"][0] * res["scale"], res


ROUTE_ALONG = math.cos(math.radians(30.0))   # task 0762: a grip is placed on a piece of the route running this close
#                                               to its line (else on the nearest piece)


def route_order(scene, item, memo: dict):
    """Task 0762 (item 7): where each contact lies along the cable's ROUTE – the path in the CAD pose with its grips
    left out, the path its wheels and ends give. One number per contact of ``item`` (m along that path): a wheel the
    middle of its arc, a roller and a grip where the path passes nearest it. With ``at(point, along)`` (the place of
    a point, and the way the route runs there) for a grip that is not in the list yet. None when the route has no
    path in the CAD pose.

    The grips are placed in the list by these numbers, never by ``s`` of different draws (a wheel's ``s`` is written
    at the last draw, in whatever pose it was – one 50 m off put the first grip before the guide sheave, and the cable
    then looped back over the tensioner), and never by a path that runs through the grips as they are (a grip out of
    order makes that path loop, which then kept it out of order)."""
    _STATE["no_grips"] += 1
    try:
        pts, s_line, res = _cad_path(scene, item, memo)
    finally:
        _STATE["no_grips"] -= 1
    if len(pts) < 2:
        return None
    a, ab = pts[:-1], pts[1:] - pts[:-1]
    ll = np.einsum("ij,ij->i", ab, ab)
    heads = ab / np.sqrt(np.maximum(ll, 1e-300))[:, None]

    def at(p, along=None):
        p = np.asarray(p, dtype=float)
        f = np.clip(np.einsum("ij,ij->i", p - a, ab) / np.maximum(ll, 1e-300), 0.0, 1.0)
        dist = np.linalg.norm(a + ab * f[:, None] - p, axis=1)
        dist = np.where(ll > 0.0, dist, np.inf)
        if along is not None:
            u = _unit(np.asarray(along, dtype=float))
            lined = np.abs(heads @ u) >= ROUTE_ALONG
            if lined.any():
                dist = np.where(lined, dist, np.inf)
        k = int(np.argmin(dist))
        return float(s_line[k] + f[k] * (s_line[k + 1] - s_line[k])), heads[k]

    out, w = [], 0
    for c in item.contacts:
        if c.kind in SHAPING and w < len(res["first"]):
            lo, n = int(res["first"][w]), int(res["counts"][w])
            out.append(0.5 * float(s_line[lo] + s_line[lo + n - 1]))
            w += 1
            continue
        d = _row_of(c, memo)
        if c.kind == "GRIP":
            mid = np.asarray(d["centre"], float) + np.asarray(d["normal"], float) * (0.5 * float(item.diameter))
            out.append(at(mid, d["axis"])[0])
        else:
            out.append(at(d["centre"])[0])
    return out, at


def _free_ends(scene, item) -> None:
    """A free end runs straight on for the length typed (0 = as drawn in CAD): its point moves along the line on
    which the cable leaves its last bend."""
    wheels = _wheels(item)
    if not wheels or not _usable(scene, item):
        return
    todo = []
    for key, k in (("a", 0), ("b", -1)):
        if not getattr(item, key + "_free_end") or getattr(item, key + "_kind") != "FIXED" or \
                getattr(item, key + "_part") != wheels[k].carrier:
            continue
        if getattr(item, key + "_free") > 0.0:
            todo.append((key, k))
        elif key + "_cad_point" in item:        # 0: where CAD drew its end
            cad = tuple(float(v) for v in item[key + "_cad_point"])
            if max(abs(a - b) for a, b in zip(cad, getattr(item, key + "_point"))) > 1e-7:
                with _quiet(item):
                    setattr(item, key + "_point", cad)
    if not todo:
        return
    memo: dict = {}
    res = _solve_item(scene, item, _cad_rel(item, memo), let_go=False)
    if not res["ok"].all():
        return
    pts, scale = res["points"][0], res["scale"]
    for key, k in todo:
        want = float(getattr(item, key + "_free"))
        if key == "a":
            end, leaves = pts[0], pts[int(res["first"][0])]
        else:
            end, leaves = pts[-1], pts[int(res["first"][-1]) + int(res["counts"][-1]) - 1]
        run = float(np.linalg.norm(end - leaves))
        if run <= 1e-9 or abs(run * scale - want) < 1e-6:
            continue
        new = leaves + (end - leaves) / run * (want / scale)
        to_carrier = np.linalg.inv(_cad(wheels[k].carrier, memo)) @ _cad(item.part, memo)
        with _quiet(item):
            setattr(item, key + "_point", tuple(_at(to_carrier, new)))


def changed(scene, item) -> None:
    """A setting of ``item`` changed (props.py calls this): its couplings, its look and its shape are brought up
    to date – along a built animation too, from the places read at Build."""
    if _STATE["busy"] or index_of(scene, item) < 0:
        return
    name = index_of(scene, item)
    from . import paths_sea as _sea
    _sea.sync_bed(scene)                        # the seabed's motion: the payout's sign, the speed (task 0081)
    item = _cable(scene, name)
    if _alive(scene, item.part):
        if item.get("look_was", item.look) != item.look:      # another look: its usual pitch, unless one was typed
            was = item["look_was"]
            usual = _usual_pitch(was, float(item.diameter))
            if abs(item.pitch - usual) < 1e-6 or abs(item.pitch - 0.5) < 1e-9:
                with _quiet(item):
                    item.pitch = _default_pitch(item)
        item["look_was"] = item.look
        _STATE["busy"] += 1
        try:
            _couple(scene, item)
            item = _cable(scene, name)
            _apply_look(scene, item)
            _pay_driver(scene, item)
            _free_ends(scene, item)
            if item.still or not _baked(scene):           # (with a built animation: moving is what Build found)
                can = _can_move(item)
                if item.moving != can:
                    with _quiet(item):
                        item.moving = can
                if item.still:
                    _drop_places(scene, item)
                _STATE["last"].pop(_k(scene, item), None)
        finally:
            _STATE["busy"] -= 1
    _rebuild(scene, item)
    item = _cable(scene, name)
    if len(item.riders):                        # things on the cable: placed again for the new path (task 0081)
        from . import paths_riders as _riders
        _riders.sync(scene, item)


def cable_renamed(scene, item) -> None:
    """The cable ``item`` has a new name (``FRCable.name``'s update; task 0160, bug hunt 0147 row 2): the drums and
    carousels it comes off, the joints the app made for it, its riders' run and its shapes mesh follow. The name they
    knew is ``name_was`` (set when the cable is made and when an older project opens)."""
    if scene is None or not hasattr(scene, "fresing"):
        return
    old, new = item.name_was, item.name
    if old == new:
        return
    if new and any(it.name == new for it in scene.fresing.cables if it != item):
        item.name = _unique(scene, new)         # (two cables of one name: their drums could not tell them apart; the
        return                                  # callback runs again with the free name)
    item["name_was"] = new
    if not old:                                 # (a cable of an appended older scene: the one name nothing has)
        names = {it.name for it in scene.fresing.cables}
        lost = {sp.cable for sp in scene.fresing.spools if sp.cable and sp.cable not in names}
        old = lost.pop() if len(lost) == 1 else ""
    if not old or not new:
        return
    from . import paths_ground, paths_riders, spool
    spool.cable_renamed(scene, old, new)
    paths_ground.cable_renamed(scene, item, old, new)
    for j in scene.fresing.joints:
        if j.motion is not None and j.motion.get(TAG) == old:
            j.motion[TAG] = new
    run = bpy.data.objects.get(f"{paths_riders.RUN} {old}")
    if run is not None and run.get(paths_riders.TAG) is not None:
        run.name = f"{paths_riders.RUN} {new}"
        run[paths_riders.TAG] = new
    for ob in scene.objects:
        if ob.get(paths_riders.TAG) == old:
            ob[paths_riders.TAG] = new
    if item.shapes is not None and item.shapes.name.startswith(SHAPES):
        item.shapes.name = f"{SHAPES} {new}"
    if item.drawn:                              # task 0240: its own object and the CAD parts it replaces
        from . import drawn
        drawn.renamed(item, old)


def joint_renamed(scene, old: str, new: str) -> None:
    """A joint was renamed (joints.rename): the cables' speed joints, the contacts' turn and swivel joints and the
    couplings put aside at Build (swivels, rollers) name it by its new name (task 0137)."""
    if not old or old == new:
        return
    from . import paths_ground, paths_rollers, paths_swivel
    paths_ground.joint_renamed(scene, old, new)
    for it in scene.fresing.cables:
        if it.joint == old:
            with _quiet(it):
                it.joint = new
        for c in it.contacts:
            with _quiet(c):
                if c.joint == old:
                    c.joint = new
                if c.swivel == old:
                    c.swivel = new
    for j in scene.fresing.joints:
        m = j.motion
        if m is None:
            continue
        for key in (paths_swivel.WAS, paths_rollers.WAS):
            raw = m.get(key)
            if not raw:
                continue
            try:
                d = json.loads(raw)
            except (TypeError, ValueError):
                continue
            if isinstance(d, dict) and d.get("follows") == old:
                d["follows"] = new
                m[key] = json.dumps(d)


def contact_changed(scene, contact) -> None:
    """A contact's "Turns with the cable" changed (props.py calls this)."""
    if _STATE["busy"]:
        return
    item, _index = _owner(scene, contact)
    if item is not None:
        _couple(scene, item)


def _guarded(scene, item, change, why: str) -> None:
    """Make a change to the contacts or ends and draw the path again; when the cable then has no path, put
    everything back and raise PathError(why + the reason)."""
    name = index_of(scene, item)
    snap = _snapshot(item)
    _STATE["busy"] += 1
    try:
        change()
        item = _cable(scene, name)
        if len(item.contacts) != len(snap["contacts"]):
            _drop_let_go_contacts(item)         # (their places were kept by the contacts' places in the list)
        _STATE["rest"].clear()
        res = None
        if _usable(scene, item):
            _set_cad_wraps(scene, item)         # (what was asked for is what the cable is drawn like from now on)
            _wheels_, slots, _w, _a, _b = _inputs_of(item)
            res = _solve_item(scene, item, _rel_now(item, slots)[None])
        if res is not None and not res["ok"].all():
            _restore(item, snap)
            raise PathError(f"{why}: {res['problems'].get(0, 'the cable has no path then')}")
    finally:
        _STATE["busy"] -= 1


def _axis_of(ob, hit, budget=None):
    """The round face axis of ``ob`` that is meant, as (a point on it, its direction) in the part's own
    coordinates: an axis the part is round all the way about when it has one (a sheave: its bore, groove and
    flanges are one line, whatever was clicked), else the axis of the round face that was clicked (a chute's
    trough); with nothing clicked the widest. None when the part has no round face. ``budget`` (seconds): a mouse
    move – ``round_parts.WAIT`` when the part's roundness is not worked out within it (task 0761)."""
    got = _axis_k(ob, hit, budget)
    if got is None or got is round_parts.WAIT:
        return got
    e, k = got
    return e.axes[k, :3], e.d[k]


def _axis_k(ob, hit, budget=None):
    """``_axis_of`` as (the mesh's ``round_parts.Entry``, the axis' place in it); None, or WAIT (see there)."""
    me = ob.data
    if me is None or "fr_axes" not in me:
        return None
    e = round_parts.of(me, budget)               # task 0761: once per mesh (it took minutes on a big part)
    if e is round_parts.WAIT:
        return e
    if not len(e.axes):
        return None
    pool, size = e.pool, e.size
    if hit is not None and len(pool) > 1:
        d = e.d
        local = _at(np.linalg.inv(_world(ob)), np.array(hit, dtype=float))
        rel = local - e.axes[pool, :3]
        rho = np.linalg.norm(rel - d[pool] * np.einsum("ij,ij->i", rel, d[pool])[:, None], axis=1)
        return e, int(pool[int(np.argmin(np.abs(rho - size)))])
    return e, e.k0


def add_contact(scene, item, ob, hit=None) -> int:
    """A clicked part joins the path: a roller when the cable already runs over it, else something the cable goes
    round (a sheave when it is round all the way, else a chute). ``hit``: the point clicked (world) – the cable
    is laid on that side of it. Returns its place in the list. Raises PathError in plain words."""
    name = _part_name(ob) or "Nothing"
    if not _usable(scene, item):
        raise PathError("This cable is switched off: tick it in the list first." if (item.part is not None
                        and not item.enabled) else "This cable has no path yet: use 'From CAD cable' first.")
    if ob is None or ob.type != "MESH" or ob.get(build.PROP_KIND) != "part" or ob == item.part:
        raise PathError(f"'{name}' is not a part the cable can run over.")
    if item.a_kind == "GROUND":
        from . import paths_ground
        return paths_ground.add_wheel(scene, item, ob, hit if hit is not None else _world(ob)[:3, 3])
    from . import route_help
    if hit is not None:                         # task 0851e: a click on a sheave's side, hub or pin means its groove
        ob, hit = route_help.meant_wheel(scene, ob, hit)
        name = _part_name(ob) or "Nothing"
    got = _axis_k(ob, hit)
    if got is None:
        raise PathError(f"'{name}' has no round face: the cable needs a roller, a sheave or a round chute.")
    e, k = got
    found = e.axes[k, :3], e.d[k]
    memo: dict = {}
    w = flex._cad_world(ob, memo)
    origin, axis = _at(w, found[0]), _unit(w[:3, :3] @ found[1])
    verts, tris = flex._mesh_arrays(ob.data)
    vw = _at(w, verts)
    full = round_parts.full_about(ob, k, w, origin, axis)
    cable_r = 0.5 * float(item.cad_diameter or item.diameter)
    line, s_line, _res = _cad_path(scene, item, memo)    # the path as it is, in the CAD pose (world)
    if len(line) < 2:
        raise PathError("This cable has no path in the CAD pose: use 'From CAD cable' first.")
    # where along its axis the cable lies: where it was clicked, else where the cable passes nearest
    hit_cad = None
    if hit is not None:
        hit_cad = _at(w @ np.linalg.inv(_world(ob)), np.array(hit, dtype=float))
        at = float((hit_cad - origin) @ axis)
    else:
        rel = line - origin
        at = float((rel @ axis)[int(np.argmin(np.linalg.norm(rel - np.outer(rel @ axis, axis), axis=1)))])
    place, seat = P.seat(vw, tris, origin, axis, at, cable_r, search=2.0 * cable_r)
    here = float(P.surface_radius(vw, tris, origin, axis, at, 0.5 * cable_r))
    if seat <= 0.0 or here <= 0.0 or seat > here + cable_r - max(0.0002, 0.02 * cable_r):
        # no groove there (a plain roller, a drum's barrel: ``seat`` may sit anywhere within its search): the cable
        # lies where it is, on the surface
        place, seat = at, here + cable_r
    if here <= 0.0:
        raise PathError(f"The cable does not reach '{name}': it has no round surface where the cable would lie.")
    centre = origin + axis * float(place)
    surface = float(P.surface_radius(vw, tris, origin, axis, float(place), 0.5 * cable_r)) or seat - cable_r
    for c in item.contacts:
        if c.part == ob and np.linalg.norm(_row_of(c, memo)["centre"] - centre) < 0.5 * seat:
            raise PathError(f"'{name}' is in the cable's list already.")
    row = {"centre": centre, "axis": axis, "radius": float(seat), "surface": surface, "side": 1, "s": 0.0,
           "wrap": 0.0, "gap": 0.0, "full": full, "part": ob, "name": name, "note": "", "user": True}
    # does the cable run over it already (a roller)? its nearest pass lies at the seat's distance, square across
    seg = line[1:] - line[:-1]
    t = np.clip(np.einsum("ij,ij->i", centre - line[:-1], seg) / np.maximum(np.einsum("ij,ij->i", seg, seg), 1e-18),
                0.0, 1.0)
    foot = line[:-1] + seg * t[:, None]
    dist = np.linalg.norm(np.cross(foot - centre, axis), axis=1)
    i = int(np.argmin(dist))
    heading = _unit(seg[i])
    s_at = float(s_line[i] + t[i] * (s_line[i + 1] - s_line[i]))
    tol = max(P.TOUCH_TOL[0], P.TOUCH_TOL[1] * cable_r)
    passes = abs(float(dist[i]) - seat) <= tol and abs(float(heading @ axis)) < math.sin(P.SQUARE)
    iname = index_of(scene, item)
    was = route_help.came_from(item, ob)        # task 0851e: taken off before – it goes back to its place and side
    back = None
    if was is not None:
        row["kind"] = "SHEAVE" if full else "CHUTE"
        back = _fit_wheel(scene, item, row, None, memo, place=was[0], sides=(was[1],)) or \
            _fit_wheel(scene, item, row, None, memo, place=was[0], sides=(-was[1],))
    if back is not None:
        index, row = back
        row.pop("arc")
    elif passes and full:
        row.update(kind="ROLLER", side=P._side(foot[i], centre, axis, heading), s=s_at, gap=float(dist[i]) - seat)
        index = next((n for n, c in enumerate(item.contacts) if c.s > s_at), len(item.contacts))
    else:
        if hit_cad is None and float(dist[i]) > seat + 2.0 * cable_r:
            raise PathError(f"The cable does not reach '{name}': it passes {_mmu(float(dist[i]) - seat)} from "
                            "it. Click the place on it where the cable should lie.")
        row["kind"] = "SHEAVE" if full else "CHUTE"
        hit_dir = None
        if hit_cad is not None:
            h = hit_cad - centre
            h = h - axis * float(h @ axis)
            hit_dir = _unit(h) if float(np.linalg.norm(h)) > 1e-9 else None
        best = _fit_wheel(scene, item, row, hit_dir, memo)
        if best is None:
            raise PathError(f"The cable does not reach '{name}': it cannot be laid round it from where it runs "
                            "now. Click the place on it where the cable should lie, or add the parts before it "
                            "first.")
        index, row = best
        arc = row.pop("arc")
        if not full:                            # a chute: is its surface really round where the cable would bend?
            take = arc[np.unique(np.linspace(0, len(arc) - 1, min(len(arc), 9)).round().astype(int))]
            if _points_on(vw, tris, take, cable_r + tol) < UNDER * len(take):
                raise PathError(f"The cable would not lie on '{name}': it is not round where the cable would bend "
                                "round it. Pick a sheave, a roller or a round chute.")

    def change():
        it = _cable(scene, iname)
        _set_removed(it, [r for r in removed_of(it) if not (r.get("uid") and r["uid"] == _uid(ob))])
        _make_joints(scene, it, [row], memo)
        it = _cable(scene, iname)
        if "carrier" not in row:
            row["carrier"] = ob
        rows = [_row_of(c, memo) for c in it.contacts]
        rows.insert(index, row)
        with _quiet(it):
            it.contacts.clear()
            for d_ in rows:
                _write_contact(it.contacts.add(), d_, memo)
            it.contacts_index = index
        _reseat_ends(scene, it, memo)

    before = {j.name for j in scene.fresing.joints}
    try:
        _guarded(scene, item, change, f"'{name}' cannot join the path")
    except PathError:
        _remove_joints(scene, [j.name for j in scene.fresing.joints if j.name not in before])
        raise
    item = _cable(scene, iname)
    _notes_of_joints(scene, item, {})
    _couple(scene, item)
    item = _cable(scene, iname)
    with _quiet(item):
        item.moving = _can_move(item)
    forget()
    _rebuild(scene, item)
    return index


def _fit_wheel(scene, item, row: dict, hit_dir, memo: dict, place: int | None = None, sides=(1, -1)):
    """Where in the list and on which side a new wheel goes: every place and both sides are tried in the CAD
    pose. Of those that give a path that really goes round it and – when a point was clicked – whose arc holds that
    point, the shortest wins (task 0851e: the arc with the point nearest its middle won, whatever detour the cable
    made for it). ``place``: only before the contact now at that place in the list; ``sides``: only these. Returns
    (index among all contacts, the row) or None."""
    wheels = _wheels(item)
    rows = [_row_of(c, memo) for c in wheels]
    inv = np.linalg.inv(_cad(item.part, memo))
    scale = _scale(_cad(item.part, memo))

    def local(p):
        return _at(inv, p)

    def end(key):
        ob = getattr(item, key + "_part")
        return _at(inv @ _cad(ob, memo), np.array(getattr(item, key + "_point"), dtype=float))

    on0, on1 = item.a_kind == "WHEEL" and bool(wheels), item.b_kind == "WHEEL" and bool(wheels)
    best = None
    lo, hi = (1 if on0 else 0), (len(rows) - 1 if on1 else len(rows))
    if place is not None:
        lo = hi = min(max(sum(1 for c in item.contacts[:place] if c.kind in SHAPING), lo), hi)
    for k in range(lo, hi + 1):
        for side in sides:
            cand = rows[:k] + [dict(row, side=side)] + rows[k:]
            ws = [P.Wheel(local(d["centre"]), _unit(inv[:3, :3] @ d["axis"]),
                          (d["radius"] + (0.0 if d["kind"] == "BEND" or item.cad_diameter <= 0.0
                                          else 0.5 * (item.diameter - item.cad_diameter))) / scale, d["side"])
                  for d in cand]
            path = P.solve(end("a"), ws, end("b"), on0, on1, held=True)
            if not path.ok or path.wrap[k] < math.radians(0.5):
                continue
            first, n = int(path.first[k]), int(path.counts[k])
            score = float(path.length)
            if hit_dir is not None:
                mid = _unit(path.points[first + n // 2] - ws[k].centre) if n > 2 else \
                    _unit(0.5 * (path.points[first] + path.points[first + n - 1]) - ws[k].centre)
                off = math.acos(float(np.clip(mid @ _unit(inv[:3, :3] @ hit_dir), -1.0, 1.0)))
                if off > 0.5 * float(path.wrap[k]) + math.radians(5.0):
                    continue                    # the clicked point is not on this arc
            if best is None or score < best[0]:
                s_mid = 0.5 * float(path.s[first] + path.s[first + n - 1]) * scale
                best = (score, k, dict(row, side=side, s=s_mid, wrap=float(path.wrap[k]),
                                       arc=_at(_cad(item.part, memo), path.points[first:first + n])))
    if best is None:
        return None
    _length, k, new = best
    # its place among all contacts: after the wheel before it, by its place along the cable among the rollers
    index, seen = len(item.contacts), 0
    for n, c in enumerate(item.contacts):
        if c.kind in SHAPING:
            if seen == k:
                index = n
                break
            seen += 1
    while (index > 0 and item.contacts[index - 1].kind in ("ROLLER", "GRIP")
           and item.contacts[index - 1].s > new["s"]):
        index -= 1
    return index, new


def _reseat_ends(scene, item, memo: dict) -> None:
    """An end that starts on its first wheel, or a free end, stays with the wheel (else the roller) that is first (last)
    now."""
    wheels = _wheels(item)
    for key in ("a", "b"):
        kind, free = getattr(item, key + "_kind"), getattr(item, key + "_free_end")
        ob = getattr(item, key + "_part")
        if kind == "WHEEL" and not wheels:
            want, kind = _free_with(item, key == "a"), "FIXED"
        elif kind == "WHEEL" or free:
            want = _free_with(item, key == "a")
        else:
            continue
        if want == ob and kind == getattr(item, key + "_kind"):
            continue
        p = np.array(getattr(item, key + "_point"), dtype=float)
        move = np.linalg.inv(_cad(want, memo)) @ _cad(ob, memo) if _alive(scene, ob) else np.eye(4)
        with _quiet(item):
            setattr(item, key + "_kind", kind)
            setattr(item, key + "_part", want)
            setattr(item, key + "_uid", _uid(want))
            setattr(item, key + "_point", tuple(_at(move, p)))
        if key + "_cad_point" in item:
            item[key + "_cad_point"] = [float(v) for v in _at(move, np.array(item[key + "_cad_point"], dtype=float))]


def remove_contact(scene, item, index: int) -> None:
    """Take a contact off the list: the joint the app made for it goes, one the user made stops following the
    cable. Raises PathError when the cable has no path without it."""
    if not 0 <= index < len(item.contacts):
        return
    if item.a_kind == "GROUND":
        from . import paths_ground
        return paths_ground.remove_wheel(scene, item, index)
    iname = index_of(scene, item)
    c = item.contacts[index]
    cname, joint, made, coupled = c.name, c.joint, bool(c.made_joint), bool(c.coupled)
    grip = (c.tracks, c.squeeze if c.squeeze_made else "") if c.kind == "GRIP" else None
    shared = any(o.joint == joint for k, o in enumerate(item.contacts) if k != index) if joint else False

    def change():
        it = _cable(scene, iname)
        memo: dict = {}
        gone = it.contacts[index]               # (a model update leaves it off, task 0192; Add puts it back, 0851e)
        if not gone.user or (gone.kind in SHAPING and gone.part_uid):
            _remember_removed(scene, it, it.contacts[index])
        with _quiet(it):
            it.contacts.remove(index)
            it.contacts_index = max(0, min(it.contacts_index, len(it.contacts) - 1))
        _reseat_ends(scene, it, memo)

    _guarded(scene, item, change, f"Without '{cname}' the cable has no path")
    if grip is not None:                        # (a grip: off for good, its made squeeze joint goes – task 0532c)
        from . import grips as _grips
        _grips.grip_removed(scene, _cable(scene, iname), *grip)
    if joint and not shared:
        if made:
            _remove_joints(scene, [joint])
        elif coupled:
            j = joints.find(scene, joint)
            if j is not None and j.follows == _cable(scene, iname).joint:
                joints.set_follows(scene, j, "")
    item = _cable(scene, iname)
    with _quiet(item):
        item.moving = _can_move(item)
    forget()
    _rebuild(scene, item)


def flip_contact(scene, item, index: int) -> None:
    """The cable goes round the other side of this contact (a roller: it turns the other way). Raises PathError
    when it cannot."""
    if not 0 <= index < len(item.contacts):
        return
    if item.a_kind == "GROUND":
        from . import paths_ground
        return paths_ground.flip(scene, item, index)
    iname = index_of(scene, item)
    cname = item.contacts[index].name

    def change():
        c = _cable(scene, iname).contacts[index]
        with _quiet(c):
            c.side = -int(c.side)
            c.user = True

    _guarded(scene, item, change, f"The cable cannot go round the other side of '{cname}'")
    item = _cable(scene, iname)
    _couple(scene, item)
    _rebuild(scene, _cable(scene, iname))


LATER_KINDS = ("SHEAVE", "CHUTE")       # task 0762: the contacts that can be reached only later


def reaches_later(c) -> bool:
    """Task 0762 (item 6): "Only when the cable reaches it" – the contact's wrap in the CAD pose is 0, set by hand: the
    cable runs straight past it until the straight meets it (a pulley on a frame that tilts up into the cable)."""
    return c.kind in LATER_KINDS and bool(c.wrap_user) and 0.0 <= float(c.wrap_cad) < 1e-6


def _lifted_in_cad(scene, item, index: int):
    """(path, lifted): does the cable have a path in the CAD pose, and does it pass the wheel at contact ``index``
    straight (lifted) there – as the contacts are set now."""
    wheels = _wheels(item)
    c = item.contacts[index]
    i = next((k for k, w in enumerate(wheels) if w == c), -1)
    res = _solve_item(scene, item, _cad_rel(item, {}), known=False, let_go=False)
    ok = bool(res["ok"].all())
    lifted = np.asarray(res.get("lifted", np.zeros((1, len(wheels)), dtype=bool)), dtype=bool)
    return ok, ok and i >= 0 and bool(lifted[0, i]), float(res["wrap"][0, i]) if ok and i >= 0 else 0.0


def approach_side(scene, item, index: int) -> int:
    """Task 0768 (item 5): the side of the wheel at contact ``index`` that faces the cable's run in the CAD pose (+1 /
    -1 as a contact's ``side``; 0 when there is no path): the side on which the straight run meets the wheel when the
    wheel comes up to it – where a wheel reached later must be bent round. The run is the straight from where the
    cable leaves what comes before the wheel to where it reaches what comes after it (the wheel's own arc left out,
    whichever side it is drawn round now)."""
    memo: dict = {}
    line, _s, res = _cad_path(scene, item, memo)
    if len(line) < 2:
        return 0
    c = item.contacts[index]
    i = next((k for k, w in enumerate(_wheels(item)) if w == c), -1)
    row = _row_of(c, memo)
    centre, axis = np.asarray(row["centre"], dtype=float), _unit(np.asarray(row["axis"], dtype=float))
    if i >= 0 and "first" in res and float(res["wrap"][0, i]) > math.radians(0.1):
        firsts, counts = np.asarray(res["first"]).reshape(-1), np.asarray(res["counts"]).reshape(-1)
        p0 = line[int(firsts[i - 1] + counts[i - 1] - 1)] if i > 0 else line[0]          # leaves what is before
        p1 = line[int(firsts[i + 1])] if i + 1 < len(firsts) else line[-1]               # reaches what is after
        if float(np.linalg.norm(p1 - p0)) > 1e-9:
            t = float(np.clip((centre - p0) @ (p1 - p0) / float((p1 - p0) @ (p1 - p0)), 0.0, 1.0))
            return P._side(p0 + (p1 - p0) * t, centre, axis, _unit(p1 - p0))
    seg = line[1:] - line[:-1]
    t = np.clip(np.einsum("ij,ij->i", centre - line[:-1], seg) / np.maximum(np.einsum("ij,ij->i", seg, seg), 1e-18),
                0.0, 1.0)
    foot = line[:-1] + seg * t[:, None]
    dist = np.linalg.norm(np.cross(foot - centre, axis), axis=1)
    k = int(np.argmin(dist))
    if float(np.linalg.norm(seg[k])) < 1e-12:
        return 0
    return P._side(foot[k], centre, axis, _unit(seg[k]))


def set_reaches_later(scene, item, index: int, on: bool) -> str:
    """Task 0762 (item 6): tick (``on``) or untick "Only when the cable reaches it" on a sheave or chute. Ticked: its
    wrap in the CAD pose is 0 (``wrap_cad``, kept by every reading as set by hand, ``wrap_user``) and the cable goes
    round the side where it comes onto it – the side on which, in the CAD pose, the cable passes it without touching
    (the solver lifts it there) –, so the cable runs straight past it until the straight meets it and then bends round
    it, with no warning at Build (task 0768: on the side facing the straight run, whatever side the row had).
    Unticked: it is a wheel the cable goes round from the start again (its side the one it can be drawn round in the
    CAD pose). Returns a sentence for the user. Raises PathError (nothing changed)."""
    if not 0 <= index < len(item.contacts):
        raise PathError("Pick a contact in the list first.")
    c0 = item.contacts[index]
    cname = c0.name
    if item.a_kind == "GROUND":
        raise PathError("A cable that comes from the ground lies on its wheels from the start.")
    if c0.kind not in LATER_KINDS:
        raise PathError(f"'{cname}' is not a sheave or a chute: only a wheel the cable bends round can be reached "
                        "later.")
    if reaches_later(c0) == bool(on):
        return ""
    iname = index_of(scene, item)

    def change():
        it = _cable(scene, iname)
        c = it.contacts[index]
        was = (int(c.side), float(c.wrap_cad), bool(c.wrap_user), bool(c.user))
        for side in (was[0], -was[0]):
            with _quiet(c):
                c.side, c.user = side, True
                c.wrap_cad, c.wrap_user = (0.0, True) if on else (-1.0, False)
            ok, lifted, wrap = _lifted_in_cad(scene, _cable(scene, iname), index)
            c = _cable(scene, iname).contacts[index]
            if ok and (lifted if on else (not lifted and wrap > math.radians(0.5))):
                if on:                          # task 0768 (item 5): the side the straight run comes onto it
                    near = approach_side(scene, _cable(scene, iname), index)
                    if near and near != side:
                        with _quiet(c):
                            c.side = near
                        ok2, lifted2, _w = _lifted_in_cad(scene, _cable(scene, iname), index)
                        c = _cable(scene, iname).contacts[index]
                        if not (ok2 and lifted2):
                            with _quiet(c):
                                c.side = side
                return
        with _quiet(c):                         # (neither side does: as it was)
            c.side, c.wrap_cad, c.wrap_user, c.user = was
        if on:
            raise PathError(f"The cable touches '{cname}' already in the CAD pose, on either side: it goes round it "
                            "from the start. Tick this for a wheel the cable does not reach yet")
        raise PathError(f"The cable cannot be drawn round '{cname}' in the CAD pose")

    _guarded(scene, item, change, f"'{cname}' cannot be set that way")
    item = _cable(scene, iname)
    _couple(scene, item)
    _rebuild(scene, _cable(scene, iname))
    if on:
        return (f"Cable '{label(item)}' runs straight past '{cname}' until it reaches it, then bends round it on that "
                "side")
    return f"Cable '{label(item)}' goes round '{cname}' from the start again"


def _touches(scene, ob, p, room: float) -> bool:
    """The place ``p`` (CAD pose, world) lies within ``room`` of the part's surface."""
    from mathutils.bvhtree import BVHTree
    if ob.type != "MESH" or not len(ob.data.vertices):
        return False
    verts, tris = flex._mesh_arrays(ob.data)
    m = _cad(ob, {})
    tree = BVHTree.FromPolygons([tuple(v) for v in verts], [tuple(t) for t in tris], all_triangles=True)
    near = tree.find_nearest(Vector(_at(np.linalg.inv(m), p)))[0]
    return near is not None and float(np.linalg.norm(_at(m, np.array(near, dtype=float)) - p)) <= room


def _end_moved_to(scene, item, key: str, spot: dict, memo: dict):
    """Task 0851e: where the end goes when another part was clicked for it (CAD pose, world): on the place clicked, the
    cable's skin on it – or None: it lies on that part already."""
    ob, cable_r = spot["part"], 0.5 * float(item.cad_diameter or item.diameter)
    line, _s, _res = _cad_path(scene, item, memo)
    if not len(line) or _touches(scene, ob, line[0] if key == "a" else line[-1], cable_r + 0.002):
        return None
    p = np.asarray(spot["point"], dtype=float) + np.asarray(spot["dir"], dtype=float) * cable_r
    return _at(_cad(ob, memo) @ np.linalg.inv(_world(ob)), p)


def set_end(scene, item, end: str, ob=None, spot: dict | None = None) -> None:
    """End "A" (the start) or "B" stays with the part ``ob`` from now on, where it is now; None: a free end again
    (it stays with the last thing the cable touches: ``last_touched``). ``spot`` (``drawn.spot`` of a click on ``ob``,
    task 0851e): the end goes to the place clicked, when it does not lie on that part already; the bends it was drawn
    with there go. Raises PathError."""
    key = end.lower()
    if key not in ("a", "b"):
        raise PathError("Pick end A or end B.")
    if item.a_kind == "GROUND":
        raise PathError("This cable comes from the ground and goes into the ground: its ends sit on no part.")
    if not _usable(scene, item):
        raise PathError("This cable is switched off: tick it in the list first." if (item.part is not None
                        and not item.enabled) else "This cable has no path yet: use 'From CAD cable' first.")
    if ob is not None and (ob.get(build.PROP_KIND) not in build.MODEL_KINDS or ob == item.part):
        raise PathError(f"'{_part_name(ob)}' is not a part of the model the end can sit on.")
    iname = index_of(scene, item)
    memo: dict = {}
    line, _s, _res = _cad_path(scene, item, memo)
    if not len(line):
        raise PathError("This cable has no path in the CAD pose: use 'From CAD cable' first.")
    point = line[0] if key == "a" else line[-1]          # where the end is, CAD pose (world)
    to = _end_moved_to(scene, item, key, spot, memo) if ob is not None and spot is not None else None
    if to is not None:
        point = to

    def change():
        it = _cable(scene, iname)
        if to is not None:                      # (the bends at the old end led to it)
            with _quiet(it):
                while len(it.contacts) and it.contacts[0 if key == "a" else -1].kind == "BEND":
                    it.contacts.remove(0 if key == "a" else len(it.contacts) - 1)
                it.contacts_index = max(0, min(it.contacts_index, len(it.contacts) - 1))
        target = ob
        if target is None:
            target = _free_with(it, key == "a")
        with _quiet(it):
            setattr(it, key + "_kind", "FIXED")
            setattr(it, key + "_part", target)
            setattr(it, key + "_uid", _uid(target))
            setattr(it, key + "_point", tuple(_at(np.linalg.inv(_cad(target, memo)), point)))
            setattr(it, key + "_free_end", ob is None)
        if ob is None:
            if key + "_user" in it:
                del it[key + "_user"]
            it[key + "_cad_point"] = [float(v) for v in getattr(it, key + "_point")]
        else:
            it[key + "_user"] = True
            for extra in ("_cad_free", "_cad_point"):
                if key + extra in it:
                    del it[key + extra]

    _guarded(scene, item, change, "The end cannot go there")
    item = _cable(scene, iname)
    if to is not None:
        _end_drawn(scene, item, key, spot)
    with _quiet(item):
        item.moving = _can_move(item)
    forget()
    _rebuild(scene, item)


def _end_drawn(scene, item, key: str, spot: dict) -> None:
    """Task 0851e: the end of a drawn cable went to another part – its kept clicks and its own tube follow."""
    raw = item.get(ROUTE)
    ob = spot["part"]
    if not item.drawn or not raw or not _uid(ob):
        return
    data = json.loads(raw)
    data["start" if key == "a" else "end"] = {
        "uid": _uid(ob), "point": _route_local(ob, spot["point"]), "dir": _route_local_dir(ob, spot["dir"]),
        "hit": _route_local(ob, spot.get("hit", spot["point"])), "round": bool(spot.get("round")), "flip": False,
        "diameter": float(spot.get("diameter", 0.0))}
    item[ROUTE] = json.dumps(data)
    line, _s, _res = _cad_path(scene, item, {})
    if len(line) > 1:
        from . import drawn
        from types import SimpleNamespace
        drawn.set_tube(item.part, _tube_points(SimpleNamespace(points=line)), 0.5 * float(item.diameter))


def remove(scene, index: int) -> None:
    """Take the cable off the list: its part shows its CAD shape again, the joints the app made go, the joints it
    made follow the cable move by themselves again. A cable joint that was taken (not made) stays."""
    s = scene.fresing
    if not 0 <= index < len(s.cables):
        return
    item = s.cables[index]
    name = index_of(scene, item)
    ground = item.ground if item.a_kind == "GROUND" else ""
    _STATE["busy"] += 1
    try:
        _hand_over(scene, item)                 # (a sheave another cable also runs over stays, task 0374)
        item = _cable(scene, name)
        gone = [c.joint for c in item.contacts if c.made_joint and c.joint]
        from . import grips as _grips           # (task 0532c: the squeeze joints the app made for its grips)
        gone += _grips.made_squeezes(scene, item)
        loose = [c.joint for c in item.contacts if c.coupled and not c.made_joint and c.joint]
        lead, made_lead = item.joint, bool(item.made_joint)
        todo = [n for n in loose if joints.find(scene, n) is not None and joints.find(scene, n).follows == lead]
        if todo:
            def run():
                for n in todo:
                    joints.set_follows(scene, joints.find(scene, n), "")
            if len(todo) <= 1:
                run()
            else:
                with joints._batch(scene, objs=[]):     # (couplings read no place: task 0532b)
                    run()
        _remove_joints(scene, list(dict.fromkeys(gone)) + ([lead] if made_lead and lead else []))
        item = _cable(scene, name)
        from . import paths_riders as _riders
        _riders.remove_all(scene, item)         # things on the cable stay where CAD has them (task 0081)
        item = _cable(scene, name)
        if _alive(scene, item.part):
            _strip(scene, item, item.part)
        _remove_shapes(scene, item)
        if item.drawn:                          # task 0240: the app's own object goes, the CAD parts it replaced show
            from . import drawn
            drawn.unreplace(scene, item)
            made = item.part
            item.part = None
            drawn.delete_object(made)
        s.cables.remove(index_of(scene, item))
        s.cables_index = max(0, min(s.cables_index, len(s.cables) - 1))
        for k in range(len(s.cables)):          # (task 0374's tester: a third cable's note named the one gone)
            if any(c.note.startswith(SHARED) for c in s.cables[k].contacts):
                _notes_of_joints(scene, s.cables[k], {})
    finally:
        _STATE["busy"] -= 1
    forget()
    if ground:
        from . import paths_ground
        paths_ground.after_remove(scene, ground)        # (the others in its guide close up, task 0870b)
    _drop_unused_trees()
    from . import paths_sea as _sea
    _sea.sync_bed(scene)


def _moved(scene, item):
    """The carriers' places when they are not where the cable was solved for, else None."""
    _wheels_, slots, _w, _a, _b = _inputs_of(item)
    rel = _rel_now(item, slots)
    last = _STATE["last"].get(_k(scene, item))
    if last is not None and last.shape == rel.shape and float(np.abs(rel - last).max(initial=0.0)) <= MOVE_TOL:
        return None
    return rel


def _live(scene, force: bool = False) -> bool:
    """Solve the moving cables whose carriers moved against them (all cables with ``force``) for where things are
    now. True when something was written."""
    from . import paths_swivel
    wrote = paths_swivel.live(scene)            # (task 0125: a swivel turns to its wire before the wire is solved)
    if len(scene.fresing.ground_lays):
        from . import paths_ground
        wrote = paths_ground.live(scene, force) or wrote
    for it in list(scene.fresing.cables):
        if it.a_kind == "GROUND" or not _usable(scene, it) or not (it.moving or force):
            continue
        rel = _moved(scene, it)
        if rel is None and not force:
            continue
        _wheels_, slots, _w, _a, _b = _inputs_of(it)
        rel = _rel_now(it, slots) if rel is None else rel
        rel = _tight_now(scene, it, rel, slots)         # (the winch keeps it tight, task 0082)
        # the pose before this one was solved a moment ago (posing): its wraps are what this one is measured by
        follows = not force and _STATE["last"].get(_k(scene, it)) is not None and not it.problem.startswith("cannot")
        _STATE["last"][_k(scene, it)] = rel
        _drop_places(scene, it)
        _draw(scene, it, rel[None], None, ref=[float(c.wrap) for c in _wheels(it)] if follows else None)
        wrote = True
    return wrote


def refresh(scene, force: bool = False) -> None:
    """Live: the cables for where their sheaves are now (after a pose set by a script, in the background too). With
    a built animation the frames written at Build show; ``force`` works those out again."""
    if not len(scene.fresing.cables) or _STATE["busy"]:
        return
    if _baked(scene):
        if force:
            from . import paths_ground
            paths_ground.rebuild_all(scene)
            for it in list(scene.fresing.cables):
                if it.a_kind != "GROUND":
                    _rebuild(scene, it)
        return
    if not force and not any(it.moving and it.enabled for it in scene.fresing.cables):
        return
    try:
        layer = bpy.context.view_layer if bpy.context.scene == scene else scene.view_layers[0]
        layer.update()
    except Exception:
        pass
    _STATE["busy"] += 1
    try:
        _live(scene, force=force)
    finally:
        _STATE["busy"] -= 1


def _plan(scene) -> tuple:
    """What a Build has to do: (notes, the cables to draw, those that can move, those whose movers are animated,
    the objects whose places must be read) – cables by their place in the list."""
    notes, its = [], []
    for i, it in enumerate(scene.fresing.cables):
        if not it.enabled or it.a_kind == "GROUND":        # (blender/paths_ground.py has its own, task 0870b)
            continue
        why = broken(scene, it)
        if why:
            if it.part_uid:
                notes.append(f"Cable '{label(it)}': {why} (see 4 Motion > Cables and paths)")
            continue
        its.append(i)
    can = [n for n in its if _can_move(_cable(scene, n))]
    animated = [n for n in can if _animated(_cable(scene, n))]
    obs = {}
    leaders = _tight_leaders(scene)
    for n in can:
        it = _cable(scene, n)
        for ob in [it.part] + [o for sl in _inputs_of(it)[1] for o in sl.objects()]:
            obs[ob.name] = ob
        if leaders and not (it.keep_tight and it.joint in leaders):
            # task 0173: the motion empties of the joints a kept-tight winch moves, so that Build can put this
            # cable's places right for the payouts it writes (``_after_tight``) without a second pass
            for name in _affected(scene, it, leaders):
                j = joints.find(scene, name)
                if j is not None and j.motion is not None:
                    obs[j.motion.name] = j.motion
    if leaders and any(n not in animated and _affected(scene, _cable(scene, n), leaders) for n in can):
        animated = sorted(set(animated) | {n for n in can if _affected(scene, _cable(scene, n), leaders)})
    return notes, its, can, animated, list(obs.values())


def _read_hook(scene) -> list:
    """For the hoses' Build (``flex.READ_HOOKS``): the objects the cables need read at every frame, so one pass
    through the frames serves both. Nothing when no cable moves along the animation."""
    try:
        if not len(scene.fresing.cables):
            return []
        _notes, _its, _can, animated, obs = _plan(scene)
        from . import paths_ground, paths_rollers, paths_swivel
        return (list(obs) + paths_swivel.objects(scene) + paths_rollers.objects(scene) if animated else []) \
            + paths_ground.objects(scene)
    except Exception:
        return []


def _rel_from(item, slots, mats: dict) -> np.ndarray:
    """(F, K, 4, 4): the slots as the cable part sees them at every frame read (``mats``: name -> (F, 4, 4))."""
    inv = np.linalg.inv(mats[item.part.name])
    rel = np.zeros((len(inv), len(slots), 4, 4))
    still = _cad_rel(item, {})[0] if item.still else None       # (a spool's start moves all the same)
    for f in range(len(inv)):
        for k, sl in enumerate(slots):
            rel[f, k] = still[k] if still is not None and not sl.live else \
                inv[f] @ _place(item, sl, lambda ob, f=f: mats[ob.name][f])
    return rel


def follows_one_of(scene, item, leaders: set) -> bool:
    """Does the cable's speed joint follow (directly or down a chain of followers) one of the joints ``leaders``?"""
    j = joints.find(scene, item.joint) if item.joint else None
    return j is not None and joints.follows_any(scene, j, leaders)


def _moved_by_one_of(scene, item, leaders: set) -> bool:
    """Is one of the things that shape the cable (its part, its contacts' carriers, its ends) moved by one of the
    joints ``leaders``, or by a joint that follows one of them (the independent tester of task 0173: a guide sheave on
    an arm that follows the winch)?"""
    names = _joint_names(scene)
    movers = set()
    for ob in [item.part] + [o for sl in _inputs_of(item)[1] for o in sl.objects()]:
        if ob is not None:
            movers |= {names[m] for m in flex._movers(ob) if m in names}
            if ob.name in names:
                movers.add(names[ob.name])
    for name in movers:
        j = joints.find(scene, name)
        if j is None:
            continue
        if j.name in leaders or joints.follows_any(scene, j, leaders):
            return True
    return False


def _values_seen(scene, joint_name: str, first: int, frames: int) -> np.ndarray:
    """(frames,): the joint's value at every frame as the pass through the frames saw it, before the winch's keys are
    written: its keys (an earlier Build's) evaluated, or its value now."""
    j = joints.find(scene, joint_name)
    if j is None or j.motion is None:
        return np.zeros(frames)
    fc = next((c for c in _fcurves(j.motion) if c.data_path == joints.COUPLING_PATH), None)
    if fc is None or fc.mute:
        return np.full(frames, float(j.motion.get(joints.VALUE, 0.0)))
    return np.array([fc.evaluate(first + f) for f in range(frames)], dtype=float)


CHANGED_TOL = 1e-7                      # m / rad: a written value this near what the pass saw changes nothing


def _tight_leaders(scene) -> set:
    """The speed joints of the cables a winch keeps tight (that can be: their joint moves by itself)."""
    out = set()
    for it in scene.fresing.cables:
        if it.enabled and it.keep_tight and it.joint:
            j, _why = _tight_joint(scene, it)
            if j is not None:
                out.add(j.name)
    return out


def _affected(scene, item, leaders: set) -> list:
    """The joints that move one of the things shaping the cable (their motion empty is one of them or above one)
    and are one of ``leaders`` or follow one down a chain – outermost first."""
    names = _joint_names(scene)
    out, depth = {}, {}
    for ob in [item.part] + [o for sl in _inputs_of(item)[1] for o in sl.objects()]:
        p, k = ob, 0
        chain = []
        while p is not None:
            if p.name in names:
                chain.append(names[p.name])
            p = p.parent
        for k, name in enumerate(reversed(chain)):          # outermost first
            depth[name] = min(depth.get(name, k), k)
            out[name] = True
    keep = []
    for name in out:
        j = joints.find(scene, name)
        if j is None:
            continue
        if j.name in leaders or joints.follows_any(scene, j, leaders):
            keep.append(name)
    return sorted(keep, key=lambda n: depth[n])


def _local(kind: str, value: np.ndarray) -> np.ndarray:
    """(F, 4, 4): a joint's motion empty in its arrow's coordinates at these values (``joints._add_driver``: a turn
    about, or a slide along, the arrow's z)."""
    v = np.asarray(value, dtype=float)
    out = np.tile(np.eye(4), (len(v), 1, 1))
    if kind == "ROTATE":
        c, s_ = np.cos(v), np.sin(v)
        out[:, 0, 0], out[:, 0, 1], out[:, 1, 0], out[:, 1, 1] = c, -s_, s_, c
    else:
        out[:, 2, 3] = v
    return out


def _after_tight(scene, its, tight, can, written: dict, first: int, frames: int, mats: dict):
    """Task 0173 (0174's open point): after the kept-tight cables wrote their payouts, the places of the cables whose
    speed follows one of them, or whose carriers one of them (or a follower of one) moves, made right for those
    payouts – ({name: (F, 4, 4)}, the cables now animated) or () when there are none.

    No second pass through the frames: each joint that depends on a written payout moves its motion empty by its
    value only, so an object read at the value the pass saw (``_values_seen``) is put where the written value puts it:
    W' = M @ L(seen)^-1 @ L(written) @ M^-1 @ W, M = its motion empty as read (outermost joint first; the motion
    empties are read in the same pass, ``_plan``). When something needed was not read at every frame, the places
    are read again (one more pass)."""
    leaders = set(written)
    later = [n for n in its if n not in tight and n in can and leaders and
             (follows_one_of(scene, _cable(scene, n), leaders) or _moved_by_one_of(scene, _cable(scene, n), leaders))]
    if not later:
        return ()
    obs, need = {}, {}
    for n in later:
        it = _cable(scene, n)
        for ob in [it.part] + [o for sl in _inputs_of(it)[1] for o in sl.objects()]:
            obs[ob.name] = ob
        for name in _affected(scene, it, leaders):
            need[name] = joints.find(scene, name)
    motions = {j.motion.name: j for j in need.values() if j is not None and j.motion is not None}
    whole = all(nm in mats and len(mats[nm]) == frames for nm in list(obs) + list(motions))
    if not whole:
        flex.drop_read()                        # (what was read before the keys were written)
        before = flex._STATE["steps"]
        got = flex.read_places(scene, list(obs.values()), first, frames, keep_shown=False)
        _STATE["steps"] += flex._STATE["steps"] - before
        _STATE["reread"] = (0, frames - 1)
        return got, {n for n in later if _animated(_cable(scene, n))}
    _STATE["reread"] = None
    out = {nm: np.array(mats[nm], dtype=float, copy=True) for nm in list(obs) + list(motions)}
    parents = {nm: {p.name for p in _ancestors(ob)} | {nm} for nm, ob in
               {**obs, **{m: need[motions[m].name].motion for m in motions}}.items()}
    for name in need:                           # (outermost first: _affected's order)
        j = need[name]
        if j is None or j.motion is None:
            continue
        if j.name not in leaders and len(joints.tops(scene, j)) > 1:        # task 0857b: a second joint moves it too
            tops = [t.name for t in joints.tops(scene, j)]
            k = min([frames] + [min(len(v) for v in written[n]) for n in tops if n in written])
            rest = {n: joints.played(scene, joints.find(scene, n), np.arange(first, first + k)) for n in tops
                    if n not in written}
            if any(v is None for v in rest.values()):
                continue
            v_new, v_old = (joints.worked_out(scene, j, {**rest, **{
                n: np.asarray(written[n][i][:k], dtype=float) for n in tops if n in written}}) for i in (0, 1))
            if v_new is None:
                continue
        else:
            top, fmap = (j, None) if j.name in leaders else joints.chain_map(scene, j)
            if top is None or top.name not in written:
                continue
            values, saw = written[top.name]
            k = min(len(values), len(saw), frames)
            v_new = np.asarray(values[:k] if fmap is None else [float(fmap(x)) for x in values[:k]], dtype=float)
            v_old = np.asarray(saw[:k] if fmap is None else [float(fmap(x)) for x in saw[:k]], dtype=float)
        if float(np.abs(v_new - v_old).max(initial=0.0)) <= 0.0:
            continue
        C = np.linalg.inv(_local(j.kind, v_old)) @ _local(j.kind, v_new)
        M = out[j.motion.name][:k].copy()
        R = M @ C @ np.linalg.inv(M)
        for nm in out:
            if j.motion.name in parents.get(nm, ()):
                out[nm][:k] = R @ out[nm][:k]
    return {nm: out[nm] for nm in obs}, {n for n in later if _animated(_cable(scene, n))}


def _ancestors(ob):
    p = ob.parent
    while p is not None:
        yield p
        p = p.parent


def _bake(scene) -> list[str]:
    notes: list[str] = []
    for _p in _bake_steps(scene, notes):
        pass
    return notes


def _bake_steps(scene, notes: list):
    """The cables' Build as steps: yields the share done (0 … 1) after the pass through the frames and after each
    cable (task 0192: the re-bake job redraws between them). ``notes`` gets the warnings."""
    from . import paths_ground, paths_rollers, paths_swivel
    from . import paths_sea as _sea
    _sea.sync_bed(scene)                        # the seabed's motion for the cables into the sea (task 0081)
    first, end = int(scene.frame_start), int(max(scene.frame_start, scene.frame_end))
    frames = end - first + 1
    _STATE["drawn"] = {}
    plan_notes, its, can, animated, obs = _plan(scene)
    notes += plan_notes
    mats = {}
    # sheaves on swivels (task 0125), the ship the wheels of a drawn cable ride on (0845a): read in the same pass
    extra = paths_swivel.objects(scene) + paths_rollers.objects(scene)
    if can:
        extra += paths_ground.objects(scene) if animated else []
        before = flex._STATE["steps"]
        mats = flex.read_places(scene, list({o.name: o for o in list(obs) + list(extra)}.values()), first,
                                frames if animated else 1, keep_shown=False)
        _STATE["steps"] += flex._STATE["steps"] - before          # (0 when the hoses' pass had read them)
    # the swivels keyed to their wires; the places of what they carry turned along (no second pass)
    notes += paths_swivel.after_read(scene, mats, first, frames if (can and animated) else 1)
    # task 0173: the cables kept tight first – they write their winch's payouts as keys; a cable whose speed follows
    # such a winch (a drum's lead wire, spooled) is read again once those keys are there (it saw no payout before)
    tight = [n for n in its if _cable(scene, n).keep_tight and _tight_joint(scene, _cable(scene, n))[0] is not None]
    written: dict = {}                          # joint name -> (the values written, those the pass above saw)
    again = None
    from . import second_end
    lead = second_end.carrier(scene)            # (task 0532g: its held end carries the seabed: before the others in it)
    lead = index_of(scene, lead) if lead is not None else -1
    order = [n for n in its if n == lead] + [n for n in tight if n != lead] + \
        [n for n in its if n not in tight and n != lead]
    yield 0.0
    for done, n in enumerate(order):
        it = _cable(scene, n)
        if again is None and n not in tight and (n != lead or not tight):
            again = _after_tight(scene, its, tight, can, written, first, frames, mats)
            if again:
                mats = {**mats, **again[0]}
                animated = list(set(animated) | again[1])
        _wheels_, slots, _w, _a, _b = _inputs_of(it)
        if n in can:
            rel = _rel_from(it, slots, mats)
            if n not in animated or float(np.abs(rel - rel[:1]).max(initial=0.0)) <= MOVE_TOL:
                rel = rel[:1]
        else:
            rel = _rel_now(it, slots)[None]
        if it.keep_tight:                       # the winch keeps it tight: a key per frame on its speed (task 0082)
            rel, values = _tighten(scene, it, rel, slots, first, notes)
            if values is not None:
                saw = _values_seen(scene, it.joint, first, len(values)) if len(values) > 1 else None
                _write_tight(scene, it, values, first)
                if saw is not None:
                    written[it.joint] = (np.asarray(values, dtype=float), saw)
                if len(values) > 1 and any(sl.live and not sl.role for sl in slots):
                    # a layer follower moves a carrier with the payout (a level wind's fairlead sheave): read the
                    # places again with the keys written and work the payout out again, until it holds to TIGHT_TOL
                    objs = list({ob.name: ob for ob in [it.part] + [o for sl in slots for o in sl.objects()]}.values())
                    for _round in range(TIGHT_ROUNDS):
                        flex.drop_read()
                        read = _rel_from(it, slots, flex.read_places(scene, objs, first, len(values), keep_shown=False))
                        got, new = _tighten(scene, it, read, slots, first, None)
                        if new is None:
                            rel = read
                            break
                        rel, held = got, float(np.abs(new - values).max(initial=0.0)) <= TIGHT_TOL
                        if not held:
                            values = new
                            _write_tight(scene, it, values, first)
                        else:
                            break
            it = _cable(scene, n)
        if it.b_kind == "SEA":                  # (task 0532g: how far the vessel goes on while a held end goes down)
            rel = second_end.at_build(scene, it, rel, slots, first, mats, notes)
        if _let_goes(it):
            _refresh_let_go(scene, it, rel, slots, first)
        moving = len(rel) > 1
        if moving:
            _store_places(scene, it, rel, slots, first)
        else:
            _drop_places(scene, it)
        if it.moving != moving:
            with _quiet(it):
                it.moving = moving
        _STATE["last"].pop(_k(scene, it), None)
        notes += _draw(scene, it, rel, first)
        yield (done + 1) / (len(order) + 1)
    notes += paths_rollers.after_bake(scene, first, frames, _STATE.get("drawn", {}), mats)   # (task 0125)
    if len(scene.fresing.ground_lays):
        notes += paths_ground.bake(scene, first, frames, mats if animated else {})           # (task 0870b)
    _STATE["drawn"] = {}
    yield 1.0


def bake(scene, anim) -> list[str]:
    """The last step of every Build: a moving cable gets a shape for every frame. Returns warnings."""
    if not len(scene.fresing.cables):
        flex.drop_read()
        return []
    forget()
    _STATE["busy"] += 1
    try:
        out = _bake(scene)
        _remember_motion(scene)
        return out
    except Exception as exc:                    # a Build never fails over a cable
        return [f"The cables could not be worked out ({exc or type(exc).__name__}): they show as they were"]
    finally:
        _STATE["busy"] -= 1
        flex.drop_read()                        # (what the hoses' pass through the frames had read for us)


MOTION_KEY = "fr_cable_motion_key"      # on the scene: the vessel / seabed motion the built sea cables are for (0137)


WATER_KEY = "fr_cable_water_key"        # on the scene: the water the built sea cables are for (task 0216)


def water_key(scene) -> str:
    """What the built sea cables' seabed depends on besides the motion (task 0216, bug hunt 7 row 7): the water level,
    the sea's depth and each sea cable's own depth. An undo after a water change brought back the new water with the
    cable worked out for the old one (1 m under the seabed) and nothing noticed."""
    from . import paths_sea
    s = scene.fresing
    own = sorted([str(it.name), round(float(paths_sea.depth(scene, it)), 6)]
                 for it in s.cables if it.enabled and it.b_kind == "SEA")
    key = [round(float(s.water_level), 6), round(float(s.sea_depth), 6), own]
    cur = _current_key(s)                 # task 0403: the ocean type's current leans the span (none: the key as before)
    if cur:
        key.append(cur)
    return json.dumps(key)


def _current_key(s) -> list:
    """[ux, uy] (m/s, 2 decimals, world) of the sea's current, or [] for none (Custom, or a type without a current)."""
    from ..core import sea as sea_core
    from . import surroundings
    try:
        spec = surroundings.sea_spec(s)
    except Exception:          # (an older project being read)
        return []
    if spec is None or abs(float(spec.current[0])) < 1e-6:
        return []
    ux, uy = sea_core.current_vector(spec)
    return [round(float(ux), 2), round(float(uy), 2)]


def sea_moved(scene) -> bool:
    """The built sea cables were worked out for another vessel / seabed motion or another water (False when nothing
    was remembered: a project built before task 0137 / 0216)."""
    from . import vessel_motion
    if vessel_motion.moved_since(scene, MOTION_KEY):
        return True
    was = scene.get(WATER_KEY)
    return was is not None and str(was) != water_key(scene)


def needs_motion(scene, force: bool = False) -> bool:
    """Are there built cables that the ship's motion, the seabed's or the water changes – and (not ``force``) were they
    worked out for another one? A drawn cable is only asked about the ship's own motion (task 0845a)."""
    its = [it for it in scene.fresing.cables if it.enabled]
    if any(it.b_kind == "SEA" for it in its) and (force or sea_moved(scene)):
        return True
    from . import vessel_motion
    return any(it.drawn and not it.still for it in its) and vessel_motion.moved_since(scene, MOTION_KEY)


def _remember_motion(scene) -> None:
    try:
        from . import vessel_motion
        vessel_motion.remember(scene, MOTION_KEY)
        scene[WATER_KEY] = water_key(scene)
    except Exception:
        pass


def motion_changed(scene, force: bool = True) -> None:
    """The vessel or the seabed moves another way after Build (vessel_motion.follow, task 0137): a built cable into
    the sea was worked out for the old motion, so the cables are worked out again – at once in the background, in the
    window once the slider has rested (``flex.MOTION_WAIT``). ``force`` False: only when the motion differs from the
    one of the Build. A CAD cable that does not reach the sea moves with its parts and needs nothing; one drawn in the
    app stands in the world beside the ship (task 0845a)."""
    if _STATE["busy"] or not _baked(scene) or not needs_motion(scene, force):
        return
    from . import rebake
    if bpy.app.background:                      # one pass with whatever else the change needs (task 0192)
        rebake.background(scene, "paths", force)
        return
    rebake.request(scene, "paths", force)      # in the window: a long job with progress and Cancel (task 0160)


def _motion_bake(scene, kept: bool = False) -> list[str]:
    """Work the built sea cables out again for a new vessel or seabed motion, from the animation's first frame as
    Build does (task 0160, bug hunt 0147 row 6: at the last frame shown the second end came out up to 8 m off).
    ``kept``: the places were read for this re-bake already (the re-bake job). The frame shown comes back once the
    cables are not busy any more, so it is drawn from the new shapes."""
    notes: list[str] = []
    for _p in motion_steps(scene, notes, kept):
        pass
    return notes


def motion_steps(scene, notes: list, kept: bool = False):
    """``_motion_bake`` as steps (yields the share done; task 0192, bug hunt 6 row 10: the re-bake job blocked 20 s
    in the cables' solve). Closed half-way (Cancel), the frame shown comes back and nothing is left busy."""
    with flex.at_first_frame(scene):
        forget()
        _STATE["busy"] += 1
        try:
            got: list[str] = []
            for p in _bake_steps(scene, got):
                yield p
            notes += got
            _remember_motion(scene)
        except Exception as exc:                # never break the UI over a cable
            print("Fresing Render: cables not worked out again:", exc)
        finally:
            _STATE["busy"] -= 1
            flex.drop_read()


def after_clear(scene) -> None:
    """'Clear keys': a cable over things that can move follows them live again."""
    from . import paths_rollers, paths_swivel
    paths_rollers.after_clear(scene)            # (task 0125: rollers left by the cable follow it again – also when
    if not len(scene.fresing.cables):           # every cable was removed meanwhile)
        return
    from . import paths_sea as _sea
    _sea.sync_bed(scene)                        # (task 0192: a step's keyed speed is gone: the panel's speed again)
    _STATE["busy"] += 1
    try:
        paths_swivel.after_clear(scene)         # (task 0125: swivels follow their wires live again)
        for it in list(scene.fresing.cables):
            j = joints.find(scene, it.joint) if it.joint else None
            if j is not None and j.motion is not None and TIGHT in j.motion:
                del j.motion[TIGHT]             # (the winch's keys went with the others)
            if it.a_kind == "GROUND" or not _usable(scene, it):
                continue
            can = _can_move(it)
            had = _layout_of(_shapes(scene, it))[0] > 1
            if it.moving != can:
                with _quiet(it):
                    it.moving = can
            if can or had or it.keep_tight:
                _drop_places(scene, it)
                _wheels_, slots, _w, _a, _b = _inputs_of(it)
                _draw(scene, it, _tight_now(scene, it, _rel_now(it, slots), slots)[None], None)
        if len(scene.fresing.ground_lays):
            from . import paths_ground
            paths_ground.after_clear(scene)     # (task 0870b)
    finally:
        _STATE["busy"] -= 1
    forget()                                    # the parts may not be back in place yet: look again at the next update


def _moment_now(scene, item) -> int:
    frames, _per, first = _layout_of(_shapes(scene, item))
    return max(0, min(int(round(scene.frame_current + scene.frame_subframe - first)), frames - 1))


def shape_now(scene, item) -> np.ndarray:
    """The drawn centreline at the frame shown (n, 3), world: read from the shapes mesh, not solved again."""
    if item.a_kind == "GROUND":
        from . import paths_ground
        return paths_ground.shape_now(scene, item)[0]
    got = _arrays(scene, item)
    if got is None or not _alive(scene, item.part):
        return np.zeros((0, 3))
    return _at(_world(item.part), got[0][_moment_now(scene, item)].astype(float))


def lengths_now(scene, item) -> np.ndarray:
    """The metres along the cable of every point of ``shape_now``."""
    if item.a_kind == "GROUND":
        from . import paths_ground
        return paths_ground.shape_now(scene, item)[1]
    got = _arrays(scene, item)
    return got[1][_moment_now(scene, item)].astype(float) if got is not None else np.zeros(0)


def wheels_now(scene, item) -> list:
    """``core.paths.Wheel`` for every contact the cable bends round, world, where they are now."""
    out = []
    for c in _wheels(item):
        if not _alive(scene, c.carrier):
            continue
        m = _world(c.carrier)
        out.append(P.Wheel(_at(m, np.array(c.centre, dtype=float)), _unit(m[:3, :3] @ np.array(c.axis, dtype=float)),
                           radius_of(item, c), int(c.side)))
    return out


def status(scene, item) -> tuple[str, str]:
    """(a few words, "OK" | "WARN" | "ERROR" | "OFF") for the list row and the panel."""
    if not item.enabled:
        return "off", "OFF"
    why = broken(scene, item)
    if why:
        return why, "ERROR"
    if item.a_kind == "GROUND":
        from . import paths_ground
        return paths_ground.status(scene, item)
    if _arrays(scene, item) is None:
        return (item.problem or "its path cannot be drawn"), "ERROR"
    if item.problem:
        return item.problem, "WARN"
    if not item.joint or joints.find(scene, item.joint) is None:
        return "its speed joint is gone: nothing moves it (remove the cable and add it again)", "WARN"
    from . import route_help
    loose = route_help.end_note(scene, item)    # task 0851e: its end stands still while its load goes up
    if loose:
        return loose, "WARN"
    tight = ""
    if item.keep_tight:                         # (task 0082)
        j, why = _tight_joint(scene, item)
        if j is None:
            return f"cannot be kept tight: {why}", "WARN"
        if _keyed(j):
            return f"is not kept tight: an animation step moves its speed '{j.name}'", "WARN"
        tight = ", " + tight_words(scene, item).lower()
    n = len(item.contacts)
    return f"{ut.m(item.length, 2)} over {plural(n, 'contact')}" + tight + \
        (", a shape per frame" if item.moving and _baked(scene) else ""), "OK"


_WORDS = ("CABLE", "CABLES", "KABEL", "KABELS", "WIRE ROPE", "WIREROPE", "ROPE", "ROPES", "WIRE", "SEIL", "DRAHTSEIL",
          "STAHLSEIL", "STAALKABEL", "STAALDRAAD", "TROS", "TROSSEN", "UMBILICAL", "HAWSER", "LIJN", "LEINE")
# … but not the things that hold, guide, store or end one
_NOT_WORDS = flex._NOT_WORDS + ("ROLLER", "ROLLERS", "ROL", "ROLLE", "SHEAVE", "SHEAVES", "SCHIJF", "SEILROLLE",
                                "WHEEL", "WIEL", "RAD", "ENGINE", "COIL", "END", "CHUTE", "WINCH", "LIER", "WINDE",
                                "TENSIONER", "CAROUSEL", "BASKET", "HOOK", "THIMBLE", "SHACKLE", "CHAIN", "KETTING",
                                "KETTE", "HIGHWAY", "LADDER", "TRAY", "PROTECTOR", "ANCHOR", "ARCH", "QUADRANT",
                                "FRAME", "TOWER", "CRADLE", "STAND", "COVER", "BOX", "CUTTER", "GRIPPER", "LOCK")
_GROUPS = ("Cables",)
_CABLE_PREFIXES = tuple(g + " #" for g in _GROUPS)
_CABLE_TOKENS = frozenset(_WORDS)
_HOLDER_TOKENS = frozenset(_NOT_WORDS)


def candidates(scene) -> list:
    """The model parts that look like a cable or a wire rope (by their material group or their name) and are no
    cable and no hose yet."""
    taken = {ob.name for ob in cable_parts(scene)} | {ob.name for ob in flex.flex_parts(scene)}
    out = []
    for ob in build.iter_parts(scene):
        if (taken and ob.name in taken) or ob.get(build.PROP_EXCLUDED) or ob.get("fr_drawn"):
            continue
        never, named = _cable_words(_part_name(ob))
        if never:
            continue
        group = str(ob.get(build.PROP_GROUP, "") or "")
        if named or group in _GROUPS or group.startswith(_CABLE_PREFIXES):
            out.append(ob)
    return out


@functools.lru_cache(maxsize=65536)
def _cable_words(name: str) -> tuple:
    """(the name says it holds, guides, stores or ends a cable; it is called a cable) – kept per name: the Lay line
    window asks for every part at every changed row (task 0532e)."""
    words = name.upper().replace(".", " ").replace("_", " ").replace("-", " ")
    # The only compound, WIRE ROPE, also matches either of its words.
    tokens = words.split()
    return not _HOLDER_TOKENS.isdisjoint(tokens), not _CABLE_TOKENS.isdisjoint(tokens)


def _clash_hook(scene):
    """The clash check leaves the drawn cable out: it lies on its rollers and sheaves on purpose (and the check
    would test the stiff CAD shape)."""
    from . import paths_riders as _riders
    return [], cable_parts(scene) + _riders.rider_parts(scene)


# ---------------------------------------------------------------------------
# model update
# ---------------------------------------------------------------------------

def _model_sig(objs) -> dict:
    """{part ID: (its place in the CAD pose, its mesh's counts and sums)} – what a cable's reading depends on."""
    memo: dict = {}
    out = {}
    for ob in objs:
        uid = ob.get(build.PROP_UID)
        if not uid or ob.get(build.PROP_KIND) != "part":
            continue
        sig = (tuple(np.round(_cad(ob, memo), 6).ravel()),)
        if ob.type == "MESH" and ob.data is not None:
            n = len(ob.data.vertices)
            co = np.empty(n * 3, np.float32)
            ob.data.vertices.foreach_get("co", co)
            c = co.astype(float).reshape(-1, 3)
            sig += (n, len(ob.data.polygons), tuple(np.round(c.sum(axis=0), 3)),
                    tuple(np.round(np.abs(c).sum(axis=0), 3)))
        out[uid] = sig
    return out


def before_model_update(scene, root) -> None:
    """reimport, before the old model comes apart (task 0192): what its parts are like, and the joint empties the
    cables hang on by name (a joint's empties are made again)."""
    from . import logic
    _STATE["model_sig"] = (root.get(build.PROP_UID), _model_sig(logic.descendants(root)))
    _STATE.pop("same_model", None)
    _STATE.pop("kept", None)
    _STATE.pop("changed", None)
    held = {}
    memo: dict = {}
    for it in scene.fresing.cables:
        held[it.name] = {"contacts": [c.carrier.name if (not c.carrier_uid and c.carrier is not None) else ""
                                      for c in it.contacts],
                         "ends": {k: getattr(it, k + "_part").name for k in ("a", "b")
                                  if not getattr(it, k + "_uid") and getattr(it, k + "_part") is not None},
                         "uids": sorted(_depends_on(scene, it)),
                         "points": _cad_points(it.part, memo, most=20000)}
    _STATE["held"] = held


ROOM = 1.0      # m: a part new or changed in the update this close to a cable's CAD shape: the cable is read again


def _depends_on(scene, it) -> set:
    """Task 0216: the part IDs a cable's reading and set-up depend on – its CAD part, its ends, every contact's part
    and carrier, the parts its contacts' joints move, the spool it comes off (drum and coil)."""
    out = {it.part_uid, it.a_uid, it.b_uid}
    obs = [it.part, it.a_part, it.b_part]
    for c in it.contacts:
        out |= {c.part_uid, c.carrier_uid}
        obs += [c.part, c.carrier]
        j = joints.find(scene, c.joint) if c.joint else None
        if j is not None:
            obs += [m.obj for m in j.members]
    try:
        from . import spool as _spool
        sp = _spool.of_cable(scene, it)
        if sp is not None:
            out |= {sp.part_uid, sp.coil_uid}
    except Exception:                           # noqa: BLE001
        pass
    out |= {ob.get(build.PROP_UID, "") for ob in obs if ob is not None}
    out.discard("")
    return out


def _cad_points(ob, memo: dict, most: int = 0):
    """A part's mesh points in the CAD pose (world; every ``n``-th for at most ``most``), or None."""
    if ob is None or ob.type != "MESH" or ob.data is None or not len(ob.data.vertices):
        return None
    try:
        M = _cad(ob, memo)
    except Exception:                           # noqa: BLE001
        return None
    n = len(ob.data.vertices)
    co = np.empty(n * 3, np.float32)
    ob.data.vertices.foreach_get("co", co)
    c = co.astype(float).reshape(-1, 3)
    if most and n > most:
        c = c[::-(-n // most)]
    return c @ M[:3, :3].T + M[:3, 3]


def _cad_box(ob, memo: dict):
    """(min, max) of a part's mesh in the CAD pose (world), or None."""
    w = _cad_points(ob, memo)
    return None if w is None else (w.min(axis=0), w.max(axis=0))


def _changed(scene, by_uid) -> dict | None:
    """{"uids": part IDs new, changed or gone in the update, "boxes": the CAD boxes of the new and changed parts}
    (None: no signature of the old model)."""
    if "changed" in _STATE:
        return _STATE["changed"]
    got = None
    old = _STATE.get("model_sig")
    if old:
        root_uid, sig = old
        new_root = by_uid.get(root_uid) if root_uid else None
        if new_root is not None:
            from . import logic
            objs = {ob.get(build.PROP_UID): ob for ob in logic.descendants(new_root) if ob.get(build.PROP_UID)}
            new = _model_sig(objs.values())
            uids = {u for u, v in new.items() if sig.get(u) != v} | (set(sig) - set(new))
            memo: dict = {}
            boxes = [b for u in uids if u in objs for b in [_cad_box(objs[u], memo)] if b is not None]
            got = {"uids": uids, "boxes": boxes}
    _STATE["changed"] = got
    return got


def cable_kept(scene, by_uid, item) -> bool:
    """Task 0216 (bug hunt 7 row 8): the update changed the model, but nothing this cable depends on – its parts,
    contacts, joints' parts and spool came back the same, and no new or changed part comes within ``ROOM`` of it. It
    keeps its route, contacts, wraps and spool as after an update to the same model (read again, the demo's power cable
    came out 263.216 -> 263.142 m, a fairlead's wrap 1.849 -> 2.344 rad, a fleet-angle warning of 38.7°)."""
    kept = _STATE.setdefault("kept", {})
    if item.name in kept:
        return kept[item.name]
    ok = False
    held = _STATE.get("held", {}).get(item.name)
    ch = _changed(scene, by_uid)
    pts = held.get("points") if held is not None else None
    if pts is not None and ch is not None:
        near = any(bool(np.any(np.all((pts >= lo - ROOM) & (pts <= hi + ROOM), axis=1))) for lo, hi in ch["boxes"])
        ok = not near and not (set(held.get("uids", ())) & ch["uids"])
    kept[item.name] = ok
    return ok


def same_model(scene, by_uid) -> bool:
    """Task 0192 (bug hunt 6 row 1): the update brought the same model back – every part in the same place with the
    same shape, none new, none missing. Its cables and spools then keep what they have (reading them again gave
    another route: what was set after reading – a follower, a contact, a wrap – came out in another order)."""
    if "same_model" in _STATE:
        return _STATE["same_model"]
    same = False
    old = _STATE.get("model_sig")
    if old:
        root_uid, sig = old
        new_root = by_uid.get(root_uid) if root_uid else None
        if new_root is not None:
            from . import logic
            new = _model_sig(logic.descendants(new_root))
            same = len(new) == len(sig) and all(
                (ob := by_uid.get(u)) is not None and new.get(ob.get(build.PROP_UID)) == v for u, v in sig.items())
    _STATE["same_model"] = same
    return same


def _keep_after_update(scene, name) -> list[str]:
    """The same model came back: the cable keeps its contacts, ends, wraps and spool as they were, only hung on the
    new parts (``after_model_update`` did that by part ID; the joint empties by name here)."""
    it = _cable(scene, name)
    held = _STATE.get("held", {}).get(it.name, {})
    names = held.get("contacts", [])
    with _quiet(it):
        for k, c in enumerate(it.contacts):
            if k < len(names) and names[k] and not c.carrier_uid:
                ob = scene.objects.get(names[k])
                if ob is not None:
                    with _quiet(c):
                        c.carrier = ob
        for key, oname in held.get("ends", {}).items():
            ob = scene.objects.get(oname)
            if ob is not None:
                setattr(it, key + "_part", ob)
    _couple(scene, _cable(scene, name))
    it = _cable(scene, name)
    it.part[PART] = True
    _apply_look(scene, it)
    _pay_driver(scene, it)
    from . import spool as _spool
    notes = _spool.after_same_update(scene, _cable(scene, name))
    notes += _rebuild(scene, _cable(scene, name))
    return notes


def remap_routes(scene, mapping):
    """The next revision must look up each click by its new ID. Only commit this after a successful rebuild."""
    from . import update_lanes
    for item in scene.fresing.cables:
        data = update_lanes.route(item)
        if data:
            for p in update_lanes.clicks(data):
                p["uid"] = mapping.get(p["uid"], p["uid"])
            item[ROUTE] = json.dumps(data)


def after_model_update(scene, by_uid: dict, mapping: dict) -> list[str]:
    """The model was replaced by a new revision: every cable goes to the matching new parts (by their part IDs),
    its joints are found again (they came back through the joints' own rebuild), and the cable is read again from
    the new CAD shape – what the user set stays. Returns notes for the report."""
    s = scene.fresing
    if not len(s.cables):
        return []
    notes = []
    forget()

    def concerned(it) -> bool:                  # a cable of another model stays as it is
        uids = [it.part_uid, it.a_uid, it.b_uid] + [u for c in it.contacts for u in (c.part_uid, c.carrier_uid)]
        from . import update_lanes
        data = update_lanes.route(it)
        if data:
            uids.extend(p["uid"] for p in update_lanes.clicks(data))
        return any(u and (u in mapping or u in by_uid) for u in uids)

    names = [i for i, it in enumerate(s.cables) if concerned(it)]
    from . import paths_ground
    notes += paths_ground.before_update(scene, by_uid, mapping)          # (the guides of the cables into the ground, 0870b)
    _STATE["busy"] += 1
    try:
        for name in names:
            it = _cable(scene, name)
            who = f"Cable '{label(it)}'"
            with _quiet(it):
                it.part = flex._new_object(scene, it.part_uid, by_uid, mapping)
                it.shapes = it.shapes if _alive(scene, it.shapes) else None
            if it.joint and joints.find(scene, it.joint) is None and it.made_joint:
                try:                            # (a joint that moves nothing is not carried over by itself)
                    _new_cable_joint(scene, it.name, it.joint)
                except (PathError, RuntimeError) as exc:
                    notes.append(f"{who}: its speed joint could not be made again ({exc})")
            it = _cable(scene, name)
            gone = []
            for k in reversed(range(len(it.contacts))):
                c = it.contacts[k]
                part = flex._new_object(scene, c.part_uid, by_uid, mapping) if c.part_uid else None
                if c.part_uid and part is None:
                    gone.append(c.name)
                    it.contacts.remove(k)
                    continue
                j = joints.find(scene, c.joint) if c.joint else None
                if c.carrier_uid:
                    carrier = flex._new_object(scene, c.carrier_uid, by_uid, mapping)
                elif j is not None and j.frame is not None:
                    carrier = j.frame
                else:
                    carrier = part              # its joint did not come back: on the part itself for now
                with _quiet(c):
                    c.part, c.carrier = part, carrier
                    if c.joint and j is None:
                        c.joint, c.made_joint, c.coupled = "", False, False
            for cname in reversed(gone):
                notes.append(f"{who}: '{cname}' is gone in the new revision: the cable no longer runs over it")
            for key in ("a", "b"):
                uid = getattr(it, key + "_uid")
                if uid:
                    ob = flex._new_object(scene, uid, by_uid, mapping)
                    with _quiet(it):
                        setattr(it, key + "_part", ob)
                    if ob is None and it.get(key + "_user"):
                        del it[key + "_user"]
            wheels = _wheels(it)
            for key, k in (("a", 0), ("b", -1)):                # an end on a joint's arrow: the wheel's new one
                if not getattr(it, key + "_uid") and wheels and _alive(scene, wheels[k].carrier):
                    with _quiet(it):
                        setattr(it, key + "_part", wheels[k].carrier)
            if it.part is None:
                notes.append(f"{who}: its part is gone in the new revision")
            if it.drawn:                        # task 0240: the CAD parts it replaces stay hidden in the new revision
                from . import drawn
                drawn.after_model_update(scene, it, by_uid, mapping)
        for name in names:
            it = _cable(scene, name)
            if it.part is None:
                continue
            who = f"Cable '{label(it)}'"
            try:
                if it.a_kind == "GROUND":
                    notes += paths_ground.after_update(scene, it) if not same_model(scene, by_uid) else []
                    notes += _keep_after_update(scene, name)
                elif it.drawn and it.get(ROUTE):  # task 0298: laid again from its clicks over the new parts
                    if not relay(scene, it, lambda uid: flex._new_object(scene, uid, by_uid, mapping)):
                        notes.append(f"{who}: a part it was drawn over is gone in the new revision – it keeps its "
                                     "route as drawn")
                        _keep_after_update(scene, name)
                elif it.drawn or same_model(scene, by_uid) or cable_kept(scene, by_uid, it):
                    _keep_after_update(scene, name)     # (a drawn route from before 0298 is kept as clicked)
                else:
                    read_cad(scene, it, it.part, update=True)
            except PathError as exc:
                notes.append(f"{who}: {exc}")
                try:
                    it = _cable(scene, name)
                    _couple(scene, it)
                    it = _cable(scene, name)
                    it.part[PART] = True
                    _apply_look(scene, it)
                    _pay_driver(scene, it)
                    _rebuild(scene, it)
                except Exception as exc2:       # noqa: BLE001
                    notes.append(f"{who} could not be drawn again ({exc2 or type(exc2).__name__})")
            except Exception as exc:            # a model update never fails over a cable
                notes.append(f"{who} could not be carried over ({exc or type(exc).__name__}): use 'From CAD cable'")
    finally:
        _STATE["busy"] -= 1
        for key in ("model_sig", "same_model", "held", "kept", "changed"):
            _STATE.pop(key, None)
    from . import paths_riders as _riders
    notes += _riders.after_model_update(scene, by_uid, mapping)          # things on the cables (task 0081)
    return notes


# ---------------------------------------------------------------------------
# handlers
# ---------------------------------------------------------------------------

def forget() -> None:
    """Drop what this module remembers between calls (undo, redo, file load, a changed list)."""
    _STATE["last"].clear()
    _STATE["arrays"].clear()
    _STATE["inputs"].clear()
    _STATE["rest"].clear()
    _STATE.pop("lift", None)
    from . import paths_ground, paths_sea as _sea
    _sea.forget()
    paths_ground.forget()
    from . import route_help
    route_help.forget()


def _follow(scene) -> None:
    if _STATE["busy"] or flex.undoing() or scene is None or not hasattr(scene, "fresing"):
        return                                  # (an undo or redo is loading, task 0682)
    try:
        if scene.get("fr_bake"):
            return                              # a working copy (the web 3D bake, task 0136), not a project scene
        s = scene.fresing
        if not len(s.cables) or s.anim_baked:
            return                              # nothing to do, or the built animation's frames show
        if not any(it.moving and it.enabled for it in s.cables):
            return                              # every cable lies still on its rollers
    except (AttributeError, ReferenceError):
        return
    if not bpy.app.background and threading.current_thread() is not threading.main_thread():
        return                                  # a render in the window: the shapes were written before it began
    _STATE["busy"] += 1
    flex._STATE["live"] += 1
    try:
        if _live(scene):
            flex._redraw_views()
    except Exception as exc:                    # never break the app's update loop
        print("Fresing Render: cable update failed:", exc)
    finally:
        _STATE["busy"] -= 1
        flex._STATE["live"] -= 1
    flex._step_after_live()


@persistent
def _on_depsgraph(scene, _depsgraph=None):
    _follow(scene)


@persistent
def _on_frame(scene, _depsgraph=None):
    """Keys the user made by hand (no built animation): a moving cable follows at every frame."""
    from . import machining
    if machining._STATE["guard"]:               # something is only reading the motion (clash._Guard)
        return
    _follow(scene)


@persistent
def _on_load(_dummy=None):
    forget()
    round_parts.forget()                        # (task 0761: kept per mesh while a project is open)
    # task 0216 (bug hunt 7 row 7): a copy saved while a re-bake ran holds the new water or sea with the shapes of the
    # old one; it is worked out again when it opens (in the window once the app has settled)
    if bpy.app.background:
        _check_opened()
    elif not bpy.app.timers.is_registered(_check_opened):
        bpy.app.timers.register(_check_opened, first_interval=0.5)


def _check_opened():
    try:
        scene = bpy.context.scene
        if scene is not None and hasattr(scene, "fresing") and scene.fresing.anim_baked:
            from . import vessel_motion
            bpy.context.view_layer.update()     # (a file just read: the surroundings measure the model's places)
            from . import paths_rollers
            paths_rollers.say_old_build(scene)      # (task 0845a: its wheels were built wrong – said once)
            from . import winch
            winch.say_old(scene)                    # (task 0845b: only a part of its drum turned)
            vessel_motion.follow(scene, force=False)
    except Exception as exc:                    # never stop a project from opening
        print("Fresing Render: cables and hoses not checked on opening:", exc)
    return None


@persistent
def _on_undo(_scene=None, _dummy=None):
    flex._STATE["undoing"] = False              # (whichever post runs first ends flex's undo_pre flag, task 0682)
    forget()
    try:                                        # task 0187 (bug hunt 6 row 4): undo can bring back a motion (water level,
        scene = bpy.context.scene               # sea state, speed) with the shapes worked out for another one
        if scene is not None and hasattr(scene, "fresing"):
            motion_changed(scene, force=False)
    except Exception as exc:                    # never break an undo over this
        print("Fresing Render: cables and hoses not worked out again after undo:", exc)


def _handlers():
    h = bpy.app.handlers
    return ((h.depsgraph_update_post, _on_depsgraph), (h.frame_change_post, _on_frame), (h.load_post, _on_load),
            (h.undo_post, _on_undo), (h.redo_post, _on_undo))


def register() -> None:
    from . import clash
    for lst, fn in _handlers():
        if fn not in lst:
            lst.append(fn)
    if _clash_hook not in clash.HOOKS:
        clash.HOOKS.append(_clash_hook)
    if _read_hook not in flex.READ_HOOKS:
        flex.READ_HOOKS.append(_read_hook)
    from . import paths_ground
    paths_ground.register()                     # (task 0870b)


def unregister() -> None:
    from . import cable_mark, clash, paths_ground
    paths_ground.unregister()
    cable_mark.unregister()                     # (task 0532d: the red ring at a cable's tightest bend)
    for lst, fn in _handlers():
        while fn in lst:
            lst.remove(fn)
    while _clash_hook in clash.HOOKS:
        clash.HOOKS.remove(_clash_hook)
    while _read_hook in flex.READ_HOOKS:
        flex.READ_HOOKS.remove(_read_hook)
    if bpy.app.timers.is_registered(_check_opened):
        bpy.app.timers.unregister(_check_opened)
    forget()


# ---------------------------------------------------------------------------
# the test model (tests, the test tour, the PC check)
# ---------------------------------------------------------------------------

TEST_ANIMATION = "Cable over sheaves"


TEST_ROPE_MBR = 0.1                     # m: the test rope's smallest bend, as typed from a data sheet (task 0693: its
#                                         sheaves are drawn smaller than 10 x its Ø; the default is tested on its own)


def set_up_test_model(scene, winch: bool = False) -> dict:
    """The set-up of the cable paths test model (test_paths_a.step, tools/make_test_paths.py), already imported:
    the rotate joint "Luff" on the A-frame (-15° … +15°, + leans it forward), the rotate joint "Drum turn" that turns
    the winch drum with the wire wound on it (task 0263), the cable "Wire rope" read from the part WIRE ROPE (steel
    wire rope look), and the animation "Cable over sheaves" – the cable runs at 10 m/min for 6 s while the A-frame
    luffs to +12° and back. ``winch``: the drum is also a winch drum (4 Motion > Drums and carousels, ``TEST_DRUM``):
    the wire winds off and on it layer by layer. Not built. Returns the names of what was made."""
    def named(name):
        for ob in scene.objects:
            if ob.get(build.PROP_NAME) == name:
                return ob
        raise PathError(f"The model has no part '{name}'.")

    frame = named("A-FRAME.ASM")
    root = build.model_root_of(frame) or frame
    m = root.matrix_world
    luff = joints.create(scene, "ROTATE", [frame], m @ Vector((3.75, 0.0, 1.825)),
                         (m.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized(), name="Luff")
    luff.rot_min, luff.rot_max = math.radians(-15.0), math.radians(15.0)
    luff.use_limits = True
    luff_name = luff.name
    # task 0263: the winch holds wire (WIRE ON DRUM): the drum and its wire turn together, and the drum is a spool
    drum = joints.create(scene, "ROTATE", [named("WINCH DRUM"), named("WIRE ON DRUM")], m @ Vector((1.125, 0.0, 0.6)),
                         (m.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized(), name="Drum turn")
    drum_name = drum.name
    bpy.context.view_layer.update()
    item = add_cable(scene, "Wire rope")
    name = item.name
    with _quiet(item):
        item.look = "ROPE"
        item.mbr = TEST_ROPE_MBR            # task 0693: "Min. bend 0" = 10 x Ø on deck too – its SHEAVE 2 is tighter
    item["look_was"] = "ROPE"
    notes = read_cad(scene, item, named("WIRE ROPE"))
    if winch:
        from . import spool as _spool_mod
        _spool_mod.add(scene, "DRUM", named("WINCH DRUM"), name, name=TEST_DRUM, coil=named("WIRE ON DRUM"))
    item = find(scene, name)
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = TEST_ANIMATION, 0.0, "25"
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.easing = "MOTOR", item.joint, 0.0, 6.0, "LINEAR"
    b.speed_mmin = 10.0
    for start, to in ((1.5, 12.0), (3.0, 0.0)):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.easing = "JOINT", luff_name, start, 1.5, "SMOOTH"
        b.use_from = True
        b.to_angle = math.radians(to)
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    return {"joints": [luff_name, drum_name, item.joint], "cable": name, "animation": TEST_ANIMATION,
            "contacts": [c.name for c in item.contacts], "notes": notes, "spool": TEST_DRUM if winch else ""}


TEST_DRUM = "Winch drum"                # task 0263: the cable paths test model's drum (``set_up_test_model``)
LAY_CABLE, LAY_ARM, LAY_ANIMATION = "Lay cable", "Arm slew", "Lay"
# task 0532b: the clicks of the lay line (test_lay.step, tools/make_test_lay.py), in the model's mm: (where the ray
# starts, its direction, the part it must hit). The coil's top 30° before the cable comes off, the guide sheave
# from aft and below, the tensioners' four cable rollers, the two deck rollers and the chute from above.
LAY_CLICKS = ((((19270.0, -206.0, 5000.0), (0.0, 0.0, -1.0)), "CABLE COIL"),
              (((16000.0, 0.0, 3400.0), (0.9979, 0.0, -0.0647)), "GUIDE SHEAVE"),
              (((14200.0, 0.0, 4470.0), (0.0, 0.0, -1.0)), "CABLE ROLLER"),
              (((11400.0, 0.0, 4470.0), (0.0, 0.0, -1.0)), "CABLE ROLLER"),
              (((10400.0, 0.0, 4470.0), (0.0, 0.0, -1.0)), "CABLE ROLLER"),
              (((7600.0, 0.0, 4470.0), (0.0, 0.0, -1.0)), "CABLE ROLLER"),
              (((6000.0, 0.0, 4600.0), (0.0, 0.0, -1.0)), "DECK ROLLER"),
              (((4300.0, 0.0, 4600.0), (0.0, 0.0, -1.0)), "DECK ROLLER"),
              (((2000.0, 0.0, 4600.0), (0.0, 0.0, -1.0)), "STERN CHUTE"))
LAY_PIVOT = (20800.0, 0.0, 2500.0)      # the loading arm's slew axis (+Z through it), mm


def lay_clicks(scene, root=None) -> tuple:
    """The plain clicks of the lay line on the imported test_lay.step (``root``: its model root, else the first one
    found): ``(start, wheels)`` as "Draw cable route" makes them – rays from the 3D view onto the parts
    (``hover.cast``, ``drawn.spot``). Raises PathError when a ray hits another part."""
    from . import drawn, hover
    if root is None:
        root = next((o for o in scene.objects if o.get(build.PROP_NAME) == "TEST.LAY"), None)
    m = root.matrix_world if root is not None else Matrix()
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    got = []
    for (o, d), want in LAY_CLICKS:
        origin = m @ (Vector(o) * 0.001)
        ob, index, loc, normal = hover.cast(scene, dg, origin, (m.to_3x3() @ Vector(d)).normalized())
        if ob is None or ob.get(build.PROP_NAME) != want:
            raise PathError(f"The lay line's click on '{want}' hit {ob.get(build.PROP_NAME) if ob else 'nothing'}.")
        got.append((ob, index, loc, normal))
    ob, index, loc, normal = got[0]
    start = drawn.spot(ob, index, loc, normal)
    return start, [(ob, np.array(loc), False) for ob, _, loc, _ in got[1:]]


LAY_TRACKS = (("1", "bottom"), ("1", "top"), ("2", "bottom"), ("2", "top"))   # task 0532c: the tracks, as clicked


def lay_tracks(scene, root=None) -> list:
    """Task 0532c: the lay line's four tracks added the way a user clicks them (4 Motion > Tracks and belts > Add
    track: its wheels – drive sprocket, two support rollers, idler –, a link, a pad), tensioner 1's bottom and top track,
    then tensioner 2's. Each pair grips the cable through it (``grips.track_added``). Returns the tracks' names."""
    from . import tracks
    uids = {o.get(build.PROP_UID): o for o in scene.objects if o.get(build.PROP_UID)
            and (root is None or build.model_root_of(o) is root or o is root)}
    top = str(root.get(build.PROP_UID, "TEST.LAY#1")) if root is not None else "TEST.LAY#1"
    names = []
    for k, which in LAY_TRACKS:
        p = f"{top}/TENSIONER.ASM#{k}/" + ("BOTTOM TRACK.ASM#1/" if which == "bottom" else
                                            "TOP CARRIAGE.ASM#1/TOP TRACK.ASM#1/")
        try:
            wheels = [uids[p + n] for n in ("DRIVE SPROCKET#1", "SUPPORT ROLLER#1", "SUPPORT ROLLER#2",
                                            "IDLER SPROCKET#1")]
            link, pad = uids[p + "TRACK CHAIN LINK#2"], uids[p + "TRACK PAD#2"]
        except KeyError as exc:
            raise PathError(f"The model has no part '{exc.args[0]}': import test_lay.step first.") from None
        tr = tracks.add(scene, wheels, link, [pad], name=f"Tensioner {k} {which} track")
        names.append(tr.name)
    return names


def set_up_lay_line(scene, seconds: float = 10.0, speed: float = 12.0, depth: float = 20.0,
                    layback: float = 30.0, sea: bool = True, tracks: bool = False) -> dict:
    """Task 0532b: the lay line test model (test_lay.step), already imported, set up the way a user does it: the
    rotate joint "Arm slew" on the loading arm (Add joint), the cable drawn with plain clicks (``lay_clicks``: the
    carousel's coil, the guide sheave, the four tensioner rollers, the deck rollers, the chute, Enter = a free end)
    and wound on the carousel, into the sea (``sea``: ``depth`` m of water, layback ``layback`` m) and the animation
    "Lay": the cable pays out at ``speed`` m/min for ``seconds`` s. ``tracks`` (task 0532c): the four tensioner tracks
    added as well (``lay_tracks``) – both tensioners then grip the cable. Not built. Returns the names and the notes."""
    root = next((o for o in scene.objects if o.get(build.PROP_NAME) == "TEST.LAY"), None)
    arm = next((o for o in scene.objects if o.get(build.PROP_NAME) == "ARM.ASM"
                and (root is None or build.model_root_of(o) is root)), None)
    if arm is None:
        raise PathError("The model has no part 'ARM.ASM': import test_lay.step first.")
    m = root.matrix_world if root is not None else Matrix()
    with joints._batch(scene, objs=[arm]):
        j = joints.create(scene, "ROTATE", [arm], m @ (Vector(LAY_PIVOT) * 0.001),
                          (m.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized(), name=LAY_ARM)
        arm_name = j.name
    start, wheels = lay_clicks(scene, root)
    item, notes = draw_cable(scene, start, wheels, None, name=LAY_CABLE, look="POWER", diameter=0.12, wind=True)
    name = item.name
    if sea:
        from . import paths_sea
        item = find(scene, name)
        with _quiet(item):
            item.sea_depth, item.sea_layback = float(depth), float(layback)
        notes += paths_sea.add_sea_end(scene, find(scene, name))
    track_names = lay_tracks(scene, root) if tracks else []
    item = find(scene, name)
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = LAY_ANIMATION, 0.0, "25"
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.easing = "MOTOR", item.joint, 0.0, float(seconds), "LINEAR"
    b.speed_mmin = float(speed)
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    return {"cable": name, "joint": item.joint, "arm": arm_name, "animation": a.name, "notes": notes,
            "spools": [s.name for s in scene.fresing.spools if s.cable == name], "tracks": track_names,
            "grips": [c.name for c in item.contacts if c.kind == "GRIP"]}
MOVING_ANIMATION = "Over the stern"
MOVING_CABLE, MOVING_WIRE = "Cable end", "Lift wire"
MOVING_LET_GO = 9.2                     # s: the cable end and the sheave are let go (the block lies near the seabed)
MOVING_SPEED = 3.0                      # kn: the vessel's speed (Weather & time) while the block goes over the stern
MOVING_SETTLE = 2.0                     # s: what is let go settles onto the seabed (task 0125) before the end at 11.5 s


def set_up_moving_model(scene, with_let_go: bool = True) -> dict:
    """The set-up of the moving-part test model (test_moving.step, tools/make_test_moving.py; task 0082), already
    imported: the joints "Travel" (the carrier aft along the gantry, 0 … 12 m), "Tilt" (the hanger about its pivot,
    0 … 40°, + swings the block aft) and "Lower" (the block down away from the hanger, 0 … 12 m); the cable "Cable end"
    read from CABLE (power cable look) and hung into the sea from the HORN (15 m of water, layback 20 m; the vessel
    sails at 3 kn, Weather & time), its start (in the clamp) and its SHEAVE let go at 9.2 s (``with_let_go``), settling
onto the seabed in 2 s (task 0125); the wire
    "Lift wire" read from LIFT WIRE (steel wire rope look) with "Winch keeps it tight" on; the animation "Over the
    stern": travel 10.5 m aft (0 … 4 s), tilt 30° (4 … 5 s), lower 9 m (5 … 9 s), lift the block 5 m again (9.5 …
    11.5 s). Not built. Returns the names made."""
    from . import paths_sea as _sea

    def named(name):
        for ob in scene.objects:
            if ob.get(build.PROP_NAME) == name:
                return ob
        raise PathError(f"The model has no part '{name}'.")

    root = build.model_root_of(named("CARRIER.ASM")) or named("CARRIER.ASM")
    m = root.matrix_world
    mm = 0.001

    def at(x, y, z):
        return m @ Vector((x * mm, y * mm, z * mm))

    def way(x, y, z):
        return (m.to_3x3() @ Vector((x, y, z))).normalized()

    with joints._batch(scene):               # (the whole-model pose: its numbers are what the tests store)
        joints.create(scene, "SLIDE", [named("CARRIER.ASM")], at(8000, 0, 7300), way(-1, 0, 0), name="Travel")
        joints.create(scene, "ROTATE", [named("HANGER.ASM")], at(8000, 0, 6500), way(0, 1, 0), name="Tilt")
        joints.create(scene, "SLIDE", [named("LOWER.ASM")], at(8000, 0, 5150), way(0, 0, -1), name="Lower")
    for jname, lo, hi in (("Travel", 0.0, 12.0), ("Tilt", 0.0, math.radians(40.0)), ("Lower", 0.0, 12.0)):
        j = joints.find(scene, jname)
        if j.kind == "ROTATE":
            j.rot_min, j.rot_max = lo, hi
        else:
            j.slide_min, j.slide_max = lo, hi
        j.use_limits = True
    bpy.context.view_layer.update()
    notes = []
    item = add_cable(scene, MOVING_CABLE)
    notes += read_cad(scene, item, named("CABLE"))
    w = scene.fresing.weather
    w.enabled = True
    w.vessel_speed = MOVING_SPEED               # (the vessel sails on: the cable that comes free lies on the seabed)
    item = find(scene, MOVING_CABLE)
    with _quiet(item):
        item.sea_depth, item.sea_layback, item.sea_laid = 15.0, 20.0, 40.0
        item.sea_speed = "WEATHER"
        item.sea_settle = MOVING_SETTLE
    notes += _sea.add_sea_end(scene, item)
    wire = add_cable(scene, MOVING_WIRE)
    with _quiet(wire):
        wire.look = "ROPE"
    wire["look_was"] = "ROPE"
    notes += read_cad(scene, wire, named("LIFT WIRE"))
    notes += set_keep_tight(scene, find(scene, MOVING_WIRE), True)
    fps = 25
    if with_let_go:
        item = find(scene, MOVING_CABLE)
        frame = int(round(MOVING_LET_GO * fps)) + 1
        for which in ["a"] + [str(i) for i in _wheel_indices(item) if item.contacts[i].name == "SHEAVE"]:
            let_go(scene, find(scene, MOVING_CABLE), which, frame)     # (its place is read when it is built)
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = MOVING_ANIMATION, 0.0, str(fps)
    for jname, start, dur, to in (("Travel", 0.0, 4.0, 10.5), ("Tilt", 4.0, 1.0, math.radians(30.0)),
                                  ("Lower", 5.0, 4.0, 9.0), ("Lower", 9.5, 2.0, 4.0)):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.easing = "JOINT", jname, start, dur, "SMOOTH"
        b.use_from = True
        if jname == "Tilt":
            b.to_angle = to
        else:
            b.to_dist = to
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    return {"joints": ["Travel", "Tilt", "Lower"], "cable": MOVING_CABLE, "wire": MOVING_WIRE,
            "animation": MOVING_ANIMATION, "notes": notes}


def moving_view_points(scene) -> np.ndarray:
    """(8, 3) world points a camera of the moving-part test model frames (the tour stop, the PC check): from the
    gantry's front over the stern to the block lowered aft and the cable going down into the water."""
    ob = next((o for o in scene.objects if o.get(build.PROP_NAME) == "CARRIER.ASM"), None)
    if ob is None:
        raise PathError("The model has no part 'CARRIER.ASM'.")
    m = np.array((build.model_root_of(ob) or ob).matrix_world)
    box = [(x, y, z) for x in (14.0, -12.0) for y in (-3.0, 3.0) for z in (-7.0, 7.6)]
    return np.array([m[:3, :3] @ np.array(p) + m[:3, 3] for p in box])
