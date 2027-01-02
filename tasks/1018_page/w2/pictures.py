"""PYTHONPATH=.:tools python tasks/1018_page/w2/pictures.py OUTPUT [view ...] with Blender's Python.

By default draw the 31 details and the 3 m pairs. Use 40-before 40 40-before-cloud 40-cloud
for the walks. Run 200-before and 200 in separate processes to measure high water marks.
Use 200-before-packed and 200-packed to count the live arrays without rendering.
"""

from pathlib import Path
import math
import sys
import time
import resource

import bpy
import numpy as np
from mathutils import Vector
import building_picture as P
from fresing_render.blender import buildings as BL
from fresing_render.core import building as B, building_draw as D, building_gen as G
from fresing_render.core.building_pieces import roof_parts as RP

NL, GB, IT = 'nl_thirties', 'gb_thirties', 'it_old_town'
SHOTS = dict(
    G01=(GB, 0),
    G02=(GB, 6),
    G03=(NL, 27),
    G04=(GB, 7),
    G10=(GB, 26),
    P01=(GB, 3),
    P02=(NL, 9),
    P03=(GB, 13),
    P04=(GB, 66),
    T01=(GB, 8),
    T02=('gb_byelaw', 8),
    T03=(IT, 8),
    T04=('plain', 8),
    T05=('gb_byelaw', 33),
    C01=(GB, 3),
    C02=(GB, 7),
    C03=(IT, 3),
    C04=('plain', 41),
    C05=(NL, 19),
    C08=(IT, 19),
    D47=(IT, 7),
    C10=(NL, 9),
    stack=(GB, 6),
    M01=(NL, 10),
    M02=(NL, 6),
    M03=(NL, 8),
    M04=(NL, 21),
    L01=(GB, 26),
    L02=(GB, 9),
    L04=(GB, 14),
    M08=(NL, 108),
)
FRONTS = ('M08', 'G01', 'G03', 'M01', 'M02', 'M03', 'M04', 'P01', 'T01', 'T03', 'T04')


def focus(b, key, distance):
    p = b.parts[0]
    h = B.eaves(p)
    t = math.tan(math.radians(p.roof.pitch))
    far = distance > 1
    if key[0] in 'CD' or key == 'stack':
        x, y, w, d, r = p.roof.chimneys[0]
        top = max(q[2] for f in B.roof_faces(p) for q in f.points) + 0.1 + r
        if key == 'stack':
            return (x, y - d / 2 - 0.14, top - 0.29), (0.56, -1, 0.12), 30
        return (x, y - 0.08, top + 0.19), (0.52, -1, 0.52), 27
    if key[0] == 'M':
        dormer = next(r for r in p.roof.dormers if not r['wall'])
        if key == "M08" and not far:
            return (
                (dormer["at"] - dormer["w"] / 2 - 0.26, 0.35 / t, h + 0.55 + dormer["h"] * 0.53),
                (-0.12, -1, 0.19),
                17,
            )
        return (
            (dormer['at'], 0.35 / t, h + 0.55 + dormer['h'] * (0.52 if far else 0.92)),
            (0.25, -1, 0.28),
            26 if far else 16,
        )
    if key[0] == 'T':
        y = 1.15
        if far:
            return (2.85, 0, h + 0.08), (0.28, -1, 0.58), 21
        return (2.65, y, h + 0.13 + y * t), (0.18, -1, 1.3), 34
    drawing = D.draw(b, 'close')
    if key[0] == 'L':
        m = drawing.mesh
        pts = m.V[np.repeat(m.tag % D.STEP == D.WHAT['roof window'], m.N)]
        # First light only, even when two separate openings are fitted.
        centre = pts[:4].mean(axis=0)
        vx, vy, _ = pts[1] - pts[0]
        return centre, (vy, -vx, 1), 13
    m = drawing.mesh
    idx = drawing.slots.index('main/0') * D.STEP + D.WHAT['downpipe']
    pts = m.V[np.repeat(m.tag == idx, m.N)]
    x = float((pts[:, 0].min() + pts[:, 0].max()) / 2)
    if key == 'P03':
        return (x, -0.11, 0.22), (0.47, -1, 0.45), 43
    z = float(pts[:, 2].max())
    depth = float(pts[:, 1].min())
    if far:
        return (x + 1.6, -0.15, h - 0.44), (0.38, -1, 0.13), 24
    if key == 'G03':
        return (x + 0.055, depth + 0.065, z + 0.135), (-0.39, -0.44, 1.42), 62
    if key[0] == 'G':
        return (x + 0.27, depth + 0.065, z + 0.065), (-0.86, -1, 0.17), 45
    if key == 'P02':
        return (x, depth + 0.075, z - 0.34), (0.9, -1, -0.28), 30
    return (x, depth + 0.05, z - 0.19), (0.71, -1, -0.28), 43


def scene(cloud):
    if not getattr(scene, "ready", False):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene.ready = True
    else:
        bpy.data.batch_remove(list(bpy.data.objects))
        bpy.data.batch_remove([m for m in bpy.data.meshes if not m.users])
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 720, 480, 100
    sc.cycles.samples, sc.cycles.use_denoising = 5, True
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.cycles.max_bounces = 3
    sc.render.threads_mode, sc.render.threads = 'FIXED', 4
    sc.world = bpy.data.worlds.new('Sky')
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (0.77, 0.83, 0.94, 1) if cloud else (0.43, 0.58, 0.85, 1)
    bg.inputs[1].default_value = 1.12
    sun = bpy.data.lights.new('Sun', 'SUN')
    sun.energy, sun.angle = (0.72, 1.3) if cloud else (4.1, 0.05)
    sun.color = (1, 0.94, 0.85)
    ob = bpy.data.objects.new('Sun', sun)
    sc.collection.objects.link(ob)
    ob.rotation_euler = Vector((0.74, 0.64, -1)).to_track_quat('-Z', 'Y').to_euler()
    return sc


