"""Rooms joined to a wall, and changes to the ground section."""
import math
from copy import deepcopy

from .. import building as B
from .. import building_check as C
from .. import building_gen as G
from .. import building_shape as S
from . import Rule

HOME = "home farm shop"
RULES = {
    "rear_extension": Rule("back", .23, 3.6, 2.8, uses=HOME),
    "side_extension": Rule("side", .12, 4, 3, uses=HOME),
    "l_wing": Rule("back", .07, 3.8, 5, uses=HOME, original=True),
    "t_wing": Rule("back", .06, 3.6, 4.5, uses=HOME, original=True),
    "outshot": Rule("back", .05, 2.5, 2, uses=HOME),
    "conservatory": Rule("back", .1, 4, 3, since=1850, uses=HOME),
    "sun_room": Rule("back", .08, 3.6, 2.6, since=1900, uses=HOME),
    "stair_tower": Rule("side", .07, 3, 3, uses="home public work shop"),
    "garage": Rule("side", .18, 5.8, 3.5, since=1910, uses=HOME),
    "carport": Rule("side", .12, 5.5, 3.2, since=1930, uses=HOME),
    "lean_to": Rule("side", .08, 3.2, 2.1, uses="store farm home"),
    "closed_porch": Rule("front", .08, 2.3, 1.95, uses=HOME),
    "basement": Rule("well", .08, 1.5, .95, uses=HOME),
    "plinth_storey": Rule("slope", .05, 4, .25, uses=HOME, original=True),
}


def _letter(b, opening):
    for ch in "zyxwvutsrqponmlkjihgfedcba":
        if ch not in b.openings or b.openings[ch] == opening:
            b.openings[ch] = opening
            return ch
    raise B.BuildingError("There are no letters left for an extra opening.")


def _fabric(site, i, ring, storeys):
    """Trial on a copy. Move openings at the junction to the new outside wall."""
    b, key = deepcopy(site.b), site.key
    p = b.parts[0]
    looks = site.period
    glass = key in ("conservatory", "sun_room")
    pitch = 8 if key in ("lean_to", "outshot", "conservatory") else 2
    rise = site.d * math.tan(math.radians(pitch))
    heights = list(p.heights[:storeys])
    heights[-1] = round(heights[-1] - rise - .12, 3)
    if min(heights) < 2.15:
        return
    roof = B.Roof("mono", pitch, low=0, ends=[1, 2, 3])
    glazing = "glass clear" if site.legacy else "glass glass_home"
    q = B.Part("grow_" + key, [tuple(pt) for pt in ring], heights=heights, base=p.base, roof=roof,
               looks={"wall": looks["wall"], "frame": looks["frame"],
                      "roof": glazing if key == "conservatory" else "sheet_seam grey"},
               walls=[B.Wall(p.walls[i].role), B.Wall(), B.Wall("joint"), B.Wall()])
    if key == "carport":
        q.body = "posts"
    b.parts.append(q)
    door = key == "closed_porch"
    moved = []
    covers = B.covers(b, p, i)
    for o in B.openings(b, p, i):
        if not any(o.u0 < hi and o.u1 > lo and o.z1 > bot and o.z0 < top
                   for lo, hi, bot, top in covers):
            continue
        slot = o.slot(p.id, i)
        if o.storey < 0 or slot in b.edits or slot in b.things or q.body == "posts":
            return
        if o.kind in B.WAYS_IN:
            if key in ("garage", "stair_tower") or o.kind != "door":
                return
            door = True
        moved.append(slot)
        row = p.walls[i].rows[o.storey]
        p.walls[i].rows[o.storey] = row[:o.bay] + "-" + row[o.bay+1:]
    if key == "closed_porch" and not any(o.kind == "door" and o.slot(p.id, i) in moved for o in B.openings(site.b, site.p, i)):
        return
    if q.body == "walls":
        w = S.length(ring[:2])
        window = _letter(b, B.Opening("window", min(1.4, w-.65), 1.78 if glass else 1.32,
                                      .24 if glass else .72, .82 if glass else 0,
                                      {"leaves": looks["leaves"], "opens": looks["opens"]}))
        face = q.walls[0]
        face.margin = .15
        face.rows = [window] * storeys
        if door:
            entry = _letter(b, B.Opening("door", .92, 2.04, 0, words={"panel": "half_glazed"}))
            face.rows[0] = entry + (window if w >= 3.5 else "")
        if glass:
            q.walls[1].rows = q.walls[3].rows = [window] * storeys
        if key == "garage":
            end = 1 if ring[1][1] < ring[0][1] else 3
            q.walls[end] = B.Wall("front", [_letter(b, B.Opening("gate", 2.55, 2.08, 0,
                                                                 words={"opens": "roll"}))])
    if C.check(b, site.options["neighbours"]):
        return
    site.b.parts[:], site.b.openings = b.parts, b.openings
    site.p = b.parts[0]
    site.openings.clear()
    site.occupied.append(ring)
    return site.add(ring, q.base, B.eaves(q)+rise, i, part=q.id, storeys=storeys, moved=moved,
                    flashing=.12, fall=math.tan(math.radians(pitch)), outlet=ring[0], low_edge=0)


def front_door(b, item):
    """The actual outer threshold after moving the entrance and applying any hand edits."""
    porch = B.part(b, item["part"])
    edge = B.wall_edges(porch)[0]
    dx, dy = S.direction(edge)
    x, y = edge[0]
    for door in B.openings(b, porch, 0):
        if door.kind == "door" and door.storey == 0:
            item["slot"] = door.slot(porch.id, 0)
            item["detail"]["front_door"] = [[x + dx*u, y + dy*u] for u in (door.u0, door.u1)]
            break


def place(site, rule):
    p, key = site.p, site.key
    if p.taper != 1 or p.body != "walls" or any(x["part"] for x in site.items):
        return False
    if rule.mount in ("well", "slope"):
        for i, length in site.edges_for("back", "side"):
            width = min(length-.4, site.w)
            if width < 1:
                continue
            ring = site.box(i, .2, .2+width, site.d)
            if site.clear(ring, -2.45, .01):
                return site.add(ring, -2.45, .01, i, floor=-2.45, ceiling=p.base,
                                basement=p.outline, window=[.25, width-.25, -1.6, -.25],
                                grate=key == "basement", grade=[0, -2.45] if key == "plinth_storey" else [0, 0],
                                outlet=ring[0], fall=.02)
        return False
    count = site.wish.get("storeys", 1)
    if key in ("rear_extension", "side_extension", "l_wing", "t_wing") and "storeys" not in site.wish:
        count = 2 if len(p.heights) > 1 and site.roll(key+"/two") < .22 else 1
    if key == "stair_tower":
        count = len(p.heights)
    if count > len(p.heights) or min(site.w, site.d) < 2*site.b.wall + 1.02:
        return False
    for i, length in site.edges_for(rule.mount):
        width = site.w if "w" in site.wish else min(length-.3, site.w)
        if width < 2*site.b.wall+1.02 or width > length-.1:
            continue
        start = (length-width)/2
        if key == "l_wing":
            start = .05
        if key == "closed_porch":
            doors = [o for o in B.openings(site.b, p, i) if o.kind == "door"]
            if not doors:
                continue
            start = max(.05, min(length-width-.05, (doors[0].u0+doors[0].u1-width)/2))
        ring = site.box(i, start, start+width, site.d)
        if (site.clear(ring, 0, B.floors(p)[count]) and site.returns_clear(i, ring, 0, B.floors(p)[count])
                and _fabric(site, i, ring, count)):
            return True
    return False
