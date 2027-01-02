"""Rows, streets and city blocks of buildings (task 1018a). Pure Python, no Blender.

    row(217, "row", "nl_thirties")                         the houses of one row, side by side
    street([(0, 0), (120, 0), (160, 40)], 5, styles={"nl_thirties": 1})      both sides of a road
    block([(0, 0), (70, 0), (70, 50), (0, 50)], 9, style="it_old_town")      houses round a yard, shops at the corners

What belongs together: neighbours share a wall, no window looks into a neighbour's wall, a corner house has two fronts, and
two houses side by side never look the same – unless it is a row whose houses are alike in reality (a style and a kind say
so with ``alike``). A street has a style of its own, a second one now and then, and rarely a stranger.

Every building comes back with its place (``at``, ``turn``) and is a ``Building`` like any other: ``building_gen.again`` and
``change`` keep its place, its party walls and its neighbours' heights.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import building as B
from . import building_gen as G
from . import building_kinds as K
from . import building_shape as S
from . import building_styles as ST
from . import building_twins as T
from .building import BuildingError
from .workshop_gen import Rng

MAIN, SECOND = 0.72, 0.22             # of the groups of a street; what is left are strangers
OFF_CORNER = 1.0                      # m kept free of another road at a corner
MOST = 400                            # buildings of one street


@dataclass
class Street:
    buildings: list = field(default_factory=list)
    left_out: list = field(default_factory=list)          # sentences
    repeats: list = field(default_factory=list)
    runs: list = field(default_factory=list)              # each pavement in walking order


def plan_area(streets=(), tiles=(), *, runs=(), fixed=(), groups=()):
    """Plan a connected place once, after siting and before splitting for display.
    Give streets built with plan=False. Map tiles hold the actual buildings.
    Runs can span tiles or join the ends of two separate roads.
    """
    buildings = {}
    walks = list(runs)
    for road in streets:
        walks.extend(road.runs)
        buildings.update((id(b), b) for b in road.buildings)
    for tile in tiles:
        buildings.update((id(b), b) for b in tile)
    fixed = list(fixed)
    buildings.update((id(b), b) for b in fixed)
    return T.plan(buildings.values(), runs=walks, fixed=fixed, groups=groups)


def own_number(number: int, k: int) -> int:
    """The number of the k-th building of a row, a street or a block: far from its neighbours' numbers."""
    return Rng(number, f"building/of {k}").below(999999937)


def _finite(v, what: str) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not abs(v) < 1e7:
        raise BuildingError(f"{what} is {v!r} – a number is needed.")
    return float(v)


def _points(v, what: str) -> list:
    try:
        out = [(float(x), float(y)) for x, y in v]
    except (TypeError, ValueError, OverflowError):
        out = [(math.nan, 0.0)]
    if not all(abs(n) < 1e7 for q in out for n in q):
        raise BuildingError(f"{what} is no list of points (x, y).")
    return out


def _known(kind, style) -> None:
    if not isinstance(style, str) or ST.raw(style) is None:
        raise BuildingError(f"There is no style {style!r} (there are {', '.join(ST.ids())}).")
    if not isinstance(kind, str) or kind not in K.kinds(style):
        raise BuildingError(f"There is no kind {kind!r} (there are {', '.join(K.kinds(style))}).")


def _width(b) -> float:
    return max(q[0] for p in b.parts for q in p.outline)


def _shapes(b, dx: float) -> list:
    return [([(x + dx, y) for x, y in p.outline], B.eaves(p)) for p in b.parts if not p.on and p.body != "posts"]


