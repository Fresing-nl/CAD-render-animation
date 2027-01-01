"""1017t review rig. Run with the project's bpy Python from the repository root.
    python tasks/1017_page/t/render.py /path/to/working-directory before
    python tasks/1017_page/t/render.py /path/to/working-directory after [oak ...]
The old shader is read from git, without switching the checkout.
"""
from pathlib import Path
import subprocess
import sys
import time
import types

import bpy
import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from fresing_render.blender.lamps import _N
from fresing_render.core.vehicles.looks import cab_materials as cab, cab_surface

KEYS = [key[4:] for key, m in cab.BOOK.items() if m.family in {"wood", "felt", "velour", "suede"}
        or m.kind in {"grip", "cut_pile"}]


def original():
    old = types.ModuleType(cab_surface.__name__)
    old.__package__ = cab_surface.__package__
    src = subprocess.check_output(["git", "show", "71b8e7fe8:fresing_render/core/vehicles/looks/cab_surface.py"])
    exec(compile(src, "1017l", "exec"), old.__dict__)
    return old


def studio(samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = s.cycles.use_denoising = False
    s.cycles.max_bounces = 1
    s.render.use_persistent_data = True
    s.render.threads_mode, s.render.threads = "FIXED", 4
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.world = bpy.data.worlds.new("Fill")
    s.world.color = (.47, .51, .58)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Lens"))
    cam.data.clip_start, cam.data.lens = .001, 54
    s.collection.objects.link(cam)
    s.camera = cam
    for angle, power, size, colour in [
        ((.55, -.95, .15), 4.5, .15, (1., .94, .84)),
        ((-.88, .04, 0), 1.1, .32, (.87, .92, 1.))
    ]:
        sun = bpy.data.lights.new("Softbox", "SUN")
        sun.energy, sun.angle, sun.color = power, size, colour
        lamp = bpy.data.objects.new("Lamp", sun)
        lamp.rotation_euler = angle
        s.collection.objects.link(lamp)
    return s


def finish(key, module, mm_px):
    mat = bpy.data.materials.new(key)
    mat.node_tree.nodes.clear()
    b = _N(mat.node_tree)
    shader = module.shader(b, cab.Choice("cab_" + key), footprint=mm_px, sliders=[(0.,)*3]*3)
    b.put(b.new("ShaderNodeOutputMaterial").inputs[0], shader)
    return mat


def roll(s, d):
    # Cover follows the arc in its own coordinates over a 9 mm eased return.
    start = d * .062 - .004
    r = .009
    arc = np.linspace(0, np.pi/2, 41)
    edge = [(start+r*np.sin(a), r*(np.cos(a)-1), start+r*a) for a in arc]
    rows = [(-.2, 0, -.2), *edge, (start+r, -.1, start+.091+r*np.pi/2)]
    verts = [(x, y, z) for y, z, u in rows for x in (-.3, .3)]
    cut = [(x+.048, u+.006, .012) for y, z, u in rows for x in (-.3, .3)]
    mesh = bpy.data.meshes.new("Return")
    mesh.from_pydata(verts, [], [(i, i+1, i+3, i+2) for i in range(0, len(verts)-2, 2)])
    mesh.polygons.foreach_set("use_smooth", np.ones(len(rows)-1, bool))
    mesh.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.array(cut, "f").ravel())
    obj = bpy.data.objects.new("Sample", mesh)
    s.collection.objects.link(obj)
    return obj


def render(s, file):
    s.render.filepath = str(file)
    start = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return time.perf_counter()-start


def sheets(folder, stage, keys):
    s = studio(6)
    module = original() if stage == "before" else cab_surface
    s.world.color = (.44, .47, .52)
    s.render.resolution_x, s.render.resolution_y = 1600, 900
    s.render.use_border = s.render.use_crop_to_border = True
    s.render.border_min_x, s.render.border_max_x = .22, .78
    s.render.border_min_y, s.render.border_max_y = .29, .71
    for cm in [30, 10]:
        d = cm / 100
        s.camera.location.z = d
        obj = roll(s, d)
        for key in keys:
            mat = finish(key, module, d*1000/2400)
            obj.data.materials.append(mat)
            elapsed = render(s, folder / f"{stage}-{key}-{cm}.png")
            print("sheet", stage, key, cm, round(elapsed, 3), flush=True)
            obj.data.materials.clear()
            bpy.data.materials.remove(mat)
        bpy.data.objects.remove(obj, do_unlink=True)


def combine(folder, keys):
    for key in keys:
        sheet = Image.new("RGB", (1808, 858), "#171e24")
        draw = ImageDraw.Draw(sheet)
        for j, cm in enumerate([30, 10]):
            for i, stage in enumerate(["before", "after"]):
                x, y = 5+i*902, 8+j*426
                with Image.open(folder / f"{stage}-{key}-{cm}.png") as im:
                    sheet.paste(im, (x, y+36))
                draw.text((x+8, y+3), f"{stage.upper()}    /    {cm} cm", fill="white", font_size=22)
                length = 2400//cm
                draw.text((x+790-length, y+5), "10 mm", fill="white", font_size=19)
                draw.line((x+875-length, y+19, x+875, y+19), "white", 2)
                for k in range(11):
                    pos = x+875-k*length/10
                    draw.line((pos, y+19, pos, y+(7 if k%5 == 0 else 13)), "white", 2)
        out = HERE / (key+".jpg")
        for quality in range(95, 55, -3):
            sheet.save(out, quality=quality, optimize=True)
            if out.stat().st_size < 295000:
                break


if __name__ == "__main__":
    dest, stage, *keys = sys.argv[1:]
    folder = Path(dest).resolve()
    folder.mkdir(exist_ok=True, parents=True)
    sheets(folder, stage, keys or KEYS)
    if stage == "after":
        combine(folder, keys or KEYS)
