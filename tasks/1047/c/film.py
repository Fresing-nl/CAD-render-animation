"""Blender Python, film.py WORK fish|animals|pile|cable [all]. Metres, generic geometry only."""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fresing_render.blender import life
from fresing_render.core import life as L
from fresing_render.core.life_marine import Habitat

work, shot = Path(sys.argv[1]).resolve(), sys.argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = 8
sc.cycles.use_denoising = False
sc.cycles.max_bounces = 2
sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 960, 540, 100
sc.render.fps, sc.frame_end = 24, 240
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 94
sc.world = bpy.data.worlds.new("Water")
sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.017, .085, .092, 1.)
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = .34


def aim(ob, target):
    ob.rotation_euler = (Vector(target)-ob.location).to_track_quat('-Z', 'Y').to_euler()


def camera(eye, target, lens):
    bpy.ops.object.camera_add(location=eye)
    sc.camera = bpy.context.object
    sc.camera.data.lens = lens
    aim(sc.camera, target)


def sun():
    bpy.ops.object.light_add(type="SUN", location=(2, -3, 5))
    ob = bpy.context.object
    ob.data.energy, ob.data.angle = 4., .35
    ob.data.color = (.76, .94, 1)
    aim(ob, (0, 0, 0))
    bpy.ops.object.light_add(type="SUN", location=(-1, 1, 3))
    ob = bpy.context.object
    ob.data.energy, ob.data.angle = 1.8, .26
    ob.data.color = (.48, .9, 1)
    aim(ob, (0, 0, 0))


def render(name, frame=1):
    sc.frame_set(frame)
    sc.render.filepath = str(work/(name+".jpg"))
    bpy.ops.render.render(write_still=True)


def plate(rows):
    camera((0, -1.65, 0), (0, 0, 0), 41)
    for key, x, z, scale, roll in rows:
        kind = L.kinds()[key]
        track = L.Track(np.array([[x, 0, z]]), np.array([[roll, 0, .07]]), np.array([4]), scale)
        life.draw(sc, [L.Batch(kind, False, [track])])
    render(shot)


sun()
if shot == "fish":
    plate([("mackerel", -.31, .245, 1.45, .05), ("pouting", .31, .21, 1.52, .03),
           ("cod", -.31, -.012, 1., 0), ("sprat", .31, -.008, 1.95, .04),
           ("wrasse", -.31, -.248, 1.27, .02), ("plaice", .31, -.235, 1.19, 1.48)])


def texture(name, dark, light, frequency, bump, metal=0.):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = .64
    b.inputs["Metallic"].default_value = metal
    n, link = m.node_tree.nodes.new, m.node_tree.links.new
    def noise(scale):
        no = n("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value = scale
        no.inputs["Detail"].default_value = 4
        link(n("ShaderNodeNewGeometry").outputs["Position"], no.inputs["Vector"])
        return no.outputs[0]
    ramp = n("ShaderNodeValToRGB")
    for e, value, col in zip(ramp.color_ramp.elements, (.32, .67), (dark, light)):
        e.position = value
        e.color = (*col, 1)
    link(noise(frequency), ramp.inputs[0])
    link(ramp.outputs[0], b.inputs["Base Color"])
    grain = n("ShaderNodeBump")
    grain.inputs["Distance"].default_value = bump
    grain.inputs["Strength"].default_value = .52
    link(noise(frequency*8), grain.inputs["Height"])
    link(grain.outputs[0], b.inputs["Normal"])
    return m


def cylinder(at, radius, length, mat, tilt=0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, location=at, radius=radius, depth=length, rotation=(0, tilt, 0))
    ob = bpy.context.object
    ob.data.materials.append(mat)
    bevel = ob.modifiers.new("Edge", 'BEVEL')
    bevel.width, bevel.segments = .004, 3


def stage(pile):
    if pile:
        steel = texture("Pile", (.038, .058, .045), (.26, .275, .145), 2.8, .019, .27)
        joint = texture("Bands", (.044, .049, .045), (.16, .105, .047), 5, .012)
        cylinder((0, 0, 3), .565, 6, steel)
        for z in (.48, .54, 2.57):
            cylinder((0, 0, z), .579, .022, joint)
    else:
        cable = texture("Cable", (.009, .014, .016), (.038, .051, .059), 18, .0014)
        band = texture("Stripe", (.25, .148, .023), (.61, .43, .115), 26, .0016)
        cylinder((0, -.08, .069), .086, 8, cable, np.pi/2)
        for x in (-1.05, -.99, .56, .62):
            cylinder((x, -.08, .069), .087, .016, band, np.pi/2)
    sand = texture("Sand", (.117, .113, .076), (.373, .329, .241), 4.5, .012)
    bpy.ops.mesh.primitive_plane_add(size=150)
    bpy.context.object.data.materials.append(sand)
    stone = texture("Stone", (.053, .052, .042), (.245, .213, .137), 16, .006)
    rng = np.random.default_rng(375)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2)
    pebble = bpy.context.object
    pebble.data.materials.append(stone)
    for i in range(520):
        x, y = rng.uniform((-3, -.9), (3, 5))
        r = rng.uniform(.002, .022) if not pile else rng.uniform(.018, .147)
        if not pile and abs(y-.99) < .35:
            r *= .2
        ob = pebble.copy()
        sc.collection.objects.link(ob)
        ob.scale = (r*1.52, r, r*.76)
        ob.rotation_euler = (rng.random(), rng.random(), x*17)
        ob.location = (x, y, -.21*r)
    bpy.data.objects.remove(pebble, do_unlink=True)


