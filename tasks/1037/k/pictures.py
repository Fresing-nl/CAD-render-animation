"""Reproduce the owner's views from the repository root. No web requests.

Pass a site index (0, 1, 2), an output directory and optionally the months.
The three sites use the same light throughout to isolate the change of season.
"""
import json
from pathlib import Path
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / 'tools')]
import make_test_places as TP
import fresing_render
from fresing_render.blender import make_place as MP, maker_terrain as MT
from fresing_render.core import mapdata, real_place, place_store, place_far

bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()
sc = bpy.context.scene
ix = int(sys.argv[1])
folder = Path(sys.argv[2]).resolve()
folder.mkdir(exist_ok=True, parents=True)
lat, lon, country = [(52.4, 4.9, 'NL'), (61.2, 9.3, 'NO'), (-44, 170, 'NZ')][ix]
side = 160
if ix == 0:
    m = TP.Map(4)
    m.street([(-150, -8), (-22, -7), (12, -4), (135, 9)], 'residential', name='Oak Lane')
    for x, y in [(-18, 10), (0, 14), (29, 18)]:
        m.area(m.box(x, y, 10, 9, 0.), building='house', roof__shape='gabled', building__levels=1)
    m.way([(-24, 1), (-9, 2), (-8, 14)], barrier='hedge')
    m.area([(-35, 0), (-32, 30), (-75, 48), (-78, -4)], landuse='forest', leaf_type='broadleaved')
    m.area([(5, 28), (100, 19), (100, 95), (-20, 95)], landuse='farmland', crop='wheat')
    m.area([(-35, 28), (0, 26), (-23, 96), (-90, 94), (-83, 61)], landuse='meadow')
    m.area([(-90, -65), (-84, -18), (70, -35), (70, -85)], landuse='farmland')
    m.area(TP.ring(32, -19, 10, 20, 0.62), natural='water', water='pond')
    m.area([(8, 2), (19, 5), (21, 26), (10, 24)], leisure='park')
    for x in [-30, -10, 5, 21, 44]:
        m.node((x, 0.1 * x + 1.5), natural='tree', genus='Quercus')
elif ix == 1:
    m = TP.Map(79)
    m.street([(-150, -48), (-32, -13), (15, -4), (80, 25), (138, 59)], 'residential', name='Ridge')
    for x, y in [(-27, 13), (-8, 23), (24, 27)]:
        m.area(m.box(x, y, 11, 8, 0.27), building='house', roof__shape='gabled', building__levels=2)
    m.area([(-50, -6), (-55, 39), (-90, 95), (-90, -8)], landuse='forest', leaf_type='needleleaved', genus='Picea')
    m.area([(-35, 39), (21, 50), (68, 86), (-51, 99)], landuse='forest', leaf_type='broadleaved')
    m.area([(-80, -35), (-10, -29), (86, -68), (88, -125), (-83, -99)], landuse='meadow')
    m.area(TP.ring(45, -25, 23, 20, 0.62), natural='water', water='pond')
    for x in [-42, -30, -16, -7, 4, 19]:
        m.node((x, 0.24 * x + 3), natural='tree', genus='Betula')
else:
    m = TP.Map(9)
    m.street([(-52, -130), (-30, -28), (-20, 12), (-18, 145)], 'unclassified', name='Farm road')
    m.area(m.box(12, 21, 24, 15, 0.05), building='barn', roof__shape='gabled')
    m.area(m.box(-6, -3, 10, 8, 0.15), building='farm', roof__shape='gabled')
    m.way([(-12, -12), (11, -13), (41, -16), (42, 28)], barrier='hedge')
    m.area([(44, -54), (106, -83), (154, -60), (154, 76), (45, 60)], landuse='farmland')
    m.area([(-145, -70), (-56, -90), (-34, 44), (-145, 66)], landuse='farmland')
    m.area([(-6, 35), (30, 33), (28, 78), (-2, 72)], landuse='orchard')
    m.area([(-12, -26), (27, -21), (31, -62), (-23, -53)], landuse='meadow')
    for y in range(-48, 75, 10):
        m.node((-19 + min(y, 0) * 0.24 + 5, y), natural='tree', genus='Populus')
d = mapdata.read(json.dumps(m.data(lat, lon)).encode())
mk = sc.fresing.maker
mk.place_street = 'FEW'
mk.place_detail_green = True


def place():
    from fresing_render.core import terrain
    t = terrain.Terrain.new(side, side, 1.0)
    x, y = t.grid(t.whole())
    h = [np.zeros_like(x), 94 + 0.067 * y + 1.4 * np.sin(x / 22), 570 + 0.009 * x + 0.5 * np.cos(y / 16)][ix]
    return real_place.make(d, lat, lon, side, step=1.0, ground=h)


start = time.monotonic()
r = MP.make_now(sc, place, place_store.Square.of(lat, lon, side), country=country, far=(place_far.Invented(), False))
print('BUILT', time.monotonic() - start, r['warnings'], r['counts'], flush=True)
t = MT.current(sc)
print('Terrain', t.shape, t.channels.keys(), [s.look for s in t.slots])
cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.clip_end = 40000
sc.render.engine = 'CYCLES'
sc.cycles.samples = 5
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 3
sc.cycles.transparent_max_bounces = 12
sc.render.resolution_percentage = 100
sc.render.resolution_x = 700
sc.render.resolution_y = int(sc.render.resolution_x * 0.6)
sc.render.image_settings.file_format = 'JPEG'
sc.render.image_settings.quality = 91
sc.render.use_persistent_data = True
sc.world = bpy.data.worlds.new('Sky')
sc.world.use_nodes = True
sky = sc.world.node_tree.nodes.new('ShaderNodeTexSky')
sky.sky_type = 'MULTIPLE_SCATTERING'
sky.sun_elevation = 0.52
sky.sun_rotation = 2.28
sc.world.node_tree.links.new(sky.outputs[0], sc.world.node_tree.nodes['Background'].inputs[0])
sc.view_settings.exposure = -4.6
cameras = (
    {
        'road': ((-16, -10, 2.4), (5, -4, 0), 43),
        'near': ((15, -28, 6), (-3, 9, 4), 40),
        'far': ((115, -178, 110), (0, 22, 0), 37),
        'edge': ((2, -79, 70), (-6, 118, 0), 42),
    },
    {
        'near': ((27, -43, 7), (-10, 22, 6), 49),
        'far': ((-102, -142, 74), (0, 14, 2), 33),
    },
    {
        'near': ((-49, -29, 5), (-1, 5, 4), 45),
        'far': ((137, -177, 86), (-6, 20, 0), 37),
    },
)

for month in sys.argv[3:] or [('1', '10', '5', '7'), ('1', '9', '5', '7'), ('1', '4', '7', '10')][ix]:
    start = time.monotonic()
    sc.fresing.weather.real_month = month
    bpy.context.view_layer.update()
    print('CHANGE', month, time.monotonic() - start, flush=True)
    for view in cameras[ix]:
        if view == 'edge' and month not in ('1', '10'):
            continue
        if view == 'road' and month != '1':
            continue
        eye, target, lens = cameras[ix][view]
        cam.location = eye
        cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        sc.render.filepath = str(folder / f'look-{ix}-{view}-{month}.jpg')
        bpy.ops.render.render(write_still=True)
fresing_render.unregister()
