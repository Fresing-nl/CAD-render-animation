"""1035d. Through ways for Real place, in local metres. See tasks/1035/d-API.md.

Make each piece in (metres along, metres left, metres up), then bend all
its vertices with the same frames. A joint is never two independent rings.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math

import numpy as np

from . import rail_tunnel_shapes, real_roads
from .place_extras import CLEAR, DEPTH
from .rail_work_mesh import Mesh, tube
from .tunnel_kinds import WALL, applies, choose


@dataclass(frozen=True)
class End:
    line: tuple
    level: float
    width: float
    crossfall: float
    direction: tuple
    surface: str


@dataclass
class Part:
    name: str
    material: str
    co: np.ndarray
    loops: np.ndarray
    counts: np.ndarray
    local: np.ndarray


@dataclass
class Tunnel:
    name: str
    reason: str = ""
    guesses: tuple = ()
    kind: str = ""
    section: str = ""
    construction: str = ""
    cover: float | None = None
    ends: list = field(default_factory=list)
    cuts: list = field(default_factory=list)
    parts: list = field(default_factory=list)
    lights: list = field(default_factory=list)
    rail: object = None


class _Line:
    def __init__(self, points):
        p = np.asarray(points, float)
        if p.ndim != 2 or p.shape[1] != 3 or not 2 <= len(p) <= 20000 or not np.isfinite(p).all():
            raise ValueError("Give at least two tunnel points with finite levels.")
        dp = np.diff(p, axis=0)
        ds = np.linalg.norm(dp[:, :2], axis=1)
        if np.any(ds < .001) or np.any(abs(dp[:, 2]) > ds * .2):
            raise ValueError("The tunnel has a repeated point or a grade above 20%.")
        self.s = np.r_[0., ds.cumsum()]
        self.length = self.s[-1]
        if not 2 <= self.length <= 20000:
            raise ValueError("The tunnel needs a length between 2 m and 20 km.")
        self.tangent = t = dp[:, :2] / ds[:, None]
        n = t[:, ::-1] * [-1, 1]
        den = 1 + np.sum(n[1:] * n[:-1], axis=1)
        if np.any(den < .5):
            raise ValueError("The tunnel turns too sharply.")
        self.normal = np.vstack((n[0], (n[:-1] + n[1:]) / den[:, None], n[-1]))
        self.p = p

    def xyz(self, local):
        s, y, z = np.asarray(local).reshape(-1, 3).T
        a = np.clip(np.searchsorted(self.s, s, side="right") - 1, 0, len(self.s) - 2)
        f = ((s - self.s[a]) / (self.s[a+1] - self.s[a]))[:, None]
        # Outside the bore use the level of the lip. The ramp has its own rise.
        q = self.p[a] + f * (self.p[a+1] - self.p[a])
        q[:, 2] = z + np.interp(s, self.s, self.p[:, 2])
        for end, mask in ((0, s < 0), (-1, s > self.length)):
            q[mask, :2] = self.p[end, :2] + (s[mask] - self.s[end])[:, None] * self.tangent[end]
        n = self.normal[a] + f.clip(0, 1) * (self.normal[a+1] - self.normal[a])
        q[:, :2] += y[:, None] * n
        return q

    def samples(self, step):
        return np.unique(np.r_[self.s, np.arange(0., self.length, step)])


class _Draw(Mesh):
    """Reuse the railway's chamfered blocks and bars, with our own finishes."""
    def __init__(self, result, route, section, detail, edits, seed):
        super().__init__(seed)
        self.out, self.r, self.c, self.edits = result, route, section, edits
        self.near, self.far = detail == "near", detail == "far"
        self.length = route.length
        self.groups = {}
        self.offset = 0.
        self.prefix = ""
        self.profile = section.profile({"near": 40, "normal": 20, "far": 10}[detail])
        self.s = route.samples(8 if self.far else 3)

    def add(self, V, faces, mat, *args, **kw):
        group = self.prefix + mat
        vertices, loops, counts = self.groups.setdefault(group, ([], [], []))
        v = np.asarray(V, float).reshape(-1, 3)
        base = sum(map(len, vertices))
        vertices.append(v + [0, self.offset, 0])
        for f in faces if isinstance(faces, (tuple, list)) else (faces,):
            if len(f):
                loops.append(np.asarray(f, np.int32).ravel() + base)
                counts.append(np.full(len(f), f.shape[1], np.int32))

    def publish(self):
        for group, (vertices, loops, counts) in self.groups.items():
            name = self.out.name + "/" + group
            edit = self.edits.get(name, {})
            if edit.get("delete") or not loops:
                continue
            local = np.concatenate(vertices)
            co = self.r.xyz(local) + _move(edit)
            self.out.parts.append(Part(name, edit.get("material", group.split("/")[-1]), co,
                                       np.concatenate(loops), np.concatenate(counts), local))

    def grid(self, v, mat):
        """Join corresponding points in successive open sections."""
        n, k = v.shape[:2]
        i = np.arange(n*k).reshape(n, k)[:-1, :-1].ravel()
        self.add(v, np.stack((i, i+k, i+k+1, i+1), 1), mat)

    def box(self, x, y, z, a, b, h, mat, bevel=0.):
        q = np.stack(np.broadcast_arrays(x, y, z), -1).reshape(-1, 3)
        self.boxes(q, [a/2, 0, 0], [0, b/2, 0], [0, 0, h/2], mat, bevel if self.near else 0)

    def strip(self, s, y, z, width, mat):
        y = np.broadcast_to(y, s.shape)
        v = np.column_stack((s, y, np.broadcast_to(z, s.shape)))
        dy = np.array([0, width/2, 0])
        self.grid(np.stack((v-dy, v+dy), 1), mat)


