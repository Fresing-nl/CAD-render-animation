"""Several cranes that hold one load, on a ship that moves in the sea or on different things (task 0858f) – NumPy only.

``lifting_multi.py`` hangs a load between cranes that stand still; ``lifting_sea.py`` has the winch of one crane at sea. Here:

* ``agree``: may these winches work on one load together? In words when not.
* ``one_winch`` / ``one_unit``: the winches of one ship on one load give the same rope: the weakest number of each decides.
* ``tracks``: where every hook is in the world, its winch at work.
* ``between``: how the hooks move against each other when the cranes stand on different things.
* ``carried``: the load's poses, hung from the hooks where they really are.
* ``Sea.rows``: what the sea adds to a crane's share: the lean and the weight for a moment.

Nothing here is ever green: no rule for a lift between two sides was read at a source. m, s, kg; z up; paid out = down is plus.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import lifting, lifting_path as LP, lifting_sea as LS, lifting_ship as K, units_text as ut

BETWEEN, SEA = "BETWEEN", "SEA"
HALF_WAY = "with the load half way"  # task 0936: the one place of the lift's slider the two sides are compared at, everywhere
TITLES = {BETWEEN: "Between the two sides", SEA: "The load at sea"}
STILL = ""                         # the side of what does not move
WORD = {K.OFF: "Off", K.PASSIVE: "Passive", K.ACTIVE: "Active", K.TENSION: "Constant tension"}
HOLDS = (K.ACTIVE, K.TENSION)      # the modes that hold a hook against something
SAMPLES = 24                       # moments of the sea a share is hung at before the worst is looked for
APART_S = 2.0                      # s between two of them
NO_RULE = "no rule for a lift between two sides was read: agree it with the cranes' makers"


# =====================================================================================================================
# 1 · what goes together
# =====================================================================================================================

@dataclass
class Who:
    """One crane of the lift in words: its ``name``, the ``side`` that moves it (``STILL`` = nothing) with its ``side_name``,
    the winch's ``mode`` and – in a mode that holds – the side ``on`` it holds against, ``on_name``."""
    name: str
    side: str
    side_name: str
    mode: str = K.OFF
    on: str = STILL
    on_name: str = "the seabed"

    @property
    def goes_with(self) -> str:
        """The side the hook goes up and down with."""
        return self.on if self.mode in HOLDS else self.side

    @property
    def goes_with_name(self) -> str:
        return self.on_name if self.mode in HOLDS else self.side_name


def apart(who) -> bool:
    return len({w.side for w in who}) > 1


def agree(who) -> str:
    """'' or why these winches cannot work on one load (a sentence without its end)."""
    who = list(who)
    at_work = [w for w in who if w.mode != K.OFF]
    if len(who) < 2 or not at_work:
        return ""
    if not apart(who):
        a = at_work[0]
        b = next((w for w in who if w.mode != a.mode), None)
        if b is not None:
            return (f"{a.name}'s winch is on {WORD[a.mode]} and {b.name}'s on {WORD[b.mode]}: they hold one load on one vessel, "
                    "so both need the same mode")
        b = next((w for w in who if w.goes_with != a.goes_with), None)
        if b is not None:
            return (f"{a.name} holds still against {a.on_name} and {b.name} against {b.on_name}: they hold one load, so both "
                    "need the same")
        return ""
    a = at_work[0]
    b = next((w for w in at_work if w.mode != a.mode), None)
    if b is not None:
        return (f"{a.name}'s winch is on {WORD[a.mode]} and {b.name}'s on {WORD[b.mode]}: two winches that work on one load need "
                "the same mode, or one of them stays Off")
    if a.mode not in HOLDS:
        return ""
    b = next((w for w in who if w.goes_with != a.goes_with), None)
    if b is not None:
        one = a.side.split(":LEVEL")[0] == b.side.split(":LEVEL")[0]              # (one of the two is kept level on the same vessel)
        turn = f"let {a.name} hold still against {b.side_name}" if b.mode == K.OFF and b.side != STILL and not one else \
            f"set both to {WORD[a.mode]}, holding still against the same"
        return (f"{a.name} holds still against {a.on_name}, and {b.name}'s hook goes up and down with {b.goes_with_name}: they "
                f"hold one load, so {turn}")
    return ""


