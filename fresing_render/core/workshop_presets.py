"""Saved workshops and presets (task 0625a, from prep P0625).

No Blender. A saved workshop is ONE file ``<name>.frsurr`` (a zip) in the Locations kind "Surroundings" (Mine /
Department / Company, and inside a ``.frsetup``):

* ``surroundings.json`` – ``{"format": 1, "kind": "workshop", "name", "saved", "app", "detail", "workshop": <0618's
  to_data dict, whole>, "plan": <the floor plan's choices> | null, "source": {...}}``. Unknown keys are kept (0635's
  ``generated`` block lives inside the workshop dict and rides along untouched).
* ``picture.png`` – a 256 px drawing from above (``top_picture``; no graphics card, no render: it is made on a
  background run and on GitHub the same).
* ``plan.<ext>`` – the floor plan as it was loaded (a photo as it came, a PDF page as its picture, a DXF as its text),
  only when the user keeps it in; a PDF page's line art for snapping beside it as ``plan_lines.npy`` (task 0625a).

0634 (outdoor areas) uses the same file with ``"kind": "outdoor"`` – ``read`` refuses a kind it does not know in
words, so an older app never half-reads a newer kind.

Also here: today's four halls as **built-in presets** (``BUILTIN``, ``builtin``) – sized round the machine as the
one-click halls of ``core/surroundings.py`` are (``hall_size``), with the floors of those halls; ``placed`` (a copy
moved / turned), ``merge`` (a second workshop added to the one there, its ids renamed), ``summary`` / ``line`` (the
words a list shows)."""

from __future__ import annotations

import copy
import io
import json
import math
import time
import zipfile
from dataclasses import dataclass, field, replace

import numpy as np

from . import surroundings as S
from . import workshop as W
from . import workshop_things

EXT = ".frsurr"
FORMAT = 1
KIND = "workshop"
KNOWN_KINDS = ("workshop",)             # 0634 adds "outdoor"
JSON_NAME = "surroundings.json"
PICTURE = "picture.png"
PLAN_EXTS = (".png", ".jpg", ".jpeg", ".dxf")
PLAN_LINES = "plan_lines.npy"           # task 0625a: a PDF page's line art for snapping, float32 (n, 4) in pixels
MOST_LINES = 200_000                    # = core/plan.MOST_LINES
MAX_JSON = 8 * 1024 * 1024              # a workshop of 4,000 walls is ~1 MB of text
MAX_PLAN = 64 * 1024 * 1024             # the plan as it came (0619 offers a smaller copy above 5 MB)
MAX_PICTURE = 2 * 1024 * 1024
PICTURE_PX = 256


class PresetError(ValueError):
    """A refusal in plain words."""


# ----------------------------------------------------------------------------------------------------------------------
# today's four halls as presets
# ----------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Builtin:
    id: str                 # the one-click hall's kind in core/surroundings.py
    words: str
    floor: str              # 0621's floor choice
    bay: float              # column bay (m) – today's hall: 7.5 / 9.0
    windows: bool           # a band of windows high in the long walls (today's detailed halls)
    lamps: str              # "line" / "highbay"
    crane: bool             # an overhead crane on a runway – added once 0623 is in (``wants_crane``)
    note: str


BUILTIN = (
    Builtin("FACTORY", "Clean factory hall", "epoxy", 7.5, True, "line", False,
            "Bright and clean: a grey epoxy floor, columns along the walls, light lines"),
    Builtin("CNC", "CNC machining hall", "epoxy_green", 7.5, True, "line", True,
            "A machining hall with a green epoxy floor"),
    Builtin("ASSEMBLY", "Assembly hall", "concrete", 7.5, True, "line", True,
            "A tall hall (11 m eaves) for big frames, ready for an overhead crane"),
    Builtin("WAREHOUSE", "Warehouse", "concrete", 9.0, False, "highbay", False,
            "A high warehouse with high-bay lamps and a wide door"),
)
BY_ID = {b.id: b for b in BUILTIN}
MODEL_DEFAULT = (4.0, 3.0, 3.0)         # a machine's size (m) when the project has none yet


SMALLEST = (8.0, 8.0, 4.0)              # a ready-made hall's width, depth and eaves (m) at least (task 0625b: typed)
LARGEST = (500.0, 500.0, 40.0)


