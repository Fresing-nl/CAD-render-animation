"""Checks on placed maker parts, before baking. Coordinates in m, projected areas in m².

Part indices refer to the input list, even for repeated names. No scene or mesh
is edited. A finding is a witness, not a certificate that the rest fits.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import cached_property
import itertools
import math
import re

import numpy as np
from mathutils.bvhtree import BVHTree


@dataclass(frozen=True)
class Fault:
    kind: str
    parts: tuple
    names: tuple
    point: tuple
    depth: float = 0.
    area: float = 0.
    detail: str = ""
    visible: bool = True

    def rank(self):
        return (not self.visible, -self.depth * math.sqrt(self.area or .01), self.kind, self.parts)


_LINE = re.compile(r"\b(HOSE|CABLE|PIPE|ROD|RAIL|ROPE|WIRE)$")
_FIT = (("PIN", "EYE"), ("BOLT", "HOLE"), ("PIPE", "FLANGE"), ("ROD", "BARREL"),
        ("ROD", "CYLINDER"), ("RIM", "TYRE"), ("ROPE", "DRUM"), ("ROPE", "SHEAVE"))
_AXES = np.eye(3)


class _Part:
    def __init__(self, i, p):
        self.i, self.p = i, p
        self.lo, self.hi = p.V.min(0), p.V.max(0)
        self.mid = (self.lo + self.hi) / 2
        self.size = self.hi - self.lo
        self.name = p.name.upper()
        self.words = set(self.name.split())
        self.near = []

    @cached_property
    def tree(self):
        return BVHTree.FromPolygons(self.p.V.tolist(), self.p.T.tolist(), all_triangles=True)

    def spans(self, start, axis):
        """Enter/leave pairs along a ray. Discard open skins and tangencies."""
        o = start.copy()
        o[axis] = self.lo[axis] - .01
        cuts = []
        while o[axis] < self.hi[axis]:
            hit, normal, _, _ = self.tree.ray_cast(o, _AXES[axis])
            if hit is None:
                break
            if abs(normal[axis]) < 1e-4 or hit[axis] < o[axis] - .00005:
                return ()
            if normal[axis] * (1 if len(cuts) % 2 else -1) <= 0:
                return ()
            cuts.append(hit[axis])
            o[axis] = max(o[axis], hit[axis]) + .0001
        if len(cuts) % 2:
            return ()
        return list(zip(cuts[::2], cuts[1::2]))

    def touches(self, point, margin):
        if np.any(point < self.lo - margin) or np.any(point > self.hi + margin):
            return False
        if self.tree.find_nearest(point, margin)[0] is not None:
            return True
        return all(any(a <= point[k] <= b for a, b in self.spans(point, k)) for k in (0, 2))


def _pairs(parts, margin):
    """Sweep on the longest model axis. Keep the neighbours for end checks too."""
    k = np.ptp([p.mid for p in parts], axis=0).argmax()
    i, j = (k + 1) % 3, (k + 2) % 3
    ordered = sorted(parts, key=lambda a: a.lo[k])
    lo = np.array([a.lo for a in ordered]).T.copy()
    hi = np.array([a.hi for a in ordered]).T.copy()
    stop = np.searchsorted(lo[k], hi[k] + margin, side="right")
    for n, a in enumerate(ordered, 1):
        block = slice(n, stop[n-1])
        ok = ((lo[i, block] <= a.hi[i] + margin) & (hi[i, block] >= a.lo[i] - margin)
              & (lo[j, block] <= a.hi[j] + margin) & (hi[j, block] >= a.lo[j] - margin))
        for index in np.flatnonzero(ok) + n:
            b = ordered[index]
            a.near.append(b)
            b.near.append(a)
            yield a, b


def _fault(kind, pieces, point, depth=0., area=0., detail=""):
    return Fault(kind, tuple(a.i for a in pieces), tuple(a.p.name for a in pieces),
                 tuple(map(float, point)), float(depth), float(area), detail)


# On detailed models, many pieces stand for a hollow assembly or a portion
# of a skin. Compare independently moving groups and unlike working parts.
_MATES = set("PIN BOLT SHAFT BEARING HUB RIM LUG HINGE SOCKET COLLAR BOSS CLAMP BRACKET SEAL PAINT".split())
_QUALIFIERS = set("CRANE UPPER LOWER LEFT RIGHT MAIN REAR SIDE FRONT AFT".split())
_OBSTACLES = set("TANK TYRE BOOM FORK DOOR SPUD LADDER CAB DECK HULL PLATFORM LOAD COUNTERWEIGHT".split())


def _candidate(a, b):
    words = a.words | b.words
    if words & _MATES or (a.words & b.words) - _QUALIFIERS:
        return False
    if a.p.node == b.p.node:
        if {"BOOM", "CYLINDER"} <= words and words & {"EYE", "HEAD", "ROD"}:
            return False
        return any(p.words & _OBSTACLES and q.words & (_OBSTACLES | {"CYLINDER", "ENGINE", "WHEEL"})
                   for p, q in ((a, b), (b, a)))
    return bool(words & _OBSTACLES) and not ({"AXLE", "TYRE"} <= words or {"LADDER", "CUTTER"} <= words)


def _overlap(a, b):
    lo, hi = np.maximum(a.lo, b.lo), np.minimum(a.hi, b.hi)
    size = hi - lo
    k = size.argmin()
    limit = .04 if a.p.node != b.p.node else .06
    if size[k] < limit or "WELD" in a.words | b.words:
        return
    if any(x in u.words and y in v.words for x, y in _FIT for u, v in ((a, b), (b, a))):
        return
    # Positive common chords on a grid through the narrowest dimension.
    # Require more than a single grazing ray. The point is inside both solids.
    i, j = (k + 1) % 3, (k + 2) % 3
    area = size[i] * size[j] / 25
    best, count = 0., 0
    q = lo.copy()
    for x, y in itertools.product((.1, .3, .5, .7, .9), repeat=2):
        q[i], q[j] = lo[i] + size[i] * x, lo[j] + size[j] * y
        spans = a.spans(q, k)
        if not spans:
            continue
        common = [(max(r, t), min(s, u)) for t, u in b.spans(q, k) for r, s in spans]
        d, mid = max(((u - t, (u + t) / 2) for t, u in common), default=(0., 0.))
        if d > .002:
            count += 1
        if d > best:
            best, point = d, q.copy()
            point[k] = mid
    if best >= limit and count >= 2 and all(
            any(r < point[axis] < t for r, t in p.spans(point, axis))
            for p in (a, b) for axis in (i, j)):
        return _fault("overlap", (a, b), point, best, area * count)


def tubes(p):
    """Recover kit.tube centre lines from the two cap fans and intervening
    rings. Handles mirrored and joined tubes. Never pair caps across tubes."""
    tri = p.V[p.T]
    if len(tri) < 12:
        return
    for flipped, faces in enumerate((tri, tri[:, ::-1])):
        first = faces[:, 0]
        breaks = np.r_[0, np.flatnonzero(np.diff(p.T[:, -1 if flipped else 0])) + 1, len(first)]
        sizes = np.diff(breaks)
        start = 0
        for k in np.flatnonzero((sizes[:-1] >= 3) & (sizes[:-1] == sizes[1:])):
            n, end = sizes[k], breaks[k]
            if end <= start or (end - start) % (2*n):
                continue
            caps = faces[end:end+2*n].reshape(2, n, 3, 3)
            centres = caps[:, 0, 0]
            if not np.allclose(caps[:, :, 1].mean(1), centres, atol=1e-6):
                continue
            rings = first[start:end].reshape(-1, 2, n, 3)
            if not np.allclose(rings[:, 0], rings[:, 1]):
                continue
            path = np.vstack((rings[:, 0].mean(1), centres[1]))
            yield path, float(np.linalg.norm(caps[0, 0, 1] - centres[0]))
            start = end + 2*n
        if start:
            return


class _World:
    def __init__(self, parts):
        self.parts = parts
        self.lo = np.array([a.lo for a in parts]).T.copy()
        self.hi = np.array([a.hi for a in parts]).T.copy()

    def around(self, point, margin):
        x, y, z = point
        ok = ((self.lo[0] <= x + margin) & (self.hi[0] >= x - margin)
              & (self.lo[1] <= y + margin) & (self.hi[1] >= y - margin)
              & (self.lo[2] <= z + margin) & (self.hi[2] >= z - margin))
        return [self.parts[i] for i in np.flatnonzero(ok)]

    def seen(self, fault):
        """Sight lines from 3 m to the fault, ignoring the highlighted pieces."""
        nearby = [a for a in self.around(fault.point, 3) if a.i not in fault.parts]
        return any(not any(a.tree.ray_cast(fault.point, d, 3)[0] is not None for a in nearby)
                   for d in (*_AXES, -_AXES[0], -_AXES[1], -_AXES[2]))


def _access(a, world):
    ladder = "LADDER" in a.words
    k = np.argmin(a.size[:2])
    point = a.mid.copy()
    point[2] = a.hi[2] if ladder else a.lo[2]
    if a.name == "LADDER SIDE":
        # Separate stiles, ladder sections that continue and top grab rails.
        # Look at the actual upper end (the box centre fails for a slope).
        top = a.p.V[a.p.V[:, 2] > a.hi[2] - .07]
        point = top.mean(0)
        if any(b is not a and b.touches(point, .42) and "RUNG" not in b.words
               for b in world.around(point, .42)):
            return
    # Cab skins extend below the sill. Look inside, up to the cab floor.
    cab = a.name == "CAB DOOR"
    signs = (-np.sign(point[k]),) if cab and point[k] else (-1, 1)
    for sign in signs:
        above = point.copy()
        above[k] += sign * (a.size[k] / 2 + .12)
        above[2] += .7 if cab else .1
        for b in world.around(above, 1.):
            if b is a or np.any(above[:2] < b.lo[:2]) or np.any(above[:2] > b.hi[:2]):
                continue
            hit, normal, _, _ = b.tree.ray_cast(above, (0, 0, -1), 1. if cab else .45 if ladder else .4)
            if hit is not None and abs(normal.z) > .8:
                return
    return _fault("short ladder" if ladder else "no floor", (a,), point)


def _coiled(path):
    """Several flat turns on deck, as in boats.boat_kit.coil."""
    if len(path) < 20:
        return False
    size = np.ptp(path, axis=0)
    if size[2] > .3 * min(size[:2]):
        return False
    x, y = np.diff(path[:, :2], axis=0).T
    heading = np.unwrap(np.arctan2(y, x))
    return abs(heading[-1] - heading[0]) > 4 * math.pi


def _loose(a, world, ground, detailed, opened=()):
    if (a.name in ("DOOR", "CAB DOOR", "STORE DOOR", "LADDER", "LADDER SIDE", "DOOR LEAF")
            and a.size[2] > .8 and min(a.size[:2]) < .6):
        if "DOOR" in a.words and a.p.node in opened:
            return  # check the threshold with the leaf closed
        fault = _access(a, world)
        if fault:
            yield fault
        return
    if a.name == "STAIR RAIL" or "EXHAUST" in a.words:
        return  # free returns and an open exhaust outlet
    if _LINE.search(a.name):
        lines = list(tubes(a.p))
        if lines:
            for path, radius in lines:
                if np.linalg.norm(path[-1] - path[0]) < radius or (
                        a.words & {"ROPE", "HOSE"} and _coiled(path)):
                    continue
                for pt in path[[0, -1]]:
                    if pt[2] <= ground + radius:
                        continue
                    if any(b.touches(pt, radius + .025) for b in a.near):
                        continue
                    # A free handrail can overhang the last post a little.
                    margin = .40 if "RAIL" in a.words else radius + .025
                    if any(other is not path and np.linalg.norm(other - pt, axis=1).min() <= margin + r
                           for other, r in lines):
                        continue
                    if "RAIL" in a.words and any(b is not a and b.touches(pt, margin) for b in world.around(pt, margin)):
                        continue
                    gap, nearest = .5, None
                    for b in world.around(pt, gap):
                        if b is a:
                            continue
                        _, _, _, dist = b.tree.find_nearest(pt, gap)
                        if dist is not None and dist < gap:
                            gap, nearest = dist, b
                    if gap > margin:
                        yield _fault("loose end", (a, nearest) if nearest else (a,), pt,
                                     gap - radius, detail="to nearest face, less line radius" if nearest else "at least")
            return
    if a.lo[2] <= ground + .02 or a.size.max() < .15:
        return
    if not a.near or (not detailed or a.words & {"FOOT", "STAND", "LEG", "BASE"}) and not any(
            b.tree.overlap(a.tree) or any(b.touches(pt, .02) for pt in a.p.V[::max(1, len(a.p.V)//32)])
            for b in a.near):
        yield _fault("unsupported", (a,), a.mid)


def inspect(parts, *, allowed=None, ground=0., detailed=False, ropes=(), opened=()):
    """One state. allowed maps an unordered pair of maker names to a reason."""
    ignore = set()
    for names, reason in (allowed or {}).items():
        if len(names) != 2 or not reason.strip():
            raise ValueError("An allowed pair needs two names and a reason")
        ignore.add(frozenset(names))
    placed = [_Part(i, p) for i, p in enumerate(parts) if len(p.T)]
    if not placed:
        return []
    out = []
    for a, b in _pairs(placed, .04):
        if (not detailed or _candidate(a, b)) and frozenset((a.p.name, b.p.name)) not in ignore:
            f = _overlap(a, b)
            if f:
                out.append(f)
    world = _World(placed)
    out.extend(_routing(world, ropes))
    for a in placed:
        out.extend(_loose(a, world, ground, detailed, opened))
        a.near.clear()  # release BVHs at the end of this pose, even on a long sweep
    return sorted((replace(f, visible=world.seen(f)) for f in out
                   if len(f.names) != 2 or frozenset(f.names) not in ignore), key=Fault.rank)


def poses(limits):
    """Five stations per independent control and the complete two-control grids."""
    values = {k: np.linspace(lo, hi, 5).tolist() for k, (lo, hi) in limits.items() if lo != hi}
    for k, xs in values.items():
        for x in xs:
            yield {k: x}
    for a, b in itertools.combinations(values, 2):
        for x, y in itertools.product(values[a], values[b]):
            yield {a: x, b: y}


def joints(model, steering=30):
    """Boat Moves and vehicle Doors. One steering control for the steered axles."""
    from .boats.model import Move
    moves = dict(getattr(model, "moves", {}))
    for name, d in getattr(model, "doors", {}).items():
        if isinstance(d, dict):  # machine nodes are positioned by its Rig
            continue
        if d.how == "slide":
            moves[name] = Move(d.pivot, d.far, "slide", 0, 1, d.on)
        elif d.how == "spin":
            moves[name] = Move(d.pivot, d.far[1:], "turn", 0, 360 * d.far[0], d.on, free=True)
        elif isinstance(d.how, tuple):
            moves[name] = Move(d.pivot, d.how, "turn", 0, d.far, d.on)
        else:
            moves[name] = Move(d.pivot, _AXES["xyz".index(d.how)], "turn", 0, d.far, d.on)
    for axle in getattr(model, "axles", []):
        if axle.steered:
            for side, name in axle.wheels.items():
                moves.setdefault(name, Move((axle.x, axle.y if side == "L" else -axle.y, axle.r),
                                             lo=-steering, hi=steering, title="steering"))
    return moves


def control(name, move):
    return "steering" if move.title == "steering" else name


def posed(parts, moves, values):
    """Apply local travel, including ancestors, to a copy of the affected parts."""
    from .clash import rotation_about
    motions = {}

    def matrix(name):
        if name not in moves:
            return np.eye(4)
        if name not in motions:
            m = moves[name]
            v = values.get(control(name, m), 0.)
            axis = np.asarray(m.axis)
            if m.how == "slide":
                local = np.eye(4)
                local[:3, 3] = axis * v
            else:
                local = rotation_about(np.array(m.at), axis / np.linalg.norm(axis), math.radians(v))
            motions[name] = matrix(m.on) @ local
        return motions[name]

    for name in moves:
        matrix(name)
    return [p.moved(motions[p.node][:3, :3], motions[p.node][:3, 3]) if p.node in motions else p for p in parts]


@dataclass(frozen=True)
class Wheel:
    """Pitch circle, axis in positive wrap direction, or an anchor point (r=0)."""
    name: str
    centre: tuple
    axis: tuple
    r: float
    role: str = "guide"
    part: int | None = None


@dataclass(frozen=True)
class Rope:
    """An actual drawn centreline. Each contact is (wheel, first, last), inclusive.
    The maker's order and fall count are independent of the drawing.
    """
    part: int
    path: np.ndarray
    diameter: float
    contacts: tuple
    order: tuple
    falls: int
    fleet_limit: float = 2.


def _unit(v):
    return v / max(np.linalg.norm(v), 1e-12)


def _rope_checks(rope, parts):
    from .flex_kinds import ROPE_DRUM_RATIO, ROPE_SHEAVE_RATIO
    path, d, contacts = rope.path, rope.diameter, rope.contacts
    line = parts[rope.part]

    def error(kind, point, wheel=None, detail="", depth=0.):
        pair = (line,) if wheel is None or wheel.part is None else (line, parts[wheel.part])
        return _fault(kind, pair, point, depth, detail=(wheel.name + " " if wheel else "") + detail)

    names = tuple(q.name for q, _, _ in contacts)
    if (names != rope.order or len(contacts) < 2 or contacts[0][0].role != "drum"
            or contacts[-1][0].role not in ("anchor", "hook") or contacts[0][1] != 0
            or contacts[-1][2] != len(path)-1 or any(not 0 <= i <= j < len(path) for _, i, j in contacts)
            or any(b[1] <= a[2] for a, b in zip(contacts, contacts[1:]))):
        yield error("rope order", path[0], detail=" → ".join(names))
        return
    falls = 0
    for (a, _, i), (b, j, _) in zip(contacts, contacts[1:]):
        # Two arcs on the same lead wheel (one luffs and one hangs
        # plumb). Their overlap is intentional in lifting_reeve.path.
        if a.role == "guide" and b.role == "head" and np.allclose(a.centre, b.centre, atol=.001):
            continue
        if {a.role, b.role} == {"head", "block"} or a.role in ("head", "block") and b.role in ("anchor", "hook"):
            falls += 1
        direction = _unit(path[j] - path[i])
        span = path[i:j+1] - path[i]
        along = span @ direction
        dev = np.linalg.norm(span - along[:, None] * direction, axis=1)
        if dev.max() > d / 4 or np.any(np.diff(along) < -1e-6):
            yield error("bent span", path[i + dev.argmax()], a, "to " + b.name, dev.max())
        for q, index in ((a, i), (b, j)):
            if not q.r:
                continue
            axis = _unit(np.asarray(q.axis))
            tangent = _unit(np.cross(axis, path[index] - q.centre))
            angle = math.degrees(math.acos(np.clip(direction @ tangent, -1, 1)))
            if angle > 10:
                yield error("wrong side" if angle > 90 else "not tangent", path[index], q, f"{angle:.1f}°")
            if q.role == "drum":
                fleet = math.degrees(math.asin(min(1., abs(direction @ axis))))
                if fleet > rope.fleet_limit:
                    yield error("fleet angle", path[index], q, f"{fleet:.1f}° > {rope.fleet_limit:g}°")
    if falls != rope.falls:
        yield error("fall count", path[-1], detail=f"{falls} drawn, {rope.falls} specified")
    measured = set()
    for q, i, j in contacts:
        delta = path[i:j+1] - q.centre
        if not q.r:
            gap = np.linalg.norm(delta[0])
            if gap > d:
                yield error("off anchor", path[i], q, depth=gap)
            continue
        axis = _unit(np.asarray(q.axis))
        lateral = delta @ axis
        radial = delta - lateral[:, None] * axis
        dev = np.hypot(np.linalg.norm(radial, axis=1) - q.r, lateral)
        if q.part is not None:
            # Check against the placed wheel too. A correctly drawn route
            # can still have a roller mounted to the wrong joint.
            wheel = parts[q.part]
            offset = wheel.mid - q.centre
            across = abs(offset @ axis)
            radial_error = np.linalg.norm(offset - (offset @ axis)*axis)
            half_width = np.ptp(wheel.p.V @ axis)/2
            error_m = max(radial_error, across - max(0., half_width - d/2))
            if error_m > d/2:
                yield error("misplaced wheel", path[i], q, depth=error_m)
        if dev.max() > d / 2:
            yield error("off groove", path[i + dev.argmax()], q, depth=dev.max())
        if len(radial) > 1 and np.any(np.cross(radial[:-1], radial[1:]) @ axis < -1e-8):
            yield error("reverse wrap", path[i], q)
        ratio = ROPE_DRUM_RATIO if q.role == "drum" else ROPE_SHEAVE_RATIO
        where = tuple(np.round(q.centre, 5))
        if where in measured:
            continue
        measured.add(where)
        if 2*q.r < ratio*d - 1e-8:
            yield error("small wheel", path[i], q, f"D/d {2*q.r/d:.2f} < {ratio:g} (M5)", ratio*d - 2*q.r)


def _cross(a, b, c, d):
    """Closest points on finite spans, including parallel and endpoint cases."""
    u, v = b - a, d - c
    x, y = u @ u, v @ v
    if min(x, y) < 1e-14:
        return math.inf, a
    uv, w = u @ v, c - a
    den = x*y - uv*uv
    s = np.clip((y*(u @ w) - uv*(v @ w))/den, 0, 1) if den > 1e-12*x*y else 0
    t = np.clip((s*uv - v @ w)/y, 0, 1)
    s = np.clip((t*uv + u @ w)/x, 0, 1)
    p, q = a + s*u, c + t*v
    return np.linalg.norm(p - q), (p + q)/2


def _routing(world, ropes):
    """Also check the steel and other ropes for makers with no reeving table."""
    by_id = {a.i: a for a in world.parts}
    drawn = {r.part for r in ropes}
    paths = []
    for r in ropes:
        yield from _rope_checks(r, by_id)
        paths.append((by_id[r.part], r.path, r.diameter/2))
    for a in world.parts:
        if a.i not in drawn and a.name.endswith(("ROPE", "WIRE", "CABLE")) and "RAIL" not in a.words:
            paths.extend((a, path, radius) for path, radius in tubes(a.p))
    stowed = {id(path) for a, path, _ in paths if a.i not in drawn and "ROPE" in a.words and _coiled(path)}
    spans = []
    wraps = {}
    for rope in ropes:
        for wheel, first, last in rope.contacts:
            for index in range(first-1, last+1):
                wraps.setdefault((id(rope.path), index), set()).add(tuple(np.round(wheel.centre, 5)))
    for a, path, radius in paths:
        for i, (start, end) in enumerate(zip(path, path[1:])):
            length = np.linalg.norm(end - start)
            if length < 1e-6:
                continue
            lo, hi = np.minimum(start, end)-radius, np.maximum(start, end)+radius
            for b in a.near:
                if not b.words & {"DECK", "BOOM", "JIB", "GIRDER", "BEAM"} or b.words & {"WIRE", "ROPE", "CABLE", "SHEAVE", "HOIST", "RING", "DRUM"}:
                    continue
                if np.any(b.hi < lo) or np.any(b.lo > hi):
                    continue
                hit, _, _, s = b.tree.ray_cast(start, end-start, length)
                if hit is not None and 2*radius < s < length - 2*radius:
                    yield _fault("through steel", (a, b), hit, radius*2, detail="line diameter at crossing")
            spans.append((lo, hi, a, i, path, start, end, radius))
    live = []
    for lo, hi, a, i, path, start, end, radius in sorted(spans, key=lambda x: x[0][0]):
        live = [s for s in live if s[1][0] >= lo[0]]
        for lower, upper, b, j, other, c, d, r in live:
            if path is other and (abs(i-j) <= 1 or id(path) in stowed):
                continue
            if np.any(upper < lo) or np.any(hi < lower):
                continue
            if path is other:
                # Neighbouring chords along a bend share the rope cross-section.
                u, v = sorted((i, j))
                if np.linalg.norm(np.diff(path[u+1:v+1], axis=0), axis=1).sum() < 3*radius:
                    continue
                if wraps.get((id(path), i), set()) & wraps.get((id(path), j), set()):
                    continue
            dist, pt = _cross(start, end, c, d)
            # A split line can end and start on the same joint.
            if path is not other and min(np.linalg.norm(x-y) for x in (start, end) for y in (c, d)) < radius+r:
                continue
            if dist < .9*(radius+r):
                yield _fault("crossed lines", (a, b), pt, radius+r-dist)
        live.append((lo, hi, a, i, path, start, end, radius))
