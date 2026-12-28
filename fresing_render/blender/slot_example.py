"""The example of a deep, narrow slot (task 0920): the invented machine of test_slot.step (tools/make_test_slot.py) drives from the
dry beach through the water line, its boom goes down to 4 m, on to 10 m, back to 2 m and up, and three cables go into the slot behind
it. Set up as a user would. Shared by the test tour, the PC check, the tests, the guide's pictures and the clip."""

from __future__ import annotations

import math

import bpy
import numpy as np

from . import build

MODEL = "test_slot.step"
ANIMATION = "A deep slot from the beach into the sea"
HEAD, LONG, SLIDE = (-5.9, 3.4), 9.6, 3.8                        # as in the model's maker (m): the boom's head, how long, how far it slides out
MOUTH = (-2.8, -0.595)                                           # the shoe's floor at its end, from the nose's axis
LANES, THICK = (0.17, 0.0, -0.17), (0.10, 0.12, 0.10)
FRONT, REAR, SEAT = (5.8, 6.6), (-6.7, 6.45), 1.9
WIDTH = 0.65                                                     # m the slot is wide: the chain and the shoe's plates beside it
PIVOT = 9.8                                                      # m the boom's slot lies behind the machine's middle
SPEED = 1.0                                                      # m/s
WAY = 60.0
SEEN = 2.0                                                       # m the slot stays open behind the shoe, so its cables are seen
# (at this share of the film, for this share, how deep, how far the boom is out)
DEPTHS = ((0.02, 0.13, 4.0, 0.0), (0.17, 0.26, 10.2, 3.8), (0.50, 0.36, 2.0, 0.0), (0.90, 0.09, None, 0.0))
COAST = {"along": 140.0, "sea": 90.0, "bars": 0, "slope": 14.0}
CHAIN = "Digging chain"


def named(scene, name: str, y: float | None = None):
    """A part by its name in the file; ``y``: the one nearest to it across the machine, as drawn."""
    got = [o for o in scene.objects if o.get(build.PROP_NAME) == name]
    if not got:
        raise RuntimeError(f"The model has no part '{name}'.")
    if y is None:
        return got[0]
    m = build.model_roots(scene)[0].matrix_world.inverted()
    return min(got, key=lambda o: abs((m @ o.matrix_world.translation).y - y))


def add_boom(scene) -> object:
    """The boom's three joints and its digging chain (4 Motion > Tracks and belts). The chain."""
    from mathutils import Vector

    from ..core import chain_make as C
    from . import chain_make, joints
    m = build.model_roots(scene)[0].matrix_world

    def at(x, z):
        return m @ Vector((x, 0.0, z))

    def way(*d):
        return (m.to_3x3() @ Vector(d)).normalized()
    joints.create(scene, "ROTATE", [named(scene, "BOOM.ASM")], at(*HEAD), way(0, -1, 0), name="Boom")
    joints.create(scene, "SLIDE", [named(scene, "TIP.ASM")], at(*HEAD), way(-1, 0, 0), name="Boom length")
    joints.create(scene, "ROTATE", [named(scene, "SHOE.ASM")], at(HEAD[0] - LONG, HEAD[1]), way(0, 1, 0), name="Shoe")
    j = joints.find(scene, "Boom length")
    j.slide_min, j.slide_max, j.use_limits = 0.0, SLIDE, True
    bpy.context.view_layer.update()
    chain_make.make(scene, C.CHAIN, [named(scene, "HEAD WHEEL"), named(scene, "NOSE WHEEL")], name=CHAIN, settings={"width": 0.56})
    from . import tracks
    tracks.find(scene, CHAIN).reverse = True                      # the side that digs carries the soil up; the teeth lean with it
    return tracks.find(scene, CHAIN)


def reach(item) -> float:
    """Metres from the nose wheel's axis to its lowest tooth tip."""
    from . import chain_make
    m, st = chain_make.solved(item)
    v, _t = chain_make.C.hull(m, st, 0.0, True)
    a, b = (np.array(c[:2], float) for c in chain_make.item_centres(item))
    d = (b - a) / np.linalg.norm(b - a)
    return float((v[:, :2] @ d).max() - b @ d)


