"""Scenes with big ships that do something (task 0890f): the same ones for the test tour, the PC check, the tests and the guide's pictures. Everything in
them is invented."""

from __future__ import annotations

import math

import bpy
import numpy as np

from . import boats as BB, build, ship_moves as S, ship_ways as W, transporter as T

STEEL, DARK = (.46, .10, .035, 1.0), (.33, .34, .34, 1.0)


def _box(scene, name, size, at, colour, parent=None):
    me = bpy.data.meshes.new(name)
    x, y, z = (q / 2 for q in size)
    V = [(a, b, c) for a in (-x, x) for b in (-y, y) for c in (-z, z)]
    me.from_pydata(V, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ob = bpy.data.objects.new(name, me)
    ob.location = at
    ob.parent = parent
    m = bpy.data.materials.get(f"FR example {name.split('.')[0]}") or bpy.data.materials.new(f"FR example {name.split('.')[0]}")
    m.diffuse_color = colour
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = colour, .5
    me.materials.append(m)
    scene.collection.objects.link(ob)
    return ob


def pontoon(scene, at=(0.0, 0.0, 0.0), long: float = 60.0, wide: float = 24.0, high: float = 6.0):
    """An invented floating thing: a steel pontoon with a frame and a cabin on it, its keel at ``at``."""
    top = bpy.data.objects.new("Pontoon", None)
    top.location, top.empty_display_size = at, 3.0
    scene.collection.objects.link(top)
    _box(scene, "Pontoon hull", (long, wide, high), (0, 0, high / 2), STEEL, top)
    for s in (-1, 1):
        for x in np.linspace(-.38 * long, .38 * long, 4):
            _box(scene, "Pontoon post", (1.2, 1.2, 9.0), (x, s * .36 * wide, high + 4.5), DARK, top)
        _box(scene, "Pontoon beam", (.8 * long, 1.4, 1.4), (0, s * .36 * wide, high + 9.7), DARK, top)
    _box(scene, "Pontoon cabin", (8, 6, 3), (-.30 * long, 0, high + 1.5), (.80, .80, .78, 1), top)
    for ob in top.children:                                             # parts, as those of a model of the user's own: the clash check looks at them
        ob[build.PROP_KIND], ob[build.PROP_NAME] = "part", ob.name
    bpy.context.view_layer.update()
    return top


def film(scene, name: str):
    """A new, empty animation: what is added next goes in there."""
    from . import animation
    a = scene.fresing.animations.add()
    a.name = animation.unique_name(scene, name)
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    return a


def float_on(context, design: str = "heavy_transport", at=(0.0, 0.0, 0.0), aboard: bool = True, tugs: int = 4, sea: bool = False):
    """A heavy transport ship and a pontoon, the float-on ready to build. -> (her item, the load)"""
    scene = context.scene
    if sea:
        open_sea(scene)
    it = W.put(context, design, at=at)
    root = it.top
    lim = S.limits(root)
    x0, x1, y0, y1 = lim.free
    mid = ((x0 + x1) / 2, (y0 + y1) / 2)
    where = root.matrix_world @ _v((*mid, lim.deck)) if aboard else root.matrix_world @ _v((mid[0], -S.layout(root).beam / 2 - 45, -2.0))
    load = pontoon(scene, tuple(where), long=min(60.0, .6 * (x1 - x0)), wide=min(24.0, .6 * (y1 - y0)))
    it.load, it.tugs = load, tugs
    W.float_on(scene, it)
    return it, load


def _v(p):
    from mathutils import Vector
    return Vector(p)


def open_sea(scene, bft: float = 3.0) -> None:
    """The app's own sea, calm enough for this work."""
    from . import float_example
    float_example.sea(scene, bft, level=0.0, still=True)


def quay(scene, top_z: float, x: float, y0: float, y1: float, long: float = 80.0):
    """A quay behind a ship's stern: its edge at ``x``, its top at ``top_z``."""
    return _box(scene, "Quay", (long, y1 - y0, 6.0), (x - long / 2, (y0 + y1) / 2, top_z - 3.0), (.42, .41, .39, 1))


def built(context):
    """Build & play's keys. -> what Build had to say"""
    from . import animation
    a = animation.active(context.scene)
    got = animation.bake(context.scene, a)
    return got


def vans(context, item, many: int = 3) -> list:
    """A quay under her ramp's end and a row of vans waiting on it, selected."""
    from ..core.vehicles import spec as SP
    from . import vehicles as V
    scene, root = context.scene, item.top
    w = W.ramp_of(root)
    S.pose(root, w, 1.0)
    foot, hinge, axis = W._ramp_line(root, w)
    S.pose(root, w, 0.0)
    out = -axis
    top = float(foot[2]) + .02
    long, wide = 90.0, 60.0
    c = foot[:2] + out * (long / 2 - 6.0)
    q = _box(scene, "Quay", (long, wide, 5.0), (float(c[0]), float(c[1]), top - 2.5), (.42, .41, .39, 1))
    q.rotation_euler.z = math.atan2(out[1], out[0])
    got = []
    for i in range(many):                                               # (one shape in three colours: a van's shape takes half a minute the first time)
        p = foot[:2] + out * (14.0 + 7.5 * i)
        got.append(V.add(scene, {**SP.new("van", design="van_medium"), "paint": SP.random_spec(i + 3, {"group": "van"})["paint"]}, at=(float(p[0]), float(p[1]), top), heading=math.atan2(axis[1], axis[0])))
    for o in context.selected_objects:
        o.select_set(False)
    context.view_layer.update()
    for o in got:
        o.select_set(True)
    return got
