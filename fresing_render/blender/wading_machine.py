"""A machine that goes into the sea (task 0874): how deep its way takes it, what of it is wet, sand on its tracks. Without
Blender: ``core/wading.py``; the materials: ``wading_look.py``; its rows in the drive panel and their buttons: ``ops_wading.py``.

**How deep** looks at shapes only: the ground under the way, the still water, the deck's underside, the waves of the chosen sea
for some minutes. No stability, no strength – the panel says so. The depth is there at once, the waves a moment later.

**Wet and dry**: Build reads where the machine's parts go (what a joint or a drive moves, once each; a track's links as they run
round), and writes per part that got wet, as keys: which side of it is wet, up to where, and how wet it still is. The mark is the
part's own, so it turns with it. Nothing runs while the film plays. Stop takes them off."""

from __future__ import annotations

import hashlib
import json
import time

import bpy
import numpy as np
from bpy.props import BoolProperty, FloatProperty, PointerProperty

from ..core import wading as A
from . import build, maker_terrain, track_soil, wading, wading_look

DECK = "fr_wade_deck"                    # on a machine's top: the part picked as its deck (its ``fr_uid``; none = found by itself)
HIGH, FILM, WAY = "fr_wet_high", "fr_wet_film", "fr_wet_way"        # on a part while built: keyed
SAND = "fr_wet_sand"                     # on a part of its tracks while built
SEA_WAS = "fr_wade_sea"                  # on the scene while built: the sea it was worked out with
LOOK_EVERY = 0.2                         # s: the water is asked at a part this often
MINUTES = 5.0
_DEEP: dict = {}                         # drive name -> (key, Deep, with waves?)
_ASKED: dict = {}                        # drive name -> (scene name, key): the waves are still to be looked at


_WAYS: dict = {}                         # drive name -> (what its way hangs on, its places): the long part of a look
_ON_IT: dict = {}                        # drive name -> (the state of the scene it was read at, what lies on the ground there)
_STRAND: dict = {}                       # scene name -> (its shore, how high the wash comes, where the sea can run up to)
_READ: dict = {}                         # scene name -> {a machine: its parts' places and the water there along the film}


def _changed(what: str):
    """A setting changed on a built film: written at once, inside the setting's own undo step (the film is read only once)."""
    def update(self, context):
        scene = self.id_data
        if not scene.fresing.anim_baked:
            return
        if what == "sand" and _sea(scene)[0] is not None:
            _sand(scene)
        else:
            bake(scene, again=True)
    return update


class FRWading(bpy.types.PropertyGroup):
    """How machines come out of the sea (one per project)."""
    wet: BoolProperty(
        name="Wet and dry", default=True, update=_changed("wet"),
        description="Parts of a driven machine are dark and shining up to where the water and its waves came, and dry slowly "
                    "once they are out. Worked out with Build animation")
    dries: FloatProperty(
        name="Dry again after (min)", default=8.0, min=0.1, max=120.0, soft_max=30.0, step=10, precision=1, update=_changed("wet"),
        description="How many minutes a part takes to dry once it is out of the water. Type less to see it dry within a short "
                    "film. Takes effect at once on a built animation")
    sand: FloatProperty(
        name="Sand on the tracks", default=0.0, min=0.0, max=1.0, subtype="FACTOR", update=_changed("sand"),
        description="Sand that sticks to the tracks and to what stands on the ground: 0 = clean, 1 = thick. Wet sand is darker. "
                    "Shows on a built animation")


SCENE_PROPS = {"wading": PointerProperty(type=FRWading)}


def settings(scene) -> FRWading:
    return scene.fresing.wading


# ---------------------------------------------------------------------------------------------------- which parts

def parts_of(top) -> list:
    """The shown parts of a machine: [object with a mesh]."""
    out, todo = [], [top]
    while todo:
        o = todo.pop()
        todo += list(o.children)
        if o.type == "MESH" and not o.hide_render and len(o.data.vertices):
            out.append(o)
    return out


def _boxes(obs) -> tuple:
    B = np.array([[v[:] for v in o.bound_box] for o in obs], float)
    return B.min(1), B.max(1)


