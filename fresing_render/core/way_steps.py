"""Stationed meshes, flights and small spans (1035c). Local s runs along the
way, t to its left. Heights follow the finished line unless explicitly level.
All sizes in metres. See tasks/1035/REF-c.md for the construction estimates.
"""
from __future__ import annotations

from bisect import bisect_right
from itertools import pairwise
from math import ceil, cos, dist, hypot, pi, sin

RISER, FLIGHT, LANDING = .16, 12, 1.2
PLANK, BOARD, GRIP = .16, .045, .023


def stations(length, pitch):
    n = max(1, ceil(length / pitch))
    return [length * i / n for i in range(n + 1)]


def normal(a, b):
    x, y = b[0] - a[0], b[1] - a[1]
    d = hypot(x, y)
    return -y / d, x / d


def miter(a, b):
    # Limit spikes where a digitised line doubles back.
    d = max(.5, 1 + a[0]*b[0] + a[1]*b[1])
    return ((a[0]+b[0])/d, (a[1]+b[1])/d) if d > .5 else b


class Path:
    def __init__(self, line):
        self.line = line
        self.s = [0.]
        normals = []
        for a, b in pairwise(line):
            self.s.append(self.s[-1] + dist(a[:2], b[:2]))
            normals.append(normal(a, b))
        self.length = self.s[-1]
        self.left = [normals[0], *(miter(a, b) for a, b in pairwise(normals)), normals[-1]]
        if line[0][:2] == line[-1][:2]:
            self.left[0] = self.left[-1] = miter(normals[-1], normals[0])

    def at(self, s, t=0., z=0., level=None):
        i = min(len(self.s)-2, max(0, bisect_right(self.s, s)-1))
        f = (s-self.s[i]) / (self.s[i+1]-self.s[i])
        x, y, h = self.line[i]
        u, v, k = self.line[i+1]
        l, r = self.left[i:i+2]
        return (x + (u-x)*f + t*(l[0]+(r[0]-l[0])*f),
                y + (v-y)*f + t*(l[1]+(r[1]-l[1])*f),
                z + (h + (k-h)*f if level is None else level))


class Mesh:
    """Small lofts. Rings are counterclockwise as seen from the last end."""
    def __init__(self, path, detail):
        self.path, self.detail = path, detail
        self.verts, self.faces, self.materials = [], [], []

    def data(self):
        return dict(verts=self.verts, faces=self.faces, materials=self.materials)

    def ring(self, points):
        start = len(self.verts)
        self.verts.extend(points)
        return tuple(range(start, len(self.verts)))

    def face(self, ids, mat):
        self.faces.append(ids)
        self.materials.append(mat)

    def join(self, a, b, mat):
        for i in range(len(a)):
            self.face((a[i-1], a[i], b[i], b[i-1]), mat)

    def loft(self, mat, rings):
        last = None
        for points in rings:
            ids = self.ring(points)
            if last is None:
                self.face(ids[::-1], mat)
            else:
                self.join(last, ids, mat)
            last = ids
        self.face(last, mat)

    def slab(self, mat, a, b, l, r, z, depth, bevel=0., level=None):
        if b <= a or r <= l:
            return
        d = min(bevel, depth*.45, (b-a)*.2, (r-l)*.2) if self.detail == "near" else 0.

        def ring(inset, h):
            return [self.path.at(x, y, h, level) for x, y in (
                (a+inset, l+inset), (b-inset, l+inset), (b-inset, r-inset), (a+inset, r-inset))]
        rings = [ring(0, z-depth)]
        if d:
            rings.append(ring(0, z-d))
        rings.append(ring(d, z))
        self.loft(mat, rings)

    def rod(self, mat, p, q, radius, sides=8):
        """Tube between world points, including a vertical post."""
        length = dist(p, q)
        if length < 1e-6:
            return
        x, y, z = ((b-a)/length for a, b in zip(p, q))
        d = hypot(x, y)
        u = (-y/d, x/d, 0.) if d else (1., 0., 0.)
        v = (-z*u[1], z*u[0], x*u[1]-y*u[0])
        angles = [2*pi*i/sides for i in range(sides)]
        offsets = [tuple(radius*(a*cos(w)+b*sin(w)) for a, b in zip(u, v)) for w in angles]
        self.loft(mat, [[tuple(a+b for a, b in zip(c, off)) for off in offsets] for c in (p, q)])

    def stone(self, mat, s, t, x, y, top, depth, rng, n=8):
        angles = [(2*pi*(i+rng.uniform(-.17, .17))/n, rng.uniform(.78, 1.08)) for i in range(n)]
        self.loft(mat, [[self.path.at(s+x*cos(a)*r*k, t+y*sin(a)*r*k, h) for a, r in angles]
                        for k, h in ((.8, top-depth), (1., top-depth*.28), (.76, top))])


