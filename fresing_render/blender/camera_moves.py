"""Ready-made camera moves in the scene (task 0854b): the step "Ready-made move" (``steps/camera_move.py``) worked out.

The step keeps only what the user picked (``FRAnimBlock.mv_…`` and the part); ``core/camera_moves.py`` places the move.
Here is what it needs from the scene, and what comes out of it:

- **What it looks at** (``_look_at``): the corners of the machine's parts, over the step when the film moves the machine
  (so a boom that goes up stays in the picture), and the ground: the floor, the water, the highest terrain near it.
- **The keys** (``plan``, called by ``camera_path.plan`` like every camera step): one camera state per frame. A move
  round or towards a part goes along with that part. The lens is keyed so the picture is the same in every shape and
  with either Framing (``Shape``).
- **An option changed** (``changing``): only the camera's keys are written again, from what the last Build measured
  (``KEPT``, in memory). A length that came from the pace rule follows; one the user typed stays.
- **What it says** (``words``): the notes of the move, kept per setting, so drawing the panel measures nothing.
"""

from __future__ import annotations

import math
from contextlib import contextmanager
from functools import lru_cache

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import camera_moves as cm
from ..core import presets, real_speed
from . import build, logic

MODE = "READY"
KIND = "CAMERA_MOVE"
OPTIONS = tuple(cm.OPTIONS)              # each is a saved choice ``mv_<key>`` of the step
RAMP = 1.5                               # s to get up to speed and to stop (the core's own)
MOMENTS = 5                              # moments of a step at which the machine is looked at when it moves
FAR = 3.0                                # a machine that travels further than this many times its size is followed at its
#                                          start only: the whole way would make it tiny

KEPT: dict = {}                          # scene name -> the camera_path.Context of the last Build (``remember``)
_WORDS: dict = {}                        # what a move with these choices says: key -> ((code, text), …)
_DEPTH = [0]


# ---------------------------------------------------------------------------
# the choices of a step
# ---------------------------------------------------------------------------

def kind_of(b) -> cm.Kind:
    return cm.KINDS[b.mv_kind]


def takes_part(b) -> bool:
    return kind_of(b).part


def part_uid(b) -> str:
    """The part the move goes round or towards ("" = the whole model)."""
    return b.aim_uid if takes_part(b) else ""


def has_side(b) -> bool:
    """May the user say from which side? (Top-down has its own choice for it.)"""
    return "ends" not in kind_of(b).options


def choices(b, seconds: float | None = None) -> cm.Choices:
    """The step's choices as the core takes them."""
    k = kind_of(b)
    return cm.Choices(kind=k.id, turn=math.degrees(b.mv_turn) if "turn" in k.options else None,
                      side=math.degrees(b.mv_side) if b.mv_side_on and has_side(b) else None,
                      seconds=seconds, motion=b.easing, ramp=RAMP, **{o: getattr(b, "mv_" + o) for o in OPTIONS})


def aspect_of(anim) -> float:
    """The film's picture, wide for its height (the video's shape, not the still picture's)."""
    size = presets.compute(anim.out_format, "preview", "auto", 300, 0.0, 1920, 1080)
    return size.width / max(1, size.height)


# ---------------------------------------------------------------------------
# the picture's shape: the same picture whatever Framing does to a square or upright video
# ---------------------------------------------------------------------------

SHAPED = "fr_shaped"                     # on the Animation camera's data: Build framed it for this Framing already


