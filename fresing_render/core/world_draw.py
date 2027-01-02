"""The layer of changes written onto a freshly made place (task 1021a): what today's plain houses, streets and grounds of a real
place (``core/real_place.py``, task 0863c) can show of it. No Blender. Hand-over note: ``tasks/1021/WORLD-API.md``.

``write(laid, place)`` runs right after ``make()``, before ``place_fit.dress``: it changes the
place's own data – rooms, walls, openings, streets, paint, plant channels. Call ``Written.finish(ready)`` after fitting.
The report counts only rows that actually stood, with the ones the current makers cannot show in ``waits``.
"""

from __future__ import annotations

import math
import time
import zlib
from dataclasses import dataclass, field

import numpy as np

from . import real_shapes as P, world_plots
from . import real_tables as TB
from . import world_looks as WLK
from .world_names import SLOT_KINDS, WET_CELL, Piece
from .world_rules import EDGE, bay_at, wall_rows

LAYERS = {"broadleaf": ("woods", 1, "Trees"), "conifer": ("conifers", 2, "Conifers"), "bush": ("scrub", 3, "Bushes")}
FENCED = {"mesh": "mesh", "palisade": "palisade", "iron": "palisade"}          # what ``area_pieces.Fence`` can draw


@dataclass
class Written:
    """A pending write. Only finish(ready) reports done/waits, once per laid row."""
    done: dict = field(default_factory=dict)
    waits: dict = field(default_factory=dict)
    reasons: dict = field(default_factory=dict)  # row number -> why it waits
    things: list = field(default_factory=list)
    fences: list = field(default_factory=list)
    seconds: float = 0.0
    _place: object = field(default=None, repr=False)
    _laid: object = field(default=None, repr=False)
    _centres: dict = field(default_factory=dict, repr=False)
    _trees: dict = field(default_factory=dict, repr=False)
    _paint: dict = field(default_factory=dict, repr=False)
    _fronts: dict = field(default_factory=dict, repr=False)
    _openings: dict = field(default_factory=dict, repr=False)
    pattern_walls: set = field(default_factory=set)  # includes the blank bays of an explicit layout

    def finish(self, ready) -> Written:
        """Read the actual stamps, workshop and paint after place_fit.work_out, never a second make."""
        from .world_edits import title
        if ready.place is not self._place:
            raise ValueError("Finish the same place the changes were written to")
        self.done.clear()
        self.waits.clear()
        self.reasons.clear()
        laid = self._laid
        t, ws = ready.place.terrain, ready.place.workshop
        stamps = {st.id: st for st in t.stamps}
        rooms = {r.id: r for r in ws.rooms}
        walls = {frozenset((w.a, w.b)): w for w in ws.walls}
        openings = {o.id: vars(o) for o in ws.openings}
        fences = {q.name: q.fence for q in self.fences}
        things = {q.id: q for q in ready.things}
        standing = set(ready.extras.fence_sources.values())
        for no, row in laid.rows.items():
            if laid.states[no].state != "laid":
                continue
            name, f, to = row.piece, row.field, row.to
            p = laid.book.piece(name)
            ok = False
            if (name, f) in self._paint:
                indices, channels = self._paint[name, f]
                ok = len(indices) > 0
                for key, value in channels.items():
                    a = t.paint[key] if isinstance(key, int) else t.channels.get(key)
                    if a is None or not np.allclose(a.flat[indices], value):
                        ok = False
                        break
            elif f in world_plots.FIELDS:
                ok = world_plots.confirmed(row, self, ready, rooms, stamps, things)
            elif name in self._trees:
                th = things.get("plot:"+name)
                ok = th and th.shape[1] == self._trees[name][2] and th.high == self._trees[name][3]
            elif p is None:
                if f == "gone":
                    ok = name not in stamps and laid.piece(name) is None
                elif name in fences and name in ready.pieces and name in stamps:
                    st, want = stamps[name], fences[name]
                    ok = (st.style == want["style"] and st.height == want["height"] and list(map(list, st.points)) == want["points"]
                          and [list(g[:2]) for g in st.gates] == want["gates"])
            elif p.kind == "building":
                ok = self._building(row, p, rooms, walls, openings, stamps)
            elif p.kind == "street":
                road = stamps.get(p.refs["stamp"])
                if road is not None:
                    if f == "markings":
                        ok = p.refs.get("lines", True) and road.markings == to and (to == "none" or road.id in ready.ribbons)
                    elif f == "surface":
                        ok = road.slot == SLOT_KINDS.index(to)
            elif p.kind == "fence" and f == "gone":
                ok = p.thing in ready.extras.removed_fences and p.thing not in standing
            counts = self.done if ok else self.waits
            counts[f] = counts.get(f, 0) + 1
            if not ok:
                self.reasons[no] = f"{title(row, p)} – kept in the layer, not confirmed on the finished place"
        return self

    def _building(self, row, p, rooms, walls, openings, stamps):
        name, f, to = row.piece, row.field, row.to
        ids = p.refs["rooms"]
        if f == "gone":
            return all(k not in rooms and "bld " + k not in stamps for k in ids)
        if not all(k in rooms for k in ids):
            return False
        built = [rooms[k] for k in ids if rooms[k].roof != "open"]
        if not built:
            return False
        if f in ("storeys", "eaves"):
            height = self._laid.values(name)["eaves"] if f == "storeys" else to
            if f == "storeys" and round((height - .3) / p.refs["floor"]) != to:
                return False
            return all(r.eaves == height for r in built)
        if f == "roof":
            shape, same = WLK.ROOF_AS[to]
            return same and all(r.roof == shape for r in built)
        if f == "pitch":
            return all(r.roof != "flat" and r.pitch == to for r in built)
        if f in ("dormers", "gable_end"):
            from .world_edits import _wall_now
            wall = self._fronts.get((name, _wall_now(row, p)))
            return wall is not None and wall.more.get("front_" + f, 0) == to
        if f in ("shop", "windows"):
            from .world_edits import _wall_now
            side = _wall_now(row, p)
            actual = self._openings.get((name, side))
            if f == "windows" and self._laid.values(name).get("shop", {}).get(side):
                return False
            return actual is not None and (f != "shop" or to or side in self._laid.values(name).get("windows", {})) and all(openings.get(k) == v for k, v in actual.items())
        if f in ("walls", "roof_look", "number"):
            looks = {f: to}
            if f == "number":
                looks = {k: v for k, v in _another(p, self._laid.values(name), to).items()
                         if k not in self._laid.changed[name]}
            for key, look in looks.items():
                m, same = WLK.to_workshop(key, look)
                if not same or len(look.split()) > 2:
                    return False
                if key == "walls":
                    for k in ids:
                        ns = rooms[k].nodes
                        for a, b in zip(ns, ns[1:] + ns[:1]):
                            wall = walls.get(frozenset((a, b)))
                            if wall is None or wall.material != m:
                                return False
                elif any(r.roof_material != m for r in built):
                    return False
            return bool(looks)
        return False