def held(who) -> bool:
    """Does a winch hold the hooks of a lift that is apart on one motion?"""
    who = list(who)
    return apart(who) and any(w.mode in HOLDS for w in who) and not agree(who) and len({w.goes_with for w in who}) == 1


def one_winch(winches) -> K.Winch:
    """The winch two winches make that must give the same rope at the same time: the weakest number of each, at the hook."""
    w = list(winches)
    if len(w) == 1 or any(x is None or x.missing() for x in w):
        return w[0]
    return K.Winch(min(x.speed / x.falls for x in w), min(x.accel / x.falls for x in w), max(x.delay for x in w), 1)


def one_unit(units) -> K.Unit:
    """Two passive units under one load: the shorter stroke reaches its stop first, the shorter period is the stiffer gas."""
    u = list(units)
    if len(u) == 1 or any(x is None or x.missing() for x in u):
        return u[0]
    return K.Unit(min(x.stroke for x in u), min(x.period for x in u), damping=min(x.damping for x in u))


# =====================================================================================================================
# 2 · the hooks in the world
# =====================================================================================================================

@dataclass
class Part:
    """A crane of the lift at sea: ``who``; its ``ride`` (``lifting_sea.Ride``; None = stands still); ``other``: the ride of what
    its winch holds against (None = something that stands still); its winch's numbers."""
    who: Who
    ride: LS.Ride | None = None
    other: LS.Ride | None = None
    winch: K.Winch | None = None
    unit: K.Unit | None = None


def place(ride, rest, n: int) -> np.ndarray:
    """(n, 3): where places at rest are; ``ride`` None: there."""
    if ride is not None:
        return ride.place(rest)
    return np.array(np.broadcast_to(np.atleast_2d(np.asarray(rest, float)), (n, 3)))


def tracks(parts: dict, hooks: dict, dt: float, n: int, start: int = 0, winches: bool = True) -> dict:
    """{crane: (n, 3)}: the hooks (at rest ``hooks``: {crane: (3,)}) in the world, ``dt`` s apart. ``winches`` False: as if all
    were Off. The winches of one side give the same rope, worked out in the middle of their hooks."""
    out = {k: place(p.ride, hooks[k], n) for k, p in parts.items()}
    if not winches:
        return out
    groups: dict = {}
    for k, p in parts.items():
        if p.ride is not None and p.who.mode != K.OFF:
            groups.setdefault(p.who.side, []).append(k)
    for ks in groups.values():
        ps = [parts[k] for k in ks]
        a, P = ps[0], np.mean([hooks[k] for k in ks], axis=0)
        u = LS.rise(a.ride, a.other, P)
        own = LS.rise(a.ride, None, P) if a.other is not None else None
        left, _limit = LS.hold(a.who.mode, u, dt, one_winch([p.winch for p in ps]), one_unit([p.unit for p in ps]), start, own)
        for k in ks:
            out[k] = out[k] - np.outer(u - left, [0.0, 0.0, 1.0])
    return out