def row(number: int, kind: str = "row", style: str = "", count: int = 0, fixed: dict | None = None, at=(0.0, 0.0),
        turn: float = 0.0, level: float = 0.0, width: float = 0.0, avoid=(), before=(), after=(), *, plan=True, repeats=None, varied=False) -> list:
    """The houses of one row from left to right, seen from the street. ``count`` 0 = as many as the kind has; ``width`` =
    the room there is (fewer houses, never narrower ones; [] = not one fits). ``before`` / ``after`` = outlines at its ends,
    in the row's frame. A kind without shared walls gives one building."""
    if not style:
        style = next((i for i, _s in ST.fitting(kind)), ST.BASE) if isinstance(kind, str) else ST.BASE
    _known(kind, style)
    s = K.spec(kind, style)
    number, count = G._number(number), G._number(count)
    turn, level, width = _finite(turn, "The turn"), _finite(level, "The ground's height"), _finite(width, "The width")
    at = _points([at], "The row's place")[0]
    r = Rng(number, "building/row")
    most = G._whole(r, s["group"])
    count = (count or most) if s["party"] else 1
    if s["party"] == 1:                                         # pairs: never more than one in a row
        count = min(count, G._pair(s["group"])[1])
    alike = bool(s["alike"])
    first: list = []
    x = 0.0
    looks = set(avoid)
    for k in range(count):
        n = own_number(number, k)
        turned = bool(s["mirror"]) and k % 2 == 1
        # Only the footprint and eaves are needed in this pass. A shared
        # design has one of each hand. The second pass still makes every
        # dwelling with its own number, care, openings and neighbours.
        if alike and k >= 2:
            b = first[int(turned)][0]
        else:
            b = G.make(kind, n, style, fixed=fixed, design=number if alike else None,
                       avoid=() if alike and k else tuple(looks), mirror=turned)
        w = _width(b)
        if width and x + w > width + 1e-6:
            break
        first.append((b, x, n, tuple(looks), turned))
        looks = {b.looks["wall"]}
        x = round(x + w, 3)
    if width and s["party"] == 1 and len(first) == 1 and count > 1:
        first = []                                              # half of a pair is no pair
    out = []
    for k, (b, x, n, keep, turned) in enumerate(first):
        near = [q for j in (k - 1, k + 1) if 0 <= j < len(first) for q in _shapes(first[j][0], first[j][1])]
        around = [([(a - x, c) for a, c in q], h) for q, h in near] + \
                 [([(a - x, c) for a, c in q], 0.0) for q in (*before, *after)]
        if around or alike and k >= 2:
            b = G.make(kind, n, style, fixed=fixed, design=number if alike else None, avoid=() if alike and k else keep,
                       walls_near=G.near(*G.whole(b), around), mirror=turned)
        b.at = [round(v, 3) for v in S.in_world([(x, 0.0)], at, turn)[0]]
        b.turn, b.level = float(turn), float(level)
        b.made["stay"] = True                                   # "Again" keeps its ground
        if s["chimneys"]["at"] == "shared" and k % 2 == 0 and k + 1 < len(first):
            # A shared flue needs matching roof lines. A taller neighbour
            # would enclose the outlet or swallow the foot of the stack.
            p, q = b.parts[0], first[k + 1][0].parts[0]
            if abs(B.eaves(p) - B.eaves(q)) < .01:
                G.shared_stack(b)
        out.append(b)
    if varied:
        out = [G.varied(b) for b in out]
    if plan and len(out) > 1:
        found = T.plan(out, runs=[out])
        if repeats is not None:
            repeats.extend(found)
    return out


# ----------------------------------------------------------------------------------------------------------------------
# a street
# ----------------------------------------------------------------------------------------------------------------------

def _weights(v, what: str) -> dict:
    if isinstance(v, str):
        v = {v: 1}
    elif isinstance(v, (list, tuple)) and v and all(isinstance(x, str) for x in v):
        v = dict.fromkeys(v, 1)
    if not isinstance(v, dict) or not v or not all(isinstance(k, str) for k in v) \
            or not all(isinstance(x, (int, float)) and 0 <= x < 1e9 for x in v.values()) or sum(v.values()) <= 0:
        raise BuildingError(f"{what}: names with their shares are needed, not {v!r}.")
    return v


def choose_styles(number: int, styles, kinds: dict, place: str = "", year: int = 0, setting: str = "") -> list:
    """[(style, share)]: the street's own, the second one, and the strangers – all of them may stand together."""
    r = Rng(number, "building/street styles")
    if styles:
        pool = [(i, float(v)) for i, v in _weights(styles, "The styles").items() if v > 0]
        for i, _v in pool:
            if ST.raw(i) is None:
                raise BuildingError(f"There is no style {i!r} (there are {', '.join(ST.ids())}).")
    else:
        got: dict = {}
        for k in sorted(kinds):
            for i, v in ST.fitting(k, place, year, setting) or ST.fitting(k, place, year) or ST.fitting(k, place):
                got[i] = got.get(i, 0.0) + v * kinds[k]
        pool = sorted(got.items()) or [(ST.BASE, 1.0)]
    out: list = []
    while pool and len(out) < 6:
        i = r.weighted(tuple(pool))
        out.append(i)
        pool = [(j, v) for j, v in pool if j != i and all(ST.stand_together(j, o) for o in out)]
    if len(out) == 1:
        return [(out[0], 1.0)]
    if len(out) == 2:
        return [(out[0], MAIN + (1 - MAIN - SECOND)), (out[1], SECOND)]
    return [(out[0], MAIN), (out[1], SECOND), *((i, (1 - MAIN - SECOND) / (len(out) - 2)) for i in out[2:])]


