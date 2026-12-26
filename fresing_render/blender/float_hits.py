"""What floating things bump into, and the waves of the ships that pass them (task 0840c), for ``blender/floaters.py``.

Build only: ``Around(scene, items)`` picks what can be in their way, ``Around.obstacles(…)`` makes ``core/floater_hits``'s
obstacles of it, ``waves(scene, …)`` the waves of every vessel that sails. Nothing here is stored and nothing runs while
the film plays.

**What counts:** every part and prop that shows, the quay and the ship of the background – not the sea, its bed (the
floating things feel that already), what floats itself, and what the app draws with nodes (cables, hoses, tracks).
Everything that moves is taken as rigid pieces: per piece one object is followed through the film (``flex.read_places``, one
pass for all), so a vessel on her line, a machine that drives, a gate on its joint all count where they are. A piece that
tilts more than ``TILT`` (a boom, a turning wheel) does not count. A vessel is never pushed back."""

from __future__ import annotations

import hashlib
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import floater_hits as core
from ..core import floater_waves as waves_core

TILT = 20.0                       # degrees: a piece that tilts more than this in the film does not count
BACKGROUND = {"structure": "", "floor": ""}                  # the roles of the background's objects that count
BACKGROUND_NAMES = {"QUAY": "the quay", "DECK": "the ship"}
MAY_NODES = ("FR prop detail", "FR float")                    # modifiers that leave the mesh what it is
REACH = 2.5                       # m/s: how fast a thing may drift, at most, to come near something

SCENE_PROPS = {
    "float_bump": bpy.props.BoolProperty(
        name="Bumps into things", default=True, update=lambda s, c: _changed(c),
        description="What floats bumps into ships, quays, piles and each other when you Build: it is pushed away and nothing "
                    "sinks into a hull. Off: everything floats through everything, as if it were alone"),
    "float_ship_waves": bpy.props.BoolProperty(
        name="Rocked by passing ships", default=True, update=lambda s, c: _changed(c),
        description="The waves a sailing vessel makes lift and rock what floats beside her way when you Build. Off: only "
                    "the sea's own waves do"),
}

_MESH: dict = {}                  # mesh -> (points, triangles)
_MADE: dict = {}                  # key -> core.Obstacle without its path
_SHAPE: dict = {}                 # (what the thing is made of) -> its points for ``core.shape``


def _changed(context) -> None:
    from . import floaters
    if context is not None and context.scene is not None:
        floaters.changed(context.scene)


def settings_key(scene) -> list:
    s = scene.fresing
    return [bool(s.float_bump), bool(s.float_ship_waves)]


# ---- what is in the way ----------------------------------------------------------------------------------------------

def _solid(ob) -> bool:
    """A mesh drawn as it is."""
    return ob.type == "MESH" and ob.data is not None and len(ob.data.polygons) > 0 and all(
        m.type != "NODES" or m.name.startswith(MAY_NODES) for m in ob.modifiers)


def _arrays(ob) -> tuple:
    from . import floaters
    key = (ob.data.session_uid, len(ob.data.vertices), len(ob.data.polygons))
    if key not in _MESH:
        if len(_MESH) > 4000:
            _MESH.clear()
        P, T = floaters._arrays(ob.data)
        lod = ob.data.attributes.get("fr_lod") if ob.get("fr_prop") else None
        if lod is not None and lod.domain == "FACE":
            v, tri = np.zeros(len(ob.data.polygons), np.int32), np.zeros(len(T), np.int32)
            lod.data.foreach_get("value", v)
            ob.data.loop_triangles.foreach_get("polygon_index", tri)
            T = T[v[tri] != 2]
        _MESH[key] = (P, T)
    return _MESH[key]


