"""Where the detailed ocean floor stays free (task 0866c): under the cables and round every part that stands on it.

``ocean_floor.refresh_ways`` asks :func:`part_ways` and :func:`cable_ways`; the stones themselves never move.

- **No animation built:** the parts where they stand now (on a still sea). Only parts lower than the tallest thing on this
  floor (``core.ocean_floor.tallest``) are looked at closely; the same parts at the same places = the answer kept.
- **Built:** the whole film, read once at the end of Build (:class:`Film`): where everything that moves is at up to
  :data:`COARSE` moments, and more of them (up to :data:`MOST`) only where a part comes near the bed. The same ways at every
  frame, so nothing appears or goes while it plays. Kept for the session only; an opened project keeps the ways it was saved
  with until the next Build.
- :func:`touch` = "something may have been moved": the floor is read again a moment after the last call, never at every
  mouse move. Called after Place, a drag's release, Stop, an undo."""

from __future__ import annotations

import math

import bpy
import numpy as np

from ..core import ocean_floor as F
from . import build

COARSE = 60                                 # moments of the film read at least (all of them in a short one)
MOST = 240                                  # ... and at most
STRIDE = 0.5                                # m: near the bed a part goes at most this far between two moments
UNDER = 0.35                                # m: this far down in the bed counts as standing on it
WAIT = 0.25                                 # s without another move before the floor follows
_STATE = {"film": None, "live": None, "names": set()}


def forget() -> None:
    _STATE.update(film=None, live=None)


# ---- the parts ----------------------------------------------------------------------------------------------------------


def _skipped(scene) -> set:
    from . import paths_sea
    its = paths_sea.sea_cables(scene)
    return {it.part for it in its if it.part is not None} | {p.part for it in its for r in it.riders for p in r.parts
                                                             if p.part is not None}


def _parts(scene, among=None) -> list:
    """The model's parts and the props that are shown (``among``: only of these objects)."""
    from . import surroundings
    skip = _skipped(scene)
    out = []
    for ob in scene.objects if among is None else among:
        if ob.type != "MESH" or ob.get(build.PROP_KIND) != "part" and not ob.get(surroundings.PROP_TAG):
            continue
        if ob in skip or ob.get(build.PROP_EXCLUDED) or (ob.hide_render and not ob.get("fr_anim_hide")) or ob.data is None:
            continue
        out.append(ob)
    return out


def _boxes(obs) -> np.ndarray:
    """(n, 8, 4) the corners of the parts' own boxes, a 1 behind each."""
    out = np.ones((len(obs), 8, 4))
    for i, ob in enumerate(obs):
        out[i, :, :3] = [tuple(c) for c in ob.bound_box]
    return out


def _tall(scene) -> float:
    s = scene.fresing
    return F.tallest(F.FLOORS[s.sea_floor_kind], float(s.sea_depth), float(s.sea_floor_much), bool(s.sea_floor_left))


def _shape(ob, cache: dict) -> tuple:
    me = ob.data
    got = cache.get(me.name)
    if got is None:
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        ed = np.empty(len(me.edges) * 2, np.int32)
        me.edges.foreach_get("vertices", ed)
        got = cache[me.name] = (co.reshape(-1, 3).astype(float), ed.reshape(-1, 2))
    return got


def _slice(shape, mw, lo: float, hi: float):
    """The outline (seen from above) of what a part has between the heights ``lo`` and ``hi``, None when nothing."""
    w = shape[0] @ mw[:3, :3].T + mw[:3, 3]
    z = w[:, 2]
    pts = [w[(z >= lo) & (z <= hi)][:, :2]]
    a, b = shape[1][:, 0], shape[1][:, 1]
    for at in (lo, hi):
        cross = (z[a] - at) * (z[b] - at) < 0.0
        if np.any(cross):
            p, q = w[a[cross]], w[b[cross]]
            t = ((at - p[:, 2]) / (q[:, 2] - p[:, 2]))[:, None]
            pts.append((p + (q - p) * t)[:, :2])
    pts = np.concatenate(pts)
    return F.outline(pts) if len(pts) else None


