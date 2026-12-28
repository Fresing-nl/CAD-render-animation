"""How a vehicle rides over the ground (task 0847c, study 0598 V5): its body on springs, its wheels on whatever is under them.
No Blender.

``solve(spec, way, ground, feel)`` gives, per picture, the body's place, each wheel's height against the body, the share of its
load on the ground and the metres it rolled. It works in two layers (the study's ``ride_terrain.py``):

1. the **carrying plane**: the plane through the ground under the wheels, smoothed over 0.15 s. It takes the vehicle along any
   slope as an exact place, so nothing below has to be a small angle against the world;
2. the **ride**: a mass on springs and dampers, axles and tyres, on what is left of the ground (bumps, holes, twist), with the pull of
   speeding up, braking, bends and slopes. The plane's own speeding up is counted too: together the two layers are one vehicle on
   the real ground, and a crest taken fast lifts it.

**No kilograms.** A ride depends on how fast the body swings, how quickly that dies out and how far it leans, not on what it
weighs. So everything is per kilogram of the empty body, and ``CLASSES`` holds what can be checked against a real vehicle: swings a
second, degrees of lean per g. ``Feel`` = the user's three settings; the stabiliser is the class's (or the vehicle text's) number.

Exact between two moments (the matrix exponential of the springs), so no step size makes it tremble, and standing still is standing
still. Only a tyre in the air and a spring at its end are worked out step by step.

Frame of the vehicle as in ``core/vehicle_rig.py``: x ahead, y left, z up, 0 on the ground under the front axle. Pitch + = nose
up, roll + = left side up.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import vehicle_ground as VG
from . import vehicle_rig as V
from . import vehicle_roll as VL
from . import vehicle_tyres as VT

GRAVITY = 9.81
PLANE_S = 0.15                    # s over which the carrying plane is smoothed
STEP = 0.002                      # s between two moments
STANDS = 0.02                     # m/s: slower than this it stands
LOOK = 0.02                       # m of way between two looks at the ground
STILL = 1e-4                      # m and rad: the body has come to rest
TAIL = 2.5                        # s: longer than this it is not watched coming to rest
STOP = 40.0                       # a spring at its end is this much stiffer
FLAT = (4.0, 8.0)                 # a tyre pressed to its rim: from this many times its load, this much stiffer
BLOCK = 32                        # moments worked out at once while nothing bends
CLIMB = 1.2                       # m up per m ahead: steeper than this no wheel rolls up a kerb or out of a hole; it starts sooner
STEEP = 0.15                      # m: so much slope made of a step is worth a word
TIPS = (0.5, 0.75)                # leaning takes at most this share off a wheel's load: from the first on it gives way
SEAT = 0.45                       # a rigid axle's springs stand this share of the half track from the middle


@dataclass(frozen=True)
class Class:
    """What a kind of vehicle feels like, empty, at Soft – Firm in the middle."""
    title: str
    swings: float                 # the body's up and down, times a second
    damping: float                # share of critical: 0.3 = it swings back once, faintly
    lean: float                   # degrees it leans out in a bend of 1 g
    dive: float                   # degrees its nose dips braking at 1 g
    stabiliser: float             # the bar between the two sides: stiffness against leaning, times the springs' own
    unsprung: float               # an axle's own weight, share of the body on it
    tyre: float                   # a tyre's stiffness, times the spring's
    load: float                   # what it carries at most, share of the empty body
    load_at: float                # where that lies: 0 = the front axle, 1 = the rear one
    front: float                  # share of the empty body on the front half


CLASSES = {
    "CAR": Class("Car", 1.30, 0.38, 4.5, 2.8, 0.30, 0.11, 8.0, 0.30, 0.75, 0.55),
    "TRUCK": Class("Truck", 1.90, 0.40, 5.0, 2.2, 0.50, 0.17, 3.5, 1.10, 0.75, 0.50),
    "CRANE": Class("Crane on wheels", 1.60, 0.45, 3.0, 2.0, 0.80, 0.12, 4.0, 0.15, 0.5, 0.50),
    "FORKLIFT": Class("Forklift", 3.00, 0.25, 1.5, 1.5, 0.0, 0.08, 1.0, 0.80, 0.0, 0.45),
}


@dataclass(frozen=True)
class Feel:
    """The three settings of the panel, each 0 … 1 (``lean`` 0 … 3, 1 = as the real one)."""
    load: float = 0.0
    firm: float = 0.5
    lean: float = 1.0
    stabiliser: float | None = None   # None = the class's
    tyre: float = 1.0                 # its tyres' stiffness, times its class's (task 0847e: hard, soft)

    def bounded(self) -> "Feel":
        def b(v, lo, hi, d):
            return min(max(float(v), lo), hi) if math.isfinite(float(v)) else d
        return Feel(b(self.load, 0.0, 1.0, 0.0), b(self.firm, 0.0, 1.0, 0.5), b(self.lean, 0.0, 3.0, 1.0),
                    None if self.stabiliser is None else b(self.stabiliser, 0.0, 20.0, 0.0), b(self.tyre, 0.2, 5.0, 1.0))


def class_of(spec: dict, kind: str = "") -> str:
    """Which class a vehicle is: its text says it (``ride.class``), else what it drives as, else its wheels."""
    r = spec.get("ride")
    said = str(r.get("class") or "").upper() if isinstance(r, dict) else ""
    if said in CLASSES:
        return said
    kind = {"truck": "TRUCK", "crane": "CRANE", "forklift": "FORKLIFT"}.get(kind, "")
    if kind:
        return kind
    st = V.stations(spec)
    if st and all(a.get("suspension", V.NONE) == V.NONE for a in spec["axles"]) and max(V.radius(d) for *_q, d in st) < 0.45:
        return "FORKLIFT"
    if any(V.radius(d) >= 0.42 or d["wheel"].get("twin") for *_q, d in st) or len(spec["axles"]) > 2:
        return "CRANE" if len(spec["axles"]) >= 4 and len(V.steered(spec)) == len(spec["axles"]) else "TRUCK"
    return "CAR"


def why_not(spec: dict) -> str:
    """Why this vehicle cannot stand on springs by itself; "" = it can."""
    st = V.stations(spec)
    if not st:
        return "has no wheels to ride on"
    if np.ptp([V.centre(d)[0] for *_q, d in st]) < 0.3:
        return "has one axle only"
    return "" if np.ptp([V.centre(d)[1] for *_q, d in st]) > 0.1 else "has its wheels in one line"


def feel_of(spec: dict) -> Feel:
    """The settings kept in a vehicle's text (``ride``), whatever is in there."""
    r = spec.get("ride")
    r = r if isinstance(r, dict) else {}
    ok = {k: float(r[k]) for k in ("load", "firm", "lean", "stabiliser")
          if isinstance(r.get(k), (int, float)) and not isinstance(r.get(k), bool) and math.isfinite(r[k])}
    return Feel(**ok, tyre=VT.STIFF.get(VT.pressure_of(spec), 1.0)).bounded()