def _move(edit):
    move = np.asarray(edit.get("move", (0, 0, 0)), float)
    if move.shape != (3,) or not np.isfinite(move).all():
        raise ValueError("Give a finite movement in three directions.")
    return move


def _check(r, c, ground, crossings, layer):
    radius = c.radius if c.shape == "round" else c.half
    extent = radius + WALL + max(c.centres) + (1.4 if c.use == "road" and r.length >= 100 else 0)
    width = np.linalg.norm(np.diff(r.normal, axis=0), axis=1) * extent
    if np.any(width >= np.diff(r.s)):
        raise ValueError("The inside wall folds over in this bend.")
    for at, level, use, other in crossings:
        if use not in CLEAR or not 0 <= at <= r.length or not math.isfinite(level):
            raise ValueError("The crossing needs a position, level and kind.")
        dz = level - np.interp(at, r.s, r.p[:, 2])
        if other == layer or (other > layer) != (dz > 0):
            raise ValueError("The crossing levels disagree with the map layers.")
        need = c.crown + WALL + DEPTH.get(use, .5) if dz > 0 else CLEAR[use] + WALL
        if abs(dz) < need:
            raise ValueError(f"The crossing needs {need:.2f} m between levels.")
    # Sample both shoulders too. A hillside can fail away from the centre.
    s = r.samples(.5)
    least = math.inf
    for centre in c.centres:
        for chunk in np.array_split(s, math.ceil(len(s)/2048)):
            x, y = np.meshgrid(chunk, np.linspace(-extent + max(c.centres), extent - max(c.centres), 17))
            q = r.xyz(np.column_stack((x.ravel(), y.ravel()+centre, np.zeros(x.size))))
            h = np.asarray(ground(q[:, 0], q[:, 1])) - q[:, 2] - c.crown - WALL
            if not np.isfinite(h).all():
                raise ValueError("The ground over the tunnel has missing heights.")
            least = min(least, float(h.min()))
    if least < -1e-7:
        raise ValueError(f"The roof needs {-least:.2f} m more ground above the way.")
    return least


def _rings(d, s, inset=0.):
    """Expand the whole section into a lay-by, with a tapered return."""
    y, z = d.profile.T
    bay = np.zeros_like(s)
    for x in d.bays:
        bay = np.maximum(bay, np.clip((12 - abs(s-x))/6, 0, 1))
    yy = y[None] * (1 - inset / d.c.half) + bay[:, None] * 1.4 * np.maximum(y/d.c.half, 0)
    return np.stack(np.broadcast_arrays(s[:, None], yy, z[None]*(1-inset/d.c.crown)), 2)


