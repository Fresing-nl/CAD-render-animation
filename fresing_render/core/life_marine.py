"""Underwater habitat and motion in metres. Only the Blender reader knows how to sample the floor."""
from dataclasses import dataclass, field

import numpy as np

from .life import Batch, Track, clear, distance
from .life_fish import FISH, STEPS, TAU, MarineKind, swim


@dataclass
class Habitat:
    level: float
    bed: float
    ground: object = None       # (x, y) -> actual bed Z
    rocks: list = field(default_factory=list)
    ropes: list = field(default_factory=list)
    flow: object = None         # (x, y, depth, seconds) -> orbital velocity
    sand: bool = True
    slide: object = None        # bed translation from frame one

    def floor(self, x, y):
        return self.bed if self.ground is None else self.ground(x, y)


def ease(u):
    v = np.clip(u, 0, 1)
    return v*v*(3-2*v)


def focus(w):
    """Favour a submerged leg or a cable close to the camera's aim, even on a large structure."""
    sea = w.extra["mackerel"]
    goal = np.asarray(w.target[0] if w.target is not None and w.target.ndim == 2 else
                      w.target if w.target is not None else w.centre, float)
    best = np.inf
    centre = goal.copy()
    span = .6
    for box in w.boxes:
        lo, hi = np.asarray(box.lo).reshape(-1, 3)[0], np.asarray(box.hi).reshape(-1, 3)[0]
        if lo[2] >= sea.level or hi[2] < sea.bed-.25:
            continue
        p = np.clip(goal, lo, hi)
        size = hi-lo
        score = distance(p-goal) + .1*min(size[:2])
        if score < best:
            best = score
            centre = np.where(size < 3, (lo+hi)/2, p)
            span = min(3., max(.1, min(size[:2])*.5))
    centre[2] = np.clip(centre[2], sea.bed+1., sea.level-1.1)
    away = np.array([0., 1.])
    if w.eye is not None:
        away = centre[:2] - np.asarray(w.eye).reshape(-1, 3)[0, :2]
        away = away/max(.001, distance(away))
    return centre, span, np.arctan2(away[1], away[0])


def part(w, xyz, r, sign):
    """Open two lanes before the moving object arrives. Rejoin the same orbit after it passes."""
    for box in w.boxes:
        lo, hi = np.asarray(box.lo), np.asarray(box.hi)
        if lo.ndim != 2 or not (np.ptp(lo, axis=0).any() or np.ptp(hi, axis=0).any()):
            continue
        gap = distance(np.maximum(np.maximum(lo-xyz, xyz-hi), 0.))
        if gap.min() > 1.6+r:
            continue
        # Split along the narrow dimension normal to the passing object.
        axis = np.argmin(np.max(hi-lo, axis=0) + np.ptp(lo+hi, axis=0))
        mid = (lo[:, axis]+hi[:, axis])*.5
        i = gap.argmin()
        side = np.sign(xyz[i, axis]-mid[i]) or sign
        edge = (hi if side > 0 else lo)[:, axis]+side*(r+.18)
        offset = np.maximum(0., side*(edge-xyz[:, axis]))*ease((1.6+r-gap)/1.45)
        # Carry the opening back in time to cope with a fast sweep.
        n = max(1, round(w.fps*.55))
        for j in range(len(offset)-2, -1, -1):
            offset[j] = max(offset[j], offset[j+1]-.85/n)
        for j in range(1, len(offset)):
            offset[j] = max(offset[j], offset[j-1]-.85/n)
        xyz[:, axis] += side*offset
    return xyz


def hits_rock(sea, points, radius):
    """Check only the boulders inside the path bounds, in the floor's own frame."""
    if not sea.rocks:
        return False
    rocks = np.asarray(sea.rocks)
    centres = rocks[:, :points.shape[1]]
    margin = rocks[:, 3:4]+radius
    near = np.all((centres+margin >= points.min(0)) & (centres-margin <= points.max(0)), axis=1)
    return any(np.any(distance(points-p) < r) for p, r in zip(centres[near], margin[near]))


