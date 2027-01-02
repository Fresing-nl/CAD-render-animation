"""Clash check (task 0065): after Build, find parts that run into each other in the animation.

``check(scene)`` (or ``steps(scene)``, which the panel's operator runs a little at a time so it can show progress and
be cancelled) goes through the built animation and lists every pair of parts that goes deeper into each other than
the clash depth (more than at the first frame), with the frames and the depth. How it works: ``core/clash.py``.

What is checked: every part of the model (not the ones excluded for good) and the tool copies a G-code build makes.
Chips, coolant, air, labels, decals, the toolpath, the surroundings and props, the hand of a tool change are not parts,
so they are left out. Milling (tasks 0027, 0040): the cutting part of a tool (from its tip up to the end of its
flutes, from the tool library) going through the workpiece is meant to cut, so it does not count; the rest of the
tool, its holder and the spindle do. With milling on, the workpiece is checked as it is cut at that moment.

**Hook for later tasks** (hoses and cables, task 0058): ``HOOKS`` holds functions ``fn(scene) -> (add, leave_out)``,
two lists of objects: objects to check as well (they must be meshes) and objects to leave out. A hose that bends
along with the parts it joins should be left out (it touches them on purpose). Task 0529: every hose is checked
anyway, by a ROW_HOOK (``flex.clash_rows``, 6 Animation > Clash check > Check hoses): its baked shape at the check's
moments against the parts near it, its end parts and their parents left out.

**Left out by a tag** (task 0247): ``leave_out(ob)`` stores ``NO_CLASH`` on an object (a model root, a part, an
empty) and its part ID in the scene's list ``NO_CLASH``: every part under it is left out of the check. Both are custom
properties, so they are saved with the project; a model update makes new objects but keeps the root's part ID, so the
scene's list carries the tag over. A demo kit's ROV and the demo's wind
park use it; code that registers a hook works only while that code is loaded, a tag also in a reopened project.

The result is kept with the project (``scene.fresing.clash``, a few rows) together with a fingerprint of the built
keys: when the animation is built again the rows no longer fit it and are cleared (a timer started by a depsgraph
handler; ``drop_if_stale`` does it by hand).
"""

from __future__ import annotations

import hashlib
import math
import time
import zlib

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import clash as core
from ..core import clash_pairs as pairs
from ..core import clash_pool
from . import build

MARK = "Clash: "                        # timeline markers this check makes start with it
RED = (1.0, 0.08, 0.05, 0.5)
HOOKS: list = []                        # fn(scene) -> (objects to add, objects to leave out); see the docstring
ROW_HOOKS: list = []                    # fn(check) -> [core Row]: rows another module works out itself (task 0298; since
#                                         task 0529 every hose, blender/flex.py ``clash_rows``)
CLASH_MESH = "fr_clash_mesh"            # on an object: a mesh the check uses instead of its own (task 0156)
NO_CLASH = "fr_no_clash"                # on an object: it and everything under it is left out (task 0247)
_RUNTIME: dict = {}                     # per scene: the signature cache, the parts shown red, the progress
_DRAW = {"handle": None, "batches": {}}


class ClashError(RuntimeError):
    pass


def settings(scene):
    return scene.fresing.clash


def runtime(scene) -> dict:
    return _RUNTIME.setdefault(scene.name, {})


# ---------------------------------------------------------------------------
# the built animation's fingerprint: results belong to one build
# ---------------------------------------------------------------------------

def _anim_ids(scene) -> list:
    from . import animation
    return [ob for ob in scene.objects if ob.get(animation.TAG)]


def _cheap_key(scene) -> tuple:
    from . import animation
    acts = [a.session_uid for a in bpy.data.actions if a.get(animation.TAG)]
    return (scene.fresing.anim_baked, scene.frame_start, scene.frame_end, len(acts), sum(acts), scene.get("fr_shapes", ""))


def shape_mark(me) -> str:
    """Another text as soon as a mesh has another shape: every point and every face's corners (task 0937)."""
    n, c = len(me.vertices), len(me.loops)
    co = np.empty(3 * n, np.float32)
    me.vertices.foreach_get("co", co)
    vi = np.empty(c, np.int32)
    me.loops.foreach_get("vertex_index", vi)
    return f"{n}:{c}:{zlib.crc32(vi, zlib.crc32(co)):08x}"


def shapes(scene, parts=None) -> dict:
    """{part: the mark of its shape} of what the check compares; the same at every frame. A model update can put a longer
    arm behind the same name with as many points (task 0937). Left at its number of points: what the app draws
    again at every frame – a milled workpiece, a person."""
    cut, known, out = workpieces(scene), {}, {}
    for ob in objects(scene) if parts is None else parts:
        me = ob.get(CLASH_MESH) or ob.data
        if ob.name in cut:
            out[ob.name] = ""
        elif ob.get(build.PROP_KIND) != "part":
            out[ob.name] = f"{ob.data.name}:{len(ob.data.vertices)}"
        else:
            mark = known.get(me.session_uid)
            if mark is None:
                mark = known[me.session_uid] = shape_mark(me)
            out[ob.name] = mark
    return out


def build_signature(scene) -> str:
    """Changes whenever the built keys change (another Build of other steps, Clear keys): every key of the objects the
    animation moves or hides, the frame range and the frame rate – or the shape of a part (``shapes``; read again after
    every Build, not at every draw)."""
    rt = runtime(scene)
    key = _cheap_key(scene)
    if rt.get("sig_key") == key and rt.get("sig"):
        return rt["sig"]
    from . import machining
    h = hashlib.blake2b(digest_size=16)
    s = scene.fresing
    h.update(f"{s.anim_baked}:{scene.frame_start}:{scene.frame_end}:{scene.render.fps}".encode())
    h.update(scene.get("fr_shapes", "").encode())            # task 0859a: a library part got another size
    for ob in sorted(_anim_ids(scene), key=lambda o: o.name):
        h.update(ob.name.encode())
        for fc in machining._fcurves(ob):
            machining._hash_fcurve(h, fc)
    h.update(repr(sorted(shapes(scene).items())).encode())
    sig = h.hexdigest()
    rt["sig_key"], rt["sig"] = key, sig
    return sig


def is_built(scene) -> bool:
    from . import animation
    return bool(scene.fresing.anim_baked) and animation.has_keys(scene)


def state(scene) -> dict:
    """{'built', 'checked', 'stale', 'clashes', 'near', 'model', 'text'}: what the panel's header and the queue say."""
    c = settings(scene)
    built = is_built(scene)
    checked = bool(c.checked)
    stale = checked and (not built or c.signature != build_signature(scene))
    out = {"built": built, "checked": checked and not stale, "stale": stale,
           "clashes": int(c.clashes) if checked and not stale else 0,
           "near": int(c.near_misses) if checked and not stale else 0,
           "model": int(c.in_model) if checked and not stale else 0}
    if not built:
        out["text"] = "Build first" if not checked else "Not checked since the last Build"
    else:
        out["text"] = core.header(checked, stale, out["clashes"], out["near"])
    return out


def queue_note(scene, anim_name: str) -> str:
    """The one-line note when animation ``anim_name`` goes into the render queue ('' = nothing to say)."""
    c = settings(scene)
    st = state(scene)
    checked = st["checked"] and c.anim == anim_name
    return core.queue_note(anim_name, checked, st["clashes"] if checked else 0)


# ---------------------------------------------------------------------------
# what is checked
# ---------------------------------------------------------------------------

def label(ob) -> str:
    """The part's name as the tree shows it ("BOLT M8x20", or Inventor's "BOLT M8x20:3" when there are more)."""
    name = ob.get(build.PROP_NAME) or ob.get("fr_load_box") or ob.name      # (a load made with Box…: its name there)
    inst = ob.get(build.PROP_INSTANCE, "") or ""
    return inst if inst.startswith(name + ":") else name


def _tagged_uids(scene) -> list:
    v = scene.get(NO_CLASH) if scene is not None else None
    return [str(u) for u in v] if v else []


