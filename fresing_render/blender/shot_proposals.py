"""Task 0784: "Propose three shots" – three cameras made by the app's shot rules (``core/shot_rules.py``), no AI.

- The three go into the camera list of 5 Scene & Render > Camera ("Shot 1 – three-quarter" …). They are framed on the
  WHOLE motion (``motion_points``): a built animation's frames, else the lead motions from 0 to 100 %, else the
  machine as it stands (study 0596's fault: framed at rest, the boom was cut off at the end pose).
- Each says what it is for (task 0852e, ``Shot.purpose``): the whole machine; how far it goes, seen across its longest
  travel; close, what moves – judged with the machine OPEN: at the moments of the film where that thing moves, the
  place, moment and side from which most of it is seen (``_closest``). "Use these in the film" (``to_film``) makes them
  Camera steps that cut at those moments.
- What a camera was proposed as lives in this session's memory only (``MADE``), never in the project: a proposal is a
  plain camera. One the user moved, renamed, gave another lens or uses somewhere (a saved scene, an animation step, the
  render queue) is the user's own: "Three others" leaves it alone.
- The taste (More / Less like this) is the user's: ``<config>/fresing_taste.json``. A background run keeps it in memory
  unless ``FRESING_TASTE_FILE`` names a file.
- Light and background are never changed by a proposal: they are a row the user can take (``fresing.shot_light``).
"""

from __future__ import annotations

import json
import math
import os
import re
import time
from contextlib import contextmanager
from dataclasses import dataclass

import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty
from mathutils import Vector

from ..core import fasteners, ral
from ..core import shot_rules as rules
from ..core.words import plural
from . import build, cameras

STORE = "fresing_taste.json"
STORE_ENV = "FRESING_TASTE_FILE"
MOTION_SECONDS = 10.0            # reading the whole motion of a heavy project (milling, liquid) stops after this
LOOKED_AT_SPOTS = 6              # places for the close-up that are tried with rays
BLOCKED = 0.5                    # a close-up spot needs at least this share of free sight
SIGHT_SECONDS = 6.0              # looking for the best close view of what moves stops after this
FILM_MOMENTS = 24                # places in a film's steps that are looked at

MADE: dict = {}                  # camera name -> [(place, lens, Shot, Model)]: this session's proposals
PURPOSE: dict = {}               # camera's session number -> its kind: also after the user renamed or moved it
ROUNDS: dict = {}                # project seed -> (the next round, the first shots shown so far)
_TASTE: list = [None]


# ------------------------------------------------------------------------------------------------ the taste file
def taste_path() -> str:
    """The user's taste file, '' in a background run (tests, the queue, the PC check never change the user's)."""
    if os.environ.get(STORE_ENV):
        return os.environ[STORE_ENV]
    return "" if bpy.app.background else os.path.join(bpy.utils.user_resource("CONFIG"), STORE)


def taste() -> rules.Taste:
    if _TASTE[0] is None:
        data = None
        path = taste_path()
        if path:
            try:
                with open(path, encoding="utf-8") as fh:
                    data = json.load(fh)
            except (OSError, ValueError, RecursionError):
                data = None                       # none yet, or a broken file: neutral
        _TASTE[0] = rules.Taste.from_data(data)
    return _TASTE[0]


def _keep_taste(t: rules.Taste) -> None:
    _TASTE[0] = t
    path = taste_path()
    if not path:
        return
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(t.to_data(), fh, indent=1)
        os.replace(path + ".tmp", path)
    except OSError as exc:
        print("Fresing Render: could not save the taste of the shots:", exc)


def forget() -> None:
    """This session's memory of proposals (tests, the PC check, the tour: the same start every time)."""
    MADE.clear()
    PURPOSE.clear()
    ROUNDS.clear()
    _TASTE[0] = None


# ------------------------------------------------------------------------------------------------ reading the project
def _corners(parts) -> np.ndarray:
    """World corners (n, 8, 3) of the parts' boxes."""
    if not parts:
        return np.zeros((0, 8, 3))
    bb = np.array([[c[:] for c in ob.bound_box] for ob in parts])
    mw = np.array([ob.matrix_world for ob in parts])
    return np.einsum("nij,nkj->nki", mw[:, :3, :3], bb) + mw[:, None, :3, 3]


def _meshes(scene) -> list:
    return [ob for ob in cameras.machine_parts(scene) if ob.type == "MESH" and ob.data is not None]


def _coarse_first(lo: int, hi: int, n: int = 13) -> list:
    """Moments from ``lo`` to ``hi``, the ends first, then ever finer: stopped early they still span the motion."""
    out = [hi, lo]
    step = 2
    while len(out) < n and step <= 64:
        out += [lo + round((hi - lo) * k / step) for k in range(1, step, 2)]
        step *= 2
    return list(dict.fromkeys(out))[:n]


@dataclass
class Moment:
    """One pose of the machine that is looked at: a frame of the built animation, or values of its joints."""
    frame: int | None = None
    values: dict | None = None
    by: frozenset = frozenset()          # the joints that arrive or leave here (steps of the film, a lead motion)


