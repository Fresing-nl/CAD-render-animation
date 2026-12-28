"""Generated halls on a site (task 0860b): several workshops made by ``core/workshop_gen`` stand in ONE ``Workshop`` (the
maker keeps one), each with its own number. Pure Python, no Blender. The generator's rules are not touched: a hall is
taken out of the site as the workshop the generator knows (``pull``), worked on there, and put back (``put``).

    for h in halls(ws): …           the generated halls that stand (``Hall``: its record, its building)
    sub, rest = pull(ws, h)         the hall alone, with the generator's own ids; the site without it
    ws, h = put(rest, made.ws)      the site with a generated hall in it (refused in words where another building stands)
    changed(sub)                    (the groups changed by hand, their words: "moved a door", "added a room")
    round_machine / keep_round      the hall moved so that its free floor lies under the machine

**What is kept** (choices only). The first hall is as the generator wrote it: ``ws.more["generated"]``, its own ids. Each
further one is a row in ``ws.more["halls"]``: ``{"generated": the record, "ids": {the generator's id: the id here}}`` –
two halls cannot both have a wall "wAB". The loose things of all of them are one list, ``ws.more["things"]``.
"""

from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field

from . import site_move as M
from . import workshop as W
from . import workshop_gen as G
from . import workshop_presets as P
from . import workshop_site as S

KEY = "halls"
LISTS = ("mezzanines", "markings", "cranes")
GAP = 12.0                         # m between a new hall and the buildings there


class HallError(W.WorkshopError):
    """Something a generated hall cannot do here, in a sentence."""


@dataclass
class Hall:
    rec: dict                      # as ``workshop_gen.record``
    building: S.Building
    ids: dict = field(default_factory=dict)      # {the generator's id: the id here}; empty = the same
    row: int = -1                  # its place in ``more["halls"]``, -1 = ``more["generated"]``

    @property
    def id(self) -> str:
        return self.building.id


def _rows(ws: W.Workshop) -> list:
    got = ws.more.get(KEY) if isinstance(ws.more, dict) else None
    return got if isinstance(got, list) else []


def _things(ws: W.Workshop) -> list:
    got = ws.more.get(G.THINGS_KEY) if isinstance(ws.more, dict) else None
    return got if isinstance(got, list) else []


def _record(g) -> dict | None:
    return G.record(W.Workshop(more={G.KEY: g}))


WALLS = ("wAB", "wBC", "wCD", "wDA")            # the generator's names of the hall's own walls


def _home(bs: list, ids: dict, taken: set) -> S.Building | None:
    """The building that has most of the hall's own walls (one may have been taken out by hand)."""
    mine = {ids.get(k, "" if ids else k) for k in WALLS}
    best = max(bs, key=lambda b: len(mine & set(b.walls)), default=None)
    return best if best is not None and mine & set(best.walls) and best.id not in taken else None


def halls(ws: W.Workshop | None, buildings: list | None = None) -> list:
    """The generated halls that stand. A record whose hall was removed, or that cannot be read, is left out."""
    if ws is None or (G.KEY not in ws.more and not _rows(ws)):
        return []
    bs = S.buildings(ws) if buildings is None else buildings
    out, taken = [], set()
    first = G.record(ws)
    if first is not None:
        b = _home(bs, {}, taken)
        if b is not None:
            out.append(Hall(first, b))
            taken.add(b.id)
    for i, row in enumerate(_rows(ws)):
        ids = row.get("ids") if isinstance(row, dict) else None
        if not isinstance(ids, dict) or not all(isinstance(v, str) for v in ids.values()):
            continue
        rec = _record(row.get("generated"))
        b = _home(bs, ids, taken) if rec is not None and ids else None
        if b is not None:
            out.append(Hall(rec, b, dict(ids), i))
            taken.add(b.id)
    return out


def hall_of(ws: W.Workshop | None, bid: str) -> Hall | None:
    return next((h for h in halls(ws) if h.id == bid), None)


# ----------------------------------------------------------------------------------------------------------------------
# out of the site and back
# ----------------------------------------------------------------------------------------------------------------------

