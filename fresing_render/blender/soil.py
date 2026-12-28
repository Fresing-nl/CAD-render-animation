"""Live ground in the app (task 0861b): parts that are ticked "Moves the ground" cut, push and heap up the soil of
``core/soil.py``, drawn by ``soil_draw.py``.

**The choices** are ``scene.fresing.soil`` (``props.FRSoilSettings``): the kind of soil, the parts, hard ground, what is
taken away, what falls in again. **Nothing of the ground is saved**: it is worked out again from them – in the view, in the
queue's Blender, on another PC, with the same steps from the first picture on.

**Two ways it runs.** *Live*: a part is dragged (or its joint's slider): the ground follows at the next tick, soil that
slides goes on until it lies still. What was dug by hand is there for this session only. *Film*: an animation is built and
moves a ticked part: its places in every picture are read once (``read_path``), then the ground is worked out from picture
0 on in a timer, and a picture that was worked out is only drawn when it plays or is jumped to.

**The ground it stands on** (``ground_kind``): the app's terrain (its own mesh gets a hole), the seabed of the open sea, or
a bed made by itself under the machine whose size follows the movement (floors under it make room).

**The core's grid** is moved by half a cell (``shift``): its cells' middles are the points drawn, on whole multiples of the
cell size, so a tile's edge lies exactly on the terrain's own lines.

It looks right; it is no calculation of depth, forces or stability."""

from __future__ import annotations

import hashlib
import math
import random
import time

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import soil as C
from ..core import soil_air as SA
from ..core import soil_look as CL
from ..core import units
from . import build, live_made
from . import soil_air, soil_bits, soil_finds, soil_look
from . import soil_draw as D

SAY = "It looks right, but it is no calculation of depth, forces or stability"
KINDS = {"DRY": "Dry sand", "WET": "Wet sand", "CLAY": "Clay", "GRAVEL": "Gravel", "MUD": "Mud"}
CELLS = {"FINE": 0.025, "MEDIUM": 0.05, "COARSE": 0.10, "ROUGH": 0.25}
STANDS = {"WHEEL", "TRACK", "TYRE", "TIRE", "SKID", "RUNNER", "WIEL", "RUPS", "BAND", "RAD", "REIFEN", "KETTE", "KUFE", "SLEDE"}
BUDGET = 0.020                     # s of work per tick (and per picture while playing) before the view gets its turn
SETTLE_DT = 0.04                   # s of soil time per tick while it comes to rest
REST = 40                          # … for at most this many ticks: what still creeps then is a millimetre or two
HOP = 1.0                          # m: a drag's longer steps are cut into pieces this long (12 at most, or as long as LEAP)
LEAP = 1.2                         # m: … never longer: from 1.5 m on the core lowers a tool in anew, nothing in between is cut
PAUSE = 0.15                       # s without a move: the next one is another
LEAPS = 60                         # … up to this many; what goes farther in one go is a jump
LIFT = 0.003                       # m: a bed lies this much over its level, so a floor at the same height never flickers
SINK = 0.02                        # m: what presses stands this deep in a bed when its height is measured (so it leaves a mark)
BED_EDGE = 1.0                     # m: at least this much bed round the movement
PACK_AFTER = 1.0                   # s without a change: the pictures are packed (``soil_draw.settle``)
MEMORY_MB = 500
HISTORY = 100

_RUNS: dict = {}                   # scene.session_uid -> Run (a name can be changed)
_STATE = {"rendering": False, "guard": 0, "wrote": 0.0, "blank": [], "undone": 0.0, "said": 0.0, "whole": False}
_OLD = object()                    # (a tile whose prints and wetness are drawn as they were a few pictures ago)
TIMES: dict = {}                   # the last measurements (s), for the PC check and the tests


def settings(scene):
    return getattr(getattr(scene, "fresing", None), "soil", None)


def alive(scene, ob) -> bool:
    try:
        return ob is not None and scene.objects.get(ob.name) == ob
    except ReferenceError:
        return False


def entries(scene) -> list:
    """(row, object) of the ticked parts that are there."""
    s = settings(scene)
    return [(it, it.part) for it in s.parts if alive(scene, it.part)] if s is not None else []


def wanted(scene) -> bool:
    s = settings(scene)
    return s is not None and s.show and len(s.parts) > 0 and any(it.part is not None for it in s.parts)


def shown_name(ob) -> str:
    return str(ob.get(build.PROP_NAME) or ob.name)


def row_of(scene, ob):
    s = settings(scene)
    return next((it for it in s.parts if it.part == ob), None) if s is not None and ob is not None else None


# ---------------------------------------------------------------------------------------------------- the tools' shapes

class Shape:
    """One rigid thing that moves the ground: the meshes of a ticked part that ride on the same mover."""
    __slots__ = ("row", "top", "obs", "press", "takes", "size", "verts", "tris", "hide", "name", "key")


def _np(m) -> np.ndarray:
    return np.array(m, np.float64)


def _moves(ob) -> bool:
    """Something moves this object by itself: keys, drivers, a constraint, or it is one of the app's joint empties."""
    ad = ob.animation_data
    return (ob.get(build.PROP_KIND) in build.JOINT_KINDS or len(ob.constraints) > 0
            or (ad is not None and (ad.action is not None or len(ad.drivers) > 0)))


def _chain(ob, top):
    """(what carries ``ob`` by itself, not above ``top``, and ``ob``'s place on it) – from the numbers stored, never from
    where things stand now, so it is the same in every session."""
    M = np.eye(4)
    p = ob
    while p is not top and not _moves(p) and p.parent is not None and p.parent_type == "OBJECT":
        M = _np(p.matrix_parent_inverse) @ _np(p.matrix_basis) @ M
        p = p.parent
    return p, M


def _meshes(scene, ob) -> list:
    """The shown meshes of a ticked part or sub-assembly."""
    from . import logic
    obs = [ob]
    if ob.get(build.PROP_KIND) in build.MODEL_KINDS:
        obs += logic.cached_tree(scene).descendants(ob)
    else:
        obs += list(ob.children_recursive)
    out, seen = [], set()
    for o in obs:
        if o.name in seen or o.type != "MESH" or o.data is None or not len(o.data.polygons):
            continue
        seen.add(o.name)
        if o.get("fr_decal") or o.get("fr_hidden") or o.get(build.PROP_EXCLUDED) or o.get(D.TAG) is not None:
            continue
        if o.hide_render and _hide_curve(o) is None:                 # hidden, and no key that shows it later
            continue
        out.append(o)
    return out


def _hide_curve(ob):
    from . import machining
    return next((fc for fc in machining._fcurves(ob) if fc.data_path == "hide_render"), None)


def _hide_key(ob) -> tuple:
    fc = _hide_curve(ob)
    return () if fc is None else tuple((round(k.co[0], 4), k.co[1] > 0.5) for k in fc.keyframe_points)


def _arrays(ob) -> tuple:
    me = ob.data
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", t)
    return v.reshape(-1, 3).astype(np.float64), t.reshape(-1, 3)


def _hull(points) -> tuple:
    """The convex shape round points: a track or a chain is one solid thing to the soil, not a thousand teeth."""
    import bmesh
    p = np.unique(np.round(points, 4), axis=0)
    bm = bmesh.new()
    try:
        vs = [bm.verts.new(tuple(q)) for q in p]
        bmesh.ops.convex_hull(bm, input=vs, use_existing_faces=False)
        bm.verts.index_update()
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        verts = np.array([v.co for v in bm.verts], np.float64)
        tris = np.array([[v.index for v in f.verts] for f in bm.faces], np.int32).reshape(-1, 3)
    finally:
        bm.free()
    return verts, tris


def _split(M) -> tuple:
    """(place without a size, size): sizes and a mirrored axis go into the shape – the core takes neither."""
    A = _np(M)
    size = np.maximum(np.sqrt((A[:3, :3] ** 2).sum(0)), 1e-9)
    if np.linalg.det(A[:3, :3]) < 0:
        size[0] = -size[0]
    B = np.eye(4)
    B[:3, :3] = A[:3, :3] / size
    B[:3, 3] = A[:3, 3]
    return B, size


def _track_of(scene, ob):
    from . import tracks
    key = ob.get(tracks.TAG)
    if not key or ob.get(tracks.ROLE) not in ("link", "rider"):
        return None
    return next((x for x in tracks.items(scene) if tracks.key_of(x) == key), None)


