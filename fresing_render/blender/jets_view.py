"""A nozzle's direction in the 3D view (task 0898c): the ``Source`` of ``drive_view.py`` for the jets.

The line is the water's way from the nozzle to where it comes down; press on its dot – or anywhere on the line – and drag: the
nozzle turns and tips so that the water lands under the mouse. The wheel over the dot tips it up or down. Water that does not
come down (mist, a curtain) has its dot a few metres out: drag it, and the nozzle looks at it.

Shown while 5 Scene & Render > Sprays water is open, or the nozzle's part is selected; not while a film is built."""

from __future__ import annotations

import math

import bpy
import numpy as np

from ..core import jets as J
from . import drive_view as V
from . import jets

_LINES: dict = {}


def _frame(it) -> tuple:
    """(place, (3, 3) mount axes in the world) of a nozzle."""
    from . import logic
    M = jets._rigid(np.array(logic.world(it.part), float) @ np.array(it.mount, float).reshape(4, 4))
    return M[:3, 3], M[:3, :3]


def make_line(scene, it, turn: float, rise: float, land=None) -> V.Line:
    """The way of the water at these angles; ``land`` = the height it comes down at (None: what is worked out for it)."""
    spec = jets.spec_of(it)
    o, R0 = _frame(it)
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = R0 @ J.aim(turn, rise, it.roll), o
    p = J.Paths(spec, J.Way(M[None], wind=jets.wind_of(scene)))
    p.need(0, 0)
    mid = (p.P[0, 0] if p.k.shape == J.JET else p.P[0].mean(0)).astype(float)
    out = 4.0 if p.k.shape != J.JET else 6.0
    got = jets.lands(scene, it) if land is None else None
    z = land if land is not None else got[1][2] if got is not None else None
    under = np.flatnonzero((mid[1:, 2] <= z) & (mid[:-1, 2] > z)) if z is not None else []
    if len(under) and np.hypot(*(mid[under[-1]] - o)[:2]) > 1.0:
        j = int(under[-1])
        f = (mid[j, 2] - z) / max(mid[j, 2] - mid[j + 1, 2], 1e-9)
        way = np.vstack([mid[:j + 1], mid[j] + (mid[j + 1] - mid[j]) * f])
        comes = True
    else:
        far = np.linalg.norm(mid - o, axis=1)
        j = max(int(np.searchsorted(far, out)), 2)
        way, comes = mid[:min(j + 1, len(mid))], False
    ln = V.Line(key="jet:" + it.key, way=way, title=it.name)
    d = float(np.hypot(*(way[-1] - o)[:2]))
    ln.dots = [V.Dot(("aim",), "stop", tuple(way[-1]), float(len(way) - 1), f"{d:.0f} m" if comes else "",
                     "The water lands here" if comes else "It points here")]
    ln.foot = f"{rise:.0f}° up" + (f" · {d:.0f} m" if comes else "")
    ln.comes = comes
    return ln