class Shape:
    """How the Animation camera has to be set and keyed for the film's shape. The render queue frames a square or an
    upright video by the camera's sensor (``video.apply_shape_fit``): Build does the same to a film with a ready-made
    move, so the view, Quick look and the video show one picture."""

    def __init__(self, anim, data):
        from ..core import brand
        self.aspect = aspect_of(anim)
        self.mode = "" if anim.out_format == "presentation" else anim.shape_fit
        self.width = float(data.sensor_width)
        self.fit, self.height = data.sensor_fit, float(data.sensor_height)
        if self.mode:
            crop = self.mode == brand.FIT_CROP
            self.fit = "VERTICAL" if crop else "HORIZONTAL"
            if crop:
                self.height = self.width * brand.CROP_ASPECT
        elif data.get(SHAPED):
            self.fit = "AUTO"
        self.ortho = brand.CROP_ASPECT if self.mode == brand.FIT_CROP else 1.0
        # half the picture's height at 1 m through a 1 mm lens: as this sensor gives it, and as the core counts it
        if self.fit == "VERTICAL":
            up = self.height / 2.0
        elif self.fit == "HORIZONTAL" or self.aspect >= 1.0:
            up = self.width / 2.0 / self.aspect
        else:
            up = self.width / 2.0
        self.up = up
        self.lens = up / cm.half_tans(1.0, self.aspect)[1]        # keyed lens = the move's lens x this

    def ortho_scale(self, half_up: float) -> float:
        """Blender's scale of a camera without perspective whose picture is ``half_up`` m from its middle to its top."""
        if self.fit == "VERTICAL" or (self.fit == "AUTO" and self.aspect < 1.0):
            return 2.0 * half_up
        return 2.0 * half_up * self.aspect

    def set(self, data) -> None:
        if self.mode:
            data.sensor_fit = self.fit
            if self.fit == "VERTICAL":
                data.sensor_height = self.height
            data[SHAPED] = self.mode
        elif data.get(SHAPED):
            data.sensor_fit = "AUTO"
            del data[SHAPED]


# ---------------------------------------------------------------------------
# what a move looks at
# ---------------------------------------------------------------------------

def _hull(points) -> np.ndarray:
    """The outermost of ``points``: all a camera has to keep in the picture (25,000 parts give 200,000 corners)."""
    pts = np.asarray(points, dtype=float).reshape(-1, 3)
    if len(pts) <= 64:
        return pts
    try:
        import manifold3d
        mid = (pts.min(axis=0) + pts.max(axis=0)) / 2                     # (its numbers have 32 bits)
        got = manifold3d.Manifold.hull_points((pts - mid).astype(np.float64)).to_mesh().vert_properties[:, :3]
        if len(got) >= 4:
            return np.asarray(got, dtype=float) + mid
    except Exception as exc:  # noqa: BLE001 – a flat model has no hull: every corner does as well
        print("Fresing Render: camera move without a hull:", exc)
    return pts


class Seen:
    """What one step looks at: the whole ``model`` (a core ``Subject``), and whether it ``travels`` out of it."""

    def __init__(self, model, travels: bool = False):
        self.model, self.travels = model, travels


def terrain_of(scene):
    from . import maker_terrain
    try:
        return maker_terrain.current(scene)
    except Exception as exc:  # noqa: BLE001 – a terrain that cannot be read: the floor counts
        print("Fresing Render: camera move without the terrain:", exc)
        return None


def ground_under(scene, lo, hi, terrain=None) -> float:
    """The ground a camera stays above: the floor or the quay, the water, the highest terrain near the machine."""
    from . import surroundings
    root = surroundings.root_object()
    floor = surroundings.floor_height(scene) if root is not None and root.get("fr_kind") else None
    if terrain is not None:
        x = np.linspace(lo[0], hi[0], 9)
        y = np.linspace(lo[1], hi[1], 9)
        top = float(np.max(terrain.height(*np.meshgrid(x, y))))
        floor = top if floor is None else max(top, floor)
    return cm.ground_of(float(lo[2]), float(hi[2]), floor, surroundings.waterline(scene))


def _subject(scene, points, terrain) -> cm.Subject:
    lo, hi = points.min(axis=0), points.max(axis=0)
    return cm.Subject(lo, hi, ground_under(scene, lo, hi, terrain), points=points)


def machine_moves(scene, anim) -> bool:
    """Does the film move the machine (then it is looked at at several moments of the step)?"""
    from . import steps
    if anim is None:
        return False
    if any(b.enabled and steps.get(b.kind) is not None and steps.get(b.kind).motion for b in anim.blocks):
        return True
    floating = getattr(scene.fresing, "floating", None)               # (task 0840b: what floats drifts and bobs)
    return bool(len(scene.fresing.vessel.ships) or (floating is not None and len(floating.items)))