@contextmanager
def _posing(scene):
    """``pose(moment)`` puts the machine there; however the block ends, it stands as before."""
    from . import joints, lead_motions
    now, sub = scene.frame_current, scene.frame_subframe
    before = lead_motions.current(scene)
    did = {"frame": False, "values": False}

    def values(vals, limits=True) -> None:
        for name, v in vals.items():
            j = joints.find(scene, name)
            if j is not None and not j.follows:
                joints.set_value(j, v, use_limits=limits)
        bpy.context.view_layer.update()
        lead_motions.follow(scene)               # mechanisms, hoses and cables come along
        bpy.context.view_layer.update()

    def pose(m: Moment) -> None:
        if m.frame is not None:
            did["frame"] = True
            scene.frame_set(m.frame)
        elif m.values is not None:
            did["values"] = True
            values({**before, **m.values})

    try:
        yield pose
    finally:
        if did["frame"]:
            scene.frame_set(now, subframe=sub)
        if did["values"]:
            values(before, limits=False)


def _tops(scene, names) -> frozenset:
    """The joints that lead ``names`` (a follower moves when its leader does)."""
    from . import joints
    out = set()
    for n in names:
        j = joints.find(scene, n)
        out.update([t.name for t in joints.tops(scene, j)] or [n] if j is not None else [n])
    return frozenset(out)


def _step_joints(scene, b) -> frozenset:
    """The joints a step of the film moves."""
    from . import gcode, lead_motions
    if b.kind == "GCODE":
        return _tops(scene, [n for n in gcode.axis_joint_names(gcode.settings(scene)) if n])
    return _tops(scene, lead_motions._moves(scene, b))


def _film_steps(anim) -> list:
    """The steps that move the machine, in time order."""
    from . import animation
    kinds = set(animation.MOTION_KINDS) | {"LEAD", "MOTOR"}
    return sorted((b for b in anim.blocks if b.enabled and b.kind in kinds), key=lambda b: b.start)