def leave_out(ob, on: bool = True) -> None:
    """Store (or clear) "left out of the clash check" on ``ob``: it and every part under it (task 0247). Kept twice:
    on the object, and its part ID in the scene's list ``NO_CLASH`` – a model update makes new objects but keeps the
    model root's ID (and a part's, where it matches), so the list carries the tag over."""
    uid = ob.get(build.PROP_UID)
    scenes = [sc for sc in bpy.data.scenes if ob.name in sc.objects] or [bpy.context.scene]
    if on:
        ob[NO_CLASH] = True
    elif NO_CLASH in ob:
        del ob[NO_CLASH]
    if not uid:
        return
    for sc in scenes:
        have = _tagged_uids(sc)
        want = sorted(set(have) | {uid}) if on else [u for u in have if u != uid]
        if want != have:
            if want:
                sc[NO_CLASH] = want
            elif NO_CLASH in sc:
                del sc[NO_CLASH]


def left_out(ob, scene=None) -> bool:
    """``ob`` or an object above it carries the tag ``NO_CLASH`` (on itself, or its part ID in the scene's list)."""
    uids = set(_tagged_uids(scene if scene is not None else bpy.context.scene))
    seen = 0
    while ob is not None and seen < 256:
        if ob.get(NO_CLASH) or (uids and ob.get(build.PROP_UID) in uids):
            return True
        ob = build.logical_parent(ob)                   # the CAD structure (past the empties a joint puts in)
        seen += 1
    return False


def load_boxes(scene) -> list:
    """The loads made with Box… in the lifting plan (task 0926): no parts of a model, yet they swing past them."""
    f = getattr(scene, "fresing", None)
    plan = getattr(f, "lifting", None)
    return [ld.box for ld in (plan.loads if plan is not None else ())
            if ld.kind == "BOX" and ld.box is not None and ld.box.type == "MESH" and ld.box.name in scene.objects]


def objects(scene) -> list:
    """The meshes the check compares: the parts (not the excluded ones, not those left out by the tag ``NO_CLASH``),
    the lifting plan's box loads and the tool copies of a G-code build."""
    from . import gcode
    out = [ob for ob in build.iter_parts(scene) if not ob.get(build.PROP_EXCLUDED) and not left_out(ob, scene)]
    names = {ob.name for ob in out}
    for ob in gcode.copies(scene).values():
        if ob.type == "MESH" and ob.name in scene.objects and ob.name not in names:
            out.append(ob)
            names.add(ob.name)
    leave = set()
    for ob in load_boxes(scene):
        if ob.name not in names and not left_out(ob, scene):
            out.append(ob)
            names.add(ob.name)
    for fn in HOOKS:
        add, left = fn(scene)
        for ob in add or ():
            if ob is not None and ob.type == "MESH" and ob.name not in names and ob.name in scene.objects:
                out.append(ob)
                names.add(ob.name)
        leave |= {ob.name for ob in (left or ()) if ob is not None}
    return [ob for ob in out if ob.name not in leave and ob.data is not None and len(ob.data.vertices)]


def workpieces(scene) -> set:
    """Names of the workpieces (milling's, the CNC machine's): a tool's cutting part may go through them."""
    from . import gcode, machining
    out = set()
    wp = machining.workpiece(scene)
    if wp is not None:
        out.add(wp.name)
    cw = gcode.settings(scene).workpiece
    if cw is not None and cw.name in scene.objects:
        out.add(cw.name)
    return out


def _gauge(spec) -> float:
    from ..core import tools as tcore
    r = tcore.resolved(spec)
    return float(r.gauge) if r.gauge > 0 else float(r.stick_out + r.holder_length)


class Tool:
    """A tool the check knows about, in its object's own space: the zone that cuts (from the tip up to the end of the
    flutes), the zone that follows the cut (the shank, as wide as the cutter, up to the holder) and, for a tool
    copy the app made, the part above its gauge line (inside the spindle or the pocket: never checked)."""

    def __init__(self, tip, axis, tool, stick_out: float = math.inf, gauge: float | None = None):
        r = widest(tool)
        self.cut = core.zone(tip, axis, r, -math.inf, tool.length)
        self.follow = core.zone(tip, axis, r, -math.inf, max(stick_out, tool.length))
        self.mount = core.zone(tip, axis, math.inf, gauge, math.inf) if gauge else None


def widest(tool) -> float:
    """The widest radius of the part of a tool that cuts: a 45° face mill is wider at the top of its inserts than its
    nominal radius (Ø50: 31 mm against 25), and all of that may be in the workpiece (task 0072)."""
    from ..core import machining as mcore
    try:
        prof = mcore.tool_profile(tool)
        return max([float(tool.radius)] + [float(r) for _z, r in prof])
    except Exception:  # noqa: BLE001 - a tool without a profile: its radius
        return float(tool.radius)


def tools_of(scene) -> dict:
    """{object name: Tool} for every bit, the CNC machine's tool and its tool list parts, and the tool copies."""
    from ..core import tools as tcore
    from . import gcode, machining, tools
    out = {}
    for it, ob in machining.bits(scene):
        try:
            tip, axis = machining.on_turning_axis(ob, tuple(it.tip), tuple(it.axis), scene)
            out[ob.name] = Tool(tip, axis, machining.tool_of(it))
        except Exception:  # noqa: BLE001 - a bit without a shape is not a tool
            pass
    for ob in gcode.copies(scene).values():
        if "fr_tip" in ob and "fr_axis" in ob:
            try:
                spec = machining._spec_of_copy(ob)
                stick = tcore.resolved(spec).stick_out if spec is not None else math.inf
                gauge = _gauge(spec) if spec is not None else None
                out[ob.name] = Tool(tuple(ob["fr_tip"]), tuple(ob["fr_axis"]), machining._tool_any(ob), stick, gauge)
            except Exception:  # noqa: BLE001
                pass
    c = gcode.settings(scene)
    parts = [(row, row.obj) for row in c.tools if getattr(row, "obj", None) is not None]
    if c.tool is not None and not any(ob is c.tool for _r, ob in parts):
        parts.append((None, c.tool))
    for row, ob in parts:
        if ob.name in out or ob.name not in scene.objects or ob.type != "MESH":
            continue
        try:
            tip, axis, found = gcode._rest_tip(ob)
            if row is not None:
                spec = tools.spec_of(row)
                out[ob.name] = Tool(tuple(tip), tuple(axis), tcore.cutting_tool(spec), spec.stick_out)
            else:
                out[ob.name] = Tool(tuple(tip), tuple(axis), found)
        except Exception:  # noqa: BLE001
            pass
    return out


def holders(scene) -> set:
    """Names of the parts a tool sits in on purpose: the parts carrying a changer's pockets (a tool stands in its
    pocket). The spindle is found from the motion (the parts that move with the tool in it, see ``Check``)."""
    from . import gcode
    return {p.obj.name for p in gcode.settings(scene).pockets if p.obj is not None}


# ---------------------------------------------------------------------------
# meshes and the narrow phase: ``core/clash_pairs.py`` (task 0474: moved there unchanged, for the helpers)
# ---------------------------------------------------------------------------

Mesh = pairs.Mesh
narrow, separation = pairs.narrow, pairs.separation
_box_of, _near_box, _inside_box = pairs._box_of, pairs._near_box, pairs._inside_box
_piece_inside, _flat_contact, _polish, _surface_of, _arc = (pairs._piece_inside, pairs._flat_contact, pairs._polish,
                                                            pairs._surface_of, pairs._arc)
RAYS, RAYS_MORE, RAY_CONFIRM, RAY_STEP = pairs.RAYS, pairs.RAYS_MORE, pairs.RAY_CONFIRM, pairs.RAY_STEP
FACING, ON_SURFACE, CONTRA_SHARE, CONTRA_MIN = pairs.FACING, pairs.ON_SURFACE, pairs.CONTRA_SHARE, pairs.CONTRA_MIN
SEP_NEED, BAND_MARGIN, SEP_AFTER, SEP_CALL = pairs.SEP_NEED, pairs.BAND_MARGIN, pairs.SEP_AFTER, pairs.SEP_CALL
SEP_PAID, SEP_TRIS, POLISH, QUICK = pairs.SEP_PAID, pairs.SEP_TRIS, pairs.POLISH, pairs.QUICK
TRI_SPACING, MAX_TRI_POINTS = pairs.TRI_SPACING, pairs.MAX_TRI_POINTS
CARRIERS_BIG = 4                         # carriers tried for a turning body: the biggest bodies it meets (task 0092)
CARRIERS_NEAR = 12                       # … and the smallest ones
MODEL_PAIRS = 4000                       # pairs inside one body measured at most (task 0378), the deepest boxes first
MODEL_FINE = 40                          # of those in each other, the deepest measured closely (task 0425)
POOL_MIN = 1500                          # task 0474: parts checked: fewer = this process alone (a helper costs
#                                          ~1-2 s to start)
POOL_NEAR = 16                           # … and parts of the standing model near a moving one: fewer = this process
POOL_WORK = 40_000                       # … and parts kept x moments (stress model: 368 x 251 = 92,000; a lifting
#                                          crane over 25 frames: fewer) – less = this process
HELPER_MESH = 6                          # a helper's memory for the meshes it tests: this many times their numbers
HELPER_REST = 600_000_000                # … plus its own work (bytes; a helper peaked 0.35–0.6 GB above its start on 0465's ship at 25k
#                                          parts); the empty helper (~0.3 GB) is already running
MEMORY_RESERVE = 1_000_000_000           # free memory the helpers leave for the app and the rest of the PC


