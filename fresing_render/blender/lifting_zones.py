"""Clearances, reach envelope, exclusion zone, ground footprint and the plan sheet (task 0349, Lifting lane L6b):
8 Lifting plan > Clearance & zones. The numbers are ``core/lifting_zones``'s; this module reads the project.

* **Clearance**: what moves in the lift – the crane's parts that turn with its slew, the hook block, the load and its
  rigging – against everything else shown (other models, other cranes as they stand, props, the quay, the ship and
  her deck cargo, halls, fences, trees: ``lifting_around``; the ground, a floor or a deck under the load or the crane
  is no obstacle to what is above it – task 0852l – and what was not looked at is named). Each part's triangles once, in its joint's frame at zero (``Body``); at any joint
  values the joint's motion (the crane's file, the rig) puts them in place – no frame is set. The row ``CLR`` joins
  the checks (live and along the path).
* **Reach rings, exclusion zone, ground footprint**: drawn on the ground in the 3D view where the Lifting plan shows
  (POST_VIEW), never in a camera's picture; worked out at most ``lifting_path.LIVE_EVERY`` apart, only on a change.
* **Outlines** (task 0412): the crane's, the load's and the obstacles' outlines on the ground, the same data as the
  drawings of ``lifting_plan`` (``live_outlines``), when "Show outlines" is ticked.
* ``plan_sheet``: the one-page HTML sheet of 0349 (plan view, range diagram, checks table), kept for the tour's and the
  PC check's zone lines; the Plan sheet button writes the PDF of ``lifting_plan`` since task 0412.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import math
import os
import struct
import time

import bpy
import numpy as np
from mathutils import Vector

from ..core import lifting as core
from ..core import lifting_around as A
from ..core import lifting_path as P
from ..core import lifting_zones as Z
from . import build, joints, lifting, logic, swing
from . import lifting_around as AR
from . import lifting_sea as SEA

RIGGING_TAG = "fr_rigging"             # lifting_rig.TAG
LIFT_GAP = 0.02                        # m: the drawings lie this far above the ground


def changed(scene) -> None:
    """A setting of the panel changed: the cached clearance and drawing go, the views are drawn again."""
    forget()
    from . import lifting_path
    lifting_path.forget()
    _redraw()


def forget() -> None:
    _CLEAR.clear()
    _WALK.update(value=None, scene=None, pose=None, last=None, changed=0.0, at=0.0, seen=0.0, moving=False, gen=-1)
    _BATCH.update(key=None, items=None)
    _VIEW.update(key=None, data=None, at=0.0)
    _LIVE_CLR.update(key=None, row=None, row_key=None)
    from . import lifting_plan
    lifting_plan.forget()                     # task 0412: the outlines' parts and pose


def _redraw() -> None:
    try:
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                if area.type == "VIEW_3D":
                    area.tag_redraw()
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------------------------------------------------------------
# what moves and what stands

def carrier_joint(scene, ob):
    """The app joint that moves ``ob`` (directly or through its sub-assemblies), or None."""
    p = ob.parent
    while p is not None:
        if p.get(build.PROP_KIND) == "joint":
            for j in scene.fresing.joints:
                if j.motion is p:
                    return j
        p = p.parent
    return None


def _scale() -> np.ndarray:
    S = np.eye(4)
    S[0, 0] = S[1, 1] = S[2, 2] = 0.001
    return S


def motion_of(crane, rig):
    """``motion(joint, values)``: the joint's frame now against its frame at zero, in the world (m): the rig's motion
    (model frame, mm) carried to the world by the crane's root."""
    R = np.array(crane.root.matrix_world)
    S = _scale()
    A = R @ S
    Ai = np.linalg.inv(A)

    def motion(joint, values):
        return A @ rig.motion(joint, values) @ Ai
    return motion


def _visible(ob) -> bool:
    try:
        return ob.visible_get()
    except Exception:  # noqa: BLE001
        return not ob.hide_viewport


def _arrays(ob):
    from . import clash
    return clash._mesh_arrays(ob.data)


def _world(M, v):
    return v.astype(np.float64) @ M[:3, :3].T + M[:3, 3]


_POINTS: dict = {}


def _points(key, verts, tris):
    got = _POINTS.get(key)
    if got is None:
        if len(_POINTS) > 4000:
            _POINTS.clear()
        got = Z.sample(verts, tris)
        _POINTS[key] = got
    return got


class BVHObstacles:
    """The obstacles as one Blender BVH tree (world, m, round a local origin: 32-bit numbers), with the same methods
    as ``core.lifting_zones.Triangles``: ``nearest`` = Blender's own nearest point on the triangles."""

    def __init__(self, parts, solid=None):
        """``solid``: per part whether what lies behind its faces is inside it, whatever its mesh (the ground, a deck cut at
        its level); the others are asked when a point lies behind a face: a closed body has an inside, a sheet none."""
        from mathutils.bvhtree import BVHTree
        self.parts = list(parts)
        self._closed: dict = {}
        self._turns: dict = {}
        self.solid = np.zeros(len(self.parts), bool) if solid is None else np.asarray(solid, bool)
        self.names, verts, polys, owner, lo, hi = [], [], [], [], [], []
        n = 0
        allv = [np.asarray(v, float) for _nm, v, _t in parts]
        self.origin = np.mean(np.vstack(allv), axis=0) if allv else np.zeros(3)
        for k, (name, v, t) in enumerate(parts):
            v = np.asarray(v, float)
            t = np.asarray(t, np.int64).reshape(-1, 3)
            self.names.append(name)
            verts.append(v - self.origin)
            polys.append(t + n)
            owner.append(np.full(len(t), k))
            lo.append(v.min(axis=0))
            hi.append(v.max(axis=0))
            n += len(v)
        self.lo = np.array(lo).reshape(-1, 3)
        self.hi = np.array(hi).reshape(-1, 3)
        self.owner = np.concatenate(owner) if owner else np.zeros(0, np.int64)
        self.tree = BVHTree.FromPolygons(np.vstack(verts).tolist(), np.vstack(polys).tolist()) if parts else None

    def nearest(self, points, need: float):
        pts = np.asarray(points, float) - self.origin
        d = np.full(len(pts), np.inf)
        who = np.full(len(pts), -1, np.int64)
        if self.tree is None:
            return d, who
        f = self.tree.find_nearest
        hit, cos, nrms = [], [], []
        for i, p in enumerate(pts):
            co, nrm, idx, dist = f(Vector(p), need)
            if co is not None:
                d[i], who[i] = dist, self.owner[idx]
                hit.append(i)
                cos.append(co)
                nrms.append(nrm)
        if hit:                                         # behind the nearest face, straight below it: inside (0 m)
            gap = pts[hit] - np.array(cos)
            n = np.array(nrms)
            g = np.linalg.norm(gap, axis=1)
            nn = np.linalg.norm(n, axis=1)
            side = np.einsum("ij,ij->i", gap, n)
            straight = (g > 1e-9) & (nn > 1e-12) & (np.abs(side) > Z.FACING * g * nn)
            at = np.array(hit)
            turn = np.array([self._turn(int(k)) if s else 0 for k, s in zip(who[at], straight)])
            d[at[straight & (side * turn < 0.0)]] = 0.0
        return d, who

    def _turn(self, k: int) -> int:
        """Obstacle ``k``'s faces look outwards (1), inwards (-1: drawn inside out), or it is a sheet with no inside (0)."""
        if self.solid[k]:
            return 1
        if k not in self._turns:
            _n, v, t = self.parts[k]
            a, b, c = (np.asarray(v, float)[np.asarray(t, np.int64)[:, i]] - self.lo[k] for i in range(3))
            volume = float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum())
            self._turns[k] = (1 if volume >= 0.0 else -1) if self.closed(k) else 0
        return self._turns[k]

    def closed(self, k: int) -> bool:
        if k not in self._closed:
            self._closed[k] = Z.part_closed(self.parts[k])
        return self._closed[k]

    def without(self, drop):
        keep = [k for k in range(len(self.parts)) if k not in drop]
        return BVHObstacles([self.parts[k] for k in keep], self.solid[keep]), np.array(keep, np.int64)


