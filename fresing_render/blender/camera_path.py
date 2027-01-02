"""Camera steps that ride along a part, fly a path or keep a part in the middle (task 0087).

The three new modes of the Camera step ("Ride along", "Fly a path", "Watch part") are worked out at Build like the
old ones: the Animation camera gets a key on every frame (animation.py ``_camera_track``). What they need from the
scene - where the ridden or watched part is on every frame of the step - is read once before (``Context``: the frames
are set one by one, as the trail lines do). Nothing runs while the animation plays: plain keys, so it works with
scripts off, in the render queue and in saved projects.

Ride along   the camera keeps its place and view on a part: camera(f) = part(f) @ offset, the offset taken where the
             camera is when the step starts (or from a saved camera, placed with the model as it stands at Build).
             Keep level: the camera follows the part's place and its turn about the vertical, never its tilt.
Fly a path   a smooth curve through points (core/camera_path.Path), flown at an even speed with a ramp up and down;
             it looks ahead, at the model or at a part. The path is shown in the view (a curve object that never
             renders) and kept in the step (``path_points``).
Watch part   the camera stays where it is and turns so the part's middle is in the middle of the picture.

Ready-made   (task 0854b) a move worked out by core/camera_moves.py; its scene side is camera_moves.py.

Every new step glides in from where the camera was over ``cam_blend`` seconds, so it never jumps; after the step the
camera stays where the step left it, and the next step starts from there.
"""

from __future__ import annotations

import math
from contextlib import contextmanager

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from ..core import camera_path as P
from . import build, steps

MODES = ("RIDE", "PATH", "AIM", "READY")          # READY = a ready-made move (task 0854b, camera_moves.py)
CENTRE = "fr_cam_centre"                 # on the scene: the model's centre the Build's camera steps used (task 0192)
MOTION_KEY = "fr_cam_motion_key"         # on the scene: the vessel motion the camera keys were worked out for (0192)
PROP_PATH = "fr_camera_path"            # on the curve object that shows a step's path


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------

def looks_at_part(b) -> bool:
    mode = steps.camera_mode(b)
    if mode == "READY":
        from . import camera_moves
        return bool(camera_moves.part_uid(b))
    return (mode == "AIM" or (mode == "RIDE" and b.ride_look == "PART")
            or (mode == "PATH" and b.path_look == "PART"))


def is_arc(b) -> bool:
    """A Move to step that goes round the machine in an arc (task 0854b)."""
    return steps.camera_mode(b) == "MOVE" and b.cam_arc


def worked_out(b) -> bool:
    """A camera step whose keys need more than the saved cameras: a ``Context``."""
    return steps.camera_mode(b) in MODES or is_arc(b)


def label(b) -> str:
    """The step's name in the list and on the timeline."""
    if b.camera_mode == "RIDE":
        return f"Ride on {b.target_name}" if b.target_name else "Ride along"
    if b.camera_mode == "PATH":
        return "Fly a path"
    return f"Watch {b.aim_name}" if b.aim_name else "Watch a part"


def look_at(pos: Vector, target: Vector) -> Matrix:
    """A camera matrix at ``pos`` looking at ``target``, upright (its picture's top towards +Z)."""
    d = Vector(target) - Vector(pos)
    if d.length < 1e-9:
        d = Vector((0.0, 1.0, 0.0))
    q = d.to_track_quat("-Z", "Y")
    return Matrix.Translation(pos) @ q.to_matrix().to_4x4()


def _rotation(m: Matrix) -> Matrix:
    """The turn of a 4 x 4 matrix as a clean 3 x 3 rotation (scale taken off)."""
    return m.to_quaternion().to_matrix()


# ---------------------------------------------------------------------------
# reading the parts over the frames
# ---------------------------------------------------------------------------

# The previous synchronous Build's samples, never objects or evaluated meshes.
_SAMPLES = {}


