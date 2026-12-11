"""The smallest stand-in of study 0598's drive core (``tasks/0598/DRIVE-API.md`` v1, 10 Dec 2026) that the vessel
model of ``drive_vessel.py`` needs – written strictly by the note's names and shapes so the model can be handed over
unchanged. Not the real core: no fit, no redrive, no editable-form keys in path points. No Blender.

What is here (the note's section in brackets):
* ``Controls``, ``ControlsMap.tick(held, pad, dt)`` and ``play`` (5): the behaviours pedal / lever / return / hold,
  keys Up/Down, Left/Right, Q/E, A/D, Space, Shift.
* ``State``, ``Limits`` (6).
* ``record`` (10): a live drive played from a list of (t, "press" | "release", key) with irregular ticks; the model
  in sub-steps <= 20 ms; one sample row per 1/30 s of the model's clock (4).
* ``Target``, ``plan`` (8) for a "piloted" kind: speed planner from ``limits``, then ``pilot`` + ``step``.
* ``Surface.flow`` (9): the current. **Stand-in decision:** the core adds the flow to the place after every
  ``step`` (the model moves through the water and never reads the sea, as the note says); the pilot is told the flow
  in its ``Target`` (it needs it to keep its course over the ground).
* ``Curve`` (7): the path curve hidden behind one class, two kinds: "catmull" = the app's ``core/camera_path``
  (centripetal Catmull–Rom), "spline" = a C2 cubic spline through the points (chord-length parameter, NumPy).
"""
from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass, field, replace

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from fresing_render.core import camera_path  # noqa: E402

REC_HZ = 30
SUB_DT = 0.02                    # the core's largest sub-step (the note: at most 20 ms)
FLAG_REVERSE, FLAG_HOLD, FLAG_FINE, FLAG_CANNOT_HOLD = 1, 2, 4, 8
COLUMNS = ("t", "x", "y", "heading", "u", "v", "r", "go", "steer", "side", "spin", "flags")

KEYS = {"go": ("UP", "DOWN"), "steer": ("LEFT", "RIGHT"), "side": ("Q", "E"), "spin": ("A", "D")}


# ---------------------------------------------------------------------------------------------------------------
# 5 · controls
# ---------------------------------------------------------------------------------------------------------------

@dataclass
class Controls:
    go: float = 0.0
    steer: float = 0.0
    side: float = 0.0
    spin: float = 0.0
    stop: bool = False           # Space this tick (a press)
    fine: bool = False


class ControlsMap:
    """``axes`` = the model's: {axis: {"behaviour": "pedal" | "lever" | "return" | "hold", rates …}}. Pure apart from
    its own axis values (a lever stays where it was set)."""

    def __init__(self, axes: dict):
        self.axes = axes
        self.value = {a: 0.0 for a in axes}
        self.was = set()

    def tick(self, held: set, pad=None, dt: float = 1 / 60, pressed: list | None = None) -> Controls:
        """``pressed`` = keys pressed since the last tick (a tap shorter than a tick is still a notch – a stand-in
        addition to the note's ``tick(held_keys, pad_state, dt)``)."""
        presses = list(pressed) if pressed is not None else sorted(held - self.was)
        new = set(presses) | (held - self.was)
        self.was = set(held)
        fine = "SHIFT" in held
        k = 0.5 if fine else 1.0
        stop = "SPACE" in new
        for a, spec in self.axes.items():
            up, down = KEYS[a]
            want = (up in held) - (down in held)
            b = spec["behaviour"]
            v = self.value[a]
            if b == "lever":
                notch = spec.get("notch", 0.1)
                v = round(v + notch * (presses.count(up) - presses.count(down)), 6)
                if up in held and up not in new:
                    v += spec.get("held_rate", 0.4) * k * dt
                if down in held and down not in new:
                    v -= spec.get("held_rate", 0.4) * k * dt
                if stop:
                    v = 0.0
            elif b == "return":
                rate = spec.get("rate", 2.0) if want else spec.get("return_rate", 1.0)
                v += max(-rate * k * dt, min(rate * k * dt, want * k - v)) if want else \
                    max(-rate * dt, min(rate * dt, -v))
            elif b == "hold":
                v = want * k
            elif b == "pedal":
                rate = spec.get("rate", 3.0)
                v += max(-rate * dt, min(rate * dt, want - v))
            self.value[a] = max(-1.0, min(1.0, v))
        return Controls(self.value.get("go", 0.0), self.value.get("steer", 0.0), self.value.get("side", 0.0),
                        self.value.get("spin", 0.0), stop, fine)