def write(laid, place, plants: bool = True) -> Written:
    """Lays ``laid`` (``world_edits.lay``) onto ``place`` (``real_place.Place``, as ``make`` gave it). Once per place: a place that was
    written is made fresh before it is written again. ``plants`` False: the caller works the plants out again itself."""
    t0 = time.perf_counter()
    out = Written(_place=place, _laid=laid, things=list(laid.things), fences=list(laid.fences))
    t = place.terrain
    rects: list = []
    _buildings(laid, place, out, rects)
    if laid.plots:
        world_plots.build(laid, place, out, rects)
    _streets(laid, place, out, rects)
    _grounds(laid, place, out, rects)
    _fences(laid, place, out, rects)
    if laid.plots or out._trees or any(f == "ground" for _, f in out._paint):
        place.raw.world_write = out
    if rects:
        t.refresh_areas(rects)
        if plants and not place.scatter.deferred:
            tiles = set()
            for r in rects:
                win = t.window(*r, pad=2)
                if win is not None:
                    tiles |= t._tiles_of(win)
            place.scatter.update(t, tiles)
    out.seconds = round(time.perf_counter() - t0, 3)
    return out


# ---------------------------------------------------------------------------------------------------------- buildings

def _buildings(laid, place, out: Written, rects: list) -> None:
    from . import workshop as W, workshop_site as S
    ws, t = place.workshop, place.terrain
    names = [n for n in laid.changed if n.startswith("building/") and laid.book.pieces.get(n) is not None]
    gone = [n for n in laid.gone if n.startswith("building/") and n in laid.book.pieces]
    if not names and not gone:
        return
    rooms = {r.id: r for r in ws.rooms}
    walls: dict = {}
    for w in ws.walls:
        walls.setdefault(frozenset((w.a, w.b)), []).append(w)
    if gone:
        off = {r for n in gone for r in laid.book.pieces[n].refs["rooms"]}
        nodes = {k for r in off if r in rooms for k in rooms[r].nodes}
        lost = {w.id for w in ws.walls if w.a in nodes or w.b in nodes}
        # Gardens, drives and detailed fronts use these same rooms after fitting.
        place.raw.houses = [h for h in place.raw.houses if h.id not in off]
        place.counts["buildings"] = len(place.raw.houses)
        ws.rooms = [r for r in ws.rooms if r.id not in off]
        ws.walls = [w for w in ws.walls if w.id not in lost]
        ws.openings = [o for o in ws.openings if o.wall not in lost]
        for k in nodes:
            ws.nodes.pop(k, None)
        keep = []
        for st in t.stamps:
            if st.KIND == "building" and st.id[4:] in off:
                rects += st.areas()
            else:
                keep.append(st)
        t.stamps = keep
    free = _free_ids(ws)
    doors = False
    for n in names:
        if n in laid.gone:
            continue
        p, v = laid.book.pieces[n], laid.changed[n]
        now = laid.values(n)
        mine = [rooms[r] for r in p.refs["rooms"] if r in rooms]
        if not mine:
            continue
        built = [r for r in mine if r.roof != "open"]
        if "eaves" in v:
            for r in mine:
                r.eaves = float(min(max(v["eaves"], W.EAVES_RANGE[0]), W.EAVES_RANGE[1]))
        if "roof" in v:
            shape, _ = WLK.ROOF_AS[v["roof"]]
            for r in built:
                r.roof = shape
        if v.get("pitch") is not None:
            for r in built:
                lo, hi = W.PITCH_RANGE.get(r.roof, (0.0, 60.0))
                r.pitch = float(min(max(v["pitch"], lo), hi))
        number = v.get("number")
        looks = {k: v[k] for k in ("walls", "roof_look") if k in v}
        if number is not None:
            other = _another(p, now, number)
            looks = {**{k: q for k, q in other.items() if q}, **looks}
        if looks.get("walls"):
            m, _ = WLK.to_workshop("walls", looks["walls"])
            for r in mine:
                for a, b in zip(r.nodes, r.nodes[1:] + r.nodes[:1]):
                    for w in walls.get(frozenset((a, b)), ()):
                        w.material = m
        if looks.get("roof_look"):
            m, _ = WLK.to_workshop("roof_look", looks["roof_look"])
            for r in built:
                r.roof_material = m
        for side in set(v.get("dormers", {})) | set(v.get("gable_end", {})):
            if len(built) != 1:
                continue
            r = built[0]
            _, _, a, b = next(w for w in p.walls if w[0] == side)
            for i, j in zip(r.nodes, r.nodes[1:] + r.nodes[:1]):
                if min(math.dist(ws.nodes[i], a) + math.dist(ws.nodes[j], b),
                       math.dist(ws.nodes[j], a) + math.dist(ws.nodes[i], b)) > .10:
                    continue
                count = v.get("dormers", {}).get(side, 0)
                peak = v.get("gable_end", {}).get(side, False)
                if (count or peak) and (r.roof != "pitched" or math.dist(a, b) < 1.8*count):
                    continue
                for w in walls.get(frozenset((i, j)), ()):
                    if r.roof == "pitched" and (count or side in v.get("gable_end", {})):
                        r.ridge = math.degrees(math.atan2(b[1]-a[1], b[0]-a[0])) + (90 if peak else 0)
                    w.more.update(front_gable_end=peak, front_dormers=0 if peak else count)
                    out._fronts[p.name, side] = w
        rows = wall_rows(p, v)
        if rows:
            _windows(ws, walls, mine, p, now, rows, free, out)
            doors = True
    if doors:                                              # a door has its own piece of ground: the buildings' stamps know their doors
        now = S.site_stamps(ws, t.step)
        for k, st in enumerate(t.stamps):
            new = now.get(st.id) if st.KIND == "building" else None
            if new is not None and new.to_data() != st.to_data():
                rects += [*st.areas(), *new.areas()]
                t.stamps[k] = new
                new.on_ground(t)                               # (it leaves the streets' own strip alone: task 0834i)