def tilt(deep: float, out: float, tip: float) -> float:
    """The boom's angle (rad) for a slot that deep below the level the machine stands on."""
    return math.asin((deep + HEAD[1] - tip) / (LONG + out))


def add_cables(scene, behind: float = 6.0) -> list:
    """Three cables from the ground before it, over the wheels, into the shoe."""
    from mathutils import Vector

    from . import paths, paths_ground
    root = build.model_roots(scene)[0]

    def at(x, y, z):
        return tuple(root.matrix_world @ Vector((x, y, z)))
    nose = HEAD[0] - LONG
    out = []
    for k, (y, thick) in enumerate(zip(LANES, THICK)):
        wheels = sorted((o for o in scene.objects if o.get(build.PROP_NAME) == "CABLE WHEEL"),
                        key=lambda o: abs((root.matrix_world.inverted() @ o.matrix_world.translation).y - y))[:2]
        wheels.sort(key=lambda o: -(root.matrix_world.inverted() @ o.matrix_world.translation).x)
        pick = [(o, at(x, y, z + SEAT)) for o, (x, z) in zip(wheels, (FRONT, REAR))]
        if not k:
            item, _n = paths_ground.add(scene, pick, named(scene, "CABLE SHOE"), at(nose + MOUTH[0] + 1.99, 0.265, HEAD[1] + MOUTH[1] + 1.9),
                                        at(nose + MOUTH[0] - 0.1, 0.265, HEAD[1] + MOUTH[1] + 0.1), thick, "LAND", "Cable 1")
        else:
            item, _n = paths_ground.add_next(scene, paths_ground.lays(scene)[-1], pick, thick, "LAND", f"Cable {k + 1}")
        out.append(paths.index_of(scene, item))
    paths_ground.lays(scene)[-1].behind = behind
    return [paths._cable(scene, i) for i in out]


def tick(scene, item, tracks_too: bool = True) -> object:
    """What moves the ground: the tracks press, the chain digs a slot that stays open over the shoe. The chain's row."""
    from . import ops_soil, soil
    if tracks_too:
        ops_soil.tick(scene, [o for o in scene.objects if o.get(build.PROP_NAME) == "TRACK SET.ASM"], press=True)
    ops_soil.tick_chain(scene, item)
    row = soil.row_of(scene, item.run)
    row.slot_width = WIDTH
    row.slot_hold = soil.hold_for(scene, row, named(scene, "CABLE SHOE")) + SEEN
    return row


def boom_at(t, seconds: float, tip: float, depths=DEPTHS) -> tuple:
    """The boom's angle and how far it is out at the moments t (s), as the steps make them."""
    from .animation import ease
    angle, out, now = np.zeros(len(t)), np.zeros(len(t)), (0.0, 0.0)
    for start, long_, deep, far in depths:
        to = 0.0 if deep is None else tilt(deep, far, tip), far
        p = np.array([ease("SMOOTH", float(v)) for v in np.clip((np.asarray(t) - start * seconds) / (long_ * seconds), 0.0, 1.0)])
        for a, k in ((angle, 0), (out, 1)):
            a[:] = np.where(p > 0.0, now[k] + (to[k] - now[k]) * p, a)
        now = to
    return angle, out


def shoe_at(places, angle, out, tip: float) -> np.ndarray:
    """How far the shoe turns back against the boom (rad) so that its floor follows the bottom the nose has cut before it.
    ``places``: the machine's (F, 4, 4), x ahead, z up, its middle on the ground."""
    F = len(angle)
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(places[:, :2, 3], axis=0), axis=1))]
    pitch = np.arcsin(np.clip(places[:, 2, 0], -1.0, 1.0))

    def world(x, z):                                          # (along the way, up) of a point of the machine
        return s + x * np.cos(pitch) - z * np.sin(pitch), places[:, 2, 3] + x * np.sin(pitch) + z * np.cos(pitch)
    nx, nz = world(HEAD[0] - (LONG + out) * np.cos(angle), HEAD[1] - (LONG + out) * np.sin(angle))
    q = np.arange(nx.min() - 6.0, nx.max() + 0.05, 0.05)
    low = np.full(len(q), np.inf)                             # the lowest any tooth has been there
    d = q[None] - nx[:, None]
    low = np.where(np.abs(d) < tip, nz[:, None] - np.sqrt(np.maximum(tip * tip - d * d, 0.0)), np.inf)
    low = np.minimum.accumulate(low, axis=0)
    turns = np.radians(np.arange(-55.0, 55.01, 0.1))
    x, z = MOUTH[0] - 0.1, MOUTH[1]
    c, n = np.cos(turns), np.sin(turns)
    got = np.zeros(F)
    for f in range(F):
        mx, mz = nx[f] + x * c + z * n, nz[f] - x * n + z * c      # (+ = the foot goes up: x lies behind the nose)
        b = np.interp(mx, q, np.where(np.isfinite(low[f]), low[f], 1e3))
        over = mz - b
        k = np.flatnonzero(over >= 0.008)
        got[f] = turns[k[np.argmin(over[k])]] if len(k) and over[k].min() < 1.0 else 0.0
    return got + pitch                                        # (against the machine, which leans with the beach)