# ---------------------------------------------------------------------------------------------------------------
# 6 · model protocol pieces
# ---------------------------------------------------------------------------------------------------------------

@dataclass
class State:
    x: float = 0.0
    y: float = 0.0
    heading: float = 0.0
    u: float = 0.0
    v: float = 0.0
    r: float = 0.0
    t: float = 0.0
    own: dict = field(default_factory=dict)


@dataclass
class Limits:
    r_min: float
    yaw_max: float
    steer_rate: float
    acc: float
    dec: float
    u_max: float
    u_reverse: float
    v_side: float
    can_spin: bool
    can_reverse: bool
    can_hold: bool


@dataclass
class Target:
    s: float                    # distance along the path of the nearest point (m)
    nearest: tuple              # (x, y)
    ahead: tuple                # the look-ahead point (x, y)
    path_heading: float         # the path's direction at the nearest point (rad)
    speed: float                # planned speed there (m/s, over the ground)
    heading_off: float = 0.0    # wanted heading off the path's direction (rad, + = nose to the left)
    flow: tuple = (0.0, 0.0)    # the current at the vessel (m/s) – what the pilot needs from Surface
    end: bool = False           # the piece's end is reached: stop (and hold when the kind can)
    to_end: float = 1e9         # metres left to the piece's end (a vessel starts its stop before it)


class Surface:
    def __init__(self, flow=(0.0, 0.0)):
        self._flow = flow

    def flow(self, x, y, t):
        f = self._flow
        return f(x, y, t) if callable(f) else (float(f[0]), float(f[1]))


def _with_flow(state: State, surface: Surface | None, dt: float) -> State:
    if surface is None:
        return state
    fx, fy = surface.flow(state.x, state.y, state.t)
    if fx == 0.0 and fy == 0.0:
        return state
    return replace(state, x=state.x + fx * dt, y=state.y + fy * dt)


def _row(s: State, c: Controls) -> list:
    flags = (FLAG_REVERSE if s.u < -0.05 else 0) | (FLAG_HOLD if s.own.get("hold") else 0) | \
        (FLAG_FINE if c.fine else 0) | (FLAG_CANNOT_HOLD if s.own.get("cannot_hold") else 0)
    return [s.t, s.x, s.y, s.heading, s.u, s.v, s.r, c.go, c.steer, c.side, c.spin, flags]


# ---------------------------------------------------------------------------------------------------------------
# 10 · the live drive (played from key events)
# ---------------------------------------------------------------------------------------------------------------

def record(model, events, seconds: float, start: State | None = None, surface: Surface | None = None,
           ticks=None, map_=None):
    """Play ``events`` [(t, "press" | "release", key)] like a person; the timer ticks at ``ticks`` (a list of tick
    lengths, repeated; irregular on purpose) – the model is stepped in sub-steps <= SUB_DT; a sample row (float64 here,
    float32 in the core) whenever the model's clock passes the next 1/30 s. Returns an n x 12 array (COLUMNS)."""
    cmap = map_ or ControlsMap(model.axes)
    s = start or model.start(0.0, 0.0, 0.0)
    ticks = ticks or [1 / 60]
    ev = sorted(events)
    held, pressed, i, k = set(), [], 0, 0
    rows, next_rec = [], 0.0
    c = Controls()
    while s.t < seconds - 1e-9:
        dt_tick = min(ticks[k % len(ticks)], 0.5, seconds - s.t)
        k += 1
        while i < len(ev) and ev[i][0] <= s.t + 1e-9:
            if ev[i][1] == "press":
                held.add(ev[i][2])
                pressed.append(ev[i][2])
            else:
                held.discard(ev[i][2])
            i += 1
        c = cmap.tick(held, None, dt_tick, pressed)
        pressed = []
        n = max(1, math.ceil(dt_tick / SUB_DT - 1e-9))
        for j in range(n):
            cc = c if j == 0 else replace(c, stop=False)
            while s.t >= next_rec - 1e-9:
                rows.append(_row(s, cc))
                next_rec += 1.0 / REC_HZ
            s0 = s
            s = model.step(s, cc, dt_tick / n)
            s = _with_flow(s, surface, s.t - s0.t)
    rows.append(_row(s, c))
    return np.array(rows)