def _mkey(ob, extra) -> tuple:
    M = np.round(np.array(ob.matrix_world), 5)
    return (ob.name, ob.data.name, len(ob.data.vertices), extra, M.tobytes())


def moving_objects(scene, crane, load):
    """[(object, kind, rig joint)] of what moves in the lift: the crane's mesh parts carried by a joint that turns with
    the slew, and – when the load hangs on this crane – the load's parts and its rigging (they follow the hoist)."""
    rig = lifting.rig_of(crane)
    pre = lifting.prefix(crane)
    slew = rig.role.get("slew")
    out = []
    hung = {o.name for o in lifting.load_parts(load)} if load is not None else set()
    for ob in lifting.crane_objects(scene, crane):
        if ob.type != "MESH" or not _visible(ob) or ob.get(build.PROP_KIND) not in ("part", None):
            continue
        if ob.get(RIGGING_TAG) is not None or ob.name in hung:
            continue                                       # the rigging and the load hang under the hook: theirs below
        if "ROPE" in str(ob.get(build.PROP_NAME, ob.name)).upper():
            continue                                       # the hoist rope hangs from the boom head to the hook
        j = carrier_joint(scene, ob)
        if j is None or not j.name.startswith(pre):
            continue
        name = j.name[len(pre):]
        if name not in rig.by or (slew and slew not in rig.chain(name)):
            continue
        out.append((ob, "crane", name))
    if load is not None and load.rig_state == "HUNG" and load.hung_on == crane.name:
        hoist = rig.role.get("hoist")
        for ob in lifting.load_parts(load):
            if _visible(ob):
                out.append((ob, "load", hoist))
        for ob in scene.objects:
            if ob.type == "MESH" and ob.get(RIGGING_TAG) == load.name and _visible(ob):
                out.append((ob, "rigging", hoist))
    return out


REACH_MORE = 1.0                       # m: read this much further than the lift reaches at the moments looked at
SUPPORT_AROUND = 0.5                   # m: what the crane stands on reaches under its standing parts (this far round them)


def _foot(scene, crane, moving) -> tuple | None:
    """(base z, xy low, xy high) of the crane's standing parts (carrier, outriggers, pads – what does not slew). A crane of
    the ship's own model (task 0858b) stands where its own feet end: its root is the ship's."""
    moved = {o.name for o, _k, _j in moving}
    standing = [o for o in lifting.crane_objects(scene, crane) if o.type == "MESH" and o.name not in moved and _visible(o)
                and o.get(build.PROP_KIND) in ("part", None)]
    if not standing:
        return None
    pts = np.array([ob.matrix_world @ Vector(c) for ob in standing for c in ob.bound_box])
    base = float(pts[:, 2].min()) if crane.in_ship else float(crane.root.matrix_world.translation.z)
    return base, pts[:, :2].min(axis=0) - SUPPORT_AROUND, pts[:, :2].max(axis=0) + SUPPORT_AROUND


def _is_placed(ob) -> bool:
    return ob.type == "EMPTY" and ob.instance_type == "COLLECTION" and ob.instance_collection is not None


def obstacle_objects(scene, crane, load, moving, hidden=None) -> list:
    """Everything shown that can be in the way (task 0852l: the ship, the quay, halls, fences and trees too): not this
    crane, not the load or its rigging, not what the app only draws (cable shapes, rain). What of it carries the load
    or the crane is told apart later, piece by piece (``clearance_for``). ``hidden``: a list that gets the parts that
    are there but not shown."""
    own = {o.name for o in lifting.crane_objects(scene, crane)} | {o.name for o, _k, _j in moving}
    if load is not None:
        own |= {o.name for o in lifting.load_parts(load)}
    out = []
    for ob in scene.objects:
        placed = _is_placed(ob)
        if (ob.type != "MESH" and ob.type not in AR.SHAPED and not placed) or ob.name in own:
            continue
        if ob.get(RIGGING_TAG) is not None and (load is None or ob.get(RIGGING_TAG) == load.name):
            continue
        if not placed and AR.helper(ob):
            continue
        if ob.type == "MESH" and not (len(ob.data.polygons) or ob.get("fr_scatter_layer") is not None):
            continue
        if not _visible(ob):
            if hidden is not None:
                hidden.append(ob)
            continue
        out.append(ob)
    return out


_REST = struct.Struct("<??q").pack            # hidden in viewports, eye, mesh points
_PLACE = 16 * 8                               # bytes of one object's place


def _filmed(scene) -> set:
    """The empties of the joints that the built film moves (their own keys or their leader's): what rides on them is read
    where it stands, and its place at another frame is no change."""
    if not scene.fresing.anim_baked:
        return set()

    def keyed(j):
        a = j.motion.animation_data if j.motion is not None else None
        return a is not None and a.action is not None
    own = {j.name for j in scene.fresing.joints if keyed(j)}
    return {j.motion.name for j in scene.fresing.joints if j.motion is not None
            and (j.name in own or (j.follows and any(t.name in own for t in joints.tops(scene, j))))}


def _keyed(ob, filmed) -> bool:
    return ob.name in filmed or (ob.animation_data is not None and ob.animation_data.action is not None)


def _rides(ob, moved, swings: bool = True) -> bool:
    """``swings`` False: a load that only swings in the film is not moved by it (task 0928)."""
    while ob is not None and (not _keyed(ob, moved) or not swings and ob.name not in moved and swing.only_swings(ob)):
        ob = ob.parent
    return ob is not None


def _by_world(ob, root, filmed, known: dict) -> bool:
    """What carries an obstacle can move it without a change of its own place: a joint or a constraint of its own or of
    what it hangs under – its place in the world counts. Not on the lift's own crane (``root``), in a film's joints or
    under the app's own constraints ("FR …": a ship's motion)."""
    if ob is None or ob == root:
        return False
    got = known.get(ob.name)
    if got is None:
        up = _by_world(ob.parent, root, filmed, known)
        top = ob
        while top is not None and top != root and not _keyed(top, filmed):
            top = top.parent
        cons = [c for c in ob.constraints if not c.name.startswith("FR ") and not c.mute]
        if any(_rides(getattr(c, "target", None), filmed) for c in cons):
            top = ob
        mine = bool(cons) or ob.get(build.PROP_KIND) == "joint"
        got = known[ob.name] = top is None and (mine or up)
    return got