def _lining(d):
    c, L = d.c, d.length
    d.bays = np.arange(L/2 % 180, L-24, 180) if c.use == "road" and L >= 100 else []
    d.bays = [x for x in d.bays if x >= 24]
    s = np.unique(np.r_[d.s, [x+o for x in d.bays for o in (-12, -6, 0, 6, 12)]])
    inner, outer = _rings(d, s), _rings(d, s, -WALL)
    mat = "tile" if c.use == "path" else "rock" if c.kind == "rock" else "lining"
    if mat == "lining" and c.shape != "round":
        d.grid(inner[:, :2], mat)
        d.grid(inner[:, 1:-1], "soffit")
        d.grid(inner[:, -2:], mat)
    else:
        d.grid(inner, mat)
    d.grid(outer[:, ::-1], "shell")
    d.grid(inner[:, [0, -1]], c.surface)
    for i in (0, -1):
        d.grid(np.stack((inner[i], outer[i]), 0), "reveal")
    if d.far:
        return
    spacing = 6 if c.shape != "round" else 1.8
    for x in np.arange(spacing, L-.05, spacing):
        d.grid(_rings(d, np.array([x-.014, x+.014]), .008), "joint")
    if c.use in ("culvert", "animal"):
        return
    w = c.width / 2
    for side in (-1, 1):
        if c.use == "canal" and side < 0:
            continue
        edge = inner[:, 0 if side < 0 else -1, 1]
        kerb = .15 if c.use != "canal" else .4
        foot = side*(w+.07)
        def row(y, z):
            return np.stack(np.broadcast_arrays(s, y, z), 1)
        d.grid(np.stack((row(foot, 0), row(foot, kerb-.025), row(foot+.025*side, kerb),
                         row(edge, kerb)), 1), "kerb")
        for i in (0, -1):
            d.add([[s[i], foot, 0], [s[i], edge[i], 0], [s[i], edge[i], kerb],
                   [s[i], foot+.025*side, kerb], [s[i], foot, kerb-.025]],
                  [np.array([[0, 1, 2, 3]]), np.array([[0, 3, 4]])], "kerb")
        if c.use == "canal":
            continue
        d.strip(s, side*(w+.018), .004, .085, "drain")
        if c.use == "road":
            d.strip(s, side*(w-.12), .006, .12, "white")
            if c.shape != "round":
                for z, height, finish in ((.15, .41, "plinth"), (1.03, .065, "band"), (3.15, .025, "joint")):
                    y = edge-side*.014
                    d.grid(np.stack((row(y, z), row(y, z+height)), 1), finish)
        if d.near:
            for x in d.rng.uniform(.25, L-.25, int(L/9)+1):
                high = d.rng.uniform(.5, min(2.4, c.height))
                z = np.linspace(.16, high, 6)
                e = _rings(d, np.array([x]))[0, 0 if side < 0 else -1, 1]
                for _ in range(4):
                    width = d.rng.uniform(.004, .031, len(z))
                    z[0] = d.rng.uniform(.16, z[1])
                    y = e*(c.side(z)-.009)/c.half
                    a = x+d.rng.uniform(-.1, .1)
                    d.grid(np.stack([np.column_stack((a+sg*width, y, z)) for sg in (-1, 1)]), "damp")
    if c.use == "road" and c.width >= 5:
        for x in np.arange(.3, L-.1, 9):
            b = min(x+3, L)
            d.strip(np.r_[x, s[(s>x) & (s<b)], b], 0, .008, .135, c.paint)
    if c.use == "canal":
        return
    for x in d.bays:
        y = c.side(1.2) * (1+1.4/c.half)
        d.box(x, y-.09, 1.31, 1.42, .2, 2.32, "frame", .045)
        d.box(x, y-.20, 1.26, 1.18, .05, 2.16, "door", .02)
        d.box(x, y-.26, 1.1, .95, .09, .07, "steel")
        _sign(d, x, y-.22, 2.68)
    _equipment(d)


