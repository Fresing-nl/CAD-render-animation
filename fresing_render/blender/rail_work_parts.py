"""Moving modules for 0905f. Keep the vehicle library immutable, including on other cars of this row.

A vehicle body is a collection of instances on points. Only the points which move get private
geometry. The ordinary assembly still supplies paint, dirt, lettering, lamps and mounting positions.
"""
from __future__ import annotations

import math
from dataclasses import replace

import bpy
import numpy as np

from ..core.vehicles import bake, modular, spec, train_frame
from . import rail_drive as T, vehicle_pieces as VP, vehicles as V

LEVELS = ("Near", "Light", "Far")
BASE = "rw_original"
MADE = "rw_created"


def _private(body):
    mod = body.modifiers[V.GROUP]
    if BASE in body:
        obj = V._slot(mod, "Near").value
        return obj, V._slot(obj.modifiers[VP.GROUP], "Shapes").value
    original = [V._slot(mod, level).value for level in LEVELS]
    obj = original[0].copy()
    obj.data = obj.data.copy()
    for name in (V.SHAPE, V.PART + "_level"):
        if name in obj:
            del obj[name]
    slot = V._slot(obj.modifiers[VP.GROUP], "Shapes")
    col = slot.value.copy()
    slot.value = col
    body[BASE] = dict(zip(LEVELS, original))
    for level in LEVELS:
        V._slot(mod, level).value = obj
    body.update_tag()
    return obj, col


def clear(scene):
    trash = set()
    for body in list(scene.objects):
        if BASE in body:
            mod = body.modifiers.get(V.GROUP)
            if mod:
                obj = V._slot(mod, "Near").value
                if obj and VP.GROUP in obj.modifiers and not obj.get(V.SHAPE):
                    col = V._slot(obj.modifiers[VP.GROUP], "Shapes").value
                    trash.update([obj, obj.data, col])
                    for child in col.objects:
                        if child.get(MADE):
                            trash.update([child, child.data])
                            keys = child.data.shape_keys
                            if keys and keys.animation_data and keys.animation_data.action:
                                trash.add(keys.animation_data.action)
                for level, old in body[BASE].items():
                    V._slot(mod, level).value = old
                body.update_tag()
            del body[BASE]
        if body.get(MADE):
            trash.add(body)
            if body.data:
                trash.add(body.data)
                trash.update(m for m in body.data.materials if m and m.get(MADE))
            if body.animation_data and body.animation_data.action:
                trash.add(body.animation_data.action)
        if "rw_spring" in body:
            body.delta_location.z = body["rw_spring"]
            del body["rw_spring"]
        for c in list(body.constraints):
            if c.name.startswith("FR yard · ") and getattr(c, "target", None) and c.target.get(MADE):
                body.constraints.remove(c)
    if trash:
        bpy.data.batch_remove(list(trash))


class Part:
    def __init__(self, body, piece, level):
        self.piece = piece
        self.model = model = modular.model_of(piece, level, True, train_frame.BUDGET)
        parts = [p for p in model.parts if p.node == "body"]
        data, names = bake._arrays(parts, model, {})
        self.base = data["V"]
        self.rows = []
        i = 0
        for p in parts:
            self.rows.append((p.name, slice(i, i + len(p.V)), (p.V.min(0) + p.V.max(0)) / 2))
            i += len(p.V)
        combo, col = _private(body)
        choices = [i for i, (_, M) in enumerate(VP.places(combo)) if np.allclose(M, piece.matrix, atol=.0001)]
        if not choices:
            raise ValueError("This vehicle changed. Put the train on the track again")
        # Blender sorts by name. Z comes after all library members (FR); preserve previous private indices.
        me = V._mesh("Yard " + piece.module.id, data, names, model.lamps)
        ob = bpy.data.objects.new(f"ZYard {len(col.objects):06d}", me)
        ob[MADE] = True
        col.objects.link(ob)
        combo.data.attributes["idx"].data[choices[0]].value = len(col.objects) - 1
        combo.data.update()
        self.ob = ob
        ob.shape_key_add(name="Rest", from_mix=False)

    def shape(self, name, verts):
        blocks = self.ob.data.shape_keys.key_blocks
        if name not in blocks:
            shape = self.ob.shape_key_add(name=name, from_mix=False)
            shape.data.foreach_set("co", np.asarray(verts, "f4").ravel())
        return blocks[name]

    def animate(self, name, verts, points):
        key = self.shape(name, verts)
        for f, v in points:
            key.value = float(v)
            key.keyframe_insert("value", frame=float(f))