def _motion_print(ob) -> bytes:
    """Include the other end of a landing, even at frame one. Never sample a frame while drawing."""
    from . import paths
    ad = ob.animation_data
    if ad is None or ad.action is None:
        return b""
    curves = [(fc.data_path, fc.array_index, fc.mute, fc.extrapolation,
               [(tuple(k.co), k.interpolation, tuple(k.handle_left), tuple(k.handle_right)) for k in fc.keyframe_points])
              for fc in paths._fcurves(ob)]
    return repr(curves).encode() if curves else b""


def _walk(scene, crane=None) -> tuple:
    """(digest of every obstacle's own place, shown state and mesh size; the objects' own obstacle kinds; at sea the same
    digest without the ship's motion – task 0833d: a result is not out of date because another frame is shown): ONE pass over
    the scene's objects – the part of ``fingerprint`` that costs. The places are rounded in one go (task 0807b: number by
    number was half of the pass).

    The digest is saved with the check, so it is the same at every program start (task 0852a: Python's ``hash()`` of a
    name is not). What can be in the way are meshes, and what carries them: a camera, a light or an empty with no mesh
    below it is left out."""
    rows = []                            # (the object when it is no mesh, its name, the rest of its bytes)
    places = []
    carry = set()                        # everything a counted mesh hangs under
    kinds = []
    root, filmed = crane.root if crane is not None else None, _filmed(scene)
    known: dict = {}
    if root is not None and crane.in_ship:            # task 0858b: its root is the ship's – only its own parts are the lift's crane
        for ob in lifting.crane_objects(scene, crane):
            known[ob.name] = False
            up = ob.parent
            while up is not None and str(up.get(build.PROP_KIND, "")).startswith("cyl"):       # what its cylinders' parts hang on
                known[up.name] = False
                up = up.parent
        root = None
    prints: dict = {}
    sea = SEA.on(scene)
    still: dict = {}                     # row number -> (its place without the ship's motion, what its constraints follow)
    rests: dict = {}
    animated = {}
    dg = None
    prefix = lifting.prefix(crane) if crane is not None else None
    for ob in scene.objects:
        name, mesh = ob.name, ob.type == "MESH" or ob.type in AR.SHAPED or _is_placed(ob)
        k = ob.get(KIND_TAG)
        if k is not None:
            kinds.append((name, k))
        up = ob.parent
        if (not mesh and up is not None) or ob.get(build.PROP_KIND) == "joint" or \
                (name.startswith("FR ") and AR.helper(ob)):
            continue                     # joints' and cylinders' empties turn with the crane: meshes and roots count;
                                         # the app's own drawn helpers (the rope on the drum) are no obstacles
        if mesh:
            while up is not None and up not in carry:
                # The film flag and hoist swing are written after the landing check. Keep the
                # same stamp on both sides of Build. keys_print already covers the crane's joints.
                if up.animation_data is not None and not swing.only_swings(up):
                    if not prefix or not up.get("fr_joint", "").startswith(prefix):
                        animated[up.name] = _motion_print(up)
                carry.add(up)
                up = up.parent
        by = mesh and (ob.parent is not None or len(ob.constraints)) and \
            _by_world(ob if len(ob.constraints) or ob.animation_data is not None else ob.parent, root, filmed, known)
        a, b, c, d = ob.matrix_world if by else ob.matrix_basis        # turned or scaled in place counts too
        if by and sea:
            still[len(rows)] = SEA.rest_place(ob, rests)
        places += (*a, *b, *c, *d)
        shape = ob.data.name.split(".")[0].encode() if ob.type == "MESH" and "fr_part_key" in ob else b""          # (0859a)
        real = ob.type == "MESH"
        if real and name.startswith("FR "):                                # what the app makes again in place (0852l)
            shape += AR.shape_print(ob)
        elif real and build.PROP_KIND not in ob:                           # what the user draws: its corners moved by hand
            me = ob.data.name
            if me not in prints:
                prints[me] = AR.shape_print(ob)
            shape += prints[me]
        # Landing rays see the evaluated surface. Follow user modifiers per object,
        # leaving out the app's animated cable and the slings' own slack.
        if real and (ob.data.shape_keys or (ob.modifiers and AR.modified(ob))) and RIGGING_TAG not in ob:
            if dg is None:
                dg = bpy.context.evaluated_depsgraph_get()
            shape += AR.shape_print(ob.evaluated_get(dg))
        if mesh and ob.animation_data is not None:
            animated[name] = _motion_print(ob)
        rows.append((None if mesh else ob, name.encode() + b"\0",
                     _REST(ob.hide_viewport, not _visible(ob), len(ob.data.vertices) if real else -1) + shape))
    COUNT["walk"] += 1
    places = np.array(places, dtype="<f8")

    def digest() -> str:
        at = (np.round(places, 5) + 0.0).tobytes()                         # (+ 0.0: -0 is 0)
        data = b"".join(n + at[i * _PLACE:(i + 1) * _PLACE] + rest + (still[i][1] if i in still else b"")
                        for i, (empty, n, rest) in enumerate(rows) if empty is None or empty in carry)
        motion = sorted((name, curves) for name, curves in animated.items() if curves)
        if motion:
            data += repr(motion).encode()
        return hashlib.blake2b(data, digest_size=16).hexdigest()
    now = digest()
    if not still:
        return now, tuple(kinds), now
    for i, (M, _more) in still.items():
        places[i * 16:(i + 1) * 16] = np.array(M).ravel()
    return now, tuple(kinds), digest()


# task 0660: the live drawings and rows look at the pose every LIVE_EVERY s, and each look asked for the fingerprint
# several times (the rows' key, the checks' key, the view's key, the outlines' key) – a pass over every object of the
# scene each time: on the owner's crane beside a 1,170-part model ~17 ms a pass, up to ~100 ms a look, a hitch every
# 0.2 s of a drag. Inside a live look (``live_look``) the pass is made at most once a look, and while the crane's pose
# keeps changing (a joint dragged, the crane moved) not at all: the rest of the scene is looked at again once the pose
# has stood still ``LIVE_STILL`` s (a timer asks for that look). Outside a live look – a check, the plan sheet, a test –
# every call passes over the scene, as before.
COUNT: dict = {"walk": 0, "view": 0, "outlines": 0, "batches": 0}
_WALK: dict = {"value": None, "scene": None, "pose": None, "last": None, "changed": 0.0, "at": 0.0, "seen": 0.0,
               "deferred": 0, "moving": False, "gen": -1}
# task 0692 (0667 cranes #7): a crane standing still walked every object again at each redraw more than SAME_LOOK after
# the last pass (an orbit of the view, a hover over the panel): ~280 ms a pass at 25k objects, three a redraw with the
# drawing on. What the pass reads (places, what is shown, mesh sizes) changes only through an update of Blender's
# depsgraph (an eye-hide too: a scene update), a frame change, an undo / redo or a load – each raises ``_GEN``; a kind
# marked (``fr_clear_kind``, a custom property: no update) goes through ``changed`` -> ``forget``. Inside a live look
# the pass is kept while the pose and ``_GEN`` are those of the last pass, however long ago that was.
_GEN = [0]
_LOOK = [0, 0]                         # how deep in a live look; the number of the look (task 0807b)
SAME_LOOK = 0.1                        # s: calls this close together, at the pose of the last pass, are one look
DEFER = [None]                         # tests: True / False; None = in the app only (never in a background Blender)