def street(path, number: int, kinds=None, styles=None, width: float = 9.0, sides=(1, -1), place: str = "", year: int = 0,
           setting: str = "", clear=(), fixed: dict | None = None, levels=None, *, plan=True, varied=False) -> Street:
    """Buildings along a road: ``path`` = its middle line, ``width`` = from one plot to the other (road and pavements).
    ``sides`` 1 = left of the path, -1 = right. ``kinds`` and ``styles`` = names with their shares (no styles: what fits the
    place, year and setting). ``clear`` = outlines nothing may stand on. ``levels(x, y)`` = the ground's height."""
    number, width = G._number(number), _finite(width, "The street's width")
    if width <= 0:
        raise BuildingError(f"The street is {width:g} m wide.")
    pts = _open_clean(_points(path, "The street's line"))
    if not isinstance(sides, (list, tuple)) or not all(isinstance(x, int) and x in (1, -1) for x in sides):
        raise BuildingError(f"The sides are {sides!r} – 1 = left of the line, -1 = right of it.")
    if not isinstance(clear, (list, tuple)):
        raise BuildingError("What is kept clear is no list of outlines.")
    clear = [_points(q, "An outline that is kept clear") for q in clear]
    if len(pts) < 2:
        raise BuildingError("A street needs at least two different points.")
    kinds = _weights(kinds or {"row": 3, "semi": 1, "detached": 1}, "The kinds")
    for k in kinds:
        K.like(k) if k in K.KINDS else None
    mix = choose_styles(number, styles, kinds, place, year, setting)
    legs = [(a, b) for a, b in zip(pts, pts[1:])]
    out = Street()
    taken = [(S.ccw(list(q)), S.bbox(q)) for q in clear if len(q) >= 3]
    count = 0
    wide = max((G._pair(K.spec(k, i).get("w", 10.0))[1] for k in kinds for i, _v in mix if k in K.kinds(i)), default=10.0)
    pieces = _stretches(pts, min(4.0, 1.0 + (wide + 10.0) ** 2 / 640))      # long enough for the widest house in a bend of 80 m
    runs = []
    for side in sorted(sides, reverse=True):
        runs.append([])
        r = Rng(number, f"building/street side {side}")
        avoid: set = set()
        back = {}                                                # one building line for a kind, along the whole side
        for a, c, i0, i1 in pieces:
            long = math.dist(a, c)
            d = ((c[0] - a[0]) / long, (c[1] - a[1]) / long)
            n = (-d[1] * side, d[0] * side)                      # away from the road
            bow = max(0.0, *((x - a[0]) * n[0] + (y - a[1]) * n[1] for x, y in pts[i0:i1 + 1]))      # the road's own bend
            s = 0.0
            tries = 0
            while s < long - 3.0 and count < MOST and tries < 400:
                tries += 1
                kind = r.weighted(tuple(sorted(kinds.items())))
                known = [(i, v) for i, v in mix if kind in K.kinds(i) and ST.knows(i, kind)] or [(i, v) for i, v in mix if kind in K.kinds(i)]
                if not known:
                    raise BuildingError(f"There is no kind {kind!r} in the styles {', '.join(i for i, _v in mix)}.")
                style = r.weighted(tuple(known))
                spec = K.spec(kind, style)
                gap = G._between(r, spec["gap"])
                own = own_number(number, 1000 * (2 if side > 0 else 1) + count)
                group = row(own, kind, style, fixed=fixed, width=long - s, avoid=avoid, plan=False)
                if not group:
                    s += 2.0
                    if tries > 60:
                        break
                    continue
                if kind not in back:
                    back[kind] = group[0].plot["front"]
                # the main parts stand on the building line; what stands before them reaches into the garden, never over its edge
                lines = [min(y for _x, y in b.parts[0].outline) for b in group]
                ahead = min(max(lines), max(0.0, back[kind] - 0.3))
                off = width / 2 + back[kind] + bow - ahead
                got = _put(group, a, d, n, s, off, side, taken, legs, (i0, i1), width, min(gap, G.NEAR + 0.1))
                if got is None:
                    s += 2.5
                    continue
                indices = range(count, count+len(got))
                runs[-1].extend(indices if side > 0 else reversed(indices))
                for (b, shape), y in zip(got, lines):
                    b.plot = {**b.plot, "front": round(back[kind] + bow + y - ahead, 2)}
                    if back[kind] < 0.5:
                        b.plot["fence"] = "none"
                    if levels is not None:
                        b.level = round(_finite(levels(*b.at), "The ground's height"), 3)
                    out.buildings.append(b)
                    taken += [(q, S.bbox(q)) for q in shape]
                    count += 1
                avoid = {group[-1].looks["wall"], group[0].looks["wall"]}
                s += sum(_width(b) for b in group) + max(gap, 0.0)
    finish_street(out, runs, varied=varied, plan=plan, closed=pts[0] == pts[-1])
    if not out.buildings:
        out.left_out.append("The street is too short for a building.")
    if count >= MOST:
        out.left_out.append(f"The street is longer than {MOST} buildings – the rest is empty.")
    return out