def _part(k, root, piece):
    cache = k.__dict__.setdefault("yard_parts", {})
    name = root.name, piece.kind, piece.at
    if name not in cache:
        body = T._nodes(k.scene, [root])[root.name]["body"]
        # A camera inside a car uses its Full body even while the doors are keyed.
        level = modular.FULL if piece.kind == "body" and spec.is_full(V.spec(root)) else "near"
        cache[name] = Part(body, piece, level)
    return cache[name]


def _doors(part, lay, side, a, b):
    from ..core.vehicles.trains.body_car import TWO_LEAVES
    slide, plug, step = (part.base.copy() for _ in range(3))
    for name, sl, (x, y, z) in part.rows:
        if y * side <= 0:
            continue
        if lay.body.id == "closed":
            if x > 0 and name.startswith(("SLIDING WALL", "WALL EDGE", "WALL JOINT", "WALL BOLT", "WALL ROLLER", "WALL HANDLE")):
                plug[sl, 1] += .11 * side
                slide[sl, 0] -= lay.body_l / 2 - .14
            continue
        if name.startswith("DOOR STEP"):
            step[sl, 1] += side * .23
            if name == "DOOR STEP EDGE":
                step[sl, 2] += .005
                step[sl, 1] -= side * np.maximum(.0, abs(y) - step[sl, 1]*side + .23) * 2
        elif name.startswith(("CAR DOOR", "ROOM LEAF", "DOOR GLASS", "DOOR BACK", "DOOR REVEAL",
                              "DOOR EDGE", "DOOR BUTTON", "DOOR HANDLE")):
            x0, width, _ = min(lay.doors(), key=lambda d: abs(d[0] - x - lay.body_x))
            single = width < TWO_LEAVES
            sense = 1 if single or x + lay.body_x >= x0 - .002 else -1
            plug[sl, 1] += side * .09
            slide[sl, 0] += sense * (width if single else width / 2)
    d = b - a
    for name, verts, lo, hi in (("Threshold", step, 0, .28), ("Plug", plug, .10, .32), ("Slide", slide, .32, 1.)):
        part.animate(name + str(side), verts, [(a, 0), (a + lo*d, 0), (a + hi*d, 1), (b, 1)])


def _align(points, a, b, c, d):
    """Map the axis a-b to c-d in the side elevation. Preserve cross sections."""
    u, v = b - a, d - c
    n = np.array([-u[1], u[0]]) / np.linalg.norm(u)
    m = np.array([-v[1], v[0]]) / np.linalg.norm(v)
    return c + np.outer((points - a) @ u / (u @ u), v) + np.outer((points - a) @ n, m)