class live_look:
    """``with live_look():`` – the work of one live look (rows, view, outlines, the panel's counts): the scene is
    passed over at most once, and not at all while the crane's pose keeps changing."""

    def __enter__(self):
        if not _LOOK[0]:
            _LOOK[1] += 1
        _LOOK[0] += 1
        return self

    def __exit__(self, *_exc):
        _LOOK[0] -= 1
        return False


def _defer() -> bool:
    return (not bpy.app.background) if DEFER[0] is None else bool(DEFER[0])


def _pose(scene, crane) -> tuple:
    return (crane.name, tuple(sorted((k, round(v, 4)) for k, v in lifting.values(scene, crane).items())),
            tuple(np.round(np.array(crane.root.matrix_world), 5).ravel()))


def _scene_part(scene, crane) -> tuple:
    W = _WALK
    now = time.perf_counter()
    if _LOOK[0] and W["value"] is not None and W.get("look") == _LOOK[1] and W["scene"] == scene.name \
            and W.get("gen") == _GEN[0]:
        return W["value"]                                             # passed over in this very look (task 0807b)
    if _LOOK[0] and _defer() and W["value"] is not None and W["scene"] == scene.name:
        pose = _pose(scene, crane)
        if pose != W["pose"]:
            if pose != W.get("last"):                                 # moved since the last look (however long ago)
                W["last"], W["changed"] = pose, now
            if now - W.get("changed", 0.0) < LIVE_STILL:             # the crane is moving: the rest waits
                W["seen"] = now
                W["deferred"] += 1
                W["moving"] = True
                _later()
                return W["value"]
        if pose == W["pose"] and (W.get("gen") == _GEN[0] or now - W["at"] < SAME_LOOK):
            W["seen"] = now                                           # nothing changed since the pass, or the same look
            return W["value"]
    gen = _GEN[0]
    value = _walk(scene, crane)
    pose = _pose(scene, crane)
    done = time.perf_counter()                                        # task 0692: after the walk (it can take > 0.1 s)
    W.update(value=value, scene=scene.name, pose=pose, last=pose, changed=now, at=done, seen=done, moving=False,
             gen=gen, look=_LOOK[1] if _LOOK[0] else 0)
    return value


@bpy.app.handlers.persistent
def _bump(*_args):
    """Something may have changed what the pass reads (task 0692): the next live look passes over the scene again.
    Reads nothing of the update (``u.id`` of a freed mesh can crash, CLAUDE.md section 8)."""
    _GEN[0] += 1


_BUMP_ON = ("depsgraph_update_post", "frame_change_post", "undo_post", "redo_post", "load_post")


def moving() -> bool:
    """The last live look found the crane's pose changing (the rest of the scene not looked at): what depends on the
    rest of the scene (the obstacles, their counts) keeps its last answer until the pose stands still."""
    return bool(_LOOK[0] and _WALK.get("moving"))


def fingerprint(scene, crane, load, rest: bool = False) -> tuple:
    """A cheap key of everything the clearance depends on but the joint values: every object's own place (its local
    matrix – a joint's motion, a part hung on the hook or drawn by the rigging keep theirs while the crane moves; the
    joints' own empties left out), what is shown, the meshes' sizes, the clearance needed, the crane's place. At sea
    where every ship lies now too; ``rest`` (task 0833d): without the ships' motion – the same at every frame."""
    h, kinds, still = _scene_part(scene, crane)
    rk = (load.name, load.rig_state, load.hung_on) if load is not None else None
    sea = SEA.on(scene)
    if rest and sea:
        return crane.name, required(scene), kinds, rk, still, SEA.rest_root(crane.root)
    return (crane.name, required(scene), kinds, rk, h,
            tuple(np.round(np.array(crane.root.matrix_world), 5).ravel()) + (SEA.rigs_now() if sea else ()))


_CLEAR: dict = {}
KIND_TAG = "fr_clear_kind"             # task 0533: an object's own obstacle kind (power / machine / structure)


def required(scene) -> tuple:
    """The plan's three distances needed, m: (power lines, machines, structures)."""
    L = lifting.plan(scene)
    return (round(float(L.clearance_m), 4), round(float(getattr(L, "clear_machine_m", L.clearance_m)), 4),
            round(float(getattr(L, "clear_structure_m", L.clearance_m)), 4))


def required_of(scene) -> dict:
    return dict(zip(Z.KINDS, required(scene)))


def machine_names(scene, crane) -> set:
    """The objects of the plan's OTHER cranes (their parts are machines to this crane's clearance)."""
    out = set()
    for c in lifting.plan(scene).cranes:
        if c.name == crane.name or c.root is None:
            continue
        out |= {o.name for o in lifting.crane_objects(scene, c)}
    return out


def obstacle_kind(ob, machines=()) -> str:
    """An obstacle's kind: its own (Mark as …), another crane's part = machine, a power-line name = power, else
    structure."""
    return Z.kind_of(str(ob.get(build.PROP_NAME, ob.name)), ob.name in machines, str(ob.get(KIND_TAG) or ""))


def _ends(scene, crane) -> list:
    """The joint values where the lift starts and ends, then at 39 moments between them – when its path is the animation built –, else []."""
    from . import lifting_path
    a = lifting_path.path_anim(scene)
    if a is None or scene.fresing.anim_baked != a.name:
        return []
    try:
        at, _keys, (f0, f1) = lifting_path.reader(scene, crane)
        n = 40
        return [at(f0), at(f1), *(at(f0 + (f1 - f0) * k / n) for k in range(1, n))]
    except Exception:  # noqa: BLE001 - a path being set up: the pose shown counts
        return []


def _hangs(bodies, motion, values) -> tuple | None:
    """((low, high), points) of the load – or its rigging alone – at ``values``, in the world."""
    mine = [b for b in bodies if b.kind == "load"] or [b for b in bodies if b.kind == "rigging"]
    if not mine:
        return None
    pts = []
    for b in mine:
        M = np.asarray(motion(b.joint, values), float)
        pts.append(b.points @ M[:3, :3].T + M[:3, 3])
    pts = np.concatenate(pts)
    return (pts.min(axis=0), pts.max(axis=0)), pts


IN_FILM = "what other machines do in the film (they count as they stand now)"