def _look_at(scene, anim, f0: int, f1: int) -> Seen:
    """The machine as the step from frame ``f0`` to ``f1`` shows it."""
    from . import camera_path, cameras
    terrain = terrain_of(scene)
    if machine_moves(scene, anim):
        got = {}
        frames = sorted({int(round(f)) for f in np.linspace(f0, max(f0, f1), MOMENTS)})
        with camera_path.reading(scene, ()):
            for f in frames:
                scene.frame_set(f)
                got[f] = cameras._points(scene)
        first, every = got[frames[0]], np.concatenate([got[f] for f in frames])
        own = float((first.max(axis=0) - first.min(axis=0)).max())
        if float((every.max(axis=0) - every.min(axis=0)).max()) > FAR * max(own, 1e-6):
            return Seen(_subject(scene, _hull(first), terrain), travels=True)
        return Seen(_subject(scene, _hull(every), terrain))
    return Seen(_subject(scene, _hull(cameras._points(scene)), terrain))


def _raised(move: cm.Move, terrain) -> float:
    """How much higher the ground has to be for no camera of the way to be in the terrain (m)."""
    u = np.linspace(0.0, 1.0, 97)
    pos = move.path(u)[0] + move.origin
    x0, y0, x1, y1 = terrain.rect
    on = (pos[:, 0] >= x0) & (pos[:, 0] <= x1) & (pos[:, 1] >= y0) & (pos[:, 1] <= y1)
    if not on.any():
        return 0.0
    return float(np.max(terrain.height(pos[on, 0], pos[on, 1]) - pos[on, 2]))


def place(ch: cm.Choices, model: cm.Subject, part, aspect: float, terrain=None) -> cm.Move:
    """The move, with the ground as high as the hills it goes over."""
    move = cm.make(ch, model, part, aspect)
    if terrain is None:
        return move
    for _ in range(6):
        spare = model.low - model.ground
        up = _raised(move, terrain) + spare
        if up <= spare * 0.01:
            break
        model = cm.Subject(model.lo, model.hi, model.ground + up, points=model.points + model.centre)
        move = cm.make(ch, model, part, aspect)
    return move


# ---------------------------------------------------------------------------
# the keys of one step
# ---------------------------------------------------------------------------

def _runs_on(anim, b, f0: int) -> bool:
    """A film that is one Loop: the round takes the whole film, Hold at end too, so it starts again without a jump."""
    from . import animation
    if f0 > 1:
        return False
    end = animation.block_end(b)
    return all(animation.block_end(x) <= end + 1e-6 for x in anim.blocks if x.enabled)