def _screw(part, bow, reach, a, b, ride, fps):
    """Hung screw -> draw hook. One unused screw stays in its rack. Hoses meet below the link."""
    v = part.piece.v
    eye = np.array([.15 - v.reach, v.end_z - .04])
    one, two = eye + [.03, -.245], eye + [.012, -.460]
    tip = two + [-.128, .170]
    head = np.array([reach - .238, v.end_z + .04])
    d = b - a
    elastic, hose = part.base.copy(), part.base.copy()
    for name, sl, (x, y, z) in part.rows:
        if name in ("BUFFER HEAD", "BUFFER PLUNGER", "BUFFER GREASE"):
            elastic[sl, 0] += .035
        if name in ("BRAKE HOSE", "HOSE CLAMP", "HOSE COUPLING"):
            pts = hose[sl]
            side = np.sign(y)
            tap = np.array([.162 - v.reach, side*.315, v.end_z - .203])
            end = np.array([-.098, side*.315, .497])
            if name == "BRAKE HOSE":
                from ..core.vehicles.kit import tube
                path = [tap, tap+[.05, 0, -.055], tap+[.084, 0, -.18], tap+[.12, 0, -.29],
                        end+[-.118, 0, .04], end+[-.06, 0, .01], end]
                # Map the surviving vertices of the thinned library mesh back to the original rings.
                hung = tap + np.array([(0,0,0), (.055,0,-.055), (.080,side*.010,-.185),
                                       (.055,side*.045,-.320), (.010,side*.105,-.385),
                                       (-.030,side*.165,-.335), (-.050,side*.185,-.235)])
                before, after = [tube(name, "hose", line, .0225, 7, spline=3).V for line in (hung, path)]
                near = np.argmin(((pts[:,None] - before)**2).sum(2), axis=1)
                pts += after[near] - before[near]
            elif abs(y) > .4:
                old = tap + [-.05, side*.185, -.235]
                pts[:] = end + (pts - old)[:, [2, 1, 0]] * [1, 1, -1]
    if ride and ride.seconds > .1:
        offsets = np.arange(min(round(fps), round(ride.seconds*fps)), -1, -1)
        s = ride.motion(ride.seconds - offsets/fps)[0]
        part.animate("Plungers", elastic, zip(a-offsets, np.minimum(1, abs(s-s[-1])/.07)))
    part.animate("Brake pipe", hose, [(a, 0), (a + d*.60, 0), (a + d*.92, 1), (b, 1)])
    if not bow:
        return
    for n in range(1, 9):
        t = n/8
        target = tip + (head - tip)*t + np.array([.10, .14]) * math.sin(t*math.pi)
        first = one + (eye + [.24, -.022] - one)*t
        second = two + (head - [.21, .03] - two)*t
        verts = part.base.copy()
        for name, sl, (x, y, z) in part.rows:
            if name == "COUPLING BOW":
                axes = two, tip, second, target
            elif name == "SHACKLE" or (name == "SHACKLE EYE" and z > two[1]+.05):
                axes = eye, one, eye, first
            elif name.startswith(("SCREW", "HANDLE WEIGHT", "COUPLING SCREW", "COUPLING COLLAR", "SHACKLE EYE")):
                axes = one, two, first, second
            else:
                continue
            verts[sl, ::2] = _align(verts[sl, ::2], *axes)
        frame = a + d*(.14 + t*.46)
        points = [(a, 0), (frame - d*.46/8, 0), (frame, 1)]
        points += [(frame + d*.46/8, 0), (b, 0)] if n < 8 else [(b, 1)]
        part.animate(f"Link {n}", verts, points)


