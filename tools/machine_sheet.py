"""Pictures of the machines drawn after real ones (task 0891b).

    ~/venv/bin/python tools/machine_sheet.py forklift_diesel --shots corner,mast --out /tmp/look --width 640 --samples 12       (a quick look)
    ~/venv/bin/python tools/machine_sheet.py forklift_diesel --pose lift=1 --cam "3.9,3.1,1.6 -.6,0,1 38 .74" --out /tmp/look    (from any place: at, aim, mm, height by width)
    ~/venv/bin/python tools/machine_sheet.py forklift_diesel --shots corner --old --out /tmp/look                               (round 1 from the same place)
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
GREY = "#808080"
# a shot: the camera's place, what it looks at, lens in mm, picture's height by its width
SHOTS = {
    "forklift_diesel": {
        "corner": ((3.9, 3.1, 1.60), (-.62, 0, 1.02), 38, .74), "side": ((-.45, 12.0, 1.35), (-.45, 0, 1.14), 105, .72), "rear": ((-5.3, 3.0, 1.75), (-.95, 0, 1.02), 38, .74),
        "front": ((9.5, 0, 1.35), (0, 0, 1.18), 115, 1.05), "back": ((-10.5, 0, 1.35), (-2, 0, 1.18), 115, 1.05), "mast": ((1.55, 1.35, 1.60), (.22, .10, 1.28), 38, .80), "door": ((-.55, 3.0, 1.70), (-.75, .5, 1.42), 38, .80),
        "weight": ((-3.75, 1.45, 1.35), (-2.0, .15, .80), 38, .72), "low": ((2.3, 2.4, .50), (-.35, .2, .75), 32, .72), "wheel": ((.95, 2.1, .62), (-.12, .5, .42), 40, .72), "up": ((6.3, 4.6, 1.60), (-.05, 0, 2.02), 40, 1.30),
        "inside": ((-1.15, 1.62, 1.95), (-.30, -.10, 1.10), 28, .80), "roof": ((1.7, 2.2, 3.35), (-.75, 0, 2.05), 36, .72)},
    "telehandler_site": {
        "corner": ((7.6, 5.2, 1.80), (-.75, 0, 1.12), 40, .62), "side": ((-.65, 24, 1.6), (-.65, 0, 1.32), 100, .46), "rear": ((-8.6, 4.6, 2.1), (-1.5, 0, 1.12), 40, .64), "right": ((-.65, -24, 1.6), (-.65, 0, 1.32), 100, .46),
        "front": ((15, 0, 1.6), (0, 0, 1.32), 130, 1.0), "back": ((-17, 0, 1.6), (-3, 0, 1.32), 130, 1.0), "rear_right": ((-7.4, -5.4, 2.2), (-1.6, 0, 1.10), 40, .64), "door": ((-.9, 4.6, 1.9), (-1.25, 1.0, 1.70), 40, .80), "head": ((4.3, 2.5, 1.3), (1.45, .15, .72), 42, .72),
        "legs": ((3.3, 1.9, 1.7), (.75, .35, 1.05), 38, .74), "tower": ((-5.9, 2.7, 2.7), (-3.6, .1, 1.75), 42, .72), "engine": ((-.6, -4.6, 1.9), (-1.3, -.8, 1.2), 42, .66), "inside": ((-1.55, 2.25, 2.35), (-1.15, .60, 1.65), 26, .80), "wheel": ((1.1, 3.0, .95), (0, .9, .66), 42, .74),
        "up": ((21, 14, 2.6), (0, 0, 5.6), 40, 1.25), "roof": ((3.0, 4.2, 4.6), (-1.4, .3, 2.0), 40, .70)}}


def ready(samples=24):
    """An empty project that renders with Cycles."""
    import bpy
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    import fresing_render
    if not hasattr(bpy.types.Scene, "fresing"):                       # (a second sheet in one go)
        fresing_render.register()
    scene = bpy.context.scene
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising, c.transparent_max_bounces = "CYCLES", samples, True, 24
    r.resolution_percentage = 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 90
    v = scene.view_settings
    v.view_transform, v.look, v.exposure = "AgX", "AgX - Medium High Contrast", .30
    return scene


def stage(scene, dusk=False, grey=False):
    """A yard under an open sky with a dark horizon to mirror; ``grey`` = a plain light sky, the low sun does the drawing."""
    import bpy
    w = bpy.data.worlds.new("yard")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    n, link = nt.nodes.new, nt.links.new
    out, bg = n("ShaderNodeOutputWorld"), n("ShaderNodeBackground")
    link(bg.outputs[0], out.inputs[0])
    if grey:
        bg.inputs[0].default_value, bg.inputs[1].default_value = (.60, .68, .80, 1), .55
    else:
        ramp, sep, co, noise, add = n("ShaderNodeValToRGB"), n("ShaderNodeSeparateXYZ"), n("ShaderNodeTexCoord"), n("ShaderNodeTexNoise"), n("ShaderNodeMath")
        link(co.outputs["Generated"], sep.inputs[0])
        noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 9.0, 3.0            # trees and sheds: an uneven dark band
        link(co.outputs["Generated"], noise.inputs[0])
        add.operation = "MULTIPLY_ADD"
        link(noise.outputs[0], add.inputs[0])
        add.inputs[1].default_value = -.055
        link(sep.outputs[2], add.inputs[2])
        link(add.outputs[0], ramp.inputs[0])
        day = [(0, (.13, .14, .12, 1)), (.004, (.17, .18, .16, 1)), (.012, (.86, .89, .93, 1)), (.30, (.58, .69, .84, 1)), (1, (.27, .39, .58, 1))]
        eve = [(0, (.010, .010, .013, 1)), (.004, (.012, .012, .016, 1)), (.012, (.62, .33, .20, 1)), (.18, (.17, .20, .36, 1)), (1, (.02, .035, .10, 1))]
        e = ramp.color_ramp.elements
        for i, (p, c) in enumerate(eve if dusk else day):
            q = e[i] if i < 2 else e.new(p)
            q.position, q.color = p, c
        link(ramp.outputs[0], bg.inputs[0])
        bg.inputs[1].default_value = .42 if dusk else .62
    if dusk:                                                                                         # what the lamps ask: the weather's sun is down
        from fresing_render.core import weather
        for k, v in (("sun_el", -3.0), ("night", .75)):
            scene[weather.prop(k)] = v
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 0.0 if dusk else 3.2 if grey else 4.6, math.radians(1.5)
    scene.collection.objects.link(sun)
    me = bpy.data.meshes.new("floor")
    me.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new("floor")
    m.use_nodes = True
    f = m.node_tree
    b = next(q for q in f.nodes if q.bl_idname == "ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value = .85
    b.inputs["Base Color"].default_value = (.30, .30, .295, 1)
    if not grey:
        t, r2, c2 = f.nodes.new("ShaderNodeTexNoise"), f.nodes.new("ShaderNodeValToRGB"), f.nodes.new("ShaderNodeTexCoord")
        t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = .9, 8.0
        r2.color_ramp.elements[0].color, r2.color_ramp.elements[1].color = (.13, .127, .12, 1), (.235, .23, .215, 1)
        f.links.new(c2.outputs["Object"], t.inputs[0])
        f.links.new(t.outputs[0], r2.inputs[0])
        f.links.new(r2.outputs[0], b.inputs["Base Color"])
    me.materials.append(m)
    scene.collection.objects.link(bpy.data.objects.new("floor", me))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.sensor_width, cam.data.clip_end = 36.0, 1000
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam, sun


def put(scene, kind, level="close", colour="", state="OFF", at=(0, 0, 0), old="", frame="", grey=False, **pose):
    """The machine in the scene -> its object. ``old`` = a design of round 1 in its place; ``frame`` = the
    machine of the frame that starts so (diesel_3_5t; ``pose`` = its choices); ``grey`` = all of it in one mid grey, the panes dark."""
    import bpy
    from fresing_render.blender import lamps as L, vehicles as B
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import bake, machine_kit
    base = "forklift_diesel_cab" if kind.startswith("forklift") else "telehandler_site"
    if frame:
        from fresing_render.core.vehicles import machine_frame
        sp = {**machine_frame.starts()[frame][1], "dirt": 0.0, "seed": 3, **pose}                   # (pose: to_lift=2.0, drive=gas)
        print(V.problems(sp))
        m = machine_frame.make(sp, level)
    else:
        sp = V.new(V.design(base).kind, design=base, dirt=0.0, seed=3)
        m = V.design_of(sp).make(sp, "near") if old else machine_kit.machine(kind, level, **pose)
    a, names = bake._arrays(m.parts, m, {})
    me = B._mesh(f"{old or kind} {level}", a, names, m.lamps)
    ob = bpy.data.objects.new(me.name, me)
    scene.collection.objects.link(ob)
    ob.location = at
    sp["paint"] = {**sp["paint"], "scheme": "one", "c1": colour or (V.design_of(sp).colour if old else machine_kit.looks()[kind].colour)}
    for k, v in B.numbers(sp).items():
        ob[k] = v
    ob["fr_far"] = 0
    if grey:
        from fresing_render.core.vehicles import looks
        g, d = (bpy.data.materials.new(n) for n in ("grey", "grey pane"))
        for q, c, r in ((g, (.33, .33, .33, 1), .55), (d, (.10, .10, .10, 1), .25)):
            q.use_nodes = True
            b = next(x for x in q.node_tree.nodes if x.bl_idname == "ShaderNodeBsdfPrincipled")
            b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = c, r
        away = bpy.data.materials.new("grey cover")
        away.use_nodes = True
        nt = away.node_tree
        nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], next(x for x in nt.nodes if x.bl_idname == "ShaderNodeOutputMaterial").inputs[0])
        for i, s in enumerate(me.materials):
            key = s.name.removeprefix("FR vehicle ") if s else ""
            me.materials[i] = away if key == "clear" else d if key in looks.GLASS else g                  # the lamps' covers left out: one looks into the lamp
    else:
        L.add(scene, ob, state, lights=state != "OFF")
    return ob


def shoot(scene, cam, sun, path, at, to, lens, shape, width, low=.95, turn=42):
    """One picture; the sun stands ``turn`` degrees beside the camera, so every side is seen in the same light."""
    import bpy
    from mathutils import Matrix, Vector
    at, to = Vector(at), Vector(to)
    cam.data.lens = lens
    cam.matrix_world = Matrix.Translation(at) @ (at - to).to_track_quat("Z", "Y").to_matrix().to_4x4()
    side = Vector((at.x - to.x, at.y - to.y, 0)).normalized()
    sun.matrix_world = (Matrix.Rotation(math.radians(turn), 3, "Z") @ side + Vector((0, 0, low))).to_track_quat("Z", "Y").to_matrix().to_4x4()
    r = scene.render
    r.resolution_x, r.resolution_y, r.filepath = width, round(width * shape), path
    bpy.ops.render.render(write_still=True)


def cam_text(t):
    at, to, *more = t.split()
    more = [float(q) for q in more]
    return tuple(map(float, at.split(","))), tuple(map(float, to.split(","))), more[0] if more else 50.0, more[1] if len(more) > 1 else .75


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind")
    p.add_argument("--shots", default="")
    p.add_argument("--cam", action="append", default=[])
    p.add_argument("--out", required=True)
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--level", default="close")
    p.add_argument("--old", action="store_true", help="round 1's design in its place")
    p.add_argument("--frame", default="", help="put together from the frame's pieces: diesel_3_5t")
    p.add_argument("--dusk", action="store_true")
    p.add_argument("--grey", action="store_true")
    p.add_argument("--colour", default="")
    p.add_argument("--tag", default="")
    p.add_argument("--pose", default="", help="lift=1,tilt=-5")
    p.add_argument("--row", default="", help="levels or poses side by side: near@lift=1;light@lift=1")
    p.add_argument("--apart", type=float, default=2.2)
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    t = time.time()
    scene = ready(a.samples)
    cam, sun = stage(scene, a.dusk, a.grey)
    pose = lambda text: {k: float(v) if v.replace(".", "", 1).lstrip("-").isdigit() else v for k, v in (q.split("=") for q in text.split(",") if q)}                             # noqa: E731
    if a.row:
        for i, q in enumerate(a.row.split(";")):
            level, _, text = q.partition("@")
            put(scene, a.kind, level or a.level, a.colour, "OFF", (0, -i * a.apart, 0), frame=a.frame, grey=a.grey, **pose(text))
    else:
        ob = put(scene, a.kind, a.level, a.colour, "DRIVING" if a.dusk else "OFF", old=a.old, frame=a.frame, grey=a.grey, **pose(a.pose))
        print(len(ob.data.polygons), "triangles")
    print("ready", round(time.time() - t, 1), "s", flush=True)
    stem = "_".join(q for q in (a.kind, "old" if a.old else "", "frame" if a.frame else "", "" if a.level == "close" else a.level, "dusk" if a.dusk else "", "grey" if a.grey else "", a.tag) if q)
    for n, at, to, lens, shape in [(n, *SHOTS[a.kind][n]) for n in a.shots.split(",") if n] + [(f"cam{i}", *cam_text(c)) for i, c in enumerate(a.cam)]:
        t = time.time()
        f = os.path.join(a.out, f"{stem}_{n}.jpg")
        shoot(scene, cam, sun, f, at, to, lens, shape, a.width, *((.55, 62) if a.grey else ()))
        print(f, round(time.time() - t, 1), "s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