def _moments(scene) -> tuple:
    """(the moments to look at besides now, what was read: "animation" | "motions" | "")."""
    from . import animation, lead_motions
    s = scene.fresing
    if animation.has_keys(scene):
        out = [Moment(frame=f) for f in _coarse_first(scene.frame_start, scene.frame_end)]
        anim = s.animations.get(s.anim_baked)
        for b in (_film_steps(anim) if anim is not None else ())[:FILM_MOMENTS // 2]:
            by = _step_joints(scene, b)
            for t in (b.start, animation.block_end(b)):
                f = animation.frame_of(anim, t)
                if by and scene.frame_start <= f <= scene.frame_end:
                    out.append(Moment(frame=f, by=by))
        return out, "animation"
    lib = lead_motions.lib_of(scene)
    lms = [lm for lm in s.lead_motions if lead_motions.usable(scene, lm, lib)]
    out = []
    anim = lead_motions._active_anim(scene)
    steps = [b for b in _film_steps(anim) if _step_joints(scene, b)] if anim is not None else []
    steps = steps[:FILM_MOMENTS - 1]
    by = [_step_joints(scene, b) for b in steps]
    for k in range(len(steps) + 1 if steps else 0):      # a film not built yet: between its steps
        after = steps[k] if k < len(steps) else None
        vals = lead_motions.places_before(scene, anim, after)[0]
        out.append(Moment(values=vals, by=(by[k - 1] if k else frozenset()) | (by[k] if after else frozenset())))
    ends = [(lm, _tops(scene, lead_motions.leaf_joints(scene, lm, lib))) for lm in lms]
    if len(lms) > 1:                                     # everything open (of two on one joint the first one)
        full: dict = {}
        for lm in lms:
            full = {**lead_motions.values_at(lm, 100.0, lib), **full}
        out.append(Moment(values=full, by=frozenset().union(*(b for _lm, b in ends))))
    out += [Moment(values=lead_motions.values_at(lm, pct, lib), by=b) for pct in (100.0, 50.0, 25.0, 75.0)
            for lm, b in ends]
    return out, "motions" if out else ""


def motion_points(scene) -> tuple:
    """(world corners of the machine over its whole motion, what was read: "animation" | "motions" | "")."""
    motion = Motion(scene)
    return motion.points, motion.read


class Motion:
    """The machine over its whole motion, read once: the points a camera has to hold and what moves how far."""

    def __init__(self, scene):
        self.scene = scene
        self.parts = _meshes(scene)
        self.boxes = _corners(self.parts)
        n = len(self.parts)
        self.travel = np.zeros(n)                        # how far each part gets from where it is now (m)
        self.way = np.zeros((n, 3))                      # … and where to
        at = {ob.name: i for i, ob in enumerate(self.parts)}
        got = [self.boxes.reshape(-1, 3)]
        self.moments, self.read = _moments(scene)
        t0 = time.perf_counter()
        with _posing(scene) as pose:
            for m in self.moments:
                if time.perf_counter() - t0 > MOTION_SECONDS:
                    break
                pose(m)
                parts = _meshes(scene)
                boxes = _corners(parts)
                got.append(boxes.reshape(-1, 3))
                same = np.array([at.get(ob.name, -1) for ob in parts], dtype=np.int64)
                here = same >= 0
                d = boxes[here] - self.boxes[same[here]]
                far = np.linalg.norm(d, axis=2).max(axis=1)
                i = same[here]
                more = far > self.travel[i]
                self.travel[i[more]], self.way[i[more]] = far[more], d[more].mean(axis=1)
        self.points = np.concatenate(got)
        size = float(np.ptp(self.boxes.reshape(-1, 3), axis=0).max()) if n else 0.0
        self.moving = np.nonzero(self.travel > max(1e-4, 0.002 * size))[0]

    def turn_of(self, joint: str) -> float:
        """When ``joint`` first moves in the film: 0 = it is the first one, 1 = the last one (0 without a film)."""
        turns: dict = {}
        for n, m in enumerate(self.moments):
            for name in m.by:
                turns.setdefault(name, n)
        order = sorted(set(turns.values()))
        return order.index(turns[joint]) / (len(order) - 1) if joint in turns and len(order) > 1 else 0.0

    def travel_az(self) -> float | None:
        """Which way the longest travel goes, seen from above (degrees); None: nothing moves, or it goes up."""
        if not len(self.moving):
            return None
        way = self.way[self.moving[int(np.argmax(np.linalg.norm(self.way[self.moving], axis=1)))]]
        flat = math.hypot(way[0], way[1])
        if flat < 0.35 * float(np.linalg.norm(way)) or flat < 1e-6:
            return None
        return math.degrees(math.atan2(way[1], way[0])) % 360.0


def place_of(scene) -> str:
    """The place the project already stands in: '' = a plain studio (the rules are free), ``rules.OWN`` = its light is
    its own (a workshop, a house, terrain, a 360° photo, the weather's sky)."""
    from . import surroundings_first, weather
    if [k for k in surroundings_first.place_kinds(scene) if k != "background"] or weather.sky_on(scene):
        return rules.OWN
    bg = scene.fresing.background
    return {"COLOR": "", "HDRI": rules.OWN}.get(bg, bg)


def paint_of(scene, parts, corners) -> str:
    """The paint with the most surface (the parts' boxes stand in for their surface)."""
    size = np.ptp(corners, axis=1)
    area = size[:, 0] * size[:, 1] + size[:, 1] * size[:, 2] + size[:, 0] * size[:, 2]
    colours = {}
    for g in scene.fresing.groups:
        hit = ral.parse_colour(g.color) if g.color and g.material.startswith(("paint", "powder")) else None
        if hit:
            colours[g.name] = ral.rgb_to_hex(hit[1])
    total: dict = {}
    for ob, a in zip(parts, area):
        c = colours.get(ob.get(build.PROP_GROUP, ""))
        if c:
            total[c] = total.get(c, 0.0) + float(a)
    return max(sorted(total), key=total.get) if total else rules.PLAIN_PAINT


class Reading:
    """What one click reads from the project, once."""

    def __init__(self, scene):
        bpy.context.view_layer.update()
        self.scene = scene
        self.over = over = Motion(scene)
        self.parts, self.boxes = over.parts, over.boxes
        flat = self.boxes.reshape(-1, 3)
        self.lo, self.hi = flat.min(axis=0), flat.max(axis=0)
        self.names = [str(ob.get(build.PROP_NAME, ob.name)) for ob in self.parts]
        self.points, self.motion = over.points, over.read
        self.few = _extremes(self.points)
        size = tuple(float(max(x, 1e-4)) for x in self.hi - self.lo)
        self.model = rules.Model(size=size, use=rules.use_of(self.names),
                                 paint=paint_of(scene, self.parts, self.boxes),
                                 project="|".join(sorted(set(self.names))), place=place_of(scene),
                                 moves=bool(len(over.moving)), travel_az=over.travel_az())

    def _measures(self) -> tuple:
        """(middles, sizes, joints' places, what is a bolt) of the parts, as ``rules.spots`` takes them."""
        mid = (self.boxes.min(axis=1) + self.boxes.max(axis=1)) / 2.0
        size = np.ptp(self.boxes, axis=1).max(axis=1)
        at = [tuple(j.motion.matrix_world.translation) for j in self.scene.fresing.joints if j.motion is not None]
        self.centres = mid
        bolt = {n: fasteners.parse(n) is not None for n in set(self.names)}
        return mid, size, at, np.array([bolt[n] for n in self.names], dtype=bool)

    def _side(self) -> float:
        return rules.detail_side(self.model.size, cameras.aspect_of(self.scene))

    def spots(self) -> list:
        mid, size, at, bolt = self._measures()
        return rules.spots(mid, size, self.names, at, self._side(), bolt)

    def moving_spots(self) -> list:
        """The places that move, best first – the best place of every joint before a second one of the same:
        [(score, middle, side, part indices, the parts that go with them, the joint that moves them or '')]. The parts
        of one place are moved by one joint, so they stay together. A joint that follows another (a way cover's
        section) makes no place more interesting; what a film moves last is what the others made room for: up to twice
        the score."""
        if not len(self.over.moving):
            return []
        mid, size, _at, bolt = self._measures()
        at = [tuple(j.motion.matrix_world.translation) for j in self.scene.fresing.joints
              if j.motion is not None and j.name in _tops(self.scene, [j.name])]
        memo: dict = {}
        groups: dict = {}
        for i in self.over.moving.tolist():
            groups.setdefault(_mover(self.parts[i], memo), []).append(i)
        out = []
        for ob, idx in groups.items():
            idx = np.array(idx)
            j = next((j.name for j in self.scene.fresing.joints if j.motion is ob), "") if ob is not None else ""
            joint = next(iter(_tops(self.scene, [j])), "") if j else ""
            last = 1.0 + self.over.turn_of(joint)
            for score, c, side, k in rules.spots(mid[idx], size[idx], [self.names[i] for i in idx], at, self._side(),
                                                 bolt[idx])[:LOOKED_AT_SPOTS]:
                if len(k) > 1:                           # parts close together make a better picture than far apart
                    score *= math.sqrt(self._side() / side)
                out.append((score * last, c, side, idx[k].tolist(), idx.tolist(), joint))
        out.sort(key=lambda x: (-x[0], tuple(np.round(x[1], 6))))
        first = {x[5]: n for n, x in reversed(list(enumerate(out)))}
        return [x for n, x in enumerate(out) if first[x[5]] == n] + [x for n, x in enumerate(out) if first[x[5]] != n]


def _mover(ob, memo: dict):
    """What moves ``ob``: the nearest thing above it that is no part of the model (a joint's arrow, a cylinder's or
    a mechanism's helper), or None."""
    p = ob.parent
    if p is None:
        return None
    if p.name not in memo:
        memo[p.name] = _mover(p, memo) if p.get(build.PROP_KIND) in build.MODEL_KINDS else p
    return memo[p.name]


def _extremes(points: np.ndarray, n: int = 300) -> np.ndarray:
    """The points that reach furthest in ``n`` directions: enough to place a camera quickly (the last fit takes all)."""
    if len(points) <= n:
        return points
    k = np.arange(n) + 0.5
    z = 1.0 - 2.0 * k / n
    r, a = np.sqrt(1.0 - z * z), math.pi * (1.0 + math.sqrt(5.0)) * k
    dirs = np.stack([r * np.cos(a), r * np.sin(a), z]).astype(np.float32)
    best = np.full(n, -np.inf, np.float32)
    at = np.zeros(n, np.int64)
    middle = points.mean(axis=0)
    for s in range(0, len(points), 100_000):            # (in blocks: 100,000 parts at 13 moments are 10 M points)
        d = (points[s:s + 100_000] - middle).astype(np.float32) @ dirs
        i = d.argmax(axis=0)
        v = d[i, np.arange(n)]
        better = v > best
        best[better], at[better] = v[better], i[better] + s
    return points[np.unique(at)]


# ------------------------------------------------------------------------------------------------ making a camera
def _direction(az: float, el: float) -> Vector:
    a, e = math.radians(az), math.radians(el)
    return Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))


