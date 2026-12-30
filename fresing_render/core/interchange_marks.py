"""What stands and lies on a motorway interchange besides its lines (task 0629f): arrows on the exit lanes, the bars of the
noses, a car park's bays; with a country also signs at the exits; traffic lights where a shape has them, lamps on a car park. No
Blender. ``draw(iv, lay, M)`` puts it into the ribbon's ``road_decks.Mesh``. Drawn by the app, no foreign picture.

Sizes: arrows 5 m, the noses' bars 0.5 m wide every 4 m (as Dutch and British motorways have them); a panel at the nose and one
150 m before the exit."""

from __future__ import annotations

import math

import numpy as np

from . import road_decks as D
from . import road_look as L
from . import roads as R

OVER = 0.006                                     # m over the ribbon (two roads' ribbons meet at a nose)
PANEL = {"US": (0.0, 0.16, 0.07)}                # a motorway's signs are blue, but for these
BEFORE = 150.0                                   # m from the panel to the exit


def draw(iv, lay, M: D.Mesh) -> None:
    flat = _Flat(iv, M)
    for st, quads in lay.paint:
        for q in quads:
            flat.on(st, q)
    things = L.Things()
    way = 1.0 if iv.drive == "right" else -1.0
    slips = [s for s in lay.slips if s.kind == "slip"]
    for s in slips:
        for k, m in enumerate(s.on or ()):
            if m is None or m.kind != "dual":
                continue
            if k == 0:
                _arrows(lay, s, flat, way)
            at = _nose(lay, s, m, k, flat)
            if k == 0 and iv.country and at is not None:
                _exit_signs(iv, lay, s, m, at, things, way)
    if lay.kind == "crossing":
        for j in getattr(lay, "js", ()):
            _lights(j.geo(), things, way)
    for s in lay.slips:
        if s.kind == "park":
            _lamps(s, things)
    got = things.arrays()
    if got is not None:
        V, F, C, _foot = got
        foot = things.on(lambda x, y: iv.surface(x, y))
        b = M.points(np.column_stack([V[:, :2], V[:, 2] + foot]), None, C)
        M.tris(b + F, L.MAT_PAINT)


class _Flat:
    """White shapes on a strip, given as (station, offset)."""

    def __init__(self, iv, M):
        self.iv, self.M = iv, M

    def on(self, st, so, z=None) -> None:
        from .road_junctions import _tri
        so = np.asarray(so, float)
        P = st.place(so[:, 0], so[:, 1])
        if L._area(P) < 0:
            P, so = P[::-1], so[::-1]
            z = None if z is None else z[::-1]
        h = self.iv.plane(P[:, 0], P[:, 1]) + (st.of("h", so[:, 0]) if z is None else z) + R.LIFT + OVER
        b = self.M.points(np.column_stack([P, h]))
        self.M.tris(b + np.asarray(_tri([P])), D.MAT_WHITE)


def _arrows(lay, s, flat, way) -> None:
    """Two arrows on the lane beside the motorway, their heads leaning to the exit."""
    te, _la, _lb, _tb = lay.lengths
    nose = next((b[1] for b in s.marks.get("beside", ()) if b[0] < 0.0), 0.0)
    if nose - te < 60.0:
        return
    A = L._arrow(5.0, 0.32, 0.0)
    A[:, 0] += 0.09 * np.maximum(A[:, 1] + 0.5, 0.0) ** 2      # (x is to the right of the way it points)
    for f in (0.3, 0.75):
        at = te + f * (nose - te)
        flat.on(s, np.column_stack([at + A[:, 1], D.SLIP - 0.5 * D.SLIP_LANE - A[:, 0]]))


def _nose(lay, s, m, k, flat):
    """Slanting bars between the two roads' lines where they part (``k`` 0) or meet (1); (station on ``s``, room there) of the
    first place where a sign has room between them, or None."""
    tot = s.line.length
    beside = [b for b in s.marks.get("beside", ()) if (b[0] < 0.0) == (k == 0)]
    if not beside:
        return None
    start, sg = (beside[0][1], 1.0) if k == 0 else (beside[0][0], -1.0)
    q = start + sg * np.arange(0.0, 90.0, 4.0)
    q = q[(q > 0.5) & (q < tot - 0.5)]
    if not len(q):
        return None

    def room(q):
        """m between the lines, and the main road's height."""
        P = s.place(q, np.full(len(q), D.SLIP))
        w, h, off = np.full(len(q), np.nan), np.zeros(len(q)), np.full(len(q), np.inf)
        n, sc, o, a = m.locate(P[:, 0], P[:, 1], m.wide + 30.0)
        ok = a <= 0.0
        w[n[ok]] = np.abs(o[ok]) - m.base - 0.2 + 0.3
        off[n[ok]], h[n[ok]] = np.abs(o[ok]) - m.wide - (s.of("left", q[n[ok]]) - D.SLIP), m.of("h", sc[ok])
        return w, h, off
    w, h, off = room(q)
    hs = s.of("h", q)
    for i, a in enumerate(q):
        if not (np.isfinite(w[i]) and w[i] > 0.7 and off[i] < -0.1 and abs(h[i] - hs[i]) < 0.02):
            continue
        lean = -sg * 0.7 * w[i]                              # (they point against the traffic: ">>" between the lanes)
        left = D.SLIP - 0.3
        bar = [(a, left), (a + 0.5, left), (a + 0.5 + lean, left + w[i]), (a + lean, left + w[i])]
        so = np.array(bar)
        P = s.place(so[:, 0], so[:, 1])
        zs, zm = s.of("h", so[:, 0]), np.full(4, np.nan)
        n, sc, _o, over = m.locate(P[:, 0], P[:, 1], m.wide + 30.0)
        zm[n[over <= 0.0]] = m.of("h", sc[over <= 0.0])
        if np.isfinite(zm).all() and np.abs(zm - zs).max() < 0.05:
            flat.on(s, so, np.maximum(zm, zs))
    far = start + sg * np.arange(0.0, 200.0, 2.0)
    far = far[(far > 0.5) & (far < tot - 0.5)]
    if not len(far):
        return None
    _w, _h, off = room(far)
    i = np.nonzero(np.isfinite(off) & (off > 2.4))[0]
    return (float(far[i[0]]), float(off[i[0]])) if len(i) else None