def _raw_boxes(obs) -> tuple:
    """Boxes of the meshes themselves (a part drawn by nodes: as made)."""
    lo, hi, memo = [], [], {}
    for o in obs:
        k = o.data.as_pointer()
        if k not in memo:
            c = np.empty(len(o.data.vertices) * 3, np.float32)
            o.data.vertices.foreach_get("co", c)
            c = c.reshape(-1, 3)
            memo[k] = (c.min(0), c.max(0))
        lo.append(memo[k][0])
        hi.append(memo[k][1])
    return np.array(lo, float).reshape(-1, 3), np.array(hi, float).reshape(-1, 3)


def _corners(lo, hi) -> np.ndarray:
    return np.array([[(lo, hi)[i][0], (lo, hi)[j][1], (lo, hi)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)])


def deck_of(scene, top) -> tuple:
    """(the deck part, was it picked?) – else the largest flat, level part that lies clear of the ground; (None, False)."""
    uid = top.get(DECK)
    parts = parts_of(top)
    if uid:
        got = next((o for o in parts if o.get(build.PROP_UID) == uid or o.name == uid), None)
        if got is not None:
            return got, True
    if not parts:
        return None, False
    T = np.linalg.inv(np.array(top.matrix_world, float))
    lo, hi = _raw_boxes(parts)
    best, size = None, 0.0
    M = np.array([T @ np.array(o.matrix_world, float) for o in parts])
    mid, half = 0.5 * (lo + hi), 0.5 * (hi - lo)
    up = np.array(top.matrix_world, float)[:3, :3].T @ np.array([0.0, 0.0, 1.0])
    a = int(np.argmax(np.abs(up)))
    flat = [i for i in range(3) if i != a]
    c = np.einsum("nij,nj->ni", M[:, :3, :3], mid) + M[:, :3, 3]
    h = np.einsum("nij,nj->ni", np.abs(M[:, :3, :3]), half)
    sign = 1.0 if up[a] > 0 else -1.0
    low, high = sign * c[:, a] - h[:, a], sign * c[:, a] + h[:, a]
    ground, tall = low.min(), high.max() - low.min()
    for k, o in enumerate(parts):
        w = 2 * h[k, flat]
        if low[k] < ground + 0.12 * tall or high[k] - low[k] > 0.35 * w.min():
            continue
        if w[0] * w[1] > size:
            best, size = o, w[0] * w[1]
    return best, False


def _underside(top, deck) -> np.ndarray:
    """Points of the deck's underside in the machine's coordinates (its four corners, the sides' middles, the middle)."""
    lo, hi = _raw_boxes([deck])
    M = np.linalg.inv(np.array(top.matrix_world, float)) @ np.array(deck.matrix_world, float)
    # the whole side of its box that looks down – not its lowest corners: pitched, those are both ends of one edge (task 0934)
    up = np.array(deck.matrix_world, float)[2, :3]
    a = int(np.argmax(np.abs(up) / np.maximum(np.linalg.norm(np.array(deck.matrix_world, float)[:3, :3], axis=0), 1e-12)))
    b, c = (i for i in range(3) if i != a)
    mid, half = 0.5 * (lo[0] + hi[0]), 0.5 * (hi[0] - lo[0])
    P = np.repeat(mid[None], 9, 0)
    P[:, a] = lo[0][a] if up[a] > 0 else hi[0][a]
    P[:, b] += half[b] * np.array([-1, 1, 1, -1, 0, 1, 0, -1, 0])
    P[:, c] += half[c] * np.array([-1, -1, 1, 1, -1, 0, 1, 0, 0])
    return P @ M[:3, :3].T + M[:3, 3]


# ---------------------------------------------------------------------------------------------------- how deep

def _sea(scene) -> tuple:
    """(level, the terrain) when there is a sea on the terrain."""
    from . import maker_water
    if getattr(scene.fresing, "background", None) not in maker_water.SEA_KINDS or maker_terrain.collection(scene) is None:
        return None, None
    t = maker_terrain.current(scene)
    return (maker_water.sea_level(scene), t) if t is not None and maker_water.shore(scene, t) is not None else (None, None)


class _Key:
    """What an answer hangs on: ``same`` equal, ``near`` (metres and turns) within ``NEAR`` – places are float32 and tremble while
    a film plays, a rounded number would jump."""
    NEAR = 1e-3

    def __init__(self, same: tuple, near=()):
        self.same, self.near = same, np.concatenate([np.ravel(a) for a in near]) if len(near) else np.zeros(0)

    def __eq__(self, other):
        return isinstance(other, _Key) and self.same == other.same and self.near.shape == other.near.shape and \
            bool((np.abs(self.near - other.near) <= self.NEAR).all())

    __hash__ = None