def _standing(shape, mw, bed_z: float, tall: float, slide, length: float) -> list:
    """The ways of a part that stands there."""
    whole = _slice(shape, mw, bed_z - UNDER, bed_z + tall)
    if whole is None:
        return []
    foot = _slice(shape, mw, bed_z - UNDER, bed_z + UNDER)
    below = bed_z - float((shape[0] @ mw[2, :3]).min() + mw[2, 3])
    if foot is None:
        return [F.part_way(whole, 0.0, slide, length)]
    way = F.part_way(foot, below, slide, length)
    if F.inside(whole, way.points):
        return [way]
    if way.scour > 0:                               # (the hollow is the pile's own; what is wider above it: only free)
        return [way, F.part_way(whole, 0.0, slide, length)]
    return [F.part_way(whole, below, slide, length)]


def _near(corners, bed_z: float, tall: float, centre, reach: float) -> np.ndarray:
    """Which of the boxes (…, 8, 3) come near the bed inside the window."""
    lo, hi = corners.min(-2), corners.max(-2)
    return ((lo[..., 2] <= bed_z + tall) & (hi[..., 2] >= bed_z - UNDER)
            & np.all(lo[..., :2] <= centre[:2] + reach, axis=-1) & np.all(hi[..., :2] >= centre[:2] - reach, axis=-1))


def _low(scene, bed_z: float, tall: float, centre, reach: float):
    """The objects that can be near the bed, found without looking at each one (100 ms in a model of 11,000 parts); None when
    the vessel, a lift or the water moves something: then every part is asked where it stands without that."""
    from . import vessel_motion
    if vessel_motion.rig("pivot") is not None or any(True for _c in vessel_motion._constraints(scene, floats=True)):
        return None
    obs = scene.objects
    n = len(obs)
    M, box = np.empty(16 * n, np.float32), np.empty(24 * n, np.float32)
    off, gone = np.empty(n, bool), np.empty(n, bool)
    obs.foreach_get("matrix_world", M)
    obs.foreach_get("bound_box", box)
    obs.foreach_get("hide_viewport", off)
    obs.foreach_get("hide_render", gone)
    corners = np.ones((n, 8, 4), np.float32)
    corners[..., :3] = box.reshape(n, 8, 3)
    near = _near((corners @ M.reshape(n, 4, 4))[..., :3], bed_z, tall + 0.01, centre, reach + 0.01)
    want = (near & ~gone) | (off & ~gone)           # (disabled in the view, still in a render: its place is not this one)
    return [ob for ob, w in zip(obs, want.tolist()) if w]


def _still_places(obs) -> np.ndarray:
    """(n, 4, 4) where the parts stand on a still sea, not lifted: without what the vessel adds (asked once for all parts of
    one parent; nothing is muted, nothing is updated)."""
    from . import flex, vessel_motion
    out = np.empty((len(obs), 4, 4))
    memo: dict = {}
    for i, ob in enumerate(obs):
        out[i] = flex._world(ob)
        key = ob.parent.name if ob.parent is not None and not len(ob.constraints) else (ob.name,)
        inv = memo.get(key)
        if inv is None:
            inv = memo[key] = np.linalg.inv(np.array(vessel_motion.moved(ob), float))
        out[i] = inv @ out[i]
    return out


def part_ways(scene, centre, length: float, slide):
    """The ways of what stands on the bed or passes over it (``centre``: x, y and the bed's height). None: an animation is
    built and this session has not read it."""
    tall, bed_z = _tall(scene), float(centre[2])
    reach = length                                  # (0.6 x both sides of the window: past its corners)
    ask = (tuple(np.round(centre, 4)), round(length, 3), round(tall, 3), slide)
    if scene.fresing.anim_baked:
        film = _film(scene)
        if film is None:
            return None
        shown = [ob.name for ob in _parts(scene)]
        if shown != film.parts:                     # (a part hidden, shown or taken away since)
            film = _STATE["film"] = Film(scene)
        if film.ways is None or film.ways[0] != ask:
            film.ways = (ask, F.merged(film.part_ways(scene, bed_z, tall, centre, reach, slide, length)))
        return film.ways[1]
    obs = _parts(scene, _low(scene, bed_z, tall, centre, reach))
    if not obs:
        return []
    M = _still_places(obs)
    at = np.nonzero(_near((_boxes(obs) @ np.swapaxes(M, 1, 2))[..., :3], bed_z, tall, centre, reach))[0]
    key = (scene.name, ask, [(obs[i].name, build.mesh_id(obs[i].data), np.round(M[i], 5).tobytes()) for i in at])
    if _STATE["live"] is not None and _STATE["live"][0] == key:
        return _STATE["live"][1]
    cache: dict = {}
    ways = F.merged([w for i in at for w in _standing(_shape(obs[i], cache), M[i], bed_z, tall, slide, length)])
    _STATE["live"] = (key, ways)
    return ways