def apply(k, b, change, start, end):
    from .rail_work import find
    g = change.before
    if change.joint:
        u, ea, v, eb = change.joint
        joined = change.after[0] if b.rw_job == "COUPLE" else g
        a, c = (start, end) if b.rw_job == "COUPLE" else (end, start)
        left, right = [joined.train.row.cars[joined.ids.index(key)].lay for key in (u, v)]
        for root, lay, face, other, bow in ((u, left, ea, right.reach[eb], True), (v, right, eb, left.reach[ea], False)):
            p = next((p for p in lay.pieces() if p.kind == "end" and (p.at[0] > 0) == (face == "front")), None)
            if p and "screw" in p.module.joins:
                _screw(_part(k, find(k.scene, root), p), bow, other, a, c, change.ride, k.scene.render.fps / k.scene.render.fps_base)
    if b.rw_job == "EMPTY":
        i = g.ids.index(b.rw_car)
        p = g.train.row.cars[i].lay.pieces()[0]
        if p.module.id not in {"hopper", "tipping"} or not p.v.fill:
            k.warnings.append("Pick a full hopper or tipping wagon")
            return
        emptied = k.__dict__.setdefault("yard_empty", set())
        if b.rw_car in emptied:
            k.warnings.append("That wagon has already been emptied")
            return
        emptied.add(b.rw_car)
        point, axes = g.stand(T.worked(k.scene)).on([0]).body(i)
        M = np.eye(4)
        M[:3,3], M[:3,:3] = point[0], axes[0]
        _pour(k, _part(k, find(k.scene, b.rw_car), p), M @ p.matrix, start, end)
    if b.rw_job in {"UP", "DOWN"}:
        pantographs(k, g.stand(T.worked(k.scene)), [find(k.scene, uid) for uid in g.ids], start, 1, b.rw_job, end)
    if b.rw_job in ("OPEN", "CLOSE"):
        opened = k.__dict__.setdefault("yard_doors", {})
        worked = False
        for uid, car in zip(g.ids, g.train.row.cars):
            lay = car.lay
            if not lay.doors() and not car.sp["design"].startswith("rail_sliding"):
                continue
            side = (1 if b.rw_side == "LEFT" else -1) * (-1 if car.turned else 1)
            worked = True
            if b.rw_job == "OPEN":
                if uid in opened:
                    continue
                opened[uid] = side
            else:
                # A reversal between bars changes what "left" means. Retract the actual open leaves.
                side = opened.pop(uid, side)
            p = lay.pieces()[0]
            a, c = (start, end) if b.rw_job == "OPEN" else (end, start)
            _doors(_part(k, find(k.scene, uid), p), lay, side, a, c)
        if not worked:
            k.warnings.append("Pick a train with passenger doors or sliding walls")


def _support(scene, cargo, parent, local):
    """Absolute world transform of the new support. The load's original parenting and keys stay intact."""
    anchor = bpy.data.objects.new("Yard attachment", None)
    scene.collection.objects.link(anchor)
    anchor[MADE] = True
    anchor.empty_display_size = .08
    anchor.parent = parent
    anchor.matrix_basis = local
    c = cargo.constraints.new("COPY_TRANSFORMS")
    c.name = "FR yard · " + parent.name
    c.target = anchor
    return c


def _spring(body, at, load):
    from . import animation
    if "rw_spring" not in body:
        body["rw_spring"] = body.delta_location.z
    animation._channelbag(body, "OBJECT")
    for d, z in ((-2, 0), (3, -.037), (7, -.028), (12, -.032)):
        body.delta_location.z = body["rw_spring"] + (z if load else -.032 - z)
        body.keyframe_insert(data_path="delta_location", index=2, frame=at+d)


def transfers(scene, anim, blocks, warnings):
    """A load is placed at its seat at the start of the film. Sample each tool only at the hand-over.
    The two supports have exactly the same world pose there. A pair of constant curves changes ownership.
    """
    from . import animation, lamps
    from .rail_work import find
    pending = [b for b in blocks if b.rw_job in ("LOAD", "UNLOAD")]
    if not pending:
        return
    keep, chains = scene.frame_current, {}
    try:
        for b in pending:
            wagon, cargo, tool = [find(scene, uid) for uid in (b.rw_car, b.rw_cargo, b.rw_tool)]
            if None in (wagon, cargo, tool) or len({wagon, cargo, tool}) != 3 or not T.of_object(scene, wagon):
                warnings.append("Pick three different objects for the wagon, the load and the hook, fork or spreader")
                continue
            body = T._nodes(scene, [wagon])[wagon.name]["body"]
            if body in cargo.children_recursive or tool in cargo.children_recursive or body == cargo:
                warnings.append("The load cannot carry its own tool or wagon")
                continue
            load = b.rw_job == "LOAD"
            frame = animation.frame_of(anim, b.start + b.duration * b.rw_share)
            chain = chains.setdefault(cargo, [])
            if chain and chain[-1][1] != (tool if load else body):
                warnings.append(f"'{cargo.name}' must be taken from its current support first")
                continue
            if not chain:
                scene.frame_set(1)
                seat = body.matrix_world.inverted_safe() @ cargo.matrix_world
            _spring(body, frame, load)
            scene.frame_set(frame)
            contact = cargo.matrix_world.copy() if chain else body.matrix_world @ seat
            for owner in ([body if load else tool] if chain else ([tool, body] if load else [body, tool])):
                link = _support(scene, cargo, owner, owner.matrix_world.inverted_safe() @ contact)
                chain.append((frame if chain else None, owner, link))
        for cargo, chain in chains.items():
            animation._channelbag(cargo, "OBJECT")
            for i, (start, _, link) in enumerate(chain):
                points = [(1, 1)] if start is None else [(start - 1, 0), (start, 1)]
                if i + 1 < len(chain):
                    points.append((chain[i+1][0], 0))
                for f, v in points:
                    link.influence = v
                    link.keyframe_insert("influence", frame=f)
                for fc in lamps._curves(cargo):
                    if fc.data_path == link.path_from_id("influence"):
                        for pt in fc.keyframe_points:
                            pt.interpolation = "CONSTANT"
    finally:
        scene.frame_set(keep)