def _surface_key(g, i, seen):
    """The surface hit by Ground.solid, even if a slope changes inside the same box."""
    ob, inst = g.objs[i]
    if inst is None:
        evaluated = ob.evaluated_get(g.dg)
        mesh, matrix = evaluated.data, ob.matrix_world
    else:
        mesh, matrix = inst
    if mesh not in seen:
        # Shared shapes are read once per change of the scene, only near the route.
        coords = np.empty(3 * len(mesh.vertices), np.float32)
        corners = np.empty(len(mesh.loops), np.int32)
        starts = np.empty(len(mesh.polygons), np.int32)
        mesh.vertices.foreach_get("co", coords)
        mesh.loops.foreach_get("vertex_index", corners)
        mesh.polygons.foreach_get("loop_start", starts)
        seen[mesh] = tuple(hash(a.tobytes()) for a in (coords, corners, starts))
    return ob.name, np.asarray(matrix, np.float32).tobytes(), seen[mesh]


def _on_the_ground(scene, item) -> tuple:
    """What this machine could stand on besides the terrain – floors, ramps, parts of other models: where each stands. Read again
    only when something in the scene changed, and in the window not before that stands still (``hover.box_index``)."""
    from . import drive as DR
    from . import hover
    got = _ON_IT.get(item.name)
    now = got is None or bpy.app.background
    dg = bpy.context.evaluated_depsgraph_get() if now else bpy.context.view_layer.depsgraph      # (a panel's draw works nothing out)
    idx = hover.box_index(scene, dg, build_now=now) if dg is not None else None
    if got is not None and (idx is None or got[0] == idx.key):
        return got[1]
    g = DR._ground(scene, item)
    P = [np.asarray(p.points, float)[:, :2] for p in DR.read(item).pieces if len(p.points)]
    on: tuple = ()
    if P and len(g.objs):
        P, room = np.concatenate(P), 2.0 * max(DR.measured(item)["size"]) + 1.0
        hit = ((g.lo[:, :2] <= P.max(0) + room) & (g.hi[:, :2] >= P.min(0) - room)).all(1)
        seen = {}
        on = tuple(sorted(_surface_key(g, i, seen) for i in np.flatnonzero(hit)))
    if len(_ON_IT) > 60:
        _ON_IT.clear()
    _ON_IT[item.name] = (idx.key if idx is not None else None, (round(g.floor, 4), g.terrain is not None, on))
    return _ON_IT[item.name][1]


def _way_key(scene, item, top) -> _Key:
    """What the machine's way over the ground hangs on: its drive, its feet and tracks, where it stands, what it goes over."""
    from . import drive as DR
    from . import track_ride
    t = maker_terrain.current(scene)
    rig = track_ride.rig_of_thing(scene, top)
    home = DR.home_world(scene, top)                             # (where it stands without the film: its own drive changes nothing)
    own, runs = np.eye(4), ()
    if rig is not None:
        own = np.linalg.inv(track_ride.place_now(scene, rig)) @ np.array(top.matrix_world, float)
        runs = [track_ride.track_item(scene, tr.get("key", "")) for se in track_ride.spec(rig)["sets"] for tr in se["tracks"]]
        runs = tuple((it.name, it.enabled, it.links, round(it.length, 4)) if it is not None else () for it in runs)
    return _Key((DR._made_from(item, 25.0), item.ride, tuple(item.front), id(t), t.version if t is not None else 0,
                 track_soil.key(scene), rig.made if rig is not None else "", runs, _on_the_ground(scene, item)), (home[:3], own[:3]))


def _key(scene, item, top) -> _Key:
    """Everything How deep's answer uses (task 0963: the deck's place on the machine and its shape too, not only its name)."""
    from . import floaters, shore
    way = _way_key(scene, item, top)
    deck, _own = deck_of(scene, top)
    s = scene.fresing
    size = np.linalg.norm(np.array(top.matrix_world, float)[:3, 0]) or 1.0
    sea = floaters._drawn(scene)
    return _Key((way.same, wading.key(scene), s.background, _sea(scene)[0], shore.place(scene), float(s.sea_depth),
                 repr((sea.rows, sea.depth, sea.current)), deck is not None),
                (way.near, *((_underside(top, deck) * size,) if deck is not None else ())))


