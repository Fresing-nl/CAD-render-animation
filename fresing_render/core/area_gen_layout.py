"""Plots for the work in area_gen_uses. Coordinates are metres, before a quay is turned."""
import math

from . import area_work as W
from . import yard_goods as Y


def approaches(loops, access):
    """Cut spurs from the clear rectangle round the machine, before the sweep.
    Blind aisles are backed out along the same path. A fork has two arms.
    """
    if len(loops) == 1:
        return loops
    gate, end, across, back, near, _ = loops[0]
    if access == "dock":
        return [[gate, end]]
    if access == "elbow":
        return [[gate, end, across]]
    if access == "hook":
        return [[gate, end, across, back]]
    if access == "fork":
        return [[gate, end], [gate, near, back]]
    if access == "return":
        return [[gate, end, across, back, near]]
    return [loops[0]]


def _walk(site, doors):
    """Reserve a marked walking strip beside the inbound lane to the loading face."""
    if site.loose or not doors:
        return
    x, y = site.ways[0][0]
    dx, dy, _ = min(doors, key=lambda door: abs(door[0] - x))
    step = -1 if site.p["kind"] == "quay" else 1
    # Stay on the inside of the gatehouse, stop short of the building.
    side = -1 if x > 0 else 1
    u = x + side * 4.65
    start, stop = y + step * 17, dy - 1.7
    if step * (stop - start) < 3:
        return
    path = [(u, start), (u, stop), (dx, stop)]
    for a, b in zip(path, path[1:]):
        if math.dist(a, b) < .1:
            continue
        site.g.take(W.quad((a[0]+b[0])/2, (a[1]+b[1])/2, abs(b[0]-a[0])+1.5, abs(b[1]-a[1])+1.5))
        site.strip("pavers", [a, b], 1.5)
        for s in (-.72, .72):
            site.strip("yellow", [(i+s*(a[0]==b[0]), j+s*(a[1]==b[1])) for i, j in (a, b)], .075)


def _pitch(z):
    # Small training pitch. The run-off belongs to the zone, not the truck lane.
    a, b = z.L / 2 - 3, z.B / 2 - 2
    z.line("white", [(-a, -b), (a, -b), (a, b), (-a, b), (-a, -b)], .12)
    z.line("white", [(0, -b), (0, b)], .12)
    z.line("white", [(2.6 * math.cos(j * math.pi / 16), 2.6 * math.sin(j * math.pi / 16)) for j in range(33)], .1)
    for s in (-1, 1):
        z.put("goal", s * (a + .7), 0, 180 if s > 0 else 0)
        z.line("white", [(s * a, -4), (s * (a - 3), -4), (s * (a - 3), 4), (s * a, 4)], .1)


def _parking(z, what, fleet):
    """The short end of each bay opens onto the aisle. Preserve empty spaces even on busy days."""
    step = {"display": 2.7, "queue": 3.5, "machines": 4.2, "trucks": 3.5}[what]
    n = int(z.L / step)
    if what == "queue":
        z.line("white", [(-z.L / 2, -z.B / 2), (z.L / 2, -z.B / 2)], .35)
    for j in range(n + 1):
        x = (j - n / 2) * step
        z.line("white", [(x, -.5 * z.B), (x, .5 * z.B)], .11)
        if j == n:
            break
        x += step / 2
        if what == "queue":
            z.word(str(j + 1), x, -.5 * z.B + .6, .9)
        if what in ("display", "queue"):
            waiting = 1 + z.site.r.below(4) if what == "queue" else 1
            for m in range(waiting):
                if what == "display" and j and z.site.r.chance(.17):
                    continue
                i, seed, _, colour = z.site.shelf.one("car")
                y = m * 5.7 - 8.2 + z.site.r.between(-.25, .25) if what == "queue" else 0
                z.put(i, x, y, -90, seed=seed, look=colour)
        elif not j or z.site.r.chance(.8):
            v = ("digger", "loader", "telehandler")[j % 3] if what == "machines" else "truck"
            front, rear, _ = W.VEHICLES[v]
            fleet.append((v, *z.at(x, (front + rear) / 2), 90 * z.q - 90))