def _free_sight(read: Reading, spot, az: float, down: float, lens: float) -> float:
    """The share of the spot's parts a camera from there sees (rays at their middles)."""
    from . import hover
    _score, c, side, idx = spot
    c = Vector(c)
    eye = c + _direction(az, down) * (side * (lens / 18.0 / 1.4 + 0.5))
    dg = bpy.context.evaluated_depsgraph_get()
    seen = 0
    for i in idx[:6]:
        ob, _poly, at, _n = hover.cast(read.scene, dg, eye, (Vector(read.centres[i]) - eye).normalized())
        seen += ob is not None and at is not None and (Vector(at) - c).length <= side * 0.87
    return seen / max(1, len(idx[:6]))


def _detail_spot(read: Reading, shot: rules.Shot, round_: int):
    """(spot, azimuth): the best place for a close-up the camera really sees, another one in each round."""
    found = read.spots()[:LOOKED_AT_SPOTS]
    k = round_ % max(1, min(3, len(found)))
    found = found[k:] + found[:k]
    best = None
    for spot in found:
        for turn in (0.0, -2.0 * _off(shot, read.model), 25.0, -25.0, 90.0, -90.0, 180.0):
            az = (shot.azimuth + turn) % 360.0
            share = _free_sight(read, spot, az, shot.down, shot.lens)
            if best is None or share > best[0]:
                best = (share, spot, az)
            if share >= BLOCKED:
                return spot, az
    return best[1], best[2]


@dataclass
class _Close:
    """The close view that was found: from where, of which moving parts, and the pose it was judged in."""
    azimuth: float
    middle: np.ndarray
    side: float
    parts: list
    moment: Moment
    share: float


def _seen(scene, dg, eye, targets, own: set) -> float:
    """The share of the points ``targets`` nothing but the moving thing itself (``own``: names) stands in front of."""
    from . import hover
    free = 0
    for t in targets:
        d = Vector(t) - eye
        ob, _poly, at, _n = hover.cast(scene, dg, eye, d.normalized())
        free += ob is None or ob.name in own or (at is not None and (Vector(at) - eye).length >= d.length - 1e-3)
    return free / max(1, len(targets))


