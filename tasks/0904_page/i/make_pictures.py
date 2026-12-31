"""Task 0904i: the pictures of the owner's page, made with the app's own functions on invented ground.

    ~/venv/bin/python make_pictures.py <scene …> [--size 960x600] [--samples 32] [--grey] [--out img]        scenes: the kinds of bridge, mouth_<mouth>, and those in MORE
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

SIZE, SAMPLES, GREY, OUT = [960, 600], 32, False, "img"


def rolls(x, y):
    return 0.35 * np.sin(x / 17.0) * np.cos(y / 23.0) + 0.12 * np.sin(x / 5.0 + 1.0) * np.sin(y / 6.0)


def dip(deep, half, soft=6):
    """A valley ``deep`` m deep, ``half`` m from its middle to where its side is half down."""
    return lambda x, y: -deep * np.exp(-0.7 * (x / half) ** soft) + rolls(x, y)


def ground(f, w=300.0, d=190.0, step=0.5):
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
    ids = W.draw(sc, pts or [(-half, -2.0 if count > 1 else 0.0), (half, -2.0 if count > 1 else 0.0)], D.Want(use, kind, count))
    if up is not None:
        n = W.kept(sc)
        L = W.worked(sc).tracks[ids[0]].length
        W.apply(sc, n.put(D.replace(n.track(ids[0]), heights=((0.0, up), (L, up)), follow=False)), ids)
    return ids


def wires(kind=""):
    from fresing_render.blender import rail_beside as RB
    from fresing_render.core import rail_wire as RW
    o = RB.put(bpy.context.scene, RW.Wire(kind=kind))
    print("WIRE", [q.words for q in o.problems][:4], flush=True)


def add(kind, x, y=0.0, tid="t1", **more):
    from fresing_render.blender import maker_rail_works as K
    from fresing_render.blender import maker_rails as W
    sc = bpy.context.scene
    t = W.worked(sc).tracks[tid]
    m = float(t.line.locate(np.array([x]), np.array([y]))[0][0])
    if "stretch" in more:
        a, b = more["stretch"]
        mid = float(t.line.locate(np.array([0.0]), np.array([y]))[0][0])
        more["stretch"] = (mid + a, mid + b)
    wid, said = K.add(sc, kind, tid, m, **more)
    print("MADE", kind, K.get(sc, wid), said, [p.words for p in K.problems(sc, wid)], flush=True)
    return wid


def river(half=9.0, z=None, deep=2.0, x0=0.0):
    from fresing_render.blender import ops_maker_water as WA
    WA.draw_river(bpy.context.scene, [(x0 - 5.0, -94.0), (x0 + 3.0, -40.0), (x0 - 2.0, 25.0), (x0 + 5.0, 94.0)], 2 * half, deep)


def road(x0=0.0, name="street"):
    from fresing_render.blender import ops_maker_roads as RO
    RO.draw(bpy.context.scene, name, [(x0 - 6.0, -94.0), (x0, 0.0), (x0 + 8.0, 94.0)])


def shot(name, eye, at, lens=28, grey=None, size=None):
    from fresing_render.blender import maker_terrain as MT
    from fresing_render.blender import rails
    sc = bpy.context.scene
    cam = sc.camera
    if cam is None:
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
    eye = list(eye)
    t = MT.current(sc)
    if t is not None and len(eye) == 2:                      # a person's eye
        eye.append(float(t.height(np.array([eye[0]]), np.array([eye[1]]))[0]) + 1.7)
    cam.location, cam.data.lens, cam.data.clip_start, cam.data.clip_end = eye, lens, 0.05, 4000.0
    cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    r = sc.render
    r.engine = "CYCLES"
    c = sc.cycles
    c.samples, c.use_denoising, c.max_bounces = SAMPLES, True, 6
    c.transparent_max_bounces = 16
    sc.view_settings.view_transform = "AgX"
    r.resolution_x, r.resolution_y, r.resolution_percentage = *(size or SIZE), 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 88
    for g in ((GREY,) if grey is None else grey):
        m = None
        if g:
            m = bpy.data.materials.get("grey") or bpy.data.materials.new("grey")
            m.use_nodes = True
            m.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.5, 0.5, 0.5, 1)
        sc.view_layers[0].material_override = m
        rails.sync_for_render(sc)
        r.filepath = os.path.join(HERE, OUT, name + ("_grey" if g else "") + ".jpg")
        bpy.ops.render.render(write_still=True)
        print("SHOT", name, flush=True)


# kind: (valley (deep, half, soft), what lies under it, tracks, rails over the ground, the eye, what it looks at, lens, settings)
BRIDGES = {
    "concrete": ((8.5, 40, 4), "", 2, 1.8, (30, -32), (0, 0, -1.6), 26, {}),
    "beams": ((0.0, 40, 4), "road", 2, 7.0, (17, -26), (0, 0, 4.4), 26, {"stretch": (-28, 28)}),
    "girder": ((7.0, 34, 4), "river", 2, 1.8, (27, -20), (2, 0, -1.4), 26, {}),
    "half_through": ((0.0, 40, 4), "road", 2, 6.4, (14, -23), (0, 0, 4.8), 26, {"stretch": (-16, 16), "span": 32.0, "look": "blue"}),
    "truss": ((6.0, 40, 6), "river", 1, 2.4, (38, -28), (4, 0, 3.6), 27, {"stretch": (-26, 26), "span": 52.0, "look": "green"}),
    "warren": ((6.0, 52, 6), "river", 2, 2.4, (54, -36), (6, 0, 3.6), 26, {"stretch": (-42, 42), "span": 84.0, "look": "grey"}),
    "bow": ((6.0, 56, 6), "river", 2, 2.4, (60, -40), (4, 0, 5.0), 26, {"stretch": (-48, 48), "span": 96.0, "look": "red"}),
    "steel_arch": ((6.0, 66, 6), "river", 2, 2.4, (72, -50), (4, 0, 8.0), 24, {"stretch": (-60, 60), "span": 120.0}),
    "concrete_arch": ((27.0, 48, 3), "river", 2, 1.8, (62, -62), (0, 0, -9.0), 25, {"stretch": (-54, 54)}),
    "stone_arch": ((7.0, 26, 4), "river", 2, 1.6, (25, -23), (0, 0, -2.0), 26, {"stretch": (-24, 24)}),
    "brick_arch": ((0.0, 40, 4), "road", 2, 8.2, (4, -27), (-1, 0, 4.6), 26, {"stretch": (-16, 16), "span": 15.0}),
    "viaduct": ((19.0, 62, 4), "river", 2, 1.6, (62, -48), (-6, 0, -7.0), 24, {"stretch": (-74, 74)}),
    "stayed": ((7.0, 100, 8), "river", 2, 3.4, (112, -74), (-10, 0, 14.0), 22, {"stretch": (-110, 110)}),
    "lift": ((6.0, 44, 6), "river", 2, 2.6, (50, -36), (2, 0, 10.0), 22, {"stretch": (-38, 38), "span": 46.0}),
    "swing": ((6.0, 34, 6), "river", 1, 2.0, (34, -23), (2, 0, 0.0), 26, {"stretch": (-27, 27)}),
    "trestle": ((11.0, 36, 4), "", 1, 1.4, (27, -23), (-2, 0, -3.6), 25, {}),
    "culvert": ((0.0, 40, 4), "", 2, 4.4, (6, -20), (0, -6, 1.6), 30, {"stretch": (-1.9, 1.9)}),
}


def bridge(kind, half=None):
    (deep, wide, soft), under, count, up, eye, at, lens, more = BRIDGES[kind]
    ground(dip(deep, wide, soft), 340.0 if kind in ("stayed", "viaduct") else 260.0, 200.0)
    if under == "river":
        river({"stayed": 60.0, "steel_arch": 34.0, "bow": 27.0, "warren": 23.0, "lift": 20.0, "swing": 17.0, "stone_arch": 7.0, "viaduct": 8.0, "concrete_arch": 7.0, "girder": 7.0}.get(kind, 13.0), deep=1.6)
    elif under == "road":
        road()
    tracks(up, count, half=165.0 if kind in ("stayed", "viaduct") else 125.0)
    add(kind, 0.0, **dict(more))
    light(bpy.context.scene, kind)
    if kind in WIRED:
        wires()
    shot(kind, eye, at, lens)


WIRED = ("concrete", "half_through", "warren", "steel_arch", "stayed", "lift", "bow", "swing", "viaduct", "beams")


def hill(high=17.0):
    return lambda x, y: high * np.exp(-(x / 58.0) ** 4) * np.clip(1.0 - (np.abs(y) / 92.0) ** 3, 0.0, 1.0) + rolls(x, y)


MOUTHS = {"wings": {"look": "concrete"}, "stone": {"look": "stone"}, "brick": {"look": "brick"}, "rock": {"look": "concrete"}, "hood": {"look": "concrete"}, "cover": {"look": "concrete"},
          "gallery": {"look": "concrete"}, "ramp": {"look": "concrete"}}


def mouth(kind):
    side = kind == "gallery"
    f = hill()
    if side:                                                 # a slope across the track
        f = lambda x, y: hill()(x, y) * np.clip(0.5 + (y + 6.0) / 30.0, 0.0, 1.2) - 5.0 * np.clip((-y - 9.0) / 12.0, 0.0, 1.0)            # noqa: E731
    if kind == "ramp":
        f = lambda x, y: rolls(x, y) * 0.3 + 9.0                                                                                          # noqa: E731
    ground(f, 260.0, 190.0)
    ids = tracks(0.8, 2, half=125.0)
    if kind == "ramp":
        from fresing_render.blender import maker_rails as W
        from fresing_render.core import rail_draw as D
        sc = bpy.context.scene
        n = W.kept(sc)
        W.apply(sc, n.put(D.replace(n.track(ids[0]), heights=((0.0, 4.6), (105.0, 0.4), (250.0, 0.4)), follow=False)), ids)
        add("tunnel", 40.0, mouth=kind, stretch=(-62.0, 100.0), **MOUTHS[kind])
    else:
        add("tunnel", 0.0, mouth=kind, **MOUTHS[kind])
    light(bpy.context.scene, "tunnel")
    from fresing_render.blender import maker_rail_works as K
    from fresing_render.blender import rail_works as RWB
    if kind in ("wings", "hood", "cover", "gallery", "ramp", "rock"):
        wires()
    s = RWB.site(bpy.context.scene, K.get(bpy.context.scene, "w1").id)
    x = float(s.at(np.array([s.faces[0]]))[0][0, 0])
    z = float(s.at(np.array([s.faces[0]]))[0][0, 2])
    away = 12.0 + 0.9 * s.fronts[0]
    if kind == "ramp":
        shot("mouth_ramp", (x - 25.0, -9.6, z + 12.0), (x + 1.0, 1.0, z + 3.2), 24)
        return
    if side:
        shot("mouth_gallery", (x - away - 6.0, -13.0, z + 1.6), (x - 12.0, 0.0, z + 2.8), 26)
        return
    shot("mouth_" + kind, (x - away - 6.0, -5.5, z + 2.0), (x, 0.0, z + 3.9), 25)


def plants(rows):
    """[(kind, x, y, radius)] painted with the app's own plants."""
    from fresing_render.blender import maker_scatter as MS
    sc, ids = bpy.context.scene, {}
    for kind, x, y, r in rows:
        if kind not in ids:
            ids[kind] = MS.add_layer(sc, kind).id
        MS.paint(sc, ids[kind], x, y, r)