def plan(ctx, anim, b, cur, f0: int, f1: int, warnings: list):
    """(state at a frame, state at the end, last frame) of a ready-made move that starts from ``cur`` (a CamState)."""
    from . import animation, camera_path
    scene = ctx.scene
    CamState = animation.CamState
    fps = animation.fps_of(anim)
    f1 = max(f1, f0 + 1)
    uid = part_uid(b)
    gone = bool(uid) and not ctx.has(uid)
    if gone:
        uid = ""
    seen = ctx.seen(animation._step_id(b), f0, f1)
    model, terrain = seen.model, terrain_of(scene)
    part = off = None
    if uid:
        w0 = np.array(ctx.world(uid, f0))
        part = cm.Subject(*_box(ctx.corners[uid], w0), points=_put(ctx.corners[uid], w0))
        mid = np.append(part.centre, 1.0)
        here = np.linalg.inv(w0) @ mid
        off = np.array([(np.array(ctx.world(uid, f)) @ here)[:3] - part.centre for f in range(f0, f1 + 1)])
        if float(np.abs(off).max()) < 1e-6:
            off = None
    ch = choices(b, (f1 - f0) / fps)
    move = place(ch, model, part, ctx.shape.aspect, terrain)
    last = f1
    if move.closed and ctx.last and _runs_on(anim, b, f0):
        last = max(f1, ctx.last)
        t = np.arange(last - f0 + 1) * (move.seconds / (last - f0 + 1))       # (its last picture is one before its first)
        if off is not None:
            off = np.concatenate([off, np.repeat(off[-1:], last - f1, axis=0)])
    else:
        t = np.arange(f1 - f0 + 1) / fps
    fr = move.poses(t)
    mats, focus = fr.matrices(), fr.focus
    if off is not None:                                    # it goes along with its part
        share = np.ones(len(t))
        if ch.kind == "PULL_OUT":                          # (at the end it looks at the whole machine again)
            share = 1.0 - np.array([move.share(x) for x in t])
        go = off * share[:, None]
        pos, aim = fr.pos + go, fr.aim + go
        low = np.full(len(t), min(model.low, float(fr.pos[:, 2].min())))
        if terrain is not None:
            low = np.maximum(low, terrain.height(pos[:, 0], pos[:, 1]) + (model.low - model.ground))
        dug = pos[:, 2] < low
        pos[dug, 2] = low[dug]
        mats[:, :3, 3] = pos
        for i in np.nonzero(dug)[0]:
            mats[i] = np.array(camera_path.look_at(Vector(pos[i]), Vector(aim[i])))
        focus = np.linalg.norm(aim - pos, axis=1)
    lens = fr.lens * ctx.shape.lens
    ortho = _ortho(ctx.shape, move, fr) if cur.type == "ORTHO" else np.full(len(t), cur.ortho_scale)
    states_ = [CamState(Matrix(m.tolist()), float(ln), float(o), max(0.001, float(d)), cur.type)
               for m, ln, o, d in zip(mats, lens, ortho, focus)]
    ctx.reach(mats[:, :3, 3], model)

    notes = [(n.code, n.text) for n in move.notes]
    if gone:
        notes.insert(0, ("GONE", _gone_text(b)))
    if seen.travels and not uid:
        notes.insert(0, ("TRAVELS", "The machine drives further than the camera can follow from here. Pick it below as "
                                    "the part to go round, and the camera goes along." if takes_part(b) else
                         "The machine drives out of the picture during this step. An Orbit round the machine itself "
                         "goes along with it."))
    if ctx.shell():
        from . import cameras
        some = mats[np.linspace(0, len(mats) - 1, 12).astype(int), :3, 3]
        wall = cameras.blocked_words(scene, [tuple(p) for p in some], move.subject.centre)
        if wall:
            notes.append(("WALL", wall[0].upper() + wall[1:] + "."))
    _remember_words(scene, anim, b, notes)

    nb = int(round(max(0.0, b.cam_blend) * fps))
    first = states_[0]

    def at(f):
        st = states_[f - f0]
        if nb > 0 and f < f0 + nb:
            return camera_path.glide(cur, first, st, 1.0 - animation.ease("SMOOTH", (f - f0) / nb))
        return st
    return at, states_[-1], last


def _gone_text(b) -> str:
    return (f"“{b.aim_name or 'The part'}” is not in the model any more, so the camera looks at the whole model. "
            "Pick a part again, or press X.")


def _put(corners, world) -> np.ndarray:
    return corners @ world[:3, :3].T + world[:3, 3]


def _box(corners, world):
    pts = _put(corners, world)
    return pts.min(axis=0), pts.max(axis=0)


def _ortho(shape: Shape, move: cm.Move, fr) -> np.ndarray:
    """The scale of a camera without perspective: what it looks at is as large as through the lens, and wider where a
    corner would stick out (nothing gets smaller with the distance)."""
    ty = cm.half_tans(1.0, move.aspect)
    half = fr.focus / fr.lens * ty[1]
    s = move.subject
    pts = s.first + s.centre
    x = np.abs(pts @ fr.right.T - (fr.aim * fr.right).sum(axis=1)).max(axis=0) / move.aspect
    y = np.abs(pts @ fr.up.T - (fr.aim * fr.up).sum(axis=1)).max(axis=0)
    wide = 1.0
    if move.choices.kind not in ("PUSH_IN", "PULL_OUT", "SLIDE"):
        wide = max(1.0, float((np.maximum(x, y) / half).max()))
    return np.array([shape.ortho_scale(v * wide) / shape.ortho for v in half])     # (``key_camera`` puts it on again)


# ---------------------------------------------------------------------------
# "Move to" as an arc
# ---------------------------------------------------------------------------