def shapes(scene) -> list:
    """What moves the ground, in a fixed order (rows, then names)."""
    from . import logic
    out: dict = {}
    whole = set()
    for n, (row, ob) in enumerate(entries(scene)):
        obs = _meshes(scene, ob)
        link = next((x for x in (_track_of(scene, o) for o in obs) if x is not None), None)
        if link is not None:                                    # one link ticked: its whole track moves the ground
            from . import tracks
            more = [o for o in tracks.parts_of(scene, link) if not o.hide_render and o.type == "MESH" and o not in obs]
            obs = [] if tracks.key_of(link) in whole else obs + more
            whole.add(tracks.key_of(link))
        for o in obs:
            item = _track_of(scene, o)
            if item is not None:
                from . import tracks
                top = tracks._carrier(scene, item)
                if top is None:
                    continue
                rel = np.linalg.inv(_cad(top)) @ _cad(o)
                k = (n, "track", tracks.key_of(item))
            else:
                top, rel = _chain(o, ob)
                k = (n, top.name, _hide_key(o))
            got = out.get(k)
            if got is None:
                got = out[k] = Shape()
                got.row, got.top, got.obs, got.name = n, top, [], shown_name(ob)
                got.press = bool(row.press)
                got.takes = float(row.takes) / 100.0 if row.takes_on else 0.0
                got.hide = o if _hide_curve(o) is not None else None
            got.obs.append((o, rel))
    rows = sorted(out.items(), key=lambda kv: (kv[0][0], str(kv[0][1:])))
    for k, sh in rows:
        size = _split(logic.world(sh.top))[1]
        sh.size = np.where(np.abs(np.abs(size) - 1.0) < 1e-5, np.sign(size), np.round(size, 6))
        sh.obs.sort(key=lambda t: t[0].name)
        h = hashlib.blake2b(digest_size=12)
        h.update(repr((k[1] == "track", sh.press, round(sh.takes, 4), sh.size.tolist())).encode())
        for o, rel in sh.obs:
            h.update(repr((build.mesh_id(o.data), len(o.data.vertices))).encode())
            h.update(np.round(rel, 6).tobytes())
        sh.key = h.hexdigest()
    return [sh for _k, sh in rows]


def _cad(ob) -> np.ndarray:
    """Where a part of a track stands in the CAD pose: its shape is taken there, whatever the machine does now."""
    M = np.eye(4)
    p = ob
    while p is not None:
        M = _np(p.matrix_parent_inverse) @ _np(build.rest_basis(p)) @ M
        p = p.parent
    return M


def _fill(shape: Shape) -> None:
    vs, ts, n = [], [], 0
    for o, rel in shape.obs:
        v, t = _arrays(o)
        v = (v @ rel[:3, :3].T + rel[:3, 3]) * shape.size
        vs.append(v)
        ts.append(t + n)
        n += len(v)
    shape.verts, shape.tris = np.concatenate(vs), np.concatenate(ts)
    from . import tracks
    if any(o.get(tracks.ROLE) in ("link", "rider") for o, _r in shape.obs):
        shape.verts, shape.tris = _hull(shape.verts)


# ---------------------------------------------------------------------------------------------------- the ground under it

def ground_kind(scene) -> str:
    """TERRAIN, SEABED or BED: what the soil is here."""
    from . import maker_terrain, surroundings
    s = settings(scene)
    if s.place == "BED":
        return "BED"
    if maker_terrain.collection(scene) is not None and maker_terrain.current(scene) is not None:
        return "TERRAIN"
    if surroundings.seabed_z(scene) is not None:
        return "SEABED"
    return "BED"


def looks_pressed(ob) -> bool:
    """A wheel, a track, a skid, by its name: what the machine stands on (the user can change what it is ticked as)."""
    name = "".join(c if c.isalpha() else " " for c in shown_name(ob).upper()).split()
    return any(w in STANDS or w.rstrip("SN") in STANDS for w in name)


def measured_level(scene) -> float:
    """Where the machine stands: the lowest point of what presses on the ground, else of the machine without its digging
    parts, else of those."""
    from . import logic
    rows = entries(scene)
    dig, press, roots = set(), [], []
    for row, ob in rows:
        obs = _meshes(scene, ob)
        (press.extend if row.press else dig.update)(obs)
        root = build.model_root_of(ob)
        if root is not None and root not in roots:
            roots.append(root)

    def low(obs):
        zs = []
        for o in obs:
            M = _np(logic.world(o))
            b = np.array([tuple(c) for c in o.bound_box])
            zs.append(float((b @ M[2, :3] + M[2, 3]).min()))
        return min(zs) if zs else None
    z = low(press)
    sinks = SINK if z is not None else 0.0
    if z is None:
        z = low(o for r in roots for o in _meshes(scene, r) if o not in dig and looks_pressed(o))
    if z is None:
        z = low(o for r in roots for o in _meshes(scene, r) if o not in dig)
    if z is None:
        z = low(dig)
    return round(z + sinks, 4) if z is not None else 0.0


def _ride(scene):
    """The empty the seabed slides with (a ship that lays cable sails by the bed moving under her), or None."""
    from . import surroundings
    return bpy.data.objects.get(surroundings.SEABED_MOTION) if ground_kind(scene) == "SEABED" else None


# ---------------------------------------------------------------------------------------------------- a run

class Was:
    """The ground at rest at one moment. ``mark``: the number the scene carried from then on (``STAMP``), ``after``: the
    one it carried before. Blender puts the scene's number back with an undo, so the ground knows which moment is meant:
    the same places can have been reached twice, over different ground. ``state`` None = smooth."""
    __slots__ = ("mark", "after", "key", "h0", "places", "state", "marks")

    def __init__(self, mark, after, key=None, h0=None, places=None, state=None):
        self.mark, self.after, self.key, self.h0, self.places, self.state = mark, after, key, h0, places, state


STAMP = "fr_soil_step"               # on the scene: which moment of the hand-dug ground (a plain number, nothing of the ground)


def _mark() -> int:
    """A number no scene carries yet (a project saved earlier holds one of another day)."""
    _STATE["mark"] = _STATE.get("mark") or random.SystemRandom().randrange(1, 2 ** 30)
    _STATE["mark"] += 1
    return _STATE["mark"]


def _span(scene) -> tuple:
    return int(scene.frame_start), int(scene.frame_end), int(scene.render.fps), round(float(scene.render.fps_base), 6)


