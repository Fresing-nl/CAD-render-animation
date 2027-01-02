"""Drives in the project (task 0846c): anything with one top object goes along a path over the ground.

The rules are ``core/drive.py`` (paths, pieces, dots), ``core/drive_plan.py`` (where it really is at every frame) and
``core/drive_edit.py`` (stops, dots, lying on uneven ground); this module joins them to the scene:

``FRDrive`` (``scene.fresing.drives``)
    the user's work: which thing, the path (``data`` = the core's plain data as JSON), its speed and turning circle, which
    side is its front, how it follows the ground. ``measured`` (where its feet are, its size) is worked out again.
The thing (``measure``)
    a whole model, a prop or an unlocked subassembly; the point that follows the path is the middle of its feet.
The ground (``Underfoot``)
    ``ground_drag.Ground`` walked along the way: every stretch looks from a little above the one before, so it goes up a
    ramp and stays under a bridge. Everything that drives is left out.
Build (``prepare``, ``bake``, ``cleared``: the hooks of ``steps/drive.py``)
    the plan at the animation's frame rate gives the step its length; the thing's own place gets a key at every frame.
    Nothing runs in Python while it plays. Where it stood before is kept in its drive (``home``) and comes back with Stop.

For other lanes (``tasks/0846/APP-API.md``): ``MODELS`` (a model with the item's own numbers), ``SURFACES`` (another
ground: the sea), ``BAKE_HOOKS`` (what else a kind keys: wheels, a bow wave), ``joint_keys`` (a joint keyed at every frame).
"""

from __future__ import annotations

import importlib
import json
import math
import os
import re

import bpy
import numpy as np
from mathutils import Matrix

from ..core import drive as D
from ..core import drive_edit as E
from ..core import drive_models, drive_plan, drive_take
from . import build

LEAN, UPRIGHT, LEVEL = "LEAN", "UPRIGHT", "LEVEL"
STEP = 0.1                          # m between two looks at the ground …
MOST = 4000                         # … and at most so many along one way
LOOK = 0.5                          # m: a stretch walked from one height
FLOATS = 1.0                        # m: a thing this far over the ground hangs or flies: it keeps its height
KERB = 0.25                         # m: a step higher than this is said
SPEED = 1.5                         # m/s: a new drive

MADE_FROM: list = []                # fn(item) -> what else its plan hangs on (task 0889c: how the drives before it left the wheels)
MODELS: dict = {}                   # kind -> fn(item, drive): a model with the item's own numbers (default: the core's)
SURFACES: dict = {}                 # kind -> fn(scene, item): what it moves over (default: ``Underfoot``)
BAKE_HOOKS: dict = {}               # kind -> [fn(k, b, item, ob, track, f0)]: called after the thing's own keys
                                    # (kind "*": of every kind)
SPEEDS: dict = {}                   # kind -> m/s of a new drive, or fn(scene, thing, drive) -> m/s
PROBLEMS: dict = {}                 # kind -> fn(scene, item) -> why it cannot drive, or "" (task 0843b)
CARRIED: set = set()                # kinds whose thing gets no keys of its own: something else carries it (task 0843b: a vessel's rig)
BEFORE: dict = {}                   # kind -> fn(scene, thing, preset): before a thing drives as this kind (task 0843b: it becomes a vessel)
TRACKS: list = []                   # [fn(scene, item, fps, ground or None) -> Track or None]: a drive that is planned elsewhere (task 0879b)
CLEARED: list = []                  # [fn(scene)]: a film's keys came off
PLACES: list = []                   # [fn(item, track, surface, z) -> (places, notes) or None]: a thing that stands on the
                                    # ground in its own way (task 0868a: a machine on track sets)
MEASURES: list = []                 # [fn(scene, item, ob) -> {"front", "ref", "foot"} in its own coordinates, or None]
                                    # (with "gap": how high it goes over what it moves on – nothing is measured then)
DRIVEN: list = []                   # fn() -> names of more things a built animation carries along (a load, a ship; task 0889c)
NEW: dict = {}                      # kind -> fn(scene, thing, drive): a new path before it is kept (task 0889c)
NOT_GROUND: list = []               # [fn(scene) -> objects that never are ground] (task 0889c: a transporter and its load)

MOVES: list = []                    # [fn(scene) -> names]: what goes along with a thing that drives, so it is no ground (task 0884c)
GROUNDS: list = []                  # [fn(scene, item) -> ground_drag.Ground or None]: another ground for one path (task 0884j: up the ramps of a trailer)
GONE: list = []                     # [fn(scene, item)]: this drive is about to be removed (task 0884c: the strip of the room it needs)
REFUSES: list = []                  # [fn(scene, ob, item, k, b, f0, f1) -> ""]: why a thing cannot drive then, in words (task 0884j: its tail lift is on the ground); by
                                    # hand: item, k and b are None
BAKED: list = []                    # [fn(k)]: every drive of the film has its keys (task 0884c: the trailers, as time goes)
CLEARED: list = []                  # [fn(scene)]: a built animation came off (task 0884c: trailers go back too)
PICK: dict = {"drive": "", "id": None}     # the picked dot: ("point", piece, point) | ("speed" / "heading", piece, dot)
_PLANS: dict = {}                   # name -> (what it was made from, Track)
_READY: dict = {}                   # step name in the running Build -> (item, Track)
_DRIVES: dict = {}                  # data text -> Drive (the last few)
STATS: dict = {}
SAID = [""]                         # why the last typed value was not taken (the panel says it)


# ----------------------------------------------------------------------------------------------------- the kinds

def _load_kinds() -> None:
    """Every ``core/drive_*.py`` / ``core/vehicle_*.py`` that registers a model is known to the panel and to a saved drive."""
    from .. import core
    folder = os.path.dirname(os.path.abspath(core.__file__))
    for entry in sorted(os.listdir(folder)):
        if not re.match(r"(drive|vehicle)_\w+\.py$", entry):
            continue
        try:
            with open(os.path.join(folder, entry), encoding="utf-8") as f:
                if "drive_models.register(" not in f.read():
                    continue
            importlib.import_module(f"{core.__name__}.{entry[:-3]}")
        except Exception as exc:  # noqa: BLE001 - one kind less, the others drive
            print(f"Fresing Render: the vehicles of {entry} could not be loaded:", exc)


def _glide(item, drive):
    """A thing without wheels has no top speed: it goes as fast as its drive asks."""
    got = measured(item)
    top = max([float(item.speed), 0.05] + [float(p.speed_keys[:, 1].max()) for p in drive.pieces
                                            if p.speed_keys is not None])
    m = drive_models.Glide(top=top, back=top, radius=max(float(item.radius), 0.05), acc=0.8, dec=1.2,
                           length=max(got["size"][0], 0.1))
    m.name = "thing"
    return m


MODELS["glide"] = _glide


def says_kind(scene, ob) -> str:
    """The kind of a thing that says itself how it drives (task 0868a: a machine on track sets), or ""."""
    return next((q["kind"] for q in (fn(scene, None, ob) for fn in MEASURES) if q and q.get("kind")), "")


def model_of(item, drive=None):
    """The vehicle of an item; ``drive``: a changed copy that is not written yet (its speeds count)."""
    d = drive or read(item)
    if d.kind in MODELS:
        return MODELS[d.kind](item, d)
    return drive_models.make(d.kind, d.preset)