def _sign(d, x, y, z):
    d.box(x, y, z, .86, .075, .42, "exit", .018)
    # Backlit directional arrow on the face.
    d.box(x, y-.043, z, .46, .014, .062, "symbol")
    direction = 1 if x >= d.length/2 else -1
    for sg in (-1, 1):
        d.boxes([[x+direction*.17, y-.043, z+.052*sg]], [.082*direction, 0, -.065*sg],
                [0, .007, 0], [.018*direction, 0, .023*sg], "symbol")


def _equipment(d):
    c, L = d.c, d.length
    path = c.use == "path"
    h = c.crown
    # Lamps on rails, closer together in the adaptation zones at both ends.
    step = 5 if path else 12
    x = np.arange(1., L-.45, step/2)
    x = x[(np.minimum(x, L-x) < 30) | (np.arange(len(x)) % 2 == 0)]
    for sg in (-1, 1):
        y = sg * min(.53*c.half, c.half-.22)
        top = h
        if c.shape == "horseshoe":
            top = c.height + .48*c.half*math.sqrt(1-(y/c.half)**2)
        elif c.shape == "round":
            top = c.height/2 + math.sqrt(c.radius**2-y**2)
        d.box(x, y, top-.12, .88, .24, .24, "housing", .025)
        d.box(x, y, top-.25, .79, .19, .035, "lamp", .012)
        for X in x:
            d.out.lights.append(tuple(d.r.xyz([[X, y+d.offset, top-.31]])[0]))
    if path:
        return
    s = d.s
    # Keep the emergency door side clear.
    y = .11-c.side(2.95)
    d.strip(s, y, 2.95, .22, "tray")
    d.box(np.arange(.4, L, 3), y, 2.91, .05, .26, .08, "steel")
    for i in range(3 if d.near else 1):
        q = np.column_stack((s, np.full_like(s, y+.06*(i-1)), np.full_like(s, 2.99)))
        d.bars(q[:-1], q[1:], tube(.036, 8), [0, 0, 1], "cable")
    for x in np.arange(14, L-2, 40):
        if all(abs(x-b) > 13 for b in d.bays):
            _sign(d, x, c.side(2.2)-.08, 2.2)
    if h < CLEAR["road"] + 1.2 or c.half < 2:
        return
    for x in np.arange(35, L-6, 100):
        z = h-.78
        for y in (-.62, .62):
            d.bars([[x-1.6, y, z]], [[x+1.6, y, z]], tube(.4, 24), [0, 0, 1], "steel")
            for side in (-1, 1):
                a = x+side*1.6
                d.bars([[a-.055, y, z]], [[a+.055, y, z]], tube(.428, 24), [0, 0, 1], "rim")
                a += side*.065
                d.bars([[a-.012, y, z]], [[a+.012, y, z]], tube(.367, 24), [0, 0, 1], "fan")
                if d.near:
                    for theta in np.arange(8)*math.pi/4:
                        v = np.array([0, math.cos(theta), math.sin(theta)])
                        d.boxes([[a+.02*side, y, z]+.19*v], [.016, 0, 0], v*.16,
                                np.cross([.044, 0, 0], v), "housing")
                d.box(x+side*.88, y, h-.2, .085, .09, .52, "steel")


def _path(d):
    """Tile courses and an invented wave frieze. The mirror looks back up the ramp."""
    L, c = d.length, d.c
    for side in (-1, 1):
        for z in np.arange(.3, min(c.height, 2.8), .3):
            y = side*(c.side(z)-.015)
            d.grid(np.stack([np.column_stack((d.s, np.full_like(d.s, y), np.full_like(d.s, z+dz)))
                             for dz in (0, .009)]), "grout")
        if d.near and c.shape == "box":
            d.box(np.arange(.6, L, .6), side*(c.half-.006), c.height/2, .007, .01, c.height, "grout")
        x = np.linspace(0, L, math.ceil(L/.15)+1)
        for i, mat in enumerate(("blue", "aqua", "ochre")):
            z = 1.12+.32*np.sin(x*1.1 + side)+.17*np.sin(.39*x)+.155*i
            d.grid(np.stack([np.column_stack((x, side*(c.side(z+dz)-.026), z+dz))
                             for dz in (0, .135)]), mat)
        s = 1 if side < 0 else L-1
        y = side * (c.side(2.13)-.19)
        d.box(s, y, 2.13, .08, .42, .07, "steel")
        # A shallow spherical cap, canted towards the centre of the passage.
        a = np.linspace(0, math.tau, 33)
        axis = np.array([side*.8, -side*.6, 0])
        v = np.outer(np.cos(a), [.6, .8, 0]) + np.outer(np.sin(a), [0, 0, 1])
        mid = np.array([s, y, 2.13])
        d.grid(np.stack([mid + v*r + axis*b for r, b in ((.28, 0), (.28, .065), (.25, .075))]), "rim")
        d.grid(np.stack([mid+v*r+axis*(.075+.7*(.25**2-r*r)) for r in np.linspace(.25, .001, 9)]), "mirror")
    s = np.clip(d.r.s[np.argmin(d.r.p[:, 2])], .25, L-.25)
    d.box(s, 0, .002, .27, c.width, .004, "drain")
    d.box(s, np.arange(-c.width/2+.03, c.width/2, .055), .006, .26, .018, .006, "steel")


