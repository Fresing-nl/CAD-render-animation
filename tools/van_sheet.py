"""Pictures of the vans drawn from the maker's sheets (task 0887b).

    ~/venv/bin/python tools/van_sheet.py large --shots corner,front --out /tmp/look --width 640 --samples 12          (a quick look)
    ~/venv/bin/python tools/van_sheet.py large --size long --cam "6.1,-3.9,1.6 0.6,0,1.35 50 .7" --out /tmp/look      (from any place: at, aim, mm, height by width)
    ~/venv/bin/python tools/van_sheet.py large --shots corner --old van_large --out /tmp/look                          (the van of round 1 from the same place)

About 20 s for the van and 4 – 12 s a picture on 4 cores.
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
    "corner": ((6.6, -4.6, 1.60), (-1.15, .10, 1.16), 45, .66), "front": ((12.5, 0, 1.50), (0, 0, 1.24), 122, .92), "side": ((-1.98, 17.0, 1.45), (-1.98, 0, 1.27), 85, .52),
    "right": ((-1.98, -17.0, 1.45), (-1.98, 0, 1.27), 85, .52), "rear": ((-10.0, 4.8, 1.75), (-2.75, 0, 1.18), 45, .66), "back": ((-16.0, 0, 1.5), (-3, 0, 1.24), 118, .92),
    "screen": ((3.6, -1.7, 1.95), (-.20, -.10, 1.66), 45, .62), "door": ((.55, 3.6, 1.72), (-.74, .95, 1.58), 45, .70), "lamp": ((2.75, 2.05, 1.22), (.78, .66, .92), 45, .66),
    "low": ((4.6, 3.2, .55), (-.6, 0, .62), 40, .56), "behind": ((-7.6, -1.6, 1.35), (-4.6, -.35, 1.05), 45, .66), "wheel": ((.9, 3.0, .75), (-.10, .9, .52), 45, .62)}

# the same places on the shorter vans of task 0887c, and what they have besides: the choices of the nose
SHORT = {
    "corner": ((6.2, -4.3, 1.45), (-1.0, .05, .93), 57, .60), "front": ((11.5, 0, 1.25), (0, 0, .98), 136, .84), "side": ((-1.55, 16.0, 1.2), (-1.55, 0, 1.0), 108, .46),
    "right": ((-1.55, -16.0, 1.2), (-1.55, 0, 1.0), 108, .46), "rear": ((-8.8, 4.4, 1.60), (-1.9, 0, .93), 56, .60), "back": ((-14.5, 0, 1.3), (-3, 0, .98), 136, .84),
    "screen": ((3.7, -1.7, 1.80), (-.10, -.10, 1.46), 45, .62), "door": ((.80, 3.5, 1.62), (-.62, .90, 1.38), 45, .70), "lamp": ((2.75, 2.05, 1.18), (.62, .60, .86), 45, .66),
    "low": ((4.3, 3.0, .50), (-.5, 0, .55), 40, .56), "behind": ((-6.3, -1.6, 1.25), (-3.8, -.40, .95), 45, .66), "wheel": ((.9, 3.0, .75), (-.10, .9, .48), 45, .62),
    "nose": ((4.6, -2.1, 1.10), (.55, -.05, .64), 62, .58)}


def shots(kind):
    return SHORT if kind in ("medium", "electric") else shots_of(kind)


SHOTS_OF = {"city": {                                                       # the small van is shorter and lower: its own places for the camera
    "corner": ((5.9, -3.9, 1.50), (-.95, .02, .87), 58, .66), "front": ((11.5, 0, 1.35), (0, 0, .95), 124, .92), "side": ((-1.39, 15.0, 1.20), (-1.39, 0, .93), 97, .50),
    "right": ((-1.39, -15.0, 1.20), (-1.39, 0, .93), 97, .50), "rear": ((-8.3, 4.1, 1.50), (-1.75, 0, .87), 60, .66), "back": ((-14.5, 0, 1.4), (-2.6, 0, .95), 124, .92),
    "screen": ((2.6, -1.5, 1.75), (-.50, -.08, 1.32), 45, .62), "door": ((.35, 3.1, 1.45), (-.98, .82, 1.28), 45, .70), "lamp": ((2.25, 1.75, 1.08), (.52, .62, .80), 45, .66),
    "low": ((4.0, 2.8, .50), (-.5, 0, .52), 40, .56), "behind": ((-6.0, 1.7, 1.25), (-3.40, .40, .98), 45, .66), "wheel": ((.8, 2.7, .65), (-.10, .85, .45), 45, .62)}}


def shots_of(kind):
    return {**SHOTS, **SHOTS_OF.get(kind, {})}


def spec_of(kind, size="", **more):
    """The van's text: ``size`` = "l4 high", "l3 low crew", "chassis twin body=box" … (what it is called tells which choice it is)."""
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import van_frame as F
    where = {**{i: "roof" for i, _l in F.ROOFS}, **{i: "form" for i, _l in F.FORMS}, **{i: "drive" for i, _l in F.DRIVES}, "battery": "power"}
    for t in size.split():
        k, _, v = t.rpartition("=")
        more[k or where.get(t, "length")] = v
    sp = V.new("van", design="van_" + kind, dirt=0.0, seed=3)
    return V.change(sp, **more) if more else sp