def _mesh_arrays(me) -> tuple:
    """A mesh's corners (float32, as Blender keeps them) and triangles (int32): (V, 3), (T, 3)."""
    me.calc_loop_triangles()
    v = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", v)
    t = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
    me.loop_triangles.foreach_get("vertices", t)
    return v.reshape(-1, 3), t.reshape(-1, 3)


def _mesh_from(me) -> Mesh:
    return Mesh(*_mesh_arrays(me))


class _Meshes(pairs.MeshStore):
    """``pairs.MeshStore`` read from Blender's meshes (task 0327)."""

    def add(self, name: str, me) -> None:
        if name in self.raw or name in self:
            return
        self.add_arrays(name, *_mesh_arrays(me))


# ---------------------------------------------------------------------------
# reading the animation
# ---------------------------------------------------------------------------

class _Guard:
    """Milling and coolant redraw on every frame change; reading the motion does not need that."""

    def __enter__(self):
        from . import coolant, machining
        machining._STATE["guard"] += 1
        coolant._STATE["guard"] += 1
        return self

    def __exit__(self, *exc):
        from . import coolant, machining
        machining._STATE["guard"] -= 1
        coolant._STATE["guard"] -= 1
        return False


READ_BATCH = 20                          # moments read between two yields (the guard is let go at each yield)


def sample_times(scene) -> list:
    """Every frame of the animation and, between frames, the corners of a G-code program and the keys of a fast closed ring."""
    from . import gcode
    f0, f1 = int(scene.frame_start), int(max(scene.frame_start, scene.frame_end))
    times = {float(f) for f in range(f0, f1 + 1)}
    times |= {round(t, 6) for t in gcode.corners(scene) if f0 < t < f1}
    from . import loops
    times |= {t for t in loops.corners(scene) if f0 < t < f1}          # a fast closed ring (task 0857f)
    return sorted(times)


def _jumps(scene, objs: list) -> dict:
    """{frame (float): bool per part} – the parts the built animation puts somewhere else at once at that frame (a Put
    together whose parts are not out yet, task 0132), and the parts riding on them. The way between that frame and the
    one before is a cut, not a motion: it is not swept (each frame itself is checked as always)."""
    from . import animation
    out = {}
    for f, names in animation.jumps(scene).items():
        mask = np.zeros(len(objs), dtype=bool)
        for i, ob in enumerate(objs):
            p = ob
            while p is not None:
                if p.name in names:
                    mask[i] = True
                    break
                p = p.parent
        if mask.any():
            out[float(f)] = mask
    return out


def _moves(ob) -> bool:
    """Whether an object can move against its parent: keys, drivers or constraints (a joint's motion empty, a
    cylinder's barrel aiming at its rod pin, a model's free move, the vessel's Child Of)."""
    ad = ob.animation_data
    return bool(ob.constraints) or (ad is not None and (ad.action is not None or len(ad.drivers) > 0))


def _movers(objs: list) -> tuple:
    """(names of the objects above the parts that can move, per part the indices of the movers above it (nearest
    first), per mover the index of the next mover above it (-1: none))."""
    names: list = []
    at: dict = {}
    per = []
    for ob in objs:
        chain = []
        o = ob.parent
        while o is not None:
            if _moves(o):
                i = at.get(o.name)
                if i is None:
                    i = at[o.name] = len(names)
                    names.append(o.name)
                chain.append(i)
            o = o.parent
        per.append(chain)
    up = [-1] * len(names)
    for chain in per:
        for a, b in zip(chain, chain[1:]):
            up[a] = b
    return names, per, up


def _set_time(scene, t: float) -> None:
    f = math.floor(t + 1e-9)
    scene.frame_set(int(f), subframe=float(t - f))


# ---------------------------------------------------------------------------
# the check
# ---------------------------------------------------------------------------

