"""Pictures of the yard's things (task 1015d): the families at eye height, scenes put together by hand, grey, and from 3 m.

    ~/venv/bin/python tools/yard_pictures.py <out folder> family:quay:0 [close:bollard …] [scene:quay …] [--samples 48] [--width 1280] [--grey]

Cycles on the processor; one picture after another."""

from __future__ import annotations

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fresing_render.blender import yard_things as T  # noqa: E402
from fresing_render.core import yard_things as Y  # noqa: E402


def fresh(w: int, h: int, samples: int, sun=(38, 218), sky: float = .35):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = .03
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 6
    s.cycles.transparent_max_bounces = 24
    s.render.resolution_x, s.render.resolution_y = w, h
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = .0
    wd = bpy.data.worlds.new("Sky")
    s.world = wd
    wd.use_nodes = True
    N, L = wd.node_tree.nodes, wd.node_tree.links
    bg = N["Background"]
    tex = N.new("ShaderNodeTexSky")
    tex.sun_disc = False
    tex.sun_elevation, tex.sun_rotation = math.radians(sun[0]), math.radians(sun[1])
    L.new(tex.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = sky * .24
    lamp = bpy.data.lights.new("Sun", "SUN")
    lamp.energy, lamp.angle, lamp.color = 4.6, math.radians(.8), (1.0, .93, .82)
    ob = bpy.data.objects.new("Sun", lamp)
    ob.rotation_euler = (math.radians(90 - sun[0]), 0, math.radians(180 - sun[1]))
    s.collection.objects.link(ob)
    return s


def camera(s, at, to, lens: float = 35.0) -> None:
    cam = bpy.data.cameras.new("Camera")
    cam.lens = lens
    cam.clip_end = 3000
    ob = bpy.data.objects.new("Camera", cam)
    ob.location = at
    ob.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    s.collection.objects.link(ob)
    s.camera = ob


def ground(s, look: str = "asphalt", size: float = 200, z: float = 0.0, at=(0, 0), name="Ground"):
    from fresing_render.blender import surroundings as sur
    from fresing_render.blender import yard_looks as K
    x, y = (size, size) if not hasattr(size, "__len__") else size
    me = bpy.data.meshes.new(name)
    a, b = at
    me.from_pydata([(a - x / 2, b - y / 2, z), (a + x / 2, b - y / 2, z), (a + x / 2, b + y / 2, z), (a - x / 2, b + y / 2, z)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UVMap")
    mat = bpy.data.materials.new("Ground " + look)
    mat.use_nodes = True
    k = K._Look(mat, {"asphalt": "#4c4c4b", "concrete": "#8f8c84", "gravel": "#8a8378", "water": "#0c1c22"}[look], .9)
    big, mid, fine = k.noise(.12, 5), k.noise(1.1, 5), k.noise(60, 3)
    f = k.m("ADD", k.m("ADD", k.m("MULTIPLY", big, .5), k.m("MULTIPLY", mid, .3)), k.m("MULTIPLY", fine, .2))
    c = k.shade(k.colour, k.num(k.ramp(f, .35, .65), .72, 1.2))
    if look == "water":
        k.done(k.colour, .06, 0.0, k.bump(k.m("ADD", k.noise(.9, 6), k.m("MULTIPLY", k.noise(4, 4), .25)), .5, .25))
    else:
        if look == "concrete":                                       # slabs of 5 x 5 m with a joint
            j = k.m("MAXIMUM", K._lines(k, k.x, 5.0, .018), K._lines(k, k.y, 5.0, .018))
            v = k.t.node("ShaderNodeTexWhiteNoise")
            cell = k.t.node("ShaderNodeVectorMath", _operation="FLOOR")
            k.t.link(k.vec("ADD", k.vec("MULTIPLY", k.obj, (.2, .2, 0)), (.5, .5, 0)), cell.inputs[0])
            k.t.link(cell.outputs[0], v.inputs["Vector"])
            c = k.shade(c, k.num(v.outputs[0], .88, 1.08))
            c = k.mix(j, c, (.02, .02, .018))
            spots = k.ramp(k.noise(.45, 9), .52, .70)
            c = k.mix(k.m("MULTIPLY", spots, .6), c, (.055, .052, .046))
        k.done(c, k.num(k.ramp(big, .3, .7), .75, .95), 0.0, k.bump(k.m("ADD", fine, k.m("MULTIPLY", mid, .3)), .3, .004))
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    s.collection.objects.link(ob)
    del sur
    return ob


def grey(s) -> None:
    m = bpy.data.materials.new("Grey")
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs[0].default_value = (.42, .42, .42, 1)
    p.inputs["Roughness"].default_value = .7
    s.view_layers[0].material_override = m


def groups(name: str, wear: float) -> list:
    """The things of a family, five or six to a picture: like sizes together."""
    import importlib
    asks = []
    for i, t in enumerate(importlib.import_module(f"fresing_render.core.yard_things.{name}").THINGS):
        if t.id == "lamp_mast":                                      # (12 m high: it is in the quay's picture)
            continue
        asks.append(Y.ask(t.id, wear=wear, number=i))
        for k, vs in list(t.choices.items())[:1]:
            if max(t.size) < 4.3 and k in ("kind", "form", "what", "laid", "grown", "way"):
                asks += [Y.ask(t.id, wear=wear, number=i + 3 + n, **{k: v}) for n, v in enumerate(vs[1:3 if t.id != "bollard" else 5])]
    asks.sort(key=lambda a: max(np.subtract(*reversed(Y.info(a).box))))
    if name == "traces":
        asks = [Y.ask(a["thing"], size=[min(x, m) for x, m in zip(a["size"], (1.5, 1.0, .2))], wear=wear, number=a["number"], **{k: a[k] for k in ("way", "grown") if k in a}) for a in asks]
    large = [a for a in asks if max(np.subtract(*reversed(Y.info(a).box))) > 7]
    small = [a for a in asks if a not in large]
    out = []
    for some, most in ((small, 8), (large, 4)):
        n = math.ceil(len(some) / most)
        out += [some[k * len(some) // n:(k + 1) * len(some) // n] for k in range(n)]
    return out


def family(s, name: str, part: int, wear: float) -> None:
    """Things of a family in two rows, the low ones in front, seen by somebody standing there; nothing hides another."""
    asks = groups(name, wear)[part]
    info = {id(a): Y.info(a) for a in asks}
    wide = lambda a: info[id(a)].box[1][0] - info[id(a)].box[0][0]
    asks.sort(key=lambda a: info[id(a)].height)
    front, back = asks[: len(asks) // 2], asks[len(asks) // 2:]
    big = max(map(wide, asks))
    gap = max(.25, .16 * big)
    span = max(sum(map(wide, r)) + gap * (len(r) - 1) for r in (front, back))
    y = 0.0
    for r in (front, back):
        deep = max(info[id(a)].box[1][1] - info[id(a)].box[0][1] for a in r)
        room = (span - sum(map(wide, r))) / max(1, len(r) - 1) if len(r) > 1 else 0
        x = -span / 2
        for a in r:
            lo, hi = info[id(a)].box
            T.add(s, a, (x - lo[0], y - lo[1] + (deep - hi[1] + lo[1]) / 2, 0), 0)
            x += hi[0] - lo[0] + room
        y += deep + max(1.0, 1.5 * max(info[id(a)].height for a in front))
    away = max(2.2, span * .75)                                       # the front row just fills the picture's width
    lens = 36 / (span * 1.1) * away
    if name == "traces":                                              # what lies on the ground is looked down on
        camera(s, (0, -span * .55, 1.75), (0, y * .42, 0), 36 / (span * 1.25) * math.hypot(span * .55 + .4, 1.75))
        s.render.resolution_y = int(s.render.resolution_x * .5)
        return
    tall = max(info[id(a)].height for a in back)
    aim = min(.5 * tall, 2.6)
    camera(s, (span * .04, -away, max(1.75, .25 * tall)), (0, y * .3, aim), lens)
    lay = max(tall * away / (away + y * .6), .3) + .35 * span * .3     # as high as they need
    s.render.resolution_y = int(min(max(s.render.resolution_x * lay / (span * 1.1), s.render.resolution_x * .32), s.render.resolution_x * .62))


def close(s, words: str, wear: float) -> None:
    """One thing from 3 m, as it is made for a picture."""
    id_, *more = words.split(",")
    pick = {}
    for m in more:
        k, v = m.split("=")
        pick[k] = next((c for c in Y.things()[id_].choices.get(k, ()) if str(c) == v), v)
    a = Y.ask(id_, wear=wear, number=int(pick.pop("number", 1)), colour=pick.pop("colour", ""), **pick)
    ob = T.add(s, a, (0, 0, 0), 24)
    T.set_level(ob, "CLOSE")
    i = Y.info(a)
    lo, hi = i.box
    far = 3.0
    mid = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, min(1.1, (max(lo[2], 0) + hi[2]) / 2)))
    r = max(hi[0] - lo[0], hi[1] - lo[1], hi[2]) / 2
    lens = min(75, max(24, 36 / 2 / max(r * 1.25, .3) * 3.0))
    camera(s, (-.7, mid.y - far - min(r, 1.2) * .6, 1.55), mid, lens)


def main(argv) -> None:
    opt = {"--samples": 40, "--width": 1280, "--wear": .4, "--height": 0}
    flags = [a for a in argv if a == "--grey"]
    words, i = [], 0
    argv = [a for a in argv if a != "--grey"]
    while i < len(argv):
        if argv[i] in opt:
            opt[argv[i]] = float(argv[i + 1])
            i += 2
        else:
            words.append(argv[i])
            i += 1
    out, *jobs = words
    os.makedirs(out, exist_ok=True)
    w = int(opt["--width"])
    h = int(opt["--height"] or w * 9 / 16)
    for job in jobs:
        kind, _, rest = job.partition(":")
        s = fresh(w, h, int(opt["--samples"]))
        if kind == "family":
            name, part = rest.split(":")
            ground(s, "concrete")
            family(s, name, int(part), opt["--wear"])
        elif kind == "close":
            ground(s, "concrete")
            close(s, rest, opt["--wear"])
        else:
            import yard_scenes
            yard_scenes.GREY[0] = bool(flags)
            yard_scenes.SCENES[rest](s)
        if flags:
            grey(s)
        name = job.replace(":", "_").replace(",", "_").replace("=", "") + ("_grey" if flags else "")
        s.render.filepath = os.path.join(out, name + ".png")
        bpy.ops.render.render(write_still=True)
        print("made", s.render.filepath, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
