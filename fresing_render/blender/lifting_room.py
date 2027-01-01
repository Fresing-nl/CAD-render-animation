"""1023i – the suspended parts against their own crane, independent of site clearance.

Work in the crane model (metres). Keep each part at joint zero and bring the
hook into each group of steel parts' frame. Only open meshes whose boxes
the suspended assembly reaches. Nothing here sets a frame or moves a part.
"""
from __future__ import annotations

from collections import defaultdict
from functools import cached_property

import numpy as np
from mathutils import Matrix, Quaternion, Vector

from ..core import clash, clash_pairs, lifting, lifting_path as P, lifting_shapes as shapes, units_text as ut
from . import build, cylinders, lifting as L, lifting_hook_choice, lifting_landing, lifting_rig
from . import lifting_rope as rope, lifting_zones as zones, paths, swing

# Mesh and pose rounding at a bed on which the load stands must not be a clash.
TOUCH = 0.0005
STEP = 0.005               # m, sample at most this much relative travel near the steel
BLOCK, FALL, LOAD = "hook block", "hoist rope", "load box"
# The line runs in these grooves and ends in this socket. They still count
# against the block and the load. The boom head itself counts against all three.
RETURN = "return rope"
FITTINGS = {"HEAD SHEAVE", "JIB HEAD SHEAVE", "TIP SHEAVE", "ROPE ANCHOR PLATE", "ROPE SOCKET PIN",
            "ROPE SOCKET WEDGE", "ROPE WEDGE SOCKET", "WIRE ROPE CLIP", "WIRE ROPE END"}


def _motion(rig, joint, values):
    m = rig.motion(joint, values)
    m[:3, 3] *= .001
    return m


class Part:
    """Only for the duration of a check. Never cache Blender references across undo."""

    def __init__(self, name, matrix, ob=None, shape=None):
        self.name, self.matrix, self.ob, self.shape = name, matrix, ob, shape
        corners = np.asarray(ob.bound_box) if ob is not None else shape.verts
        pts = clash.transform(matrix, corners)
        self.lo, self.hi = pts.min(0), pts.max(0)

    @cached_property
    def mesh(self):
        v, t = zones._arrays(self.ob) if self.ob is not None else (self.shape.verts, self.shape.tris)
        return clash_pairs.Mesh(clash.transform(self.matrix, v), t)


def _falls(rig, crane):
    """The very same head-to-block spans as Reeve, including the second winch."""
    spec = rope.spec(rig.data, rig)
    rv = rope.RV.from_data(spec, rope.falls_of(rig.data))
    frames = rope._frames(None, crane, rig, spec, {})
    inv = np.linalg.inv(np.array(crane.root.matrix_world))
    head, block, drum = (inv @ frames[k][0] for k in ("head", "block", "drum"))
    ends, returns = [], []
    for k in range(rv.ropes):
        path = rope.RV.path(rv, (np.linalg.inv(head) @ drum)[:3, 3], (np.linalg.inv(drum) @ head)[:3, 3], rope=k)
        for (a, p), (b, q) in zip(path, path[1:]):
            # The loader can fold the entire head below its bed. The
            # incoming tangent from the return wheel then cuts the bed.
            # Both axes ride on the last extension, so the span is rigid.
            if b == "head" and a.startswith("guide ") and rv.guides[-1].name == "tip return":
                guide, joint = frames[a]
                returns.append([(inv @ guide @ np.r_[p, 1])[:3], (head @ np.r_[q, 1])[:3]])
            if {a, b} == {"head", "block"}:
                h, f = (p, q) if a == "head" else (q, p)
                ends.append([(head @ np.r_[h, 1])[:3], (block @ np.r_[f, 1])[:3]])
    lead = (joint, np.array(returns).reshape(-1, 3)) if returns else None
    return frames["head"][1], np.asarray(ends), rv.rope_d / 2, lead


