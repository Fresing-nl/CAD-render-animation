"""Pictures of the yard's things (task 1015d): the families at eye height, scenes put together by hand, grey, and from 3 m.

    ~/venv/bin/python tools/yard_pictures.py <out folder> family:quay:0 [close:bollard …] [scene:quay …] [--samples 48] [--width 1280] [--grey]

Cycles on the processor; one picture after another."""

from __future__ import annotations

import math
import os
import sys

import bpy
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


def family(s, name: str, part: int, wear: float) -> None:
    """The things of a family in rows, the low ones in front, seen by somebody standing there."""
    import importlib
    all_ = importlib.import_module(f"fresing_render.core.yard_things.{name}").THINGS
    big = [t for t in all_ if max(t.size[0], t.size[-1]) > 4.3]
    low = [t for t in all_ if t not in big]
    group = (low[::2], low[1::2], big[: (len(big) + 1) // 2], big[(len(big) + 1) // 2:])[part]
    asks = []
    for i, t in enumerate(group):
        asks.append(Y.ask(t.id, wear=wear, number=i))
        for k, vs in list(t.choices.items())[:1]:
            if part < 2 and len(vs) > 1 and k in ("kind", "form", "what", "laid", "grown", "state", "way"):
                asks.append(Y.ask(t.id, wear=wear, number=i + 3, **{k: vs[1]}))
    info = [Y.info(a) for a in asks]
    order = sorted(range(len(asks)), key=lambda i: info[i].height)
    k = 3 if part < 2 else 2
    ranks = [order[i * len(order) // k:(i + 1) * len(order) // k] for i in range(k)]
    y, widest = 0.0, 0.0
    for r in ranks:
        gap = .5 if part < 2 else 1.6
        w = sum(info[i].box[1][0] - info[i].box[0][0] + gap for i in r)
        deep = max(info[i].box[1][1] - info[i].box[0][1] for i in r)
        x = -w / 2
        for i in r:
            lo, hi = info[i].box
            T.add(s, asks[i], (x + gap / 2 - lo[0], y + deep / 2 - (lo[1] + hi[1]) / 2, 0), -12 if part < 2 else 0)
            x += hi[0] - lo[0] + gap
        y += deep + (.9 if part < 2 else 2.2)
        widest = max(widest, w)
    back = widest * (.56 if part < 2 else .5) + (.6 if part < 2 else 2)
    camera(s, (widest * .05, -back, 1.75 if part < 2 else 2.4), (0, y * .5, .85 if part < 2 else 2.2), 30)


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
            yard_scenes.SCENES[rest](s)
        if flags:
            grey(s)
        name = job.replace(":", "_").replace(",", "_").replace("=", "") + ("_grey" if flags else "")
        s.render.filepath = os.path.join(out, name + ".png")
        bpy.ops.render.render(write_still=True)
        print("made", s.render.filepath, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