def builtin_size(bid: str, model=None) -> tuple:
    """(width, depth, eaves) in metres of a ready-made hall round ``model`` (the one-click hall's ``hall_size``)."""
    if bid not in BY_ID:
        raise PresetError(f"There is no ready-made workshop called '{bid}'.")
    hx, hy, hh = S.hall_size(bid, *(model or MODEL_DEFAULT))
    return (2 * hx, 2 * hy, hh)


def builtin(bid: str, model=None, roof: str = "flat", size=None) -> W.Workshop:
    """One of today's four halls as a maker workshop, sized round ``model`` = (width, depth, height) in metres of the
    machine (the one-click hall's ``hall_size``) – or ``size`` = (width, depth, eaves) the user typed (task 0625b) –,
    its middle at the origin. Everything after is an ordinary workshop: the user changes it in the Workshop tab."""
    b = BY_ID.get(bid)
    if b is None:
        raise PresetError(f"There is no ready-made workshop called '{bid}'.")
    if size is None:
        width, depth, hh = builtin_size(bid, model)
    else:
        width, depth, hh = (min(max(float(v), lo), hi) for v, lo, hi in zip(size, SMALLEST, LARGEST))
    hx, hy = width / 2, depth / 2
    ws = W.rectangle(width, depth, eaves=hh, roof=roof, pitch=5.0 if roof == "pitched" else 2.0,
                     name=b.words, doors=False)
    room = ws.room("r1")
    room.floor = b.floor
    room.columns = "walls"
    room.column_bay = b.bay
    room.lamps = b.lamps
    room.roof_lights = 0 if roof == "flat" else room.roof_lights
    W.furnish(ws, "r1")
    room.columns, room.column_bay, room.lamps = "walls", b.bay, b.lamps
    # the roller door in the far end wall (-x), as today's hall: 6 m wide at most, 2 m off the middle
    door_w = min(6.0, hy) + (1.0 if bid == "WAREHOUSE" else 0.0)
    door_h = min(5.5, hh - 1.5)
    door_w = min(door_w, depth - 3.5)
    door_at = min(depth / 2 + 2.0, depth - door_w / 2 - 3.0)    # (a small typed hall: both doors still fit the wall)
    ws.add_opening("wDA", door_at, "roller", width=door_w, height=door_h)
    ws.add_opening("wDA", door_at + door_w / 2 + 2.0, "door")
    if b.windows:                                   # windows high in the long walls, one per bay, as today's strip
        for wall in ("wAB", "wCD"):
            n = int((width - 6.0) // b.bay)
            for i in range(n):
                at = 3.0 + b.bay * (i + 0.5)
                if at + 2.0 < width - 1.0:
                    ws.add_opening(wall, at, "window", width=min(4.0, b.bay - 1.5), height=1.4, sill=hh - 3.0)
    for k, (x, y) in list(ws.nodes.items()):       # middle at the origin (the machine's place in today's halls)
        ws.nodes[k] = (x - hx, y - hy)
    for c in ws.columns:
        c.x, c.y = c.x - hx, c.y - hy
    if b.crane:
        ws.more["wants_crane"] = True              # 0623 puts a runway crane in when it builds the preset
    ws.more["preset"] = {"builtin": bid}
    return ws


# ----------------------------------------------------------------------------------------------------------------------
# moving, adding, describing
# ----------------------------------------------------------------------------------------------------------------------

def _copy(ws: W.Workshop) -> W.Workshop:
    """A copy that shares nothing with ``ws`` (``to_data`` hands on the mezzanines', cranes' and markings' own dicts)."""
    return W.from_data(copy.deepcopy(W.to_data(ws)))


def bounds(ws: W.Workshop) -> tuple:
    """(x0, y0, x1, y1) of the corners (walls' centre lines); (0, 0, 0, 0) for an empty workshop."""
    if not ws.nodes:
        return (0.0, 0.0, 0.0, 0.0)
    xs = [p[0] for p in ws.nodes.values()]
    ys = [p[1] for p in ws.nodes.values()]
    return (min(xs), min(ys), max(xs), max(ys))


def main_room_middle(ws: W.Workshop) -> tuple:
    """The middle of the biggest room (by area) – where a machine goes; the corners' middle without rooms."""
    best, area = None, -1.0
    for info in W.layout(ws):
        if info.area > area and info.room.roof != "open":
            best, area = info, info.area
    if best is None:
        x0, y0, x1, y1 = bounds(ws)
        return ((x0 + x1) / 2, (y0 + y1) / 2)
    pts = np.asarray(best.outline, float)[:, :2]
    return (float((pts[:, 0].min() + pts[:, 0].max()) / 2), float((pts[:, 1].min() + pts[:, 1].max()) / 2))


# Lists of later tasks whose items hold a place on the floor (0623 cranes, 0624 mezzanines / markings) say here how
# to move them: {list name: fn(item dict, move(x, y) -> (x, y), turn_deg) -> None}. Openings ride on their walls, a
# crane's runway in its room (0623: worked out from the room, no place of its own).
def _place_mezzanine(d, move, turn) -> None:
    if isinstance(d, dict) and W._is_num(d.get("x", 0.0)) and W._is_num(d.get("y", 0.0)):
        d["x"], d["y"] = move(float(d.get("x", 0.0)), float(d.get("y", 0.0)))
        if W._is_num(d.get("turn")):                 # None = along the room's long side: it turns with the room
            d["turn"] = (float(d["turn"]) + turn) % 360.0


def _place_marking(d, move, turn) -> None:
    pts = d.get("points") if isinstance(d, dict) else None
    if isinstance(pts, list):                        # (a point that cannot be read stays: ``check`` names it)
        d["points"] = [list(move(float(p[0]), float(p[1]))) if isinstance(p, (list, tuple)) and len(p) == 2
                       and W._is_num(p[0]) and W._is_num(p[1]) else p for p in pts]


def _place_yard(d, move, turn) -> None:
    """Task 0834d: a yard's corners as a marking's; its plane z = c + gx·x + gy·y moves and turns with them, so every
    corner keeps its height."""
    _place_marking(d, move, turn)
    pl = d.get("plane") if isinstance(d, dict) else None
    if isinstance(pl, (list, tuple)) and len(pl) == 3 and all(W._is_num(v) for v in pl):
        c, gx, gy = (float(v) for v in pl)
        t = math.radians(turn)
        hx, hy = math.cos(t) * gx - math.sin(t) * gy, math.sin(t) * gx + math.cos(t) * gy
        ox, oy = move(0.0, 0.0)
        d["plane"] = [c - hx * ox - hy * oy, hx, hy]


def _place_crane(d, move, turn) -> None:
    """Task 0626b: a jib or gantry crane with a place of its own goes along."""
    from . import workshop_stands as STANDS
    STANDS.move(d, move, turn)


PLACE_HOOKS: dict = {"cranes": _place_crane, "mezzanines": _place_mezzanine, "markings": _place_marking,      # task 0625b (0624's lists)
                     "yards": _place_yard}                                            # task 0834d


def placed(ws: W.Workshop, to=(0.0, 0.0), turn: float = 0.0, about=None) -> W.Workshop:
    """A copy turned by ``turn`` degrees about ``about`` (default: the biggest room's middle) and moved so that point
    lands on ``to``. The original is not changed."""
    out = _copy(ws)
    cx, cy = about if about is not None else main_room_middle(out)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def move(x, y):
        dx, dy = x - cx, y - cy
        return (to[0] + c * dx - s * dy, to[1] + s * dx + c * dy)

    for k, (x, y) in list(out.nodes.items()):
        out.nodes[k] = move(x, y)
    for col in out.columns:
        col.x, col.y = move(col.x, col.y)
        col.turn = (col.turn or 0.0) + turn
    for r in out.rooms:                              # a ridge given as an angle turns with the building
        if isinstance(r.ridge, (int, float)) and not isinstance(r.ridge, bool):
            r.ridge = (r.ridge + turn) % 180.0
    for name, fn in PLACE_HOOKS.items():
        for item in getattr(out, name, []) or []:
            fn(item, move, turn)
    for q in _things(out):                               # task 0860d: the loose things ride along
        workshop_things.move(q, move, turn)
    return out


def _things(ws) -> list:
    got = ws.more.get(workshop_things.KEY) if isinstance(ws.more, dict) else None
    return got if isinstance(got, list) else []


def _door_sides(ws: W.Workshop) -> dict:
    """{opening id: the unit normal to the side its leaf and gear are on} of the openings in straight walls."""
    topo, out = W._Topo(ws), {}
    for o in topo.openings:
        mine = topo.of_wall.get(o.wall, ())
        if len(mine) == 1:
            seg, side = topo.segs[mine[0]], topo.inner_side(o)
            out[o.id] = (-seg.dy * side, seg.dx * side)
    return out


def _at_on(o: W.Opening, wall: W.Wall, nodes: dict, have: W.Wall, there: dict) -> float:
    """Task 0834d: where opening ``o`` of ``wall`` lies along ``have`` – the same wall of another workshop, which may
    run the other way: its place in the hall is what counts, not its distance from corner a."""
    (ax, ay), (bx, by) = nodes[wall.a], nodes[wall.b]
    (px, py), (qx, qy) = there[have.a], there[have.b]
    la, lp = math.hypot(bx - ax, by - ay), math.hypot(qx - px, qy - py)
    if la < 1e-9 or lp < 1e-9:
        return o.at
    x, y = ax + (bx - ax) * o.at / la, ay + (by - ay) * o.at / la
    return ((x - px) * (qx - px) + (y - py) * (qy - py)) / lp


def merge(into: W.Workshop, ws: W.Workshop, tag: str = "", reach: float = 0.05) -> tuple:
    """``into`` with ``ws`` added beside / into it: every id of ``ws`` renamed where it is taken (``tag`` + a number).
    Returns (the merged workshop, {old id: new id}). Walls that cross stay as drawn – ``check`` names
    them (``crossing`` …) so the user sees where the two meet. A corner within ``reach`` of a corner that is there
    becomes that corner, and a wall between two such corners that is there already is not added twice (its openings go
    onto the wall that is there, at the same place in the hall; ``check`` names an overlap). Every opening of both keeps
    its leaf on the side it had (``Opening.flip``, task 0834d: with a room on both sides of a wall the side would
    follow the eaves; ``hand`` and ``swing`` are seen from that side). Neither input is changed."""
    out = _copy(into)
    add = _copy(ws)
    was, was_add = _door_sides(out), _door_sides(add)
    taken = set(out.nodes) | {w.id for w in out.walls} | {r.id for r in out.rooms} | \
        {o.id for o in out.openings} | {c.id for c in out.columns}
    ren: dict = {}

    def new(old: str, prefix: str) -> str:
        if old not in taken:
            taken.add(old)
            ren[old] = old
            return old
        i = 1
        while f"{prefix}{tag}{i}" in taken:
            i += 1
        nid = f"{prefix}{tag}{i}"
        taken.add(nid)
        ren[old] = nid
        return nid

    nodes = {}
    for k, (x, y) in add.nodes.items():           # a corner on a corner that is there: the two walls meet there
        hit = out.node_at(x, y, reach=reach) if out.nodes else None
        nodes[k] = hit if hit is not None else new(k, "N")
        if hit is None:
            out.nodes[nodes[k]] = (x, y)
    walls, shared, rooms, ats = {}, {}, {}, {}
    was_walls = {w.id: replace(w) for w in add.walls}
    for w in add.walls:
        have = out.wall_between(nodes[w.a], nodes[w.b])
        if have is not None:                      # the same wall twice: one wall (the one there keeps its settings)
            shared[w.id] = have.id
            ats.update({o.id: _at_on(o, w, add.nodes, have, out.nodes) for o in add.openings if o.wall == w.id})
            continue
        walls[w.id] = new(w.id, "w")
        w.id, w.a, w.b = walls[w.id], nodes[w.a], nodes[w.b]
        out.walls.append(w)
    for r in add.rooms:
        rooms[r.id] = r.id = new(r.id, "r")
        r.nodes = tuple(nodes[n] for n in r.nodes)
        out.rooms.append(r)
    for o in add.openings:
        o.at = ats.get(o.id, o.at)
        side = was_add.get(o.id)
        o.id = new(o.id, "o")
        if side is not None:
            was[o.id] = side
        o.wall = walls.get(o.wall) or shared[o.wall]
        out.openings.append(o)
    for c in add.columns:
        c.id = new(c.id, "c")
        out.columns.append(c)
    for name, prefix in (("mezzanines", "m"), ("cranes", "k"), ("markings", "mk"), ("yards", "y")):     # task 0625b: ids of their own (yards: 0834d)
        have = getattr(out, name)
        used = {d.get("id") for d in have if isinstance(d, dict) and isinstance(d.get("id"), str)}
        for d in getattr(add, name) or []:
            if isinstance(d, dict) and isinstance(d.get("id"), str):
                if d["id"] in used:
                    i = 1
                    while f"{prefix}{i}" in used:
                        i += 1
                    d["id"] = f"{prefix}{i}"
                used.add(d["id"])
            if name == "cranes" and isinstance(d, dict) and isinstance(d.get("room"), str):
                d["room"] = rooms.get(d["room"], d["room"])         # its runway stays in its own room
                if isinstance(d.get("wall"), str) and d["wall"]:    # task 0626b: … and a jib on its own wall
                    w = was_walls.get(d["wall"])
                    if d["wall"] in shared and w is not None and W._is_num(d.get("at")):
                        d["at"] = _at_on(W.Opening("", "", d["at"]), w, add.nodes, out.wall(shared[d["wall"]]), out.nodes)
                    d["wall"] = walls.get(d["wall"]) or shared.get(d["wall"], d["wall"])
            have.append(d)
    theirs = _things(add)                         # task 0860d: the loose things of both
    if theirs:
        mine = _things(out)
        used = {q.get("id") for q in mine if isinstance(q, dict) and isinstance(q.get("id"), str)}
        for q in theirs:
            if isinstance(q, dict) and q.get("id") in used:
                q["id"] = workshop_things.free_id(used)
            elif isinstance(q, dict) and isinstance(q.get("id"), str):
                used.add(q["id"])
        out.more[workshop_things.KEY] = mine + theirs
    out.sync_rooms()
    now = _door_sides(out)
    for o in out.openings:
        a, b = was.get(o.id), now.get(o.id)
        if a is not None and b is not None and a[0] * b[0] + a[1] * b[1] < 0.0:
            o.flip = not o.flip
    return out, ren


GAP = 2.0                               # m between two workshops that cannot share a wall


def _on_a_yard(a: W.Workshop, b: W.Workshop) -> bool:
    """Does a yard of one lie under a building or a yard of the other?"""
    from . import site_move as SM
    from . import workshop_site as WS
    ya, yb = ([[tuple(p) for p in y["points"]] for y in WS.yards(ws)] for ws in (a, b))
    if not ya and not yb:
        return False
    ha, hb = ([list(p) for bd in WS.buildings(ws) for p in bd.polys] for ws in (a, b))
    return any(SM.meet(p, q) for p in ya for q in hb + yb) or any(SM.meet(p, q) for p in yb for q in ha)


def _reach_x(ws: W.Workshop) -> tuple:
    """(smallest, largest x) of a workshop with its yards."""
    from . import workshop_site as WS
    x0, _y0, x1, _y1 = bounds(ws)
    xs = [p[0] for y in WS.yards(ws) for p in y["points"]]
    if not ws.nodes and xs:
        return min(xs), max(xs)
    return min([x0] + xs), max([x1] + xs)


def beside(into: W.Workshop, ws: W.Workshop) -> tuple:
    """Task 0625b: how far (dx, dy) ``ws`` moves to stand to the right of ``into``, their fronts in line: against it
    when the two can share that wall, else ``GAP`` between them (a wall half on another one is drawn twice). Task
    0834d: a hall never lands on the other's yard – then it goes right of the yards too –, and two halls whose floors
    are not level share no wall."""
    ax0, ay0, ax1, _ay1 = bounds(into)
    bx0, by0, _bx1, _by1 = bounds(ws)
    dy = ay0 - by0

    def bad(w):
        return sum(1 for p in W.check(w) if p.stops or p.code == "levels")
    was = bad(into) + bad(ws)
    for dx in (ax1 - bx0, ax1 - bx0 + GAP):
        there = placed(ws, to=(dx, dy), about=(0.0, 0.0))
        if not _on_a_yard(into, there) and bad(merge(into, there, tag="b")[0]) <= was:
            return (dx, dy)
    return (max(ax1 - bx0, _reach_x(into)[1] - _reach_x(ws)[0]) + GAP, dy)


def summary(ws: W.Workshop) -> dict:
    """What a list says about a workshop: rooms, size, highest eaves, doors, windows, the generator's note."""
    x0, y0, x1, y1 = bounds(ws)
    infos = W.layout(ws)
    doors = sum(1 for o in ws.openings if o.kind != "window")
    gen = ws.more.get("generated") if isinstance(ws.more.get("generated"), dict) else None
    return {"name": ws.name, "rooms": len(infos), "width": round(x1 - x0, 3), "depth": round(y1 - y0, 3),
            "eaves": round(max((i.room.eaves for i in infos), default=0.0), 3), "doors": doors,
            "windows": len(ws.openings) - doors, "area": round(sum(i.area for i in infos), 1),
            "generated": gen}


def line(sm: dict, show=None) -> str:
    """One line: "2 rooms · 40.0 × 22.0 m · eaves 9.0 m · 3 doors" (``show(value, kind)``: the user's units)."""
    from .words import plural
    def f(v):
        return show(v, "distance") if show else f"{v:.1f} m"
    out = [plural(sm["rooms"], "room"), f"{f(sm['width'])} × {f(sm['depth'])}", f"eaves {f(sm['eaves'])}",
           plural(sm["doors"], "door")]
    g = sm.get("generated")
    if g:                                           # 0635's ask: say a generated one is generated
        out.append(f"generated: {g.get('kind', '?')} · seed {g.get('seed', '?')}"
                   + (" (changed by hand)" if g.get("edited") else ""))
    return " · ".join(out)


# ----------------------------------------------------------------------------------------------------------------------
# the picture from above (no graphics card)
# ----------------------------------------------------------------------------------------------------------------------

def _inside(px, py, poly) -> np.ndarray:
    """Even-odd test of points (arrays) against a polygon [(x, y)]."""
    inside = np.zeros(px.shape, bool)
    n = len(poly)
    for i in range(n):
        (xa, ya), (xb, yb) = poly[i], poly[(i + 1) % n]
        cond = (ya > py) != (yb > py)
        with np.errstate(divide="ignore", invalid="ignore"):
            xc = xa + (py - ya) * (xb - xa) / (yb - ya)
        inside ^= cond & (px < xc)
    return inside


def top_picture(ws: W.Workshop, px: int = PICTURE_PX) -> np.ndarray:
    """A float RGBA picture (rows bottom to top) of the workshop from above: rooms (a yard lighter), walls dark,
    doors orange, windows blue, columns as dots. The same on every machine (no render)."""
    img = np.zeros((px, px, 4))
    x0, y0, x1, y1 = bounds(ws)
    span = max(x1 - x0, y1 - y0, 1.0) * 1.08
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    m = span / px                                   # metres per pixel
    gx, gy = np.meshgrid((np.arange(px) + 0.5) * m + cx - span / 2, (np.arange(px) + 0.5) * m + cy - span / 2)
    for info in W.layout(ws):
        poly = [tuple(p[:2]) for p in info.outline]
        mask = _inside(gx, gy, poly)
        img[mask] = (0.80, 0.80, 0.78, 1.0) if info.room.roof != "open" else (0.86, 0.90, 0.82, 1.0)

    def seg(xa, ya, xb, yb, half, colour):
        dx, dy = xb - xa, yb - ya
        L2 = dx * dx + dy * dy
        if L2 < 1e-12:
            return
        t = np.clip(((gx - xa) * dx + (gy - ya) * dy) / L2, 0.0, 1.0)
        dist = np.hypot(gx - (xa + t * dx), gy - (ya + t * dy))
        img[dist <= max(half, 0.75 * m)] = colour

    for wl in ws.walls:
        if wl.a not in ws.nodes or wl.b not in ws.nodes:
            continue
        (xa, ya), (xb, yb) = ws.nodes[wl.a], ws.nodes[wl.b]
        seg(xa, ya, xb, yb, wl.thickness / 2, (0.18, 0.20, 0.22, 1.0))
    for o in ws.openings:
        wl = next((w for w in ws.walls if w.id == o.wall), None)
        if wl is None or wl.a not in ws.nodes or wl.b not in ws.nodes:
            continue
        (xa, ya), (xb, yb) = ws.nodes[wl.a], ws.nodes[wl.b]
        L = math.hypot(xb - xa, yb - ya) or 1.0
        ux, uy = (xb - xa) / L, (yb - ya) / L
        a, b = o.at - o.width / 2, o.at + o.width / 2
        colour = (0.35, 0.60, 0.85, 1.0) if o.kind == "window" else (0.93, 0.55, 0.15, 1.0)
        seg(xa + ux * a, ya + uy * a, xa + ux * b, ya + uy * b, wl.thickness / 2 + m, colour)
    for c in ws.columns:
        seg(c.x, c.y, c.x + 1e-3, c.y, 0.25, (0.30, 0.32, 0.36, 1.0))
    return img


# ----------------------------------------------------------------------------------------------------------------------
# the file
# ----------------------------------------------------------------------------------------------------------------------

@dataclass
class Saved:
    kind: str
    name: str
    workshop: W.Workshop
    detail: str = "full"
    plan: dict | None = None            # the plan's choices (0619's FRPlan values) + "file": the name inside the zip
    plan_bytes: bytes = b""
    picture: bytes = b""
    source: dict = field(default_factory=dict)
    app: str = ""
    saved: str = ""
    more: dict = field(default_factory=dict)
    plan_lines: object = None           # task 0625a: a PDF page's line art, float32 (n, 4) – None for others


def _plan_name(name) -> bool:
    import os
    return (isinstance(name, str) and "/" not in name and "\\" not in name and "\0" not in name
            and name.lower().startswith("plan.") and os.path.splitext(name.lower())[1] in PLAN_EXTS)


def _check_size(name: str, size: int, limit: int) -> None:
    if size > limit:
        raise PresetError(f"'{name}' in this file is larger than a saved workshop may hold.")


def write(path: str, ws: W.Workshop, detail: str = "full", plan: dict | None = None, plan_bytes: bytes = b"",
          app: str = "", source: dict | None = None, picture: bool = True, plan_lines=None) -> str:
    """Write ``path`` (``.frsurr``) next to its place and move it over (a reader never sees half a file)."""
    import os
    import tempfile
    from . import lifting_pictures as LP
    if not path.lower().endswith(EXT):
        path += EXT
    if plan_bytes:
        name = plan.get("file") if isinstance(plan, dict) else None
        if not _plan_name(name):
            raise PresetError("The floor plan can only be kept as a picture or a DXF.")
        _check_size(name, len(plan_bytes), MAX_PLAN)
    data = {"format": FORMAT, "kind": KIND, "name": ws.name, "saved": time.strftime("%Y-%m-%d %H:%M"),
            "app": app, "detail": detail, "workshop": W.to_data(ws),
            "plan": plan if plan_bytes else None, "source": source or {}}
    folder = os.path.dirname(os.path.abspath(path)) or "."
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".frsurr-", suffix=".tmp", dir=folder)
    os.close(fd)
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
            raw = json.dumps(data, indent=1, ensure_ascii=False, sort_keys=True).encode("utf-8")
            _check_size(JSON_NAME, len(raw), MAX_JSON)
            zf.writestr(JSON_NAME, raw)
            if picture:
                png = LP.png_bytes(top_picture(ws))
                _check_size(PICTURE, len(png), MAX_PICTURE)
                zf.writestr(PICTURE, png, compress_type=zipfile.ZIP_STORED)
            if plan_bytes:
                zf.writestr(plan["file"], plan_bytes, compress_type=zipfile.ZIP_STORED
                            if not plan["file"].lower().endswith(".dxf") else zipfile.ZIP_DEFLATED)
                if plan_lines is not None and len(plan_lines):
                    lines = lines_bytes(plan_lines)
                    _check_size(PLAN_LINES, len(lines), MAX_PLAN)
                    zf.writestr(PLAN_LINES, lines)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    return path


