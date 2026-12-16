"""Moving a whole building by hand – STUDY 0756 PROTOTYPE (branch ``claude/cad-render-animation-0756-c4mk4r``, never
merged; the design is ``tasks/0756/MOVE.md``, the core ``core/site_move.py``).

``fresing.ws_move_building`` is a click tool in the Surroundings maker's view (``ops_maker_workshop._WsTool``): the
mouse over a building shows its outline; **press on it and drag** – it follows the mouse at once; **R** turns it 15°
(Shift+R back), it catches on its neighbours, yards and the road (Ctrl: no catching); typed numbers + Enter = an exact
distance along the drag; **release** = it is put there: its walls, aprons and ground are made again ONCE, one undo
step; **Esc** while dragging puts it back (nothing changed); Ctrl+Z is swallowed while dragging.

What follows the mouse (``MODE``): with fewer than ``RIGID_LIMIT`` objects in the file the building's own finished
objects (walls, roof, floor, aprons, doors – and the machine when it stands in it) move as one (``matrix_world``: no
mesh is written, so no relations change); above it only its outline is drawn (no scene change at all). ``TIMES``
keeps every step's time and the drawn pictures for the study's numbers.
"""

from __future__ import annotations

import math
import time

import bpy

from ..core import site_move as M
from ..core import workshop as W
from ..core import workshop_site as S
from . import maker_window, maker_workshop
from . import maker_workshop_draw as DR
from .ops_maker_workshop import _push, _undo_key, _WsTool

RIGID_LIMIT = 8000                  # objects in the file: below, the real building follows the mouse
TIMES: dict = {"steps": [], "draws": [], "release_s": None, "mode": ""}
_DRAW: list = []


def _count_draw():
    TIMES["draws"].append(time.perf_counter())


def _site_after(scene, ws, names) -> None:
    """The prototype's stand-in for 0630b's hook: the buildings' stamps on the terrain, only the dirty tiles."""
    from . import maker_terrain
    t = maker_terrain.current(scene)
    if t is None or ws is None:
        return
    S.sync(t, ws)
    maker_terrain.update(scene)


def building_at(ws, p):
    """The building whose outline (outer face) holds the floor point ``p``, or None."""
    for b in S.buildings(ws):
        for poly in b.polys:
            if W._point_in(poly, p[0], p[1]) or S.poly_dist(_a(p[0]), _a(p[1]), [poly])[0] <= b.wall_half + 0.05:
                return b
    return None


def _a(v):
    import numpy as np
    return np.array([float(v)])


def _roads(scene) -> list:
    try:
        from . import maker_terrain
        t = maker_terrain.current(scene)
        return [(s.id, s.points, getattr(s, "width", 6.0)) for s in (t.stamps if t else ()) if s.KIND == "road"]
    except Exception:  # noqa: BLE001
        return []


class _Hold:
    """A building held: its objects' start places, the core's Grab, where it is now."""

    def __init__(self, scene, b, p0):
        self.scene = scene
        ws = maker_workshop.get(scene)
        self.grab = M.Grab(ws, b, _roads(scene))
        self.b = b
        self.p0 = p0
        self.turn = 0.0
        self.typed = ""
        self.placed = M.Placed(0.0, 0.0, 0.0)
        self.rigid = len(bpy.data.objects) < RIGID_LIMIT
        TIMES.update(steps=[], draws=[], release_s=None, mode="rigid" if self.rigid else "ghost")
        self.obs = []
        if self.rigid:
            names = W.changes(ws, level=b.rooms[0], detail=maker_workshop.detail(scene))
            self.obs = [ob for n, ob in maker_workshop.objects(scene).items() if n in names]
            try:
                from . import maker_doors
                ops = {o.id for o in ws.openings if o.wall in set(b.walls)}
                self.obs += [d for d in maker_doors.doors(scene) if d.get(maker_doors.DOOR_TAG) in ops]
            except Exception:  # noqa: BLE001
                pass
            self.machine = [r for r in maker_workshop.machine_roots(scene)
                            if any(W._point_in(poly, r.matrix_world.translation.x, r.matrix_world.translation.y)
                                   for poly in b.polys)]
            self.obs += self.machine
        else:
            self.machine = []
        self.start = {ob.name: ob.matrix_world.copy() for ob in self.obs}

    def follow(self, p, radius, snap) -> M.Placed:
        t0 = time.perf_counter()
        pl = self.grab.place(p[0] - self.p0[0], p[1] - self.p0[1], self.turn, radius, snap)
        self.placed = pl
        if self.rigid:
            from mathutils import Matrix
            mx, my = self.grab.middle
            T = (Matrix.Translation((mx + pl.dx, my + pl.dy, 0.0)) @ Matrix.Rotation(math.radians(pl.turn), 4, "Z")
                 @ Matrix.Translation((-mx, -my, 0.0)))
            for ob in self.obs:
                ob.matrix_world = T @ self.start[ob.name]
        DR.DRAW["outline"] = self.grab.ghost(pl)
        TIMES["steps"].append(time.perf_counter() - t0)
        return pl

    def put_back(self) -> None:
        for ob in self.obs:
            ob.matrix_world = self.start[ob.name]
        DR.DRAW["outline"] = []

    def release(self) -> bool:
        pl = self.placed
        if abs(pl.dx) < 1e-6 and abs(pl.dy) < 1e-6 and abs(pl.turn) < 1e-6:
            self.put_back()
            return False
        t0 = time.perf_counter()
        keep = {ob.name: ob.matrix_world.copy() for ob in self.machine}
        self.put_back()
        ws = maker_workshop.copy(self.scene)
        was = set(W.part_names(ws, maker_workshop.detail(self.scene)))
        self.grab.apply(ws, pl)
        b = next(x for x in S.buildings(ws) if x.id == self.b.id)
        from . import maker_terrain
        t = maker_terrain.current(self.scene)
        if t is not None and not self.machine:                # the machine's building stays at 0
            S.set_level(ws, b, S.fit_level(t, b, own=b.stamp_id).level)
        names = W.changes(ws, level=b.rooms[0], detail=maker_workshop.detail(self.scene))
        maker_workshop.rebuild(self.scene, ws, names, was)
        for ob in self.machine:
            ob.matrix_world = keep[ob.name]
        TIMES["release_s"] = time.perf_counter() - t0
        return True


