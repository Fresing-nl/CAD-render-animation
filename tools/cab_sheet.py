"""Pictures of the truck cabs (task 0883b), each cab standing on its truck, and the page the owner ticks.

    ~/venv/bin/python tools/cab_sheet.py shots long_round --shots front,corner --out /tmp/look --width 640 --samples 12      (a quick look)
    ~/venv/bin/python tools/cab_sheet.py shots long_round --cam "6.1,-3.9,1.6 0.6,0,1.75 50" --out /tmp/look               (from any place: at, aim, mm)
    ~/venv/bin/python tools/cab_sheet.py page --out tasks/0883_page/b                                                      (all of its pictures and the page)

About 7 s a cab and 6 – 15 s a picture on 4 cores.
"""
from __future__ import annotations

import argparse
import dataclasses
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
# a shot: the camera's place, what it looks at, lens in mm, picture's height by its width
SHOTS = {
    "doorway": ((-1.7, 3.7, 1.75), (.75, 1.2, 1.55), 45, .75), "lid": ((4.2, 2.2, 1.8), (1.2, 0, 1.4), 42, .75),
    "corner": ((6.9, -4.7, 1.65), (.15, 0, 1.78), 50, .80), "front": ((13.0, 0, 1.75), (0, 0, 1.80), 85, 1.0), "side": ((.1, -13.5, 1.75), (.1, 0, 1.80), 85, 1.0),
    "rear": ((-6.6, -5.2, 2.5), (-.35, 0, 1.85), 50, .80), "door": ((1.9, -4.3, 1.75), (.62, -1.1, 1.62), 50, .80), "lamp": ((3.7, -2.0, 1.35), (1.42, -.72, .98), 50, .66),
    "under": ((-2.7, -2.1, .62), (-.70, -.20, 1.0), 50, .66), "hang": ((-1.9, -1.9, .80), (-.72, -.35, .98), 50, .70), "face": ((4.6, -3.0, 1.5), (1.25, -.25, 1.25), 50, .80),
    "photo": ((11.6, 6.5, 1.45), (-.75, 0, 1.92), 62, .62), "tilted": ((4.9, 6.8, 2.6), (.75, 0, 2.05), 32, .80), "low": ((-2.75, 2.05, .62), (-.66, .30, 1.02), 55, .66), "beside": ((-1.15, 3.4, .98), (-.62, .5, 1.00), 70, .70),
         "backwall": ((-4.6, 2.6, 1.6), (-.7, .1, 1.75), 45, .90), "below": ((3.4, -2.6, .28), (.9, -.3, .55), 40, .60), "photo4": ((11.6, 5.6, 2.55), (-2.0, -.1, 1.45), 62, .45), "whole": ((8.6, -8.2, 1.65), (-1.9, 0, 1.55), 50, .56), "screen": ((4.4, -1.0, 2.0), (1.2, -.25, 2.35), 50, .66)}

# how far a cab's back wall stands before the one the shots "low", "beside" and "backwall" were made for
BACK = {("long_square", "day"): .26, ("town", ""): .60, ("town", "day"): .60, ("town", "long_day"): .28, ("town", "sleeper"): .05, ("town", "crew"): -.70}


def assembled(kind: str, size: str = "", level: str = "close", pose=None, bare=False, choices=(), **more):
    """(parts, lamps, model, the vehicle's text) of a cab on its truck: ``choices`` = the truck's own (body, axles …). ``distant`` stands on Traffic's chassis."""
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import cab_kit, modular, slots, truck_frame as F
    sp = V.new("truck", design="truck_" + kind, dirt=0.0, seed=3)
    if "bonnet" in dict(choices):
        more = {"length": dict(choices)["bonnet"], **more}
    c = cab_kit.cab(kind, size, level, **more)
    size = {"sleeper_low": "sleeper"}.get(size, size)
    sp, _said = V.change_said(sp, **{**({"cab": size} if size else {}), "roof": [], **dict(choices)})
    lay = F.FRAME.layout(sp)
    if set(dict(choices)) & set(slots.SLOTS) and not pose:                          # with another bumper, lamp … (tasks/0903/PARTS-API.md): as the app puts it together (it stands still)
        m = modular.joined([p for p in lay.pieces() if not (bare and p.kind in ("thing", "body"))], lay.axle_list(), level, False, F.BUDGET)
        m.cab = c
        return m.parts, m.lamps, m, sp
    rest = [p for p in lay.pieces() if p.kind != "cab" and not (bare and p.kind in ("thing", "body"))]            # bare: to see what is between cab and frame
    m = modular.joined(rest, lay.axle_list(), "light" if level == "distant" else level, False, F.BUDGET)
    up = (0.0, 0.0, lay.drop)
    mine = [p.moved(t=up) for p in (c.posed(**pose) if pose else c.parts) if not (bare and p.name.startswith(("ARCH REAR", "WHEEL HOUSE", "MUD FLAP", "SIDE FAIRING", "FAIRING")))]
    m.cab = c
    return m.parts + mine, m.lamps + [dataclasses.replace(q, at=(q.at[0], q.at[1], q.at[2] + lay.drop)) for q in c.lamps], m, sp