class _Read:
    """What ``fingerprint`` stands for, read once: the moving bodies and everything round them."""

    def __init__(self, scene, crane, load, moments, more: float = 0.0):
        """``moments``: the joint values the lift is looked at with (the pose shown first): what lies within their
        reach is read, ``more`` (m) further at sea."""
        from . import winch_sea
        vals = winch_sea.with_rope(scene, crane, lifting.values(scene, crane))     # (where the parts are read, also at a frame where
        #                                                         the load stands; task 0858e: with the rope paid out at sea now)
        rig = lifting.rig_of(crane)
        self.motion = motion = motion_of(crane, rig)
        moving = moving_objects(scene, crane, load)
        self.bodies = bodies = []
        upright = swing.Still(scene)
        for ob, kind, jn in moving:
            v, t = _arrays(ob)
            if not len(t):
                continue
            G = motion(jn, vals)
            loc, sp = _points(("mesh", ob.data.name, len(v), len(t)), v, t)   # in the mesh's own space, once per mesh
            if not len(loc):
                continue
            pw = _world(upright(ob), loc)                       # on the surface, world, as it stands now (0803b: hanging still)
            z = (pw - G[:3, 3]) @ G[:3, :3]                     # into the joint's frame at zero (G is rigid)
            bodies.append(Z.Body(str(ob.get(build.PROP_NAME, ob.name)), kind, jn, z, z.min(axis=0), z.max(axis=0),
                                 spacing=sp))
        # only what the lift can come near: within the moving parts' reach of the slew axis (+ the search distance)
        self.centre = centre = np.asarray(lifting.to_world(crane, rig.slew_centre(vals)), float)
        self.corners: dict = {}                                 # joint -> its bodies' box corners at its zero
        for b in bodies:
            self.corners.setdefault(b.joint, []).append(
                [[x, y, zz] for x in (b.lo[0], b.hi[0]) for y in (b.lo[1], b.hi[1]) for zz in (b.lo[2], b.hi[2])])
        self.corners = {j: np.array(c, float).reshape(-1, 3) for j, c in self.corners.items()}
        self.reach = reach = self.reaches(moments) + REACH_MORE + more  # between two looks at the path, and a small move by hand
        need = Z.NEED * max(required(scene)) / core.DEFAULT_LIMITS.crane
        hidden: list = []
        obs = obstacle_objects(scene, crane, load, moving, hidden)
        self.around = AR.Around(scene, obs, centre, reach + need, hidden)
        machines = machine_names(scene, crane)
        kinds: dict = {}
        for ob in obs:
            kinds[ob.name] = obstacle_kind(ob, machines)
        moved = _filmed(scene)
        if any(_rides(scene.objects.get(s), moved, False) for s in {p.source for p in self.around.pieces if not p.own}):
            self.around.unseen.append(IN_FILM)
        self.kinds = [Z.kind_of(p.name, False, "") if p.own else kinds.get(p.source, "structure")
                      for p in self.around.pieces]
        foot = _foot(scene, crane, moving)
        self.base = foot[0] if foot is not None else float(crane.root.matrix_world.translation.z)
        self.mats, self.floors = self.around.under_crane(*foot) if foot is not None else (set(), {})
        self.stood: dict = {}                                 # small things the load stood on at a pose shown before

    def reaches(self, moments) -> float:
        """How far from the slew axis (level, m) the moving parts come at any of ``moments``."""
        out = 0.0
        for v in moments:
            for j, c in self.corners.items():
                M = np.asarray(self.motion(j, v), float)
                out = max(out, float(np.linalg.norm((c @ M[:3, :3].T + M[:3, 3])[:, :2] - self.centre[:2], axis=1).max()))
        return out

    def stands(self, moments, live: bool) -> tuple:
        """(the numbers of the small things the load stands on, {number: [levels]} of the floors) at ``moments``."""
        small, levels = dict(self.stood) if live else {}, {i: {z} for i, z in self.floors.items()}
        for v in moments:
            got = _hangs(self.bodies, self.motion, v)
            if got is None:
                continue
            sm, fl = self.around.stands(*got)
            for i, z in sm.items():
                small[i] = min(z, small.get(i, z))
            for i, z in fl.items():
                levels.setdefault(i, set()).add(round(z, 4))
        if live:
            self.stood = dict(small)
        return tuple(sorted((i, round(z, 4)) for i, z in small.items())), tuple(sorted((i, tuple(sorted(z))) for i, z in levels.items()))

    def clearances(self, scene, small, levels) -> Z.Clearances:
        """The pieces as obstacles, the ground, floors and decks cut at the level that carries."""
        small = dict(small)
        idx = [i for i in range(len(self.around.pieces)) if i not in self.mats]
        at = {i: n for n, i in enumerate(idx)}
        cut, who = A.carriers([self.around.pieces[i] for i in idx], {at[i]: z for i, z in levels if i in at}, self.base)
        parts = [(p.name, *AR.arrays(p)) for p in cut]
        c = Z.Clearances(self.bodies, BVHObstacles(parts, [p.level is not None for p in cut]), self.motion, required_of(scene),
                         [self.kinds[idx[n]] for n in who],
                         carried={k: (p.level, p.slack) for k, p in enumerate(cut) if p.level is not None},
                         stand={k: small[idx[n]] for k, n in enumerate(who) if idx[n] in small}, unseen=self.around.unseen)
        c.around = self.around
        c.pieces = cut
        return c


def clearance_for(scene, crane, load, more: float = 0.0) -> Z.Clearances:
    """The lift's clearance (cached on ``fingerprint``). What the load stands on is looked for where the lift starts
    and ends; without a built path at the pose shown. ``more``: read what lies this much further too (m; a ship that sways)."""
    key = fingerprint(scene, crane, load)
    got = _CLEAR.get(crane.name)
    from . import lifting_landing
    vals = lifting_landing.values(scene, crane)
    way = _ends(scene, crane)
    ends = way[:2]
    moments = ends or [vals]
    read = got[1] if got is not None and got[0] == key else None
    if read is None or read.reaches([vals, *way]) + more > read.reach:      # the lift comes further than what was read
        read = _Read(scene, crane, load, [vals, *way], more)
    mk = tuple(tuple(sorted((k, round(v, 3)) for k, v in m.items())) for m in moments)
    if got is not None and got[1] is read:
        if got[2] == mk:
            return got[4]
        st = read.stands(moments, not ends)
        if st == got[3]:
            _CLEAR[crane.name] = (key, read, mk, st, got[4])
            return got[4]
    else:
        st = read.stands(moments, not ends)
    c = read.clearances(scene, *st)
    _CLEAR[crane.name] = (key, read, mk, st, c)
    return c


LIVE_STILL = 0.3                       # s: the live clearance is worked out once the pose stood this long
_LIVE_CLR: dict = {"key": None, "seen": 0.0, "row": None, "row_key": None, "timer": False}


def live_ready(key) -> bool:
    """Also defer the crane's own clearance until the pose stands still."""
    return _LIVE_CLR["row_key"] == key


def live_row(scene, crane, load, key, force: bool = False):
    """The clearance row at the pose shown – worked out once the pose (``key``) has stood still ``LIVE_STILL`` s (a
    drag costs nothing): until then grey, with the reason."""
    now = time.perf_counter()
    S = _LIVE_CLR
    if S["row_key"] == key and S["row"] is not None:
        return S["row"]
    if S["key"] != key:
        S.update(key=key, seen=now)
    if not force and now - S["seen"] < LIVE_STILL:
        _later()
        return P.grey("CLR", "the pose or the lift changed – working it out again")
    try:
        from . import lifting_landing, winch_sea
        row = clearance_for(scene, crane, load).row(winch_sea.with_rope(scene, crane, lifting_landing.values(scene, crane)))
    except Exception as exc:  # noqa: BLE001
        row = P.grey("CLR", str(exc).rstrip(".").lower())
    S.update(row=row, row_key=key)
    return row


def _later() -> None:
    if _LIVE_CLR["timer"] or bpy.app.background:
        return
    _LIVE_CLR["timer"] = True

    def tick():
        _LIVE_CLR["timer"] = False
        from . import lifting_path
        lifting_path.forget_live()
        _redraw()
        return None
    bpy.app.timers.register(tick, first_interval=LIVE_STILL + 0.05)


