"""Workshop looks, family "floors" (task 0621a: stubs; task 0621e: real) – the maker's floors and markings.

**One look, not two** (lead's answer L1): a floor of the maker is 0637's used floor (``floor_looks.used_floor``) – the
same coating worn through to the concrete, tyre marks, oil stains, repaired patches, saw-cut joints, cracks, dust – but
its traffic comes from the workshop's own doors and rooms: the **wear map** (``core/floor_wear.wear_map``: lanes from
every door a truck or a person comes through, an aisle along each room's long side, dust along every wall, stains near
the walls and the columns). The map is derived data: ``after`` (in ``maker_workshop.AFTER``) makes it again at every
build and rebuild, writes it into the picture ``floor_looks.WEAR_IMAGE`` (packed into the project, ~40 kB) and tells
every floor object where it lies (``floor_looks.ATTR_MAP_A`` / ``_B``) – no setting is saved.

The markings (``marking_yellow``, ``marking_white``; 0624 draws them) are 0637's ``worn_line`` on the same map: worn
through where the floor's coating is, scuffed where the traffic crosses them.

The weather (New · Used · Old) sets how worn: ``WEAR`` (0637's 0 … 1.5) and ``DIRT`` (tyre marks, stains, cracks).

One owner per file (0585 rules): only 0621e changes this module. ``RECIPES`` = {recipe id: f(t, look, colour, numbers,
age) -> shader socket}; ``maker_looks.recipes()`` gathers the four families. The floor is drawn on its UVs, which
``core/workshop.py`` gives as the world's x, y in metres (the workshop sits at the origin).
"""

from __future__ import annotations

import time

from ..core import floor_wear as FW
from . import floor_looks as FL
from .maker_looks import lin, powder  # noqa: F401  (powder: the slab's edge if ever wanted plain)

#: the weather's age (``maker_looks.AGE``: new 0.15, used 0.55, old 1.0) -> 0637's wear (0 like new … 1.5 worn out)
WEAR = ((0.0, 0.25), (0.15, 0.3), (0.55, 1.0), (1.0, 1.4))
#: … and how much of the tyre marks, stains and cracks there are
DIRT = ((0.0, 0.15), (0.15, 0.2), (0.55, 1.0), (1.0, 1.25))
DARKER = 0.85           # the maker's floors a little darker than the look's colour (DESIGN §4.2 item 2: too bright inside)
SEED = 1                # the wear map's stains (the same workshop = the same map)
TIMES: dict = {}        # the last ``after``'s seconds (tests)


def _curve(points, a: float) -> float:
    for (a0, v0), (a1, v1) in zip(points, points[1:]):
        if a <= a1:
            k = 0.0 if a1 == a0 else min(max((a - a0) / (a1 - a0), 0.0), 1.0)
            return v0 + (v1 - v0) * k
    return points[-1][1]


class _NT:
    """``floor_looks``' writer (``node(kind, **inputs)``, ``link(a, b)``) over ``maker_looks.T``."""

    def __init__(self, t):
        self.t = t

    def node(self, kind, **inputs):
        return self.t.n(kind, **inputs)

    def link(self, a, b):
        self.t.nt.links.new(a, b)


def floor(t, lk, c, p, age):
    """A maker floor: 0637's used floor in the look's colour (coating or bare concrete), its traffic from the wear
    map."""
    _u, _v, uv = t.uv()
    base = tuple(DARKER * x for x in lin(c))
    return FL.used_floor(_NT(t), base, coating=bool(p.get("coating", False)), wear=_curve(WEAR, age),
                         seed=SEED, vec=uv, fast=False, wear_map=FL.WEAR_IMAGE, dirt=_curve(DIRT, age))


def marking(t, lk, c, p, age):
    """A painted line on a maker floor, worn with the floor under it (the same map). Read at the object's own
    coordinates – a marking's UVs run along its line (task 0624a), the floor's are the world's x, y, and the workshop
    sits at the origin, so both read the map at the same spot."""
    return FL.worn_line(_NT(t), lin(c), wear=_curve(WEAR, age), seed=SEED, vec=t.obj(), wear_map=FL.WEAR_IMAGE)


RECIPES = {"floor": floor, "marking": marking}


# ----------------------------------------------------------------------------------------------------------------------
# the wear map at every build
# ----------------------------------------------------------------------------------------------------------------------

def floor_objects(scene) -> list:
    from . import maker_workshop as MW
    return [ob for name, ob in MW.objects(scene).items() if name.startswith("floor ") or name == "markings"]


def make_map(ws, obs):
    """The wear map of ``ws`` into its picture, and ``obs`` (the floor objects) told where it lies. None when the
    workshop has no map (no corners)."""
    wm = FW.wear_map(ws, seed=SEED)
    if wm is None:
        return None
    FL.set_map(wm, obs)
    return wm


def after(scene, ws, names) -> None:
    """``maker_workshop.AFTER``'s hook: a build or a change that touched walls, doors or rooms makes the map again."""
    if ws is None or not names:
        return
    if not any(n.startswith(("floor ", "wall ", "opening ", "roof ", "flashings ")) for n in names):
        if "markings" in names:                      # task 0624a: only the markings – they read the map that stands
            _tell_markings(scene)
        return
    t0 = time.perf_counter()
    make_map(ws, floor_objects(scene))
    TIMES.clear()
    TIMES["map"] = time.perf_counter() - t0


def _tell_markings(scene) -> None:
    """The markings object told where the map lies (copied from a floor; the map itself stays as it is)."""
    from . import maker_workshop as MW
    obs = floor_objects(scene)
    mk = next((ob for ob in obs if ob.get(MW.TAG) == "markings"), None)
    src = next((ob for ob in obs if ob is not mk and FL.ATTR_MAP_A in ob), None)
    if mk is None or src is None:
        return
    for k in (FL.ATTR_MAP_A, FL.ATTR_MAP_B):
        if tuple(mk.get(k, ())) != tuple(src[k]):
            mk[k] = tuple(src[k])


def walkways(scene, ws) -> None:
    """Task 0624a: a walkway marking was added, changed or removed – the map again (walkways are people lanes)."""
    if ws is None:
        return
    t0 = time.perf_counter()
    make_map(ws, floor_objects(scene))
    TIMES.clear()
    TIMES["map"] = time.perf_counter() - t0


def hook() -> None:
    from . import maker_workshop as MW
    if after not in MW.AFTER:
        MW.AFTER.append(after)


def unhook() -> None:
    from . import maker_workshop as MW
    while after in MW.AFTER:
        MW.AFTER.remove(after)
