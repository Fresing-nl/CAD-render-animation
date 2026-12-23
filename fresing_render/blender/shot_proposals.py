"""Task 0784: "Propose three shots" – three cameras made by the app's shot rules (``core/shot_rules.py``), no AI.

- The three go into the camera list of 5 Scene & Render > Camera ("Shot 1 – three-quarter" …). They are framed on the
  WHOLE motion (``motion_points``): a built animation's frames, else the lead motions from 0 to 100 %, else the
  machine as it stands (study 0596's fault: framed at rest, the boom was cut off at the end pose).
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

import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty
from mathutils import Vector

from ..core import fasteners, ral
from ..core import shot_rules as rules
from . import build, cameras

STORE = "fresing_taste.json"
STORE_ENV = "FRESING_TASTE_FILE"
MOTION_SECONDS = 10.0            # reading the whole motion of a heavy project (milling, liquid) stops after this
LOOKED_AT_SPOTS = 6              # places for the close-up that are tried with rays
BLOCKED = 0.5                    # a close-up spot needs at least this share of free sight

MADE: dict = {}                  # camera name -> [(place, lens, Shot, Model)]: this session's proposals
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


def motion_points(scene) -> tuple:
    """(world corners of the machine over its whole motion, what was read: "animation" | "motions" | "")."""
    from . import animation, joints, lead_motions
    got = [_corners(_meshes(scene)).reshape(-1, 3)]
    t0 = time.perf_counter()
    if animation.has_keys(scene):
        now, sub = scene.frame_current, scene.frame_subframe
        try:
            for f in _coarse_first(scene.frame_start, scene.frame_end):
                scene.frame_set(f)
                got.append(_corners(_meshes(scene)).reshape(-1, 3))
                if time.perf_counter() - t0 > MOTION_SECONDS:
                    break
        finally:
            scene.frame_set(now, subframe=sub)
        return np.concatenate(got), "animation"
    lms = [lm for lm in scene.fresing.lead_motions if lead_motions.usable(scene, lm)]
    if not lms:
        return got[0], ""
    before = lead_motions.current(scene)

    def pose(values) -> None:
        for name, v in values.items():
            j = joints.find(scene, name)
            if j is not None and not j.follows:
                joints.set_value(j, v, use_limits=values is not before)
        bpy.context.view_layer.update()
        lead_motions.follow(scene)               # mechanisms, hoses and cables come along
        bpy.context.view_layer.update()

    try:
        for pct in (100.0, 50.0, 25.0, 75.0):
            for lm in lms:
                pose({**before, **lead_motions.values_at(lm, pct)})
                got.append(_corners(_meshes(scene)).reshape(-1, 3))
                if time.perf_counter() - t0 > MOTION_SECONDS:
                    break
            if time.perf_counter() - t0 > MOTION_SECONDS:
                break
    finally:
        pose(before)
    return np.concatenate(got), "motions"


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
        self.parts = _meshes(scene)
        self.boxes = _corners(self.parts)
        flat = self.boxes.reshape(-1, 3)
        self.lo, self.hi = flat.min(axis=0), flat.max(axis=0)
        self.names = [str(ob.get(build.PROP_NAME, ob.name)) for ob in self.parts]
        self.points, self.motion = motion_points(scene)
        self.few = _extremes(self.points)
        size = tuple(float(max(x, 1e-4)) for x in self.hi - self.lo)
        self.model = rules.Model(size=size, use=rules.use_of(self.names),
                                 paint=paint_of(scene, self.parts, self.boxes),
                                 project="|".join(sorted(set(self.names))), place=place_of(scene))

    def spots(self) -> list:
        mid = (self.boxes.min(axis=1) + self.boxes.max(axis=1)) / 2.0
        size = np.ptp(self.boxes, axis=1).max(axis=1)
        at = [tuple(j.motion.matrix_world.translation) for j in self.scene.fresing.joints if j.motion is not None]
        self.centres = mid
        bolt = {n: fasteners.parse(n) is not None for n in set(self.names)}
        return rules.spots(mid, size, self.names, at,
                           rules.detail_side(self.model.size, cameras.aspect_of(self.scene)),
                           [bolt[n] for n in self.names])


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


def _name(scene, shot: rules.Shot, number: int, what: str = "") -> str:
    name = f"Shot {number}{cameras.NAME_DASH}{rules.TITLES[shot.kind]}"
    return f"{name}, {what[:24].rstrip()}" if what else name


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
        spot, az = _detail_spot(read, shot, round_)
        shot.key_az = (shot.key_az + az - shot.azimuth) % 360.0     # S4: the light goes round with the camera
        shot.azimuth = az
        pts = rules.box(spot[1], spot[2])
        what = cameras.unit_of(read.parts[spot[3][0]])
        cam = cameras.add_camera(scene, "ISO", shot.lens, _name(scene, shot, number, what), points=pts)
        cameras.fit(cam, scene, _direction(shot.azimuth, shot.down), margin=1.0 / shot.fill, points=pts)
        # the sharp spot: on the part itself, so it stays sharp when a joint moves it
        cameras.set_focus(cam, scene, read.parts[spot[3][0]], spot[1])
        cameras.set_blur(cam, scene, shot.blur)
    else:
        cam = cameras.add_camera(scene, "ISO", shot.lens, _name(scene, shot, number), points=read.few)
        _aim(cam, scene, read, shot)
    cameras._see_far_enough(scene)
    MADE.setdefault(cam.name, []).append((tuple(cam.location), float(cam.data.lens), shot, read.model))
    del MADE[cam.name][:-40]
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
    """Makes three cameras for this machine by the app's own rules of a good picture (no AI, no internet): a
    three-quarter view, the other side, and a close-up. Each keeps the whole motion in the picture. Click one in the
    list to look through it. Light and background stay as they are"""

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
        finally:
            s.live_update = live
        world.apply(scene, s)
        s.last_message = f"Light and background: {rules.light_words(hit[0])}"
        for area in getattr(context.screen, "areas", ()) if context.screen else ():
            area.tag_redraw()
        return {"FINISHED"}


def draw(layout, context) -> None:
    """Under the camera list: the button; with proposals in the list, what the picked one is and what to do with it."""
    from . import ui
    scene = context.scene
    any_left = bool(proposals(scene))
    hit = shot_of(scene.camera)
    ui.big(layout, "fresing.propose_shots", "Three others" if any_left else "Propose three shots",
           "FILE_REFRESH" if any_left else "OUTLINER_OB_CAMERA").others = any_left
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
    ui.hint(layout, context, rules.shot_words(hit[0]) + ". Rename or move it to keep it.")
    words = rules.light_words(hit[0])
    if words:
        ui.hint(layout, context, "Goes with it: " + words[0].lower() + words[1:] + ".")
        layout.operator("fresing.shot_light", text="Use its light and background", icon="LIGHT")


CLASSES = (FRESING_OT_propose_shots, FRESING_OT_shot_taste, FRESING_OT_shot_light)