# ----------------------------------------------------------------------------------------------- the masses and springs

@dataclass
class Wheel:
    key: str                      # "1L"
    axle: int
    side: str
    x: float
    y: float
    r: float
    w: float
    steered: bool
    travel: tuple                 # (down, up) against the body; (0, 0) = it has none


class Body:
    """The vehicle as masses on springs, per kilogram of the empty body: q = [body up, pitch, roll, each axle's two]."""

    def __init__(self, spec: dict, feel: Feel = Feel(), kind: str = "", limits: dict | None = None):
        """``limits``: wheel key -> (down, up) that its joint really has."""
        feel = feel.bounded()
        c = self.kind = CLASSES[class_of(spec, kind)]
        self.wheels = []
        st = set(V.steered(spec))
        for i, s, d in V.stations(spec):
            at, none = V.centre(d), spec["axles"][i].get("suspension", V.NONE) == V.NONE
            tr = (0.0, 0.0) if none else (limits or {}).get(V.key(i, s)) or V.travel_of(spec["axles"][i], s)
            self.wheels.append(Wheel(V.key(i, s), i, s, float(at[0]), float(at[1]), V.radius(d), float(d["wheel"].get("w") or 0.2),
                                     i in st, tr))
        W = self.wheels
        if not W:
            raise ValueError("This vehicle has no wheels to ride on.")
        if why_not(spec):
            raise ValueError(f"This vehicle {why_not(spec)}.")
        x, y = np.array([w.x for w in W]), np.array([w.y for w in W])
        base, half = max(float(np.ptp(x)), 0.5), max(float(np.abs(y).max()), 0.2)
        front = x > (x.max() + x.min()) / 2 if np.ptp(x) > 0.1 else np.ones(len(W), bool)
        tyres = np.array([2.0 if spec["axles"][w.axle]["sides"][w.side]["wheel"].get("twin") else 1.0 for w in W])
        share = np.where(front, c.front * tyres / tyres[front].sum(),
                         (1 - c.front) * tyres / max(tyres[~front].sum(), 1e-9)) if (~front).any() else tyres / tyres.sum()
        self.share = share                                             # of the empty body, on each wheel
        self.x = float(share @ x)                                      # where its weight is
        firm = 2.0 ** (2.0 * feel.firm - 1.0)                          # the springs: half as stiff … twice
        k = share * (2 * math.pi * c.swings) ** 2                      # per wheel, at the wheel, in the middle
        full = c.load * feel.load
        m = 1.0 + full
        at_x = x.max() - c.load_at * base
        self.load_x = float(at_x)
        mid = (self.x + full * at_x) / m                               # with its load
        # ---- what moves: the body (3), then per axle its two wheels or, for a rigid axle, up and roll
        col, n = {}, 3
        M = [m, m * max(0.9 * float(share @ (x - self.x) ** 2), (0.25 * base) ** 2), m * (0.34 * 2.2 * half) ** 2]
        rigid = {}
        for a in sorted({w.axle for w in W}):
            on = [i for i, w in enumerate(W) if w.axle == a]
            ax = spec["axles"][a]
            if ax.get("suspension", V.NONE) == V.NONE:
                continue
            rigid[a] = ax["suspension"] == V.RIGID and len(on) == 2
            own = c.unsprung * share[on]
            for j, i in enumerate(on):
                col[i] = n + j
            M += [own.sum(), own.sum() * y[on[0]] ** 2] if rigid[a] else own.tolist()
            n += len(on)
        self.n, self.M = n, np.array(M)
        self.JB = np.zeros((len(W), n))                                # the body's point over a wheel
        self.JB[:, 0], self.JB[:, 1], self.JB[:, 2] = 1.0, x - mid, y
        self.JW = np.zeros((len(W), n))                                # the wheel itself
        S = np.zeros((len(W), n))                                      # what its spring feels: wheel minus body, at its seat
        for i, w in enumerate(W):
            if i not in col:
                self.JW[i] = self.JB[i]
            elif rigid[w.axle]:
                a, b = sorted(col[q] for q, v in enumerate(W) if v.axle == w.axle)
                self.JW[i, a], self.JW[i, b] = 1.0, w.y
                S[i, a], S[i, b] = 1.0, SEAT * w.y
                S[i, :3] = -1.0, -(x[i] - mid), -SEAT * y[i]
            else:
                self.JW[i, col[i]] = 1.0
                S[i] = self.JW[i] - self.JB[i]
        self.sprung = np.array([i in col for i in range(len(W))])
        damp = 2.0 * c.damping * np.sqrt(firm * k * share * m)
        kt = np.where(self.sprung, c.tyre * k, share * (2 * math.pi * c.swings) ** 2) * feel.tyre
        ct = np.where(self.sprung, 0.04 * 2 * np.sqrt(kt * c.unsprung * share), damp)
        on = np.where(self.sprung, 1.0, 0.0)[:, None]
        K, C = S.T @ (S * k[:, None] * on), S.T @ (S * damp[:, None] * on)
        # ---- the stabiliser: a bar per axle between its two springs
        own, bar = float(K[2, 2]), np.zeros((n, n))
        for i, v in enumerate(W):
            for j, w in enumerate(W):
                if v.axle == w.axle and v.side == "L" and w.side == "R" and i in col and j in col:
                    J = (self.JW[i] - self.JB[i] - self.JW[j] + self.JB[j]) / 2
                    bar += np.outer(J, J) * (k[i] + k[j]) / 2
        bar *= own / bar[2, 2] if bar[2, 2] > 0.0 else 0.0
        self.stabiliser = c.stabiliser if feel.stabiliser is None else feel.stabiliser
        self.kt, self.ct, self.S = kt, ct, S
        tyres = self.JW.T @ (self.JW * kt[:, None])
        # ---- what it is pulled by: at 1 g it leans as its class does, with its springs in the middle and nothing on it
        flex = np.linalg.inv(K + c.stabiliser * bar + tyres)
        self.pull = np.zeros((2, n))                                   # generalised force per m/s², along and across
        for a, deg in ((0, c.dive), (1, c.lean)):
            self.pull[a, 1 + a] = math.radians(deg) * feel.lean * m / GRAVITY / float(flex[1 + a, 1 + a])
        self.K = firm * K + firm * self.stabiliser * bar + tyres
        # (leaning dies out as quickly as the rest: a rigid axle's dampers stand close together, and a bar has none)
        self.C = C + self.JW.T @ (self.JW * ct[:, None])
        lean = 2.0 * c.damping * math.sqrt(firm * own * (1.0 + self.stabiliser) * self.M[2])
        self.C += bar * max(lean - float(C[2, 2]), 0.0) / max(own, 1e-9)
        flex = np.linalg.inv(self.K)
        self.ks = np.where(self.sprung, firm * k, 0.0)
        weigh = np.zeros(n)                                            # the load's weight, at its place: the body sinks
        weigh[0], weigh[1] = -full * GRAVITY, -full * GRAVITY * (at_x - mid)
        # (its tyres are pumped for the load: they carry it - ``more`` each - and stand as high as before)
        w = len(W)
        got = np.linalg.pinv(np.block([[self.K, -self.JW.T], [self.JW, np.zeros((w, w))]])) @ np.r_[weigh, np.zeros(w)]
        sink, more = got[:n], np.maximum(got[n:], 0.0)
        up = np.array([w.travel[1] for w in W])
        far = float(((S @ sink)[self.sprung] / np.maximum(0.6 * up[self.sprung], 1e-6)).max(initial=0.0))
        self.weigh = (weigh + more @ self.JW) / max(far, 1.0)          # (a vehicle for that load has springs that keep 40 %)
        self.mid = mid
        self.still = share * GRAVITY * (1 + (c.unsprung if len(col) else 0.0)) + more      # each tyre's load, standing
        self.sink = float((share * GRAVITY * (1 + (c.unsprung if len(col) else 0.0)) / kt).min())      # m a tyre gives, standing
        self.takes = -(self.JW * kt[:, None]) @ flex @ self.pull.T / self.still[:, None]      # leaning: share of it per m/s²
        lo = np.array([w.travel[0] for w in W])
        self.lo, self.hi = np.where(self.sprung, lo, -np.inf), np.where(self.sprung, up, np.inf)

    def leans(self, along, across) -> np.ndarray:
        """(T, n): the pull of speeding up and of bends (m/s²). A real vehicle slides before it falls over: near the point where a
        wheel would lift, more pull leans it no further."""
        a = np.stack([along, across], -1)
        u = np.maximum(-(a @ self.takes.T).min(1), 1e-9)
        lo, hi = TIPS
        most = np.where(u > lo, lo + (hi - lo) * np.tanh((u - lo) / (hi - lo)), u)
        return (a * (most / u)[:, None]) @ self.pull

    # ---- one step, exact while no tyre is in the air and no spring at its end
    def steps(self, dt: float) -> tuple:
        n = self.n
        A = np.zeros((3 * n, 3 * n))
        A[:n, n:2 * n] = np.eye(n)
        A[n:2 * n, :n] = -self.K / self.M[:, None]
        A[n:2 * n, n:2 * n] = -self.C / self.M[:, None]
        A[n:2 * n, 2 * n:] = np.diag(1.0 / self.M)
        E = _expm(A * dt)
        return E[:2 * n, :2 * n], E[:2 * n, 2 * n:]


    def press(self) -> np.ndarray:
        """(2n, wheels): what a state takes off each tyre's load."""
        return np.hstack([self.JW * self.kt[:, None], self.JW * self.ct[:, None]]).T

    def straight(self, X, press, KT) -> np.ndarray:
        """(rows,): every tyre on the ground and not on its rim, every spring between its ends."""
        load, d = press - X @ KT, X[:, :self.n] @ self.S.T
        return ((load >= 0.0) & (load <= FLAT[0] * self.still) & (d >= self.lo) & (d <= self.hi)).all(1)

    def bend(self, X, f, press, fine, KT) -> np.ndarray:
        """One step while something is at its end: in four, each with the force of what is bent."""
        PT, GT, n = fine[0].T, fine[1].T, self.n
        for _ in range(4):
            load, d = press - X @ KT, X[:n] @ self.S.T
            over = np.where(self.sprung, d - np.clip(d, self.lo, self.hi), 0.0)
            pull = np.minimum(load, 0.0) - FLAT[1] * np.maximum(load - FLAT[0] * self.still, 0.0)
            X = X @ PT + (f - pull @ self.JW - (self.ks * STOP * over) @ self.S) @ GT
        return X


