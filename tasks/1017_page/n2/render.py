"""Run from the root with the project's bpy Python. Name groups to repeat."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2]), str(HERE.parent/"c1"), str(HERE.parents[1]/"1017/n2")]
from pictures import material, cab_sheet, _new_mesh
from measure import CASES, setup
from fresing_render.core.vehicles import cab_room as room, looks, modular, parts, spec, truck_frame
from fresing_render.core.vehicles.cab_inside._furniture import Furniture

GROUPS = {"bed": "Lower beds", "upper": "Upper beds", "curtain": "Curtains and pelmets",
          "locker": "Lockers", "table": "Tables", "cold": "Cold storage", "roof": "Roof linings"}


def shoot(ps, path, eye, target, inside=False, lens=15):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    material.cache_clear()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 6 if inside else 4
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 960, 600, 100 if inside else 65
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 91
    scene.render.filepath = str(path)
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.color = (.58, .69, .81) if inside else (.32, .36, .41)
    starts = np.cumsum([0]+[len(q.V) for q in ps])
    points = np.concatenate([q.V for q in ps])
    mesh = _new_mesh("Cab", points, np.concatenate([q.N for q in ps]),
                     np.concatenate([q.T+k for q, k in zip(ps, starts)]))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
    tags = [q.mat for q in ps]
    keys = list(dict.fromkeys(tags))
    mesh.materials.clear()  # _new_mesh reserves material slot zero.
    for k in keys:
        mesh.materials.append(material(k, "comfort", False))
    mesh.polygons.foreach_set("material_index", np.repeat([keys.index(tag) for tag in tags], [len(q.T) for q in ps]).astype("i4"))
    scene.collection.objects.link(bpy.data.objects.new("Cab", mesh))
    data = bpy.data.cameras.new("Lens")
    cam = bpy.data.objects.new("Camera", data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cab_sheet.aim(cam, eye, target, lens)
    data.clip_start = .016
    if not inside:
        local = (points-eye) @ np.asarray(cam.matrix_world.to_3x3())
        data.type = "ORTHO"
        data.ortho_scale = 2.19*np.max(np.abs(local[:, :2]*(1, 1.6)))
        cam.location += (eye-target).normalized()*(local[:, 2].max()+.50)
        scene.view_settings.exposure = -.25 if path.stem in ("curtain_pair", "curtain_wings") else -.74

    for pos, power, colour in [(eye, 13 if inside else 8, (1., .94, .88)),
                                (target+Vector((.47, -.57, .81)), 34, (.72, .84, 1.)),
                                (target+Vector((-.38, .56, .63)), 39, (1., .88, .76))]:
        lamp = bpy.data.lights.new("Softbox", "AREA")
        lamp.energy, lamp.color, lamp.size = power, colour, .76
        ob = bpy.data.objects.new("Fill", lamp)
        scene.collection.objects.link(ob)
        ob.location = pos
        ob.rotation_euler = (target-pos).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.render.render(write_still=True)


def sheet(group, name, folder):
    modules = [m for m in room.SHELF.list("inner") if isinstance(m, Furniture) and m.id.startswith(group+"_")]
    page = Image.new("RGB", (1280, 100+450*((len(modules)+1)//2)), "#f2f1ed")
    pen = ImageDraw.Draw(page)
    pen.text((22, 24), name, "#162a37", font=ImageFont.truetype("DejaVuSans-Bold.ttf", 37))
    pen.text((1032, 36), "FULL   /   50 CM", "#396068", font=ImageFont.truetype("DejaVuSans-Bold.ttf", 23))
    for i, m in enumerate(modules):
        kind, size = {"upper_shelf": ("long_round", "extra_high"), "curtain_scallop": ("electric", "high"),
                      "curtain_band": ("long_round", "high")}.get(m.id, ("long_square", "high"))
        sts, no = room.filled(room.room(kind, size), {m.slot: m.id})
        assert not no, no
        st = next(s for s in sts if s.part.id == m.id)
        model = m.make(st.v.at("full", True))
        pose = {"bed_split": {"head": .56}, "bed_slide": {"extension": 1., "insert": 1.},
                "locker_pair": {"right": .55}, "locker_flap": {"flap": .38},
                "table_slide": {"slide": .46}, "table_fold": {"leaf": .57}, "cold_chest": {"lid": .34}}.get(m.id, {})
        ps = parts.opened(model.parts, model.doors, pose)
        points = np.concatenate([p.V for p in ps])
        target = Vector((points.max(0)+points.min(0))/2)
        direction = {"roof": (.42, -.14, -1), "curtain": (1, -.13, -.19), "table": (-.86, -.45, .54),
                     "bed": (.85, .3, .72), "upper": (1, .24, .52), "cold": (.88, -.34, .68)}.get(group, (1, .24, .34))
        if m.id in ("curtain_pair", "curtain_wings"):
            direction = (.49, -1, .21)
        if m.id in ("table_board", "table_bridge", "table_fold"):
            direction = (1, .32, .20 if m.id == "table_bridge" else .38)
        if m.slot == "in_lockers_front":
            direction = (-1, -.18, .24)
        if m.id in ("locker_wardrobe", "cold_twin", "cold_upright", "table_dinette"):
            direction = (1, -.28, .12)
        if m.id in ("cold_twin", "cold_upright"):
            direction = (.47, 1, .20)
        eye = target+Vector(direction).normalized()*.5
        path = folder/(m.id+".jpg")
        shoot(ps, path, eye, target)
        x, y = 12+632*(i % 2), 86+450*(i//2)
        page.paste(Image.open(path), (x, y))
        pen.text((x+7, y+398), f"{i+1:02}    {m.label}", "#182f3a", font=ImageFont.truetype("DejaVuSans.ttf", 24))
    page.save(HERE/(group+".jpg"), quality=86, optimize=True)


def cabs():
    for index, case in enumerate(CASES, 1):
        if sys.argv[1:] and "cabs" not in sys.argv and f"cab{index:02}" not in sys.argv:
            continue
        r, choices = setup(case)
        kind, size, hand, ids = case
        sp = spec.new("truck", design="truck_"+kind, cab=size, seed=3, quality="full",
                      drive="right" if hand == "right" else "standard", cab_set="comfort", **choices)
        lay = truck_frame.FRAME.layout(sp)
        assert not lay.inner[1], lay.inner[1]
        assert set(ids.split()) <= {s.part.id for s in lay.inner[0]}
        pieces = [p for p in modular.pieces_at(lay, "full") if p.kind in ("cab", "cab_part", "inside", "behind")]
        base = next(p for p in pieces if p.kind == "cab")
        cab = modular.joined(pieces, [], "full", True, truck_frame.BUDGET)
        ps = [q.moved(t=-np.array(base.at)) for q in cab.parts if q.mat not in looks.GLASS]
        eye = Vector((r.dash-.084, 0, r.floor+1.12))
        target = Vector((r.back+.16, 0, r.floor+.91))
        shoot(ps, HERE/f"cab{index:02}.jpg", eye, target, True, 13.)
        if index in (1, 2, 7):
            shoot(ps, HERE/f"eye{index:02}.jpg", Vector(r.eye), Vector((r.dash, .24*r.hand, r.dash_top+.22)), True, 13.)


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        for group, name in GROUPS.items():
            if not sys.argv[1:] or group in sys.argv:
                sheet(group, name, Path(work))
    if not sys.argv[1:] or any(arg.startswith("cab") for arg in sys.argv[1:]):
        cabs()