def in_water(w, xyz, r):
    sea = w.extra["mackerel"]
    if np.any(xyz[:, 2]+r >= w.water(xyz[:, 0], xyz[:, 1], w.t)):
        return False
    local = xyz if sea.slide is None else xyz-sea.slide
    if hits_rock(sea, local, r):
        return False
    if np.min(local[:, 2])-r > sea.bed+1.6:
        return True
    return all(z-r > sea.floor(x, y) for x, y, z in local)


def shoal(key, w, amount, rng):
    centre, span, bearing = focus(w)
    length = FISH[key][0]
    speed, level, count = {"mackerel": (.57, .24, 1.35), "sprat": (.31, .81, 1.7),
                           "pouting": (.27, -.37, .88)}[key]
    sea = w.extra["mackerel"]
    z = np.clip(centre[2]+level, sea.bed+.68, sea.level-.7)
    radius = span + (1.13 if key == "pouting" else 1.75)
    t = w.t
    turn = rng.uniform(-.45, .45)
    direction = rng.choice([-1, 1])
    for i in range(7+round(amount*count)):
        scale = rng.uniform(.78, 1.13)
        phase = rng.random()
        lag = rng.normal(0, 1.38 if key == "pouting" else .66)
        clock = t - min(5., t[-1]/2) + lag
        # A rolling turn travels from the leaders to the stragglers.
        bend = np.tanh(clock*1.25)
        holding = key == "pouting" and i % 4 == 0
        course = speed*clock+.34*length*bend
        if holding:
            course = .067*clock+.038*np.sin(clock)
        a = bearing+turn + direction*(course/radius + rng.normal(0, .32))
        sway = .028 if holding else .094 if key == "pouting" else .16
        radial = radius + rng.uniform(-.6, .63) + sway*np.sin(1.16*clock+TAU*phase)
        height = z+rng.normal(0, .225)+.68*sway*np.sin(1.32*clock+TAU*phase)
        if holding:
            height = np.maximum(height-.59, sea.bed+.32)
        xyz = np.c_[radial*np.cos(a)+centre[0], radial*np.sin(a)+centre[1], height]
        r = length*.54*scale
        part(w, xyz, r, (-1)**i)
        if not in_water(w, xyz, r):
            continue
        bank = direction*(.09 + (.29 if key == "pouting" else .72)*(1-bend*bend)) + .074*np.sin(t*2.7+TAU*phase)
        track = swim(xyz, w.fps, length*scale, phase, bank)
        track.scale = scale
        yield track


