"""Jets and sprays of water, NumPy only, no Blender (task 0898c): fire monitor, hand hose, cone, mist, water curtain, spray
bar, high-pressure lance, dust-binding mist, washing, a broken pipe, foam.

**A picture is a formula of the time, never a simulation.** Water that left the nozzle at a moment was sent from where the
nozzle stood *then*, at the speed it had *then*; from there its way through the air is worked out. So the arc of a monitor
that swings bends by itself, older water flies on where it was sent, and a jump gives what playing gives.

* ``KINDS`` = the ready kinds; ``Spec`` = one nozzle's choices (kind, litres a minute, bar, spread, width). The opening
  follows from litres and bar.
* A nozzle sends **rays**: its water split over a few directions (``rays``), in the nozzle's own coordinates: **+Z is the way
  the water goes**, X is across (a bar's length, a fan's width).
* ``Way`` = where the nozzle stood picture by picture and how far it was open. ``Paths`` = the way of the water sent at each
  picture, per ray, in steps of its age; worked out when asked for, kept.
* ``Hits`` = where that water meets something (age, direction of the surface, which surface).
* ``picture(...)`` = what to draw at a moment: the unbroken water (a tube), lumps that become drops, fine water that falls out
  of the jet, puffs of mist, splashes.

Looks right, is no calculation of forces or of a fire engine's reach; the reach is held to a published table
(``tests/test_jets.py``). Metres, seconds, degrees, litres a minute, bar."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field, replace

import numpy as np

F = np.float32
G = 9.81
STEPS = 44                       # ages at which a way is worked out
NONE = np.float32(1e9)           # "never"

JET, CONE, FAN, BAR, BURST = "JET", "CONE", "FAN", "BAR", "BURST"


@dataclass(frozen=True)
class Kind:
    id: str
    label: str
    text: str
    shape: str
    flow: float                  # litres a minute
    bar: float
    spread: float                # degrees, the whole angle (a full jet: how much it widens)
    width: float = 0.0           # m, of a bar
    drop: float = 0.0            # mm; 0 = a full jet: its drops follow from its opening
    mist: float = 0.3            # how much hangs in the air
    air: float = 0.0             # m/s of air blown along with it (a mist cannon's fan)
    start: float = 0.6           # s until the full pressure is there …
    stop: float = 0.9            # … and until the last dribble
    foam: bool = False
    height: float = 0.0          # what the button aims at: degrees above level when the part does not say


KINDS = {k.id: k for k in (
    Kind("MONITOR", "Fire monitor", "The big nozzle on a fire engine or fire boat: a full jet of 60 m and more", JET, 3000, 8, 2.4,
         mist=0.5, start=1.6, stop=2.0, height=32),
    Kind("HOSE", "Hand hose", "A full jet from a hose held by hand, about 30 m", JET, 200, 6, 3.0, mist=0.35, start=0.7, stop=0.9, height=25),
    Kind("CONE", "Cone", "A hand nozzle turned to a spray: a wide cone of drops", CONE, 400, 6, 45, drop=1.2, mist=0.6, start=0.6,
         stop=0.7, height=10),
    Kind("MIST", "Mist", "Very fine drops that hang in the air and drift with the wind", CONE, 120, 8, 60, drop=0.25, mist=1.6, start=0.6,
         stop=0.5, height=5),
    Kind("CURTAIN", "Water curtain", "A wall of water that stands up like a fan, to keep heat or smoke back", FAN, 800, 6, 170, drop=1.6,
         mist=0.7, start=0.9, stop=0.9, height=90),
    Kind("BAR", "Spray bar", "A row of small nozzles across a truck, down to the road", BAR, 900, 2, 70, width=2.4, drop=1.6, mist=0.35,
         start=0.4, stop=0.8, height=-70),
    Kind("LANCE", "High-pressure lance", "A thin, hard, flat jet for cleaning, a metre or two long", FAN, 20, 180, 18, drop=0.3, mist=1.1,
         start=0.15, stop=0.15, height=-35),
    Kind("DUST", "Dust-binding mist", "A fan blows fine water far out: a mist cannon, a sweeper, a crusher", CONE, 60, 10, 16, drop=0.35,
         mist=1.5, air=24, start=1.5, stop=1.2, height=25),
    Kind("WASH", "Cooling and washing", "A flat, soft spray that rinses or cools what is under it", FAN, 60, 2.5, 60, drop=1.3, mist=0.2,
         start=0.3, stop=0.7, height=-60),
    Kind("BURST", "Broken pipe", "Water bursts out of a crack: uneven, in all directions, in pulses", BURST, 1500, 3, 70, drop=3, mist=0.4,
         start=0.25, stop=1.8, height=70),
    Kind("FOAM", "Foam", "Fire-fighting foam: white, thick, in lumps; it lies where it lands", JET, 2400, 7, 4.0, mist=0.12, start=1.8,
         stop=2.0, foam=True, height=32),
)}
ORDER = tuple(KINDS)

LIMITS = {"flow": (0.5, 40000.0), "bar": (0.2, 400.0), "spread": (0.5, 180.0), "width": (0.0, 40.0)}
WIDEST = 150.0                   # degrees, of a jet that is round


@dataclass(frozen=True)
class Spec:
    kind: str = "MONITOR"
    flow: float = 3000.0
    bar: float = 8.0
    spread: float = 2.4
    width: float = 0.0
    seed: int = 0

    @property
    def k(self) -> Kind:
        return KINDS.get(self.kind, KINDS["MONITOR"])

    def fit(self) -> "Spec":
        """The same with every number in its range."""
        def in_(key, v):
            lo, hi = LIMITS[key]
            v = float(v)
            return min(max(v, lo), hi) if math.isfinite(v) else getattr(self.k, key)
        wide = in_("spread", self.spread)
        if self.k.shape in (JET, CONE, BURST):                   # (round: at 180 degrees nothing would go ahead any more)
            wide = min(wide, WIDEST)
        return replace(self, kind=self.k.id, flow=in_("flow", self.flow), bar=in_("bar", self.bar), spread=wide,
                       width=in_("width", self.width))

    @property
    def speed(self) -> float:
        """m/s at the nozzle."""
        return 0.97 * math.sqrt(2 * self.bar * 1e5 / 1000.0)

    @property
    def outlets(self) -> int:
        """How many openings share the water."""
        return max(int(round(self.width / 0.2)), 3) if self.k.shape == BAR else 1

    @property
    def opening(self) -> float:
        """m: the diameter that lets this much through."""
        return math.sqrt(4 * self.flow / 60000.0 / self.outlets / (math.pi * self.speed))


def preset(kind: str, seed: int = 0) -> Spec:
    k = KINDS[kind]
    return Spec(k.id, k.flow, k.bar, k.spread, k.width, seed)


# ------------------------------------------------------------------------------------------------ a nozzle named on a part

MARK = "fr_jet"                  # the custom property a vehicle's maker writes (tasks/0898/JET-API.md)


def mark(kind: str, at, way, across=None, name: str = "", flow=None, bar=None, spread=None, width=None) -> str:
    """One nozzle as text, in its part's own coordinates (m)."""
    if kind not in KINDS:
        raise ValueError(f"no such kind of jet: {kind!r}")
    d = {"kind": kind, "at": [round(float(x), 5) for x in at], "way": [round(float(x), 5) for x in way]}
    if across is not None:
        d["across"] = [round(float(x), 5) for x in across]
    if name:
        d["name"] = str(name)
    d.update({k: float(v) for k, v in (("flow", flow), ("bar", bar), ("spread", spread), ("width", width)) if v is not None})
    if not all(math.isfinite(d[k]) for k in ("flow", "bar", "spread", "width") if k in d):
        raise ValueError("a nozzle's numbers must be numbers")
    if across is not None and max(map(abs, d["across"])) < 1e-9:
        raise ValueError("a nozzle's direction across has no length")
    text = json.dumps(d)
    if not read_marks(text):
        raise ValueError("a nozzle needs a place and a direction of three numbers")
    return text


def marks(texts) -> str:
    return "[" + ", ".join(texts) + "]"