def _expm(A: np.ndarray) -> np.ndarray:
    s = max(int(math.ceil(math.log2(max(np.abs(A).sum(1).max(), 1e-12)))) + 3, 0)
    A = A / 2.0 ** s
    out = term = np.eye(len(A))
    for i in range(1, 14):
        term = term @ A / i
        out = out + term
    for _ in range(s):
        out = out @ out
    return out


def _powers(body: Body, dt: float) -> tuple:
    """What ``run`` needs of a step length, kept: (P, G, a quarter step's, X0 -> the next BLOCK states, side by side, a block's forces -> its
    states)."""
    kept = body.__dict__.setdefault("powers", {})
    got = kept.get(dt)
    if got is None:
        P, G = body.steps(dt)
        PT, m = P.T, 2 * body.n
        power = [np.eye(m)]
        for _ in range(BLOCK):
            power.append(power[-1] @ PT)
        after = np.zeros((BLOCK * m, BLOCK * m))
        for j in range(BLOCK):
            for k in range(j, BLOCK):
                after[j * m:(j + 1) * m, k * m:(k + 1) * m] = power[k - j]
        got = kept[dt] = (P, G, body.steps(dt / 4), np.concatenate(power[1:], axis=1), after)
    return got


def run(body: Body, Q: np.ndarray, road: np.ndarray, dt: float, state=None, first=None, moves=None) -> tuple:
    """The vehicle through the forces ``Q`` (T, n) with the ground ``road`` (T, wheels) under it, from ``state`` (default: at rest under
    the forces ``first``, or the first row's). ``moves``: how fast the ground goes up under the wheels, when ``road`` is a part cut out. -> (states (T, 2n): q and its speeds, the state after the last row, tyre load (T, wheels), 1 = standing)."""
    n, T = body.n, len(Q)
    if moves is None:
        moves = np.gradient(road, dt, axis=0) if T > 1 else np.zeros_like(road)
    press = road * body.kt + moves * body.ct + body.still              # a tyre's load = press - state @ KT
    F = Q + (press - body.still) @ body.JW
    P, G, fine, start, after = _powers(body, dt)
    if state is None:
        X = _at_rest(body, F[0] - Q[0] + (Q[0] if first is None else first), press[0], fine)
    else:
        X = np.array(state, float)
    # ---- the straight steps, a block at a time: X[k] = X0 @ P^k + the forces before k, each through the steps after it
    PT, m = P.T, 2 * n
    U = F @ G.T
    KT = body.press()
    out = np.empty((T, m))
    i, calm = 0, 0
    while i < T:
        if calm <= 0 and i + 1 < T:
            b = min(BLOCK, T - 1 - i)
            Y = (X @ start[:, :b * m] + U[i:i + b].ravel() @ after[:b * m, :b * m]).reshape(b, m)
            Z = np.concatenate([X[None], Y])
            ok = body.straight(Z, press[i:i + b + 1], KT)
            good = b if ok[:-1].all() else int(np.argmin(ok[:-1]))     # (a state is right when all before it were straight)
            out[i:i + good + 1] = Z[:good + 1]
            X = Z[good]
            i += good
            if good == b:
                if i == T - 1:
                    break
                continue
            calm = BLOCK
        out[i] = X
        bent = not body.straight(X[None], press[i:i + 1], KT)[0]
        X = body.bend(X, F[i], press[i], fine, KT) if bent else X @ PT + U[i]
        calm = BLOCK if bent else calm - 1
        i += 1
    if i == T - 1:                                                     # (the last row came from a block: one step on)
        X = out[-1] @ PT + U[-1] if body.straight(out[-1:], press[-1:], KT)[0] else body.bend(out[-1], F[-1], press[-1], fine, KT)
    return out, X, np.maximum(press - out @ KT, 0.0) / body.still