def singles(key, w, amount, rng):
    sea = w.extra["mackerel"]
    centre, span, angle = focus(w)
    rocks = [p for p in sea.rocks if np.hypot(p[0]-centre[0], p[1]-centre[1]) <= span+5.]
    for i in range(1+amount//23):
        if rocks:
            x, y, z, size = rocks[rng.integers(len(rocks))]
        else:
            x, y, z, size = *centre[:2], sea.bed, span
        a = angle+rng.uniform(-2.3, 2.3)
        t = w.t
        u = a + .46*np.sin(t*.62+i)
        r = size+.56+.09*np.cos(1.22*t)
        xyz = np.c_[x+r*np.cos(u), y+r*np.sin(u), z+.46+.066*np.sin(t*1.41+i)]
        if sea.slide is not None:
            xyz += sea.slide
        length = FISH[key][0]
        if in_water(w, xyz, length*.54):
            yield swim(xyz, w.fps, length, rng.random(), .11*np.sin(t))


def sites(w, amount, rng):
    centre, span, bearing = focus(w)
    for i in range(2+amount//18):
        a = bearing+rng.uniform(-2.35, 2.35)
        xy = centre[:2]+(span+rng.uniform(.48, 2.45))*np.array([np.cos(a), np.sin(a)])
        yield xy, a


def bottom(w, xy, yaw, pose, scale, lift=0.):
    """Match the local plane on ripples. Reject ledges instead of bridging a step."""
    sea = w.extra["mackerel"]
    if hits_rock(sea, xy, .205*scale):
        return None
    z = np.array([sea.floor(x, y) for x, y in xy])
    dx, dy = .09*np.cos(yaw), .09*np.sin(yaw)
    def slope(a, b):
        return np.array([(sea.floor(x+a, y+b)-sea.floor(x-a, y-b))/.18 for x, y in xy])
    along, across = slope(dx, dy), slope(-dy, dx)
    if max(abs(along).max(), abs(across).max()) > .24:
        return None
    xyz = np.c_[xy, z+lift]
    if sea.slide is not None:
        xyz += sea.slide
    return Track(xyz, np.c_[across, -along, z*0+yaw], pose, scale)


def plaice(key, w, amount, rng):
    if not w.extra["mackerel"].sand:
        return
    for i, (xy, yaw) in enumerate(sites(w, amount, rng)):
        scale = rng.uniform(.78, 1.1)
        jump = rng.uniform(2.4, 6.) if i % 2 == 0 else np.inf
        for box in w.boxes:
            if np.ndim(box.lo) == 2:
                p = np.r_[xy, w.extra["mackerel"].floor(*xy)]
                gap = distance(np.maximum(np.maximum(box.lo-p, p-box.hi), 0))
                close = np.flatnonzero(gap < 1.35)
                if len(close):
                    jump = min(jump, w.t[close[0]])
        t = w.t-jump
        u = np.maximum(t, 0.)
        # Burst, coast and resettle. A still frame never starts a burst.
        travel = .93*scale*(1-np.exp(-2.75*u))*ease(u/.19)
        lift = .115*scale*ease(u/.32)*ease((2.3-u)/1.63)
        pos = xy+travel[:, None]*[np.cos(yaw), np.sin(yaw)]
        phase = travel/(.65*FISH[key][0]*scale)
        settling = STEPS+np.rint(8*ease((2.3-u)/.84)).astype(int)
        pose = np.where(u <= 0, STEPS, np.where(u < 1.46, (phase*STEPS).astype(int) % STEPS, settling))
        track = bottom(w, pos, yaw, pose, scale, lift+.003*scale)
        if track is not None:
            track.rot[:, 1] -= .26*ease(u/.15)*ease((.42-u)/.26)
            if (u > 0).any():
                origin = np.tile(track.xyz[0], (w.frames, 1))
                if w.extra["mackerel"].slide is not None:
                    origin += w.extra["mackerel"].slide
                dust = Track(origin, np.tile(track.rot[0], (w.frames, 1)),
                             np.where(u < 2.4, (u*12).astype(int), 0), scale)
                if clear(w, dust, .41*scale, 1.5):
                    track.cloud = dust
            yield track


def sand(pose, far):
    """A low puff left at take-off. Grains fan out, lift and settle at different rates."""
    rng = np.random.default_rng(180)
    n = 68 if far else 245
    t = pose/29.
    v = rng.uniform(-1, 1, (n, 3))
    u = np.minimum(1., t*rng.uniform(1., 2.3, n))
    p = v*[.16+.1*t, .074+.14*t, 0]
    p[:, 2] = .006 + (.085+.08*v[:, 2])*np.sin(np.pi*u**.68)
    size = rng.uniform(.007, .033, n)*(1.55 if far else 1.)*(u < 1)*(pose != 0)
    points = p[:, None]+size[:, None, None]*np.array([[1, 0, 0], [-.5, .86, 0], [-.5, -.86, 0], [0, 0, 1]])
    faces = [(j, j+1, j+2) for j in range(0, n*4, 4)]
    for j in range(0, n*4, 4):
        faces.extend([(j, j+1, j+3), (j+1, j+2, j+3), (j+2, j, j+3)])
    c = np.tile([.54, .416, .26, .21], (n, 1))
    c[:, 3] *= (1-u)**1.4
    return points.reshape(-1, 3), faces, np.repeat(c, 4, axis=0)


def sand_batch(batch):
    # Only emit for fish which passed ALL checks, including competition for the same place.
    return Batch(MarineKind("sand", "Disturbed sand", None, None, sand, .41, 7., 1.5),
                 batch.far, [t.cloud for t in batch.tracks if hasattr(t, "cloud")])