def _row(kind, part, depth, time, slider):
    value = ut.mm(depth, 1)
    when = "Now" if time is None else f"At frame {time:.2f}"
    if slider:
        when = f"At {time:.2f} % of the slider"
    return P.Row("ROOM", "Hook room", lifting.RED, value=value, measure=float(depth), t=time,
                 words=f"{when} the {kind} overlaps {part} on this crane by {value}.")


class Room:
    slider = False

    def __init__(self, scene, crane, load):
        self.rig = rig = L.rig_of(crane)
        self.hoist = rig.role["hoist"]
        self.head, self.ends, self.radius, self.lead = None, None, 0., None
        self.steel = defaultdict(list)
        self.pins = {}
        self.landing = None
        self.block, self.load = [], []
        self.now = L.values(scene, crane)
        root = np.linalg.inv(np.array(crane.root.matrix_world))
        self.scale = 1 / np.linalg.norm(root[:3, 0])
        pre = L.prefix(crane)
        upright = swing.Still(scene)
        zero = {None: root}

        def at_zero(j):
            if j not in zero:
                zero[j] = np.linalg.inv(_motion(rig, j, self.now)) @ root
            return zero[j]

        def carrier(ob):
            j = zones.carrier_joint(scene, ob)
            name = j.name[len(pre):] if j and j.name.startswith(pre) else None
            return name if name in rig.by else None

        fixed = lifting_hook_choice.in_use(crane)
        if not fixed and rope.is_reeved(crane):
            self.head, self.ends, self.radius, self.lead = _falls(rig, crane)
        hanging = load is not None and load.rig_state == "HUNG" and load.hung_on == crane.name
        carried = {o.name for o in L.load_parts(load)} if hanging else set()
        for ob in L.crane_objects(scene, crane):
            if (ob.type != "MESH" or not len(ob.data.polygons) or ob.name in carried or
                    ob.get(zones.RIGGING_TAG) is not None or ob.get(build.PROP_KIND) not in ("part", None)):
                continue
            name = str(ob.get(build.PROP_NAME, ob.name))
            if name == "HOIST ROPE" or not zones._visible(ob):
                continue
            if ob.get(rope.TAG) and not ob.name.startswith(rope.BLOCK):
                continue
            joint = carrier(ob)
            cyl = cylinders.cylinder_of_object(scene, ob)
            if cyl and cyl.ends == "PINS" and ob.parent in (cyl.barrel_empty, cyl.rod_empty):
                # The rod follows both pins, not just the joint under the barrel.
                base, tip = carrier(cyl.frame), carrier(cyl.pin)
                joint = (cyl.name, ob.parent == cyl.rod_empty)
                self.pins[joint] = (base, at_zero(base) @ upright(cyl.frame), tip, at_zero(tip) @ upright(cyl.pin))
                zero[joint] = np.linalg.inv(upright(ob.parent))
            block = joint == self.hoist or (fixed and name.startswith("FIXED HOOK"))
            if block:
                joint = self.hoist
            part = Part(name, at_zero(joint) @ upright(ob), ob=ob)
            (self.block if block else self.steel[joint]).append(part)
        if hanging:
            pts = lifting_rig.load_points(load, rest=True)
            if len(pts):
                # The box rotates with the load, not with the world's axes.
                m = np.eye(4)
                if load.kind == "BOX":
                    m = np.linalg.inv(lifting_rig.rest_matrix(load)) @ np.array(load.box.matrix_world)
                    pts = clash.transform(np.linalg.inv(m), pts)
                box = shapes.box((pts.min(0) + pts.max(0)) / 2, np.ptp(pts, axis=0))
                hang = at_zero(self.hoist) @ lifting_rig.still_matrix(load)
                self.load.append(Part(LOAD, hang @ m, shape=box))
                if load.hang and lifting_landing.BASIS in load.hang:
                    self.landing = _landing(load.hang, hang)

    def _hit(self, part, kind, rel, ends):
        """Only a measured intersection counts, never overlapping bounds."""
        if kind in (FALL, RETURN):
            for a, b in ends.reshape(-1, 2, 3):
                d = _rope_depth(part, a, b, self.radius)
                if d > TOUCH:
                    return d
        else:
            for thing in self.load if kind == LOAD else self.block:
                lo, hi = clash._moved_boxes(rel, thing.lo[None], thing.hi[None])
                if np.all(np.minimum(hi, part.hi) - np.maximum(lo, part.lo) > TOUCH):
                    d, _ = clash_pairs.narrow(part.mesh, thing.mesh, rel)
                    if d > TOUCH:
                        return d

    def _poses(self, values, times, only=None):
        """Relative matrices for all times in one pass over the joints."""
        n = len(values)

        given = {k: np.array([v[k] for v in values]) for k in values[0]}
        cache = {}

        def transforms(joint):
            if isinstance(joint, tuple):
                base, frame, tip, pin = self.pins[joint]
                return _cylinder(transforms(base) @ frame, transforms(tip) @ pin, joint[1])
            if joint in cache:
                return cache[joint]
            R, t = self.rig.transforms(joint, given)
            m = np.tile(np.eye(4), (n, 1, 1))
            m[:, :3, :3], m[:, :3, 3] = R, t * .001
            cache[joint] = m
            return m

        hook = transforms(self.hoist)
        bodies = {}
        for kind, parts in ((BLOCK, self.block), (LOAD, self.load)):
            if parts:
                lo, hi = np.min([p.lo for p in parts], 0), np.max([p.hi for p in parts], 0)
                m = hook @ self.landing(times) if kind == LOAD and self.landing else hook
                bodies[kind] = (m, clash.corners(lo[None], hi[None])[0], 0.)
        if self.head:
            bodies[FALL] = (transforms(self.head), self.ends[:, 0], self.radius)
        if self.lead:
            bodies[RETURN] = (transforms(self.lead[0]), self.lead[1], self.radius)
        for joint in sorted(self.steel, key=lambda j: j is not None):
            if only is not None and joint not in only:
                continue
            inv = np.linalg.inv(transforms(joint))
            for kind, (m, points, margin) in bodies.items():
                if only is not None and kind not in only[joint]:
                    continue
                if kind == RETURN and joint == self.lead[0]:
                    continue            # its own roller and the sheave at the other end
                rel = inv @ m
                moved = points @ rel[:, :3, :3].transpose(0, 2, 1) + rel[:, None, :3, 3]
                if kind == FALL:
                    bottom = inv @ hook
                    moved = np.stack((moved, self.ends[:, 1] @ bottom[:, :3, :3].transpose(0, 2, 1)
                                      + bottom[:, None, :3, 3]), axis=2).reshape(n, -1, 3)
                yield joint, kind, rel, moved, margin

    def at(self, values, time=None):
        return self._scan([time], [values])

    def _scan(self, times, values, only=None):
        first = None
        for joint, kind, rel, moved, r in self._poses(values, times, only):
            lo, hi = moved.min(1) - r, moved.max(1) + r
            parts = self.steel[joint] if only is None else only[joint][kind]
            for part in parts:
                if kind in (FALL, RETURN) and part.name in FITTINGS:
                    continue
                for i in np.flatnonzero(((lo < part.hi) & (hi > part.lo)).all(1)):
                    if first and (times[i] is None or times[i] >= first.t):
                        break
                    d = self._hit(part, kind, rel[i], moved[i])
                    if d:
                        first = _row(kind, part.name, d * self.scale, times[i], self.slider)
                        break
        return first

    def along(self, read, times):
        """Search in time order. Test the swept boxes, then sample the actual
        curves more closely only where steel could cut through them."""
        # A fast slew may go round a corner between two clear keys. Split
        # rotations before using the chord, including a complete revolution.
        times = np.array(sorted(set(times)))
        values = [read(t) for t in times]
        angles = [j["name"] for j in self.rig.driven() if j["kind"] == "ROTATE"]
        extra = []
        for i, (a, b) in enumerate(zip(values, values[1:])):
            degrees = sum(abs(b.get(k, 0.) - a.get(k, 0.)) for k in angles)
            if degrees > 1:
                extra.extend(np.linspace(times[i], times[i + 1], int(degrees) + 2)[1:-1])
        if extra:
            times = np.sort(np.r_[times, extra])
            values = [read(t) for t in times]
        if len(times) == 1:
            return self.at(values[0], times[0])
        # Limit the space for the lane arrays on very long films.
        for start in range(0, len(times) - 1, 512):
            hit = self._sweep(read, times[start:start + 513], values[start:start + 513])
            if hit:
                return hit

    def _sweep(self, read, times, values):
        steps = np.zeros(len(times) - 1, int)
        near = defaultdict(lambda: defaultdict(list))
        for joint, kind, rel, moved, r in self._poses(values, times):
            low, high = moved.min(1), moved.max(1)
            lo = np.minimum(low[:-1], low[1:]) - r - STEP
            hi = np.maximum(high[:-1], high[1:]) + r + STEP
            whole_lo, whole_hi = lo.min(0), hi.max(0)
            travel = np.linalg.norm(np.diff(moved, axis=0), axis=2).max(1)
            for part in self.steel[joint]:
                if kind in (FALL, RETURN) and part.name in FITTINGS:
                    continue
                if (whole_lo > part.hi).any() or (whole_hi < part.lo).any():
                    continue
                which = ((lo <= part.hi) & (hi >= part.lo)).all(1)
                if not which.any():
                    continue
                if kind in (FALL, RETURN):
                    which &= _ropes_near(part, moved, r, travel)
                    if not which.any():
                        continue
                near[joint][kind].append(part)
                steps[which] = np.maximum(steps[which], 1 + (travel[which] / STEP).astype(int))
        for i in np.flatnonzero(steps):
            for start in range(0, steps[i] + 1, 64):
                tt = times[i] + (times[i + 1] - times[i]) * np.arange(start, min(start + 64, steps[i] + 1)) / steps[i]
                hit = self._scan(tt, [read(t) for t in tt], near)
                if hit:
                    return hit


