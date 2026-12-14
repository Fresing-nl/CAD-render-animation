"""Task 0675 (study, prototype – not app code): ready-made camera moves on today's camera tools.

Round 2 of 0313's prototype (``old0313_moves.py`` beside this file is 0313's, kept for comparison). No Blender here.

Every move is three things worked out from the model's size (``Subject``):

    place(u)   where the camera is at share u (0 … 1) of the way – an EXACT formula (an arc is a true arc, a line a
               true line), not a curve through a few points
    aim(u)     the point it looks at
    lens(u)    mm (a zoom changes the field of view evenly)

``Move.sample(n)`` flies it at the step's speed (``core/camera_path.ramped``: even speed with a ramp up and down –
today's Slow start / Slow stop) and gives n frames of place / aim / lens / focus distance / roll. ``Move.points(k)``
gives k points on the move = what a Fly a path step would store when the user wants to edit it (0528's "Make it a
curve"); ``stray`` measures how far today's smooth path through those points leaves the exact move.

Shake (``add_shake``) turns the camera by a fraction of a degree (the same look on a 3 m crane and a 130 m ship), the
same at every Build (a seed), baked to plain keys.

Units: metres, degrees in the options, radians inside. z is up. Blender's camera looks along its -Z, up = +Y.
"""

from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from fresing_render.core import camera_path as P  # noqa: E402

SENSOR = 36.0                       # mm, the app's cameras (Blender's default sensor, fit AUTO = the long side)
UP = np.array([0.0, 0.0, 1.0])
EYE = 1.7                           # a person's eye above the floor / deck / quay, m


# ---------------------------------------------------------------------------
# the subject and fitting
# ---------------------------------------------------------------------------

@dataclass
class Subject:
    """What a move is placed round: corner points (n x 3, world, m). ``ground``: the floor, quay or water the model
    stands on (default: its lowest point – wrong for a ship: its keel is under water, see ``ground_of``)."""
    points: np.ndarray
    ground: float | None = None

    def __post_init__(self):
        self.points = np.asarray(self.points, dtype=float).reshape(-1, 3)
        self.lo = self.points.min(axis=0)
        self.hi = self.points.max(axis=0)
        self.centre = (self.lo + self.hi) / 2
        self.size = self.hi - self.lo
        self.radius = float(np.linalg.norm(self.size) / 2)
        if self.ground is None:
            self.ground = float(self.lo[2])
        self.above = max(0.05, float(self.hi[2] - self.ground))     # height above its ground

    @property
    def length(self) -> float:
        return float(max(self.size[0], self.size[1]))


def half_tans(lens: float, aspect: float) -> tuple[float, float]:
    """tan of the half field of view across and up (sensor fit on the long side, as Blender's AUTO)."""
    t = SENSOR / (2.0 * lens)
    return (t, t / aspect) if aspect >= 1 else (t * aspect, t)


def look_matrix(pos, target, roll: float = 0.0) -> np.ndarray:
    """4 x 4 camera matrix at ``pos`` looking at ``target``, upright (roll in radians about the view)."""
    pos, target = np.asarray(pos, float), np.asarray(target, float)
    f = target - pos
    n = np.linalg.norm(f)
    f = f / n if n > 1e-12 else np.array([0.0, 1.0, 0.0])
    r = np.cross(f, UP)
    if np.linalg.norm(r) < 1e-6:                  # straight down / up: keep +Y as the picture's top
        r = np.cross(f, np.array([0.0, 1.0, 0.0]))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    if roll:
        c, s = math.cos(roll), math.sin(roll)
        r, u = c * r + s * u, -s * r + c * u
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = r, u, -f, pos
    return m


def fit_distance(points, target, direction, lens: float, aspect: float, margin: float = 1.08) -> float:
    """How far from ``target`` along ``direction`` (from the target towards the camera) the camera must stand so
    every point is in the picture (the projection rule of ``cameras.fit``, without moving the target)."""
    d = np.asarray(direction, float)
    d = d / np.linalg.norm(d)
    m = look_matrix(np.asarray(target) + d, target)
    R = m[:3, :3]
    p = (np.asarray(points) - np.asarray(target)) @ R          # camera axes: x right, y up, z towards the camera
    tx, ty = half_tans(lens, aspect)
    tx, ty = tx / margin, ty / margin
    return float(max(np.max(np.abs(p[:, 0]) / tx + p[:, 2]), np.max(np.abs(p[:, 1]) / ty + p[:, 2]), 0.05))


