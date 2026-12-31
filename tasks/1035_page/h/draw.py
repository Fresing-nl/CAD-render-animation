"""Rebuild the invented review views with the test venv, Blender 5.2.3.
python draw.py output-directory width samples brook gravel lowland veil tail steps curtain grey
Add 'bench' for the timed comparison (same camera, water with and without 0850 effects).
"""
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fresing_render.blender import maker_falls as mf
from fresing_render.core import falls, plant_shapes, river_shape as river


SITES = {"veil": (34, 5, "veil"), "tail": (18, 8, "horse tail"),
         "steps": (13, 12, "steps"), "curtain": (11, 40, "curtain"),
         "grey": (13, 12, "steps"), "bench": (300, 58, "block"),
         "ten": (10, 12, "block")}


def site(view):
    if view in SITES:
        h, w, style = SITES[view]
        x = [-60, 0, .1, max(120, h*2)]
        r = river.build("head", list(zip(x, [0]*4)), [h+.4, h, 0, -.45], tags={"width": w},
                        features=[dict(id="f", xy=(0, 0), tags={"waterway": "waterfall",
                                      "height": h, "waterfall": style})], detail="near",
                        reach={"DIS_AV_CMS": w*1.35}, wind=(1., 1.), seed=7)
        eye = {"veil": ((40, -1.7, 1.65), (2, 0, 15), 21),
               "tail": ((27, 2, 1.65), (2, 0, 7.5), 24),
               "steps": ((22, -9, 8), (3, 0, 6), 25),
               "curtain": ((33, -18, 4), (2, 0, 4), 25),
               "grey": ((17, 12, 17), (2, 0, 5), 29),
               "bench": ((440, 130, 140), (4, 0, 140), 26),
               "ten": ((19, 6, 5), (1, 0, 5), 26)}[view]
    else:
        length, w, grade, q, amp, period, eye = {
            "brook": (110, 4, .041, 2, 3.2, 9, ((15, 5, 1.65), (1, 1, .6), 28)),
            "gravel": (360, 42, .004, 65, 8, 38, ((58, -22, 30), (10, 3, 0), 32)),
            "lowland": (540, 20, .0003, 23, 36, 44, ((40, -45, 136), (-12, 0, 0), 24))}[view]
        x = np.arange(-length/2, length/2+1, 2.)
        p = np.column_stack([x, amp*np.sin(x/period)])
        r = river.build("stream", p, -x*grade, tags={"braided": "yes" if view == "gravel" else "no"},
                        widths=w*(1.+.15*np.cos(x/period*1.8)+.08*np.sin(x*4/period)+.05*np.sin(x*11/period)),
                        reach={"DIS_AV_CMS": q}, detail="near", seed=5)
    return r, eye


