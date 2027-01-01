"""Pictures of the things for gardens (task 1015c): any asks in rows on a lawn or paving, or one from near.

    ~/venv/bin/python tasks/1015_page/c/sheet.py <out.jpg> "shed:size=(3,2.4),door='open'" "ball" … [--level close|near|far] [--grey] [--wear .4]
        [--cols 4] [--size 1600x900] [--samples 48] [--eye 1.6] [--az 25] [--gap .6] [--ground hard|grass]
"""
import argparse
import math
import os
import sys

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
from fresing_render.blender import garden_looks as looks, garden_things as GT  # noqa: E402
from fresing_render.core import garden_things as G  # noqa: E402


def sky(scene, el=38.0, az=-55.0, strength=.42):
    w = scene.world or bpy.data.worlds.new("w")
    scene.world = w
    nt = w.node_tree
    nt.nodes.clear()
    s = nt.nodes.new("ShaderNodeTexSky")
    s.sun_elevation, s.sun_rotation = math.radians(el), math.radians(180 + az)
    s.sun_size = math.radians(1.2)
    bg, out = nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeOutputWorld")
    bg.inputs[1].default_value = strength * .22
    nt.links.new(s.outputs[0], bg.inputs[0]), nt.links.new(bg.outputs[0], out.inputs[0])


def ground(kind, r=400.0, z=0.0, box=None):
    x0, y0, x1, y1 = box or (-r, -r, r, r)
    me = bpy.data.meshes.new("ground")
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new("ground " + kind)
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = .95
    n = nt.nodes.new("ShaderNodeTexNoise")
    co = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(co.outputs["Object"], n.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeMix")
    ramp.data_type = "RGBA"
    a, b, scale = {"grass": ((.045, .085, .018, 1), (.10, .15, .035, 1), 9.0), "hard": ((.30, .29, .27, 1), (.38, .37, .345, 1), 14.0), "grey": ((.30, .30, .30, 1), (.30, .30, .30, 1), 1.0)}[kind]
    ramp.inputs[6].default_value, ramp.inputs[7].default_value = a, b
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, 8.0
    nt.links.new(n.outputs[0], ramp.inputs[0]), nt.links.new(ramp.outputs[2], p.inputs["Base Color"])
    me.materials.append(m)
    ob = bpy.data.objects.new("ground", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def camera(scene, at, to, lens=35.0):
    c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(c)
    c.location, c.data.lens, c.data.clip_start = at, lens, .02
    c.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = c
    return c


def grey():
    """Everything in one matt grey: the form alone. What one sees through stays so."""
    for m in bpy.data.materials:
        kind = m.name.removeprefix(looks.PREFIX).partition("#")[0]
        if m.name.startswith(looks.PREFIX) and kind not in ("glass", "milk", "net", "water", "chalk"):
            m.node_tree.nodes.clear()
            p, o = m.node_tree.nodes.new("ShaderNodeBsdfPrincipled"), m.node_tree.nodes.new("ShaderNodeOutputMaterial")
            p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (.42, .42, .42, 1), .6
            m.node_tree.links.new(p.outputs[0], o.inputs[0])


def render(scene, path, size=(1600, 900), samples=48):
    scene.render.engine = "CYCLES"
    c = scene.cycles
    c.device, c.samples, c.use_denoising, c.use_adaptive_sampling, c.adaptive_threshold = "CPU", samples, True, True, .04
    c.max_bounces, c.transparent_max_bounces, c.diffuse_bounces = 6, 24, 3
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = *size, 100
    scene.render.image_settings.file_format, scene.render.image_settings.quality = "JPEG", 88
    scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def parse(text, wear):
    name, _, rest = text.partition(":")
    kw = eval(f"dict({rest})")  # noqa: S307  (typed by whoever runs it)
    kw.setdefault("wear", wear)
    heading, tilt, z = kw.pop("turn", 0), kw.pop("tilt", (0, 0)), kw.pop("z", 0)
    return G.ask(name, **kw), heading, tilt, z


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out"), p.add_argument("asks", nargs="+")
    p.add_argument("--level", default="near"), p.add_argument("--grey", action="store_true"), p.add_argument("--wear", type=float, default=.15)
    p.add_argument("--cols", type=int, default=0), p.add_argument("--size", default="1600x900"), p.add_argument("--samples", type=int, default=40)
    p.add_argument("--eye", type=float, default=1.6), p.add_argument("--az", type=float, default=22.0), p.add_argument("--gap", type=float, default=.5)
    p.add_argument("--ground", default="hard"), p.add_argument("--lens", type=float, default=35.0)
    a = p.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    sky(scene)
    g = ground(a.ground)
    asks = [parse(t, a.wear) for t in a.asks]
    cols = a.cols or math.ceil(len(asks) ** .5 * 1.3)
    y, wide, high = 0.0, 0.0, 0.0
    for r in range(0, len(asks), cols):
        row = asks[r:r + cols]
        boxes = []
        for ask, turn, _t, _z in row:
            i = G.info(ask)
            c, s = abs(math.cos(math.radians(turn))), abs(math.sin(math.radians(turn)))
            w, d = i.box[1][0] - i.box[0][0], i.box[1][1] - i.box[0][1]
            boxes.append((w * c + d * s, w * s + d * c, i.height, i))
        total = sum(b[0] for b in boxes) + a.gap * (len(row) - 1)
        x, deep = -total / 2, max(b[1] for b in boxes)
        for (ask, turn, tilt, z), (w, d, h, i) in zip(row, boxes):
            ob = GT.add(scene, ask, (x + w / 2, y + deep / 2, z), turn, tilt=tilt)
            GT.set_level(ob, {"near": "NEAR", "far": "FAR", "close": "CLOSE"}[a.level])
            print(ask["thing"], sum(1 for _ in _slot_mesh(ob).polygons), "triangles")
            if i.deep:
                g.location.z = -i.deep - .02
            x += w + a.gap
        wide, high = max(wide, total), max(high, *(b[2] for b in boxes))
        y += deep + a.gap * 1.4
    if a.grey:
        grey()
    W, H = (int(q) for q in a.size.split("x"))
    mid = Vector((0, y / 2 - a.gap * .7, min(high * .42, 1.6)))
    half = max(wide / 2 * 1.06, (high * .62 + y * .28) * W / H)
    dist = half / (18.0 / a.lens) + y * .42
    q = math.radians(a.az)
    camera(scene, (mid.x + dist * math.sin(q) * -1, mid.y - dist * math.cos(q), max(a.eye, dist * .30 if len(asks) > cols else a.eye)), mid, a.lens)
    scene.render.resolution_x, scene.render.resolution_y = W, H
    bpy.context.view_layer.update()
    pts = [c for o in scene.objects if o.modifiers.get(GT.GROUP) for i in [G.info(GT.asked(o))] for (x, yy) in i.outline for c in [(*(o.matrix_world @ Vector((x, yy, z)))[:],) for z in (0, i.height)]]
    at, _ = scene.camera.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), [v for c in pts for v in c])
    scene.camera.location = at + (at - mid) * .04
    render(scene, os.path.abspath(a.out), (W, H), a.samples)


def _slot_mesh(ob):
    return GT._slot(ob.modifiers[GT.GROUP], "Far" if GT._slot(ob.modifiers[GT.GROUP], "Level").value == 2 else "Near").value.data


if __name__ == "__main__":
    main()
