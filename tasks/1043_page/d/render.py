"""Run from this checkout with bpy 5.2.3. Give view names on the command line."""
import os
from pathlib import Path
import random
import sys
from types import SimpleNamespace

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
import fresing_render
from fresing_render.blender import maker_world_parts, render, world
from fresing_render.core import waterway_banks as wb
from fresing_render.core.waterway_things import banks, details, mesh

OUT = Path(os.getenv('OUT', HERE))
BANKS = ('brick', 'sheet', 'stone', 'timber', 'concrete', 'gabion', 'reed', 'asphalt')


def draw(name, pieces, eye, aim, weather='noon', lens=30):
    scene = bpy.context.scene
    for ob in list(scene.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    s = scene.fresing
    s.background = 'SKY'
    s.sky_weather = 'OVERCAST' if weather == 'grey' else 'SUN'
    s.sun_elevation = 18 if weather == 'morning' else 55
    s.light_rotation = 212
    world.apply(scene, s)
    render.apply_quality(scene, 'draft', use_gpu=False)
    scene.cycles.samples = int(os.getenv('SAMPLES', 6))
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = int(os.getenv('WIDTH', 800))
    scene.render.resolution_y = int(scene.render.resolution_x*.6)
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 90
    for p in pieces:
        data = SimpleNamespace(name=p.name, vertices=p.vertices, faces=p.faces, finishes=p.looks,
                               attrs={}, kind='canal')
        me = maker_world_parts._mesh(data, None)
        scene.collection.objects.link(bpy.data.objects.new(p.name, me))
    cam = scene.camera = bpy.data.objects.new('Eye', bpy.data.cameras.new('Eye'))
    scene.collection.objects.link(cam)
    cam.location = eye
    cam.rotation_euler = (Vector(aim)-Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    scene.render.filepath = str(OUT/(name+'.jpg'))
    bpy.ops.render.render(write_still=True)


def bank(name):
    i = BANKS.index(name)
    p = wb.build('reach', [(0, 0), (42, 0), (76, 8), (108, 25)],
                 {'bank': name, 'width': 13, 'setup': i % 3+1}, style='town', detail='near')
    rim = p.section.freeboard
    rng = random.Random(13)
    land = mesh.Mesh('Beyond')
    for sign in (-1, 1):
        edge = 6.5+p.section.run+4.56
        land.box('grass', 26, sign*(edge+17), -3, 92, 34, 3+rim-.022)
        for x in range(5, 65, 8):
            banks.plane_tree(land, x, sign*(edge+1.6), rim-.04, rng, True)
            details.house(land, x+1, sign*(edge+7), rim, True)
    draw(name, [*p.pieces, land], (1, 2.85, 1.65), (7.4, 6.38, 1.12),
         ('noon', 'morning', 'grey')[i % 3], 32)


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    for name in sys.argv[1:] or BANKS:
        bank(name)
    fresing_render.unregister()