def _holds(b: S.Building, x, y) -> bool:
    return G._is_num(x) and G._is_num(y) and any(W._point_in(p, x, y) for p in b.polys)


def _crane_in(b: S.Building, c: dict) -> bool:
    """Whether a crane is the building's: in one of its rooms, on one of its walls, or (task 0626b) standing in it."""
    from . import workshop_stands as STANDS
    if c.get("room"):
        return c["room"] in b.rooms
    if c.get("wall"):
        return c["wall"] in b.walls
    return STANDS.has_place(c) and _holds(b, *STANDS.middle(c))


def _renamed(c: dict, name) -> None:
    for k in ("room", "wall"):
        if isinstance(c.get(k), str) and c[k]:
            c[k] = name(c[k])


def _mine(ws: W.Workshop, b: S.Building, ids: dict, first: bool) -> dict:
    """{list: [its rows that stand in the building]}, the loose things too."""
    others = {v for row in _rows(ws) if isinstance(row, dict) and isinstance(row.get("ids"), dict)
              and row["ids"] != ids for v in row["ids"].values()}
    own = set(ids.values())
    things = [q for q in _things(ws) if isinstance(q, dict) and
              (q.get("id") in own or (q.get("id") not in others and (first or _holds(b, q.get("x"), q.get("y")))))]

    def inside(mk):
        pts = mk.get("points")
        return isinstance(pts, list) and bool(pts) and all(
            isinstance(p, (list, tuple)) and len(p) == 2 and _holds(b, *p) for p in pts)
    return {"mezzanines": [m for m in ws.mezzanines if isinstance(m, dict) and _holds(b, m.get("x"), m.get("y"))],
            "markings": [m for m in ws.markings if isinstance(m, dict) and inside(m)],
            "cranes": [c for c in ws.cranes if isinstance(c, dict) and _crane_in(b, c)],
            "columns": [c for c in ws.columns if _holds(b, c.x, c.y)], "things": things}


def remove(ws: W.Workshop, b: S.Building) -> None:
    """Take a building out of ``ws`` with everything of it: its cranes, and a generated one's record and loose things."""
    h = next((q for q in halls(ws) if q.id == b.id), None)
    mine = _mine(ws, b, h.ids if h else {}, h is not None and h.row < 0)
    gone = {id(q) for rows in mine.values() for q in rows}
    if G.THINGS_KEY in ws.more:
        ws.more[G.THINGS_KEY] = [q for q in _things(ws) if id(q) not in gone]
    ws.cranes = [c for c in ws.cranes if id(c) not in gone]
    if h is not None and h.row < 0:
        ws.more.pop(G.KEY, None)
    elif h is not None:
        ws.more[KEY] = [r for i, r in enumerate(_rows(ws)) if i != h.row]
    for k in (KEY, G.THINGS_KEY):
        if k in ws.more and not ws.more[k]:
            del ws.more[k]
    was = {r.id: tuple(r.nodes) for r in ws.rooms}
    S.remove_building(ws, b)
    for r in ws.rooms:                             # (the other rooms' corners keep the order they had)
        if r.nodes != was.get(r.id) and sorted(r.nodes) == sorted(was.get(r.id, ())):
            r.nodes = was[r.id]