def _mouth(d, end, ground):
    c = d.c
    x, sg = (0., -1) if end == 0 else (d.length, 1)
    w, h = c.half, c.crown
    city = c.kind == "city"
    path = city and c.use == "path"
    extra = 1.65 if path else 0
    reach = max(w, c.radius if c.shape == "round" else w) + .8
    q = d.r.xyz([[x, d.offset, 0]])[0]
    depth = float(np.asarray(ground(q[:1], q[1:2])).ravel()[0])-q[2]
    rise = depth if city else 0.
    length = max(6., rise/.05)
    if length > 240:
        raise ValueError("There is no room for a ramp at this depth.")
    gap = 0 if city or c.kind == "twin" else .70
    left, right = -w-gap, w+gap+extra
    cut = [[u, d.offset+y, 0] for u, y in ((x, left), (x, right), (x+sg*length, right), (x+sg*length, left))]
    d.out.cuts.append(d.r.xyz(cut)[:, :2])
    s = np.linspace(0, length, math.ceil(length/.5)+1)
    a, z = x+sg*s, rise*s/length
    d.strip(a, 0, z, 2*(w+gap), c.surface)
    if c.use == "road":
        for side in (-1, 1):
            d.strip(a, side*(c.width/2-.12), z+.006, .12, "white")
    for y, side in ((left, -1), (right, 1)):
        pts = d.r.xyz(np.column_stack((a, np.full_like(a, d.offset+y), z)))
        upper = np.asarray(ground(pts[:, 0], pts[:, 1])) - pts[:, 2] + z
        if not np.isfinite(upper).all():
            raise ValueError("The approach lies beyond the known ground.")
        top = np.maximum(upper+.12, z+.12)
        def row(offset, level):
            return np.column_stack((a, np.full_like(a, y+offset*side), level))
        d.grid(np.stack((row(0, z-.12), row(0, top), row(.32, top), row(.32, upper-.2)), 1),
               "rock" if c.kind == "rock" else "wall")
        for i in (0, -1):
            d.grid(np.array([[row(0, z-.12)[i], row(.32, z-.12)[i]],
                             [row(0, top)[i], row(.32, top)[i]]]), "wall")
        if city:
            d.grid(np.stack((row(-.04, top), row(-.04, top+.09), row(.36, top+.09), row(.36, top)), 1), "coping")
            if not d.far:
                for dz in (.55, 1.1):
                    rail = row(.14, top+dz)
                    d.bars(rail[:-1], rail[1:], tube(.035), [0, 0, 1], "steel")
                posts = row(.14, top+.55)[::4]
                d.box(posts[:, 0], posts[:, 1], posts[:, 2], .06, .06, 1.1, "steel")
    if path:
        count = max(1, math.ceil(rise/.16))
        step = rise/count
        d.box(x+sg*.55, w+extra/2, -.06, 1.1, extra, .12, "concrete")
        for i in range(count):
            u = x+sg*(1.1+.32*(i+.5))
            d.box(u, w+extra/2, (i+1)*step/2, .32, extra, (i+1)*step, "concrete", .008)
            d.box(u-sg*.135, w+extra/2, (i+1)*step+.003, .046, extra, .006, "white")
        stop = 1.1+.32*count
        d.box(x+sg*(length+stop)/2, w+extra/2, rise-.08, length-stop, extra, .16, "concrete")
        # Open landing beside the ramp. The divider follows the stair pitch.
        run = np.array([1.1, stop, length])
        for yy in (w-.07, w+.07):
            d.grid(np.stack([np.column_stack((x+sg*run, np.full(3, yy), h))
                             for h in (np.zeros(3), np.array([.16, rise+.12, rise+.12]))]), "wall")
        d.box(x+sg*(length+stop)/2, w, rise+.12, length-stop, .17, .08, "coping")
        d.box(x+sg*np.arange(stop, length, 2), w, rise+.66, .05, .05, 1.1, "steel")
        d.box(x+sg*(length+stop)/2, w, rise+1.2, length-stop, .06, .06, "steel")
        for y in (w+.12, right-.12):
            d.bars([[x+sg*1.1, y, .94]], [[x+sg*stop, y, rise+.94]], tube(.035), [0, 0, 1], "steel")
            for u in np.linspace(1.1, stop, math.ceil((stop-1.1)/1.4)+1):
                d.box(x+sg*u, y, .44+rise*(u-1.1)/(stop-1.1), .05, .05, 1., "steel")
    # Match the back of the headwall to the ground. Its inner edge is the exact outer ring.
    lip = _rings(d, np.array([x]), -WALL)[0]
    border = lip.copy()
    top = max(depth+.18, h+WALL+.15)
    k = len(lip)
    j = max(1, int(np.argmin(lip[:, 1])))
    if k > 4:
        j = max(j, k//5)
    border[:j+1, 1] = -reach
    border[-j-1:, 1] = reach+extra
    border[:j+1, 2] = np.linspace(0, top, j+1)
    border[-j-1:, 2] = np.linspace(top, 0, j+1)
    border[j:k-j, 1] = np.linspace(-reach, reach+extra, k-2*j)
    border[j:k-j, 2] = top
    if c.kind == "rock":
        rng = d.rng
        chain = [lip]
        for t in (.26, .62, 1.):
            p = (1-t)*lip+t*border
            p[:, 0] += sg*rng.uniform(.05, .65, k)
            chain.append(p)
        chain.append(border)
        d.grid(np.stack(chain), "rock")
        return
    mat = "masonry" if c.kind in ("stone", "canal") else "concrete"
    front = border.copy()
    front[:, 0] += sg*.22
    rim = lip.copy()
    rim[:, 0] += sg*.22
    d.grid(np.stack((lip, rim, front, border)), mat)
    d.box(x+sg*.16, extra/2, top+.08, .56, 2*reach+extra+.24, .16, "coping", .028)
    # Close the returns below the feet of projecting rings.
    for i in (0, -1):
        d.grid(np.stack((np.array([lip[i], border[i]]), np.array([rim[i], front[i]]))), mat)
    if c.kind == "gallery":
        d.box(x+sg*3, 0, h+.21, 6, 2*w+.8, .42, "concrete", .04)
        for side in (-1, 1):
            d.box(x+sg*np.array([1.25, 3.45, 5.65]), side*(w-.2), h/2, .44, .4, h, "concrete", .035)
    elif c.kind in ("bell", "slanted", "stone", "canal", "twin"):
        # A flared reveal, battered hood or individual voussoirs.
        inner = _rings(d, np.array([x]))[0]
        if mat == "masonry":
            for i, (p, b) in enumerate(zip(inner[:-1], inner[1:])):
                a = np.stack((p, b))
                outer = lip[i:i+2]
                face = np.stack((a, outer))
                face = face*.976 + face.mean(axis=1, keepdims=True)*.024
                face[:, :, 0] += sg*d.rng.uniform(.285, .34)
                d.grid(face, "stone" + str(i%3))
                d.grid(np.stack((a, face[0])), "masonry")
                d.grid(np.stack((outer, face[1])), "masonry")
                for j in (0, 1):
                    d.grid(np.stack((np.stack((a[j], outer[j])), face[:, j])), "masonry")
        else:
            chain = []
            for t in np.linspace(0, 1, 9):
                p = inner.copy()
                p[:, 0] += sg*t*(.35+2.7*(1-p[:, 2]/h) if c.kind == "slanted" else 1.65)
                p[:, 1:] *= 1 + (.12*t*t if c.kind == "bell" else 0)
                chain.append(p)
            outer = [p.copy() for p in chain[::-1]]
            for p in outer:
                p[:, 1:] *= [1+WALL/w, 1+WALL/h]
            d.grid(np.stack(chain+outer), "hood")


def build(key, line, tags, ground, *, country="", year=None, detail="normal", seed=0,
          edits=None, mouths=(None, None), crossings=(), rail_site=None):
    """Build one fitted way. Refuse the whole piece if either end cannot be made."""
    name = "tunnel/" + str(key)
    out = Tunnel(name)
    edits = edits or {}
    edit = edits.get(name, {})
    if edit.get("delete"):
        return Tunnel(name, "Removed by hand.")
    tags = {**tags, **edit.get("tags", {})}
    if not applies(tags):
        return Tunnel(name, "This way does not go underground.")
    try:
        if detail not in ("near", "normal", "far"):
            raise ValueError("Choose near, normal or far.")
        c = choose(tags, country, year)
        if c.use == "rail":
            if rail_site is None or rail_site.kind.id != "tunnel":
                raise ValueError("The railway needs its fitted tunnel site.")
            out.kind = "rail"
            out.rail = rail_tunnel_shapes.build(rail_site, ground)
            return out
        p = np.array(line, float, copy=True)
        for i, mouth in zip((0, -1), mouths):
            if mouth is not None:
                p[i] = (*mouth.points[-1], mouth.levels[-1])
        r = _Line(p + _move(edit))
        out.kind, out.section, out.guesses = c.kind, c.shape, c.guesses
        out.cover = _check(r, c, ground, crossings, real_roads.layer_of(tags))
        out.construction = "cut and cover" if out.cover < 1 or c.kind == "city" else "bored"
        d = _Draw(out, r, c, detail, edits, seed)
        for index, centre in enumerate(c.centres):
            d.prefix = f"{index}/"
            d.offset = centre
            _lining(d)
            if c.use == "path" and not d.far:
                _path(d)
            for e, (s, sign) in enumerate(((0., -1), (r.length, 1))):
                _mouth(d, e, ground)
                pair = r.xyz([[s, centre+side*c.width/2, 0] for side in (-1, 1)])
                out.ends.append(End(tuple(map(tuple, pair)), pair[0, 2], c.width, 0.,
                                    tuple(sign*r.tangent[-e]), c.surface))
        d.publish()
    except (ValueError, IndexError, TypeError, OverflowError) as err:
        return Tunnel(name, str(err))
    return out


def cut_ground(triangles, cuts):
    """Subtract vertical approach prisms from (n,3,3) terrain. Preserve original
    elevations at new edges by linear interpolation on each source triangle."""
    tri = np.asarray(triangles, float).reshape(-1, 3, 3)
    for cut in cuts:
        poly = np.asarray(cut)
        directions = np.roll(poly, -1, 0) - poly
        normals = directions[:, ::-1] * [-1., 1.]
        if (poly.mean(0)-poly[0]) @ normals[0] < 0:
            normals *= -1
        near = np.all((tri[:, :, :2].max(1) >= poly.min(0)) & (tri[:, :, :2].min(1) <= poly.max(0)), 1)
        keep = []
        for face in tri[near]:
            points = list(face)
            for a, n in zip(poly, normals):
                if not points:
                    break
                inside, outside = [], []
                prev = points[-1]
                before = (prev[:2]-a) @ n
                for v in points:
                    now = (v[:2]-a) @ n
                    if before*now < 0:
                        hit = prev + before/(before-now)*(v-prev)
                        inside.append(hit)
                        outside.append(hit)
                    if now >= 0:
                        inside.append(v)
                    if now <= 0:
                        outside.append(v)
                    prev, before = v, now
                if outside:
                    keep.extend((outside[0], b, c) for b, c in zip(outside[1:], outside[2:]))
                points = inside
        tri = np.concatenate((tri[~near], np.asarray(keep).reshape(-1, 3, 3)))
    return tri