def rail(m, ss, t, heights, mat="steel", rope=False):
    at = m.path.at
    for s, h in zip(ss, heights):
        m.rod(mat, at(s, t, -.06, h), at(s, t, .97, h), .012 if rope else .032)
        if m.detail == "near" and not rope:
            m.rod("steel", at(s, t, 0, h), at(s, t, .024, h), .063)
    for (a, h), (b, k) in pairwise(zip(ss, heights)):
        for z in (.48, .96):
            m.rod(mat, at(a, t, z, h), at(b, t, z, k), GRIP if z > .5 else .014)


def _flags(m, a, b, l, r, level, depth, country, rng):
    """Split stone bedded in a continuous recessed joint, with worn corners."""
    m.slab("joint", a, b, l, r, -.018, depth, level=level)
    north = country in ("NO", "SE", "GB")
    cuts = stations(r-l, .88 if north else .58)
    for j in range(1,len(cuts)-1):
        cuts[j] += rng.uniform(-.24,.24)*(r-l)/(len(cuts)-1)
    for left, right in pairwise(cuts):
        x, y = l+left+.004, l+right-.004
        d = min(.009, (b-a)*.09, (y-x)*.12)
        top = rng.uniform(-.003, .003)
        chip = rng.uniform(.7,3.8)*d
        def rim(inset, h):
            lo, hi = a+d*.4+inset, b-d*.4-inset
            return [m.path.at(s,t,h,level) for s,t in (
                (lo+chip,x+inset),(hi-d,x+inset),(hi,x+inset+d),
                (hi,y-inset-d),(hi-d,y-inset),(lo+d,y-inset),(lo,y-inset-d),(lo,x+inset+chip))]
        mat = rng.choice(("stone","granite","bluestone" if north else "stone"))
        m.loft(mat, (rim(0,-depth),rim(0,top-d),rim(d,top)))