def _arms(piece, height, side=1):
    """Foot, elbow and head pin (x, z), plus both coupling rod pins on the single-arm collector."""
    from ..core.vehicles.trains import roof_city as city, roof_loco as loco
    v = piece.v
    if v.arms != "four":
        values = {**v._got, "up": "yes" if height else "no", "reach_up": height}
        return loco.joints(modular.Values(piece.module, values))
    # Same scissor linkage as roof_city. Solve the triangle about one fixed shaft.
    foot = np.array([city.MID + side*city.FOOT, .275])
    tip = np.array([city.MID + side*city.APEX, max(.405, height - .077)])
    u = tip - foot
    d = np.linalg.norm(u)
    unit = u / d
    along = np.clip((city.LOW**2 + d*d - city.UP**2)/(2*d), -city.LOW, city.LOW)
    knee = foot + unit*along + side*np.array([unit[1], -unit[0]])*math.sqrt(max(0., city.LOW**2-along**2))
    return foot, knee, tip


def _raised(part, h):
    from ..core.vehicles.trains import roof_city
    p = part.piece
    rest = p.v.reach_up if p.v.up == "yes" else 0
    verts = part.base.copy()
    for side in (-1, 1) if p.v.arms == "four" else (1,):
        a, b, c, *rod = _arms(p, rest, side)
        f, g, j, *raised = _arms(p, h, side)
        for name, sl, (x, y, z) in part.rows:
            points = verts[sl, ::2]
            if name.startswith(("CONTACT ", "PANTO HORN", "HEAD ")) and name != "HEAD GUIDE ROD":
                if side == 1:
                    points += j - c
                continue
            if p.v.arms == "four" and (x-roof_city.MID)*side < 0:
                continue
            if name == "LOWER ARM":
                points[:] = _align(points, a, b, f, g)
            elif name in {"UPPER ARM", "ARM CLAMP", "CROSS ROD", "ARM GUSSET", "KNEE CRANK"}:
                points[:] = _align(points, b, c, g, j)
            elif name == "HEAD GUIDE ROD":
                offset = np.array([0., .060])
                points[:] = _align(points - offset, b, c, g, j) + offset
            elif name == "GUIDE LEVER":
                points += g-b if abs(x-b[0]) < abs(x-c[0]) else j-c
            elif name in {"PANTO KNEE", "KNEE LUG", "KNEE ROD"}:
                points += g-b
            elif name == "COUPLING ROD":
                points[:] = _align(points, *rod, *raised)
            elif name == "ROD PIN" and rod:
                pin = np.argmin(np.linalg.norm(np.asarray(rod) - [x, z], axis=1))
                points += raised[pin] - rod[pin]
    return verts


