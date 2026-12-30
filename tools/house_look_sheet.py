"""Pictures of the looks for buildings (task 1018b): the two test houses in the app's own weather, and a sample of every
look. Blender as a Python module, Cycles on the processor.

    ~/venv/bin/python tools/house_look_sheet.py --out <dir> houses [name …]      the pictures of HOUSES
    ~/venv/bin/python tools/house_look_sheet.py --out <dir> samples [look …]     a sample of every look (or those)
    ~/venv/bin/python tools/house_look_sheet.py --out <dir> cost [look …]        render time against plain paint
    ~/venv/bin/python tools/house_look_sheet.py --out <dir> repeat [look …]      looks for a repeating pattern

``--scale 0.5 --samples 24`` for a quick look.
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
import mathutils  # noqa: E402
import numpy as np  # noqa: E402

NORTH = {"wall": "brick red", "roof": "tiles_pan orange", "frame": "frame_timber white", "door": "door_panel green"}
SOUTH = {"wall": "limewash ochre", "roof": "tiles_mission", "frame": "frame_timber brown", "door": "door_boards brown",
         "shutter": "shutter_louvre green", "sill": "sill_stone sand", "gutter": "gutter copper", "chimney": "limewash ochre"}
WEATHER = {"day": dict(hour=10.5, clouds=0.25), "low": dict(hour=17.2, clouds=0.15, north=101.0), "rain": dict(hour=13.0, clouds=0.95, rain=0.5, wet=0.9, visibility=6000.0),
           "dusk": dict(hour=18.15, clouds=0.2), "night": dict(hour=20.5, clouds=0.3)}


def scene(w=1280, h=720, samples=48):
    import fresing_render
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.seed = samples, True, 1
    sc.cycles.adaptive_threshold = 0.02
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    return sc


def sky(sc, kind="day", latitude=46.0, day=130):
    """The app's own sky and weather; the sun comes from the front's right by day."""
    from fresing_render.blender import building_looks as L
    from fresing_render.blender import weather, weather_look
    s = sc.fresing
    s.background = "SKY"
    wx = s.weather
    wx.enabled = True
    st = weather.state(sc)
    from dataclasses import replace
    st = replace(st, use_date=False, latitude=latitude, **{**dict(north=70.0, rain=0.0, wet=0.0, low_clouds=0.0, visibility=30000.0, wind=2.0), **WEATHER[kind]})
    weather.put_state(sc, st)
    weather.changed(sc)
    weather_look.add_objects(sc, [o for o in sc.objects if o.type == "MESH" and o.name.startswith(("house", "ground", "across", "street"))])
    L.set_hour(sc, WEATHER[kind]["hour"])
    for ob in [o for o in sc.objects if o.name.startswith("lantern")]:
        ob.hide_render = kind not in ("dusk", "night")


def camera(sc, at, look, lens=35.0):
    c = bpy.data.objects.get("cam") or bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    if c.name not in sc.collection.objects:
        sc.collection.objects.link(c)
    c.data.lens, c.data.clip_start, c.data.clip_end = lens, 0.05, 4000.0
    c.location = at
    c.rotation_euler = (mathutils.Vector(look) - mathutils.Vector(at)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = c
    from fresing_render.blender import cameras
    cameras.update_pixel_angle(sc)


def plain(name, colour, rough=0.9, vary=0.0, scale=1.0):
    from fresing_render.blender.maker_looks import T, lin
    mat = bpy.data.materials.new(name)
    t = T(mat)
    n = t.noise(t.obj(), scale, 5.0, 0.65)
    t.out(t.bsdf(t.scale_col(lin(colour), t.rng(n, 0.3, 0.7, 1 - vary, 1 + vary)), rough))
    return mat


def slab(name, x0, x1, y0, y1, z, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def surroundings(sc):
    """Grass, a pavement, a road, and a row across the street that shows in the panes."""
    import house_look_model as M
    slab("ground", -1500, 1500, -1500, 1500, -0.02, plain("grass", (0.30, 0.34, 0.17), 0.95, 0.35, 0.8))
    slab("street", -400, 400, -11.5, -4.5, 0.012, plain("asphalt", (0.30, 0.30, 0.30), 0.9, 0.12, 3.0))
    slab("street pavement", -400, 400, -4.5, -1.8, 0.03, plain("slabs", (0.55, 0.53, 0.50), 0.9, 0.12, 2.0))
    for i, x in enumerate((-13.0, 13.0)):                                 # street lanterns, lit in the evening
        li = bpy.data.lights.new("lantern", "POINT")
        li.energy, li.color, li.shadow_soft_size = 70.0, (1.0, 0.72, 0.42), 0.12
        ob = bpy.data.objects.new(f"lantern {i}", li)
        ob.location = (x, -6.5, 5.0)
        sc.collection.objects.link(ob)
    for i, (w, looks) in enumerate(((9.0, dict(NORTH, wall="render_smooth cream", roof="slate")), (7.0, dict(NORTH, wall="brick dark")),
                                    (11.0, dict(NORTH, wall="render_smooth white", roof="tiles_concrete")), (8.0, dict(NORTH, wall="brick yellow")))):
        ob = M.house(f"across {i}", (0, 0, 0), 0.11 + i * .23, "lived", w=w, eaves=5.5 + i % 2 * 1.5, looks=looks, side=False)
        ob.rotation_euler = (0, 0, math.pi)
        ob.location = (6 + sum((9.0, 7.0, 11.0, 8.0)[:i + 1]) - 14, -18, 0)


def pair(ages=("lived", "lived"), a=None, b=None):
    import house_look_model as M
    M.house("house a", (-9.2, 0, 0), 0.31, ages[0], looks=dict(NORTH, **(a or {})))
    M.house("house b", (0.6, 0, 0), 0.72, ages[1], w=9.0, d=9.5, eaves=6.3, pitch=20.0, bays=3, looks=dict(SOUTH, **(b or {})))


EYE = ((-1.5, -15.5, 1.7), (0.0, 0.0, 3.3), 24.0)
HOUSES = {      # name: (weather, camera, what stands there)
    "day_15": ("day", EYE, {}), "low_15": ("low", EYE, {}), "rain_15": ("rain", EYE, {}), "night_15": ("night", EYE, {}),
    "dusk_15": ("dusk", EYE, {}),
    "day_3a": ("day", ((-4.2, -3.0, 1.7), (-5.1, 0, 1.75), 28.0), {}), "day_3b": ("day", ((4.4, -3.0, 1.7), (5.3, 0, 1.75), 28.0), {}),
    "low_3a": ("low", ((-4.2, -3.0, 1.7), (-5.1, 0, 1.75), 28.0), {}), "low_3b": ("low", ((4.4, -3.0, 1.7), (5.3, 0, 1.75), 28.0), {}),
    "rain_3a": ("rain", ((-4.2, -3.0, 1.7), (-5.1, 0, 1.75), 28.0), {}), "rain_3b": ("rain", ((4.4, -3.0, 1.7), (5.3, 0, 1.75), 28.0), {}),
    "night_3a": ("night", ((-4.2, -3.0, 1.7), (-5.1, 0, 1.75), 28.0), {}), "night_3b": ("night", ((4.4, -3.0, 1.7), (5.3, 0, 1.75), 28.0), {}),
    "day_100": ("day", ((-82, -60, 6), (0.5, 0, 4.0), 125.0), {}), "low_100": ("low", ((-82, -60, 6), (0.5, 0, 4.0), 125.0), {}),
    "rain_100": ("rain", ((-82, -60, 6), (0.5, 0, 4.0), 125.0), {}), "night_100": ("night", ((-82, -60, 6), (0.5, 0, 4.0), 125.0), {}),
    "above": ("day", ((-14, -19, 15), (-.5, 2, 5), 30.0), {}),
    "grey": ("low", EYE, {"grey": 1}), "relief": ("low", EYE, {"grey": 2}),
    "relief_3a": ("low", ((-4.2, -3.0, 1.7), (-5.1, 0, 1.75), 28.0), {"grey": 2}),
    **{f"age_{a}": ("day", EYE, {"ages": (a, a)}) for a in ("new", "lived", "old", "rundown")},
    "other_1": ("day", EYE, {"a": {"wall": "brick_flemish brown", "roof": "slate", "door": "door_panel blue"},
                             "b": {"wall": "stone_rubble honey", "roof": "tiles_plain brown", "shutter": "shutter_boards blue", "door": "door_boards blue",
                                   "chimney": "stone_rubble honey", "gutter": "gutter zinc"}}),
    "other_2": ("day", EYE, {"a": {"wall": "boards_lying red", "roof": "sheet_seam anthracite", "door": "door_panel white", "chimney": "brick red"},
                             "b": {"wall": "half_timber white", "roof": "tiles_beaver red", "shutter": None, "frame": "frame_timber green", "door": "door_boards green",
                                   "chimney": "brick red", "gutter": "gutter zinc"}}),
    "other_3": ("day", EYE, {"a": {"wall": "brick yellow", "roof": "reed", "frame": "frame_plastic cream", "door": "door_boards green"},
                             "b": {"wall": "render_rough white", "roof": "tiles_concrete anthracite", "shutter": None, "frame": "frame_alu anthracite",
                                   "door": "door_panel grey", "chimney": "render_rough white", "gutter": "gutter zinc"}}),
}


def render(sc, path):
    t0 = time.perf_counter()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return time.perf_counter() - t0


def do_houses(a):
    todo = a.names or list(HOUSES)
    last = None
    for name in sorted(todo, key=lambda n: (str(HOUSES[n][2]), HOUSES[n][0])):
        kind, cam, what = HOUSES[name]
        if last != str(what):
            sc = scene(int(1600 * a.scale), int(900 * a.scale), a.samples)
            surroundings(sc)
            pair(what.get("ages", ("lived", "lived")), what.get("a"), what.get("b"))
            if what.get("grey") == 2:                                 # the looks' own relief, their colours taken away
                for m in bpy.data.materials:
                    if m.get("fr_house_key") and not m["fr_house_key"].startswith("glass"):
                        for nd in [n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"]:
                            for k, v in (("Base Color", (0.6, 0.6, 0.6, 1)), ("Roughness", 0.9), ("Metallic", 0.0)):
                                for ln in list(nd.inputs[k].links):
                                    m.node_tree.links.remove(ln)
                                nd.inputs[k].default_value = v
            elif what.get("grey"):
                g = plain("grey", (0.6, 0.6, 0.6), 0.9)
                bpy.context.view_layer.material_override = g
            last = str(what)
        sky(sc, kind)
        camera(sc, *cam)
        print(name, f"{render(sc, os.path.join(a.out, name + '.png')):.1f} s", flush=True)


def lamp(sc, el=32.0, az=-52.0):
    """A plain sky and a sun from the left for the samples."""
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.68, 0.9, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.42
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc.view_settings.view_transform = "Khronos PBR Neutral"
    sun.data.energy, sun.data.angle = 4.2, 0.01
    e, z = math.radians(el), math.radians(az)
    d = mathutils.Vector((math.cos(e) * math.sin(z), -math.cos(e) * math.cos(z), math.sin(e)))
    sun.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    sc.collection.objects.link(sun)
    from fresing_render.blender import building_looks as L
    L.set_hour(sc, 11)


def one_sample(a, field, choice, name, age="lived"):
    import house_look_model as M
    sc = scene(int(720 * a.scale), int(480 * a.scale), a.samples)
    lamp(sc)
    if field == "roof":
        flat = choice.startswith("bitumen")
        M.sample("s", field, choice, size=(9, 9), slope=6 if flat else 42, age=age)
        camera(sc, (3.6, -3.0, 4.4) if not flat else (4.5, -2.6, 2.6), (4.5, 2.2, 2.2) if not flat else (4.5, 3.0, .3), 40)
    elif field == "glass":
        for i in range(3):
            M.sample(f"s{i}", field, choice, at=(i * 1.5, 0, 0), size=(1.3, 1.5), number=.21 + i * .29, age=age)
        slab("behind", -20, 20, -30, 0.3, -1.0, plain("g", (0.4, 0.42, 0.36), 0.9, 0.2))
        camera(sc, (1.2, -3.6, .7), (2.1, 0, .75), 30)
    elif choice.startswith(("curtain", "half_timber")):
        M.sample("s", field, choice, size=(14, 10.5), age=age)
        camera(sc, (4.2, -11, 1.7), (7, 0, 4.4), 32)
    else:
        big = field == "wall"
        M.sample("s", field, choice, size=(4.2, 2.8) if big else (3.0, 2.1), age=age)
        camera(sc, (1.5, -3.2, 1.45) if big else (1.2, -2.6, 1.0), (2.1, 0, 1.4) if big else (1.5, 0, 1.03), 35)
    print(name, f"{render(sc, os.path.join(a.out, name + '.png')):.1f} s", flush=True)


def do_samples(a):
    from fresing_render.core import building_looks as BL
    for lk in BL.LOOKS:
        if a.names and lk.id not in a.names:
            continue
        one_sample(a, lk.fits[0], lk.id, f"s_{lk.id}")


def do_colours(a):
    for spec in a.names:                                         # "wall=brick yellow"
        f, c = spec.split("=")
        c, _, age = c.partition("@")
        one_sample(a, f, c, "c_" + (c + (" " + age if age else "")).replace(" ", "_"), age or "lived")


def do_cost(a):
    """The time rule as the workshop's looks measure it: a whole picture (the two houses from the street, the app's sky)
    with one look on every face it fits, against the same picture with plain paint there. ``all`` = every look at once.
    Fixed samples, no denoiser; the faces the look does not go on are plain in both."""
    from fresing_render.core import building_looks as BL
    from fresing_render.blender import building_looks as L
    sc = scene(int(800 * a.scale), int(450 * a.scale), a.samples)
    sc.cycles.use_denoising = sc.cycles.use_adaptive_sampling = False
    surroundings(sc)
    pair()
    sky(sc)
    camera(sc, *EYE)
    slots = [(ob, i, sl.material) for ob in sc.objects if ob.name.startswith("house") for i, sl in enumerate(ob.material_slots)]
    fields = [next(f for f in BL.FIELDS if _is_on(f, m)) for _o, _i, m in slots]
    paint = {}
    for _ob, _i, m in slots:
        q = paint[m] = bpy.data.materials.new("paint")
        q.use_nodes = True
        b = q.node_tree.nodes["Principled BSDF"].inputs
        b["Base Color"].default_value = m.diffuse_color
        b["Roughness"].default_value = 0.6

    def seconds(where, n=3):
        for (ob, i, m), f in zip(slots, fields):
            ob.data.materials[i] = where(f, m) or paint[m]
        return min(render(sc, os.path.join(a.out, "_cost.png")) for _ in range(n))

    seconds(lambda f, m: None, 1)
    base = seconds(lambda f, m: None)
    print(f"plain paint {base:.2f} s", flush=True)
    if not a.names or "all" in a.names:
        s = seconds(lambda f, m: m)
        print(f"{'all together':16s} {s:5.2f} s  {s / base:4.2f} x", flush=True)
    for lk in BL.LOOKS:
        if a.names and lk.id not in a.names:
            continue
        f0 = next((f for f in ("wall", "roof", *lk.fits) if f in lk.fits), lk.fits[0])
        s = seconds(lambda f, m: L.material(f0, lk.id, "lived") if f == f0 else None, 2)
        print(f"{lk.id:16s} {s:5.2f} s  {s / base:4.2f} x", flush=True)
    print(f"plain paint again {seconds(lambda f, m: None):.2f} s")


def _is_on(field, m):
    from fresing_render.core import building_looks as BL
    lid = m.get("fr_house_key", "").split(":")[0]
    return lid in BL.LOOK and field in BL.LOOK[lid].fits


def do_repeat(a):
    """No pattern that comes back: the look on a wall (roof) of 60 x 40 m seen square on from 5 to 200 m, its colour alone; what is
    left after the looks' own small module (< 1.2 m or 6 pixels) is smoothed away is compared with itself, moved: 1 = it repeats."""
    import house_look_model as M
    from fresing_render.core import building_looks as BL
    from fresing_render.blender import cameras
    for lk in BL.LOOKS:
        if (a.names and lk.id not in a.names) or lk.fits[0] not in ("roof", "wall"):
            continue
        out = []
        for dist in (5, 15, 50, 100, 200):
            sc = scene(300, 200, 16)
            sc.cycles.use_denoising = False
            sc.view_settings.view_transform = "Raw"
            sc.render.image_settings.color_depth = "16"
            w = bpy.data.worlds.new("w")
            sc.world = w
            w.use_nodes = True
            w.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.5, 0.5, 1)
            M.sample("s", lk.fits[0], lk.id, size=(240, 160), age="lived")
            camera(sc, (120, -dist, 60), (120, 0, 60), 50)
            path = os.path.join(a.out, "_rep.png")
            render(sc, path)
            im = bpy.data.images.load(path)
            px = np.array(im.pixels[:], np.float32).reshape(200, 300, 4)[..., :3].mean(-1)
            px = px / max(px.mean(), 1e-6) - 1
            pixel = dist * 36 / 50 / 300
            f = np.fft.rfft2(px * np.outer(np.hanning(200), np.hanning(300)))
            fy, fx = np.meshgrid(np.fft.fftfreq(200), np.fft.rfftfreq(300), indexing="ij")
            keep = np.exp(-((np.hypot(fx, fy) * max(1.2 / pixel, 6.0)) ** 2) * 2)
            keep[np.hypot(fx, fy) < 1 / 90] = 0
            f = f * keep
            ac = np.fft.irfft2(np.abs(f) ** 2, s=(200, 300))
            amp = float(np.sqrt(max(ac[0, 0], 0))) / 60000 * 100
            ac = ac / max(ac[0, 0], 1e-12)
            lag = np.hypot(*np.meshgrid(np.minimum(np.arange(200), 200 - np.arange(200)), np.minimum(np.arange(300), 300 - np.arange(300)), indexing="ij"))
            out.append(f"{dist} m {float(ac[lag > max(3.0 / pixel, 15)].max()) if (lag > max(3.0 / pixel, 15)).any() else 0:.2f} ({float(np.std(np.fft.irfft2(f, s=(200, 300)))) * 100:.1f} %)")
        print(f"{lk.id:16s} " + "  ".join(out), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("houses", "samples", "colours", "cost", "repeat"))
    ap.add_argument("names", nargs="*")
    ap.add_argument("--out", required=True)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--samples", type=int, default=64)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    {"houses": do_houses, "samples": do_samples, "colours": do_colours, "cost": do_cost, "repeat": do_repeat}[a.what](a)