def _free_ids(ws):
    """New opening ids "o1", "o2" …, none used yet."""
    used = {o.id for o in ws.openings}
    n = 0
    while True:
        n += 1
        if f"o{n}" not in used:
            yield f"o{n}"


def _another(p: Piece, now: dict, number: int) -> dict:
    """Walls and a roof for a house made again with another number – from the same usual ones as ``place_fit.dress``."""
    from . import place_fit as F
    pick = zlib.crc32(f"{number} {p.name}".encode()) >> 8
    if now.get("roof") != "flat" and now.get("pitch", 0.0) >= 25.0:
        wall, roof = F.HOMES[pick % len(F.HOMES)]
        return {"walls": WLK.from_workshop("walls", wall), "roof_look": WLK.from_workshop("roof_look", roof)}
    if p.area < 45.0 or p.refs.get("round") or p.area >= 1200.0:
        return {}
    return {"walls": WLK.from_workshop("walls", F.FLATS[pick % len(F.FLATS)])}


def _opening(c: str, bay: float, h: float) -> tuple | None:
    """(kind, width, height, sill) of a letter in a bay ``bay`` m wide on a storey ``h`` m high; None = blank."""
    k = {"W": ("window", min(1.3, 0.62 * bay), min(1.4, 0.55 * h), 0.9), "D": ("door", min(1.0, 0.8 * bay), 2.1, 0.0),
         "X": ("door", min(0.95, 0.8 * bay), 2.05, 0.0), "S": ("window", min(0.86 * bay, 6.0), min(2.3, h - 0.7), 0.35),
         "G": ("roller", min(0.86 * bay, 5.0), min(h - 0.4, 4.2), 0.0), "B": ("window", min(1.1, 0.7 * bay), min(2.15, h - 0.4), 0.05),
         "A": ("window", min(1.0, 0.7 * bay), min(2.15, h - 0.4), 0.05), "C": ("window", min(1.0, 0.6 * bay), min(1.6, 0.6 * h), 0.6),
         "H": ("window", min(1.0, 0.6 * bay), min(2.6, h - 0.8), 0.45), "O": ("window", min(0.86 * bay, 6.0), h - 0.6, 0.1),
         "L": ("window", min(1.2, 0.6 * bay), 0.6, 1.5), "N": ("window", min(0.55, 0.5 * bay), 0.55, 1.4)}.get(c)
    return k