def row_function(scene, crane, load):
    """values -> the clearance row (for ``lifting_path.numbers``)."""
    c = clearance_for(scene, crane, load)
    return c.row


# ---------------------------------------------------------------------------------------------------------------------
# what is drawn: reach rings, the exclusion zone, the footprint

def _flat_to_world(crane, rig, xy, z_m: float = 0.0) -> np.ndarray:
    x, y = xy
    p = np.array([x, z_m, y]) if rig.up_axis == "Y" else np.array([x, y, z_m])
    return lifting.to_world(crane, p * 1000.0)


def tail_radius(scene, crane) -> float:
    """How far what turns with the slew (not the boom) reaches from the slew axis, m: the tail swing."""
    rig = lifting.rig_of(crane)
    slew = rig.role.get("slew")
    vals = lifting.values(scene, crane)
    c = lifting.to_world(crane, rig.slew_centre(vals))
    a = np.array(crane.root.matrix_world)[:3, :3] @ rig.axis(slew, vals) if slew else np.array([0.0, 0.0, 1.0])
    a = a / np.linalg.norm(a)
    pre = lifting.prefix(crane)
    best = 0.0
    for ob in lifting.crane_objects(scene, crane) if slew else ():
        if ob.type != "MESH" or not _visible(ob):
            continue
        j = carrier_joint(scene, ob)
        if j is None or j.name != pre + str(slew):
            continue
        for co in ob.bound_box:
            p = np.array(ob.matrix_world @ Vector(co)) - c
            p = p - (p @ a) * a
            best = max(best, float(np.linalg.norm(p)))
    return best


def load_radius(load) -> float:
    """The load's half-size on the ground, m (0: no load)."""
    if load is None:
        return 0.0
    pts = []
    for ob in lifting.load_parts(load):
        M = swing.still(ob)                                    # task 0381a: hidden too; 0803b: as it hangs still
        pts += [M[:3, :3] @ np.array(c) + M[:3, 3] for c in ob.bound_box]
    if not pts:
        return 0.0
    p = np.array(pts)
    d = p.max(axis=0) - p.min(axis=0)
    return float(math.hypot(d[0], d[1]) / 2.0)


def view_data(scene, crane=None, load=None, values=None, path=None, frame=None) -> dict | None:
    """What the plan view shows at ``values`` (default: now): world x-y (and the ground's z) of the slew centre, the
    reach rings, the footprint patches, the exclusion zone round ``path`` (hook points, world) – None without a
    crane."""
    from . import lifting_deck as LDK
    from . import lifting_path as LP
    crane = crane if crane is not None else lifting.active_crane(scene)
    load = load if load is not None else lifting.active_load(scene)
    if crane is None or crane.root is None:
        return None
    L = lifting.plan(scene)
    rig = lifting.rig_of(crane)
    vals = values if values is not None else lifting.values(scene, crane)
    ck = LP.checks(scene, crane, load, clearance=False)
    ground = _flat_to_world(crane, rig, (0.0, 0.0))[2] + LIFT_GAP
    sc = lifting.to_world(crane, rig.slew_centre(vals))
    ck = LP.at_frame(scene, crane, load, ck, frame)
    ro, _ = ck.use(vals)
    re = Z.reach(ro.chart, ro.gross) if ro.gross is not None else Z.Reach(words=ro.words)
    rings = [(r, st) for r, st in ((re.full, core.RED), (re.amber, core.AMBER)) if r is not None]
    patches = []
    for pt in Z.footprint(ck, vals) if ro.gross is not None else ():
        d = pt.to_dict()
        d["corners"] = [tuple(_flat_to_world(crane, rig, c)[:2]) for c in pt.corners]
        patches.append(d)
    hook = lifting.to_world(crane, rig.hook(vals))
    pts = [tuple(p[:2]) for p in (path or [hook])]
    supports = [c for d in patches for c in d["corners"]]
    zone = Z.exclusion_zone(tuple(sc[:2]), tail_radius(scene, crane), supports, pts, load_radius(load),
                            float(L.zone_margin))
    return {"slew": tuple(sc[:2]), "z": float(ground), "rings": rings, "patches": patches, "zone": zone,
            "path": pts, "reach": {"full": re.full, "amber": re.amber, "longest": re.longest, "words": re.words,
                                   "gross": re.gross},
            "hook": (ro.radius, ro.height), "sectors": LDK.view(scene, crane, vals)}


_VIEW: dict = {"key": None, "data": None, "at": 0.0}


def live_view(scene):
    """``view_data`` at the pose shown, with the checked path's hook points when the path is checked and fresh;
    looked at most every ``lifting_path.LIVE_EVERY`` s and worked out only on a change."""
    from . import lifting_path as LP
    now = time.perf_counter()
    if _VIEW["data"] is not None and now - _VIEW["at"] < LP.LIVE_EVERY:
        return _VIEW["data"]
    crane, load = lifting.active_crane(scene), lifting.active_load(scene)
    if crane is None or crane.root is None:
        return None
    with live_look():
        try:
            key = (LP._live_key(scene, crane, load), round(float(lifting.plan(scene).zone_margin), 4),
                   lifting.plan(scene).path_result[:64], len(lifting.plan(scene).path_result))
        except Exception:  # noqa: BLE001
            return None
        _VIEW["at"] = now
        if key == _VIEW["key"]:
            return _VIEW["data"]
        r = LP.result(scene)
        path = None
        if r is not None and not LP.stale(scene):
            path = [np.array(p) for p in (r.get("view") or {}).get("path_world", [])] or None
            if path and SEA.on(scene):                    # checked on a still sea (task 0833d): drawn where the ship is
                V = np.array(SEA.Way(crane.root).at(*SEA.now(scene)))
                path = [V[:3, :3] @ p + V[:3, 3] for p in path]
        try:
            data = view_data(scene, crane, load, path=path)
        except Exception:  # noqa: BLE001 - a crane being set up, a broken file: nothing drawn
            data = None
        COUNT["view"] += 1
    _VIEW.update(key=key, data=data)
    return data


def path_view(scene, crane, load, at_vals, f0: float, f1: float, found) -> dict:
    """The checked path's view for the plan sheet: the hook's path (world, and radius / height for the range diagram)
    at 0.25 s steps, the footprint at the ground check's worst moment, the exclusion zone round the whole path."""
    rig = lifting.rig_of(crane)
    fps = float(scene.render.fps) / float(scene.render.fps_base or 1.0)
    n = max(2, int(math.ceil((f1 - f0) / max(fps / 4.0, 1.0))) + 1)
    pts, side = [], []
    for f in np.linspace(f0, f1, n):
        v = at_vals(float(f))
        pts.append(lifting.to_world(crane, rig.hook(v)))
        side.append(rig.radius_height(v))
    t = None
    for cid in ("C5", "C6"):
        w = found.worst.get(cid)
        if w is not None and w.t is not None:
            t = w.t
    frame = t if t is not None else f0
    d = view_data(scene, crane, load, values=at_vals(frame), path=pts, frame=frame)
    d["path_world"] = [list(map(float, p)) for p in pts]
    d["side"] = [list(map(float, x)) for x in side]
    d["ground_t"] = t
    return d


# ---------------------------------------------------------------------------------------------------------------------
# drawing in the 3D view