def direction(az_deg: float, el_deg: float) -> np.ndarray:
    """Unit vector from the target towards the camera: azimuth from +X anticlockwise seen from above, elevation up."""
    a, e = math.radians(az_deg), math.radians(el_deg)
    return np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])


def smooth(f: float) -> float:
    f = min(1.0, max(0.0, f))
    return f * f * (3 - 2 * f)


# ---------------------------------------------------------------------------
# a move
# ---------------------------------------------------------------------------

@dataclass
class Move:
    name: str
    place: Callable[[float], np.ndarray]
    aim: Callable[[float], np.ndarray]
    lens: Callable[[float], float]
    seconds: float = 6.0
    easing: str = "SMOOTH"            # SMOOTH | EASE_IN | EASE_OUT | LINEAR (today's Motion of a step)
    ramp: float = 1.5                 # s to get up to speed and to stop (today's Ramp)
    closed: bool = False              # a loop: ends where it starts, no ramps (it plays on and on)
    focus: Callable[[float, np.ndarray, np.ndarray], float] | None = None    # (u, pos, aim) -> focus distance
    shake: dict | None = None
    options: dict = field(default_factory=dict)

    def share(self, p: float) -> float:
        """Share of the way done at share p of the time (today's ramp rule)."""
        if self.closed:
            return p
        up, down = P.ramp_shares(self.easing, self.ramp, self.seconds)
        return P.ramped(p, up, down)

    def sample(self, fps: float = 25.0) -> dict:
        n = max(2, int(round(self.seconds * fps)) + (0 if self.closed else 1))
        pos, tgt, lens, foc = [], [], [], []
        for i in range(n):
            p = i / n if self.closed else i / (n - 1)
            u = self.share(p)
            x, t = np.asarray(self.place(u), float), np.asarray(self.aim(u), float)
            pos.append(x)
            tgt.append(t)
            lens.append(float(self.lens(u)))
            foc.append(float(self.focus(p, x, t)) if self.focus else float(np.linalg.norm(t - x)))
        out = {"pos": np.array(pos), "target": np.array(tgt), "lens": np.array(lens), "focus": np.array(foc),
               "roll": np.zeros(n), "fps": fps}
        if self.shake:
            add_shake(out, **self.shake)
        return out

    def points(self, k: int) -> np.ndarray:
        """k points evenly along the move (a closed move: k points round, the first not repeated)."""
        us = np.linspace(0.0, 1.0, k, endpoint=not self.closed)
        return np.array([self.place(u) for u in us])

    def stray(self, k: int) -> float:
        """How far (m) today's smooth path through ``points(k)`` (core/camera_path.Path) leaves the exact move."""
        exact = np.array([self.place(u) for u in np.linspace(0.0, 1.0, 721)])
        path = P.Path(self.points(k), closed=self.closed)
        a, b = path.dense[:-1], path.dense[1:]
        ab = b - a
        n2 = np.einsum("ij,ij->i", ab, ab)
        worst = 0.0
        for q in path.dense[::7]:                      # the path's own points against the exact move
            e = exact - q
            worst = max(worst, float(np.min(np.linalg.norm(e, axis=1))))
        del a, b, ab, n2
        return worst


def matrices(sampled: dict) -> np.ndarray:
    """n x 4 x 4 camera matrices of a sampled move."""
    return np.array([look_matrix(p, t, r) for p, t, r in zip(sampled["pos"], sampled["target"], sampled["roll"])])


def even_zoom(a: float, b: float) -> Callable[[float], float]:
    fa, fb = math.atan(18 / a), math.atan(18 / b)
    return lambda u: 18 / math.tan(fa + (fb - fa) * u)


def const(v):
    return lambda u: v


# ---------------------------------------------------------------------------
# pace: how long a move takes on a small and a big model
# ---------------------------------------------------------------------------

PACE = {"QUICK": 0.7, "NORMAL": 1.0, "CALM": 1.5}