def _at_rest(body: Body, f, press, fine) -> np.ndarray:
    """Where it stands under these forces, a tyre in the air or a spring at its end counted."""
    n, KT = body.n, body.press()
    X = np.r_[np.linalg.solve(body.K, f), np.zeros(n)]
    for _ in range(4000):
        if body.straight(X[None], press[None], KT)[0]:
            Y = np.r_[np.linalg.solve(body.K, f), np.zeros(n)]
            if body.straight(Y[None], press[None], KT)[0]:
                return Y
        Y = body.bend(X, f, press, fine, KT)
        Y[n:] *= 0.98
        done = np.abs(Y - X).max() < 1e-12
        X = Y
        if done:
            break
    X[n:] = 0.0
    return X


# ----------------------------------------------------------------------------------------------- the way

@dataclass
class Way:
    """One row per picture: where the point (``at``, 0) of the vehicle goes over the ground, the way the vehicle looks, the
    height of the ground there as the way has it (it says the level), and how it speeds up along and across itself (m/s²)."""
    x: np.ndarray
    y: np.ndarray
    heading: np.ndarray
    z: np.ndarray
    along: np.ndarray
    across: np.ndarray
    at: float = 0.0
    fps: float = 25.0


def way_of(track, x, y, heading, z, at: float, fps: float) -> Way:
    """From a drive's ``Track`` (its ``u``, ``v``, ``r``) and where the vehicle really stands per picture."""
    h = np.unwrap(np.asarray(heading, float))
    off = h - np.asarray(track.heading, float)                         # (a thing may look another way than its path's front)
    u, v, r = (np.asarray(q, float) for q in (track.u, track.v, track.r))
    if len(u) > 1:
        a = np.gradient(u, 1.0 / fps) - r * v
        b = np.gradient(v, 1.0 / fps) + r * u
    else:
        a = b = np.zeros(len(u))
    c, s = np.cos(off), np.sin(off)
    return Way(np.asarray(x, float), np.asarray(y, float), h, np.asarray(z, float), a * c + b * s, b * c - a * s, float(at),
               float(fps))