def _closest(read: Reading, shot: rules.Shot, round_: int) -> _Close | None:
    """The close view of what moves (task 0852e): the machine is put in each moment of the film at which the thing
    moves (doors open, table forward …) and looked at from several sides; the view that shows most of it wins. Another
    place in each round. None: nothing moves, or it is hidden from everywhere."""
    from . import hover
    scene = read.scene
    found = read.moving_spots()[:LOOKED_AT_SPOTS]
    if not found:
        return None
    k = round_ % min(3, len(found))
    found = found[k:] + found[:k]
    aspect = cameras.aspect_of(scene)
    far = shot.lens / 36.0 * max(1.0, aspect) / shot.fill + 0.5        # the eye's distance, in sides of the box
    most = read._side()
    turns = (0.0, -2.0 * _off(shot, read.model), -_off(shot, read.model), 25.0, -25.0, 90.0, -90.0)
    looks: list = [[] for _ in found]                    # per place: (value, share, azimuth, moment number)
    where: list = [{} for _ in found]                    # per place: moment number -> its middle there
    moments = [Moment(values={})] + read.over.moments
    t0 = time.perf_counter()
    with _posing(scene) as pose:
        for n, m in enumerate(moments):
            todo = [i for i, sp in enumerate(found) if not sp[5] or sp[5] in m.by or not any(sp[5] in x.by
                                                                                            for x in moments)]
            if not todo:
                continue
            pose(m)
            dg = bpy.context.evaluated_depsgraph_get()
            hover.box_index(scene, dg, build_now=True)
            for i in todo:
                _score, _c, side, idx, group, _joint = found[i]
                parts = [read.parts[p] for p in idx[:8]]
                if not all(ob.visible_get() for ob in parts):
                    continue
                boxes = _corners(parts)
                mids = boxes.mean(axis=1)
                shift = mids[0] - read.centres[idx[0]]
                middle = np.asarray(_c) + shift if np.allclose(mids - read.centres[idx[:8]], shift, atol=1e-3) \
                    else mids.mean(axis=0)
                where[i][n] = middle
                inner = (boxes[:3] * 0.7 + mids[:3, None] * 0.3).reshape(-1, 3)
                targets = np.concatenate([mids, inner])
                keep = np.abs(targets - middle).max(axis=1) <= side / 2.0
                targets = targets[keep] if keep.any() else mids[:1]
                own = {read.parts[p].name for p in group}
                for order, turn in enumerate(turns):
                    az = (shot.azimuth + turn) % 360.0
                    eye = Vector(middle) + _direction(az, shot.down) * (side * far)
                    share = _seen(scene, dg, eye, targets, own)
                    looks[i].append((share - 0.01 * order, share, az, n))
            if time.perf_counter() - t0 > SIGHT_SECONDS:
                break
    tops = [max(x, key=lambda v: v[0]) if x else None for x in looks]
    i = next((i for i, x in enumerate(tops) if x is not None and x[1] >= BLOCKED), None)
    if i is None:
        return None
    _value, share, az, n = tops[i]
    side, middle = found[i][2], where[i][n]
    path = np.array(list(where[i].values()))
    if side + float(np.ptp(path, axis=0).max()) <= most:                # its whole way fits: the picture holds it
        side += float(np.ptp(path, axis=0).max())
        middle = (path.min(axis=0) + path.max(axis=0)) / 2.0
    return _Close(az, middle, side, [read.parts[p] for p in found[i][3]], moments[n], share)


def _off(shot, m) -> float:
    return (shot.azimuth - m.front_az + 180.0) % 360.0 - 180.0


def _aim(cam, scene, read: Reading, shot: rules.Shot) -> None:
    """S2 + S8: the camera at its height, the whole motion filling its share of the picture. Its height goes up steadily
    with the angle it looks from, so halving finds that angle."""
    want = float(read.lo[2]) + shot.height_share * read.model.height
    margin = 1.0 / shot.fill
    lo, hi = -60.0, 80.0
    for _ in range(16):
        el = (lo + hi) / 2.0
        cameras.fit(cam, scene, _direction(shot.azimuth, el), margin=margin, points=read.few)
        if cam.location.z < want:
            lo = el
        else:
            hi = el
    cameras.fit(cam, scene, _direction(shot.azimuth, (lo + hi) / 2.0), margin=margin, points=read.points)


def _name(shot: rules.Shot, number: int) -> str:
    return f"Shot {number}{cameras.NAME_DASH}{shot.name}"


def _free_numbers(n: int) -> list:
    used = {int(m.group(1)) for m in (re.match(r"Shot (\d+)\b", k) for k in bpy.data.objects.keys()) if m}
    out, k = [], 1
    while len(out) < n:
        if k not in used:
            out.append(k)
        k += 1
    return out


def make_camera(read: Reading, shot: rules.Shot, number: int, round_: int):
    """The camera of one proposal, in the camera list."""
    scene = read.scene
    if shot.kind == "detail":
        close = _closest(read, shot, round_)
        shot.moves = close is not None
        if close is None:                        # nothing moves, or it cannot be seen: a place worth a close-up
            spot, az = _detail_spot(read, shot, round_)
            close = _Close(az, spot[1], spot[2], [read.parts[i] for i in spot[3]], Moment(), 0.0)
        az = close.azimuth
        shot.key_az = (shot.key_az + az - shot.azimuth) % 360.0     # S4: the light goes round with the camera
        shot.azimuth = az
        pts = rules.box(close.middle, close.side)
        cam = cameras.add_camera(scene, "ISO", shot.lens, _name(shot, number), points=pts)
        cameras.fit(cam, scene, _direction(shot.azimuth, shot.down), margin=1.0 / shot.fill, points=pts)
        with _posing(scene) as pose:             # the sharp spot goes on the part itself where the picture has it, so
            pose(close.moment)                   # it stays sharp when a joint moves it
            box = _corners(close.parts[:1])[0]
            cameras.set_focus(cam, scene, close.parts[0], np.clip(close.middle, box.min(axis=0), box.max(axis=0)))
            cameras.set_blur(cam, scene, shot.blur)
    else:
        cam = cameras.add_camera(scene, "ISO", shot.lens, _name(shot, number), points=read.few)
        _aim(cam, scene, read, shot)
    cameras._see_far_enough(scene)
    MADE.setdefault(cam.name, []).append((tuple(cam.location), float(cam.data.lens), shot, read.model))
    del MADE[cam.name][:-40]
    PURPOSE[cam.session_uid] = shot.kind
    return cam