@dataclass
class Between:
    """How two sides of one lift move against each other over a stretch of sea, at the hooks."""
    a: str                        # the two cranes
    b: str
    a_side: str                   # and what they stand on, in words
    b_side: str
    up: float                     # ± m, the winches Off
    side: float                   # ± m sideways (the farthest from the middle)
    left: float                   # ± m up and down as the winches are set
    held: bool = False            # a winch holds against the other side
    minutes: float = 10.0
    at: str = ""                  # where the lift stood, in words ("" = as it stands now)

    def words(self) -> str:
        """The panel's and the sheet's line. It says what moves, never whether that is good enough."""
        at = f", {self.at}" if self.at else ""
        t = (f"{self.a} on {self.a_side} and {self.b} on {self.b_side}{at}: in {self.minutes:g} minutes of this sea their hooks move "
             f"±{ut.dist(self.up, 2)} up and down and ±{ut.dist(self.side, 2)} sideways against each other")
        if self.held:
            t += f"; the winch leaves ±{ut.dist(self.left, 2)} up and down"
        elif abs(self.left - self.up) > 0.005:
            t += f"; ±{ut.dist(self.left, 2)} up and down with the winch as it is set"
        return t


def _swing(d) -> tuple[float, float]:
    """(± m up and down, ± m sideways) of a difference of places (n, 3)."""
    side = d[:, :2] - 0.5 * (d[:, :2].min(axis=0) + d[:, :2].max(axis=0))
    return K.swing_through(d[:, 2]), float(np.sqrt((side * side).sum(axis=1)).max())


def between(parts: dict, hooks: dict, dt: float, n: int, start: int = 0) -> Between | None:
    """The two cranes on different sides whose hooks move most against each other; None: all stand on one thing."""
    who = [p.who for p in parts.values()]
    if not apart(who):
        return None
    bare, real = tracks(parts, hooks, dt, n, start, False), tracks(parts, hooks, dt, n, start)
    ok, best, keys = held(who), None, list(parts)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            wa, wb = parts[a].who, parts[b].who
            if wa.side == wb.side:
                continue
            up, side = _swing((bare[a] - bare[b])[start:])
            left, _s = _swing((real[a] - real[b])[start:])
            got = Between(a, b, wa.side_name, wb.side_name, up, side, left, ok, round((n - start) * dt / 60.0))
            if best is None or (got.left, got.up) > (best.left, best.up):
                best = got
    return best


def between_row(b: Between) -> LP.Row:
    """The row of the Check: red without a winch that holds against the other side, else amber."""
    row = LP.Row(BETWEEN, TITLES[BETWEEN], measure=b.left)
    row.value = f"±{ut.dist(b.left, 2)} up and down, ±{ut.dist(b.side, 2)} sideways"
    row.limit = "no rule read"
    if b.held:
        row.status = lifting.AMBER
        row.words = f"{b.words()} – {NO_RULE} – amber."
    else:
        row.status = lifting.RED
        row.words = (f"{b.words()}. No winch holds against the other side: set Winch at sea to Active or Constant tension – "
                     "red.")
    return row


# =====================================================================================================================
# 3 · the load between hooks that move
# =====================================================================================================================

def _inv(M) -> np.ndarray:
    R, t = M[:3, :3], M[:3, 3]
    out = np.eye(4)
    out[:3, :3], out[:3, 3] = R.T, -R.T @ t
    return out


def hung(lift, hooks: dict, ref, moved=None) -> list:
    """The bodies' poses hung from ``hooks`` alone (nothing under the load). ``ref``: their poses near there."""
    if lift._pf is not None:
        return [lift.planar(hooks, ref=ref[0], supports=False)[1]]
    start = [np.array(M, float) for M in ref]
    if moved is not None:
        for M in start:
            M[:3, 3] += moved
    return [np.array(M, float) for M in lift.hang(hooks, start, supports=[]).poses]


def _blend(A, B, u: float, about) -> np.ndarray:
    """Between two poses, turning about the point ``about`` of the load."""
    from . import lifting_multi as MM
    return MM.between(A, B, u, tuple(about))


