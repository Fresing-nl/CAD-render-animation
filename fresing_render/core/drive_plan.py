"""From a ``Drive`` to a ``Track``: where the thing really is at every frame (task 0846a; DRIVE-API §8 as changed by §18).

``plan(drive, model, fps)`` does it at once; ``Planner(...)`` in steps that can be stopped: ``step(0.02)`` works for about
20 ms and says whether it is done, ``share`` 0 … 1, then ``track``. Both give the same track, whatever the budget.

Every piece is worked out as ``Rows``: moments with a place, a heading and speeds, on the piece's own clock – never on the
frames. The frames are read from them at the end, so waits have their rows, a piece is never cut to whole frames and the
way does not depend on the frame rate. A piece starts from where the last one really ended: the track never jumps.

- a **recorded** piece is played by its own clock;
- an **exact** kind stays on the path; where the path bends tighter than it can turn it runs wide with its steering at the
  stop and comes back (``_run_wide``) – "the real line";
- a **piloted** kind is steered by its own ``pilot`` through ``step``;
- a **towed** thing is ``towed(track of what pulls it, hitch, length)``.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field, replace

import numpy as np

from . import drive as D
from .drive import Curve, Drive, Limits, Piece, State, Surface, Target
from .drive_controls import Controls

ROW = ("t", "x", "y", "heading", "u", "v", "r", "go", "steer", "side", "spin", "ap_go", "ap_steer", "ap_side", "ap_spin",
       "flow_x", "flow_y", "s", "off")
R = {c: i for i, c in enumerate(ROW)}
GRAVITY = 9.81
PILOT_DT = 1.0 / 60.0             # s: how often a pilot looks
MOST_FRAMES = 2_000_000             # a day at 24 pictures a second: more is a mistake, and would fill the memory


WAITS: dict = {}                   # a name in a wait's ``extra`` -> fn(piece, ctx) that gives its rows (task 0843c: against a quay)
CUTS: dict = {}                    # the same name -> fn(piece, rows, ctx): the rows of the path before it, cut where that wait takes over


@dataclass
class Track:
    """One row per frame, from the first to the last. ``u``, ``v``, ``r`` on the plane (a ship: through the water; over the
    ground = that + ``flow``). ``go`` … ``spin`` as pressed, ``ap_*`` as applied; an exact kind's edited piece has worked-out
    ones (``steer`` = share of full lock). ``s`` = metres along the piece, ``off`` = metres from its path (+ = left)."""
    t: np.ndarray
    x: np.ndarray
    y: np.ndarray
    heading: np.ndarray
    u: np.ndarray
    v: np.ndarray
    r: np.ndarray
    go: np.ndarray
    steer: np.ndarray
    side: np.ndarray
    spin: np.ndarray
    ap_go: np.ndarray
    ap_steer: np.ndarray
    ap_side: np.ndarray
    ap_spin: np.ndarray
    flow_x: np.ndarray
    flow_y: np.ndarray
    s: np.ndarray
    off: np.ndarray
    piece: np.ndarray             # which piece each frame belongs to
    notes: list = field(default_factory=list)
    starts: list = field(default_factory=list)     # s at which every piece starts
    fps: float = 25.0

    def __len__(self):
        return len(self.t)

    @property
    def seconds(self) -> float:
        return float(self.t[-1]) if len(self.t) else 0.0


@dataclass
class Rows:
    """A piece on its own clock (n x ``ROW``, ``t`` from 0) and the model's state at its end. ``ramps``: between two rows the
    speed changes steadily (an exact kind's rows lie centimetres apart, not moments)."""
    a: np.ndarray
    state: State
    ramps: bool = False

    @property
    def seconds(self) -> float:
        return float(self.a[-1, 0])

    def at(self, t: np.ndarray) -> np.ndarray:
        a = self.a
        if len(a) == 1:
            return np.repeat(a, len(t), 0)
        i = np.minimum(np.maximum(np.searchsorted(a[:, 0], t, side="right") - 1, 0), len(a) - 2)
        dt = a[i + 1, 0] - a[i, 0]
        f = np.minimum(np.maximum((t - a[i, 0]) / np.where(dt > 1e-12, dt, 1.0), 0.0), 1.0)
        out = a[i] + (a[i + 1] - a[i]) * f[:, None]
        if self.ramps:                                  # the share of the way, not of the time
            v0 = np.hypot(a[i, R["u"]], a[i, R["v"]])
            v1 = np.hypot(a[i + 1, R["u"]], a[i + 1, R["v"]])
            m = np.where(v0 + v1 > 1e-12, v0 + v1, 1.0)
            g = np.where(v0 + v1 > 1e-12, f * (2.0 * v0 + (v1 - v0) * f) / m, f)
            for c in ("x", "y", "heading", "s", "off"):
                k = R[c]
                out[:, k] = a[i, k] + (a[i + 1, k] - a[i, k]) * g
        out[:, 0] = t
        return out


@dataclass
class Ctx:
    """What a piece's plan function is given."""
    model: object
    surface: Surface | None
    cruise: float
    notes: list
    state: State | None = None    # where the last piece ended (None: this is the first)
    index: int = 0
    first_heading: float | None = None
    more: bool = False            # another piece follows without a stop
    v_out: float = 0.0            # how fast it is at the end of this piece
    moving: bool = False          # it was given how it starts (``start``)
    share: float = 0.0            # of this piece, for the progress
    max_seconds: float | None = None

    @property
    def tag(self) -> str:
        return f"Piece {self.index + 1}: "


# =====================================================================================================================
# the planner
# =====================================================================================================================

class Planner:
    def __init__(self, drive: Drive, model, fps: float = 25.0, surface: Surface | None = None,
                 cruise: float | None = None, start: State | None = None, max_seconds: float | None = None):
        D.check(drive, model)
        if model.follows == "towed":
            raise ValueError(f"The {model.name} is towed: it follows what pulls it.")
        ready = getattr(model, "prepared", None)              # task 0889c: a kind that adds headings and waiting times of its own
        drive = ready(drive) if ready is not None else drive
        fps = D.number(fps, "The frame rate is a number above 0.")
        if fps <= 0:
            raise ValueError("The frame rate is a number above 0.")
        if cruise:
            cruise = D.number(cruise, "The speed is a number above 0.", 1e-3)
        self.share, self.track = 0.0, None
        self._gen = _plan(self, drive, model, float(fps), surface, cruise, start, max_seconds)

    def step(self, budget: float = 0.02) -> bool:
        """Works for about ``budget`` seconds; True = done (``track`` is there). Not calling it again = stopped."""
        end = time.perf_counter() + budget
        while self.track is None:
            try:
                next(self._gen)
            except StopIteration as e:
                self.track, self.share = e.value, 1.0
            if time.perf_counter() >= end:
                break
        return self.track is not None


def plan(drive: Drive, model, fps: float = 25.0, surface: Surface | None = None, cruise: float | None = None,
         start: State | None = None, max_seconds: float | None = None) -> Track:
    """The drive as the thing will really move, one row per frame. ``cruise`` = the speed where the drive says none (m/s;
    None: the kind's own ``cruise``, else 60 % of the top speed). ``start`` = already moving when the film starts. ValueError = refused, in words."""
    p = Planner(drive, model, fps, surface, cruise, start, max_seconds)
    while not p.step(1e9):
        pass
    return p.track


def _run(gen_or_rows):
    """A plan function's rows, whether it is a generator or not."""
    if hasattr(gen_or_rows, "send"):
        return (yield from gen_or_rows)
    return gen_or_rows


def _plan(job, drive, model, fps, surface, cruise, start, max_seconds):
    lim = model.limits(0.0)
    ctx = Ctx(model, surface, cruise or getattr(model, "cruise", 0.0) or 0.6 * lim.u_max, list(getattr(model, "said", ())), start, first_heading=_first_heading(drive, model),
              max_seconds=max_seconds, moving=start is not None)
    done, which = [], []
    n = len(drive.pieces)
    mine = getattr(drive, "numbers", None) or range(n)            # (``prepared`` put pieces in between: they count to the one after them)
    for i, p in enumerate(drive.pieces):
        ctx.index, ctx.share = i, 0.0
        ctx.more, ctx.v_out = _onward(drive, i, model)
        ctx.tagged = n > 1
        gen = _piece(p, ctx)
        while True:
            try:
                next(gen)
            except StopIteration as e:
                parts = e.value
                break
            job.share = (i + ctx.share) / n
            yield
        q = drive.pieces[i + 1] if i + 1 < n else None
        cut = next((fn for name, fn in CUTS.items() if name in q.extra), None) if q is not None and q.kind == "wait" else None
        if cut is not None and p.kind == "drive":
            parts[-1] = cut(q, parts[-1], ctx)
        for rows in parts:
            done.append(rows)
            which.append(mine[i])
        ctx.state = parts[-1].state
        yield
    return _frames(done, which, ctx.notes, fps, max(mine, default=-1) + 1)


def _first_heading(drive: Drive, model) -> float:
    if drive.heading is not None:
        return float(drive.heading)
    for p in drive.pieces:                                        # it looks the way it will leave
        if p.kind == "drive":
            cv = D.curve_of(p, model)
            return float(cv.dir[0]) + float(_heading_off(p, cv, 0.0)) + (math.pi if p.reverse else 0.0)
        if p.kind == "spin":
            break
    return 0.0


def _onward(drive: Drive, i: int, model) -> tuple:
    """(does piece ``i`` run into the next one without a stop, how fast it is at its end). It runs on when both say they are
    moving where they meet, and the next one really starts there, the same way."""
    p = drive.pieces[i]
    if i + 1 >= len(drive.pieces):
        return False, _end_speed(p, 1)
    q = drive.pieces[i + 1]
    if p.kind != "drive" or q.kind != "drive" or q.wait > 0.0 or p.reverse != q.reverse:
        return False, 0.0
    v = min(_end_speed(p, 1), _end_speed(q, 0))
    if v <= 0.0:
        return False, 0.0
    a, b = D.curve_of(p, model), D.curve_of(q, model)
    gap = max(2.0 * D.tolerance(model), 0.1 if q.samples is None else 1.0)      # a take starts where the thing really was
    if math.hypot(*(a.xy[-1] - b.xy[0])) > gap or \
            abs(D.wrap(float(a.dir[-1] - b.dir[0]))) > math.radians(20.0):
        return False, 0.0
    return True, v


def _end_speed(p: Piece, which: int) -> float:
    k = p.speed_keys
    if k is None or len(k) == 0:
        return 0.0
    row = k[-1] if which else k[0]
    return float(row[1]) if abs(row[0] - (p.last if which else 0.0)) < 1e-6 else 0.0


def _frames(done, which, notes, fps, n) -> Track:
    if not done:
        z = np.zeros(0)
        return Track(*[z] * len(ROW), piece=np.zeros(0, int), notes=["Nothing to drive: it never moved."], fps=fps)
    t0 = np.r_[0.0, np.cumsum([r.seconds for r in done])]
    count = int(math.ceil(t0[-1] * fps - 1e-3)) + 1               # the last frame has reached the end
    if count > MOST_FRAMES:
        raise ValueError(f"This drive takes {t0[-1] / 3600.0:.0f} hours: raise its speed or its speed keys.")
    tf = np.arange(count) / fps
    k = np.minimum(np.searchsorted(t0, tf + 1e-9, side="right") - 1, len(done) - 1)
    out = np.empty((count, len(ROW)))
    turn = 0.0
    for j, rows in enumerate(done):
        h0 = rows.a[0, R["heading"]] + turn                       # headings never jump by a turn between two pieces
        if j:
            turn += D.nearest_turn(h0, last) - h0
        m = k == j
        if m.any():
            out[m] = rows.at(tf[m] - t0[j])
            out[m, R["heading"]] += turn
        last = rows.a[-1, R["heading"]] + turn
    out[:, 0] = tf
    which = np.array(which)
    starts = [float(t0[int(np.argmax(which == i))]) for i in range(n)]
    return Track(*[out[:, c] for c in range(len(ROW))], piece=which[k], notes=notes, starts=starts, fps=fps)


def _piece(p: Piece, ctx: Ctx):
    """All the rows of one piece: a list of ``Rows`` (its waiting time first)."""
    if p.samples is not None:
        rows = _recorded(p, ctx)
        if rows is not None:
            return [rows]
        ctx.notes.append(ctx.tag + "it no longer starts as it was driven, so it follows the smoothed path now.")
    parts = []
    if p.kind == "drive":
        _start(p, ctx)
        if p.wait > 0.0:
            parts.append((yield from _wait(p.wait, True, ctx)))
            ctx.state = parts[-1].state
        parts += (yield from (_piloted(p, ctx) if ctx.model.follows == "piloted" else _exact(p, ctx)))
        return parts
    if p.wait > 0.0:
        _place(p, ctx)
        parts.append((yield from _wait(p.wait, p.hold, ctx)))
        ctx.state = parts[-1].state
    _place(p, ctx)
    if p.kind == "wait":
        own = next((fn for name, fn in WAITS.items() if name in p.extra), None)
        parts.append((yield from (_run(own(p, ctx)) if own is not None else _wait(p.seconds, p.hold, ctx))))
    elif p.kind == "spin":
        parts.append((yield from _spin(p, ctx)))
    else:
        parts.append((yield from _run(D.PIECES[p.kind](p, ctx))))
    return parts


def _place(p: Piece, ctx: Ctx) -> None:
    """The first piece has no path: the drive says where it stands and looks."""
    if ctx.state is None:
        x, y = p.points[0] if len(p.points) else (0.0, 0.0)
        ctx.state = ctx.model.start(float(x), float(y), float(ctx.first_heading))


def _start(p: Piece, ctx: Ctx) -> None:
    if ctx.state is None:
        cv = D.curve_of(p, ctx.model)
        h = float(cv.dir[0]) + float(_heading_off(p, cv, 0.0)) + (math.pi if p.reverse else 0.0)
        v = _end_speed(p, 0)
        ctx.state = ctx.model.start(float(cv.xy[0, 0]), float(cv.xy[0, 1]), h, -v if p.reverse else v)


# =====================================================================================================================
# recorded, waiting, turning on the spot
# =====================================================================================================================

def rows_of(samples: np.ndarray) -> np.ndarray:
    """A recording as rows (n x ``ROW``) from t = 0."""
    a = np.zeros((len(samples), len(ROW)))
    a[:, :11] = samples[:, :11]
    a[:, 0] -= samples[0, 0]
    a[:, 3] = np.unwrap(a[:, 3])
    if samples.shape[1] >= len(D.COLUMNS) + len(D.EXTRA):
        a[:, R["ap_go"]:R["flow_y"] + 1] = samples[:, len(D.COLUMNS):len(D.COLUMNS) + len(D.EXTRA)]
    else:
        a[:, R["ap_go"]:R["ap_spin"] + 1] = samples[:, 7:11]
    d = np.diff(a[:, 1:3], axis=0)
    a[:, R["s"]] = np.r_[0.0, np.cumsum(np.sqrt((d * d).sum(1)))]
    return a


def _recorded(p: Piece, ctx: Ctx) -> Rows | None:
    a = rows_of(p.samples)
    s = ctx.state
    if s is not None:
        dx, dy = s.x - a[0, 1], s.y - a[0, 2]
        dh = float(D.wrap(s.heading - a[0, 3]))
        gap = math.hypot(dx, dy)
        if gap > 2.0 * D.tolerance(ctx.model) or abs(dh) > math.radians(3.0):
            return None
        if ctx.index and abs(math.hypot(s.u, s.v) - math.hypot(a[0, R["u"]], a[0, R["v"]])) > max(0.08 * ctx.model.limits(0.0).u_max, 0.15):
            return None                                           # it comes in at another speed now: no jump
        if gap > D.SAME_PLACE or abs(dh) > D.SAME_TURN:           # the last bit of an edited piece's end, faded out
            over = max(30.0 * gap, 20.0 * abs(dh), 0.5)           # m of way
            f = np.minimum(a[:, R["s"]] / over, 1.0)
            w = 1.0 - f * f * (3.0 - 2.0 * f)
            a[:, 1] += dx * w
            a[:, 2] += dy * w
            a[:, 3] += dh * w
    e = a[-1]
    state = D.resume(ctx.model, State(*(float(q) for q in e[1:7]), t=float(e[0])), Controls(*(float(q) for q in e[7:11])))
    return Rows(a, state)


def _wait(seconds: float, hold: bool, ctx: Ctx):
    if ctx.model.follows == "piloted":
        return (yield from _stand_piloted(seconds, hold, ctx))
    s = ctx.state
    a = np.zeros((2, len(ROW)))
    a[:, 1:4] = s.x, s.y, s.heading
    a[1, 0] = seconds
    ctx.state = replace(s, u=0.0, v=0.0, r=0.0)
    return Rows(a, ctx.state)


def _turns(p: Piece, ctx: Ctx) -> tuple:
    """A spin's (seconds, angle) keys, slowed where they ask more than the thing can turn."""
    k = p.heading_keys if p.heading_keys is not None else np.zeros((1, 2))
    if k[0, 0] > 1e-9:
        k = np.vstack([[0.0, 0.0], k])
    ks, kh = k[:, 0].copy(), k[:, 1].copy()
    if p.seconds > ks[-1] + 1e-9:
        ks, kh = np.r_[ks, p.seconds], np.r_[kh, kh[-1]]
    top = ctx.model.limits(0.0).yaw_max
    need = np.diff(ks)
    least = np.abs(np.diff(kh)) / top if math.isfinite(top) and top > 0 else np.zeros(len(need))
    if (least > need * 1.05 + 1e-9).any():
        ctx.notes.append(ctx.tag + f"it cannot turn that fast: {np.maximum(need, least).sum():.1f} s instead of {need.sum():.1f} s.")
        ks = np.r_[ks[0], ks[0] + np.cumsum(np.maximum(need, least))]
    return ks, kh


def _spin(p: Piece, ctx: Ctx):
    ks, kh = _turns(p, ctx)
    if ctx.model.follows == "piloted":
        return (yield from _spin_piloted(ks, kh, p.hold, ctx))
    s = ctx.state
    n = max(int(math.ceil(ks[-1] / 0.05)), 1)
    t = np.linspace(0.0, ks[-1], n + 1)
    # it does not start turning at once: the angle is read over a third of a second round every moment
    w = min(0.17, 0.25 * ks[-1])
    off = np.linspace(-w, w, 9)
    h = np.interp(t[:, None] + off[None, :] * np.minimum(np.minimum(t, ks[-1] - t) / max(w, 1e-9), 1.0)[:, None], ks, kh).mean(1)
    a = np.zeros((n + 1, len(ROW)))
    a[:, 0] = t
    a[:, 1], a[:, 2], a[:, 3] = s.x, s.y, s.heading + h
    if n > 0 and ks[-1] > 0:
        a[:, R["r"]] = np.gradient(h, t)
        top = ctx.model.limits(0.0).yaw_max
        if math.isfinite(top) and top > 0:
            a[:, R["spin"]] = a[:, R["ap_spin"]] = np.clip(a[:, R["r"]] / top, -1.0, 1.0)
    return Rows(a, D.resume(ctx.model, State(s.x, s.y, float(a[-1, 3]), t=s.t + float(t[-1]))))


# =====================================================================================================================
# exact kinds: on the path
# =====================================================================================================================

def _heading_off(p: Piece, cv: Curve, s):
    k = p.heading_keys
    if p.kind != "drive" or k is None or len(k) == 0:
        return np.zeros(np.shape(s))
    return np.interp(s, cv.at_to_s(k[:, 0]), k[:, 1])


def keys_speed(ks, kv, s):
    """The speed between speed keys: v² runs straight over the metres = a steady speeding up or braking."""
    return np.sqrt(np.maximum(np.interp(s, ks, np.asarray(kv, float) ** 2), 0.0))


def _wanted(p: Piece, cv: Curve, cruise: float) -> np.ndarray:
    if p.speed_keys is None or len(p.speed_keys) == 0 or p.speed_keys[:, 1].max() <= 0.0:      # nothing said, or only where it stands
        return np.full(len(cv.ss), float(cruise))
    return keys_speed(cv.at_to_s(p.speed_keys[:, 0]), p.speed_keys[:, 1], cv.ss)


def _change(kap: np.ndarray, ss: np.ndarray, over: float) -> np.ndarray:
    """How fast the curvature changes along the way (1/m²), over a stretch of ``over`` metres."""
    e = ss[-1]
    a, b = np.maximum(ss - over / 2, 0.0), np.minimum(ss + over / 2, e)
    return np.abs(np.interp(b, ss, kap) - np.interp(a, ss, kap)) / np.maximum(b - a, 1e-9)


def _over(model) -> float:
    return min(1.0, max(0.2, 0.25 * D._of(model, "length")))


def turn_of(p: Piece, cv: Curve, model) -> np.ndarray:
    """The heading's turn per metre along the path: what the steering has to do. Crabbing, the path may bend tighter than the
    thing turns. The heading keys are only near the driven headings (``drive_fit.HEADING_TOL``), so there the turn is read
    over a longer stretch: else the small misfit between path and keys looks like hard steering."""
    k = p.heading_keys
    if k is None or len(k) < 2 or np.ptp(k[:, 1]) < 1e-9:
        return cv.kappa
    h, ss, w = cv.dir + _heading_off(p, cv, cv.ss), cv.ss, 0.5 * _long(model)
    k = _change_signed(h, ss, 2.0 * w)
    a, b = np.interp(np.maximum(ss - w, 0.0), ss, h), np.interp(np.minimum(ss + w, ss[-1]), ss, h)
    swings = np.abs(h - 0.5 * (a + b)) > math.radians(12.0)       # more than a misfit: it really turns to and fro there
    return np.where(swings, _change_signed(h, ss), k) if swings.any() else k


def _long(model) -> float:
    return max(0.6 * model.limits(0.0).r_min, 0.5 * D._of(model, "length"), 0.5)


def _change_signed(h: np.ndarray, ss: np.ndarray, over: float = 0.2) -> np.ndarray:
    a, b = np.maximum(ss - over / 2, 0.0), np.minimum(ss + over / 2, ss[-1])
    return (np.interp(b, ss, h) - np.interp(a, ss, h)) / np.maximum(b - a, 1e-9)


def hardness(p: Piece, cv: Curve, model, speed: np.ndarray) -> tuple:
    """How hard a piece is driven at these speeds: (sideways, speeding up, braking, steering rate, turning). A piece that was driven
    keeps it, so after an edit it is still driven the way the person drove, not slower."""
    kap = np.abs(turn_of(p, cv, model))
    a = np.diff(speed ** 2) / (2.0 * np.maximum(np.diff(cv.ss), 1e-9)) if len(cv.ss) > 1 else np.zeros(1)
    return (float((speed * speed * kap).max()), float(max(a.max(), 0.0)), float(max(-a.min(), 0.0)),
            float((speed * _change(turn_of(p, cv, model), cv.ss, _over(model))).max()), float((speed * kap).max()))


def _limits_table(model, reverse: bool):
    lim = model.limits(0.0)
    top = max(lim.u_reverse if reverse else lim.u_max, 1e-3)
    us = np.linspace(0.0, top, 41)
    ls = [model.limits(-u if reverse else u) for u in us]
    return lim, top, us, ls


def _pull(p: Piece) -> tuple:
    q = tuple(p.pull) if p.pull is not None else ()
    return q + (0.0,) * (5 - len(q))


def _allowed(p: Piece) -> float:
    return D.TIGHT if p.pull is None else D.DRIVEN_TIGHT


def _yaw_top(lim: Limits) -> float:
    """How fast it can turn whatever its speed: a kind that turns on the spot. The others turn with their circle."""
    return lim.yaw_max if lim.can_spin and math.isfinite(lim.yaw_max) and lim.yaw_max > 0 else math.inf


def _yaw_most(p: Piece, lim: Limits) -> float:
    """The same on a piece that was driven: as fast as the person had it turn – not what a path that is rough where it creeps adds."""
    return max(_yaw_top(lim), min(_pull(p)[4], 1.5 * _yaw_top(lim)))


def speeds(p: Piece, cv: Curve, model, want: np.ndarray, v0: float, v1: float, grip=None, slope=None) -> tuple:
    """(the speed at every point of the curve, the same without speeding up and braking): what is asked, lowered for bends,
    for steering that takes time, for the turning circle at speed, then no faster than it can speed up and brake. ``v0``,
    ``v1`` = at the ends."""
    lim, top, us, ls = _limits_table(model, p.reverse)
    pull = tuple(1.05 * q + 1e-6 for q in _pull(p))
    kap = np.abs(turn_of(p, cv, model))
    floor = min(0.3, 0.1 * top)
    cap = np.full(len(kap), top)
    side = max(lim.a_lat, pull[0])
    if math.isfinite(side):
        cap = np.minimum(cap, np.sqrt(side * (1.0 if grip is None else np.maximum(grip, 0.05)) / np.maximum(kap, 1e-9)))
    if lim.steer_rate > 0:
        cap = np.minimum(cap, max(lim.steer_rate, pull[3]) / np.maximum(_change(turn_of(p, cv, model), cv.ss, _over(model)), 1e-9))
    rm = np.array([q.r_min for q in ls])
    if (np.abs(rm - rm[0]) > 1e-9).any():                       # turns wider at speed: the fastest that still makes the bend
        rad = 1.0 / np.maximum(kap, 1e-9)
        ok = rm[None, :] <= rad[:, None] * _allowed(p)
        first_bad = np.where(ok.all(1), len(us) - 1, np.argmin(ok, 1) - 1)
        cap = np.minimum(cap, us[np.maximum(first_bad, 0)])
    flat = np.minimum(np.minimum(want, top), np.maximum(cap, floor))
    own = getattr(model, "bend_speed", None)                      # a crawler: its outer track is the one at top speed
    if own is not None:
        flat = np.minimum(flat, own(kap))
    own = getattr(model, "way_speed", None)                       # task 0889c: every line steers – no wheel pair turns faster than it can
    if own is not None:
        flat = np.minimum(flat, np.maximum(own(p, cv, cv.dir + _heading_off(p, cv, cv.ss)), min(0.03, floor)))
    yaw = 1.05 * _yaw_most(p, lim) if p.pull is not None else _yaw_top(lim)
    if math.isfinite(yaw) and model.follows != "piloted":
        flat = np.minimum(flat, yaw / np.maximum(kap, 1e-9))
    return _eased(flat, np.diff(cv.ss), model, p, v0, v1, slope), flat


def _eased(v, ds, model, p: Piece, v0, v1, slope=None) -> np.ndarray:
    """The speeds lowered so that it speeds up and brakes no harder than it can (or than the person drove it)."""
    _lim, top, us, ls = _limits_table(model, p.reverse)
    pull = _pull(p)
    share = D._of(model, "brake_share")
    share = share if share is not None else (0.5 if model.follows == "piloted" else 1.0)
    acc = [max(q.acc, 1.05 * pull[1]) for q in ls]
    dec = [max(q.dec * share, 1.05 * pull[2]) for q in ls]
    g = np.zeros(len(v)) if slope is None else GRAVITY * np.asarray(slope, float) / np.sqrt(1.0 + np.asarray(slope, float) ** 2)
    k = (len(us) - 1) / top
    w, ds, g = v.tolist(), ds.tolist(), g.tolist()
    least_a, least_d = 0.1 * max(acc), 0.1 * max(dec)
    w[0] = min(w[0], v0)
    for i in range(1, len(w)):
        q = w[i - 1]
        a = max(acc[min(int(q * k), 40)] - g[i], least_a)
        lim_v = math.sqrt(q * q + 2.0 * a * ds[i - 1])
        if lim_v < w[i]:
            w[i] = lim_v
    w[-1] = min(w[-1], v1)
    for i in range(len(w) - 2, -1, -1):
        q = w[i + 1]
        a = max(dec[min(int(q * k), 40)] + g[i], least_d)
        lim_v = math.sqrt(q * q + 2.0 * a * ds[i])
        if lim_v < w[i]:
            w[i] = lim_v
    if w[0] < v0 < math.inf:                                      # it comes in faster than that: it brakes, it does not jump
        w[0] = v0
        for i in range(1, len(w)):
            q = w[i - 1]
            lim_v = math.sqrt(max(q * q - 2.0 * max(dec[min(int(q * k), 40)] + g[i - 1], least_d) * ds[i - 1], 0.0))
            if lim_v <= w[i]:
                break
            w[i] = lim_v
    return np.array(w)


def _exact(p: Piece, ctx: Ctx):
    model, s = ctx.model, ctx.state
    cv = D.curve_of(p, model)
    lim = model.limits(0.0)
    parts = []
    if p.speed_keys is not None:
        cv.insert(cv.at_to_s(p.speed_keys[:, 0]))
    if len(cv.ss) < 9:                                            # a few centimetres: it still speeds up and brakes
        cv.insert(np.linspace(0.0, cv.length, 9))
    back = math.pi if p.reverse else 0.0
    want = _wanted(p, cv, ctx.cruise)
    grip = slope = None
    if ctx.surface is not None:
        ctx.surface.prepare(cv.xy, D._of(model, "length"))
        slope = np.gradient(np.asarray(ctx.surface.height(cv.xy[:, 0], cv.xy[:, 1]), float), cv.ss)
        grip = np.asarray(ctx.surface.grip(cv.xy[:, 0], cv.xy[:, 1]), float)
        if not (np.isfinite(slope).all() and np.isfinite(grip).all()):
            raise ValueError(ctx.tag + "there is no ground under a part of this path.")
    yield
    ho = _heading_off(p, cv, cv.ss)
    # from where it really stands: turned the wrong way and able to turn on the spot -> it does that first
    turn = float(D.wrap(float(cv.dir[0]) + back + ho[0] - s.heading))
    if abs(turn) > math.radians(2.0) and lim.can_spin:
        top = lim.yaw_max if math.isfinite(lim.yaw_max) and lim.yaw_max > 0 else math.radians(30.0)
        ctx.notes.append(ctx.tag + f"it turns {abs(math.degrees(turn)):.0f}° on the spot first.")
        parts.append((yield from _spin(Piece(kind="spin", heading_keys=np.array([(0.0, 0.0), (abs(turn) / top, turn)]),
                                            seconds=abs(turn) / top), ctx)))
        s = ctx.state = parts[-1].state
        turn = 0.0
    # as fast as it really comes in, when it comes in that way
    v0, v1 = math.hypot(s.u, s.v), ctx.v_out
    if ctx.index == 0 and not ctx.moving:
        v0 = min(v0, float(want[0]), lim.u_reverse if p.reverse else lim.u_max)
        v0 = min(v0, float(speeds(p, cv, model, want, v0, v1, grip, slope)[1][0]))      # no faster than its first bend allows
    if v0 > 0.0 and math.cos(s.heading + math.atan2(s.v, s.u) - float(cv.dir[0])) < 0.5:
        v0 = 0.0
    v, flat = speeds(p, cv, model, want, v0, v1, grip, slope)
    ask = np.minimum(want, lim.u_reverse if p.reverse else lim.u_max)
    slow = flat < ask - 0.02 * lim.u_max
    if slow.mean() > 0.02:
        i = int(np.argmin(np.where(slow, flat, np.inf)))
        ctx.notes.append(ctx.tag + f"bends slow it down on {100 * slow.mean():.0f} % of the way, to "
                         f"{D.speed_text(flat[i], model.speed_unit)} at {D.length_text(cv.ss[i])}.")
    path = np.column_stack([cv.xy, cv.dir, turn_of(p, cv, model), cv.ss, np.zeros(len(cv.ss)), v, ho])
    gap = math.hypot(s.x - cv.xy[0, 0], s.y - cv.xy[0, 1])
    tight = _tight_on(p, cv, lim, model)
    beside = gap > D.SAME_PLACE or abs(turn) > D.SAME_TURN
    if beside and gap <= D.tolerance(model) and abs(turn) <= math.radians(2.0):
        _faded_in(path, cv, s, turn, lim)                         # hardly beside it: no steering, it is on it a little later
        beside = False
    if tight or beside:
        path[:, 6] = flat
        path = _real_line(path, cv, p, model, lim, s, turn, tight, flat, beside)
        path[:, 2] = np.unwrap(path[:, 2])                        # its own course: a whole turn against the path's is none
        far = np.abs(path[:, 5]).max()
        if tight:
            worst = min(tight, key=lambda q: q[2])
            ctx.notes.append(ctx.tag + f"the path bends tighter (radius {D.length_text(worst[2])}) than the {model.name} can turn "
                             f"({D.length_text(lim.r_min)}) at {D.length_text(worst[0])}: it runs up to {D.length_text(far)} wide there.")
        elif far > D.tolerance(model):
            ctx.notes.append(ctx.tag + f"it starts {D.length_text(gap)} beside its path and steers onto it." if gap > D.tolerance(model)
                             else ctx.tag + f"it starts {abs(math.degrees(turn)):.0f}° off its path and steers onto it.")
        end = math.hypot(*(path[-1, :2] - cv.xy[-1]))
        if end > max(2.0 * D.tolerance(model), 0.2):
            ctx.notes.append(ctx.tag + f"it ends {D.length_text(end)} beside the last point.")
        yaw = max(_yaw_top(lim), 1.05 * _pull(p)[4])
        if math.isfinite(yaw):
            path[:, 6] = np.minimum(path[:, 6], yaw / np.maximum(np.abs(path[:, 3]), 1e-9))
        ds = np.hypot(np.diff(path[:, 0]), np.diff(path[:, 1]))
        path[:, 6] = _eased(path[:, 6], ds, model, p, v0, v1, None if slope is None else np.interp(path[:, 4], cv.ss, slope))
    yield
    parts.append(_exact_rows(path, back, lim, model, slope, cv, p))
    return parts


def _faded_in(path, cv: Curve, s0: State, turn: float, lim: Limits) -> None:
    """A start a few centimetres or a degree beside the path, faded out over so much way that it is hardly any steering."""
    dx, dy = s0.x - cv.xy[0, 0], s0.y - cv.xy[0, 1]
    e, slant = math.hypot(dx, dy), math.tan(-turn)
    r = max(lim.r_min, 0.5)
    L = max(1.0, 0.5 * r, math.sqrt(60.0 * e * r), 40.0 * abs(slant) * r)
    f = np.minimum(path[:, 4] / L, 1.0)
    on = f < 1.0
    h0, h1 = (1.0 + 2.0 * f) * (1.0 - f) ** 2, f * (1.0 - f) ** 2 * L
    nx, ny = -np.sin(path[:, 2]), np.cos(path[:, 2])
    lat = dx * nx[0] + dy * ny[0]                                 # beside it, to the left
    path[:, 0] += dx * h0 + nx * slant * h1
    path[:, 1] += dy * h0 + ny * slant * h1
    path[:, 5] = lat * h0 + slant * h1
    path[:, 2] += np.where(on, np.arctan(lat * (6.0 * f * f - 6.0 * f) / L + slant * (3.0 * f * f - 4.0 * f + 1.0)), 0.0)
    path[:, 3] += np.where(on, lat * (12.0 * f - 6.0) / (L * L) + slant * (6.0 * f - 4.0) / L, 0.0)


def _tight_on(p: Piece, cv: Curve, lim: Limits, model) -> list:
    if lim.r_min <= 0.0:
        return []
    return [q for q in D._tight(cv.ss, turn_of(p, cv, model), lim.r_min / _allowed(p)) if q[1] - q[0] > 0.02 or q[2] < 0.8 * lim.r_min]


def _exact_rows(path, back, lim, model, slope, cv, p) -> Rows:
    x, y, course, kap, s, off, v, ho = path.T
    ds = np.hypot(np.diff(x), np.diff(y))
    keep = np.r_[True, ds > 1e-9]
    if not keep.all():
        x, y, course, kap, s, off, v, ho = path[keep].T
        ds = np.hypot(np.diff(x), np.diff(y))
    if slope is not None:                                         # the speed is along the ground, the track on the plane
        v = v / np.sqrt(1.0 + np.interp(s, cv.ss, slope) ** 2)
    if len(v) > 2:                                                # it never stands on the way, nor spins round there
        v[1:-1] = np.maximum(v[1:-1], np.minimum(1e-3, _yaw_most(p, lim) / np.maximum(np.abs(kap[1:-1]), 1e-9)))
    dt = 2.0 * ds / np.maximum(v[1:] + v[:-1], 1e-6)
    if math.isfinite(_yaw_top(lim)):                              # into a bend of a few millimetres it takes the time to turn
        dt = np.maximum(dt, np.abs(np.diff(course + ho)) / _yaw_most(p, lim))
    t = np.r_[0.0, np.cumsum(dt)]
    a = np.zeros((len(t), len(ROW)))
    a[:, 0], a[:, 1], a[:, 2], a[:, 3] = t, x, y, course + back + ho
    a[:, R["u"]] = v * np.cos(back + ho)
    a[:, R["v"]] = -v * np.sin(back + ho)
    a[:, R["r"]] = v * kap
    acc = np.gradient(v * v, np.r_[0.0, np.cumsum(ds)]) / 2.0 if len(v) > 1 else np.zeros(1)
    a[:, R["go"]] = np.clip(np.where(acc >= 0, acc / max(lim.acc, 1e-6), acc / max(lim.dec, 1e-6)), -1.0, 1.0)
    if "steer" in model.axes:
        a[:, R["steer"]] = np.clip(kap * lim.r_min, -1.0, 1.0) if lim.r_min > 0 else \
            np.clip(v * kap / lim.yaw_max, -1.0, 1.0) if math.isfinite(lim.yaw_max) and lim.yaw_max > 0 else 0.0
    if "side" in model.axes:
        most = getattr(model, "crab_max", 0.0) or math.pi / 2
        a[:, R["side"]] = np.clip(-ho / most, -1.0, 1.0)
    own = getattr(model, "controls_at", None)                     # as its own ``step`` would have to be driven to go like this
    if own is not None:
        for name, val in own(a[:, R["u"]], a[:, R["v"]], a[:, R["r"]], kap).items():
            a[:, R[name]] = np.clip(val, -1.0, 1.0)
    a[:, R["ap_go"]:R["ap_spin"] + 1] = a[:, R["go"]:R["spin"] + 1]
    a[:, R["s"]], a[:, R["off"]] = s, off
    e = a[-1]
    state = D.resume(model, State(*(float(q) for q in e[1:7]), t=float(e[0])), Controls(*(float(q) for q in e[7:11])))
    return Rows(a, state, ramps=True)


def _real_line(path, cv, p, model, lim, s0, turn, tight, v, beside):
    """The path with the stretches replaced where the thing cannot follow: it steers as hard as it can, runs wide and comes
    back onto the path; everywhere else it is on it."""
    out, i = [], 0
    ss = cv.ss
    before = 0.3 * lim.r_min
    if beside:
        start = (s0.x, s0.y, float(cv.dir[0]) - turn, 0.0)
        rows, i = _run_wide(cv, p, lim, model, v, 0, start, tight)
        out.append(rows)
    while i < len(ss):
        nxt = next((q for q in tight if q[1] >= ss[i]), None)
        j = len(ss) if nxt is None else max(int(np.searchsorted(ss, nxt[0] - before)), i)
        if j > i:
            out.append(path[i:j + 1] if j < len(ss) else path[i:])
        if j >= len(ss):
            break
        rows, i = _run_wide(cv, p, lim, model, v, j, (path[j, 0], path[j, 1], path[j, 2], path[j, 3]), tight)
        out.append(rows)
    return np.vstack(out)


def _run_wide(cv: Curve, p: Piece, lim: Limits, model, v, i0: int, start, tight):
    """Steers along the path from the dense point ``i0`` with the turning circle and steering rate the thing has, worked out
    per 2 cm of way (not of time). Back on the path: the rest is faded out. Returns (rows, the dense point it is on the path
    again)."""
    ss, dirs, kaps = cv.ss.tolist(), cv.dir.tolist(), cv.kappa.tolist()
    xs, ys, vs = cv.xy[:, 0].tolist(), cv.xy[:, 1].tolist(), v.tolist()
    ho = _heading_off(p, cv, cv.ss)
    dho = _change_signed(ho, cv.ss, _long(model)).tolist() if p.heading_keys is not None else [0.0] * len(ss)
    ho = ho.tolist()
    kmax = 1.0 / max(lim.r_min, 0.3)
    ell = max(0.4 * lim.r_min, 0.6)                              # how hard it steers back
    # off the path it goes slowly enough to turn the wheels over in a third of its turning circle
    slow = 0.33 * lim.r_min * lim.r_min * lim.steer_rate if lim.steer_rate > 0 and lim.r_min > 0 else math.inf
    if math.isfinite(lim.a_lat) and lim.r_min > 0:
        slow = min(slow, math.sqrt(lim.a_lat * lim.r_min))
    slow = max(slow, 0.3)
    look = 0.35 * lim.r_min
    ds = max(0.02, 0.001 * lim.r_min)                             # (a circle of 20 m and more: coarser steps, or it takes minutes)
    n = len(ss)
    x, y, c, k = start
    k = max(-kmax - dho[i0], min(kmax - dho[i0], k))
    i, rows = i0, []
    since, moved, hand = 0.0, 0.0, 0.0
    longest = 3.0 * cv.length + 25.0 * max(lim.r_min, 1.0)        # a tangle it cannot get through: it gives up
    while True:
        most = ss[i] + 10.0 * ds                                  # a fold in the path is not jumped over
        while i + 1 < n and ss[i + 1] <= most:                    # the next dense point whose tangent line it has passed
            q = i + 1                                             # (or it is well past this one and the path turns away there)
            past = (x - xs[i]) * math.cos(dirs[i]) + (y - ys[i]) * math.sin(dirs[i])
            if past < ss[q] - ss[i] + ell and (x - xs[q]) * math.cos(dirs[q]) + (y - ys[q]) * math.sin(dirs[q]) < 0.0:
                break
            i = q
        cd, sd = math.cos(dirs[i]), math.sin(dirs[i])
        e = -sd * (x - xs[i]) + cd * (y - ys[i])
        he = D.wrap(c - dirs[i])
        f, at, vi, hoi = 0.0, ss[i], vs[i], ho[i]
        if i + 1 < n:                                             # between two dense points
            gapi = ss[i + 1] - ss[i]
            f = min(max((cd * (x - xs[i]) + sd * (y - ys[i])) / max(gapi, 1e-9), 0.0), 1.0)
            at += f * gapi
            vi = math.sqrt(vs[i] ** 2 + f * (vs[i + 1] ** 2 - vs[i] ** 2))
            hoi += f * (ho[i + 1] - ho[i])
        speed = vi
        if abs(e) > 0.02 or abs(he) > 0.05:
            if abs(e) > 0.3 or abs(he) > 0.3:                     # still on its way to the path: not at the crawl it starts with there
                q = i
                while q + 1 < n and ss[q] < at + 1.0:
                    q += 1
                speed = max(vi, vs[q], 0.3)
            speed = min(speed, slow)
        rows.append((x, y, c, k + dho[i], at, e, speed, hoi))
        if i >= n - 1 or moved > longest:
            return np.array(rows), n
        clear = not any(q[0] - 0.3 * lim.r_min <= ss[i] <= q[1] for q in tight)
        since = since + ds if clear and abs(e) < 0.004 and abs(he) < 0.004 else 0.0
        if since > 0.1:
            break
        j = i
        while j + 1 < n and ss[j] < ss[i] + look:
            j += 1
        aim = -math.atan(e / (1.6 * ell))
        to = D.wrap(aim - he)
        if abs(to) > 2.4 and hand * to < 0.0:                     # nearly round: it goes on turning the way it turns
            to += math.copysign(2.0 * math.pi, hand)
        hand = to
        want = max(-kmax, min(kmax, kaps[j] if abs(kaps[j]) > abs(kaps[i]) else kaps[i])) + 2.0 * to / ell
        want = max(-kmax - dho[i], min(kmax - dho[i], want))
        if lim.steer_rate > 0:
            most = lim.steer_rate / max(speed, 0.3) * ds
            k += max(-most, min(most, want - k))
        else:
            k = want
        c += k * ds
        x += math.cos(c) * ds
        y += math.sin(c) * ds
        moved += ds
    # on the path within 4 mm: the rest is faded out over the next metre or two
    a = np.array(rows)
    e, he, k0 = a[-1, 5], D.wrap(a[-1, 2] - dirs[i]), k
    over = max(1.0, 0.3 * lim.r_min)
    j = min(int(np.searchsorted(cv.ss, ss[i] + over)), n - 1)
    if j > i + 1:
        m = np.arange(i + 1, j)
        f = (cv.ss[m] - ss[i]) / max(ss[j] - ss[i], 1e-9)
        L = max(ss[j] - ss[i], 1e-9)
        h0 = (1 + 2 * f) * (1 - f) ** 2
        h1 = f * (1 - f) ** 2
        lat = e * h0 + math.tan(he) * L * h1
        g = 1.0 - f * f * (3 - 2 * f)
        nx, ny = -np.sin(cv.dir[m]), np.cos(cv.dir[m])
        b = np.column_stack([cv.xy[m, 0] + nx * lat, cv.xy[m, 1] + ny * lat, cv.dir[m] + he * g,
                             cv.kappa[m] + (k0 - kaps[i]) * g + np.array(dho)[m], cv.ss[m], lat, v[m], np.array(ho)[m]])
        a = np.vstack([a, b])
    return a, j


# =====================================================================================================================
# piloted kinds: steered along the path by their own pilot
# =====================================================================================================================

class _Log:
    """Rows of a model that is stepped."""

    def __init__(self, ctx: Ctx, s: State):
        self.ctx, self.t0, self.rows = ctx, s.t, []

    def add(self, s: State, c: Controls, along: float = 0.0, off: float = 0.0) -> None:
        sf = self.ctx.surface
        f = sf.flow(s.x, s.y, s.t) if sf is not None else (0.0, 0.0)
        self.rows.append((s.t - self.t0, s.x, s.y, s.heading, s.u, s.v, s.r, *c.axes(), *D._applied(s, c),
                          float(f[0]), float(f[1]), along, off))

    def done(self, s: State, c: Controls, along: float = 0.0, off: float = 0.0) -> Rows:
        self.add(s, c, along, off)
        return Rows(np.array(self.rows), s)


def _stand_piloted(seconds: float, hold: bool, ctx: Ctx):
    s = ctx.state
    log, c = _Log(ctx, s), Controls()
    n = max(1, int(math.ceil(seconds / PILOT_DT - 1e-9)))
    stop = hold and not s.own.get("hold")
    if not hold and s.own.get("hold"):
        s = D.resume(ctx.model, s)                                # lets go of the place
    for i in range(n):
        log.add(s, c)
        s = D._step(ctx.model, s, Controls(stop=stop and i == 0), seconds / n, ctx.surface)
        if i % 256 == 255:
            ctx.share = i / n
            yield
    ctx.state = s
    return log.done(s, c)


def _spin_piloted(ks, kh, hold: bool, ctx: Ctx):
    """Turns to the angles wanted at their moments; with ``hold`` it pushes itself back to its place meanwhile."""
    model = ctx.model
    s = D.resume(model, ctx.state)
    x0, y0, h0 = s.x, s.y, s.heading
    log, c = _Log(ctx, s), Controls()
    lim = model.limits(0.0)
    top = lim.yaw_max if math.isfinite(lim.yaw_max) and lim.yaw_max > 0 else math.radians(10.0)
    n = max(1, int(math.ceil(ks[-1] / PILOT_DT - 1e-9)))
    dt = ks[-1] / n
    lead = 1.5                                                    # s: how far it looks ahead on the turn
    own = getattr(model, "turn", None)
    for i in range(n):
        t = i * dt
        want = float(np.interp(t + lead, ks, kh))
        rate = (float(np.interp(t + lead, ks, kh)) - float(np.interp(t, ks, kh))) / lead
        err = h0 + want - rate * lead - s.heading
        if own is not None:
            c = own(s, h0 + float(np.interp(t, ks, kh)), rate, (x0, y0) if hold else None)
        else:
            c = Controls(spin=max(-1.0, min(1.0, (rate + 0.4 * err) / top)))
            if hold:
                ch, sh = math.cos(s.heading), math.sin(s.heading)
                bx, by = ch * (x0 - s.x) + sh * (y0 - s.y), -sh * (x0 - s.x) + ch * (y0 - s.y)
                if lim.v_side > 0:
                    c.side = max(-1.0, min(1.0, (0.1 * by - 0.5 * s.v) / lim.v_side))
                c.go = max(-0.3, min(0.3, (0.1 * bx - 0.5 * s.u) / max(lim.u_max, 0.1)))
        log.add(s, c, 0.0, math.hypot(s.x - x0, s.y - y0))
        s = D._step(model, s, c, dt, ctx.surface)
        if i % 256 == 255:
            ctx.share = i / n
            yield
    ctx.state = s
    return log.done(s, Controls())


def _across(cv: Curve, ctx: Ctx, top: float) -> None:
    """A current across the path as strong as the thing's top speed is refused, above half of it is said."""
    sf = ctx.surface
    worst = 0.0
    for i in range(0, len(cv.ss), max(1, len(cv.ss) // 200)):
        fx, fy = sf.flow(float(cv.xy[i, 0]), float(cv.xy[i, 1]), 0.0)
        if not math.isfinite(fx + fy):
            raise ValueError(ctx.tag + "the current is not known on a part of this path.")
        worst = max(worst, abs(-fx * math.sin(cv.dir[i]) + fy * math.cos(cv.dir[i])))
    unit = ctx.model.speed_unit
    if worst >= 0.95 * top:
        raise ValueError(f"The current across the path ({D.speed_text(worst, unit)}) is as strong as the {ctx.model.name}'s top "
                         f"speed ({D.speed_text(top, unit)}): it cannot keep to this path.")
    if worst >= 0.5 * top:
        ctx.notes.append(ctx.tag + f"the current across the path is {D.speed_text(worst, unit)}: it goes at more than 30° to it.")


def _piloted(p: Piece, ctx: Ctx):
    model = ctx.model
    cv = D.curve_of(p, model)
    lim = model.limits(0.0)
    top = lim.u_reverse if p.reverse else lim.u_max
    if ctx.surface is not None:
        ctx.surface.prepare(cv.xy, D._of(model, "length"))
        _across(cv, ctx, top)
    want = _wanted(p, cv, min(ctx.cruise, top))
    # its own pilot brakes for the end (``to_end``); the planner slows it for bends
    v, flat = speeds(p, cv, model, want, math.inf, math.inf if ctx.more else 0.0)
    # picking up speed is its own affair: it is asked for the speed wanted a little further on
    v = np.maximum(v, np.interp(np.minimum(cv.ss + 0.1 * D._of(model, "length"), cv.length), cv.ss, v))
    v = np.maximum(v, 0.02 * lim.u_max)
    slow = flat < np.minimum(want, top) - 0.02 * lim.u_max
    if slow.mean() > 0.02:
        ctx.notes.append(ctx.tag + f"bends slow it down on {100 * slow.mean():.0f} % of the way, to "
                         f"{D.speed_text(flat[slow].min(), model.speed_unit)}.")
    s = D.resume(model, ctx.state)
    preview = getattr(model, "preview", None)
    look = model.lookahead() if hasattr(model, "lookahead") else D.Model.lookahead(model)
    length = D._of(model, "length")
    near_end = max(0.02 * length, 0.05)
    adrift = not lim.can_hold
    still = max(D._of(model, "still"), 0.02)
    expect = float(np.sum(2.0 * np.diff(cv.ss) / np.maximum(v[1:] + v[:-1], 0.02)))
    limit = s.t + (ctx.max_seconds or 5.0 * expect + 600.0)
    log = _Log(ctx, s)
    along, slowed, i, best, best_t = 0.0, False, 0, 0.0, s.t
    went, tries, gave_up, turned_off = -math.inf, 0, False, 0.0
    ho = _heading_off(p, cv, cv.ss) if p.heading_keys is not None else None
    ss = cv.ss
    while True:
        along, off = cv.locate((s.x, s.y), along, max(3.0 * look, 10.0))
        k = min(int(np.searchsorted(ss, along)), len(ss) - 1)
        end = along >= cv.length - near_end
        flow = ctx.surface.flow(s.x, s.y, s.t) if ctx.surface is not None else (0.0, 0.0)
        wind = ctx.surface.wind(s.x, s.y, s.t) if ctx.surface is not None else (0.0, 0.0)
        if along + look > cv.length and ctx.more:                 # looks on, straight out of the end
            q = cv.xy[-1] + (along + look - cv.length) * np.array([math.cos(cv.dir[-1]), math.sin(cv.dir[-1])])
        else:
            q = cv.point(min(along + look, cv.length))
        n = cv.point(along)
        tgt = Target(along, (float(n[0]), float(n[1])), (float(q[0]), float(q[1])), float(cv.dir[k]),
                     float(np.interp(along, ss, v)), float(ho[k]) if ho is not None else 0.0, flow, end,
                     math.inf if ctx.more else cv.length - along, p.reverse, wind,
                     float(np.interp(along + preview(s), ss, cv.kappa, right=0.0)) if preview else 0.0)
        if end and ctx.more:
            break
        c = model.pilot(s, tgt)
        if tgt.heading_off:
            turned_off = max(turned_off, abs(D.wrap(s.heading - tgt.path_heading - tgt.heading_off - (math.pi if p.reverse else 0.0))))
        log.add(s, c, along, off)
        slowed = slowed or c.stop or end
        if along > best + 0.01 * length:
            best, best_t = along, s.t
        if end and c.stop and adrift and (any(flow) or any(wind)):
            break                                                 # there, and nothing holds her: what carries her off comes after
        if slowed and (s.own.get("hold") or (math.hypot(s.u, s.v) <= still and abs(s.r) < math.radians(0.2))):
            # she lies still; a current can have taken her way off early: she goes on from there, as long as that brings her nearer
            if cv.length - along <= max(0.05 * length, near_end) or tries >= 8 or along < went + 0.01 * length:
                break
            went, tries, slowed = along, tries + 1, False
            s = D.resume(model, s)
        if s.t >= limit or s.t - best_t > max(300.0, 0.5 * expect):
            ctx.notes.append(ctx.tag + f"it does not get to the end: it stops {D.length_text(cv.length - along)} before it. "
                             "Move the points apart or ask for less speed.")
            gave_up = True
            break
        s = D._step(model, s, c, PILOT_DT, ctx.surface)
        i += 1
        if i % 64 == 0:
            ctx.share = along / max(cv.length, 1e-9)
            yield
    if not gave_up and cv.length - along > max(0.25 * length, 2.0 * D.tolerance(model)) and not ctx.more:
        ctx.notes.append(ctx.tag + f"it stops {D.length_text(cv.length - along)} before the end.")
    if turned_off > math.radians(10.0):
        ctx.notes.append(ctx.tag + f"it cannot keep to the angle asked everywhere: it turns up to {math.degrees(turned_off):.0f}° away from it.")
    rows = log.done(s, Controls(), along, off)
    far = np.abs(rows.a[:, R["off"]])
    if far.max() > D.tolerance(model):                             # (less nobody sees on a thing of this size)
        ctx.notes.append(ctx.tag + f"it keeps within {D.length_text(far.max())} of the path (on average {D.length_text(far.mean())}).")
    ctx.state = s
    return [rows]


# =====================================================================================================================
# followers
# =====================================================================================================================

def towed(leader: Track, hitch=(0.0, 0.0), length: float = 5.0, heading: float | None = None) -> Track:
    """What a thing on a drawbar or a towing line does behind ``leader`` (18.10): a trailer, a barge. ``hitch`` = where it is
    hitched, ahead and left of the leader's reference point (a truck: behind it, so negative); ``length`` = from there to the
    trailer's axle (the barge's pivot), which only ever moves along its own heading. The track is that point's. ``heading`` =
    how it stands at first (None: in line). Reversing pushes it: it folds unless it is steered against."""
    if D.number(length, "The length from the hitch to the axle is a number above 0.") <= 0:
        raise ValueError("The length from the hitch to the axle is a number above 0.")
    words = "Where it is hitched is two numbers: ahead and to the left."
    if not isinstance(hitch, (tuple, list, np.ndarray)) or len(hitch) != 2:
        raise ValueError(words)
    hitch = [D.number(v, words) for v in hitch]
    if heading is not None:
        heading = D.number(heading, "The way it stands at first is an angle.")
    n = len(leader)
    if n == 0:
        return replace(leader)
    ch, sh = np.cos(leader.heading), np.sin(leader.heading)
    hx = leader.x + ch * hitch[0] - sh * hitch[1]
    hy = leader.y + sh * hitch[0] + ch * hitch[1]
    a = float(leader.heading[0]) if heading is None else D.nearest_turn(heading, float(leader.heading[0]))
    out = [a]
    X, Y = hx.tolist(), hy.tolist()
    for i in range(1, n):
        dx, dy = X[i] - X[i - 1], Y[i] - Y[i - 1]
        d = math.hypot(dx, dy)
        if d > 1e-9:
            # a hitch moving straight: tan of half the angle between its way and the trailer shrinks by exp(-d / length)
            way = math.atan2(dy, dx)
            half = 0.5 * D.wrap(a - way)
            f = 2.0 * math.atan2(math.sin(half) * math.exp(-d / length), math.cos(half))
            a += D.wrap(way + f - a)
        out.append(a)
    h = np.array(out)
    x, y = hx - length * np.cos(h), hy - length * np.sin(h)
    dt = 1.0 / leader.fps
    vx, vy = (np.gradient(x, dt), np.gradient(y, dt)) if n > 1 else (np.zeros(1), np.zeros(1))
    z = np.zeros(n)
    return replace(leader, x=x, y=y, heading=h, u=vx * np.cos(h) + vy * np.sin(h) - 0.0, v=z.copy(),
                   r=np.gradient(h, dt) if n > 1 else z.copy(), go=z, steer=z, side=z, spin=z, ap_go=z, ap_steer=z,
                   ap_side=z, ap_spin=z, off=z.copy(), notes=[])
