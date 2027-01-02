"""Public 10 s studies. Run with the venv Python, film.py WORK shot [all]. Cache only the public stage in WORK."""
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import machine_sheet as stage
from fresing_render.core import life, surroundings
from fresing_render.blender import life as playback, surroundings as env

work, shot = Path(sys.argv[1]).resolve(), sys.argv[2]
work.mkdir(exist_ok=True)
cache = work / (shot + ".blend")
sc = stage.ready(3)
fps = 24
end = 10*fps


def block(name, centre, size, colour, rough=.7):
    bpy.ops.mesh.primitive_cube_add(location=centre, scale=tuple(x/2 for x in size))
    ob = bpy.context.object
    ob.name = name
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = rough
    ob.data.materials.append(m)
    return ob


def quay():
    from fresing_render.core import vehicles as V
    from fresing_render.blender import vehicles
    truck = vehicles.add(sc, V.change(V.new("truck", design="truck_site", seed=3), body="flat"), parts=True, lights=False)
    for frame in range(1, end+1):
        x = -17+5*(frame-1)/fps
        truck.location.x = x
        truck.keyframe_insert("location", frame=frame)
        for obj in truck.children_recursive:
            if "wheel" in obj.get(vehicles.PART, ""):
                obj.rotation_euler.y = x/.51
                obj.keyframe_insert("rotation_euler", frame=frame)
    bpy.data.objects["floor"].location.y = -294
    block("Sea", (0, 100, -1), (600, 200, .3), (.035,.13,.18), .22)
    block("Edge", (0, 5.85, .09), (120, .25, .18), (.43,.39,.33))
    for x in range(-48, 49, 6):
        block("Stripe", (x, -2, .003), (3, .11, .006), (.76,.61,.12))
        for z, r in ((.27,.17),(.56,.23)):
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=.54 if z < .5 else .1, location=(x,5.25,z))
            bpy.context.object.data.materials.append(bpy.data.materials["Stripe"])


def yard():
    import truck_sheet
    truck_sheet.put(sc, truck_sheet.text_of("digger_22t", {}), level="near", at=(3.,0,0))
    for i in range(-8, 8):
        block("Wall", (i*4, 17, 1.45), (3.98,.2,2.9), (.24,.22,.20))
        if i % 4:
            block("Shed", (i*5, 37, 4), (5,8,8), (.23,.29,.31))
    for i in range(5):
        block("Timber", (-6, 8, .15+.31*i), (5,.8,.30), (.32,.21,.115))


def ship():
    bpy.data.objects["floor"].hide_render = True
    layout = surroundings.build("DECK", (12., 6., 4.), "DETAILED", look="REAL")
    for role, shapes in layout.parts.items():
        if shapes:
            env._shapes_object("Public ship " + role, role, shapes, sc.collection, None)
    ocean = block("Water", (0,0,layout.water_level-.2), (1200,1200,.4), (.024,.093,.132), .19)
    tree = ocean.data.materials[0].node_tree
    n, link = tree.nodes.new, tree.links.new
    uv, noise, bump = n("ShaderNodeTexCoord"), n("ShaderNodeTexNoise"), n("ShaderNodeBump")
    noise.inputs["Scale"].default_value = 1050
    bump.inputs["Strength"].default_value = .58
    bump.inputs["Distance"].default_value = .00032
    link(uv.outputs["Generated"], noise.inputs[0])
    link(noise.outputs[0], bump.inputs["Height"])
    link(bump.outputs[0], tree.nodes.get("Principled BSDF").inputs["Normal"])


if cache.exists():
    bpy.ops.wm.open_mainfile(filepath=str(cache))
    sc = bpy.context.scene
else:
    cam, sun = stage.stage(sc, dusk=shot == "geese")
    sun.rotation_euler = (math.radians(54), .24, .45)
    if shot == "ship":
        ship()
    elif shot == "quay":
        quay()
    else:
        yard()
    bpy.ops.wm.save_as_mainfile(filepath=str(cache), compress=True)

eye, aim, lens = {
    "ship": ((-87,-96,11), (-27,0,9), 38),
    "quay": ((8,-14,2), (0,3,1.9), 39),
    "yard": ((-3,-13,1.35), (.8,2,2.1), 39),
    "geese": ((-9,-22,1), (1,0,6), 48),
}[shot]
if shot == "ship":
    bpy.data.objects["sun"].rotation_euler = (1.0, -.5, -.8)
    bpy.data.objects["sun"].data.energy = 6