class Run:
    """A scene's ground while the app is open."""

    def __init__(self, scene):
        self.name = scene.name
        self.key = None                   # the soil, the ground and the shapes it was made for
        self.kind = self.level = None
        self.sim = self.film = None
        self.shapes: list = []
        self.stale = True                 # something changed: look at everything again
        self.path_sig = None
        self.check_path = True
        self.pool = self.holes = self.look = self.bed = None
        self.drawn: dict = {}
        self.first = 1
        self.last_places = None
        self.moved = False
        self.done = 0                     # how many pictures of the film are worked out
        self.worked = 0.0                 # s it took
        self.history: list = []           # ``Was`` at rest: Ctrl+Z puts the ground back as well
        self.said: list = []
        self.fault: list = []             # what went wrong at the last try (gone when the next one works)
        self.span = None                  # the frames and pictures per second the film was read for
        self.under = None                 # a bed of its own over a terrain: the hole in that terrain
        self.gone_at = 0.0                # when a part was moved last
        self.cutter = None
        self.rest = 0                     # steps since a part moved
        self.h0 = None                    # the terrain's heights it was worked out for
        self.film_rect = None
        self.marks = self.damp = None     # the prints of what presses, what came up from below the water (task 0861c)
        self.drawn_marks: dict = {}
        self.drawn_damp: dict = {}
        self.light, self.turn, self.seconds, self.shown_prints = False, 0, {}, None
        self.bits = self.dust = None      # the crumbs' object, the dust's (``soil_bits``, ``soil_air``)
        self.finds = None                 # pebbles and shells of the ocean floor (``soil_finds``)
        self.heard: dict = {}             # picture -> where soil moved in it (dust and cloud start there)
        self.wet_key = self.air_key = None

    # ---- set-up ----------------------------------------------------------------------------------------------------
    def shift(self) -> float:
        return 0.5 * self.sim.f.cell

    def terrain(self, scene):
        from . import maker_terrain
        return maker_terrain.current(scene)

    def setup(self, scene) -> bool:
        """Shapes, soil and ground as the choices say. True when the ground was made anew."""
        s = settings(scene)
        self.stale = False
        self.said, self.fault = [], []
        new = shapes(scene)
        kind = ground_kind(scene)
        t = self.terrain(scene) if kind == "TERRAIN" else None
        if kind == "SEABED":
            from . import surroundings
            level = float(surroundings.seabed_z(scene))
        else:
            level = float(s.level)
        fills = {sh.key: sh for sh in self.shapes}
        good = []
        for sh in new:
            old = fills.get(sh.key)
            try:
                if old is not None:
                    sh.verts, sh.tris = old.verts, old.tris
                else:
                    _fill(sh)
                    C.Tool(sh.verts, sh.tris, press=sh.press, takes=sh.takes, cell=0.1, name=sh.name)
            except ValueError as exc:
                self.said.append(str(exc))
                continue
            good.append(sh)
        if not good:
            if not self.said:
                self.said.append("Nothing that moves the ground is shown")
            self.shapes = []
            self.stop_drawing(scene)
            self.key = None
            return False
        cell = CELLS.get(s.detail) or C.cell_for([(sh.verts, sh.press) for sh in good])
        hard = float(s.hard) if s.hard_on else None
        ground = (s.kind, round(cell, 4), kind, None if t is not None else round(level, 4), hard, round(s.falls, 3),
                  round(s.falls_time, 2))
        key = (ground, tuple(sh.key for sh in good))
        same_t = t is None or (self.look is not None and self.look.t is t)
        if key == self.key and self.sim is not None and same_t:
            self.shapes = good
            if self.wet_key != soil_look.water_of(scene):                       # (only the look: nothing is worked out again)
                self.looks(scene, self.film.path if self.film is not None else None)
                self.drawn = {q: None for q in self.drawn}
            self.airs(scene)
            sb = self.seabed()
            if self.bed is not None and self.pool is not None and self.bed.alive() and self.pool.alive():      # (a sea made anew)
                self.bed.on_floor(sb)
                self.pool.on_floor(sb)
                self.finds.on_floor(sb)
                self.bed.materials(KINDS[s.kind])
                self.pool.materials(KINDS[s.kind], ())
            return False
        hand = not self.filming(scene, good)
        old, before, same_tools = None, self.key, False   # what was dug by hand stays when another part is ticked, or the soil
        if self.key is not None and self.sim is not None and self.film is None and same_t and hand:       # or height is changed
            if _fits(self.key, key):
                old, same_tools = self.sim.keep(), self.key[1] == key[1]
        self.shapes, self.key, self.kind, self.level = good, key, kind, level
        c = cell
        h = 0.5 * c
        if t is None:
            field = C.Field(KINDS[s.kind], None, c, None if hard is None else level - hard, level,
                            s.falls / 100.0, s.falls_time)
        else:
            z0 = float(np.round(t.height(0.0, 0.0)))      # (one place, wherever the machine stands: the same numbers everywhere)

            def base(x, y):
                return t.height(x - h, y - h)
            field = C.Field(KINDS[s.kind], base, c, None if hard is None else (lambda x, y: base(x, y) - hard), z0,
                            s.falls / 100.0, s.falls_time)
        tools = [C.Tool(sh.verts, sh.tris, press=sh.press, takes=sh.takes, cell=c, name=sh.name) for sh in good]
        self.sim = C.Sim(field, tools, crumbs=False)
        was_at = self.last_places if old is not None and same_tools else None
        if old is not None:
            self.bring(old, before)
        self.film = None
        self.path_sig = None
        self.check_path = True
        self.last_places = was_at
        self.rest = 0
        self.moved = old is not None                      # (it comes to rest in the new soil, and that is remembered)
        self.done, self.worked = 0, 0.0
        self.film_rect = None
        self.h0 = None if t is None else t.h.copy()
        self.looks(scene)
        self.drawing(scene, t)
        if old is None and hand:
            self.recall(scene)
        return True

    def looks(self, scene, path=None) -> None:
        """What only the look needs (``core/soil_look``): the parts' undersides for their prints, the way of what digs.
        ``path``: a film's places."""
        c, f = self.sim.f.cell, self.sim.f
        water, sea = soil_look.water_of(scene)
        soil_look.levels(scene, water, sea, self.kind == "SEABED")
        self.wet_key = (water, sea)
        first = path if path is not None else [self.now(scene)]
        treads = []
        for n, sh in enumerate(self.shapes):
            M = next((p[n] for p in first if p[n] is not None), None)
            if not sh.press or M is None:
                continue
            tool = self.sim.tools[n]
            name = " ".join([sh.name] + [shown_name(o) for o, _r in sh.obs[:3]])
            treads.append((n, CL.Tread(sh.verts, tool.points.T + tool.mid, c, M, name=name,
                                       link=any(o.get("fr_track") for o, _r in sh.obs))))
        self.marks = CL.Marks(f, treads)
        top = max((v for v in (water, sea) if v is not None), default=None)
        self.damp = CL.Damp(top)
        self.drawn_marks, self.drawn_damp, self.seconds = {}, {}, {}
        if path is None:
            self.marks.path = []
            return
        self.marks.film(path)
        for k, places in enumerate(path):
            self.wets(k, places)

    def airs(self, scene, again: bool = False) -> None:
        """Dust and cloud for this film, from where its soil moved (``heard``)."""
        now = soil_air.key(scene)
        if self.dust is None or (now == self.air_key and not again and (self.dust.air is not None or self.film is None)):
            return
        self.air_key = now
        self.dust.air = soil_air.of_film(scene, self, self.film.path) if self.film is not None else None
        self.dust.last = None if self.film is not None else self.dust.last

    def listen(self) -> None:
        """The film's steps say where soil moved."""
        sim, step = self.sim, self.sim.step

        def heard(places, dt):
            film = self.film
            k = film.k + 1 if film is not None and film.k is not None and dt > 0 else 0
            before = sim.f.tiles if k in self.heard else dict(sim.f.tiles)
            got = step(places, dt)
            if k not in self.heard:
                self.heard[k] = SA.heard(before, sim.f.tiles, lambda q: sim.f.tile(*q), sim.f.cell, k) if k else None
            return got
        sim.step = heard

    def wets(self, k: int, places) -> None:
        if self.damp.level is None:
            return
        for n, sh in enumerate(self.shapes):
            if not sh.press and places[n] is not None:
                p = sh.verts[::max(len(sh.verts) // 200, 1)]
                self.damp.add(k, n, places[n], p, self.undug)

    def undug(self, x, y):
        """World height of the ground before anything was dug, in the core's coordinates."""
        t, h = self.look.t if self.look is not None else None, self.shift()
        if t is None:
            return np.full(np.shape(x), self.level, float)
        return np.asarray(t.height(np.asarray(x) - h, np.asarray(y) - h), float)

    def marked(self, tile, S, out) -> None:
        """The second half of a tile's picture (``soil_draw.numbers``)."""
        if self.light and tile in self.seconds and not self.turn_of(tile):
            out[:] = self.seconds[tile]
            return
        got = self.marks.picture(tile, S, self.shown_prints) if self.marks is not None else None
        if got is not None:
            out[..., :3] = got
        if self.damp is not None and self.damp.level is not None:
            k = self.film.k if self.film is not None and self.film.k is not None else 1 << 30
            wet = self.damp.picture(tile, k, C.TILE * self.sim.f.cell)
            if wet is not None:
                out[..., 3] = wet
        if self.light:
            self.seconds[tile] = out.copy()

    def turn_of(self, q) -> bool:
        """While it plays, a tile's prints, wetness and crumbs are drawn anew in every fourth picture, each tile in a turn of its own (a print
        comes out from under its track later than that). As soon as the view stands still, and in every render, all of it is exact."""
        return (q[0] + 2 * q[1] + self.turn) % 4 == 0

    def drawing(self, scene, t) -> None:
        """The objects that draw this ground (found again after an undo or a load)."""
        f = self.sim.f
        size = C.TILE * f.cell
        mats = ()
        if t is not None:
            from . import maker_terrain as MT
            ob = next((o for o in MT.tiles(scene) if o.data is not None and len(o.data.materials)), None)
            mats = [m for m in ob.data.materials if m is not None] if ob is not None else ()
            self.look = D.Look(scene, t, f.cell)
        else:
            self.look = None
        self.bits = soil_bits.Bits(scene, KINDS[settings(scene).kind])
        self.dust = soil_air.Dust(scene, KINDS[settings(scene).kind])
        self.pool = D.Pool(scene, f.cell, f.z0 + (LIFT if t is None else 0.0), KINDS[settings(scene).kind], mats,
                           self.seabed())
        self.pool.look = t is not None
        self.pool.fits()
        for i in range(len(self.pool.obs)):
            D.wipe(self.pool.pics[i])
            self.pool.nudge(i)
        self.drawn = {}
        self.drawn_marks, self.drawn_damp, self.seconds = {}, {}, {}
        if t is not None:
            self.drop_bed(scene)
            self.holes = D.Holes(scene, t, size)
            self.holes.show((), again=True)
        else:
            self.holes = None
            self.under = None
            self.bed = D.Bed(scene, size, f.z0 + LIFT, KINDS[settings(scene).kind], self.seabed())
            _show(self.bed.ob, True)
        self.finds = soil_finds.Finds(scene)
        self.finds.on_floor(self.seabed())
        self.rides(scene)

    def seabed(self):
        """The seabed's object when the soil is the seabed: what is not dug looks as it does."""
        from . import surroundings
        if self.kind != "SEABED":
            return None
        return next((o for o in surroundings.seabed_objects() if o.get(surroundings.TAG) == "seabed"), None)

    def rides(self, scene) -> None:
        """What is drawn slides along with the seabed when that slides."""
        from . import surroundings
        obs = [*self.pool.obs, *([self.bed.ob] if self.bed is not None else []), *([self.finds.ob] if self.finds is not None else [])]
        ride = _ride(scene) is not None
        for ob in obs:
            if ride:
                surroundings.follow_seabed_motion(ob)
            elif ob.constraints.get(surroundings.SEABED_MOTION) is not None:
                ob.constraints.remove(ob.constraints[surroundings.SEABED_MOTION])

    def drop_bed(self, scene) -> None:
        c = D.home(scene, new=False)
        for ob in list(c.objects) if c is not None else ():
            if ob.get(D.TAG) == "bed":
                _show(ob, False)
        self.bed = self.under = None

    def stop_drawing(self, scene) -> None:
        """The machine without its ground: floors and terrain are whole again."""
        if self.pool is not None and self.pool.alive():
            self.pool.clear()
            if self.holes is not None:
                self.holes.show(())
            if self.bed is not None:
                _show(self.bed.ob, False)
            if self.under is not None:
                self.under.show_box(None)
        D.make_room(scene, None, 0.0)
        if self.bits is not None and self.bits.alive():
            self.bits.clear()
        if self.dust is not None and self.dust.alive():
            self.dust.air = None
            self.dust.clear()
        if self.finds is not None and self.finds.alive():
            self.finds.clear()
        self.under = None
        self.drawn = {}
        self.sim = self.film = None

    # ---- where the tools are -----------------------------------------------------------------------------------------
    def places(self, scene, worlds=None, ride=None) -> list:
        """The tools' places in the core's coordinates."""
        h = self.shift()
        out = []
        for n, sh in enumerate(self.shapes):
            A = _np(_world(sh.top)) if worlds is None else worlds[n]
            if A is None:
                out.append(None)
                continue
            M = np.eye(4)
            M[:3, :3] = np.round(A[:3, :3] / sh.size, 7)
            M[:3, 3] = np.round(A[:3, 3], 6)
            M[0, 3] += h
            M[1, 3] += h
            if ride is not None:
                M[:2, 3] -= ride
            out.append(M)
        return out

    def now(self, scene) -> list:
        ride = _ride(scene)
        return self.places(scene, None, None if ride is None else _np(ride.matrix_world)[:2, 3])

    def filming(self, scene, shs=None) -> bool:
        """A built animation moves a ticked part: the ground follows its pictures."""
        return bool(scene.fresing.anim_baked) and _keyed([sh.top for sh in (self.shapes if shs is None else shs)])

    # ---- live --------------------------------------------------------------------------------------------------------
    def live(self, scene, budget: float) -> bool:
        """The parts were moved by hand. True = the soil still moves."""
        now = self.now(scene)
        t0 = time.perf_counter()
        if self.last_places is None or not _same(now, self.last_places):
            self.rest = 0
        if self.last_places is None:
            self.sim.step(now, 0.0)
            self.prints(now)
            self.last_places = now
            self.moved = True
        elif not _same(now, self.last_places):
            if not self.moved or t0 - self.gone_at > PAUSE:              # (a second move before it came to rest)
                self.remember(scene)
            self.gone_at = t0
            hops = _hops(self.last_places, now)
            for k in range(1, hops + 1):
                at = now if k == hops else _between(self.last_places, now, k / hops)
                self.sim.step(at, SETTLE_DT / hops)
                self.prints(at)
            self.last_places = now
            self.moved = True
        else:
            while self.sim.awake and self.rest < REST:
                self.sim.step(now, SETTLE_DT)
                self.rest += 1
                self.moved = True
                if time.perf_counter() - t0 > budget:
                    break
        more = bool(self.sim.awake) and self.rest < REST
        if not more and self.moved:
            self.moved = False
            self.remember(scene)
        TIMES["sim"] = time.perf_counter() - t0
        self.draw(scene)
        return more

    def prints(self, places) -> None:
        if self.marks is not None:
            self.marks.step(places)
            self.wets(self.marks.k, places)

    def remember(self, scene) -> None:
        """The ground as it is now belongs to this moment; the scene carries its number into the next undo step."""
        if self.last_places is None:
            return
        now = scene.get(STAMP)
        w = next((w for w in reversed(self.history) if w.mark == now), None)
        if w is not None and (w.places is None or (w.key == self.key and _same(w.places, self.last_places))):
            w.key, w.h0, w.places, w.state = self.key, self.h0, self.last_places, self.sim.keep()
            w.marks = self.kept_marks()
            return
        w = Was(_mark(), now, self.key, self.h0, self.last_places, self.sim.keep())
        w.marks = self.kept_marks()
        self.history.append(w)
        del self.history[:-HISTORY]
        scene[STAMP] = w.mark

    def kept_marks(self):
        return self.marks.keep() if self.marks is not None else None

    def bring(self, st, key) -> None:
        """Ground dug in another soil, or with other parts (``key``), into this one: there it comes to rest again."""
        mine = self.sim.keep()
        self.sim.back((st[0], frozenset(st[0]), st[2], st[3], st[4] if key[1] == self.key[1] else mine[4], *st[5:]))

    def recall(self, scene) -> None:
        """The ground of the moment the scene is at (Ctrl+Z, redo, the ground shown again): exactly it when it was at rest
        there, else worked out from the moment before."""
        mark, now = scene.get(STAMP), self.now(scene)

        def fits(w):
            return w.state is not None and _fits(w.key, self.key) and (w.h0 is self.h0 or (
                w.h0 is not None and self.h0 is not None and np.array_equal(w.h0, self.h0)))
        there = [w for w in reversed(self.history) if fits(w)]
        mine = [w for w in there if w.key == self.key]
        known = any(mark in (w.mark, w.after) for w in self.history)
        got = next((w for w in mine if w.mark == mark and _same(w.places, now)), None)
        got = got or next((w for w in mine if w.after == mark and _same(w.places, now)), None)
        got = got or next((w for w in mine if w.mark == mark), None)
        if got is None and not known:                         # (too long ago)
            got = next((w for w in mine if _same(w.places, now)), None)
        self.rest, self.moved = 0, False
        if got is None:                                       # another soil was chosen and undone before it came to rest
            got = next((w for w in there if w.mark == mark), None)
            if got is not None:
                self.bring(got.state, got.key)
                self.last_places = got.places if got.key[1] == self.key[1] else None
                self.moved = True
                return
        if got is None:                                       # nothing was dug yet at that moment
            self.fresh()
            self.last_places = None
            return
        self.sim.back(got.state)
        if got.marks is not None and self.marks is not None:
            self.marks.back(got.marks)
        self.last_places = got.places
        if _same(got.places, now):
            self.rest = REST                                  # (it was at rest: nothing creeps on)
            scene[STAMP] = got.mark

    def fresh(self) -> None:
        """The same ground and the same tools, nothing dug."""
        f = self.sim.f
        f.tiles = {}
        self.sim = C.Sim(f, [C.Tool(sh.verts, sh.tris, press=sh.press, takes=sh.takes, cell=f.cell, name=sh.name)
                             for sh in self.shapes], crumbs=False)

    def smooth(self, scene) -> None:
        """The ground as it was before anything was dug."""
        w = Was(_mark(), scene.get(STAMP))
        self.history.append(w)
        scene[STAMP] = w.mark
        self.key = None
        self.stale = True

    # ---- film --------------------------------------------------------------------------------------------------------
    def sync_path(self, scene) -> None:
        """The film for the animation as it is built now (what is the same as before stays worked out)."""
        self.check_path = False
        sig = _motion_sig(scene, self.shapes)
        if self.film is not None and sig == self.path_sig:
            return
        t0 = time.perf_counter()
        path = read_path(scene, self)
        self.first = int(scene.frame_start)
        fps = scene.render.fps / scene.render.fps_base
        if self.film is not None and abs(self.film.fps - fps) < 1e-9:
            k = self.film.change(path)
            self.done = min(self.done, k)
            self.heard = {q: a for q, a in self.heard.items() if q < k}
            _tell_water(scene, self.first + k)
        else:
            self.fresh()
            self.heard = {}
            self.listen()
            self.film = C.Film(self.sim, path, fps, every=1, limit_mb=MEMORY_MB)
            self.done = 0
            _tell_water(scene, self.first)
        self.worked = self.worked if self.done else 0.0
        self.path_sig = sig
        self.looks(scene, path)
        self.airs(scene, True)
        self.film_rect = self.reach(path)
        self.span = _span(scene)
        self.last_places = None
        TIMES["path"] = time.perf_counter() - t0

    def reach(self, path):
        """The tiles the tools' boxes pass over, with room for the heaps: (first, last + 1) along x and y."""
        lo, hi = np.full(2, np.inf), np.full(2, -np.inf)
        size = C.TILE * self.sim.f.cell
        for n, sh in enumerate(self.shapes):
            a, b = sh.verts.min(0), sh.verts.max(0)
            box = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])])
            Ms = [p[n] for p in path if p[n] is not None]
            if not Ms:
                continue
            P = np.einsum("kij,vj->kvi", np.array(Ms)[:, :3, :3], box) + np.array(Ms)[:, None, :3, 3]
            deep = max(0.0, self.sim.f.z0 - float(P[..., 2].min())) if self.kind != "TERRAIN" else 1.0
            room = BED_EDGE + 1.5 * min(deep, 6.0)
            lo, hi = np.minimum(lo, P[..., :2].min((0, 1)) - room), np.maximum(hi, P[..., :2].max((0, 1)) + room)
        if not np.isfinite(lo).all():
            return None
        return (int(math.floor(lo[0] / size)), int(math.ceil(hi[0] / size)),
                int(math.floor(lo[1] / size)), int(math.ceil(hi[1] / size)))

    def picture_of(self, scene, frame=None) -> int:
        f = scene.frame_current if frame is None else frame
        return min(max(int(f) - self.first, 0), max(len(self.film.path) - 1, 0))

    def work(self, k: int, budget) -> bool:
        t0 = time.perf_counter()
        there = self.film.work(k, budget)
        if self.film.k is not None and self.film.k + 1 > self.done:
            self.done = self.film.k + 1
            self.worked += time.perf_counter() - t0
        return there

    def pictures(self) -> int:
        return len(self.film.path) if self.film is not None else 0

    # ---- drawing ------------------------------------------------------------------------------------------------------
    def draw(self, scene, make: bool = True) -> int:
        """What changed since the last picture, into the tiles' pictures. ``make`` False: no new object may be made now (a
        frame change, a render). Returns how many tiles were written."""
        t0 = time.perf_counter()
        f = self.sim.f
        tiles = f.tiles
        drawn = self.drawn
        self.light, self.turn = _light(), self.turn + 1
        if not self.light and self.seconds:
            self.seconds = {}
        todo = set()
        for q, t in tiles.items():
            was = drawn.get(q, 0)
            if was is t:
                continue
            todo.add(q)
            old = was if isinstance(was, tuple) else f.tile(*q) if was is None else None
            todo |= _beside(q, old, t, tiles, drawn)
        gone = [q for q, t in drawn.items() if t is not None and q not in tiles]
        for q in gone:
            todo |= {p for p in _ring(q) if p in tiles}
        want = self.covered(tiles)
        if self.bed is not None:
            self.bed_covers(scene, want)
        extra = {q for q in want if q not in tiles}
        for q in extra:
            if q not in drawn or drawn[q] is not None or q in gone:
                todo.add(q)
        k = self.film.k if self.film is not None else None
        prints = self.marks.kept(k) if self.light and k is not None and self.marks is not None else None
        if prints is None:
            prints = self.marks.at(k) if k is not None and self.marks is not None else self.marks.tiles if self.marks is not None else {}
        self.shown_prints = prints
        now = self.turn_of if self.light else lambda q: True
        todo |= {q for q in prints if q in tiles and prints[q] is not self.drawn_marks.get(q) and now(q)}
        damp, wet = self.damp is not None and self.damp.level is not None, {}
        if damp:
            here = list(tiles)
            wet = dict(zip(here, self.damp.near(here, k if k is not None else 1 << 30, C.TILE * f.cell)))
            todo |= {q for q in here if wet[q] != self.drawn_damp.get(q, 0) and now(q)}
        todo &= want
        away = [q for q in drawn if q not in want]
        for q in away:
            del drawn[q]
            self.pool.drop(q)
        new = [q for q in todo if q not in self.pool.of]
        if len(new) > len(self.pool.free):
            if not make:
                room = set(new[:len(self.pool.free)])
                todo = {q for q in todo if q in self.pool.of or q in room}
                self.short = True
            else:
                self.grow(scene, len(self.pool.of) + len(new))
        n, shapes = 0, {} if self.bits is not None and scene.fresing.soil.crumbs else None
        for q in sorted(todo):
            slopes = look = None
            seen = now(q) or q not in self.seconds
            if self.look is not None:
                slopes = self.slope(q)
                if q not in self.pool.of:
                    look = self.look.picture(q)
            if self.pool.put(q, D.numbers(f, q, slopes, self.marked, shapes), look):
                drawn[q] = tiles.get(q)
                self.drawn_marks[q] = prints.get(q) if seen else _OLD
                self.drawn_damp[q] = wet.get(q, 0) if seen else _OLD
                n += 1
        show = self.holes if self.holes is not None else self.bed
        if todo or away:
            show.show(self.pool.of)
        TIMES["bits"] = self.crumbs(scene, todo, away, k, shapes)
        if n or away:
            _STATE["wrote"] = time.perf_counter()
        TIMES["draw"], TIMES["tiles"] = time.perf_counter() - t0, n
        return n

    def crumbs(self, scene, todo, away, k, shapes=None) -> float:
        """The crumbs near the camera (``soil_bits``), dust and cloud (``soil_air``)."""
        t0 = time.perf_counter()
        if self.bits is not None:
            whole = _whole()
            self.bits.draw(scene, self, todo, away, whole, shapes or {}, self.turn_of if self.light else None)
            TIMES["dust"] = -time.perf_counter()
            if not self.light or self.turn % 3 == 1:
                self.dust.draw(scene, self, k, whole)
            TIMES["dust"] += time.perf_counter()
            self.finds.draw(scene, self, whole)
        return time.perf_counter() - t0

    def grow(self, scene, n: int) -> None:
        if self.pool.ensure(n) and _ride(scene) is not None:
            self.rides(scene)

    def slope(self, q):
        kept = self.__dict__.setdefault("_slopes", {})
        if q not in kept:
            kept[q] = self.look.slopes(q)
        return kept[q]

    def covered(self, tiles) -> set:
        """The tiles to draw: over a terrain whose points lie farther apart than a tile is wide, whole faces of it."""
        g = self.holes.group() if self.holes is not None else 1
        if g == 1:
            return set(tiles)
        out = set()
        for x, y in tiles:
            a, b = x // g * g, y // g * g
            out |= {(a + i, b + j) for i in range(g) for j in range(g)}
        return out

    def bed_covers(self, scene, want) -> None:
        r = self.film_rect if self.film is not None else None
        if r is None:
            r = self.reach([self.last_places]) if self.last_places is not None else None
            have = self.bed.rect[:4] if self.bed.rect is not None else None
            if have is not None and self.film is None:
                r = have if r is None else (min(r[0], have[0]), max(r[1], have[1]), min(r[2], have[2]), max(r[3], have[3]))
        if r is None:
            r = (0, 1, 0, 1)
        if want:
            a = np.array(list(want))
            lo, hi = a.min(0), a.max(0) + 1
            if lo[0] < r[0] or lo[1] < r[2] or hi[0] > r[1] or hi[1] > r[3]:
                e = 1 if self.film is not None else 3
                r = (min(r[0], int(lo[0]) - e), max(r[1], int(hi[0]) + e), min(r[2], int(lo[1]) - e), max(r[3], int(hi[1]) + e))
        if self.bed.cover(r, self.bed_height(scene)):
            self.make_room(scene)

    def bed_height(self, scene) -> float:
        """How far the bed's edge slopes down to what is under it."""
        if self.kind == "SEABED":
            return 0.15
        from . import surroundings
        under = self.level - surroundings.floor_height(scene)
        return float(min(max(under + 0.03, 0.05), 3.0))

    def make_room(self, scene) -> None:
        """Floors under the bed get a hole as large as it: a trench is never hidden by them."""
        a, b, c, d = self.bed.rect[:4]
        s = self.bed.size
        box = (a * s, b * s, c * s, d * s)
        D.make_room(scene, box, self.level)
        t = self.terrain(scene)
        if t is None:
            self.under = None
        elif self.kind == "BED":                              # a bed of its own on a terrain: that is open under it
            if self.under is None or self.under.t is not t:
                self.under = D.Holes(scene, t, s)
            self.under.show_box(box)
        if self.kind == "SEABED":
            from . import ocean_floor
            ocean_floor.refresh_ways(scene)

    def far(self) -> str:
        """Why nothing is dug, when nothing is: no part comes down to the ground. "" when one does."""
        if self.sim is not None and self.key is not None and self.key[0][4] is not None and self.key[0][4] < 0.005:
            return "Nothing can be dug: the hard ground lies at the surface. Give it a depth, or untick Hard ground below"
        if self.sim is None or self.sim.f.tiles or (self.film is not None and self.done < self.pictures()):
            return ""
        path = self.film.path if self.film is not None else [self.last_places] if self.last_places is not None else []
        t, h, best = self.look.t if self.look is not None else None, self.shift(), None
        for n, sh in enumerate(self.shapes):
            for p in path[::5]:
                if p[n] is None:
                    continue
                w = sh.verts @ p[n][:3, :3].T + p[n][:3, 3]
                k = int(w[:, 2].argmin())
                z = float(w[k, 2]) - (float(t.height(w[k, 0] - h, w[k, 1] - h)) if t is not None else self.level)
                if best is None or z < best[0]:
                    best = (z, sh.name)
        if best is None or best[0] <= 0.0:
            return ""
        return f"Nothing is dug: the lowest part, {best[1]}, stays {units.show(best[0], "distance", stored="m")} above the ground"