def _smooth(a: np.ndarray, sigma: float) -> np.ndarray:
    """A bell curve along the last axis; the ends go on as they come in (a climb stays a climb, standing stays standing)."""
    if sigma < 0.5 or a.shape[-1] < 2:
        return a
    r = int(3 * sigma) + 1
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    i = np.minimum(np.arange(1, r + 1), a.shape[-1] - 1)
    pad = np.concatenate([2 * a[..., :1] - a[..., i[::-1]], a, 2 * a[..., -1:] - a[..., -1 - i]], -1)
    n = pad.shape[-1] + len(k) - 1
    m = 1 << (n - 1).bit_length()
    base = pad[..., :1]                                                # (so that a constant comes out as it went in)
    full = np.fft.irfft(np.fft.rfft(pad - base, m) * np.fft.rfft(k, m), m)
    return full[..., 2 * r:2 * r + a.shape[-1]] + base


def _finer(v: np.ndarray, sub: int) -> np.ndarray:
    """``sub`` moments per picture on a smooth curve through the rows; where it stands it stands."""
    n = len(v)
    if n < 2:
        return v.copy()
    d = np.diff(v)
    m = np.empty(n)
    m[1:-1] = np.where((np.abs(d[1:]) < 1e-9) | (np.abs(d[:-1]) < 1e-9), 0.0, (d[1:] + d[:-1]) / 2)
    m[0], m[-1] = d[0], d[-1]
    t = (np.arange((n - 1) * sub) % sub) / sub
    i = np.arange((n - 1) * sub) // sub
    t2, t3 = t * t, t * t * t
    out = v[i] + (3 * t2 - 2 * t3) * d[i] + (t3 - 2 * t2 + t) * m[i] + (t3 - t2) * m[i + 1]
    return np.r_[out, v[-1]]


def _looks(body: Body, ground, cx, cy, h, z, lean) -> np.ndarray:
    """(wheels, T): how high the ground under each wheel lifts it, looked at every ``LOOK`` metres. ``lean`` = (which way up stands
    on the plane (3, T), how much it goes up to the left (T,)): the wheel's middle stands off the plane, not above it."""
    up, bank = lean
    out = np.empty_like(cx)
    for i, w in enumerate(body.wheels):
        d = np.r_[0.0, np.cumsum(np.hypot(np.diff(cx[i]), np.diff(cy[i])) + 0.1 * np.abs(np.diff(h[i])))]
        want = np.unique(np.searchsorted(d, np.arange(0.0, d[-1] + LOOK, LOOK)).clip(0, len(d) - 1))
        want = np.unique(np.r_[0, want, len(d) - 1])
        got = VG.rest(ground, cx[i, want] + w.r * up[0, want], cy[i, want] + w.r * up[1, want], h[i, want], z[i, want], w.r, w.w,
                      bank[want]) - w.r * up[2, want]
        first = np.r_[True, np.diff(d[want]) > 0]
        out[i] = np.interp(d, d[want][first], got[first])
    return out


def _climbs(lift, cx, cy) -> np.ndarray:
    """The ground under each wheel with what is too steep to roll up made a slope of ``CLIMB`` before it: a box in the way or the far
    side of a hole lifts the vehicle, it does not throw it."""
    if lift.shape[1] < 2:
        return lift
    d = CLIMB * np.concatenate([np.zeros((len(lift), 1)), np.cumsum(np.hypot(np.diff(cx), np.diff(cy)), axis=1)], axis=1)
    return np.maximum(np.maximum.accumulate((lift - d)[:, ::-1], axis=1)[:, ::-1] + d, lift)


def climbed(extra, fast: float, gap: float):
    """How much more than the ``extra`` of before it can have climbed ahead of a kerb ``gap`` s on (m): what it sees only now does not throw it up."""
    return extra + max(1.0, 1.5 * CLIMB * fast) * gap


def _begun(real, lift, fast, dt: float) -> np.ndarray:
    """``lift`` as somebody sees it who does not know the way on: nothing of a kerb while it stands, then no faster than ``climbed``."""
    more = lift - real
    if not (more > 1e-6).any():
        return lift
    out, last = real.copy(), more[:, 0] * (fast[0] > STANDS)
    for k in np.nonzero((more > 1e-6).any(0))[0].tolist():
        if fast[k] <= STANDS:
            continue
        before = out[:, k - 1] - real[:, k - 1] if k else last
        out[:, k] = real[:, k] + np.minimum(more[:, k], climbed(before, fast[k], dt))
    return out


# ----------------------------------------------------------------------------------------------- the ride

@dataclass
class Ride:
    """One row per picture (``len(way.x)`` of the drive, then the ``tail`` in which it comes to rest)."""
    place: np.ndarray             # (n, 4, 4): vehicle frame -> world
    travel: dict                  # wheel key -> (n,) m against the body, + = up
    load: dict                    # wheel key -> (n,) its load, 1 = standing still, 0 = in the air
    rolled: dict                  # wheel key -> (n,) metres it rolled over the ground, + = forward
    pitch: np.ndarray             # rad against the plane it stands on
    roll: np.ndarray
    tail: int                     # rows after the drive's last one
    state: tuple                  # to go on from: (place of the last drive row, its state there and in each row of the tail)
    notes: list = field(default_factory=list)
    air: np.ndarray | None = None      # (wheels, n): in the air
    squash: float = 0.0           # m its tyres give standing still (``core/vehicle_tyres.py``); 0 = they stay round
    contact: dict = field(default_factory=dict)      # wheel key -> (reach (n,), normal (n, 3)) of the ground under it, when they squash