def finish_street(out, runs=(), *, varied, plan=True, closed=False):
    """Plan a newly sited street, including one fitted to mapped footprints."""
    _settle(out.buildings)
    if varied:
        out.buildings = [G.varied(b) for b in out.buildings]
    for indices in runs:
        run = [out.buildings[i] for i in indices]
        if len(run) > 2 and closed:
            run.append(run[0])
        out.runs.append(run)
    if plan:
        out.repeats = T.plan(out.buildings, runs=out.runs)


def _settle(bs: list) -> None:
    """Two groups may touch, or come near each other at a bend: the walls there get no windows."""
    boxes = []
    for b in bs:
        for p in b.parts:
            if not p.on and p.body != "posts":
                q = B.to_world(b, p.outline)
                boxes.append((id(b), q, S.bbox(q), B.eaves(p) + b.level))
    from .place_neighbours import Boxes
    index = Boxes([item[2] for item in boxes])
    for i, b in enumerate(bs):
        x0, y0, x1, y1 = S.bbox([q for o in B.outline(b) for q in o])
        m = G.NEAR
        candidates = index.near((x0 - m, y0 - m, x1 + m, y1 + m))
        near = [(S.in_frame(q, b.at, b.turn), h - b.level) for k, q, c, h in (boxes[j] for j in candidates)
                if k != id(b) and c[0] < x1 + m and c[2] > x0 - m and c[1] < y1 + m and c[3] > y0 - m]
        if near:
            bs[i] = G.beside(b, near)


def _stretches(pts: list, least: float = 1.5) -> list:
    """[(from, to, first point, last point)]: the pieces a street is built along, each as long as it can be. Maps draw a road
    with a point every few metres: what bends less than ``least`` metres is one piece; a real corner always ends one."""
    last = len(pts) - 1
    ends = [k for k in range(1, last) if _bend(*pts[k - 1:k + 2]) > 20.0] + [last]
    out, i = [], 0

    def one(k):
        return max((S.to_edge(p, pts[i], pts[k])[0] for p in pts[i + 1:k]), default=0.0) <= least
    while i < last:
        end = next(k for k in ends if k > i)
        good, step = i + 1, 1
        while step:                                             # on in growing steps, then back in smaller ones
            k = min(end, good + step)
            if k > good and one(k):
                good, step = k, step * 2
            else:
                step //= 2
        if math.dist(pts[i], pts[good]) > 0.5:
            out.append((pts[i], pts[good], i, good))
        i = good
    return out


def _bend(a, b, c) -> float:
    """How far a line turns at ``b``, in degrees."""
    u, v = S.direction((a, b)), S.direction((b, c))
    return abs(math.degrees(math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])))


def _open_clean(pts: list) -> list:
    out = []
    for p in pts:
        if not all(math.isfinite(v) for v in p):
            raise BuildingError("The street's line holds something that is no number.")
        if not out or math.dist(out[-1], p) > 0.5:
            out.append(p)
    return out