def _ring(q) -> list:
    return [(q[0] + i, q[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]


def _beside(q, old, new, tiles, drawn) -> set:
    """The drawn tiles beside ``q`` whose edge shows its first or last cells, when those changed."""
    out = set()
    e = {-1: slice(None, 2), 0: slice(None), 1: slice(-1, None)}
    for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1)):
        p = (q[0] + i, q[1] + j)
        if p not in drawn and p not in tiles:
            continue
        w = (e[j], e[i])
        if old is None or not (np.array_equal(old[0][w], new[0][w]) and np.array_equal(old[1][w], new[1][w])):
            out.add(p)
    return out


def _same(p, q) -> bool:
    return len(p) == len(q) and all((a is None) == (b is None) and (a is None or np.abs(a - b).max() < 1e-6)
                                    for a, b in zip(p, q))


def _fits(a, b) -> bool:
    """Can ground dug under the one key lie under the other? The same cells, place and hard ground; the soil may differ."""
    return (a[0][1], a[0][2], a[0][4]) == (b[0][1], b[0][2], b[0][4])


def _show(ob, on: bool) -> None:
    """Only when it changes: every write tells Blender that something was shown or hidden."""
    if ob.hide_viewport == on:
        ob.hide_viewport = not on
    if ob.hide_render == on:
        ob.hide_render = not on


