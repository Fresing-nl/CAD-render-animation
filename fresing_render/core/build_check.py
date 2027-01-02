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

    @cached_property
    def runs(self):
        return list(_runs(self.p))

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

    def touches(self, point, margin, *, endpoint=False):
        if np.any(point < self.lo - margin) or np.any(point > self.hi + margin):
            return False
        if self.tree.find_nearest(point, margin)[0] is not None:
            return True
        # A tyre may be open on its inner radius. Two radial chords alone
        # can then put a brake hose in rubber, well inside the wheel opening.
        axes = (0, 1, 2) if endpoint else (0, 2)
        return all(any(a <= point[k] <= b for a, b in self.spans(point, k)) for k in axes)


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


_SHEETS = {"SHEET", "PLATE", "FLOOR", "PANEL", "SKIN"}
_MACHINERY = {"TANK", "MOTOR", "ENGINE", "FAN", "TYRE", "LOAD", "COUNTERWEIGHT"}


def _candidate(a, b):
    words = a.words | b.words
    if words & _MATES or (a.words & b.words) - _QUALIFIERS:
        return False
    if any(p.words & _SHEETS and q.words & _MACHINERY for p, q in ((a, b), (b, a))):
        return True
    if a.p.node == b.p.node:
        if {"BOOM", "CYLINDER"} <= words and words & {"EYE", "HEAD", "ROD"}:
            return False
        return any(p.words & _OBSTACLES and q.words & (_OBSTACLES | {"CYLINDER", "ENGINE", "WHEEL"})
                   for p, q in ((a, b), (b, a)))
    return bool(words & _OBSTACLES) and not ({"AXLE", "TYRE"} <= words or {"LADDER", "CUTTER"} <= words)


def _overlap(a, b, detailed=False):
    lo, hi = np.maximum(a.lo, b.lo), np.minimum(a.hi, b.hi)
    size = hi - lo
    k = size.argmin()
    limit = .04 if a.p.node != b.p.node else .06
    # A thin plate pierced through both faces is different from a shallow
    # seat. Require material on both sides, even on an open sheet.
    sheet = next((p for p, q in ((a, b), (b, a))
                  if (not detailed or p.words & _SHEETS)
                  and p.size[k] < limit and q.lo[k] + .002 < p.lo[k]
                  and p.hi[k] < q.hi[k] - .002), None)
    if sheet is not None:
        limit = 0.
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
        if sheet is not None:
            solid = a if sheet is b else b
            q[k] = sheet.lo[k] - .01
            hit, normal, _, _ = sheet.tree.ray_cast(q, _AXES[k])
            if hit is None or abs(normal[k]) < .5:
                continue
            if any(r + .002 < sheet.lo[k] and sheet.hi[k] < t - .002 for r, t in solid.spans(q, k)):
                count += 1
                point = np.array(hit)
            continue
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
    if sheet is not None:
        if count >= 2:
            return _fault("overlap", (a, b), point, size[k], area * count, "through sheet")
        return
    if best >= limit and count >= 2 and all(
            any(r < point[axis] < t for r, t in p.spans(point, axis))
            for p in (a, b) for axis in (i, j)):
        return _fault("overlap", (a, b), point, best, area * count)


def tubes(p):
    """Kit tube centre lines and radii, also after mirroring or joining."""
    for path, radius, _ in _runs(p):
        yield path, radius


def _runs(p):
    """Use cap fans and paired strips, independent of name or material.
    Work backwards from each pair of fans so a preceding box in the same
    part cannot become part of a line. Smoothing may split vertex indices.
    """
    if len(p.T) < 12:
        return
    for faces in (p.T, p.T[:, ::-1]):
        first = faces[:, 0]
        breaks = np.r_[0, np.flatnonzero(np.diff(first)) + 1, len(first)]
        sizes = np.diff(breaks)
        lower = 0
        for k in np.flatnonzero((sizes[:-1] >= 3) & (sizes[:-1] == sizes[1:])):
            n, end = sizes[k], breaks[k]
            if end - lower < 2*n:
                continue
            caps = p.V[faces[end:end+2*n]].reshape(2, n, 3, 3)
            centres = caps[:, 0, 0]
            if not np.allclose(caps[:, :, 1].mean(1), centres, atol=1e-6, rtol=0):
                continue
            start = end
            while start >= lower + 2*n:
                strip = p.V[first[start-2*n:start]]
                if not np.array_equal(strip[:n], strip[n:]):
                    break
                start -= 2*n
                if np.array_equal(strip[0], caps[0, 0, 2]):
                    rings = p.V[first[start:end]].reshape(-1, 2, n, 3)
                    path = np.vstack((rings[:, 0].mean(1), centres[1]))
                    if np.allclose(path[0], centres[0], atol=1e-6, rtol=0):
                        yield path, float(np.linalg.norm(caps[0, 0, 1] - centres[0])), slice(start, end+2*n)
                        lower = end + 2*n
                    break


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
        above[2] += 1.1 if cab else .1
        for b in world.around(above, 1.4 if cab else 1.):
            if b is a or np.any(above[:2] < b.lo[:2]) or np.any(above[:2] > b.hi[:2]):
                continue
            hit, normal, _, _ = b.tree.ray_cast(above, (0, 0, -1), 1.4 if cab else .45 if ladder else .4)
            if hit is not None and abs(normal.z) > .8:
                return
    return _fault("short ladder" if ladder else "no floor", (a,), point)