# ------------------------------------------------------------------------------------------------ which are proposals
def shot_of(cam):
    """(Shot, Model) of a camera that still stands as it was proposed, else None (also: the user moved or renamed
    it)."""
    if cam is None or cam.type != "CAMERA":
        return None
    at = Vector(cam.location)
    fitted = cam.get(cameras.PROP_FITTED)         # a new picture shape moved it (0452): still ours
    for loc, lens, shot, model in reversed(MADE.get(cam.name, ())):
        same = (at - Vector(loc)).length < 1e-5 * max(1.0, Vector(loc).length)
        if not same and fitted is not None and len(fitted) == 3:
            same = (at - Vector(fitted)).length < 1e-5
        if same and abs(cam.data.lens - lens) < 1e-3:
            return shot, model
    return None


def _in_use(scene, cam) -> bool:
    """Saved scenes and animation steps hold a camera (one user more than the camera list's collection); the queue and
    the instructions name it."""
    if cam.users > 1:
        return True
    s = scene.fresing
    return cam.name in {j.camera for j in s.queue} | {s.instructions.camera, s.anim_restore_camera}


def proposals(scene) -> list:
    """The cameras that are still only proposals: "Three others" replaces these."""
    return [c for c in cameras.fr_cameras(scene) if shot_of(c) is not None and not _in_use(scene, c)]


# ------------------------------------------------------------------------------------------------ into the film
_NAMED = (("detail", ("close", "detail")), ("other", ("how far it goes", "other side")),
          ("hero", ("whole machine", "three-quarter")))


def kind_of(cam) -> str:
    """What a camera was proposed for, also after it was renamed or moved; in a project opened again by its name.
    '' = not one of the proposed shots."""
    kind = PURPOSE.get(cam.session_uid, "")
    if kind:
        return kind
    m = re.match(r"Shot \d+\s*\S\s*(.+)", cam.name)
    text = m.group(1).lower() if m else ""
    return next((k for k, starts in _NAMED if text.startswith(starts)), "")


def film_shots(scene) -> dict:
    """{kind: camera} of the shots a film would use: of each kind one, a kept one before a mere proposal, the newest
    first."""
    fresh = proposals(scene)
    out: dict = {}
    for keep in (True, False):
        for cam in reversed(cameras.fr_cameras(scene)):
            kind = kind_of(cam)
            if kind and kind not in out and (cam not in fresh) == keep:
                out[kind] = cam
    return {k: out[k] for k in rules.KINDS if k in out}


def _close_joint(scene, cam) -> str:
    """The joint that moves what the close shot is sharp on: the nearest one above that part."""
    from . import joints
    mark = cameras.focus_marker(cam)
    part = next((c.target for c in mark.constraints if c.type == "CHILD_OF" and c.target is not None), None) \
        if mark is not None else None
    mover = _mover(part, {}) if part is not None else None
    j = next((j for j in scene.fresing.joints if j.motion is mover), None) if mover is not None else None
    if j is None:
        return ""
    tops = joints.tops(scene, j)
    return tops[0].name if tops else j.name


def _out_of_picture(scene, anim, cam, at: float) -> bool:
    """Is what the close shot is sharp on outside its picture (or behind it) at ``at`` s of the film? Asked before a
    Build, from the steps."""
    from . import lead_motions
    step = next((b for b in _film_steps(anim) if b.start >= at - 1e-3), None)
    with _posing(scene) as pose:
        pose(Moment(values=lead_motions.places_before(scene, anim, step)[0]))
        mark = cameras.focus_marker(cam)
        return shares(scene, cam, [tuple(mark.matrix_world.translation)])[2] > 1.0


def to_film(scene, anim) -> tuple:
    """The proposed shots as Camera steps of ``anim`` that cut where they fit (``rules.cuts``); its Camera steps from
    before go. Returns (the cuts [(s, camera)], a warning or '')."""
    from . import animation, steps
    shots = film_shots(scene)
    close = _close_joint(scene, shots["detail"]) if "detail" in shots else ""
    moves = [(float(b.start), float(animation.block_end(b)), bool(close) and close in _step_joints(scene, b))
             for b in _film_steps(anim)]
    plan = rules.cuts(moves, animation.length_seconds(anim), tuple(shots))
    for i in range(len(anim.blocks) - 1, -1, -1):
        if steps.camera_mode(anim.blocks[i]):
            anim.blocks.remove(i)
    for t, kind in plan:
        b = anim.blocks.add()
        b.kind = "CAMERA"
        b.camera_mode, b.camera, b.start = "CUT", shots[kind], t
    anim.blocks_index = len(anim.blocks) - 1
    note = ""
    if "detail" in shots and not any(k == "detail" for _t, k in plan):
        note = f"'{shots['detail'].name}' is not used: what it shows does not move long enough in this film"
    elif not animation.has_keys(scene):
        for t, kind in plan:
            if kind == "detail" and _out_of_picture(scene, anim, shots[kind], t):
                note = (f"At {t:.1f} s '{shots[kind].name}' does not see its part: the film puts the machine elsewhere. "
                        "Three others makes new shots for this film")
                break
    return [(t, shots[k]) for t, k in plan], note