def seconds_for(S: Subject, base: float, pace: str = "NORMAL") -> float:
    """A move's default length: ``base`` s for a 3 m machine, a little longer for a big one (big things move slowly
    in a real film: + 25 % per ten times the size, so 3 m → base, 30 m → 1.25 x, 130 m → 1.4 x)."""
    k = 1.0 + 0.25 * max(0.0, math.log10(max(S.length, 0.3) / 3.0))
    return round(base * k * PACE[pace], 1)


# ---------------------------------------------------------------------------
# shake
# ---------------------------------------------------------------------------

SHAKES = {
    #           turn (deg)  freqs (Hz)          place (m per m of distance)  bob (Hz)
    "HANDHELD": dict(turn=0.35, hz=(0.31, 0.53, 1.1), move=0.0006, bob=0.0),
    "WALK":     dict(turn=0.45, hz=(0.27, 0.9, 1.8), move=0.0025, bob=1.8),
    "VEHICLE":  dict(turn=0.25, hz=(0.7, 3.1, 7.3), move=0.0012, bob=0.0),
    "SHIP":     dict(turn=0.6, hz=(0.09, 0.13, 0.21), move=0.002, bob=0.0),     # a camera on a ship's deck: slow
}


def add_shake(out: dict, kind: str = "HANDHELD", strength: float = 1.0, seed: int = 1, fps: float = 25.0) -> None:
    """Adds shake in place: a sum of a few sines per axis with random phases (``seed``), so it is the same at every
    Build and plays as plain keys. The turn is in degrees and the place in a share of the distance to what it looks
    at, so it looks the same on a 3 m crane and a 130 m ship (0313 measured it in metres – too much on the crane, none
    on the ship)."""
    cfg = SHAKES[kind]
    rng = np.random.default_rng(seed)
    n = len(out["pos"])
    t = np.arange(n) / out.get("fps", fps)

    def wave(amp):
        ph = rng.uniform(0, 2 * math.pi, len(cfg["hz"]))
        w = rng.uniform(0.6, 1.0, len(cfg["hz"]))
        s = sum(wi * np.sin(2 * math.pi * hz * t + p) for wi, hz, p in zip(w, cfg["hz"], ph)) / sum(w)
        return amp * s
    dist = np.linalg.norm(out["target"] - out["pos"], axis=1)
    fwd = (out["target"] - out["pos"]) / np.maximum(dist, 1e-9)[:, None]
    right = np.cross(fwd, UP)
    right /= np.maximum(np.linalg.norm(right, axis=1), 1e-9)[:, None]
    upv = np.cross(right, fwd)
    turn = math.radians(cfg["turn"]) * strength
    yaw, pitch = wave(turn), wave(turn)
    out["roll"] = out["roll"] + wave(turn * 0.6)
    move = cfg["move"] * strength * dist
    dx, dz = wave(1.0) * move, wave(1.0) * move
    if cfg["bob"]:
        dz = dz + move * 1.5 * np.abs(np.sin(math.pi * cfg["bob"] * t))
    out["pos"] = out["pos"] + right * dx[:, None] + upv * dz[:, None]
    out["target"] = out["target"] + right * dx[:, None] + upv * dz[:, None] \
        + (right * np.tan(yaw)[:, None] + upv * np.tan(pitch)[:, None]) * dist[:, None]


# ---------------------------------------------------------------------------
# the moves (each: 2–4 options in plain words; everything else follows the model's size)
# ---------------------------------------------------------------------------

HEIGHTS = {"EYE": None, "LOW": 8.0, "MIDDLE": 20.0, "HIGH": 38.0}     # elevation (deg); EYE = a person's eye
DISTANCES = {"CLOSE": 0.92, "NORMAL": 1.10, "ROOMY": 1.35}            # margin round the model (1 = touching)


def _arc_distance(T: Subject, target, az0, az1, el, lens, aspect, margin, n=25) -> float:
    """One distance for a whole arc: the largest the fit needs anywhere on it (steady, no breathing)."""
    return max(fit_distance(T.points, target, direction(a, el), lens, aspect, margin)
               for a in np.linspace(az0, az1, n))