def _coiled(path):
    """Stored turns, in any plane. The layers pile up and down repeatedly.
    A helix advances along its axle instead, even with very little pitch.
    """
    if len(path) < 20:
        return False
    chords = np.diff(path, axis=0)
    axes = np.linalg.svd(chords, full_matrices=False)[-1]
    x, y, z = (chords @ axes.T).T
    width, height, depth = np.ptp(path @ axes.T, axis=0)
    if depth > .40 * min(width, height) or np.abs(z).sum() < 3*depth:
        return False
    heading = np.unwrap(np.arctan2(y, x))
    return abs(heading[-1] - heading[0]) > 4 * math.pi


def _wrong_end(a, world, point, radius, target):
    """A declared destination overrides the generic nearby-face test."""
    targets = (target,) if isinstance(target, (str, int)) else target
    contacts = [b for b in world.around(point, radius + .002)
                if b is not a and b.touches(point, radius + .002, endpoint=True)]
    if any(b.i in targets or b.p.name in targets for b in contacts):
        return
    wanted = " or ".join(map(str, targets))
    if contacts:
        actual = ", ".join(f"#{b.i} {b.p.name}" for b in contacts)
        return _fault("wrong end", (a, contacts[0]), point, detail=f"touches {actual}, expected {wanted}")
    return _fault("loose end", (a,), point, detail=f"expected {wanted}")


def _on_deck(a, path, radius):
    """A loose hose laid out on deck can have two free ends. Require
    support along at least half the run, and neither end connected."""
    if a.name != "HOSE" or len(path) < 5 or a.size[2] > .3:
        return False
    if any(b.touches(pt, radius + .025) for b in a.near for pt in path[[0, -1]]):
        return False
    lengths = np.linalg.norm(np.diff(path, axis=0), axis=1)
    for b in a.near:
        if "DECK" in b.words:
            supported = [b.tree.ray_cast(pt, (0, 0, -1), radius + .006)[0] is not None
                         for pt in (path[1:]+path[:-1])/2]
            if lengths[supported].sum() > lengths.sum()/2:
                return True
    return False


