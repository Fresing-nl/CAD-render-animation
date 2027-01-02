"""1046b. Two picks in the 1018 wall frame, metres, X right and Z up, Y into the wall.

Keep the surface independent of Blender. An opening, a projection and a missing
piece of wall are all rectangles that a route must avoid.
"""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass
from random import Random

from .building_pieces.mesh import Mesh

KINDS = dict(ivy="Ivy", vine="Deciduous climber", rain="Rain pipe", water="Water pipe", gas="Gas pipe",
             clips="Cable with clips", span="Hanging cable", awning="Awning", banner="Banner",
             washing="Washing line", tarp="Tarpaulin", net="Safety net", hoarding="Hoarding",
             scaffold="Scaffolding", sill="Stain under sill", leak="Pipe leak", rust="Rust under bolt",
             poster="Poster", notice="Notice", plate="Letter plate")
PIPES = dict(rain=(.048, "zinc grey"), water=(.016, "steel blue"), gas=(.021, "steel #c29336"),
             clips=(.009, "steel black"))
STEEL = "frame", "steel grey"
DARK = "frame", "steel dark"
CAPS = True, True


@dataclass(frozen=True)
class Wall:
    width: float
    height: float
    holes: tuple = ()  # left, right, bottom, top
    present: frozenset = frozenset()

    def clear(self, a, b, margin=0.):
        x, u = sorted((a[0], b[0]))
        z, v = sorted((a[1], b[1]))
        return (min(x, z, self.width-u, self.height-v) >= margin-1e-6 and
                not any(x < r+margin and u > l-margin and z < t+margin and v > s-margin
                        for l, r, s, t in self.holes))


def route(wall, a, b, gap):
    """Shortest rectilinear run with a small cost per elbow. Only turn at obstacle edges or a pick."""
    if not all(wall.clear(p, p, gap) for p in (a, b)):
        raise ValueError("Pick both ends on solid wall away from the edge")
    xs, zs = {a[0], b[0]}, {a[1], b[1]}
    for l, r, s, t in wall.holes:
        xs.update((l-gap-.001, r+gap+.001))
        zs.update((s-gap-.001, t+gap+.001))
    xs, zs = sorted(xs), sorted(zs)
    start = xs.index(a[0]), zs.index(a[1])
    todo = [(0., 0., start, -1, [a])]
    best = {}
    while todo:
        _, cost, (i, j), axis, path = heapq.heappop(todo)
        if path[-1] == b:
            return path
        if (i, j, axis) in best:
            continue
        best[i, j, axis] = cost
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k, h = i+di, j+dj
            if not (0 <= k < len(xs) and 0 <= h < len(zs)):
                continue
            q = xs[k], zs[h]
            if not wall.clear(path[-1], q, gap):
                continue
            turn = axis != abs(di)
            step = cost + math.dist(path[-1], q) + (.24 if turn else 0)
            remain = abs(b[0]-q[0])+abs(b[1]-q[1])
            heapq.heappush(todo, (step+remain, step, (k, h), abs(di), (path if turn else path[:-1])+[q]))
    raise ValueError("There is no clear way between those points")


def mix(p, q, t):
    return tuple(x+t*(y-x) for x, y in zip(p, q))


def pipe(m, kind, path):
    r, word = PIPES[kind]
    y = -r-.036
    points = [(x, y, z) for x, z in path]
    rounded = [points[0]]
    for a, p, b in zip(points, points[1:], points[2:]):
        l, h = math.dist(a, p), math.dist(b, p)
        d = min(2*r, .4*l, .4*h)
        u, v = mix(p, a, d/l), mix(p, b, d/h)
        rounded += [mix(mix(u, p, t), mix(p, v, t), t) for t in (0., .33, .67, 1.)]
    rounded.append(points[-1])
    look = ("gutter" if kind == "rain" else "frame", word)
    m.tube(rounded, r, look, 14, CAPS)
    for a, b in zip(points, points[1:]):
        length = math.dist(a, b)
        count = math.ceil(length/(.48 if kind == "clips" else 1.55))
        for i in range(count):
            t = (i+.5)/count
            x, _, z = mix(a, b, t)
            e = min(.2, (.009 if kind == "clips" else .019)/length)
            m.tube([mix(a, b, t-e), mix(a, b, t+e)], r+.005, DARK, 12, CAPS)
            m.box(x-.015, x+.015, y, 0., z-.018, z+.018, STEEL)
            for sign in (-1, 1):
                u, v = (x+sign*(r+.011), z) if a[0] == b[0] else (x, z+sign*(r+.011))
                m.box(u-.011, u+.011, y-.005, y+.005, v-.009, v+.009, DARK)
                m.tube([(u, y-.012, v), (u, y+.01, v)], .006, STEEL, 6, CAPS)
    if kind == "rain":
        for end, other in ((points[0], points[1]), (points[-1], points[-2])):
            m.tube([end, mix(end, other, min(.25, .085/math.dist(end, other)))], r+.005, look, 14, CAPS)


