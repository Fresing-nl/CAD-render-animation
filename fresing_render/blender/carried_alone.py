"""Material that parts carry where nothing moves the ground (task 0898b): ``soil.Run`` without tools, bed and tiles. What falls
lies in heaps on whatever is there: the terrain, the seabed, the floor of the surroundings, else a height the user can set."""

from __future__ import annotations

import numpy as np

from ..core import soil as C
from . import carried, soil
from . import soil_draw as D


class _None:
    """In the place of the ground's tiles: there are none."""
    of: dict = {}
    obs: list = []
    free: list = []

    def alive(self) -> bool:
        return True

    def clear(self) -> None:
        pass


def floor_of(scene) -> tuple:
    """(what it lands on, its height or None for a terrain)."""
    from . import maker_terrain, surroundings
    if maker_terrain.collection(scene) is not None and maker_terrain.current(scene) is not None:
        return "TERRAIN", None
    z = surroundings.seabed_z(scene)
    if z is not None:
        return "SEABED", round(float(z), 4)
    root = surroundings.root_object()
    if root is not None and root.get("fr_kind"):
        return "FLOOR", round(float(root.location.z), 4)
    return "LEVEL", round(float(carried.settings(scene).level), 4)


def measured_level(scene) -> float:
    """The lowest shown point of the machines that carry something."""
    from . import build, logic
    roots, zs = [], []
    for it in carried.rows(scene):
        r = build.model_root_of(it.part) or it.part
        if r not in roots:
            roots.append(r)
    for r in roots:
        for o in soil._meshes(scene, r):
            M = np.array(logic.world(o), np.float64)
            b = np.array([tuple(c) for c in o.bound_box])
            zs.append(float((b @ M[2, :3] + M[2, 3]).min()))
    return round(min(zs), 4) if zs else 0.0


class Alone(soil.Run):
    alone = True

    def setup(self, scene) -> bool:
        self.stale = False
        self.said, self.fault = [], []
        hold = carried.hold(scene, [], self.hold)
        self.said += hold.said if hold is not None else []
        if hold is None or not hold.bodies:
            self.stop_drawing(scene)
            self.hold, self.key = None, None
            return False
        what, level = floor_of(scene)
        t = self.terrain(scene) if what == "TERRAIN" else None
        big = max(b.shape.heaped for b in hold.bodies)
        cell = 0.05 if big < 1.0 else 0.1
        key = (("", cell, what, None, level), (), hold.key)
        if key == self.key and self.sim is not None and (t is None or self.h0 is t.h or np.array_equal(self.h0, t.h)):
            self.hold = hold
            return False
        old, before = None, self.key
        self.hold = hold
        if (self.key is not None and self.sim is not None and self.film is None and not self.filming(scene)
                and (t is not None) == (self.level is None)):
            old = self.sim.keep()                           # (on another floor the heaps begin anew, what lies in the beds stays)
            if self.key[0] != key[0] or (t is not None and not np.array_equal(self.h0, t.h)):
                old = carried.without_heaps(old)
        self.shapes, self.key, self.kind, self.level = [], key, "ALONE", level
        self.h0 = None if t is None else t.h.copy()
        h = 0.5 * cell
        if t is None:
            floor = level
        else:
            def floor(x, y):
                return t.height(x - h, y - h)
        self.floor = floor
        self.fresh(cell)
        if old is not None:
            self.bring(old, before)
        self.film = self.path_sig = None
        self.check_path = True
        self.last_places = None
        self.rest, self.done, self.worked = 0, 0, 0.0
        self.moved = old is not None
        self.film_rect = None
        self.drawing(scene, t)
        if old is None and not self.filming(scene):
            self.recall(scene)
        self.take_loads(not self.filming(scene))
        return True

    def fresh(self, cell: float | None = None) -> None:
        cell = cell or self.key[0][1]
        z = 0.0 if self.level is None else self.level
        self.sim = carried.Both(self.hold, C.Field("Dry sand", None, cell, None, z), (), False, self.floor, cell)

    def bring(self, st, key) -> None:
        self.sim.back(st)

    def drawing(self, scene, t) -> None:
        c = D.home(scene, new=False)                          # a bed of the live ground that was there
        for ob in list(c.objects) if c is not None else ():
            if ob.get(D.TAG) == "bed":
                soil._show(ob, False)
        self.pool, self.drawn = _None(), {}
        self.look = self.holes = self.bed = self.under = None
        self.loads(scene)

    def rides(self, scene) -> None:
        pass

    def reach(self, path):
        return None

    def far(self) -> str:
        return ""

    def draw(self, scene, make: bool = True) -> int:
        import time
        t0 = time.perf_counter()
        n = self.hold.draw(scene, self, make)
        if n:
            soil._STATE["wrote"] = time.perf_counter()
        soil.TIMES["draw"], soil.TIMES["tiles"] = time.perf_counter() - t0, n
        self.drawn = {0: 0}
        return n

    def again(self, scene) -> None:
        self.hold.draw(scene, self, False, again=True)