def swing(ctx, anim, b, cur, end, centre, f0: int, f1: int):
    """A Move to step as an arc round the machine: (state at a frame). It starts and ends exactly on the two cameras."""
    from . import animation
    CamState = animation.CamState
    fps = animation.fps_of(anim)
    seen = ctx.seen(animation._step_id(b), f0, f1)
    n = max(1, f1 - f0)
    ramp = RAMP
    if b.easing == "MACHINE":                      # task 0856e: the ramp the step shows, as on the straight way
        ramp = real_speed.ramp_share(animation.machine_ramp(b), n / fps) * n / fps
    move = cm.swing(np.array(cur.matrix), np.array(end.matrix), tuple(centre), lens=(cur.lens, end.lens), box=seen.model,
                    seconds=n / fps, motion=b.easing, ramp=ramp, aspect=ctx.shape.aspect)
    t = np.arange(n + 1) / fps
    fr = move.poses(t)
    mats = fr.matrices()
    share = [move.share(x) for x in t]
    states_ = [CamState(Matrix(m.tolist()), float(ln), cur.ortho_scale + (end.ortho_scale - cur.ortho_scale) * p,
                        cur.focus + (end.focus - cur.focus) * p, cur.type) for m, ln, p in zip(mats, fr.lens, share)]
    states_[0], states_[-1] = cur, end
    ctx.reach(mats[:, :3, 3], seen.model)
    _WORDS[("arc", scene_key(ctx.scene), animation._step_id(b))] = tuple((x.code, x.text) for x in move.notes)
    return lambda f: states_[min(max(f - f0, 0), n)]


# ---------------------------------------------------------------------------
# what Build and the re-key share
# ---------------------------------------------------------------------------

def scene_key(scene) -> str:
    return scene.name


def remember(scene, ctx) -> None:
    """What Build measured for its camera steps: an option changed later writes only the camera's keys again."""
    KEPT[scene_key(scene)] = ctx


def forget() -> None:
    """Another project, an undo, a Build: what was measured may not be so any more."""
    KEPT.clear()
    _WORDS.clear()


def kept(scene, anim):
    """The last Build's Context while it still fits, else None: a part it follows stands where it was read."""
    ctx = KEPT.get(scene_key(scene))
    if ctx is None or ctx.film != anim.name:
        return None
    f = scene.frame_current
    try:
        for uid, ob in ctx.objects.items():
            m = ctx.mats.get(uid, {}).get(f)
            if m is None or scene.frame_subframe:
                continue
            now = logic.world(ob)
            if max(abs(now[i][j] - m[i][j]) for i in range(3) for j in range(4)) > 1e-4:
                return None
    except ReferenceError:
        return None
    return ctx


def still(ob) -> bool:
    """Nothing the part hangs on can move it (no keys, drivers or constraints): it stands where it stands."""
    seen = 0
    while ob is not None and seen < 200:
        ad = ob.animation_data
        if len(ob.constraints) or (ad is not None and (ad.action is not None or len(ad.drivers) or len(ad.nla_tracks))):
            return False
        ob, seen = build.above(ob), seen + 1
    return True


# ---------------------------------------------------------------------------
# what a move says (the row in the panel)
# ---------------------------------------------------------------------------

SHORT = {"SMALL": "Smaller than a person", "FAR": "Small in the picture", "PASSES": "Passes out of the picture",
         "AMONG": "In among other parts", "SAME_SIZE": "Hardly moves", "UNDER": "The part lies under the ground",
         "LEAVES": "Leaves the picture", "THROUGH": "Goes through the model", "GONE": "Its part is gone",
         "TRAVELS": "The machine drives away", "WALL": "A wall is in the way"}
RED = ("GONE", "LEAVES", "THROUGH", "TRAVELS", "UNDER", "WALL")
FINE = "Stays in the picture"
FINE_TEXT = "The whole way what it looks at is in the picture, and the camera stays above the ground"
NOTHING = "Press Build & play to see it"


def _key(scene, anim, b):
    s = scene.fresing
    ch = choices(b)
    return (scene_key(scene), anim.out_format, part_uid(b), ch) + tuple(round(float(v), 4) for v in
                                                                       (*s.bounds_min, *s.bounds_max))


def _remember_words(scene, anim, b, notes) -> None:
    if len(_WORDS) > 200:
        _WORDS.clear()
    _WORDS[_key(scene, anim, b)] = tuple(notes)


def words(scene, anim, b) -> tuple:
    """((code, text), …) of the step as it is set now: Build's own, else worked out once from the machine's box. None
    while the machine's size is not known (nothing is measured while a panel is drawn)."""
    key = _key(scene, anim, b)
    got = _WORDS.get(key)
    if got is not None:
        return got
    if not scene.fresing.bounds_valid:
        return None
    try:
        move, gone = rough(scene, anim, b)
        notes = [(n.code, n.text) for n in move.notes]
        if gone:
            notes.insert(0, ("GONE", _gone_text(b)))
    except (ValueError, ArithmeticError) as exc:
        notes = [("LEAVES", str(exc))]
    _remember_words(scene, anim, b, notes)
    return _WORDS[key]