def _windows(ws, walls: dict, rooms: list, p: Piece, now: dict, rows: dict, free, out: Written) -> None:
    """The rows of letters of some walls as openings: even bays along the wall, seen from outside from left to right."""
    from . import workshop as W
    sides = []
    for r in rooms:
        for a, b in zip(r.nodes, r.nodes[1:] + r.nodes[:1]):
            for w in walls.get(frozenset((a, b)), ()):
                sides.append((w, np.array(ws.nodes[w.a], float), np.array(ws.nodes[w.b], float)))
    n = max(int(now.get("storeys", 1)), 1)
    eaves = min(r.eaves for r in rooms)
    h = max((eaves - 0.3) / n, 1.8)
    faces = {w[0]: (np.array(w[2]), np.array(w[3])) for w in p.walls}
    for wall, lines in rows.items():
        if wall not in faces:
            continue
        a, b = faces[wall]
        L = float(np.hypot(*(b - a)))
        d = (b - a) / L
        on = []                                            # the workshop's walls on this side: (wall, from, to, the same way round)
        for w, q0, q1 in sides:
            u0, u1 = float((q0 - a) @ d), float((q1 - a) @ d)
            off = max(abs(float((q - a) @ (d[1], -d[0]))) for q in (q0, q1))
            if off < 0.35 and min(u0, u1) > -0.05 and max(u0, u1) < L + 0.05 and abs(u1 - u0) > 0.05 and w.id not in [e[0].id for e in on]:
                on.append((w, u0, u1))
        for w, _, _ in on:
            w.more.pop("place_bays", None)
            w.more["front_openings"] = True
        mine = {w.id for w, _u0, _u1 in on}
        out.pattern_walls.update(mine)
        ws.openings = [o for o in ws.openings if o.wall not in mine]
        lines = list(lines) + [lines[-1].translate({ord(c): "W" for c in "DXSG"})] * max(n - len(lines), 0) if len(lines) > 1 or n == 1 else \
            [lines[0]] + [lines[0].translate({ord(c): "W" for c in "DXSG"})] * (n - 1)
        start = len(ws.openings)
        for s, row in enumerate(lines[:n]):
            bay = (L - 2 * EDGE) / len(row)
            for k, c in enumerate(row):
                o = _opening(c, bay, h)
                if o is None:
                    continue
                kind, w_, high, sill = o
                u = bay_at(k, len(row), L)
                z = s * h + sill
                high = min(high, eaves - 0.25 - z)
                if high < 0.4 or w_ < 0.4:
                    continue
                for w, u0, u1 in on:
                    lo, hi = min(u0, u1), max(u0, u1)
                    if lo + EDGE * 0.6 + w_ / 2 <= u <= hi - EDGE * 0.6 - w_ / 2 or len(on) == 1:
                        ws.openings.append(W.Opening(next(free), w.id, round(abs(u - u0), 3), round(w_, 3), round(high, 3), round(z, 3), kind))
                        break
        made = ws.openings[start:]
        if on and len(lines) == n and len(made) == sum(c != "-" for line in lines for c in line):
            out._openings[p.name, wall] = {o.id: dict(vars(o)) for o in made}