def _hops(p, q) -> int:
    far = max((float(np.linalg.norm(a[:3, 3] - b[:3, 3])) for a, b in zip(p, q) if a is not None and b is not None), default=0.0)
    n = max(min(int(math.ceil(far / HOP)), 12), int(math.ceil(far / LEAP)), 1)
    return n if n <= LEAPS else 1


def _between(p, q, k: float) -> list:
    out = []
    for a, b in zip(p, q):
        if a is None or b is None:
            out.append(b)
            continue
        from mathutils import Matrix
        A, B = Matrix(a.tolist()), Matrix(b.tolist())
        r = A.to_quaternion().slerp(B.to_quaternion(), k)
        M = np.eye(4)
        M[:3, :3] = _np(r.to_matrix())
        M[:3, 3] = a[:3, 3] * (1 - k) + b[:3, 3] * k
        out.append(M)
    return out


def _world(ob):
    from . import logic
    return logic.world(ob)


def _keyed(tops) -> bool:
    """Something with keys moves one of these objects."""
    from . import flex, machining
    names = flex.depends_on(tops)
    return any(machining._fcurves(bpy.data.objects[n]) for n in names if n in bpy.data.objects)


def _motion_sig(scene, shs) -> str:
    """Changes when the movement of a ticked part may have changed."""
    from . import flex, machining
    h = hashlib.blake2b(digest_size=16)
    h.update(f"{scene.frame_start}:{scene.frame_end}:{scene.render.fps}:{scene.render.fps_base}".encode())
    names = flex.depends_on([sh.top for sh in shs] + [sh.hide for sh in shs if sh.hide is not None] + [_ride(scene)])
    for n in sorted(names):
        ob = bpy.data.objects.get(n)
        if ob is None:
            continue
        h.update(n.encode())
        h.update(machining._mat_bytes(ob.matrix_parent_inverse))
        fcs = machining._fcurves(ob)
        drivers = list(ob.animation_data.drivers) if ob.animation_data is not None else []
        for fc in fcs:
            machining._hash_fcurve(h, fc)
            for m in fc.modifiers:
                if m.type == "FNGENERATOR":
                    h.update(repr((m.amplitude, m.phase_multiplier, m.phase_offset, m.value_offset)).encode())
        for fc in drivers:
            h.update(f"{fc.data_path}[{fc.array_index}]:{fc.driver.type}:{fc.driver.expression}".encode())
            for m in fc.modifiers:
                if m.type == "GENERATOR":
                    h.update(repr(list(m.coefficients)).encode())
        if not fcs and not drivers:
            h.update(machining._mat_bytes(ob.matrix_basis))
        if "fr_value" in ob and not any(fc.data_path == '["fr_value"]' for fc in [*fcs, *drivers]):
            h.update(f"{float(ob['fr_value']):.9f}".encode())
    return h.hexdigest()