def carried(lift, still: dict, sea: dict, base, resting=None, under=None, every: int = 1) -> np.ndarray:
    """(n, bodies, 4, 4): the load's places in the world at n moments. ``still`` / ``sea``: {crane: (n, 3)} the hooks on a still
    sea and as they are; ``base``: (n, bodies, 4, 4) the poses the lift's table gives there on a still sea; ``resting``: the
    share of the load that stands on something (n; None = it hangs); ``under``: (n, 4, 4) what that something does.
    ``every``: only each ``every``-th moment is hung, a smooth curve lies between them (the slow 3-D hang)."""
    base = np.asarray(base, float)
    n, keys = len(base), list(still)
    w = np.zeros(n) if resting is None else np.clip(np.asarray(resting, float), 0.0, 1.0)
    out = base.copy()
    kept: dict = {}
    rows = set(range(0, n, max(1, every))) | {n - 1}
    if every > 1:                                          # each moment around the pick-up and the set-down: a curve would round it
        for i in np.flatnonzero(np.diff(w)):
            rows |= set(range(max(0, i - every), min(n, i + 2 + every)))
    rows = sorted(rows)
    last = None
    for i in rows:
        hs, hw = {k: still[k][i] for k in keys}, {k: sea[k][i] for k in keys}
        if w[i] < 1.0:
            key = tuple(np.round(np.concatenate([*hs.values(), base[i].ravel()]), 6))
            if last is None or last[0] != key:
                last = key, [_inv(M) for M in hung(lift, hs, base[i])]
            moved = np.mean([hw[k] - hs[k] for k in keys], axis=0)
            got = [H @ B @ M for H, B, M in zip(hung(lift, hw, base[i], moved), last[1], base[i])]
        else:
            got = [M for M in base[i]]
        if w[i] > 0.0:
            V = np.eye(4) if under is None else under[i]
            cog = lift.bodies[0].cog
            got = [_blend(G, V @ M, float(w[i]), cog if b == 0 else lift.bodies[b].cog)
                   for b, (G, M) in enumerate(zip(got, base[i]))]
        kept[i] = got
    for i in rows:
        out[i] = kept[i]
    if len(rows) < n:
        _between_rows(out, base, rows)
    return out


def _between_rows(out, base, rows) -> None:
    """The moments between ``rows``: the way off the table's pose (a turn and a shift) on a smooth curve through them."""
    x, all_ = np.asarray(rows, float), np.arange(len(out), dtype=float)
    for b in range(out.shape[1]):
        D = np.array([out[i, b] @ _inv(base[i, b]) for i in rows])
        v = np.concatenate([D[:, :3, :3].reshape(len(rows), 9), D[:, :3, 3]], axis=1)
        s = smooth(x, v, all_)
        for i in range(len(out)):
            if i in rows:
                continue
            U, _s, Vt = np.linalg.svd(s[i, :9].reshape(3, 3))
            M = np.eye(4)
            M[:3, :3], M[:3, 3] = U @ Vt, s[i, 9:]
            out[i, b] = M @ base[i, b]


def smooth(x, v, at) -> np.ndarray:
    """A curve through (``x``, ``v``) at ``at``: cubic between two points, its slope there from the neighbours (Catmull-Rom)."""
    x, v, at = np.asarray(x, float), np.asarray(v, float), np.asarray(at, float)
    if len(x) < 3:
        return np.stack([np.interp(at, x, v[:, k]) for k in range(v.shape[1])], axis=1)
    m = np.gradient(v, x, axis=0)
    i = np.clip(np.searchsorted(x, at, side="right") - 1, 0, len(x) - 2)
    h = x[i + 1] - x[i]
    u = ((at - x[i]) / h)[:, None]
    h = h[:, None]
    return ((1 + 2 * u) * (1 - u) ** 2 * v[i] + u * (1 - u) ** 2 * h * m[i] + u * u * (3 - 2 * u) * v[i + 1]
            + u * u * (u - 1) * h * m[i + 1])


# =====================================================================================================================
# 4 · what the sea adds to a crane's share
# =====================================================================================================================

