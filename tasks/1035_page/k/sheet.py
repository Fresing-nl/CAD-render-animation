"""Run with bpy 5.2 from the project root. Optional arguments are 1-based example numbers."""
import math
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import manifold3d as m
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2]), str(HERE.parents[2] / "tests")]
from real_parts_examples import sites
from fresing_render.blender import buildings
from fresing_render.core import real_parts as rp


def link(name, data):
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    return obj


def paint(name, colour):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*colour, 1)
    return mat


def volume(shape, mat):
    src = shape.to_mesh64()
    mesh = bpy.data.meshes.new("Form")
    mesh.from_pydata(src.vert_properties.tolist(), [], src.tri_verts.tolist())
    mesh.materials.append(mat)
    return link("Form", mesh)


def setup():
    global scene, camera
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 3
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 2
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.use_nodes = True
    tree = scene.world.node_tree
    tree.nodes["Background"].inputs[0].default_value = (.58, .77, 1., 1.)
    tree.nodes["Background"].inputs[1].default_value = .73
    sun = link("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.8
    sun.data.angle = .055
    sun.data.color = (1, .84, .68)
    sun.rotation_euler = Vector((-.93, .38, -.87)).to_track_quat('-Z', 'Y').to_euler()
    camera = scene.camera = link("View", bpy.data.cameras.new("View"))
    scene.view_settings.look = 'AgX - Medium High Contrast'


def shot(path, view, size, target, span, high):
    w, h = size
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.cycles.samples = 3 if view == "row" else 4
    a = -.33 if view == "eye" else -.65
    distance = max(span, high*w/h)*1.48
    z = {"eye": 1.65, "30m": 30, "above": distance*1.65, "grey": distance*.59, "row": distance*.49}[view]
    camera.data.lens = 36 if view in ("eye", "row") else 40
    at = Vector((*target, high*.43))
    if view == "above":
        distance *= .58
        camera.data.lens = 55
        at.z = 0
    camera.location = (at.x+distance*math.sin(a), at.y-distance*math.cos(a), z)
    camera.rotation_euler = (at-camera.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def sheet(i, name, rows, tmp):
    setup()
    b = rp.make(*rows)
    plan = m.CrossSection(rows[0]["rings"], m.FillRule.EvenOdd)
    x, y, X, Y = plan.bounds()
    target = (x+X)/2, (y+Y)/2
    span = math.hypot(X-x, Y-y)
    high = float(rows[0]["tags"]["height"])
    grey = paint("Clay", (.63, .61, .56))
    ground = paint("Paving", (.36, .34, .3))
    volume(m.Manifold.cube((1600, 1600, .4)).translate((-800, -800, -.6)), paint("Grass", (.114, .16, .055)))
    volume(plan.offset(3.2).extrude(.34).translate((0, 0, -.35)), ground)
    size = 480, 400
    out = Image.new("RGB", (1464, 460), "#f4f3ef")
    pen = ImageDraw.Draw(out)
    block = volume(plan.extrude(high), grey)
    for j, caption in enumerate(("One block", "Map parts", "With walls and windows")):
        if j == 1:
            block.hide_render = True
            objects = [volume(rp.solid(b, p), grey) for p in b.parts]
        if j == 2:
            for ob in objects:
                ob.hide_render = True
            d = rp.draw(b, "near")
            home = link(name, buildings.mesh(name, d.whole(), d.number))
        shot(tmp, "row", size, target, span, high)
        out.paste(Image.open(tmp), (492*j, 0))
        pen.text((14+492*j, 415), caption, fill="#23323c", font=ImageFont.load_default(size=24))
    out.save(HERE/f"{i:02}.jpg", quality=89)
    if i == 1:
        for v in ("eye", "30m", "above", "grey"):
            if v == "grey":
                for slot in home.material_slots:
                    slot.material = grey
            shot(tmp, v, (1120, 740), target, span, high)
            Image.open(tmp).convert("RGB").save(HERE/(v+".jpg"), quality=90)


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        for index, (title, case) in enumerate(sites(), 1):
            if len(sys.argv) == 1 or str(index) in sys.argv[1:]:
                sheet(index, title, case, Path(work)/"shot.png")