class Around:
    """The objects that can be in the way of the things ``its``."""

    def __init__(self, scene, its):
        from . import build, floaters, vessel_motion
        self.scene = scene
        mine = {it.obj.name for it in its}
        held = {o.name for j in scene.fresing.joints for o in (j.motion, j.frame) if o is not None}
        memo: dict = {}
        roots: dict = {}

        def looks(ob):
            """(it belongs to something that floats, the piece it is part of: () stands still)"""
            way = []
            while ob is not None and ob.name not in memo:
                way.append(ob)
                ob = build.above(ob)
            got = memo[ob.name] if ob is not None else (False, ())
            for o in reversed(way):
                floats, piece = got
                if o.name in mine:
                    floats = True
                if o.name in held or self._moves(o):
                    rig = vessel_motion.rig_of(o)
                    only = rig is not None and o.name not in held and not self._moves(o, vessel_motion.ORDER)
                    piece = ("vessel", rig.name) if only else ("own", o.name)
                got = memo[o.name] = (floats, piece)
            return got

        self.rows = []                                              # (object, piece, name of what it belongs to)
        kind = scene.fresing.background
        for ob in scene.objects:
            if not _solid(ob) or ob.hide_render or ob.hide_viewport:
                continue
            role = ob.get("fr_env")
            if ob.get(build.PROP_KIND) == "part":
                if ob.get(build.PROP_EXCLUDED):
                    continue
                name = None
            elif ob.get("fr_prop"):
                name = floaters.name_of(ob)
            elif role in BACKGROUND and kind in BACKGROUND_NAMES:
                name = BACKGROUND_NAMES[kind]
            else:
                continue
            floats, piece = looks(ob)
            if floats:
                continue
            if name is None:
                r = build.model_root_of(ob, roots)
                name = floaters.name_of(r) if r is not None else floaters.name_of(ob)
            self.rows.append((ob, piece, name))
        # where they are on a still sea, not lifted
        off: dict = {}
        self.rest = []
        for ob, piece, _name in self.rows:
            if piece not in off:
                off[piece] = vessel_motion.moved(ob).inverted() if piece else Matrix.Identity(4)
            self.rest.append(np.array(off[piece] @ ob.matrix_world, float))
        self.leads = {}                                             # piece -> the number of the object that is followed
        for i, (_ob, piece, _name) in enumerate(self.rows):
            if piece:
                self.leads.setdefault(piece, i)

    @staticmethod
    def _moves(ob, but=()) -> bool:
        from . import build
        if any(c.name != build.HOLD and c.name not in but and not c.mute for c in ob.constraints):
            return True
        ad = ob.animation_data
        paths = ("location", "rotation", "scale", "delta_")
        if ad is None:
            return False
        if any(d.data_path.startswith(paths) for d in ad.drivers):
            return True
        if ad.action is None:
            return False
        from . import animation
        bag = animation._bag(ob)
        return bag is not None and any(fc.data_path.startswith(paths) for fc in bag.fcurves)

    def followed(self) -> list:
        """One object of every piece that moves: read them through the film."""
        return [self.rows[i][0] for i in self.leads.values()]

    def _ways(self, places: dict, frames: int) -> dict:
        """piece -> (frames, 4, 4) from its place on a still sea to where it is; None: it does not count."""
        out: dict = {(): None}
        for piece, i in self.leads.items():
            W = places.get(self.rows[i][0].name)
            if W is None:
                continue
            D = np.asarray(W, float)[:frames] @ np.linalg.inv(self.rest[i])
            size = np.sqrt((D[:, :3, :3] ** 2).sum(1))
            if not np.isfinite(D).all() or np.abs(size - 1.0).max() > 1e-3 or \
                    D[:, 2, 2].min() < math.cos(math.radians(TILT)):
                continue
            out[piece] = D if np.abs(D - np.eye(4)).max() > 1e-4 else None
        return out

    def obstacles(self, places: dict, frames: int, fps: float, t0: float, at, starts, low: float, high: float,
                  flow, afloat=None) -> list:
        """The obstacles, in the sea's coordinates (``at``: its place). ``starts`` (N, 2): where the things begin;
        ``afloat``: which of them float from the start (None: all); ``low``, ``high``: the heights over the water they can
        reach."""
        ways = self._ways(places, frames)
        starts = np.asarray(starts, float).reshape(-1, 2)
        afloat = np.ones(len(starts), bool) if afloat is None else np.asarray(afloat, bool)
        some = [d for d in ways.values() if d is not None]
        fast = max((float(np.abs(np.diff(d[:, :2, 3], axis=0)).max()) * fps for d in some if len(d) > 1), default=0.0)
        reach = (REACH + 1.5 * fast + float(np.hypot(*flow))) * frames / fps + 25.0
        # pieces that move alike are one (all that stands on one ship)
        first: list = []
        same: dict = {}
        for piece, D in ways.items():
            if D is None:
                same[piece] = ()
                continue
            j = next((p for p in first if np.abs(ways[p] - D).max() < 1e-4), None)
            if j is None:
                first.append(piece)
                j = piece
            same[piece] = j
        groups: dict = {}
        for i, (ob, piece, name) in enumerate(self.rows):
            if piece not in same:
                continue
            D = ways[same[piece]] if same[piece] else None
            W = self.rest[i]
            c = np.array(ob.bound_box, float) @ W[:3, :3].T + W[:3, 3]
            lo, hi = c.min(0), c.max(0)
            if D is None:
                ups, where = np.zeros(1), np.zeros((1, 2))
            else:
                mid = (lo + hi) / 2.0
                some = D[::5]
                ups = some[:, 2, :3] @ mid + some[:, 2, 3] - mid[2]
                where = some[:, :2, :3] @ mid + some[:, :2, 3] - mid[:2]
            lean = 0.0 if D is None else math.sin(math.radians(TILT)) * 0.5 * float(np.hypot(*(hi - lo)[:2]))
            if hi[2] + ups.max() + lean < at[2] + low or lo[2] + ups.min() - lean > at[2] + high:
                continue
            # how near it comes to where any of them began
            half = (hi - lo)[:2] / 2.0 if D is None else np.full(2, np.hypot(*(hi - lo)[:2]) / 2.0)
            mids = (lo + hi)[:2] / 2.0 + where
            gap = np.maximum(np.abs(mids[:, None] - (starts + at[:2])[None]) - half, 0.0)
            if float(np.sqrt((gap ** 2).sum(-1)).min()) > reach:
                continue
            groups.setdefault((same[piece], name), []).append(i)
        out = []
        for (piece, name), rows in groups.items():
            D = ways[piece] if piece else None
            path, band = None, (low, high)
            keep = starts
            if D is not None:
                # own coordinates: where it is on a still sea, less the sea's place
                P = D[:, :3, 3] + D[:, :3, :3] @ np.asarray(at, float) - at
                path = core.Path(P, D[:, :3, :3], fps, t0)
                band = (low - float(P[:, 2].max()) - 0.5, high - float(P[:, 2].min()) + 0.5)
                keep = (starts - P[0, :2]) @ D[0, :2, :2]
            ob = self._made(name, rows, at, band, keep, afloat, None if D is not None else reach)
            if ob:
                made = core.Obstacle.__new__(core.Obstacle)
                made.__dict__.update(ob.__dict__)
                made.path = path
                out.append(made)
        return out

    def _made(self, name, rows, at, band, keep, afloat, reach):
        # (rounded outwards, so a wave more or less asks for nothing new)
        band = (math.floor(band[0] * 2.0) / 2.0, math.ceil(band[1] * 2.0) / 2.0)
        key = [name, band, [round(float(v), 3) for v in np.asarray(at).ravel()], np.round(keep, 1).tolist(), afloat.tolist()]
        region = None
        if reach is not None:                                       # (a quay of 3 km: only what is near)
            r = math.ceil(reach / 10.0) * 10.0
            region = tuple(np.round(np.r_[keep.min(0) - r, keep.max(0) + r], 1).tolist())
            key.append(region)
        meshes = []
        for i in rows:
            ob = self.rows[i][0]
            P, T = _arrays(ob)
            key.append((ob.data.session_uid, len(P), len(T), np.round(self.rest[i], 5).tolist()))
        key = hashlib.md5(repr(key).encode()).hexdigest()
        if key not in _MADE:
            for i in rows:
                P, T = _arrays(self.rows[i][0])
                W = self.rest[i]
                if np.linalg.det(W[:3, :3]) < 0.0:                  # (mirrored: the faces turned back)
                    T = T[:, ::-1]
                meshes.append((P @ W[:3, :3].T + W[:3, 3] - at, T))
            if len(_MADE) > 200:
                _MADE.clear()
            _MADE[key] = core.Obstacle(name, meshes, band, None, list(keep[afloat]), region=region)
        return _MADE[key]