def _wire(ride, frames, i, piece, overhead):
    """Sample below the head, not at the locomotive's nose. Account for the body leaning on its springs."""
    p, axes = frames.body(i)
    car = ride.train.row.cars[i]
    head = _arms(piece, 1.5)[2][0]
    x = piece.at[0] + piece.turn[0]*head
    base = p + axes @ np.array((x, piece.at[1], piece.at[2]))
    heights = np.full(len(p), np.nan)
    for q, ix in ride._parts(frames.t):
        along = frames.s[ix] - car.behind(x)
        q.line.reach(float(along.min()), float(along.max()))
        legs = np.clip(np.searchsorted(q.line.starts, along)-1, 0, len(q.line.legs)-1)
        for leg in np.unique(legs):
            track, a, b, d = q.line.legs[leg]
            m = a + d*(along[legs == leg] - q.line.starts[leg])
            ii = ix[legs == leg]
            offset, height = overhead.at(track, m)
            where = overhead.w.tracks[track].at(m)
            wire = where.mid + where.up*height[:,None] + where.left*offset[:,None]
            local = np.einsum("nji,nj->ni", axes[ii], wire-base[ii])
            ok = abs(local[:,1]) < float(piece.v.head_wide)/2
            heights[ii[ok]] = local[ok,2]
    return heights


def _contact(part, at, heights):
    """Two neighbouring linkage poses give the exact height between them. The keys play without drivers."""
    from . import lamps
    from ..core.rail_keys import curve
    top = 2.155 if part.piece.v.arms == "four" else 3.
    grid = np.r_[0., np.linspace(.73, top, 24)]
    actual = grid.copy()
    actual[0] = _arms(part.piece, 0.)[2][1]+.077
    u = np.interp(heights, actual, np.arange(len(grid)))
    for i, h in enumerate(grid):
        name = f"Contact {i}"
        weights = np.maximum(0., 1-abs(u-i))
        if not weights.any() and name not in part.ob.data.shape_keys.key_blocks:
            continue
        take = curve(weights, .0005)
        part.animate(name, _raised(part, h), zip(at[take], weights[take]))
    for fc in lamps._curves(part.ob.data.shape_keys):
        for point in fc.keyframe_points:
            point.interpolation = "LINEAR"


def pantographs(k, ride, tops, f0, fps, job="", end=None):
    from . import rail_beside
    if not ride.train.row:
        return
    overhead = rail_beside.overhead(k.scene)
    states = k.__dict__.setdefault("yard_contact", {})
    if not job and not overhead and not states:
        return
    matched, frames = False, None
    for i, (root, car) in enumerate(zip(tops, ride.train.row.cars)):
        bows = [p for p in car.lay.pieces() if p.module.id == "pantograph"]
        for n, p in enumerate(bows):
            matched = True
            name = root.name, p.at
            before = states.get(name, p.v.reach_up if p.v.up == "yes" else 0.)
            # Raise one collector per car. Fold any other collector on the same roof.
            lifting = job == "UP" and n == len(bows)-1
            if not before and not lifting:
                continue
            if not job and not overhead:
                continue
            part = _part(k, root, p)
            if frames is None:
                seconds = 0 if job else ride.seconds
                times = np.linspace(0, seconds, max(1, round(seconds*fps)+1))
                frames = ride.on(times)
            want = np.full(len(frames.t), p.v.reach_up)
            top = 2.155 if p.v.arms == "four" else 3.
            if overhead and (lifting or not job):
                heights = _wire(ride, frames, i, p, overhead)
                good = np.isfinite(heights)
                if (~good).any():
                    k.warnings.append(f"'{root.name}' has no wire over its pantograph for part of the way")
                if good.any():
                    want[:] = np.interp(frames.t, frames.t[good], heights[good])
            if (want < .73).any() or (want > top).any():
                k.warnings.append(f"'{root.name}' cannot reach the wire. Contact must be 0.73 to {top:g} m above its roof")
            want = np.clip(want, .73, top)
            if job:
                target = want[0] if lifting else 0.
                at = np.linspace(f0, end, min(49, max(2, end-f0+1)))
                folded = _arms(p, 0.)[2][1]+.077
                u = .5-.5*np.cos(np.linspace(0., math.pi, len(at)))
                heights = (before or folded)*(1-u) + (target or folded)*u
                heights[0], heights[-1] = before, target
            else:
                at, heights = np.arange(len(want))+f0, want
            _contact(part, at, heights)
            states[name] = heights[-1]
    if job and not matched:
        k.warnings.append("Pick an electric train with a pantograph")