# ------------------------------------------------------------------------------------------------- the items

def items(scene):
    return scene.fresing.drives


def get(scene, name: str):
    i = items(scene).find(name) if name else -1
    return items(scene)[i] if i >= 0 else None


def active(scene):
    s = scene.fresing
    return s.drives[s.drives_index] if 0 <= s.drives_index < len(s.drives) else None


def thing_of(scene, item):
    """What it moves, or None when it is gone from the scene (the pointer alone keeps a deleted object alive)."""
    ob = item.thing
    try:
        return ob if ob is not None and scene.objects.get(ob.name) == ob else None
    except ReferenceError:
        return None


def drive_of(scene, ob):
    """The drive of an object or of what it hangs on."""
    if ob is None or not len(items(scene)):
        return None
    mine = {it.thing.name: it for it in reversed(items(scene)) if it.thing is not None}
    seen = 0
    for up in (build.logical_parent, lambda o: o.parent):
        p = ob
        while p is not None and seen < 400:
            if p.name in mine:
                return mine[p.name]
            p, seen = up(p), seen + 1
    return None


def read(item) -> D.Drive:
    """The drive of an item. ValueError in words when its data cannot be read."""
    got = _DRIVES.get(item.data)
    if got is None:
        try:
            data = json.loads(item.data or "null")
        except ValueError:
            data = None
        got = D.from_data(data)
        if len(_DRIVES) > 40:
            _DRIVES.clear()
        _DRIVES[item.data] = got
    return got


def write(scene, item, drive: D.Drive) -> None:
    """The changed drive is the project's now; its steps get its new length. (No undo step: the caller's.)"""
    text = json.dumps(D.to_data(drive), separators=(",", ":"))
    if text != item.data:
        item.data = text
        changed(scene, item)


def changed(scene, item) -> None:
    """Something of a drive changed: the steps that play it get its length, a built animation is out of date."""
    from . import animation
    for a in scene.fresing.animations:
        for b in a.blocks:
            if b.kind == "DRIVE" and b.drive == item.name:
                retime(scene, a, b)
                animation.timing_changed(scene, b)


def retime(scene, a, b) -> None:
    from . import animation
    item = get(scene, b.drive)
    if item is None:
        return
    try:
        seconds = track_of(scene, item, animation.fps_of(a)).seconds
    except (ValueError, RuntimeError):
        return
    if abs(b.duration - seconds) > 1e-4:
        b.duration = seconds


# ------------------------------------------------------------------------------------------------- the thing

EMPTY = {"ref": (0.0, 0.0, 0.0), "up": (0.0, 0.0, 1.0), "size": (1.0, 1.0, 1.0), "box": (0.0, 0.0), "foot": (0.4, 0.4),
         "gap": 0.0}


def measured(item) -> dict:
    """Its numbers in metres, its front ahead: ``ref`` (the middle of its feet) and ``up`` in its own coordinates, ``size``
    (length, width, height), ``box`` = the middle of that size from the feet's, ``foot`` = half the feet's length and
    width, ``gap`` over the ground."""
    try:
        got = json.loads(item.measured) if item.measured else {}
    except ValueError:
        got = {}
    out = dict(EMPTY)
    for k, plain in EMPTY.items() if isinstance(got, dict) else ():
        v = got.get(k)
        if _numbers(v, np.size(plain) if k != "gap" else 0):
            out[k] = v
    return out


def _numbers(v, n: int) -> bool:
    """``v`` is a list of ``n`` finite numbers (``n`` 0: one number) – what a damaged project may not hold."""
    one = [v] if n == 0 else v
    return isinstance(one, list) and (n == 0 or len(one) == n) and all(
        isinstance(q, (int, float)) and not isinstance(q, bool) and math.isfinite(q) for q in one)


def _axes(W) -> tuple:
    """(rotation, sizes) of a world matrix: its turn without its scale."""
    A = np.array(W, float)[:3, :3]
    n = np.linalg.norm(A, axis=0)
    n = np.where(n > 1e-12, n, 1.0)
    return A / n, n


def _level(front, up) -> tuple:
    """``front`` square to ``up``, both of length 1 (own coordinates)."""
    up = np.asarray(up, float) / (np.linalg.norm(up) or 1.0)
    f = np.asarray(front, float) - up * float(np.dot(front, up))
    if np.linalg.norm(f) < 1e-3:
        e = np.eye(3)[int(np.argmin(np.abs(up)))]
        f = e - up * float(e @ up)
    return f / np.linalg.norm(f), up


def measure(scene, item, front=None, ground=None) -> None:
    """Look at the thing as it stands now (not while a built animation moves it): its feet, its size, its front (its longest
    side when nothing was chosen), the gap under it. RuntimeError in words when it shows nothing."""
    from . import ground_drag as GD
    ob = thing_of(scene, item)
    if ob is None:
        raise RuntimeError(f"'{item.name}' has nothing to move: select a thing and press Use selected")
    th = GD.Thing(scene, [ob])
    W = np.array(ob.matrix_world, float)
    R, _s = _axes(W)
    own = (th.U @ R).T                                  # body (upright) directions -> own ones
    up = own[:, 2]
    shapes = np.array([s[1] for s in th.shapes], float)
    lo, hi = np.array([s[2] for s in th.shapes], float), np.array([s[3] for s in th.shapes], float)
    mid, half = (lo + hi) / 2, (hi - lo) / 2

    def spread(F):                                      # F: world -> front, left, up
        M = F @ shapes[:, :3, :3]
        c = np.einsum("nij,nj->ni", M, mid) + shapes[:, :3, 3] @ F.T
        h = np.einsum("nij,nj->ni", np.abs(M), half)
        return (c - h).min(0), (c + h).max(0)

    def frame(f):
        return np.stack([f, np.cross(up, f), up]) @ R.T
    own_feet = next((q for q in (fn(scene, item, ob) for fn in MEASURES) if q is not None), None)    # task 0868a
    chosen = front if front is not None else item.front
    if own_feet is not None:
        chosen = own_feet["front"]
    if np.linalg.norm(chosen) > 0.5:
        f, up = _level(chosen, up)
    else:
        side = [_level(np.eye(3)[a], up)[0] for a in np.argsort(np.round(np.abs(up), 3), kind="stable")[:2]]
        long = [np.ptp(np.stack(spread(frame(q))), axis=0)[0] for q in side]
        f = side[1] if long[1] > long[0] * 1.02 else side[0]
    F = frame(f)
    a, b = spread(F)
    B = np.linalg.inv(th.B)
    feet = np.c_[th.under.pts[th.under.feet], np.ones(int(th.under.feet.sum()))] @ B.T
    q = feet[:, :3] @ F.T
    c = (q.min(0) + q.max(0)) / 2
    c[2] = q[:, 2].min()
    ref_w = F.T @ c
    ref = np.linalg.inv(W) @ np.array([*ref_w, 1.0])
    foot = np.maximum(np.ptp(q[:, :2], axis=0) / 2, 0.02)
    if own_feet is not None:
        ref = np.array([*own_feet["ref"], 1.0], float)
        ref_w, foot = (W @ ref)[:3], np.maximum(np.array(own_feet["foot"], float), 0.02)
        c = F @ ref_w
    if own_feet is not None and "gap" in own_feet:
        gap = float(own_feet["gap"])
    else:
        ground = ground or _ground(scene, item)
        z, _who = ground.under(ref_w[None, :2], ref_w[2] + _climb(b[2] - a[2]))
        gap = float(ref_w[2] - z[0])
    got = {"ref": ref[:3], "up": up, "size": b - a, "box": ((a + b) / 2 - c)[:2], "foot": foot, "gap": [gap]}
    out = {k: [round(float(v), 6) for v in np.ravel(w)] for k, w in got.items()}
    out["gap"] = out["gap"][0]
    item.front = f
    item.measured = json.dumps(out)