def old_town():
    """An old line on a dam through a town: brick arches over one street, a low steel bridge over the next."""
    sc = bpy.context.scene
    ground(lambda x, y: 0.4 * rolls(x, y), 300.0, 200.0)
    road(0.0)
    road(46.0, "road")
    tracks(8.2, 2, half=145.0)
    add("brick_arch", 0.0, stretch=(-30.0, 16.0), span=15.0, stuff="many", care="old")
    add("half_through", 46.0, stretch=(33.0, 61.0), span=28.0, look="green", stuff="many", care="old")
    plants([("broadleaf", -40, 34, 14), ("broadleaf", 20, 42, 12), ("broadleaf", 78, 30, 14), ("broadleaf", -55, -30, 12), ("bush", 24, -16, 5), ("bush", -26, -20, 6), ("grass", 10, -28, 24)])
    light(sc, "tunnel")
    shot("old_town", (15.5, -31.0), (3.0, 0.0, 4.4), 24, (False, True))
    shot("old_town_steel", (40.0, -25.0), (47.0, 0.0, 5.0), 26)


def high_valley():
    """A mountain line: out of the hill through cut stone, straight onto many arches over a river."""
    sc = bpy.context.scene
    f = lambda x, y: (-21.0 * np.exp(-0.7 * ((x - 45.0) / 58.0) ** 4) + 20.0 * np.exp(-((x + 95.0) / 52.0) ** 4) * np.clip(1.0 - (np.abs(y) / 96.0) ** 3, 0.0, 1.0) + 1.6 * rolls(x, y))    # noqa: E731
    ground(f, 360.0, 210.0)
    river(8.0, deep=1.5, x0=45.0)
    tracks(1.4, 2, half=170.0)
    add("tunnel", -95.0, mouth="stone", look="stone", stuff="many", care="used")
    add("viaduct", 45.0, stretch=(-22.0, 112.0), stuff="many", care="used")
    plants([("conifer", -60, 45, 22), ("conifer", -20, 58, 18), ("conifer", 110, 45, 20), ("conifer", 60, 70, 18), ("broadleaf", 20, 30, 10), ("broadleaf", 80, 30, 12), ("bush", 0, -28, 10), ("bush", 78, -26, 10),
            ("grass", 40, -40, 26), ("boulder", 40, -20, 8)])
    light(sc, "viaduct")
    shot("high_valley", (92.0, -66.0, -6.0), (18.0, 0.0, -6.5), 23)