def solve(spec: dict, way: Way, ground, feel: Feel | None = None, kind: str = "", limits: dict | None = None,
          state=None, tail: bool = True, crest: bool = True, walls: dict | None = None, stood=None,
          driven: bool = False) -> Ride:
    """The vehicle of ``spec`` (``core/vehicle_rig.py``) along ``way`` over ``ground`` (``height(x, y, z)``: ``vehicle_ground.Fine``).
    ``stood(rows, speed, bend)`` -> the bend its wheels stand for, with the stops in which somebody turned them over (task 0916b).
    ``driven``: somebody drove it: standing before a kerb it has not begun to climb it, and it starts to as it was seen (``core/vehicle_live.py``).
    ``walls``: wheel key -> how high its tyre's wall is: its tyres squash as its text says, and it stands that much lower."""
    body = Body(spec, feel or feel_of(spec), kind, limits)
    W, fps, rows = body.wheels, way.fps, len(way.x)
    sub = max(int(math.ceil(1.0 / (fps * STEP) - 1e-9)), 1)
    dt = 1.0 / (fps * sub)
    px, py, h, z = (_finer(np.asarray(v, float), sub) for v in (way.x, way.y, way.heading, way.z))
    T = len(px)
    at = np.arange(T) / sub
    along, across = (_smooth(np.interp(at, np.arange(rows), v), 0.04 / dt) for v in (way.along, way.across))
    c, s = np.cos(h), np.sin(h)
    # ---- how each wheel stands, from the bend of the way (held while it stands)
    xl = V.turn_line(spec)
    turn = np.gradient(h) if T > 1 else np.zeros(T)
    mx = px + c * (xl - way.at)
    my = py + s * (xl - way.at)
    go = np.gradient(mx) * c + np.gradient(my) * s if T > 1 else np.zeros(T)
    rolls = np.abs(go) > 1e-6
    bend = np.where(rolls, turn / np.where(rolls, go, 1.0), 0.0)
    if rolls.any():
        i = np.maximum.accumulate(np.where(rolls, np.arange(T), -1))
        bend = np.where(i >= 0, bend[np.maximum(i, 0)], bend[int(np.argmax(rolls))])
    most = max(abs(V.curve_of(spec, V.largest_steer(spec))), 1e-6)
    if stood is not None:
        bend = np.asarray(stood(at, np.abs(go) / dt, bend), float)
    bend = np.clip(bend, -most, most)
    hw = np.stack([h + (np.arctan2(bend * (w.x - xl), 1.0 - bend * w.y) if w.steered else 0.0) for w in W])
    # ---- the plane, and where the wheels then stand (a slope shortens the vehicle on the map: twice)
    A, pin = _plane_of(body)
    p = np.zeros((3, T))
    zs = np.broadcast_to(z, (len(W), T))                               # each wheel's own height: it says the level
    for _ in range(2):
        fx, fy = 1.0 / np.sqrt(1.0 + p[1] ** 2), 1.0 / np.sqrt(1.0 + p[2] ** 2)
        cx = np.stack([px + c * (w.x - way.at) * fx - s * w.y * fy for w in W])
        cy = np.stack([py + s * (w.x - way.at) * fx + c * w.y * fy for w in W])
        real = _looks(body, ground, cx, cy, hw, zs, (_up(c, s, p), p[2]))
        lift = _climbs(real, cx, cy)
        if driven and T > 1:
            fast = (np.hypot(np.gradient(px), np.gradient(py)) + np.abs(turn) * float(np.hypot(*(np.array([(w.x - way.at, w.y) for w in W]).T)).max())) / dt
            lift = _begun(real, lift, fast, dt)
        p = _smooth(pin @ lift, PLANE_S / dt)
        zs = A @ p
        p[1] /= fx
        p[2] /= fy
    fx, fy = 1.0 / np.sqrt(1.0 + p[1] ** 2), 1.0 / np.sqrt(1.0 + p[2] ** 2)
    flat = np.stack([p[0] + p[1] * fx * A[i, 1] + p[2] * fy * w.y for i, w in enumerate(W)])
    left = (lift - flat).T
    # ---- the forces: speeding up, bends, slopes, the load, and what the plane itself does
    Q, hill = _forces(body, A, p, fx, fy, along, across, _speeding_up(p, fx, fy, dt) if crest and T > 4 else None)
    first = None
    if state is not None and np.shape(state[1]) == (2 * body.n,) and _same_place(state[0], px[0], py[0], h[0], way.at):
        first = state[1]
    # (it stands or rolls along before the first picture: what it does from there on it does not lean for yet)
    ends = body.leans(np.array([hill[0][0], hill[0][-1]]), np.array([across[0] + hill[1][0], hill[1][-1]])) + body.weigh
    q, X, load = run(body, Q, left, dt, first, ends[0])
    pick = np.arange(0, T, sub)
    q, load, end = q[pick], load[pick], 0
    states = q[-1:]
    held = [v[pick] for v in (px, py, h, *p)]
    if tail:
        more, X2, load2 = run(body, np.repeat(ends[1:], int(TAIL * fps) * sub + 1, 0),
                              np.repeat(left[-1:], int(TAIL * fps) * sub + 1, 0), dt, X)
        more, load2 = more[sub - 1::sub], load2[sub - 1::sub]          # (its first row is one moment after the drive's last)
        away = np.nonzero(np.abs(more[:, :body.n] - more[-1, :body.n]).max(1) > STILL)[0]
        end = min(int(away[-1]) + 2, len(more)) if len(away) else 0
        q, load = np.concatenate([q, more[:end]]), np.concatenate([load, load2[:end]])
        states = q[-1 - end:]
        held = [np.concatenate([v, np.repeat(v[-1:], end)]) for v in held]
    q = q[:, :body.n]
    place = _places(body, way.at, held, q)
    travel = np.clip((q @ (body.JW - body.JB).T).T, *(np.array([w.travel for w in W]).T[:, :, None]))
    rows = np.r_[pick, np.full(end, T - 1)]
    _stand(body, spec, ground, place, travel, (q @ body.JW.T - left[rows]).T, hw[:, rows], zs[:, rows])
    rolled = _rolled(W, cx, cy, hw, lift)[:, pick]
    out = Ride(place, {}, {}, {}, q[:, 1], q[:, 2], end, (_pose(px[-1], py[-1], h[-1], way.at), states))
    out.air = np.zeros((len(W), len(q)), bool)
    for i, w in enumerate(W):
        out.travel[w.key] = travel[i]
        out.load[w.key] = load[:, i]
        out.air[i] = load[:, i] <= 0.0
        out.rolled[w.key] = np.r_[rolled[i], np.repeat(rolled[i, -1], end)]
    if walls and VT.pressure_of(spec) != VT.ROUND:
        _squash(body, spec, ground, out, walls, hw[:, rows], zs[:, rows])
    out.notes = _said(spec, body, out, way, (lift - real).max(0)[pick])
    return out


