"""Many buildings in one workshop, quick (task 0820c). No Blender.

A change of one hall among 200 used to work out all 200 again, several times. Here a workshop is seen as its **pieces** –
walls that hang together, with their rooms and openings – and a change is worked out on a small workshop of the pieces it
touched and those round them (``NEAR``), never on the whole. The answer is the same, part for part (``tests/test_workshop_far.py``
compares every kind of change with the long way).

- ``Site(ws)`` = which corner, wall, room and opening belongs to which piece, and each piece's box; ``Site.sub(pieces)`` = the
  small workshop.
- ``change(old, new, …)`` -> ``Change``: the parts to make again, the parts that came and went, the problems that came and went;
  None = take the long way (few buildings, or something the whole site shares was changed).
- ``MANY`` buildings make a site: below it nothing here is used, so a small workshop is worked out exactly as before.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import workshop as W
from .floor_wear import MANY

NEAR = 15.0             # m: what lies nearer than this to a changed piece is worked out with it (roofs in roofs, aprons, docks)
OF_WALL = ("wall", "flashings", "rails")
OF_ROOM = ("floor", "roof", "trim", "columns", "lamps", "steel", "solar")
OF_OPENING = ("opening", "apron", "canopy", "dock", "steps")
SHARED = ("columns", "markings")        # one part for the whole workshop


def _grown(b, d: float) -> tuple:
    return (b[0] - d, b[1] - d, b[2] + d, b[3] + d)


def _meet(a, b) -> bool:
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def _box_of(points) -> tuple | None:
    pts = [p for p in (W._place(q) for q in points) if p is not None]
    if not pts:
        return None
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


@dataclass
class Piece:
    nodes: set = field(default_factory=set)
    walls: list = field(default_factory=list)
    rooms: list = field(default_factory=list)
    openings: list = field(default_factory=list)
    box: tuple = (0.0, 0.0, 0.0, 0.0)


class Site:
    """The pieces of a workshop. ``odd``: two things share a name – then nobody takes the short way."""

    def __init__(self, ws: W.Workshop):
        self.ws = ws
        up = {k: k for k in ws.nodes}

        def find(k):
            while up[k] != k:
                up[k] = up[up[k]]
                k = up[k]
            return k
        for w in ws.walls:
            if w.a in up and w.b in up:
                a, b = find(w.a), find(w.b)
                if a != b:
                    up[b] = a
        self.pieces: dict = {}
        self.of: dict = {}                            # (what, id) -> its piece's key
        self.of_node = of_node = {}
        self.loose: list = []                         # rooms and openings that hang on nothing
        for k in ws.nodes:
            r = of_node[k] = find(k)
            self.pieces.setdefault(r, Piece()).nodes.add(k)
        for w in ws.walls:
            self._put("walls", w, of_node.get(w.a) if w.b in up else None)
        walls = self.of
        for r in ws.rooms:
            self._put("rooms", r, next((of_node[k] for k in r.nodes if k in of_node), None))
        for o in ws.openings:
            self._put("openings", o, walls.get(("walls", o.wall)))
        for p in self.pieces.values():
            box = _box_of(ws.nodes[k] for k in p.nodes) or (0.0, 0.0, 0.0, 0.0)
            out = 0.0
            for w in p.walls:                         # a curved wall reaches past its corners
                if W._is_num(w.bulge) and w.bulge:
                    a, b = W._place(ws.nodes[w.a]), W._place(ws.nodes[w.b])
                    if a and b:
                        out = max(out, abs(w.bulge) * (abs(a[0] - b[0]) + abs(a[1] - b[1])))
            p.box = _grown(box, out)
        self.odd = len(self.of) != len(ws.walls) + len(ws.rooms) + len(ws.openings)

    def _put(self, what: str, x, key) -> None:
        self.of[(what, x.id)] = key
        if key is None:
            self.loose.append(x)
        else:
            getattr(self.pieces[key], what).append(x)

    @property
    def many(self) -> bool:
        return not self.odd and sum(1 for p in self.pieces.values() if p.rooms) >= MANY

    def near(self, boxes, d: float) -> set:
        boxes = [_grown(b, d) for b in boxes]
        return {k for k, p in self.pieces.items() if any(_meet(p.box, b) for b in boxes)}

    def sub(self, keys) -> W.Workshop:
        """The workshop of these pieces only (the same objects, in the same order: read it, never change it)."""
        ws = self.ws
        ps = [self.pieces[k] for k in self.pieces if k in keys]
        nodes = set().union(*(p.nodes for p in ps)) if ps else set()
        ids = {id(x) for p in ps for lst in (p.walls, p.rooms, p.openings) for x in lst} | {id(x) for x in self.loose}
        boxes = [_grown(p.box, 1.0) for p in ps]

        def here(d) -> bool:
            """A mezzanine, marking or yard of these pieces (one that cannot be read comes along: its problem is the same)."""
            if not isinstance(d, dict):
                return True
            pts = d.get("points")
            try:
                b = _box_of(pts) if pts is not None else _box_of([(d.get("x"), d.get("y"))])
            except TypeError:
                return True
            return b is None or any(_meet(b, q) for q in boxes)

        def some(lst):
            return [d for d in lst if here(d)] if isinstance(lst, list) else lst
        return W.Workshop(name=ws.name, nodes={k: p for k, p in ws.nodes.items() if k in nodes},
                          walls=[w for w in ws.walls if id(w) in ids], rooms=[r for r in ws.rooms if id(r) in ids],
                          openings=[o for o in ws.openings if id(o) in ids],
                          columns=[c for c in ws.columns if W._wrong(c) or any(_meet((c.x, c.y, c.x, c.y), q) for q in boxes)],
                          mezzanines=some(ws.mezzanines), cranes=[], markings=some(ws.markings), yards=some(ws.yards),
                          weather=ws.weather, more=ws.more)

    def owner(self, part: str):
        """The piece a part belongs to (None: the whole workshop's, or nobody's)."""
        head, _sp, rest = part.partition(" ")
        if head in OF_WALL:
            return self.of.get(("walls", rest))
        if head == "node":
            return self.of_node.get(rest)
        if head in OF_ROOM and rest:
            key = self.of.get(("rooms", rest))
            if key is None and rest.startswith("r:"):  # a face without a room of its own yet: named after its corners
                key = next((self.of_node[k] for k in rest[2:].split("+") if k in self.of_node), None)
            return key
        if head in OF_OPENING:
            return self.of.get(("openings", rest.partition(" ")[0] if head == "opening" else rest))
        if head == "mezzanine" and isinstance(self.ws.mezzanines, list):
            m = next((d for d in self.ws.mezzanines if isinstance(d, dict) and d.get("id") == rest), {})
            box = _box_of([(m.get("x"), m.get("y"))])
            return next((k for k, p in self.pieces.items() if box and _meet(p.box, box)), None)
        return None


def _differ(a: list, b: list) -> tuple:
    """The things of two lists that are not the same in both: (those of a, those of b)."""
    if len(a) == len(b) and all(map(lambda x, y: x is y or x == y, a, b)):
        return [], []
    A, B = {x.id: x for x in a}, {x.id: x for x in b}
    return [x for x in a if B.get(x.id) != x], [x for x in b if A.get(x.id) != x]


@dataclass
class Change:
    was: Site
    now: Site
    before: W.Workshop          # the small workshop, before …
    after: W.Workshop           # … and after the change
    names: set                  # parts to make again
    shared: set                 # … those of them the whole workshop has to be asked for
    gone: set                   # parts that are no longer there
    new: set                    # parts that were not there
    mine_was: set               # the pieces touched (keys of ``was`` …
    mine: set                   # … and of ``now``)
    boxes: list                 # where the touched pieces stood and stand
    here_was: set               # every part of the touched pieces and of what stands in or against them: before …
    here: set                   # … and after

    def rooms(self, now: bool = True) -> set:
        """The ids of the touched pieces' rooms."""
        site, mine = (self.now, self.mine) if now else (self.was, self.mine_was)
        return {r.id for k in mine for r in site.pieces[k].rooms}

    def problems(self, kept: list, check=W.check) -> list:
        """The whole workshop's problems after the change from those before it."""
        a, b = check(self.before), check(self.after)
        out = list(kept)
        for p in a:
            if p in b:
                continue
            if p in out:
                out.remove(p)
        return out + [p for p in b if p not in a]


