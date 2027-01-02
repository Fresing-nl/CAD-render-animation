"""Water that moves round things, in the scene (task 0862b). The water itself: ``core/moving_water.py`` (its twin on the
graphics card: ``moving_water_gpu.py``); where it lies and what is left out: ``core/moving_water_plan.py``.

**What is saved:** the user's choices only – ``scene.fresing.moving_water``: the parts that move the water, Fineness,
Downstream, Foam – and one short text, ``laid`` = where the windows lay and which processor worked (so a render works out
the same picture as the view). The drawn meshes are emptied before a save (``save_pre``) and written again after it.

**What is drawn:** per water ("river 1") one mesh, "FR moving water river 1" (tag ``TAG``), over a hole in the app's own
water mesh (``maker_water.HOLES``: the hole is cut every time that mesh is written), and one object with the drops.

**A film** (``core.moving_water.Film``) per window: the water at every frame of the scene's range, worked out by a timer in
bites of ``BITE`` s and played and jumped freely. What moves is read once per change (``flex.read_places``: at Build, else in
the timer when it is quick, else at a button – it steps through the frames), and a changed movement throws away only what
comes after it. **By hand**: a part moved without a key makes the water follow live, until it is calm.

``plan`` = everything looked at again (parts, movement, water, windows); it changes only what changed, so it is called
after every event (an undo, a river edited, a part renamed). **A background Blender** (the queue): ``prepare``, then the
frame handler works every frame out to the end.

Order of a picture when a part also digs (0861): parts, ground, water. Whoever moves the ground adds ``fn(scene, patch) ->
None or an object with ground(frame) and cloud(frame)`` to ``BEDS`` (``frame`` None = now, by hand).

Nothing here removes a datablock in a live update, and what it has to make is told to ``live_made`` (CLAUDE.md 8)."""

from __future__ import annotations

import hashlib
import json
import math
import threading
import time
import traceback

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import moving_water as MW
from ..core import moving_water_hulls as CH
from ..core import moving_water_look as CL
from ..core import moving_water_plan as P
from ..core import water as W
from ..core.words import plural
from . import build, live_made, logic, maker_terrain, maker_water, wading
from . import moving_water_hulls as MH
from . import moving_water_out as Out

NAME = "FR moving water"
TAG = "fr_moving_water"          # on each drawn mesh: its water's id; on the drops: "spray"; on the wet band: "wet"
LOOK_FROM = "fr_moving_from"     # on a moving water's material: the river's material it was made from
LOOK = 3                         # raise when the look changes: it is made again
F = np.float32

KEEP_MB = 400.0                  # all films together
BITE = 0.03                      # s the timer works at a time
PLAY = 0.045                     # s a frame change may work before it leaves the picture as it was
READ_BY_ITSELF = 2.0             # s: a movement that is read faster than this is read without asking
CALM = 3.0                       # s without a move: the water by hand is done
MOST_READ = 300                  # parts below one tick that are looked at (the largest)
MOST_THINGS = 40                 # parts in one window (the largest)
SMALLEST = 0.02                  # m: thinner parts move no water
REACH = 3.0                      # m round the water that is drawn in a window
CELLS = {"AUTO": 0.0, "CM10": 0.10, "CM5": 0.05, "CM2": 0.025}
DOWNSTREAM = {"AUTO": 0.0, "M5": 5.0, "M10": 10.0, "M20": 20.0}

SOFTWARE_TOO = False             # tests: a card the processor plays (a PC without one) counts as a card; it is slower
BEDS: list = []                  # see the module's text
STATS = {"plans": 0, "reads": 0, "writes": 0, "laid": 0}
TIMES: dict = {}
_RT: dict = {}                   # scene name -> Runtime
_THINGS: dict = {}               # what a shape is made of -> its Thing
_BUSY = [0]


