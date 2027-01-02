"""From the repository root, PYTHONPATH=<1018u or w5 root>:. python pictures.py before|after fronts|40|200 [style] [probe]."""
import math
from pathlib import Path
import resource
import runpy
import sys
import time

import bpy
import mathutils
from fresing_render.blender import buildings as B
from fresing_render.core import building as model, building_gen as G
from tools import building_picture as P

folder = Path(__file__).parent
version = sys.argv[1]
n = runpy.run_path(str(folder.parent / "n/pictures.py"))


def setup(width=704, samples=3):
    scene = n['setup'](width, samples, True)
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 1
    scene.render.image_settings.quality = 90
    return scene


def pair(scene, name, eye, aim, lens, grey=True):
    for light in ('sun', 'cloud', 'grey') if grey else ('sun', 'cloud'):
        if light == 'grey':
            if version == 'before':
                continue
            P.grey(scene)
        path = folder / f'{name}-{light}-{version}.jpg'
        n['shoot'](scene, path, 'sun' if light == 'grey' else light, eye, aim, lens)
        bpy.context.view_layer.material_override = None


def street(count, style):
    scene = setup(960, 8)
    homes, road, pave, soft = P.homes(style, half=550 if count == 200 else 180)
    P.ground(scene, road, pave, soft)
    eye = (-12, 4.2 if soft else 1.0, 1.65)
    aim = (-2, 9.7 if soft else 4.5, 2.45)

    def distance(b):
        return min(math.dist(eye[:2], q) for poly in model.outline(b) for q in poly)

    homes = sorted(homes, key=distance)[:count]
    assert len(homes) == count
    levels, known = {}, {}
    probe = 'probe' in sys.argv
    start = time.perf_counter()
    cpu = time.process_time()
    for b in homes:
        level = B.level_at(distance(b), 6)
        levels[level] = levels.get(level, 0) + 1
        if not probe or level == 'close':
            B.add(b, level, known=known)
    print(style, levels, 'draw', time.perf_counter()-start, 'materials', len(bpy.data.materials),
          'nodes', sum(len(m.node_tree.nodes) for m in bpy.data.materials if m.node_tree), flush=True)
    assert 'close' in levels
    print('draw cpu', time.process_time()-cpu, flush=True)
    if probe:
        # Keep the material census separate from render caches and mesh data.
        import tempfile
        used = {m for m in bpy.data.materials if m.get('fr_house_close')}
        with tempfile.TemporaryDirectory() as tmp:
            lib = Path(tmp) / 'looks.blend'
            bpy.data.libraries.write(str(lib), used, fake_user=True, compress=False)
            print('close', len(used), 'nodes', sum(len(m.node_tree.nodes) for m in used), 'bytes', lib.stat().st_size)
    else:
        pair(scene, f'{style}-{count}', eye, aim, 26, count == 40)
    print('peak KiB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, flush=True)


FRONTS = [
    ('brick', 'nl_thirties', 'row', 24, {}, (3.25, 0, .79)),
    ('render', 'plain', 'row', 67, {}, (2.9, 0, 1.45)),
    ('wash', 'it_old_town', 'row', 64, {}, (2.8, 0, 1.55)),
    ('stone', 'it_old_town', 'shop', 75, dict(wall='stone_ashlar grey'), (.95, 0, 1.28)),
    ('cast', 'plain', 'row', 8, dict(wall='concrete grey'), (2.65, 0, 1.2)),
    ('bay', 'gb_thirties', 'semi', 68, {}, (4.8, 1.1, 1.4)),
    ('window', 'gb_thirties', 'row', 10, {}, (2.9, 0, 1.3)),
    ('shop', 'plain', 'shop', 23, {}, (5.16, .15, 1.24)),
    ('shade', 'it_old_town', 'shop', 75, {}, (3.76, -1.32, 2.64)),
    ('dash', 'it_old_town', 'row', 77, dict(wall='render_rough ochre'), (.86, -.08, 1.35)),
]


def fronts():
    scene = setup()
    scene.render.use_persistent_data = True
    scene.view_settings.exposure = .35
    P.ground(scene, 6, 2, False)
    for o in scene.objects:
        if o.type == 'MESH':
            o.location.y -= 6
        if o.name.startswith('lantern'):
            o.hide_render = True
    for x in (0, 6, 12):
        other = G.make('row', 12, 'nl_thirties')
        other.turn, other.at = 180, [x, -11]
        B.add(other, 'light', joined=True)
    for name, style, kind, number, words, aim in FRONTS:
        if sys.argv[3:] and name not in sys.argv[3:]:
            continue
        b = G.make(kind, number, style)
        b.looks.update(words)
        b.care = 'old'
        ob, = B.add(b, 'close')
        for d in (1, 3):
            point = (aim[0], aim[1], 1.65) if d == 3 else aim
            eye = mathutils.Vector(point) + mathutils.Vector((.19, -1, .06 if d == 1 else 0)).normalized()*d
            pair(scene, f"{name}-{d}", eye, point, 36 if d == 1 else 22)
        bpy.data.objects.remove(ob, do_unlink=True)


if __name__ == '__main__':
    if sys.argv[2] == 'fronts':
        fronts()
    elif sys.argv[2].isdecimal():
        street(int(sys.argv[2]), sys.argv[3])