def take(pile):
    sc.render.resolution_x, sc.render.resolution_y = 768, 432
    eye = (0, -5, 1.94) if pile else (0, -1.68, 1.63)
    target = (0, 0, 1.35) if pile else (0, .56, 0)
    camera(eye, target, 34 if pile else 33)
    if "base" in sys.argv:
        stage(pile)
        sc.cycles.samples = 20
        sc.cycles.max_bounces = 2
        render(shot+"-base")
        return
    if "all" not in sys.argv:
        stage(pile)
    w = L.World(240, 24, sea=True, centre=target, eye=np.tile(eye, (240, 1)),
                target=np.tile(target, (240, 1)), water=lambda *args: 6.,
                extra={"mackerel": Habitat(6., 0.)})
    if pile:
        w.boxes.append(L.Box(np.array([-.58, -.58, 0]), np.array([.58, .58, 6]), True))
        batches = L.plan(w, 70, 4, set(L.kinds())-{"mackerel", "pouting", "sprat"})
    else:
        from fresing_render.core.life_marine import plaice
        for x in np.arange(-4, 4, .5):
            w.boxes.append(L.Box(np.array([x, -.17, 0]), np.array([x+.5, .01, .16]), True))
        k = L.kinds()["plaice"]
        tracks = []
        for seed in range(200):
            p = next(plaice("plaice", w, 23, np.random.default_rng(seed)))
            x, y, _ = p.xyz[0]
            if hasattr(p, "cloud") and -.94 < x < -.37 and .75 < y < 1.05 and L.clear(w, p, k.radius*p.scale, 1.5):
                tracks.append(p)
                break
        for seed in range(200):
            p = list(plaice("plaice", w, 23, np.random.default_rng(seed)))[1]
            x, y, _ = p.xyz[0]
            if .26 < x < .88 and .5 < y < 1.2 and L.clear(w, p, k.radius*p.scale, 1.5):
                tracks.append(p)
                break
        assert len(tracks) == 2, tracks
        batches = [L.Batch(k, False, tracks)]
    print([(b.kind.id, len(b.tracks)) for b in batches], flush=True)
    life.draw(sc, batches)
    sc.cycles.samples = 2
    sc.cycles.max_bounces = 1
    if "all" in sys.argv:
        from preview import movie
        movie(sc, work, shot)
    else:
        for i in (0, 106, 154):
            render(f"{shot}-test{i}", i+1)


if shot in ("pile", "cable"):
    take(shot == "pile")
elif shot == "animals":
    plate([("seal", -.151, .177, .623, .35), ("jellyfish", .47, .18, .94, .59),
           ("crab", -.42, -.2, .95, .92), ("starfish", .02, -.22, 1.26, 1.3),
           ("weed", .43, -.35, .76, .12)])