def _way(scene, item, top) -> np.ndarray:
    """The machine's places along its way (every half metre or so)."""
    from . import drive as DR
    track = DR.track_of(scene, item)
    G, _notes = DR.places(item, track, DR.surface_of(scene, item))
    d = np.r_[0.0, np.cumsum(np.hypot(np.diff(track.x), np.diff(track.y)))]
    keep = np.unique(np.searchsorted(d, np.linspace(0.0, d[-1], max(int(d[-1] / 0.5), 1) + 1)).clip(0, len(d) - 1))
    G = np.asarray(G, float)[keep]
    # the standing frame -> the machine's own coordinates
    m = DR.measured(item)
    x, y, foot, h = DR.home_place(scene, item, top)
    c, s = np.cos(h), np.sin(h)
    S = np.array([[c, -s, 0, x], [s, c, 0, y], [0, 0, 1, foot], [0, 0, 0, 1.0]])
    del m
    return G @ np.linalg.inv(S) @ np.array(DR.home_world(scene, top), float)


def _kept_way(scene, item, top) -> np.ndarray:
    """``_way``, worked out again only when something it hangs on changed: a deck that moves asks for the water alone."""
    key = _way_key(scene, item, top)
    got = _WAYS.get(item.name)
    if got is None or got[0] != key:
        if len(_WAYS) > 60:
            _WAYS.clear()
        got = _WAYS[item.name] = (key, _way(scene, item, top))
    return got[1]


def _strand(scene, waves):
    """``f(x, y)`` = can the sea run up to there, over ground no higher than its wash? (A hollow behind a dune stays dry.)"""
    from ..core import water as W
    from . import maker_water
    t = maker_terrain.current(scene)
    sh = maker_water.shore(scene, t)
    if waves.atlas is not None:
        e = waves.atlas.tiles[-1]
        rise = float((e[..., 0] + e[..., 1]).max()) + A.SPLASH
    else:
        rise = waves.most()
    got = _STRAND.get(scene.name)
    if got is None or got[0] is not sh or got[1] != rise:
        got = _STRAND[scene.name] = (sh, rise, W.flood(sh.sea | ((t.h < sh.level + rise) & ~sh.dry_below), sh.sea))
    mask = got[2]

    def at(x, y):
        u, v = (np.asarray(x, float) - t.rect[0]) / t.step, (np.asarray(y, float) - t.rect[1]) / t.step
        out = np.zeros(u.shape, bool)
        for a in (np.floor, np.ceil):
            for b in (np.floor, np.ceil):
                out |= mask[np.clip(b(v), 0, mask.shape[0] - 1).astype(int), np.clip(a(u), 0, mask.shape[1] - 1).astype(int)]
        return out if t.outline is None else out & t.inside(x, y)
    return at


def _look(scene, item, top, minutes: float) -> A.Deep:
    from . import drive as DR
    level, t = _sea(scene)
    deck, _own = deck_of(scene, top)
    m = DR.measured(item)
    ref, (ahead, side) = np.array(m["ref"], float), (max(float(v), 0.02) for v in m["foot"])
    f, up = DR._level(item.front, m["up"])
    left = np.cross(up, f)
    size = np.linalg.norm(np.array(top.matrix_world, float)[:3, 0]) or 1.0
    feet = [ref + (a * f + b * left) / size for a, b in ((0, 0), (ahead, side), (ahead, -side), (-ahead, side), (-ahead, -side))]
    places = _kept_way(scene, item, top)
    waves = wading.waves(scene) if minutes else A.Waves(_calm(), level, None, False)
    return A.how_deep(places, _underside(top, deck) if deck is not None else None, wading.ground(scene), waves,
                      minutes=minutes, feet=feet, strand=_strand(scene, waves) if minutes else None)


def _calm():
    from ..core import sea
    return sea.Drawn(np.zeros((0, 6)))


