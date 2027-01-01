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

import bpy
from bpy.app.handlers import persistent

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
    more = {k: p[k] for k in ("stains", "patches", "clouds") if k in p}          # task 0820b: the worn, stained and patched concrete
    return FL.used_floor(_NT(t), base, coating=bool(p.get("coating", False)), wear=_curve(WEAR, age) * p.get("wear", 1.0),
                         seed=SEED, vec=uv, fast=False, wear_map=FL.WEAR_IMAGE, dirt=_curve(DIRT, age) * p.get("dirt", 1.0),
                         **more)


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
    return [ob for name, ob in MW.objects(scene).items() if name.startswith(("floor ", "building ")) or name == "markings"]


ROOT_BOX = "fr_wm_box"      # task 0725: on a machine's model root – its parts' box (x0, y0, x1, y1) in the root's frame;
#                             a root that is not upright (a file drawn on its side, task 0834c): + (z0, z1)
WRITTEN: dict = {}          # task 0725: {scene name: the key of the workshop the picture shows} (``_on_undo``)


def _local_box(root):
    """The box (x0, y0, x1, y1) of ``root``'s parts in the root's own frame, metres; None without a mesh."""
    import numpy as np
    from . import own_chain
    inv = root.matrix_world.inverted()
    obs = [ob for ob in own_chain.parts_below([root]) if ob.type == "MESH" and ob.data is not None]
    if not obs:
        return None
    lo_hi, mats, boxes = [], [], {}
    for ob in obs:
        me = ob.data
        key = me.as_pointer() if not ob.modifiers else None      # within this one call only (never kept)
        box = boxes.get(key) if key is not None else None
        if box is None:
            co = np.array(ob.bound_box, dtype=np.float64).reshape(-1, 3)
            box = (co.min(axis=0), co.max(axis=0))
            if key is not None:
                boxes[key] = box
        lo_hi.append(box)
        mats.append(inv @ ob.matrix_world)
    m = np.array(mats, dtype=np.float64).reshape(-1, 4, 4)
    lo = np.array([b[0] for b in lo_hi])
    hi = np.array([b[1] for b in lo_hi])
    centre = np.einsum("nij,nj->ni", m[:, :3, :3], (lo + hi) / 2) + m[:, :3, 3]
    half = np.einsum("nij,nj->ni", np.abs(m[:, :3, :3]), (hi - lo) / 2)
    mins, maxs = (centre - half).min(axis=0), (centre + half).max(axis=0)
    if not (np.isfinite(mins).all() and np.isfinite(maxs).all()):
        return None
    flat = (float(mins[0]), float(mins[1]), float(maxs[0]), float(maxs[1]))
    return flat if _upright(root) else flat + (float(mins[2]), float(maxs[2]))


def _upright(root) -> bool:
    """The root's own z points up: its box' heights change nothing about where it stands."""
    M = root.matrix_world
    return abs(M[2][0]) + abs(M[2][1]) < 1e-4 * max(abs(M[2][2]), 1e-9)


def kept_box(root):
    """The box kept on the root ((x0, y0, x1, y1), + (z0, z1) on one that is not upright), None: nothing kept that says
    where it stands. Nothing is measured: a redraw may ask."""
    box = root.get(ROOT_BOX)
    if box is None or len(box) not in (4, 6) or (len(box) == 4 and not _upright(root)):
        return None
    return tuple(float(v) for v in box)