def material(name, dark, light, scale, bump=.03, liquid=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, link = m.node_tree.nodes, m.node_tree.links.new
    shader = nodes.get("Principled BSDF")
    pos = nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 6.
    noise.inputs["Roughness"].default_value = .64
    link(pos, noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    for slot, at, rgb in zip(ramp.color_ramp.elements, (.29, .72), (dark, light)):
        slot.position = at
        slot.color = (*rgb, 1.)
    link(noise.outputs[0], ramp.inputs[0])
    link(ramp.outputs[0], shader.inputs["Base Color"])
    texture = nodes.new("ShaderNodeTexNoise")
    texture.inputs["Scale"].default_value = 4. if liquid else scale*7
    texture.inputs["Detail"].default_value = 5.
    link(pos, texture.inputs[0])
    b = nodes.new("ShaderNodeBump")
    link(texture.outputs[0], b.inputs["Height"])
    b.inputs["Distance"].default_value = bump
    link(b.outputs[0], shader.inputs["Normal"])
    shader.inputs["Roughness"].default_value = .64
    if liquid:
        shader.inputs["Roughness"].default_value = .115
        shader.inputs["IOR"].default_value = 1.333
        shader.inputs["Transmission Weight"].default_value = .54
    return m


def show(name, mesh, mat, smooth=True):
    ob = mf._object(bpy.context.scene.collection, "h", name)
    mf._write(ob.data, mesh)
    mf._smooth(ob.data, not smooth)
    if mat:
        ob.data.materials.append(mat)
    return ob


def banks(r, view, stone, land):
    """Continue the two outer edges into a landscape for the camera."""
    rng = np.random.default_rng(42)
    bed = r.meshes["bed"]["V"].reshape(len(r.s), -1, 3)
    cliff = view in SITES
    forest = []
    debris = []
    for side in (-1, 1):
        bank = bed[:, 0 if side < 0 else -1, :]
        extent = 160 if view == "lowland" else 600 if view == "bench" else 70
        dist = np.linspace(0, 1, 74)**1.55 * extent
        x = bank[:, 0, None]+np.zeros_like(dist)
        y = bank[:, 1, None]+side*dist
        noise = falls.fbm(x*.13, y*.12, octaves=5, seed=3)
        if cliff:
            h = SITES[view][0]
            slope = np.clip(bank[:, 2, None]/h, 0, 1)
            strata = falls.fbm(y*.25, bank[:, 2, None]*.35, octaves=4, seed=5)
            x += np.minimum(dist*.56, h*.29)*(noise+.4+strata*.51)*(.57+slope*(1-slope))
            y += side*np.minimum(dist*.55, h*.13)*noise
            z = bank[:, 2, None]+np.minimum(dist, 4.)*(.25+noise*.61)+dist*.17
        else:
            steep = {"brook": .32, "lowland": .035, "gravel": .11}[view]
            z = bank[:, 2, None]+dist*steep+np.minimum(dist, 1.8)*noise*.69
            if view == "brook":
                z += np.maximum(dist-9, 0)*.42
        v = np.stack([x, y, z], axis=2)
        f = falls._grid_faces(*x.shape)
        show("slope", dict(V=v.reshape(-1, 3), F=f[:, ::side]), stone if cliff else land)
        for _ in range(3300 if view != "lowland" else 6000):
            i, j = rng.integers(0, len(x)), rng.integers(1, len(dist))
            if cliff and -1 < x[i, j] < 6 and .1 < z[i, j] < 2:
                size = rng.uniform(.29, 1.15)
                debris.append(dict(kind="boulder", angle=rng.random()*6, radius=size, at=v[i, j]))
            elif (rng.random() < .87 and (not cliff or x[i, j] < -1)
                  and np.cos(x[i, j]*.29) + np.sin(y[i, j]*.52) > -.5):
                forest.append((v[i, j], rng.uniform(1., 6.) if j > 14 else rng.uniform(.12, .57)))
    for k, mesh in river.shapes(debris, "near").items():
        show(k, mesh, stone, False)
    # Reuse the app's trees as linked instances for scale.
    light = material("leaves", (.017, .042, .01), (.14, .23, .046), 2., .08)
    deep = material("pine", (.006, .015, .009), (.048, .11, .047), 1.6, .13)
    for k, buf in enumerate((plant_shapes.spruce(lod="FAR"), plant_shapes.tree(lod="FAR"),
                             plant_shapes.bush(lod="FAR"))):
        mesh = bpy.data.meshes.new("woodland")
        mesh.from_pydata(buf.verts().tolist(), [], buf.f)
        mesh.materials.append(light if k else deep)
        for i, (p, h) in enumerate(forest):
            kind = 2 if h < .9 else int(view != "brook" and i%3 > 0)
            if k != kind or i%4:
                continue
            ob = bpy.data.objects.new("tree", mesh)
            ob.location = p
            ob.rotation_euler.z = rng.uniform(0, 6)
            ob.scale = (h/(1.4 if k == 2 else 8.),)*3
            bpy.context.scene.collection.objects.link(ob)


def scene(view, width, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.resolution_x, sc.render.resolution_y = width, round(width*.625)
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.cycles.max_bounces = 3
    sc.cycles.transparent_max_bounces = 18
    sc.cycles.use_denoising = True
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 89
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.use_nodes = True
    sky = sc.world.node_tree.nodes.new("ShaderNodeTexSky")
    sky.sun_elevation = .57
    sky.sun_rotation = 1.55 if view in SITES else -1.35
    bg = sc.world.node_tree.nodes.get("Background")
    sc.world.node_tree.links.new(sky.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = .26
    sc.view_settings.exposure = -1.35 if view not in SITES else -1.3
    sc.view_settings.look = "AgX - Medium High Contrast"
    r, (eye, target, lens) = site(view)
    bpy.ops.object.camera_add(location=eye)
    sc.camera = bpy.context.object
    sc.camera.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.camera.data.lens = lens
    sc.camera.data.clip_end = 2000.
    stone = mf.look.material("rock")
    land = material("grass", (.009, .014, .004), (.17, .24, .056), .42, .14)
    sand = material("gravel", (.045, .031, .025), (.46, .42, .34), 1.7, .07)
    woody = material("wood", (.032, .012, .006), (.27, .16, .08), 6, .015)
    wet = material("stream", (.012, .048, .04), (.035, .165, .125), .46, .034, True)
    bed = show("bed", r.meshes["bed"], stone if view in SITES or view == "brook" else sand)
    if view == "lowland":
        bed.data.materials.append(land)
        cols = len(r.meshes["bed"]["V"])//len(r.s)
        use_land = np.arange(len(bed.data.polygons)) % (cols-1)
        bed.data.polygons.foreach_set("material_index", ((use_land < 3) | (use_land >= cols-4)).astype("i"))
    for k, m in river.shapes(r.pieces, "near").items():
        show(k, m, woody if k in ("wood", "roots") else stone)
    banks(r, view, stone, land)
    water = show("water", r.meshes["water"], wet)
    effects = []
    for batch in r.points.values():
        for k, m in batch.items():
            kind = "mist" if k == "mist" else "drops"
            ob = show(kind, m, None)
            mf._look(ob, kind, None)
            effects.append(ob)
    sc.frame_set(37)
    if view == "grey":
        clay = bpy.data.materials.new("clay")
        clay.diffuse_color = (.18, .18, .18, 1)
        sc.view_layers[0].material_override = clay
        sc.view_settings.exposure = -1.6
        sky.sun_rotation = -.4
    return sc, water, wet, effects


def render(view, dest, width, samples):
    sc, ob, wet, effects = scene(view, width, samples)
    mat = mf.look.water(wet, "1035h", "moving")
    mf._look(ob, "water", None)
    for active in ([False, True, False, True] if view in ("bench", "ten") else [True]):
        ob.data.materials[0] = mat if active else wet
        ob.modifiers[0].show_render = active
        for p in effects:
            p.hide_render = not active or view == "grey"
        sc.render.filepath = str(dest/(view+("" if active else "-plain")+".jpg"))
        start = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        print("RESULT", view, active, round(time.perf_counter()-start, 3), flush=True)


if __name__ == "__main__":
    folder, size, count, *views = sys.argv[1:]
    for name in views:
        render(name, Path(folder).resolve(), int(size), int(count))