_DRAW = {"handle": None}
RGBA = {core.OK: (0.30, 0.69, 0.31, 0.55), core.AMBER: (0.98, 0.66, 0.15, 0.65), core.RED: (0.90, 0.22, 0.21, 0.7),
        core.NOT_CHECKED: (0.6, 0.6, 0.6, 0.5)}


def ground_on(scene) -> bool:
    """Task 0660: the header's ground-drawing button is on and one of the ticks with it (task 0858b: the no-go areas count when a
    crane has any)."""
    L = lifting.plan(scene)
    return bool(getattr(L, "show_ground", False)) and bool(L.show_reach or L.show_zone or L.show_footprint
                                                          or L.show_outlines or (
                                                              L.show_sectors and any(c.use_range or len(c.areas)
                                                                                     for c in L.cranes)))


_BATCH: dict = {"key": None, "items": None}


def _segments(loops, z, closed=True) -> list:
    """Polylines as one list of segment ends (one batch of LINES for all of them)."""
    out = []
    for pts in loops:
        if len(pts) < 2:
            continue
        seq = [(float(x), float(y), z) for x, y in pts]
        if closed:
            seq.append(seq[0])
        for a, b in zip(seq, seq[1:]):
            out += [a, b]
    return out


def _items(L, d, o) -> list:
    """What to draw, as (kind, primitive, points, colour, width): made once per change of the data (task 0660: one
    batch per polyline at every redraw cost ~0.1 ms a line – 1,170 obstacle outlines made each redraw slow)."""
    z = d["z"]
    out = []
    if L.show_zone and len(d["zone"]) >= 3:
        cx = sum(p[0] for p in d["zone"]) / len(d["zone"])
        cy = sum(p[1] for p in d["zone"]) / len(d["zone"])
        tris = []
        for a, b in zip(d["zone"], d["zone"][1:] + d["zone"][:1]):
            tris += [(cx, cy, z - 0.005), (a[0], a[1], z - 0.005), (b[0], b[1], z - 0.005)]
        out.append(("fill", tris, (0.9, 0.2, 0.2, 0.10), 0.0))
        out.append(("line", _segments([d["zone"]], z), (0.85, 0.1, 0.1, 0.95), 3.0))
    if L.show_reach:
        for r, st in d["rings"]:
            out.append(("line", _segments([Z.circle(d["slew"], r, 128)], z), RGBA[st][:3] + (0.95,), 2.5))
    if L.show_footprint:
        edges = []
        for pt in d["patches"]:
            c = pt["corners"]
            out.append(("fill", [(c[0][0], c[0][1], z), (c[1][0], c[1][1], z), (c[2][0], c[2][1], z),
                                 (c[0][0], c[0][1], z), (c[2][0], c[2][1], z), (c[3][0], c[3][1], z)],
                        RGBA[pt["status"]], 0.0))
            edges.append(c)
        out.append(("line", _segments(edges, z), (0.1, 0.1, 0.1, 0.8), 1.0))
    if L.show_outlines and o:                 # task 0412: the plan view's outlines (the same data as the drawings)
        out.append(("line", _segments(o.get("obstacles") or (), z), (0.35, 0.40, 0.45, 0.9), 1.5))
        out.append(("line", _segments(o.get("crane") or (), z), (0.13, 0.30, 0.60, 0.95), 2.0))
        out.append(("line", _segments(o.get("load") or (), z), (0.90, 0.45, 0.05, 0.95), 2.0))
    if L.show_sectors and d.get("sectors"):                                  # task 0858b
        out += _sector_items(d["sectors"])
    return [it for it in out if it[1]]


def _sector_items(v) -> list:
    """The slew range and no-go areas at the height of the boom's foot: red fans, the range's edge, where the boom points."""
    z, (cx, cy), out = v["z"], v["centre"], []
    fans = [a["outline"] for a in v["areas"]]
    rest = v["range"]["outline"] if v["range"] else None
    for k, pts in enumerate(fans + ([rest] if rest else [])):
        arc, tris = pts[:-1], []                          # (the last point is the centre)
        for a, b in zip(arc, arc[1:]):
            tris += [(cx, cy, z), (a[0], a[1], z), (b[0], b[1], z)]
        no_go = k < len(fans)
        out.append(("fill", tris, (0.90, 0.22, 0.21, 0.26) if no_go else (0.55, 0.55, 0.58, 0.22), 0.0))
        out.append(("line", _segments([pts], z), (0.85, 0.12, 0.12, 0.95) if no_go else (0.45, 0.45, 0.48, 0.9), 2.0))
    col = (0.90, 0.10, 0.10, 1.0) if v["blocked"] else (0.12, 0.55, 0.20, 1.0)
    out.append(("line", _segments([v["boom"]], z, closed=False), col, 4.0))
    return out


def drawing(scene):
    """(plan, view data, outlines or None) of the drawing on the ground, or None when nothing is drawn – then nothing
    of it is worked out (task 0660: the header's button off)."""
    if not ground_on(scene):
        return None
    if not lifting.cog_shown(scene) or not lifting.understood():
        return None
    L = lifting.plan(scene)
    d = live_view(scene)
    if d is None:
        return None
    o = None
    if L.show_outlines:
        from . import lifting_plan
        o = lifting_plan.live_outlines(scene)
    return L, d, o


def _draw():
    ctx = bpy.context
    scene = getattr(ctx, "scene", None)
    if scene is None or not hasattr(scene, "fresing") or not scene.fresing.lifting.cranes:
        return
    rv3d = ctx.region_data
    if rv3d is None:                            # task 0533 (T3): a camera view too, never a render
        return
    got = drawing(scene)
    if got is None:
        return
    L, d, o = got
    import gpu
    from gpu_extras.batch import batch_for_shader
    flat = gpu.shader.from_builtin("UNIFORM_COLOR")
    line = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    key = (id(d), id(o), L.show_zone, L.show_reach, L.show_footprint, L.show_outlines, L.show_sectors)
    if _BATCH["key"] != key or _BATCH["items"] is None:
        made = []
        for kind, pts, col, width in _items(L, d, o):
            sh = flat if kind == "fill" else line
            made.append((kind, batch_for_shader(sh, "TRIS" if kind == "fill" else "LINES", {"pos": pts}), col,
                         width))
        _BATCH.update(key=key, items=made, d=d, o=o)        # d, o held: their ids stay theirs
        COUNT["batches"] += 1
    gpu.state.blend_set("ALPHA")
    gpu.state.depth_test_set("LESS_EQUAL")
    vp = gpu.state.viewport_get()
    line.uniform_float("viewportSize", (vp[2], vp[3]))
    for kind, b, col, width in _BATCH["items"]:
        if kind == "fill":
            flat.uniform_float("color", col)
            b.draw(flat)
        else:
            line.uniform_float("lineWidth", width)
            line.uniform_float("color", col)
            b.draw(line)
    gpu.state.depth_test_set("NONE")
    gpu.state.blend_set("NONE")


def register():
    if _DRAW["handle"] is None and not bpy.app.background:
        _DRAW["handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_VIEW")
    if _load_post not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_load_post)
    for name in _BUMP_ON:
        hs = getattr(bpy.app.handlers, name)
        if _bump not in hs:
            hs.append(_bump)


def unregister():
    for name in _BUMP_ON:
        hs = getattr(bpy.app.handlers, name)
        if _bump in hs:
            hs.remove(_bump)
    if _DRAW["handle"] is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_DRAW["handle"], "WINDOW")
        _DRAW["handle"] = None
    if _load_post in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_load_post)