def _plane_of(body: Body) -> tuple:
    """((wheels, 3) a plane's height, pitch and roll -> its height at each wheel, and back)."""
    A = np.array([[1.0, w.x - body.mid, w.y] for w in body.wheels])
    if np.ptp(A[:, 1]) < 0.05:
        A[:, 1] = 0.0                                                  # (one axle: it does not tip over)
    return A, np.linalg.pinv(A)


def _speeding_up(p, fx, fy, dt: float) -> np.ndarray:
    """(3, T): how the plane speeds up: height, pitch, roll. Nothing at the ends of the way."""
    acc = np.gradient(np.gradient(np.stack([p[0], p[1] * fx, p[2] * fy]), dt, axis=1), dt, axis=1)
    acc[:, :2] = acc[:, -2:] = 0.0
    return acc


def _forces(body: Body, A, p, fx, fy, along, across, acc=None) -> tuple:
    """((T, n) forces: speeding up, bends, slopes, the load, and what the plane itself does (``acc``), the slopes' pull (ahead, left))."""
    W = body.wheels
    hill = GRAVITY * p[1] * fx, GRAVITY * p[2] * fy
    Q = body.leans(along + hill[0], across + hill[1]) + body.weigh
    if acc is not None:
        # (each mass feels the plane under it speed up: the body its three ways, an axle at its place)
        Q[:, :3] -= (acc * body.M[:3, None]).T
        for a in {w.axle for w in W}:
            on = [i for i, w in enumerate(W) if w.axle == a and body.sprung[i]]
            if not on:
                continue
            cols = np.nonzero(np.abs(body.JW[on]).sum(0))[0]
            up = (A[on] @ acc).T                                       # each wheel's
            if len(on) == 2 and np.count_nonzero(body.JW[on[0]]) == 2:      # a rigid axle: up and roll
                y = [W[i].y for i in on]
                up = np.stack([up.mean(1), (up[:, 0] - up[:, 1]) / (y[0] - y[1])], -1)
                Q[:, cols] -= up * body.M[cols]
            else:
                for j, i in enumerate(on):
                    q = int(np.argmax(np.abs(body.JW[i])))
                    Q[:, q] -= up[:, j] * body.M[q]
    return Q, hill


def _up(c, s, p) -> np.ndarray:
    n = np.sqrt(1.0 + p[1] ** 2 + p[2] ** 2)
    return np.stack([(-p[1] * c + p[2] * s) / n, (-p[1] * s - p[2] * c) / n, 1.0 / n])


def _pose(x, y, h, at) -> tuple:
    return float(x), float(y), float(h), float(at)


def _same_place(was, x, y, h, at) -> bool:
    c, s = math.cos(h), math.sin(h)
    cw, sw = math.cos(was[2]), math.sin(was[2])
    return (math.hypot(x - c * at - was[0] + cw * was[3], y - s * at - was[1] + sw * was[3]) < 0.05
            and abs(math.remainder(h - was[2], 2 * math.pi)) < math.radians(3.0))


def _places(body: Body, at: float, held, q) -> np.ndarray:
    """(n, 4, 4): the plane's place times the ride's."""
    x, y, h, z, a, b = held
    n = len(x)
    ex = np.stack([np.cos(h), np.sin(h), a], -1)
    ex /= np.linalg.norm(ex, axis=1)[:, None]
    ey = np.stack([-np.sin(h), np.cos(h), b], -1)
    ez = VL.cross(ex, ey)
    ez /= np.linalg.norm(ez, axis=1)[:, None]
    ey = VL.cross(ez, ex)
    R = np.stack([ex, ey, ez], -1)
    t, r = q[:, 1], q[:, 2]
    ct, st, cr, sr = np.cos(t), np.sin(t), np.cos(r), np.sin(r)
    o, i = np.zeros(n), np.ones(n)
    lean = np.stack([np.stack([ct, o, -st], -1), np.stack([o, i, o], -1), np.stack([st, o, ct], -1)], 1) @ \
        np.stack([np.stack([i, o, o], -1), np.stack([o, cr, -sr], -1), np.stack([o, sr, cr], -1)], 1)
    G = np.zeros((n, 4, 4))
    G[:, 3, 3] = 1.0
    G[:, :3, :3] = R @ lean
    mid = np.array([body.mid, 0.0, 0.0])
    # ``z`` = the plane under the weight's place: the way's point lies ``at`` along it
    P = np.stack([x, y, z], -1) + ex * (body.mid - at) * np.array([1.0, 1.0, 0.0])
    G[:, :3, 3] = P + ez * q[:, :1] - G[:, :3, :3] @ mid
    return G