def deep(scene, item) -> tuple:
    """(``core.wading.Deep``, are its waves looked at?) for a drive, or (None, False) without a sea on the ground. The waves
    come a moment later (``_tick``); in the background at once. ValueError / RuntimeError in words when it has no way."""
    from . import drive as DR
    top = DR.thing_of(scene, item)
    if top is None or _sea(scene)[0] is None:
        return None, False
    key = _key(scene, item, top)
    got = _DEEP.get(item.name)
    if got is not None and got[0] == key:
        return got[1], got[2]
    if bpy.app.background:
        got = _DEEP[item.name] = (key, _look(scene, item, top, MINUTES), True)
    else:
        got = _DEEP[item.name] = (key, _look(scene, item, top, 0.0), False)
        _ASKED[item.name] = (scene.name, key)
        if not bpy.app.timers.is_registered(_tick):
            bpy.app.timers.register(_tick, first_interval=0.4)
    return got[1], got[2]


def _tick():
    from . import drive as DR
    if not _ASKED:
        return None
    name, (sname, key) = next(iter(_ASKED.items()))
    del _ASKED[name]
    scene = bpy.data.scenes.get(sname)
    item = DR.get(scene, name) if scene is not None else None
    top = DR.thing_of(scene, item) if item is not None else None
    if top is not None:
        try:
            if _key(scene, item, top) == key:
                t0 = time.perf_counter()
                d = _look(scene, item, top, 0.25)                      # (how long a look takes on this PC)
                long_ = min(MINUTES, max(1.0, 0.25 * 1.0 / max(time.perf_counter() - t0, 1e-3)))
                _DEEP[name] = (key, _look(scene, item, top, long_) if long_ > 0.25 else d, True)
        except Exception as exc:  # noqa: BLE001 - a line in a panel never stops anything
            print("Fresing Render: how deep:", exc)
    from .ops_setup import redraw_all
    redraw_all()
    return 0.1 if _ASKED else None


def words(scene, item) -> str:
    """The line in the drive's panel ("" without a sea)."""
    d, waves = deep(scene, item)
    if d is None:
        return ""
    if not waves:
        d = A.Deep(d.water, d.room, None, 0.0, 0.0, d.way)
        text = A.deep_words(d)
        return text.split(" · no wave")[0]
    return A.deep_words(d)


AROUND = 4.0                                  # m of open water round the machine in the cut-away


def cut_open(scene, top) -> None:
    """The sea's cut-away (task 0081) put round this machine where it is now: its tracks and its tool show under water."""
    from . import surroundings as SU
    from . import world
    s = scene.fresing
    root = SU.root_object()
    if root is None or s.background != "SEA":
        raise ValueError("There is no sea to cut open")
    obs = parts_of(top)
    if not obs:
        raise ValueError("This machine shows no part")
    P = np.concatenate([_corners(a, b) @ M[:3, :3].T + M[:3, 3] for a, b, M in
                        zip(*_boxes(obs), (np.array(o.matrix_world, float) for o in obs))])
    lo, hi = P.min(0), P.max(0)
    mn, mx = root.get("fr_min"), root.get("fr_max")
    if mn is None or mx is None:
        mn, mx = SU._model_box(scene)
    live, s.live_update = s.live_update, False
    try:
        s.sea_cut_auto = False
        s.sea_cut_length, s.sea_cut_width = float(hi[0] - lo[0]) + 2 * AROUND, float(hi[1] - lo[1]) + 2 * AROUND
        s.sea_cut_start = float(mn[0]) - float(hi[0]) - AROUND
        s.sea_cut_side = 0.5 * float(lo[1] + hi[1]) - 0.5 * float(mn[1] + mx[1])
        s.sea_cutaway = True
    finally:
        s.live_update = live
    world.apply(scene, s)


# ---------------------------------------------------------------------------------------------------- wet and dry

def machines(scene) -> list:
    """The tops of what goes along a path in the built animation, or moves the water."""
    from . import drive as DR
    from . import moving_water as MW
    a = scene.fresing.animations.get(scene.fresing.anim_baked) if scene.fresing.anim_baked else None
    names = {b.drive for b in a.blocks if b.kind == "DRIVE"} if a is not None else set()
    out = [DR.thing_of(scene, it) for it in DR.items(scene) if it.name in names]
    out += [n for n in MW.nodes(scene) if n is not None]
    seen, tops = set(), []
    for o in out:
        if o is not None and o.name not in seen:
            seen.add(o.name)
            tops.append(o)
    return tops