def read_marks(text) -> list:
    """The nozzles in ``text``; what cannot be read is left out."""
    try:
        got = json.loads(text) if isinstance(text, str) else text
    except ValueError:
        return []

    def three(v):
        ok = isinstance(v, (list, tuple)) and len(v) == 3 and all(isinstance(x, (int, float)) and math.isfinite(x) for x in v)
        return tuple(float(x) for x in v) if ok else None
    out = []
    for d in got if isinstance(got, list) else [got]:
        if not isinstance(d, dict) or not isinstance(d.get("kind"), str) or d["kind"] not in KINDS:
            continue
        at, way, across = three(d.get("at")), three(d.get("way")), three(d.get("across"))
        if at is None or way is None or max(map(abs, way)) < 1e-9:
            continue
        if across is not None and max(map(abs, across)) < 1e-9:
            across = None
        num = {k: float(d[k]) for k in ("flow", "bar", "spread", "width")
               if isinstance(d.get(k), (int, float)) and not isinstance(d.get(k), bool) and math.isfinite(d[k])}
        s = replace(preset(d["kind"]), **num).fit()
        out.append({"kind": d["kind"], "at": at, "way": way, "across": across, "name": str(d.get("name") or KINDS[d["kind"]].label), "spec": s})
    return out


# ------------------------------------------------------------------------------------------------ chance, always the same

_N = 1 << 16
_R = np.random.default_rng(8980)
_U = _R.random((_N, 8), dtype=F)                                 # chance per piece of water, by its number
_GAUSS = _R.standard_normal((_N, 3)).astype(F)
_WAVE = _R.standard_normal((64, 1024)).astype(F)                 # slow noise: rows of nodes


def _slow(row, x):
    """Slow noise (about -2 … 2) of row ``row`` at ``x`` (nodes 1 apart), smooth, repeats after 1024."""
    i = np.floor(x)
    f = (x - i).astype(F)
    i = i.astype(np.int64)
    f = f * f * (3 - 2 * f)
    row = np.asarray(row) % 64
    return _WAVE[row, i % 1024] * (1 - f) + _WAVE[row, (i + 1) % 1024] * f


# ------------------------------------------------------------------------------------------------ how it leaves the nozzle

@dataclass
class Rays:
    o: np.ndarray                # (R, 3) m, where it leaves, in the nozzle's coordinates
    d: np.ndarray                # (R, 3) unit
    fast: np.ndarray             # (R,) share of the speed
    wide: np.ndarray             # (R,) tan of the angle a ray widens by
    far: np.ndarray              # (R,) m: how far the air lets it run (its drag length) while whole …
    broken: np.ndarray           # (R,) … and once it is drops
    whole: np.ndarray            # (R,) m until the air takes hold of it …
    opens: np.ndarray            # (R,) … and until one sees it open


def _unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


# how a full jet is held back by the air: drag length = A x opening^B while whole, x TORN once it is drops, whole for
# WHOLE openings. Fitted to the published reach of monitors and hand nozzles (tests/test_jets.py: the makers' figures, with
# links; within 15 %)
JET_A, JET_B, TORN, WHOLE = 1200.0, 0.80, 0.20, 800.0
LOOKS = 260.0                    # openings: from here on one sees it open into ropes and drops


def rays(spec: Spec) -> Rays:
    s = spec.fit()
    k, a = s.k, math.radians(s.spread)
    rnd = np.random.default_rng(100 + s.seed)
    if k.shape == JET:
        ring = np.arange(6) * math.pi / 3
        o = np.vstack([np.zeros((1, 3)), np.stack([np.cos(ring), np.sin(ring), 0 * ring], 1) * s.opening * 0.3])
        t = math.tan(a / 2) * 0.6
        d = _unit(np.vstack([[0, 0, 1], np.stack([np.cos(ring) * t, np.sin(ring) * t, 1 + 0 * ring], 1)]))
        fast = np.r_[1.0, 0.985 + 0.02 * rnd.random(6)]
        far = np.full(7, JET_A * s.opening ** JET_B * (0.62 if k.foam else 1.0) / (1 + (max(s.spread - 3, 0) / 6) ** 1.2))
        return Rays(o, d, fast, np.full(7, math.tan(a / 2) * 0.55), far, far * TORN, np.full(7, WHOLE * s.opening * (0.5 if k.foam else 1)),
                    np.full(7, LOOKS * s.opening * (0.6 if k.foam else 1)))
    drop = (k.drop or 1.0) * 1e-3
    # many drops together drag the air along: the more water, the farther they get
    crowd = 2.0 + 2.2 * math.log10(1 + s.flow / s.outlets / 20.0)
    far0 = 2200.0 * drop * crowd
    if k.shape == CONE:
        # a filled cone, more at its rim than a flat one would have
        n = 36
        q = np.sqrt((np.arange(n) + 0.5) / n) ** 0.85
        phi = np.arange(n) * 2.399963
        th = q * a / 2
        d = np.stack([np.sin(th) * np.cos(phi), np.sin(th) * np.sin(phi), np.cos(th)], 1)
        o = d * [s.opening * 0.5, s.opening * 0.5, 0]
        fast = 0.9 + 0.1 * rnd.random(n)
        wide = np.full(n, math.tan(a / 2) / math.sqrt(n) * 1.5)
    elif k.shape == FAN:
        n = 27 if s.spread > 90 else 15
        th = (np.linspace(-0.5, 0.5, n) + (rnd.random(n) - 0.5) * 0.4 / n) * a
        tilt = (rnd.random(n) - 0.5) * 0.05
        d = _unit(np.stack([np.sin(th), tilt, np.cos(th)], 1))
        o = np.zeros((n, 3))
        fast = 0.86 + 0.14 * rnd.random(n)
        wide = np.full(n, max(a / n * 0.9, 0.03))
    elif k.shape == BAR:
        m = s.outlets
        n = 3 * m if m <= 24 else m
        each = n // m
        x = np.repeat((np.arange(m) + 0.5) / m - 0.5, each) * s.width
        th = np.tile(np.linspace(-0.33, 0.33, each) if each > 1 else [0.0], m) * a
        d = _unit(np.stack([np.sin(th), (rnd.random(n) - 0.5) * 0.04, np.cos(th)], 1))
        o = np.stack([x, 0 * x, 0 * x], 1)
        fast = 0.92 + 0.08 * rnd.random(n)
        wide = np.full(n, a / each * 0.55)
    else:                                                        # BURST
        n = 14
        th = np.abs(rnd.normal(0, 0.5, n)).clip(0, 1) * a / 2
        phi = rnd.random(n) * 2 * math.pi
        d = np.stack([np.sin(th) * np.cos(phi), np.sin(th) * np.sin(phi) * 0.5, np.cos(th)], 1)
        d = _unit(d)
        o = np.stack([(rnd.random(n) - 0.5) * s.opening * 1.4, 0 * th, 0 * th], 1)
        fast = 0.45 + 0.55 * rnd.random(n)
        wide = np.full(n, 0.07)
        far0 *= 1.6
    n = len(d)
    far = far0 * (0.85 + 0.3 * rnd.random(n))
    return Rays(o, d, fast, wide, far, far * 0.7, np.full(n, max(60 * s.opening, 0.05)), np.full(n, max(60 * s.opening, 0.05)))


# ------------------------------------------------------------------------------------------------ the nozzle's own way

class Way:
    """Where the nozzle is at each picture: ``M`` (E, 4, 4) in the world, ``on`` (E,) 0 … 1 = how far it is open (the pressure's
    share). ``still`` = one place for all time (nothing built yet)."""

    def __init__(self, M, on=None, first: int = 1, fps: float = 25.0, wind=(0.0, 0.0, 0.0)):
        self.M = np.asarray(M, np.float64).reshape(-1, 4, 4)
        self.E = len(self.M)
        self.still = self.E == 1
        self.on = np.ones(self.E) if on is None else np.clip(np.nan_to_num(np.asarray(on, np.float64)), 0, 1).reshape(-1)
        self.first, self.fps = int(first), float(fps)
        self.wind = np.asarray(wind, np.float64)
        R = self.M[:, :3, :3]
        self.R = R / np.maximum(np.linalg.norm(R, axis=1, keepdims=True), 1e-12)          # (a scaled part does not scale the water)
        p = self.M[:, :3, 3]
        v = np.zeros((self.E, 3))
        if self.E > 1:                                           # the nozzle's own speed goes along with the water
            v[1:-1] = (p[2:] - p[:-2]) * 0.5
            v[0], v[-1] = p[1] - p[0], p[-1] - p[-2]
            v *= self.fps
            jump = np.linalg.norm(v, axis=1) > 60                # (put elsewhere, not moved)
            v[jump] = 0
        self.p, self.v = p, v
        self.always = bool(self.still and self.on[0] > 0)

    def at(self, tau):
        """Row (a fraction) of the moment ``tau`` (s since picture ``first``); before the first the nozzle stood as at the first."""
        return np.clip(np.asarray(tau) * self.fps, 0, self.E - 1)

    def open(self, tau):
        if self.still:
            return np.full(np.shape(tau), self.on[0], F)
        q = self.at(tau)
        i = np.floor(q).astype(np.int64)
        j = np.minimum(i + 1, self.E - 1)
        f = q - i
        return self.on[i] * (1 - f) + self.on[j] * f