def _landing(emp, hang):
    """The hang's own baked keys while the slings go tight or slack. Replace
    its free-hanging basis with the keyed basis, keeping swing out of both."""
    before = hang @ np.linalg.inv(np.array(lifting_landing._basis(emp)))
    after = np.linalg.inv(hang)
    curves = {(fc.data_path, fc.array_index): fc for fc in paths._fcurves(emp)}
    xyz = [curves["location", i] for i in range(3)]
    quat = [curves["rotation_quaternion", i] for i in range(4)]

    def basis(t):
        if t is None:
            return np.array(emp.matrix_basis)
        position = Vector([fc.evaluate(t) for fc in xyz])
        rotation = Quaternion([fc.evaluate(t) for fc in quat]).normalized()
        return np.array(Matrix.LocRotScale(position, rotation, None))

    return lambda times: before @ np.array([basis(t) for t in times]) @ after


def _cylinder(frame, pin, rod):
    """The same locked track as cylinders._aim, with the rod at its pin."""
    z = frame[:, :3, 2]
    y = np.cross(z, pin[:, :3, 3] - frame[:, :3, 3])
    y /= np.linalg.norm(y, axis=1, keepdims=True)
    frame[:, :3, 0] = np.cross(y, z)
    frame[:, :3, 1] = y
    if rod:
        frame[:, :3, 3] = pin[:, :3, 3]
    return frame


