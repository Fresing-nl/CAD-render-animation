"""The ship's rows C11 – C16 along a whole lift (task 0858e) – plain Python with NumPy, no Blender.

``lifting_ship.work_out`` looks at **one** pose of the crane over all moments of the sea (0.1 – 0.4 s). A lift has hundreds
of poses. ``numbers`` works out the same numbers for all of them in one pass over the sea:

* the ship's motion is linear in the place of the boom's tip, so its rise, speed and acceleration for every pose are one
  matrix product (``Basis``: her origin and the three columns of her turn, their rates and splines worked out once);
* the winch, the passive unit and the load's swing are stepped through time for all poses side by side, with the steps of
  ``lifting_ship.active`` / ``passive`` / ``swing``.

Nothing shown comes from here: ``worst`` picks the worst pose of each row and works that one out with ``work_out`` +
``rows``. The tests hold every number of ``numbers`` to ``work_out``'s and the picked pose to a plain search over all.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from . import lifting as L
from . import lifting_path as P
from . import lifting_ship as K
from . import swing as _spline
from . import units_text as ut

IDS = ("C11", "C12", "C13", "C14", "C15", "C16")
BLOCK = 512                          # moments worked out at once: a few MB for 600 poses
AT_ONCE = 600                        # poses in one pass over the sea
MOST = 3000                          # poses looked at, every one of them; a longer film: thinned, then every pose round the
ROUND = 3                            # … ROUND worst of each row
STEP = 0.04                          # s: the ship's motion (the winch and the unit are stepped at half of it)


@dataclass
class Pose:
    """One pose of the lift: ``frame`` (None: the pose of now) and the ``lifting_ship.Lift`` it makes."""
    frame: float | None
    lift: K.Lift


# ---------------------------------------------------------------------------------------------------------------------
# the numbers of all poses

def _basis(deck: K.Deck) -> np.ndarray:
    """(n, 3, 4): her point p is at basis @ (1, p)."""
    return np.concatenate([deck.o[:, :, None], deck.R], 2)


class _Peaks:
    """The largest |v| of rows that come in blocks."""

    def __init__(self, m: int):
        self.v = np.zeros(m)

    def add(self, block) -> None:
        if len(block):
            np.maximum(self.v, np.maximum(block.max(0), -block.min(0)), out=self.v)


class _Middle:
    """The larger way from the mean to an end (``lifting_ship.swing_through``) of rows that come in blocks."""

    def __init__(self, m: int):
        self.lo, self.hi, self.sum, self.n = np.full(m, math.inf), np.full(m, -math.inf), np.zeros(m), 0

    def add(self, block) -> None:
        if len(block):
            np.minimum(self.lo, block.min(0), out=self.lo)
            np.maximum(self.hi, block.max(0), out=self.hi)
            self.sum += block.sum(0)
            self.n += len(block)

    @property
    def v(self) -> np.ndarray:
        mean = self.sum / max(self.n, 1)
        return np.maximum(self.hi - mean, mean - self.lo)


def _fine(basis, dt: float, sub: int, delay: float = 0.0) -> np.ndarray:
    """``lifting_ship._at`` for every column of ``basis`` (n, k) at once, ``sub`` times as fine, ``delay`` ago."""
    n = len(basis)
    m = _spline.spline(basis, dt)
    q = np.clip((dt / sub * np.arange((n - 1) * sub + 1) - delay) / dt, 0.0, n - 1.0)
    i = np.minimum(q.astype(int), n - 2)
    b = (q - i)[:, None]
    a = 1.0 - b
    return a * basis[i] + b * basis[i + 1] + ((a ** 3 - a) * m[i] + (b ** 3 - b) * m[i + 1]) * dt * dt / 6.0


def _same_but_the_place(lifts) -> None:
    a = lifts[0]
    for b in lifts:
        if (b.mode, b.winch, b.unit, b.at is None, b.stiffness, b.load, b.rigging, b.hook_block) != (
                a.mode, a.winch, a.unit, a.at is None, a.stiffness, a.load, a.rigging, a.hook_block) or b.stands != a.stands or b.against is not a.against \
                or (b.rope is None) != (a.rope is None):
            raise ValueError("The poses of one lift share the load, the winch, the unit and what the load stands on.")


def numbers(deck: K.Deck, lifts: list):
    """``lifting_ship.work_out`` for every lift of ``lifts`` (they differ in tip, foot, rope, hoisting speed, charts): a
    generator that yields the share done and returns [Numbers] (their series only as ``rows`` needs them)."""
    lifts = [K._filled(x) for x in lifts]
    _same_but_the_place(lifts)
    one, m = lifts[0], len(lifts)
    if one.mode not in K.MODES:
        raise ValueError(f"Unknown winch mode {one.mode!r}: use one of {', '.join(K.MODES)}.")
    dt, n, start = deck.dt, len(deck.t), deck.start
    tip = np.array([K._point("The boom's tip", x.tip) for x in lifts])
    foot = np.array([K._point("The crane's foot", x.foot) for x in lifts])
    hoisting = np.array([K._number("The hoisting speed", x.hoisting) for x in lifts])
    mass = K._number("The load", one.load) + K._number("The rigging", one.rigging) + K._number("The hook block", one.hook_block)
    arm0 = tip - foot
    radius = np.hypot(arm0[:, 0], arm0[:, 1])
    if not radius.min() > 1e-6:
        raise ValueError("The boom's tip is straight above the crane's foot: it points nowhere.")
    slew = np.degrees(np.arctan2(arm0[:, 1], arm0[:, 0])) % K.FULL
    C = np.concatenate([np.ones((1, m)), tip.T])                                    # (4, m)
    B = _basis(deck)
    dB, ddB = K.rates(B, dt)
    q = slice(start, None)

    other, target = one.against, None
    if other is not None:
        if len(other.t) != n or np.abs(other.t - deck.t).max() > 1e-6 or other.start != start:
            raise ValueError("The two decks' motions must have the same times.")
        if one.at is not None:
            target = _basis(other)
            dtarget, ddtarget = K.rates(target, dt)
            Q = np.concatenate([np.ones((1, m)), np.array([K._point("A point on the ship", x.at) for x in lifts]).T])
    # what the hook has to follow, as columns: (her origin and her turn's up row, the same of the other deck) @ D
    up = [B[:, 2], dB[:, 2], ddB[:, 2]]
    D = C
    if target is not None:
        ask = [np.c_[u, -w[:, 2]] for u, w in zip(up, (target, dtarget, ddtarget))]
        D = np.concatenate([C, Q])
    else:
        ask = up

    why, swing_why, unit_why = [], [[] for _ in lifts], []
    moving = deck.moves or (other is not None and other.moves)
    if moving and deck.seconds < K.STRETCH - 1.0:
        why.append(f"Only {deck.seconds:.0f} s of the sea were looked at: a shorter stretch shows smaller peaks "
                   f"({K.STRETCH:.0f} s are needed).")
    follows = one.mode in (K.ACTIVE, K.TENSION)
    missing = (one.unit.missing() if one.mode == K.PASSIVE else one.winch.missing() if follows else [])
    idle, vmax, amax = np.zeros(m, bool), None, None
    if follows and not missing:
        falls = K._number("The number of falls", one.winch.falls, 1.0)
        if falls != int(falls):
            raise ValueError("The number of falls must be a whole number.")
        speed = K._number("The winch's rope speed", one.winch.speed, above=True) - hoisting * falls
        idle = speed <= 1e-9
        vmax = np.where(idle, 1.0, speed) / falls
        amax = K._number("The winch's rope acceleration", one.winch.accel, above=True) / falls
    works = not missing and (follows or one.mode == K.PASSIVE)
    if one.mode == K.PASSIVE and works:
        need = 3.0 / (one.unit.damping * 2 * math.pi / one.unit.period)
        if moving and deck.lead < need - 1.0:
            unit_why.append(f"The passive unit needs {need:.0f} s before the stretch to settle, there are {deck.lead:.0f}.")
    missing = missing + K._nowhere(one)

    rise, speed_z, accel_z = _Middle(m), _Peaks(m), _Peaks(m)
    asked, ask_v, ask_a = _Middle(m), _Peaks(m), _Peaks(m)
    left, left_v, own, travel, stop = _Middle(m), _Peaks(m), _Peaks(m), _Peaks(m), np.zeros(m)
    off, across, arm = _Peaks(m), _Peaks(m), np.full(m, -math.inf)
    short = np.zeros(m, bool)

    # what steps through time: the winch or the unit (fine), the swing (at the ship's own steps)
    sub = max(1, math.ceil(dt / K.STEP - 1e-6))
    h = dt / sub
    if works and follows:
        mean = ask[0][q].mean(0) @ D
        seen_b = _fine(ask[0], dt, sub, K._number("The winch's reaction time", one.winch.delay))
        go_b = np.diff(seen_b, axis=0) / h
        go_b = np.concatenate([go_b, go_b[-1:]])
        y = seen_b[0] @ D - mean
        v = np.clip(go_b[0] @ D, -vmax, vmax)
        dv, two = amax * h, 2.0 * amax
    elif works:
        u = one.unit
        w, z = 2 * math.pi / K._number("The passive unit's own period", u.period, above=True), K._number(
            "The passive unit's damping", u.damping, above=True)
        half = K._number("The passive unit's stroke", u.stroke, above=True) / 2
        if z >= 1.0:
            raise ValueError("The passive unit's damping is a share of critical damping, below 1.")
        mean = up[0][q].mean(0) @ C
        push_b = -(up[2] if sub == 1 else _fine(up[2], dt, sub))
        A_, B_, C_, D_ = _oscillator(w, z, h)
        f = push_b / (w * w)
        g = np.diff(f, axis=0) / h
        a0 = f[:-1] - 2 * z * g / w
        q0_b, q1_b = a0 + g * h - A_ * a0 - B_ * g, g - C_ * a0 - D_ * g
        d, v = np.zeros(m), np.zeros(m)
    rope = None if one.rope is None else np.array([float(x.rope) for x in lifts])
    if rope is not None:
        ws = 2 * math.pi / np.array([K.pendulum_period(x) for x in rope])
        As, Bs, Cs, Ds = _oscillator(ws, K.SWING_DAMPING, dt)
        # f = −acc / w² per pose, so its pieces are the same for all but for these factors
        fb = -ddB[:, :2]
        gb = np.diff(fb, axis=0) / dt
        k_a, k_g = 1.0 / ws ** 2, -2 * K.SWING_DAMPING / ws ** 3
        e0 = (k_a * (1 - As), k_g * (1 - As) + (dt - Bs) / ws ** 2)
        e1 = (-Cs * k_a, (1 - Ds) / ws ** 2 - Cs * k_g)
        sd, sv = np.zeros((2, m)), np.zeros((2, m))
        for i, x in enumerate(rope):
            need = K.swing_lead(x)
            if deck.moves and deck.lead < need - 1.0:
                swing_why[i].append(f"The swing needs {need:.0f} s before the stretch to build up, there are {deck.lead:.0f}.")
    cs, sn = np.cos(np.radians(slew)), np.sin(np.radians(slew))
    lever = tip[:, 2] - foot[:, 2]

    def lean(beside, down, k0, k1):
        """The rope hanging ``beside`` ((2, steps, m), m) with its end ``down`` below: its lean in the ship's frame."""
        R = deck.R[k0:k1]
        r = [beside[0] * R[:, 0, c, None] + beside[1] * R[:, 1, c, None] - down * R[:, 2, c, None] for c in range(3)]
        for tr, name in ((r[0] * cs + r[1] * sn, "off"), (r[1] * cs - r[0] * sn, "side")):
            a = np.arctan2(tr, -r[2])
            if name == "off":
                off.add(a)
                np.maximum(arm, (radius * np.cos(a) + lever * np.sin(a)).max(0), out=arm)
            else:
                across.add(a)

    edges = [k for k in range(0, n, BLOCK) if n - k > 1] + [n]
    for k0, k1 in zip(edges, edges[1:]):
        c0 = max(start, k0) - k0                                  # the first of the block that counts
        counts = c0 < k1 - k0
        if works and follows:
            i0, i1 = k0 * sub, min(k1 * sub, len(seen_b))
            seen, go = seen_b[i0:i1] @ D - mean, go_b[i0:i1] @ D
            ys, vs = np.empty_like(seen), np.empty_like(seen)
            for i in range(len(seen)):
                ys[i] = y
                gap = seen[i] - y
                lim = np.sqrt(two * np.abs(gap))
                gap *= K.CATCH_UP
                np.minimum(np.maximum(gap, -lim, out=gap), lim, out=gap)
                gap += go[i]
                np.minimum(np.maximum(gap, -vmax, out=gap), vmax, out=gap)
                gap -= v
                v += np.minimum(np.maximum(gap, -dv, out=gap), dv, out=gap)
                vs[i] = v
                y += v * h
        elif works:
            i0, i1 = k0 * sub, min(k1 * sub, len(push_b))
            push = push_b[i0:i1] @ C
            ds, vs, on = np.empty_like(push), np.empty_like(push), np.zeros(push.shape, bool)
            q0 = q0_b[max(i0 - 1, 0):i1 - 1] @ C
            q1 = q1_b[max(i0 - 1, 0):i1 - 1] @ C
            for i in range(len(push)):
                j = i if i0 else i - 1
                if j >= 0:
                    d, v = A_ * d + B_ * v + q0[j], C_ * d + D_ * v + q1[j]
                    if max(d.max(), -d.min()) > half:
                        out = np.abs(d) > half
                        d[out], v[out], on[i] = np.sign(d[out]) * half, 0.0, out
                ds[i], vs[i] = d, v
        if rope is not None:
            sw = np.empty((2, k1 - k0, m))
            j0 = max(k0 - 1, 0)
            f, g = fb[j0:k1 - 1], gb[j0:k1 - 1]
            f, g = np.moveaxis(f, 1, 0) @ C, np.moveaxis(g, 1, 0) @ C                  # (2, steps, m)
            s0, s1 = f * e0[0] + g * e0[1], f * e1[0] + g * e1[1]
            for i in range(k1 - k0):
                j = i if k0 else i - 1
                if j >= 0:
                    sd, sv = As * sd + Bs * sv + s0[:, j], Cs * sd + Ds * sv + s1[:, j]
                sw[:, i] = sd
        if not counts:
            continue
        s = slice(k0 + c0, k1)
        z_, vz, az = up[0][s] @ C, up[1][s] @ C, up[2][s] @ C
        rise.add(z_), speed_z.add(vz), accel_z.add(az)
        want, wv = ask[0][s] @ D, ask[1][s] @ D
        asked.add(want), ask_v.add(wv), ask_a.add(ask[2][s] @ D)
        if works and follows:
            paid = ys[::sub][c0:]
            acc = np.empty_like(vs)
            acc[1:] = (vs[1:] - vs[:-1]) / h
            # (step i's change is from moment i to i + 1; the block's last one belongs to the next block's first)
            changes = acc[1:]
            tail = _next_change(y, v, k1 * sub, seen_b, go_b, D, mean, vmax, two, dv, h) if k1 < n else changes[-1:]
            changes = np.concatenate([changes, tail])[:(k1 - k0) * sub]
            if len(changes) < (k1 - k0) * sub:                       # (the very last moment goes on as the one before)
                changes = np.concatenate([changes, np.repeat(changes[-1:], (k1 - k0) * sub - len(changes), 0)])
            ch = changes.reshape(k1 - k0, sub, m)
            if k1 == n:
                ch[-1] = _largest(ch[-2])
            big = ch[np.arange(k1 - k0)[:, None], np.abs(ch).argmax(1), np.arange(m)][c0:]
            sp = vs[::sub][c0:]
            stop += (np.abs(vs[c0 * sub:]) >= vmax * (1 - 1e-9)).sum(0)
            idle_ = idle[None, :]
            left.add(np.where(idle_, want, want - mean - paid))
            left_v.add(np.where(idle_, wv, wv - sp))
            own.add(np.where(idle_, az, az - big))
        elif works:
            dd, vv, on_ = ds[::sub][c0:], vs[::sub][c0:], on[::sub][c0:]
            o_ = -(2 * z * w * vv + w * w * dd)
            o_[on_] = -push[::sub][c0:][on_]
            travel.add(dd), own.add(o_)
            stop += on[c0 * sub:].sum(0)
            lz, lv = z_ - mean + dd, vz + vv
            if target is not None:
                lz, lv = lz - target[s, 2] @ Q, lv - dtarget[s, 2] @ Q
            left.add(lz), left_v.add(lv)
        elif not missing:
            left.add(want), left_v.add(wv), own.add(az)
        if rope is not None:
            sq = sw[:, c0:]
            lean(sq, np.sqrt(np.maximum(rope ** 2 - (sq ** 2).sum(0), 0.0)), k0 + c0, k1)
            if target is not None and one.stands:
                b = np.moveaxis(target[s, :2] @ Q - B[s, :2] @ C, 1, 0)
                far = (b ** 2).sum(0)
                short |= far.max(0) >= rope ** 2
                lean(b, np.sqrt(np.maximum(rope ** 2 - far, 0.0)), k0 + c0, k1)
        else:
            lean(np.zeros((2, k1 - k0 - c0, m)), np.ones((1, m)), k0 + c0, k1)
        yield 0.02 + 0.98 * k1 / n

    out = []
    fine_n = (n - 1 - start) * sub + 1
    for i, x in enumerate(lifts):
        if short[i]:
            swing_why[i].append("The rope is too short to reach the place where the load stands.")
        factor, pick, pick_speed, lost = 1.0 + accel_z.v[i] / K.G, None, None, list(missing)
        got = not missing
        if got:
            factor = max(factor, 1.0 + own.v[i] / K.G)
            against = left_v.v[i]
            if target is not None and one.stands and against + hoisting[i] > 1e-3:
                if x.stiffness is None:
                    lost.append("the stiffness of crane and rope, for lifting off a deck that moves")
                else:
                    pick_speed = float(against + hoisting[i])
                    pick = K.pick_up_factor(mass, x.stiffness, pick_speed)
                    factor = max(factor, pick)
        ends = float(asked.v[i])
        passive_ = one.mode == K.PASSIVE and works
        at_limit = float(idle[i]) if idle[i] or not works else float(stop[i] / fine_n)
        out.append(K.Numbers(
            slew=float(slew[i]), radius=float(radius[i]), rise=float(rise.v[i]), speed=float(speed_z.v[i]),
            accel=float(accel_z.v[i]), asked_speed=float(ask_v.v[i]), asked_accel=float(ask_a.v[i]),
            off_lead=math.degrees(off.v[i]), side_lead=math.degrees(across.v[i]), arm=max(float(radius[i]), float(arm[i])),
            left=float(left.v[i]) if got else None, travel=float(travel.v[i]) if passive_ else None,
            at_limit=at_limit, factor=float(factor), missing=lost, pick_up=pick, pick_speed=pick_speed,
            why=list(why), swing_why=swing_why[i], unit_why=list(unit_why), series={"asked": np.array([ends, -ends])},
            made_of=K._made_of(deck, x)))
    return out