class Area:
    """One window: the patch, its film, the parts in it."""

    def __init__(self, win, body, patch):
        self.win, self.body, self.patch = win, body, patch
        self.film = None
        self.things: list = []        # numbers of ``Runtime.parts``
        self.reach = None             # the last frame up to which everything was worked out
        self.bed = None               # who gives the ground (``BEDS``), None: it lies still
        self.pic = None               # what is drawn
        self.at = None                # its frame (None: by hand)
        self.live = False
        self.wets: list = []          # per thing: what is kept for its wet band (``core.moving_water_look.Wet``), or None
        self.soil = self.mud = None   # how much soil lies loose per cell; how dark it is per corner used for drawing
        self._mesh = self._shore = None
        self.pasted = None            # the patch ``pic`` was made by, for a window that goes along

    @property
    def rect(self):
        return self.patch.rect

    @property
    def shore(self):
        if self._shore is None:
            self._shore = CL.shore(CH.base(self.patch))
        return self._shore[CH.corners(self.patch)] if hasattr(self.patch, "whole") else self._shore

    @property
    def live(self):
        return self._live

    @live.setter
    def live(self, on):
        self._live = on
        if not on and hasattr(self.patch, "hold_time"):
            self.patch.hold_time(None)                  # (the film's own time again: task 0874)

    def grid(self):
        """(corners' numbers used, their x and y, quads): only where the water can come."""
        if self._mesh is None:
            p = CH.base(self.patch)                         # (a hull's window goes along: drawn is her whole way)
            nx, ny, r = p.nx, p.ny, int(REACH / p.dx)
            c = np.cumsum(np.cumsum(np.pad((p.h0 > 0).astype(np.int32), ((1, 0), (1, 0))), 0), 1)
            j0, j1 = np.maximum(np.arange(ny) - r, 0), np.minimum(np.arange(ny) + r + 1, ny)
            i0, i1 = np.maximum(np.arange(nx) - r, 0), np.minimum(np.arange(nx) + r + 1, nx)
            near = (c[np.ix_(j1, i1)] - c[np.ix_(j0, i1)] - c[np.ix_(j1, i0)] + c[np.ix_(j0, i0)]) > 0
            k = np.arange((ny + 1) * (nx + 1)).reshape(ny + 1, nx + 1)
            q = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1)[near]
            used = np.unique(q)
            to = np.full(k.size, -1, np.int64)
            to[used] = np.arange(len(used))
            xy, q = np.stack([p.x0 + (used % (nx + 1)) * p.dx, p.y0 + (used // (nx + 1)) * p.dx], 1), to[q]
            if p.pieces:                                # (a fall draws its own water: task 0850a)
                xy, q = MW.beside(p.pieces, xy, q)
                if len(q):
                    left, inv = np.unique(q, return_inverse=True)
                    used, xy, q = used[left], xy[left], inv.reshape(-1, 4)
                else:
                    used, xy, q = used[:0], xy[:0], q[:0]
            self._mesh = (used, xy, q.astype(np.int32))
        return self._mesh


class Part:
    """A mesh object that moves the water: its shape, its own box, its place at every frame."""

    def __init__(self, ob, thing, lo, hi):
        self.ob, self.thing, self.lo, self.hi = ob, thing, lo, hi
        self.path = None              # (frames, 4, 4), not a number = not there; or (1, 4, 4) = stands still
        self.rel = None               # a hull: her own frame in this object's (``moving_water_hulls.Whole.rel``)
        self.jet = None               # a propeller: (its number, its place in the hull's frame)
        self.outside = None           # hull in the sea: share drawn by the mapped wake at each picture
        self.size = None              # a hull: ``core.moving_water_plan.Size``
        self.key = ob.session_uid
        self.line = None

    @property
    def moving(self):
        if self.path is None or len(self.path) < 2:
            return False
        m = self.path[np.isfinite(self.path[:, 0, 0])]
        return len(m) > 1 and np.any(np.ptp(m, axis=0) > 1e-5)

    @property
    def coat(self):
        # A plain test mesh without a shader still needs the old visible band.
        return self.moving and (len(self.ob.material_slots) or len(self.ob.modifiers))

    def seat(self, M):
        """The shape's place when the object stands at ``M`` ((4, 4) or (frames, 4, 4))."""
        return M if self.rel is None else M @ self.rel

    @property
    def name(self):
        return self.thing.name if self.rel is not None else shown_name(self.ob)

    def at(self, k):
        if self.path is None or not len(self.path):
            return None
        m = self.path[min(max(k, 0), len(self.path) - 1)]
        return None if not np.isfinite(m[0, 0]) else m


class Runtime:
    def __init__(self):
        self.runoff = None
        self.areas: list = []
        self.parts: list = []
        self.first = 1
        self.sig = None               # what the movement was read from
        self.paths: dict = {}         # the places read then: a part's ``session_uid`` -> (frames, 4, 4)
        self.last = 1                 # the last frame of the range the film was made for
        self.look = None              # what the plan was made from (``_look``): a check compares it now and then
        self.check, self.check_ms = None, 0.0      # when to compare it next, and what that took
        self.out: set = set()         # parts a hidden collection hides
        self.shapes: dict = {}        # ``session_uid`` -> (what the shape was made from, points, triangles)
        self.tracks: dict = {}        # a track's first link's ``session_uid`` -> all its links
        self.hulls: dict = {}         # a hull's first part's ``session_uid`` -> its ``moving_water_hulls.Whole``
        self.whole_of: dict = {}      # a ticked object's name -> the ``Whole`` it stands for
        self.aboard: dict = {}        # a ticked object's name -> the vessel it only stands on
        self.quiet: dict = {}         # a hull the sea does not move round: her first part's name -> why, in words
        self.varies: set = set()      # parts whose shape is another one at another frame
        self.here = 0                 # ticked objects in the scene
        self.stale = False            # the movement changed and is not read yet (it would take long)
        self.dirty, self.due = True, 0.0
        self.mode = "film"            # "live" = moved by hand now, "held" = moved by hand without a key, calm
        self.now = None               # the parts' places as last seen
        self.calm_at = 0.0
        self.paused = False
        self.why: dict = {}           # object name -> why it moves no water
        self.left: list = []          # what is left out, in words
        self.failed = ""
        self.drawn: dict = {}         # water id -> (its Body, the rects drawn, what the mesh was made from)
        self.skip: set = set()        # (hull, water) pairs left to the sea's own wake
        self.spray_n = -1
        self.wet_of = None            # what the wet band's mesh was made from
        self.loops: dict = {}         # water -> [the mesh's corners -> points, no mud in it?]
        self.ms = 0.0                 # one frame's reading (ms), measured
        self.card = None


def runtime(scene) -> Runtime:
    rt = _RT.get(scene.name)
    if rt is None:
        rt = _RT[scene.name] = Runtime()
    return rt


def settings(scene):
    return scene.fresing.moving_water


def _on(scene) -> bool:
    return scene is not None and hasattr(scene, "fresing") and len(scene.fresing.moving_water.parts) > 0


# ---------------------------------------------------------------------------------------------------- the ticks

def nodes(scene) -> list:
    """The ticked objects that are in the scene."""
    out, have = [], None
    for it in settings(scene).parts:
        ob = it.part
        try:
            if ob is None or ob in out:
                continue
            if have is None:                            # (asked once by name: ``scene.objects.get`` walks the scene)
                have = set(scene.objects.keys())
            if ob.name in have and ob.library is None:
                out.append(ob)
        except ReferenceError:
            continue
    return out


def count(scene) -> int:
    """How many ticked objects there are (the panel asks: counted by the last look)."""
    rt = _RT.get(scene.name)
    return rt.here if rt is not None and rt.look is not None and not rt.dirty else len(nodes(scene))


def _above(ob):
    seen = 0
    while ob is not None and seen < 200:
        yield ob
        ob = build.logical_parent(ob) if ob.get(build.PROP_KIND) else ob.parent
        seen += 1


def ticked(scene, ob):
    """The ticked object ``ob`` belongs to (itself, or a sub-assembly above it), or None."""
    if ob is None or not _on(scene):
        return None
    have = {it.part.name for it in settings(scene).parts if it.part is not None}
    up = list(_above(ob))
    got = next((x for x in up if x.name in have), None)
    if got is None and (lead := Out.vehicle(scene, ob)) is not None:
        got = next((o for o in Out.members(scene, lead) if o.name in have), None)
    rt = _RT.get(scene.name)
    if got is None and rt is not None and rt.whole_of:       # another part of a vessel that is ticked as one hull
        names = {x.name for x in up}
        top = next((n for n, w in rt.whole_of.items() if n in have and names & w.tops), None)
        got = scene.objects.get(top) if top is not None else None
    return got


def entry(scene, ob):
    """The tick (``FRMovingWaterPart``) that ``ob`` moves the water by, or None."""
    top = ticked(scene, ob)
    return next((it for it in settings(scene).parts if it.part == top), None) if top is not None else None


def may(ob) -> bool:
    """Can this object be ticked at all: a part, a sub-assembly, a prop, any mesh – no water, ground, camera."""
    if ob is None or ob.get(TAG) is not None or maker_water.is_water(ob):
        return False
    if ob.name.startswith("FR ") and not ob.get(build.PROP_KIND):
        return False
    return ob.type in {"MESH", "CURVE"} or bool(ob.get(build.PROP_KIND)) or bool(len(ob.children))


def shown_name(ob) -> str:
    return str(ob.get(build.PROP_NAME) or ob.name)


def add(scene, obs) -> list:
    """Ticks ``obs`` (those whose sub-assembly is ticked already are left); returns the ones that were added. For what stands on or in
    something that floats, that is ticked: the hull moves the water, not a box in her hold."""
    got = []
    for ob in obs:
        ob = MH.carrier(scene, ob) if may(ob) else ob
        lead = Out.vehicle(scene, ob) if may(ob) else None
        ob = lead or ob
        if may(ob) and ob not in got and ticked(scene, ob) is None and not any(MH.same(scene, ob, x) for x in got):
            it = settings(scene).parts.add()
            it.part = ob
            if lead is None and MH.floats(scene, ob):                    # (chosen once, at the tick: the user sees it and may change it)
                it.body = "HULL"
            got.append(ob)
    for ob in got:                                  # a part whose sub-assembly was ticked with it needs no tick
        below = next((x for x in list(_above(ob))[1:] if x in got), None)
        if below is not None:
            _drop(scene, {ob.name})
    if got:
        soon(scene)
    return [ob for ob in got if ticked(scene, ob) is not None]


def add_copies(scene, src, copies) -> None:
    """``copies`` ({name in ``src``: its copy in ``scene``}) move the water as what they were made from, and count as the same."""
    was = [(copies[it.part.name], it.body) for it in settings(src).parts if it.part is not None and it.part.name in copies]
    for ob in add(scene, [ob for ob, _body in was]):
        body = next((b for o, b in was if o == ob), None)       # (None: what carries it was ticked in its place)
        if body is not None:
            next(it for it in settings(scene).parts if it.part == ob).body = body


def _drop(scene, names) -> None:
    """Entries called ``names`` taken off, and with them those whose object is gone from the scene."""
    ps, here = settings(scene).parts, {o.name for o in nodes(scene)}
    for i in reversed(range(len(ps))):
        if ps[i].part is None or ps[i].part.name in names or ps[i].part.name not in here:
            ps.remove(i)


def remove(scene, obs) -> None:
    """Takes the tick off ``obs``, or off the sub-assembly it was given to."""
    names = {x.name for x in (ticked(scene, ob) for ob in obs) if x is not None}
    _drop(scene, names)
    if scene.name in _RT and not _on(scene):
        Out.clear(_RT[scene.name])
    soon(scene)


def carry_over(scene, ob_old, ob_new) -> None:
    """A model update: the new object moves the water where the old one did."""
    if ob_old is ob_new:
        return
    for it in settings(scene).parts:
        if it.part == ob_old:
            it.part = ob_new
            soon(scene)


def names_in(scene, names) -> list:
    """Of the ticked objects, the ones called ``names`` (Remove, a copy)."""
    return [it.part for it in settings(scene).parts if it.part is not None and it.part.name in names]


# ---------------------------------------------------------------------------------------------------- what they are

def meshes_of(scene, node, below=None) -> list:
    """The mesh objects that are ``node``: its parts, or what hangs under a prop – no decals, nothing taken out."""
    from . import decals, tree_maps
    below = below or tree_maps.Maps()                   # (``ob.children`` walks the whole file at every call)
    if node.get(build.PROP_KIND):
        obs = [node] + list(logic.cached_tree(scene).descendants(node))
    else:
        obs, todo = [], [node]
        while todo:
            o = todo.pop()
            obs.append(o)
            todo += below.children(o)
    return [o for o in obs if o.type in {"MESH", "CURVE"} and o.data is not None and not o.get(build.PROP_EXCLUDED)
            and o.get(decals.PROP_KEY) is None and o.get(TAG) is None]


def _shape(ob, dg):
    """(points, triangles) as drawn, in the object's own coordinates: with its modifiers when it is shown."""
    from . import vehicles
    solid = vehicles.solid(ob)
    if solid:
        points, faces, offset = [], [], 0
        for part, m in solid:
            v, t = _raw(part.data)
            points.append(v @ m[:3, :3].T + m[:3, 3])
            faces.append(t + offset)
            offset += len(v)
        return np.concatenate(points).astype(F), np.concatenate(faces)
    ev = me = None
    if ob.type == "CURVE" or (any(m.show_viewport for m in ob.modifiers) and not ob.hide_viewport):
        try:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
        except RuntimeError:
            ev = me = None
    if me is None and ob.type == "CURVE":
        return _raw(None)
    if me is None:
        me = ob.data
    try:
        V = np.empty(len(me.vertices) * 3, F)
        me.vertices.foreach_get("co", V)
        T = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", T)
        return V.reshape(-1, 3), T.reshape(-1, 3)
    finally:
        if ev is not None:
            ev.to_mesh_clear()


def _wheels(scene) -> dict:
    """{part id: (radius, the axle in the vehicle's frame, the vehicle)} of the vehicles on their wheels (0847)."""
    out = {}
    from . import vehicle_rig as VR
    for rig in VR.rigs(scene):
        if rig.top is None:
            continue
        for ax in VR.spec(rig).get("axles", ()):
            for side in ("L", "R", "M"):
                w = (ax.get("sides", ax).get(side) or {}).get("wheel")
                for uid in (w or {}).get("parts", ()):
                    out[uid] = (float(w.get("r", 0.0)), w.get("axis"), rig)
    return out


def _wheel(ob, wheels) -> tuple:
    """(radius, the axle in the part's own coordinates) of a wheel, else (0, None)."""
    got = wheels.get(str(ob.get(build.PROP_UID, "") or ""))
    if got is None or not got[1]:
        return 0.0, None
    from . import vehicle_rig as VR
    from .auto_joints import _cad_world
    memo: dict = {}
    try:
        Fr = np.array(_cad_world(got[2].top, memo), float) @ np.array(VR.frame(got[2]), float)
        a = np.linalg.inv(np.array(_cad_world(ob, memo), float)[:3, :3]) @ Fr[:3, :3] @ np.asarray(got[1], float)
    except (np.linalg.LinAlgError, KeyError, ReferenceError, ValueError):
        return got[0], None
    n = float(np.linalg.norm(a))
    return got[0], tuple(np.round(a / n, 5)) if n > 0 else None


def _turning(scene, ob, V, T) -> tuple:
    """The same for a round part that turns on a joint about a lying axis through its middle (a wheel, a paddle)."""
    from ..core import paths
    from . import joints
    j = next((j for j in (joints.joint_of_object(scene, x) for x in _above(ob)) if j is not None), None)
    if j is None or j.kind != "ROTATE" or j.frame is None:
        return 0.0, None
    o, d = joints.axis_world(j)
    if abs(d.z) > 0.5:
        return 0.0, None
    M = ob.matrix_world
    scale = abs(M.determinant()) ** (1 / 3)
    if scale <= 0:
        return 0.0, None
    Mi = M.inverted()
    c, a = np.array(Mi @ o, float), np.array((Mi.to_3x3() @ d).normalized(), float)
    X = V[np.unique(T)].astype(float) - c
    along = X @ a
    far = np.linalg.norm(X - along[:, None] * a, axis=1)
    r = float(far.max())
    mid = (X.max(0) + X.min(0)) / 2
    if np.linalg.norm(mid - (mid @ a) * a) > 0.05 * r or float(np.ptp(along)) > 1.5 * r or len(T) > 200_000 \
            or not paths.is_round(V, c, a, T):
        return 0.0, None
    return r * scale, tuple(np.round(a, 5))


def _meshes(scene, rt) -> list:
    """Every mesh object below a tick."""
    from . import tree_maps
    below = tree_maps.Maps()
    seen, obs = set(), []
    tops = nodes(scene)
    rt.whole_of, rt.aboard = MH.find(scene, rt, tops, _made_from)
    wholes = list({id(w): w for w in rt.whole_of.values()}.values())
    rt.hulls = {w.parts[0].session_uid: w for w in wholes}
    rt.here = len(tops) - len(rt.whole_of) + len(wholes)
    for w in wholes:
        obs.append(w.parts[0])
        seen |= {o.name for o in w.parts}
    for node in tops:
        if node.name in rt.whole_of:
            continue
        lead = Out.vehicle(scene, node)
        roots = Out.members(scene, lead) if lead else [node]
        got = [o for top in roots for o in meshes_of(scene, top, below) if o.name not in seen]
        if len(got) > MOST_READ:
            from . import tracks
            wheels = _wheels(scene) if lead else {}
            rolling = [o for o in got if o.get(tracks.TAG) or o.get(build.PROP_UID) in wheels]
            keep = set(rolling)
            body = sorted((o for o in got if o not in keep), key=lambda o: (-max(o.dimensions), o.name))
            got = rolling + body[:max(0, MOST_READ-len(rolling))]
            rt.left.append(f"'{shown_name(node)}': its wheels, tracks and largest parts are looked at")
        seen |= {o.name for o in got}
        obs += got
    return _tracks_whole(scene, rt, obs)


def _in_water(rt, parts):
    """Keep every rolling contact, even among many larger chassis parts."""
    if len(parts) <= MOST_THINGS:
        return parts
    rolling = {k for k in parts if rt.parts[k].thing.wheel or rt.parts[k].key in rt.tracks}
    body = sorted((k for k in parts if k not in rolling), key=lambda k: -np.prod(rt.parts[k].hi-rt.parts[k].lo))
    return sorted([*rolling, *body[:max(0, MOST_THINGS-len(rolling))]])


def _tracks_whole(scene, rt, obs) -> list:
    """A track moves the water as one body, not link by link (task 0874): its first link stands for it (``_track_shape``), its
    other links and its wheels are inside."""
    from . import tracks
    rt.tracks = {}
    names, gone = {o.name for o in obs}, set()
    for it in tracks.items(scene) if any(o.get(tracks.TAG) for o in obs) else ():
        links = [o for o in tracks.parts_of(scene, it) if o.name in names]
        if len(links) < 3:
            continue
        rt.tracks[links[0].session_uid] = links
        gone |= {o.name for o in links[1:]} | {o.name for o in tracks.wheel_parts(scene, it)}
    return [o for o in obs if o.name not in gone] if gone else obs


def _track_shape(links, dg) -> tuple:
    """(points, triangles) of the hull round a track's links, in the first one's coordinates. From the links as they were
    drawn, never as they stand now: they run round the loop, and a hull that depended on the frame shown when it was made
    gave another water after a jump (up to 0.3 mm)."""
    import bmesh
    from . import tracks
    one = len({o.parent for o in links}) == 1 and not any(len(o.constraints) for o in links)

    def place(o):
        return np.array(o.matrix_parent_inverse @ o.matrix_basis if one else o.evaluated_get(dg).matrix_world, float)
    home = np.linalg.inv(place(links[0]))
    X = []
    for o in links:
        if any(m.show_viewport and m.name != tracks.MOD for m in o.modifiers):
            V, T = _shape(o, dg)
        else:
            o.data.calc_loop_triangles()
            V, T = _raw(o.data)
        M = home @ place(o)
        V = V[np.unique(T)] if len(T) else V
        lo, hi = V.min(0), V.max(0)
        V = V[((V - lo < 1e-3) | (hi - V < 1e-3)).any(1)]                      # (what can lie on the hull of all)
        X.append(V @ M[:3, :3].T + M[:3, 3])
    bm = bmesh.new()
    try:
        for p in np.unique(np.concatenate(X).round(3), axis=0):
            bm.verts.new(p)
        bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.verts.index_update()
        return (np.array([v.co for v in bm.verts], np.float32).reshape(-1, 3),
                np.array([[v.index for v in f.verts] for f in bm.faces], np.int32).reshape(-1, 3))
    finally:
        bm.free()


def _raw(me) -> tuple:
    if not hasattr(me, "vertices"):
        return np.empty((0, 3), F), np.empty((0, 3), np.int32)
    V, T = np.empty(len(me.vertices) * 3, F), np.empty(len(me.loop_triangles) * 3, np.int32)
    me.vertices.foreach_get("co", V)
    me.loop_triangles.foreach_get("vertices", T)
    return V.reshape(-1, 3), T.reshape(-1, 3)


def _made_from(ob) -> str:
    """Changes when the part's shape is edited: its own mesh and its modifiers' settings, whatever frame is shown."""
    h = hashlib.blake2b(digest_size=16)
    me = ob.data
    if ob.type == "CURVE":
        h.update(repr((me.bevel_depth, me.bevel_resolution, me.resolution_u)).encode())
        for spline in me.splines:
            for pt in (*spline.points, *spline.bezier_points):
                h.update(repr((tuple(pt.co), pt.radius)).encode())
        return h.hexdigest()
    V = np.empty(len(me.vertices) * 3, F)
    me.vertices.foreach_get("co", V)
    h.update(V.tobytes() + f"{len(me.polygons)}:{len(me.loops)}:{ob.hide_viewport}".encode())
    if len(ob.modifiers):
        keyed = _animated(ob)
        for m in ob.modifiers:
            _hash_rna(h, m, {}, {p for p, _i in keyed}, f'modifiers["{m.name}"].')
            if m.type == "NODES" and m.node_group is not None:
                for it in m.node_group.interface.items_tree:
                    try:
                        v = getattr(m.properties.inputs, it.identifier).value
                    except AttributeError:
                        continue
                    h.update(f"{it.identifier}{_plain(v, {})}".encode())
    keys = getattr(me, "shape_keys", None)
    if keys is not None and keys.animation_data is None:
        h.update(repr([round(k.value, 6) for k in keys.key_blocks]).encode())
    return h.hexdigest()


def _changes_shape(ob) -> bool:
    """May this part have another shape at another frame: a modifier or a shape key with keys, nodes, another object?"""
    keys = getattr(ob.data, "shape_keys", None)
    if keys is not None and keys.animation_data is not None:
        return True
    if not any(m.show_viewport for m in ob.modifiers):
        return False
    if any(p.startswith("modifiers[") for p, _i in _animated(ob)):
        return True
    for m in ob.modifiers:
        if m.type == "NODES":
            return True
        for p in m.bl_rna.properties:
            if p.type == "POINTER" and isinstance(getattr(m, p.identifier, None), bpy.types.Object):
                return True
    return False


def _shapes(scene, rt, obs, made, sig: str, may_step: bool) -> None:
    """``rt.shapes`` for these parts. One whose shape may change in the film is looked at on the first, the middle and the last
    picture and keeps its largest: so a render started at another picture takes the same."""
    dg = bpy.context.evaluated_depsgraph_get() if bpy.context.scene == scene else None
    have, todo = {}, []
    for ob in obs:
        hull = rt.hulls.get(ob.session_uid)
        if hull is not None:
            got, key = rt.shapes.get(ob.session_uid), (made[ob.session_uid], "hull")
            have[ob.session_uid] = got if got is not None and got[0] == key else (key, *MH.shape(hull, dg))
            continue
        whole = rt.tracks.get(ob.session_uid)
        if whole is not None and dg is not None:
            key = (made[ob.session_uid], ("track", len(whole)))
            got = rt.shapes.get(ob.session_uid)
            have[ob.session_uid] = got if got is not None and got[0] == key else (key, *_track_shape(whole, dg))
            continue
        from . import vehicles
        varies = dg is not None and not ob.modifiers.get(vehicles.GROUP) and _changes_shape(ob)
        key = (made[ob.session_uid], sig if varies else "")
        got = rt.shapes.get(ob.session_uid)
        if got is not None and got[0] == key:
            have[ob.session_uid] = got
        elif varies and may_step:
            todo.append((ob, key))
        elif varies and got is not None:
            have[ob.session_uid] = got                  # (the movement is not read yet: the shape it had)
        else:
            have[ob.session_uid] = ((key[0], None) if varies else key, *(_shape(ob, dg) if dg is not None else _raw(ob.data)))
    if todo:
        at = (scene.frame_current, scene.frame_subframe)
        first, last = int(scene.frame_start), max(int(scene.frame_start), int(scene.frame_end))
        best: dict = {}
        _BUSY[0] += 1
        try:
            for f in sorted({first, (first + last) // 2, last}):
                scene.frame_set(f)
                dg = bpy.context.evaluated_depsgraph_get()
                for ob, key in todo:
                    V, T = _shape(ob, dg)
                    size = float(np.prod(np.ptp(V[np.unique(T)], axis=0) + 1e-3)) if len(T) else 0.0
                    old = best.get(ob.session_uid)
                    if old is None or size > old[0] * (1 + 1e-6):
                        best[ob.session_uid] = (size, (key, V.copy(), T.copy()), old is not None or None)
                    elif abs(size - old[0]) > 1e-6 * old[0]:
                        best[ob.session_uid] = (*old[:2], True)
        finally:
            scene.frame_set(at[0], subframe=at[1])
            _BUSY[0] -= 1
        have.update({k: b[1] for k, b in best.items()})
        rt.varies = {k for k, b in best.items() if b[2]} | (rt.varies & set(have))
    rt.shapes = have


def _gather(scene, rt, obs) -> list:
    """The parts with their shapes (kept by what they are, so four equal wheels are one)."""
    wheels = _wheels(scene)
    out, used, extra = [], {}, []
    for ob in obs:
        _key, V, T = rt.shapes[ob.session_uid]
        hull = rt.hulls.get(ob.session_uid)
        if hull is not None and len(T):
            key = "hull" + hull.mark
            th = used[key] = _THINGS.get(key) or MH.thing(hull, V, T)
            if not len(th.tri):
                rt.why[ob.name] = f"'{hull.name}' has no surface: nothing to move the water"
                continue
            X = th.P[np.unique(th.tri)]
            p = Part(ob, th, X.min(0).astype(float), X.max(0).astype(float))
            p.rel, p.size = hull.rel, P.Size(th.length, th.beam)
            out.append(p)
            for push, i, spot in MH.pushes(scene, hull):
                q = Part(ob, push, np.zeros(3), np.zeros(3))
                q.rel, q.jet, q.key = hull.rel, (i, spot), (ob.session_uid, i)
                extra.append(q)
            continue
        if not len(T):
            rt.why[ob.name] = f"'{shown_name(ob)}' has no surface: nothing to move the water"
            continue
        r, axle = _wheel(ob, wheels)
        if not r:
            r, axle = _turning(scene, ob, V, T)
        h = hashlib.blake2b(V.tobytes(), digest_size=16)
        h.update(T.tobytes() + repr((round(r, 5), axle)).encode())
        key = h.hexdigest()
        th = _THINGS.get(key) or used.get(key)
        if th is None:
            th = MW.Thing(V, T, shown_name(ob), wheel=r, axle=axle)
        used[key] = th
        X = V[np.unique(T)]
        ok = np.isfinite(X).all(1)
        if not ok.any():
            continue
        out.append(Part(ob, th, X[ok].min(0).astype(float), X[ok].max(0).astype(float)))
        if ob.session_uid in rt.varies:
            rt.left.append(f"'{shown_name(ob)}' changes its shape in the film: the water takes its largest")
    _THINGS.clear()
    _THINGS.update(used)
    return out + extra                                  # (the propellers last: they lay no window of their own)


def _too_thin(p) -> bool:
    """Judged at its largest size in the film (a part that grows is not judged by the picture shown)."""
    if p.size is not None or p.jet is not None:
        return False
    P_ = p.path[np.isfinite(p.path[:, 0, 0])]
    scale = np.linalg.norm(P_[:, :3, :3], axis=1).max(0) if len(P_) else np.abs(np.array(p.ob.matrix_world.to_scale()))
    sizes = np.sort((p.hi - p.lo) * scale)
    if not p.thing.wheel and (sizes[2] > 3*sizes[1] or p.ob.type == "CURVE" or len(p.thing.P) <= 1024):
        p.line = Out.line_axis(p.thing, scale)
    return sizes[1] < SMALLEST and p.line is None


# ---------------------------------------------------------------------------------------------------- where they are

def _hidden(ob) -> bool:
    from . import fade
    return bool(ob.hide_render) or (float(ob.get(fade.FADE, 0.0) or 0.0) > 0.5 and not ob.get(fade.XRAY, 0.0))


def _hidden_with(scene, obs) -> set:
    """Of these objects, the ones no render shows because every collection they are in is hidden or left out."""
    off, on = [], []

    def walk(lc, shown):
        shown = shown and not lc.exclude and not lc.collection.hide_render
        (on if shown else off).append(lc.collection)
        for c in lc.children:
            walk(c, shown)
    for vl in scene.view_layers:
        if vl.use:
            walk(vl.layer_collection, True)
    if not off:
        return set()
    names = {o.name for o in obs}
    gone = names & {n for c in off for n in c.objects.keys()}
    return gone - {n for c in on for n in c.objects.keys()} if gone else gone


def now_of(rt, scene) -> list | None:
    """Every part's place now (None: hidden or faded away). None altogether: a part is gone – look again."""
    out = []
    try:
        for p in rt.parts:
            M = None if _hidden(p.ob) or p.ob.name in rt.out else p.seat(np.array(logic.world(p.ob), np.float64))
            if p.jet is not None and M is not None:
                M = MH.push_place(M, p.jet[1], MH.jets(scene, p.jet[0])[0])
            out.append(M)
    except ReferenceError:
        return None
    return out


def _same(a, b) -> bool:
    if a is None or b is None:
        return a is b
    return len(a) == len(b) and all(
        (x is None and y is None) or (x is not None and y is not None and
                                      np.abs(x - y).max() <= 2e-5 + 4e-7 * float(np.abs(x[:3, 3]).max()))
        for x, y in zip(a, b))


def _movers(objs) -> list:
    """The objects of the parts' chains that can move them by themselves: keys, drivers, constraints."""
    from . import flex
    names = flex.depends_on(objs)
    return [o for o in (bpy.data.objects.get(n) for n in sorted(names)) if o is not None]


def _moves(chain) -> bool:
    for o in chain:
        ad = o.animation_data
        if ad is not None and (ad.action is not None or len(ad.drivers) or len(ad.nla_tracks)):
            return True
        if len(o.constraints):
            return True
    return False


def _curves(ob) -> list:
    """The F-curves that move an object: its action's, and those of the strips on its NLA tracks."""
    from . import machining as M
    out = list(M._fcurves(ob))
    ad = ob.animation_data
    for tr in ad.nla_tracks if ad is not None else ():
        for st in tr.strips:
            for la in st.action.layers if st.action is not None else ():
                for x in la.strips:
                    for bag in x.channelbags:
                        out += list(bag.fcurves)
    return out


def _animated(ob) -> set:
    """{(data path, index)} that keys, strips or drivers write: their value now is only the frame shown."""
    ad = ob.animation_data
    if ad is None:
        return set()
    return {(fc.data_path, fc.array_index) for fc in [*_curves(ob), *ad.drivers]}


def _plain(v, num: dict) -> str:
    if isinstance(v, bpy.types.ID):
        return f"#{num.get(v.name, v.session_uid)}"
    if isinstance(v, float):
        return repr(round(v, 6))
    if isinstance(v, (bool, int, str)) or v is None:
        return repr(v)
    try:
        return repr([_plain(x, num) for x in v])
    except TypeError:
        return ""


NO_CHOICE = {"rna_type", "name", "show_expanded", "is_active", "active", "is_override_data", "show_in_editmode", "select"}


def _hash_rna(h, thing, num: dict, animated=(), base: str = "", deep: int = 1) -> None:
    """Every setting of a constraint, a modifier, a strip – but what is animated and what Blender works out itself."""
    for p in thing.bl_rna.properties:
        k = p.identifier
        if k in NO_CHOICE or base + k in animated:
            continue
        if p.type == "COLLECTION":
            for x in (getattr(thing, k) if deep and k == "targets" else ()):
                _hash_rna(h, x, num, deep=0)
        elif p.type == "POINTER":
            v = getattr(thing, k)
            if v is None or isinstance(v, bpy.types.ID):
                h.update(f"{k}{_plain(v, num)}".encode())
        elif not p.is_readonly:
            h.update(f"{k}{_plain(getattr(thing, k), num)}".encode())


PLACE = ("location", "rotation_euler", "rotation_quaternion", "rotation_axis_angle", "scale", "delta_location",
         "delta_rotation_euler", "delta_rotation_quaternion", "delta_scale")


def _signature(scene, rt, obs, chain, moving: bool, made: dict) -> str:
    """Changes when the movement or a shape may have changed, never by the frame shown alone; names do not count (a part
    renamed is the same part)."""
    from . import fade, machining as M
    h = hashlib.blake2b(digest_size=16)
    h.update(f"{scene.frame_start}:{scene.frame_end}:{moving}".encode())
    for ob in obs:
        h.update(f"{made[ob.session_uid]}{ob.name in rt.out}".encode())
    if not moving:
        for ob in obs:
            h.update(M._mat_bytes(logic.world(ob)) + str(_hidden(ob)).encode())
        return h.hexdigest()
    order = sorted(chain, key=lambda o: (o.session_uid))
    num = {o.name: i for i, o in enumerate(order)}
    for o in order:
        h.update(f"o{num.get(o.parent.name, -1) if o.parent else -1}".encode())
        h.update(M._mat_bytes(o.matrix_parent_inverse))
        animated = _animated(o)
        for fc in _curves(o):
            M._hash_fcurve(h, fc)
            h.update(f"{fc.mute}{fc.extrapolation}".encode())
            for m in fc.modifiers:
                _hash_rna(h, m, num)
        ad = o.animation_data
        for tr in ad.nla_tracks if ad is not None else ():
            h.update(f"n{tr.mute}{tr.is_solo}".encode())
            for st in tr.strips:
                _hash_rna(h, st, num)
        for fc in (ad.drivers if ad is not None else ()):
            dr = fc.driver
            h.update(f"{fc.data_path}[{fc.array_index}]{dr.type}{dr.expression}{fc.mute}".encode())
            M._hash_fcurve(h, fc)
            for v in dr.variables:
                h.update(v.type.encode())
                for tg in v.targets:
                    h.update(repr((num.get(getattr(tg.id, "name", ""), -2), tg.data_path, tg.transform_type)).encode())
                    if isinstance(tg.id, bpy.types.Object) and tg.data_path.startswith("[") \
                            and not any(p == tg.data_path for p, _i in _animated(tg.id)):
                        try:
                            h.update(_plain(tg.id.path_resolve(tg.data_path), num).encode())
                        except (ValueError, KeyError):
                            pass
        for c in o.constraints:
            _hash_rna(h, c, num, {p for p, _i in animated}, f'constraints["{c.name}"].')
            h.update(c.type.encode())
        h.update(o.rotation_mode.encode())
        for k in PLACE:                                 # (what has keys or a driver is only the frame shown)
            h.update(repr([round(v, 6) for i, v in enumerate(getattr(o, k)) if (k, i) not in animated]).encode())
        if "fr_value" in o and not any(p == '["fr_value"]' for p, _i in animated):
            h.update(f"v{round(float(o['fr_value']), 9)}".encode())
    for ob in obs:
        h.update(f"{num.get(ob.name)}{_hidden(ob) if not _shown_curves(ob) else ''}".encode())
        h.update(str(bool(ob.get(fade.XRAY, 0.0))).encode())
    return h.hexdigest()


def _look(scene, rt) -> tuple:
    """(the mesh objects, how each is made, does anything move, the movement's signature): what a plan is made from."""
    obs = _meshes(scene, rt)
    rt.out = _hidden_with(scene, obs)
    made = {ob.session_uid: rt.hulls[ob.session_uid].mark + MH.jets_mark(scene, rt.hulls[ob.session_uid])
            if ob.session_uid in rt.hulls else _made_from(ob) for ob in obs}
    chain = _movers(obs)
    moving = _moves(chain)
    return obs, made, moving, _signature(scene, rt, obs, chain, moving, made)


def _asks(scene) -> tuple:
    return (int(scene.frame_start), int(max(scene.frame_start, scene.frame_end)), *_choices(scene).values(), wading.key(scene))


def _changed(scene, rt) -> bool:
    """Is anything else now than the plan was made from: the range, a movement, a shape, a part gone, a drawn mesh gone?"""
    if rt.look is None:
        return True
    if rt.look[0] != _asks(scene):
        return True
    left = rt.left
    rt.left = []
    try:
        obs, _made, _moving, sig = _look(scene, rt)
    finally:
        rt.left = left
    if rt.look[1:] != ([o.session_uid for o in obs], sig):
        return True
    have = objects(scene) if rt.drawn else {}
    for bid in list(rt.drawn):
        if bid not in have or not len(have[bid].data.vertices):
            rt.drawn.pop(bid)                           # (deleted or emptied by somebody else: drawn again)
            for a in rt.areas:
                if a.win.body == bid:
                    a.at = None
            return True
    return False


def _shown_curves(ob) -> list:
    from . import fade, machining as M
    return [fc for fc in M._fcurves(ob) if fc.data_path == "hide_render" or fc.data_path == f'["{fade.FADE}"]']


def _shown_at(ob, frames, gone: bool = False) -> np.ndarray:
    """(frames,): is the part there? Hidden or faded out (not to X-ray): it moves no water."""
    from . import fade
    curves = {fc.data_path: fc for fc in _shown_curves(ob) if not fc.mute}
    out = np.full(len(frames), not gone)
    fc = curves.get("hide_render")
    if fc is not None:
        out &= np.array([fc.evaluate(f) < 0.5 for f in frames])
    elif ob.hide_render:
        out[:] = False
    fc = curves.get(f'["{fade.FADE}"]')
    if not ob.get(fade.XRAY, 0.0):
        if fc is not None:
            out &= np.array([fc.evaluate(f) <= 0.5 for f in frames])
        elif float(ob.get(fade.FADE, 0.0) or 0.0) > 0.5:
            out[:] = False
    return out


def _read(scene, rt, moving: bool) -> None:
    """Every part's place at every frame of the scene's range (steps through the frames when something moves them)."""
    from . import flex
    first, last = _asks(scene)[:2]
    n = last - first + 1
    frames = list(range(first, last + 1))
    rt.first, rt.last = first, last
    if moving:
        t0 = time.perf_counter()
        _BUSY[0] += 1
        try:
            got = flex.read_places(scene, [p.ob for p in rt.parts], first, n)
        finally:
            _BUSY[0] -= 1
        rt.ms = (time.perf_counter() - t0) / n * 1000
        STATS["reads"] += 1
        for p in rt.parts:
            M = np.array(got[p.ob.name], float)
            M = p.seat(M)
            if p.jet is not None:
                M = np.array([MH.push_place(m, p.jet[1], j) for m, j in zip(M, MH.jets(scene, p.jet[0], frames))])
            M[~_shown_at(p.ob, frames, p.ob.name in rt.out)] = np.nan
            p.path = M
        return
    for p in rt.parts:
        M = p.seat(np.array(logic.world(p.ob), float))
        if p.jet is not None:
            M = MH.push_place(M, p.jet[1], MH.jets(scene, p.jet[0])[0])
        if _shown_curves(p.ob):
            A = np.repeat(M[None], n, 0)
            A[~_shown_at(p.ob, frames, p.ob.name in rt.out)] = np.nan
            p.path = A
        else:
            p.path = (np.full((4, 4), np.nan) if _hidden(p.ob) or p.ob.name in rt.out else M)[None]


# ---------------------------------------------------------------------------------------------------- the plan

def _card(scene, rt) -> bool:
    """On the graphics card or the processor. A background run takes what the view had, so the picture is the same."""
    from . import moving_water_gpu as G
    if rt.card is None:
        want = _laid(scene).get("card")
        if bpy.app.background:
            rt.card = bool(want) and G.start()[0] and _ready(G)
        else:
            from . import quick_look
            rt.card = (SOFTWARE_TOO or quick_look.window_kind() != "software") and _ready(G)
    return rt.card


def _ready(G) -> bool:
    try:
        return bool(G.ready()[0])
    except Exception as exc:  # noqa: BLE001 - whatever the driver says, the processor can do it
        print("Fresing Render: moving water is worked out by the processor:", exc)
        return False


def _laid(scene) -> dict:
    try:
        d = json.loads(settings(scene).laid or "{}")
        return d if isinstance(d, dict) else {}
    except ValueError:
        return {}


def _before(scene, rt) -> list:
    if rt.areas:
        return [(a.win.body, a.win.rect, a.win.dx) for a in rt.areas]
    out = []
    for r in _laid(scene).get("rects", ()):
        if isinstance(r, list) and len(r) == 6 and isinstance(r[0], str):
            try:
                out.append((r[0], tuple(float(v) for v in r[1:5]), float(r[5])))
            except (TypeError, ValueError):
                continue
    return out


def _choices(scene) -> dict:
    s = settings(scene)
    return dict(fps=scene.render.fps / scene.render.fps_base, foam=float(s.foam), spray=float(s.foam))


def _lay(scene, rt, win, old) -> Area | None:
    """An area for the window: the one that lies there when its water is the same, else a new one."""
    from . import moving_water_gpu as G
    body = wading.water(scene).body(win.body)
    kw = _choices(scene)
    sea = body.kind == "sea"                            # task 0874: held to the sea's own waves, by the processor
    pieces = () if sea else maker_water.cut_out(scene, win.body)
    if win.hull:
        kw["fades"] = CH.STAYS
    key = (win.rect, win.dx, win.size, win.free, tuple(kw.items()), (rt.first, wading.key(scene)) if sea else bool(rt.card), pieces)
    for a in old:
        if a.body is body and getattr(a, "key", None) == key:
            a.win = win
            return a
    cls = G.CardPatch if rt.card else MW.Patch
    patch = wading.lay(scene, win, rt.first, **kw) if sea else \
        MW.lay(maker_terrain.current(scene), maker_water.water(scene), win.body, win.rect, win.dx,
               cls=MW.Patch if win.size is not None else cls, **kw)
    patch.leave(pieces)                                 # (on the whole sheet: it is what the drawn mesh reads)
    if win.size is not None:                            # her way is long: a window goes along with her (task 0862e)
        patch = CH.going(cls)(patch, win.size, win.free)
    STATS["laid"] += 1
    for a in old:                                       # the same water, read again (an undo): its film stays
        if a.win.body == win.body and a.patch.key() == patch.key():
            a.win, a.body, a.key = win, body, key
            return a
    a = Area(win, body, patch)
    a.key = key
    return a


def _bed(scene, patch):
    for fn in BEDS:
        got = fn(scene, patch)
        if got is not None:
            return got
    return None


def _film(scene, a, rt, n: int) -> None:
    """The area's film as the parts move now; keeps what still holds."""
    ps = [rt.parts[k] for k in a.things]
    things = [p.thing for p in ps]
    steps = max((len(p.path) for p in ps), default=1)
    paths = [None if Out.thin(p, a.patch) else p for p in ps]
    path = {rt.first + k: [p.at(k) if p else None for p in paths] for k in range(steps)}
    if a.win.body == wading.SEA:
        for i, p in enumerate(ps):
            if p.outside is None or not p.outside.any():
                continue
            old = a.film.things[i] if a.film is not None and i < len(a.film.things) else None
            if isinstance(old, CH.HarbourHull) and old.original is p.thing and np.array_equal(old.outside, p.outside):
                things[i] = old
            else:
                things[i] = CH.HarbourHull(p.thing, p.outside)
            for k, share in enumerate(p.outside):
                if share == 1:
                    path[rt.first + k][i] = None
    if a.film is None or len(a.film.things) != len(things) or any(x is not y for x, y in zip(a.film.things, things)):
        bed = a.bed = _bed(scene, a.patch) if a.win.size is None else None
        _soil(scene, a)

        def cloud(f):                                    # (asked before every picture: the one before it stands there now)
            _wet_note(a, f - 1)
            got = bed.cloud(f) if bed is not None else None
            # (the live ground knows no cloud of its own; the sea's is 0861c's)
            return CL.Stirs(a.soil[CH.cells(a.patch)]).cloud(a.film, f) if got is None and a.win.body != wading.SEA else got
        come = CH.coming(things, a.patch.fps)
        a.film = MW.Film(a.patch, things, None, keep_mb=KEEP_MB / max(n, 1), ground=getattr(bed, "ground", None), cloud=cloud,
                         come=come, **({} if come is None else {"settle": CH.COMES}))
        a.film.set_path(path)
        _skins(a, rt, None)
        a.reach = None
        return
    a.film.keep_mb = KEEP_MB / max(n, 1)
    if a.win.body != wading.SEA and _soil(scene, a):     # (another ground was painted under the river)
        a.film.changed(rt.first)
        a.reach = None
    first = a.film.set_path(path)
    if first is not None:
        _skins(a, rt, first)
    if first is not None and a.reach is not None:
        a.reach = None if first <= rt.first else min(a.reach, first - 1)


def _soil(scene, a) -> bool:
    """The loose soil under the window read from the terrain's paint; True = another one than before."""
    t, p = maker_terrain.current(scene), CH.base(a.patch)
    x, y = (np.clip(np.rint((v - v0) / t.step).astype(np.int64), 0, n - 1) for v, v0, n in
            ((p.x0 + (np.arange(p.nx) + 0.5) * p.dx, t.rect[0], t.h.shape[1]), (p.y0 + (np.arange(p.ny) + 0.5) * p.dx, t.rect[1], t.h.shape[0])))
    W_ = t.shares[:, y][:, :, x]
    kinds = [q.kind for q in t.slots]
    old, a.soil = a.soil, CL.soil_of(W_, kinds)
    a.mud = p._corners(sum((W_[k] for k, q in enumerate(kinds) if q == "mud"), np.zeros(W_.shape[1:], F)).astype(F))
    return old is not None and not np.array_equal(old, a.soil)


def _skins(a, rt, first) -> None:
    """What is kept for the wet bands, new for a new film; after a change from frame ``first`` on: what still holds.
    **One wet look per part** (task 0862c): what stands in the sea is wetted by ``wading_machine`` ("FR wet"), never here."""
    bands = [a.win.body != wading.SEA and not t.wheel and not getattr(t, "hull", False)
             and not rt.parts[k].coat and rt.parts[k].key not in rt.tracks and not Out.thin(rt.parts[k], a.patch)
             for k, t in zip(a.things, a.film.things)]
    if first is None or bands != [w is not None for w in a.wets]:
        a.wets = [CL.Wet(t, None) if band else None for band, t in zip(bands, a.film.things)]
        return
    for w in a.wets:
        if w is not None:
            w.forget(first)
            w.skin = None


def _ways(a, f: int) -> list:
    """The things' matrices at frame ``f`` (a film in which nothing moves has one row only)."""
    fm = a.film
    return fm.path.get(f) or (fm.path[min(max(f, fm.first), fm.last)] if fm.path else [])


def _wet_note(a, f: int) -> None:
    seen: dict = {}
    for t, w, M in zip(a.film.things, a.wets, _ways(a, f)):
        k = seen[id(t)] = seen.get(id(t), -1) + 1
        if w is not None and f not in w.high:
            w.look(a.patch, (t, k), None if M is None else t.place(M), f)


def _picture(scene, a) -> dict:
    """The patch's picture with what the look needs beside it (``core/moving_water_look.py``)."""
    p = a.patch
    pic = p.picture()
    if a.soil is None:
        _soil(scene, a)
    pic.update(flow=np.stack([p._corners(p.uc), p._corners(p.vc)], -1))
    if p.awake:
        # (round a hull ``core.moving_water_hulls.white`` says where the water breaks)
        white = F(0) if p.hulls[0] else CL.edge(p, pic) * F(min(p.foam_gain, 1.0))
        pic["foam"] = a.shore * np.maximum(pic["foam"], white)
        pic["stir"] = pic["stir"] * a.shore
        pic["cloud"] = pic["cloud"] * (a.shore * F(bool(settings(scene).traces)))
        CH.sink(p, pic, a.win.body != wading.SEA)
    rt = _RT.get(scene.name)
    if rt and rt.runoff and rt.mode == "film" and not a.win.size:
        lift = getattr(rt.runoff, "lift", None)
        if lift is not None and len(lift.crowns):
            lift.holes(scene.frame_current-rt.first, p, pic, a.shore)
        for i in a.things:
            key = rt.parts[i].key
            if key in rt.runoff.treads:
                rt.runoff.crest(key, scene.frame_current-rt.first, p, pic, a.shore)
    pic = CH.paste(p, pic, a.pic if a.pasted is p else None)
    a.pasted = p
    pic["mud"] = a.mud
    return pic


def look_again(scene) -> None:
    """Another choice of what is only drawn: the same water drawn again."""
    rt = _RT.get(scene.name)
    if rt is not None:
        for a in rt.areas:
            a.at = None
        if rt.mode == "film":
            wake(scene)


def ground_changed(scene, frame: int) -> None:
    """The ground a film runs over changed from ``frame`` on (0861): the water after it is worked out again."""
    rt = _RT.get(scene.name)
    for a in rt.areas if rt is not None else ():
        if a.film is not None:
            a.film.changed(frame)
            if a.reach is not None:
                a.reach = min(a.reach, frame - 1) if frame > rt.first else None
    wake(scene)


def plan(scene, read=None) -> None:
    """Everything looked at again. ``read``: True = the movement is read whatever it takes (Build, a render, the button),
    None = only when it is quick."""
    rt = runtime(scene)
    t0 = time.perf_counter()
    STATS["plans"] += 1
    rt.dirty, rt.failed = False, ""
    rt.why, rt.left = {}, []
    rt.look, rt.check = None, None
    if not _on(scene):
        rt.here = 0
        _empty(scene, rt)
        return
    t = maker_terrain.current(scene)
    w = wading.water(scene) if t is not None else None
    waters = P.Waters(t, w) if t is not None and w is not None else None
    obs, made, moving, sig = _look(scene, rt)
    look = (_asks(scene), [o.session_uid for o in obs], sig)
    wet = waters is not None and bool(waters.bodies) and bool(obs)
    fresh = sig != rt.sig or any(o.session_uid not in rt.paths for o in obs)
    frames = max(scene.frame_end - scene.frame_start, 0) + 1
    guess = (rt.ms or 2.0 + 0.0015 * len(bpy.data.objects)) * frames / 1000
    now = bool(not moving or read or (guess < READ_BY_ITSELF and not bpy.app.background))
    _shapes(scene, rt, obs, made, sig, now and wet)
    rt.parts = _gather(scene, rt, obs)
    if not wet or not rt.parts:
        for p in rt.parts:
            rt.why[p.ob.name] = P.none_words(shown_name(p.ob), "")
        parts = rt.parts
        _empty(scene, rt)
        rt.parts, rt.look = parts, look
        rt.now = now_of(rt, scene)
        rt.sig, rt.stale = None, False
        return
    rt.stale = fresh and not now
    if fresh and now:
        _read(scene, rt, moving)
        rt.sig, rt.paths = sig, {p.key: p.path for p in rt.parts}
    for p in rt.parts:                                  # (the same movement: the places read before)
        if p.path is None:
            p.path = rt.paths.get(p.key)
            if p.path is None:
                p.path = p.seat(np.array(logic.world(p.ob), float))[None]
    thin = [p.ob for p in rt.parts if _too_thin(p)]
    for ob in thin:
        rt.why[ob.name] = f"'{shown_name(ob)}' is too thin to move the water"
    rt.parts = [p for p in rt.parts if p.ob not in thin]
    rt.skip = _open_sea(scene, rt)
    boxes = [(p.name, P.boxes_of(p.lo, p.hi, _whole_way(scene, p)), p.size) for p in rt.parts if p.jet is None]
    s = settings(scene)
    card = _card(scene, rt)
    fine = CELLS.get(s.cells, 0.0)
    laid = _laid(scene)
    if bpy.app.background and laid.get("card") and not card and fine <= 0:
        rt.left.append("The graphics card cannot be used here: the processor works the same water out, more slowly")
    wins, no = P.windows(waters, boxes, fine, DOWNSTREAM.get(s.down, 0.0), card, _before(scene, rt), rt.skip)
    for k, why in no.items():
        if rt.parts[k].ob.name not in rt.quiet:
            rt.why[rt.parts[k].ob.name] = P.none_words(rt.parts[k].name, why)
    old, areas = rt.areas, []
    for win in wins:
        try:
            a = _lay(scene, rt, win, old)
        except W.WaterError as exc:
            rt.left.append(str(exc))
            continue
        ks = _in_water(rt, win.parts)
        if len(ks) < len(win.parts):
            rt.left.append(f"{P.title(win.body)}: wheels, tracks and the largest parts move the water ({len(ks)} of {len(win.parts)})")
        a.things = ks + _propellers(rt, win.body, ks)
        areas.append(a)
        if CH.base(a.patch).cut:                        # (her whole way, not the window that goes along with her)
            rt.left.append(f"{P.title(win.body)}: at a waterfall, weir or rapid the water is its own and does not move round parts")
        rt.left += win.left
    # Only a hull that actually got a sea window may turn down the mapped wake.
    from . import wake as sea_wake
    local = next((1.0 - rt.parts[k].outside for a in areas if a.win.body == wading.SEA
                  for k in a.things if rt.parts[k].outside is not None), None)
    sea_wake.local_water(scene, rt.first, local)
    for a in areas:
        _film(scene, a, rt, len(areas))
        if a.pic is None:                               # the old picture stays until the new one is there
            o = next((o for o in old if o.win.body == a.win.body and o.rect == a.rect and o.patch.dx == a.patch.dx
                      and o.body is a.body and o.pic is not None), None)
            a.pic, a.at = (o.pic, None) if o is not None else (None, None)
        elif first_changed(a):
            a.at = None
    rt.areas = areas
    had_runoff = rt.runoff is not None
    Out.plan(scene, rt, waters, areas)
    if had_runoff and rt.runoff is None:
        Out.draw(scene, rt)
        _write_spray(scene, rt)
    if had_runoff or rt.runoff is not None:
        for a in areas:
            a.at = None
    text = json.dumps({"card": bool(card), "rects": [[a.win.body, *(round(v, 6) for v in a.win.rect), round(a.win.dx, 9)]
                                                     for a in areas], "ring": sorted(_ringed(rt))}, separators=(",", ":"))
    if s.laid != text:
        s.laid = text
    rt.now, rt.look = now_of(rt, scene), look
    if rt.mode != "film":
        rt.mode = "film" if _same(rt.now, _film_now(scene, rt)) else "held"
    for bid in _drawn(scene, rt) - {a.win.body for a in areas}:
        _write(scene, rt, bid)
    for a in areas:
        _sheet(scene, a.win.body)
        if a.pic is not None and a.win.body not in rt.drawn:    # (after an undo: the last picture until the new one is there)
            _write(scene, rt, a.win.body)
    if areas:
        _spray_object(scene)
        _wet_object(scene)
    TIMES["plan"] = time.perf_counter() - t0


def _whole_way(scene, p):
    """Her places in the film and before it: she comes from there while the water settles (``core.moving_water_hulls.run_in``)."""
    fps = scene.render.fps / scene.render.fps_base
    back = CH.run_in(p.path, int(round(CH.COMES * fps)), fps) if p.size is not None else None
    return p.path if back is None else np.concatenate([back, p.path])


def _open_sea(scene, rt) -> set:
    """{(number of a hull, "sea")} the app's sea does not move round (``core.moving_water_hulls.harbour``), with the reason in ``quiet``."""
    rt.quiet, out = {}, set()
    if wading.water(scene).body(wading.SEA) is None:
        return out
    from . import wake as sea_wake
    for k, p in enumerate(rt.parts):
        if p.size is None:
            continue
        hull = rt.hulls[p.ob.session_uid]
        can = sea_wake.mapped(scene, hull.ship, rt.first, p.path)
        if can is None:
            continue
        p.outside = MH.outside(scene, p.thing, p.path, can)
        if np.all(p.outside == 1):
            out.add((k, wading.SEA))
            rt.quiet[p.ob.name] = "The sea draws her wake throughout the film"
    return out


def _ringed(rt) -> set:
    """The ticked objects whose hull the sea draws itself: her ring of foam stays (``wading.names``)."""
    moves = {rt.parts[k].ob.name for a in rt.areas for k in a.things if k < len(rt.parts)}
    return {n for n, w in rt.whole_of.items() if w.parts[0].name in rt.quiet and w.parts[0].name not in moves}


def ringed(scene) -> set:
    """As the last plan had it (kept in the project: a render asks before anything is planned)."""
    got = _laid(scene).get("ring")
    return {n for n in got if isinstance(n, str)} if isinstance(got, list) else set()


def hull_names(scene, tops) -> set:
    """What the vessels hang under that ``tops`` (ticked objects) stand for as one hull."""
    if not tops:
        return set()
    wholes, _aboard = MH.find(scene, None, tops, None)
    return {n for w in wholes.values() for n in w.tops}


def _propellers(rt, body: str, ks) -> list:
    """The propellers of the hulls among ``ks``. In the app's sea there are none: 0838's churn draws them there."""
    if body == wading.SEA:
        return []
    mine = {rt.parts[k].ob.session_uid for k in ks if rt.parts[k].size is not None}
    return [k for k, p in enumerate(rt.parts) if p.jet is not None and p.ob.session_uid in mine]


def first_changed(a) -> bool:
    """Is the drawn picture out of date (its frame is no longer worked out)?"""
    return a.at is not None and (a.reach is None or a.at > a.reach)


def _film_now(scene, rt) -> list:
    k = int(scene.frame_current) - rt.first
    return [p.at(k) for p in rt.parts]


def _empty(scene, rt) -> None:
    """No water moves: every river is whole again (the objects stay, empty: a live update never removes one)."""
    from . import wake as sea_wake
    sea_wake.local_water(scene)
    Out.clear(rt)
    rt.areas, rt.parts, rt.mode, rt.now = [], [], "film", None
    Out.draw(scene, rt)
    for bid in _drawn(scene, rt):
        _write(scene, rt, bid)
    _write_spray(scene, rt)
    _write_wet(scene, rt)


def _drawn(scene, rt) -> set:
    """The waters whose moving mesh shows something – also one an undo brought back, which ``rt.drawn`` does not know."""
    return set(rt.drawn) | {b for b, ob in objects(scene).items() if b not in ("spray", "wet", "prints", "runoff") and len(ob.data.vertices)}


def sweep(scene) -> None:
    """In a button's own undo step: the objects of a scene where nothing moves water any more are taken away."""
    if _on(scene):
        return
    from . import wake as sea_wake
    sea_wake.local_water(scene)
    take_away(list(objects(scene).values()))
    wading.take_away(scene)
    settings(scene).laid = ""
    for name, rt in _RT.items():                        # (a linked copy of the scene drew with the same meshes)
        sc = bpy.data.scenes.get(name)
        if sc is not None and sc != scene and _on(sc):
            rt.drawn = {}
            for a in rt.areas:
                a.at = None
            soon(sc, 0.0)


def take_away(gone) -> None:
    """These drawn objects, and what only they used."""
    meshes = [o.data for o in gone]
    if gone:
        bpy.data.batch_remove(gone)
    for ids in (meshes, bpy.data.node_groups, bpy.data.materials):      # (the drops' nodes hold their material)
        rest = [d for d in ids if d.users == 0 and (ids is meshes or d.get(TAG) is not None)]
        if rest:
            bpy.data.batch_remove(rest)


# ---------------------------------------------------------------------------------------------------- what is drawn

def objects(scene) -> dict:
    """{water id, "spray" or "wet": the object that draws it}."""
    c = maker_water.collection(scene)
    return {str(o[TAG]): o for o in c.objects if o.get(TAG) is not None} if c is not None else {}


def _make(scene, key: str, name: str):
    c = maker_water.collection(scene)
    if c is None:                                       # (no river, only the sea: task 0874)
        c = live_made.made("collections", maker_water.collection(scene, make=True))
    me = live_made.made("meshes", bpy.data.meshes.new(name))
    ob = live_made.made("objects", bpy.data.objects.new(name, me))
    ob[TAG] = key
    ob.hide_select = True
    c.objects.link(ob)
    return ob


def _sheet(scene, bid: str):
    ob = objects(scene).get(bid)
    if ob is None:
        ob = _make(scene, bid, f"{NAME} {bid}")
        ob.visible_shadow = False       # (the shadow of its cells on itself: a dark spike beside a steep wave)
    _give_look(scene, ob, bid)
    return ob


def _give_look(scene, ob, bid: str) -> None:
    if bid == wading.SEA:
        wading.look(scene, ob)
        return
    from . import moving_water_look as L
    river = maker_water.objects(scene).get(bid)
    src = river.data.materials[0] if river is not None and len(river.data.materials) else None
    if src is None:
        return
    want = f"{src.get(maker_water.MAT_KEY, src.name)}|{LOOK}"
    me = ob.data
    mat = me.materials[0] if len(me.materials) else None
    if mat is not None and mat.get(LOOK_FROM) == want:
        return
    mat = next((m for m in bpy.data.materials if m.get(LOOK_FROM) == want and m.name.startswith(f"{NAME} · {bid}")), None)
    if mat is None:
        mat = live_made.made("materials", L.water(src, f"{NAME} · {bid}"))
        mat[LOOK_FROM] = want
    if len(me.materials):
        me.materials[0] = mat
    else:
        me.materials.append(mat)


def _spray_object(scene):
    ob = objects(scene).get("spray")
    if ob is None:
        from . import moving_water_look as L
        from . import soil_draw
        ob = _make(scene, "spray", f"{NAME} drops")
        L.drops(ob)
        for fn in soil_draw.DRESS:                  # (the look into the ground takes them out of its opening: task 0925)
            fn(scene, [ob])
    return ob


def _wet_object(scene):
    ob = objects(scene).get("wet")
    if ob is None:
        from . import moving_water_look as L
        ob = _make(scene, "wet", f"{NAME} wet band")
        L.wet(ob)
    return ob


# What a material reads, two numbers a layer, on **UV layers**: writing any other attribute makes Blender 5.2.3 go over every
# object of the scene again (11,500 objects: +80 ms a picture; a UV layer and ``vertices`` "co": as a moved object, +12 ms).
# Each costs ~1 ms a picture (23,000 cells), so only what the look reads is written: the two drifts that carry the foam's pattern
# and the share of the first, with how much the water differs from the river; the water's speed (ripples); stirred-up soil.
LAYERS = (("fr_df", "depth", "foam"), ("fr_c1", "c1", None), ("fr_c2", "c2", None), ("fr_mix", "mix", "stir"),
          ("fr_uv", "flow", None), ("fr_sc", "cloud", "mud"))
DROPS = 128                      # the drops' points come in steps of so many: a new number of points is dear


def holes(scene, body) -> list:
    """``maker_water.HOLES``: the rects moving water covers in this water's mesh – none when the water is another one."""
    rt = _RT.get(scene.name)
    got = rt.drawn.get(body.id) if rt is not None else None
    return list(got[1]) if got is not None and got[0] is body else []


def _write(scene, rt, bid: str) -> bool:
    """One water's moving mesh written in place, and the river's own with its hole when the hole changed."""
    ob = objects(scene).get(bid)
    here = [a for a in rt.areas if a.win.body == bid and a.pic is not None]
    if ob is None:
        if not here:
            _whole(scene, rt, bid)
            return False
        ob = _sheet(scene, bid)
    if bid == wading.SEA:
        return wading.write(scene, rt, ob, here)
    me = ob.data
    if not here:
        if len(me.vertices):
            me.clear_geometry()
            rt.drawn.setdefault(bid, None)              # (also one an undo or a copy of the scene left: its river is cut)
        _whole(scene, rt, bid)
        return True
    STATS["writes"] += 1
    body, rects = here[0].body, tuple(a.rect for a in here)
    made = tuple((a.rect, a.patch.dx, id(a.patch)) for a in here)
    old = rt.drawn.get(bid)
    n = sum(len(a.grid()[0]) for a in here)
    co = np.empty((n, 3), F)
    i = 0
    for a in here:
        used, xy, _q = a.grid()
        co[i:i + len(used), :2] = xy if a.pic.get("move") is None else xy + a.pic["move"].reshape(-1, 2)[used]
        co[i:i + len(used), 2] = a.pic["z"].reshape(-1)[used]
        i += len(used)
    new = old is None or old[2] != made or len(me.vertices) != n
    if new:
        _topology(scene, me, here, n, bid)
    if new or bid not in rt.loops:
        at = np.cumsum([0] + [len(a.grid()[0]) for a in here])
        rt.loops[bid] = [np.concatenate([a.grid()[2].reshape(-1).astype(np.intp) + k for a, k in zip(here, at)]), None]
    loops, clear = rt.loops[bid]
    me.vertices.foreach_set("co", co.reshape(-1))
    for name, one, two in LAYERS:
        if one == "cloud":                              # (mostly there is none: then the layer stays as it is)
            was, clear = clear, not any(a.pic["cloud"].any() for a in here)
            rt.loops[bid][1] = clear
            if was and clear:
                continue
        A = np.concatenate([_pair(a, one, two) for a in here])
        me.uv_layers[name].uv.foreach_set("vector", _corners(A, loops))
    rt.drawn[bid] = (body, rects, made)
    if old is None or old[0] is not body or old[1] != rects:
        maker_water.cut(scene, bid)
    return True


def _corners(A, loops) -> np.ndarray:
    """Two numbers a point (n, 2) on every corner, flat; both at once as one 8-byte number: a third of the time."""
    A = np.ascontiguousarray(A, F)
    return A.view(np.complex64).reshape(-1).take(loops).view(F)


def _pair(a, one: str, two: str | None) -> np.ndarray:
    """Two numbers of the picture on every point used, (n, 2)."""
    used = a.grid()[0]
    if one == "mix":
        return np.stack([np.full(len(used), a.pic["mix"], F), np.asarray(a.pic[two], F).reshape(-1)[used]], 1)
    X = np.asarray(a.pic[one], F)
    if two is None:
        return X.reshape(-1, 2)[used]
    return np.stack([X.reshape(-1)[used], np.asarray(a.pic[two], F).reshape(-1)[used]], 1)


def _whole(scene, rt, bid: str) -> None:
    if bid in rt.drawn:
        del rt.drawn[bid]
        maker_water.cut(scene, bid)


def _topology(scene, me, here, n: int, bid: str) -> None:
    me.clear_geometry()
    me.vertices.add(n)
    qs, i = [], 0
    for a in here:
        used, _xy, q = a.grid()
        qs.append(q + i)
        i += len(used)
    q = np.concatenate(qs).astype(np.int32)
    me.loops.add(q.size)
    me.attributes[".corner_vert"].data.foreach_set("value", q.reshape(-1))
    me.polygons.add(len(q))
    me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(q), bool))
    for name, _one, _two in LAYERS:
        me.uv_layers.new(name=name, do_init=False)
    st = maker_terrain.current(scene).stamp(bid)
    if hasattr(st, "flow"):
        xy = np.concatenate([a.grid()[1] for a in here])
        s, m = st.flow(xy[:, 0], xy[:, 1])
        at = me.attributes.get("fr_flow") or me.attributes.new("fr_flow", "FLOAT2", "POINT")
        at.data.foreach_set("vector", np.stack([s, m], 1).astype(F).reshape(-1))


def _write_spray(scene, rt) -> None:
    ob = objects(scene).get("spray")
    if ob is None:
        return
    sp = [a.pic["spray"] for a in rt.areas if a.pic is not None and len(a.pic["spray"][2])]
    runoff = getattr(rt, "runoff", None)
    if runoff is not None and rt.mode == "film" and len(runoff.air) and settings(scene).foam > 0:
        sp.append(runoff.drops(scene.frame_current - rt.first))
    n = sum(len(s[2]) for s in sp)
    me = ob.data
    room = len(me.vertices) // 3
    if not n and not room:
        return
    if n > room or room > 4 * n + 4 * DROPS:
        room = (n // DROPS + 1) * DROPS
        me.clear_geometry()
        me.vertices.add(3 * room)
    X = np.zeros((3 * room, 3), F)                      # three points a drop: its place, its speed, its size (0: none) …
    if n:
        X[:n] = np.concatenate([s[0] for s in sp])
        X[room:room + n] = np.concatenate([s[1] for s in sp])
        X[2 * room:2 * room + n, 0] = np.concatenate([s[2] for s in sp])
        # … and for how long it is drawn out along its way: a still shows a short shutter, with motion blur the render does it
        X[2 * room:2 * room + n, 1] = 0.0 if scene.render.use_motion_blur else 0.003
    me.vertices.foreach_set("co", X.reshape(-1))


MOST_WET = 60000                 # points of all wet bands together


def _write_wet(scene, rt) -> None:
    """The wet band on every part that stands in the water, in one mesh in the world; nothing while a part is moved by hand."""
    ob = objects(scene).get("wet")
    if ob is None:
        return
    me = ob.data
    from . import wading_machine
    got, fps, room = [], _choices(scene)["fps"], MOST_WET
    if settings(scene).traces and rt.mode == "film":
        for a in rt.areas:
            if a.film is None or a.at is None or a.live or not a.patch.wins and not a.patch.awake:
                continue
            _wet_note(a, a.at)
            for k, (t, w) in enumerate(zip(a.film.things, a.wets)):
                if w is None or wading_machine.wet_from_sea(rt.parts[a.things[k]].ob, a.at):
                    continue
                if w.skin is None:
                    way = [None if ms[k] is None else t.place(ms[k]) for ms in a.film.path.values()]
                    wet = a.patch.s0[a.patch.h0 > 0.02]
                    w.skin = CL.Skin(t, way, float(wet.min()), float(wet.max())) if len(wet) else CL.Skin(t, (), 0, 0)
                n = len(w.skin.P)
                if not n or n > room:
                    continue
                room -= n

                def path(f, a=a, k=k, t=t):
                    M = _ways(a, f)[k]
                    return None if M is None else t.place(M)
                got.append((w.skin, w.now(path, a.at, fps)))
    if not got:
        if len(me.vertices):
            me.clear_geometry()
        rt.wet_of = None
        return
    K = np.concatenate([np.tile(np.array((-9, -9), F), (len(sk.P), 1)) if now is None else np.stack(now[1:], 1) for sk, now in got])
    made = tuple(id(sk) for sk, _now in got)
    places = tuple(None if now is None else id(now[0]) for _sk, now in got)      # (a part that stands keeps its points)
    if rt.wet_of is None or rt.wet_of[0] != made or len(me.vertices) != len(K):
        at = np.cumsum([0] + [len(sk.P) for sk, _now in got])
        T = np.concatenate([sk.tri + i for (sk, _now), i in zip(got, at)]).astype(np.int32)
        me.clear_geometry()
        me.vertices.add(len(K))
        me.loops.add(T.size)
        me.attributes[".corner_vert"].data.foreach_set("value", T.reshape(-1))
        me.polygons.add(len(T))
        me.polygons.foreach_set("loop_start", np.arange(0, T.size, 3, dtype=np.int32))
        me.update(calc_edges=True)
        me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
        for name in ("fr_wet", "fr_at", "fr_up"):
            me.uv_layers.new(name=name, do_init=False)
        at = np.concatenate([sk.P for sk, _now in got]).astype(F)[T.reshape(-1)]
        me.uv_layers["fr_at"].uv.foreach_set("vector", at[:, :2].reshape(-1))
        me.uv_layers["fr_up"].uv.foreach_set("vector", np.repeat(at[:, 2], 2))
        rt.wet_of = [made, T.reshape(-1).astype(np.intp), None, None]
    if rt.wet_of[2] != places:
        V = [np.zeros((len(sk.P), 3), F) if now is None else now[0] for sk, now in got]
        me.vertices.foreach_set("co", np.concatenate(V).astype(F).reshape(-1))
        rt.wet_of[2:] = places, V                       # (kept, so another part's points never get the same number)
    me.uv_layers["fr_wet"].uv.foreach_set("vector", _corners(K, rt.wet_of[1]))


def _draw(scene, rt, which=None) -> None:
    """The areas' pictures into their meshes (``which``: only these waters)."""
    t0 = time.perf_counter()
    with live_made.updating():
        for bid in sorted({a.win.body for a in rt.areas} if which is None else which):
            _write(scene, rt, bid)
        _write_spray(scene, rt)
        _write_wet(scene, rt)
        Out.draw(scene, rt)
    TIMES["draw"] = time.perf_counter() - t0


# ---------------------------------------------------------------------------------------------------- a film's frames

def _reached(a, f: int) -> None:
    a.reach = f if a.reach is None else max(a.reach, f)


def _show(scene, rt, seconds: float) -> bool:
    """The frame shown now: worked out as far as ``seconds`` allow, drawn where it is there. True = all there."""
    f = int(scene.frame_current)
    here, done = set(), True
    if rt.look is not None and rt.look[0][:2] != _asks(scene)[:2] and not bpy.app.background:
        soon(scene, 0.0)                                # (the film's range changed: its places are not read yet)
        return False
    for a in rt.areas:
        if a.film is None:
            continue
        g = max(f, rt.first)
        if a.at == g and not a.live:
            continue
        if not a.film.work(g, seconds / max(len(rt.areas), 1)):
            done = False
            continue
        if a.reach is None or g <= a.reach + 1:
            _reached(a, g)
        a.pic, a.at, a.live = _picture(scene, a), g, False
        here.add(a.win.body)
    if here:
        _draw(scene, rt, here)
    return done


def frames(scene) -> tuple:
    """(pictures worked out, pictures of the film), over all windows together."""
    rt = _RT.get(scene.name)
    if rt is None or not rt.areas:
        return 0, 0
    n = max(rt.last - rt.first, 0) + 1
    got = min((0 if a.reach is None else min(a.reach - rt.first + 1, n)) for a in rt.areas)
    return got, n


def _ahead(scene, rt) -> bool:
    """One bite of the film ahead of the frame shown. True = nothing left to do."""
    last = max(rt.last, rt.first)
    todo = [a for a in rt.areas if a.film is not None and (a.reach is None or a.reach < last)]
    if not todo:
        return True
    a = min(todo, key=lambda a: a.reach if a.reach is not None else rt.first - 1)
    end = time.perf_counter() + BITE
    while time.perf_counter() < end:
        f = rt.first if a.reach is None else a.reach + 1
        if f > last:
            break
        if a.film.work(f, max(end - time.perf_counter(), 0.0)):
            _reached(a, f)
    return False


# ---------------------------------------------------------------------------------------------------- by hand

def _touching(scene, rt, mats) -> list | None:
    """The windows for the parts as they stand now, or None when the ones that lie there still hold them all."""
    waters = P.Waters(maker_terrain.current(scene), wading.water(scene))
    boxes = [P.boxes_of(p.lo, p.hi, np.full((1, 4, 4), np.nan) if m is None else m[None])
             for p, m in zip(rt.parts, mats) if p.jet is None]
    for k, B in enumerate(boxes):
        for b in waters.bodies:
            if (k, b.id) in rt.skip or not waters.touches(b, B)[0]:
                continue
            x0, y0, _z0, x1, y1, _z1 = B[0]
            room = [a for a in rt.areas if a.win.body == b.id and k in a.things and x0 > a.rect[0] + 1.0
                    and y0 > a.rect[1] + 1.0 and x1 < a.rect[2] - 1.0 and y1 < a.rect[3] - 1.0]
            shore = waters.trim(b, P._clip((x0 - 1, y0 - 1, x1 + 1, y1 + 1), P._grow(waters.box(b), P.SHORE)))
            if not room and not any(a.win.body == b.id and k in a.things and P._inside(shore, a.rect) for a in rt.areas):
                s = settings(scene)
                return P.windows(waters, [(p.thing.name, B2, p.size) for p, B2 in zip(rt.parts, boxes)], CELLS.get(s.cells, 0.0),
                                 DOWNSTREAM.get(s.down, 0.0), bool(rt.card),
                                 [(a.win.body, a.win.rect, a.win.dx) for a in rt.areas], rt.skip, True)[0]
    return None


def _live(scene, rt) -> float | None:
    """One picture of the water while a part is moved by hand; None = calm."""
    t0 = time.perf_counter()
    mats = now_of(rt, scene)
    t = maker_terrain.current(scene)
    if mats is None or t is None or wading.water(scene) is None:
        rt.mode = "film"                                # (the part, the ground or the water is gone: look again)
        soon(scene, 0.0)
        return 0.0
    if not _same(mats, rt.now):
        rt.now, rt.calm_at = mats, t0
    wins = _touching(scene, rt, mats)
    if wins is not None:
        old, areas = rt.areas, []
        for win in wins:
            try:
                a = _lay(scene, rt, win, old)
            except W.WaterError:
                continue
            ks = _in_water(rt, win.parts)
            a.things = ks + _propellers(rt, win.body, ks)
            if a not in old:
                a.film = None
            a.live = False
            areas.append(a)
        gone = {a.win.body for a in old} - {a.win.body for a in areas}
        rt.areas = areas
        with live_made.updating():
            for bid in gone:
                _write(scene, rt, bid)
            for a in areas:
                _sheet(scene, a.win.body)
            _spray_object(scene)
            _wet_object(scene)
    film = _film_now(scene, rt)
    here = set()
    for a in rt.areas:
        moved = not a.live and (a.film is None or any(not _same([mats[k]], [film[k]]) for k in a.things))
        if not (a.live or moved):
            continue
        things = [(rt.parts[k].thing, None if Out.thin(rt.parts[k], a.patch) else mats[k]) for k in a.things]
        if hasattr(a.patch, "hold_time"):
            a.patch.hold_time(wading.seconds(scene))    # (the sea stands still with the picture)
        if not a.live:
            f = max(int(scene.frame_current), rt.first)
            if a.film is not None and a.at == f and a.film.todo(f) == 0 and len(a.film.things) == len(things):
                a.film.work(f)                          # (from the water the frame shows)
            else:
                a.patch.start(things)
            a.live = True
        bed = _bed(scene, a.patch) if a.win.size is None else None
        if bed is None:
            a.patch.frame(things)
        else:
            a.patch.frame(things, bed=bed.ground(None), cloud=bed.cloud(None))
        a.pic, a.at = _picture(scene, a), None
        here.add(a.win.body)
    if here:
        _draw(scene, rt, here)
    TIMES["live"] = time.perf_counter() - t0
    if t0 - rt.calm_at > CALM:
        return None
    return max(1.0 / max(_choices(scene)["fps"], 1.0) - (time.perf_counter() - t0), 0.001)


# ---------------------------------------------------------------------------------------------------- the timer

def _playing() -> bool:
    wm = bpy.context.window_manager
    return any(w.screen is not None and w.screen.is_animation_playing for w in (wm.windows if wm else ()))


def _held_back() -> bool:
    """Something else is reading the motion, building it or loading an undo: no water now."""
    from . import animation, machining
    return bool(_BUSY[0] or live_made.undoing() or machining._STATE["guard"] or animation._BAKING[0])


def soon(scene, wait: float = 0.3) -> None:
    """Something changed: everything is looked at again a moment later (at once by the next ``prepare``)."""
    if scene is None or not hasattr(scene, "fresing") or not (_on(scene) or scene.name in _RT):
        return
    rt = runtime(scene)
    rt.dirty, rt.due = True, time.perf_counter() + wait
    wake(scene)


def _check_later(scene, rt) -> None:
    """Something was edited; the places alone do not say what (a modifier, a constraint, the film's range, a part deleted):
    compared a moment later, and seldom enough to cost less than a tenth of the time."""
    if rt.check is None and not rt.dirty:
        rt.check = time.perf_counter() + max(0.3, rt.check_ms / 100)
        wake(scene)


def wake(scene=None) -> None:
    if not bpy.app.background and not bpy.app.timers.is_registered(_timer):
        bpy.app.timers.register(_timer, first_interval=0.01, persistent=True)


def _redraw(panels: bool = False) -> None:
    wm = bpy.context.window_manager
    for w in wm.windows if wm else ():
        for a in w.screen.areas:
            if a.type == "VIEW_3D":
                for r in a.regions:
                    if r.type == "WINDOW" or panels and r.type in ("UI", "TOOLS"):
                        r.tag_redraw()


_PANEL_AT = [0.0]


def _timer():
    waits = []
    for name in list(_RT):
        scene = bpy.data.scenes.get(name)
        if scene is None:
            del _RT[name]
            continue
        try:
            d = _turn(scene, _RT[name])
        except Exception as exc:  # noqa: BLE001 - said in the panel, never a dead timer without a word
            traceback.print_exc()
            _RT[name].failed = f"The moving water stopped: {exc}"
            _RT[name].paused = True
            _redraw(True)
            d = None
        if d is not None:
            waits.append(d)
    return min(waits) if waits else None


def _turn(scene, rt) -> float | None:
    wait = None                                         # until the next check, when nothing else is to do
    if _held_back():
        return 0.2
    if rt.mode == "live":
        d = _live(scene, rt)
        _redraw()
        if d is not None:
            return d
        rt.mode, rt.dirty, rt.due = "held", True, 0.0
        for a in rt.areas:
            a.live = False
        return 0.0
    if rt.check is not None and not rt.dirty:
        left = rt.check - time.perf_counter()
        if left > 0:
            wait = left
        elif _playing():
            wait = 0.3
        else:
            t0, rt.check, wait = time.perf_counter(), None, None
            if _changed(scene, rt):
                rt.dirty, rt.due = True, 0.0
            rt.check_ms = (time.perf_counter() - t0) * 1000
    if rt.dirty:
        left = rt.due - time.perf_counter()
        if left > 0:
            return left
        if _playing():
            return 0.3
        with live_made.updating():
            plan(scene)
        _redraw(True)
        return 0.0
    if not rt.areas or rt.paused:
        return wait
    if _playing():
        return 0.2
    if rt.mode == "film" and not _show(scene, rt, BITE):
        _redraw()
        return 0.005
    done = _ahead(scene, rt)
    if done or time.perf_counter() - _PANEL_AT[0] > 0.4:
        _PANEL_AT[0] = time.perf_counter()
        _redraw(True)
    return wait if done else 0.008


# ---------------------------------------------------------------------------------------------------- renders

def prepare(scene, progress=None) -> None:
    """Before a render or a video: the movement read, the windows laid, the frame shown now worked out. From then on the
    frame handler works every frame out to the end (a background Blender)."""
    if not _on(scene):
        return
    rt = runtime(scene)
    if progress is not None:
        progress(0, "The water that moves round things")
    _plan_hulls(scene, rt)
    sync(scene)


def sync(scene) -> None:
    """The frame shown now, worked out to the end and drawn (a still picture, one picture of Quick look)."""
    if not _on(scene) or _held_back():
        return
    rt = runtime(scene)
    if rt.mode != "live" and (rt.dirty or rt.stale or _changed(scene, rt)):
        plan(scene, read=True)
    if rt.mode == "live":
        return                                          # (the picture by hand is the picture)
    if rt.mode == "held" and any(a.pic is not None for a in rt.areas):
        return
    rt.mode = "film"
    _show(scene, rt, math.inf)


def _plan_hulls(scene, rt):
    """Build and render must agree, also after changing a tick or editing a route."""
    from . import surroundings
    previous = ringed(scene)
    with live_made.updating():
        plan(scene, read=True)
    if (previous or rt.hulls) and surroundings.outline_again(scene):
        with live_made.updating():
            plan(scene, read=True)


def after_build(scene) -> list:
    """Build is ready: the new movement is read with it (the frames are stepped through here, not later). Returns what is
    left out, for Build's own notes."""
    if not _on(scene):
        return []
    rt = runtime(scene)
    rt.paused = False
    _plan_hulls(scene, rt)
    rt.mode = "film"
    wake(scene)
    return list(dict.fromkeys(rt.left))


def after_clear(scene) -> None:
    """The built animation was taken off: the parts stand where they stood."""
    soon(scene)


# ---------------------------------------------------------------------------------------------------- Blender's events

def _off_main_thread() -> bool:
    return threading.current_thread() is not threading.main_thread()


@persistent
def _on_frame_pre(scene, _depsgraph=None):
    if scene is None or scene.name not in _RT or not _on(scene) or _held_back():
        return
    rt = _RT[scene.name]
    if not rt.areas or (not bpy.app.background and _off_main_thread()):
        return
    try:
        if rt.mode != "film":                           # another frame: what was moved by hand jumps back to its keys
            rt.mode = "film"
            for a in rt.areas:
                a.live, a.at = False, None
        rt.now = None
        if not _show(scene, rt, math.inf if bpy.app.background else PLAY):
            wake(scene)
    except Exception as exc:  # noqa: BLE001 - never stop a render or the playback over this
        traceback.print_exc()
        rt.failed = f"The moving water stopped: {exc}"


@persistent
def _on_depsgraph(scene, depsgraph=None):
    if scene is None or depsgraph is None or bpy.app.background or not hasattr(scene, "fresing"):
        return
    rt = _RT.get(scene.name)
    if rt is None:
        if _on(scene):
            soon(scene)
        return
    if _held_back() or not _on(scene):
        return
    try:
        if depsgraph.id_type_updated("ACTION"):
            soon(scene)
            return
        if not rt.dirty and rt.look is not None and rt.look[0] != _asks(scene):
            soon(scene)
            return
        _check_later(scene, rt)
        if rt.dirty or not (depsgraph.id_type_updated("OBJECT") or depsgraph.id_type_updated("SCENE")):
            return
        if _playing():
            return
        mats = now_of(rt, scene)
        if mats is None:
            soon(scene, 0.0)
            return
        if _same(mats, rt.now):
            return
        if rt.stale or (rt.now is None and _same(mats, _film_now(scene, rt))):
            rt.now = mats
            return
        rt.now, rt.calm_at = mats, time.perf_counter()
        if rt.mode != "live":
            rt.mode, rt.paused = "live", False
        wake(scene)
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render: moving water:", exc)


def _again(scene) -> None:
    """After an undo or redo: the meshes are of another moment, the objects are new ones. The films stay."""
    rt = _RT.get(scene.name)
    if rt is None and not _on(scene):
        return
    rt = runtime(scene)
    rt.drawn, rt.mode, rt.look, rt.wet_of, rt.loops = {}, "film", None, None, {}
    for bid in _drawn(scene, rt):                       # a mesh of another moment over a river that is whole now
        objects(scene)[bid].data.clear_geometry()
        maker_water.cut(scene, bid)
    for a in rt.areas:
        a.live = False
        a.at = None
    rt.dirty, rt.due = True, 0.0
    wake(scene)


@persistent
def _on_undo_post(*_args):
    for rt in _RT.values():                             # (every object and mesh known here is another one now)
        rt.drawn, rt.parts, rt.now, rt.look, rt.dirty, rt.due = {}, [], None, None, True, 0.0
        rt.wet_of, rt.loops = None, {}
        rt.mode = "film"


def on_water(scene, ids) -> None:
    """``maker_water.CHANGED``: these waters were written again. A changed one lies whole until its new film is there."""
    rt = _RT.get(scene.name)
    if rt is None:
        if _on(scene):
            soon(scene)
        return
    w = wading.water(scene)
    for bid in ids:
        got = rt.drawn.get(bid)
        if got is None or (w is not None and w.body(bid) is got[0]):
            continue
        rt.drawn.pop(bid)
        ob = objects(scene).get(bid)
        if ob is not None and len(ob.data.vertices):
            ob.data.clear_geometry()
        for a in rt.areas:
            if a.win.body == bid:
                a.pic = a.at = None
        _write_spray(scene, rt)
        _write_wet(scene, rt)
    soon(scene, 0.05)


@persistent
def save_pre(*_args) -> None:
    """The water is worked out, not saved: its meshes are emptied."""
    for sc in bpy.data.scenes:
        if not hasattr(sc, "fresing"):
            continue
        if sc.name in _RT:
            Out.dry(_RT[sc.name])
        for ob in objects(sc).values():
            if len(ob.data.vertices):
                ob.data.clear_geometry()
        if _on(sc) and not live_made.undoing():
            _drop(sc, ())                               # (a deleted part is not kept in the file by its tick)


@persistent
def save_post(*_args) -> None:
    for name, rt in _RT.items():
        sc = bpy.data.scenes.get(name)
        if sc is not None and rt.areas:
            for bid, got in list(rt.drawn.items()):
                rt.drawn[bid] = (got[0], got[1], None)
            _draw(sc, rt)


@persistent
def load_post(*_args) -> None:
    forget()
    for sc in bpy.data.scenes:
        if _on(sc):
            soon(sc, 0.5)


def forget() -> None:
    for rt in _RT.values():
        Out.clear(rt)
    _RT.clear()
    _THINGS.clear()
    _SAID.clear()
    MH.forget()


_HANDLERS = (("frame_change_pre", _on_frame_pre), ("depsgraph_update_post", _on_depsgraph), ("undo_post", _on_undo_post),
             ("redo_post", _on_undo_post), ("save_pre", save_pre), ("save_post", save_post), ("load_post", load_post))


def register():
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)
    live_made.draw_again_after_undo(_again)
    if holes not in maker_water.HOLES:
        maker_water.HOLES.append(holes)
    if on_water not in maker_water.CHANGED:
        maker_water.CHANGED.append(on_water)
    from . import moving_water_seen
    moving_water_seen.register()


def unregister():
    from . import moving_water_seen
    moving_water_seen.unregister()
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
    while holes in maker_water.HOLES:
        maker_water.HOLES.remove(holes)
    while on_water in maker_water.CHANGED:
        maker_water.CHANGED.remove(on_water)
    if bpy.app.timers.is_registered(_timer):
        bpy.app.timers.unregister(_timer)
    forget()


# ---------------------------------------------------------------------------------------------------- the panel's words

_SAID: dict = {}


def _box_now(scene, ob):
    """The world box of an object with everything under it (for the panel: at most 400 parts)."""
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    for o in meshes_of(scene, ob)[:400]:
        C = np.array(o.bound_box, float)
        M = np.array(logic.world(o), float)
        X = C @ M[:3, :3].T + M[:3, 3]
        lo, hi = np.minimum(lo, X.min(0)), np.maximum(hi, X.max(0))
    return None if not np.isfinite(lo).all() else (*lo, *hi)


def in_water(scene, ob) -> str:
    """The water an object stands in now ("river 1"), or "". Kept until it moves or the water changes: a panel asks."""
    w = wading.water(scene) if maker_terrain.collection(scene) is not None else None
    if w is None or not w.bodies or ob is None:
        return ""
    key = (scene.name, ob.name, tuple(round(v, 4) for r in ob.matrix_world for v in r), id(w), len(ob.children))
    if _SAID.get("key") != key:
        box = _box_now(scene, ob)
        b = P.Waters(maker_terrain.current(scene), w).stands_in(box) if box is not None else None
        _SAID.update(key=key, water=b.id if b is not None else "")
    return _SAID["water"]


def _name(ob) -> str:
    try:
        return ob.name
    except ReferenceError:
        return ""


def words_for(scene, ob) -> tuple:
    """(text, icon, is it only a remark) of the panel's row under the tick."""
    if ob is None:
        return "Pick a part in the 3D view", "INFO", True
    if not may(ob):
        return "This cannot move water", "INFO", True
    at = in_water(scene, ob)
    top = ticked(scene, ob)
    if top is None:
        return (f"Stands in {P.title(at)}: the water does not move round it" if at else "Stands in no water"), "INFO", True
    rt = _RT.get(scene.name)
    hull = rt.whole_of.get(top.name) if rt is not None else None
    if hull is not None:
        return _hull_words(scene, rt, hull)
    if rt is not None and rt.runoff is not None and Out.vehicle(scene, ob) is not None:
        k = max(0, scene.frame_current - rt.first)
        depths = [(d[min(k, len(d)-1)], r) for p in rt.parts if p.key in rt.runoff.depth
                  and ticked(scene, p.ob) == top for d, r in [rt.runoff.depth[p.key]]]
        if depths:
            depth, r = max(depths)
            return f"In the water: {depth:.2f} m, hub at {r:.2f} m", "INFO", False
    key = (scene.name, ob.name, STATS["plans"], len(rt.areas) if rt is not None else -1, rt is not None and rt.dirty)
    if _SAID.get("moves") != key:                       # (a panel asks at every redraw: a whole model is walked once)
        names = {o.name for o in meshes_of(scene, ob)} if rt is not None else set()
        waters = sorted({P.title(a.win.body) for a in (rt.areas if rt is not None else ())
                         for k in a.things if k < len(rt.parts) and _name(rt.parts[k].ob) in names})
        why = next((rt.why[n] for n in sorted(names) if n in rt.why), "") if rt is not None else ""
        if not waters and rt is not None and top.name in rt.aboard:
            why = f"'{shown_name(top)}' only stands on '{rt.aboard[top.name]}': tick her hull"
        _SAID.update(moves=key, waters=waters, why=why)
    waters, why = _SAID["waters"], _SAID["why"]
    if waters:
        by = "" if top == ob else f" (with '{shown_name(top)}')"
        return f"Moves {' and '.join(waters)}{by}", "CHECKMARK", False
    if why:
        return why, "ERROR", False
    return ("Looking for the water…" if rt is None or rt.dirty else "Reaches no water in this film"), "INFO", True


def _hull_words(scene, rt, hull) -> tuple:
    first = hull.parts[0].name
    waters = sorted({("the sea" if a.win.body == wading.SEA else P.title(a.win.body)) for a in rt.areas
                     for k in a.things if k < len(rt.parts) and _name(rt.parts[k].ob) == first})
    if waters:
        for p in rt.parts:
            if p.outside is not None and _name(p.ob) == first:
                share = p.outside[min(max(scene.frame_current - rt.first, 0), len(p.outside) - 1)]
                if share == 1:
                    return f"Drive draws the wake of '{hull.name}'", "CHECKMARK", False
                if share > 0:
                    return f"Harbour water and wake blend around '{hull.name}'", "CHECKMARK", False
        return f"The hull of '{hull.name}' moves {' and '.join(waters)}", "CHECKMARK", False
    if first in rt.quiet or (not rt.dirty and MH.open_sea(scene)):
        return rt.quiet.get(first) or "Open sea: her wake is drawn there already", "INFO", True
    if first in rt.why:
        return rt.why[first], "ERROR", False
    return ("Looking for the water…" if rt.dirty else f"'{hull.name}' reaches no water in this film"), "INFO", True


def state_words(scene) -> tuple:
    """(text, icon) of the row that says how far the film is."""
    rt = _RT.get(scene.name)
    if rt is None or not rt.areas:
        return "No water moves yet", "BLANK1"
    a = rt.areas[0]
    where = "graphics card" if a.patch.CARD and not getattr(a.patch, "trouble", "") else "processor"
    dx = sorted({round(x.patch.dx * 100, 1) for x in rt.areas})
    how = f"{where}, {' and '.join(f'{d:g}' for d in dx)} cm"
    if rt.failed:
        return rt.failed, "ERROR"
    if rt.stale:
        return "The movement changed", "FILE_REFRESH"
    if rt.look is not None and rt.look[0] != _asks(scene):
        soon(scene)                                     # (Blender tells nobody that the film's range changed)
    if rt.mode == "live":
        return f"By hand · {how}", "HAND"
    got, n = frames(scene)
    if got >= n:
        return f"Ready: {plural(n, 'picture')} · {how}", "CHECKMARK"
    return f"{'Stopped' if rt.paused else 'Working'}: {got} of {n} · {how}", "PAUSE" if rt.paused else "SORTTIME"


def notes(scene) -> list:
    """What is left out, and why the card gave up."""
    rt = _RT.get(scene.name)
    if rt is None:
        return []
    out = list(dict.fromkeys(rt.left))
    why = next((a.patch.trouble for a in rt.areas if getattr(a.patch, "trouble", "")), "")
    if why:
        out.append(f"The graphics card gave up ({why}): the processor goes on")
    return out