def made(kind, size, level, keep="", **more):
    """The van from the frame, as the app shows it; ``keep`` = a folder where it stays until its code changes (making one takes half a minute)."""
    from fresing_render.core.vehicles import kit, modular, van_frame as F
    sp = spec_of(kind, size, **more)
    layout = F.FRAME.layout(sp)
    if level == "distant":                                              # Traffic, further away: from Traffic's, until the frame has the level (0885a)
        from fresing_render.core.vehicles import van_kit
        m, cab = made(kind, size, "light", keep, **more), layout.pieces()[0]
        return kit.Model(sys.modules[cab.module.make.__module__].distant(cab.v.at("light", False)).parts + van_kit.distant_wheels([p for p in m.parts if p.node.startswith("wheel")]), lamps=m.lamps, axles=m.axles)

    def make():
        """Every module once, then put in its places."""
        shapes, parts, lamps = {}, [], []
        for p in layout.pieces():
            if p.key not in shapes:
                shapes[p.key] = modular.model_of(p, level, False, F.BUDGET)
            m = modular.placed(shapes[p.key], p)
            parts += m.parts
            lamps += m.lamps
        return kit.Model(parts, None if keep else shapes[layout.pieces()[0].key].skin, lamps, layout.axle_list())       # (a skin cannot be kept)
    if not keep:
        return make()
    import glob
    import hashlib
    import pickle
    h = hashlib.sha256(repr((level, sorted(sp.items(), key=str))).encode())
    for f in sorted(glob.glob(os.path.join(ROOT, "fresing_render", "core", "vehicles", "**", "*.py"), recursive=True)):
        with open(f, "rb") as q:
            h.update(q.read())
    f = os.path.join(keep, h.hexdigest()[:20] + ".pickle")
    if not os.path.isfile(f):
        m = make()
        os.makedirs(keep, exist_ok=True)
        with open(f + ".new", "wb") as q:
            pickle.dump(m, q)
        os.replace(f + ".new", f)
        return m
    with open(f, "rb") as q:
        return pickle.load(q)


def ready(samples=24):
    """An empty project that renders with Cycles."""
    import bpy
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    import fresing_render
    if not hasattr(bpy.types.Scene, "fresing"):                          # (once a program: the next picture starts empty again)
        fresing_render.register()
    scene = bpy.context.scene
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising, c.transparent_max_bounces = "CYCLES", samples, True, 24
    r.resolution_percentage = 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 90
    v = scene.view_settings
    v.view_transform, v.look, v.exposure = "AgX", "AgX - Medium High Contrast", .45
    return scene


def stage(scene, dusk=False, grey=False, stripes=False):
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
        bg.inputs[1].default_value = .42 if dusk else .85
    if stripes:                                                                                      # bright and dark bands from the ground up: every dent bends one
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.interpolation = "CONSTANT"
        m, fr = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
        m.operation, m.inputs[1].default_value, fr.operation = "MULTIPLY", 11.0, "FRACT"
        for a, b in ((co.outputs["Generated"], None), (sep.outputs[2], m.inputs[0]), (m.outputs[0], fr.inputs[0]), (fr.outputs[0], r.inputs[0]), (r.outputs[0], bg.inputs[0])):
            if b:
                link(a, b)
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = (.03, .03, .035, 1), .5, (.9, .9, .9, 1)
        bg.inputs[1].default_value = 1.0
    if dusk:                                                                                         # what the lamps ask: the weather's sun is down
        from fresing_render.core import weather
        for k, v in (("sun_el", -3.0), ("night", .75)):
            scene[weather.prop(k)] = v
        scene.fresing.lamp_lights = "ALL"                                                         # the plate's lamp too (at Normal only the larger ones shine)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 0.0 if dusk or stripes else 3.2 if grey else 3.6, math.radians(1.5)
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