def orbit(S: Subject, turn=180.0, height="MIDDLE", way="LEFT", distance="NORMAL", start_az=-60.0, lens=40.0,
          aspect=16 / 9, around: Subject | None = None, pace="NORMAL") -> Move:
    """Goes round the model (or a picked part: ``around``) at one height and one distance – an exact circle (today's
    Orbit is one too; its curve form strays, ``stray``). Height EYE = a person standing on the model's ground."""
    T = around or S
    sgn = 1.0 if way == "LEFT" else -1.0
    aim = T.centre.copy()
    if height == "EYE":
        z_eye = S.ground + EYE
        d = 0.0
        for _ in range(3):                     # the elevation depends on the distance: settle it
            el = math.degrees(math.atan2(z_eye - aim[2], max(d, T.radius)))
            d = _arc_distance(T, aim, start_az, start_az + sgn * turn, el, lens, aspect, DISTANCES[distance])
        el = math.degrees(math.atan2(z_eye - aim[2], d))
    else:
        el = HEIGHTS[height]
        d = _arc_distance(T, aim, start_az, start_az + sgn * turn, el, lens, aspect, DISTANCES[distance])
    closed = abs(turn) >= 359.999

    def place(u):
        return aim + direction(start_az + sgn * turn * u, el) * d
    return Move(f"Orbit {turn:g}°", place, const(aim), const(lens), seconds_for(S, 6.0 * max(0.5, turn / 180), pace),
                easing="LINEAR" if closed else "SMOOTH", closed=closed,
                options=dict(turn=turn, height=height, way=way, distance=distance))


def push_in(S: Subject, part: Subject, closeness=0.7, az=-50.0, el=22.0, lens=40.0, aspect=16 / 9,
            reverse=False, pace="NORMAL") -> Move:
    """From the whole model to a part on a straight line (``reverse``: Pull out = a reveal). ``closeness`` 0 … 1:
    how much of the way to a close-up of the part it goes. The aim slides from the model's middle to the part's."""
    d0 = fit_distance(S.points, S.centre, direction(az, el), lens, aspect, 1.10)
    d1 = fit_distance(part.points, part.centre, direction(az, el), lens, aspect, 1.8)
    a = S.centre + direction(az, el) * d0
    b = a + (part.centre + direction(az, el) * d1 - a) * closeness
    t1 = S.centre + (part.centre - S.centre) * min(1.0, closeness * 1.3)

    def f(u):
        return 1.0 - u if reverse else u
    return Move("Pull out" if reverse else "Push in", lambda u: a + (b - a) * f(u),
                lambda u: S.centre + (t1 - S.centre) * smooth(f(u) * 1.15), const(lens),
                seconds_for(S, 5.0, pace), options=dict(closeness=closeness, reverse=reverse))


def crane(S: Subject, rise="UP", how_high=1.0, push=0.15, az=-40.0, lens=35.0, aspect=16 / 9, pace="NORMAL") -> Move:
    """Rises (or sinks) from a person's eye on the model's ground to high above (``how_high`` x the model's height
    above its top), with a little push in, still looking at the model: the camera of a crane or a drone going up."""
    d = fit_distance(S.points, S.centre, direction(az, 15), lens, aspect, 1.12)
    flat = direction(az, 0)
    lowz = S.ground + EYE
    highz = S.hi[2] + how_high * max(S.above, 0.25 * S.length)
    a = np.array([*(S.centre[:2] + flat[:2] * d), lowz])
    b = np.array([*(S.centre[:2] + flat[:2] * d * (1 - push)), highz])
    look_low = S.centre + np.array([0, 0, 0.1 * S.size[2]])
    look_high = S.centre - np.array([0, 0, 0.1 * S.size[2]])

    def f(u):
        return 1.0 - u if rise == "DOWN" else u
    return Move("Crane " + rise.lower(), lambda u: a + (b - a) * f(u),
                lambda u: look_low + (look_high - look_low) * f(u), const(lens), seconds_for(S, 6.0, pace),
                options=dict(rise=rise, how_high=how_high))


def hero(S: Subject, turn=60.0, lens=24.0, start_az=-80.0, aspect=16 / 9, pace="NORMAL") -> Move:
    """Low (a person's eye on the model's ground) and close with a wide lens, a slow arc: the machine towers over the
    picture. Fitted at every point of the arc (0313: fitted once, the boom left the picture)."""
    aim = S.centre + np.array([0.0, 0.0, 0.1 * S.size[2]])
    z = S.ground + EYE
    az = start_az + np.linspace(0.0, turn, 25)
    flat_d = 0.0
    for a in az:
        dvec = np.array([*direction(a, 0)[:2], 0.0])
        flat_d = max(flat_d, fit_distance(S.points, aim, dvec, lens, aspect, 0.98))
    flat_d *= 0.85                         # a little closer than "all in": the top may leave the frame

    def place(u):
        a = math.radians(start_az + turn * u)
        return np.array([aim[0] + flat_d * math.cos(a), aim[1] + flat_d * math.sin(a), z])
    return Move("Hero arc", place, const(aim), const(lens), seconds_for(S, 6.0, pace), options=dict(turn=turn, lens=lens))