def _damaged(base: str) -> PresetError:
    return PresetError(f"'{base}' is damaged: it cannot be read whole. Save the workshop again, or get a new copy of "
                       "the file.")


def _member(zf: zipfile.ZipFile, name: str, limit: int) -> bytes:
    try:
        info = zf.getinfo(name)
    except KeyError:
        return b""
    _check_size(name, info.file_size, limit)
    with zf.open(info) as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise PresetError(f"'{name}' in this file is larger than a saved workshop may hold.")
    return data


def read(path: str, with_plan: bool = True) -> Saved:
    """A saved workshop back; PresetError in words for anything that is not one (never a traceback)."""
    import os
    base = os.path.basename(path)
    try:
        zf = zipfile.ZipFile(path)
    except Exception:  # noqa: BLE001 - a damaged zip's own list raises struct.error, NotImplementedError … too
        raise PresetError(f"'{base}' is not a saved workshop (it cannot be opened as one).") from None
    with zf:
        try:
            raw = _member(zf, JSON_NAME, MAX_JSON)
            if not raw:
                raise PresetError(f"'{base}' is not a saved workshop: it holds no {JSON_NAME}.")
            try:
                data = json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError, RecursionError):
                raise PresetError(f"'{base}' is not a saved workshop: its settings cannot be read.") from None
            if not isinstance(data, dict):
                raise PresetError(f"'{base}' is not a saved workshop: its settings cannot be read.")
            fmt = data.get("format")
            if not isinstance(fmt, int) or isinstance(fmt, bool):
                raise PresetError(f"'{base}' is not a saved workshop: it has no format number.")
            if fmt > FORMAT:
                raise PresetError(f"'{base}' was saved by a newer Fresing Render ({data.get('app') or 'a later version'})"
                                  ": update the app to use it.")
            kind = data.get("kind")
            if kind not in KNOWN_KINDS:
                raise PresetError(f"'{base}' holds a kind of surroundings this version does not know "
                                  f"('{kind}'): update the app to use it." if isinstance(kind, str) else
                                  f"'{base}' is not a saved workshop.")
            try:
                ws = W.from_data(data.get("workshop"))
            except W.WorkshopError as e:
                raise PresetError(f"'{base}': {e}") from None
            plan = data.get("plan") if isinstance(data.get("plan"), dict) else None
            plan_bytes = b""
            if plan is not None:
                pf = plan.get("file")
                if not _plan_name(pf):
                    plan = None                       # a plan we do not know how to read: left out, said by the caller
                elif with_plan:
                    plan_bytes = _member(zf, pf, MAX_PLAN)
                    if not plan_bytes:                # it says it holds a plan, and that is gone
                        raise _damaged(base)
            lines = _lines_of(_member(zf, PLAN_LINES, MAX_PLAN)) if plan is not None and with_plan else None
            pic = _member(zf, PICTURE, MAX_PICTURE)
        except PresetError:
            raise
        except Exception:  # noqa: BLE001 - task 0834d: one wrong bit gives zlib.error, OSError, NotImplementedError,
            raise _damaged(base) from None            # EOFError, RuntimeError … as the zip and its parts are read
    det = data.get("detail") if data.get("detail") in ("simple", "full") else "full"
    known = {"format", "kind", "name", "saved", "app", "detail", "workshop", "plan", "source"}
    name = data.get("name") if isinstance(data.get("name"), str) else ""
    return Saved(kind, name or ws.name or os.path.splitext(base)[0], ws, det, plan, plan_bytes,
                 pic, data.get("source") if isinstance(data.get("source"), dict) else {},
                 str(data.get("app") or ""), str(data.get("saved") or ""),
                 {k: v for k, v in data.items() if k not in known}, lines)