def put(scene, kind, size="", level="close", colour="", state="OFF", at=(0, 0, 0), pose=None, bare=False, choices=(), **more):
    """The truck in the scene -> its object."""
    import bpy
    from fresing_render.blender import vehicles as B, lamps as L
    from fresing_render.core.vehicles import bake, cab_kit, looks, paint
    parts, lamps, m, sp = assembled(kind, size, level, pose, bare, choices, **more)
    if state is None:                                                                # the grey picture: a clear cover would hide what is behind it
        parts = [p for p in parts if p.mat not in ("clear", "lens_glass")]
    a, names = bake._arrays(parts, m, {})
    me = B._mesh(f"{kind} {size}", a, names, lamps)
    ob = bpy.data.objects.new(me.name, me)
    scene.collection.objects.link(ob)
    ob.location = at
    sp["paint"] = {**sp["paint"], "scheme": "one", "c1": colour or cab_kit.cabs()[kind].colour}
    for k, v in B.numbers(sp).items():
        ob[k] = v
    ob["fr_far"] = 0
    if state is not None:
        L.add(scene, ob, state, lights=state != "OFF")
        if state == "DRIVING":                                                       # (this scene has no clock: as from dusk)
            for k, v in (("low", 1.0), ("pos", 1.0), ("drl", 0.0)):
                ob["fr_lamp_" + k] = v
    return ob


def bare_cab(scene, kind, size="", level="close"):
    """The cab without its truck, for the pictures in one look: made in the time of the cab itself."""
    import bpy
    import numpy as np
    from fresing_render.blender import build
    from fresing_render.core.vehicles import cab_kit
    ps = [p for p in cab_kit.cab(kind, size, level).parts if p.mat not in ("clear", "lens_glass")]
    n = np.cumsum([0] + [len(p.V) for p in ps])
    me = build._new_mesh("cab", *(np.concatenate(q).astype(t) for q, t in (([p.V for p in ps], "f4"), ([p.N for p in ps], "f4"), ([p.T + k for p, k in zip(ps, n)], "i4"))))
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    ob = bpy.data.objects.new("cab", me)
    scene.collection.objects.link(ob)
    return ob


def aim(cam, at, to, lens):
    from mathutils import Matrix, Vector
    at, to = Vector(at), Vector(to)
    cam.data.lens = lens
    cam.matrix_world = Matrix.Translation(at) @ (at - to).to_track_quat("Z", "Y").to_matrix().to_4x4()