OUT = 0.25                          # m between two looks from the middle of a thing out to its feet
UPHILL = 0.35                       # m the ground may rise between two of them


def _climb(height: float) -> float:
    """How high a step it looks up: half its own height, 15 cm to 1 m – it drives round a table, not onto it."""
    return min(max(0.5 * height, 0.15), 1.0)


def standing(item, W) -> np.ndarray:
    """(4, 4) from the thing's own coordinates to where it stands: x ahead, y left, z up, 0 at the middle of its feet.
    ``W`` = any world matrix of it (only its scale counts; a mirrored thing has its left on the other hand)."""
    m = measured(item)
    f, up = _level(item.front, m["up"])
    N = np.eye(4)
    left = np.cross(up, f) * (-1.0 if np.linalg.det(np.array(W, float)[:3, :3]) < 0.0 else 1.0)
    N[:3, :3] = np.stack([f, left, up]) * _axes(W)[1]
    N[:3, 3] = -N[:3, :3] @ np.asarray(m["ref"], float)
    return N


def _home(it) -> Matrix | None:
    """The place a built animation keeps for this drive's thing (``FRDrive.home``, while built: 16 numbers and how its
    turn is written, ``rotation_mode``)."""
    try:
        m = json.loads(it.home) if it.home else None
    except ValueError:
        return None
    return Matrix([m[i:i + 4] for i in (0, 4, 8, 12)]) if isinstance(m, list) and _numbers(m[:16], 16) else None


def _home_mode(it) -> str:
    """The rotation mode kept with the place, or ""."""
    try:
        m = json.loads(it.home) if it.home else None
    except ValueError:
        return ""
    modes = ("QUATERNION", "AXIS_ANGLE", "XYZ", "XZY", "YXZ", "YZX", "ZXY", "ZYX")
    return m[16] if isinstance(m, list) and len(m) == 17 and m[16] in modes else ""


def driven_names() -> set:
    """The things a built animation moves along their paths now (their place is kept in ``home``), and what they carry (``DRIVEN``)."""
    return _drives_names().union(*(fn() for fn in DRIVEN))


def _drives_names() -> set:
    return {it.thing.name for sc in bpy.data.scenes for it in getattr(getattr(sc, "fresing", None), "drives", ())
            if it.home and it.thing is not None}


def _keeper(scene, ob):
    """The drive that keeps ``ob``'s place while an animation is built, or None."""
    return next((it for it in items(scene) if it.home and it.thing == ob), None)


def home_basis(scene, ob) -> Matrix:
    """Its own place without the animation."""
    it = _keeper(scene, ob)
    m = _home(it) if it is not None else None
    return m if m is not None else ob.matrix_basis.copy()


def _parent_world(ob) -> np.ndarray:
    return np.array(ob.matrix_world @ ob.matrix_basis.inverted_safe(), float)


def home_world(scene, ob) -> np.ndarray:
    return _parent_world(ob) @ np.array(home_basis(scene, ob), float)


def home_place(scene, item, ob) -> tuple:
    """(x, y, z, heading) of the middle of its feet where it stands without the animation."""
    W = home_world(scene, ob)
    G = W @ np.linalg.inv(standing(item, W))
    return float(G[0, 3]), float(G[1, 3]), float(G[2, 3]), math.atan2(G[1, 0], G[0, 0])


# ------------------------------------------------------------------------------------------------- the ground

def moving(scene) -> set:
    """The names of everything that drives, with what hangs on it: none of it is ground."""
    from . import ground_drag as GD
    obs = [ob for ob in (thing_of(scene, it) for it in items(scene)) if ob is not None] + [ob for fn in NOT_GROUND for ob in fn(scene)]
    return (set(GD.members(scene, obs)) if obs else set()).union(*(fn(scene) for fn in MOVES))


def _ground(scene, item=None):
    from . import ground_drag as GD
    own = next((g for g in (fn(scene, item) for fn in GROUNDS) if g is not None), None) if item is not None else None
    if own is not None:
        return own
    names = moving(scene)
    if item is not None and item.thing is not None and item.thing.name not in names:
        names |= set(GD.members(scene, [item.thing]))
    return GD.Ground(scene, names)


def feet_from(ground, xy, feet, z: float, climb: float) -> np.ndarray:
    """The height under each of the points ``feet`` (k, 2) when it stands at ``xy`` on the height ``z``: walked out to them, so on a hill the feet
    of a long thing find the hill as well (task 0916b)."""
    xy, feet = np.asarray(xy, float), np.asarray(feet, float)
    n = max(int(math.ceil(np.hypot(*(feet - xy).T).max() / OUT)), 1)
    last = np.full(len(feet), float(z))
    for e in np.arange(1, n + 1) / n:
        got, who = ground.under(xy + (feet - xy) * e, np.maximum(z + climb, last + UPHILL))
        last = np.where((who == -2) & (ground.floor > last + KERB), last, got)
    return last


