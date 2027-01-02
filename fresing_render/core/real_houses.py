"""The buildings of a real place (task 0863a): the map's outlines -> rooms of the Workshop tab's own building data
(``core/workshop.py``), each on its pad (``core/workshop_site.py``). No Blender.

Every outline is made square (``real_shapes.square``), its walls stand inside it, and no two buildings touch: a terrace
stays a row of houses. The height: the map's own, else its storeys, else a guess by its use and size; the roof the same.
A courtyard stays open: the rooms round it are the building.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import real_shapes as P
from . import real_tables as TB
from . import workshop as W
from . import workshop_site as S
from .real_water import metres

CORNERS_MOST = 40              # an outline with more corners is drawn as its box
YARD_LEAST = 12.0              # m²: a smaller courtyard is roofed over
AREA_LEAST = 4.0               # m²: smaller things are no building
CLEAR = 0.03                   # m between a wall's outer face and the outline: two houses never touch
NEAR_ROAD = 5.5                # m: a building this near a road stands at the road's height


@dataclass
class House:
    thing: object
    ring: np.ndarray                       # its outline (outer faces), counter-clockwise
    how: str                               # "square" | "as drawn" | "box"
    walls: np.ndarray = None               # the walls' centre lines
    yard: np.ndarray | None = None         # an open courtyard (centre lines), in the outline's own directions
    rooms: list = field(default_factory=list)      # [(corners, open?)] – more than one round a courtyard
    area: float = 0.0
    height: float = 0.0
    eaves: float = 0.0
    roof: str = "flat"
    pitch: float = 0.0
    name: str = ""
    level: float = 0.0
    under: float = 0.0                     # the ground under it, and the lowest its floor may be beside water
    least: float = -1e9
    id: str = ""
    raw: list = field(default_factory=list)
    told: list = field(default_factory=list)
    guess: float | None = None             # its floor before its true roof moved it
    fits: list = field(default_factory=list)       # task 0863f: the true roof of each of ``rooms`` (``place_nl_houses.Fit``)


@dataclass
class Houses:
    each: list = field(default_factory=list)
    dropped: dict = field(default_factory=dict)    # why -> count
    ws: W.Workshop = None
    stamps: list = field(default_factory=list)


def _drop(h: Houses, why: str) -> None:
    h.dropped[why] = h.dropped.get(why, 0) + 1

CORNERS_LOOKED = 400                   # an outline with more is first drawn a little simpler


def outlines(things: list, rect, selection=None) -> Houses:
    """The clean outlines of the building things [(thing, rings)]: inside the square, square corners, none on another."""
    out = Houses()
    x0, y0, x1, y1 = rect
    for th, rings in things:
        sizes = [abs(P.area(r)) for r in rings]
        if not sizes or max(sizes) < AREA_LEAST:
            _drop(out, "too small")
            continue
        outer = []                                         # an outline that lies in no other one; the rest are courtyards
        for k, r in enumerate(rings):
            holder = [m for m in range(len(rings)) if m != k and sizes[m] > sizes[k]
                      and P.inside(rings[m], r[:1, 0], r[:1, 1])[0]]
            if len(holder) % 2 == 0:
                outer.append((k, []))
        for k, r in enumerate(rings):
            for m, holes in outer:
                if k != m and sizes[k] < sizes[m] and all(k != a for a, _h in outer) \
                        and P.inside(rings[m], r[:1, 0], r[:1, 1])[0]:
                    holes.append(k)
                    break
        for k, holes in outer:
            r = rings[k]
            if sizes[k] < AREA_LEAST:
                continue
            m = 2.0
            if selection is not None:
                from .place_outline import middle
                if not selection.inside(*middle(r)):
                    continue
            elif r[:, 0].min() < x0 + m or r[:, 0].max() > x1 - m or r[:, 1].min() < y0 + m or r[:, 1].max() > y1 - m:
                _drop(out, "cut by the square's edge")
                continue
            if th.kind == "tank":
                h = _tank(th, r)
            else:
                h = _house(th, r, [rings[i] for i in holes if sizes[i] >= YARD_LEAST])
            if h is None:
                _drop(out, "its outline crosses itself")
                continue
            out.each.append(h)
    _clear(out)
    return out


def _box(r) -> np.ndarray:
    c, s, u0, v0, u1, v1 = P.box_of(r)
    return P.turn_back([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], c, s)


def _house(th, r, holes) -> House | None:
    tol = 0.05
    while len(r) > CORNERS_LOOKED:                         # thousands of corners: nobody sees them, looking at each pair costs
        r, tol = P.tidy(r, tol), 2 * tol
    q, how = P.square(r)
    if q is None or len(q) > CORNERS_MOST:
        if q is None and not P.is_simple(P.tidy(r, 0.05)):
            b = _box(r)                                    # an outline that crosses itself: its box, when it fills it
            if abs(P.area(r)) < 0.6 * abs(P.area(b)):
                return None
        q, how = _box(r), "box"
    walls = P.inset(q, TB.WALL / 2 + CLEAR)
    if walls is None or P.area(walls) < 1.0:
        q, how = _box(r), "box"
        walls = P.inset(q, TB.WALL / 2 + CLEAR)
        if walls is None or P.area(walls) < 1.0:
            return None
    h = House(th, q, how, walls, area=abs(P.area(q)), raw=[r])
    h.rooms = [(walls, False)]
    if holes:
        got = _round_yard(walls, max(holes, key=lambda a: abs(P.area(a))))
        if got is not None:
            h.yard, h.rooms = got
    return h


def _tank(th, r) -> House | None:
    c = r.mean(0)
    rad = math.sqrt(abs(P.area(r)) / math.pi)
    if rad < 1.0:
        return None
    # twelve corners by products only (cos 30 = sqrt(3)/2), as big as the circle
    k = math.sqrt(3.0) / 2
    unit = np.array([(1, 0), (k, 0.5), (0.5, k), (0, 1), (-0.5, k), (-k, 0.5), (-1, 0), (-k, -0.5), (-0.5, -k), (0, -1),
                     (0.5, -k), (k, -0.5)])
    ring = c + unit * rad * math.sqrt(math.pi / 3.0)
    walls = P.inset(ring, TB.WALL / 2 + CLEAR)
    if walls is None:
        return None
    return House(th, ring, "round", walls, rooms=[(walls, False)], area=abs(P.area(r)), raw=[r])


def _round_yard(walls, hole):
    """The rooms round a courtyard: two cuts along its long sides, out to the walls: a room before it, one behind, one at
    either side (the yard itself has no roof). None when the outline does not allow it."""
    c, s, *_b = P.box_of(walls)
    uv = np.column_stack([walls[:, 0] * c + walls[:, 1] * s, -walls[:, 0] * s + walls[:, 1] * c])
    hv = np.column_stack([hole[:, 0] * c + hole[:, 1] * s, -hole[:, 0] * s + hole[:, 1] * c])
    a0, b0, a1, b1 = hv[:, 0].min(), hv[:, 1].min(), hv[:, 0].max(), hv[:, 1].max()
    if a1 - a0 < 2.0 or b1 - b0 < 2.0:
        return None
    side = np.roll(uv, -1, 0)

    def cut(v):
        """(place on the wall left of the yard, on the wall right of it) at height v: (side number, corner)."""
        L = R = None
        for i, (p, q) in enumerate(zip(uv, side)):
            if (p[1] - v) * (q[1] - v) < 0 and min(abs(p[1] - v), abs(q[1] - v)) > 0.4:
                x = p[0] + (v - p[1]) / (q[1] - p[1]) * (q[0] - p[0])
                if x < a0 - 1.0 and (L is None or x > L[1][0]):
                    L = (i, (float(x), float(v)))
                elif x > a1 + 1.0 and (R is None or x < R[1][0]):
                    R = (i, (float(x), float(v)))
        return L, R

    (Lb, Rb), (Lt, Rt) = cut(b0), cut(b1)
    if None in (Lb, Rb, Lt, Rt):
        return None

    def part(i, p, j, q):
        """The outline from place p (on side i) on to place q (on side j), counter-clockwise, without its ends."""
        out, k = [], i
        while k != j or (i == j and not out and (side[i] - uv[i]) @ (np.array(q) - np.array(p)) < 0):
            k = (k + 1) % len(uv)
            out.append(tuple(uv[k].tolist()))
            if len(out) > len(uv):
                return None
        return out

    yard = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
    low, right = part(Lb[0], Lb[1], Rb[0], Rb[1]), part(Rb[0], Rb[1], Rt[0], Rt[1])
    top, left = part(Rt[0], Rt[1], Lt[0], Lt[1]), part(Lt[0], Lt[1], Lb[0], Lb[1])
    if None in (low, right, top, left):
        return None
    rooms = [([Lb[1]] + low + [Rb[1], yard[1], yard[0]], False), ([yard[1], Rb[1]] + right + [Rt[1], yard[2]], False),
             ([yard[3], yard[2], Rt[1]] + top + [Lt[1]], False), ([Lb[1], yard[0], yard[3], Lt[1]] + left, False),
             (yard, True)]
    out = []
    for r, open_ in rooms:
        a = np.array(r, float)
        if P.area(a) <= 1.0 or not P.is_simple(a):
            return None
        out.append((P.turn_back(a, c, s), open_))
    return P.turn_back(yard, c, s), out


def _clear(h: Houses) -> None:
    """No building on another: where two outlines cross, both go back to the outline as the map drew it; still crossing,
    the smaller one is left out."""
    def pairs(some):
        if len(some) < 2:
            return []
        lo = np.array([x.ring.min(0) for x in some])
        hi = np.array([x.ring.max(0) for x in some])
        return [(some[i], some[j]) for i, j in P.close_pairs(lo, hi, 30.0)]

    inner = set()
    for a, b in pairs(h.each):
        for big, small in ((a, b), (b, a)):                # a house in another one's courtyard: no room for both
            if big.yard is not None and id(small) not in inner and small.area < big.area \
                    and P.inside(np.asarray(big.ring), *small.ring.mean(0)[:, None])[0]:
                inner.add(id(small))
                _drop(h, "in another building's courtyard")
    h.each = [x for x in h.each if id(x) not in inner]
    bad = set()
    for a, b in pairs(h.each):
        if not P.apart(a.walls, b.walls):
            bad |= {id(a), id(b)}
    for x in h.each:
        if id(x) in bad and x.how == "square":
            r = P.tidy(x.raw[0], 0.12)
            walls = P.inset(r, TB.WALL / 2 + 2 * CLEAR) if len(r) >= 3 and len(r) <= CORNERS_MOST and P.is_simple(r) else None
            if walls is not None and P.area(walls) > 1.0:
                x.ring, x.walls, x.how, x.rooms, x.yard = r, walls, "as drawn", [(walls, False)], None
    if not bad:
        return
    gone = set()
    for a, b in sorted(pairs(h.each), key=lambda p: (-max(p[0].area, p[1].area), p[0].thing.id, p[1].thing.id)):
        if id(a) in gone or id(b) in gone or P.apart(a.walls, b.walls):
            continue
        s = a if (a.area, a.thing.id) < (b.area, b.thing.id) else b
        gone.add(id(s))
        _drop(h, "on another building")
    h.each = [x for x in h.each if id(x) not in gone]


# ----------------------------------------------------------------------------------------------------- height and roof

def height_facts(h: House, facts) -> None:
    for what, value, source, words in h.told:
        facts(h.name, what, value, source, words, h.thing.id)


def height_of(h: House) -> None:
    """Height, eaves, roof and pitch, and where each came from (``told``)."""
    def facts(_id, what, value, source, words, _thing):
        h.told.append((what, value, source, words))

    def height_fact(mapped, drawn, source, why):
        # Compare before rounding to centimetres so unit conversions keep their source.
        if mapped and not math.isclose(drawn, mapped):
            source = "guess"
            why = f"The map gives {mapped:g} m. The height drawn is {h.height:g} m."
            if h.eaves == W.EAVES_RANGE[1]:
                why += f" The walls reach {h.eaves:g} m, the most the tool builds."
            elif h.eaves == W.EAVES_RANGE[0]:
                why += f" The walls need at least {h.eaves:g} m."
            else:
                why += " The roof needs more room."
        facts(h.id, "height", f"{h.height:.1f} m", source, why, h.thing.id)

    h.told = []
    tags = h.thing.tags
    what = h.thing.what
    box = P.box_of(h.ring)
    width = min(box[4] - box[2], box[5] - box[3])
    fill = h.area / max((box[4] - box[2]) * (box[5] - box[3]), 1e-6)
    if h.thing.kind == "tank":
        r = math.sqrt(h.area / math.pi)
        v = metres(tags.get("height"))
        guess = min(TB.TANKS.get(what, 1.2) * r, TB.TANK_MOST if what != "silo" else 30.0)
        h.height = min(max(v or guess, W.EAVES_RANGE[0]), W.EAVES_RANGE[1])
        h.eaves, h.roof = h.height, "flat"
        why = "the map's height" if v else f"{what.replace('_', ' ')} {2 * r:.0f} m across"
        height_fact(v, h.height, "map" if v else "guess", why)
        return
    row = TB.BUILDINGS.get(what)
    known = row is not None
    if row is None:
        row = (TB.BUILDINGS["shed"] if h.area < TB.SMALL_AREA else TB.BUILDINGS["industrial"] if h.area > TB.BIG_AREA
               else TB.BUILDINGS["house"])
    kind = (tags.get("roof:shape") or "").strip().lower()
    roof_h = metres(tags.get("roof:height"))
    angle = metres(tags.get("roof:angle"))
    said = ""
    if kind in TB.ROOFS:
        roof, said = TB.ROOFS[kind]
        rfrom, rwhy = "map", f"the map's roof ({said}, drawn as {W.ROOF_WORDS[roof].lower()})" if said else "the map's roof"
    else:
        roof, rfrom, rwhy = row.roof, "guess", row.words
        if roof == "pitched" and (fill < 0.7 or width > (40.0 if row.pitch < 12 else 16.0) or h.how == "as drawn"):
            roof, rwhy = "flat", f"{row.words}, but not of a shape a pitched roof fits"
    if h.yard is not None and roof != "flat":
        roof, rfrom, rwhy = "flat", "guess", "a building round a courtyard"
    pitch = {"pitched": row.pitch or 35.0, "mono": 8.0, "sawtooth": 25.0}.get(roof, 0.0)
    tan = {"pitched": 0.5}.get(roof, 1.0)
    if roof in W.PITCH_RANGE:
        lo, hi = W.PITCH_RANGE[roof]
        if angle and lo <= angle <= hi and roof != "sawtooth":
            pitch = angle
        elif roof_h and width > 0.5:
            pitch = min(max(math.degrees(math.atan(roof_h / (width * tan))), lo), hi)
        pitch = min(max(pitch, lo), hi)
    v = metres(tags.get("height") or tags.get("building:height"))
    floors = metres(tags.get("building:levels"))
    roof_floors = metres(tags.get("roof:levels")) or 0.0
    rise = 0.0 if roof in ("flat", "sawtooth") else width * tan * math.tan(math.radians(pitch))
    if v:
        top, hfrom, hwhy = v, "map", "the map's height"
        eaves = top - rise
    elif floors:
        eaves = max(floors, 0.5) * row.floor + 0.3
        if roof_floors and rise == 0.0:
            eaves += min(roof_floors, 3.0) * row.floor
        hfrom, hwhy = "floors", f"{floors:g} storeys of {row.floor:g} m"
    else:
        eaves, hfrom, hwhy = max(row.height - rise, 0.55 * row.height), "guess", row.words if known else \
            f"no use given, {h.area:.0f} m²: {row.words}"
    lo, hi = W.EAVES_RANGE
    if eaves < max(lo, 0.35 * (v or 0.0)) and rise > 0:     # the roof is steeper than this height allows
        eaves = max(lo, 0.45 * (v or lo))
        pitch = max(math.degrees(math.atan(max((v or lo + rise) - eaves, 0.2) / (width * tan))), W.PITCH_RANGE[roof][0])
        rise = width * tan * math.tan(math.radians(pitch))
    if eaves > hi:
        hwhy += f"; drawn {hi:g} m high, the most the tool builds"
    eaves = min(max(eaves, lo), hi)
    h.eaves, h.roof, h.pitch, h.height = round(eaves, 2), roof, round(pitch, 1), round(eaves + rise, 2)
    height_fact(v, eaves + rise, hfrom, hwhy)
    facts(h.id, "roof", W.ROOF_WORDS[roof], rfrom, rwhy, h.thing.id)


WORDS = {"house": "House", "detached": "House", "semidetached_house": "House", "terrace": "House", "residential": "House",
         "apartments": "Flats", "garage": "Garage", "garages": "Garages", "shed": "Shed", "hut": "Hut", "roof": "Canopy",
         "industrial": "Hall", "warehouse": "Warehouse", "church": "Church", "barn": "Barn", "retail": "Shop",
         "supermarket": "Supermarket", "office": "Office", "commercial": "Office", "school": "School", "yes": "Building",
         "farm": "Farmhouse", "farm_auxiliary": "Barn", "storage_tank": "Tank", "silo": "Silo", "greenhouse": "Greenhouse",
         "hangar": "Hangar", "train_station": "Station", "hospital": "Hospital", "hotel": "Hotel"}


def words_of(h: House) -> str:
    t = h.thing.tags
    return t.get("name") or WORDS.get(h.thing.what) or h.thing.what.replace("_", " ").capitalize()


# ------------------------------------------------------------------------------------------------- the workshop's data

def build(h: Houses, ws: W.Workshop, step: float, name_of) -> None:
    """Every house as corners, walls and rooms of ``ws`` + its stamp. A house the workshop cannot close a room of is
    left out. Every building is worked out on its own: the whole town at once takes the square of its size."""
    count = [0, 0, 0]
    good = []
    for x in h.each:
        height_of(x)
        name, one = words_of(x), None
        if x.fits:                                         # its true roof, in as many rooms as that takes (task 0863f) …
            from . import place_nl_houses
            one = _closed(x, name, count)
            if one is None:                                # … whose walls do not close: the plain outline and the guess
                x.fits, x.rooms = [], [(x.walls, False)] if x.yard is None else x.rooms
                x.level = x.level if x.guess is None else x.guess
            else:
                x.told = place_nl_houses.told(x)
                x.height = max(f.top for f in x.fits if f is not None)
        one = one or _closed(x, name, count)
        if one is None:
            _drop(h, "its walls do not close")
            continue
        x.name = name_of(name, "building")
        for q in one.rooms:
            q.name = x.name + q.name[len(name):]
        st = list(S.site_stamps(one, step).values())
        ws.nodes.update(one.nodes)
        ws.walls += one.walls
        ws.rooms += one.rooms
        h.stamps += st
        x.id = one.rooms[0].id
        good.append(x)
    h.each = good
    h.ws = ws


def _closed(x: House, name: str, count: list) -> W.Workshop | None:
    """One house as a workshop of its own, None when its walls do not close. ``count`` = the last corner, wall and room."""
    n, w, r = count
    one = W.Workshop()
    ids: dict = {}
    sides: dict = {}
    rooms = []
    for ring, open_ in x.rooms:
        mine = []
        for px, py in ring:
            k = (round(float(px), 3), round(float(py), 3))
            if k not in ids:
                n += 1
                ids[k] = f"n{n}"
                one.nodes[ids[k]] = k
            mine.append(ids[k])
        rooms.append((mine, open_))
        for a, b in zip(mine, mine[1:] + mine[:1]):
            if (a, b) not in sides and (b, a) not in sides:
                w += 1
                sides[(a, b)] = True
                one.walls.append(W.Wall(f"w{w}", a, b, TB.WALL))
    for i, (mine, open_) in enumerate(rooms):
        r += 1
        fit = x.fits[i] if x.fits else None
        look = fit.room() if fit is not None else {"eaves": x.eaves, "roof": "open" if open_ else x.roof,
                                                   "pitch": x.pitch or 6.0}
        one.rooms.append(W.Room(f"r{r}", tuple(mine), name=f"{name} – yard" if open_ else name if len(rooms) == 1
                                else f"{name} {i + 1}", level=x.level, **look))
    want = [q.id for q in one.rooms]
    one.sync_rooms()
    count[:] = n, w, r
    if sorted(q.id for q in one.rooms) != sorted(want) or [p for p in W.check(one) if p.stops]:
        return None
    return one
