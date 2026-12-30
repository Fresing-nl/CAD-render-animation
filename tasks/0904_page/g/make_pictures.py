"""Task 0904g: the pictures of the owner's page, made with the app's own functions on invented ground.

    ~/venv/bin/python make_pictures.py <scene …> [--size 960x600] [--samples 32]        scenes: the keys of SCENES
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tools"))

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from make_rail_work_pictures import light, option  # noqa: E402

SIZE, SAMPLES = [960, 600], 32


def ground(f, w=300.0, d=170.0, step=0.5):
    from fresing_render.blender import maker_terrain as MT
    sc = bpy.context.scene
    t = MT.make(sc, w, d, step)
    X, Y = t.grid(t.whole())
    t.base[...] = f(X, Y)
    for s in list(t.stamps):
        t.remove_stamp(s.id)
    t.refresh_all()
    MT.update(sc)
    return t


def tracks(up, count=2, pts=None, use="main", kind="", half=140.0):
    from fresing_render.blender import maker_rails as W
    from fresing_render.core import rail_draw as D
    sc = bpy.context.scene
    ids = W.draw(sc, pts or [(-half, -2.0), (half, -2.0)], D.Want(use, kind, count))
    if up is not None:
        n = W.kept(sc)
        L = W.worked(sc).tracks[ids[0]].length
        W.apply(sc, n.put(D.replace(n.track(ids[0]), heights=((0.0, up), (L, up)), follow=False)), ids)
    return ids


def add(kind, x, y=0.0, tid="t1", **more):
    from fresing_render.blender import maker_rail_works as K
    from fresing_render.blender import maker_rails as W
    sc = bpy.context.scene
    t = W.worked(sc).tracks[tid]
    m = float(t.line.locate(np.array([x]), np.array([y]))[0][0])
    wid, said = K.add(sc, kind, tid, m, **more)
    print("MADE", kind, K.get(sc, wid), said, [p.words for p in K.problems(sc, wid)], flush=True)
    return wid


def shot(name, eye, at, lens=28, grey=False):
    from fresing_render.blender import rails
    sc = bpy.context.scene
    cam = sc.camera
    if cam is None:
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
    cam.location, cam.data.lens, cam.data.clip_start, cam.data.clip_end = eye, lens, 0.05, 4000.0
    cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    r = sc.render
    r.engine = "CYCLES"
    c = sc.cycles
    c.samples, c.use_denoising, c.max_bounces = SAMPLES, True, 6
    sc.view_settings.view_transform = "AgX"
    r.resolution_x, r.resolution_y, r.resolution_percentage = *SIZE, 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 88
    m = None
    if grey:
        m = bpy.data.materials.get("grey") or bpy.data.materials.new("grey")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.5, 0.5, 0.5, 1)
    sc.view_layers[0].material_override = m
    rails.sync_for_render(sc)
    r.filepath = os.path.join(HERE, "img", name + ".jpg")
    bpy.ops.render.render(write_still=True)
    print("SHOT", name, flush=True)


def valley(x, y):
    return -8.5 * np.exp(-(x / 45.0) ** 4) + 0.35 * np.sin(x / 17.0) * np.cos(y / 23.0)


def hill(x, y):
    return 17.0 * np.exp(-(x / 50.0) ** 4) * np.clip(1.0 - (np.abs(y) / 85.0) ** 3, 0.0, 1.0) + 0.3 * np.sin(x / 17.0) * np.cos(y / 23.0)


def concrete():
    ground(valley)
    tracks(1.8)
    add("concrete", 0.0)
    light(bpy.context.scene, "concrete")
    for grey in (False, True):
        shot("concrete_eye" + "_grey" * grey, (34.0, -34.0, -3.6), (2.0, 0.0, -2.2), 27, grey)
    shot("concrete_end", (-34.0, -17.0, -4.6), (-53.0, -1.0, -0.6), 27)
    shot("concrete_track", (-62.0, -2.0, 4.0), (0.0, -0.8, 2.0), 26)


def girder():
    ground(valley)
    tracks(1.8)
    add("girder", 0.0)
    light(bpy.context.scene, "girder")
    for grey in (False, True):
        shot("girder_eye" + "_grey" * grey, (30.0, -22.0, -4.2), (6.0, 0.0, -1.0), 28, grey)
    shot("girder_under", (-20.0, -8.0, -5.8), (-46.0, 1.0, -0.6), 24)
    shot("girder_track", (-58.0, -2.0, 3.7), (-20.0, -0.6, 1.2), 26)


def trough():
    ground(valley)
    tracks(1.8, 1)
    add("girder", 0.0, look="blue", deck="ballast")
    light(bpy.context.scene, "girder")
    shot("trough_eye", (30.0, -22.0, 0.5), (6.0, 0.0, 0.2), 28)


def truss():
    ground(valley)
    tracks(1.8)
    add("truss", 0.0, span=100.0)
    light(bpy.context.scene, "truss")
    for grey in (False, True):
        shot("truss_eye" + "_grey" * grey, (72.0, -38.0, 2.0), (18.0, 0.0, 3.4), 27, grey)
    shot("truss_in", (-60.0, -2.0, 4.2), (0.0, -0.4, 4.2), 24)
    shot("truss_near", (-30.0, -13.0, -3.0), (-46.0, -4.0, 2.0), 26)


def road():
    from fresing_render.blender import ops_maker_roads as RO
    sc = bpy.context.scene
    ground(lambda x, y: 0.3 * np.sin(x / 31.0) * np.cos(y / 27.0), 760.0, 200.0, 1.0)
    RO.draw(sc, "street", [(-12.0, -95.0), (-2.0, 0.0), (18.0, 95.0)])
    tracks(None, 1, [(-370.0, 0.0), (370.0, 0.0)], "yard", "nl_main")
    add("concrete", 0.0)
    light(sc, "concrete")
    shot("road_eye", (-15.0, -46.0, 2.2), (0.0, 0.0, 3.6), 28)


def river():
    from fresing_render.blender import ops_maker_water as WA
    sc = bpy.context.scene
    ground(lambda x, y: 3.0 + 0.5 * np.sin(x / 31.0) * np.cos(y / 27.0) - 2.0 * np.exp(-(x / 34.0) ** 4), 360.0, 220.0)
    WA.draw_river(sc, [(-14.0, -108.0), (6.0, -40.0), (-4.0, 30.0), (10.0, 108.0)], 26.0, 2.0)
    tracks(5.2)
    add("truss", 0.0, look="grey")
    light(sc, "truss")
    shot("river_eye", (36.0, -31.0, 4.4), (2.0, 0.0, 5.6), 27)


def tunnel():
    ground(hill)
    tracks(0.8)
    add("tunnel", 0.0, look="stone")
    light(bpy.context.scene, "tunnel")
    from fresing_render.blender import maker_rail_works as K
    sc = bpy.context.scene
    x = K.ends(sc, "w1")[0][0]
    for grey in (False, True):
        shot("tunnel_eye" + "_grey" * grey, (x - 20.0, -8.5, 2.6), (x, 0.0, 4.6), 27, grey)
    shot("tunnel_in", (x - 4.0, -2.0, 3.6), (x + 30.0, 0.0, 3.0), 24)
    shot("tunnel_far", (x - 52.0, -38.0, 16.0), (x + 10.0, 2.0, 6.0), 30)


def tunnel1():
    ground(hill)
    tracks(0.8, 1)
    add("tunnel", 0.0, look="brick")
    light(bpy.context.scene, "tunnel")
    from fresing_render.blender import maker_rail_works as K
    sc = bpy.context.scene
    x = K.ends(sc, "w1")[0][0]
    shot("tunnel_brick", (x - 17.0, -7.5, 2.6), (x, -1.5, 4.4), 27)
    K.change(sc, "w1", look="concrete")
    shot("tunnel_concrete", (x - 17.0, -7.5, 2.6), (x, -1.5, 4.4), 27)


def walls():
    ground(hill)
    tracks(0.8)
    add("wall", 0.0, look="brick")
    light(bpy.context.scene, "wall")
    for grey in (False, True):
        shot("wall_cut" + "_grey" * grey, (-54.0, -1.5, 4.0), (-24.0, 1.5, 4.2), 25, grey)


def walls2():
    ground(lambda x, y: 0.3 * np.sin(x / 17.0) * np.cos(y / 23.0))
    tracks(5.4)
    add("wall", -60.0, side="right", look="concrete", stretch=(30.0, 140.0))
    add("bank", 60.0, side="right", span=25.0, stretch=(146.0, 262.0))
    light(bpy.context.scene, "concrete")
    shot("wall_dam", (18.0, -30.0, 2.2), (-14.0, -4.0, 2.6), 27)
    for grey in (False, True):
        shot("bank_dam" + "_grey" * grey, (34.0, -30.0, 2.2), (62.0, -6.0, 2.4), 27, grey)


def bank():
    ground(hill)
    tracks(0.8)
    add("bank", 0.0, span=30.0)
    light(bpy.context.scene, "bank")
    shot("bank_cut", (-56.0, -2.0, 5.6), (-24.0, 4.0, 4.0), 26)


def hall():
    from fresing_render.blender import maker_rail_works as K
    from fresing_render.blender import maker_rails as W
    from fresing_render.blender import maker_workshop as MW
    from fresing_render.blender import world
    from fresing_render.core import rail_draw as D
    from fresing_render.core import workshop
    sc = bpy.context.scene
    me = bpy.data.meshes.new("floor")
    me.from_pydata([(-90, -60, -0.012), (90, -60, -0.012), (90, 60, -0.012), (-90, 60, -0.012)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new(world.FLOOR_NAME, me)
    m = bpy.data.materials.new("yard")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.16, 0.16, 0.155, 1)
    me.materials.append(m)
    sc.collection.objects.link(ob)
    ws = workshop.Workshop()
    for a, b in (((-24.0, -9.0), (24.0, -9.0)), ((24.0, -9.0), (24.0, 9.0)), ((24.0, 9.0), (-24.0, 9.0)), ((-24.0, 9.0), (-24.0, -9.0))):
        ws.add_wall(ws.node_at(*a), ws.node_at(*b))
    ws.sync_rooms()
    ws.rooms[0].eaves, ws.rooms[0].roof, ws.rooms[0].roof_lights = 7.5, "pitched", 3
    MW.put(sc, ws)
    MW.build(sc)
    W.draw(sc, [(-60.0, 0.0, 0.0), (22.0, 0.0, 0.0)], D.Want("yard", "cast_in", floor=True))
    print("DOORS", K.doors(sc, "t1"), flush=True)
    K.add(sc, "pit", "t1", 60.0, stretch=(44.0, 70.0))
    K.add(sc, "stands", "t1", 60.0, stretch=(48.0, 64.0), side="left")
    light(sc, "pit")
    lamp = bpy.data.lights.new("hall", "AREA")
    lamp.shape, lamp.size, lamp.size_y, lamp.energy = "RECTANGLE", 40.0, 12.0, 2600.0
    lo = bpy.data.objects.new("hall", lamp)
    lo.location = (0.0, 0.0, 7.2)
    lo.visible_camera = False
    sc.collection.objects.link(lo)
    for grey in (False, True):
        shot("hall_in" + "_grey" * grey, (-21.5, -5.5, 3.0), (-4.0, 0.8, 0.3), 24, grey)
    shot("pit_in", (-8.0, 0.0, -0.10), (6.0, 0.05, -0.55), 22)
    shot("stands_near", (-7.5, 7.6, 1.7), (-10.5, 3.6, 0.45), 30)
    shot("hall_out", (-52.0, -15.0, 2.4), (-24.0, 0.0, 3.0), 28)


def port():
    from fresing_render.blender import maker_rail_works as K
    from fresing_render.blender import maker_rails as W
    from fresing_render.blender import world
    from fresing_render.core import rail_draw as D
    sc = bpy.context.scene
    me = bpy.data.meshes.new("quay")
    me.from_pydata([(-90, -14, 0), (90, -14, 0), (90, 80, 0), (-90, 80, 0), (-90, -14, -4), (90, -14, -4)], [], [(0, 1, 2, 3), (4, 5, 1, 0)])
    ob = bpy.data.objects.new(world.FLOOR_NAME, me)
    m = bpy.data.materials.new("quay")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.24, 0.235, 0.22, 1), 0.8
    me.materials.append(m)
    sc.collection.objects.link(ob)
    W.draw(sc, [(-70.0, 0.0, 0.0), (70.0, 0.0, 0.0)], D.Want("port", "port_paved", 2, floor=True))
    wid, _s = K.add(sc, "craneway", "t1", 70.0, span=18.0)
    K.change(sc, wid, a=20.0, b=120.0)
    light(sc, "craneway")
    for grey in (False, True):
        shot("port_eye" + "_grey" * grey, (-56.0, -12.5, 2.2), (-42.0, -4.0, 0.0), 26, grey)
    shot("port_near", (-51.6, -10.9, 0.9), (-49.0, -8.9, 0.25), 32)


SCENES = {f.__name__: f for f in (concrete, girder, trough, truss, road, river, tunnel, tunnel1, walls, walls2, bank, hall, port)}


def main(argv):
    global SIZE, SAMPLES
    SIZE = [int(v) for v in option(argv, "--size", "960x600").split("x")]
    SAMPLES = int(option(argv, "--samples", "32"))
    fresing_render.register()
    for k in argv:
        bpy.ops.wm.read_homefile(use_empty=True)
        SCENES[k]()


if __name__ == "__main__":
    main(sys.argv[1:])