def outline(root, box) -> list:
    """The box' outline on the floor: four (x, y) corners in the world."""
    from mathutils import Vector
    x0, y0, x1, y1 = box[:4]
    M = root.matrix_world
    if _upright(root):
        return [tuple((M @ Vector((x, y, 0.0)))[:2]) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    p = [M @ Vector((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in box[4:6]]
    a, b, c, d = min(q.x for q in p), min(q.y for q in p), max(q.x for q in p), max(q.y for q in p)
    return [(a, b), (c, b), (c, d), (a, d)]


def footprints(scene, again: bool = False) -> list:
    """The outlines (four (x, y) corners each, world metres) of every machine on the floor (``maker_workshop.
    machine_roots``: the models, never a door or a crane). A root's box in its own frame is worked out once and kept
    on it (``ROOT_BOX``); ``again`` works it out anew (Place the machine's click)."""
    from . import maker_workshop as MW
    out = []
    for r in MW.machine_roots(scene):
        box = None if again else kept_box(r)
        if box is None:
            box = _local_box(r)
            if box is None:
                continue
            if len(r.get(ROOT_BOX) or box) != len(box):
                del r[ROOT_BOX]                             # (never an array of another length in place: CLAUDE.md 8)
            r[ROOT_BOX] = box
        out.append(outline(r, box))
    return out


def _key(ws, machines) -> str:
    import hashlib
    import json
    from ..core import workshop as W
    from . import maker_workshop as MW
    data = MW._CACHE["text"] if ws is not None and MW._CACHE["ws"] is ws else W.to_data(ws)      # (its text: task 0820c)
    text = json.dumps([data, [[[round(c, 3) for c in p] for p in poly] for poly in machines]],
                      sort_keys=True, default=str)
    return hashlib.sha1(text.encode()).hexdigest()


def make_map(ws, obs, machines=(), scene=None):
    """The wear map of ``ws`` into its picture, and ``obs`` (the floor objects) told where it lies. ``machines``:
    their footprints (``footprints``) – the truck lanes keep clear of them. None when the workshop has no map (no
    corners)."""
    if ws is None or not ws.nodes:
        return None
    many = _many(ws)
    box = FW.map_box(ws, many=many)
    cell = FL.map_cell(*box, FW.MAP_CELL)
    wm = _part_of_map(ws, box, cell, machines, scene) if many else None
    if wm is None:
        wm = FW.wear_map(ws, cell=cell, seed=SEED, machines=machines, box=box, many=many)
    if wm is None:
        return None
    FL.set_map(wm, obs)
    if scene is not None:
        WRITTEN[scene.name] = _key(ws, machines)
        MAP.clear()
        if many:
            MAP[scene.name] = (box, cell, _feet(machines), wm.px, WRITTEN[scene.name])
    return wm


MAP: dict = {}              # task 0820c: {scene name: (box, cell, the machines' feet, the map's numbers, its key)} of a big site
REACH = 8.0                 # m: what a building's walls, doors and lanes write of the map lies nearer than this


def _many(ws) -> bool:
    """A site of many buildings: each room's stains come from its own id, and a change writes its own piece of the map."""
    from ..core import workshop_far as F
    return len(ws.rooms) >= F.MANY and F.Site(ws).many


def _feet(machines) -> list:
    return [[[round(c, 3) for c in p] for p in poly] for poly in machines]


def _part_of_map(ws, box, cell, machines, scene):
    """The map with only the piece round the changed buildings worked out; None: it has to be the whole one."""
    from . import maker_workshop as MW
    ch = MW.CHANGE[0]
    kept = MAP.get(scene.name) if scene is not None else None
    if ch is None or kept is None or kept[:3] != (box, cell, _feet(machines)) or kept[4] != WRITTEN.get(scene.name):
        return None
    px = kept[3]
    h, w = px.shape[:2]
    for b in ch.boxes:
        i0, i1 = max(0, int((b[1] - REACH - box[1]) / cell)), min(h, int((b[3] + REACH - box[1]) / cell) + 1)
        j0, j1 = max(0, int((b[0] - REACH - box[0]) / cell)), min(w, int((b[2] + REACH - box[0]) / cell) + 1)
        if i0 < i1 and j0 < j1:
            px[i0:i1, j0:j1] = FW.wear_map(ch.after, cell=cell, seed=SEED, machines=machines, box=box,
                                           region=(i0, i1, j0, j1), many=True).px
    return FW.WearMap(px, float(box[0]), float(box[1]), float(cell))


def _remake(scene, ws, again: bool = False) -> None:
    t0 = time.perf_counter()
    make_map(ws, floor_objects(scene), footprints(scene, again=again), scene=scene)
    TIMES.clear()
    TIMES["map"] = time.perf_counter() - t0


def after(scene, ws, names) -> None:
    """``maker_workshop.AFTER``'s hook: a build or a change that touched walls, doors or rooms makes the map again."""
    if ws is None or not names:
        return
    if not any(n.startswith(("floor ", "wall ", "opening ", "roof ", "flashings ", "building ")) for n in names):
        if "markings" in names:                      # task 0624a: only the markings – they read the map that stands
            _tell_markings(scene)
        return
    _remake(scene, ws)


def machine_moved(scene) -> None:
    """Task 0725: Place the machine put it down (its click, once – never while the mouse moves): the footprint is
    measured again and the map made again, so the truck lanes keep clear of where it now stands. Called by the click
    in ops_maker_machine.py; a script that calls maker_workshop.place_machine itself calls this after it (else the map
    follows the machine at the next change of the workshop)."""
    from . import maker_workshop as MW
    ws = MW.get(scene)
    if ws is None:
        return
    _remake(scene, ws, again=True)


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
    _remake(scene, ws)


@persistent
def _on_save(*_args) -> None:
    """Task 0725: the wear map's picture packed into the project (and a copy saved for a client) – once, at the save,
    not at every change."""
    try:
        FL.pack_maps()
    except Exception:  # noqa: BLE001 – a save never stops for the floor's picture
        pass


@persistent
def _on_undo(*_args) -> None:
    """Task 0725: after an undo or redo the picture may still show the map of the workshop before it (a picture's
    pixels are not part of an undo step): written again when the stored workshop is not the one it shows. Nothing new
    is made (CLAUDE.md 8, task 0682: the same picture, written in place)."""
    try:
        from . import maker_workshop as MW
        scene = bpy.context.scene
        if scene is None or scene.name not in WRITTEN:
            return
        ws = MW.get(scene)
        if ws is None or not ws.nodes:
            return
        machines = footprints(scene)
        if WRITTEN.get(scene.name) != _key(ws, machines):
            make_map(ws, floor_objects(scene), machines, scene=scene)
    except Exception:  # noqa: BLE001 – an undo never stops for the floor's picture
        pass


@persistent
def _on_load(*_args) -> None:
    MAP.clear()
    WRITTEN.clear()                                  # a project's own (packed) picture shows its own workshop


HANDLERS = (("save_pre", _on_save), ("undo_post", _on_undo), ("redo_post", _on_undo), ("load_post", _on_load))


def hook() -> None:
    from . import maker_workshop as MW
    if after not in MW.AFTER:
        MW.AFTER.append(after)
    for kind, fn in HANDLERS:
        lst = getattr(bpy.app.handlers, kind)
        if fn not in lst:
            lst.append(fn)


def unhook() -> None:
    from . import maker_workshop as MW
    while after in MW.AFTER:
        MW.AFTER.remove(after)
    for kind, fn in HANDLERS:
        lst = getattr(bpy.app.handlers, kind)
        while fn in lst:
            lst.remove(fn)