def _from_keys(scene, tops, first: int, n: int) -> dict | None:
    """{name: (n, 4, 4) world} worked out from the joints' keys alone (no pass through the frames: 3 s for 100 pictures
    beside a model of 11,500 parts); None when anything else moves one of them."""
    from . import swing
    if first < 1:
        return None
    js = {x.motion.name: x for x in scene.fresing.joints if x.motion is not None}
    kept, out = {}, {}
    for top in tops:
        W = np.eye(4)[None]
        for ob in swing._chain(top):
            if ob.name not in kept:
                L = swing._local(scene, ob, js, first + n - 1)
                if L is None:
                    return None
                kept[ob.name] = L[first - 1:] if len(L) > 1 else L
            W = W @ kept[ob.name]
        out[top.name] = np.broadcast_to(W, (n, 4, 4))
    return out


def read_path(scene, run: Run) -> list:
    """The tools' places in every picture of the animation: from the joints' keys, else one pass through the frames (or
    what Build read)."""
    from . import flex
    first, n = int(scene.frame_start), max(int(scene.frame_end) - int(scene.frame_start) + 1, 1)
    ride = _ride(scene)
    tops = list(dict.fromkeys([sh.top for sh in run.shapes] + ([ride] if ride is not None else [])))
    got = _from_keys(scene, tops, first, n)
    if got is None:
        _STATE["guard"] += 1
        try:
            with live_made.updating():
                got = flex.read_places(scene, tops, first, n)
        finally:
            _STATE["guard"] -= 1
    hide = [None if sh.hide is None else _hide_curve(sh.hide) for sh in run.shapes]
    out = []
    for k in range(n):
        worlds = [None if fc is not None and fc.evaluate(first + k) > 0.5 else got[sh.top.name][k]
                  for sh, fc in zip(run.shapes, hide)]
        out.append(run.places(scene, worlds, None if ride is None else got[ride.name][k][:2, 3]))
    return out


# ---------------------------------------------------------------------------------------------------- the engine

def run_of(scene, new: bool = True):
    run = _RUNS.get(scene.session_uid)
    if run is None and new:
        run = _RUNS[scene.session_uid] = Run(scene)
    return run


def sync(scene, budget=None) -> bool:
    """Everything as it should be now. ``budget`` None: worked out to the picture shown. True = there is more to do."""
    if not wanted(scene):
        run = run_of(scene, new=False)
        if run is not None:
            if run.key is not None:
                _tell_water(scene, run.first)
            run.stop_drawing(scene)
            run.key = None
        return False
    run = run_of(scene)
    if run.pool is not None and not (run.pool.alive() and (run.bed is None or run.bed.alive()) and (run.finds is None or run.finds.alive())):
        run.key = None                                       # (its objects were deleted, or an undo took them)
        run.stale = True
    if run.stale:
        run.setup(scene)
        if run.sim is not None and run.bed is not None and run.bed.rect is not None:
            run.make_room(scene)                             # (other surroundings may lie there now)
    if run.sim is None:
        return False
    if not run.filming(scene):
        if run.film is not None:                             # the animation was taken off: the ground starts smooth again
            run.key = None
            run.setup(scene)
        return run.live(scene, BUDGET if budget is None else budget)
    if run.check_path or run.film is None or run.span != _span(scene):
        run.sync_path(scene)
    k = run.picture_of(scene)
    if not run.work(k, budget):
        return True
    run.draw(scene)
    if run.done < run.pictures() and not _playing():
        run.work(run.pictures() - 1, None if budget is None else 2 * budget)       # ahead of the picture shown (then back to it: kept states)
        run.film.work(k)
        return True
    if run.done >= run.pictures() and run.film_rect is not None and len(run.film.marks):
        most = len(run.film.marks[max(run.film.marks)][0])
        g = run.holes.group() if run.holes is not None else 1
        run.grow(scene, most * g * g)
        if budget is not None and run.marks is not None and run.marks.path:
            return run.marks.ahead(budget)
    return False


def _playing() -> bool:
    from . import view_nav
    return not bpy.app.background and view_nav.playing()


def _light() -> bool:
    return _playing() and not _whole()