def _few(t, v, tol: float) -> list:
    """The corners of a line of straight pieces that stays within ``tol`` of v(t)."""
    keep, todo = {0, len(t) - 1}, [(0, len(t) - 1)]
    while todo:
        a, b = todo.pop()
        off = np.abs(v[a:b + 1] - np.interp(t[a:b + 1], (t[a], t[b]), (v[a], v[b])))
        k = a + int(np.argmax(off))
        if off[k - a] > tol:
            keep.add(k)
            todo += [(a, k), (k, b)]
    return sorted(keep)


def add_animation(scene, item, seconds: float, tip: float, depths=DEPTHS):
    """The steps of boom, boom length and shoe on the picked animation. The shoe turns back as the boom goes down and follows the
    bottom that was cut before it."""
    from . import drive
    a = scene.fresing.animations[scene.fresing.animations_index]
    a.name, a.tail, a.fps = ANIMATION, 0.0, "25"

    def step(joint, start, long_, to, easing):
        b = a.blocks.add()
        b.kind, b.joint, b.start_rule, b.start, b.duration = "JOINT", joint, "AT", start, long_
        b.easing, b.use_from = easing, True
        if joint == "Boom length":
            b.to_dist = to
        else:
            b.to_angle = to
    for start, long_, deep, out in depths:
        step("Boom", start * seconds, long_ * seconds, 0.0 if deep is None else tilt(deep, out, tip), "SMOOTH")
        step("Boom length", start * seconds, long_ * seconds, out, "SMOOTH")
    track = drive.track_of(scene, item, 25.0)
    G, _n = drive.places(item, track, drive.surface_of(scene, item))
    t = np.arange(len(G)) / 25.0
    angle, out = boom_at(t, seconds, tip, depths)
    turn = angle + shoe_at(G, angle, out, tip)
    at = _few(t, turn, math.radians(0.3))
    for p, q in zip(at, at[1:]):
        if abs(turn[q] - turn[p]) > 1e-4:
            step("Shoe", float(t[p]), float(t[q] - t[p]), float(turn[q]), "LINEAR")
    return a


def way(x: float, start: float, long_: float) -> tuple:
    """From the dunes' side slanting to the sea, one bend (radius 60 m at its middle), then straight into it: (the machine's points, how far its front
    looks to the left of the way it goes (rad) at each). The boom hangs ``PIVOT`` m behind the machine's middle and has to stay in its
    slot, so it is the boom that runs along the bend, as the driver of a real one steers it."""
    lean, bend, step = math.radians(18.0), 34.0, 0.1
    s = np.arange(0.0, long_ + 0.5 * step, step)
    u = np.clip((s - 0.3 * long_) / bend, 0.0, 1.0)
    a = lean * (1.0 - u ** 3 * (u * (6.0 * u - 15.0) + 10.0))                     # off the straight way to the sea
    t = np.stack([np.sin(a), np.cos(a)], 1)
    boom = np.r_[np.zeros((1, 2)), np.cumsum(0.5 * (t[1:] + t[:-1]) * step, axis=0)]
    p = boom + PIVOT * t
    go = np.gradient(p, axis=0)
    off = (np.arctan2(t[:, 1], t[:, 0]) - np.arctan2(go[:, 1], go[:, 0]) + math.pi) % (2 * math.pi) - math.pi
    k = np.arange(0, len(s), int(round(2.0 / step)))
    q = p[k] - p[0]
    return [(x + u - q[-1][0], start + v) for u, v in q], off[k]