class Context:
    """Where the parts the new camera steps ride or watch are, at every frame they need (read once, at Build)."""

    def __init__(self, scene, anim, blocks, uids: dict, centre: Vector, warnings: list, places: dict | None = None,
                 first: int = 1, camera=None, old=None):
        """``places`` (task 0238): world matrices already read in a pass through the frames – name -> (n, 4, 4) from
        frame ``first`` (the re-bake's pass, ``flex.read_steps``); the frames they hold are not set again. Task 0854b:
        ``camera`` = the camera's data the film's keys are for (its sensor, its near and far clip), ``old`` = the
        Context of the last Build: what it measured is taken from it (an option changed, nothing moved)."""
        from . import animation, camera_moves
        self.film = anim.name
        self.shape = camera_moves.Shape(anim, camera) if camera is not None else None
        self.clip = [float(camera.clip_start), float(camera.clip_end)] if camera is not None else [0.1, 100.0]
        self.last = 0                                 # the film's last frame (``animation._camera_track``)
        self.corners: dict[str, np.ndarray] = {}      # the corners of the part's boxes, in its own coordinates
        self._seen = dict(old._seen) if old is not None else {}
        self._shell = old._shell if old is not None else None
        self._moves = old._moves if old is not None else None      # does the film move the machine?
        self._old = old is not None
        self._anim = anim
        self.scene = scene
        self.centre = Vector(centre)
        scene[CENTRE] = [float(v) for v in centre]      # (the re-bake after a sea change takes the keys again, 0192)
        try:
            from . import vessel_motion
            vessel_motion.remember(scene, MOTION_KEY, seabed=False)
        except Exception:
            pass
        self.objects: dict[str, bpy.types.Object] = {}
        self.at_build: dict[str, Matrix] = {}
        self.middle: dict[str, Vector] = {}           # the part's middle, in its own coordinates
        self.mats: dict[str, dict[int, Matrix]] = {}
        frames: dict[str, set] = {}
        for b in blocks:
            mode = steps.camera_mode(b)
            if mode not in MODES:
                continue
            f0, f1 = animation.frame_of(anim, b.start), animation.frame_of(anim, b.start + b.duration)
            span = set(range(f0, max(f1, f0) + 1))
            wanted = []
            if mode == "RIDE":
                wanted.append((b.target_uid, b.target_name, "the part to ride on"))
            if looks_at_part(b):
                wanted.append((b.aim_uid, b.aim_name, "the part to keep in the middle"))
            if camera_moves.far_uid(b):              # task 0854e: a Focus pull's second part
                wanted.append((b.far_uid, b.far_name, "the far part"))
            for uid, name, what in wanted:
                ob = old.objects.get(uid) if old is not None and uid else None
                if ob is None:
                    ob = uids.get(uid) if uid else None
                if ob is None:
                    said = f"'{name}' not found" if uid else f"pick {what}"
                    if mode == "READY" and not camera_moves.pulls(b):
                        said += ": the camera looks at the whole model"
                    warnings.append(f"'{animation.block_label(b)}': {said}")
                    continue
                if mode == "READY" and camera_moves.still(ob):
                    span = {1}                       # (nothing moves it: no frame is read for it)
                self.objects[uid] = ob
                frames.setdefault(uid, set()).update(span)
        for fs in frames.values():
            fs.add(1)                       # frame 1: the model as it stands at Build (the same in the queue)
        if old is not None:                 # task 0854b: what the last Build read is not read again – nor what a longer
            late = animation.is_stale(scene)          # step needs besides: such a film has to be built again anyway
            for uid in list(frames):
                if uid in old.corners and (late or frames[uid] <= set(old.mats.get(uid, ()))):
                    self.mats[uid], self.corners[uid] = old.mats[uid], old.corners[uid]
                    self.middle[uid], self.at_build[uid] = old.middle[uid], old.at_build[uid]
                    del frames[uid]
        self._sample(frames, places or {}, int(first))

    def _sample(self, frames: dict, places: dict, first: int) -> None:
        if not frames:
            return
        scene = self.scene
        # task 0238 (bug hunt 0209 row 20): the frames a pass already read are taken from it – on the demo the re-bake
        # set 4,481 frames here in one call (13 s without a redraw); now its pass reads them a frame per job step
        frames = {uid: set(fs) for uid, fs in frames.items()}
        for uid, fs in frames.items():
            arr = places.get(self.objects[uid].name)
            if arr is None:
                continue
            got = {f for f in fs if 0 <= f - first < len(arr)}
            self.mats[uid] = {f: Matrix(arr[f - first].tolist()) for f in got}
            fs -= got
        need_one = [uid for uid in frames if uid not in self.at_build]
        if (need_one and scene.frame_current == 1 and not scene.frame_subframe
                and not any(frames.values())):
            for uid in need_one:            # (the scene shows frame 1 already: its places as they are)
                self._first(uid)
                self.mats.setdefault(uid, {})
            return
        for uid in need_one:
            frames[uid].add(1)
        from . import animation
        keys = {}
        if animation._BAKING[0] and not places and not self._old and sum(map(len, frames.values())) <= 10000:
            for uid, fs in frames.items():
                ob = self.objects[uid]
                samples = tuple(sorted(fs))
                key = animation._joint_read_key(scene, {ob.name: ob}, set(), first, samples, samples=samples)
                if key is None:
                    continue
                keys[uid] = key
                if uid in _SAMPLES and _SAMPLES[uid][0] == key:
                    self.mats[uid] = {f: m.copy() for f, m in _SAMPLES[uid][1].items()}
                    fs.clear()
        # Always revisit frame one under the same visibility guard for bounds.
        every = sorted(set().union(*frames.values()) | ({1} if need_one else set()))
        with reading(scene, self.objects.values()):
            for f in every:
                scene.frame_set(int(f))
                for uid, fs in frames.items():
                    if f in fs:
                        ob = self.objects[uid]
                        self.mats.setdefault(uid, {})[f] = ob.matrix_world.copy()
                    if f == 1 and uid not in self.at_build:
                        self._first(uid)
        if keys:
            _SAMPLES.clear()
            for uid, key in keys.items():
                _SAMPLES[uid] = key, {f: m.copy() for f, m in self.mats[uid].items()}

    def _first(self, uid: str) -> None:
        """The part as it stands at Build: its place, its middle and the corners of its boxes in its own coordinates."""
        ob = self.objects[uid]
        w = self.at_build[uid] = ob.matrix_world.copy()
        pts = corners_of(ob)
        back = w.inverted_safe()
        self.middle[uid] = back @ Vector(((pts.min(axis=0) + pts.max(axis=0)) / 2).tolist())
        m = np.array(back)
        self.corners[uid] = pts @ m[:3, :3].T + m[:3, 3]

    # ---- a ready-made move (task 0854b) ----

    def seen(self, sid: str, f0: int, f1: int):
        """The machine as the step shows it, measured once per Build (``camera_moves.Seen``): once for all steps of a
        film that moves nothing."""
        from . import camera_moves
        if self._moves is None:
            self._moves = camera_moves.machine_moves(self.scene, self._anim)
        key = (sid, f0, f1) if self._moves else ()
        if key not in self._seen:
            if self._old:                      # its length changed since the Build, which has to be made again anyway:
                was = next((v for k, v in self._seen.items() if k and k[0] == sid), None)     # as that one saw it
                if was is not None:            # (a slider: reading the frames takes 0.5 s each on a big machine)
                    return was
            self._seen[key] = camera_moves._look_at(self.scene, self._anim, f0, f1)
        return self._seen[key]

    def shell(self) -> bool:
        """Is there a workshop or a house round the machine a camera could stand behind?"""
        if self._shell is None:
            from . import cameras
            self._shell = cameras.has_shell(self.scene)
        return self._shell

    def reach(self, places, model) -> None:
        """A camera at ``places`` (n x 3) has to see ``model``: the near and far clip that takes."""
        d = np.linalg.norm(np.asarray(places) - model.centre, axis=1)
        near = np.abs(np.asarray(places) - model.centre) - model.half
        near = np.linalg.norm(np.maximum(near, 0.0), axis=1)
        self.clip[0] = min(self.clip[0], max(1e-3, 0.2 * float(near.min()))) if float(near.min()) > 0 else self.clip[0]
        self.clip[1] = max(self.clip[1], 1.2 * float(d.max() + model.radius))

    def has(self, uid: str) -> bool:
        return uid in self.mats

    def world(self, uid: str, f: int) -> Matrix:
        m = self.mats[uid]
        if f in m:
            return m[f]
        return m[min(m, key=lambda k: abs(k - f))]

    def point(self, uid: str, f: int) -> Vector:
        """The part's middle in the world at frame ``f``."""
        return self.world(uid, f) @ self.middle[uid]