def wide_water():
    """A main line of today over wide water: one long lattice span, a round road bridge beside it left out."""
    sc = bpy.context.scene
    ground(dip(6.0, 62.0, 6), 380.0, 220.0)
    river(44.0, deep=1.8)
    tracks(2.8, 2, half=180.0)
    add("warren", 0.0, stretch=(-54.0, 54.0), span=108.0, look="grey", stuff="many", care="used")
    wires("de_main")
    plants([("broadleaf", -84, 40, 18), ("broadleaf", 88, 36, 16), ("broadleaf", 60, 60, 14), ("bush", 66, -24, 9), ("bush", -66, -20, 9), ("grass", 74, -34, 18)])
    light(sc, "warren")
    shot("wide_water", (76.0, -44.0), (10.0, 0.0, 4.5), 24)
    # from the driver's seat of a passing train
    t = _train(-90.0, -2.0, -40.0, 2.75, 2.8)
    shot("train_bridge", *t, 24)


def new_line():
    """A fast new line: a hood before the tunnel, a concrete bridge over a road."""
    sc = bpy.context.scene
    f = lambda x, y: -6.6 * np.clip((x + 20.0) / 30.0, 0.0, 1.0) + 19.0 * np.exp(-((x + 105.0) / 52.0) ** 4) * np.clip(1.0 - (np.abs(y) / 96.0) ** 3, 0.0, 1.0) + 0.6 * rolls(x, y)      # noqa: E731
    ground(f, 380.0, 210.0)
    road(62.0, "road")
    tracks(1.2, 2, half=180.0, use="high_speed")
    add("tunnel", -105.0, mouth="hood", stuff="many", care="fresh")
    add("concrete", 62.0, stretch=(4.0, 116.0), span=28.0, stuff="many", care="fresh")
    wires("nl_fast")
    plants([("broadleaf", 20, 46, 14), ("broadleaf", 110, 44, 16), ("conifer", -70, 60, 18), ("conifer", -40, 70, 14), ("bush", 34, -22, 7), ("bush", 92, -22, 7), ("grass", 74, -30, 22)])
    light(sc, "concrete")
    shot("new_line", (88.0, -46.0), (32.0, 0.0, -1.0), 23)
    shot("train_tunnel", *_train(-22.0, -2.0, -62.0, 3.0, 1.2), 26)