class FRESING_OT_ws_move_building(_WsTool, bpy.types.Operator):
    """Moves a whole building: press on it and drag – it follows the mouse; R turns it 15°; it catches on its
    neighbours, yards and the road (Ctrl: no catching); release to put it down. Esc puts it back"""

    bl_idname = "fresing.ws_move_building"
    bl_label = "Move a building"
    bl_options = set()                       # no UNDO: the release pushes its own step (task 0565)
    WHO = "move_building"
    WORDS = "Press on a building and drag it · R turns it · Esc stops"

    @classmethod
    def poll(cls, context):
        return context.scene is not None and maker_workshop.has_workshop(context.scene)

    def invoke(self, context, event):
        self._hold = None
        if _site_after not in maker_workshop.AFTER:
            maker_workshop.AFTER.append(_site_after)
        if not _DRAW:
            _DRAW.append(bpy.types.SpaceView3D.draw_handler_add(_count_draw, (), "WINDOW", "POST_PIXEL"))
        maker_window.say(self.WORDS)
        return self.start_tool(context)

    def end(self, context, result: str = "CANCELLED") -> set:
        DR.DRAW["outline"] = []
        return super().end(context, result)

    def _words(self, pl) -> None:
        h = self._hold
        maker_window.say("Release to put it down · R turns it 15° · Ctrl: no catching · Esc puts it back"
                         + (f" · typed {h.typed}" if h.typed else ""),
                         h.grab.middle, (h.grab.middle[0] + pl.dx, h.grab.middle[1] + pl.dy), pl.words or "none",
                         f"{math.hypot(pl.dx, pl.dy):.2f} m, {pl.turn:+.0f}°")

    def modal(self, context, event):
        scene = context.scene
        h = self._hold
        if self.gone():
            if h is not None:
                h.put_back()
            return self.end(context)
        if self.passes(event):
            return {"PASS_THROUGH"}
        if _undo_key(event):
            return {"RUNNING_MODAL"} if h is not None else {"PASS_THROUGH"}
        if self.stops(event):
            if h is not None:
                h.put_back()
                self._hold = None
                maker_window.say("The building is back · " + self.WORDS)
                DR.redraw()
                return {"RUNNING_MODAL"}
            return self.end(context, "FINISHED")
        f = self.floor(context, event)
        if h is not None and event.value == "PRESS" and event.type in {"R"}:
            h.turn += -M.TURN_STEP if event.shift else M.TURN_STEP
            if f is not None:
                self._words(h.follow(f[:2], self.radius(f), not event.ctrl))
            return {"RUNNING_MODAL"}
        if h is not None and event.value == "PRESS" and (event.unicode and event.unicode in "0123456789.,-;"
                                                         or event.type == "BACK_SPACE"):
            h.typed = h.typed[:-1] if event.type == "BACK_SPACE" else h.typed + event.unicode
            return {"RUNNING_MODAL"}
        if h is not None and event.value == "PRESS" and event.type in {"RET", "NUMPAD_ENTER"} and h.typed:
            try:
                kind, *v = M.typed(h.typed, (h.placed.dx, h.placed.dy) if h.placed.dx or h.placed.dy else (1, 0))
                if kind == "shift":
                    h.placed = M.Placed(v[0], v[1], h.placed.turn, [f"typed {h.typed}"])
                    h.p0 = None
                h.typed = ""
                return self._put(context)
            except S.SiteError as e:
                maker_window.say(str(e), bad=True)
                return {"RUNNING_MODAL"}
        if event.type not in {"MOUSEMOVE", "LEFTMOUSE"}:
            return {"RUNNING_MODAL"}
        if f is None:
            return {"PASS_THROUGH"} if h is None else {"RUNNING_MODAL"}
        p, r = f[:2], self.radius(f)
        ws = maker_workshop.get(scene)
        if h is None:
            b = building_at(ws, p) if ws is not None else None
            if event.type == "LEFTMOUSE" and event.value == "PRESS" and b is not None:
                self._hold = _Hold(scene, b, p)
                self._words(self._hold.placed)
                return {"RUNNING_MODAL"}
            # hover: the building's outline shows where a press would take hold
            DR.DRAW["outline"] = M.Grab(ws, b).ghost(M.Placed(0, 0, 0)) if b is not None else []
            DR.redraw()
            maker_window.say((f"Press and drag to move the {b.name}" if b is not None else "Point at a building")
                             + " · " + self.WORDS)
            return {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            return self._put(context)
        if h.p0 is not None:
            self._words(h.follow(p, r, not event.ctrl))
            DR.redraw()
        return {"RUNNING_MODAL"}

    def _put(self, context) -> set:
        h = self._hold
        self._hold = None
        try:
            moved = h.release()
        except (W.WorkshopError, S.SiteError) as e:
            h.put_back()
            maker_window.say(str(e) + " · Esc stops", bad=True)
            return {"RUNNING_MODAL"}
        DR.DRAW["outline"] = []
        if moved:
            _push("Move building")
            maker_window.say(f"The {h.b.name} was moved · " + self.WORDS)
        DR.redraw()
        return {"RUNNING_MODAL"}


CLASSES = (FRESING_OT_ws_move_building,)