@contextmanager
def reading(scene, needed):
    """While the frames are set one by one to read places: what is only drawn (toolpath, chips, coolant) is not worked
    out; the frame shown comes back at the end."""
    from . import clash
    keep = (scene.frame_current, scene.frame_subframe)
    needed = set(needed)
    shy = [o for o in scene.objects if not o.hide_viewport and o not in needed
           and any(m.type == "NODES" for m in getattr(o, "modifiers", ()))]
    for o in shy:
        o.hide_viewport = True
    try:
        with clash._Guard():
            yield
    finally:
        for o in shy:
            o.hide_viewport = False
        scene.frame_set(keep[0], subframe=keep[1])


def corners_of(ob) -> np.ndarray:
    """The corners of the boxes of the part (or of every part of the subassembly), in the world (n x 3)."""
    obs = [o for o in [ob] + list(ob.children_recursive)
           if o.type == "MESH" and o.data is not None and not o.get(build.PROP_EXCLUDED)]
    if not obs:
        return np.array([tuple(ob.matrix_world.translation)], dtype=float)
    out = []
    for o in obs:
        m = np.array(o.matrix_world)
        out.append(np.array([tuple(c) for c in o.bound_box]) @ m[:3, :3].T + m[:3, 3])
    return np.concatenate(out)


def _middle(ob) -> Vector:
    """The middle of the box round the part (or every part of the subassembly), in the world."""
    pts = corners_of(ob)
    return Vector(((pts.min(axis=0) + pts.max(axis=0)) / 2).tolist())