# ------------------------------------------------------------------------------------------------ through the air

def ages(last: float) -> np.ndarray:
    """The moments of a way: close together where it is fast."""
    return np.linspace(0, 1, STEPS) ** 1.45 * last


def _span(spec: Spec) -> float:
    """s in which this kind of water breaks up: what its look goes by."""
    s = spec.fit()
    up = s.speed * 0.75
    last = {JET: min(2.4 * up / G * 0.62 + 1.5, 9.0), FAN: 3.0, CONE: 4.0, BAR: 1.8, BURST: 4.5}[s.k.shape]
    if s.k.id == "LANCE":
        last = 1.2
    if s.k.drop and s.k.drop < 0.5 and s.k.id != "LANCE":
        last = 6.0
    return last


LONGEST = 25.0                    # s water is followed at most


def _falls(spec: Spec, way: "Way", r: "Rays", down: float | None = None) -> float:
    """s until the last of it is down, at the steepest the nozzle ever points: ``down`` m below the nozzle, or – not known –
    well below it, or below the height 0."""
    k = spec.k
    if k.id == "LANCE" or (k.drop and k.drop < 0.5):             # (it is mist long before)
        return 0.0
    e = int(way.R[:, 2, 2].argmax())
    t = np.linspace(0, LONGEST, 91)
    d = np.einsum("ij,rj->ri", way.R[e], r.d)[None]
    v = d * (spec.speed * r.fast[None] * 1.1)[..., None] + way.v[e]
    P = fly(np.zeros_like(d), v, r, k, t, way.wind, np.broadcast_to(way.R[e][:, 2], d.shape))[0]
    deep = min(max(float(way.p[:, 2].max()) + 1.0 if down is None else down, 8.0), 150.0)
    up = (P[0, ..., 2] > -deep).any(0)
    return float(t[min(int(np.flatnonzero(up)[-1]) + 1, len(t) - 1)])


def fly(o, v, r: Rays, k: Kind, t, wind, sent=None, sub=None):
    """The way of water that leaves at ``o`` with ``v`` (…, R, 3): positions and speeds (…, R, STEPS, 3). ``sent`` = the unit
    direction the blown air goes in. ``sub`` = into how many each step is cut (None: worked out here and given back too – the
    same for every picture, or a film would hang on which pictures were asked for together)."""
    cuts = [1]
    P = np.empty((*o.shape[:-1], len(t), 3))
    V = np.empty_like(P)
    p, u = o.copy(), v.copy()
    P[..., 0, :], V[..., 0, :] = p, u
    gone = np.zeros(o.shape[:-1])

    def push(p, u, gone):
        share = np.clip((gone - r.whole) / (r.whole * 1.5 + 0.3), 0, 1)
        L = r.far * (1 - share) + r.broken * share
        w = wind
        if k.air and sent is not None:
            x = np.maximum(((p - o) * sent).sum(-1), 0)
            w = wind + sent * (k.air / (1 + (x / 9.0) ** 1.15))[..., None]
        c = u - w
        n = np.sqrt((c * c).sum(-1))
        a = -c * (n / L)[..., None]
        a[..., 2] -= G * (0.35 if k.air else 1.0)
        return a, n / L
    for j in range(1, len(t)):
        h = t[j] - t[j - 1]
        if sub is None:                                          # fine water stops within a step: smaller ones
            a, rate = push(p, u, gone)
            m = min(max(int(math.ceil(float((rate * h).max(initial=0.0)) / 0.6)), 1), 12)
            cuts.append(m)
        else:
            m = sub[j]
        q = h / m
        for _ in range(m):
            a, rate = push(p, u, gone)
            a = a / (1 + 0.5 * rate * q)[..., None]              # (never turns round by a step too long)
            mid = u + a * q / 2
            a2, rate = push(p + u * q / 2, mid, gone)
            a2 = a2 / (1 + 0.5 * rate * q)[..., None]
            p = p + mid * q
            u = u + a2 * q
            gone = gone + np.sqrt((mid * mid).sum(-1)) * q
        P[..., j, :], V[..., j, :] = p, u
    return (P, V, cuts) if sub is None else (P, V)


class Paths:
    """The ways of the water sent at each picture of ``way``, worked out when they are asked for."""

    def __init__(self, spec: Spec, way: Way, down: float | None = None):
        self.spec, self.way = spec.fit(), way
        self.k = self.spec.k
        self.r = rays(self.spec)
        self.span = _span(self.spec)
        self.t = ages(max(self.span, _falls(self.spec, way, self.r, down)))
        self.R = len(self.r.d)
        self.P = np.zeros((way.E, self.R, STEPS, 3), F)
        self.V = np.zeros_like(self.P)
        self.have = np.zeros(way.E, bool)
        r = self.r
        self.sub = fly(r.o, r.d * (self.spec.speed * 1.1), r, self.k, self.t, np.zeros(3), np.broadcast_to([0.0, 0, 1], r.d.shape))[2]
        self.air = self.last                                     # s it is in the air at most (``picture`` sets it)

    @property
    def last(self) -> float:
        return float(self.t[-1])

    def need(self, lo: int, hi: int) -> None:
        lo, hi = max(int(lo), 0), min(int(hi), self.way.E - 1)
        if self.have[lo:hi + 1].all():
            return
        lo, hi = lo // 32 * 32, min((hi // 32 + 1) * 32, self.way.E) - 1       # (a few at a time: a film plays without a step)
        i = lo + np.flatnonzero(~self.have[lo:hi + 1])
        if not len(i):
            return
        w, r = self.way, self.r
        push = np.sqrt(np.maximum(w.on[i], 0.004))               # half the pressure, 0.7 x the speed: the run-up and the dribble
        d = np.einsum("eij,rj->eri", w.R[i], r.d)
        o = w.p[i][:, None] + np.einsum("eij,rj->eri", w.R[i], r.o)
        if self.k.shape == BURST:                                # in pulses, each stream its own
            e = i / w.fps
            push = push[:, None] * (1 + 0.16 * _slow(np.arange(self.R)[None] + 20, e[:, None] * 2.3) * np.ones((1, self.R)))
        else:
            # a pump is never quite even, a hand never quite still
            push = push[:, None] * (1 + 0.006 * _slow(np.arange(self.R)[None], i[:, None] / w.fps * 3.0))
        v = d * (self.spec.speed * r.fast[None] * push)[..., None] + w.v[i][:, None]
        sent = np.broadcast_to(w.R[i][:, None, :, 2], d.shape)
        for c in range(0, len(i), 256):
            q = slice(c, c + 256)
            self.P[i[q]], self.V[i[q]] = fly(o[q], v[q], r, self.k, self.t, w.wind, sent[q], self.sub)
        self.have[i] = True

    def index(self, tau, age):
        """(picture before, share to the next, step before, share) for water sent at ``tau`` that is ``age`` old."""
        e = self.way.at(tau)
        i = np.floor(e).astype(np.int64)
        t = self.t
        j = np.clip(np.searchsorted(t, age, side="right") - 1, 0, STEPS - 2)
        g = np.clip((age - t[j]) / (t[j + 1] - t[j]), 0, 1)
        return i, (e - i).astype(F), j, g.astype(F)

    def look(self, A, ray, at):
        """``A`` (P or V) for rays ``ray`` at ``index``."""
        i, f, j, g = at
        X = A.reshape(-1, 3)
        b = (i * self.R + ray) * STEPS + j
        g = g[:, None]
        out = X.take(b, 0)
        out += (X.take(b + 1, 0) - out) * g
        if self.way.E > 1:
            b2 = (np.minimum(i + 1, self.way.E - 1) * self.R + ray) * STEPS + j
            f = f[:, None]
            out = out * (1 - f) + (X[b2] * (1 - g) + X[b2 + 1] * g) * f
        return out