@persistent
def _on_played(_scene=None, _dummy=None):
    """It stands still again: what was drawn in turns is drawn whole."""
    if any(r.light for r in _RUNS.values()):
        schedule(0.02)


def _off_main_thread() -> bool:
    from . import machining
    return machining._off_main_thread()


def schedule(delay: float = 0.0) -> None:
    if bpy.app.background or _STATE["rendering"]:
        return
    if not bpy.app.timers.is_registered(_tick):
        bpy.app.timers.register(_tick, first_interval=delay)


def _whole() -> bool:
    """For a render: every crumb, the dust in its full fineness."""
    return bool(bpy.app.background or _STATE["rendering"] or _STATE["whole"])


def _waits() -> bool:
    """No live update now: a render, an undo that is not yet drawn again (``_after_undo``), a pass through the frames."""
    if _STATE["undone"] and time.perf_counter() - _STATE["undone"] > 2.0:
        _STATE["undone"] = 0.0                               # (an undo that never sent its end)
    return bool(_STATE["rendering"] or _STATE["guard"] or _STATE["undone"] or live_made.undoing())


def _shown_scenes() -> list:
    wm = bpy.context.window_manager
    return list(dict.fromkeys(w.scene for w in wm.windows)) if wm is not None else []


def _tick():
    """The one timer: works a little, lets the view draw, goes on; quiet when nothing is left."""
    if _waits():
        return 0.2
    more = False
    wrote = _STATE["wrote"]
    from . import editors
    if editors.busy():                                       # (a view's settings are left alone until it was drawn)
        return 0.2
    for scene in _shown_scenes():
        if not hasattr(scene, "fresing") or (not wanted(scene) and run_of(scene, new=False) is None):
            continue
        try:
            with live_made.updating():
                more |= bool(sync(scene, BUDGET))
            run = run_of(scene, new=False)
            if run is not None:
                run.fault = []
            D.outlines(scene, run is not None and run.sim is not None)
        except ReferenceError:
            _anew(scene)
            more = True
        except Exception as exc:                             # never break the app over the ground
            _fault(scene, exc)
    if _STATE["wrote"] != wrote or not more:
        redraw()
    elif time.perf_counter() - _STATE["said"] > 0.3:         # working ahead: only the panel's progress is drawn
        _STATE["said"] = time.perf_counter()
        redraw(("UI", "TOOLS"))
    if more:
        return 0.0 if not _playing() else 0.05
    _quiet_later()
    return None


def _anew(scene) -> None:
    """The run holds something Blender took away: another one, that knows what was dug."""
    old = _RUNS.pop(scene.session_uid, None)
    if old is not None:
        run_of(scene).history = old.history


def _fault(scene, exc) -> None:
    import traceback
    traceback.print_exc()
    run = run_of(scene)
    run.fault = [f"The ground could not be worked out ({exc})"]
    run.stale = False


def _quiet_later() -> None:
    if not bpy.app.timers.is_registered(_quiet):
        bpy.app.timers.register(_quiet, first_interval=PACK_AFTER)


def _quiet():
    if _waits() or bpy.app.timers.is_registered(_tick) or _playing():
        return PACK_AFTER
    if time.perf_counter() - _STATE["wrote"] < PACK_AFTER:
        return PACK_AFTER
    return 0.05 if D.settle() else None


def redraw(regions=()) -> None:
    """The 3D views (or only these regions of them)."""
    wm = bpy.context.window_manager
    for w in wm.windows if wm is not None else ():
        for a in w.screen.areas:
            if a.type == "VIEW_3D" and not regions:
                a.tag_redraw()
            elif a.type == "VIEW_3D":
                for r in a.regions:
                    if r.type in regions:
                        r.tag_redraw()


def changed(scene) -> None:
    """A choice was changed (or the parts, or what is shown)."""
    run = run_of(scene, new=False)
    if run is not None:
        run.stale = True
    if bpy.app.background:
        return
    schedule()


def refresh(scene) -> None:
    """Now, whole (a button, a test, a background run)."""
    with live_made.updating():
        for _i in range(100000):
            if not sync(scene, None):
                break


# ---------------------------------------------------------------------------------------------------- hooks

@persistent
def _on_frame(scene, _dg=None):
    if scene is None or _STATE["guard"] or _STATE["undone"] or live_made.undoing():
        return
    run = run_of(scene, new=False)
    if run is None and not bpy.app.background and wanted(scene):
        schedule()                                           # (a scene shown for the first time)
    if run is None or run.film is None:
        return
    if _off_main_thread() and not scene.render.use_lock_interface and not bpy.app.background:
        return                                               # a render in the window that may read these pictures meanwhile
    try:
        if not run.pool.alive():
            return
        whole = bpy.app.background or _STATE["rendering"]
        k = run.picture_of(scene)
        if run.work(k, None if whole else BUDGET):
            with live_made.updating():
                run.draw(scene, make=False)
        if not whole and (run.span != _span(scene) or run.done < run.pictures() or run.film.k != k or run.__dict__.pop("short", False)):
            schedule(0.05)
    except ReferenceError:
        run.stale = True
    except Exception as exc:                                 # never break the playing over the ground
        _fault(scene, exc)


@persistent
def _after_frame(scene, _dg=None):
    """A render's picture: the camera stands where it stands in this frame only now, and the crumbs go by its place."""
    if scene is None or not (bpy.app.background or _STATE["rendering"]) or _STATE["guard"]:
        return
    run = run_of(scene, new=False)
    try:
        if run is not None and run.bits is not None and run.sim is not None:
            if scene.fresing.soil.crumbs:
                run.bits.show(scene, run.sim.f, True, False)
            run.finds.draw(scene, run, True)
    except ReferenceError:
        run.stale = True


@persistent
def _on_update(scene, dg=None):
    if scene is None or bpy.app.background or _waits():
        return
    if not wanted(scene):
        return
    run = run_of(scene, new=False)
    if run is None:                                          # (a scene shown for the first time)
        schedule()
        return
    if dg is not None and (dg.id_type_updated("COLLECTION") or dg.id_type_updated("MESH")):
        run.stale = True                                     # something was hidden, shown, deleted, or got another shape
    elif dg is not None and dg.id_type_updated("ACTION"):
        run.check_path = True                                # keys changed by hand
    elif run.film is not None and run.span != _span(scene):
        pass                                                 # other frames, another speed
    elif run.film is None:
        try:
            if run.sim is None or run.last_places is None or _same(run.now(scene), run.last_places):
                return
        except ReferenceError:
            run.stale = True
    else:
        return
    schedule()


@persistent
def _on_load(_dummy=None):
    _RUNS.clear()
    _STATE.update(rendering=False, guard=0, blank=[], undone=0.0)
    if bpy.app.background:
        return
    if any(wanted(sc) for sc in bpy.data.scenes):
        schedule(0.5)


@persistent
def _before_undo(_scene=None, _dummy=None):
    if not bpy.app.background and _RUNS:
        _STATE["undone"] = time.perf_counter()


def _after_undo(scene) -> None:
    _STATE["undone"] = 0.0
    try:
        _again_after_undo(scene)
    except ReferenceError:                                   # (it holds something the undo took: all of it anew)
        _anew(scene)
        schedule()


def _again_after_undo(scene) -> None:
    run = run_of(scene, new=False)
    if run is None and not wanted(scene):
        return
    run = run_of(scene)
    run.stale = run.check_path = True
    if run.sim is None or not wanted(scene):
        schedule()
        return
    if not run.setup(scene) and run.sim is not None:         # its objects may be older ones now: every tile is written again
        run.drawing(scene, run.terrain(scene) if run.kind == "TERRAIN" else None)
    if run.film is None and run.sim is not None and not run.filming(scene):
        run.recall(scene)
    schedule()


@persistent
def _on_render_init(_scene=None, _dummy=None):
    _STATE["rendering"] = True


@persistent
def _on_render_done(_scene=None, _dummy=None):
    _STATE["rendering"] = False
    if any(r.sim is not None for r in _RUNS.values()):         # (the view has fewer crumbs, a coarser dust)
        schedule(0.2)


@persistent
def _save_pre(*_args):
    """The pictures leave the file: they are worked out again from the choices."""
    if not D.collections() or _blocked():
        return
    D.blank()
    _STATE["blank"] = list(_RUNS)


@persistent
def _save_post(*_args):
    if not _STATE["blank"]:
        return
    _STATE["blank"] = []
    scenes = {sc.session_uid: sc for sc in bpy.data.scenes}
    for uid, run in list(_RUNS.items()):
        scene = scenes.get(uid)
        if scene is None or run.sim is None or run.pool is None or not run.pool.alive():
            continue
        try:
            run.again(scene)
        except Exception as exc:
            _fault(scene, exc)
    if not bpy.app.background:
        _quiet_later()