def _movers(parts) -> dict:
    """{part: the nearest object at or above it that something moves (itself when nothing does)}."""
    from . import moving_water as MW
    memo: dict = {}

    def up(o):
        if o.name not in memo:
            above = build.above(o)
            memo[o.name] = o if MW._moves([o]) or above is None else up(above)
        return memo[o.name]
    return {o: up(o) for o in parts}


def _links(scene, parts, first: int, n: int) -> dict:
    """{part: (its track's carrier, (n, 4, 4) its place in the carrier's coordinates)} of the parts a track carries round. Their
    objects stay where the file has them, only what is drawn runs (``tracks``)."""
    from . import chain_make, track_chain, tracks
    names, out = {o.name: o for o in parts}, {}
    for it in tracks.items(scene) if any(o.get(tracks.TAG) for o in parts) else ():
        if chain_make.is_made(it) or not it.enabled or it.carrier is None or it.length <= 0 or tracks.loop_object(scene, it) is None:
            continue
        rows = [r for r in tracks._rows_of_data(it) if r["name"] in names]
        run = track_chain.travel(scene, it, np.arange(first, first + n)) if rows else None
        if run is None:
            continue
        A, X, Z = tracks.table_of(scene, it)
        for r in rows:
            f = np.mod(r["c0"] + run, it.length) / it.length * len(A)
            i, t = np.floor(f).astype(int) % len(A), (f - np.floor(f))[:, None]
            j = (i + 1) % len(A)
            F = np.repeat(np.eye(4)[None], n, 0)
            x, z = (Q[i] * (1 - t) + Q[j] * t for Q in (X, Z))
            x /= np.linalg.norm(x, axis=1, keepdims=True)
            y = np.cross(z, x)
            y /= np.linalg.norm(y, axis=1, keepdims=True)
            F[:, :3, 0], F[:, :3, 1], F[:, :3, 2], F[:, :3, 3] = x, y, np.cross(x, y), A[i] * (1 - t) + A[j] * t
            out[names[r["name"]]] = (it.carrier, F @ np.array(r["local"], float).reshape(4, 4))
    return out


def wet_places(scene, parts, first: int, n: int) -> tuple:
    """(frames looked at, the parts' places (k, p, 4, 4), their own boxes lo, hi, the water's height at them (k, p), seconds
    between two looks) along the film: what ``core.wading.wet_paths`` needs."""
    from . import flex, logic
    level, t = _sea(scene)
    waves, ground = wading.waves(scene), wading.ground(scene)
    fps = scene.render.fps / scene.render.fps_base
    every = max(1, int(round(LOOK_EVERY * fps)))
    ks = np.unique(np.r_[np.arange(0, n, every), n - 1])
    own = _movers(parts)
    movers = {m.name: m for m in own.values()}
    links = _links(scene, parts, first, n)
    got = flex.read_places(scene, list({**movers, **{c.name: c for c, _p in links.values()}}.values()), first, n)
    now = {k: np.linalg.inv(np.array(logic.world(m), float)) for k, m in movers.items()}
    P = np.stack([got[links[o][0].name][ks] @ links[o][1][ks] if o in links else
                  got[own[o].name][ks] @ (now[own[o].name] @ np.array(logic.world(o), float)) for o in parts], 1)
    lo, hi = _raw_boxes(parts)
    tops = P[:, :, :3, 3] + np.einsum("npij,pj->npi", P[:, :, :3, :3], 0.5 * (lo + hi))
    water = np.full(P.shape[:2], np.nan)
    size = np.linalg.norm(np.where(np.isfinite(P[:, :, 2, :3]), P[:, :, 2, :3], 0.0) * 0.5 * (hi - lo), axis=2)
    most = level + 3.0 * max(waves_height(waves), 0.1)
    for j, k in enumerate(ks):
        near = np.isfinite(tops[j, :, 0]) & (tops[j, :, 2] - 2.0 * size[j] < most)
        if not near.any():
            continue
        x, y = tops[j, near, 0], tops[j, near, 1]
        bed = np.asarray(ground(x, y), float)
        h = waves.at(x, y, wading.seconds(scene, first + int(k)), bed)[0]
        water[j, near] = np.where(level + h > bed, level + h, np.nan)
    # Where the same driven part visits a river and the sea, keep just one
    # local wet line. Include inland water in the keys of the ticked machine.
    from . import moving_water
    if moving_water.nodes(scene) and any(moving_water.ticked(scene, o) for o in movers.values()):
        from ..core import moving_water_plan
        waters = moving_water_plan.Waters(t, wading.water(scene))
        x, y = np.moveaxis(np.nan_to_num(tops[..., :2]), -1, 0)
        moved = np.any(np.abs(P-P[:1]) > 1e-5, axis=(0, 2, 3))
        for body in waters.bodies:
            if body.id != wading.SEA:
                wet, h, bed = waters._at(body, x, y)
                water = np.where(wet & (h > bed) & np.isfinite(tops[..., 2]) & moved, h, water)
    return first + ks, P, lo, hi, water, every / fps