@dataclass
class Added:
    """A crane's share at sea at one place of the slider."""
    p: float
    share: float                  # kg on a still sea
    low: float                    # kg: the least and the most the lean and the hooks' heights make of it
    high: float
    factor: float                 # the most the motion multiplies it with, for a moment
    most: float                   # kg: the largest of share x factor at one moment


def _peaks(v, k: int, gap: int) -> list:
    """The moments of the ``k`` largest values of ``v``, at least ``gap`` apart."""
    out: list = []
    for i in np.argsort(-np.asarray(v, float)):
        if all(abs(int(i) - j) >= gap for j in out):
            out.append(int(i))
            if len(out) == k:
                break
    return out


@dataclass
class Sea:
    """The sea of a lift: its cranes' ``parts``, moments ``dt`` s apart (``n`` of them, those before ``start`` only let the
    winches settle). ``charts``: {crane: significant wave height (m) its chart is read for}, for the words."""
    parts: dict
    dt: float
    n: int
    start: int = 0
    charts: dict | None = None
    refused: str = ""             # a lift that cannot be: the sentence, a red row
    _between: object = None

    def between(self, lift) -> Between | None:
        """At the middle of the slider."""
        if self._between is None:
            self._between = (between(self.parts, lift.hooks(lift.joint_values(50.0)), self.dt, self.n, self.start),)
            if self._between[0] is not None:
                self._between[0].at = HALF_WAY
        return self._between[0]

    def added(self, lift, p: float) -> dict:
        """{crane: ``Added``} at slider position ``p``: the load is hung from the hooks where the sea has them at the moments
        that pull most; the load's mass counts over each hook by its share."""
        m = lift.moment(p, exact=lift._pf is None)
        hooks = m.hooks
        T = {k: v[self.start:] for k, v in tracks(self.parts, hooks, self.dt, self.n, self.start).items()}
        keys = list(T)
        acc = {k: K.rates(T[k][:, 2], self.dt)[1] for k in keys}
        rel = np.concatenate([T[k] - T[keys[0]] - (hooks[k] - hooks[keys[0]]) for k in keys[1:]], axis=1)
        gap = max(1, int(round(APART_S / self.dt)))
        rows: list = []
        for v in [*(s * rel[:, i] for i in range(rel.shape[1]) if float(np.ptp(rel[:, i])) > 1e-4 for s in (1.0, -1.0)),
                  *(acc[k] for k in keys)]:
            rows += _peaks(v, 3, gap)
        rows = sorted(set(rows))[:max(SAMPLES, 3 * rel.shape[1] + 4)]
        still = self._shares(lift, hooks, m.poses, hooks)
        got = {i: self._shares(lift, {k: T[k][i] for k in keys}, m.poses, hooks) for i in rows}
        # the share is nearly straight in the hooks' places: a line through what was hung finds the worst moment
        A = np.c_[np.ones(len(rows)), rel[rows]]
        out = {}
        for k in keys:
            c = np.linalg.lstsq(A, np.array([got[i][k] for i in rows]), rcond=None)[0]
            guess = (c[0] + rel @ c[1:]) * (1.0 + acc[k] / K.G)
            seen = dict(got)
            for i in _peaks(guess, 3, gap):
                if i not in seen:
                    seen[i] = self._shares(lift, {q: T[q][i] for q in keys}, m.poses, hooks)
            s = [v[k] for v in seen.values()]
            most = max(v[k] * (1.0 + float(acc[k][i]) / K.G) for i, v in seen.items())
            out[k] = Added(float(p), float(still[k]), float(min([*s, still[k]])), float(max([*s, still[k]])),
                           1.0 + max(0.0, float(acc[k].max())) / K.G, float(max(most, still[k])))
        return out

    def _shares(self, lift, hooks: dict, ref, was: dict) -> dict:
        if lift._pf is not None:
            pl = lift.planar(hooks, ref=ref[0], supports=False)[0]
            return {lift._pf.a: pl.share_a, lift._pf.b: pl.share_b}
        moved = np.mean([hooks[k] - was[k] for k in hooks], axis=0)
        start = [np.array(M, float) for M in ref]
        for M in start:
            M[:3, 3] += moved
        h = lift.hang(hooks, start, supports=[])
        out = {k: 0.0 for k in hooks}
        for lg, hold in zip(h.legs, lift.holds):
            if lg.taut:
                d = lg.top - lg.bottom
                out[hold.crane] += lg.force * float(d[2]) / max(1e-12, float(np.linalg.norm(d))) / K.G
        return out

    def rows(self, lift, worst: dict) -> dict:
        """{crane: [rows]} for the Check. ``worst``: {crane: ``lifting_path.Found``}: the sea is added at each crane's own worst
        moment and at the middle of the slider."""
        out = {c.key: [] for c in lift.cranes}
        if self.refused:
            for k in out:
                out[k].append(LP.Row(BETWEEN, TITLES[BETWEEN], lifting.RED, t=0.0, words=f"{self.refused.rstrip('.')} – red."))
            return out
        if not self.parts or all(p.ride is None for p in self.parts.values()):
            return out
        ps = {50.0}
        for f in worst.values():
            r = f.worst.get("C1")
            if r is not None and r.t is not None:
                ps.add(round(float(r.t), 3))
        got = [self.added(lift, p) for p in sorted(ps)]
        b = self.between(lift)
        for c in lift.cranes:
            rows = [self._sea_row(lift, c, g[c.key]) for g in got]
            out[c.key].append(max(rows, key=lambda r: (r.use or 0.0, r.measure)))
            if b is not None:
                out[c.key].append(between_row(b))
                out[c.key][-1].t = 50.0
        return out

    def _sea_row(self, lift, crane, a: Added) -> LP.Row:
        row = LP.Row(SEA, TITLES[SEA], lifting.AMBER, t=a.p, measure=a.most)
        kg = lambda v: ut.t(v / 1000.0, 2)                                                   # noqa: E731
        part = lambda v: f"{(v / max(a.share, 1e-9) - 1.0) * 100.0:+.1f} %".replace("-", "−")        # noqa: E731
        row.value = kg(a.most)
        row.limit = "no rule read"
        c1 = next((r for r in crane.rows(lift.joint_values(a.p)[crane.key], a.most) if r.id == "C1"), None)
        head = (f"{crane.key} carries up to {kg(a.most)} for a moment at sea: its share of {kg(a.share)} changes by "
                f"{part(a.low)} to {part(a.high)} with the lean, and the motion makes it up to {a.factor:.2f} times as heavy")
        if c1 is None or c1.use is None:
            row.words = f"{head} – its chart use is not checked – amber."
            return row
        row.use = c1.use
        hs = float((self.charts or {}).get(crane.key) or 0.0)
        if hs > 0.0:                                       # task 0936: the column that is read, not the waves typed
            hs = _column(crane, lift.joint_values(a.p)[crane.key], a.most, hs)
        head += f"; that is {c1.use * 100.0:.0f} % of its chart"
        if hs > 0.0:
            row.words = f"{head} for waves of {ut.dist(hs)}, which may count the motion already – amber."
        elif c1.use > 1.0 + 1e-9:
            row.status = lifting.RED
            row.words = f"{head} – red."
        else:
            row.words = f"{head}. A load that is jerked off its place pulls more: not counted – amber."
        return row


def _column(crane, values: dict, share_kg: float, hs: float) -> float:
    """The wave height (m) of the chart column – an A-frame: of the table – that gives the use at waves of ``hs``."""
    ro = crane.readout(values, share_kg)
    if ro.chart is not None:
        got = ro.chart.config.get("hs")
    else:
        got = min((float(t.hs) for t in crane.charts if getattr(t, "hs", None) is not None and t.hs >= hs - 1e-9), default=None)
    return float(got) if got is not None else hs