def arc_words(scene, b) -> tuple:
    from . import animation
    return _WORDS.get(("arc", scene_key(scene), animation._step_id(b)), ())


def row(notes) -> tuple[str, str, bool]:
    """(short words, the whole text, is it a problem) of the panel's one row."""
    if notes is None:
        return NOTHING, "Where the camera goes is worked out when the animation is built", False
    if not notes:
        return FINE, FINE_TEXT, False
    notes = sorted(notes, key=lambda n: n[0] not in RED)
    more = f" (+{len(notes) - 1})" if len(notes) > 1 else ""
    return SHORT.get(notes[0][0], notes[0][0]) + more, " ".join(t for _c, t in notes), notes[0][0] in RED


# ---------------------------------------------------------------------------
# before a Build: from the machine's box
# ---------------------------------------------------------------------------

def _part_box(scene, uid: str):
    """The box round the part where it stands now, or None."""
    from . import camera_path
    ob = _part(scene, uid)
    if ob is None:
        return None
    pts = camera_path.corners_of(ob)
    return cm.Subject(pts.min(axis=0), pts.max(axis=0))


def _part(scene, uid: str):
    ctx = KEPT.get(scene_key(scene))
    if ctx is not None and uid in ctx.objects:
        try:
            ob = ctx.objects[uid]
            if ob.name in scene.objects:
                return ob
        except ReferenceError:
            pass
    from . import states
    return states.by_uid(scene).get(uid)


def rough(scene, anim, b):
    """(the move from the boxes of the machine and the part as they stand now, is its part gone): the length by the
    pace rule and the notes before a Build. 1 – 5 ms."""
    lo, hi = logic.cached_bounds(scene)
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    terrain = terrain_of(scene)
    model = cm.Subject(lo, hi, ground_under(scene, lo, hi, terrain))
    uid = part_uid(b)
    part = _part_box(scene, uid) if uid else None
    return place(choices(b), model, part, aspect_of(anim), terrain), bool(uid) and part is None


# ---------------------------------------------------------------------------
# a choice changes
# ---------------------------------------------------------------------------

def _film_of(scene, b):
    from . import animation
    return animation.anim_of_block(scene, b)


def follows_pace(b) -> bool:
    """Is the step's length still the one the pace rule wrote?"""
    return b.length_rule == "OWN" and b.mv_pace_s > 0.0 and abs(b.duration - b.mv_pace_s) < 0.005


def give_length(scene, anim, b) -> None:
    """The length by the pace rule."""
    sec = float(rough(scene, anim, b)[0].seconds)
    b.mv_pace_s = sec
    if b.length_rule == "OWN" and abs(b.duration - sec) > 1e-6:
        b.duration = sec


@contextmanager
def changing(b, pace: bool = False):
    """Round every change of a ready-made step's choices: its length follows the pace rule unless the user typed one
    (``pace``: picking a Pace takes the rule's length again), and a built film's camera follows at once – its keys only, never a Build."""
    scene = b.id_data
    from . import animation
    if _DEPTH[0] or animation._BAKING[0] or b.kind != KIND or not isinstance(scene, bpy.types.Scene):
        yield
        return
    paced = follows_pace(b) or (pace and b.length_rule == "OWN")
    _DEPTH[0] += 1
    try:
        yield
    finally:
        _DEPTH[0] -= 1
    anim = _film_of(scene, b)
    if anim is None:
        return
    if paced:
        give_length(scene, anim, b)
    rekey(scene, b)


@contextmanager
def quiet():
    """Several settings written in one go (a step is copied): nothing follows half-way."""
    _DEPTH[0] += 1
    try:
        yield
    finally:
        _DEPTH[0] -= 1