def _put(group, a, d, n, s, off, side, taken, legs, m, width, clear):
    """The group at its place along the road, or None: something stands there. [(building, [outline in the world])]"""
    turn = math.degrees(math.atan2(-n[0], n[1])) % 360.0           # x along the front, y away from the road
    total = sum(_width(b) for b in group)
    out = []
    for b in group:
        x = b.at[0]
        # seen from the road the houses run from left to right: on the left side of the path that is with it
        t = s + x if side > 0 else s + total - x
        b.at = [round(a[0] + d[0] * t + n[0] * off, 3), round(a[1] + d[1] * t + n[1] * off, 3)]
        b.turn = round(turn, 4)
        out.append((b, B.outline(b)))
    for _b, shape in out:
        for q in shape:
            box = S.bbox(q)
            for p, c in taken:
                if c[0] < box[2] + 3 and c[2] > box[0] - 3 and c[1] < box[3] + 3 and c[3] > box[1] - 3 and _near(q, p, clear - 0.02):
                    return None
            for j, (e, f) in enumerate(legs):                  # no house on another piece of the road
                free = width / 2 + (-0.05 if m[0] <= j < m[1] else OFF_CORNER)
                if min(e[0], f[0]) > box[2] + free or max(e[0], f[0]) < box[0] - free or min(e[1], f[1]) > box[3] + free \
                        or max(e[1], f[1]) < box[1] - free:
                    continue
                if min(S.to_edge(c, e, f)[0] for c in q) < free or min(S.to_ring(e, q), S.to_ring(f, q)) < free or \
                        any(S.cross(e, f, *g) for g in S.edges(q)):
                    return None
    return out


def _near(a, b, gap: float) -> bool:
    if S.overlap(a, b, 0.01):
        return True
    return min(min(S.to_ring(q, b) for q in a), min(S.to_ring(q, a) for q in b)) < gap


# ----------------------------------------------------------------------------------------------------------------------
# a city block
# ----------------------------------------------------------------------------------------------------------------------