def slide(S: Subject, length=0.8, side=-90.0, el=10.0, look="MODEL", lens=40.0, aspect=16 / 9, pace="NORMAL") -> Move:
    """Slides past the model's side square to the view on a straight track (a dolly): ``length`` in model lengths.
    Look MODEL turns to keep the middle (the parts in front pass the ones behind); HELD looks straight ahead."""
    dvec = direction(side, el)
    d = fit_distance(S.points, S.centre, dvec, lens, aspect, 1.05) * 0.75
    across = np.cross(UP, dvec)
    across /= np.linalg.norm(across)
    span = length * float(np.max(np.abs((S.points - S.centre) @ across))) * 2
    mid = S.centre + dvec * d
    a, b = mid - across * span / 2, mid + across * span / 2

    def aim(u):
        return S.centre.copy() if look == "MODEL" else a + (b - a) * u - dvec * d
    return Move("Slide past", lambda u: a + (b - a) * u, aim, const(lens), seconds_for(S, 6.0, pace),
                options=dict(length=length, look=look))


def top_down(S: Subject, end_az=-60.0, end_el=10.0, distance="NORMAL", lens=40.0, aspect=16 / 9, reverse=False,
             pace="NORMAL") -> Move:
    """Starts straight above looking down (a plan view) and swings down to a side view in one vertical arc."""
    els = np.linspace(89.0, end_el, 25)
    d = max(fit_distance(S.points, S.centre, direction(end_az, e), lens, aspect, DISTANCES[distance]) for e in els)

    def place(u):
        u = 1.0 - u if reverse else u
        return S.centre + direction(end_az, 89.0 + (end_el - 89.0) * u) * d
    return Move("Top-down to side", place, const(S.centre.copy()), const(lens), seconds_for(S, 6.0, pace),
                options=dict(end_az=end_az, reverse=reverse))


def fly_over(S: Subject, height=0.5, along=True, look="MODEL", lens=28.0, aspect=16 / 9, pace="NORMAL") -> Move:
    """Comes in low on one end, passes over the top and leaves on the other end (along or across the model); a
    smooth curve (today's Path) through four places worked out from the size."""
    ax = 0 if (S.size[0] >= S.size[1]) == along else 1
    e = np.zeros(3)
    e[ax] = 1.0
    reach = S.size[ax] / 2 + 0.7 * S.radius
    top = S.hi[2] + height * max(S.above, 0.3 * S.length)
    mid_z = S.ground + max(EYE, 0.6 * S.above)
    side = np.zeros(3)
    side[1 - ax] = 0.3 * S.size[1 - ax]
    c = S.centre.copy()
    h = np.array([c - e * reach + side, c - e * 0.3 * reach + side * 0.4, c + e * 0.3 * reach - side * 0.4,
                  c + e * reach - side])
    h[0, 2], h[3, 2] = mid_z, mid_z
    h[1, 2], h[2, 2] = top, top
    path = P.Path(h)

    def place(u):
        return path.point(u * path.length)

    def aim(u):
        if look == "MODEL":
            return c
        s = u * path.length
        fwd = path.direction(s)
        return path.point(s) + fwd * S.radius + (c - path.point(s)) * 0.35     # ahead, leaning to the model
    return Move("Fly-over", place, aim, const(lens), seconds_for(S, 7.0, pace), easing="SMOOTH", ramp=1.0,
                options=dict(height=height, along=along, look=look))