def render(sc, eye, target, lens, path):
    cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location, cam.data.lens = eye, lens
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 91
    print(path, P.render(sc, str(path)), flush=True)


def upper_storey(b, target, distance):
    """For the roof cameras omit faces entirely below the upper storey before handing the mesh to Cycles."""
    from fresing_render.blender import building_looks

    d = D.draw(b, "close")
    p = d.whole()
    first = np.cumsum(p.N) - p.N
    keep = np.ones(len(first), bool)
    # Retain every face whose bounds intersect the detail and its immediate surroundings.
    radius = max(3.4, distance * 1.65)
    for axis, pos in enumerate(target):
        keep &= np.maximum.reduceat(p.V[:, axis], first) > pos - radius
        keep &= np.minimum.reduceat(p.V[:, axis], first) < pos + radius
    corners = np.repeat(keep, p.N)
    for k in p.KEYS:
        values = getattr(p, k)
        if values is not None:
            setattr(p, k, values[corners if k in ("V", "UV", "D", "P") else keep])
    ids, p.look = np.unique(p.look, return_inverse=True)
    p.looks = [p.looks[i] for i in ids]
    age = BL.AGE.get(b.care, "lived")
    mesh = BL.mesh("Roof", p, d.number, age)
    building_looks.close_mesh(mesh, age)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("Roof", mesh))


def detail(folder, key):
    near_only = key.endswith('-near')
    front_only = key.endswith('-pair')
    key = key.removesuffix('-pair')
    key = key.removesuffix('-near')
    style, n = SHOTS[key]
    if key == 'M08':
        from measure import street

        b = street(0)[n]
        b.at = (0, 0)
    else:
        b = G.make('detached', n, style)
    new = RP.varied(b)
    for distance in ([3] if front_only else [1, 3] if key in FRONTS and not near_only else [1]):
        target, direction, lens = focus(new, key, distance)
        eye = Vector(target) + Vector(direction).normalized() * distance
        for before in ([False, True] if distance == 3 else [False]):
            name = key + ('-before' if before else '-front' if distance == 3 else '')
            sc = scene((list(SHOTS).index(key) + distance // 3) % 2)
            if key.startswith("G") and distance == 1:
                sc.world.node_tree.nodes.get('Background').inputs[1].default_value = 1.6
                sc.view_settings.exposure = 0.55
            else:
                sc.view_settings.exposure = 0
            if key[0] in 'CDLMT' or key == 'stack' or distance == 1 and key[0] in "G":
                upper_storey(b if before else new, target, distance)
            else:
                BL.add(b if before else new, 'close')
            P.slab('path', -100, 100, -100, 100, -0.001, P.plain('paving', (0.42, 0.39, 0.33), 0.87, 0.35, 2))
            render(sc, eye, target, lens, folder / (name + '.jpg'))


def inventory(houses, eye):
    """Retain the complete street and count a shared array only once."""
    start = time.perf_counter()
    drawings = [D.draw(b, P.level_of(b, eye)) for b in houses]
    buffers = {}
    for d in drawings:
        for m in (d.mesh, *(p.pack for p in d.puts)):
            for key in m.KEYS:
                a = getattr(m, key)
                if a is not None:
                    while isinstance(a.base, np.ndarray):
                        a = a.base
                    buffers[id(a)] = a.nbytes
    print("packed bytes", sum(buffers.values()), "seconds", time.perf_counter() - start, flush=True)


def walk(folder, n, before, cloud, packed):
    P.CLOSE = 6
    eye, target = (-14, 4, 1.65), (-7, 7.8, 5.6)
    sc = scene(cloud)
    bs, wide, pave, soft = P.homes(NL, half=500)
    bs = sorted(bs, key=lambda b: math.dist(b.at, eye[:2]))[:n]
    from collections import Counter

    assert len(bs) == n
    print("levels", Counter(P.level_of(b, eye) for b in bs), flush=True)
    if packed:
        return inventory(bs if before else [RP.varied(b) for b in bs], eye)
    P.ground(sc, wide, pave, soft)
    start = time.perf_counter()
    BL.street(bs if before else [RP.varied(b) for b in bs], lambda b: P.level_of(b, eye))
    print('street', n, before, cloud, 'build', time.perf_counter() - start, flush=True)
    name = str(n) + ('-before' if before else '') + ('-cloud' if cloud else '')
    for _ in range(3 if n == 200 else 1):
        render(sc, eye, target, 19, folder / (name + '.jpg'))
    print('rss KiB', resource.getrusage(0).ru_maxrss, flush=True)


if __name__ == '__main__':
    folder = Path(sys.argv[1]).absolute()
    folder.mkdir(exist_ok=True, parents=True)
    for key in sys.argv[2:] or SHOTS:
        if key.startswith(('40', '200')):
            walk(folder, int(key.split('-')[0]), 'before' in key, 'cloud' in key, 'packed' in key)
        else:
            detail(folder, key)
