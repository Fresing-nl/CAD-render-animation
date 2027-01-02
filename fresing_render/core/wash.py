"""The water a vessel's propellers throw out (task 0838c). No Blender.

One **stream** per propeller, whatever the vessel does – sailing ahead, holding her place, pushing sideways, turning,
and anything between two of them. It is followed as the water itself goes, a parcel at a time: a parcel blown out ``age``
seconds ago left the propeller where it was *then*, the way it pointed *then*, as hard as it turned *then*; since then it
ran out along its jet (``travel``: fast at first, ever slower), drifted with the water past the hull (her way, the
current) and spread. So

* ahead the streams lie straight behind the stern, one per propeller, and run together where they have spread that far;
* holding her place they go out to the side, slow down, bend over with the current and drift away with it;
* a thruster that starts pushes its front out, one that stops leaves its water lying there to fade, and one that swings
  round leaves the water it blew the other way: nothing is swept over the sea and nothing jumps.

The shader draws a stream as a chain through ``POINTS`` parcels of fixed ``AGES``. ``points`` works them out: for one
moment (the panel: a setting that has been like this for long) or for every frame of a film (``blender/vessel_work.py``
keys them at Build). One parcel = four numbers: x, y, half width, strength; ``water`` = the shader's formula on them, which
``tests/test_wash.py`` holds against the nodes.

Units: metres, seconds, m/s, radians. Places in the sea object's x and y.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import vessel_work as VW

VERSION = 1                                  # of the nodes in the water's material: raise it when they change

AGES = (0.0, 1.5, 5.0, 14.0, 35.0, 80.0)     # s: the parcels the shader's chain goes through
POINTS = len(AGES)

# --- the jet
EFFLUX = 8.0             # m/s: the water leaves a thruster at full load (V0 = 1.6 n D sqrt(KT), as harbour engineers use
#                          it: a 2 m thruster at 330 turns a minute about 10; by eye within that)
CORE = 2.8               # x diameter: so far it keeps that speed, then it slows down as V = V0 x 2.8 D / x (Blaauw & van
#                          de Kaa 1978, a free propeller jet)
ADVANCE = (0.7, 0.25)    # sailing, the propeller only adds what it is faster than the water it runs in: V0 - a x that
#                          speed, never less than b x V0 (by eye)
SPREAD = 0.20            # half width gained per metre the jet has run (by eye: the white edge, not the last trace)
DIFFUSE = 0.12           # … and per square root of a second, once it only drifts (m, by eye)
NOZZLE = 0.60            # x diameter: half width at the propeller
RISE = (0.25, 0.30, 0.95)     # a deep propeller's stream shows when it has spread up to the surface: spread per metre of
#                          run upwards; strength from 0 to 1 between these shares of the depth

# --- what is seen
WHITE = 14.0             # s: e-fold of the strength at Foam fade 4 s (a ship's own trail: 27 s at 10 knots, and much wider)
LOAD = 0.55              # strength = load ^ this: half load is still two thirds as white
MILKY = 0.30             # the milky water = strength ^ this: its e-fold is 1 / this as long, 47 s …
MILKY_END = 0.10         # … and it thins out below this strength
CORE_SHARE = (0.15, 1.0)  # x half width: full inside, gone outside
WOBBLE = 0.45            # x half width: the edges wander by this (the shader's noise; by eye)
IDLE = 0.03              # a load below this is a propeller at rest

FALLBACK = {"AZIMUTH": 0.16, "TUNNEL": 0.11, "SHAFT": 0.18}      # x the hull's beam: a propeller whose size is not known


@dataclass(frozen=True)
class Stream:
    """One propeller's stream: ``u``, ``v`` the propeller's place (vessel frame, m from the hull's middle), its diameter
    and how deep its axis lies under the water. ``side``: a tunnel that pushes both ways in one film has two streams, one
    per opening (+1 to port, -1 to starboard); 0 = whichever way its jet points."""
    thruster: int
    u: float
    v: float
    dia: float
    depth: float
    side: int = 0


@dataclass
class Moves:
    """What the vessel did, one row a moment (``t`` going on): each propeller's ``load`` and ``jet`` (rows x thrusters;
    the vessel frame), the hull's middle and where the bow points (sea coordinates), and the water's ``shift``: a place +
    the shift = that place in the water's own frame. Before the first row everything was as in it, for long. ``seen``
    (0 … 1 a row; none: 1): how much of the water thrown out then is drawn as a stream – a boat that planes has her
    propellers' white in the band behind her (``core.wake.middle``, task 0838d)."""
    t: np.ndarray
    load: np.ndarray
    jet: np.ndarray
    x: np.ndarray
    y: np.ndarray
    psi: np.ndarray
    sx: np.ndarray
    sy: np.ndarray
    seen: np.ndarray | None = None