# ------------------------------------------------------------------------------------------------------------- streets

def _streets(laid, place, out: Written, rects: list) -> None:
    names = [n for n in laid.changed if n.startswith("street/")]
    if not names:
        return
    from . import terrain as T
    of = {st.id: st for st in place.terrain.stamps if st.KIND == "road"}
    for n in names:
        p, v = laid.book.pieces[n], laid.changed[n]
        r = of.get(p.refs["stamp"])
        if r is None:
            continue
        if "surface" in v:
            r.slot = SLOT_KINDS.index(v["surface"])
        if "markings" in v:
            r.markings = v["markings"]
            r._world_markings = True
        if "surface" in v or "markings" in v:
            T._checked(r)
            rects += r.areas()


# -------------------------------------------------------------------------------------------------- ground and plants

def _top_of(book, g: P.Grid) -> tuple:
    """For every point of the ground the number of the map's area that lies on top there (0 = none), as the place was painted."""
    items = [p for p in book.pieces.values() if p.kind in ("ground", "yard", "trees") and not p.refs.get("row")]
    items.sort(key=lambda p: (p.refs.get("what") not in TB.UNDER, -p.area, p.thing))
    top = np.zeros(g.shape, np.int32)
    for k, p in enumerate(items):
        rs, cs, m = P.fill(g, p.shape)
        top[rs, cs][m] = k + 1
    return top, {p.name: k + 1 for k, p in enumerate(items)}


def _dry(book, g: P.Grid):
    if book.wet is None or not book.wet.any():
        return np.ones(g.shape, bool)
    k = max(int(round(WET_CELL / g.step)), 1)
    return ~np.repeat(np.repeat(book.wet, k, 0), k, 1)[:g.shape[0], :g.shape[1]]


def _own_ground(p: Piece) -> set:
    what = p.refs.get("what", "")
    row = TB.LAND.get(what)
    shares = {k for f in TB.FIELDS for k in f} if what == "farmland" else set(row[0]) if row and row[0] else set()
    return shares | {p.values.get("ground", "grass")}


def _grounds(laid, place, out: Written, rects: list) -> None:
    from . import terrain as T
    t, book = place.terrain, laid.book
    g = P.Grid.of(t)
    areas = [n for n in laid.changed if n.partition("/")[0] in ("ground", "yard", "trees") and n in book.pieces]
    trees = [n for n, v in laid.changed.items() if n.startswith("tree/") and
             (n in laid.gone or "height" in v or "plants" in v)]
    top = marks = dry = None
    for n in areas:
        p, v = book.pieces[n], laid.changed[n]
        gone = n in laid.gone
        if p.refs.get("row"):
            if gone:
                rects += _clear_line(t, place, p.shape[0], ("trees",), 6.0)
            continue
        if top is None:
            top, marks = _top_of(book, g)
            dry = _dry(book, g)
        mask = top == marks[n]
        if not mask.any():
            continue
        x0, y0, x1, y1 = p.bounds()
        rects.append((x0, y0, x1, y1))
        shares = None
        if "ground" in v:
            shares = {v["ground"]: 1.0}
        elif "number" in v and p.refs.get("what") == "farmland":
            shares = TB.FIELDS[v["number"] % len(TB.FIELDS)]
        if shares:
            own = np.zeros(t.shape, np.float32)
            for k in _own_ground(p):
                own += t.paint[SLOT_KINDS.index(k)]
            m = mask & (own >= 0.6)
            for k in range(T.SLOTS):
                t.paint[k][m] = 0.0
            for k, s in shares.items():
                t.paint[SLOT_KINDS.index(k)][m] = s
            key = "ground" if "ground" in v else "number"
            out._paint[n, key] = np.flatnonzero(m), {SLOT_KINDS.index(k): s for k, s in shares.items()}
        if gone or "plants" in v or "density" in v:
            now = laid.values(n)
            sort = now.get("plants", "broadleaf")
            much = 0.0 if gone else float(now.get("density", 1.0 if p.kind == "trees" else 0.3))
            m = mask & dry
            expected = {}
            for lid in ("woods", "conifers", "scrub"):
                if "s_" + lid in t.channels:
                    t.channels["s_" + lid][m] = 0.0
                    expected["s_" + lid] = 0.0
            if much > 0.0:
                value = T.snap_channel(np.array([much]))[0]
                _layer(t, place, sort)[m] = value
                expected["s_" + LAYERS[sort][0]] = value
            cells = np.flatnonzero(m)
            for f in ("gone", "plants", "density"):
                if f in v and expected and (f != "plants" or much > 0):
                    out._paint[n, f] = cells, expected
    for n in trees:
        p = book.piece(n)
        if p is not None and (r := _clear_tree(t, place, book, p, out)):
            rects.append(r)
            if n not in laid.gone:
                now = laid.values(n)
                kind = now["plants"]
                from .scatter import KINDS
                out._trees[n] = (r[0]+2, r[1]+2, kind, now.get("height", KINDS[kind].height))