def _loose(a, world, ground, detailed, opened, ends):
    if (a.name in ("DOOR", "CAB DOOR", "STORE DOOR", "LADDER", "LADDER SIDE", "DOOR LEAF")
            and a.size[2] > .8 and min(a.size[:2]) < .6):
        if "DOOR" in a.words and a.p.node in opened:
            return  # check the threshold with the leaf closed
        fault = _access(a, world)
        if fault:
            yield fault
        return
    declared = any((key, end) in ends for key in (a.i, a.p.name) for end in (0, -1))
    if not declared and (a.name == "STAIR RAIL" or "EXHAUST" in a.words):
        return  # free returns and an open exhaust outlet
    if _LINE.search(a.name) or declared:
        lines = [(path, r) for path, r, _ in a.runs]
        if lines:
            for path, radius in lines:
                free = (np.linalg.norm(path[-1] - path[0]) < radius or
                        (a.words & {"ROPE", "HOSE"} and _coiled(path)) or _on_deck(a, path, radius))
                for end in (0, -1):
                    pt = path[end]
                    target = ends.get((a.i, end), ends.get((a.p.name, end)))
                    if target is not None:
                        fault = _wrong_end(a, world, pt, radius, target)
                        if fault:
                            yield fault
                        continue
                    if a.name == "FOOT ROD" and pt[2] >= a.hi[2] - 1e-6 and any(
                            "SLEEVE" in b.words and np.linalg.norm(pt[:2]-b.mid[:2]) < radius
                            and path[:, 2].min() < b.lo[2] < b.hi[2] < pt[2] for b in a.near):
                        continue
                    if free or pt[2] <= ground + radius:
                        continue
                    if a.words & _SERVICES:
                        bad = next((b for b in a.near if (_drive(b) or b.name == "TYRE")
                                    and b.touches(pt, radius, endpoint=True)), None)
                        if bad:
                            yield _fault("wrong end", (a, bad), pt, detail=f"touches #{bad.i} {bad.p.name}")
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
    if "PIN" in a.words and any(b.words & {"LUG", "EYE"} and
                                any(a.touches(pt, .005) for pt in b.p.V)
                                for b in a.near):
        return  # running clearance in a bored lug
    if not a.near or (not detailed or a.words & {"FOOT", "STAND", "LEG", "BASE"}) and not any(
            b.tree.overlap(a.tree) or any(b.touches(pt, .02) for pt in a.p.V[::max(1, len(a.p.V)//32)])
            for b in a.near):
        yield _fault("unsupported", (a,), a.mid)


def unused(allowed, used):
    """Report only after the last pose. These rows have no geometry."""
    for names, reason in allowed.items():
        if frozenset(names) not in used:
            yield Fault("unused allowance", (), tuple(names), (), detail=reason, visible=False)


def inspect(parts, *, allowed=None, ground=0., detailed=False, ropes=(), opened=(), ends=None, used=None):
    """One state. Pass a shared used set across travel, then call unused once."""
    allowed = allowed or {}
    for names, reason in allowed.items():
        if (not isinstance(names, tuple) or len(names) != 2 or not all(isinstance(n, str) and n.strip() for n in names)
                or not isinstance(reason, str) or not reason.strip()):
            raise ValueError("An allowed pair needs two names and a reason")
    for (line, end), targets in (ends or {}).items():
        choices = targets if isinstance(targets, (list, tuple)) else (targets,)
        if (end not in (0, -1) or not choices or
                not all(isinstance(q, int) or isinstance(q, str) and q.strip() for q in (line, *choices))):
            raise ValueError("An end needs a line, 0 or -1 and a destination")
    ignore = {frozenset(names) for names in allowed}
    matched = set() if used is None else used
    placed = [_Part(i, p) for i, p in enumerate(parts) if len(p.T)]
    out = []
    if placed:
        for a, b in _pairs(placed, .04):
            if not detailed or _candidate(a, b):
                f = _overlap(a, b, detailed)
                if f:
                    out.append(f)
        world = _World(placed)
        out.extend(_routing(world, ropes))
        for a in placed:
            out.extend(_loose(a, world, ground, detailed, opened, ends or {}))
            a.near.clear()  # release BVHs at the end of this pose, even on a long sweep
    rows = []
    for f in out:
        key = frozenset(f.names)
        if len(f.names) == 2 and key in ignore:
            matched.add(key)
        else:
            rows.append(replace(f, visible=world.seen(f)))
    if used is None:
        rows.extend(unused(allowed, matched))
    return sorted(rows, key=Fault.rank)


def detail(level):
    key = level.lower()
    key = {"normal": "near", "close-up": "close", "traffic": "light"}.get(key, key)
    if key not in ("light", "near", "close", "full"):
        raise ValueError(f"Unknown level {level!r}")
    return key


def _rules(maker, spec):
    """A model or its maker module may publish maps, or functions of the spec."""
    rules = {}
    for key in ("allowed", "ends"):
        value = getattr(maker, "build_" + key, {})
        rules[key] = dict(value(spec) if callable(value) else value)
    return rules


def maker_level(sp, level):
    """1017a adds Full. Older makers have only their usual highest level."""
    from . import boats
    from .vehicles import modular
    level = detail(level)
    if boats.get(sp["kind"]) is not None:
        if level == "full":
            from .boats import ship_frame
            design = boats.design_of(sp)
            if design and design.frame is ship_frame.FRAME:
                if any(p.kind == "hull" and p.module.full for p in design.frame.layout(sp).pieces()):
                    return level
            return "close"
        return level
    if level == "full" and not hasattr(modular, "FULL"):
        return "close"
    return level


def prepare(sp, level):
    """Build a vehicle or boat spec. Return limits, pose function and maker rules."""
    import sys
    from . import boats, vehicles
    from .boats import bake, ship_frame
    from .vehicles import kit, machine_frame, modular, truck_frame
    requested = detail(level)
    level = maker_level(sp, requested)
    if level != requested:
        import warnings
        warnings.warn(f"{sp['design']} has no {requested} in this checkout. Checking {level}.", stacklevel=2)
    water = boats.get(sp["kind"]) is not None
    design = (boats if water else vehicles).design_of(sp)
    if design is None:
        raise ValueError(f"Unknown design {sp.get('design')}")
    # Modular designs share the frame's make function. Also read the
    # specific machine's plan or truck cab so its list can live beside it.
    makers = [design.make]
    if design.frame is machine_frame.FRAME:
        makers.append(machine_frame.machine_of(sp).plan)
    elif design.frame is truck_frame.FRAME:
        makers.append(truck_frame.cab_of(sp).make)
    rules = {"allowed": {}, "ends": {}}
    for maker in makers:
        if maker is not None:
            for key, values in _rules(sys.modules[maker.__module__], sp).items():
                rules[key].update(values)
    if design.frame is machine_frame.FRAME:
        lay = machine_frame.FRAME.layout(sp)
        limits = {q.id: (q.lo, q.hi) for q in lay.rig.moves}
        cache = {}

        def machine(values):
            # Solve all dependent rams and redraw flexible lines at this pose.
            from copy import copy
            placed = copy(lay)
            placed.state = lay.rig.solve({**lay.pose, **values})
            parts, doors = [], {}
            for p in placed.pieces():
                if p.key not in cache:
                    cache[p.key] = modular.model_of(p, level, True, machine_frame.BUDGET)
                item = modular.spun(cache[p.key], p)
                parts.extend(item.parts)
                doors.update(item.doors)
            return parts, joints(kit.Model(parts, doors=doors))

        parts, moves = machine({})
        limits.update({control(k, m): (m.lo, m.hi) for k, m in moves.items()})

        def state(values):
            ps, hinges = machine(values) if values else (parts, moves)
            return posed(ps, hinges, values), []
        return limits, state, rules
    if water:
        if design.frame is ship_frame.FRAME:
            model = ship_frame.joined(design.frame.layout(sp), level, units=True)
        else:
            model = bake.model(sp, level)
    else:
        with kit.at_level("close" if level == "full" else level):
            model = design.make(sp, level, True)
    for key, values in _rules(model, sp).items():
        rules[key].update(values)
    moves = joints(model)
    limits = {control(k, m): (m.lo, m.hi) for k, m in moves.items()}
    return limits, lambda values: (posed(model.parts, moves, values), []), rules


def check(thing, level="normal", **options):
    """Check a spec at rest, an already made model or a list of placed parts."""
    if isinstance(thing, dict):
        _, state, rules = prepare(thing, level)
        parts, ropes = state({})
        options.setdefault("ropes", ropes)
    else:
        detail(level)
        parts = getattr(thing, "parts", thing)
        rules = _rules(thing, None)
    for key, values in rules.items():
        options[key] = {**values, **options.get(key, {})}
    return inspect(parts, detailed=True, **options)


def poses(limits):
    """Five stations per independent control and the complete two-control grids."""
    values = {k: np.linspace(lo, hi, 5).tolist() for k, (lo, hi) in limits.items() if lo != hi}
    for k, xs in values.items():
        for x in xs:
            yield {k: x}
    for a, b in itertools.combinations(values, 2):
        for x, y in itertools.product(values[a], values[b]):
            yield {a: x, b: y}


@dataclass(frozen=True)
class _Spin:
    at: tuple
    axis: tuple
    turns: float
    on: str
    how: str = "spin"
    lo: float = 0.
    hi: float = 1.
    title: str = ""


def joints(model, steering=30):
    """Boat Moves and vehicle Doors. One steering control for the steered axles."""
    from .boats.model import Move
    moves = dict(getattr(model, "moves", {}))
    for name, d in getattr(model, "doors", {}).items():
        if isinstance(d, dict):  # machine nodes are positioned by its Rig
            continue
        if d.how == "spin":
            turns, *axis = d.far
            if len(axis) != 3 or not np.linalg.norm(axis):
                raise ValueError(f"{name} needs a nonzero spin axis")
            moves[name] = _Spin(d.pivot, tuple(axis), turns, d.on)
        elif d.how == "slide":
            moves[name] = Move(d.pivot, d.far, "slide", 0, 1, d.on)
        elif d.how == "spin":
            moves[name] = Move(d.pivot, d.far[1:], "turn", 0, 360 * d.far[0], d.on, free=True)
        elif isinstance(d.how, tuple):
            moves[name] = Move(d.pivot, d.how, "turn", 0, d.far, d.on)
        else:
            # Vehicle parts._swung tips +X upwards for the named Y hinge.
            # Explicit axes and boat moves use ordinary right-handed turns.
            axis = {"x": _AXES[0], "y": -_AXES[1], "z": _AXES[2]}.get(d.how, d.how)
            moves[name] = Move(d.pivot, axis, "turn", 0, d.far, d.on)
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
                if m.how == "spin":
                    v *= 360 * m.turns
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


def _same_groove(a, b):
    # The luffing and hanging arcs are calculated in different frames.
    return (abs(a.r - b.r) <= .001 and np.linalg.norm(np.subtract(a.centre, b.centre)) <= .001
            and abs(np.dot(_unit(np.asarray(a.axis)), _unit(np.asarray(b.axis)))) > .999)


def _in_groove(wheel, point, diameter):
    offset = point - wheel.centre
    axis = _unit(np.asarray(wheel.axis))
    across = offset @ axis
    return abs(across) <= diameter and abs(np.linalg.norm(offset - across*axis) - wheel.r) <= diameter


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
        if a.role == "guide" and b.role == "head" and _same_groove(a, b):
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
    measured = []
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
        if any(_same_groove(q, other) for other in measured):
            continue
        measured.append(q)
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


def _intersection(left, right):
    """A point on both triangles. Reject coplanar contact and near misses."""
    from mathutils.geometry import intersect_ray_tri
    from mathutils import Vector
    for tri, edges in ((left, right), (right, left)):
        vertices = tuple(map(Vector, tri))
        for i in range(3):
            start = Vector(edges[i-1])
            delta = Vector(edges[i]) - start
            pt = intersect_ray_tri(*vertices, delta, start)
            if pt is not None and 0 < (pt-start).dot(delta) < delta.length_squared:
                return np.array(pt)


def _self_hit(a, path, radius, faces, rigid):
    """One witness per bad run. Check the actual skin, including a local
    fold even where two centre-line chords share an end. The kit splits
    sharp edges for shading, so compare positions, not vertex numbers.
    """
    if len(path) < 3:
        return
    faces = a.p.T[faces]
    tri = a.p.V[faces]
    if len(faces) == len(a.p.T):
        tree = a.tree
    else:
        tree = BVHTree.FromPolygons(tri.reshape(-1, 3).tolist(),
                                    np.arange(tri.size//3).reshape(-1, 3).tolist(), all_triangles=True)
    # A pull wire doubles back to form a small terminal eye. Let
    # adjoining faces turn through its corners and meet at the knot.
    # A crossing of separate spans elsewhere is still a fault.
    loops = []
    for at, points in ((0, path), (len(path)-1, path[::-1])):
        meet = np.flatnonzero(np.linalg.norm(points[3:] - points[0], axis=1) < 1e-6)
        if len(meet):
            other = abs(at - int(meet[0]) - 3)
            loops.append((min(at, other), max(at, other), path[at]))
    n = len(faces) // (2*len(path))
    for i, j in tree.overlap(tree):
        if i >= j:
            continue
        if not set(map(tuple, tri[i])).isdisjoint(map(tuple, tri[j])):
            continue
        # At a returning end the caps deliberately meet. Else require
        # an edge intersecting another face, not just touching boxes.
        point = _intersection(tri[i], tri[j])
        if point is None or any(np.linalg.norm(point - end) < 2*radius for _, _, end in loops):
            continue
        x, y = sorted((i//(2*n), j//(2*n)))
        # A forged hook or a bent bar can have a sharp local corner.
        # Still check distant lengths against each other under any name.
        if rigid and (y >= len(path)-1 or
                      np.linalg.norm(np.diff(path[x+1:y+1], axis=0), axis=1).sum() < 3*radius):
            continue
        if y < len(path)-1 and y > x+1:
            distance, _ = _cross(*path[x:x+2], *path[y:y+2])
            if distance < 2*radius:
                return _fault("self crossing", (a, a), point, 2*radius-distance,
                              detail=f"spans {x} and {y}, nominal diameter less centre-line gap")
        if y <= x+1 and any(lo <= x and y < hi for lo, hi, _ in loops):
            continue
        return _fault("self crossing", (a, a), point, detail="folded tube faces")


def _piercing(path, radius, b):
    """A panel crossing, including at a waypoint but away from the terminals."""
    for start, end in zip(path, path[1:]):
        length = np.linalg.norm(end-start)
        if length < 1e-6:
            continue
        hit, normal, _, _ = b.tree.ray_cast(start, end-start, length)
        if hit is None or abs(np.dot(normal, end-start)) < .1*length:
            continue
        if min(np.linalg.norm(np.asarray(hit)-pt) for pt in path[[0, -1]]) > 3*radius:
            return hit


def _drive(b):
    return b.name.endswith(("FAN", "FAN BLADE", "BELT")) and "SEAT" not in b.words


def _hazards(a):
    """Test the hose skin too. It can clip a fan or belt even when its
    centreline clears. For panels require the centre line to penetrate."""
    for b in a.near:
        drive = _drive(b)
        if not drive and not b.words & _SHEETS:
            continue
        if np.any(a.lo > b.hi) or np.any(a.hi < b.lo):
            continue
        hits = a.tree.overlap(b.tree) if drive else ()
        for path, radius, faces in a.runs:
            point = _piercing(path, radius, b)
            if drive and point is None:
                # A short length can be entirely inside a solid belt.
                point = next((pt for pt in path if b.touches(pt, 0., endpoint=True)), None)
            if drive and point is None:
                for i, j in hits:
                    if faces.start <= i < faces.stop:
                        point = _intersection(a.p.V[a.p.T[i]], b.p.V[b.p.T[j]])
                        if point is not None:
                            break
            if point is not None:
                yield _fault("through steel", (a, b), point, 2*radius, detail="line diameter at crossing")
                break


# The kit also draws bolts, welded bars and even figures with tube().
# Unknown labels are checked by geometry, except known rigid hardware.
_HARDWARE = _MATES | set("WELD PERSON HOOK CHAIN STUD EYE RING LEVER ARM RAIL CYLINDER ROD POST STAY BAR CRADLE POLE BELL RAM LADDER U-BOLT".split())
_SERVICES = {"PIPE", "HOSE", "WIRE", "CABLE", "ROPE", "LOOM"}


def _routing(world, ropes):
    """Check all tube skins. Only identified ropes enter the line-to-line sweep."""
    by_id = {a.i: a for a in world.parts}
    drawn = {r.part for r in ropes}
    paths, wraps = [], {}
    for r in ropes:
        yield from _rope_checks(r, by_id)
        paths.append((by_id[r.part], r.path, r.diameter/2))
        for wheel, first, last in r.contacts:
            for index in range(first-1, last+1):
                wraps.setdefault((id(r.path), index), []).append(wheel)
    for a in world.parts:
        if a.i in drawn or not a.runs:
            continue
        rigid = (a.words & _HARDWARE and not a.words & _SERVICES) or {"RAIL", "WIRE"} <= a.words
        if not rigid:
            yield from _hazards(a)
        for path, radius, faces in a.runs:
            if not _coiled(path):
                hit = _self_hit(a, path, radius, faces, rigid)
                if hit:
                    yield hit
            if a.name.endswith(("ROPE", "WIRE", "CABLE")) and "RAIL" not in a.words:
                paths.append((a, path, radius))
    spans = []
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
            if path is other and (abs(i-j) <= 1 or a.i not in drawn):
                continue
            if np.any(upper < lo) or np.any(hi < lower):
                continue
            if path is other:
                # Neighbouring chords along a bend share the rope cross-section.
                u, v = sorted((i, j))
                if np.linalg.norm(np.diff(path[u+1:v+1], axis=0), axis=1).sum() < 3*radius:
                    continue
            dist, pt = _cross(start, end, c, d)
            if path is other and any(_same_groove(w1, w2) and _in_groove(w1, pt, radius+r)
                                     for w1 in wraps.get((id(path), i), ())
                                     for w2 in wraps.get((id(path), j), ())):
                continue
            # A split line can end and start on the same joint.
            if path is not other and min(np.linalg.norm(x-y) for x in (start, end) for y in (c, d)) < radius+r:
                continue
            if dist < .9*(radius+r):
                yield _fault("crossed lines", (a, b), pt, radius+r-dist)
        live.append((lo, hi, a, i, path, start, end, radius))