def _clip(part, a, b, grow):
    """Parameters on a--b inside a box expanded by grow, also for arrays of spans."""
    v = b - a
    v = np.where(v == 0, 1e-14, v)
    p = (part.lo - grow - a) / v
    q = (part.hi + grow - a) / v
    return np.maximum(0., np.minimum(p, q).max(-1)), np.minimum(1., np.maximum(p, q).min(-1))


def _ropes_near(part, moved, radius, travel):
    a, b = moved[:-1, ::2], moved[:-1, 1::2]
    lo, hi = _clip(part, a, b, radius + STEP + travel[:, None, None])
    possible = (hi >= lo).any(1)
    if possible.any() and _outside(part, moved, radius + STEP):
        return np.zeros_like(possible)
    return possible


def _outside(part, moved, margin):
    """Can any lane reach any triangle box over this whole motion?

    At distance s >= 0 along a fall its x is at most max(start.x) +
    s * max(direction.x) over all poses. Each side of a triangle box
    bounds s in this way. Especially useful where an entire bundle of
    falls runs between the cheeks of a boom head.
    """
    starts = moved[:, ::2]
    v = moved[:, 1::2] - starts
    lengths = np.linalg.norm(v, axis=2)
    if not lengths.min():
        return False
    v /= lengths[:, :, None]
    if len(part.mesh.t) * len(lengths[0]) > 500_000:
        return False                     # avoid a large lanes × triangles allocation
    low, high = part.mesh.tbox
    # Each inequality is rate * s >= need (lane, triangle, xyz).
    lower, upper = 0., lengths.max(0)[:, None]
    for rate, need in ((v.max(0), low[None] - starts.max(0)[:, None] - margin),
                       (-v.min(0), starts.min(0)[:, None] - high[None] - margin)):
        rate = rate[:, None]
        lower = np.maximum(lower, np.where(rate > 0, need / np.maximum(rate, 1e-14), -np.inf).max(2))
        upper = np.minimum(upper, np.where(rate <= 0, need / np.minimum(rate, -1e-14), np.inf).min(2))
    if (lower <= upper).any():
        return False
    # A whole line buried inside a solid need not cross a face.
    return not any(part.mesh._inside_by_rays(p - part.mesh.c, tree=part.mesh.tree) for p in starts[0]
                   if (p > part.lo).all() and (p < part.hi).all())