def _again(run: Run, scene) -> None:
    """Every tile drawn now written once more (its picture was emptied)."""
    f = run.sim.f
    for q in list(run.pool.of):
        if run.look is not None:
            run.pool.put_look(q, run.look.picture(q))
        run.pool.pics[run.pool.of[q]].pixels.foreach_set(
            D.numbers(f, q, run.slope(q) if run.look is not None else None, run.marked).ravel())
    show = run.holes if run.holes is not None else run.bed
    show.show(run.pool.of, again=True)
    for part in (run.bits, run.dust):
        if part is not None and part.alive():
            part.last = None
    run.crumbs(scene, (), (), run.film.k if run.film is not None else None)
    _STATE["wrote"] = time.perf_counter()


Run.again = lambda self, scene: _again(self, scene)


def _blocked() -> bool:
    try:
        from . import compat
        return bool(compat.blocked())
    except Exception:  # noqa: BLE001
        return False


def look_again(scene) -> None:
    """The ground round it looks otherwise, its heights are the same (task 0842c: the wet sand of new waves)."""
    run = run_of(scene, new=False)
    if (run is None or run.kind != "TERRAIN" or run.look is None or run.sim is None or run.stale
            or run.look.t is not run.terrain(scene)):
        return
    run.look.forget()
    with live_made.updating():
        _again(run, scene)
        for q in run.pool.of:
            run.pool.nudge(run.pool.of[q])


def on_terrain(scene, ids) -> None:
    """``maker_terrain.AFTER_UPDATE``: the terrain was changed (or only painted) – or made, or taken away."""
    run = run_of(scene, new=False)
    if run is None:
        return
    t = run.terrain(scene)
    if run.kind != "TERRAIN" or run.look is None or t is None or run.look.t is not t or run.sim is None:
        run.stale = True
        schedule()
        return
    run.look.forget()
    run.__dict__.pop("_slopes", None)
    if not _other_heights(run, t):
        with live_made.updating():
            _again(run, scene)
            for q in run.pool.of:
                run.pool.nudge(run.pool.of[q])
        return
    run.key = None                                           # other heights: the ground starts from them
    run.stale = True
    schedule()


def _other_heights(run: Run, t) -> bool:
    """Were the terrain's heights changed where the ground is dug (or will be, in this film)?"""
    was, run.h0 = run.h0, t.h.copy()
    if was is None or was.shape != t.h.shape:
        return True
    r = run.film_rect
    qs = [*run.pool.of, *([(r[0], r[2]), (r[1] - 1, r[3] - 1)] if r is not None else [])]
    if not qs:
        return False
    s, a = C.TILE * run.sim.f.cell, np.array(qs)
    lo, hi = a.min(0) * s - 2 * t.step, (a.max(0) + 1) * s + 2 * t.step
    win = t.window(lo[0], lo[1], hi[0], hi[1])
    return win is not None and not np.array_equal(was[win], t.h[win])


def after_build(scene) -> list:
    """The end of ``animation.bake``: the movement is read at once, the ground is worked out after it."""
    if not wanted(scene):
        return []
    run = run_of(scene)
    run.stale = run.check_path = True
    if bpy.app.background:
        return []                                            # (``prepare``, or whoever draws, does it)
    try:
        with live_made.updating():
            run.setup(scene)
            if run.sim is not None and run.filming(scene):
                run.sync_path(scene)
    except Exception as exc:
        _fault(scene, exc)
    schedule()
    return [f"Live ground: {t}" for t in run.said]


def after_clear(scene) -> None:
    run = run_of(scene, new=False)
    if run is not None:
        run.check_path = True
        schedule()


def prepare(scene, progress=None) -> None:
    """Before a render in the background: every picture worked out, every object there."""
    if not wanted(scene):
        return
    run = run_of(scene)
    run.stale = run.check_path = True
    with live_made.updating():
        run.setup(scene)
        if run.sim is None:
            return
        if run.filming(scene):
            run.sync_path(scene)
            n = run.pictures()
            t0 = time.perf_counter()
            for k in range(n):
                run.work(k, None)
                if progress is not None and time.perf_counter() - t0 > 1.0:
                    t0 = time.perf_counter()
                    progress(0, f"Live ground: picture {k + 1} of {n}")
    refresh(scene)


def sync_for_render(scene) -> None:
    """Just before a picture is rendered in the window: the ground at the frame shown is there."""
    if not wanted(scene):
        return
    run = run_of(scene)
    if bpy.app.background and run.key is None:
        prepare(scene)
        return
    run.stale = True                                         # (a floor or a hall may have been made for this render)
    _STATE["whole"] = True
    try:
        with live_made.updating():
            for _i in range(2000):
                if not sync(scene, None):
                    break
                if run.film is not None and run.film.k == run.picture_of(scene) and run.drawn:
                    break
    finally:
        _STATE["whole"] = False


def after_world(scene) -> None:
    """The end of ``world.apply``: a floor, a hall or a sea may have been made anew – it makes room for the bed at once."""
    run = run_of(scene, new=False)
    if run is None or not wanted(scene):
        return
    changed(scene)
    if run.bed is not None and run.bed.rect is not None and run.sim is not None:
        try:
            with live_made.updating():
                run.make_room(scene)
        except ReferenceError:
            run.key = None


def carry_over(scene, ob_old, ob_new) -> None:
    """A model update: the new part moves the ground where the old one did."""
    if ob_old is ob_new:
        return
    s = settings(scene)
    for it in s.parts if s is not None else ():
        if it.part == ob_old:
            it.part = ob_new
            changed(scene)


def height_at(scene, x, y):
    """The ground's height as it is now at world places, for what drives over it or lies in it; None = no live ground.
    ``x``, ``y``: arrays."""
    run = run_of(scene, new=False)
    if run is None or run.sim is None:
        return None
    f, h = run.sim.f, 0.5 * run.sim.f.cell
    return np.asarray(f.at(np.asarray(x, float) + h, np.asarray(y, float) + h), float) + f.z0


def dug(scene, x, y, frame=None):
    """How much higher (+) or lower (-) than undug the ground lies at world places, for the water over it (task 0874):
    at a ``frame`` of the film, or now. None = no live ground, or nothing moved there."""
    run = run_of(scene, new=False)
    if run is None or run.sim is None or not wanted(scene):
        return None
    f = run.sim.f
    tiles = f.tiles
    if frame is not None and run.film is not None and len(run.film.path):
        k = run.picture_of(scene, frame)
        if k in run.film.marks:
            tiles = run.film.marks[k][0]
        else:
            run.work(k, None)
            tiles = f.tiles
    if not tiles:
        return None
    size = C.TILE * f.cell
    q = np.array(list(tiles))
    x, y = np.asarray(x, float) + 0.5 * f.cell, np.asarray(y, float) + 0.5 * f.cell
    here = (x >= q[:, 0].min() * size) & (x < (q[:, 0].max() + 1) * size) & (y >= q[:, 1].min() * size) & \
        (y < (q[:, 1].max() + 1) * size)
    if not here.any():
        return None
    out, was = np.zeros(x.shape), f.tiles
    f.tiles = tiles
    try:
        now, ground = f._places(x[here], y[here], lambda a, b: (f.tile(a, b)[0], f.undug(a, b)))
    finally:
        f.tiles = was
    out[here] = np.asarray(now, float) - ground
    return out


def _tell_water(scene, frame: int) -> None:
    """The water that runs over this ground is worked out again from ``frame`` on (task 0874)."""
    from . import moving_water
    moving_water.ground_changed(scene, frame)


def web_left_out(scene) -> list:
    """The web 3D model's page shows the machine without the ground it digs (said under Export…)."""
    return ["the live ground"] if wanted(scene) else []


WEB_LEFT = web_left_out


HANDLERS = (("frame_change_pre", _on_frame), ("frame_change_post", _after_frame), ("depsgraph_update_post", _on_update), ("load_post", _on_load),
            ("animation_playback_post", _on_played), ("render_init", _on_render_init), ("render_complete", _on_render_done), ("render_cancel", _on_render_done),
            ("undo_pre", _before_undo), ("redo_pre", _before_undo), ("save_pre", _save_pre), ("save_post", _save_post),
            ("save_post_fail", _save_post))


def register():
    live_made.draw_again_after_undo(_after_undo)
    for name, fn in HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)
    from . import maker_terrain
    if on_terrain not in maker_terrain.AFTER_UPDATE:
        maker_terrain.AFTER_UPDATE.append(on_terrain)


def unregister():
    for name, fn in HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
    from . import maker_terrain
    while on_terrain in maker_terrain.AFTER_UPDATE:
        maker_terrain.AFTER_UPDATE.remove(on_terrain)
    for timer in (_tick, _quiet):
        if bpy.app.timers.is_registered(timer):
            bpy.app.timers.unregister(timer)
    _RUNS.clear()
    _STATE.update(rendering=False, guard=0, blank=[], undone=0.0)
