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
from ..core import moving_water_plan as P
from ..core import water as W
from ..core.words import plural
from . import build, live_made, logic, maker_terrain, maker_water

NAME = "FR moving water"
TAG = "fr_moving_water"          # on each drawn mesh: its water's id; on the drops: "spray"
LOOK_FROM = "fr_moving_from"     # on a moving water's material: the river's material it was made from
LOOK = 1                         # raise when the look changes: it is made again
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
        self.pic = None               # what is drawn
        self.at = None                # its frame (None: by hand)
        self.live = False
        self._mesh = None

    @property
    def rect(self):
        return self.patch.rect

    def grid(self):
        """(corners' numbers used, their x and y, quads): only where the water can come."""
        if self._mesh is None:
            p = self.patch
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
            xy = np.stack([p.x0 + (used % (nx + 1)) * p.dx, p.y0 + (used // (nx + 1)) * p.dx], 1)
            self._mesh = (used, xy, to[q].astype(np.int32))
        return self._mesh


class Part:
    """A mesh object that moves the water: its shape, its own box, its place at every frame."""

    def __init__(self, ob, thing, lo, hi):
        self.ob, self.thing, self.lo, self.hi = ob, thing, lo, hi
        self.path = None              # (frames, 4, 4), not a number = not there; or (1, 4, 4) = stands still

    def at(self, k):
        if self.path is None or not len(self.path):
            return None
        m = self.path[min(max(k, 0), len(self.path) - 1)]
        return None if not np.isfinite(m[0, 0]) else m


class Runtime:
    def __init__(self):
        self.areas: list = []
        self.parts: list = []
        self.first = 1
        self.sig = None               # what the movement was read from
        self.paths: list = []         # the places read then, part by part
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
        self.spray_n = -1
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
    out = []
    for it in settings(scene).parts:
        ob = it.part
        try:
            if ob is not None and scene.objects.get(ob.name) == ob and ob not in out:
                out.append(ob)
        except ReferenceError:
            continue
    return out


def count(scene) -> int:
    return sum(1 for it in settings(scene).parts if it.part is not None)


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
    return next((x for x in _above(ob) if x.name in have), None)


def may(ob) -> bool:
    """Can this object be ticked at all: a part, a sub-assembly, a prop, any mesh – no water, ground, camera."""
    if ob is None or ob.get(TAG) is not None or maker_water.is_water(ob):
        return False
    if ob.name.startswith("FR ") and not ob.get(build.PROP_KIND):
        return False
    return ob.type == "MESH" or bool(ob.get(build.PROP_KIND)) or bool(len(ob.children))


def shown_name(ob) -> str:
    return str(ob.get(build.PROP_NAME) or ob.name)


def add(scene, obs) -> list:
    """Ticks ``obs`` (those whose sub-assembly is ticked already are left); returns the ones that were added."""
    got = []
    for ob in obs:
        if may(ob) and ticked(scene, ob) is None:
            settings(scene).parts.add().part = ob
            got.append(ob)
    for ob in got:                                  # a part whose sub-assembly was ticked with it needs no tick
        below = next((x for x in list(_above(ob))[1:] if x in got), None)
        if below is not None:
            _drop(scene, {ob.name})
    if got:
        soon(scene)
    return [ob for ob in got if ticked(scene, ob) is not None]


def _drop(scene, names) -> None:
    ps = settings(scene).parts
    for i in reversed(range(len(ps))):
        if ps[i].part is None or ps[i].part.name in names:
            ps.remove(i)


def remove(scene, obs) -> None:
    """Takes the tick off ``obs``, or off the sub-assembly it was given to."""
    names = {x.name for x in (ticked(scene, ob) for ob in obs) if x is not None}
    _drop(scene, names)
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
    from . import decals
    if node.get(build.PROP_KIND):
        obs = [node] + list(logic.cached_tree(scene).descendants(node))
    else:
        obs, todo = [], [node]
        while todo:
            o = todo.pop()
            obs.append(o)
            todo += below.children(o) if below is not None else o.children
    return [o for o in obs if o.type == "MESH" and o.data is not None and not o.get(build.PROP_EXCLUDED)
            and o.get(decals.PROP_KEY) is None and o.get(TAG) is None]


def _shape(ob, dg):
    """(points, triangles) as drawn, in the object's own coordinates: with its modifiers when it is shown."""
    ev = me = None
    if any(m.show_viewport for m in ob.modifiers) and not ob.hide_viewport:
        try:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
        except RuntimeError:
            ev = me = None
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
                w = (ax.get(side) or {}).get("wheel") if isinstance(ax.get(side), dict) else None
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


def _gather(scene, rt) -> list:
    """Every part below a tick, with its shape (kept by what it is, so four equal wheels are one)."""
    from . import tree_maps
    dg = bpy.context.evaluated_depsgraph_get() if bpy.context.scene == scene else None
    below = tree_maps.Maps()
    wheels = _wheels(scene)
    seen, obs = set(), []
    for node in nodes(scene):
        got = [o for o in meshes_of(scene, node, below) if o.name not in seen]
        if len(got) > MOST_READ:
            size = {o.name: max(o.dimensions) for o in got}
            got = sorted(got, key=lambda o: (-size[o.name], o.name))[:MOST_READ]
            rt.left.append(f"'{shown_name(node)}': its {MOST_READ} largest parts are looked at")
        seen |= {o.name for o in got}
        obs += got
    out, used = [], {}
    for ob in obs:
        if dg is not None:
            V, T = _shape(ob, dg)
        else:
            me = ob.data
            V, T = np.empty(len(me.vertices) * 3, F), np.empty(len(me.loop_triangles) * 3, np.int32)
            me.vertices.foreach_get("co", V)
            me.loop_triangles.foreach_get("vertices", T)
            V, T = V.reshape(-1, 3), T.reshape(-1, 3)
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
        lo, hi = X[ok].min(0).astype(float), X[ok].max(0).astype(float)
        size = np.sort((hi - lo) * np.abs(np.array(ob.matrix_world.to_scale())))
        if size[1] < SMALLEST:
            rt.why[ob.name] = f"'{shown_name(ob)}' is too thin to move the water"
            continue
        out.append(Part(ob, th, lo, hi))
    _THINGS.clear()
    _THINGS.update(used)
    return out


# ---------------------------------------------------------------------------------------------------- where they are

def _hidden(ob) -> bool:
    from . import fade
    return bool(ob.hide_render) or (float(ob.get(fade.FADE, 0.0) or 0.0) > 0.5 and not ob.get(fade.XRAY, 0.0))


def now_of(rt) -> list | None:
    """Every part's place now (None: hidden or faded away). None altogether: a part is gone – look again."""
    out = []
    try:
        for p in rt.parts:
            out.append(None if _hidden(p.ob) else np.array(logic.world(p.ob), np.float64))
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


def _signature(scene, rt, chain, moving: bool) -> str:
    """Changes when the movement may have changed; names do not count (a part renamed is the same part)."""
    from . import fade, machining as M
    h = hashlib.blake2b(digest_size=16)
    h.update(f"{scene.frame_start}:{scene.frame_end}:{moving}".encode())
    num = {o.name: i for i, o in enumerate(chain)} if not moving else {}
    for p in rt.parts:
        h.update(M._mat_bytes(p.lo.reshape(1, 3)) + M._mat_bytes(p.hi.reshape(1, 3)))
    if not moving:
        for p in rt.parts:
            h.update(M._mat_bytes(logic.world(p.ob)) + str(_hidden(p.ob)).encode())
        return h.hexdigest()
    order = sorted(chain, key=lambda o: (o.session_uid))
    num = {o.name: i for i, o in enumerate(order)}
    for o in order:
        h.update(f"o{num.get(o.parent.name, -1) if o.parent else -1}".encode())
        h.update(M._mat_bytes(o.matrix_parent_inverse))
        fcs = M._fcurves(o)
        for fc in fcs:
            M._hash_fcurve(h, fc)
            h.update(str(fc.mute).encode())
        ad = o.animation_data
        for fc in (ad.drivers if ad is not None else ()):
            dr = fc.driver
            h.update(f"{fc.data_path}[{fc.array_index}]{dr.type}{dr.expression}{fc.mute}".encode())
            for v in dr.variables:
                h.update(repr([(num.get(getattr(tg.id, "name", ""), -2), tg.data_path, tg.transform_type)
                               for tg in v.targets]).encode())
        for c in o.constraints:
            t = getattr(c, "target", None)
            h.update(f"{c.type}{round(c.influence, 6)}{c.mute}{num.get(t.name, -2) if t is not None else -1}".encode())
        if not fcs:                                     # (keyed: its place is only the frame shown)
            h.update(M._mat_bytes(o.matrix_basis))
        if "fr_value" in o and not any(fc.data_path == '["fr_value"]' for fc in fcs) and not (
                ad is not None and any(fc.data_path == '["fr_value"]' for fc in ad.drivers)):
            h.update(f"v{round(float(o['fr_value']), 9)}".encode())
    for p in rt.parts:
        h.update(f"{num.get(p.ob.name)}{_hidden(p.ob) if not _shown_curves(p.ob) else ''}".encode())
        h.update(str(bool(p.ob.get(fade.XRAY, 0.0))).encode())
    return h.hexdigest()


def _shown_curves(ob) -> list:
    from . import fade, machining as M
    return [fc for fc in M._fcurves(ob) if fc.data_path == "hide_render" or fc.data_path == f'["{fade.FADE}"]']


def _shown_at(ob, frames) -> np.ndarray:
    """(frames,): is the part there? Hidden or faded out (not to X-ray): it moves no water."""
    from . import fade
    curves = {fc.data_path: fc for fc in _shown_curves(ob) if not fc.mute}
    out = np.ones(len(frames), bool)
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
    first, last = int(scene.frame_start), int(max(scene.frame_start, scene.frame_end))
    n = last - first + 1
    frames = list(range(first, last + 1))
    rt.first = first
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
            M[~_shown_at(p.ob, frames)] = np.nan
            p.path = M
        return
    for p in rt.parts:
        M = np.array(logic.world(p.ob), float)
        if _shown_curves(p.ob):
            A = np.repeat(M[None], n, 0)
            A[~_shown_at(p.ob, frames)] = np.nan
            p.path = A
        else:
            p.path = (np.full((4, 4), np.nan) if _hidden(p.ob) else M)[None]


# ---------------------------------------------------------------------------------------------------- the plan

def _card(scene, rt) -> bool:
    """On the graphics card or the processor. A background run takes what the view had, so the picture is the same."""
    from . import moving_water_gpu as G
    if rt.card is None:
        want = _laid(scene).get("card")
        if bpy.app.background:
            if want:
                try:
                    import gpu
                    gpu.init()
                except Exception:  # noqa: BLE001 - no graphics here: the processor
                    pass
            rt.card = bool(want) and _ready(G)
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
    body = maker_water.water(scene).body(win.body)
    kw = _choices(scene)
    key = (win.rect, win.dx, tuple(kw.items()), bool(rt.card))
    for a in old:
        if a.body is body and getattr(a, "key", None) == key:
            a.win = win
            return a
    patch = MW.lay(maker_terrain.current(scene), maker_water.water(scene), win.body, win.rect, win.dx,
                   cls=G.CardPatch if rt.card else MW.Patch, **kw)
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
    path = {rt.first + k: [p.at(k) for p in ps] for k in range(steps)}
    if a.film is None or len(a.film.things) != len(things) or any(x is not y for x, y in zip(a.film.things, things)):
        bed = _bed(scene, a.patch)
        a.film = MW.Film(a.patch, things, None, keep_mb=KEEP_MB / max(n, 1), ground=getattr(bed, "ground", None),
                         cloud=getattr(bed, "cloud", None))
        a.film.set_path(path)
        a.reach = None
        return
    a.film.keep_mb = KEEP_MB / max(n, 1)
    first = a.film.set_path(path)
    if first is not None and a.reach is not None:
        a.reach = None if first <= rt.first else min(a.reach, first - 1)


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
    if not _on(scene):
        _empty(scene, rt)
        return
    t = maker_terrain.current(scene)
    w = maker_water.water(scene) if t is not None else None
    rt.parts = _gather(scene, rt)
    waters = P.Waters(t, w) if t is not None else None
    if waters is None or not waters.bodies or not rt.parts:
        for p in rt.parts:
            rt.why[p.ob.name] = P.none_words(shown_name(p.ob), "")
        parts = rt.parts
        _empty(scene, rt)
        rt.parts = parts
        rt.now = now_of(rt)
        rt.sig = None
        return
    chain = _movers([p.ob for p in rt.parts])
    moving = _moves(chain)
    sig = _signature(scene, rt, chain, moving)
    if sig != rt.sig or len(rt.paths) != len(rt.parts):
        frames = max(scene.frame_end - scene.frame_start, 0) + 1
        guess = (rt.ms or 2.0 + 0.0015 * len(bpy.data.objects)) * frames / 1000
        if not moving or read or (read is None and guess < READ_BY_ITSELF and not bpy.app.background):
            _read(scene, rt, moving)
            rt.sig, rt.stale, rt.paths = sig, False, [p.path for p in rt.parts]
        else:
            rt.stale = True
    else:
        rt.stale = False
    for i, p in enumerate(rt.parts):                    # (the same movement: the places read before)
        if p.path is None:
            p.path = rt.paths[i] if len(rt.paths) == len(rt.parts) else np.array(logic.world(p.ob), float)[None]
    boxes = [(shown_name(p.ob), P.boxes_of(p.lo, p.hi, p.path)) for p in rt.parts]
    s = settings(scene)
    card = _card(scene, rt)
    fine = CELLS.get(s.cells, 0.0)
    laid = _laid(scene)
    if bpy.app.background and laid.get("card") and not card and fine <= 0:
        rt.left.append("The graphics card cannot be used here: the processor works the same water out, more slowly")
    wins, no = P.windows(waters, boxes, fine, DOWNSTREAM.get(s.down, 0.0), card, _before(scene, rt))
    for k, why in no.items():
        rt.why[rt.parts[k].ob.name] = P.none_words(shown_name(rt.parts[k].ob), why)
    old, areas = rt.areas, []
    for win in wins:
        try:
            a = _lay(scene, rt, win, old)
        except W.WaterError as exc:
            rt.left.append(str(exc))
            continue
        ks = win.parts
        if len(ks) > MOST_THINGS:
            ks = sorted(sorted(ks, key=lambda k: -float(np.prod(rt.parts[k].hi - rt.parts[k].lo)))[:MOST_THINGS])
            rt.left.append(f"{P.title(win.body)}: only the {MOST_THINGS} largest of {len(win.parts)} parts move the water")
        a.things = ks
        areas.append(a)
        rt.left += win.left
    for a in areas:
        _film(scene, a, rt, len(areas))
        if a.pic is None:                               # the old picture stays until the new one is there
            o = next((o for o in old if o.win.body == a.win.body and o.rect == a.rect and o.patch.dx == a.patch.dx
                      and o.body is a.body and o.pic is not None), None)
            a.pic, a.at = (o.pic, None) if o is not None else (None, None)
        elif first_changed(a):
            a.at = None
    rt.areas = areas
    text = json.dumps({"card": bool(card), "rects": [[a.win.body, *(round(v, 6) for v in a.win.rect), round(a.win.dx, 9)]
                                                     for a in areas]}, separators=(",", ":"))
    if s.laid != text:
        s.laid = text
    rt.now = now_of(rt)
    if rt.mode != "film":
        rt.mode = "film" if _same(rt.now, _film_now(scene, rt)) else "held"
    for bid in {b for b in rt.drawn} - {a.win.body for a in areas}:
        _write(scene, rt, bid)
    for a in areas:
        _sheet(scene, a.win.body)
    if areas:
        _spray_object(scene)
    TIMES["plan"] = time.perf_counter() - t0


def first_changed(a) -> bool:
    """Is the drawn picture out of date (its frame is no longer worked out)?"""
    return a.at is not None and (a.reach is None or a.at > a.reach)


def _film_now(scene, rt) -> list:
    k = int(scene.frame_current) - rt.first
    return [p.at(k) for p in rt.parts]


def _empty(scene, rt) -> None:
    """No water moves: every river is whole again (the objects stay, empty: a live update never removes one)."""
    rt.areas, rt.parts, rt.mode, rt.now = [], [], "film", None
    for bid in list(rt.drawn):
        _write(scene, rt, bid)
    _write_spray(scene, rt)


def sweep(scene) -> None:
    """In a button's own undo step: the objects of a scene where nothing moves water any more are taken away."""
    if _on(scene):
        return
    gone = list(objects(scene).values())
    meshes = [o.data for o in gone]
    if gone:
        bpy.data.batch_remove(gone)
    for ids in (meshes, bpy.data.node_groups, bpy.data.materials):      # (the drops' nodes hold their material)
        rest = [d for d in ids if d.users == 0 and (ids is meshes or d.get(TAG) is not None)]
        if rest:
            bpy.data.batch_remove(rest)
    settings(scene).laid = ""


# ---------------------------------------------------------------------------------------------------- what is drawn

def objects(scene) -> dict:
    """{water id or "spray": the object that draws it}."""
    c = maker_water.collection(scene)
    return {str(o[TAG]): o for o in c.objects if o.get(TAG) is not None} if c is not None else {}


def _make(scene, key: str, name: str):
    c = maker_water.collection(scene)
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
    _give_look(scene, ob, bid)
    return ob


def _give_look(scene, ob, bid: str) -> None:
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
        ob = _make(scene, "spray", f"{NAME} drops")
        L.drops(ob)
    return ob


# What a material reads, two numbers a layer, on **UV layers**: writing any other attribute makes Blender 5.2.3 go over every
# object of the scene again (11,500 objects: +80 ms a picture; a UV layer and ``vertices`` "co": as a moved object, +12 ms).
# Each costs ~1 ms a picture (23,000 cells), so only what the look reads is written; 0862c adds ("fr_sc", "stir", "cloud"),
# ("fr_c1", "c1", None), ("fr_c2", "c2", None), ("fr_mix", "mix", None) – ``_pair`` knows them all.
LAYERS = (("fr_df", "depth", "foam"),)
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
    me = ob.data
    if not here:
        if len(me.vertices):
            me.clear_geometry()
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
        co[i:i + len(used), :2] = xy
        co[i:i + len(used), 2] = a.pic["z"].reshape(-1)[used]
        i += len(used)
    if old is None or old[2] != made or len(me.vertices) != n:
        _topology(scene, me, here, n, bid)
    me.vertices.foreach_set("co", co.reshape(-1))
    for name, one, two in LAYERS:
        A = np.concatenate([_pair(a, one, two)[a.grid()[2].reshape(-1)] for a in here])
        me.uv_layers[name].uv.foreach_set("vector", A.reshape(-1))
    rt.drawn[bid] = (body, rects, made)
    if old is None or old[0] is not body or old[1] != rects:
        maker_water.cut(scene, bid)
    return True


def _pair(a, one: str, two: str | None) -> np.ndarray:
    """Two numbers of the picture on every point used, (n, 2)."""
    used = a.grid()[0]
    if one == "mix":
        return np.full((len(used), 2), a.pic["mix"], F)
    X = np.asarray(a.pic[one], F)
    if two is None:
        return X.reshape(-1, 2)[used]
    return np.stack([X.reshape(-1)[used], np.asarray(a.pic[two], F).reshape(-1)[used]], 1)


def _whole(scene, rt, bid: str) -> None:
    if rt.drawn.pop(bid, None) is not None:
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
    n = sum(len(s[2]) for s in sp)
    me = ob.data
    room = len(me.vertices) // 3
    if not n and not room:
        return
    if n > room or room > 4 * n + 4 * DROPS:
        room = (n // DROPS + 1) * DROPS
        me.clear_geometry()
        me.vertices.add(3 * room)
    X = np.zeros((3 * room, 3), F)                      # three points a drop: its place, its speed, its size (0: none)
    if n:
        X[:n] = np.concatenate([s[0] for s in sp])
        X[room:room + n] = np.concatenate([s[1] for s in sp])
        X[2 * room:2 * room + n, 0] = np.concatenate([s[2] for s in sp])
    me.vertices.foreach_set("co", X.reshape(-1))


def _draw(scene, rt, which=None) -> None:
    """The areas' pictures into their meshes (``which``: only these waters)."""
    t0 = time.perf_counter()
    with live_made.updating():
        for bid in sorted({a.win.body for a in rt.areas} if which is None else which):
            _write(scene, rt, bid)
        _write_spray(scene, rt)
    TIMES["draw"] = time.perf_counter() - t0


# ---------------------------------------------------------------------------------------------------- a film's frames

def _reached(a, f: int) -> None:
    a.reach = f if a.reach is None else max(a.reach, f)


def _show(scene, rt, seconds: float) -> bool:
    """The frame shown now: worked out as far as ``seconds`` allow, drawn where it is there. True = all there."""
    f = int(scene.frame_current)
    here, done = set(), True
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
        a.pic, a.at, a.live = a.patch.picture(), g, False
        here.add(a.win.body)
    if here:
        _draw(scene, rt, here)
    return done


def frames(scene) -> tuple:
    """(pictures worked out, pictures of the film), over all windows together."""
    rt = _RT.get(scene.name)
    if rt is None or not rt.areas:
        return 0, 0
    n = max(int(scene.frame_end) - rt.first, 0) + 1
    got = min((0 if a.reach is None else min(a.reach - rt.first + 1, n)) for a in rt.areas)
    return got, n


def _ahead(scene, rt) -> bool:
    """One bite of the film ahead of the frame shown. True = nothing left to do."""
    last = max(int(scene.frame_end), rt.first)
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
    waters = P.Waters(maker_terrain.current(scene), maker_water.water(scene))
    boxes = [P.boxes_of(p.lo, p.hi, np.full((1, 4, 4), np.nan) if m is None else m[None]) for p, m in zip(rt.parts, mats)]
    for k, B in enumerate(boxes):
        for b in waters.bodies:
            if not waters.touches(b, B)[0]:
                continue
            x0, y0, _z0, x1, y1, _z1 = B[0]
            room = [a for a in rt.areas if a.win.body == b.id and k in a.things and x0 > a.rect[0] + 1.0
                    and y0 > a.rect[1] + 1.0 and x1 < a.rect[2] - 1.0 and y1 < a.rect[3] - 1.0]
            shore = waters.trim(b, P._clip((x0 - 1, y0 - 1, x1 + 1, y1 + 1), P._grow(waters.box(b), P.SHORE)))
            if not room and not any(a.win.body == b.id and k in a.things and P._inside(shore, a.rect) for a in rt.areas):
                s = settings(scene)
                return P.windows(waters, [(p.thing.name, B2) for p, B2 in zip(rt.parts, boxes)], CELLS.get(s.cells, 0.0),
                                 DOWNSTREAM.get(s.down, 0.0), bool(rt.card),
                                 [(a.win.body, a.win.rect, a.win.dx) for a in rt.areas])[0]
    return None


def _live(scene, rt) -> float | None:
    """One picture of the water while a part is moved by hand; None = calm."""
    t0 = time.perf_counter()
    mats = now_of(rt)
    if mats is None:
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
            a.things = win.parts[:MOST_THINGS]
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
    film = _film_now(scene, rt)
    here = set()
    for a in rt.areas:
        moved = not a.live and (a.film is None or any(not _same([mats[k]], [film[k]]) for k in a.things))
        if not (a.live or moved):
            continue
        things = [(rt.parts[k].thing, mats[k]) for k in a.things]
        if not a.live:
            f = max(int(scene.frame_current), rt.first)
            if a.film is not None and a.at == f and a.film.todo(f) == 0 and len(a.film.things) == len(things):
                a.film.work(f)                          # (from the water the frame shows)
            else:
                a.patch.start(things)
            a.live = True
        bed = _bed(scene, a.patch)
        if bed is None:
            a.patch.frame(things)
        else:
            a.patch.frame(things, bed=bed.ground(None), cloud=bed.cloud(None))
        a.pic, a.at = a.patch.picture(), None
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
        return None
    if _playing():
        return 0.2
    if rt.mode == "film" and not _show(scene, rt, BITE):
        _redraw()
        return 0.005
    done = _ahead(scene, rt)
    if done or time.perf_counter() - _PANEL_AT[0] > 0.4:
        _PANEL_AT[0] = time.perf_counter()
        _redraw(True)
    return None if done else 0.008


# ---------------------------------------------------------------------------------------------------- renders

def prepare(scene, progress=None) -> None:
    """Before a render or a video: the movement read, the windows laid, the frame shown now worked out. From then on the
    frame handler works every frame out to the end (a background Blender)."""
    if not _on(scene):
        return
    rt = runtime(scene)
    if progress is not None:
        progress(0, "The water that moves round things")
    plan(scene, read=True)
    sync(scene)


def sync(scene) -> None:
    """The frame shown now, worked out to the end and drawn (a still picture, one picture of Quick look)."""
    if not _on(scene) or _held_back():
        return
    rt = runtime(scene)
    if rt.dirty or rt.stale:
        plan(scene, read=True)
    if rt.mode == "live":
        return                                          # (the picture by hand is the picture)
    if rt.mode == "held" and any(a.pic is not None for a in rt.areas):
        return
    rt.mode = "film"
    _show(scene, rt, math.inf)


def after_build(scene) -> list:
    """Build is ready: the new movement is read with it (the frames are stepped through here, not later). Returns what is
    left out, for Build's own notes."""
    if not _on(scene):
        return []
    rt = runtime(scene)
    rt.paused = False
    with live_made.updating():
        plan(scene, read=True)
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
        if rt.dirty or not (depsgraph.id_type_updated("OBJECT") or depsgraph.id_type_updated("SCENE")):
            return
        if _playing():
            return
        if rt.first != int(scene.frame_start) or rt.areas and _choices(scene) != dict(rt.areas[0].key[2]):
            soon(scene)
            return
        mats = now_of(rt)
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
    rt.drawn, rt.mode = {}, "film"
    for a in rt.areas:
        a.live = False
        a.at = None
    rt.dirty, rt.due = True, 0.0
    wake(scene)


@persistent
def _on_undo_post(*_args):
    for rt in _RT.values():                             # (every object and mesh known here is another one now)
        rt.drawn, rt.parts, rt.now, rt.dirty, rt.due = {}, [], None, True, 0.0
        rt.mode = "film"


def on_water(scene, ids) -> None:
    """``maker_water.CHANGED``: these waters were written again. A changed one lies whole until its new film is there."""
    rt = _RT.get(scene.name)
    if rt is None:
        if _on(scene):
            soon(scene)
        return
    w = maker_water.water(scene)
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
    soon(scene, 0.05)


@persistent
def save_pre(*_args) -> None:
    """The water is worked out, not saved: its meshes are emptied."""
    for sc in bpy.data.scenes:
        if not hasattr(sc, "fresing"):
            continue
        for ob in objects(sc).values():
            if len(ob.data.vertices):
                ob.data.clear_geometry()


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
    _RT.clear()
    _THINGS.clear()
    _SAID.clear()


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


def unregister():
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
    w = maker_water.water(scene) if maker_terrain.collection(scene) is not None else None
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
    key = (scene.name, ob.name, STATS["plans"], len(rt.areas) if rt is not None else -1, rt is not None and rt.dirty)
    if _SAID.get("moves") != key:                       # (a panel asks at every redraw: a whole model is walked once)
        names = {o.name for o in meshes_of(scene, ob)} if rt is not None else set()
        waters = sorted({P.title(a.win.body) for a in (rt.areas if rt is not None else ())
                         for k in a.things if k < len(rt.parts) and _name(rt.parts[k].ob) in names})
        why = next((rt.why[n] for n in sorted(names) if n in rt.why), "") if rt is not None else ""
        _SAID.update(moves=key, waters=waters, why=why)
    waters, why = _SAID["waters"], _SAID["why"]
    if waters:
        by = "" if top == ob else f" (with '{shown_name(top)}')"
        return f"Moves {' and '.join(waters)}{by}", "CHECKMARK", False
    if why:
        return why, "ERROR", False
    return ("Looking for the water…" if rt is None or rt.dirty else "Reaches no water in this film"), "INFO", True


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