def change(was: Site, now: Site, detail: str = "full", extra=(), levels=(), **which) -> Change | None:
    """What a change of ``was.ws`` into ``now.ws`` means for the parts, worked out on the pieces it touched; None = the
    long way. ``which`` = ``workshop.changes``' keywords, ``levels`` = room ids whose building changed its level too,
    ``extra`` = parts to make again besides."""
    old, new = was.ws, now.ws
    if not was.many or not now.many or old.weather != new.weather or old.more != new.more or old.columns != new.columns or \
            old.mezzanines != new.mezzanines or old.markings != new.markings:
        return None
    if set(which) - {"node", "wall", "room", "opening", "level", "yard"}:
        return None
    mine_was, mine = set(), set()
    for k, p in old.nodes.items():
        q = new.nodes.get(k)
        if q != p:
            mine_was.add(was.of_node[k])
            if q is not None:
                mine.add(now.of_node[k])
    mine |= {now.of_node[k] for k in new.nodes if k not in old.nodes}
    for what in ("walls", "rooms", "openings"):
        a, b = _differ(getattr(old, what), getattr(new, what))
        mine_was |= {was.of[(what, x.id)] for x in a}
        mine |= {now.of[(what, x.id)] for x in b}
    asked = [(w, which[k]) for k, w in (("wall", "walls"), ("room", "rooms"), ("level", "rooms"), ("opening", "openings"))
             if which.get(k) is not None] + [("rooms", r) for r in levels]
    for key in asked:
        mine_was.add(was.of.get(key))
        mine.add(now.of.get(key))
    if which.get("node") is not None:
        mine_was.add(was.of_node.get(which["node"]))
        mine.add(now.of_node.get(which["node"]))
    if None in mine and None in mine_was and not (mine - {None}):
        return None                                   # it hangs on nothing: the long way finds it
    mine_was.discard(None)
    mine.discard(None)
    # the same pieces on both sides: what a touched piece was, is, and what it shares corners with now
    both = {k for p in mine for k in now.pieces[p].nodes} | {k for p in mine_was for k in was.pieces[p].nodes}
    mine_was |= {was.of_node[k] for k in both if k in was.of_node}
    mine |= {now.of_node[k] for k in both if k in now.of_node}
    boxes = [was.pieces[k].box for k in mine_was] + [now.pieces[k].box for k in mine]
    if not boxes:
        return None
    ring_was, ring = was.near(boxes, NEAR), now.near(boxes, NEAR)
    ring_was = was.near([was.pieces[k].box for k in ring_was], NEAR)
    ring = now.near([now.pieces[k].box for k in ring], NEAR)
    if len(ring) * 2 > len(now.pieces) and len(ring) > 2 * MANY:
        return None
    # one building nobody touched comes along, so the small workshop never looks like one without a room
    k = next((next(iter(p.nodes)) for q, p in now.pieces.items() if q not in ring and p.rooms), None)
    if k is not None and k in was.of_node:
        ring, ring_was = ring | {now.of_node[k]}, ring_was | {was.of_node[k]}
    a, b = was.sub(ring_was), now.sub(ring)
    close_was, close = was.near(boxes, 0.5), now.near(boxes, 0.5)          # … and what stands in or against them
    topo = W.topology(a)
    names = W.changes(b, detail=detail, was=topo, **which)
    for rid in levels:
        names |= W.changes(b, detail=detail, was=topo, level=rid)
    n0, n1 = set(W.part_names(a, detail)), set(W.part_names(b, detail))
    ok_was = {n for n in n0 if was.owner(n) in close_was}
    ok = {n for n in n1 if now.owner(n) in close}
    shared = {n for n in names if n in SHARED}
    names &= ok
    yards = {n for n in (n0 | n1 | set(extra)) if n.startswith("yard ")}
    if yards or old.yards != new.yards:
        had = {f"yard {y.get('id')}": y for y in old.yards if isinstance(y, dict)}
        has = {f"yard {y.get('id')}": y for y in new.yards if isinstance(y, dict)}
        if set(had) != set(has):
            return None
        reach = [_grown(q, 1.0) for q in boxes]
        for n, y in has.items():
            box = _box_of(y.get("points") or ())
            if had[n] != y or (n in yards and box is not None and any(_meet(box, q) for q in reach)):
                shared.add(n)
    if which.get("yard") is not None:
        shared.add(f"yard {which['yard']}")
    return Change(was, now, a, b, names, shared, ok_was - ok, ok - ok_was, mine_was, mine, boxes, ok_was, ok)
