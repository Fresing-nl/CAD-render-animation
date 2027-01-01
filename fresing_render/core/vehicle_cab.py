"""How a truck's cab moves on its own springs (task 0886). No Blender.

``solve(place, fps, cab, feel)``: the ride over the ground (``vehicle_ride.py``) says where the frame is in every picture; the cab is a second, softer mass
on it. It feels how the frame speeds up under it: it nods when it brakes, leans out of a bend a little later than the frame, bobs over a bump
and comes to rest. It does not push back on the frame: with and without it the truck drives the same.

``KINDS``: swings a second, damping, degrees at 1 g. Published: cab bounce and pitch lie at 1.3 – 1.9 Hz and matter up to 4 Hz ("Analytical and experimental
assessment of heavy truck ride", researchgate.net/publication/255263192); a tractor's own 1.43 and 2.07 Hz (sciencedirect.com/science/article/abs/pii/0045794988900454);
cab dampers have 60 – 90 mm of stroke (Gabriel FleetLine 83041 …, woffordtruckparts.com, finditparts.com), so the 70 mm of ``cab_kit``'s cabs
is right. The degrees per g, the lean's own swing and the shake of an idling engine are chosen here: no source was found.

Signs: up +, nod + = nose down, lean + = left side up."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

GRAVITY = 9.81
STEP = 0.002                      # s between two moments
SOFTEN = 0.03                     # s: what one picture jumps is no blow
STILL = (2e-5, 2e-5, 2e-5)        # m, rad, rad
END = 0.75                        # of its travel: from here on a rubber stop pushes back …
STOP = 12.0                       # … this much stiffer
JUMP = 90.0                       # m/s: faster it was put there, not driven
IDLE = (6e-4, math.radians(.035), math.radians(.13), math.radians(.35))      # up m, nod, lean, a mirror: the slider at the top


@dataclass(frozen=True)
class Kind:
    title: str
    swings: tuple                 # up, nod, lean: times a second
    damping: float
    nod: float                    # degrees at 1 g
    lean: float


KINDS = {"AIR": Kind("air springs", (1.3, 1.5, 1.6), .28, 2.2, 2.4), "COIL": Kind("coil springs", (1.8, 2.0, 2.1), .26, 1.8, 2.0),
         "RUBBER": Kind("rubber mounts", (4.5, 5.0, 5.0), .15, .5, .5)}


@dataclass(frozen=True)
class Feel:
    firm: float = .5              # 0 … 1: half as stiff … twice
    idle: float = 0.0             # 0 … 1
    lean: float = 1.0             # the vehicle's own Lean

    def bounded(self) -> "Feel":
        def b(v, hi, d):
            return min(max(float(v), 0.0), hi) if math.isfinite(float(v)) else d
        return Feel(b(self.firm, 1.0, .5), b(self.idle, 1.0, 0.0), b(self.lean, 3.0, 1.0))


def feel_of(spec: dict) -> Feel:
    """The settings kept in a vehicle's text (``ride``), whatever is in there."""
    r = spec.get("ride")
    r = r if isinstance(r, dict) else {}
    ok = {to: float(r[k]) for k, to in (("cab_firm", "firm"), ("idle", "idle"), ("lean", "lean"))
          if isinstance(r.get(k), (int, float)) and not isinstance(r.get(k), bool)}
    return Feel(**ok).bounded()


@dataclass
class Moves:
    up: np.ndarray                # m, a row per picture
    nod: np.ndarray               # rad
    lean: np.ndarray
    mirrors: np.ndarray           # (2, n) rad: left, right
    rest: int = 0                 # the first picture from which on it hangs still (without the idling engine)
    notes: list = field(default_factory=list)


def _swing(push, w, z, lo, hi, dt, sub, x0) -> np.ndarray:
    """One way of the cab on its spring: ``push`` (m/s² or rad/s²) per moment -> its place per picture."""
    k, c = w * w, 2 * z * w
    a, b = END * lo, END * hi
    x, v, out = x0, 0.0, [x0]
    more, i = k * STOP, 0
    for f in push.tolist():
        over = x - b if x > b else x - a if x < a else 0.0
        v = (v + dt * (f - k * x - more * over)) / (1.0 + dt * c)
        x += dt * v
        i += 1
        if i == sub:
            out.append(x)
            i = 0
    return np.clip(np.array(out), lo, hi)


def _at_rest(f, k, lo, hi) -> float:
    x = f / k
    a, b = END * lo, END * hi
    edge = b if x > b else a if x < a else None
    return x if edge is None else min(max((f + k * STOP * edge) / (k * (1 + STOP)), lo), hi)