def _pour_mesh(w, tipping):
    """The ordinary 0898a field and streams. Keep the rendering here separate from the volumes (1037l)."""
    verts, faces = [], []
    if tipping:
        for tub in w.containers:
            surface = tub.surface()
            if surface:
                points, quads, _ = surface
                faces.extend((np.array(quads) + len(verts)).tolist())
                verts.extend(points @ tub.place[:3,:3].T + tub.place[:3,3])
    for heap in w.heaps.values():
        f = heap.f
        size = .5*f.cell
        nx, ny = math.ceil(10/f.cell), math.ceil(8/f.cell)
        z = f.read(-nx, -ny, 2*nx, 2*ny)[0]
        k = np.arange(z.size).reshape(z.shape)
        q = np.stack((k[:-1,:-1], k[:-1,1:], k[1:,1:], k[1:,:-1]), -1).reshape(-1, 4)
        q = q[(z.ravel()[q] > .002).any(1)]
        used, order = np.unique(q.ravel(), return_inverse=True)
        y, x = np.unravel_index(used, z.shape)
        faces.extend((order.reshape(-1,4) + len(verts)).tolist())
        verts.extend(np.column_stack(((x-nx)*f.cell+size, (y-ny)*f.cell+size, z[y,x]+f.z0)))
    for stream in w.streams():
        if len(stream.at) < 2:
            continue
        along = np.gradient(stream.at, axis=0)
        up = np.cross(along, stream.across)
        up /= np.maximum(1e-8, np.linalg.norm(up, axis=1))[:, None]
        first = len(verts)
        for p, side, normal, width, thick in zip(stream.at, stream.across, up, stream.wide, stream.thick):
            i = len(verts)
            for x, y in ((-1,-1), (1,-1), (1,1), (-1,1)):
                verts.append(p + x*width*.5*side + y*thick*.5*normal)
            if i != first:
                faces.extend((i+j-4, i+(j+1)%4-4, i+(j+1)%4, i+j) for j in range(4))
    return verts, faces


def _stroke(part, tipping, u):
    v = part.piece.v
    verts = part.base.copy()
    w = v.wide/2 - .04
    pivot = np.array([-.8*w, v.floor])
    def turn(points, angle, axis):
        c, s = math.cos(angle), math.sin(angle)
        return (points - axis) @ np.array([[c, s], [-s, c]]) + axis
    for name, sl, (x, y, z) in part.rows:
        p = verts[sl, 1:]
        if not tipping and name in {"FLAP", "FLAP LIP", "FLAP END", "FLAP FOOT", "FLAP STAY"}:
            hinge = np.array([(w-.11)*np.sign(y), v.floor+1.05*(v.high-v.floor)/2.75-.055])
            p[:] = turn(p, np.sign(y)*1.1*u, hinge)
        if tipping and name.startswith("TIP TUB"):
            if name == "TIP TUB":
                # The discharge wall swings clear about the floor edge before the bed comes up.
                gate = p[:,0] < -w*.86
                p[gate] = turn(p[gate], min(1., u*3)*1.17, pivot)
            p[:] = turn(p, math.pi/4*u, pivot)
        if tipping and name == "TIP CYLINDER":
            foot, top = np.array([y, v.floor-.55]), np.array([y, v.floor])
            p[:] = _align(p, foot, top, foot, turn(top, math.pi/4*u, pivot))
    return verts