def climber(m, wall, kind, path, month, density, rng):
    # Old wood stays in winter. Branching is independent of the month.
    cover = (0, 0, .08, .42, .84, 1, 1, 1, .95, .7, .18, 0)[month-1]
    if kind == "ivy":
        cover = .79+.21*cover
    autumn = kind == "vine" and month >= 9
    runs = []
    for a, b in zip(path, path[1:]):
        n = max(1, math.ceil(math.dist(a, b)/.085))
        runs += [mix(a, b, j/n) for j in range(n)]
    runs.append(path[-1])
    wood = ("beam", "timber brown")
    for k in range(1+round(density*6)):
        last = (runs[0][0], -.035, 0.)
        twig = [last, (last[0], last[1], .045)]
        side = (-1)**k
        for i, (x, z) in enumerate(runs):
            t = i/(len(runs)-1)
            spread = side*(k*.118+.045)*math.sin(t*2.7)*(.82+.18*math.cos(10*t+k))
            u = x+spread+.045*math.sin(11*t+3*k)+rng.uniform(-.021, .021)
            if k == 0:
                u = x + .026*math.sin(1.7*i)
            if not wall.clear((last[0], last[2]), (u, z), .035 if i else 0):
                u = x
                if not wall.clear((last[0], last[2]), (u, z), .025):
                    break
            last = u, -.046-.017*math.sin(k+i*.37), z
            twig.append(last)
        if len(twig) < 2:
            continue
        m.tube(twig, [.003+.011*(1-j/len(twig)) for j in range(len(twig))], wood, 5)
        for i, p in enumerate(twig[1:]):
            for j in range(1+round(density*4)):
                a = rng.uniform(-2.5, 2.5)
                radius = rng.uniform(.048, .096)
                run = rng.uniform(.035, .21)
                x, y, z = p[0]+math.cos(a)*run, p[1]-rng.uniform(.02, .112), p[2]+math.sin(a)*run
                if not wall.clear((p[0], p[2]), (x, z), radius+.012):
                    continue
                m.tube([p, (x, y, z)], [.003, .001], wood, 3)
                if rng.random() >= cover:
                    continue
                # A shallow cup, with three pointed lobes and a notch at the stalk.
                tone = ("#8a3922", "#bb5729", "#d49733") if autumn else ("#31532e", "#547539", "#779343")
                colour = "plant", tone[(i+j+k) % 3]
                c, s = math.cos(a), math.sin(a)
                ring = [(x+radius*(u*c-v*s), y+radius*(.29*u+.38*abs(v)), z+radius*(u*s+v*c))
                        for u, v in ((-.36, 0), (-.58, -.35), (-.55, -.57), (-.17, -.48), (.12, -.68), (.23, -.42),
                                     (1, 0), (.27, .37), (.12, .68), (-.17, .48), (-.55, .57), (-.58, .35))]
                for v, w in zip(ring, ring[1:]+ring[:1]):
                    m.face([(x, y, z), v, w], colour, smooth=True)
                m.free.update({v: math.dist(v, (x, y, z))*.17 for v in ring})


def draw(wall, kind, a, b, *, depth=1., month=7, density=.6, seed=0, across=0.):
    """One piece. For a span, across is the second point's signed Y offset."""
    m = Mesh()
    m.free = {}  # vertex -> maximum travel in metres, absent for fixed hardware
    rng = Random(seed)
    if math.hypot(math.dist(a, b), across) < .12:
        raise ValueError("Pick two points farther apart")
    if kind in PIPES:
        pipe(m, kind, route(wall, a, b, PIPES[kind][0]+.108))
    elif kind in ('ivy', 'vine'):
        if b[1] < .12:
            raise ValueError("Pick the top of the plant above its roots")
        path = route(wall, (a[0], .095), b, .09)
        if not wall.clear((a[0], 0), path[0], 0):
            raise ValueError("Start this plant on clear ground")
        climber(m, wall, kind, path, month, density, rng)
    else:
        from .wall_shapes import fit
        fit(m, wall, kind, a, b, depth, across, rng)
    if not m.V:
        raise ValueError("There is too little clear wall here")
    return m


def automatic(wall, seed, amount=.45, month=7):
    """Stable thinning. Try the same candidates at every amount. One accent per chosen front."""
    rng = Random(seed)
    w, h = wall.width, wall.height
    if w < .7 or h < 1. or rng.random() >= amount or "scaffold" in wall.present:
        return None
    existing = wall.present
    offers = []
    # Keep rare site work together, with the net carried on the scaffold.
    if rng.random() < .045:
        offers.append((rng.choice(("net", "scaffold", "hoarding")), (.16, .15), (w-.16, h-.14)))
    xs = [.29, w-.29, w*.5]
    for x, u, z, v in wall.holes:
        xs += [x-.25, u+.25]
        if z > .7 and u-x > .44:
            offers.append(("sill", (x+.13, z-.12), (x+.13, max(.13, z-.7))))
        if v > 3. and u-x > 1.15 and v+.5 < h and "awning" not in existing:
            offers.append(("awning", (x, v+.34), (u, v+.34)))
    rng.shuffle(xs)
    for x in xs:
        if not .18 < x < w-.18:
            continue
        if "climber" not in existing:
            offers.append((rng.choice(("ivy", "vine")), (x, .21), (x, min(h-.2, 4.65))))
        offers.append((rng.choice(("notice", "plate", "poster")), (x-.17, 1.3), (x+.17, 1.72)))
        if "downpipe" not in existing:
            offers.append(("rain", (x, .19), (x, h-.19)))
        offers.append((rng.choice(("gas", "water")), (x, .21), (x, h-.25)))
    if h > 4 and w > 2:
        if "washing" not in existing:
            offers.append(("washing", (.25, h-.33), (w-.25, h-.36)))
        offers.append(("clips", (.22, h-.3), (w-.22, h-.3)))
    if not offers:
        return None
    if offers[0][0] not in ("net", "scaffold", "hoarding"):
        rng.shuffle(offers)
    for kind, a, b in offers:
        if max(a[1], b[1]) > h or kind in existing:
            continue
        try:
            return kind, draw(wall, kind, a, b, seed=seed, density=.48, month=month)
        except ValueError:
            continue
    return None