def pull(ws: W.Workshop, h: Hall) -> tuple:
    """(the hall alone, as the generator made it and with every change since – its ids the generator's own –, the site
    without it). ``ws`` is not changed."""
    b = h.building
    rest = P._copy(ws)
    remove(rest, S.building_of(rest, b.rooms[0]))
    src = P._copy(ws)
    mine = _mine(src, b, h.ids, h.row < 0)
    back = {v: k for k, v in h.ids.items()}
    used = set(h.ids)                              # (an id given by hand that is one of the generator's own)

    def name(i):
        if i in back or not h.ids:
            return back.get(i, i)
        n, out = 2, i
        while out in used:
            out, n = f"{i}_{n}", n + 1
        back[i] = out
        used.add(out)
        return out
    sub = W.Workshop(name=ws.name, weather=src.weather)
    walls = [w for w in src.walls if w.id in set(b.walls)]
    for k in dict.fromkeys(n for w in walls for n in (w.a, w.b)):
        sub.nodes[name(k)] = src.nodes[k]
    for w in walls:
        w.a, w.b = name(w.a), name(w.b)
    sub.openings = [o for o in src.openings if o.wall in set(b.walls)]
    sub.rooms = [r for r in src.rooms if r.id in b.rooms]
    for r in sub.rooms:
        r.nodes = tuple(name(n) for n in r.nodes)
    for o in sub.openings:
        o.wall = name(o.wall)
    for c in mine["cranes"]:
        _renamed(c, name)
    sub.walls, sub.columns = walls, mine["columns"]
    for lst in (sub.walls, sub.rooms, sub.openings, sub.columns):
        for q in lst:
            q.id = name(q.id)
    for k in LISTS + ("things",):
        for q in mine[k]:
            if isinstance(q.get("id"), str):
                q["id"] = name(q["id"])
    for k in LISTS:
        setattr(sub, k, mine[k])
    sub.more = {G.KEY: copy.deepcopy(h.rec), G.THINGS_KEY: mine["things"]}
    if rest.rooms:                                 # one weather for the whole site: no change of this hall
        sub.weather = _fresh(sub).weather
    _things_home(sub)
    return sub, rest


def _fresh(sub: W.Workshop) -> W.Workshop:
    r = G.record(sub)
    return G.make(r["kind"], r["size"], r["seed"], r["detail"], r["fixed"], r["looks"], r["things"], r["rules"]).ws


def _things_home(sub: W.Workshop) -> None:
    """The loose things stay with their hall: one that was moved on the site while they stayed behind (nothing draws
    them before task 0860d) gets them back where they stood in it."""
    now, was = _things(sub), _fresh(sub).more.get(G.THINGS_KEY) or []
    if not now or len(now) != len(was):
        return
    x, y, turn = G._frame_of(sub)
    fresh = _fresh(sub)
    fx, fy, ft = G._frame_of(fresh)
    want = G._moved(fresh, (fx, fy), turn - ft, (x, y)).more[G.THINGS_KEY]

    def same(a, b):
        return all(a.get(k) == b.get(k) for k in ("id", "kind")) and all(
            abs(a.get(k, 0.0) - b.get(k, 0.0)) <= 2e-3 for k in ("length", "depth", "height"))
    try:
        if not all(same(a, b) for a, b in zip(now, want)) or \
                all(math.dist((a["x"], a["y"]), (b["x"], b["y"])) <= 0.01 for a, b in zip(now, want)):
            return
        for i, a in enumerate(now):
            for j in range(i):
                if abs(math.dist((a["x"], a["y"]), (now[j]["x"], now[j]["y"]))
                       - math.dist((want[i]["x"], want[i]["y"]), (want[j]["x"], want[j]["y"]))) > 0.01:
                    return                                # one was moved by hand
    except (KeyError, TypeError):
        return
    if len(now) == 1 and _holds_any(sub, now[0]):
        return                                            # (one thing alone, still in the hall: moved by hand)
    sub.more[G.THINGS_KEY] = want


def _holds_any(ws: W.Workshop, q: dict) -> bool:
    return any(_holds(b, q.get("x"), q.get("y")) for b in S.buildings(ws))


def in_the_way(rest: W.Workshop, new: W.Workshop) -> str:
    """The name of the building of ``rest`` that ``new`` would stand on ("" = none)."""
    bs = S.buildings(rest)
    for a in S.buildings(new):
        for b in bs:
            for p in a.polys:
                for q in b.polys:
                    if M.meet(M.outline(p, a.wall_half), M.outline(q, b.wall_half)):
                        return b.name
    return ""