def _block(site, item, count, like, along=False):
    """Place a whole rank first. If it won't fit, shorten it without shrinking the goods."""
    a, b, _ = Y.size(item)
    gap = {"camp_tent": 3, "grain_bin": .9, "tower": 4, "hull": 2, "bund": 2, "tent": 3, "vessel": 4}.get(item, .7)
    for n in range(count, 0, -1):
        turns = (0,) if item == "arm" or along else (0, 1)
        z = site.zone(a + 1, n * (b + gap) - gap + 1, like, turns, gap=min(2, gap / 2))
        if z:
            for j in range(n):
                i, seed, _, colour = site.shelf.one(item)
                z.put(i, 0, (j - (n - 1) / 2) * (b + gap), 0, seed=seed, look=colour)
            if item.startswith("heap_"):
                z.blot("sandy", 0, 0, z.L, z.B, 0)
            elif not site.loose:
                z.corners()
            return z
    return None


def lay_out(site, rule, size, polygon, halls, doors, spot, base, asked, lost):
    kind, r = site.p["kind"], site.r
    k = "SML".index(size)
    front = min(y for x, y in polygon)
    near = site.near(*doors[0][:2]) if doors else site.by_way
    def waterside(x, y):
        return y - front

    posts, fleet = [], []
    dims = {"stock": (13 + k * 3, 7 + k), "boxes": (14 + 6.5 * k, 5.8), "crane": (18 + k * 4, 15.4),
            "waste": (10 + 3 * k, 4.6), "bays": (10.4 + k * 5.15, 6.2), "staff": (10.2, 2.6), "fuel": (7.2, 5.2),
            "charging": (8.1, 5.4), "offices": (17 + k * 3, 4), "display": (16.2, 5.5), "queue": (17.5, 26),
            "trucks": (14, 8), "machines": (16.8, 9.5), "pitch": (32 + 4 * k, 18 + 2 * k), "walk": (14, 5.8)}
    zones = list(rule.zones)
    if "access" in site.p:
        _walk(site, doors)
        # Repeated loading groups follow the useful edge of larger sites.
        if "stock" in zones and not site.loose:
            zones += ["stock"] * (k + 1)
        if "queue" in zones:
            centre = (min(x for x, y in polygon) + max(x for x, y in polygon)) / 2
            for side in (-1, 1):
                site.strip("white", [(centre+side*2, front+.5), (centre+side*2, front+9)], .17)
            W.arrow(site, centre, front+4, 270, 1.3)
        if "log_stack" in zones:
            zones += ["log_stack"] * (2 + 2*k)
        if "display" in zones and kind == "quay":
            zones += ["display"] * (4 + 2*k)
    if asked and "boxes" in zones:
        zones = ["boxes"] * math.ceil(asked / 2) + [z for z in zones if z != "boxes"]
    if "queue" in zones:
        # Keep a transverse lane free in front of every queue, including the outer ranks.
        west, east = min(x for x, y in polygon), max(x for x, y in polygon)
        site.g.take(W.quad((west + east) / 2, front + 4.5, east - west, 9))
        site.strip("yellow", [(west + 1, front + 3), (east - 1, front + 3)], .15)
        for x in (west + 10, east - 10):
            W.arrow(site, x, front + 6, 0 if x < 0 else 180, 1.4)
    got = 0
    for j, what in enumerate(zones):
        if what == "boxes" and asked is not None and got >= asked:
            continue
        like = site.by_way
        if "access" in site.p and what in ("stock", "log_stack", "pipes_big", "reel_l") and not site.loose:
            like = near
        elif what in ("staff", "charging", "walk"):
            like = near
        elif what in ("waste", "scrap", "bund"):
            like = site.off(0, 0)
        elif kind == "quay" and what in ("arm", "pots", "fish_boxes", "tower", "hopper", "vessel", "shore_power", "spreader"):
            like = waterside
        if what in ("panels", "tunnel"):
            # Parallel ranks either side of the access. Leave paths between hoop houses.
            left, right = min(x for x, y in polygon) + 2, max(x for x, y in polygon) - 2
            top = max(y for x, y in polygon) - 2
            dx, dy = (11.1, 5) if what == "panels" else (12.2, 6.3)
            cols = int((right - left) / dx)
            for col in range(cols):
                x = (left + right) / 2 + (col - (cols - 1) / 2) * dx
                for row in range(int((top - front) / dy)):
                    site.try_put(what, x, front + dy / 2 + .5 + row * dy, more=.1)
            continue
        if what == "queue":
            like = waterside
        if what not in dims:
            count = {"grain_bin": 4, "camp_tent": 4, "tower": 2, "hull": 3, "tent": 4, "pots": 5, "fish_boxes": 8, "reel_l": 5,
                     "pipes_big": 3, "bales_stack": 4, "scrap": 4, "frame": 3, "heap_gravel": 3}.get(what, 1)
            z = _block(site, what, count, like, kind == "quay" and what == "tower")
        else:
            length, width = dims[what]
            z = site.zone(length, width, like, (0,) if what == "queue" else (0, 1))
            if not z and what == "stock":
                z = site.zone(10, 5, like)
            if not z:
                continue
            if what == "queue" and z.q == 2:
                z = W.Zone(site, z.x, z.y, 0, z.L, z.B)
            if what == "stock":
                W.store(z, rule.stock, f"A{j}", r.pick(("", "gravel_new")) if site.loose else "concrete_old")
            elif what == "crane":
                W.crane_store(z, rule.stock, "A1")
            elif what == "boxes":
                got += W.boxes(z, 99 if asked is None else asked - got)
            elif what in ("display", "queue", "trucks", "machines"):
                _parking(z, what, fleet)
            elif what == "walk":
                z.box("pavers", -7, -2.9, 7, 2.9)
                for x in (-4, 0, 4):
                    z.put("shelter", x, 1.4)
                z.line("white", [(-7, -.1), (7, -.1)])
            else:
                {"pitch": _pitch, "staff": W.staff, "bays": W.bays, "fuel": W.fuel, "charging": W.charging,
                 "offices": W.offices, "waste": W.waste}[what](z)
        if z:
            posts.append((*z.at(0, -z.B / 2 - .8), z.q * 90 + 90))
    if "bale_round" in zones:
        # Bales left at intervals along the baler's passes, awaiting collection.
        west, east = min(x for x, y in polygon), max(x for x, y in polygon)
        top = max(y for x, y in polygon)
        for j in range(int((top-front)/8)):
            y = front + 4 + 8*j
            for i in range(int((east-west)/11)):
                x = west + 6 + 11*i + r.between(-3, 3)
                site.try_put("bale_round", x, y+r.between(-.7, .7), 90+r.between(-7, 7), more=1.)
    if asked and got < asked:
        lost.append(("containers", asked - got, asked))
    for h in halls:
        W.along_walls(site, h, rule.wall, 4 + k * 2)
    W.along_edge(site, polygon, rule.edge, (5 + k * 3) * (3 if "waste" in zones else 1))
    if rule.surface == "grass":
        for way in site.ways if "access" in site.p else site.ways[:1]:
            site.strip("gravel", way[::2], 3.2)
    if site.loose:
        # The track widens into a stoned entrance. Follow its actual bend.
        way = site.ways[0]
        site.strip("gravel_new", way[5:15], 5.2)
        site.strip("gravel", way[15:21], 4.7)
        site.blot("soil", *way[20], 4.4, 3, 0)
    W.ground(site, base, spot, site.ways, polygon)
    return posts, fleet
