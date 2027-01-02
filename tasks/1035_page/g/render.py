"""Rebuild the invented review views with bpy 5.2.3. Run this file from the checkout."""
import math
import os
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from fresing_render.core import waterway_banks as wb
from fresing_render.core.waterway_things import banks, details, mesh

OUT = Path(os.getenv('OUT', HERE))
WIDTH = int(os.getenv('WIDTH', 900))
SAMPLES = int(os.getenv('SAMPLES', 8))


def material(name, grey):
    colour, rough, pitch = mesh.LOOKS[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, join = mat.node_tree.nodes, mat.node_tree.links.new
    shader = nodes['Principled BSDF']
    if grey:
        shader.inputs['Base Color'].default_value = (.44, .44, .44, 1)
        return mat
    pos = nodes.new('ShaderNodeNewGeometry').outputs['Position']
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 1/pitch
    noise.inputs['Detail'].default_value = 5
    noise.inputs['Roughness'].default_value = .7
    join(pos, noise.inputs['Vector'])
    shader.inputs['Roughness'].default_value = rough
    mix = nodes.new('ShaderNodeValToRGB')
    for el, val, scale in zip(mix.color_ramp.elements, (.24, .76), (.27, 1.52)):
        el.position, el.color = val, (*[c*scale for c in colour], 1)
    join(noise.outputs['Fac'], mix.inputs['Fac'])
    join(mix.outputs[0], shader.inputs['Base Color'])
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .44
    bump.inputs['Distance'].default_value = pitch*.085
    join(noise.outputs['Fac'], bump.inputs['Height'])
    join(bump.outputs[0], shader.inputs['Normal'])
    if name == 'water':
        shader.inputs['Roughness'].default_value = .105
        shader.inputs['IOR'].default_value = 1.333
        shader.inputs['Specular IOR Level'].default_value = 1.
        bump.inputs['Distance'].default_value = .026
        shader.inputs['Base Color'].default_value = (.012, .038, .025, 1)
        mat.node_tree.links.remove(shader.inputs['Base Color'].links[0])
        noise.inputs['Detail'].default_value = 2.
        noise.inputs['Scale'].default_value = 2.5
    if name in ('stop', 'go'):
        shader.inputs['Emission Color'].default_value = (*colour, 1)
        shader.inputs['Emission Strength'].default_value = 4
    if name in ('brick', 'tile'):
        xyz = nodes.new('ShaderNodeSeparateXYZ')
        xy = nodes.new('ShaderNodeCombineXYZ')
        join(pos, xyz.inputs[0])
        join(xyz.outputs[0], xy.inputs[0])
        join(xyz.outputs[2], xy.inputs[1])
        brick = nodes.new('ShaderNodeTexBrick')
        join(xy.outputs[0], brick.inputs['Vector'])
        brick.inputs['Scale'].default_value = 1
        brick.inputs['Brick Width'].default_value = .216
        brick.inputs['Row Height'].default_value = .069 if name == 'brick' else .17
        brick.inputs['Mortar Size'].default_value = .005
        brick.inputs['Mortar Smooth'].default_value = .85
        brick.inputs['Mortar'].default_value = (.24, .213, .19, 1)
        brick.inputs['Color2'].default_value = (.11, .049, .028, 1)
        join(mix.outputs[0], brick.inputs['Color1'])
        join(brick.outputs[0], shader.inputs['Base Color'])
        join(brick.outputs[1], bump.inputs['Height'])
        bump.invert = True
    return mat


def scene(pieces, grey):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.samples = SAMPLES
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 3
    s.render.resolution_x, s.render.resolution_y = WIDTH, int(WIDTH*.58)
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'JPEG'
    s.render.image_settings.quality = 90
    s.world = bpy.data.worlds.new('Afternoon')
    s.world.use_nodes = True
    nodes = s.world.node_tree.nodes
    sky = nodes.new('ShaderNodeTexSky')
    sky.sun_elevation = math.radians(31)
    sky.sun_rotation = math.radians(215)
    sky.sun_size = math.radians(1.9)
    s.world.node_tree.links.new(sky.outputs[0], nodes['Background'].inputs[0])
    nodes['Background'].inputs[1].default_value = .32
    s.view_settings.exposure = -1.65
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    mats = {key: material(key, grey) for key in mesh.LOOKS}
    for piece in pieces:
        data = bpy.data.meshes.new(piece.name)
        data.from_pydata(list(piece.vertices), [], piece.faces)
        keys = list(dict.fromkeys(piece.looks))
        for key in keys:
            data.materials.append(mats[key])
        data.polygons.foreach_set('material_index', [keys.index(k) for k in piece.looks])
        data.update()
        obj = bpy.data.objects.new(piece.name, data)
        s.collection.objects.link(obj)
    cam = bpy.data.cameras.new('Eye')
    s.camera = bpy.data.objects.new('Eye', cam)
    s.collection.objects.link(s.camera)
    return s


def view(s, path, eye, aim, lens):
    s.camera.location = eye
    s.camera.rotation_euler = (Vector(aim)-Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    s.camera.data.lens = lens
    s.render.filepath = str(OUT/(path+'.jpg'))
    bpy.ops.render.render(write_still=True)


WORKS = {
    'narrow': [('lock', 35, 1)],
    'french': [('kilometre', 18, 1), ('landing', 31, -1)],
    'venice': [('post', 13, 1), ('dolphin', 17, -1), ('berth', 40, 1)],
    'ship': [('buoy', 14, 1), ('dolphin', 21, 1), ('daymark', 32, 1), ('light', 48, 1)],
    'ring': [('landing', 22, 1), ('sign', 38, 1)],
    'polder': [('pump', 23, 1), ('sluice', 43, 1)],
    'town': [('berth', 21, 1), ('light', 33, 1), ('dolphin', 36, -1)],
    'rice': [],
}


def sample(style, slider=48):
    items = [dict(kind=k, s=x, side=d, id=k, drop=1.5, slider=slider) for k, x, d in WORKS[style]]
    plan = wb.build(style, [(0, 0), (66, 0), (99, 9)], {}, style=style, items=items, detail='near')
    sec = plan.section
    w, rim = sec.width/2, sec.freeboard
    # Surrounding invented landscape for scale. Keep the actual banks and fittings visible.
    land = mesh.Mesh('backdrop')
    rng = random.Random(35)
    for side in (-1, 1):
        path = sec.path if side == 1 or style in ('town', 'venice', 'french') else 0
        edge = w+sec.run+path+1.9+(12 if style == 'rice' else 0)
        urban = style in ('town', 'venice')
        surface = 'stone' if urban else 'grass'
        for a, b in ([(0, 20), (20, 50), (50, 66)] if style == 'narrow' else [(0, 66)]):
            ground = plan.level(a+.1)+rim-.045+(1.17 if style == 'rice' else 0)
            if style == 'narrow':
                ground += .032
            if style == 'narrow' and a == 20:
                edge = 9.1
            elif style == 'narrow' and a == 50:
                edge = w+path+1.9
            if not (style == 'narrow' and a == 20):
                land.box(surface, (a+b)/2, side*(edge+18), ground-2, b-a, 36., 2)
        for x in range(5, 65, 8):
            if urban:
                y = side*(edge+2.35)
                z = rim-.02
                h = rng.choice([3.2, 6.4, 9.6])
                land.box(rng.choice(('brick', 'coping', 'concrete')), x, y, z, 7.94, 4, h)
                shutter = rng.choice(('green', 'wood', 'rust', 'iron'))
                for k in range(round(h/3.2)):
                    for u in (-2.85, -.95, .95, 2.85):
                        land.box('white', x+u, y-side*2, z+k*3.2+.63, 1.26, .12, 1.95)
                        land.box('glass', x+u, y-side*2.08, z+k*3.2+.71, 1.12, .09, 1.79)
                        if u < 0 or h > 5:
                            for d in (-1, 1):
                                land.box(shutter, x+u+d*.79, y-side*2.15, z+k*3.2+.65, .34, .12, 1.91)
                        land.box('white', x+u, y-side*2.15, z+k*3.2+.69, .04, .046, 1.86)
                        land.box('white', x+u, y-side*2.15, z+k*3.2+1.97, 1.18, .046, .05)
                    if k == 1:
                        land.box('stone', x, y-side*2.4, z+3.68, 3.64, .89, .14)
                        land.box('iron', x, y-side*2.82, z+4.62, 3.64, .05, .06)
                        for i in range(-12, 13):
                            land.box('iron', x+i*.15, y-side*2.82, z+3.8, .024, .024, .85)
                details.house(land, x, y, z+h, True)
            elif style not in ('rice', 'french') and (x < 19 or x > 51 or style != 'narrow'):
                banks.plane_tree(land, x, side*(edge+rng.uniform(3, 14)), plan.level(x)+rim-.05, rng, True)
    if urban:
        for i in range(12):
            u, v = 74+i*.91, i*5.7-32
            h = rng.choice((3., 6., 9.))
            land.box(rng.choice(('brick', 'coping', 'concrete')), u, v, -2., 6.1, 5.79, h+2.)
            for k in range(int(h/3)):
                for d in (-1.6, 0, 1.6):
                    land.box('glass', u-3.06, v+d, k*3+1, .1, 1.12, 1.56)
                    land.box('white', u-3.12, v+d, k*3+.97, .23, 1.29, .11)
            details.house(land, u, v, h, False)
    else:
        land.box('grass', 101, 0, -3, 38, 156, 3.32)
        for j in range(85):
            x, y = rng.uniform(83, 91), rng.uniform(-45, 45)
            land.turned('leaf', x, y, [(.27, 1.2), (rng.uniform(.8, 1.7), 1.7), (rng.uniform(1.8, 2.8), .54)], 9)
        for j in range(36):
            banks.plane_tree(land, rng.uniform(86, 99), rng.uniform(-46, 46), .18, rng, True)
        for side in (-1, 1):
            for j in range(12):
                banks.plane_tree(land, rng.uniform(6, 73), side*rng.uniform(w+13, w+32), -1., rng, True)
    land.box('grass', 102, 0, -4, 70, 180, 2)
    if style == 'narrow':
        # The downstream lawn falls beside the wing wall.
        for side in (-1, 1):
            land.box('grass', 35, side*22.9, -3., 30.1, 32, 1.73)
            for u, h in ((20, rim), (50, rim-1.5)):
                land.face('grass', (u, side*w, h), (u, side*9.15, h),
                          (u, side*9.15, h-.12), (u, side*w, h-.12))
            for a, b, low, high in ((20, 46, rim, rim), (46, 50, rim, rim-1.5)):
                land.face('grass', (a, side*9.15, low-.013), (b, side*9.15, high-.013),
                          (b, side*38, high-.013), (a, side*38, low-.013))
    return [*plan.pieces, land], w, rim, sec.run


def draw(style, views):
    pieces, w, rim, run = sample(style)
    s = scene(pieces, False)
    eye = (5, w+run+.82, rim+1.63)
    boat = (8, w-min(3.2, w*.86), .98)
    target = (19, w*.73, .58)
    if style == 'narrow':
        eye, boat, target = (19, 4.7, 2.09), (14, 0, 1.1), (26, .2, .41)
    if style == 'ship':
        target = (13, w-2.45, .55)
    if 'eye' in views:
        view(s, style+'-eye', eye, target, 25)
    if 'boat' in views:
        view(s, style+'-boat', boat, target, 28)
    if 'high' in views and style == 'narrow':
        view(s, 'thirty', (10, -26, 30), (35, 0, 0), 32)
        view(s, 'above', (35, 0, 52), (35, 0, 0), 32)
        view(scene(pieces, True), 'grey', (17, -8, 8), (28, 1, .25), 29)
        for t in (0, 50, 100):
            view(scene(sample(style, t)[0], False), f'lock-{t}', (31, -18, 19), (35, 0, 0), 26)


if __name__ == '__main__':
    for style in sys.argv[1:] or WORKS:
        draw(style, os.getenv('VIEWS', 'eye boat high'))