def waves_height(waves) -> float:
    rows = np.asarray(waves.sea.rows, float) if len(waves.sea.rows) else np.zeros((1, 1))
    return 4.0 * float(np.sqrt(0.5 * (rows[:, 0] ** 2).sum()))


def _stands(scene, top, parts) -> list:
    """What carries it on the ground: the tracks' parts and whatever reaches down to the ground at the film's first picture
    (not now: a tool that is down, or a wheel turned a little further, would give other parts)."""
    from . import flex, logic, tracks
    first = int(scene.frame_start)
    read, key = _READ.setdefault(scene.name, {}), ("stands", top.name, first, len(parts))
    if key in read:
        return [o for o in parts if o.name in read[key]]
    names = {o.name for it in tracks.items(scene) for o in [*tracks.parts_of(scene, it), *tracks.wheel_parts(scene, it)]}
    lo, hi = _raw_boxes(parts)
    own = _movers(parts)
    movers = {m.name: m for m in own.values()}
    got = flex.read_places(scene, list(movers.values()), first, 1)
    now = {k: np.linalg.inv(np.array(logic.world(m), float)) for k, m in movers.items()}
    M = np.array([got[own[o].name][0] @ (now[own[o].name] @ np.array(logic.world(o), float)) for o in parts])
    low = np.einsum("nij,nj->ni", M[:, :3, :3], 0.5 * (lo + hi))[:, 2] + M[:, 2, 3] - \
        np.einsum("nij,nj->ni", np.abs(M[:, :3, :3]), 0.5 * (hi - lo))[:, 2]
    read[key] = {o.name for o, z in zip(parts, low) if o.name in names or z < np.nanmin(low) + 0.15}
    return [o for o in parts if o.name in read[key]]


def clear(scene) -> None:
    """The numbers off the parts, and their keys."""
    for o in scene.objects:
        if not (HIGH in o or SAND in o):
            continue
        ad = o.animation_data
        if ad is not None and ad.action is not None:
            from . import machining as M
            for fc in [c for c in M._fcurves(o) if c.data_path in [f'["{k}"]' for k in (HIGH, FILM, WAY)]]:
                _bag(o).fcurves.remove(fc)
        for k in (HIGH, FILM, WAY, SAND):
            if k in o:
                del o[k]


def wet_from_sea(ob, frame: float) -> bool:
    """Is the part wet from the sea at ``frame``? (Read from its keys, so a render and a jump get what playing gets.) A river's
    band (``moving_water._write_wet``) is not drawn over it then: a part shows one wet look."""
    if FILM not in ob:
        return False
    from . import machining as M
    if ob.animation_data is not None and ob.animation_data.action is not None:
        for fc in M._fcurves(ob):
            if fc.data_path == f'["{FILM}"]':
                return fc.evaluate(frame) > 0.02
    return float(ob[FILM]) > 0.02


def _bag(ob):
    """The channel bag of a part's keys, made when it has none (one that parts share – Show and Hide – becomes its own)."""
    from . import animation
    ad = ob.animation_data
    if ad is not None and ad.action is not None and ad.action.get(animation.TAG) and ad.action.users > 1:
        slot = ad.action_slot.identifier if ad.action_slot is not None else ""
        ad.action = ad.action.copy()
        ad.action_slot = next((q for q in ad.action.slots if q.identifier == slot), None)
    return animation._channelbag(ob, "OBJECT")


def _sand(scene) -> None:
    """The sand on what stands on the ground, as the setting has it now."""
    much = float(settings(scene).sand)
    for o in [o for o in scene.objects if SAND in o] if much <= 0 else ():
        del o[SAND]
    wired = set()
    for top in machines(scene) if much > 0 else ():
        parts = parts_of(top)
        for o in _stands(scene, top, parts) if parts else ():
            o[SAND] = much
            o.update_tag(refresh={"OBJECT"})
            wading_look.remember_rest(o.data)
            wired |= {m for m in (sl.material for sl in o.material_slots) if m is not None}
    for m in wired:
        wading_look.wet_wire(m)