def reach(spec: Spec, angle: float = 30.0, height: float = 0.0, wind: float = 0.0) -> float:
    """m from the nozzle at ``height`` m to where most of the water lands on level ground."""
    a = math.radians(angle)
    M = np.eye(4)
    M[:3, 2] = math.cos(a), 0, math.sin(a)
    M[:3, 0] = 0, -1, 0
    M[:3, 1] = np.cross(M[:3, 2], M[:3, 0])
    M[2, 3] = height
    p = Paths(spec, Way(M[None], wind=(wind, 0, 0)))
    p.need(0, 0)
    Z, X = p.P[0, :, :, 2], p.P[0, :, :, 0]
    out = []
    for z, x in zip(Z, X):
        under = np.flatnonzero((z[1:] <= 0) & (z[:-1] > 0) | (z[1:] <= 0) & (np.arange(1, len(z)) > 2))
        if not len(under):
            out.append(float(x.max()))
            continue
        j = int(under[0])
        s = z[j] / max(z[j] - z[j + 1], 1e-9)
        out.append(float(x[j] + (x[j + 1] - x[j]) * min(max(s, 0), 1)))
    return float(np.median(out))


# ------------------------------------------------------------------------------------------------ what it meets

@dataclass
class Hits:
    """Per row and ray: the ``age`` at which the water meets something (``NONE``: never), the surface's direction ``n``, which
    thing it is (``on``: a number of the app's; -1 = none, or water), and ``at`` = the place on it, in that thing's own rest
    coordinates. A row every ``step`` pictures: water sent between two rows lands between them."""
    age: np.ndarray              # (K, R)
    n: np.ndarray                # (K, R, 3)
    on: np.ndarray               # (K, R)
    at: np.ndarray | None = None      # (K, R, 3)
    step: int = 1
    walls: tuple = ()            # local samples of static walls around the first contacts

    @classmethod
    def none(cls, E: int, R: int, step: int = 1) -> "Hits":
        K = (E - 1 + step - 1) // step + 1
        n = np.zeros((K, R, 3), F)
        n[..., 2] = 1
        return cls(np.full((K, R), NONE, F), n, np.full((K, R), -1, np.int32), np.zeros((K, R, 3), F), int(step))

    def rows(self, E: int) -> np.ndarray:
        """The picture of every row."""
        return np.minimum(np.arange(len(self.age)) * self.step, E - 1)

    def met(self, e, ray):
        """(age at which water sent at picture ``e`` – a fraction – meets something, the nearest row)."""
        if len(self.age) == 1:
            return self.age[0, ray], np.zeros(len(ray), np.int64)
        q = np.asarray(e) / self.step
        i = np.clip(np.floor(q).astype(np.int64), 0, len(self.age) - 1)
        j = np.minimum(i + 1, len(self.age) - 1)
        f = np.clip(q - i, 0, 1)
        a, b = self.age[i, ray], self.age[j, ray]
        near = np.where(f > 0.5, j, i)
        same = (self.on[i, ray] == self.on[j, ray]) & (np.abs(a - b) < 0.25)
        return np.where(same, a * (1 - f) + b * f, np.where(f > 0.5, b, a)), near