def streams(thrusters, beam: float, both=()) -> list[Stream]:
    """The streams of ``thrusters`` (``VW.Thruster``). ``both``: the numbers of the tunnels that push to both sides."""
    out = []
    for i, t in enumerate(thrusters):
        dia = float(t.dia) if t.dia > 0.0 else FALLBACK.get(t.kind, 0.15) * max(float(beam), 1.0)
        depth = float(t.depth) if t.depth > 0.0 else dia
        for side in ((1, -1) if t.kind == "TUNNEL" and i in both else (0,)):
            out.append(Stream(i, float(t.u), float(t.v), dia, depth, side))
    return out


def moves(t, commands, mid=(0.0, 0.0), heading: float = 0.0, current=(0.0, 0.0), pose=None) -> Moves:
    """``Moves`` of ``VW.Command`` s at the moments ``t``. The vessel stands at ``mid`` and the water runs past (``ahead``
    knots), or she sails: ``pose`` = (x, y, psi) per moment. ``current``: m/s in the sea's x and y."""
    t = np.atleast_1d(np.asarray(t, float))
    n = len(t)
    load = np.array([c.loads for c in commands], float).reshape(n, -1)
    jet = np.array([c.jets for c in commands], float).reshape(n, -1)
    if pose is not None:
        x, y, psi = (np.broadcast_to(np.asarray(a, float), (n,)) for a in pose)
        return Moves(t, load, jet, x, y, np.unwrap(psi), -current[0] * t, -current[1] * t)
    v = np.array([c.ahead for c in commands], float) * VW.KNOT
    gone = np.concatenate([[0.0], np.cumsum(0.5 * (v[1:] + v[:-1]) * np.diff(t))]) + v[0] * t[0]
    one = np.ones(n)
    return Moves(t, load, jet, mid[0] * one, mid[1] * one, heading * one, gone * math.cos(heading) - current[0] * t,
                 gone * math.sin(heading) - current[1] * t)


# ---------------------------------------------------------------------------
# a parcel
# ---------------------------------------------------------------------------

def efflux(load):
    return EFFLUX * np.clip(load, 0.0, 1.0)


def travel(age, speed, dia: float):
    """How far (m) water has run ``age`` s after a propeller of ``dia`` m threw it out at ``speed`` m/s."""
    age, speed = np.maximum(np.asarray(age, float), 0.0), np.maximum(np.asarray(speed, float), 0.0)
    core = CORE * dia
    x = speed * age
    return np.where(x <= core, x, np.sqrt(np.maximum(2.0 * core * x - core * core, 0.0)))


def _at(m: Moves, col, tb):
    """A row of ``m`` at the moments ``tb``: as in the first row before it."""
    return np.interp(tb, m.t, col)


def _on_at(m: Moves, col, tb):
    """As ``_at``, but going on at the first two rows' speed before the first (a way, a drift)."""
    out = np.interp(tb, m.t, col)
    if len(m.t) > 1:
        rate = (col[1] - col[0]) / max(m.t[1] - m.t[0], 1e-9)
        out = out + np.minimum(tb - m.t[0], 0.0) * rate
    return out


def _signed(m: Moves, s: Stream):
    """(load, direction) of a stream per row: one side of a tunnel only blows while the jet goes that way."""
    load, jet = np.maximum(m.load[:, s.thruster], 0.0), m.jet[:, s.thruster]
    if s.side:
        load = np.maximum(load * np.sin(jet) * s.side, 0.0)
        jet = np.full(len(jet), s.side * math.pi / 2)
    else:
        jet = np.unwrap(jet)
    return load, jet


def _blows(t, load):
    """The times between which a propeller runs: (starts, ends), the first start -inf when it ran at the first row."""
    on = np.concatenate([[False], load > IDLE, [False]])
    a, b = np.nonzero(on[1:] & ~on[:-1])[0], np.nonzero(on[:-1] & ~on[1:])[0] - 1
    starts, ends = t[a].astype(float), t[b].astype(float)
    if len(starts) and a[0] == 0:
        starts[0] = -np.inf
    return starts, ends