def steps(m, width, tags, guesses, country="", rng=None):
    path = m.path
    length, side = path.length, width/2
    low, high = path.line[0][2], path.line[-1][2]
    try:
        n = int(tags.get("step_count", ""))
    except (ValueError, TypeError):
        n = 0
    if not 1 <= n <= 2000:
        n = max(1, min(2000, round(abs(high-low)/RISER)))
        guesses.append("count")
    rise = (high-low)/n
    mat = tags.get("material", tags.get("surface"))
    mat = {"metal": "steel", "wooden": "wood", "paving_stones": "stone"}.get(mat, mat)
    if mat not in ("steel", "wood", "stone", "concrete"):
        mat = "concrete"
        guesses.append("material")
    ramp = tags.get("ramp:bicycle") == "yes" and width > .65
    walls = tags.get("wall") not in ("no", "none") and (tags.get("wall") or mat in ("stone", "concrete"))
    # Half a going on each bank. N risers, N-1 intervening goings.
    landings = (n-1)//FLIGHT
    extra = min(LANDING, length*.32/max(1, landings))
    going = (length-extra*landings)/n
    cuts = [0.] + [(i+.5)*going + i//FLIGHT*extra for i in range(n)] + [length]
    levels = [low + i*rise for i in range(n+1)]
    for i, (a, b) in enumerate(pairwise(cuts)):
        level = levels[i]
        edge = -side + (.23 if ramp else 0)
        if mat == "wood":
            m.slab("earth", a, b, edge, side, 0 if i in (0, n) else -.012, abs(rise)+.14, level=level)
            x = a if rise > 0 else max(a, b-.08)
            m.slab("wood", x, min(x+.08, b), edge, side, 0, abs(rise)+.1, .004, level)
            if m.detail == "near":
                for t in (edge+.08, side-.08):
                    m.rod("wood", path.at(x, t, -.25, level), path.at(x, t, .01, level), .028)
        else:
            depth = .045 if mat == "steel" else abs(rise)+.14
            tone = "granite" if mat == "stone" and i%5 in (1, 4) else mat
            if mat == "stone" and m.detail == "near" and i not in (0,n) and b-a > .04 and rng:
                _flags(m, a, b, edge, side, level, depth, country, rng)
            else:
                m.slab(tone, a, b, edge, side, 0, depth, 0 if i in (0, n) else .008, level)
            if mat == "concrete" and m.detail == "near" and i not in (0, n):
                x = a if rise > 0 else max(a, b-.032)
                m.slab(tone, x, min(x+.032, b), edge, side, .003, .015, .003, level)
            if m.detail == "near" and mat == "steel":
                for s in stations(b-a, .05)[1:-1]:
                    m.slab("grip", a+s-.008, a+s+.008, edge, side, .003, .003, level=level)
        if walls:
            for t in (-side-.06, side+.06):
                m.slab("stone", a, b, t-.06, t+.06, .24, abs(rise)+.55, .007, level)
    # The rail, wheel channel and support follow the nosings and stay level at landings.
    profile = [(0., low)] + [(s, max(levels[i:i+2])) for i, s in enumerate(cuts[1:-1])] + [(length, high)]
    for (a, h), (b, k) in pairwise(profile):
        for t in (-side+.055, side-.055):
            if mat == "steel":
                m.rod("steel", path.at(a, t, -.12, h), path.at(b, t, -.12, k), .086, 4)
        if ramp:
            for t, w, z in ((.125, .078, .008), (.043, .005, .044), (.207, .005, .044)):
                m.loft("steel", [[path.at(s, -side+t+y, dz, level) for y, dz in
                                   ((-w, -.012), (w, -.012), (w, z), (-w, z))]
                                  for s, level in ((a, h), (b, k))])
    if tags.get("handrail") != "no":
        picks = [i for i in range(len(profile)) if i % 3 == 0 or i == len(profile)-1 or i % FLIGHT in (0, 1)]
        for t in (side-.055, -side+.025):
            rail(m, [profile[i][0] for i in picks], t, [profile[i][1] for i in picks])
    return dict(count=n, rise=rise, landings=landings, material=mat, surface=mat)


def bridge(m, width, kind, rng, plank=False):
    """The input line is already the walking level, including sag on rope spans."""
    p = m.path
    half = width/2
    timber = kind in ("wood", "rope")
    ss = sorted(set(p.s + stations(p.length, 1.45 if kind != "rope" else .62)))
    depth = min(.78, .13+p.length*.012)
    if timber and m.detail != "far":
        for a, b in pairwise(stations(p.length, PLANK)):
            gap = min(.006, (b-a)*.05)
            m.slab(rng.choice(("wood", "wood", "oak")), a+gap if a else a,
                   b-gap if b < p.length else b, -half, half, 0, BOARD,
                   .003 if a and b < p.length else 0)
            if m.detail == "near":
                for t in (-half*.72, half*.72):
                    m.rod("grip", p.at((a+b)/2, t, -.002), p.at((a+b)/2, t, .002), .011)
    else:
        for a, b in pairwise(ss):
            m.slab("wood" if timber else kind, a, b, -half, half, 0, BOARD if timber else .14)
    if timber and m.detail == "near":
        for s in (0, max(0,p.length-.29)):
            m.slab("stone", s, min(s+.29,p.length), -half-.09, half+.09, -depth-BOARD, .34, .015)
        for sign in (-1, 1):
            t = sign*(half-.045)
            for a, b in pairwise(ss):
                m.slab("oak", a, b, t-.043, t+.043, .075, .13, .004)
    for sign in (-1, 1):
        t = sign * half * .72
        for a, b in pairwise(ss):
            if kind == "rope":
                m.rod("rope", p.at(a, t, -.063), p.at(b, t, -.063), .027)
            else:
                m.slab(kind, a, b, t-.065, t+.065, -BOARD if timber else -.14, depth)
                if kind == "steel":
                    m.slab(kind, a, b, t-.125, t+.125, -.12-depth, .025)
        if not plank:
            rail(m, ss, sign*(half-.045), [p.at(s)[2] for s in ss],
                 kind if timber else "steel", kind == "rope")
        if kind == "rope":
            for s in (0, p.length):
                m.rod("wood", p.at(s, sign*(half-.045), -.5), p.at(s, sign*(half-.045), 1.18), .074)
        if kind in ("steel", "wood") and p.length > 18:
            # Through trusses. The upper and lower chords meet each diagonal
            # over a transverse floor beam. No invented piers in the stream.
            t = sign*(half+.08)
            top = max(1.55, p.length/10)
            bottom = -depth*.65
            bays = stations(p.length, 2.8)
            for i, (a, b) in enumerate(pairwise(bays)):
                for h in (bottom, top):
                    m.rod(kind, p.at(a, t, h), p.at(b, t, h), .115, 4)
                start, end = (top, bottom) if i%2 else (bottom, top)
                m.rod(kind, p.at(a, t, start), p.at(b, t, end), .085, 4)
            for a in bays:
                m.rod(kind, p.at(a, t, bottom), p.at(a, t, top), .085, 4)
                if sign > 0:
                    m.rod(kind, p.at(a, -t, bottom), p.at(a, t, bottom), .105, 4)
    if kind != "rope":
        for s in (0, max(0., p.length-.25)):
            m.slab("concrete", s, min(s+.25, p.length), -half, half, -depth-(BOARD if timber else .14), .48)