def walls(hits: Hits, cast) -> tuple:
    """Sample the face near a static hit, including its edges and holes. The jet has width:
    drops sent along a neighbouring ray can reach the same face even when that ray misses.
    Keep the cost bounded for a long film or a spray over many small parts."""
    use = (hits.on == 0) & (np.abs(hits.n[..., 2]) < 0.7) & (np.linalg.norm(hits.n, axis=2) > .98)
    if not use.any():
        return ()
    P, normals = hits.at[use].astype(float), hits.n[use].astype(float)
    out = []
    todo = np.ones(len(P), bool)
    for _ in range(6):
        if not todo.any():
            break
        k = np.flatnonzero(todo)[todo.sum() // 2]
        n = normals[k] / np.linalg.norm(normals[k])
        a = np.cross([0, 0, 1], n)
        a /= np.linalg.norm(a)
        axes = np.stack([a, np.cross(n, a), n], 1)
        local = (P - P[k]) @ axes
        near = todo & (normals @ n > .98) & (abs(local[:, 2]) < .12) & (abs(local[:, :2]) < 5).all(1)
        todo[near] = False
        # A small height map in the plane of the face. Keep the actual front of ribs.
        lo = local[near, :2].min(0) - 2.8
        hi = local[near, :2].max(0) + 2.8
        pitch = max(.075, float(max(hi - lo)) / 112)
        u, v = np.mgrid[lo[0]:hi[0]:pitch, lo[1]:hi[1]:pitch]
        o = P[k] + np.stack([u.ravel(), v.ravel(), np.full(u.size, .18)], 1) @ axes.T
        z, normal = cast(0, o, -n, .36)
        face = np.where((z <= .36) & (normal @ n > .7), .18 - z, -np.inf).reshape(u.shape)
        # One sample of overlap across a rib or the edge of a cell.
        pad = np.pad(face, 1, constant_values=-np.inf)
        front = np.maximum.reduce([pad[1:-1, 1:-1], pad[2:, 1:-1], pad[:-2, 1:-1], pad[1:-1, 2:], pad[1:-1, :-2]])
        out.append((P[k], axes, lo, pitch, front))
    return tuple(out)


def _clearance(walls, P):
    """Room for a group of drops on the incoming side of each sampled face."""
    room = np.full(len(P), np.inf)
    for origin, axes, lo, pitch, front in walls:
        xyz = (P - origin) @ axes
        ij = np.rint((xyz[:, :2] - lo) / pitch).astype(int)
        i, j = ij.T
        q = np.flatnonzero((xyz[:, 2] > -6) & (i >= 0) & (j >= 0) & (i < front.shape[0]) & (j < front.shape[1]))
        room[q] = np.minimum(room[q], xyz[q, 2] - front[ij[q, 0], ij[q, 1]])
    return room


def on_plane(paths: Paths, z: float) -> Hits:
    """Everything lands on level ground at ``z`` (tests, and a scene with nothing else)."""
    h = Hits.none(paths.way.E, paths.R)
    paths.need(0, paths.way.E - 1)
    Z = paths.P[..., 2]
    below = Z < z
    below[..., 0] = False
    j = below.argmax(-1)
    some = below.any(-1)
    e, r = np.nonzero(some)
    j = j[e, r]
    z0, z1 = Z[e, r, j - 1], Z[e, r, j]
    s = np.clip((z0 - z) / np.maximum(z0 - z1, 1e-9), 0, 1)
    h.age[e, r] = paths.t[j - 1] + s * (paths.t[j] - paths.t[j - 1])
    h.on[e, r] = 0
    h.at[e, r] = paths.P[e, r, j - 1] + s[:, None] * (paths.P[e, r, j] - paths.P[e, r, j - 1])
    return h


class Ground:
    """Heights under a jet on a grid, for the fine water that falls out of it (``z`` (ny, nx) at ``x0, y0`` + ``cell``)."""

    def __init__(self, x0, y0, cell, z, floor=None):
        self.x0, self.y0, self.cell = float(x0), float(y0), float(cell)
        self.z = np.asarray(z, F)
        self.floor = float(self.z.min()) if floor is None else float(floor)

    def __call__(self, x, y):
        i = np.floor((x - self.x0) / self.cell).astype(np.int64)
        j = np.floor((y - self.y0) / self.cell).astype(np.int64)
        ok = (i >= 0) & (j >= 0) & (i < self.z.shape[1]) & (j < self.z.shape[0])
        return np.where(ok, self.z[np.clip(j, 0, self.z.shape[0] - 1), np.clip(i, 0, self.z.shape[1] - 1)], self.floor)


# ------------------------------------------------------------------------------------------------ what to draw

@dataclass
class Picture:
    """``P`` places (n, 3), ``V`` speeds, ``size`` (n, 3) = (a drop's radius, how wide its lump lies, how long along its way), ``tone``
    (n, 3) = (kind 0 water · 1 fine · 2 splash, how much of it is there 0 … 1, chance), ``key`` = the lump's own number.
    ``puffs``: the same for mist. ``tube``: (points, faces, (n, 3) = (m along the water, round, how whole))."""
    P: np.ndarray
    V: np.ndarray
    size: np.ndarray
    tone: np.ndarray
    key: np.ndarray
    puffs: tuple = ()
    tube: tuple = ()


def _numbers(rate: float, t: float, last: float, most: int | None = None):
    """The numbers of the pieces sent between ``t - last`` and ``t`` at ``rate`` a second, and the moment each was sent."""
    lo, hi = math.floor((t - last) * rate), math.floor(t * rate)
    i = np.arange(lo + 1, hi + 1, dtype=np.int64)
    return i, i / rate


def _frame(V):
    """Two directions across ``V``."""
    d = V / np.maximum(np.sqrt((V * V).sum(1, keepdims=True)), 1e-6)
    a = np.stack([-d[:, 1], d[:, 0], np.zeros(len(d), F)], 1)
    n = np.sqrt((a * a).sum(1, keepdims=True))
    a = np.where(n > 0.05, a / np.maximum(n, 1e-6), np.array([[1, 0, 0]], F))
    b = np.cross(d, a)
    return d, a, b


def _smooth(x, a, b):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def lumps(paths: Paths) -> dict:
    """How many pieces a second each part of the picture gets."""
    k, s = paths.k, paths.spec
    big = min(max((s.flow / 400.0) ** 0.33, 0.45), 2.0)
    T = max(min(paths.span, 5.0), 0.8)
    if k.shape == JET:
        return {"body": 2800 * big / T, "fine": 1900 * big * (0.4 + k.mist) / T, "puff": 36 * k.mist * big, "splash": 650 * big}
    fine = k.drop < 0.5
    return {"body": (2600 if fine else 5200) * big / T, "fine": 900 * big * k.mist / T, "puff": (90 if fine else 20) * k.mist * big,
            "splash": 200 * big if fine else 900 * big}


def picture(paths: Paths, hits: Hits, ground, t: float, amount: float = 1.0) -> Picture:
    """What the jet looks like ``t`` seconds after picture ``first``. ``amount`` = share of the lumps (a quick look: less)."""
    w, k, s = paths.way, paths.k, paths.spec
    now = int(math.ceil(w.at(t))) if not w.still else 0
    then = int(math.floor(w.at(t - paths.last - 1.5))) if not w.still else 0
    if not w.still and not (w.on[max(then, 0):now + 1] > 0.002).any():
        z = np.zeros((0, 3), F)
        return Picture(z, z, z, z, np.zeros(0, np.int32))
    paths.need(then, now)
    n = {q: v * amount for q, v in lumps(paths).items()}
    # (nothing flies longer than the longest way to the ground)
    done = hits.age[(hits.age < NONE / 2)]
    paths.air = min(paths.last, float(done.max()) + 0.05) if len(done) and (hits.age < NONE / 2).all() else paths.last
    # A truck that has driven round to the back can spray on that side too.
    faces_in_front = tuple(f for f in hits.walls if (w.p[now] - f[0]) @ f[1][:, 2] >= 0)
    if faces_in_front:
        n["splash"] *= 1.8
    if k.shape == BAR:
        # At 32 cm above the road a drop flies for only about 18 ms. Give
        # each outlet several overlapping groups even on that short flight.
        n["body"] = max(n["body"], min(480 * paths.R, 2400 / paths.air) * amount)
    parts = [_body(paths, hits, ground, t, n["body"]), _fine(paths, hits, ground, t, n["fine"]), _splash(paths, hits, ground, t, n["splash"])]
    if k.shape == JET and not w.still and w.on[now] == 0:
        drips = _drips(paths, ground, t, now)
        if drips is not None:
            parts.append(drips)
    P, V, size, tone, key = (np.concatenate([p[c] for p in parts]) for c in range(5))
    puffs = tuple(np.concatenate(p) for p in zip(parts[0][5], _puffs(paths, hits, ground, t, n["puff"])))
    tube = _tube(paths, hits, t) if k.shape == JET else ()
    if faces_in_front:
        room = _clearance(faces_in_front, P)
        # Bound the offsets made by the drawing nodes as well as the centres. A random
        # offset has three components up to 1.65 each. Allow also for the streak.
        space = (room - .001 * np.linalg.norm(V, axis=1) - 2.5 * size[:, 0]) / 2.86
        ok = space > 0
        size[:, 1:] = np.minimum(size[:, 1:], space[:, None])
        P, V, size, tone, key = (x[ok] for x in (P, V, size, tone, key))
        centres, cards = puffs
        room = _clearance(faces_in_front, centres)
        cards[:, 0] = np.minimum(cards[:, 0], room / 1.05)
        puffs = centres[room > .02], cards[room > .02]
        if tube:
            points, faces, pat = tube
            tube = points, faces[(_clearance(faces_in_front, points)[faces] >= 0).all(1)], pat
    return Picture(P, V, size, tone, key, puffs, tube)


def _drips(paths, ground, t, now):
    """Residual water detaches from the lower lip once the pressure is gone."""
    w, s = paths.way, paths.spec
    start = max(0, now - math.ceil(.9 * w.fps))
    active = np.flatnonzero(w.on[start:now] > 0)
    if not len(active):
        return None
    closed = start + active[-1] + 1
    if w.on[closed - 1] > .1:    # hidden abruptly, not a pressure ramp
        return None
    # Short clusters at first, then a few separate drops. Follow the
    # moving nozzle up to each release, and retain its velocity.
    tau = closed / w.fps + np.array([0., .013, .029, .054, .069, .121, .137, .210, .329, .474])
    age = t - tau
    i = np.flatnonzero((age >= 0) & (age < .39))
    if not len(i):
        return None
    row = w.at(tau[i]).astype(int)
    a = age[i, None]
    v = w.v[row] + w.R[row, :, 2] * (.21 - .014 * i[:, None])
    v[:, 2] -= .16
    p = w.p[row] + w.R[row, :, 2] * .012 + v * a
    p[:, 2] -= .42 * s.opening + .5 * G * age[i] ** 2
    v[:, 2] -= G * age[i]
    live = p[:, 2] > ground(p[:, 0], p[:, 1]) + .005
    i = i[live]
    r = np.clip(.115 * s.opening, .0015, .0045)
    size = np.tile([r, .0025, .006], (len(i), 1))
    tone = np.tile([0., .024, .5], (len(i), 1))
    return p[live].astype(F), v[live].astype(F), size.astype(F), tone.astype(F), (-1 - i).astype(np.int32)


def _sent(paths, rate, t, last, salt: int):
    """Pieces that are in the air now: number, chance row, moment sent, age, ray."""
    i, tau = _numbers(rate, t, last)
    q = (i * 7 + salt * 9176) % _N
    U = _U[q]
    tau = tau - U[:, 0] / rate
    on = paths.way.open(tau)
    if not (paths.way.still and on[:1].all() and on[:1] >= 1):
        ok = (U[:, 1] < np.sqrt(on) + 0.02) & (on > 0.002)
        i, q, U, tau = i[ok], q[ok], U[ok], tau[ok]
    if paths.k.shape in (JET, BAR):
        # Give each ray a different slot in every short interval. Rotate the slots
        # to avoid a regular sweep across the outlets. The time jitter stays attached
        # to its water, even on a jump backwards.
        group, slot = np.divmod(i, paths.R)
        shift = (_U[(group + salt * 37) % _N, 2] * paths.R).astype(np.int64)
        ray = (slot + shift) % paths.R
    else:
        ray = np.minimum((U[:, 2] * paths.R).astype(np.int64), paths.R - 1)
    return i, q, U, tau, t - tau, ray


def _met(paths, hits, tau, ray):
    return hits.met(paths.way.at(tau), ray)


def _through(paths, hits, tau, ray, P, wide):
    """Which pieces at ``P`` are behind the wall their ray comes down on: loose water does not go through it either."""
    out = np.zeros(len(P), bool)
    if not (np.abs(hits.n[..., 2]) < 0.7).any():
        return out
    met, e = _met(paths, hits, tau, ray)
    q = np.flatnonzero((met < NONE / 2) & (np.abs(hits.n[e, ray, 2]) < 0.7))
    if not len(q):
        return out
    d = P[q] - paths.look(paths.P, ray[q], paths.index(tau[q], met[q]))
    out[q] = ((d * hits.n[e[q], ray[q]]).sum(1) < -0.02) & ((d * d).sum(1) < np.maximum(3 * wide[q], 7.0) ** 2)
    if paths.k.shape != JET:                                     # a ray that ends before the wall or beside it, right behind where others met it
        rest = np.flatnonzero(~((met < NONE / 2) & (np.abs(hits.n[e, ray, 2]) < 0.7)))
        for row in np.unique(e[rest]):
            r = np.flatnonzero((np.abs(hits.n[row, :, 2]) < 0.7) & (hits.age[row] < NONE / 2))
            at = np.full(len(r), min(row * hits.step, paths.way.E - 1) / paths.way.fps)
            A, c = paths.look(paths.P, r, paths.index(at, hits.age[row, r])), rest[e[rest] == row]
            for a, n in zip(A, hits.n[row, r]):
                d = P[c] - a
                out[c] |= ((d * n).sum(1) < -0.02) & ((d * d).sum(1) < 2.0)
    return out


def _wide(paths, ray, age, gone):
    """(how wide the lumps of a ray lie at this age, 0 … 1 how far it is broken up)."""
    r = paths.r
    whole = r.opens[ray]
    broke = _smooth(gone, whole * 0.35, whole * 2.2)
    w = paths.spec.opening * 0.32 + gone * r.wide[ray] * (0.40 + 0.90 * broke)
    if paths.k.shape == JET:                                     # (a torn jet opens faster the longer it flies)
        w = w + broke * paths.spec.opening ** 0.5 * 0.9 * np.maximum(age - 0.4, 0) ** 1.3
    return w.astype(F), broke.astype(F)


def _gone(paths, ray, age):
    """m flown, near enough: speed at the nozzle, held back."""
    L = paths.r.far[ray]
    v = paths.spec.speed * paths.r.fast[ray]
    return L * np.log1p(v * age / L)


def _body(paths, hits, ground, t, rate):
    """The water of the jet itself: lumps that lie in ropes, the ropes wander and open."""
    k, s = paths.k, paths.spec
    i, q, U, tau, age, ray = _sent(paths, rate, t, paths.air, 1)
    met, _e = _met(paths, hits, tau, ray)
    # some of it is lost on the way (it is among the fine water): most of the rest thins out, never at one place
    gone = _gone(paths, ray, age)
    wide, broke = _wide(paths, ray, age, gone)
    ok = (age < met) & (U[:, 3] > 0.62 * broke * _smooth(age, 0.5 * paths.span, paths.span))
    i, q, U, tau, age, ray, wide, broke, gone = (a[ok] for a in (i, q, U, tau, age, ray, wide, broke, gone))
    at = paths.index(tau, age)
    P, V = paths.look(paths.P, ray, at), paths.look(paths.V, ray, at)
    d, a, b = _frame(V)
    if k.shape == JET:
        # ropes: every rope has a slow way of its own round the middle, carried along by the water
        rope = (U[:, 4] * 22).astype(np.int64)
        x = tau * (9.0 if s.flow > 800 else 14.0)
        ox = _slow(rope, x) * 0.62 + _slow(rope + 23, x * 3.7) * 0.30
        oy = _slow(rope + 7, x + 11.3) * 0.62 + _slow(rope + 31, x * 3.7 + 5) * 0.30
        # holes that open between them
        thick = _slow(rope + 41, x * 1.6)
        keep = thick > -0.9 + 0.9 * broke - 1.6 * (1 - broke)
        own = 0.20 + 0.10 * broke
        lump = wide * (0.16 + 0.10 * U[:, 5] + 0.24 * broke * _smooth(age, 0.8, 0.6 * paths.span))
        P = P + a * ((ox * 0.62 + _GAUSS[q, 0] * own) * wide)[:, None] + b * ((oy * 0.62 + _GAUSS[q, 1] * own) * wide)[:, None]
        P[:, 2] -= (broke * wide * 0.35 * np.abs(_GAUSS[q, 2]))          # what lags behind hangs lower
        long = np.maximum((0.25 + 0.5 * U[:, 6]) * (0.4 + 0.9 * broke) * min(s.opening * 14, 1.0), lump * (1.2 + 1.0 * U[:, 6]))
        long = np.maximum(long, (0.35 + 0.4 * U[:, 6]) * 22 / max(rate, 1) * np.sqrt((V * V).sum(1)))      # (the next lump of its rope begins there)
        long = np.minimum(long, 0.02 + 1.6 * gone)
        # Neighbours overlap at the falling end even where a rope has thinned.
        long = long + broke * np.minimum(0.35 * wide, 0.45)
        rad = np.clip(s.opening * 0.085, 0.0012, 0.006) * (0.5 + U[:, 5]) * (1.5 if k.foam else 1.0 - 0.5 * broke)
        there = np.where(keep, 1.0, 0.0) * (0.35 + 0.65 * _smooth(gone, 0, paths.r.opens[ray] * 0.5)) * (1 - 0.6 * broke * U[:, 1])
        fog = np.where(U[:, 0] < 0.22, 0.42 * k.mist * broke * there, 0.0)       # torn water is half fine water
    else:
        clot = _slow(ray + 5, tau * 16.0) * 0.5 + _slow(ray + 30, tau * 45.0) * 0.5
        P = P + a * (_GAUSS[q, 0] * wide * 0.55)[:, None] + b * (_GAUSS[q, 1] * wide * 0.55)[:, None]
        soft = bool(k.drop and k.drop < 0.5)
        lump = wide * (0.55 + 0.4 * U[:, 5] if soft else 0.28 + 0.25 * U[:, 5])
        long = np.maximum(np.maximum(wide * 0.5, 0.05) + 0.15 * U[:, 6], 0.3 * paths.R / max(rate, 1) * np.sqrt((V * V).sum(1)))
        long = np.minimum(long, 0.02 + 1.1 * gone)              # (nothing behind the nozzle)
        rad = np.clip((k.drop or 1.5) * 0.5e-3, 0.0004, 0.003) * (0.6 + 0.8 * U[:, 5])
        there = np.clip(0.75 + 0.5 * clot, 0.12, 1.0) * _smooth(age, 0, 0.02)
        fog = np.where(U[:, 0] < (0.16 if soft else 0.08), (1.3 if soft else 0.25) * there, 0.0)
        if k.shape == BAR:
            across = paths.way.R[at[0], :, 0]
            # Fill the angle represented by each ray of the flat fan.
            angle = math.radians(s.spread) / (paths.R // s.outlets)
            side = (U[:, 7] - .5) * angle
            P += across * (gone * side)[:, None]
            V += across * (np.linalg.norm(V, axis=1) * side)[:, None]
            there = (.43 + .12 * clot) * _smooth(age, 0, .002)
            long = np.minimum(long, .014 + .45 * gone)
            fog *= .18
        if soft:                                                 # (mist is fog with a few drops in it)
            if s.kind == "MIST" and not paths.way.still:
                # A starting cloud has little older water to overlap. Share
                # its opacity between five times as many young groups, then
                # fade to the ordinary density as the cloud fills in.
                prev = paths.way.open(tau - k.start)
                thin = (1 - _smooth(age, .32, .61)) * (1 - _smooth(prev, .35, 1.))
                fog += thin * (np.where(U[:, 0] < .80, .26 * there, 0.) - fog)
            there = there * 0.12
            fog = fog * (1 + 1.2 * np.exp(-gone / 1.5))           # (thick where it comes out)
    there = there * (1 - _smooth(age, 0.86 * paths.last, paths.last))
    ok = (there > 0.02) & (P[:, 2] > ground(P[:, 0], P[:, 1]) - 0.05) & ~_through(paths, hits, tau, ray, P, wide)
    n = int(ok.sum())
    q = np.flatnonzero(ok & (fog > 0.02) & (P[:, 2] > ground(P[:, 0], P[:, 1]) + 0.3 * wide))
    fog = P[q].astype(F), np.stack([wide[q] * 0.75 + 0.03, fog[q] * (1 - _smooth(age[q], 0.6 * paths.air, paths.air)), U[q, 7]], 1).astype(F)
    if s.kind == "MIST":
        # The fast first few centimetres get very few of the slow cloud's
        # samples. Follow a ray from the lip, stopping at its first hit.
        age0 = np.linspace(.0006, .026, 26)
        ray0 = np.arange(len(age0)) % paths.R
        tau0 = t - age0
        strength = paths.way.open(tau0)
        live = (strength > .02) & (age0 < _met(paths, hits, tau0, ray0)[0])
        pos = paths.look(paths.P, ray0, paths.index(tau0, age0))
        radius = .008 + .29 * _gone(paths, ray0, age0)
        live &= pos[:, 2] > ground(pos[:, 0], pos[:, 1])
        cards = np.stack([radius, strength * .7, _U[ray0, 5]], 1)
        fog = np.vstack([fog[0], pos[live]]).astype(F), np.vstack([fog[1], cards[live]]).astype(F)
    return P[ok].astype(F), V[ok].astype(F), np.stack([np.broadcast_to(rad, ok.shape)[ok], lump[ok], long[ok]], 1).astype(F), \
        np.stack([np.zeros(n), there[ok], U[ok, 7]], 1).astype(F), (i[ok] % (1 << 22)).astype(np.int32), fog


def _drift(P, V, age, slow, g, wind):
    """Fine water let go at ``P`` with ``V``, ``age`` s ago: the air stops it within ``slow`` s, then it sinks with the wind."""
    end = np.asarray(wind, F) + np.stack([0 * slow, 0 * slow, -g * slow], 1)
    e = np.exp(-age / slow)[:, None].astype(F)
    return P + end * age[:, None] + (V - end) * (slow[:, None] * (1 - e)), end + (V - end) * e


def _fine(paths, hits, ground, t, rate):
    """Water that leaves the jet on its way: it stops soon, hangs, and comes down as a veil under the arc, down the wind."""
    k, s, w = paths.k, paths.spec, paths.way
    if rate <= 0:
        z = np.zeros((0, 3), F)
        return z, z, z, z, np.zeros(0, np.int32)
    i, q, U, tau, age, ray = _sent(paths, rate, t, paths.air + 1.5, 2)
    met, _e = _met(paths, hits, tau, ray)
    off = paths.span * (0.04 + 0.86 * U[:, 3] ** (0.8 if k.shape == JET else 1.3))      # the age at which it lets go
    ok = (age > off) & (off < met)
    i, q, U, tau, age, ray, off = (a[ok] for a in (i, q, U, tau, age, ray, off))
    at = paths.index(tau, off)
    P, V = paths.look(paths.P, ray, at), paths.look(paths.V, ray, at)
    wide, broke = _wide(paths, ray, off, _gone(paths, ray, off))
    small = U[:, 5] ** 1.6
    slow = (0.05 + 0.75 * small).astype(F) * (0.45 if k.drop and k.drop < 0.5 else 1.0)
    V = V + _GAUSS[q] * (0.06 * np.sqrt((V * V).sum(1)))[:, None]
    P = P + _GAUSS[q] * (wide * 0.6)[:, None]
    b = (age - off).astype(F)
    P, V = _drift(P, V, b, slow, G * (0.4 if k.air else 1.0), w.wind)
    # eddies
    P = P + np.stack([_slow(i % 40, t * 0.8 + U[:, 6] * 50), _slow(i % 37 + 9, t * 0.8 + U[:, 6] * 50)], 1)[:, [0, 1, 1]] * [0.10, 0.10, 0.03] * np.minimum(b, 1.5)[:, None]
    live = (1.0 + 2.0 * U[:, 4]) * (0.7 if s.flow < 100 else 1.0)
    there = _smooth(b, 0, 0.15) * (1 - _smooth(b, live * 0.55, live)) * (0.35 + 0.65 * broke)
    ok = (there > 0.02) & (P[:, 2] > ground(P[:, 0], P[:, 1])) & ~_through(paths, hits, tau, ray, P, wide)
    n = int(ok.sum())
    rad = 0.0005 + 0.0014 * small
    lump = (wide * 0.35 + 0.05 + 0.22 * b)
    if k.shape == JET:
        lump += 0.24 * wide * broke
    return P[ok].astype(F), V[ok].astype(F), np.stack([rad, lump, lump * 0.7], 1)[ok].astype(F), \
        np.stack([np.ones(n), there[ok], U[ok, 7]], 1).astype(F), (i[ok] % (1 << 22) + (1 << 22)).astype(np.int32)


def _splash(paths, hits, ground, t, rate):
    """Water that has just landed jumps up and out again, and falls."""
    k, s = paths.k, paths.spec
    i, q, U, tau, age, ray = _sent(paths, rate, t, paths.air + 1.1, 3)
    met, e = _met(paths, hits, tau, ray)
    b = age - met
    ok = (b > 0) & (b < 1.1)
    i, q, U, tau, ray, met, e, b = (a[ok] for a in (i, q, U, tau, ray, met, e, b))
    if not len(i):
        z = np.zeros((0, 3), F)
        return z, z, z, z, np.zeros(0, np.int32)
    at = paths.index(tau, met)
    P, V = paths.look(paths.P, ray, at), paths.look(paths.V, ray, at)
    N = hits.n[e, ray]
    wide, _broke = _wide(paths, ray, met, _gone(paths, ray, met))
    into = (V * N).sum(1)
    fast = np.sqrt((V * V).sum(1))
    along = V - N * into[:, None]
    out = _GAUSS[q]
    out = out - N * (out * N).sum(1)[:, None]
    wall = np.abs(N[:, 2]) < .7
    # Keep the rebound rooted at the impact. A broad throw must not make
    # splash appear several metres above the wall.
    radius = np.where(wall, np.minimum(wide * .35, .19), wide * .75)
    P = P + out * radius[:, None] + N * 0.01
    lift = 0.12 if k.foam else 0.35 if k.shape == JET else 0.18
    v = along * (0.10 + 0.25 * U[:, 3])[:, None] + out * (np.minimum(fast, 25) * 0.10)[:, None] \
        + N * (np.minimum(np.abs(into) + 0.25 * fast, 30) * lift * U[:, 4] ** 1.7)[:, None]
    if wall.any():
        # A sheet fans across the wall, then breaks away towards the nozzle.
        speed = np.minimum(abs(into[wall]), 28)[:, None]
        v[wall] = (.23 * along[wall] + speed * (.15 * out[wall] +
                   N[wall] * (.055 + .23 * U[wall, 4:5] ** 2)))
    if k.shape == BAR:
        v *= .56
    slow = 0.25 + 0.5 * U[:, 5]
    b = b.astype(F)
    P2, V2 = _drift(P, v.astype(F), b, slow.astype(F), G, paths.way.wind)
    live = 0.35 + 0.75 * U[:, 6]
    there = 1 - _smooth(b, live * 0.5, live)
    if k.shape == BAR:
        there *= .38
    if wall.any():
        there[wall] *= .16 * (1 - _smooth(b[wall], .09, .49))
    ok = (there > 0.02) & (((P2 - P) * N).sum(1) > -0.03) & (P2[:, 2] > ground(P2[:, 0], P2[:, 1]) - 0.02)
    n = int(ok.sum())
    rad = (0.0006 + 0.0016 * U[:, 5] ** 2) * min(max((s.flow / 400) ** 0.2, 0.6), 1.5)
    lump = 0.05 + 0.10 * wide + 0.25 * b
    return P2[ok].astype(F), V2[ok].astype(F), np.stack([rad, lump, lump], 1)[ok].astype(F), \
        np.stack([np.full(n, 2.0), there[ok], U[ok, 7]], 1).astype(F), (i[ok] % (1 << 22) + (1 << 23)).astype(np.int32)


def _puffs(paths, hits, ground, t, rate):
    """Soft puffs: fine water no eye can tell apart. (places, (size, thickness, chance))."""
    k, s, w = paths.k, paths.spec, paths.way
    z = np.zeros((0, 3), F)
    if rate <= 0:
        return z, z
    i, q, U, tau, age, ray = _sent(paths, rate, t, paths.air + 3.0, 4)
    met, e = _met(paths, hits, tau, ray)
    lands = U[:, 3] < (0.35 if k.shape == JET else 0.2)         # some rise where it lands, the others leave the jet
    off = np.where(lands, met, paths.span * (0.05 + 0.80 * U[:, 4] ** 1.1))
    ok = (age > off) & (off <= met) & (off < paths.span * 1.01)
    i, q, U, tau, age, ray, off, lands, e = (a[ok] for a in (i, q, U, tau, age, ray, off, lands, e))
    if not len(i):
        return z, z
    at = paths.index(tau, off)
    P, V = paths.look(paths.P, ray, at), paths.look(paths.V, ray, at)
    N = hits.n[e, ray]
    wide, broke = _wide(paths, ray, off, _gone(paths, ray, off))
    V = np.where(lands[:, None], (V - N * (V * N).sum(1)[:, None]) * 0.10 + N * (0.3 + 4.5 * U[:, 6:7] ** 2) + _GAUSS[q] * 1.6, V)
    b = (age - off).astype(F)
    P = P + _GAUSS[q] * (wide * np.where(lands, 1.2, 0.5))[:, None]
    P, V = _drift(P, V.astype(F), b, 0.15 + 0.35 * U[:, 5], G * 0.10, w.wind)
    size = (wide * 0.9 + 0.12 + (0.55 if k.shape == JET else 0.35) * np.sqrt(b)) * (0.7 + 0.6 * U[:, 5]) * min(max((s.flow / 400) ** 0.25, 0.4), 1.8)
    live = (1.2 + 1.8 * U[:, 6]) * (1.3 if k.drop and k.drop < 0.5 else 1.0)
    thick = _smooth(b, 0, 0.25) * (1 - _smooth(b, live * 0.3, live)) * (0.25 + 0.75 * np.where(lands, 0.6, broke)) * (0.4 + 0.6 * U[:, 7])
    at_wall = lands & (abs(N[:, 2]) < .7)
    size[at_wall] *= .78
    thick[at_wall] *= .45
    thick = thick * _smooth(P[:, 2] - ground(P[:, 0], P[:, 1]), 0.0, size * 0.55)        # (a card cut off by the ground is a straight line)
    ok = (thick > 0.02) & (P[:, 2] > ground(P[:, 0], P[:, 1])) & ~_through(paths, hits, tau, ray, P, wide)
    return P[ok].astype(F), np.stack([size, thick, U[:, 7]], 1)[ok].astype(F)


SIDES = 10


def _tube(paths, hits, t):
    """The unbroken water of a full jet: rings that ride with the water, so its pattern does not swim on it."""
    w, s, r = paths.way, paths.spec, paths.r
    whole = float(r.opens[0])
    v = s.speed
    long = whole * 2.4
    last = min((math.exp(long / r.far[0]) - 1) * r.far[0] / v, paths.last * 0.9)
    gap = max(last / 90.0, s.opening * 1.2 / v)
    n = np.arange(math.floor((t - last) / gap) + 1, math.floor(t / gap) + 1)[::-1]       # youngest first
    tau = n * gap
    tau = np.r_[t - 1e-6, tau]
    n = np.r_[n[:1] + 1, n]
    ray = np.zeros(len(tau), np.int64)
    met, _e = _met(paths, hits, tau, ray)
    age = t - tau
    on = w.open(tau)
    good = (on > 0.02) & (age < met)
    if good.sum() < 2:
        return ()
    at = paths.index(tau, age)
    P, V = paths.look(paths.P, ray, at), paths.look(paths.V, ray, at)
    gone = _gone(paths, ray, age)
    _d, a, b = _frame(V)
    phi = np.arange(SIDES) * 2 * math.pi / SIDES
    # Compare each ring with its own speed at release. Using the full
    # pressure here makes the last trickle swell as the valve closes.
    push = np.sqrt(on)
    rough = _smooth(gone * push, 0, whole * 0.8)
    # each side bulges on its own, more the farther it is
    c = np.arange(SIDES)
    bump = _slow(c * 3 + 1, n[:, None] * 0.55 + c * 7.7) * 0.5 + _slow(c * 5 + 2, n[:, None] * 0.17 + c * 3.1) * 0.5
    slowed = np.sqrt(v * push / np.maximum(np.sqrt((V * V).sum(1)), 1.0))
    rad = s.opening * 0.5 * slowed * (0.35 + 0.65 * push) * (1 + 1.5 * rough)
    Q = rad[:, None] * (1 + bump * (0.06 + 0.42 * rough[:, None]))
    ring = P[:, None] + a[:, None] * (np.cos(phi)[None] * Q)[..., None] + b[:, None] * (np.sin(phi)[None] * Q)[..., None]
    left = np.where(good, 1 - _smooth(gone, whole * 0.5, whole * 2.3), 0.0)
    m = len(tau)
    pat = np.empty((m, SIDES, 3), F)
    pat[..., 0] = (n * gap * v % 4096.0)[:, None]
    pat[..., 1] = np.arange(SIDES)[None] / SIDES
    pat[..., 2] = left[:, None]
    k0 = (np.arange(m - 1)[:, None] * SIDES + np.arange(SIDES)[None])
    k1 = (np.arange(m - 1)[:, None] * SIDES + (np.arange(SIDES)[None] + 1) % SIDES)
    quads = np.stack([k0, k1, k1 + SIDES, k0 + SIDES], -1)
    use = (left[:-1] > 0) & (left[1:] > 0)
    return ring.reshape(-1, 3).astype(F), quads[use].reshape(-1, 4).astype(np.int32), pat.reshape(-1, 3)


# ------------------------------------------------------------------------------------------------ on, off, swing

def aim(turn: float, rise: float, roll: float = 0.0) -> np.ndarray:
    """(3, 3) the nozzle's axes on its mount (x ahead, z up): ``turn`` degrees to the left, ``rise`` degrees up, ``roll`` about
    the water's own way. Columns: across, square to both, the way the water goes."""
    a, b, c = math.radians(turn), math.radians(rise), math.radians(roll)
    z = np.array([math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b)])
    x = np.array([math.sin(a), -math.cos(a), 0.0])
    y = np.cross(z, x)
    return np.stack([x * math.cos(c) + y * math.sin(c), y * math.cos(c) - x * math.sin(c), z], 1)


def angles(way) -> tuple:
    """(turn, rise) of a direction on the mount."""
    x, y, z = (float(v) for v in way)
    flat = math.hypot(x, y)
    return (math.degrees(math.atan2(y, x)) if flat > 1e-6 * max(abs(z), 1e-9) else 0.0), math.degrees(math.atan2(z, flat))


def levels(kind: str, on: bool, switches, E: int, fps: float) -> np.ndarray:
    """How far open at each of ``E`` pictures. ``switches``: [(s, on)], in time. The pressure builds up, and after the
    valve shuts the last of it dribbles out."""
    k = KINDS[kind]
    t = np.arange(E) / fps
    out = np.full(E, 1.0 if on else 0.0)
    for at, want in sorted(switches, key=lambda q: q[0]):
        i = int(np.searchsorted(t, at - 1e-9))
        if i >= E:
            break
        now = float(out[i])                                      # (still running up when it is shut: from there)
        s = t[i:] - at
        if want:
            out[i:] = now + (1 - now) * _smooth(s, 0, k.start)
        else:
            q = np.clip(s / k.stop, 0, 1)
            out[i:] = now * (0.80 * (1 - _smooth(q, 0, 0.45)) + 0.20 * (1 - q) ** 1.5)
    return out


def swings(turn: float, rise: float, steps, E: int, fps: float) -> np.ndarray:
    """(E, 2) turn and rise at each picture. ``steps``: [(s, seconds, turn, rise, even)] in time; each goes from where the
    nozzle points then."""
    out = np.tile(np.array([turn, rise], float), (E, 1))
    t = np.arange(E) / fps
    for at, long, a, b, even in sorted(steps, key=lambda q: q[0]):
        i = int(np.searchsorted(t, at - 1e-9))
        if i >= E:
            break
        f = np.clip((t[i:] - at) / max(long, 1.0 / fps), 0, 1)
        f = f if even else f * f * (3 - 2 * f)
        out[i:] = out[i] + (np.array([a, b]) - out[i]) * f[:, None]
    return out


class Aimer:
    """How far a nozzle throws at every angle, worked out once: aiming at a place under the mouse asks it at every move."""

    def __init__(self, spec: Spec):
        self.a = np.linspace(-85, 85, 69)
        M = np.tile(np.eye(4), (len(self.a), 1, 1))
        for i, b in enumerate(np.radians(self.a)):
            z = np.array([math.cos(b), 0, math.sin(b)])
            M[i, :3, 2], M[i, :3, 0] = z, (0, -1, 0)
            M[i, :3, 1] = np.cross(z, (0, -1.0, 0))
        w = Way(M, fps=1.0)
        w.v[:] = 0
        p = Paths(spec, w)
        p.need(0, w.E - 1)
        mid = p.P.mean(1) if p.k.shape != JET else p.P[:, 0]
        self.x, self.z = mid[..., 0].astype(float), mid[..., 2].astype(float)

    def far(self, height: float) -> np.ndarray:
        """m to where it comes down ``height`` m above the nozzle, per angle (as far as it gets when it does not)."""
        up = self.z - height
        down = (up[:, 1:] <= 0) & (up[:, :-1] > 0)
        j = np.where(down.any(1), down.shape[1] - 1 - down[:, ::-1].argmax(1), -1)
        i = np.arange(len(self.a))
        f = up[i, j] / np.maximum(up[i, j] - up[i, np.minimum(j + 1, up.shape[1] - 1)], 1e-9)
        x = self.x[i, j] + (self.x[i, np.minimum(j + 1, up.shape[1] - 1)] - self.x[i, j]) * np.clip(f, 0, 1)
        return np.where(j >= 0, x, 0.0 if height > 0 else self.x.max(1) * 0)

    def rise(self, far: float, height: float, high: bool = False) -> float:
        """Degrees up at which it comes down ``far`` m away; the farthest it goes when that is too far. ``high``: the steep
        way there instead of the flat one."""
        got = self.far(height)
        top = int(got.argmax())
        if got[top] <= far:
            return float(self.a[top])
        last = top
        for i in range(top, len(self.a)) if high else range(top, -1, -1):
            if got[i] <= far:
                f = (got[last] - far) / max(got[last] - got[i], 1e-9)
                return float(self.a[last] + (self.a[i] - self.a[last]) * f)
            last = i
        return float(self.a[last])


def rise_for(spec: Spec, far: float, height: float, high: bool = False) -> float:
    return Aimer(spec).rise(far, height, high)