def points(m: Moves, stream: Stream, at) -> np.ndarray:
    """(moments, ``POINTS``, 4): x, y, half width and strength of the stream's parcels at the moments ``at``."""
    at = np.atleast_1d(np.asarray(at, float))
    load, jet = _signed(m, stream)
    starts, ends = _blows(m.t, load)
    ages = np.asarray(AGES)
    born = at[:, None] - ages[None, :]
    out = np.zeros(born.shape + (4,))
    here = _place(m, stream, at)
    if not len(starts):                     # it never runs: a chain without a length, nothing to see
        out[..., 0], out[..., 1], out[..., 2] = here[0][:, None], here[1][:, None], NOZZLE * stream.dia
        return out
    # the load a parcel was pushed out with: the hardest of the second and a half after it, as later water catches up
    push = load.copy()
    if len(m.t) > 1:
        for shift in (0.5, 1.0, 1.5):
            push = np.maximum(push, np.interp(m.t + shift, m.t, load))
    now = np.broadcast_to(at[:, None], born.shape)

    def parcel(tb):
        """x, y, half width, how far it has come up, one half width further on (x, y) – of the water blown out at ``tb``,
        now."""
        age = np.maximum(now - tb, 0.0)
        x, y, psi = _place(m, stream, tb)
        a = _at(m, jet, tb) + psi
        dx, dy = np.cos(a), np.sin(a)
        v0 = efflux(_at(m, push, tb))
        past = _past(m, tb)                          # the water past the hull, along the jet
        slip = np.maximum(v0 - ADVANCE[0] * np.maximum(past[0] * dx + past[1] * dy, 0.0), ADVANCE[1] * v0)
        run = travel(age, slip, stream.dia)
        x = x + _on_at(m, m.sx, tb) - _on_at(m, m.sx, now) + dx * run
        y = y + _on_at(m, m.sy, tb) - _on_at(m, m.sy, now) + dy * run
        w = NOZZLE * stream.dia + SPREAD * run + DIFFUSE * np.sqrt(age)
        # A forward jet at the stern meets the hull and spreads around both sides.
        if not stream.side:
            forward = VW.smoothstep(0., .6, np.cos(_at(m, jet, tb)))
            w += .27 * run * forward
        up = VW.smoothstep(RISE[1], RISE[2], (0.5 * stream.dia + RISE[0] * run) / max(stream.depth, 0.5 * stream.dia))
        return np.stack([x, y, w, up, dx * w, dy * w], axis=-1)

    # a moment at which nothing was blown out: between the last water before it and the first after it, no strength
    k = np.searchsorted(starts, born, side="right") - 1            # the blow that had started by then (-1: none)
    end = ends[np.maximum(k, 0)]
    still = (k < 0) | (born > end)
    nxt = np.minimum(k + 1, len(starts) - 1)
    lo = np.where(k >= 0, end, starts[nxt])                        # (nothing before: the front of the first)
    hi = np.where(k + 1 < len(starts), starts[nxt], lo)            # (nothing after: the tail of the last)
    hi_seen = np.minimum(hi, now)
    lo = np.where(still, np.minimum(lo, now), born)
    hi_seen = np.where(still, hi_seen, born)
    f = np.where(still, np.clip((born - lo) / np.maximum(hi_seen - lo, 1e-9), 0.0, 1.0), 0.0)
    p = parcel(lo)
    if still.any():
        p = p + (parcel(hi_seen) - p) * f[..., None]
    out[..., :3] = p[..., :3]
    out[:, -1, :2] += p[:, -1, 4:]                                   # (its water lies still by then: a soft end)
    s = _mean_load(m, load, at) ** LOAD * np.exp(-ages / WHITE) * p[..., 3]
    if m.seen is not None:
        # A reversing screw still blows forward while the boat planes. Aft wash alone
        # is already in the fast boat’s centre band. Follow the jet at emission.
        seen = m.seen if stream.side else np.maximum(m.seen, VW.smoothstep(0., .6, np.cos(jet)))
        s = s * _at(m, seen, born)
    s[:, -1] = 0.0                                                   # the chain's end: nothing left
    out[..., 3] = np.where(np.isfinite(s), s, 0.0)
    return out