def _layer(t, place, sort: str):
    from . import scatter as S
    lid, seed, name = LAYERS[sort]
    if place.scatter.layer(lid) is None:
        place.scatter.layers.append(S.Layer(lid, sort, seed=seed, name=name))
        place.scatter.tiles[lid] = {}
    return t.channel("s_" + lid)


def _clear_line(t, place, q, layers, reach: float) -> list:
    g = P.Grid.of(t)
    near = np.isfinite(P.near(g, q[:-1], q[1:], reach))
    for lid in layers:
        if "s_" + lid in t.channels:
            t.channels["s_" + lid][near] = 0.0
    lo, hi = q.min(0) - reach, q.max(0) + reach
    return [(float(lo[0]), float(lo[1]), float(hi[0]), float(hi[1]))]


def _clear_tree(t, place, book, p: Piece, out: Written):
    """One tree away: the plant that stands for it (a tree of the map stands on the plant grid's nearest free place)."""
    x, y = p.at
    lid = p.refs.get("layer")
    if lid is None:
        cell = place.raw.tree_cells.get(p.thing)
        if cell is None:
            return None
        lid, (x, y) = "trees", cell
    ch = t.channels.get("s_" + lid)
    if ch is None:
        return None
    j, i = int((y - t.origin[1]) / t.step), int((x - t.origin[0]) / t.step)
    rows = np.arange(max(j, 0), min(j+2, ch.shape[0]))
    cols = np.arange(max(i, 0), min(i+2, ch.shape[1]))
    cells = (rows[:, None] * ch.shape[1] + cols).ravel()
    if not ch.flat[cells].any():
        return None
    out._paint[p.name, "gone"] = cells, {"s_" + lid: 0.}
    ch.flat[cells] = 0.
    return x - 2, y - 2, x + 2, y + 2


# -------------------------------------------------------------------------------------------------------------- fences

def _fences(laid, place, out: Written, rects: list) -> None:
    from . import area_pieces as A, terrain as T
    t = place.terrain
    for n in laid.gone:
        p = laid.book.pieces.get(n)
        if p is not None and p.kind == "fence":
            # 1015a builds a barrier, not a row of scrub. Leave nearby bushes alone.
            place.raw.removed_fences.add(p.thing)
    for q in laid.fences:
        f = q.fence
        if f["style"] in FENCED:
            st = A.Fence(points=tuple(map(tuple, f["points"])), style=FENCED[f["style"]], height=max(f["height"], 0.5),
                         gates=tuple((s, w, "swing" if w <= 6 else "slide", 0.0) for s, w in f["gates"]), id=q.name)
            try:
                T._checked(st)
            except T.TerrainError:
                continue
            t.stamps.append(st)
            st.on_ground(t)
            rects += st.areas()
        elif f["style"] == "hedge":
            from .world_rules import _open_at
            a, b = _open_at(np.array(f["points"], float), f["gates"])
            if not len(a):
                continue
            near = np.isfinite(P.near(P.Grid.of(t), a, b, max(1.0, 0.75 * t.step)))
            ch = _layer(t, place, "bush")
            ch[near] = 1.0
            rects.append((*(np.minimum(a, b).min(0) - 2).tolist(), *(np.maximum(a, b).max(0) + 2).tolist()))


__all__ = ["Written", "write"]
