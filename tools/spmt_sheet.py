"""Pictures of the modular transporter (task 0889a): any set of choices from any place, in the levels the owner judges (Close-up, Normal, Traffic).

    ~/venv/bin/python tools/spmt_sheet.py --set lines=6 --shot corner --out /tmp/look --width 640 --samples 12
    ~/venv/bin/python tools/spmt_sheet.py --set lines=4,type=wide --cam "6,-5,1.6 -2,0,.8 50" --level near --grey

Each shape is made once and shown by instances, as in the app; only the level is chosen here (the app shows Close-up from 0885 on).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
# a shot: the camera's place, what it looks at, lens in mm, the picture's height by its width
SHOTS = {
    "corner": ((6.4, -5.2, 1.75), (-2.3, 0, .80), 42, .56), "side": ((-2.1, -22, 1.4), (-2.1, 0, .85), 85, .30), "front": ((13, 0, 1.6), (0, 0, .85), 85, .62),
    "pair": ((1.9, -3.4, .95), (-.05, -.85, .62), 42, .75), "coupling": ((2.6, -2.7, 1.25), (.55, -.35, .92), 45, .75), "under": ((2.6, -2.4, .30), (-.6, -.1, 1.0), 32, .70),
    "top": ((3.5, -4.2, 4.6), (-1.8, 0, 1.4), 42, .66), "pack": ((-12.5, -4.8, 2.2), (-7.4, 0, 1.0), 40, .62)}


def ready(samples=16, sun=True):
    """An empty project with a yard under an open sky -> scene, camera, sun."""
    import bpy
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    import fresing_render
    fresing_render.register()
    scene = bpy.context.scene
    r = scene.render
    r.engine, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", samples, True
    r.resolution_percentage = 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 88
    scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
    scene.view_settings.exposure = .35
    w = bpy.data.worlds.new("yard")
    scene.world = w
    nt = w.node_tree
    nt.nodes.clear()
    n = nt.nodes.new
    out, bg, ramp, sep, co = n("ShaderNodeOutputWorld"), n("ShaderNodeBackground"), n("ShaderNodeValToRGB"), n("ShaderNodeSeparateXYZ"), n("ShaderNodeTexCoord")
    nt.links.new(co.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs[2], ramp.inputs[0])
    e = ramp.color_ramp.elements
    for i, (p, c) in enumerate([(0, (.42, .45, .47, 1)), (.012, (.60, .65, .70, 1)), (.045, (.84, .88, .94, 1)), (.30, (.50, .67, .93, 1)), (1, (.18, .35, .70, 1))]):
        q = e[i] if i < 2 else e.new(p)
        q.position, q.color = p, c
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = .80
    nt.links.new(bg.outputs[0], out.inputs[0])
    lamp = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    lamp.data.energy, lamp.data.angle = 3.6, math.radians(1.5)
    scene.collection.objects.link(lamp)
    me = bpy.data.meshes.new("yard")
    me.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new("yard")
    b = next(q for q in m.node_tree.nodes if q.bl_idname == "ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value = .9
    N, L = m.node_tree.nodes, m.node_tree.links                     # slabs of concrete with dark joints, no two alike
    co, big, fine, slabs = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeTexBrick")
    big.inputs["Scale"].default_value, fine.inputs["Scale"].default_value, fine.inputs["Detail"].default_value = .35, 9.0, 12.0
    for k, x in (("Scale", 1.0), ("Brick Width", 5.0), ("Row Height", 5.0), ("Mortar Size", .012), ("Mortar Smooth", .3), ("Bias", 0.0)):
        slabs.inputs[k].default_value = x
    slabs.offset = 0.0
    slabs.inputs["Color1"].default_value, slabs.inputs["Color2"].default_value, slabs.inputs["Mortar"].default_value = (.23, .225, .21, 1), (.30, .295, .28, 1), (.05, .05, .048, 1)
    at = N.new("ShaderNodeMapping")
    at.inputs["Location"].default_value, at.inputs["Rotation"].default_value = (1.7, 1.1, 0), (0, 0, .06)
    L.new(co.outputs["Object"], at.inputs[0])
    for q in (big, fine, slabs):
        L.new(at.outputs[0], q.inputs[0])
    last = slabs.outputs["Color"]
    for q, lo, hi in ((big, .55, 1.25), (fine, .72, 1.22)):
        r2, x = N.new("ShaderNodeMapRange"), N.new("ShaderNodeMix")
        x.data_type, x.blend_type = "RGBA", "MULTIPLY"
        x.inputs["Factor"].default_value = 1.0
        r2.inputs["From Min"].default_value, r2.inputs["From Max"].default_value, r2.inputs["To Min"].default_value, r2.inputs["To Max"].default_value = .3, .7, lo, hi
        L.new(q.outputs[0], r2.inputs[0]), L.new(last, x.inputs[6]), L.new(r2.outputs[0], x.inputs[7])
        last = x.outputs[2]
    L.new(last, b.inputs["Base Color"])
    me.materials.append(m)
    scene.collection.objects.link(bpy.data.objects.new("yard", me))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.sensor_width, cam.data.clip_end = 36.0, 2000
    scene.collection.objects.link(cam)
    scene.camera = cam
    return scene, cam, lamp


def put(scene, sp, level="close", at=(0, 0, 0), heading=0.0, colour=""):
    """A transporter in the scene: one mesh per shape, one object per place -> the empty that carries it."""
    import bpy
    from mathutils import Matrix
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import bake, modular, spmt_frame as F
    lay = F.FRAME.layout(sp)
    if lay.clashes:
        raise SystemExit("; ".join(c.text for c in lay.clashes))
    root = bpy.data.objects.new("transporter", None)
    scene.collection.objects.link(root)
    if colour or sp["paint"].get("scheme") == "white":
        sp = {**sp, "paint": {"scheme": "one", "c1": colour or V.design_of(sp).colour}}
    nums, made = B.numbers(sp), {}
    for p in lay.pieces():
        me = made.get(p.key)
        if me is None:
            m = modular.model_of(p, level, False, F.BUDGET)
            a, names = bake._arrays(m.parts, m, {})
            me = made[p.key] = B._mesh(f"{level} {p.module.id}", a, names, m.lamps)
        ob = bpy.data.objects.new(p.module.label, me)
        scene.collection.objects.link(ob)
        ob.parent = root
        ob.matrix_local = Matrix(p.matrix.tolist())
        for k, v in nums.items():
            ob[k] = v
        ob["fr_v_at"], ob["fr_v_sg"] = tuple(p.at), (p.turn[0] - 1, p.turn[1] - 1, 0)
    root.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(heading, 4, "Z")
    return root


def grey(scene, on=True):
    """Everything in one mid-grey (task 0885's test of depth): the pieces must be told apart by their shadows alone."""
    import bpy
    m = bpy.data.materials.get("all grey") or bpy.data.materials.new("all grey")
    b = next(q for q in m.node_tree.nodes if q.bl_idname == "ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.30, .30, .30, 1), .55
    scene.view_layers[0].material_override = m if on else None


def shoot(scene, cam, sun, path, at, to, lens, shape, width, low=False, turn=42):
    """``turn`` = the sun's degrees beside the camera; ``low`` = a low sun from the side."""
    import bpy
    from mathutils import Matrix, Vector
    at, to = Vector(at), Vector(to)
    cam.data.lens = lens
    cam.matrix_world = Matrix.Translation(at) @ (at - to).to_track_quat("Z", "Y").to_matrix().to_4x4()
    side = Vector((at.x - to.x, at.y - to.y, 0)).normalized()
    sun.matrix_world = (Matrix.Rotation(math.radians(66 if low else turn), 3, "Z") @ side + Vector((0, 0, .55 if low else .95))).to_track_quat("Z", "Y").to_matrix().to_4x4()
    r = scene.render
    r.resolution_x, r.resolution_y = width, round(width * shape)
    r.filepath = path
    bpy.ops.render.render(write_still=True)


def wish(text: str) -> dict:
    """``lines=6,type=wide,modules=4+spacer+4`` -> choices."""
    out = {}
    for w in filter(None, text.split(",")):
        k, _, v = w.partition("=")
        out[k] = v.split("+") if k in ("modules", "marks") else v
        if k in ("lines", "packs", "height", "gap", "radius", "crab"):
            out[k] = float(v) if k in ("height", "gap", "radius", "crab") else int(v)
    return out


def cam_text(t):
    at, to, *more = t.split()
    more = [float(m) for m in more]
    return tuple(map(float, at.split(","))), tuple(map(float, to.split(","))), more[0] if more else 50.0, more[1] if len(more) > 1 else .62


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--set", default="lines=6")
    p.add_argument("--shot", default="")
    p.add_argument("--cam", action="append", default=[])
    p.add_argument("--out", required=True)
    p.add_argument("--name", default="")
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--level", default="close")
    p.add_argument("--grey", action="store_true")
    p.add_argument("--wheels", action="store_true", help="only the wheel pairs, without the bed over them")
    p.add_argument("--dirt", type=float, default=.12)
    p.add_argument("--colour", default="")
    a = p.parse_args(argv)
    scene, cam, sun = ready(a.samples)
    from fresing_render.core import vehicles as V
    t = time.time()
    if a.wheels:
        from fresing_render.core.vehicles.spmt_frame import Layout
        every = Layout.pieces
        Layout.pieces = lambda self: [q for q in every(self) if q.node != "body"]
    put(scene, V.new("spmt", dirt=a.dirt, **wish(a.set)), a.level, colour=a.colour)
    print(f"made in {time.time() - t:.1f} s", flush=True)
    grey(scene, a.grey)
    os.makedirs(a.out, exist_ok=True)
    for name, shot in [(s, SHOTS[s]) for s in filter(None, a.shot.split(","))] + [(f"cam{k + 1}", cam_text(c)) for k, c in enumerate(a.cam)]:
        t = time.time()
        shoot(scene, cam, sun, os.path.join(a.out, f"{a.name}{name}.jpg"), *shot, a.width, low=a.grey)
        print(f"{name}: {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    main()