# ---------------------------------------------------------------------------
# the plan of one step
# ---------------------------------------------------------------------------

def plan(ctx: Context, anim, b, cur, f0: int, f1: int, warnings: list):
    """(state at a frame of the step, state at its end) for a new camera step starting from ``cur`` (a CamState),
    or None when it cannot be done (a warning says why). A ready-made move also gives its last frame."""
    from . import animation, camera_moves
    if steps.camera_mode(b) == camera_moves.MODE:
        return camera_moves.plan(ctx, anim, b, cur, f0, f1, warnings)
    CamState = animation.CamState
    name = animation.block_label(b)
    f1 = max(f1, f0)
    aim = b.aim_uid if looks_at_part(b) else ""
    if looks_at_part(b) and not ctx.has(aim):
        return None                                  # (Context warned: not picked or not found)
    if b.camera_mode == "RIDE" and not ctx.has(b.target_uid):
        return None

    if b.camera_mode == "RIDE":
        uid = b.target_uid
        p0 = ctx.world(uid, f0)
        if b.ride_camera is not None and b.ride_camera.type == "CAMERA":
            base = CamState.of(b.ride_camera)
            offset = ctx.at_build[uid].inverted_safe() @ base.matrix
        else:
            base = cur
            offset = p0.inverted_safe() @ cur.matrix
        start = p0 @ offset
        start_rot = _rotation(start)
        r0_inv = _rotation(p0).transposed()

        def target(f):
            pf = ctx.world(uid, f)
            m = pf @ offset
            pos = m.translation.copy()
            if b.ride_look == "PART":
                pt = ctx.point(aim, f)
                return CamState(look_at(pos, pt), base.lens, base.ortho_scale, max(0.001, (pt - pos).length),
                                base.type)
            if b.ride_level:
                yaw = P.heading(np.array(_rotation(pf) @ r0_inv))
                m = Matrix.Translation(pos) @ (Matrix.Rotation(yaw, 3, "Z") @ start_rot).to_4x4()
            else:
                m = Matrix.Translation(pos) @ _rotation(m).to_4x4()
            return CamState(m, base.lens, base.ortho_scale, base.focus, base.type)

    elif b.camera_mode == "AIM":
        pos = cur.matrix.translation.copy()

        def target(f):
            pt = ctx.point(aim, f)
            return CamState(look_at(pos, pt), cur.lens, cur.ortho_scale, max(0.001, (pt - pos).length), cur.type)

    else:                                                        # PATH
        pts = [tuple(p.co) for p in b.path_points]
        if b.path_from_here:
            pts = [tuple(cur.matrix.translation)] + pts
        try:
            path = P.Path(pts, closed=b.path_closed, round_ends=b.path_round)
        except ValueError:
            warnings.append(f"'{name}': the path needs at least "
                            f"{'one point' if b.path_from_here else 'two points'} (Make path from saved cameras, "
                            "or Add this view)")
            return None
        up, down = P.ramp_shares(b.easing, b.ramp, b.duration)
        span = max(1, f1 - f0)
        lens_at, roll_at = along_path(b, path, cur.lens, pts)

        def target(f):
            s = P.ramped((f - f0) / span, up, down) * path.length
            pos = Vector(path.point(s).tolist())
            if b.path_look == "PART":
                pt = ctx.point(aim, f)
            elif b.path_look == "MODEL":
                pt = ctx.centre
            else:
                pt = pos + Vector(path.direction(s).tolist())
            focus = cur.focus if b.path_look == "AHEAD" else max(0.001, (pt - pos).length)
            m = look_at(pos, pt)
            r = roll_at(s)
            if r:
                m = m @ Matrix.Rotation(r, 4, "Z")
            return CamState(m, lens_at(s), cur.ortho_scale, focus, cur.type)

    fps = animation.fps_of(anim)
    nb = int(round(max(0.0, b.cam_blend) * fps))
    first = target(f0)

    def at(f):
        st = target(f)
        if nb > 0 and f < f0 + nb:
            return glide(cur, first, st, 1.0 - animation.ease("SMOOTH", (f - f0) / nb))
        return st

    return at, at(f1)


