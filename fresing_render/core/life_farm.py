"""Find pasture in existing terrain, then plan whole tracks on locally planar ground."""
from collections import defaultdict
from functools import partial
from math import atan, cos, sin

import numpy as np

from . import life_herd as herd
from .area_pieces import Fence
from .life import Kind, Track
from .water import _signed

RADIUS = dict(cow=2.1, horse=2.7, sheep=1.2, dog=.89)


def fields(terrain):
    """User fences are rings. Real-place meadows store separate numbered runs of each edge."""
    groups = defaultdict(list)
    for stamp in terrain.stamps:
        if not isinstance(stamp, Fence):
            continue
        if stamp.closed or stamp.points[0] == stamp.points[-1]:
            yield np.array(stamp.points)
        elif stamp.id.startswith("land/") and "/fence/" in stamp.id:
            name, _, run = stamp.id.rpartition("/fence/")
            if all(p.isdigit() for p in run.split("/")):
                groups[name].append((tuple(map(int, run.split("/"))), stamp.points))
    for runs in groups.values():
        ring = np.array([p for _, segment in sorted(runs) for p in segment])
        if len(ring) >= 6:
            yield ring


def suitable(t, ring, xy, radius, *, ploughed=False):
    """Test the whole corridor, including road shoulders, wet banks, the pad and inside fences."""
    x, y = xy.T
    x0, y0, x1, y1 = t.rect
    if (x.min()-radius < x0 or y.min()-radius < y0 or
            x.max()+radius > x1 or y.max()+radius > y1):
        return False
    if ring is not None and np.any(_signed(x, y, ring) > -radius):
        return False
    if np.any(t.keep(x, y, radius) < .999):
        return False
    return np.all(np.isin(t.kind_at(x, y), ("grass", "mud") if ploughed else ("grass",)))


def track(t, ring, start, yaw, travel, poses, scale, radius):
    """Travel on the tangent, in metres along it. A planted hoof cancels the same 3-D vector.

    Reject crests and ditch banks. Never update pitch at the body centre while a hoof is planted.
    """
    x, y = start
    forward = np.array([cos(yaw), sin(yaw)])
    across = np.array([-sin(yaw), cos(yaw)])
    normal = t.normal(x, y)
    slope = -normal[:2]/normal[2]
    if np.linalg.norm(slope) > .45:
        return None
    pitch = -atan(slope @ forward)
    roll = atan(cos(pitch)*(slope @ across))
    d = travel*scale*cos(pitch)
    r = scale*radius
    path = start + np.linspace(d.min(), d.max(), 1+int(np.ceil(np.ptp(d)/.32)))[:, None]*forward
    if not suitable(t, ring, path, r):
        return None
    z = float(t.height(x, y))
    # Sample the width as well as the centre. This also catches carved, unpainted ditches.
    probes = (path[:, None, :] + np.linspace(-r, r, 9)[None, :, None]*forward).reshape(-1, 2)
    probes = (probes[:, None, :] + np.linspace(-.48, .48, 5)[None, :, None]*across*scale).reshape(-1, 2)
    if np.max(abs(t.height(*probes.T)-z-(probes-start)@slope)) > .018*scale:
        return None
    xy = start+d[:, None]*forward
    return Track(np.column_stack((xy, z+(xy-start)@slope)),
                 np.tile((roll, pitch, yaw), (len(d), 1)), poses, scale)


def motion(world, species, action, rng):
    """Stay in phase at the project's own fps. Each full stride is a whole number of frames."""
    travel = np.zeros(world.frames)
    t = world.t
    if action == "walk":
        period = int(np.clip(round(world.fps*rng.uniform(1.38, 1.76)), 4, herd.WALK-1))
        step = np.arange(world.frames)
        poses = period*herd.WALK+(step+rng.integers(period)) % period
        travel = step*(herd.STRIDE*herd.SIZE[species]/period)
    elif action in {"rise", "lie"}:
        start = rng.uniform(.7, 3.)
        poses = np.rint(np.clip((t-start)/3.2, 0, 1)*71).astype(int)+herd.RISE
        after = t >= start+3.2
        poses[after] = herd.LOOK+((t[after]-start-3.2)*7).astype(int)%32
        if action == "lie":
            poses = poses[::-1].copy()
    elif action == "browse":
        # Pause between bites, raise the poll, look across the field, then lower the head.
        start = rng.uniform(.55, 4.)
        rest = rng.uniform(.4, 1.65)
        u = (t-start) % 12.
        height = np.clip(np.minimum(u/1.26, (2.9+rest-u)/1.64), 0., 1.)
        poses = herd.BROWSE+np.rint(height*40).astype(int)
        eating = u > 2.9+rest
        poses[eating] = np.floor(96*(u[eating]-2.9-rest)/(12-2.9-rest)).astype(int)%48
    else:
        first, count = {"rest": (herd.REST, 24), "graze": (0, 48), "look": (herd.LOOK, 32)}[action]
        poses = first+(rng.integers(count)+(t*count/rng.uniform(3.2, 5.3)).astype(int))%count
    if species == "cow" and action != "walk":
        poses += 500*rng.integers(2)
    return travel, poses


def paths(world, amount, rng, species):
    terrain, plots = world.extra["pasture"]
    if species == "dog":
        start, yaw = world.extra["dog"]
        for ring in plots:
            candidate = track(terrain, ring, start, yaw, *motion(world, species, "look", rng), 1., RADIUS[species])
            if candidate is not None:
                yield candidate
                return
        return
    count = 1+int(amount*dict(cow=.12, sheep=.23, horse=.04)[species])
    for i in range(count):
        ring = plots[rng.integers(len(plots))]
        actions = ("browse", "walk", "rise", "rest", "graze", "lie") if species == "cow" else ("graze", "walk", "browse", "look")
        travel, poses = motion(world, species, actions[i % len(actions)], rng)
        scale = rng.uniform(.89, 1.05)
        # Try another start if there is a gate, road or steep bank here.
        for _ in range(10):
            start = rng.uniform(ring.min(0), ring.max(0))
            candidate = track(terrain, ring, start, rng.uniform(-np.pi, np.pi), travel, poses, scale, RADIUS[species])
            if candidate is None:
                continue
            if "dog" in world.extra and np.any(np.linalg.norm(candidate.xyz[:, :2]-world.extra["dog"][0],
                                                           axis=1) < scale*RADIUS[species]+RADIUS["dog"]):
                continue
            yield candidate
            break


def kind(species, label):
    def fits(w):
        return bool(w.extra.get("pasture")) and (species != "dog" or "dog" in w.extra)
    return Kind(species, label, fits, partial(paths, species=species), partial(herd.shape, species=species),
                RADIUS[species], 34., camera_min=10.)