def follow(track: np.ndarray, part: Subject, az=-50.0, el=20.0, distance=1.0, lag=0.6, fps=25.0, lens=40.0,
           aspect=16 / 9) -> dict:
    """A chase camera: keeps an offset from a moving part's middle (``track``: n x 3), level, smoothed by ``lag``
    seconds (a swinging hook does not shake the picture). Returns sampled frames: the path IS the part's (today's
    Ride along with Keep level, plus the lag and a framing worked out from the part's size)."""
    d = fit_distance(part.points, part.centre, direction(az, el), lens, aspect, 2.5) * distance
    off = direction(az, el) * d
    k = 1.0 - math.exp(-1.0 / max(1e-3, lag * fps)) if lag > 0 else 1.0
    sm = np.array(track[0], float)
    pos, tgt, aim_s = [], [], np.array(track[0], float)
    for x in track:
        sm = sm + (np.asarray(x) - sm) * k
        aim_s = aim_s + (np.asarray(x) - aim_s) * min(1.0, k * 2.5)     # the aim catches up quicker than the seat
        pos.append(sm + off)
        tgt.append(aim_s.copy())
    n = len(track)
    return {"pos": np.array(pos), "target": np.array(tgt), "lens": np.full(n, lens),
            "focus": np.full(n, d), "roll": np.zeros(n), "fps": fps}


def focus_pull(S: Subject, near: Subject, far: Subject, az=None, el=12.0, lens=85.0, aspect=16 / 9,
               creep=0.05, room=2.6, pace="NORMAL") -> Move:
    """Long lens close on ``near`` (framed with ``room`` x its size, so ``far`` lies well behind), the camera nearly
    still (``creep``); the sharp spot moves from ``near`` to ``far`` in the middle third of the step. ``az`` None:
    the camera stands on the line from ``far`` through ``near``, turned 20° aside, so ``far`` shows behind ``near``."""
    if az is None:
        v = near.centre - far.centre
        az = math.degrees(math.atan2(v[1], v[0])) + 50.0
    aim0 = near.centre + (far.centre - near.centre) * 0.25
    aim1 = near.centre + (far.centre - near.centre) * 0.4
    d = fit_distance(near.points, near.centre, direction(az, el), lens, aspect, room)
    a = aim0 + direction(az, el) * d
    b = aim0 + direction(az, el) * d * (1 - creep)
    fa = float(np.linalg.norm(near.centre - a))
    fb = float(np.linalg.norm(far.centre - b))

    def focus(p, x, t):
        return fa + (fb - fa) * smooth((p - 0.33) / 0.34)
    return Move("Focus pull", lambda u: a + (b - a) * u, lambda u: aim0 + (aim1 - aim0) * smooth(u), const(lens),
                seconds_for(S, 5.0, pace), easing="LINEAR", ramp=0.0, focus=focus,
                options=dict(near_m=round(fa, 2), far_m=round(fb, 2)))


def blur_px(focal_mm: float, fstop: float, focus_m: float, at_m: float, width_px: int = 2560) -> float:
    """How many pixels wide a point at ``at_m`` is drawn when the lens is focused at ``focus_m`` (thin lens; 36 mm
    sensor across ``width_px``): the size of the blur a focus pull shows."""
    f = focal_mm / 1000.0
    coc = (f * f) / (fstop * max(focus_m - f, 1e-6)) * abs(at_m - focus_m) / max(at_m, 1e-6)
    return coc / (SENSOR / 1000.0) * width_px


# ---------------------------------------------------------------------------
# chaining and loops
# ---------------------------------------------------------------------------

def stray_table(S: Subject) -> list[dict]:
    """For each arc move: how far today's smooth path through k of its points leaves the exact arc (m and % of the
    distance) – what "Make it a curve" or an editable move would draw."""
    rows = []
    for name, mv in (("Orbit 90°", orbit(S, 90)), ("Orbit 180°", orbit(S, 180)), ("Orbit 360° (closed loop)", orbit(S, 360)),
                     ("Hero arc 60°", hero(S, 60)), ("Top-down to side", top_down(S))):
        r = float(np.linalg.norm(mv.place(0.0) - mv.aim(0.0)))
        for k in (3, 4, 5, 7, 9, 13):
            if mv.closed and k < 4:
                continue
            e = mv.stray(k)
            rows.append(dict(move=name, points=k, stray_m=round(e, 4), stray_pct=round(100 * e / r, 3)))
    return rows


if __name__ == "__main__":
    S = Subject(np.array([[0, 0, 0], [10, 4, 6]], float))
    for r in stray_table(S):
        print(r)