def along_path(b, path, lens0: float, pts=None):
    """(lens at s, roll at s) of a Fly a path step along ``path`` (s = metres along it; task 0551d): each point's own
    lens and roll (``FRCamPathPoint``), blended between the points – the lens by its field of view, as a zoom. A point
    without a lens takes its neighbours'; no point with one: ``lens0`` all the way (as before 0551d). ``pts``: the
    points ``path`` was made from (with the camera's place first when the path starts where the camera is – that
    point takes ``lens0`` and stands upright)."""
    own = [(float(p.lens), float(p.roll)) for p in b.path_points]
    if not any(ln > 0.0 or r for ln, r in own):
        return (lambda s: lens0), (lambda s: 0.0)
    if pts is None:
        pts = [tuple(p.co) for p in b.path_points]
    if len(pts) == len(own) + 1:
        own = [(float(lens0), 0.0)] + own
    keep, last = [], None                         # the points as Path kept them (one on the point before dropped)
    for co, p in zip(pts, own):
        co = np.asarray(co, dtype=float)
        if last is None or np.linalg.norm(co - last) > P.SAME:
            keep.append(p)
            last = co
    keep = keep[:len(path.points)]                # (a closed path's last point on its first)
    at = list(path.at_point[:len(keep)])
    if path.closed:
        keep, at = keep + [keep[0]], at + [path.length]
    fov = [math.atan(18.0 / ln) if ln > 0.0 else None for ln, _r in keep]
    have = [i for i, v in enumerate(fov) if v is not None]
    if not have:
        fov = [math.atan(18.0 / lens0)] * len(keep)
    else:
        for i, v in enumerate(fov):               # a point without a lens: between the nearest ones that have one
            if v is None:
                lo = max((k for k in have if k < i), default=None)
                hi = min((k for k in have if k > i), default=None)
                if lo is None or hi is None:
                    fov[i] = fov[lo if hi is None else hi]
                else:
                    fov[i] = fov[lo] + (fov[hi] - fov[lo]) * (at[i] - at[lo]) / max(1e-9, at[hi] - at[lo])
    rolls = [r for _ln, r in keep]
    for i in range(1, len(rolls)):                # the shorter way round from one point's roll to the next
        d = (rolls[i] - rolls[i - 1] + math.pi) % (2 * math.pi) - math.pi
        rolls[i] = rolls[i - 1] + d
    xs = np.asarray(at, dtype=float)
    fv, rl = np.asarray(fov, dtype=float), np.asarray(rolls, dtype=float)

    def lens_at(s):
        return 18.0 / math.tan(float(np.interp(s, xs, fv)))

    def roll_at(s):
        return float(np.interp(s, xs, rl))
    return lens_at, roll_at


def roll_of(m: Matrix) -> float:
    """How far a camera matrix is turned about its own view, against the upright view the same way (radians; task
    0551d: what a point of a curve keeps)."""
    r = m.to_3x3().normalized()
    d = -Vector(r.col[2])
    up = look_at(Vector((0.0, 0.0, 0.0)), d).to_3x3()
    y = up.transposed() @ Vector(r.col[1])
    return math.atan2(-y.x, y.y)


def glide(cur, first, st, k: float):
    """``st`` with ``k`` (1 … 0) of the difference between where the camera was (``cur``) and where the step starts
    (``first``) added: at the step's first frame exactly ``cur``, then the difference fades away. A step that starts
    where the camera is moves exactly as it would without the blend (a ride stays on its part)."""
    from . import animation
    la, ra, _ = cur.matrix.decompose()
    lf, rf, _ = first.matrix.decompose()
    ls, rs, _ = st.matrix.decompose()
    loc = ls + (la - lf) * k
    delta = rf.rotation_difference(ra)                 # first @ delta = cur (in the camera's own frame)
    rot = rs @ Quaternion().slerp(delta, k)
    m = Matrix.Translation(loc) @ rot.to_matrix().to_4x4()
    fa, ff, fs = (math.atan(18.0 / x.lens) for x in (cur, first, st))
    lens = 18.0 / math.tan(fs + (fa - ff) * k)
    return animation.CamState(m, lens, st.ortho_scale + (cur.ortho_scale - first.ortho_scale) * k,
                              max(0.001, st.focus + (cur.focus - first.focus) * k), cur.type if k >= 1.0 else st.type,
                              animation.mix_stops(st, cur, k))


# ---------------------------------------------------------------------------
# the path shown in the view
# ---------------------------------------------------------------------------

def show_path(scene, b) -> bpy.types.Object | None:
    """Make (or update) the curve that shows a Fly a path step's path in the view; it never renders."""
    from . import cameras
    pts = [tuple(p.co) for p in b.path_points]
    ob = b.path_obj
    if not pts:
        if ob is not None:
            remove_path(b)
        return None
    closed = False
    try:
        if len(P.clean(pts)) > 1:
            path = P.Path(pts, closed=b.path_closed, round_ends=b.path_round)
            closed = path.closed                  # task 0551d: Blender's own cyclic spline, the loop drawn closed
            line = path.dense[:-1:8].tolist() if closed else path.dense[::8].tolist() + [pts[-1]]
        else:
            line = pts
    except ValueError:
        line = pts
    if ob is None or ob.name not in bpy.data.objects or ob.type != "CURVE":
        cu = bpy.data.curves.new("Camera path", "CURVE")
        cu.dimensions = "3D"
        ob = bpy.data.objects.new("Camera path", cu)
        ob[PROP_PATH] = True
        ob["fr_helper"] = True
        b.path_obj = ob
    col = cameras.collection(scene)
    if ob.name not in col.objects:
        col.objects.link(ob)
    cu = ob.data
    cu.splines.clear()
    sp = cu.splines.new("POLY")
    sp.points.add(len(line) - 1)
    sp.points.foreach_set("co", [c for p in line for c in (p[0], p[1], p[2], 1.0)])
    sp.use_cyclic_u = closed
    ob.matrix_world = Matrix.Identity(4)
    ob.hide_render = True
    ob.hide_select = True
    ob.show_in_front = True
    return ob