def bake(scene, again: bool = False) -> list:
    """For Build (``animation._bake``), and for a setting changed on a built film: the parts that got wet get their numbers,
    the tracks their sand. ``again``: a setting changed – the film is the one read before. -> words."""
    from . import moving_water
    if scene.name in moving_water._RT:
        moving_water.Out.clear(moving_water.runtime(scene))
        moving_water.soon(scene)
    clear(scene)
    if not again:
        _READ.pop(scene.name, None)
    s = settings(scene)
    if not scene.fresing.anim_baked or _sea(scene)[0] is None or not (s.wet or s.sand > 0):
        return []
    first, n = int(scene.frame_start), int(scene.frame_end - scene.frame_start + 1)
    from ..core import thin_keys
    from . import animation, tracks
    wading.waves(scene)                                  # (the sea's own numbers are there from here on: ``_sea_stamp``)
    wired = set()
    for top in machines(scene):
        parts = parts_of(top)
        if not parts:
            continue
        if s.wet:
            read = _READ.setdefault(scene.name, {})
            key = (top.name, first, n, len(parts), _sea_stamp(scene))
            if key not in read:
                read[key] = wet_places(scene, parts, first, n)
            frames, P, lo, hi, water, dt = read[key]
            high, way, film = A.wet_paths(P, lo, hi, water, dt, s.dries * 20.0 / A.FILM)       # (dry = 5 % left = three times its pace)
            for j, o in enumerate(parts):
                if film[:, j].max() <= 0.0:
                    continue
                o[HIGH], o[FILM], o[WAY] = float(high[0, j]), float(film[0, j]), [float(v) for v in way[0, j]]
                if o.get(tracks.TAG):
                    wading_look.remember_rest(o.data)          # (its links run round: the mark is asked where they were made)
                bag, lean = _bag(o), 0.01 / max(float(np.abs(np.r_[lo[j], hi[j]]).max()), 0.05)
                for path, i, v, tol in ((HIGH, 0, high[:, j], 0.01), (FILM, 0, film[:, j], 0.02),
                                        *((WAY, i, way[:, j, i], lean) for i in range(3))):
                    if path == WAY and np.ptp(v) < 1e-6:
                        continue                                 # (it stays as it is: no keys)
                    keep = thin_keys.thin(frames, v, tol)
                    animation._write(bag, f'["{path}"]', i, [(float(frames[i]), float(v[i]), "LINEAR", "AUTO") for i in keep])
                wired |= {m for m in (sl.material for sl in o.material_slots) if m is not None}
    for m in wired:
        wading_look.wet_wire(m)
    _sand(scene)
    scene[SEA_WAS] = _sea_stamp(scene)
    return []


def _sea_stamp(scene) -> str:
    """The sea the wet parts were worked out with: its waves and its level, not its pictures."""
    from . import shore
    sea = shore.SEA.get(scene.name) or {}
    text = json.dumps([[round(float(v), 5) for v in row] for row in sea.get("rows") or ()] + [round(float(_sea(scene)[0] or 0.0), 3)])
    return hashlib.sha1(text.encode()).hexdigest()[:12]


def other_sea(scene) -> bool:
    """Was the sea changed after Build? (What is wet is still the old sea's: the panel says so.)"""
    from . import shore
    return bool(scene.fresing.anim_baked and settings(scene).wet and scene.get(SEA_WAS) and _sea(scene)[0] is not None
                and (shore.SEA.get(scene.name) or {}).get("rows") and scene[SEA_WAS] != _sea_stamp(scene))


def after_clear(scene) -> None:
    clear(scene)
    _READ.pop(scene.name, None)
    if SEA_WAS in scene:
        del scene[SEA_WAS]
    if not any(HIGH in o or SAND in o for sc in bpy.data.scenes if sc != scene for o in sc.objects):
        wading_look.wet_unwire_all()                     # (another scene's film may still show wet parts)


def forget() -> None:
    for kept in (_WAYS, _ON_IT, _STRAND):
        kept.clear()
    _READ.clear()
    _DEEP.clear()
    _ASKED.clear()