def _all_ids(ws: W.Workshop) -> set:
    out = set(ws.nodes) | {q.id for k in ("walls", "rooms", "openings", "columns") for q in getattr(ws, k)}
    return out | {q.get("id") for k in LISTS + ("yards",) for q in getattr(ws, k) if isinstance(q, dict)} \
        | {q.get("id") for q in _things(ws) if isinstance(q, dict)}


def put(rest: W.Workshop, new: W.Workshop, keep: dict | None = None) -> tuple:
    """(the site ``rest`` with the generated workshop ``new`` in it, its ``Hall``). Neither is changed. ``HallError`` when
    it would stand on another building. ``keep``: the ids of the hall it takes the place of (``Hall.ids``), so its doors
    and cranes stay the same ones."""
    rec, things = copy.deepcopy(new.more.get(G.KEY)), copy.deepcopy(_things(new))
    way = in_the_way(rest, new)
    if way:
        raise HallError(f"There is no room for it here: it would stand on the {way}. Take a smaller size, or move the "
                        f"{way} first.")
    out, add, ids = P._copy(rest), P._copy(new), {}
    used = _all_ids(out)

    def name(i):
        """The id here of one of the generator's: its own when nothing here has it."""
        if i not in ids:
            n, now = 2, (keep or {}).get(i, i)
            while now in used:
                now, n = f"{i}h{n}", n + 1
            used.add(now)
            ids[i] = now
        return ids[i]
    out.nodes.update({name(k): p for k, p in add.nodes.items()})
    for w in add.walls:
        w.a, w.b = name(w.a), name(w.b)
    for r in add.rooms:
        r.nodes = tuple(name(n) for n in r.nodes)
    for o in add.openings:
        o.wall = name(o.wall)
    for c in add.cranes:
        if isinstance(c, dict):
            _renamed(c, name)
    for k in ("walls", "rooms", "openings", "columns"):
        for q in getattr(add, k):
            q.id = name(q.id)
        getattr(out, k).extend(getattr(add, k))
    for rows, to in [(getattr(add, k), getattr(out, k)) for k in LISTS] + [(things, there := list(_things(out)))]:
        for q in rows:
            if isinstance(q, dict) and isinstance(q.get("id"), str):
                q["id"] = name(q["id"])
            to.append(q)
    if not rest.rooms:
        out.weather, out.name = add.weather, rest.name or add.name
    out.more = {**{k: v for k, v in new.more.items() if k not in (G.KEY, G.THINGS_KEY)}, **out.more}
    out.more[G.THINGS_KEY] = there
    if G.KEY not in out.more and all(k == v for k, v in ids.items()):
        out.more[G.KEY] = rec
    else:
        out.more[KEY] = _rows(out) + [{"generated": rec, "ids": ids}]
    b = S.building_of(out, ids[new.rooms[0].id])
    h = next((q for q in halls(out) if b is not None and q.id == b.id), None)
    if h is None or len(b.rooms) != len(new.rooms):
        raise HallError("There is no room for it here: its walls would join another building's.")
    return out, h


# ----------------------------------------------------------------------------------------------------------------------
# what was changed by hand, in words
# ----------------------------------------------------------------------------------------------------------------------

def _count(n: int, one: str, many: str = "") -> str:
    return f"a{'n' if one[0] in 'aeiou' else ''} {one}" if n == 1 else f"{n} {many or one + 's'}"