def _train(x, y, to, up, z):
    """The eye of a driver ``up`` m over the rails, looking along the track."""
    return (x, y - 0.35, z + up), (to, y + 0.6, z + up - 0.35)


def care():
    """The same bridge freshly done up, used and old."""
    from fresing_render.blender import maker_rail_works as K
    sc = bpy.context.scene
    ground(dip(7.0, 34.0, 4), 260.0, 190.0)
    river(7.0, deep=1.4)
    tracks(1.8, 2, half=125.0)
    wid = add("girder", 0.0, look="green")
    light(sc, "girder")
    for c in ("fresh", "used", "old"):
        K.change(sc, wid, care=c)
        shot("care_" + c, (17.0, -17.0), (3.5, 0.0, -2.0), 28)


def amount():
    """The same bridge with few, the usual and many things round it."""
    from fresing_render.blender import maker_rail_works as K
    sc = bpy.context.scene
    ground(lambda x, y: 0.4 * rolls(x, y), 260.0, 190.0)
    road()
    tracks(7.2, 2, half=125.0)
    wid = add("concrete", 0.0, stretch=(-42.0, 42.0))
    light(sc, "concrete")
    for c in ("few", "usual", "many"):
        K.change(sc, wid, stuff=c)
        shot("amount_" + c, (56.0, -30.0), (36.0, -2.0, 3.0), 23)


MORE = {f.__name__: f for f in (old_town, high_valley, wide_water, new_line, care, amount)}


def main(argv):
    global SIZE, SAMPLES, GREY, OUT
    SIZE = [int(v) for v in option(argv, "--size", "960x600").split("x")]
    SAMPLES = int(option(argv, "--samples", "32"))
    OUT = option(argv, "--out", "img")
    GREY = "--grey" in argv
    argv = [a for a in argv if a != "--grey"]
    fresing_render.register()
    for k in argv:
        bpy.ops.wm.read_homefile(use_empty=True)
        try:
            if k in BRIDGES:
                bridge(k)
            elif k.startswith("mouth_"):
                mouth(k[6:])
            else:
                MORE[k]()
        except Exception:
            import traceback
            print("FAILED", k)
            traceback.print_exc()


if __name__ == "__main__":
    main(sys.argv[1:])