class JetWork(V.Work):
    name = "Aim a nozzle"

    def __init__(self, scene, it, line):
        self.scene, self.key, self.line = scene, it.key, line
        self.left, self.rise = it.turn, it.rise
        self.o, self.R0 = _frame(it)
        self.aimer = J.Aimer(jets.spec_of(it)) if line.comes else None
        self.below = None

    @property
    def item(self):
        it = jets.get(self.scene, self.key)
        if it is None:
            raise ValueError("This nozzle is gone.")
        return it

    def _is(self, land=None):
        self.line = make_line(self.scene, self.item, self.left, self.rise, land)
        return self.line.dots[0]

    def ground(self, origin, direction):
        if self.aimer is None:                                    # over the plane through the dot that faces the eye
            at = np.array(self.line.dots[0].at)
            n = direction * [1, 1, 0] if abs(direction[2]) < 0.8 else direction
            q = float(n @ direction)
            t = float(n @ (at - origin)) / q if abs(q) > 1e-6 else 0.0
            p = origin + direction * t
            return (float(p[0]), float(p[1]), float(p[2])) if t > 0 else None
        if self.below is None:
            from . import ground_drag
            self.below = ground_drag.Ground(self.scene, skip=jets._skip(self.scene))
        z = self.below.ray(origin, direction)
        if z is None:
            z = self.below.floor
        if abs(direction[2]) < 1e-6:
            return None
        t = (z - origin[2]) / direction[2]
        if not 0.0 < t < 5000.0:
            return None
        p = origin + direction * t
        return float(p[0]), float(p[1]), float(z)

    def move(self, dot, at):
        d = self.R0.T @ (np.array(at, float) - self.o)
        far = math.hypot(d[0], d[1])
        if far < 0.05 and self.aimer is not None:
            raise ValueError("Too near the nozzle.")
        turn, rise = J.angles(d)
        if self.aimer is not None:
            rise = self.aimer.rise(math.hypot(*(np.array(at[:2]) - self.o[:2])), float(at[2] - self.o[2]))
        self.left = turn + 360.0 * round((self.left - turn) / 360.0)
        self.rise = max(min(rise, 89.9), -89.9)
        return self._is(float(at[2]) if self.aimer is not None else None)

    def slide(self, dot, row):
        return dot

    def add(self, row):                                           # (pressed on the line: its end is taken hold of)
        return self.line.dots[0]

    def turn(self, dot, notches, fine):
        self.rise = max(min(self.rise + notches * (0.5 if fine else 2.0), 89.9), -89.9)
        z = self.line.dots[0].at[2] if self.line.comes else None
        return self._is(z)

    def delete(self, dot):
        raise ValueError("Remove a nozzle in 5 Scene & Render > Sprays water.")

    def keep(self, context):
        it = self.item
        jets._STATE["busy"] += 1
        try:
            it.turn, it.rise = self.left, self.rise
        finally:
            jets._STATE["busy"] -= 1
        jets.changed(context.scene)


class Nozzles(V.Source):
    def shown(self, context) -> list:
        scene = context.scene
        if scene is None or not len(jets.items(scene)) or jets.built(scene):
            return []
        it = _picked(context)
        if it is None:
            return []
        run = jets.run_of(scene, it.key)
        key = (id(run), run.sig if run is not None else None, it.turn, it.rise)
        got = _LINES.get(it.key)
        if got is None or got[0] != key:
            _LINES.clear()
            got = _LINES[it.key] = (key, make_line(scene, it, it.turn, it.rise))
        return [got[1]]

    def _item(self, context, line):
        it = jets.get(context.scene, line.key.partition(":")[2])
        if it is None:
            raise ValueError("This nozzle is gone.")
        return it

    def work(self, context, line):
        return JetWork(context.scene, self._item(context, line), line)

    def pick(self, context, line, dot):
        s = jets.settings(context.scene)
        s.index = next((i for i, it in enumerate(s.items) if "jet:" + it.key == line.key), s.index)

    def words(self, context, line, dot, row):
        out = [line.title + (f": {dot.text.lower()}" if dot is not None and dot.text else "")]
        if V.STATE["hold"] is not None:
            return [*out, line.foot]
        return [*out, "Drag it: the water lands under the mouse · wheel over the dot: up, down" if line.comes
                else "Drag its end to turn the nozzle · wheel over the dot: up, down"]

    def menu(self, layout, context, line, dot, row):
        key = line.key.partition(":")[2]
        layout.operator("fresing.jet_select", icon="RESTRICT_SELECT_OFF").key = key
        layout.operator("fresing.jet_remove", icon="X").key = key


def _picked(context):
    """The nozzle whose line shows."""
    from . import panels
    scene = context.scene
    try:
        if panels.is_open("FRESING_PT_jets") and panels.is_open("FRESING_PT_scene"):
            it = jets.active(scene)
            return it if it is not None and jets.alive(it) else None
    except Exception:  # noqa: BLE001 - before the panels are there
        pass
    ob = context.view_layer.objects.active if context.view_layer is not None else None
    if ob is None or not ob.select_get():
        return None
    it = jets.active(scene)
    if it is not None and it.part == ob:
        return it
    return next((q for q in jets.items(scene) if q.part == ob and jets.alive(q)), None)


SOURCE = Nozzles()


@bpy.app.handlers.persistent
def _forget(_d=None):
    _LINES.clear()


def register():
    if SOURCE not in V.SOURCES:
        V.SOURCES.append(SOURCE)
    if _forget not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_forget)


def unregister():
    if SOURCE in V.SOURCES:
        V.SOURCES.remove(SOURCE)
    if _forget in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_forget)