sc.camera.location = eye
sc.camera.rotation_euler = (Vector(aim)-Vector(eye)).to_track_quat("-Z","Y").to_euler()
sc.camera.data.lens = lens
sc.frame_start, sc.frame_end, sc.render.fps = 1, end, fps
sc.render.resolution_x, sc.render.resolution_y = 768, 432
sc.render.use_persistent_data = True
sc.cycles.use_denoising = False
sc.cycles.max_bounces = 2
sc.cycles.use_adaptive_sampling = False
sc.cycles.samples = 4
sc.render.image_settings.quality = 94
w = life.World(end, fps, eye=np.array(eye), target=np.array(aim), wind=(-5, 0))
if shot == "ship":
    w.sea = True
    w.centre, w.extent = (-26, -15, 2), (86, 17, 15)
    w.water = lambda x,y,t: -3.
    w.boxes.append(life.Box(np.array([-67,-10,-5]), np.array([21,10,15]), True))
    only = "gull"
elif shot == "quay":
    w.extra["coast"] = True
    x = -17 + 5*w.t
    lo = np.column_stack((x-8, x*0-1.6, x*0))
    w.boxes.append(life.Box(lo, lo+(10,3.2,4.2), True))
    w.perches = [(np.array([i*1.95, 3.8, 0.]), 0., 1., None) for i in range(-3,4)]
    only = "gull"
else:
    w.extra["outdoors"] = True
    w.boxes.append(life.Box(np.array([0,-2,0]),np.array([11,2,5]), True))
    w.perches = [(np.array([x,y,0.]), heading, room, None) for x,y,heading,room in (
        (-4.65, 3., -.4, 1.), (-3., 4.7, 2.8, 0.), (-1.9, 2.2, -2.6, 1.))]
    only = "crow" if shot == "yard" else "geese"
batches = life.plan(w, 82, 26 if shot == "quay" else 27, set(life.kinds())-{only})
if shot == "ship":
    # Keep whole tracks above the mast in projection, even behind the ship.
    # Aim across the wind on the near side of the bow.
    eye = np.array(eye, float)
    direction = np.array(aim)-eye
    direction /= np.linalg.norm(direction)
    right = np.cross(direction, (0,0,1))
    right /= np.linalg.norm(right)
    up = np.cross(right, direction)
    def in_sky(track):
        ray = track.xyz-eye
        return np.all(ray@up > .097*(ray@direction) + .9)
    for batch in batches:
        batch.tracks[:] = [a for a in batch.tracks if in_sky(a)]
    batches = [b for b in batches if b.tracks]
    kind = life.kinds()["gull"]
    from fresing_render.core.life_birds import beats
    rng = np.random.default_rng(108)
    near = life.Batch(kind, False)
    for i, d in enumerate((37., 46., 55.)):
        time = w.t - (2.1 + 3*i)
        p = eye + d*direction + (time*8.)[:,None]*right + (d*(.155+.026*i) + .56*np.sin(time*1.1))[:,None]*up
        v = np.gradient(p, axis=0)*fps
        v[:,:2] -= w.wind
        rot = np.column_stack((.08*np.sin(time), -v[:,2]/12, np.arctan2(v[:,1],v[:,0])))
        track = life.Track(p, rot, beats(w.t, rng))
        assert life.clear(w,track,.82) and in_sky(track)
        near.tracks.append(track)
    batches.append(near)
print(shot, [(b.kind.id,b.far,len(b.tracks)) for b in batches], flush=True)
if shot != "quay" and "all" in sys.argv:
    # Static scenery rendered once. Render the moving geometry against alpha.
    sc.cycles.samples = 56
    sc.render.filepath = str(work / (shot + "-base.jpg"))
    if not Path(sc.render.filepath).exists():
        bpy.ops.render.render(write_still=True)
    if shot == "yard":
        # Render the contact shadows with the birds in the lower left of the yard.
        sc.render.use_border = sc.render.use_crop_to_border = True
        sc.render.border_min_x, sc.render.border_max_x = 0., .375
        sc.render.border_min_y, sc.render.border_max_y = .125, .375
        sc.cycles.samples = 12
    else:
        for o in sc.objects:
            if o.type == "MESH":
                o.hide_render = True
        sc.render.film_transparent = True
        sc.cycles.samples = 8
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.compression = 5
playback.draw(sc, batches)
for f in (range(1,end+1) if "all" in sys.argv else (1, 86, 155)):
    sc.frame_set(f)
    sc.render.filepath = str(work / (f"{shot}{f:03}." + ("png" if sc.render.image_settings.file_format == "PNG" else "jpg")))
    bpy.ops.render.render(write_still=True)