def _mean_load(m: Moves, load, at):
    """The load each parcel stands for: the mean between half way to its neighbours. So a front that goes out lights up the
    points one after the other, evenly, and a short push between two of them is not lost."""
    ages = np.asarray(AGES)
    mids = 0.5 * (ages[1:] + ages[:-1])
    lo, hi = np.concatenate([[0.0], mids]), np.concatenate([mids, [ages[-1] + (ages[-1] - mids[-1])]])
    total = np.concatenate([[0.0], np.cumsum(0.5 * (load[1:] + load[:-1]) * np.diff(m.t))])

    def upto(t):
        return np.interp(t, m.t, total) + np.minimum(t - m.t[0], 0.0) * load[0] + np.maximum(t - m.t[-1], 0.0) * load[-1]
    a, b = at[:, None] - hi[None, :], at[:, None] - lo[None, :]
    return np.clip((upto(b) - upto(a)) / (b - a), 0.0, 1.0)


def _place(m: Moves, s: Stream, t):
    psi = _at(m, m.psi, t)
    c, n = np.cos(psi), np.sin(psi)
    return _on_at(m, m.x, t) + s.u * c - s.v * n, _on_at(m, m.y, t) + s.u * n + s.v * c, psi


def _past(m: Moves, t):
    """The water's speed past the hull (sea x, y; m/s) at the moments ``t``."""
    if len(m.t) < 2:
        return np.zeros(np.shape(t)), np.zeros(np.shape(t))
    vx, vy = -np.gradient(m.x + m.sx, m.t), -np.gradient(m.y + m.sy, m.t)
    return _at(m, vx, t), _at(m, vy, t)


def steady(command, mid=(0.0, 0.0), heading: float = 0.0, current=(0.0, 0.0)) -> Moves:
    """One setting, for long: the panel without a film. (Two rows, so that the water's speed is in it.)"""
    return moves([0.0, 1.0], [command, command], mid, heading, current)


def flow(command, heading: float = 0.0, current=(0.0, 0.0)) -> tuple[float, float]:
    """How fast the water's frame moves over the sea's coordinates (``Moves.sx``, ``sy`` a second)."""
    v = max(float(command.ahead), 0.0) * VW.KNOT
    return v * math.cos(heading) - current[0], v * math.sin(heading) - current[1]


# ---------------------------------------------------------------------------
# what the shader does with the points
# ---------------------------------------------------------------------------

def chain(x, y, pts, wob=0.0):
    """(strength 0 … 1, age) of one stream (its ``POINTS`` x 4 numbers) at the places ``x``, ``y``: the strongest of the
    chain's pieces, each a band from one parcel to the next. ``wob``: -1 … 1, the shader's noise – the edges wander."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    best, age = np.zeros(np.broadcast(x, y).shape), np.zeros(np.broadcast(x, y).shape)
    for k in range(POINTS - 1):
        a, b = pts[k], pts[k + 1]
        ex, ey = b[0] - a[0], b[1] - a[1]
        px, py = x - a[0], y - a[1]
        f = np.clip((px * ex + py * ey) / np.maximum(ex * ex + ey * ey, 1e-6), 0.0, 1.0)
        n = np.hypot(px - ex * f, py - ey * f) / (a[2] + (b[2] - a[2]) * f) + WOBBLE * np.asarray(wob, float)
        s = (a[3] + (b[3] - a[3]) * f) * (1.0 - VW.smoothstep(CORE_SHARE[0], CORE_SHARE[1], n))
        age = np.where(s > best, AGES[k] + (AGES[k + 1] - AGES[k]) * f, age)
        best = np.maximum(best, s)
    return best, age


def water(x, y, all_points, wob=0.0, foam_fade: float = 4.0) -> dict:
    """``white`` and ``milky`` (0 … 1, before the texture) of all streams together, and the ``age`` of the strongest."""
    best, age = 0.0, 0.0
    for pts in all_points:
        s, a = chain(x, y, pts, wob)
        age = np.where(s > best, a, age)
        best = np.maximum(best, s)
    p = 4.0 / max(float(foam_fade), 0.1)
    return {"white": np.power(best, p), "milky": np.power(best, MILKY * p) * np.minimum(best / MILKY_END, 1.0), "age": age, "strength": best}