# ------------------------------------------------------------------------------------------------ the work
def propose(scene, keep=(), read: Reading | None = None) -> list:
    """Three new cameras; the proposals before them that nobody kept go (``keep``: cameras that stay)."""
    read = read or Reading(scene)
    seed = rules.seed_of(read.model)
    start, seen = ROUNDS.get(seed, (0, ()))
    old = [c for c in proposals(scene) if c not in keep]
    round_, shots = rules.next_round(read.model, taste(), start, seen)
    for c in old:
        cameras.remove_camera(c)
    cams = [make_camera(read, sh, n, round_) for sh, n in zip(shots, _free_numbers(3))]
    ROUNDS[seed] = (round_ + 1, tuple(seen)[-6:] + (shots[0].key(),))
    bpy.context.view_layer.update()
    scene.camera = cams[0]
    return cams


def replace(scene, cam):
    """Another shot of the same kind in the place of ``cam`` (Less like this)."""
    shot, _model = shot_of(cam)
    read = Reading(scene)
    seed = rules.seed_of(read.model)
    start, seen = ROUNDS.get(seed, (0, ()))
    round_, shots = rules.next_round(read.model, taste(), start, tuple(seen) + (shot.key(),))
    number = int(re.match(r"Shot (\d+)", cam.name).group(1))
    cameras.remove_camera(cam)
    new = make_camera(read, next(s for s in shots if s.kind == shot.kind), number, round_)
    ROUNDS[seed] = (round_ + 1, seen)
    bpy.context.view_layer.update()
    scene.camera = new
    return new


def shares(scene, cam, points) -> tuple:
    """S8 measured on the finished camera: (share of the width, of the height, reach)."""
    m = np.array(cam.matrix_world.normalized())
    return rules.framing(points, m[:3, 3], m[:3, :3], cam.data.lens, cameras.aspect_of(scene), cam.data.sensor_width)


def view_of(cam, at) -> tuple:
    """(viewing direction, width in m shown at ``at``) for ``rules.differ``."""
    m = np.array(cam.matrix_world.normalized())
    d = -m[:3, 2]
    dist = float((np.asarray(at) - m[:3, 3]) @ d)
    return d, 2.0 * dist * cam.data.sensor_width / (2.0 * cam.data.lens)


def _ready(context) -> str:
    from . import surroundings_first
    scene = context.scene
    if surroundings_first.machine_count(scene) == 0 or not _meshes(scene):
        return "Import a model first (1 Import): the shots are made for the machine"
    return ""


class FRESING_OT_propose_shots(bpy.types.Operator):
    """Makes three cameras for this machine by the app's own rules of a good picture (no AI, no internet), each for
    something: the whole machine, how far it goes seen from the side, and close, what moves. The first two keep the
    whole motion in the picture. Click one in the list to look through it. Light and background stay as they are"""

    bl_idname = "fresing.propose_shots"
    bl_label = "Propose three shots"
    bl_options = {"REGISTER", "UNDO"}

    others: BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        if getattr(properties, "others", False):
            return ("Three new shots in the place of the proposed ones. A shot you renamed, moved or use in a saved "
                    "scene, an animation or the render queue stays. Ctrl+Z brings the last three back")
        return cls.__doc__

    def execute(self, context):
        from . import render
        scene = context.scene
        why = _ready(context)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        render.apply_output(scene, scene.fresing)
        cams = propose(scene)
        cameras.look_through(context, cams[0])
        note = cameras.blocked_words(scene, [tuple(cams[0].matrix_world.translation)])
        self.report({"WARNING"} if note else {"INFO"}, note or "Three shots in the camera list: click one to see it")
        return {"FINISHED"}