def block(outline, number: int, kinds=None, style: str = "", corner: str = "shop", depth: float = 0.0, storeys=None,
          chamfer: float = 0.0, fixed: dict | None = None, height_steps: int = 1, *, plan=True, repeats=None, varied=False) -> list:
    """The houses of a city block: the outline (its streets on every side) is closed with houses round an open yard. The
    corner houses have a front at both streets; between them stand houses of ``kinds`` (names with shares). ``storeys`` =
    a number, or none: the kind's; houses differ from it by up to ``height_steps``. ``chamfer`` = m cut off the corners.
    ``BuildingError`` when the block is too small for it (the kind "block" is one building round a yard)."""
    o = _points(outline, "The block's outline")
    o = S.ccw(S.clean(o)) if len(o) >= 3 else o
    number, height_steps, depth, chamfer = G._number(number), G._number(height_steps), _finite(depth, "The houses' depth"), _finite(chamfer, "The cut corner")
    if storeys is not None and G._number(storeys) > B.STOREYS_MOST or not 0 <= depth <= 60:
        raise BuildingError(f"The houses cannot have {storeys} storeys and a depth of {depth:g} m.")
    if len(o) < 3 or S.self_crossing(o):
        raise BuildingError("The block's outline cannot be used.")
    kinds = _weights(kinds or {"shop": 1}, "The kinds")
    if not style:
        style = next((i for i, _s in ST.fitting(corner)), ST.BASE) if isinstance(corner, str) else ST.BASE
    for k in (corner, *kinds):
        _known(k, style)
    r = Rng(number, "building/block")
    deep = depth or min(14.0, max(8.0, G._between(r, K.spec(corner, style).get("d", K.spec(corner, style)["w"]))))
    base = int(storeys) if storeys else G._whole(r, K.spec(corner, style).get("storeys", 3))
    es, n = S.edges(o), len(o)
    turns = []                                                # at corner i, between wall i-1 and wall i
    for i in range(n):
        d0, d1 = S.direction(es[i - 1]), S.direction(es[i])
        turns.append(math.atan2(d0[0] * d1[1] - d0[1] * d1[0], d0[0] * d1[0] + d0[1] * d1[1]))
    legs: list = []
    need: list = []
    for t in turns:
        inner = math.pi - t                                   # the angle inside the block
        u = r.u()
        need.append(2.5 if inner > math.pi else deep / math.tan(max(0.3, inner / 2)))
        legs.append(need[-1] + 2.2 + 2.5 * u)
    for i in range(n):                                        # a short side: its corner houses are shorter there
        k, long = (i + 1) % n, S.length(es[i])
        over = legs[i] + legs[k] - long
        if over > 0:
            spare = legs[i] - need[i] + legs[k] - need[k]
            f = max(0.0, 1 - over / spare) if spare > 0 else 0.0
            for j in (i, k):
                x = (legs[j] - need[j]) * f
                legs[j] = need[j] + (x if x > 1.0 else 0.0)
    shapes = []                                               # (kind, world outline, number of fronts)
    middles = []
    for i in range(n):
        long = S.length(es[i]) - legs[i] - legs[(i + 1) % n]
        if long < -1e-6:
            raise BuildingError(f"The block is too small: side {i + 1} is {S.length(es[i]):.0f} m long, and its corner houses need "
                                f"{legs[i] + legs[(i + 1) % n]:.0f} m.")
        cut = []
        while long > 1e-6:
            kind = r.weighted(tuple(sorted(kinds.items())))
            lo, hi = G._pair(K.spec(kind, style)["w"])
            w = lo + (hi - lo) * r.u()
            cut.append([kind, w, lo])
            if sum(q[1] for q in cut) >= long:
                break
        total = sum(q[1] for q in cut)
        if len(cut) > 1 and total - long > cut[-1][1] / 2 or len(cut) == 1 and long < 0.7 * cut[0][2]:
            total -= cut.pop()[1]
        middles.append([(k, w * long / total) for k, w, _lo in cut] if cut else [])
        if not cut and long > 0:                              # too short for a house: the corners take it
            legs[i] += long / 2
            legs[(i + 1) % n] += long / 2
    for i in range(n):
        c, (d0, d1) = o[i], (S.direction(es[i - 1]), S.direction(es[i]))
        n0, n1 = S.outward(es[i - 1]), S.outward(es[i])
        a, z = (c[0] - d0[0] * legs[i], c[1] - d0[1] * legs[i]), (c[0] + d1[0] * legs[i], c[1] + d1[1] * legs[i])
        k = deep * math.tan(turns[i] / 2)
        inner = (c[0] - d0[0] * k - n0[0] * deep, c[1] - d0[1] * k - n0[1] * deep)
        top = [c]
        if chamfer > 0.5 and turns[i] > 0.3 and legs[i] > chamfer + 2:
            top = [(c[0] - d0[0] * chamfer, c[1] - d0[1] * chamfer), (c[0] + d1[0] * chamfer, c[1] + d1[1] * chamfer)]
        q = [a, *top, z, (z[0] - n1[0] * deep, z[1] - n1[1] * deep), inner, (a[0] - n0[0] * deep, a[1] - n0[1] * deep)]
        shapes.append((corner, q, 1 + len(top)))
        s = legs[i]
        for kind, w in middles[i]:
            lo, hi = G._pair(K.spec(kind, style).get("d", [deep, deep]))
            dp = min(deep, max(min(lo, deep), min(hi, deep) - 1.5 * r.u()))
            p0 = (c[0] + d1[0] * s, c[1] + d1[1] * s)
            p1 = (p0[0] + d1[0] * w, p0[1] + d1[1] * w)
            shapes.append((kind, [p0, p1, (p1[0] - n1[0] * dp, p1[1] - n1[1] * dp), (p0[0] - n1[0] * dp, p0[1] - n1[1] * dp)], 1))
            s += w
    for i, (_k, q, _f) in enumerate(shapes):
        if S.self_crossing(q) or any(S.overlap(q, p, 0.1) for _j, p, _g in shapes[:i]):
            raise BuildingError(f"The block is too narrow for houses {deep:.0f} m deep on every side and a yard between them.")
    out: list = []
    for i, (kind, q, fronts) in enumerate(shapes):
        at = q[0]
        turn = math.degrees(math.atan2(q[1][1] - at[1], q[1][0] - at[0])) % 360.0
        near = [(S.in_frame(p, at, turn), 0.0) for j, (_k, p, _f) in enumerate(shapes) if j != i]
        want = dict(fixed or {})
        step = r.below(2 * height_steps + 1) - height_steps if height_steps else 0
        want.setdefault("storeys", max(1, min(B.STOREYS_MOST, base + step)))
        if want.get("roof") is None and K.spec(kind, style)["ridge"].get("along", 0) > 0:
            want.setdefault("ridge", "along")
        avoid = {out[-1].looks["wall"]} if out else set()
        if i == len(shapes) - 1 and out:
            avoid.add(out[0].looks["wall"])
        b = G.make(kind, own_number(number, i), style, outline=S.in_frame(q, at, turn), fronts=list(range(fronts)),
                   neighbours=near, fixed=want, avoid=avoid)
        b.at, b.turn = [round(at[0], 3), round(at[1], 3)], round(turn, 4)
        b.plot = {"front": 0.0, "fence": "none"}
        out.append(b)
    if varied:
        out = [G.varied(b) for b in out]
    if plan:
        found = T.plan(out, runs=[out + out[:1]])
        if repeats is not None:
            repeats.extend(found)
    return out