def remove_path(b) -> None:
    ob = b.path_obj
    b.path_obj = None
    if ob is not None and ob.name in bpy.data.objects:
        cu = ob.data
        bpy.data.objects.remove(ob)
        if cu is not None and cu.users == 0:
            bpy.data.curves.remove(cu)


def copy_path(scene, src, dst) -> None:
    """A duplicated step gets its own copy of the points and its own line in the view."""
    dst.path_obj = None
    dst.path_points.clear()
    for p in src.path_points:
        q = dst.path_points.add()
        q.co, q.lens, q.roll = p.co, p.lens, p.roll       # (task 0854d: the zoom and the roll of a curve too)
    show_path(scene, dst)


def tidy_paths(scene) -> None:
    """Remove path curves no step uses any more (a step was deleted or changed mode)."""
    used = {b.path_obj for a in scene.fresing.animations for b in a.blocks
            if b.kind == "CAMERA" and b.camera_mode == "PATH" and b.path_obj is not None}
    for ob in [o for o in bpy.data.objects if o.get(PROP_PATH) and o not in used]:
        cu = ob.data
        bpy.data.objects.remove(ob)
        if cu is not None and cu.users == 0:
            bpy.data.curves.remove(cu)


def view_point(context) -> Vector | None:
    """Where the 3D view looks from (the camera's place when the view looks through a camera)."""
    space = getattr(context, "space_data", None)
    r3d = getattr(space, "region_3d", None) if space is not None and space.type == "VIEW_3D" else None
    if r3d is None:
        for area in getattr(context.screen, "areas", []) if context.screen else []:
            if area.type == "VIEW_3D":
                r3d = area.spaces.active.region_3d
                break
    if r3d is None:
        return None
    if r3d.view_perspective == "CAMERA" and context.scene.camera is not None:
        return context.scene.camera.matrix_world.translation.copy()
    return r3d.view_matrix.inverted().translation.copy()


def from_cameras(scene) -> list:
    """The places of the saved cameras (5 Scene & Render), in their order."""
    from . import cameras
    return [tuple(c.matrix_world.translation) for c in cameras.fr_cameras(scene) if not c.get("fr_anim_camera")]


def angle_between(a: Matrix, b: Matrix) -> float:
    """Degrees between two rotations (for tests and the PC check)."""
    qa = np.array(tuple(a.to_quaternion()), dtype=float)
    qb = np.array(tuple(b.to_quaternion()), dtype=float)
    qa, qb = qa / np.linalg.norm(qa), qb / np.linalg.norm(qb)
    chord = min(np.linalg.norm(qa - qb), np.linalg.norm(qa + qb))     # exact also for tiny angles (acos is not)
    return math.degrees(4 * math.asin(min(1.0, chord / 2)))


# ---------------------------------------------------------------------------
# task 0528: the path as a curve you edit – the built camera follows at once; a keyed camera made into a curve
# ---------------------------------------------------------------------------

def built_anim(scene, b):
    """The built animation when ``b`` is one of its steps, else None."""
    s = scene.fresing
    anim = s.animations.get(s.anim_baked) if s.anim_baked else None
    if anim is None:
        return None
    return anim if any(x == b for x in anim.blocks) else None


def rekey(scene, arc: bool = False) -> list | None:
    """Work the built animation's camera keys out again from its steps as they are now (a path point moved, added or
    taken off): the camera follows at once, without a new Build. Keys the user changed by hand stay named as such
    (0493's rule, as the re-bake after a sea change). Returns Build's warnings of the camera steps, or None when
    nothing is built (or nothing to re-key). ``arc``: a Move to step was an arc until now."""
    from . import animation, rebake
    if not scene.fresing.anim_baked or not (rebake.moving_cameras(scene) or arc):
        return None
    try:
        mine = set(animation.edited_keys(scene))
    except Exception:  # noqa: BLE001
        mine = set()
    from . import camera_moves
    warnings = rebake.cameras(scene, always=arc,
                              old=camera_moves.kept(scene, scene.fresing.animations[scene.fresing.anim_baked]))
    animation.refresh_prints(scene, skip=mine)
    _show_frame(scene)
    return warnings