def stage(scene, dusk=False, dim=1.0, fill=False):
    """A yard under an open sky, the sun over the camera's shoulder: a horizon to mirror in the panes and the paint."""
    import bpy
    w = bpy.data.worlds.new("yard")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    n = nt.nodes.new
    out, bg, ramp, sep, co = n("ShaderNodeOutputWorld"), n("ShaderNodeBackground"), n("ShaderNodeValToRGB"), n("ShaderNodeSeparateXYZ"), n("ShaderNodeTexCoord")
    noise, mix, add = n("ShaderNodeTexNoise"), n("ShaderNodeMix"), n("ShaderNodeMath")
    nt.links.new(co.outputs["Generated"], sep.inputs[0])
    # the horizon: trees and sheds as an uneven dark band
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 9.0, 3.0
    nt.links.new(co.outputs["Generated"], noise.inputs[0])
    add.operation = "MULTIPLY_ADD"
    nt.links.new(noise.outputs[0], add.inputs[0])
    add.inputs[1].default_value = -.055
    nt.links.new(sep.outputs[2], add.inputs[2])
    nt.links.new(add.outputs[0], ramp.inputs[0])
    e = ramp.color_ramp.elements
    day = [(0, (.13, .14, .12, 1)), (.004, (.17, .18, .16, 1)), (.012, (.86, .90, .96, 1)), (.30, (.50, .68, .95, 1)), (1, (.16, .33, .72, 1))]
    eve = [(0, (.010, .010, .013, 1)), (.004, (.012, .012, .016, 1)), (.012, (.62, .33, .20, 1)), (.18, (.17, .20, .36, 1)), (1, (.02, .035, .10, 1))]
    if dusk:                                                                                # the lamps themselves ask how low the sun stands
        scene["fr_wx_sun_el"], scene["fr_wx_night"] = -5.0, 1.0
    rows = eve if dusk else day
    for i, (p, c) in enumerate(rows):
        q = e[i] if i < 2 else e.new(p)
        q.position, q.color = p, c
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = .55 if dusk else .85 * dim
    nt.links.new(bg.outputs[0], out.inputs[0])
    nt.nodes.remove(mix)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 0.0 if dusk else 3.6 if dim == 1 else 5.5, math.radians(1.5)
    scene.collection.objects.link(sun)
    if fill:                                                                         # some light into the shade between cab and frame
        two = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "SUN"))
        two.data.energy, two.data.angle, two.rotation_euler = 2.2, math.radians(20), (math.radians(-80), 0, math.radians(-38))
        scene.collection.objects.link(two)
    me = bpy.data.meshes.new("floor")
    me.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new("floor")
    m.use_nodes = True
    b = next(q for q in m.node_tree.nodes if q.bl_idname == "ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value = .85
    t, r2, c2 = m.node_tree.nodes.new("ShaderNodeTexNoise"), m.node_tree.nodes.new("ShaderNodeValToRGB"), m.node_tree.nodes.new("ShaderNodeTexCoord")
    t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = .9, 8.0
    r2.color_ramp.elements[0].color, r2.color_ramp.elements[1].color = (.13, .127, .12, 1), (.235, .23, .215, 1)
    m.node_tree.links.new(c2.outputs["Object"], t.inputs[0])
    m.node_tree.links.new(t.outputs[0], r2.inputs[0])
    m.node_tree.links.new(r2.outputs[0], b.inputs["Base Color"])
    me.materials.append(m)
    scene.collection.objects.link(bpy.data.objects.new("floor", me))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.sensor_width, cam.data.clip_end = 36.0, 1000
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam, sun


def ready(samples=24):
    """An empty project that renders with Cycles."""
    import bpy
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    import fresing_render
    fresing_render.register()
    scene = bpy.context.scene
    r = scene.render
    r.engine, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", samples, True
    scene.cycles.transparent_max_bounces = 24
    r.resolution_percentage = 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 90
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = .45
    return scene


def grey(scene, on=True):
    """Everything in one mid-grey (task 0885's test of depth): the pieces must be told apart by their shadows alone."""
    import bpy
    m = bpy.data.materials.get("all grey") or bpy.data.materials.new("all grey")
    b = next(q for q in m.node_tree.nodes if q.bl_idname == "ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.30, .30, .30, 1), .55
    scene.view_layers[0].material_override = m if on else None


def stripes(scene, on=True):
    """Everything mirrors a sky of stripes: they run on without a kink where the surface is even, and wave where it is not."""
    import bpy
    m = bpy.data.materials.get("stripes")
    if m is None:
        m = bpy.data.materials.new("stripes")
        nt = m.node_tree
        nt.nodes.clear()
        n = nt.nodes.new
        out, em, co, sep, add, sin, ramp, mix, geo, dot = (n("ShaderNode" + k) for k in ("OutputMaterial", "Emission", "TexCoord", "SeparateXYZ", "Math", "Math", "ValToRGB", "Mix", "NewGeometry", "VectorMath"))
        L = nt.links.new
        L(co.outputs["Reflection"], sep.inputs[0])
        add.operation = "MULTIPLY_ADD"                                               # (stripes a little askew: upright and lying edges both cut them)
        L(sep.outputs[2], add.inputs[0]), L(sep.outputs[1], add.inputs[2])
        add.inputs[1].default_value = 1.6
        sin.operation = "MULTIPLY"
        L(add.outputs[0], sin.inputs[0])
        sin.inputs[1].default_value = 38.0
        wave = n("ShaderNodeMath")
        wave.operation = "SINE"
        L(sin.outputs[0], wave.inputs[0])
        L(wave.outputs[0], ramp.inputs[0])
        e = ramp.color_ramp.elements
        e[0].position, e[0].color, e[1].position, e[1].color = .0, (.03, .03, .03, 1), .06, (.75, .75, .75, 1)
        dot.operation = "DOT_PRODUCT"                                                # darker towards the edge of what one sees, so that pieces are told apart
        L(geo.outputs["Normal"], dot.inputs[0]), L(geo.outputs["Incoming"], dot.inputs[1])
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs[0].default_value = .7
        L(ramp.outputs[0], mix.inputs[6]), L(dot.outputs["Value"], mix.inputs[7])
        L(mix.outputs[2], em.inputs[0]), L(em.outputs[0], out.inputs[0])
    scene.view_layers[0].material_override = m if on else None


# all round from about 1.5 m: (what, camera, aim, lens)
ROUND = [("nose", (3.1, 0, 1.45), (1.4, 0, 1.45), 24), ("face", (2.85, 1.0, 1.55), (1.4, .55, 1.55), 26), ("lamp", (2.7, 1.55, 1.0), (1.35, .85, .95), 32), ("hatch", (2.75, .75, 1.9), (1.45, .55, 1.65), 32),
         ("corner", (2.45, 2.35, 1.5), (1.15, 1.05, 1.45), 28), ("screen", (2.7, 1.6, 2.7), (1.0, .7, 2.6), 26), ("door", (.75, 2.75, 1.6), (.45, 1.2, 1.7), 22), ("low", (1.0, 2.5, .75), (.75, 1.1, .95), 28),
         ("behind", (-.9, 2.8, 1.9), (-.35, 1.1, 2.0), 22), ("rear", (-2.4, 1.6, 2.3), (-.7, .2, 2.3), 22), ("roof", (1.9, 2.2, 4.2), (.2, .2, 3.1), 26), ("top", (2.7, .9, 3.4), (.9, .1, 2.95), 28)]


def round_about(scene, cam, sun, stem, places, width, looks=("grey", "stripes")):
    """Each place in grey and under stripes, side by side on sheets of four places."""
    from PIL import Image
    paths = []
    for n, at, to, lens in places:
        for look in looks:
            stripes(scene, False), (stripes if look == "stripes" else grey)(scene)
            scene.cycles.samples = 6 if look == "stripes" else 12
            f = f"{stem}_{n}_{look}.jpg"
            shoot(scene, cam, sun, f, at, to, lens, .75, width, look == "grey")
            paths.append(f)
    for k in range(0, len(paths), 4 * len(looks)):
        im = [Image.open(f) for f in paths[k:k + 4 * len(looks)]]
        w, h = im[0].size
        out = Image.new("RGB", (w * 2 * len(looks), h * 2))
        for i, q in enumerate(im):
            out.paste(q, (w * (i % (2 * len(looks))), h * (i // (2 * len(looks)))))
        out.save(f"{stem}_round{k // (4 * len(looks)) + 1}.jpg", quality=88)


def shoot(scene, cam, sun, path, at, to, lens, shape, width, low=False):
    import bpy
    from mathutils import Matrix, Vector
    aim(cam, at, to, lens)
    side = (Vector((at[0], at[1], 0)) - Vector((to[0], to[1], 0))).normalized()
    sun.matrix_world = (Matrix.Rotation(math.radians(62 if low else 42), 3, "Z") @ side + Vector((0, 0, .62 if low else .95))).to_track_quat("Z", "Y").to_matrix().to_4x4()
    r = scene.render
    r.resolution_x, r.resolution_y = width, round(width * shape)
    r.filepath = path
    bpy.ops.render.render(write_still=True)


def film(scene, cam, sun, kind, size, what, out, wide=False):
    """The truck as a film of 1920 x 1080 shows it from far away (40 degree lens), enlarged so its size on the page is the same: ``what`` = ``light:25,light:60,distant:70``. ``wide`` = the same shape from close by instead."""
    import bpy
    from PIL import Image
    ob, last = None, None
    for q in what.split(","):
        level, d = q.split(":")
        d = float(d)
        if level != last:
            if ob:
                bpy.data.objects.remove(ob)
            ob, last = put(scene, kind, size, level), level
        a, w = math.radians(-34), 420
        n = w if wide else 340
        lens = 36 / (2 * math.tan(math.radians(20))) * 1920 / n * (d / 9.0 if wide else 1)
        f = os.path.join(out, f"{kind}_film_{'near_by' if wide else 'after'}_{int(d)}.jpg")
        shoot(scene, cam, sun, f, (d * math.cos(a), d * math.sin(a), 2.0), (0, 0, 1.75), lens, 1.0, n)
        if not wide:
            c = int(n / 2 * 25 / d)
            Image.open(f).convert("RGB").crop((n // 2 - c, n // 2 - c, n // 2 + c, n // 2 + c)).resize((w, w), Image.NEAREST).save(f, quality=90)


def cam_text(t):
    at, to, *lens = t.split()
    lens = lens or ["50"]
    return tuple(map(float, at.split(","))), tuple(map(float, to.split(","))), float(lens[0]), float(lens[1]) if len(lens) > 1 else .75


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=("shots", "round", "film", "page"))
    p.add_argument("kind", nargs="?", default="long_round")
    p.add_argument("--size", default="")
    p.add_argument("--shots", default="")
    p.add_argument("--cam", action="append", default=[])
    p.add_argument("--no-shot", action="store_true", help="only what --cam says")
    p.add_argument("--out", required=True)
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--level", default="close", help="film: light:25,distant:70")
    p.add_argument("--wide", action="store_true", help="film: the same shape from close by")
    p.add_argument("--grey", action="store_true", help="one mid-grey, a low sun from the side")
    p.add_argument("--bare", action="store_true", help="without skirts, tanks and catwalk")
    p.add_argument("--pose", default="", help="tilt=1,hatch=1,up=.05,nod=2,lean=1")
    p.add_argument("--dusk", action="store_true")
    p.add_argument("--colour", default="")
    p.add_argument("--with", dest="more", nargs="*", default=[], metavar="CHOICE=VALUE", help="of the cab: mirrors=camera, open_doors=door_fl")
    p.add_argument("--choice", nargs="*", default=[], metavar="CHOICE=VALUE", help="of the truck, as in the app: axles=8x4 body=flat")
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    if a.what == "page":
        import cab_page
        return cab_page.make(a.out, a.width, a.samples)
    t = time.time()
    scene = ready(a.samples)
    cam, sun = stage(scene, a.dusk, .42 if a.grey else 1.0, a.bare)
    if a.what == "round":
        bare_cab(scene, a.kind, a.size, a.level)
        round_about(scene, cam, sun, os.path.join(a.out, "_".join(q for q in (a.kind, a.size, a.level) if q)), [q for q in ROUND if not a.shots or q[0] in a.shots.split(",")], a.width)
        print(round(time.time() - t, 1), "s", flush=True)
        return 0
    if a.what == "film":
        film(scene, cam, sun, a.kind, a.size, a.level, a.out, a.wide)
        return 0
    pose = {k: float(v) for k, v in (q.split("=") for q in a.pose.split(","))} if a.pose else None
    grey(scene, a.grey)
    put(scene, a.kind, a.size, a.level, a.colour, None if a.grey else "DRIVING" if a.dusk else "OFF", pose=pose, bare=a.bare,
        choices={k: __import__("json").loads(v) if v[:1] == "[" else v for k, v in (w.split("=", 1) for w in a.choice)}, **{k: tuple(v.split(",")) if k == "open_doors" else v for k, v in (w.split("=", 1) for w in a.more)})
    print("ready", round(time.time() - t, 1), "s", flush=True)
    todo = [(n, *SHOTS[n]) for n in ("" if a.no_shot else a.shots or ("" if a.cam else "corner")).split(",") if n] + [(f"cam{i}", *cam_text(c)) for i, c in enumerate(a.cam)]
    for n, at, to, lens, shape in todo:
        if a.kind != "long_round" and n in ("low", "beside", "backwall"):              # its back wall stands elsewhere
            dx = .42 if a.kind == "site" else BACK.get((a.kind, a.size), 0.0)
            at, to = ((q[0] + dx, *q[1:]) for q in (at, to))
        t = time.time()
        f = os.path.join(a.out, f"{a.kind}{'_' + a.size if a.size else ''}{'_dusk' if a.dusk else ''}{'_grey' if a.grey else ''}{'_pose' if a.pose else ''}{'_' + a.level if a.level != 'close' else ''}_{n}.jpg")
        shoot(scene, cam, sun, f, at, to, lens, shape, a.width, a.grey)
        print(f, round(time.time() - t, 1), "s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