def _stand(body: Body, spec, ground, place, travel, off, hw, z) -> None:
    """The ride is worked out with small angles; the picture is not. Each wheel is put exactly where its tyre says (``off`` = above,
    + , or in, -, the ground (wheels, n)), and what a spring at its end cannot take lifts the body: nothing sinks in."""
    d = np.empty_like(travel)
    up = place[:, 2, 2]
    for on in _sizes(body):                                            # (wheels of one size at once)
        d[on] = (off[on] - _gaps(spec, [body.wheels[i] for i in on], place, travel[on], ground, hw[on], z[on])) / up
    lo, hi = np.array([w.travel for w in body.wheels]).T[:, :, None]
    want = travel + d
    sunk = np.maximum(want - hi, 0.0)
    lift = sunk.max(0)
    lift[lift < 2e-3] = 0.0                                            # (a wheel without a spring is a hair off anyway)
    place[:, :3, 3] += place[:, :3, 2] * lift[:, None]
    travel[:] = np.clip(want - lift, lo, hi)


def _sizes(body: Body) -> list:
    """The numbers of the wheels, those of one size together."""
    by: dict = {}
    for i, w in enumerate(body.wheels):
        by.setdefault((w.r, w.w), []).append(i)
    return list(by.values())


def _squash(body: Body, spec, ground, ride: Ride, walls: dict, hw, z) -> None:
    """Its tyres give (task 0847e): it stands lower by what they give standing still. What they give more or less on the way is in the
    places already – ``run`` counts each tyre as a spring – so a hub's height above the ground says how flat its tyre is."""
    d = ride.squash = VT.still(body.sink, [walls[w.key] for w in body.wheels], VT.pressure_of(spec))
    place = ride.place
    place[:, :3, 3] -= place[:, :3, 2] * d
    for i, w in enumerate(body.wheels):
        at = V.centre(spec["axles"][w.axle]["sides"][w.side])
        hub = place[:, :3, :3] @ at + place[:, :3, 3] + place[:, :3, 2] * ride.travel[w.key][:, None]
        gap = _gap(spec, w, place, ride.travel[w.key], ground, hw[i], z[i])
        bank = place[:, 2, 1] / np.hypot(place[:, 0, 1], place[:, 1, 1])
        ride.contact[w.key] = VT.contact(ground, hub, gap, hw[i], bank, z[i], w.r, w.w, d, walls[w.key])


def _gap(spec, w: Wheel, place, travel, ground, heading, z) -> np.ndarray:
    """(n,) metres a wheel's round stands above (+) the ground, from the places alone."""
    return _gaps(spec, [w], place, travel[None], ground, np.asarray(heading)[None], np.asarray(z)[None])[0]


def _gaps(spec, wheels: list, place, travel, ground, heading, z) -> np.ndarray:
    """(wheels, n): ``_gap`` for wheels of one size at once."""
    at = np.array([V.centre(spec["axles"][w.axle]["sides"][w.side]) for w in wheels])
    c = np.einsum("nij,wj->wni", place[:, :3, :3], at) + place[:, :3, 3] + place[:, :3, 2] * travel[:, :, None]
    bank = np.broadcast_to(place[:, 2, 1] / np.hypot(place[:, 0, 1], place[:, 1, 1]), travel.shape)
    r, w = wheels[0].r, wheels[0].w
    return c[..., 2] - VG.rest(ground, c[..., 0], c[..., 1], heading, z, r, w, bank).reshape(travel.shape)


def _rolled(W, cx, cy, hw, lift) -> np.ndarray:
    """(wheels, T): metres of ground under each wheel, up and down hill counted, + = the way it looks."""
    d = np.diff(cx, axis=1), np.diff(cy, axis=1)
    mid = (hw[:, 1:] + hw[:, :-1]) / 2
    ahead = d[0] * np.cos(mid) + d[1] * np.sin(mid)
    up = np.where(np.abs(ahead) > 1e-9, np.diff(lift, axis=1), 0.0)
    up = np.clip(up, -np.abs(ahead), np.abs(ahead))                    # (it does not roll up the front of a kerb)
    step = np.sign(ahead) * np.hypot(ahead, up)
    return np.concatenate([np.zeros((len(W), 1)), np.cumsum(step, axis=1)], axis=1)


def _said(spec, body: Body, ride: Ride, way: Way, steep) -> list:
    """What is worth a word: a step no wheel rolls up (``steep``: how much of a slope was made of it, m), wheels in the air."""
    notes = []
    n = len(way.x)
    d = np.r_[0.0, np.cumsum(np.hypot(np.diff(way.x), np.diff(way.y)))]
    if steep.max(initial=0.0) > STEEP:
        return [f"a step or a hole too steep to drive over lies in its way at {d[int(np.argmax(steep))]:.0f} m: lead the path round "
                "it, or put a ramp there"]
    air = ride.air[:, :n]
    if air.any():
        long = [_longest(row) for row in air]
        i = int(np.argmax([b - a for a, b in long]))
        a, b = long[i]
        if (b - a) / way.fps >= 0.08:
            every = air.all(0)
            who = "all its wheels leave" if every.any() else f"its {V.wheel_words(spec, body.wheels[i].axle, body.wheels[i].side).lower()} wheel leaves"
            notes.append(f"{who} the ground at {d[a]:.0f} m – slower there keeps it down")
    return notes


def _longest(row) -> tuple:
    e = np.diff(np.r_[0, row.astype(int), 0])
    a, b = np.nonzero(e > 0)[0], np.nonzero(e < 0)[0]
    if not len(a):
        return 0, 0
    i = int(np.argmax(b - a))
    return int(a[i]), int(b[i])


def planted(spec: dict, ride: Ride, ground, way: Way) -> np.ndarray:
    """(m,) How far (m) each tyre's round stands over (+) or in (-) the ground at every picture, wheels in the air left out: the
    check a viewer would do, from the places alone."""
    out, n = [], len(way.x)
    for w in Body(spec).wheels:
        g = _gap(spec, w, ride.place[:n], ride.travel[w.key][:n], ground, way.heading, way.z)
        out.append(g[ride.load[w.key][:n] > 0.0])
    return np.concatenate(out)