class Check(pairs.Pairs):
    """One run of the check. ``steps()`` yields the share done (0 … 1); ``rows`` and ``stats`` at the end.

    Task 0474: the motion is read here (Blender's data, this thread only) and kept as a ``core.Motion``; the parts of
    the biggest body (the standing model) that no other body can reach in the whole animation are left out
    (``_plan``); the pairs are worked out by ``core.clash_pairs.Pairs.loop`` – here, or shared out over helper
    processes (``core/clash_pool.py``) when the model is big. The rows are the same either way."""

    helpers = None                        # helper processes: None = ``clash_pool.default_helpers()``, 0 = none
    near_only = True                      # leave out the parts of the biggest body no other body can reach
    pool_min = POOL_MIN                   # parts checked: fewer = worked out here alone
    pool_near = POOL_NEAR                 # parts of the standing model near a moving one: fewer = here alone
    pool_work = POOL_WORK                 # parts kept x moments: less = here alone
    wait_helpers = False                  # this process works no shard while a helper is still coming up (PC check)

    def __init__(self, scene, depth: float | None = None, near: float | None = None, model: bool | None = None):
        c = settings(scene)
        self.scene = scene
        self.depth = float(c.depth if depth is None else depth)
        self.near = float((c.near_distance if c.use_near else 0.0) if near is None else near)
        self.rows: list = []
        self.stats: dict = {}
        self.model = bool(getattr(c, "model_overlaps", False) if model is None else model)
        self.model_pairs = self.model_tests = 0
        self.model_rows: list = []            # task 0378: overlaps in the model itself (kind MODEL), not in ``rows``
        self.pool = None

    # -- set-up ---------------------------------------------------------------
    def _setup(self):
        from . import machining
        scene = self.scene
        if not is_built(scene):
            raise ClashError("Press Build & play first (top left)")
        # the build this check reads: a Build while it runs (it lets clicks through) makes the result belong to no
        # build, and ``save`` drops it (task 0072, 0068 row 12)
        self.signature = build_signature(scene)
        self.anim = scene.fresing.anim_baked
        self.objs = objects(scene)
        if len(self.objs) < 2:
            raise ClashError("There are not two parts to compare")
        self.tools = tools_of(scene)
        self.wps = workpieces(scene)
        self.holders = holders(scene)
        self.mill = machining.workpiece(scene) if machining.is_active(scene) else None
        if self.mill is not None:
            machining.update_if_needed(scene)
        self.timeline = machining._timeline(scene) if self.mill is not None else None
        self.cutting = self.timeline is not None
        self.mill_name = self.mill.name if self.mill is not None else ""
        self.meshes = _Meshes()
        self.mesh_key = []
        mill_s = machining.settings(scene)
        for ob in self.objs:
            me = ob.data
            if self.mill is not None and ob is self.mill and mill_s.stock_mesh is not None:
                me = mill_s.stock_mesh
            own = ob.get(CLASH_MESH)                    # a stand-in shape for the check (task 0156: the operator's
            if isinstance(own, bpy.types.Mesh) and len(own.vertices):        # body without its arms)
                me = own
            self.meshes.add(me.name, me)
            self.mesh_key.append(me.name)
        self.lo = np.array([self.meshes.lo[k] for k in self.mesh_key]).reshape(-1, 3)
        self.hi = np.array([self.meshes.hi[k] for k in self.mesh_key]).reshape(-1, 3)
        self.names = [ob.name for ob in self.objs]
        self.labels = [label(ob) for ob in self.objs]
        self.times = sample_times(scene)
        self.jumps = _jumps(scene, self.objs)
        self.movers, self.mover_of, self.mover_up = _movers(self.objs)

    def _read(self):
        """Every part's world matrix and visibility at every moment (yields progress 0 … 0.4). The matrices go into a
        ``core.Motion``: a part that never moves is kept once (task 0474)."""
        scene = self.scene
        all_obs = scene.objects
        index = {ob.name: i for i, ob in enumerate(all_obs)}
        sel = np.array([index[n] for n in self.names])
        n_all = len(all_obs)
        buf = np.empty(n_all * 16, dtype=np.float64)
        hb = np.empty(n_all, dtype=bool)
        T = len(self.times)
        self.mats = core.Motion(T, len(sel))
        msel = np.array([index[n] for n in self.movers], dtype=np.int64)
        self.mmats = np.empty((T, len(msel), 4, 4))          # the moving empties above the parts (task 0378)
        self.vis = np.empty((T, len(sel)), dtype=bool)
        # the guard (milling and coolant skip their per-frame work) is held only while frames are read, never across
        # a ``yield``: between two ticks the user may scrub, and milling and coolant must follow (task 0072, 0068
        # row 19d). Before each yield the time goes back to the user's frame (to where the user moved it, if so)
        keep = (scene.frame_current, scene.frame_subframe)
        k = 0
        while k < T:
            now = (scene.frame_current, scene.frame_subframe)
            if k and now != keep:
                keep = now                              # the user moved the time line between two ticks
            with _Guard():
                try:
                    for k in range(k, min(T, k + READ_BATCH)):
                        _set_time(scene, self.times[k])
                        all_obs.foreach_get("matrix_world", buf)
                        all_obs.foreach_get("hide_render", hb)
                        self.mats.add(buf.reshape(n_all, 4, 4)[sel].transpose(0, 2, 1))    # stored by columns
                        self.mmats[k] = buf.reshape(n_all, 4, 4)[msel].transpose(0, 2, 1)
                        self.vis[k] = ~hb[sel]
                    k += 1
                finally:
                    scene.frame_set(keep[0], subframe=keep[1])
            yield 0.4 * k / T

    def _meshes_at(self, p: int, t: float) -> list:
        """The meshes of part p at moment t: one, or the tiles of the milled workpiece as it is cut at t.

        The workpiece is kept in tiles (``core/machining.Workpiece``); a cut changes only the tiles it reaches, the
        others stay the same objects. Each tile is a mesh of its own here, made once and kept with its trees while
        the tile lives (task 0072: making the whole cut workpiece and its trees again at every moment cost ~0.12 s
        per program move). A point inside the workpiece is inside one tile, and that tile's surface is the nearest
        to it, so depths are the same as with the whole mesh (seams included, as before)."""
        if self.timeline is None or self.names[p] != self.mill_name:
            return [self.meshes[self.mesh_key[p]]]
        # between two frames (program corners, the extra moments of fast moves) the workpiece as it is at the frame
        # before (task 0072). It holds at least the material it really has then (a cut only takes material away), so
        # nothing that runs into it can be missed; what it has too much was just cut by the flutes, whose zone may be
        # in it anyway. Working the cut out again at every corner and extra moment cost ~90 % of a milled program's
        # check (0.12 s per program move)
        t = float(math.floor(t + 1e-6))
        if self.wp_at[0] == t:                                  # every pair with the workpiece at this moment
            return self.wp_at[1]
        try:
            tiles = [x for x in self.timeline.at(float(t)) if x.ntri]
        except Exception:  # noqa: BLE001 - fall back to the uncut block
            return [self.meshes[self.mesh_key[p]]]
        self.wp_calls += 1
        cache = self.wp_cache
        out = []
        for x in tiles:
            hit = cache.get(id(x.solid))
            if hit is None or hit[0] is not x.solid:
                v, tri, _src = self.timeline.wp._tile_mesh(x.solid)
                # Manifold's meshes are closed with every face outwards: no face needs turning (task 0067)
                hit = (x.solid, Mesh(np.asarray(v, dtype=np.float64), np.asarray(tri, dtype=np.int64),
                                     oriented=True))
                cache[id(x.solid)] = hit
            out.append(hit[1])
        if len(cache) > 2 * len(tiles) + 16:                    # forget the tiles that were cut since
            alive = {id(x.solid) for x in tiles}
            for k in [k for k in cache if k not in alive]:
                del cache[k]
        self.wp_at = (t, out)
        return out

    # -- between two frames: along the joints (task 0378) -------------------------
    def _carriers(self, groups: np.ndarray) -> np.ndarray:
        """The chain each body moves on between two frames (task 0378). Nodes: the bodies 0 … G-1, then the moving
        empties above the parts (``self.movers``: a joint's motion empty, a cylinder's barrel and rod) G … G+A-1.
        Returns each node's carrier (-1 = the world): for a body, the first mover above its part highest in Blender's
        parent chain; for a mover, the next mover above it. Their motions (from the start) are ``self.dnode``."""
        G = int(groups.max()) + 1 if len(groups) else 0
        A = len(self.movers)
        depth = np.array([len(c) for c in self.mover_of], dtype=np.int64)
        out = np.full(G + A, -1, dtype=np.int64)
        for g in range(G):
            mem = np.flatnonzero(groups == g)
            chain = self.mover_of[int(mem[np.argmax(depth[mem])])]      # the part with the most movers above it
            if chain:
                out[g] = G + chain[0]
        for a in range(A):
            up = self.mover_up[a]
            out[G + a] = -1 if up < 0 else G + up
        return out


    # -- parts that turn in place (task 0092) -----------------------------------
    def _hold_still(self, groups: np.ndarray) -> int:
        """Hold the parts that turn in place at their place at the start of the turn: a body whose motion against its
        carrier (the world, or a body whose box meets its own at the start) is a turn about an axis that stays put
        (``core.spin_stretches``), and of that body the parts whose mesh is round about the axis (``core.round_about``:
        rollers, sheaves, drums, a coil, a shaft, a pin in its bore). Such a part fills the same room at every angle,
        so it is moved with its carrier only (``self.mats`` changed in place): it becomes one body with the carrier and
        is compared with the rest only when the carrier moves. A part that is not round (teeth, a flat, a key, a cam,
        bolt heads on an end plate) keeps its real motion and is checked at every moment. Tools and workpieces always
        keep their real motion. Returns how many parts were held."""
        self.round_memo, self.band_memo, self.unround = {}, {}, []
        T, P = self.mats.shape[:2]
        if T < 2 or not P:
            return 0
        G = int(groups.max()) + 1
        members = [np.flatnonzero(groups == g) for g in range(G)]
        rep = np.array([int(m[0]) for m in members])
        dm = self.mats[:, rep] @ np.linalg.inv(self.mats[0, rep])[None]          # (T, G, 4, 4): each body's motion
        turns = np.max(core.turn_angles(dm), axis=0)                             # (G,)
        keep_real = set(self.tools) | set(self.wps) | ({self.mill.name} if self.mill is not None else set())
        movable = [i for i, n in enumerate(self.names) if n not in keep_real]
        movable = np.array(movable, dtype=np.int64)
        lo0, hi0 = core.world_boxes(self.mats[0], self.lo, self.hi)
        glo = np.array([lo0[m].min(axis=0) for m in members])
        ghi = np.array([hi0[m].max(axis=0) for m in members])
        still = np.all(np.abs(dm - np.eye(4)) <= core.RIGID_TOL, axis=(0, 2, 3))   # (G,): bodies that never move
        margin = 1.0 * core.MM
        held = 0
        for g in np.flatnonzero(turns > core.SPIN_MIN):
            parts = np.intersect1d(members[g], movable)
            if not len(parts):
                continue
            # carriers: the world, and the moving bodies whose box meets this one's at the start: the biggest ones
            # (a vessel at sea moves its whole deck, task 0085) and the smallest (a carriage, a frame on a slide)
            near = [h for h in np.flatnonzero(~still) if h != g
                    and core.boxes_overlap(glo[g], ghi[g], glo[h], ghi[h], margin)]
            big = sorted(near, key=lambda h: -len(members[h]))[:CARRIERS_BIG]
            near.sort(key=lambda h: float(np.prod(np.maximum(ghi[h] - glo[h], 1e-6))))
            cands = [None] + big + [h for h in near if h not in big][:CARRIERS_NEAR]
            best, best_n = None, (0, 0)
            for h in cands:
                e = dm[:, g] if h is None else np.linalg.inv(dm[:, h]) @ dm[:, g]
                if float(np.max(core.turn_angles(e))) <= core.SPIN_MIN:
                    continue                                    # moves along with this carrier without turning
                st = core.spin_stretches(e, glo[g], ghi[g])
                n = (sum(b - a for a, b, _c, _u in st), -len(st))     # most moments, in the fewest stretches
                if n[0] and n > best_n:
                    best, best_n = (h, e, st), n
                    if n == (T, -1):
                        break                                   # a turn in place all the time: none better
            if best is None:
                continue
            h, e, st = best
            carry = np.broadcast_to(np.eye(4), (T, 4, 4)) if h is None else dm[:, h]
            for p in parts:
                done = False
                for a, b, c, u in st:
                    x = e[a] @ self.mats[0, p]                  # the part's place in the carrier's start frame
                    if not self._round(p, x, c, u):
                        # not round: kept turning; pairs with parts that stay out of the room its features sweep
                        # are checked once for the stretch (``_still_pairs``)
                        self.unround.append((int(p), a, b, None if h is None else int(members[h][0]), x, c, u))
                        continue
                    self.mats[a:b, p] = carry[a:b] @ x
                    done = True
                held += int(done)
        return held

    def _round(self, p: int, x: np.ndarray, c: np.ndarray, u: np.ndarray) -> bool:
        """Whether part p, placed by ``x``, is round about the line (c, u) (world). Kept per mesh and axis."""
        sc = np.linalg.norm(x[:3, :3], axis=0)
        if np.max(np.abs(sc - 1.0)) > 1e-4:
            return False                                         # scaled: the tolerances would not hold
        lc, lu = self._local_axis(x, c, u)
        mk = self.mesh_key[p]
        key = (mk, tuple(np.round(lc, 5)), tuple(np.round(lu, 5)))
        hit = self.round_memo.get(key)
        if hit is None:
            m = self.meshes[mk]
            hit = core.round_about(m.v, m.t, lc, lu, self._nearest(m))
            self.round_memo[key] = hit
        return hit

    def _mounted(self, groups) -> set:
        """Pairs that touch on purpose: a tool and the spindle it sits in (the parts that move with a tool that is
        in the spindle at the start), a tool and a part carrying a changer's pockets."""
        from . import gcode, machining
        idx = {n: i for i, n in enumerate(self.names)}
        tools = {idx[n] for n in self.tools if n in idx}
        # the head: the assembly the spindle's own tool (or a milling bit) sits in, in the CAD tree
        spindle = [ob for _it, ob in machining.bits(self.scene)] + [gcode.settings(self.scene).tool]
        heads = {build.parent_assembly(ob).name for ob in spindle
                 if ob is not None and build.parent_assembly(ob) is not None}
        head = set()
        if heads:
            for i, ob in enumerate(self.objs):
                p = build.logical_parent(ob)
                while p is not None:
                    if p.name in heads:
                        head.add(i)
                        break
                    p = build.logical_parent(p)
        del groups
        head -= tools
        hold = {idx[n] for n in self.holders if n in idx}
        out = set()
        for t in tools:
            for o in head | hold:
                if o != t:
                    out.add((min(t, o), max(t, o)))
        return out

    # -- only what can touch, and the shards (task 0474) ---------------------------
    def _patched(self) -> bool:
        """Whether this check's loop is not the one ``core.clash_pairs`` runs (a test changed a method, or a class made
        from this one did): then it runs here alone, as changed."""
        cls = type(self)
        return any(getattr(cls, n) is not _AS_WRITTEN[n] for n in pairs.Pairs.LOOP)

    def _wants_pool(self) -> bool:
        return (self.helpers is None or self.helpers > 0) and not self.cutting and not self._patched() \
            and len(self.names) >= self.pool_min and (self.helpers or clash_pool.default_helpers()) > 0

    def _plan(self, groups: np.ndarray) -> dict:
        """Which parts the loop needs. The biggest body (most parts) is the *base* (the standing model; with a vessel
        at sea, the moving ship). Its parts are never compared with each other, only with other bodies' parts, and only
        when their boxes meet at a moment (or over the step between two moments). A base part whose box over the whole
        animation meets no other body's box over the whole animation (grown by the same margin) can never be such a
        pair: it is left out. Exact: every box the loop makes lies inside these. Returns {"keep": the parts' numbers
        (in order), "base": the base body, "other": the parts of other bodies, "near": the base parts kept}."""
        P = len(self.names)
        everything = np.arange(P)
        sizes = np.bincount(groups) if P else np.zeros(1, dtype=np.int64)
        base = int(np.argmax(sizes))
        other = np.flatnonzero(groups != base)
        near = np.flatnonzero(groups == base)
        if not self.near_only or not len(other) or not len(near):
            if not len(other):
                near = near[:0]                         # nothing moves against the base: no pair at all
            return {"keep": np.union1d(other, near) if self.near_only else everything, "base": base,
                    "other": other, "near": near}
        margin = max(self.near, 1e-6)
        ulo, uhi = self._union_boxes(other)
        # the other bodies' boxes over the whole animation
        g_other = groups[other]
        gs = np.unique(g_other)
        blo = np.array([ulo[g_other == g].min(axis=0) for g in gs])
        bhi = np.array([uhi[g_other == g].max(axis=0) for g in gs])
        nlo, nhi = self._union_boxes(near)
        hit = np.zeros(len(near), dtype=bool)
        step = max(1, 2_000_000 // max(1, len(gs)))
        for a in range(0, len(near), step):
            e = min(len(near), a + step)
            ok = np.all((nlo[a:e, None, :] <= bhi[None] + margin) & (blo[None] <= nhi[a:e, None, :] + margin), axis=2)
            hit[a:e] = ok.any(axis=1)
        near = near[hit]
        return {"keep": np.union1d(other, near), "base": base, "other": other, "near": near}

    def _union_boxes(self, idx: np.ndarray, budget: int = 64_000) -> tuple:
        """Parts ``idx``: their boxes in the world over every moment (lo, hi), from the boxes the loop makes."""
        lo = np.empty((len(idx), 3))
        hi = np.empty((len(idx), 3))
        if not len(idx):
            return lo, hi
        kind = self.mats.kind[idx]
        still = np.flatnonzero(kind == 0)
        if len(still):
            lo[still], hi[still] = core.world_boxes(self.mats[0, idx[still]], self.lo[idx[still]], self.hi[idx[still]])
        moving = np.flatnonzero(kind != 0)
        chunk = max(1, budget // max(1, self.mats.T))     # parts x moments at a time (a long G-code program: few)
        for a in range(0, len(moving), chunk):
            sel = moving[a:a + chunk]
            p = idx[sel]
            m = self.mats[:, p]                                                 # (T, n, 4, 4)
            l_, h_ = core.world_boxes(m.reshape(-1, 4, 4), np.tile(self.lo[p], (len(m), 1)),
                                      np.tile(self.hi[p], (len(m), 1)))
            lo[sel] = l_.reshape(len(m), len(p), 3).min(axis=0)
            hi[sel] = h_.reshape(len(m), len(p), 3).max(axis=0)
        return lo, hi

    _LOCAL = ("mats", "vis", "lo", "hi", "mesh_key", "names", "labels", "orig", "groups", "members", "skip",
              "windows", "jumps")

    def _turning(self, keep: np.ndarray, was: dict | None = None) -> list:
        """``self.unround`` (``_hold_still``) for ``_still_pairs`` over the parts ``keep``: each turning part by its
        number among them (left out when it is not kept: it meets nothing kept), its carrier's places over the stretch
        and at the start instead of the carrier's number (which may not be kept)."""
        mats = self.mats if was is None else was["mats"]
        here = np.full(len(self.names if was is None else was["names"]), -1, dtype=np.int64)
        here[keep] = np.arange(len(keep))
        out = []
        for p, a, b, rep, x, c, u in self.unround:
            if here[p] < 0:
                continue
            carry, rep0 = (None, None) if rep is None else (mats[a:b, rep], mats[0, rep])
            out.append((int(here[p]), a, b, carry, rep0, x, c, u))
        return out

    def _narrow_to(self, keep: np.ndarray) -> dict | None:
        """Make this check's arrays those of parts ``keep`` only (their order kept, so p < q is the same pair); returns
        what was there (``_widen``), None when ``keep`` is every part."""
        P = len(self.names)
        if len(keep) == P:
            return None
        was = {k: getattr(self, k) for k in self._LOCAL}
        here = np.full(P, -1, dtype=np.int64)
        here[keep] = np.arange(len(keep))
        self.mats = self.mats.take(keep)
        self.vis = self.vis[:, keep]
        self.lo, self.hi = self.lo[keep], self.hi[keep]
        self.mesh_key = [self.mesh_key[i] for i in keep]
        self.names = [self.names[i] for i in keep]
        self.labels = [self.labels[i] for i in keep]
        self.orig, self.groups = self.orig[keep], self.groups[keep]
        self.members = [here[m][here[m] >= 0] for m in self.members]
        self.skip = {(int(here[p]), int(here[q])) for p, q in self.skip if here[p] >= 0 and here[q] >= 0}
        self.windows = {(int(here[p]), int(here[q])): w for (p, q), w in self.windows.items()
                        if here[p] >= 0 and here[q] >= 0}
        self.jumps = {t: m[keep] for t, m in self.jumps.items()}
        return was

    def _widen(self, was: dict | None) -> None:
        if was is not None:
            for k, v in was.items():
                setattr(self, k, v)

    def _shared(self, plan: dict) -> dict:
        """What every shard needs, by the numbers of the parts kept (sent once to each helper)."""
        keep = plan["keep"]
        here = np.full(len(self.names), -1, dtype=np.int64)
        here[keep] = np.arange(len(keep))
        return {"parts": {"idx": keep, "lo": self.lo[keep], "hi": self.hi[keep],
                          "mesh_key": [self.mesh_key[i] for i in keep], "names": [self.names[i] for i in keep],
                          "labels": [self.labels[i] for i in keep], "orig": self.orig[keep],
                          "groups": self.groups[keep], "vis": self.vis[:, keep], "mats": self.mats.take(keep)},
                "mesh_arrays": {k: self.meshes.first[k] for k in sorted({self.mesh_key[i] for i in keep})},
                "times": list(self.times), "g_lo0": self.g_lo0, "g_hi0": self.g_hi0, "dmat": self.dmat,
                "dmover": self.dmover, "carrier": self.carrier, "depth": self.depth, "near": self.near,
                "tools": {n: pairs.ToolZones(t.cut, t.follow, t.mount) for n, t in self.tools.items()},
                "wps": set(self.wps),
                "skip": {(int(here[p]), int(here[q])) for p, q in self.skip if here[p] >= 0 and here[q] >= 0},
                "jumps": {t: m[keep] for t, m in self.jumps.items()}, "turning": self._turning(keep), "meshes": None}

    def _run_here(self, plan: dict):
        """The loop in this process over the parts kept (yields progress 0.4 … 1)."""
        was = self._narrow_to(plan["keep"])
        try:
            self.turning = self._turning(plan["keep"], was)
            self.still_pairs = self._still_pairs()
            self._loop_state()
            T = len(self.times)
            for k in self.loop():
                if k % 5 == 0:
                    yield 0.4 + 0.6 * k / T
            rows = self.pair_rows()
            stats = self.loop_stats()
            between = set(self.between_keys)
            if was is not None:                        # what the loop kept per pair, by the whole check's numbers
                keep = plan["keep"]
                for name in ("base", "hits", "near_hits"):
                    setattr(self, name, {(int(keep[p]), int(keep[q])): v for (p, q), v in getattr(self, name).items()})
        finally:
            self._widen(was)
        return [{"rows": rows, "stats": stats, "between": between}]

    def _run_pool(self, plan: dict):
        """The loop shared out over the helpers (and this process): yields progress 0.4 … 1, returns each job's result."""
        pool = self.pool
        shared = self._shared(plan)
        # memory: each helper makes the meshes of the pairs it tests (with the pairs shared out evenly, nearly all
        # the meshes kept) – only as many helpers as the free memory holds, a reserve left for the app
        mesh = sum(v.nbytes + t.nbytes for v, t in shared["mesh_arrays"].values())
        each = HELPER_MESH * mesh + shared["parts"]["mats"].nbytes + shared["dmat"].nbytes + HELPER_REST
        free = clash_pool.free_memory()
        fits = pool.n if free is None else int(max(0, free - MEMORY_RESERVE) // max(1, each))
        self.memory_note = {"helper_mb": round(each / 1e6), "free_mb": None if free is None else round(free / 1e6),
                            "fits": fits}
        if fits < pool.n:
            pool.limit(fits)
        n = pool.n + 1                                  # a share for each helper and one for this process
        jobs = [{"shard": j, "n_shards": n} for j in range(n)]
        pool.share("plan", shared)
        local = {"plan": dict(shared, meshes=self.meshes)}     # this process's own meshes (made ones are reused)
        results = yield from pool.run("clash_pairs.run_job", jobs, local, lambda f: 0.4 + 0.6 * f)
        return results

    def steps(self):
        t_start = time.perf_counter()
        self._setup()
        try:
            yield 0.01
            t0 = time.perf_counter()
            yield from self._read()
            t_read = time.perf_counter() - t0
            T, P = self.mats.shape[:2]
            reach = self.mats.reach() if P else 0.0
            groups = core.rigid_groups_of(self.mats, reach=reach)
            # parts that turn in place: held still on their carrier (task 0092); parts of one body as read are never
            # compared, even when one of them is held still and the other is not
            self.orig = groups
            t0 = time.perf_counter()
            self.held = self._hold_still(groups)
            if self.held:
                groups = core.rigid_groups_of(self.mats, reach=reach)
            self.k_now, self.k_between = 0, False
            self.windows, self.still_pairs = {}, 0          # (worked out with the pairs: ``_run_here``, the shards)
            t_held = time.perf_counter() - t0
            G = int(groups.max()) + 1 if P else 0
            self.members = [np.flatnonzero(groups == g) for g in range(G)]
            self.skip = self._mounted(groups)
            self.groups = groups
            self.carrier = self._carriers(groups)
            self.dmover = (self.mmats @ np.linalg.inv(self.mmats[0])[None] if self.mmats.shape[1]
                           else np.zeros((T, 0, 4, 4)))
            # each group's box at the start (world) and its motion D(t) (from its first part)
            rep = [int(m[0]) for m in self.members]
            w_lo, w_hi = [], []
            for g in range(G):
                l_, h_ = core.world_boxes(self.mats[0, self.members[g]], self.lo[self.members[g]],
                                          self.hi[self.members[g]])
                w_lo.append(l_.min(axis=0))
                w_hi.append(h_.max(axis=0))
            self.g_lo0, self.g_hi0 = np.array(w_lo).reshape(-1, 3), np.array(w_hi).reshape(-1, 3)
            m0inv = np.linalg.inv(self.mats[0, rep]) if G else np.zeros((0, 4, 4))
            self.dmat = np.einsum("tpij,pjk->tpik", self.mats[:, rep], m0inv) if G else np.zeros((T, 0, 4, 4))
            t0 = time.perf_counter()
            plan = self._plan(groups)
            t_plan = time.perf_counter() - t0
            t1 = time.perf_counter()
            # helpers only for a check worth them (a helper costs ~1 s to start; a lifting plan's crane of 2,000
            # parts checked over a few frames is done sooner alone)
            pooled = self._wants_pool() and len(plan["near"]) >= self.pool_near and \
                len(plan["keep"]) * T >= self.pool_work
            if pooled:
                from .. import winexe
                exe = bpy.app.binary_path
                self.pool = clash_pool.Pool(self.helpers, blender=exe if exe and winexe.is_blender_program(exe)
                                            else None, master_waits=self.wait_helpers)
                self.pool.start()                          # (they come up while the plan is packed for them)
                pooled = self.pool.n > 0
            if pooled:
                results = yield from self._run_pool(plan)
            else:
                if self.pool is not None:
                    self.pool.close()
                results = yield from self._run_here(plan)
            helpers_used = self.pool.stats["helpers"] if pooled else 0
            pool_stats = dict(self.pool.stats) if pooled else {}
            rows = [r for res in results for r in res["rows"]]
            ls: dict = {}
            between: set = set()
            for res in results:
                for k_, v in res["stats"].items():
                    ls[k_] = ls.get(k_, 0) + v
                between |= res["between"]
            rows += self._program_rows()
            # the overlaps in the model itself: all parts again
            self.memo, self.tile_memo, self.wp_at, self.wp_cache = {}, {}, (None, None), {}
            t0 = time.perf_counter()
            self.model_rows = core.sort_rows(self._model_rows(groups))
            t_model = time.perf_counter() - t0
            for fn in ROW_HOOKS:
                try:
                    rows += list(fn(self) or ())
                except Exception as exc:            # noqa: BLE001 - never break the check over another module's rows
                    print("Fresing Render: clash rows hook failed:", exc)
            self.rows = core.sort_rows(rows)
            self.stats = {"seconds": time.perf_counter() - t_start, "read_s": t_read,
                          "check_s": time.perf_counter() - t1, "moments": T, "between": len(between), "parts": P,
                          "bodies": G, "pairs": ls.get("pairs", 0), "narrow": ls.get("narrow", 0),
                          "pruned": ls.get("pruned", 0), "workpiece": ls.get("workpiece", 0), "held": self.held,
                          "held_s": t_held, "apart": ls.get("apart", 0), "still_pairs": ls.get("still_pairs", 0),
                          "pair_windows": ls.get("pair_windows", 0), "period_windows": ls.get("period_windows", 0),
                          "far": ls.get("far", 0), "round_tests": len(self.round_memo),
                          "model_pairs": self.model_pairs, "model_tests": self.model_tests, "model_s": t_model,
                          "kept": len(plan["keep"]), "left_out": P - len(plan["keep"]), "plan_s": t_plan,
                          "helpers": helpers_used, "jobs": len(results), "pool": pool_stats,
                          "job_s": [round(r.get("seconds", 0.0), 1) for r in results],
                          "memory": getattr(self, "memory_note", {}),
                          "job_info": [{k: r.get(k) for k in ("peak_mb", "made", "made_tris", "memo", "rels", "rss")}
                                       for r in results],
                          "motion_mb": self.mats.nbytes / 1e6, "hoses": getattr(self, "stats_hoses", {})}
        finally:
            if self.pool is not None:
                self.pool.close()
                self.pool = None
        yield 1.0

    def _model_rows(self, groups: np.ndarray) -> list:
        """Task 0378 (0229): parts that stand still against each other are one body and never compared by the motion
        check. Here they are, once, at the animation's first moment: a pair deeper in each other than the clash depth
        is one row "in the model itself" (kind MODEL, ``self.model_rows``). Always: a part held still on its carrier
        (it turns in place: a roller drawn 5 mm into the deck, a post through a roller – they rub as it turns).
        With ``self.model`` ("Overlaps in the model itself" ticked) also the parts of one body as read (a frame and
        what is welded or bolted to it: CAD and the app's own makers often draw members a little into each other).
        Touching faces are not deeper than the clash depth; fasteners are left out (a bolt or screw in a hole drawn
        at its core diameter, a stud in a tapped hole); tools and workpieces too (their own rules). At most
        ``MODEL_PAIRS`` pairs are measured, the deepest boxes first; meshes made only for this pass are let go when
        their last pair is done (task 0327's memory)."""
        from . import sequence
        if not len(groups):
            return []
        keep_real = set(self.tools) | set(self.wps) | ({self.mill.name} if self.mill is not None else set())
        shown = self.vis.any(axis=0)
        ok = np.array([bool(shown[i]) and self.names[i] not in keep_real and not sequence.is_fastener(ob)
                       for i, ob in enumerate(self.objs)], dtype=bool)
        lo, hi = core.world_boxes(self.mats[0], self.lo, self.hi)
        found = []
        for mem in self.members:
            mem = mem[ok[mem]]
            if len(mem) < 2:
                continue
            if not self.model and len(np.unique(self.orig[mem])) < 2:
                continue                                    # nothing held still in this body
            bp = core.box_pairs(lo[mem], hi[mem], lo[mem], hi[mem], -self.depth)
            bp = bp[bp[:, 0] < bp[:, 1]]
            if not self.model:
                bp = bp[self.orig[mem[bp[:, 0]]] != self.orig[mem[bp[:, 1]]]]
            if not len(bp):
                continue
            P, Q = mem[bp[:, 0]], mem[bp[:, 1]]
            ov = np.min(np.minimum(hi[P], hi[Q]) - np.maximum(lo[P], lo[Q]), axis=1)   # how deep the boxes meet
            found += [(-float(o), int(p), int(q)) for o, p, q in zip(ov, P, Q) if (int(p), int(q)) not in self.skip]
        found.sort()
        found = found[:MODEL_PAIRS]
        self.model_pairs = len(found)
        uses: dict = {}
        for _o, p, q in found:
            for x in (self.mesh_key[p], self.mesh_key[q]):
                uses[x] = uses.get(x, 0) + 1
        had = set(self.meshes.keys())
        t = self.times[0]

        def release(p, q):
            for x in (self.mesh_key[p], self.mesh_key[q]):
                uses[x] -= 1
                if not uses[x] and x not in had:
                    self.meshes.drop(x)
        hits = []
        for _o, p, q in found:
            mp, mq = self.mats[0, p], self.mats[0, q]
            rel = np.linalg.inv(mp) @ mq
            d = 0.0
            if not self._big(p, q) or self._separation(p, q, rel, self.depth) <= 0.0:
                self.model_tests += 1
                nr, self.near = self.near, 0.0
                try:
                    d, _g = self._narrow(p, q, t, rel, (), (), enough=self.depth)
                    if d > self.depth:              # in each other: the whole (coarse) look for how deep
                        d = max(d, self._narrow(p, q, t, rel, (), ())[0])
                finally:
                    self.near = nr
            if d > self.depth:
                hits.append((d, p, q, rel))
            release(p, q)
        # task 0425: the closer look (``fine``, ~75 ms a pair on the stress model: 29 of the 36 s of 394 rows) only for
        # the deepest ``MODEL_FINE`` – the rest keep the coarse depth, which is never deeper than the truth. Their
        # meshes are made again from the kept numbers and let go after
        hits.sort(key=lambda h: (-h[0], h[1], h[2]))
        out = []
        for k, (d, p, q, rel) in enumerate(hits):
            if k < MODEL_FINE:
                nr, self.near = self.near, 0.0
                try:
                    d = max(d, self._narrow(p, q, t, rel, (), (), fine=True)[0])
                finally:
                    self.near = nr
                for x in (self.mesh_key[p], self.mesh_key[q]):
                    if x not in had:
                        self.meshes.drop(x)
            f = int(math.floor(t + 1e-6))
            r = core.Row("MODEL", self.labels[p], self.labels[q], f, f, t, d, [core.Hit(t, d, 0.0)])
            r.names = (self.names[p], self.names[q])
            out.append(r)
        return out

    def _program_rows(self) -> list:
        """Task 0096: a tool put in without a G43 for it whose tip runs below the program (the Build's check line). Its
        cutting part may go through the workpiece, so the parts alone show nothing: one row per such stretch, as deep as
        the tool is longer, between the tool and the workpiece."""
        from . import gcode
        out = []
        copies = gcode.copies(self.scene)
        wp = next((self.scene.objects.get(n) for n in sorted(self.wps) if self.scene.objects.get(n) is not None), None)
        for f0, f1, depth, n in gcode.g43_rows(self.scene):
            tool = copies.get(n)
            if tool is None:                        # the tool that was in the spindle at the start: its own part
                row = gcode.tool_entry(self.scene, n)
                tool = row.obj if row is not None else None
            if tool is None or tool.name not in self.scene.objects:
                continue
            other = wp if wp is not None else tool
            r = core.Row("CLASH", f"{label(tool)} (no G43 H{n})", label(other) if wp is not None else "the program",
                         int(math.floor(f0 + 1e-6)), int(math.ceil(f1 - 1e-6)), f0, depth,
                         [core.Hit(f0, depth, depth)])
            r.names = (tool.name, other.name)
            out.append(r)
        return out


_AS_WRITTEN = {n: getattr(Check, n) for n in pairs.Pairs.LOOP}      # (``Check._patched``; ``_meshes_at`` is milling's,
#                                                                      never pooled)


def check(scene, store: bool = True, **kw) -> Check:
    """Run the whole check at once (scripts, tests, the PC check). Stores the result unless ``store`` is False."""
    run = Check(scene, **kw)
    for _p in run.steps():
        pass
    if store:
        run.stored = save(scene, run)
    return run


# ---------------------------------------------------------------------------
# the result in the project
# ---------------------------------------------------------------------------

def clear_markers(scene) -> int:
    gone = [m for m in scene.timeline_markers if m.name.startswith(MARK)]
    for m in gone:
        scene.timeline_markers.remove(m)
    return len(gone)


STALE_RUN = "The animation was built again while the clash check ran: its result was dropped. Check again"


def save(scene, run: Check) -> bool:
    """Keep the result with the project. False (nothing stored) when the animation was built again since the check
    started: its rows belong to the earlier build, or to a mix of both (task 0072)."""
    sig = getattr(run, "signature", None)
    if sig is not None and (not is_built(scene) or build_signature(scene) != sig):
        return False
    c = settings(scene)
    c.rows.clear()
    clash_rows = [r for r in run.rows if r.kind == "CLASH"]
    model_rows = list(getattr(run, "model_rows", []))
    listed = [(r, 1) for r in run.rows[:core.MAX_ROWS]] + core.grouped_model_rows(model_rows, core.MAX_ROWS)
    for r, n_pairs in listed:
        it = c.rows.add()
        it.kind = r.kind
        it.pairs = n_pairs                 # task 0425: a group of model rows – its size on its first row, 0 on the rest
        it.part_a, it.part_b = r.names
        it.label_a, it.label_b = r.a, r.b
        it.frame_from, it.frame_to = r.frame_from, r.frame_to
        it.deep = r.t_deep
        it.depth = r.depth
    c.clashes = len(clash_rows)
    c.in_model = len(model_rows)
    c.near_misses = len(run.rows) - len(clash_rows)
    c.anim = scene.fresing.anim_baked
    c.signature = build_signature(scene)
    c.seconds = float(run.stats.get("seconds", 0.0))
    c.moments = int(run.stats.get("moments", 0)) + int(run.stats.get("between", 0))
    c.checked = True
    runtime(scene)["watch"] = _cheap_key(scene)
    c["_quiet"] = True
    try:
        c.rows_index = -1
    finally:
        del c["_quiet"]
    clear_markers(scene)
    seen = set()
    for r in clash_rows:
        f = max(int(scene.frame_start), r.frame_from)
        key = (f, r.a, r.b)
        if key in seen:
            continue
        seen.add(key)
        scene.timeline_markers.new(f"{MARK}{r.a} × {r.b}", frame=f)
    hide_red()
    return True


def clear(scene) -> None:
    """Forget the result: rows, markers, red parts."""
    c = settings(scene)
    c.rows.clear()
    c.checked = False
    c.clashes = c.near_misses = c.in_model = 0
    c.signature = ""
    clear_markers(scene)
    hide_red()


def drop_if_stale(scene) -> bool:
    """Clear a result that belongs to an earlier build. True when cleared."""
    c = settings(scene)
    if not c.checked:
        return False
    if is_built(scene) and c.signature == build_signature(scene):
        return False
    clear(scene)
    return True


# ---------------------------------------------------------------------------
# showing a row: frame, selection, red, framing
# ---------------------------------------------------------------------------

def show_row(context, scene, index: int) -> str:
    """Go to the row's deepest moment, select both parts, show them red, frame them in the 3D views. Returns a
    message ('' when fine)."""
    c = settings(scene)
    if not 0 <= index < len(c.rows):
        return ""
    r = c.rows[index]
    _set_time(scene, r.deep)
    obs = [bpy.data.objects.get(n) for n in (r.part_a, r.part_b)]
    obs = [ob for ob in obs if ob is not None and ob.name in scene.objects]
    if len(obs) < 2:
        return "One of the two parts is gone: check again"
    vl = context.view_layer if context is not None and context.view_layer else scene.view_layers[0]
    for ob in list(vl.objects.selected):
        try:
            ob.select_set(False, view_layer=vl)
        except RuntimeError:
            pass
    for ob in obs:
        try:
            ob.select_set(True, view_layer=vl)
        except RuntimeError:
            pass
    from . import handlers
    handlers.ignore_next(obs[0])             # just these two parts, not their subassembly
    vl.objects.active = obs[0]
    show_red(scene, [ob.name for ob in obs])
    _frame_selected(context)
    return ""


def _frame_selected(context) -> None:
    if context is None or getattr(context, "window_manager", None) is None:
        return
    for win in context.window_manager.windows:
        for area in win.screen.areas:
            if area.type != "VIEW_3D":
                continue
            region = next((r for r in area.regions if r.type == "WINDOW"), None)
            if region is None:
                continue
            try:
                with context.temp_override(window=win, area=area, region=region):
                    bpy.ops.view3d.view_selected(use_all_regions=False)
            except Exception:  # noqa: BLE001 - framing is a help, never a reason to fail
                pass


def red_names(scene=None) -> list:
    return list(_DRAW.get("names") or [])


def show_red(scene, names: list) -> None:
    """Draw these parts red on top of the 3D view (an overlay: their materials stay as they are)."""
    _DRAW["names"] = list(names)
    _DRAW["batches"] = {}
    if _DRAW["handle"] is None:
        try:
            _DRAW["handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_VIEW")
        except Exception:  # noqa: BLE001
            _DRAW["handle"] = None
    _redraw()


def hide_red() -> None:
    _DRAW["names"] = []
    _DRAW["batches"] = {}
    if _DRAW["handle"] is not None:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_DRAW["handle"], "WINDOW")
        except Exception:  # noqa: BLE001
            pass
        _DRAW["handle"] = None
    _redraw()


def _redraw() -> None:
    wm = getattr(bpy.context, "window_manager", None)
    if wm is None:
        return
    for win in wm.windows:
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()


def _batch(ob):
    import gpu
    from gpu_extras.batch import batch_for_shader
    me = ob.data
    key = (ob.name, me.name, len(me.vertices))
    hit = _DRAW["batches"].get(key)
    if hit is None:
        m = _mesh_from(me)
        shader = gpu.shader.from_builtin("UNIFORM_COLOR")
        hit = (shader, batch_for_shader(shader, "TRIS", {"pos": m.v.astype(np.float32)},
                                        indices=m.t.astype(np.int32)))
        _DRAW["batches"][key] = hit
    return hit


def _draw() -> None:
    names = _DRAW.get("names")
    if not names:
        return
    try:
        import gpu
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("NONE")          # seen through other parts: the clash is often inside
        for n in names:
            ob = bpy.data.objects.get(n)
            if ob is None or ob.type != "MESH" or ob.hide_get():
                continue
            shader, batch = _batch(ob)
            gpu.matrix.push()
            gpu.matrix.multiply_matrix(ob.matrix_world)
            shader.uniform_float("color", RED)
            batch.draw(shader)
            gpu.matrix.pop()
        gpu.state.blend_set("NONE")
        gpu.state.depth_test_set("NONE")
    except Exception:  # noqa: BLE001 - drawing must never break the view
        pass


# ---------------------------------------------------------------------------
# handlers: a new Build clears the result
# ---------------------------------------------------------------------------

def _stale_timer():
    try:
        for sc in bpy.data.scenes:
            if hasattr(sc, "fresing") and sc.fresing.clash.checked:
                runtime(sc).pop("sig_key", None)
                if drop_if_stale(sc):
                    _redraw()
    except Exception:  # noqa: BLE001
        pass
    return None


def _check_later():
    if not bpy.app.timers.is_registered(_stale_timer):
        bpy.app.timers.register(_stale_timer, first_interval=0.3)


def after_build(scene) -> None:
    """A joint's action can keep its id while its keys change. The render check and a check still
    running need the new signature immediately, even when there are no saved rows. Leave the rows
    and markers for the timer: a repeat of the same motion keeps its result."""
    runtime(scene).pop("sig_key", None)
    if settings(scene).checked:
        _check_later()


@persistent
def _on_undo(*_args):
    """Undo and redo can also restore different keys in the same actions. Touch only Python data."""
    for rt in _RUNTIME.values():
        rt.pop("sig_key", None)
        rt.pop("watch", None)


@persistent
def _on_depsgraph(scene, depsgraph=None):
    """A change of actions, frame range or shapes outside Build also needs a check. Never write data here."""
    if depsgraph is None or scene is None or not hasattr(scene, "fresing"):
        return
    try:
        if not scene.fresing.clash.checked:
            return
        rt = runtime(scene)
        key = _cheap_key(scene)
        if rt.get("watch") == key:
            return
        rt["watch"] = key
        _check_later()
    except Exception:  # noqa: BLE001
        pass


@persistent
def _on_load(_dummy=None):
    _RUNTIME.clear()
    hide_red()
    try:
        for sc in bpy.data.scenes:
            if hasattr(sc, "fresing") and sc.fresing.clash.checked:
                runtime(sc)["watch"] = _cheap_key(sc)
    except Exception:  # noqa: BLE001
        pass


_HANDLERS = (("depsgraph_update_post", _on_depsgraph), ("load_post", _on_load),
             ("undo_post", _on_undo), ("redo_post", _on_undo))


def register():
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)


def unregister():
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
    if bpy.app.timers.is_registered(_stale_timer):
        bpy.app.timers.unregister(_stale_timer)
    hide_red()
    _RUNTIME.clear()