def _exit_signs(iv, lay, s, m, at, th, way) -> None:
    colour = PANEL.get(iv.country, L.BLUE)
    q, room = at
    if not s.on_deck(q):
        P = s.place(np.array([q, q - 1.0]), float(s.of("left", q)) + 0.5 * room)
        u = L._unit(P[1] - P[0])
        side = np.array([-u[1], u[0]])
        for e in (-0.6, 0.6):
            th.pole(P[0] + side * e, 0.0, 2.6, 0.045, L.STEEL, foot=P[0])
        th.plate(P[0] + u * 0.06, 1.95, u, [([L._rect(1.7, 1.3)], L.WHITE), ([L._rect(1.6, 1.2)], colour),
                                            ([L._arrow(0.95, 0.14, -45.0 * way)], L.WHITE)])
    P = s.place(np.zeros(1), 0.0)                            # … and before the exit, beside the motorway
    _n, sc, o, _a = m.locate(P[:, 0], P[:, 1], m.wide + 30.0)
    if not len(sc):
        return
    out = float(np.sign(o[0]))
    T_ = m.place(sc + np.array([0.0, 1.0]), 0.0)
    S_ = s.place(np.array([0.0, 1.0]), 0.0)
    go = 1.0 if float((T_[1] - T_[0]) @ (S_[1] - S_[0])) > 0 else -1.0
    x = float(np.clip(sc[0] - go * BEFORE, m.span[0] + 6.0, m.span[1] - 6.0))
    if m.on_deck(x) or abs(x - sc[0]) < 40.0:
        return
    half = float(m.of("left" if out > 0 else "right", x))
    P = m.place(np.array([x, x - go]), out * (half + 2.6))
    if lay.field(P[:1, 0], P[:1, 1], 6.0)[0][0] < 1.6:
        return
    u = L._unit(P[1] - P[0])
    side = np.array([-u[1], u[0]])
    for e in (-0.9, 0.9):
        th.pole(P[0] + side * e, 0.0, 4.6, 0.06, L.STEEL, foot=P[0])
    bar = [np.array([(-0.55, -1.0), (-0.35, -1.0), (-0.35, 0.6), (-0.22, 0.6), (-0.45, 1.0), (-0.68, 0.6), (-0.55, 0.6)]),
           np.array([(-0.35, -0.55), (0.45, 0.25), (0.45, 0.05), (0.65, 0.5), (0.2, 0.42), (0.35, 0.36), (-0.35, -0.3)])]
    if way < 0:
        bar = [(b * (-1.0, 1.0))[::-1] for b in bar]
    th.plate(P[0] + u * 0.08, 3.2, u, [([L._rect(2.5, 2.8)], L.WHITE), ([L._rect(2.36, 2.66)], colour), (bar, L.WHITE)])


def _lights(g, th, way) -> None:
    """Traffic lights at a crossing: a pole on both sides of every way in, at its stop line."""
    for n, a in enumerate(g.arms):
        u = L._unit(a.place(a.m, 0.0)[0] - a.place(a.m - 1.0, 0.0)[0])
        e = min(L._rows(g, a)["end"], a.m - 0.2) if g.j.country else a.m - 2.0
        go = a.k == g.through[0]                             # (the road that goes on has green)
        for side in (way, -way):
            at = L._beside(g, a, e, side, 0.7)
            if at is None:
                continue
            th.pole(at, 0.0, 3.3, 0.06, L.STEEL)
            th.plate(at + u * 0.07, 2.8, u, [([L._rect(0.36, 1.0)], L.BLACK), ([L._circle(0.12, 20) + (0.0, 0.31)], (0.9, 0.02, 0.01)
                                              if not go else (0.09, 0.005, 0.005)), ([L._circle(0.12, 20)], (0.10, 0.06, 0.003)),
                                             ([L._circle(0.12, 20) - (0.0, 0.31)], (0.02, 0.8, 0.25) if go else (0.004, 0.06, 0.02))])


def _lamps(s, th) -> None:
    for i, q in enumerate(np.linspace(s.span[0] + 32.0, s.span[1] - 32.0, max(2, int((s.span[1] - s.span[0]) / 40.0)))):
        out = 1.0 if i % 2 else -1.0
        P = s.place(np.array([q, q]), np.array([out * (float(s.of("left" if out > 0 else "right", q)) + 0.9), 0.0]))
        L.lamp(th, P[0], L._unit(P[1] - P[0]), 9.0)