def set_up(scene, seconds: float = 60.0, cables: bool = True, water: bool = True, before: float = 0.62, long_: float = WAY,
           depths=DEPTHS, sea: bool = True) -> dict:
    """Beach, sea, machine, chain, ticks, its drive (``before``: the share of its way on the dry side), cables and steps. Nothing
    is built. -> {"animation", "drive", "rig", "machine", "chain", "row", "cables", "tip", "goes" (x, y)}."""
    from mathutils import Matrix

    from ..core import coast as C
    from . import drive, ground_drag, maker_coast, moving_water, ops_track_ride, ops_tracks, place, surroundings, track_ride as TR
    root = build.model_roots(scene)[0]
    s = scene.fresing
    s.env_detail = "DETAILED"
    ops_track_ride.add_test_tracks(scene, root)
    item = add_boom(scene)
    tip = reach(item)
    maker_coast.make(scene, C.Coast(**COAST))
    if not sea:
        s.background = "SKY"
    elif water:
        s.sea.type = "NORTH_SEA"
        s.sea.beaufort = 3.0
        s.sea.swell_hs = 0.0
    c = maker_coast.current(scene)
    x, y = c.place("WATER_LINE")
    pts, off = way(x, y - before * long_, long_)
    lean = math.atan2(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
    place.move(scene, [root], Matrix.Rotation(0.5 * math.pi - lean, 4, "Z"))
    ground_drag.drag_to(scene, [root], *pts[0], ground_drag.G.UPRIGHT)
    bpy.context.view_layer.update()
    rig = TR.pick_frame(scene, [named(scene, "HIGH DECK")])
    rig.name = "Slot digger"
    rig = TR.set_up(scene, rig)
    s.soil.kind = "WET"
    row = tick(scene, item)
    its = add_cables(scene) if cables else []
    d = drive.add(scene, rig.top, pts)
    r = drive.read(d)
    r.preset = "Excavator"
    r.pieces[0].heading_keys = np.stack([np.arange(len(off), dtype=float), off], 1)
    drive.write(scene, d, r)
    d.speed = long_ / seconds
    a, b = drive.add_step(scene, d)
    add_animation(scene, d, float(b.duration), tip, depths)       # (it slows down in the bend: the drive says how long it takes)
    _a, run = ops_tracks.add_motor_step(scene, item)              # the chain runs the whole film, at the speed the app gives it (1.5 m/s)
    run.start, run.duration = 0.0, float(b.duration)
    if sea and water:
        moving_water.add(scene, [rig.top])
    if sea:
        surroundings.waterline(scene)
    return {"animation": a, "drive": d, "rig": rig, "machine": rig.top, "chain": item, "row": row, "cables": [i.name for i in its], "tip": tip,
            "goes": (pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1])}


# a short film for the test tour, the PC check and the tests: it stands in the slot at 4 m when it ends
SHORT = {"seconds": 16.0, "long_": 16.0, "before": -0.35, "depths": ((0.02, 0.50, 4.0, 0.0),)}
# the same on the dry beach without the sea: the slot's walls and bottom are seen (a sea lies under the whole beach and shows its surf in a slot)
DRY = {**SHORT, "before": 1.1, "sea": False}