def _rope_depth(part, a, b, radius):
    """A long fall can go right through a thin plate without a single
    vertex near it. Bound the distance to the steel over each half-span
    by its midpoint distance minus half its length, down to TOUCH."""
    lo, hi = _clip(part, a, b, radius)
    if lo > hi:
        return 0.
    m = part.mesh
    v = b - a
    length = np.linalg.norm(v)
    stack = [(lo, hi)]
    while stack:
        left, right = stack.pop()
        mid = (left + right) / 2
        p = a + mid * v
        _, _, _, gap = m.tree.find_nearest(p - m.c)
        if gap is None:
            continue
        if mid == (lo + hi) / 2 and m.closed and m._inside_by_rays(p - m.c, tree=m.tree, dist=gap):
            return radius + gap
        if gap < radius - TOUCH:
            return radius - gap
        if (right - left) * length > TOUCH and gap - (right - left) * length / 2 < radius - TOUCH:
            stack.extend(((left, mid), (mid, right)))
    return 0.


def check(scene, crane, load, read=None, times=None, *, every=False, slider=False):
    """No extra row on a clear lift."""
    try:
        room = Room(scene, crane, load)
        room.slider = slider
        if read is None:
            return room.at(room.now)
        if every:                  # reference run, only at the given frames
            for i in range(0, len(times), 512):
                frames = times[i:i + 512]
                hit = room._scan(frames, [read(t) for t in frames])
                if hit:
                    return hit
            return None
        return room.along(read, times)
    except (ValueError, KeyError, ArithmeticError, RuntimeError) as exc:
        return P.Row("ROOM", "Hook room", words=f"Hook room not checked – {exc}.")