# ---------------------------------------------------------------------------------------------------------------
# 7 · the curve – one class, two kinds
# ---------------------------------------------------------------------------------------------------------------

def _spline_coeffs(t, y, d0=None, d1=None):
    """C2 cubic spline through (t_i, y_i); clamped ends when d0 / d1 are given, else natural. Returns the second
    derivatives M_i at the knots (tridiagonal solve, NumPy only)."""
    n = len(t)
    h = np.diff(t)
    A = np.zeros((n, n))
    rhs = np.zeros(n)
    for i in range(1, n - 1):
        A[i, i - 1], A[i, i], A[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        rhs[i] = 6 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
    if d0 is None:
        A[0, 0] = 1.0
    else:
        A[0, 0], A[0, 1] = 2 * h[0], h[0]
        rhs[0] = 6 * ((y[1] - y[0]) / h[0] - d0)
    if d1 is None:
        A[-1, -1] = 1.0
    else:
        A[-1, -2], A[-1, -1] = h[-1], 2 * h[-1]
        rhs[-1] = 6 * (d1 - (y[-1] - y[-2]) / h[-1])
    return np.linalg.solve(A, rhs)


def _spline_eval(t, y, M, tq, der=0):
    i = np.clip(np.searchsorted(t, tq, side="right") - 1, 0, len(t) - 2)
    h = t[i + 1] - t[i]
    a, b = (t[i + 1] - tq) / h, (tq - t[i]) / h
    if der == 0:
        return a * y[i] + b * y[i + 1] + ((a ** 3 - a) * M[i] + (b ** 3 - b) * M[i + 1]) * h * h / 6
    if der == 1:
        return (y[i + 1] - y[i]) / h + (-(3 * a * a - 1) * M[i] + (3 * b * b - 1) * M[i + 1]) * h / 6
    return a * M[i] + b * M[i + 1]


MIN_GAP = 1e-3                  # m: path points closer than this are one point (round-2 fault 6)


def clean_points(points):
    """The path points as the core must take them (round-2 fault 6, FOR-0598 point 16): a point that is not a number is
    refused with a plain message, a point on top of the one before it is dropped, fewer than two different points is
    refused. Without this a doubled point made the spline singular and a NaN point made a NaN path."""
    pts = np.asarray(points, float)
    if pts.ndim != 2 or pts.shape[0] < 1 or pts.shape[1] < 2:
        raise ValueError("A path needs a list of points (x, y).")
    pts = pts[:, :2]
    bad = ~np.isfinite(pts).all(axis=1)
    if bad.any():
        raise ValueError(f"Path point {int(np.argmax(bad)) + 1} is not a number – move or delete it.")
    keep = [0]
    for i in range(1, len(pts)):
        if math.hypot(*(pts[i] - pts[keep[-1]])) > MIN_GAP:
            keep.append(i)
    if len(keep) < 2:
        raise ValueError("A path needs at least two different points.")
    return pts[keep]


class Curve:
    """points -> ``length``, ``point(s)``, ``heading(s)``, ``curvature(s)``, ``locate(xy)``; ``kind`` "catmull" | "spline".
    Everything is worked out on a dense polyline (``dense``, ``along``, ``kappa``), as the app's camera path does."""

    def __init__(self, points, kind: str = "spline", per_piece: int = 200):
        pts = clean_points(points)
        self.points, self.kind = pts, kind
        if kind == "catmull":
            p = camera_path.Path(np.column_stack([pts, np.zeros(len(pts))]), samples=per_piece)
            self.dense = p.dense[:, :2]
            self.at_point = p.at_point
            d1 = np.gradient(self.dense, axis=0)
            d2 = np.gradient(d1, axis=0)
        else:
            ch = np.r_[0.0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
            e0 = (pts[1] - pts[0]) / max(ch[1], 1e-9)
            e1 = (pts[-1] - pts[-2]) / max(ch[-1] - ch[-2], 1e-9)
            Mx = _spline_coeffs(ch, pts[:, 0], e0[0], e1[0])
            My = _spline_coeffs(ch, pts[:, 1], e0[1], e1[1])
            tq = np.concatenate([np.linspace(ch[i], ch[i + 1], per_piece + 1)[:-1] for i in range(len(pts) - 1)]
                                + [ch[-1:]])
            self.dense = np.column_stack([_spline_eval(ch, pts[:, 0], Mx, tq), _spline_eval(ch, pts[:, 1], My, tq)])
            d1 = np.column_stack([_spline_eval(ch, pts[:, 0], Mx, tq, 1), _spline_eval(ch, pts[:, 1], My, tq, 1)])
            d2 = np.column_stack([_spline_eval(ch, pts[:, 0], Mx, tq, 2), _spline_eval(ch, pts[:, 1], My, tq, 2)])
        seg = np.hypot(*np.diff(self.dense, axis=0).T)
        self.along = np.r_[0.0, np.cumsum(seg)]
        self.length = float(self.along[-1])
        if kind != "catmull":
            self.at_point = self.along[::per_piece].copy()
        sp = np.hypot(d1[:, 0], d1[:, 1])
        self.kappa = (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.maximum(sp ** 3, 1e-12)   # signed, + = left
        if kind == "catmull":
            # one-sided at the path points (np.gradient straddles the joint there): the left and right limits
            self.kappa_left = self.kappa.copy()
            for j in range(1, len(pts) - 1):
                i = j * per_piece
                self.kappa_left[i] = self.kappa[i - 1]
                self.kappa[i] = self.kappa[i + 1]
        self.head = np.unwrap(np.arctan2(d1[:, 1], d1[:, 0]))

    def _i(self, s):
        return np.clip(np.searchsorted(self.along, s, side="right") - 1, 0, len(self.dense) - 2)

    def point(self, s):
        s = np.clip(s, 0.0, self.length)
        i = self._i(s)
        f = (s - self.along[i]) / np.maximum(self.along[i + 1] - self.along[i], 1e-12)
        return self.dense[i] + (self.dense[i + 1] - self.dense[i]) * np.asarray(f)[..., None]

    def heading(self, s):
        return np.interp(s, self.along, self.head)

    def curvature(self, s):
        return np.interp(s, self.along, self.kappa)

    def locate(self, xy, near: float | None = None, window: float = 1e9):
        a, b = self.dense[:-1], self.dense[1:]
        lo, hi = 0, len(a)
        if near is not None:
            lo = int(np.searchsorted(self.along, near - window))
            hi = int(np.searchsorted(self.along, near + window)) + 1
        a, b = a[lo:hi], b[lo:hi]
        ab = b - a
        n2 = np.einsum("ij,ij->i", ab, ab)
        p = np.asarray(xy, float)
        t = np.clip(np.einsum("ij,ij->i", p - a, ab) / np.where(n2 > 0, n2, 1.0), 0.0, 1.0)
        d = np.hypot(*(a + ab * t[:, None] - p).T)
        i = int(np.argmin(d))
        return float(self.along[lo + i] + t[i] * (self.along[lo + i + 1] - self.along[lo + i])), float(d[i])


# ---------------------------------------------------------------------------------------------------------------
# 8 · plan for a piloted kind
# ---------------------------------------------------------------------------------------------------------------

@dataclass
class Track:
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
    s: np.ndarray
    off: np.ndarray
    flow_x: np.ndarray            # stand-in's extra columns: the current at the vessel (over-ground = water + flow)
    flow_y: np.ndarray
    notes: list
    planned: np.ndarray           # the planned speed along the path (dense)
    curve: Curve


def speed_plan(curve: Curve, model, cruise: float, stop_at_end: bool = True, brake_share: float = 0.5):
    """Planned speed (m/s) per dense point: the fastest speed at which ``limits(u).r_min`` is not more than the bend's
    radius, back-propagated with ``brake_share`` x ``dec`` (the vessel slows before the bend) and to 0 at the end."""
    kap = np.abs(curve.kappa)
    if hasattr(curve, "kappa_left"):
        kap = np.maximum(kap, np.abs(curve.kappa_left))
    kap = np.convolve(kap, np.ones(9) / 9, mode="same")
    us = np.linspace(0.05, cruise, 80)
    rmin = np.array([model.limits(u).r_min for u in us])
    R = 1.0 / np.maximum(kap, 1e-9)
    ok = rmin[None, :] <= R[:, None] + 1e-9
    u_bend = np.where(ok.any(1), us[np.where(ok, np.arange(len(us))[None, :], 0).max(1)], us[0])
    u_bend = np.where(ok.all(1), cruise, u_bend)
    seg = curve.along
    for i in range(len(seg) - 2, -1, -1):
        dec = brake_share * model.limits(u_bend[i + 1]).dec
        u_bend[i] = min(u_bend[i], math.sqrt(u_bend[i + 1] ** 2 + 2 * dec * (seg[i + 1] - seg[i])))
    if stop_at_end:
        u_end = np.zeros_like(u_bend)
        for i in range(len(seg) - 2, -1, -1):
            dec = brake_share * model.limits(u_end[i + 1]).dec
            u_end[i] = math.sqrt(u_end[i + 1] ** 2 + 2 * dec * (seg[i + 1] - seg[i]))
        u_bend = np.minimum(u_bend, u_end)
    return u_bend


def plan(points, model, fps: float = 30.0, cruise: float | None = None, surface: Surface | None = None,
         curve_kind: str = "spline", start_heading: float | None = None, heading_off=None, max_t: float = 1500.0,
         dt: float = 1 / 60, hold_after: float = 0.0, start_speed: float = 0.0):
    """A piloted kind along the path through ``points``: pilot + step in sub-steps ``dt`` (<= SUB_DT), the flow added
    by the core, one row per frame. ``heading_off(s) -> rad`` = the heading channel (None: along the path)."""
    curve = points if isinstance(points, Curve) else Curve(points, curve_kind)
    cruise = cruise if cruise is not None else model.limits(0.0).u_max * 0.85
    planned = speed_plan(curve, model, cruise)
    notes = []
    if surface is not None:                       # round-2 fault 5: a cross current the vessel cannot beat is refused
        u_max = model.limits(0.0).u_max
        worst = 0.0
        for i in range(0, len(curve.dense), 25):
            fx, fy = surface.flow(*curve.dense[i], 0.0)
            hd = curve.head[min(i, len(curve.head) - 1)]
            worst = max(worst, abs(-fx * math.sin(hd) + fy * math.cos(hd)))
        if worst >= 0.95 * u_max:
            raise ValueError(f"The current across the path ({worst / 0.514444:.1f} kn) is as strong as the vessel's "
                             f"top speed ({u_max / 0.514444:.1f} kn): it cannot keep to this path.")
        if worst >= 0.5 * u_max:
            notes.append(f"cross current {worst / 0.514444:.1f} kn: the vessel crabs more than 30°")
    h0 = curve.head[0] if start_heading is None else start_heading
    p0 = curve.dense[0]
    s = model.start(float(p0[0]), float(p0[1]), float(h0), start_speed)
    look = model.lookahead()
    rows, extra, next_rec = [], [], 0.0
    s_near, t_end = 0.0, None
    while s.t < max_t:
        s_near, off = curve.locate((s.x, s.y), near=s_near, window=max(3 * look, 50.0))
        flow = surface.flow(s.x, s.y, s.t) if surface else (0.0, 0.0)
        end = s_near >= curve.length - max(0.02 * model.length, 0.5)
        tgt = Target(s_near, tuple(curve.point(s_near)), tuple(curve.point(min(s_near + look, curve.length))),
                     float(curve.heading(s_near)), float(np.interp(s_near, curve.along, planned)),
                     float(heading_off(s_near)) if heading_off else 0.0, flow, end, curve.length - s_near)
        if end and t_end is None:
            t_end = s.t
        c = model.pilot(s, tgt)
        while s.t >= next_rec - 1e-9:
            rows.append(_row(s, c)[:11])
            side_ = math.cos(tgt.path_heading) * (s.y - tgt.nearest[1]) - math.sin(tgt.path_heading) * (s.x - tgt.nearest[0])
            extra.append((s_near, off if side_ >= 0 else -off,
                          flow[0], flow[1]))
            next_rec += 1.0 / fps
        s0 = s
        s = model.step(s, c, dt)
        s = _with_flow(s, surface, s.t - s0.t)
        if s.own.get("mode") in ("hold", "idle") and s.own.get("t_stop") is None:
            s.own["t_stop"] = s.t
        if s.own.get("t_stop") is not None and s.t - s.own["t_stop"] >= hold_after:
            break
    a, e = np.array(rows), np.array(extra)
    tr = Track(*[a[:, i] for i in range(11)], e[:, 0], e[:, 1], e[:, 2], e[:, 3], notes, planned, curve)
    big = np.abs(tr.off).max()
    tr.notes.append(f"followed in {tr.t[-1]:.0f} s; off the path mean {np.abs(tr.off).mean():.1f} m, "
                    f"max {big:.1f} m")
    return tr
