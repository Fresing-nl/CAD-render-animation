"""Three small yards with modular transporters (task 0889c), made in code – shared by the test tour, the PC check, the guide's pictures and the tests:
``yard`` (under a steel section on stands, lifted, round a corner, set down), ``quay`` (over a ramp onto a barge that gives a little), ``long``
(two transporters under one long tank round a corner). Every one uses the buttons' own functions (``transporter_ways.py``)."""

from __future__ import annotations

import math

import bpy
import numpy as np

from . import transporter as T, transporter_ways as W

BLUE, RED, GREY, YELLOW = (.02, .09, .30), (.30, .055, .035), (.36, .37, .37), (.75, .50, .03)


def _look(name: str, colour, rough: float = .5, metal: float = 0.0):
    m = bpy.data.materials.get("Transporter yard " + name)
    if m is None:
        m = bpy.data.materials.new("Transporter yard " + name)
        b = next(q for q in m.node_tree.nodes if q.bl_idname == "ShaderNodeBsdfPrincipled")
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = (*colour, 1), rough, metal
        m.diffuse_color = (*colour, 1)
    return m


def mesh_object(scene, name, solids, look, parent=None):
    """One object of boxes ((x0, y0, z0), (x1, y1, z1)) and lying drums (("x", x0, x1, y, z, radius))."""
    V, F = [], []
    for s in solids:
        k = len(V)
        if s[0] == "x":
            _x, x0, x1, y, z, r = s
            n = 48
            a = 2 * math.pi * np.arange(n) / n
            for x in (x0, x1):
                V += [(x, y + r * math.cos(q), z + r * math.sin(q)) for q in a]
            F += [(k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for i in range(n)] + [tuple(range(k, k + n))[::-1], tuple(range(k + n, k + 2 * n))]
        else:
            lo, hi = s
            V += [(a, b, c) for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for c in (lo[2], hi[2])]
            F += [tuple(k + i for i in f) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    me = bpy.data.meshes.new(name)
    me.from_pydata(V, [], F)
    me.materials.append(look)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    ob.parent = parent
    return ob


def _thing(scene, name, parts, at=(0.0, 0.0, 0.0)):
    """One thing of several meshes, its own place at ``at``."""
    top = bpy.data.objects.new(name, None)
    top.empty_display_size, top.location = .5, at
    scene.collection.objects.link(top)
    for n, solids, look in parts:
        mesh_object(scene, f"{name} {n}", solids, look, top).location = [-v for v in at]
    return top


def section(scene, x: float, y: float, keel: float, name: str = "Steel section"):
    """A box-shaped steel section 13 m long, 9 m wide on four cross beams; its underside ``keel`` above the ground."""
    beams = [((x + a - .2, y - 5.2, keel), (x + a + .2, y + 5.2, keel + .6)) for a in (-4.8, -1.6, 1.6, 4.8)]
    z = keel + .6
    shell = [((x - 6.5, y - 4.5, z), (x + 6.5, y + 4.5, z + .25)), *(((x + a - .08, y - 4.5, z + .25), (x + a + .08, y + 4.5, z + 3.4)) for a in (-6.42, -2.2, 2.2, 6.42)),
             *(((x - 6.5, y + s * 4.42 - .08, z + .25), (x + 6.5, y + s * 4.42 + .08, z + 3.4)) for s in (1, -1))]
    return _thing(scene, name, [("beams", beams, _look("blue", BLUE)), ("shell", shell, _look("red", RED))], (x, y, keel))


def stands(scene, spots, high: float, heading: float = 0.0, name: str = "Stand"):
    """Steel stands at (x, y), ``high`` m."""
    q = abs(math.sin(heading)) > .7
    return [mesh_object(scene, f"{name} {i + 1}", [((x - (.6 if q else .3), y - (.3 if q else .6), 0), (x + (.6 if q else .3), y + (.3 if q else .6), high))], _look("yellow", YELLOW)) for i, (x, y) in enumerate(spots)]


def _spots(x, y, h=0.0, side=4.7):
    c, s = math.cos(h), math.sin(h)
    return [(x + a * c - b * s, y + a * s + b * c) for a in (-4.8, 4.8) for b in (-side, side)]


def _film(scene, name: str):
    """An animation of its own for the steps that come."""
    a = scene.fresing.animations.add()
    a.name = name
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    return name


def yard(scene, y: float = 0.0):
    """Under the section, lifted 15 cm off its stands, round a corner, set down on the stands there, out again."""
    name = _film(scene, "Section round a corner")
    it = T.add(scene, at=(-14.0, y, 0.0), lines=8, trains="two", beside="apart", gap=1.5, height=1.4)
    load = section(scene, 12.0, y, 1.42)
    stands(scene, _spots(12.0, y), 1.42)
    W.add_loads(scene, it, [load])
    bpy.context.view_layer.update()
    W.under(scene, it, 4.0)
    W.corner(scene, it, 90.0, 14.0, 2.0, 12.0)
    ex, ey, _z, h, _high = W.last(scene, it)
    stands(scene, _spots(ex, ey, h), 1.42, h, "Far stand")
    bpy.context.view_layer.update()
    W.down(scene, it)
    return scene.fresing.animations[name], it, load


def quay(scene, gives: float = .12, y: float = 0.0):
    """With a load over a ramp onto a barge that goes down a little as the lines come on; the load stays level."""
    name = _film(scene, "Onto the barge")
    mesh_object(scene, "Quay", [((-40, y - 14, -3), (12, y + 14, 0))], _look("concrete", GREY, .9))
    barge = _thing(scene, "Barge", [("deck", [((12.6, y - 8, -2.2), (52.6, y + 8, .10))], _look("red", RED)),
                                    ("rails", [((13.5, y + s * 7.8 - .1, .1), (52.0, y + s * 7.8 + .1, .5)) for s in (1, -1)], _look("yellow", YELLOW))], (32.6, y, 0.0))
    ramp = bpy.data.objects.new("Ramp", bpy.data.meshes.new("Ramp"))
    ramp.data.from_pydata([(x, y + q, z) for x, z in ((9.0, .02), (15.2, .14)) for q in (-5.5, 5.5)] + [(x, y + q, z) for x, z in ((9.0, 0.0), (15.2, .10)) for q in (-5.5, 5.5)], [],
                          [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)])
    ramp.data.materials.append(_look("steel", (.25, .25, .25), .4, 1.0))
    scene.collection.objects.link(ramp)
    it = T.add(scene, at=(-8.0, y, 0.0), lines=10, trains="two", beside="apart", gap=1.5, height=1.5)
    load = section(scene, -8.0 + T.machine(it.top)[1].middle[0], y, 1.5)
    W.add_loads(scene, it, [load])
    it.ship, it.ramp, it.ship_gives = barge, ramp, gives
    bpy.context.view_layer.update()
    W.bed(scene, it, 1.5, "TAKE", seconds=1.0)
    W.aboard(scene, it)
    return scene.fresing.animations[name], it, load


def long(scene, y: float = 0.0):
    """Two transporters carry a tank of 36 m round a corner, the second one on the first one's way, then a bit back: there the second one leads."""
    name = _film(scene, "Long tank round a corner")
    first = T.add(scene, at=(12.0, y, 0.0), name="Front transporter", lines=6, trains="two", beside="coupled", height=1.4)
    second = T.add(scene, at=(-12.0, y, 0.0), name="Rear transporter", lines=6, trains="two", beside="coupled", height=1.4)
    second.with_ = first.name
    x = T.machine(first.top)[1].middle[0]
    cradles = [((x + a - .5, y - 2.4, 1.55), (x + a + .5, y + 2.4, 2.6)) for a in (-12.0, 12.0)]
    tank = _thing(scene, "Long tank", [("shell", [("x", x - 18.0, x + 18.0, y, 4.4, 2.2)], _look("red", RED)), ("cradles", cradles, _look("blue", BLUE))], (x, y, 1.55))
    stands(scene, [(x + a, y) for a in (-5.0, 5.0)], 2.2, 0.0, "Trestle")
    W.add_loads(scene, first, [tank])
    first.load_t = 300.0
    bpy.context.view_layer.update()
    W.bed(scene, first, 1.7, "TAKE")
    W.corner(scene, first, 90.0, 26.0, 22.0, 26.0)
    ex, ey, z, h, _high = W.last(scene, first)
    end = np.array([ex, ey])
    W.go(scene, first, [W.line(end, end - 14.0 * np.array([math.cos(h), math.sin(h)]), reverse=True)], z)
    return scene.fresing.animations[name], first, tank


def measure(scene, item, load) -> dict:
    """What a built film shows, read from the scene: the load's largest lean and how far it went, the largest slide and hang."""
    keep, out, start = scene.frame_current, {"lean": 0.0, "up": 0.0, "went": 0.0}, None
    for f in np.linspace(1, scene.frame_end, 24).round().astype(int).tolist():
        scene.frame_set(f)
        M = load.matrix_world
        start = M.copy() if start is None else start
        out["lean"] = max(out["lean"], math.degrees(math.acos(min(1.0, max(-1.0, M.to_3x3().col[2].normalized().z)))))
        out["up"] = max(out["up"], M.translation.z - start.translation.z)
        out["went"] = max(out["went"], (M.translation.xy - start.translation.xy).length)
    scene.frame_set(keep)
    return {**out, **T.STATS.get(item.name, {})}