def _show_frame(scene) -> None:
    """Put the Animation camera where its new keys have it at the frame shown (no scene update over every part)."""
    from mathutils import Quaternion

    from . import rebake
    cam = rebake._anim_camera()
    if cam is None:
        return
    f = scene.frame_current + scene.frame_subframe
    loc = rebake._fcurve_values(cam, "location", 3, f)
    rot = rebake._fcurve_values(cam, "rotation_quaternion", 4, f)
    if loc is not None and rot is not None:
        cam.location = loc
        cam.rotation_quaternion = Quaternion(rot).normalized()
    lens = rebake._fcurve_values(cam.data, "lens", 1, f)
    if lens:
        cam.data.lens = lens[0]
    for path in ("focus_distance", "aperture_fstop"):          # task 0854e: a Focus pull keys both
        v = rebake._fcurve_values(cam.data, "dof." + path, 1, f)
        if v:
            setattr(cam.data.dof, path, v[0])


def changed(scene, b) -> None:
    """The step's points changed: its line in the view and the built camera follow."""
    show_path(scene, b)
    if built_anim(scene, b) is not None:
        rekey(scene)


def snapshot(b) -> list:
    return [tuple(p.co) for p in b.path_points]


def restore(scene, b, pts: list) -> None:
    b.path_points.clear()
    for p in pts:
        b.path_points.add().co = p
    changed(scene, b)


def move_point(scene, b, k: int, p, follow: bool = True) -> None:
    """Point ``k`` of the path to ``p`` (world m); ``follow`` False: the line only (the camera at the mouse's release)."""
    b.path_points[k].co = tuple(p)
    if follow:
        changed(scene, b)
    else:
        show_path(scene, b)


def insert_point(scene, b, k: int, p) -> int:
    """A new point ``p`` put in as point ``k`` (0 … n); returns ``k``."""
    b.path_points.add().co = tuple(p)
    n = len(b.path_points)
    k = min(max(0, int(k)), n - 1)
    b.path_points.move(n - 1, k)
    changed(scene, b)
    return k


def remove_point(scene, b, k: int) -> None:
    b.path_points.remove(int(k))
    changed(scene, b)


def line_points(b, cur=None) -> np.ndarray:
    """The smooth line the camera flies, as drawn (N x 3): through the step's points (and the camera's place at the
    step's start when the path starts where the camera is and ``cur`` is given)."""
    pts = [tuple(p.co) for p in b.path_points]
    if cur is not None and b.path_from_here:
        pts = [tuple(cur)] + pts
    try:
        return P.Path(pts, samples=24, closed=b.path_closed, round_ends=b.path_round).dense
    except ValueError:
        return np.asarray(pts, dtype=float).reshape(-1, 3)


def keyed_places(scene, anim, b) -> np.ndarray:
    """Where the built Animation camera is (world m) at every frame of step ``b``, read from its keys."""
    return keyed_views(scene, anim, b)[0]


def keyed_views(scene, anim, b) -> tuple[np.ndarray, list, list]:
    """(places N x 3, lens per frame in mm, roll per frame in radians – ``roll_of``) of the built Animation camera at
    every frame of step ``b``, read from its keys (task 0551d: a curve keeps the zoom and the roll)."""
    from . import animation, rebake
    cam = rebake._anim_camera()
    if cam is None:
        return np.zeros((0, 3)), [], []
    f0, f1 = animation.frame_of(anim, b.start), animation.frame_of(anim, b.start + b.duration)
    out, lens, rolls = [], [], []
    from . import camera_moves
    blocks = rebake._camera_blocks(scene)[1]
    still = {}                                        # task 0854e: the shake is no roll of the way: taken off again
    for x, a0, a1, loop in camera_moves.shake_spans(anim, blocks, int(scene.frame_end)):
        if x == b:
            still = dict(zip(range(a0, a1 + 1), camera_moves.shake_angles(anim, x, a0, a1, loop)))
    for f in range(f0, max(f1, f0) + 1):
        v = rebake._fcurve_values(cam, "location", 3, f)
        if v is None:
            return np.zeros((0, 3)), [], []
        q = rebake._fcurve_values(cam, "rotation_quaternion", 4, f)
        ln = rebake._fcurve_values(cam.data, "lens", 1, f)
        out.append(v)
        lens.append(float(ln[0]) if ln else float(cam.data.lens))
        if q is not None and f in still and still[f].any():
            q = _unshaken(q, still[f])
        rolls.append(roll_of(Quaternion(q).normalized().to_matrix().to_4x4()) if q is not None else 0.0)
    return np.asarray(out, dtype=float), lens, rolls