@bpy.app.handlers.persistent
def _load_post(_dummy=None):
    forget()
    _POINTS.clear()


# ---------------------------------------------------------------------------------------------------------------------
# the plan sheet

def sheet_path(scene) -> str:
    from . import render
    base = os.path.splitext(os.path.basename(bpy.data.filepath or ""))[0] or "lift"
    return os.path.join(render.default_output_dir(scene), f"{base} – lift plan.html")


def kind_counts(scene, crane, load) -> dict:
    """How many obstacles of each kind the clearance looks at (the panel's line: one live look)."""
    try:
        with live_look():
            got = _CLEAR.get(crane.name) if crane is not None else None
            if got is not None:
                fingerprint(scene, crane, load)          # looks at the pose: is the crane moving?
                if moving():
                    return got[1].counts()
            return clearance_for(scene, crane, load).counts()
    except Exception:  # noqa: BLE001 - no clearance: none
        return {k: 0 for k in Z.KINDS}


def needed_line(scene, units="m") -> str:
    """'power lines 3.05 m · machines 3.05 m · structures 3.05 m' (the plan's data line); ``units`` "m" / "mm" or the
    project's Units for outputs (task 0536k)."""
    from ..core import lifting_drawing as LD
    from ..core import units as U
    ch = LD.sheet_units(units)
    key = ch.unit("distance").key

    def f(x):
        if LD._old_metric(ch) and key in ("mm", "m"):
            return f"{x * 1000:.0f} mm" if key == "mm" else f"{x:.2f} m"
        return U.show(x, "distance", choice=ch)
    return " · ".join(f"{Z.KIND_PLURAL[k]} {f(m)}" for k, m in zip(Z.KINDS, required(scene)))


def needed_words(scene, crane, load) -> str:
    """The note on what each distance stands on (the kinds the lift has obstacles of)."""
    return Z.required_words_kinds(required_of(scene), kind_counts(scene, crane, load))


RULE = ("Everything shown counts, the quay, the ship, her deck cargo, halls, fences and trees too; the ground, a floor "
        "or a deck does not count for what is above it.")


def unseen_line(scene, crane, load) -> str:
    """What the clearance did not look at, by name (the plan sheets)."""
    try:
        names = clearance_for(scene, crane, load).unseen
    except Exception as exc:  # noqa: BLE001 - the row says the same
        return f"everything ({str(exc).rstrip('.').lower()})"
    return ", ".join([AR.OWN, *names])


def _names(scene, crane, load) -> list:
    try:
        return list(clearance_for(scene, crane, load).obstacles.names)
    except Exception:  # noqa: BLE001 - no clearance: no obstacles named
        return []


def plan_sheet(scene, path: str | None = None) -> str:
    """Write the plan sheet (HTML): the checked path's rows and view when they are fresh, else the pose shown.
    Returns the file's path. Task 0536k: in the project's Units for outputs."""
    from ..core import units as U
    from . import lifting_plan
    u = lifting_plan.units(scene)
    with U.using(u):
        return _plan_sheet(scene, path, u)


def _plan_sheet(scene, path, u) -> str:
    from ..core import lifting_drawing as LD
    from ..core import units as U
    from . import lifting_path as LP
    from . import lifting_plan
    crane, load = lifting.active_crane(scene), lifting.active_load(scene)
    if crane is None:
        raise ValueError("No crane yet: place one under Equipment.")
    L = lifting.plan(scene)
    rig = lifting.rig_of(crane)
    r = LP.result(scene)
    reason = LP.stale_reason(scene)
    fresh = r is not None and not reason
    rows = lifting_plan.sheet_rows(scene, crane, load, u, fresh)
    if fresh:
        v = r.get("view") or {}
        view = dict(v) if v else view_data(scene, crane, load)
        when = f"along '{r.get('anim')}', frames {r['frames'][0]:g}–{r['frames'][1]:g} ({r['evaluations']} moments)"
    else:
        view = view_data(scene, crane, load)
        when = "the pose shown (the path is not checked" + (" – " + reason if reason else "") + ")"
    vals = lifting.values(scene, crane)
    curve = Z.range_curve(rig, vals)
    ck = LP.checks(scene, crane, load, clearance=False)
    ro, _ = ck.use(vals)
    chart_rows = list(zip(ro.chart.radius, ro.chart.capacity)) if ro.chart is not None else []
    re = view.get("reach") or {}
    rng = Z.range_svg(curve, chart_rows, re.get("full"), re.get("amber"), hook=tuple(view.get("hook") or ()) or None,
                      path=[tuple(p) for p in view.get("side") or []], units=u)
    plan = Z.plan_svg(view, units=u)
    load_line = lifting_plan.load_words(scene, crane, load, rows, u)
    old = LD._old_metric(u) and u.unit("distance").key == "m"       # Metric: the sheet's words as they always were

    def dist(x, fmt):
        return f"{x:{fmt}} m" if old else U.show(x, "distance", choice=u, trim=fmt == "g")

    lines = [("Crane:", f"{crane.name}"), ("Load:", load_line),
             ("Checked:", when), ("Chart:", (ro.chart.name + f" – at the pose shown: boom {dist(ro.boom, '.1f')}"
                                             + (f", chart row {dist(ro.row, 'g')} radius" if ro.row else ""))
                                  if ro.chart is not None else "none applies"),
             ("Clearance needed:", needed_line(scene, u)), ("Exclusion zone margin:", dist(L.zone_margin, ".2f")),
             ("Allowable ground pressure:", LD.pressure_text(L.allowable_kpa, u) if L.allowable_kpa > 0 else "not entered"),
             ("Mat:", (f"{L.mat_size[0]:g} × {L.mat_size[1]:g} m" if old else
                       f"{dist(L.mat_size[0], 'g')} × {dist(L.mat_size[1], 'g')}") if min(L.mat_size) > 0
              else "none (the pad)"),
             ("Units:", LD.legend(u)),
             *([("At sea:", SEA.said(scene).removeprefix("At sea: "))] if SEA.on(scene) else []),
             ("Made:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))]
    notes = [core.NOT_CHECKED_BY_APP[0].upper() + core.NOT_CHECKED_BY_APP[1:] + ": this sheet is a planning aid.",
             f"Clearance needed: {needed_words(scene, crane, load)}. A clearance is measured from points 5 cm apart on "
             "the moving parts to the obstacles' faces: the true gap, or up to about 3 cm more.",
             "Exclusion zone: the crane's tail swing (OSHA 29 CFR 1926.1424(a): mark the swing radius of the rotating "
             "superstructure), its outriggers or tracks and the load's path, widened by the margin.",
             re.get("words") or ""]
    if ro.sample:
        notes.insert(0, core.SAMPLE_MARK)
    page = Z.sheet_html(f"Lift plan – {load.name if load else crane.name}", lines, plan, rng, rows,
                        [n for n in notes if n])
    path = path or sheet_path(scene)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(page)
    return path


def summary(scene) -> dict:
    """For tests and the PC check: what the panel and the drawing show now."""
    d = live_view(scene) or {}
    return json.loads(json.dumps({k: d.get(k) for k in ("rings", "zone", "patches", "reach")}, default=float))