def result(scene, frame: int | None = None, ready: bool = True) -> dict:
    """What the film gives at a picture (its last one): ``deep`` = the slot under the ground beside it (m), ``chain`` = how deep the
    chain stands in the ground now, ``mouth`` = the shoe's floor over the slot's bottom (m), ``lies`` = the cables' undersides over the
    bottom (m; every 10 cm behind the shoe, all cables), ``at`` = how deep the slot is there, ``cover`` = the soil on them (m; below 0:
    they lie open), ``wide`` = the slot's width half way down where the chain stands (m), ``shut`` = how much of the slot fell shut."""
    from . import paths_ground, soil
    frame = scene.frame_end if frame is None else frame
    scene.frame_set(frame)
    if ready:
        soil.sync_for_render(scene)
        scene.frame_set(frame)
    r = soil.run_of(scene)
    h, height = r.shift(), r.look.t.height
    nose = named(scene, "NOSE WHEEL")
    n = np.array(nose.matrix_world @ (sum((_vector(c) for c in nose.bound_box), _vector((0.0, 0.0, 0.0))) / 8.0))
    ahead = np.array(named(scene, "HIGH DECK").matrix_world.to_3x3().col[0])[:2]
    ahead /= np.linalg.norm(ahead)
    out = {"lies": [], "at": [], "cover": []}

    def under(p):
        return r.sim.f.profile(p[:, 0] + h, p[:, 1] + h)
    tip = reach(next(i for i in scene.fresing.tracks if i.run is not None and i.name == CHAIN))
    out["chain"] = float(height(*n[:2])) - (float(n[2]) - tip)
    lays = paths_ground.lays(scene)
    if lays:
        foot = np.array(lays[0].guide.matrix_world @ _vector(lays[0].mouth))
        q = under(foot[None])
        out["mouth"] = float(foot[2] - q.bottom[0])
        for it in scene.fresing.cables:
            P, s = paths_ground.shape_now(scene, it)
            at = np.arange(s[0], s[-1], 0.1)
            p = np.stack([np.interp(at, s, P[:, k]) for k in range(3)], 1)
            p = p[(p[:, :2] - foot[:2]) @ ahead < -0.5]
            q = under(p)
            on = q.slot
            out["lies"] += list(p[on, 2] - 0.5 * it.diameter - q.bottom[on])
            out["at"] += list(np.asarray(height(p[on, 0], p[on, 1]), float) - q.bottom[on])
            out["cover"] += list(q.top[on] - p[on, 2] - 0.5 * it.diameter)
    for k in ("lies", "at", "cover"):
        out[k] = np.array(out[k])
    back = np.arange(-1.0, 60.0, 0.1)
    line = n[None, :2] - ahead[None] * back[:, None]
    q = under(line)
    got = np.asarray(height(line[:, 0], line[:, 1]), float) - q.bottom
    out["deep"] = float(np.nanmax(got)) if np.isfinite(got).any() else 0.0
    out["shut"] = float(np.mean(~q.open[q.slot])) if q.slot.any() else 0.0
    left = np.array([-ahead[1], ahead[0]])
    p = n[None, :2] - ahead[None] * 0.2 + left[None] * np.arange(-2.0, 2.0, 0.02)[:, None]
    q, cell = under(p), r.sim.f.cell
    at = ((np.floor((p + h) / cell) + 0.5) * cell - h - n[None, :2]) @ left                # (the cells' middles, across the slot)
    far = [np.median((at + k * q.wall)[(np.sign(at) == k) & np.isfinite(q.wall)]) for k in (-1, 1)] if np.isfinite(q.wall).any() else (0, 0)
    out["wide"] = float(far[1] - far[0])
    return out


def _vector(v):
    from mathutils import Vector
    return Vector(v)


def camera(scene, got: dict, cam, frame: int | None = None, back: float = 8.5, side: float = 3.4, up: float = 6.5,
           before_build: bool = False) -> None:
    """From behind and above, into the slot, at the film's last picture. ``before_build``: the machine still stands at its start."""
    from mathutils import Matrix, Vector
    keep = scene.frame_current
    scene.frame_set(scene.frame_end if frame is None else frame)
    nose = named(scene, "NOSE WHEEL")
    m = nose.matrix_world @ (sum((Vector(c) for c in nose.bound_box), Vector()) / 8.0)
    if before_build:
        m += Vector((*got["goes"], 0.0))
    d = named(scene, "HIGH DECK").matrix_world.to_3x3().col[0].copy()
    d.z = 0.0
    d.normalize()
    z = named(scene, "HIGH DECK").matrix_world.translation.z
    if before_build:
        from . import maker_terrain
        t, p = maker_terrain.current(scene), named(scene, "HIGH DECK").matrix_world.translation
        z += float(t.height(p.x + got["goes"][0], p.y + got["goes"][1])) - float(t.height(p.x, p.y))
    look = Vector((m.x, m.y, z)) + d * 0.5
    eye = look - d * back + Vector((-d.y, d.x, 0.0)) * side + Vector((0.0, 0.0, up))
    cam.matrix_world = Matrix.LocRotScale(eye, (look - eye).to_track_quat("-Z", "Y"), None)
    scene.frame_set(keep)