def put(scene, kind, size="", level="close", colour="", state="OFF", at=(0, 0, 0), old="", grey=False, stripes=False, keep="", **more):
    """The van in the scene -> its object. ``old`` = a design of round 1 in its place; ``grey`` = all of it in one mid grey, the panes dark."""
    import bpy
    from fresing_render.blender import lamps as L, vehicles as B
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import bake
    sp = V.new("van", design=old, dirt=0.0, seed=3) if old else spec_of(kind, size)
    m = V.design_of(sp).make(sp, "light" if level == "light" else "near") if old else made(kind, size, level, keep, **more)
    a, names = bake._arrays(m.parts, m, {})
    me = B._mesh(f"{old or kind} {size} {level}", a, names, m.lamps)
    ob = bpy.data.objects.new(me.name, me)
    scene.collection.objects.link(ob)
    ob.location = at
    one, _, two = (colour or V.design_of(sp).colour).partition("/")                                       # "RAL 9016/RAL 6027" = above and below the waist
    sp["paint"] = {**sp["paint"], "scheme": "line" if two else "one", "c1": one, **({"c2": two, "c3": one} if two else {})}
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
    elif stripes:                                                                                    # the paint as a mirror
        g = bpy.data.materials.new("mirror")
        g.use_nodes = True
        b = next(x for x in g.node_tree.nodes if x.bl_idname == "ShaderNodeBsdfPrincipled")
        b.inputs["Base Color"].default_value, b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = (.8, .8, .8, 1), 1.0, .06
        for i, s in enumerate(me.materials):
            if s and s.name.removeprefix("FR vehicle ") in ("body", "bumper_black"):
                me.materials[i] = g
    else:
        L.add(scene, ob, state, lights=state != "OFF")
        for o in scene.objects:                                                                      # what an unlit lamp's glow is drawn on: its edges cross the panes behind as thin dark lines
            o.hide_render = o.hide_render or state == "OFF" and o.name.startswith("FR lamp glow")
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
    p.add_argument("kind", nargs="?", default="large")
    p.add_argument("--size", default="", help="what it is: 'l4 high', 'l3 low crew', 'chassis twin body=box'")
    p.add_argument("--shots", default="")
    p.add_argument("--cam", action="append", default=[])
    p.add_argument("--out", required=True)
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--level", default="close")
    p.add_argument("--old", default="")
    p.add_argument("--dusk", action="store_true")
    p.add_argument("--grey", action="store_true")
    p.add_argument("--stripes", action="store_true", help="the paint a mirror under a striped sky")
    p.add_argument("--keep", default="", help="a folder where the made van stays until its code changes")
    p.add_argument("--colour", default="")
    p.add_argument("--tag", default="")
    p.add_argument("--row", default="", help="several side by side, each with its level: 'l4 high:near,l3 low:light'")
    p.add_argument("--apart", type=float, default=2.9)
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    t = time.time()
    scene = ready(a.samples)
    cam, sun = stage(scene, a.dusk, a.grey, a.stripes)
    if a.row:                                                                                        # several sizes or levels side by side: "long:close@-3.2,medium:near"
        y = 0.0
        for q in a.row.split(","):
            size, _, level = q.partition(":")
            put(scene, a.kind, size, level or a.level, a.colour, "OFF", (0, -y, 0), grey=a.grey, stripes=a.stripes, keep=a.keep)
            y += a.apart
    else:
        put(scene, a.kind, a.size, a.level, a.colour, "DRIVING" if a.dusk else "OFF", old=a.old, grey=a.grey, stripes=a.stripes, keep=a.keep)
    print("ready", round(time.time() - t, 1), "s", flush=True)
    stem = "_".join(q for q in (a.old or a.kind, a.size.replace(" ", "_").replace("=", "-"), "" if a.level == "close" else a.level, "dusk" if a.dusk else "", "grey" if a.grey else "", "stripes" if a.stripes else "", a.tag) if q)
    for n, at, to, lens, shape in [(n, *shots(a.kind)[n]) for n in a.shots.split(",") if n] + [(f"cam{i}", *cam_text(c)) for i, c in enumerate(a.cam)]:
        t = time.time()
        f = os.path.join(a.out, f"{stem}_{n}.jpg")
        shoot(scene, cam, sun, f, at, to, lens, shape, a.width, *((.55, 62) if a.grey else ()))
        print(f, round(time.time() - t, 1), "s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