def shape_of(scene, it, body) -> np.ndarray | None:
    """The points of a thing from its box's middle, in the box's axes; None: take the box."""
    from . import floaters
    key = (floaters._print(scene, it.obj), tuple(np.round(body.mid, 5)), tuple(np.round(body.turn, 5).ravel()))
    if key not in _SHAPE:
        if len(_SHAPE) > 400:
            _SHAPE.clear()
        P = np.concatenate([p[np.unique(t)] for p, t, _m in floaters.shapes(scene, it.obj)])
        P = (P - body.mid) @ body.turn
        try:
            _SHAPE[key] = core.shape(P).V
        except ValueError:
            _SHAPE[key] = None
    return _SHAPE[key]


# ---- the ships' waves ------------------------------------------------------------------------------------------------

def waves(scene, frames: int, fps: float) -> list:
    """What ``floaters.Sea(more=…)`` takes: the waves of every vessel that makes way in the film."""
    from ..core import wake as W
    from . import surroundings, vessel_sail as VS, vessel_work, wake
    s = scene.fresing
    if s.env_detail != "DETAILED":
        return []
    t = np.arange(1, frames + 1) / fps
    out = []
    folder = wake.cache_dir()
    for sh in VS.sailing(scene):
        h = VS.hull(scene, sh)
        trip = VS.trip(scene, sh)[0]
        if h is None or trip is None:
            continue
        w = trip.track(t)
        try:
            tr = W.track(t, w.x, w.y, w.psi, w.u, w.v, VS.current(scene))
            ship = waves_core.ShipWaves(tr, W.Hull(length=h.length, hb=h.beam / 2.0), folder=folder)
        except W.WakeError as exc:
            print(f"Fresing Render: the waves of '{sh.name}' rock nothing:", exc)
            continue
        out += list(ship.parts)
    lay = vessel_work.stored_layout(scene)
    if lay and not VS.sailing(scene) and vessel_work.speed_now(scene) > W.START_KN:
        # "Ahead": she lies still in the picture and the water runs past her
        from . import floaters
        tr = wake.track_of(scene, frames, fps)[0]
        cur = lay.get("cur") or (0.0, 0.0)
        if tr is None:
            tr = W.ahead(t, np.full(len(t), vessel_work.speed_now(scene)), heading=0.0 if float(lay["sign"]) > 0 else math.pi,
                         x=float(lay["mid"][0]), y=float(lay["mid"][1]), current=cur)
        ship = waves_core.ShipWaves(tr, W.Hull(length=2.0 * float(lay["hl"]), hb=float(lay["hb"])), folder=folder,
                                    flow=floaters._ahead(scene))
        out += list(ship.parts)
    return out


def forget() -> None:
    for d in (_MESH, _MADE, _SHAPE):
        d.clear()