# ---- the film -----------------------------------------------------------------------------------------------------------

_MOVES = ("location", "rotation", "scale", "delta_")


def _moves(ob) -> bool:
    """Something may move this object while the film plays."""
    if any(not c.mute for c in ob.constraints):
        return True
    ad = ob.animation_data
    if ad is None:
        return False
    if any(d.data_path.startswith(_MOVES) for d in ad.drivers):
        return True
    if ad.action is None:
        return False
    from . import animation
    bag = animation._bag(ob)
    return bag is None or any(c.data_path.startswith(_MOVES) for c in bag.fcurves)


class Film:
    """Where everything that moves is, at some moments of the built animation (read when asked, each once)."""

    def __init__(self, scene):
        self.key = _film_key(scene)
        self.first, self.end = int(scene.frame_start), int(max(scene.frame_start, scene.frame_end))
        self.at: dict = {}                          # frame -> (cars, 4, 4)
        self.hidden: dict = {}                      # frame -> the parts not in the picture
        self.cars: list = []                        # what moves by itself (names)
        self.ways = None
        known: dict = {}

        def car(ob) -> int:
            if ob is None:
                return -1
            k = known.get(ob.name)
            if k is None:
                if _moves(ob):
                    k = len(self.cars)
                    self.cars.append(ob.name)
                else:
                    k = car(build.above(ob))
                known[ob.name] = k
            return k
        obs = _parts(scene)
        self.parts = [ob.name for ob in obs]
        self.of = np.array([car(ob) for ob in obs], int)
        self.cable = {ob.name: car(ob) for ob in _skipped(scene)}
        self.shy = [ob.name for ob in obs if ob.get("fr_anim_hide")]

    def coarse(self, scene) -> list:
        """The moments read first: evenly over the film, and where the joints have their keys (a short dip to the bed)."""
        from . import animation
        n = self.end - self.first + 1
        out = {int(round(f)) for f in np.linspace(self.first, self.end, min(n, COARSE))}
        keys: set = set()
        for j in scene.fresing.joints:
            bag = animation._bag(j.motion) if j.motion is not None else None
            for c in bag.fcurves if bag is not None else ():
                if len(c.keyframe_points) <= COARSE:
                    keys |= {int(round(p.co[0])) for p in c.keyframe_points}
        keys = sorted(k for k in keys if self.first <= k <= self.end)
        return sorted(out | set(keys[::len(keys) // COARSE + 1]))

    def read(self, scene, frames) -> None:
        todo = [f for f in sorted(set(frames)) if f not in self.at]
        if not todo:
            return
        from . import clash, flex
        cars = [scene.objects.get(n) for n in self.cars]
        shy = [ob for ob in (scene.objects.get(n) for n in self.shy) if ob is not None]
        here = (scene.frame_current, scene.frame_subframe)
        try:
            with clash._Guard():
                for f in todo:
                    scene.frame_set(f)
                    self.at[f] = np.array([np.array(flex._world(ob) if ob is not None else np.eye(4), float)
                                           for ob in cars]).reshape(-1, 4, 4)
                    self.hidden[f] = {ob.name for ob in shy if ob.hide_render}
        finally:
            scene.frame_set(here[0], subframe=here[1])

    def part_ways(self, scene, bed_z: float, tall: float, centre, reach: float, slide, length: float) -> list:
        """The ways of the parts over the whole film: those that stand still as they stand, the others all along their way."""
        from . import flex
        from .logic import world                    # (a part disabled in the view is not worked out by Blender)
        by = {ob.name: ob for ob in _parts(scene)}
        keep = [i for i, n in enumerate(self.parts) if n in by]
        obs = [by[self.parts[i]] for i in keep]
        if not obs:
            return []
        of = self.of[keep]
        corners, cache, out = _boxes(obs), {}, []
        if np.any(of >= 0):
            self.read(scene, self.coarse(scene))
        W = np.array([np.array(world(ob), float) for ob in obs])
        now = {k: np.linalg.inv(np.array(flex._world(scene.objects[self.cars[k]]), float)) for k in set(of[of >= 0].tolist())}
        rel = np.array([now[k] @ W[i] if k >= 0 else W[i] for i, k in enumerate(of)])
        # what no moment moves stands still
        frames = sorted(self.at)
        turn = np.array([self.at[f] for f in frames]) if frames else np.empty((0, len(self.cars), 4, 4))
        goes = np.array([len(turn) and float(np.abs(turn[:, k] - turn[0, k]).max()) > 1e-4 for k in range(len(self.cars))], bool)
        moving = np.array([k >= 0 and goes[k] for k in of], bool)
        for i in np.nonzero(~moving)[0]:
            m = W[i] if of[i] < 0 else turn[0, of[i]] @ rel[i]
            if _near((corners[i] @ m.T)[..., :3], bed_z, tall, centre, reach):
                out += _standing(_shape(obs[i], cache), m, bed_z, tall, slide, length)
        if not moving.any():
            return out
        idx = np.nonzero(moving)[0]
        own = np.einsum("nij,ncj->nci", rel[idx], corners[idx])              # the boxes as they ride on their cars

        def placed(f):
            return np.einsum("nij,ncj->nci", self.at[f][of[idx]], own)[..., :3]
        where = {f: placed(f) for f in frames}
        while len(self.at) < MOST:                 # more moments where something comes near the bed
            more = []
            for a, b in zip(frames, frames[1:]):
                if b - a < 2:
                    continue
                step = np.linalg.norm(where[a] - where[b], axis=-1).max(-1)
                both = np.concatenate([where[a], where[b]], axis=1)
                # (it may dip or swing out between the two: as far again as it went)
                low = _near(both, bed_z, tall + step, centre, reach + step[:, None])
                if np.any(low & (step > STRIDE)):
                    more.append((float(step[low].max()), (a + b) // 2))
            if not more:
                break
            more = [f for _s, f in sorted(more, reverse=True)[:MOST - len(self.at)]]
            self.read(scene, more)
            frames = sorted(self.at)
            where.update({f: placed(f) for f in more})
        close = np.array([_near(where[f], bed_z, tall, centre, reach) for f in frames])
        for j in np.nonzero(close.any(0))[0]:
            ob, shape = obs[idx[j]], _shape(obs[idx[j]], cache)
            run, last = [], None

            def done():
                for o in F.swept(run):
                    out.append(F.part_way(o, 0.0, slide, length))
            for n, f in enumerate(frames):
                if not close[n, j] or ob.name in self.hidden[f]:
                    done()
                    run, last = [], None
                    continue
                m = self.at[f][of[idx[j]]] @ rel[idx[j]]
                if last is not None and np.abs(m - last).max() < 1e-3:
                    continue
                last = m
                o = _slice(shape, m, bed_z - UNDER, bed_z + tall)
                if o is not None:
                    run.append(o)
            done()
        return out


def _film_key(scene) -> tuple:
    from . import animation, vessel_motion
    return (scene.name, scene.fresing.anim_baked, str(scene.get(animation.PRINT, "")), int(scene.frame_start),
            int(scene.frame_end), vessel_motion.motion_key(scene))


def _film(scene):
    film = _STATE["film"]
    return film if film is not None and film.key == _film_key(scene) else None


def unread(scene) -> bool:
    """A built film this session has not read, with a cable that moves with the ship or a joint: its way cannot be told."""
    from . import paths_sea
    if not scene.fresing.anim_baked or _film(scene) is not None:
        return False
    return any(it.enabled and it.part is not None and _carried(it.part) for it in paths_sea.sea_cables(scene))


def read_film(scene) -> None:
    """The film as it is built now, for the ways (nothing without a built one, or when it is read already)."""
    if scene.fresing.anim_baked and _film(scene) is None:
        _STATE["film"] = Film(scene)


def after_build(scene) -> None:
    """Build (or a bake again of the cables) is done: the floor makes room for the whole film."""
    from . import ocean_floor
    if ocean_floor.ways_object() is None:
        return
    try:
        read_film(scene)
        ocean_floor.refresh_ways(scene)
    except Exception as exc:                        # never stop a Build over a stone
        print("Fresing Render: the ocean floor could not make room for the film:", exc)


# ---- the cables ---------------------------------------------------------------------------------------------------------


def _carried(ob) -> bool:
    while ob is not None:
        if _moves(ob):
            return True
        ob = build.above(ob)
    return False


def _laid(scene, it, low: float):
    """(n, 2) the places of the cable near the bed over the whole film, as Build laid it; None when that is not known."""
    from . import flex, paths
    arr = paths._arrays(scene, it)
    if arr is None:
        return None
    pts, first = arr[0], paths._layout_of(paths._shapes(scene, it))[2]
    if not _carried(it.part):                       # drawn in the app: it stands in the world and holds the ship's motion
        m = np.array(flex._world(it.part), float)
        rows = ((pts[a:a + 200], m) for a in range(0, len(pts), 200))
    else:
        film = _film(scene) if scene.fresing.anim_baked else None
        k = film.cable.get(it.part.name, -1) if film is not None else -1
        if k < 0:
            return None
        film.read(scene, film.coarse(scene))
        rel = np.linalg.inv(np.array(flex._world(scene.objects[film.cars[k]]), float)) @ np.array(flex._world(it.part), float)
        rows = ((pts[min(max(f - first, 0), len(pts) - 1)], m[k] @ rel) for f, m in sorted(film.at.items()))
    out = []
    for p, m in rows:
        w = np.asarray(p, float).reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        out.append(w[w[:, 2] < low][:, :2])
    return np.concatenate(out)


def cable_ways(scene, length: float, bed_z: float) -> list:
    """A way per cable that lies on the bed: along its lay, as wide as it strays from it anywhere in the film."""
    from . import paths, paths_sea, vessel_motion
    out = []
    for it in paths_sea.sea_cables(scene):
        if not it.enabled:
            continue
        try:
            got = paths_sea.tdp_world(scene, it, cad=True)
            if got is None:
                continue
            at = np.array(got[1], float)
            u = np.array(it.sea_dir, float)[:2]
            u /= max(float(np.hypot(*u)), 1e-9)
            v = np.array((-u[1], u[0]))
            low = bed_z + max(_tall(scene), 0.1 + 0.5 * float(it.diameter))
            side, laid = 0.0, None
            if scene.fresing.anim_baked:
                laid = _laid(scene, it, low)
            elif vessel_motion.effective(scene):    # (not built: the vessel rolls, the touch-down goes from side to side)
                roll = math.radians(float(vessel_motion.peaks(scene).get("roll", 0.0)))
                side = min((float(got[0][2]) - bed_z - float(scene.fresing.sea_depth) + 5.0) * math.sin(roll), 3.0)
            else:
                arr = paths._arrays(scene, it)
                if arr is not None:
                    m = np.array(paths._cad(it.part, {}), float)
                    w = np.asarray(arr[0], float).reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
                    laid = w[w[:, 2] < low][:, :2]
            if laid is not None and len(laid):
                across = laid @ v
                a, b = float(across.min()), float(across.max())
                at[:2] += v * (0.5 * (a + b) - float(at[:2] @ v))
                side = 0.5 * (b - a)
            out.append(F.cable_way(at, u, float(it.diameter), length, side))
        except Exception as exc:              # never stop the surroundings over this
            print("Fresing Render: the ocean floor could not read a cable's way:", exc)
    return out


# ---- something was moved ------------------------------------------------------------------------------------------------


def touch(scene) -> None:
    """Something of the scene may stand elsewhere: the floor follows a moment after the last call (in the background: now)."""
    from . import ocean_floor
    if not ocean_floor.wanted(scene.fresing) or ocean_floor.ways_object() is None:
        return
    if bpy.app.background:
        _follow(scene)
        return
    _STATE["names"].add(scene.name)
    if bpy.app.timers.is_registered(_timer):
        bpy.app.timers.unregister(_timer)
    bpy.app.timers.register(_timer, first_interval=WAIT)


def _follow(scene) -> None:
    from . import ocean_floor
    try:
        ocean_floor.refresh_ways(scene)
    except Exception as exc:                        # a stone never stops a move
        print("Fresing Render: the ocean floor did not follow:", exc)


def _timer():
    from . import live_made, queue
    if live_made.undoing() or bpy.app.is_job_running("RENDER") or \
            any(queue.busy_job(sc) for sc in bpy.data.scenes if sc.name in _STATE["names"]):
        return WAIT
    names = set(_STATE["names"])
    _STATE["names"].clear()
    for scene in bpy.data.scenes:
        if scene.name in names:
            _follow(scene)
    return None
