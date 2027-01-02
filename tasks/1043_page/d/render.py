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


def draw(name, pieces, eye, aim, weather='noon', lens=30, trees=()):
    scene = bpy.context.scene
    for ob in list(scene.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    s = scene.fresing
    s.background = 'SKY'
    s.sky_weather = 'OVERCAST' if weather == 'grey' else 'SUN'
    s.sun_elevation = 18 if weather == 'morning' else 55
    s.light_rotation = 275 if name.startswith('eye') else 128
    s.floor = 'NONE'
    world.apply(scene, s)
    # The stock flat meadow would fill a cut below zero. Supply the actual banks.
    for ob in scene.objects:
        if ob.type == 'MESH':
            ob.hide_render = True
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
    if trees:
        list(maker_world_parts._plants(scene.collection, trees))
    cam = scene.camera = bpy.data.objects.new('Eye', bpy.data.cameras.new('Eye'))
    scene.collection.objects.link(cam)
    cam.location = eye
    cam.rotation_euler = (Vector(aim)-Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    scene.view_settings.exposure = 1.8 if name.startswith('swingring') else 0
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
        for x in range(5, 49, 8):
            banks.plane_tree(land, x+rng.uniform(-2, 2), sign*(edge+rng.uniform(.9, 3.2)), rim-.04, rng, True)
            details.house(land, x+1, sign*(edge+7), rim, True)
    draw(name, [*p.pieces, land], (1, 2.85, 1.65), (7.4, 6.38, 1.12),
         ('noon', 'morning', 'grey')[i % 3], 32)


def lock(name):
    kind, _, phase = name.partition('-')
    layout = kind if kind in ('double', 'staircase', 'incline', 'lift') else 'single'
    gate = kind if kind in ('guillotine', 'sector', 'rolling') else 'mitre'
    item = dict(kind='lock', id='L', s=100, layout=layout, gate=gate, size='barge',
                setup=2, length=25, slider=int(phase or 50), drop=5 if layout != 'single' else 1.8,
                ponds=2 if kind == 'ponds' else 0)
    p = wb.build('c', [(0, 0), (200, 0)], {'width': 14, 'bank':'brick'},
                 items=[item], style='narrow', detail='near')
    land = mesh.Mesh('Meadow')
    rng = random.Random(72)
    for sign in (-1, 1):
        # Continue each outer turf line into the surrounding field.
        wall = next(m for m in p.pieces if m.name == 'L/bank')
        edges = []
        for f, look in zip(wall.faces, wall.looks):
            if look != 'stone':
                continue
            left, right = sorted(wall.vertices[list(f[:2])], key=lambda pt: pt[0])
            if left[1]*sign > 0 and left[0] < right[0]:
                edges.append((left, right))
        far = 7+2.06+(1.6 if sign > 0 else 0)
        edges.extend([((0,sign*far,.46),(p.reaches[0][1],sign*far,.46)),
                      ((p.reaches[-1][0],sign*far,.46-item['drop']), (200,sign*far,.46-item['drop']))])
        def field(u):
            return .43-item['drop']*min(1.,max(0.,(u-62)/76))
        for (u,y,h),(v,yy,k) in edges:
            land.face('grass', (u,y,h), (v,yy,k), (v,sign*22,field(v)), (u,sign*22,field(u)))
            land.face('grass', (u,sign*22,field(u)), (v,sign*22,field(v)),
                      (v,sign*260,field(v)), (u,sign*260,field(u)))
            if v < 200:
                land.face('stone', (v,yy,k), (v,sign*22,field(v)), (v,yy,-10))
        for i in range(8):
            x = 56+13*i+rng.uniform(-3,3)
            h = field(x)
            banks.plane_tree(land, x, sign*rng.uniform(18, 35), h-.23, rng, True)
        land.box('grass', 100, sign*47, -11, 240, 154, 3)
    for x,h in ((-100,.43), (300,.43-item['drop'])):
        land.box('grass', x, 0, -11, 200, 520, 11+h)
    if kind == 'eye':
        eye, target, lens = (79, -.7, 1.63), (88, 1, .32), 31
    elif kind == 'above':
        eye, target, lens = (100, 0, 65), (100, 0, 0), 35
    elif kind in ('guillotine', 'sector', 'rolling'):
        eye, target, lens = (76, -6.4, 5), (88, 0, 1), 32
    elif kind == 'staircase':
        eye, target, lens = (158, -65, 53), (100, 0, -2), 40
    elif kind == 'lift':
        eye, target, lens = (63, -32, 29), (100, 0, 3), 36
    elif kind == 'incline':
        eye, target, lens = (122, -50, 38), (100, 0, -2), 38
    else:
        eye, target, lens = (78, -31, 30), (100, 0, -1), 32
    draw(name, [*p.pieces, land], eye, target,
         'grey' if kind in ('double', 'sector') else 'morning' if kind == 'rolling' else 'noon', lens)


WORKS = ('swing_bridge', 'lift_bridge', 'aqueduct', 'basin', 'marina', 'boathouse',
         'pump', 'siphon', 'weir', 'culvert', 'sluice')


def work(name):
    kind, _, setting = name.partition('-')
    n = int(setting or 2)
    item = dict(kind=kind, id='site', s=45, slider=35, setup=n, drop=1.3)
    p = wb.build('c', [(0, 0), (90, 0)], {'width': 10, 'bank':'sheet'},
                 items=[item], style='town', detail='near')
    land = mesh.Mesh('Meadow')
    rng = random.Random(72)
    for sign in (-1, 1):
        for start, end, hi, lo in p.reaches:
            if kind == 'aqueduct' and start and end < 90:
                continue
            edge = 9.56
            if start and end < 90:
                edge = 6.2 if sign < 0 else (7+(5+2*n if kind == 'boathouse' else 7+4*n))
                if kind == 'weir':
                    edge = 5.36
            land.face('grass', (start,sign*edge,hi+1.4), (end,sign*edge,lo+1.4),
                      (end,sign*130,lo+1.4), (start,sign*130,hi+1.4))
        for i in range(6):
            x = 14+12*i+rng.uniform(-2,2)
            banks.plane_tree(land, x, sign*rng.uniform(29, 42), p.level(x)+1.2, rng, True)
    low = -10 if kind == 'aqueduct' else -3
    land.box('grass', 45, 0, low-1, 190, 160, 1)
    eye, aim = (24,-17,13), (45,0,2.4)
    if kind in ('marina', 'basin'):
        eye, aim = (31,-24,24), (45,8,0)
    if kind == 'boathouse':
        eye, aim = (39,-4,2.8), (45,7,1.9)
    if kind in ('pump','siphon'):
        eye, aim = (37,-1,3.8), (45,6,2.35)
    if kind in ('weir','sluice','culvert'):
        eye, aim = (58,-3,2.4), (45,0,.4)
    if kind == 'aqueduct':
        eye, aim = (51,-36,-1), (45,0,-3)
    draw(name, [*p.pieces, land], eye, aim, 'grey' if kind == 'pump' else 'noon', 34)


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    for name in sys.argv[1:] or (*BANKS, *WORKS, 'eye', 'above', 'staircase', 'double',
                                  'lift', 'incline', 'ponds', 'rolling', 'sector', 'guillotine',
                                  'lock-0', 'lock-50', 'lock-100'):
        if name in BANKS:
            bank(name)
        elif name.split('-')[0] in WORKS:
            work(name)
        else:
            lock(name)
    fresing_render.unregister()