def _unshaken(q, a):
    """The rotation (w, x, y, z) of a camera before the small shake ``a`` was laid on it (task 0854e)."""
    from ..core import camera_moves as cm
    turn = Matrix(cm.shaken(np.eye(4)[None], np.asarray(a)[None])[0].tolist())       # (in the camera's own frame)
    return (Quaternion(q).normalized().to_matrix().to_4x4() @ turn.inverted()).to_quaternion()


CURVE_LOOK = {"MOVE": "MODEL", "ORBIT": "MODEL", "RIDE": "AHEAD", "PATH": None}


def _turn(a: float, b: float) -> float:
    return abs((a - b + math.pi) % (2 * math.pi) - math.pi)


def _turned(r: float) -> float:
    return (r + math.pi) % (2 * math.pi) - math.pi


def make_curve(scene, anim, b) -> tuple[int, float, str, dict]:
    """Make camera step ``b`` of the built animation a Fly a path step whose path runs through a few points fitted to
    where its keys take the camera (``core.camera_path.fit_index``). Task 0551d: each point keeps the lens and the roll
    the camera had there (a Move to step that zooms or rolls keeps it), and a camera that goes round and ends where it
    started (an orbit of a whole turn) makes a Closed loop. Task 0854d: a camera that goes round in an arc (an orbit, a
    ride on a swinging boom) gets a point every 30 degrees and ends that go on round (``path_round``). Returns (points, largest distance from the keyed places in
    m, the Look it got, {"lens": largest lens difference in mm, "roll": largest roll difference in degrees – None when
    the old camera did not zoom / roll –, "closed": bool}, measured at the same place on the curve as the distance).
    Raises ValueError with a plain reason."""
    if b.kind != "CAMERA" or b.camera_mode in ("CUT", "AIM"):          # (a ready-made move: task 0854d)
        raise ValueError("only a camera step that travels (Move to, Orbit, Ride along, Fly a path) can be made a curve")
    if scene.fresing.anim_baked != anim.name:
        raise ValueError(f"build '{anim.name}' first: the curve is fitted to where its camera goes")
    places, lens, rolls = keyed_views(scene, anim, b)
    if len(places) < 2:
        raise ValueError("the Animation camera has no keys in this step: build the animation first")
    arc = P.arc_places(places)
    if arc is not None:
        points, at = arc
        # (a turn that stops a degree short of a whole one is no loop: closing it would squeeze its last piece)
        closed = P.is_loop(places, tolerance=1e-3 * float(np.max(np.linalg.norm(places - places[0], axis=1))))
        if closed:
            points[-1] = points[0]
        worst = float(P.deviation(points, places, closed=closed, round_ends=True).max())
    else:
        closed = P.is_loop(places)
        try:
            at, worst = P.fit_index(places, closed=closed)
        except ValueError:
            raise ValueError("the camera does not travel in this step: there is no path to make a curve of") from None
        points = places[at]
    frames = np.arange(len(places))
    lens_of, roll_there = np.interp(at, frames, lens), np.interp(at, frames, np.unwrap(rolls))
    mode = b.camera_mode
    if mode == "RIDE" and b.ride_look == "PART":
        look = "PART"                             # (the part it keeps in the middle stays picked)
    else:
        look = CURVE_LOOK.get(mode) or b.path_look
    zooms = max(lens) - min(lens) > 1e-3
    rolls_any = max(abs(r) for r in rolls) > 1e-4   # (an upright camera stays exactly upright)
    b.path_points.clear()
    for co, ln, r in zip(points, lens_of, roll_there):
        p = b.path_points.add()
        p.co = tuple(co)
        p.lens = ln if zooms else 0.0             # (one lens all the way: the camera's own, as before)
        p.roll = _turned(r) if rolls_any else 0.0
    b.camera_mode = "PATH"
    b.path_round = arc is not None
    b.path_look = look
    b.path_from_here = False                      # (its first point is where the camera is when the step starts)
    b.cam_blend = 0.0
    if b.path_closed != closed:
        b["path_closed"] = closed                 # (no update: ``changed`` below draws and re-keys once)
    changed(scene, b)
    # the zoom and the roll measured as the distance is: the old camera's against the curve's at the same place on it
    pts = [tuple(p.co) for p in b.path_points]
    path = P.Path(pts, closed=closed, round_ends=b.path_round)
    lens_at, roll_at = along_path(b, path, lens[0], pts)
    at = [path.locate(q) for q in places]
    if closed and len(at) > 1:
        at[-1] = path.length                      # (the last place is the first again: the end of the loop)
    info = {"closed": closed,
            "lens": max(abs(lens_at(x) - ln) for x, ln in zip(at, lens)) if zooms else None,
            "roll": math.degrees(max(_turn(roll_at(x), r) for x, r in zip(at, rolls))) if rolls_any else None}
    return len(points), worst, look, info