def changed(sub: W.Workshop) -> tuple:
    """(the groups changed by hand: any of "shape", "looks", "things", their words: ["moved a door", "added a room"])."""
    groups = G.changed(sub)
    if not groups:
        return set(), []
    words = []
    if "shape" in groups:
        now = G._groups(G._level_out(sub)[0])["shape"]
        was = G._groups(_fresh(sub))["shape"]
        walls = {k: v for k, v in now["walls"].items()}
        new, gone = set(walls) - set(was["walls"]), set(was["walls"]) - set(walls)
        moved = any(k in was["nodes"] and not G._same(p, was["nodes"][k]) for k, p in now["nodes"].items())
        rooms = len(now["rooms"]) - len(was["rooms"])
        if rooms > 0:
            words.append("added " + _count(rooms, "room"))
        elif rooms < 0:
            words.append("took out " + _count(-rooms, "room"))
        elif new:
            words.append("drew " + _count(len(new), "wall"))
        elif gone:
            words.append("took out " + _count(len(gone), "wall"))
        if moved:
            words.append("moved a wall")
        if any(k in was["walls"] and not G._same(v, was["walls"][k]) for k, v in walls.items()) and not (new or gone):
            words.append("changed a wall")
        if any(k in was["rooms"] and not G._same(_but(v, "nodes"), _but(was["rooms"][k], "nodes"))
               for k, v in now["rooms"].items()):
            words.append("changed the roof or the height")
        words += _openings(now["openings"], was["openings"], bool(new or gone))
        for key, one in (("columns", "column"), ("mezzanines", "mezzanine"), ("markings", "floor marking"),
                         ("cranes", "crane")):
            a, b = now[key], was[key]
            if set(a) - set(b):
                words.append("added " + _count(len(set(a) - set(b)), one))
            if set(b) - set(a):
                words.append("took out " + _count(len(set(b) - set(a)), one))
            if not moved and any(k in b and not G._same(a[k], b[k]) for k in a):
                words.append(f"changed the {one}" + ("s" if key in ("columns", "markings") else ""))
        if not words:
            words.append("changed the building")
    if "looks" in groups:
        words.append("picked other looks")
    if "things" in groups:
        words.append("moved the things inside")
    return groups, words


def _but(d, *keys) -> dict:
    return {k: v for k, v in d.items() if k not in keys} if isinstance(d, dict) else d


def _openings(now: dict, was: dict, walls_new: bool) -> list:
    out = []

    def kind(d):
        return "window" if d.get("kind") == "window" else "door"
    for one in ("door", "window"):
        a = {k for k, d in now.items() if kind(d) == one}
        b = {k for k, d in was.items() if kind(d) == one}
        if a - set(was):
            out.append("added " + _count(len(a - set(was)), one))
        if b - set(now):
            out.append("took out " + _count(len(b - set(now)), one))
        both = [(now[k], was[k]) for k in sorted(a & set(was)) if not G._same(now[k], was[k])]
        moved = [1 for x, y in both if G._same(_but(x, "at", "wall"), _but(y, "at", "wall"))]
        if moved and not walls_new:
            out.append("moved " + _count(len(moved), one))
        if len(both) > len(moved):
            out.append("changed " + _count(len(both) - len(moved), one))
    return out


def by_hand(ws: W.Workshop, b: S.Building) -> str:
    """What a building nobody generated is made of: "4 walls and 3 doors" (the question before it is replaced)."""
    doors = sum(1 for o in ws.openings if o.wall in b.walls and o.kind != "window")
    text = _count(len(b.walls), "wall")
    return text + (" and " + _count(doors, "door") if doors else "")


def listed(words: list) -> str:
    """"moved a door, drew a wall and picked other looks"."""
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1] if words else ""


# ----------------------------------------------------------------------------------------------------------------------
# where it stands
# ----------------------------------------------------------------------------------------------------------------------

def _half(box: tuple, turn: float) -> tuple:
    """Half the size of a box (x0, y0, x1, y1, …) seen along a hall turned ``turn`` degrees."""
    c, s = abs(math.cos(math.radians(turn))), abs(math.sin(math.radians(turn)))
    dx, dy = (box[2] - box[0]) / 2, (box[3] - box[1]) / 2
    return c * dx + s * dy, s * dx + c * dy


def fits(spot: dict, box: tuple) -> bool:
    """Does a machine (x0, y0, x1, y1, its height) fit on the free floor?"""
    if not spot:
        return False
    a, b = _half(box, spot.get("turn", 0.0))
    return 2 * a <= spot["length"] + 0.01 and 2 * b <= spot["width"] + 0.01 and box[4] <= spot["height"] + 0.01