class FRESING_OT_shot_taste(bpy.types.Operator):
    """Tells the app what you like. It remembers that for you on this PC, for every project, not in the project"""

    bl_idname = "fresing.shot_taste"
    bl_label = "More or less like this"
    bl_options = {"UNDO", "INTERNAL"}

    action: EnumProperty(items=[("MORE", "More like this", ""), ("LESS", "Less like this", ""),
                                ("FORGET", "Forget my taste", "")], options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        return {"MORE": "Keeps this shot and makes three new ones that lean towards it: camera height, lens, light. The "
                        "app remembers what you like on this PC, not in the project",
                "LESS": "Takes this shot away and makes another in its place that leans away from it. The app remembers "
                        "what you do not like on this PC, not in the project",
                "FORGET": "Forgets what you liked and did not like: the next shots start from the middle of the rules "
                          "again. The cameras stay"}[properties.action]

    def execute(self, context):
        from . import render
        scene = context.scene
        if self.action == "FORGET":
            _keep_taste(rules.Taste())
            self.report({"INFO"}, "Your taste is forgotten: the next shots start fresh")
            return {"FINISHED"}
        cam = scene.camera
        hit = shot_of(cam)
        why = _ready(context) or ("" if hit else "Click a proposed shot in the camera list first")
        if not why and self.action == "LESS" and _in_use(scene, cam):
            why = f"'{cam.name}' is used in a saved scene, an animation or the queue: it stays"
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        render.apply_output(scene, scene.fresing)
        t = rules.Taste.from_data(taste().to_data())
        t.learn(*hit, more=self.action == "MORE")
        _keep_taste(t)
        if self.action == "MORE":
            del MADE[cam.name]                   # liked: it is the user's own camera now
            cams = propose(scene)
            text = f"'{cam.name}' stays; three more like it are in the list"
        else:
            cams = [replace(scene, cam)]
            text = "Another shot in its place"
        cameras.look_through(context, cams[0])
        self.report({"INFO"}, text)
        return {"FINISHED"}


class FRESING_OT_shot_light(bpy.types.Operator):
    """Sets the light and the background that go with this shot: the main light from the side the camera is not on,
    the background clearly lighter or darker than the paint. They are the project's, for every camera; Ctrl+Z puts
    the old ones back"""

    bl_idname = "fresing.shot_light"
    bl_label = "Use its light and background"
    bl_options = {"UNDO", "INTERNAL"}

    def execute(self, context):
        from . import props, world
        scene = context.scene
        s = scene.fresing
        hit = shot_of(scene.camera)
        values = rules.light_settings(hit[0]) if hit else {}
        if not values:
            self.report({"WARNING"}, "Click a proposed shot in the camera list first")
            return {"CANCELLED"}
        live = s.live_update
        s.live_update = False                    # one rebuild, not one per setting
        try:
            with props.keep_look():              # task 0834f: a proposal never changes the outdoor Look
                for k, v in values.items():
                    setattr(s, k, v)
            from . import view_colours
            view_colours.by_the_app(s)           # task 0855a
        finally:
            s.live_update = live
        world.apply(scene, s)
        s.last_message = f"Light and background: {rules.light_words(hit[0])}"
        for area in getattr(context.screen, "areas", ()) if context.screen else ():
            area.tag_redraw()
        return {"FINISHED"}


def _purpose_words(cam, shot) -> str:
    """"Close: what moves (SPINDLE)."."""
    mark = cameras.focus_marker(cam) if shot.kind == "detail" else None
    part = mark.get(cameras.PROP_FOCUS_PART, "") if mark is not None else ""
    return shot.purpose + (f" ({part})." if part else ".")


class FRESING_OT_shots_to_film(bpy.types.Operator):
    """Puts the proposed shots in the film as Camera steps that cut: the whole machine first, close while the thing the
    close shot shows moves, then from the side. Change or delete them in 6 Animation like any step"""

    bl_idname = "fresing.shots_to_film"
    bl_label = "Use these in the film"
    bl_options = {"REGISTER", "UNDO"}

    replace: BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"})

    @staticmethod
    def _cameras_in(anim) -> int:
        from . import steps
        return sum(bool(steps.camera_mode(b)) for b in anim.blocks)

    @staticmethod
    def _why_not(scene) -> str:
        from . import lead_motions
        anim = lead_motions._active_anim(scene)
        if anim is None or not _film_steps(anim):
            return "Make the film's movements first (6 Animation, or + beside a lead motion): the cuts go where they are"
        if len(film_shots(scene)) < 2:
            return "It takes two of the proposed shots: Propose three shots makes them"
        return ""

    def invoke(self, context, event):
        from . import lead_motions
        n = self._cameras_in(lead_motions._active_anim(context.scene)) if not self._why_not(context.scene) else 0
        if not n:
            return self.execute(context)
        self.replace = True
        steps = plural(n, "Camera step")
        return context.window_manager.invoke_confirm(
            self, event, title=f"This film has {steps} already", confirm_text="Replace",
            message=f"The cuts between the proposed shots take the place of the {steps}. The other steps stay",
            icon="QUESTION")

    def execute(self, context):
        from . import lead_motions
        scene = context.scene
        why = self._why_not(scene)
        anim = lead_motions._active_anim(scene)
        if not why and self._cameras_in(anim) and not self.replace:
            why = f"'{anim.name}' has Camera steps already: nothing added"
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        cuts, note = to_film(scene, anim)
        words = ", ".join(f"{t:.1f} s {cam.name.split(cameras.NAME_DASH)[0]}" for t, cam in cuts)
        scene.fresing.last_message = f"'{anim.name}' cuts: {words}. Build & play shows it"
        self.report({"WARNING"} if note else {"INFO"}, note or scene.fresing.last_message)
        return {"FINISHED"}


def draw(layout, context) -> None:
    """Under the camera list: the button; with proposals in the list, what the picked one is and what to do with it."""
    from . import ui
    scene = context.scene
    any_left = bool(proposals(scene))
    hit = shot_of(scene.camera)
    ui.big(layout, "fresing.propose_shots", "Three others" if any_left else "Propose three shots",
           "FILE_REFRESH" if any_left else "OUTLINER_OB_CAMERA").others = any_left
    if len(film_shots(scene)) > 1:
        layout.operator("fresing.shots_to_film", text="Use these in the film", icon="SEQUENCE")
    if not any_left and hit is None:
        return
    row = layout.row(align=True)
    sub = row.row(align=True)
    sub.enabled = hit is not None
    sub.operator("fresing.shot_taste", text="More like this", icon="ADD").action = "MORE"
    sub.operator("fresing.shot_taste", text="Less like this", icon="REMOVE").action = "LESS"
    sub = row.row(align=True)
    sub.enabled = not taste().neutral()
    sub.operator("fresing.shot_taste", text="", icon="LOOP_BACK").action = "FORGET"
    if hit is None:
        ui.hint(layout, context, "Click a proposed shot in the list. Rename or move one to keep it.")
        return
    ui.hint(layout, context, _purpose_words(scene.camera, hit[0]))
    ui.hint(layout, context, rules.shot_words(hit[0]) + ". Rename or move it to keep it.")
    words = rules.light_words(hit[0])
    if words:
        ui.hint(layout, context, "Goes with it: " + words[0].lower() + words[1:] + ".")
        layout.operator("fresing.shot_light", text="Use its light and background", icon="LIGHT")


CLASSES = (FRESING_OT_propose_shots, FRESING_OT_shot_taste, FRESING_OT_shot_light, FRESING_OT_shots_to_film)
