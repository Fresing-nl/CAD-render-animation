"""Moving modules for 0905f. Keep the vehicle library immutable, including on other cars of this row.

A vehicle body is a collection of instances on points. Only the points which move get private
geometry. The ordinary assembly still supplies paint, dirt, lettering, lamps and mounting positions.
"""
from __future__ import annotations

import math
from dataclasses import replace

import bpy
import numpy as np

from ..core.vehicles import bake, modular, train_frame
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
        if "rw_spring" in body:
            body.delta_location.z = body["rw_spring"]
            del body["rw_spring"]
        for c in list(body.constraints):
            if c.name.startswith("FR yard · "):
                body.constraints.remove(c)
    if trash:
        bpy.data.batch_remove(list(trash))


class Part:
    def __init__(self, body, piece):
        self.piece = piece
        self.model = model = modular.model_of(piece, "near", True, train_frame.BUDGET)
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
        cache[name] = Part(body, piece)
    return cache[name]


def _doors(part, lay, side, a, b):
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
        elif name.startswith(("CAR DOOR", "DOOR ")) and name not in {"DOOR SEAL", "DOOR RAIL"}:
            x0, width, _ = min(lay.doors(), key=lambda d: abs(d[0] - x - lay.body_x))
            single = width < 1.1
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


def _screw(part, bow, reach, a, b):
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
            elastic[sl, 0] -= .035
        if name in ("BRAKE HOSE", "HOSE CLAMP", "HOSE COUPLING") and y * (1 if bow else -1) > 0:
            pts = hose[sl]
            fraction = np.clip((abs(pts[:, 1]) - .315) / .185, 0, 1)
            if name != "BRAKE HOSE":
                fraction[:] = float(abs(y) > .4)
            # Stretch the bottom of the U out from the tap. Both metal ends sit at the centre plane.
            pts[:, 0] += fraction * (v.reach - .112)
            pts[:, 1] -= fraction * np.sign(y) * .185
    part.animate("Plungers", elastic, [(a, 0), (a + d*.10, 1), (a + d*.27, 0)])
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
                _screw(_part(k, find(k.scene, root), p), bow, other, a, c)
    if b.rw_job in ("OPEN", "CLOSE"):
        worked = False
        for uid, car in zip(g.ids, g.train.row.cars):
            lay = car.lay
            if not lay.doors() and not car.sp["design"].startswith("rail_sliding"):
                continue
            side = (1 if b.rw_side == "LEFT" else -1) * (-1 if car.turned else 1)
            p = lay.pieces()[0]
            a, c = (start, end) if b.rw_job == "OPEN" else (end, start)
            _doors(_part(k, find(k.scene, uid), p), lay, side, a, c)
            worked = True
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