def felt(place, mid, fps: float) -> np.ndarray:
    """(n, 3): how the frame pushes the cab (m/s² along, across, up in its own directions; a hill's pull counted, 0 = standing level), then (n, 2) how its nod and
    lean speed up (rad/s²)."""
    from .vehicle_ride import _smooth
    G = np.asarray(place, float)
    R, P = G[:, :3, :3], G[:, :3, :3] @ np.asarray(mid, float) + G[:, :3, 3]
    n = len(G)
    nod, lean = -np.arcsin(np.clip(R[:, 2, 0], -1, 1)), np.arctan2(R[:, 2, 1], R[:, 2, 2])
    acc, turn = np.zeros((n, 3)), np.zeros((n, 2))
    if n > 2:
        q = np.concatenate([P, nod[:, None], np.unwrap(lean)[:, None]], 1)
        d = (q[2:] - 2 * q[1:-1] + q[:-2]) * fps * fps
        d = _smooth(d.T, SOFTEN * fps).T
        acc[1:-1], turn[1:-1] = d[:, :3], d[:, 3:]
    f = np.einsum("nji,nj->ni", R, acc + [0.0, 0.0, GRAVITY]) - [0.0, 0.0, GRAVITY]
    return np.concatenate([f, turn], 1)


def solve(place, fps: float, cab: dict, feel: Feel = Feel()) -> Moves:
    """``cab`` = the entry of the vehicle's text: kind, at (the middle of its springs), up [down, up] m, nod and lean rad each way."""
    feel, n = feel.bounded(), len(place)
    K = KINDS.get(str(cab.get("kind")), KINDS["AIR"])
    G = np.asarray(place, float)
    out = np.zeros((3, n))
    firm = 2.0 ** (2.0 * feel.firm - 1.0)
    cuts = [0, *(np.nonzero(np.linalg.norm(np.diff(G[:, :3, 3], axis=0), axis=1) * fps > JUMP)[0] + 1).tolist(), n]
    sub = max(int(math.ceil(1.0 / (fps * STEP) - 1e-9)), 1)
    dt = 1.0 / (fps * sub)
    limits = (tuple(cab["up"]), (-cab["nod"], cab["nod"]), (-cab["lean"], cab["lean"]))
    for a, b in zip(cuts[:-1], cuts[1:]):
        f = felt(G[a:b], cab["at"], fps)
        w0 = [2 * math.pi * s for s in K.swings]
        push = (-f[:, 2],
                -f[:, 0] / GRAVITY * math.radians(K.nod) * w0[1] ** 2 * feel.lean - f[:, 3],
                f[:, 1] / GRAVITY * math.radians(K.lean) * w0[2] ** 2 * feel.lean - f[:, 4])
        m = b - a
        t = np.arange((m - 1) * sub) / sub + .5 / sub
        for i, q in enumerate(push):
            w, (lo, hi) = w0[i] * math.sqrt(firm), limits[i]
            out[i, a:b] = _swing(np.interp(t, np.arange(m), q), w, K.damping, lo, hi, dt, sub, _at_rest(float(q[0]), w * w, lo, hi))
    away = np.nonzero((np.abs(out - out[:, -1:]) > np.array(STILL)[:, None]).any(0))[0]
    return Moves(*out, np.zeros((2, n)), int(away[-1]) + 1 if len(away) else 0)


def idling(frames, fps: float, much: float, speed=None, seed: int = 0) -> np.ndarray:
    """(5, n): what an idling engine adds to up, nod, lean and the two mirrors at these pictures. A diesel at 600 rpm rocks a cab at half its turns, 5 a second,
    and at its turns; ``speed`` (m/s): on the road one no longer sees it."""
    t = np.asarray(frames, float) / fps
    p = np.random.default_rng(seed).uniform(0, 2 * math.pi, (5, 3))
    rows = []
    for (a, b, c), high in zip(p, (IDLE[0], IDLE[1], IDLE[2], IDLE[3], IDLE[3])):
        breath = .8 + .2 * np.sin(2 * math.pi * .31 * t + c)              # no engine runs quite evenly
        rows.append(high * breath * (.75 * np.sin(2 * math.pi * 5.0 * t + a) + .25 * np.sin(2 * math.pi * 10.0 * t + b)))
    calm = 1.0 if speed is None else 1.0 / (1.0 + (np.asarray(speed, float) / 2.0) ** 2)
    return np.array(rows) * much * calm