def lines_bytes(lines) -> bytes:
    """A PDF page's line art as a ``.npy`` member (float32, (n, 4); at most ``MOST_LINES``)."""
    arr = np.ascontiguousarray(np.asarray(lines, np.float32).reshape(-1, 4)[:MOST_LINES])
    buf = io.BytesIO()
    np.save(buf, arr, allow_pickle=False)
    return buf.getvalue()


def _lines_of(raw: bytes):
    """The member back, or None when it is missing or not (n, 4) numbers (a plan then has no snapping lines – it is
    still a plan: never a refusal)."""
    if not raw:
        return None
    try:
        arr = np.load(io.BytesIO(raw), allow_pickle=False)
    except Exception:  # noqa: BLE001 - a damaged header may ask for more memory than there is
        return None
    if arr.dtype.kind != "f" or arr.ndim != 2 or arr.shape[1] != 4 or len(arr) > MOST_LINES \
            or not np.isfinite(arr).all():
        return None
    return arr.astype(np.float32, copy=False)


def text_of(ws: W.Workshop) -> str:
    """The project's own form of the settings (``maker_workshop.put``'s text) – for size measurements."""
    return json.dumps(W.to_data(ws), separators=(",", ":"), sort_keys=True)


def picture_bytes(path: str) -> bytes:
    """Only the picture of a saved workshop (a list's thumbnail): b"" when it has none or cannot be read."""
    try:
        with zipfile.ZipFile(path) as zf:
            return _member(zf, PICTURE, MAX_PICTURE)
    except Exception:  # noqa: BLE001 - a damaged file: no picture (``read`` says what is wrong with it)
        return b""


def read_bytes_io(data: bytes):        # tests: a zip in memory
    return zipfile.ZipFile(io.BytesIO(data))