class Underfoot(D.Surface):
    """The ground along a way, walked from ``z`` on; every look starts ``climb`` above the last height."""

    def __init__(self, ground, z: float, climb: float):
        self.ground, self.z, self.climb = ground, z, climb
        self._way = None

    def walk(self, P, z: float | None = None) -> np.ndarray:
        """Heights (n, k) under the points (n, k, 2) of a way walked in rows. ``z`` = the height it comes from."""
        P = np.asarray(P, float)
        n, k = P.shape[:2]
        out = np.empty((n, k))
        z = self.z if z is None else z
        own = feet_from(self.ground, P[0].mean(0), P[0], z, self.climb) if n and k > 1 else np.full(k, float(z))
        i = 0
        gap = np.hypot(*np.diff(P.mean(1), axis=0).T).mean() if n > 1 else 1.0
        least = max(1, int(LOOK / max(gap, 1e-6)))
        size = 64
        while i < n:
            j = min(n, i + max(size, least))
            # (each foot looks from its own last height, never lower than from the middle's: up a hill the front stands higher)
            got, who = self.ground.under(P[i:j].reshape(-1, 2), np.tile(np.maximum(z, own) + self.climb, j - i))
            got, who = got.reshape(-1, k), who.reshape(-1, k)
            got = np.where((who == -2) & (self.ground.floor > own + KERB), own, got)       # beside ground that lies lower: the floor is no step up
            far = np.abs(got - own).max(1) > 0.5 * self.climb     # the look starts anew before the level can change
            stop = int(np.argmax(far)) if far.any() else j - i
            stop = min(max(stop, least), j - i)
            out[i:i + stop] = got[:stop]
            i += stop
            z, own = float(out[i - 1].mean()), out[i - 1]
            size = 16 if far.any() else min(size * 2, 512)
        self.z = z
        return out

    def line(self, xy, z: float | None = None) -> np.ndarray:
        """Heights (n,) under a line of any density, looked at every ``STEP`` m."""
        xy = np.asarray(xy, float)
        d = np.r_[0.0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
        at, s, d = E.along(xy, max(STEP, d[-1] / MOST))
        return np.interp(d, s, self.walk(at[:, None, :], z)[:, 0])

    # ---- what the plan asks (``D.Surface``) ----
    def prepare(self, xy, margin):
        self._way = (len(xy), self.line(xy))

    def height(self, x, y):
        if self._way is not None and self._way[0] == np.size(x):
            return self._way[1]
        return self.walk(np.stack([np.ravel(x), np.ravel(y)], -1)[:, None, :])[:, 0].reshape(np.shape(x))


    def grip(self, x, y):
        """Task 0847d: how well the ground there holds a wheel (a muddy bend is taken slower)."""
        if self.ground.terrain is None:
            return super().grip(x, y)
        from . import vehicle_terrain
        z = self._way[1] if self._way is not None and self._way[0] == np.size(x) else None
        return vehicle_terrain.grip(self.ground, x, y, z)


def start_height(scene, item, drive=None, ground=None) -> float:
    """The height its path starts at: where it was clicked, else where the thing stands – also when the clicked floor is no
    longer there and the thing stands at the path's start (floor and thing were raised together). A thing that keeps its
    height goes at the height it stands at, wherever its path was clicked."""
    drive = drive or read(item)
    z = drive.extra.get("z")
    z = float(z) if _numbers(z, 0) else None
    ob = thing_of(scene, item)
    if ob is None:
        return z or 0.0
    x, y, foot, _h = home_place(scene, item, ob)
    m = measured(item)
    own = foot - m["gap"]
    if z is None or item.ride == LEVEL:
        return own
    if abs(own - z) > KERB and ground is not None:
        first = next((p.points[0] for p in drive.pieces if len(p.points)), None)
        if first is not None and math.hypot(first[0] - x, first[1] - y) < max(m["size"][0], 0.5):
            up, P = _climb(m["size"][2]), np.array([first], float)
            there, who = ground.under(P, z + up)
            here, mine = ground.under(P, own + up)
            if abs(float(there[0]) - z) > KERB or (who[0] == -2 and mine[0] != -2 and abs(float(here[0]) - own) <= KERB):
                return own                                       # (-2: nothing there but the empty scene's own floor)
    return z


def surface_of(scene, item, ground=None, drive=None):
    kind = (drive or read(item)).kind
    if kind in SURFACES:
        return SURFACES[kind](scene, item)
    ground = ground or _ground(scene, item)
    return Underfoot(ground, start_height(scene, item, drive, ground), _climb(measured(item)["size"][2]))


# --------------------------------------------------------------------------------------------------- the plan

def planner(scene, item, fps: float, drive=None, ground=None) -> drive_plan.Planner:
    """The plan in steps (``step(budget)``). A gliding thing keeps its speed uphill, so it needs no ground."""
    drive = drive or read(item)
    model = model_of(item, drive)
    surface = None if drive.kind == "glide" else surface_of(scene, item, ground, drive)
    return drive_plan.Planner(drive, model, fps, surface, float(item.speed) or None)


def _made_from(item, fps) -> tuple:
    return (item.data, round(float(item.speed), 6), round(float(item.radius), 6), item.measured, float(fps), *(fn(item) for fn in MADE_FROM))


def _elsewhere(scene, item, fps, ground):
    return next((t for t in (fn(scene, item, fps, ground) for fn in TRACKS) if t is not None), None)


def track_of(scene, item, fps: float = 25.0):
    """The planned drive, kept until something of it changes (the ground is asked again at every Build)."""
    own = _elsewhere(scene, item, fps, None)
    if own is not None:
        return own
    key = _made_from(item, fps)
    got = _PLANS.get(item.name)
    if got is None or got[0] != key:
        job = planner(scene, item, fps)
        while not job.step(1.0):
            pass
        if len(_PLANS) > 60:
            _PLANS.clear()
        got = _PLANS[item.name] = (key, job.track)
    return got[1]


def keep_track(item, fps, track) -> None:
    _PLANS[item.name] = (_made_from(item, fps), track)


def places(item, track, surface, z: float | None = None) -> tuple:
    """Where it stands at every row of ``track``: ((n, 4, 4) of its standing frame, what is said about the ground)."""
    for fn in PLACES:
        got = fn(item, track, surface, z)
        if got is not None:
            return got
    m = measured(item)
    n = len(track)
    xy = np.stack([track.x, track.y], -1)
    G = np.zeros((n, 4, 4))
    G[:, 3, 3] = 1.0
    zero = np.zeros(n)
    notes: list = []
    gap = float(m["gap"]) if abs(m["gap"]) < FLOATS else 0.0
    if item.ride == LEVEL or not hasattr(surface, "walk"):
        height = np.full(n, (surface.z if z is None else z) + float(m["gap"])) if hasattr(surface, "walk") else \
            np.asarray(surface.height(track.x, track.y), float) + gap
        G[:, :3, :3] = E.turns(track.heading, zero, zero)
    else:
        ahead, side = (max(float(v), 0.02) for v in m["foot"])
        d = np.r_[0.0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
        turning = np.r_[0.0, np.cumsum(np.abs(np.diff(track.heading)))] * math.hypot(ahead, side)
        w = d + turning                                  # a turn on the spot moves its feet too
        keep = np.r_[True, np.diff(w) > 1e-9]
        k = max(int(math.ceil(w[-1] / max(STEP, w[-1] / MOST))), 1)
        s = np.linspace(0.0, w[-1], k + 1) if w[-1] > 0 else np.zeros(1)
        px, py, h = (np.interp(s, w[keep], v[keep]) for v in (track.x, track.y, track.heading))
        c, q = np.cos(h), np.sin(h)
        P = np.stack([np.stack([px + a * c - b * q, py + a * q + b * c], -1)
                      for a, b in ((ahead, 0.0), (-ahead, 0.0), (0.0, side), (0.0, -side))], 1)
        z4 = surface.walk(P, z)
        ds = s[1] - s[0] if len(s) > 1 else 1.0
        jump = np.abs(np.diff(z4, axis=0)).max(1) if len(s) > 1 else np.zeros(1)
        i = int(np.argmax(jump))
        if jump[i] > max(KERB, 1.5 * ds):
            metres = float(np.interp(s[i], w[keep], d[keep]))
            notes.append(f"the ground makes a step of {D.length_text(float(jump[i]))} at {D.length_text(metres)}")
        soft = np.stack([E.smooth(z4[:, a], ds, max(0.5 * ahead, 0.3)) for a in range(4)], -1)
        mid, up, left = E.lie(soft, ahead, side)
        if item.ride == UPRIGHT:
            mid, up, left = soft.max(1), up * 0.0, left * 0.0        # its highest foot decides, as Drag over the ground
        height, up, left = (np.interp(w, s, v) for v in (mid, up, left))
        height = height + gap
        G[:, :3, :3] = E.turns(track.heading, up, left)
    G[:, 0, 3], G[:, 1, 3], G[:, 2, 3] = track.x, track.y, height
    return G, notes


# ---------------------------------------------------------------------------------------------------- Build

def problem(scene, item, name: str = "") -> str:
    """Why a step cannot drive, in words, or ""."""
    if item is None:
        return f"the drive '{name}' is gone – pick one" if name else "pick a drive (4 Motion > Drive along a path)"
    if thing_of(scene, item) is None:
        return f"what '{item.name}' moved is gone – pick another thing for it"
    try:
        d = read(item)
        if not any(p.kind == "drive" for p in d.pieces) and not (d.kind in CARRIED and d.pieces):       # (she turns or holds her place)
            return f"'{item.name}' has no path – draw a new one"
        if d.kind in PROBLEMS:
            return PROBLEMS[d.kind](scene, item)
    except ValueError as exc:
        return str(exc)
    return ""


def prepare(scene, anim, b, warnings) -> None:
    """Before the steps are timed: the plan at this animation's frame rate gives the step its length. The thing is measured
    again as it stands now – parts may have changed since."""
    from . import animation
    _READY.pop(b.as_pointer(), None)
    item = get(scene, b.drive)
    why = problem(scene, item, b.drive)
    if why:
        warnings.append(f"'{animation.block_label(b)}': {why}")
        return
    try:
        from . import drive_sea, vessel_motion
        afloat = read(item).kind == drive_sea.KIND
        if afloat:
            drive_sea.before_build(scene)
        with vessel_motion.at_rest(scene):
            ground = None if afloat else _ground(scene, item)
            measure(scene, item, ground=ground)
            track = _elsewhere(scene, item, animation.fps_of(anim), ground)
            if track is None:
                job = planner(scene, item, animation.fps_of(anim), ground=ground)
                while not job.step(1.0):
                    pass
                track = job.track
            G, said = places(item, track, surface_of(scene, item, ground))
    except (ValueError, RuntimeError) as exc:
        warnings.append(f"'{animation.block_label(b)}': {exc}")
        return
    keep_track(item, animation.fps_of(anim), track)
    from . import drive_road
    road = drive_road.own(read(item))                 # task 0847d: along a road braking for a corner is how one drives: told, no warning
    told = [t for t in track.notes if road and "bends slow it down" in t]
    _READY[b.as_pointer()] = (item.name, track, G, [f"'{item.name}': {t}" for t in told])
    b.duration = track.seconds
    for text in [*track.notes, *said]:
        if text not in told:
            warnings.append(f"'{item.name}': {text}")


def bake(k, b, f0, _f1) -> None:
    """The thing's place at every frame of the drive; before it the first one, after it the last."""
    from . import animation
    got = _READY.pop(b.as_pointer(), None)
    if got is None:
        return
    name, track, G, told = got
    k.notes += told
    item = get(k.scene, name)
    ob = thing_of(k.scene, item)
    label = animation.block_label(b)
    last = f0 + len(track) - 1
    why = refused(k.scene, ob, item, k, b, f0, last)
    if why:
        k.warnings.append(f"'{label}': '{shown_name(ob)}' stays where it is: {why}")
        _all_done(k)
        return
    mine = k.driven.setdefault(ob.name, [])
    carried = read(item).kind in CARRIED
    if ob.name in k.okeys and not mine and not carried:
        k.warnings.append(f"'{label}': another step moves '{shown_name(ob)}' too; the drive takes over")
        k.okeys.pop(ob.name)
    for g0, g1, other, *_end in mine:
        if g0 < last and f0 < g1:
            k.warnings.append(f"'{other}' and '{label}' both drive '{shown_name(ob)}' at the same time; '{label}' takes over")
    if mine and f0 >= mine[-1][1]:
        away = float(np.linalg.norm(G[0, :3, 3] - mine[-1][3]))
        c, s = G[0, :2, 0] @ mine[-1][4], G[0, 1, 0] * mine[-1][4][0] - G[0, 0, 0] * mine[-1][4][1]
        turned = abs(math.degrees(math.atan2(s, c)))
        if away > 0.1:
            k.warnings.append(f"'{label}' starts {D.length_text(away)} from where '{mine[-1][2]}' ended: it jumps there")
        elif turned > 10.0:
            k.warnings.append(f"'{label}' looks {turned:.0f}° another way than '{mine[-1][2]}' did at its end: it turns there "
                              "at once")
    if not carried:
        _key_places(k, item, ob, G, f0)
    mine.append((f0, last, label, G[-1, :3, 3], G[-1, :2, 0]))
    k.last_key = max(k.last_key, last)
    for fn in (*(BAKE_HOOKS.get("*", ()) if not carried else ()), *BAKE_HOOKS.get(read(item).kind, ())):
        fn(k, b, item, ob, track, f0)
    _bake_leads(k, item, label, track, f0)
    from . import vehicle_blur
    vehicle_blur.note(k, b, f0, last)                                  # task 0847e: motion blur while it drives
    STATS.update(keys=0 if carried else len(k.okeys[ob.name]), frames=len(track))
    _all_done(k)

def _key_places(k, item, ob, G, f0: int) -> None:
    """The thing's own keys at the places ``G``."""
    from . import vessel_motion
    last = f0 + len(G) - 1
    if _keeper(k.scene, ob) is None:
        item.home = json.dumps([v for row in ob.matrix_basis for v in row] + [ob.rotation_mode])
    with vessel_motion.at_rest(k.scene):
        P = _parent_world(ob)
        N = standing(item, np.array(ob.matrix_world, float))
    rest = np.array(build.rest_basis(ob), float)
    delta = np.linalg.inv(P @ rest) @ G @ N
    delta = _as_keyed(ob, rest, delta)
    rows = [Matrix(m) for m in delta.tolist()]
    keys = k.okeys.setdefault(ob.name, [])
    keys[:] = [q for q in keys if q[0] < f0]
    if not keys and f0 > 1:
        keys.append((1, rows[0], "CONSTANT", "AUTO"))
    keys += [(f0 + i, m, "LINEAR", "AUTO") for i, m in enumerate(rows)]
    keys[-1] = (last, rows[-1], "CONSTANT", "AUTO")
    if not ob.get(build.PROP_ROOT) and ob.get(build.PROP_KIND) in build.MODEL_KINDS:
        k.ostate[ob.name] = rows[-1]                     # a later step that moves this part starts from here


def _all_done(k) -> None:
    if not any(x.enabled and x.as_pointer() in _READY for x in k.anim.blocks):         # that was the last one
        for fn in BAKED:
            fn(k)


def refused(scene, ob, item=None, k=None, b=None, f0: int = 0, f1: int = 0) -> str:
    """Why ``ob`` cannot drive then, in words, or "" (``REFUSES``)."""
    return next((w for fn in REFUSES for w in [fn(scene, ob, item, k, b, f0, f1)] if w), "")


def _bake_leads(k, item, label: str, track, f0: int) -> None:
    """The lead motions moved while it was driven (``Drive.extra["leads"]``): their joints' values at every frame."""
    from ..core import lead_motions as core
    from . import lead_motions as LM
    for name, rows in drive_take.rows_of(read(item).extra).items():
        lm = LM.find(k.scene, name)
        if lm is None:
            k.warnings.append(f"'{label}': the lead motion '{name}' that was moved on the way is gone")
            continue
        lib = LM.lib_of(k.scene)
        c, seen = LM.to_core(lm), {}
        vals = []
        for p in np.round(drive_take.at(rows, track.t - track.t[0]), 4).tolist():
            if p not in seen:
                seen[p] = core.values(c, p, lib)
            vals.append(seen[p])
        for j in LM.usable(k.scene, lm, lib):
            if j.name in vals[0]:
                joint_keys(k, j, label, f0, [v[j.name] for v in vals])
        k.lead_pos[name] = float(drive_take.at(rows, float(track.t[-1] - track.t[0])))


def _as_keyed(ob, rest, delta) -> np.ndarray:
    """Build keys a place as location + turn, read from ``rest @ delta``: a mirrored size must not end up in the turn, and
    Blender's own Delta Transform comes on top of the keys."""
    if min(ob.scale) * min(ob.delta_scale) >= 0 and min(ob.scale) >= 0 and not any(ob.delta_location) \
            and tuple(ob.delta_rotation_quaternion) == (1.0, 0.0, 0.0, 0.0):
        return delta
    B = np.einsum("ij,njk->nik", rest, delta)
    B[:, :3, :3] *= np.sign([a * b or 1.0 for a, b in zip(ob.scale, ob.delta_scale)])[None, None, :]
    B[:, :3, :3] = np.einsum("ji,njk->nik", np.array(ob.delta_rotation_quaternion.to_matrix(), float), B[:, :3, :3])
    B[:, :3, 3] -= np.array(ob.delta_location, float)
    return np.linalg.inv(rest) @ B


def after(scene, _anim, _blocks, warnings) -> None:
    """Something that drives while what it hangs on moves too: its path was worked out for a carrier that stands still."""
    from . import vehicle_tyres
    vehicle_tyres.after(scene, warnings)                               # task 0847e: now the parts' own keys are written
    names = _drives_names()
    for name in sorted(names):
        ob = scene.objects.get(name)
        up = ob.parent if ob is not None else None
        while up is not None:
            if up.name in names or _moves(up):
                what = "the joint above it" if up.get(build.PROP_KIND) in build.JOINT_KINDS else f"'{shown_name(up)}'"
                warnings.append(f"'{shown_name(ob)}' hangs on {what}, which moves in this animation too and carries it off "
                                "its path")
                break
            up = up.parent


def _moves(ob) -> bool:
    from . import swing
    return any(np.ptp([q.co[1] for q in c.keyframe_points]) > 1e-6 for c in swing._curves(ob)
               if len(c.keyframe_points) > 1 and not c.data_path.startswith("hide"))


def _other(k, name: str, f0: int) -> str:
    """The label of the step that still moves a joint at frame ``f0`` (task 0847g), or ""."""
    from . import animation
    sid = next((i for i, (_a, z) in zip(reversed(k.jsid.get(name, [])), reversed(k.jwin.get(name, []))) if z > f0), "")
    return next((animation.block_label(b) for b in k.anim.blocks if sid and animation._step_id(b) == sid), "")


def joint_keys(k, joint, label: str, f0: int, values) -> bool:
    """For a kind's hook (wheels, steering): ``joint``'s value at every frame from ``f0``. When another step moves it at that
    time the later one takes over, and Build says which two."""
    if joint is None or joint.follows:
        return False
    name, f1 = joint.name, f0 + len(values) - 1
    held = k.driven.setdefault(("joint", name), [])
    if k.busy_until.get(name, 0) > f0:
        other = next((o for a, z, o in held if a < f1 and f0 < z), "") or _other(k, name, f0)
        k.warnings.append(f"'{label}' and " + (f"'{other}'" if other else "another step")
                          + f" both move '{name}' at the same time; '{label}' takes over")
    held.append((f0, f1, label))
    k.busy_until[name] = max(f1, f0 + 1)
    k.jwin.setdefault(name, []).append((f0, max(f1, f0 + 1)))
    k.jsid.setdefault(name, []).append(k.cur_step[0])
    keys = k.jkeys.setdefault(name, [(1, k.jstate[name], "CONSTANT", "AUTO")])
    keys[:] = [q for q in keys if q[0] < f0]
    keys += [(f0 + i, float(v), "LINEAR", "AUTO") for i, v in enumerate(values)]
    keys[-1] = (f1, float(values[-1]), "CONSTANT", "AUTO")
    k.jstate[name] = float(values[-1])
    return True


def cleared(scene) -> None:
    """Stop, or Build's own clear: everything that drove stands where it stood."""
    from . import vehicle_blur, vehicle_tyres
    vehicle_tyres.cleared(scene)
    vehicle_blur.off(scene)
    for it in items(scene):
        m, mode = _home(it), _home_mode(it)
        if it.home and it.thing is not None:
            m = m if m is not None else it.thing.matrix_basis.copy()
            if mode:
                it.thing.rotation_mode = mode
            it.thing.matrix_basis = m
        if it.home:
            it.home = ""
    for fn in CLEARED:
        fn(scene)


def shown_name(ob) -> str:
    return str(ob.get(build.PROP_NAME) or ob.name)


def step_label(b) -> str:
    return f"Drive: {b.drive}" if b.drive else "Drive"


# ------------------------------------------------------------------------------------- what the buttons do

def check_thing(scene, ob) -> str:
    """Why ``ob`` cannot drive, or ""."""
    from . import ground_drag as GD
    from . import place
    top = build.model_root_of(ob) or ob
    if any(t in top for t in GD.WORKSHOPS):
        return f"'{shown_name(top)}' belongs to the workshop: it moves in the Surroundings maker"
    if ob.get(build.PROP_KIND) in build.MODEL_KINDS and not place.is_root(ob) and place.locked(ob):
        return f"'{shown_name(ob)}' is locked in place – select the whole machine, or unlock it"
    if not GD.is_prop(ob) and ob.get(build.PROP_KIND) not in build.MODEL_KINDS:
        return f"'{ob.name}' is no machine and no prop"
    if len(getattr(scene.fresing, "trains", ())):          # task 0905e2
        from . import rail_drive
        it = rail_drive.of_object(scene, ob)
        if it is not None:
            return f"'{shown_name(ob)}' is a train on the tracks ('{it.name}'): take it off the list there first"
    return ""


def still(scene) -> bool:
    """A built animation comes off before a thing is measured or given to another drive. True = one came off."""
    from . import animation
    if not animation.has_keys(scene):
        return False
    animation.clear_keys(scene)
    return True


def speed_for(scene, ob, drive) -> float:
    """How fast a new drive of this kind goes, m/s."""
    v = SPEEDS.get(drive.kind, SPEED)
    return float(v(scene, ob, drive) if callable(v) else v)


def add(scene, ob, points, z: float | None = None, kind: str = "glide", preset: str = "", closed: bool = False):
    """A new drive for ``ob`` along ``points``. ValueError / RuntimeError in words when it cannot be."""
    from . import animation
    why = check_thing(scene, ob)
    if why:
        raise RuntimeError(why)
    if kind == "glide" and not preset:
        kind = says_kind(scene, ob) or kind
    drive = D.drawn(kind, points, preset, closed=closed)
    if kind in NEW:
        NEW[kind](scene, ob, drive)
    return add_drive(scene, ob, drive, z)


def add_drive(scene, ob, drive: D.Drive, z: float | None = None):
    """A new row for a drive that is whole already (``drawn``, a ready manoeuvre)."""
    if z is not None:
        drive.extra["z"] = round(float(z), 4)
    if _keeper(scene, ob) is not None:
        still(scene)
    it = items(scene).add()
    try:
        it.name = free_name(scene, shown_name(ob))
        it.thing = ob
        it.data = json.dumps(D.to_data(drive), separators=(",", ":"))
        it.speed = speed_for(scene, ob, drive)
        look(scene, it)
        track_of(scene, it)
    except (ValueError, RuntimeError):
        items(scene).remove(len(items(scene)) - 1)
        raise
    scene.fresing.drives_index = len(items(scene)) - 1
    PICK.update(drive="", id=None)
    return it


def add_driven(scene, ob, drive: D.Drive, own) -> object:
    """A new drive for ``ob`` from its first take; ``own`` holds what was measured for it (``drive_live``). ValueError in words."""
    it = items(scene).add()
    try:
        it.name, it.thing = free_name(scene, shown_name(ob)), ob
        it.data = json.dumps(D.to_data(drive), separators=(",", ":"))
        it.speed, it.radius, it.ride, it.front, it.measured = own.speed, own.radius, own.ride, own.front, own.measured
        it.takes.add().name = drive_take.next_name(())
        track_of(scene, it)
    except (ValueError, RuntimeError):
        items(scene).remove(len(items(scene)) - 1)
        raise
    scene.fresing.drives_index = len(items(scene)) - 1
    PICK.update(drive="", id=None)
    return it


# ---- takes: the one that counts lies in ``item.data``, its row in ``item.takes`` is empty meanwhile

def take_index(item) -> int:
    return min(max(int(item.get("take", 0)), 0), max(len(item.takes) - 1, 0))


def pick_take(scene, item, i: int) -> None:
    """Another take is the drive now: its steps get its length."""
    was = take_index(item)
    if not 0 <= i < len(item.takes) or i == was:
        return
    data = item.takes[i].data
    if not data:
        return
    item.takes[was].data, item.takes[i].data = item.data, ""
    item["take"] = i
    item.data = data
    PICK.update(drive="", id=None)
    changed(scene, item)


def add_take(scene, item, drive: D.Drive, name: str = "") -> str:
    """Keep ``drive`` as a take of its own and pick it. A path without takes yet stays as the first one."""
    if not len(item.takes):
        item.takes.add().name = "Drawn path" if read(item).made != "driven" else drive_take.next_name(())
        item["take"] = 0
    text = json.dumps(D.to_data(drive), separators=(",", ":"))
    t = item.takes.add()
    t.name, t.data = name or drive_take.next_name(q.name for q in item.takes), text
    pick_take(scene, item, len(item.takes) - 1)
    return item.takes[len(item.takes) - 1].name


def remove_take(scene, item, i: int) -> None:
    """One take less; the last one stays (then the drive itself is removed)."""
    n = len(item.takes)
    if n < 2 or not 0 <= i < n:
        return
    if i == take_index(item):
        pick_take(scene, item, i - 1 if i else 1)
    at = take_index(item)
    item.takes.remove(i)
    item["take"] = at - (i < at)


def lead_renamed(scene, old: str, new: str) -> None:
    """A lead motion got another name: the takes that moved it know it."""
    for it in items(scene):
        for own in (it, *it.takes):
            if own.data and '"leads"' in own.data:
                try:
                    data = json.loads(own.data)
                except ValueError:
                    continue
                extra = drive_take.renamed(data.get("extra"), old, new) if isinstance(data, dict) else None
                if extra is not None:
                    own.data = json.dumps({**data, "extra": extra}, separators=(",", ":"))


def look(scene, item, front=None, ground=None) -> None:
    """A thing taken for a drive: measured, its turning circle and how it follows the ground set to what suits it."""
    from . import vessel_motion
    with vessel_motion.at_rest(scene):
        measure(scene, item, front, ground)
    m = measured(item)
    item.radius = max(round(0.75 * m["size"][0], 1), 0.3)
    item.ride = LEVEL if m["gap"] >= FLOATS else LEAN


def free_name(scene, base: str) -> str:
    names = {it.name for it in items(scene)}
    n, name = 2, base
    while name in names:
        name, n = f"{base} {n}", n + 1
    return name


def take(scene, item, ob) -> None:
    """Another thing goes along this path."""
    why = check_thing(scene, ob)
    if why:
        raise RuntimeError(why)
    still(scene)
    kind = read(item).kind
    if kind in BEFORE:
        BEFORE[kind](scene, ob, "")
    was = item.thing, item.measured, tuple(item.front), item.radius, item.ride
    item.thing, item.front = ob, (0.0, 0.0, 0.0)
    try:
        look(scene, item)
    except (RuntimeError, ValueError):
        item.thing, item.measured, item.front, item.radius, item.ride = was
        raise
    changed(scene, item)


def turn_front(scene, item) -> None:
    """Its front a quarter turn to the left."""
    f, up = _level(item.front, measured(item)["up"])
    still(scene)
    from . import vessel_motion
    with vessel_motion.at_rest(scene):
        measure(scene, item, np.cross(up, f))
    changed(scene, item)


def remove(scene, item) -> None:
    """The drive goes; what it moved stands where it stood, its steps stay and say what is missing."""
    if item.thing is not None and _keeper(scene, item.thing) is not None:
        still(scene)
    s = scene.fresing
    i = s.drives.find(item.name)
    _PLANS.pop(item.name, None)
    for fn in GONE:
        fn(scene, item)
    s.drives.remove(i)
    s.drives_index = max(0, min(s.drives_index, len(s.drives) - 1))
    PICK.update(drive="", id=None)


def add_step(scene, item):
    """A Drive step at the end of the animation (a new one when there is none)."""
    from . import animation
    a = animation.active(scene)
    if a is None:
        a = scene.fresing.animations.add()
        a.name = animation.unique_name(scene)
        scene.fresing.animations_index = len(scene.fresing.animations) - 1
    end = max((animation.block_end(b) for b in a.blocks), default=0.0)
    b = a.blocks.add()
    b.kind, b.drive = "DRIVE", item.name
    b.start, b.start_rule = round(end, 2), "AFTER"
    a.blocks_index = len(a.blocks) - 1
    retime(scene, a, b)
    animation.resolve_times(a)
    return a, b


def set_kind(scene, item, kind: str, preset: str = "") -> None:
    """Another vehicle on the same path. ValueError in words when it cannot drive it."""
    from dataclasses import replace
    old = read(item).kind
    other = old != kind and (old in CARRIED or kind in CARRIED)      # (a vessel is measured in its own way: task 0843b)
    ob = thing_of(scene, item)
    if other and ob is None:
        raise ValueError(f"What '{item.name}' moved is gone: pick another thing for it first")
    if other:
        still(scene)
    was, before = item.data, (item.measured, tuple(item.front), item.radius, item.ride, item.speed)
    d = replace(read(item), kind=kind, preset=preset)
    d.pieces = [replace(p, samples=None) for p in d.pieces]
    if kind in CARRIED:
        NEW[kind](scene, ob, d)
    try:
        item.data = json.dumps(D.to_data(d), separators=(",", ":"))
        if other:
            look(scene, item)
            item.speed = speed_for(scene, ob, d)
        D.check(d, model_of(item))
        track_of(scene, item)
    except (ValueError, RuntimeError) as exc:
        item.data = was
        item.measured, item.front, item.radius, item.ride, item.speed = before
        raise ValueError(str(exc)) from None
    changed(scene, item)


def count(drive) -> int:
    """How many points its path shows: where a piece goes on from the end of the one before, that place counts once."""
    P = [p for p in drive.pieces if p.kind == "drive"]
    return sum(len(p.points) for p in P) - sum(math.dist(a.points[-1], b.points[0]) <= E.SAME for a, b in zip(P, P[1:]))


def summary(scene, item) -> str:
    """"142 m · 36 s · 12 points" for the panel."""
    t = track_of(scene, item)
    from ..core.words import plural
    return f"{D.length_text(E.metres(t))} · {t.seconds:.1f} s · {plural(count(read(item)), 'point')}"


def unit_of(item) -> tuple:
    """(m/s of one, its name) of the speeds the panel shows: km/h or mph on land, knots at sea."""
    try:
        return unit_for(model_of(item))
    except ValueError:
        return unit_for(None)


def unit_for(model) -> tuple:
    from ..core import units
    if getattr(model, "speed_unit", "") == "kn":
        return 1852.0 / 3600.0, "knots"
    if units.current()._units["speed"].key in units.IMPERIAL_KEYS:
        return 1609.344 / 3600.0, "mph"
    return 1.0 / 3.6, "km/h"


# ---------------------------------------------------------------------------------------- the picked dot's values

def picked(item) -> tuple | None:
    """The picked dot of this drive when it is still there."""
    got = PICK["id"] if PICK["drive"] == item.name else None
    if got is None:
        return None
    try:
        p = D.piece_of(read(item), got[1])
    except ValueError:
        return None
    if got[0] in OWN_DOTS:
        return got if p.kind == OWN_DOTS[got[0]] else None
    n = len(p.points) if got[0] == "point" else len(getattr(p, KEYS[got[0]]) if getattr(p, KEYS[got[0]]) is not None else ())
    return got if 0 <= got[2] < n else None


KEYS = {"speed": E.SPEED, "heading": E.HEADING}
OWN_DOTS = {"turn": "spin", "stand": "wait"}        # task 0843c: the dot of a turn on the spot, of a wait beside no path


def pick(item, dot) -> None:
    PICK.update(drive=item.name if dot is not None else "", id=dot)


def value_of(item, what: str) -> float:
    """What the panel's field shows of the picked dot: "wait" (s), "speed" (m/s), "angle" (degrees)."""
    got = picked(item)
    if got is None:
        return 0.0
    d = read(item)
    if got[0] == "turn":
        return math.degrees(E.turned_by(d.pieces[got[1]])) if what == "angle" else 0.0
    if what == "wait":
        return float(E.wait_at(d, got[1], got[2]) or 0.0) if got[0] == "point" else float(d.pieces[got[1]].seconds) if got[0] == "stand" else 0.0
    k = getattr(d.pieces[got[1]], KEYS.get(got[0], E.SPEED))
    if k is None or got[0] not in KEYS:
        return 0.0
    return float(k[got[2], 1]) if what == "speed" else math.degrees(float(k[got[2], 1]))


def set_value(scene, item, what: str, value: float) -> None:
    """Typed in the panel. ValueError in words when it cannot be."""
    got = picked(item)
    if got is None:
        return
    d = read(item)
    if what == "wait" and got[0] == "point":
        d, i, j = E.stop_at(d, got[1], got[2], value)
        pick(item, ("point", i, j))
    elif what == "wait" and got[0] == "stand" or what == "angle" and got[0] == "turn":
        d = E.set_own(d, got[1], value if what == "wait" else math.radians(value))
    elif what == "speed" and got[0] == "speed" or what == "angle" and got[0] == "heading":
        keys = getattr(d.pieces[got[1]], KEYS[got[0]])
        d, k = E.set_key(d, got[1], KEYS[got[0]], keys[got[2], 0], value if what == "speed" else math.radians(value), got[2])
        pick(item, (got[0], got[1], k))
    else:
        return
    D.check(d, model_of(item, d))
    write(scene, item, d)


def slides(item) -> bool:
    """Can it look another way than it goes (heading dots)?"""
    try:
        return bool(D._can_slide(model_of(item)))
    except ValueError:
        return False


# ------------------------------------------------------------------------------------------------ model update

def carry_over(scene, ob_old, ob_new) -> None:
    """A model update: the new object drives where the old one did."""
    if ob_old is ob_new:
        return
    for it in items(scene):
        if it.thing == ob_old:
            it.thing = ob_new


# ------------------------------------------------------------------------------- the tour's and the PC check's scene

TEST_WAY = [(-7.0, -9.0), (-13.0, -10.0), (-18.0, -17.0), (-22.0, -25.0), (-30.0, -28.0)]


def set_up_test(scene):
    """The tool trolley beside the test crane drives off the pad and up the invented hillside: a stop of 2 s at its second
    point, 10 km/h from a speed dot on. -> (its drive, the animation, its Drive step). Nothing is built."""
    from . import maker_terrain, surroundings
    maker_terrain.set_up_test(scene)
    ob = surroundings.add_prop(scene, "TOOL_TROLLEY")
    ob.location.x, ob.location.y = TEST_WAY[0]
    bpy.context.view_layer.update()
    from . import ground_drag as GD
    GD.drag_to(scene, [ob], *TEST_WAY[0], GD.G.FOLLOW)
    item = add(scene, ob, TEST_WAY)
    d, i, _j = E.stop_at(read(item), 0, 1, 2.0)
    d, _k = E.set_key(d, i, E.SPEED, 1.0, 10.0 / 3.6)
    write(scene, item, d)
    a, b = add_step(scene, item)
    return item, a, b


def test_check(scene, item, a, b) -> dict:
    """After Build, read from Blender's own frames: how far its feet's middle is from the path at the end (m), how it leans
    there (degrees), how long it stood still at the stop (s), the step against the plan (s)."""
    from . import animation
    f0, fps = animation.frame_of(a, b.start), animation.fps_of(a)
    t = track_of(scene, item, fps)
    dg = bpy.context.evaluated_depsgraph_get
    N = standing(item, np.array(item.thing.matrix_world, float))

    def at(i):
        scene.frame_set(f0 + i)
        return np.array(item.thing.evaluated_get(dg()).matrix_world, float) @ np.linalg.inv(N)
    stop = np.nonzero(np.hypot(t.x - TEST_WAY[1][0], t.y - TEST_WAY[1][1]) < 0.01)[0]
    a0, a1 = at(int(stop[0])), at(int(stop[-1]))
    G = at(len(t) - 1)
    return {"end": float(np.hypot(*(G[:2, 3] - TEST_WAY[-1]))), "lean": math.degrees(math.acos(min(max(G[2, 2], -1.0), 1.0))),
            "stands": float(len(stop) - 1) / fps if np.abs(a1 - a0).max() < 0.02 else 0.0,
            "step": abs(b.duration - t.seconds), "climbs": float(G[2, 3] - at(0)[2, 3])}


@bpy.app.handlers.persistent
def _on_load(_d=None):
    _PLANS.clear()
    _DRIVES.clear()
    _READY.clear()
    PICK.update(drive="", id=None)


def register():
    _load_kinds()
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)


def unregister():
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