def round_machine(new: W.Workshop, box: tuple) -> W.Workshop:
    """The hall moved so that the middle of its free floor lies under the machine's middle, a quarter turn round it when
    the machine only fits that way."""
    spot = G.spot(new)
    to = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
    if not spot:
        return G._moved(new, P.main_room_middle(new), 0.0, to)
    turn = 0.0
    a, b = _half(box, spot["turn"])
    if not (2 * a <= spot["length"] and 2 * b <= spot["width"]) and 2 * b <= spot["length"] and 2 * a <= spot["width"]:
        turn = 90.0
    return G._moved(new, (spot["x"], spot["y"]), turn, to)


def keep_round(new: W.Workshop, box: tuple) -> W.Workshop:
    """The hall where it stands, shifted only as far as the machine needs to stand on its free floor."""
    spot = G.spot(new)
    if not spot:
        return new
    t = math.radians(spot["turn"])
    c, s = math.cos(t), math.sin(t)
    dx, dy = (box[0] + box[2]) / 2 - spot["x"], (box[1] + box[3]) / 2 - spot["y"]
    u, v = c * dx + s * dy, -s * dx + c * dy
    a, b = _half(box, spot["turn"])
    pu, pv = max(0.0, spot["length"] / 2 - a), max(0.0, spot["width"] / 2 - b)
    u, v = u - min(max(u, -pu), pu), v - min(max(v, -pv), pv)
    if math.hypot(u, v) < 1e-6:
        return new
    return G._moved(new, (0.0, 0.0), 0.0, (c * u - s * v, s * u + c * v))


def places(rest: W.Workshop, new: W.Workshop, more: tuple = ()) -> list:
    """Where a further hall can stand: its copies right of, left of, behind and in front of everything there (``more``:
    boxes of machines (x0, y0, x1, y1)), ``GAP`` metres apart, the fronts in line."""
    boxes = [P.bounds(rest)] if rest.nodes else []
    boxes += [tuple(b[:4]) for b in more]
    boxes += [(min(p[0] for p in y["points"]), min(p[1] for p in y["points"]), max(p[0] for p in y["points"]),
               max(p[1] for p in y["points"])) for y in S.yards(rest)]
    n = P.bounds(new)
    if not boxes:
        return [G._moved(new, ((n[0] + n[2]) / 2, (n[1] + n[3]) / 2), 0.0, (0.0, 0.0))]
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
    front = (P.bounds(rest) if rest.nodes else (x0, y0))[1]
    return [G._moved(new, (n[0], n[1]), 0.0, to) for to in (
        (x1 + GAP, front), (x0 - GAP - (n[2] - n[0]), front), (x0, y1 + GAP), (x0, y0 - GAP - (n[3] - n[1])))]


# ----------------------------------------------------------------------------------------------------------------------
# what a wish has when it is not held
# ----------------------------------------------------------------------------------------------------------------------

def came(sub: W.Workshop) -> dict:
    """The wishes' values as the hall has them now – what "hold" starts from."""
    if not sub.rooms or not all(k in sub.nodes for k in "ABD"):
        return {}
    hall = sub.rooms[0]
    a, b, d = (sub.nodes[k] for k in "ABD")
    big = [o for o in sub.openings if o.kind not in ("window", "door")] or \
        ([o for o in sub.openings if o.kind == "door"] if (G.record(sub) or {}).get("kind") == "shed" else [])
    out = {"length": math.dist(a, b), "width": math.dist(a, d), "eaves": hall.eaves, "roof": hall.roof,
           "doors": len(big), "roof_lights": int(hall.roof_lights or 0), "mezzanine": any(m.get("id") == "m1" for m in sub.mezzanines),
           "annex": len(sub.rooms) > 1}
    load = [c.get("capacity_t") for e in sub.cranes for c in G._list(e.get("cranes")) if isinstance(c, dict)]
    if load and G._is_num(load[0]):
        out["crane"] = float(load[0])
    if G._is_num(hall.pitch) and hall.pitch > 0:
        out["pitch"] = float(hall.pitch)
    if big:
        out["door_width"], out["door_height"] = max(o.width for o in big), max(o.height for o in big)
    return {k: v for k, v in out.items() if v is not None}