def _pour(k, part, matrix, start, end):
    from ..core.rail_work import discharge
    from . import animation, lamps
    from mathutils import Matrix
    piece = part.piece
    tipping = piece.module.id == "tipping"
    samples = [(u, left, _pour_mesh(w, tipping)) for u, left, w in discharge(piece.v, tipping)]
    # Separate draw records have changing topology. Key their visibility, never use a frame-change handler.
    material = bpy.data.materials.new("Yard material")
    material[MADE] = True
    colour = {"coal": (.05, .047, .045), "grain": (.58, .34, .095)}.get(getattr(piece.v, "goods", ""), (.24, .20, .17))
    material.diffuse_color = (*colour, 1.)
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*colour, 1.)
    shader.inputs["Roughness"].default_value = .95
    empty = part.base.copy()
    for name, sl, _ in part.rows:
        if name.startswith("HEAP"):
            empty[sl] = (0, 0, piece.v.floor)
    span = max(1, end-start)
    frames = np.linspace(start, end, len(samples))
    keys = [(f, 1-left) for f, (_, left, _) in zip(frames, samples)]
    if tipping:  # World supplies the moving free surface inside the bed from here on.
        part.animate("Discharged", empty, [(start-1, 0), (start, 1), (end, 1)])
    else:
        part.animate("Discharged", empty, [*keys, (end, 1.)])
    states = np.array([u for u, _, _ in samples])
    # Lift, discharge, then reset the empty wagon.
    for i in range(1, 13):
        values = np.maximum(0., 1-abs(states*12-i))
        part.animate(f"Stroke {i}", _stroke(part, tipping, i/12),
                     [*zip(start+(frames-start)*.78, values), (start+.78*span, values[-1]),
                      (end-.22*span*(i+1)/12, 0) if i < 12 else (end-.22*span, 1),
                      (end-.22*span*i/12, 1), (end-.22*span*(i-1)/12, 0), (end, 0)])
    shown = {}
    for f, (_, _, shape) in zip(frames, samples):
        shown[round(start + (f-start)*.78)] = shape
    times = list(shown)
    for i, (f, (verts, faces)) in enumerate(shown.items()):
        if not faces:
            continue
        me = bpy.data.meshes.new("Discharge")
        me.from_pydata(verts, [], faces)
        me.materials.append(material)
        me.shade_smooth()
        ob = bpy.data.objects.new("Falling load", me)
        k.scene.collection.objects.link(ob)
        ob[MADE] = True
        ob.hide_select = True
        ob.matrix_world = Matrix(matrix)
        animation._channelbag(ob, "OBJECT")
        for frame, hidden in [(f-1, True), (f, False)] + ([(times[i+1], True)] if i+1 < len(times) else []):
            ob.hide_render = ob.hide_viewport = hidden
            for prop in ("hide_render", "hide_viewport"):
                ob.keyframe_insert(data_path=prop, frame=frame)
        for fc in lamps._curves(ob):
            for point in fc.keyframe_points:
                point.interpolation = "CONSTANT"


def loose(scene, root):
    """Make an ordinary editable load on the seat, from the vehicle library's pins or cradle."""
    from mathutils import Matrix
    from ..core.vehicles import consist, kit
    from ..core.vehicles.trains import _wagon
    item = T.of_object(scene, root)
    car = T.train_of(scene, item).row.cars[T.cars(scene, item).index(root)]
    lay = car.lay
    if car.sp["design"] == "rail_container_60" and not lay.stands:
        row = consist.Row(consist.new({**car.sp, "loads": ["c20"]}))
        box = next(p for p in row.cars[0].lay.pieces() if p.module.id == "c20")
        model = modular.model_of(box, "near", True, train_frame.BUDGET)
        name, seat = "20 ft container", Matrix(box.matrix)
    elif lay.body.id == "coils" and lay.body_v.hoods != "closed" and lay.body_v.coils == "no":
        # The central cradle uses the same two 340 mm high wedges as body_coils.inside.
        r, angle = .80, math.atan2(.34, .60)
        z = lay.body_v.floor + r/math.cos(angle) - .20*math.tan(angle) + .03
        seat = Matrix.Translation((lay.body_x, 0, z))
        name = "Steel coil"
        model = kit.Model(_wagon.coil(lay.body_v.at("near", True), r, 1.4))
    else:
        raise ValueError("Choose a loose load, or use an empty Container wagon or open Coil wagon")
    data, names = bake._arrays(model.parts, model, {})
    cargo = bpy.data.objects.new(name, V._mesh(name, data, names, []))
    scene.collection.objects.link(cargo)
    body = T._nodes(scene, [root])[root.name]["body"]
    bpy.context.view_layer.update()
    cargo.matrix_world = body.matrix_world @ seat
    return cargo
