"""Pictures of drawn buildings (task 1018c): Blender as a Python module, Cycles on the processor, the app's own sky and weather.

    ~/venv/bin/python tools/building_picture.py --out <dir> [--scale 0.5 --samples 24] <name …>        pictures of PICTURES
    ~/venv/bin/python tools/building_picture.py --out <dir> measure                                     200 at light, 1,000 at block

With 1018b's looks when ``blender/building_looks.py`` is there; else plain colours.
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import bpy  # noqa: E402
import mathutils  # noqa: E402

WEATHER = {"day": dict(hour=11.0, clouds=0.25, north=50.0), "low": dict(hour=17.2, clouds=0.15, north=101.0), "alley": dict(hour=12.0, clouds=0.25, north=-15.0), "rear": dict(hour=12.0, clouds=0.25, north=215.0), "dusk": dict(hour=18.15, clouds=0.2)}


def scene(w=1600, h=900, samples=48):
    import fresing_render
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.seed, sc.cycles.adaptive_threshold = samples, True, 1, .02
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    return sc


def sky(sc, kind="day", latitude=46.0):
    from dataclasses import replace
    from fresing_render.blender import weather, weather_look
    s = sc.fresing
    s.background = "SKY"
    s.weather.enabled = True
    st = replace(weather.state(sc), use_date=False, latitude=latitude,
                 **{**dict(north=70.0, rain=0.0, wet=0.0, low_clouds=0.0, visibility=30000.0, wind=2.0), **WEATHER[kind]})
    weather.put_state(sc, st)
    weather.changed(sc)
    weather_look.add_objects(sc, [o for o in sc.objects if o.type == "MESH"])
    try:
        from fresing_render.blender import building_looks as L
        L.set_hour(sc, WEATHER[kind]["hour"])
    except ImportError:
        pass
    for ob in sc.objects:
        if ob.name.startswith("lantern"):
            ob.hide_render = kind != "dusk"


def camera(sc, at, look, lens=35.0):
    from fresing_render.blender import cameras
    c = bpy.data.objects.get("cam") or bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    if c.name not in sc.collection.objects:
        sc.collection.objects.link(c)
    c.data.lens, c.data.clip_start, c.data.clip_end = lens, 0.05, 4000.0
    c.location = at
    c.rotation_euler = (mathutils.Vector(look) - mathutils.Vector(at)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = c
    cameras.update_pixel_angle(sc)


def plain(name, colour, rough=0.9, vary=0.0, scale=1.0):
    from fresing_render.blender.maker_looks import T, lin
    mat = bpy.data.materials.new(name)
    t = T(mat)
    t.out(t.bsdf(t.scale_col(lin(colour), t.rng(t.noise(t.obj(), scale, 5.0, 0.65), 0.3, 0.7, 1 - vary, 1 + vary)), rough))
    return mat


def slab(name, x0, x1, y0, y1, z, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def ground(sc, wide, pave, soft=True):
    """A road along x with its middle at y = 0, pavements beside it, gardens or paving up to the houses."""
    if soft:
        slab("grass", -1500, 1500, -1500, 1500, -.03, plain("grass", (.27, .33, .15), .95, .4, .9))
    else:
        slab("grass", -1500, 1500, -1500, 1500, -.03, plain("paving far", (.47, .44, .40), .9, .15, 1.2))
    h = wide / 2
    slab("street", -400, 400, -h, h, .02, plain("asphalt", (.29, .29, .29), .9, .14, 2.0) if soft else plain("sets", (.40, .37, .33), .85, .2, 7.0))
    m, k = plain("slabs", (.52, .50, .47), .9, .12, 2.0), plain("kerb", (.62, .61, .58), .85, .06, 3.0)
    for s in (-1, 1):
        a, b = sorted((s * h, s * (h + pave)))
        slab("pavement", -400, 400, a, b, .10 if soft else .04, m)
        a, b = sorted((s * h, s * (h + .14)))
        for x0 in (-400,):
            me = slab("kerb", x0, 400, a, b, .115 if soft else .045, k)
            if soft:
                f = slab("kerb face", x0, 400, 0, .12, 0, k)
                f.rotation_euler = (math.pi / 2 if s > 0 else -math.pi / 2, 0, 0)
                f.location = (0, s * h, 0 if s > 0 else .12)
        del me
    for i in range(-3, 4):
        li = bpy.data.lights.new("lantern", "POINT")
        li.energy, li.color, li.shadow_soft_size = 160.0, (1.0, .74, .46), .15
        ob = bpy.data.objects.new(f"lantern {i}", li)
        ob.location = (i * 24.0 + 5, -(h + .5), 5.2)
        sc.collection.objects.link(ob)


def grey(sc):
    bpy.context.view_layer.material_override = plain("grey", (.6, .6, .6), .9)


def render(sc, path):
    t0 = time.perf_counter()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return time.perf_counter() - t0


# ----------------------------------------------------------------------------------------------------------------------
# what stands there
# ----------------------------------------------------------------------------------------------------------------------
STREETS = {     # style: (kinds, year, road, pavement, setting, place, soft, number)
    "nl_thirties": ({"row": 1}, 1934, 6.0, 2.0, "suburb", "NL", True, 29),
    "it_old_town": ({"row": 1, "shop": 1}, 1780, 5.0, 1.2, "town", "IT", False, 27),
    "gb_thirties": ({"semi": 3, "detached": 1}, 1934, 6.5, 2.2, "suburb", "GB", True, 15),
}


def homes(style, half=70.0, sides=(1, -1)):
    from fresing_render.core import building_rows as R
    kinds, year, wide, pave, setting, place, soft, number = STREETS[style]
    s = R.street([(-half, 0), (half, 0)], number, kinds, styles=style, width=wide + 2 * pave, sides=sides, place=place, year=year, setting=setting)
    return s.buildings, wide, pave, soft


CLOSE = 0.0                                   # --close: up to how many metres from the camera a house is drawn for 1 m


def level_of(b, eye, near=16.0, far=70.0):
    """Which level a building gets from here."""
    from fresing_render.blender import buildings as BL
    from fresing_render.core import building as B
    d = min(math.dist(eye[:2], q) for o in B.outline(b) for q in o)
    return BL.level_at(d, CLOSE, near, far)


def do_street(sc, style, eye, near=16.0, far=90.0):
    from fresing_render.blender import buildings as BL
    bs, wide, pave, soft = homes(style)
    ground(sc, wide, pave, soft)
    BL.street(bs, lambda b: level_of(b, eye, near, far))
    from fresing_render.core import building_gen as G                  # a house across the end closes the view
    e = G.make(next(iter(kinds_of(style))), 41, style=style)
    from fresing_render.core import building as B
    ys = [q[0] for o in B.outline(e) for q in o]
    e.at, e.turn = [76.0, (min(ys) + max(ys)) / 2], -90.0
    BL.add(e, "light", "Building end")
    return bs


def kinds_of(style):
    return STREETS[style][0]


def one(kind, number, style, level="full", at=(0, 0), turn=0.0, **fixed):
    from fresing_render.blender import buildings as BL
    from fresing_render.core import building_gen as G
    b = G.make(kind, number, style=style, fixed=fixed or None)
    b.at, b.turn = list(at), turn
    BL.add(b, "close" if CLOSE and level == "full" else level, f"Building {kind} {style} {number}")
    return b


PICTURES = {}
for _s, _eye, _look in (("nl_thirties", (-14.0, -3.6, 1.65), (6.0, 5.5, 3.2)), ("it_old_town", (-13.0, -2.4, 1.65), (3.0, 4.0, 4.4)), ("gb_thirties", (-15.0, -3.6, 1.65), (5.0, 8.0, 3.0))):
    for _k in ("day", "dusk"):
        PICTURES[f"{_s}_{_k}"] = (_s, "alley" if _s == "it_old_town" and _k == "day" else _k, (_eye, _look, 24.0), {})
    PICTURES[f"{_s}_grey"] = (_s, "alley" if _s == "it_old_town" else "day", (_eye, _look, 24.0), {"grey": 1})
    PICTURES[f"{_s}_above"] = (_s, "day", ((-26.0, -24.0, 22.0), (2.0, 4.0, 2.0), 32.0), {"near": 30.0})


def near_house(style, kind, number, **fixed):
    def make(sc):
        _s, _y, wide, pave, *_r = STREETS[style]
        ground(sc, 6.0, 2.0, STREETS[style][6])
        for ob in [o for o in sc.objects if o.type in ("MESH", "LIGHT")]:
            ob.location.y -= 9.0
        one(kind, number, style, "full", **fixed)
    return make


HOUSE = (("nl_thirties", "row", 24, 1.3), ("it_old_town", "shop", 75, .6), ("gb_thirties", "semi", 68, -.4))     # …, where the 3 m picture looks
for _s, _k, _n, _x in HOUSE:
    PICTURES[f"{_s}_3m"] = (near_house(_s, _k, _n), "day", ((_x - 1.8, -3.0, 1.65), (_x, 0, 1.9), 22.0), {})
    PICTURES[f"{_s}_house"] = (near_house(_s, _k, _n), "day", ((-6.5, -13.0, 1.65), (0, 0, 4.1), 27.0), {})
    PICTURES[f"{_s}_house_grey"] = (near_house(_s, _k, _n), "day", ((-6.5, -13.0, 1.65), (0, 0, 4.1), 27.0), {"grey": 1})


MORE = {"nl_thirties": (("detached", 24), ("semi", 71)), "it_old_town": (("detached", 67), ("row", 77)), "gb_thirties": (("detached", 24), ("shop", 4))}
for _s, _t in MORE.items():
    for _i, (_k, _n) in enumerate(_t):
        PICTURES[f"{_s}_more{_i + 1}"] = (near_house(_s, _k, _n), "day", ((-9.0, -17.0, 1.65), (0, 0, 6.6 if (_s, _k) == ("it_old_town", "row") else 4.0), 20.0 if (_s, _k) == ("it_old_town", "row") else 27.0), {})


for _s, (_first, _second) in MORE.items():
    PICTURES[f"{_s}_back"] = (near_house(_s, *_first), "rear", ((9.0, 34.0, 8.0), (0, 11, 3.0), 30.0), {})


def three(style, kind, number, levels=("block", "light", "full")):
    """The same house at its levels side by side."""
    def make(sc):
        ground(sc, 6.0, 2.0, STREETS[style][6])
        for ob in [o for o in sc.objects if o.type in ("MESH", "LIGHT")]:
            ob.location.y -= 9.0
        from fresing_render.core import building as B
        from fresing_render.core import building_gen as G
        q = [p for o in B.outline(G.make(kind, number, style=style)) for p in o]
        w = max(p[0] for p in q) - min(p[0] for p in q) + 4.0
        for k, lv in enumerate(levels):
            one(kind, number, style, lv, at=((k - (len(levels) - 1) / 2) * w - 3, 0))
    return make


for _s, _k, _n, _x in HOUSE:
    PICTURES[f"{_s}_levels"] = (three(_s, _k, _n), "day", ((-3.0, -26.0, 2.2), (0, 0, 4.9), 26.0 if _s == "it_old_town" else 31.0), {})
    for _d, _lv in ((25, "light"), (120, "block")):
        for _l in (_lv, "full"):
            PICTURES[f"{_s}_{_d}m_{_l}"] = (three(_s, _k, _n, (_l,)), "day", ((-_d * .45, -_d * .89, 1.7 if _d < 50 else 9.0), (0, 0, 4.5), 1.15 * _d + 6), {"size": .5})


def measure(a):
    """200 buildings of a street plan at the light level, 1,000 at block: time, triangles, memory, a picture's time."""
    from fresing_render.blender import buildings as BL
    from fresing_render.core import building_draw as D
    from fresing_render.core import building_gen as G
    from fresing_render.core import building_kinds as K

    def memory():
        for line in open("/proc/self/status"):
            if line.startswith("VmRSS"):
                return int(line.split()[1]) / 1024
    for many, level, joined in ((200, "light", False), (1000, "block", True)):
        sc = scene(int(1600 * a.scale), int(900 * a.scale), a.samples)
        slab("grass", -1500, 1500, -1500, 1500, .02, plain("grass", (.27, .33, .15), .95, .4, .9))
        styles, kinds = ("nl_thirties", "it_old_town", "gb_thirties"), [k for k in K.KINDS if k not in ("tower", "carpark")]
        across = 14 if many == 200 else 32
        homes_ = ["row", "detached", "semi", "shop", "flats", "row", "detached", "farm"]
        t = time.perf_counter()
        bs = []
        for n in range(many):
            b = G.make(homes_[n % 8] if n % 5 else kinds[n // 5 % len(kinds)], n, style=styles[n % 3])
            b.at, b.turn = [(n % across - across / 2) * 34.0, (n // across) * 34.0], 0.0
            bs.append(b)
        t1 = time.perf_counter()
        ds = [D.draw(b, level) for b in bs]
        t2 = time.perf_counter()
        m0 = memory()
        obs = BL.street(bs, level, joined=joined)
        t3 = time.perf_counter()
        bpy.context.view_layer.update()
        tri = sum(d.triangles() for d in ds)
        print(f"{many} at {level}: made up {t1 - t:.1f} s, drawn {t2 - t1:.1f} s, objects (with every material new) {t3 - t2:.1f} s, {len(obs)} objects, "
              f"{len(BL.library().objects) if not joined else 0} shared pieces, {tri:,} triangles ({tri // many} each), memory +{memory() - m0:.0f} MB", flush=True)
        print(f"   {len(bpy.data.materials)} materials", flush=True)
        bpy.data.batch_remove([o for o in sc.objects if o.name.startswith("Building")])
        t4 = time.perf_counter()
        obs = BL.street(bs, level, joined=joined)
        print(f"   the same again, materials and pieces there: {time.perf_counter() - t4:.1f} s", flush=True)
        sky(sc, "day")
        d = across * 34.0
        camera(sc, (-d * .55, -d * .5, d * .28), (0, d * .2, 0), 30.0)
        print(f"   picture {sc.render.resolution_x} x {sc.render.resolution_y}, {a.samples} samples: {render(sc, os.path.join(a.out, f'measure_{level}.png')):.1f} s, memory {memory():.0f} MB", flush=True)


def do(a, name):
    style, kind, cam, more = PICTURES[name]
    k = a.scale * PICTURES[name][3].get("size", 1.0)
    sc = scene(int(1600 * k), int(900 * k), a.samples)
    t0 = time.perf_counter()
    if callable(style):
        style(sc)
    else:
        do_street(sc, style, cam[0], more.get("near", 16.0))
    if more.get("grey"):
        grey(sc)
    sky(sc, kind)
    camera(sc, *cam)
    sc.fresing.exposure = {"alley": 1.5, "dusk": 1.6}.get(kind, 0.6)
    t1 = time.perf_counter()
    print(name, f"made {t1 - t0:.1f} s, picture {render(sc, os.path.join(a.out, name + '.png')):.1f} s", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--close", type=float, default=0.0, metavar="METRES", help="houses up to so far from the camera at the level close; single houses too")
    a = ap.parse_args()
    CLOSE = a.close
    os.makedirs(a.out, exist_ok=True)
    if a.names == ["measure"]:
        measure(a)
        sys.exit()
    for n in (list(PICTURES) if a.names == ["all"] else a.names):
        do(a, n)