def _oscillator(w, zeta, h):
    """The four factors of ``lifting_ship._oscillator`` (``w``: one or many)."""
    wd = w * math.sqrt(1.0 - zeta * zeta)
    E, c, s = np.exp(-zeta * w * h), np.cos(wd * h), np.sin(wd * h)
    r = zeta * w / wd
    return E * (c + r * s), E * s / wd, -w * w * E * s / wd, E * (c - r * s)


def _largest(ch) -> np.ndarray:
    return ch[np.abs(ch).argmax(0), np.arange(ch.shape[1])]


def _next_change(y, v, i, seen_b, go_b, D, mean, vmax, two, dv, h) -> np.ndarray:
    """(1, m): what the winch's speed changes by in its next step (the block after this one makes that step)."""
    gap = seen_b[i] @ D - mean - y
    lim = np.sqrt(two * np.abs(gap))
    want = np.clip(go_b[i] @ D + np.clip(K.CATCH_UP * gap, -lim, lim), -vmax, vmax)
    return (np.clip(want - v, -dv, dv) / h)[None]


def swings(deck: K.Deck, tips, shortest: float, longest: float):
    """``lifting_ship.worst_swing`` for every tip of ``tips`` (m, 3): a generator that yields the share done and returns
    [{"rope", "lean", "grows"}]."""
    tips = np.asarray(tips, float)
    m, dt, start, damping = len(tips), deck.dt, deck.start, K.SWING_DAMPING
    C = np.concatenate([np.ones((1, m)), tips.T])
    B = _basis(deck)[:, :2]
    every = max(1, int(K.COARSEST / dt + 1e-6))
    acc, h, k0 = K.rates(B, dt)[1], dt * every, -(-start // every)
    far = lambda v: np.sqrt(((v @ C) ** 2).sum(1).max(0))                                               # noqa: E731
    push, travel = far(acc[start:]), far(B[start:] - B[start:].mean(0))
    a = acc[::every].reshape(-1, 8)
    n = len(a) + math.ceil(1200.0 / h)
    A, w = np.fft.rfft(a, n, axis=0), 2 * math.pi * np.fft.rfftfreq(n, h)[:, None]
    steps = max(1, math.ceil(math.log(longest / shortest) / 2 / 0.03))
    ropes = np.geomspace(shortest, longest, steps + 1 if longest > shortest else 1)
    best = [None] * m
    for i, L_ in enumerate(ropes):
        w0 = math.sqrt(K.G / L_)
        s = np.fft.irfft(-A / (w0 * w0 - w * w + 2j * damping * w0 * w), n, axis=0)[k0:len(a)]
        lean = far(s.reshape(-1, 2, 4)) / L_
        grows = lean / np.maximum(np.minimum(push / K.G, travel / L_), 1e-12)
        for k in range(m):
            deg = math.degrees(lean[k])
            key = (deg >= K.SEEN, float(grows[k]))
            if best[k] is None or key > best[k][0]:
                best[k] = (key, dict(rope=float(L_), lean=deg, grows=float(grows[k])))
        yield (i + 1) / len(ropes)
    return [b[1] for b in best]


# ---------------------------------------------------------------------------------------------------------------------
# the worst pose of each row

def key_of(r: L.Result) -> tuple:
    """What "worse" means between two poses of one row: its colour, its use, then its number."""
    use = r.use
    if use is None and r.parts:
        used = [p.use for p in r.parts if p.use is not None]
        use = max(used) if used else None
    if r.check == "C16":
        measure = (r.details.get("worst") or {}).get("lean", 0.0)
    elif r.check == "C11":
        measure = r.details.get("radius") or r.inputs.get("radius") or 0.0
    else:
        measure = r.value if r.value is not None else -1.0
    return P.RANK[r.status], -1.0 if use is None else round(use, 9), round(float(measure), 9)


def ropes_of(lifts) -> tuple | None:
    """(shortest, longest) over the lift; None when no rope is known."""
    v = [float(x) for lf in lifts for x in ((lf.rope,) if lf.ropes is None else (lf.rope, *lf.ropes)) if x is not None]
    return (min(v), max(v)) if v else None


def rows_of_all(deck: K.Deck, poses: list, limits: L.Limits = L.DEFAULT_LIMITS, span: tuple | None = None):
    """[[Result × 6] per pose] with ``numbers``: a generator (the share done). ``span``: the lift's (shortest, longest)
    rope."""
    lifts = [p.lift for p in poses]
    most = 0.6 if span and deck.periods else 1.0
    groups: dict = {}                                   # (the pick-up from another deck is looked at beside the free lift)
    for i, x in enumerate(lifts):
        groups.setdefault((id(x.against), bool(x.stands)), []).append(i)
    nums = [None] * len(lifts)
    for k, which in enumerate(groups.values()):
        got = yield from _share(numbers(deck, [lifts[i] for i in which]), most * k / len(groups), most * (k + 1) / len(groups))
        for i, nu in zip(which, got):
            nums[i] = nu
    grown = [None] * len(lifts)
    if span and deck.periods:
        grown = yield from _share(swings(deck, [x.tip for x in lifts], *span), most, 1.0)
    return [K.rows(deck, replace(x, ropes=span) if span else x, nu, limits, g) for x, nu, g in zip(lifts, nums, grown)]


def _share(gen, a: float, b: float):
    """``gen``'s own progress as the part from ``a`` to ``b``."""
    try:
        while True:
            yield a + (b - a) * next(gen)
    except StopIteration as stop:
        return stop.value


def thinned(n: int, keep, most: int = MOST) -> list:
    """The indices looked at first of ``n`` poses: evenly spread, ``keep`` (the ends of the steps) always."""
    if n <= most:
        return list(range(n))
    return sorted(set(np.unique(np.linspace(0, n - 1, most).round().astype(int)).tolist()) | {k for k in keep if 0 <= k < n})


@dataclass
class Found:
    """``worst``: check id -> (index of the pose, Result worked out there by ``lifting_ship`` itself, its Numbers);
    ``looked``: poses looked at."""
    worst: dict
    looked: int


def worst(deck: K.Deck, poses: list, limits: L.Limits = L.DEFAULT_LIMITS, keep=(), most: int = MOST, at_once: int = AT_ONCE):
    """The worst pose of each row, a generator (the share done). Up to ``most`` poses: every one is looked at. More: spread
    ones first (and ``keep``), then every pose between the neighbours of each row's worst ones."""
    if not poses:
        raise ValueError("The lift has no pose to look at.")
    first = thinned(len(poses), keep, most)
    all_ = len(first) == len(poses)
    span = ropes_of([p.lift for p in poses])
    keys: dict = {}

    def look(which, a, b):
        for k in range(0, len(which), at_once):
            part = which[k:k + at_once]
            got = yield from _share(rows_of_all(deck, [poses[i] for i in part], limits, span), a + (b - a) * k / len(which),
                                    a + (b - a) * min(k + at_once, len(which)) / len(which))
            keys.update((i, [key_of(r) for r in rs]) for i, rs in zip(part, got))
    yield from look(first, 0.0, 0.85 if all_ else 0.6)
    if not all_:
        more = set()
        for c in range(6):
            for i in sorted(first, key=lambda i: keys[i][c], reverse=True)[:ROUND]:
                k = first.index(i)
                more |= set(range(first[max(k - 1, 0)], first[min(k + 1, len(first) - 1)] + 1))
        yield from look(sorted(more - set(first)), 0.6, 0.85)
    done, out = {}, {}
    for c, cid in enumerate(IDS):
        i = max(sorted(keys), key=lambda i: keys[i][c])                     # (the first of equal ones)
        if i not in done:
            lift = replace(poses[i].lift, ropes=span) if span else poses[i].lift
            n = K.work_out(deck, lift)
            done[i] = K.rows(deck, lift, n, limits), n
        out[cid] = (i, done[i][0][c], done[i][1])
        yield 0.85 + 0.15 * (c + 1) / 6
    return Found(out, len(keys))


def run(gen):
    """A generator of this module to its end: its answer."""
    try:
        while True:
            next(gen)
    except StopIteration as stop:
        return stop.value


# ---------------------------------------------------------------------------------------------------------------------
# a Result as the plan's row

def _value(r: L.Result) -> tuple[str, str]:
    """(worst value, limit) in words, for the table."""
    t = lambda kg: "" if kg is None else P._t(kg)                                                       # noqa: E731
    if r.check == "C11":
        return t(r.value), t(r.limit)
    if r.check == "C12":
        one = lambda k: " / ".join("–" if p.inputs.get(k) is None else ut.deg(p.inputs[k], 1) for p in r.parts)   # noqa: E731
        return one("angle"), one("limit") if any(p.inputs.get("limit") is not None for p in r.parts) else "no limit entered"
    if r.check == "C13":
        if not r.parts:
            return "", ""
        return ("" if r.value is None else ut.speed(r.value, 2)), "not entered" if r.limit is None else ut.speed(r.limit, 2)
    if r.check == "C14":
        return ("" if r.value is None else f"±{ut.dist(r.value, 2)}"), (
            "not entered" if r.limit is None else f"±{ut.dist(r.limit, 2)}")
    if r.check == "C15":
        return ("" if r.value is None else f"× {r.value:.2f}"), (
            "no DAF entered" if r.limit is None else f"× {r.limit:.2f}")
    return ("" if r.value is None else f"{r.value:.1f} s"), ""


def row_of(r: L.Result, limits: L.Limits = L.DEFAULT_LIMITS, t: float | None = None, more=(), floor: str | None = None) -> P.Row:
    """``r`` as a row of the plan. ``more``: sentences behind its words; ``floor``: the least its colour may be."""
    status = r.status if floor is None or P.RANK[floor] <= P.RANK[r.status] else floor
    words = r.message
    if r.check == "C11" and r.details.get("hs_column") is not None:
        hs = r.inputs["hs"]
        words = words.replace(f"in waves of {ut.dist(hs, 1)}", f"in waves of {ut.dist(hs, 2)}")
    if status != r.status:
        words = words.replace(f" – {r.words.lower()}.", ".")
    more = [str(x).strip() for x in (*r.notes, *more) if x]
    value, limit = _value(r)
    use = r.use if r.use is not None else max((p.use for p in r.parts if p.use is not None), default=None)
    return P.Row(r.check, P.TITLES[r.check], status, use, value, limit, " ".join([words, *more]).strip(),
                 r.amber_at if r.amber_at is not None else limits.rigging if r.check == "C15" else limits.crane, t,
                 key_of(r)[2])


def how(r: L.Result, n: K.Numbers, lift: K.Lift, frame: bool = False) -> str:
    """How the row's number came about, to follow by hand: its own inputs, one short line. ``frame``: an A-frame, rated by its
    tilt."""
    v2 = lambda x: ut.speed(x, 2)                                                                        # noqa: E731
    acc = lambda x: f"{ut.dist(x, 2)}/s²"                                                                # noqa: E731
    m = lambda x: ut.dist(x, 2)                                                                          # noqa: E731
    gross = lift.load + lift.rigging + lift.hook_block
    if r.check == "C11":
        column = r.details.get("hs_column")
        factor = r.details.get("daf_applied", 1.0)
        # Follow the actual gross on the selected chart, including the still-water fallback.
        # The physical block still counts for pick-up (C15).
        included = lift.hook_block and r.value == (lift.load + lift.rigging) * factor
        mass = f"{P._t(lift.load)} load + {P._t(lift.rigging)} rigging"
        if not included:
            mass += f" + {P._t(lift.hook_block)} hook block"
        if column is None and r.limit:
            mass = f"({mass}) × {factor:.2f}"
        where = "at this tilt" if frame else f"radius {m(r.details.get('radius') or n.radius)}"
        chart = f", chart {P._t(r.limit)}" if r.limit is not None else ""
        if lift.hs is not None:
            chart += f", Hs {m(lift.hs)}"
        if column is not None:
            chart += f", Hs column {m(column)}"
        if included:
            chart += " (chart includes the hook block)"
        return f"{mass}, {where}{chart}"
    if r.check == "C12":
        return (f"the rope's largest lean from the crane's own upright: in the boom's plane {ut.deg(n.off_lead, 1)}, across it "
                f"{ut.deg(n.side_lead, 1)}" + (f"; rope {m(lift.rope)} from the boom's end to the load" if lift.rope else ""))
    if r.check == "C13":
        if not r.parts:
            return "the winch stands still"
        k = int(lift.winch.falls or 1)
        return (f"({v2(n.asked_speed)} to follow + {v2(lift.hoisting)} hoisting) × {k}; {acc(n.asked_accel)} × {k}")
    if r.check == "C14":
        tail = f"; unit's travel ±{m(n.travel)} of ±{m(lift.unit.stroke / 2)}" if n.travel is not None and lift.unit.stroke else ""
        return f"the boom's end goes up and down ±{m(n.rise)}, the winch leaves ±{m(n.left)}{tail}" if n.left is not None else \
            f"the boom's end goes up and down ±{m(n.rise)}"
    if r.check == "C15":
        text = f"boom's end: up to {v2(n.speed)} and {acc(n.accel)}, 1 + {n.accel:.2f} / 9.81 = {1 + n.accel / K.G:.2f}"
        if n.pick_up is not None:
            text += f"; lifted off or set down: × {n.pick_up:.2f} with {P._t(gross)} on {lift.stiffness / K.G / 1000.0:.0f} t/m at {v2(n.pick_speed)}"
        return text
    lo, hi = min(x for x in (lift.ropes or (lift.rope,))), max(x for x in (lift.ropes or (lift.rope,)))
    ropes = f"rope of {m(hi)}" if hi - lo < 0.01 else f"ropes of {m(lo)} to {m(hi)}"
    return f"{ropes}: 6.283 × the root of (length / 9.81)" if lift.rope is not None else "the rope's length is not known"