def settings_of(scene, anim, move: str, part=None, **options) -> tuple[dict, float]:
    """(a new step's settings, its length by the pace rule) of a move that is in no film yet; writes nothing."""
    if move not in cm.KINDS:
        raise ValueError(f"'{move}' is no ready-made camera move")
    from . import key_states
    k = cm.KINDS[move]
    s = {"mv_kind": move, "mv_turn": math.radians(k.turn or 180.0), "cam_blend": 0.0, "easing": "SMOOTH"}
    if part is not None:
        s.update(aim_uid=part.get(build.PROP_UID, part.name), aim_name=str(part.get(build.PROP_NAME, part.name)))
        box = _part_box(scene, s["aim_uid"])
        if box is not None:
            s.update(mv_side=math.radians(cm.facing(cm.Subject(*logic.cached_bounds(scene)), box)), mv_side_on=True)
    s.update({"mv_" + name: value for name, value in options.items()})
    sec = float(rough(scene, anim, key_states.unsaved(KIND, s))[0].seconds)
    return {**s, "mv_pace_s": sec}, sec


def rekey(scene, b) -> None:
    from . import camera_path
    if b.enabled and camera_path.built_anim(scene, b) is not None:
        camera_path.rekey(scene)


def shape_changed(scene, anim) -> None:
    """The film got another shape (16:9, 1:1 …) or framing: its built ready-made moves are framed for it."""
    from . import animation, camera_path, steps
    if not isinstance(scene, bpy.types.Scene) or animation._BAKING[0] or scene.fresing.anim_baked != anim.name:
        return
    if any(b.enabled and steps.camera_mode(b) == MODE for b in anim.blocks):
        camera_path.rekey(scene)


def choose(scene, anim, b, move: str, part=None) -> None:
    """Make ``b`` the ready-made move ``move`` (a kind of the core), round or towards ``part`` (an object; None: the
    part it had). A step that was another camera step starts with the move's own settings."""
    if move not in cm.KINDS:
        raise ValueError(f"'{move}' is no ready-made camera move")
    new = b.kind != KIND
    k = cm.KINDS[move]
    typed = not new and not follows_pace(b)
    _DEPTH[0] += 1
    try:
        if new:
            typed = (b.camera_mode not in ("CUT", "MOVE") and b.length_rule == "OWN" and abs(b.duration - 2.0) > 1e-6)
            b.kind = KIND
            b.cam_blend = 0.0
            if b.easing != "SMOOTH":
                b.easing = "SMOOTH"
            b.mv_side_on = False
        if new or b.mv_kind != move:
            b.mv_turn = math.radians(k.turn or 180.0)
        b.mv_kind = move
        if part is not None:
            aim_at(scene, b, part)
    finally:
        _DEPTH[0] -= 1
    if not typed:
        give_length(scene, anim, b)
    rekey(scene, b)


def aim_at(scene, b, ob) -> None:
    """The part the move goes round or towards; None: the whole model. The side is stored: the camera starts where the
    least of the machine stands in the way, and stays on that side when the model changes."""
    with changing(b):
        if ob is None:
            b.aim_uid, b.aim_name, b.mv_side_on = "", "", False
            return
        b.aim_uid = ob.get(build.PROP_UID, ob.name)
        b.aim_name = str(ob.get(build.PROP_NAME, ob.name))
        lo, hi = logic.cached_bounds(scene)
        part = _part_box(scene, b.aim_uid)
        if part is not None:
            b.mv_side = math.radians(cm.facing(cm.Subject(lo, hi), part))
            b.mv_side_on = True


def side_from(scene, b, pos) -> None:
    """The move starts on the side ``pos`` (a view's or a camera's place, world) looks from."""
    part = _part_box(scene, part_uid(b)) if part_uid(b) else None
    lo, hi = logic.cached_bounds(scene)
    mid = part.centre if part is not None else (np.asarray(lo, float) + np.asarray(hi, float)) / 2
    with changing(b):
        b.mv_side = math.radians(cm.side_of(pos, mid))
        b.mv_side_on = True


def side_shown(b) -> float:
    """The side the camera starts on (radians): the user's, else the move's own."""
    if b.mv_side_on:
        return b.mv_side
    return math.radians(_own_side(b.mv_kind))


@lru_cache(maxsize=None)
def _own_side(kind: str) -> float:
    """The side (degrees) the core starts a move on by itself."""
    move = cm.make(cm.Choices(kind=kind), cm.Subject((-1.0, -1.0, -1.0), (1.0, 1.0, 1.0)))
    pos = move.path(np.array([0.5 if kind == "SLIDE" else 0.0]))[0][0]
    return round(cm.side_of(pos, (0.0, 0.0, 0.0)), 3)
