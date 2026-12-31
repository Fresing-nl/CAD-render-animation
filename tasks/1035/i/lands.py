"""Invented land for the pictures of task 1035i, on the app's own ground and water. ``lands.py <out> SCENE [SCENE …]
[--view eye|air|top] [--engine C|E] [--size WxH] [--samples n] [--as KIND] [--old] [--grey] [--tag x]``.

SCENE: polder (canal), ditch (duckweed), tarn (alpine lake with a glacier river), peat (moor brook), bay (white sand, the
sea), mouth (a brown river into a blue sea), meet (a river from clear to dark, a flood stream into it), pond (algae)."""
import argparse
import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.abspath(os.path.join(HERE, "..", "..", "..")), HERE]
import basin  # noqa: E402
import fresing_render  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402
from fresing_render.core import water as W  # noqa: E402
from fresing_render.core import water_kinds as K  # noqa: E402

GROUND = {"polder": "grass", "ditch": "grass", "pond": "grass", "tarn": "gravel", "peat": "heath", "bay": "sand", "mouth": "sand",
          "meet": "grass"}


def noise(X, Y, size, seed, octaves=5):
    out, k = 0.0, 1.0
    for i in range(octaves):
        out = out + k * (K._noise(X / size * 2 ** i + 17.3 * i, Y / size * 2 ** i - 9.1 * i, seed + i) - 0.5)
        k *= 0.5
    return out


def build(name, sc):
    """The ground (its base heights) and the water of a scene; returns (camera places, the sun's height and turn)."""
    from fresing_render.blender import maker_terrain as MT
    from fresing_render.blender import maker_water as MW
    size = {"mouth": 480.0, "meet": 360.0, "tarn": 300.0, "bay": 260.0}.get(name, 120.0)
    t = T.Terrain.new(size, size, 0.5 if size < 200 else 1.0, centre=(0.0, 0.0))
    ny, nx = t.shape
    X, Y = np.meshgrid(t.origin[0] + np.arange(nx) * t.step, t.origin[1] + np.arange(ny) * t.step)
    cx = cy = 0.0
    x, y = X - cx, Y - cy
    R = lambda pts: tuple((cx + a, cy + b) for a, b in pts)      # noqa: E731
    n = noise(X, Y, 30.0, 4)
    s = T.smoothstep
    add = []
    if name in ("polder", "ditch"):
        w = 11.0 if name == "polder" else 4.6
        mid = 1.5 * np.sin(y / 40.0)
        h = 0.10 * n + 0.05
        add.append(W.River(points=R(((1.5 * math.sin(a / 40.0), a) for a in range(-56, 57, 14))), levels=(-0.55,) * 9, width=w,
                           depth=1.6 if name == "polder" else 0.8, bank=1.1, id="river 1",
                           look=K.pick("CANAL" if name == "polder" else "DITCH").text()))
        view = {"eye": ((-w / 2 - 1.6, -30, 1.65), (3.0, 6, -0.6), 28), "air": ((-22, -50, 26), (0, 2, -1), 32), "top": ((0, 0, 60), (0, 0.01, 0), 35)}
        sun = (38, 150)
    elif name == "pond":
        h = 0.5 * n + 0.2
        a = np.linspace(0, 2 * np.pi, 26)[:-1]
        r = 13 * (1 + 0.16 * np.sin(2 * a + 1) + 0.10 * np.sin(3 * a))
        add.append(W.Pond(outline=R(zip(1.5 * r * np.cos(a), r * np.sin(a))), level=-0.35, depth=1.6, bank=2.5, id="pond 1",
                          look=K.pick("ALGAE").text()))
        view = {"eye": ((-4, -20.5, 1.7), (2, 4, -0.9), 28), "air": ((-12, -46, 28), (0, 0, 0), 32), "top": ((0, 0, 60), (0, 0.01, 0), 35)}
        sun = (45, 150)
    elif name == "tarn":
        d = np.hypot(x * 0.8, y)
        h = 0.15 * np.maximum(d - 52, 0) + 0.0022 * np.maximum(d - 60, 0) ** 2 * (0.4 + 0.6 * s(-40, 60, y)) - 7.5 * s(58, 18, d) \
            + (0.6 + 0.10 * np.maximum(d - 60, 0)) * n * s(30, 60, d) + 0.10 * noise(X, Y, 3.0, 9)
        lake = W.Lake(seed=(cx, cy), level=-0.9, id="lake 1", look=K.pick("ALPINE").text())
        add.append(lake)
        view = {"eye": ((-14, -58, 1.9), (4, 0, -1.8), 26), "air": ((-30, -95, 40), (0, 0, -2), 30), "top": ((0, 0, 170), (0, 0.01, 0), 35)}
        sun = (42, 160)
    elif name == "peat":
        h = 0.8 * n + 0.02 * np.abs(x) + 0.3
        pts = [(5 * math.sin(a / 13.0), a) for a in range(-56, 57, 7)]
        add.append(W.River(points=R(pts), levels=tuple(-0.25 - 0.004 * (a + 56) for a in range(-56, 57, 7))[::1], width=5.0, depth=0.75,
                           bank=2.2, id="river 1", look=K.pick("PEAT").text()))
        view = {"eye": ((-3.6, -22, 1.6), (1.2, -13, -0.7), 26), "air": ((-10, -46, 26), (0, 0, 0), 32), "top": ((0, 0, 60), (0, 0.01, 0), 35)}
        sun = (40, 150)
    elif name in ("bay", "mouth"):
        shore = 18 * np.sin(x / 55.0) + 8 * np.sin(x / 21.0 + 1)
        q = -(y - shore)                                            # m out of the shore line (the sea lies to -y)
        h = np.where(q < 0, 0.045 * -q + 0.35 * n * s(0, 25, -q), -0.050 * q - 0.0002 * q * q) - 1.0 + 0.05 * n
        if name == "mouth":
            line = np.array(((0.0, 60.0), (0.0, 28.0), (2.0, 5.0), (6.0, -40.0), (10.0, -90.0)))      # its bed goes on under the sea
            off = np.abs(x - np.interp(-y, -line[:, 1], line[:, 0]))
            w_ = 8.0 + 0.35 * np.maximum(10.0 - y, 0.0)
            h = np.where(y < 14, np.minimum(h, h + (-3.0 - h) * s(1.25 * w_, 0.7 * w_, off) * s(13, 6, y) * s(-110, -40, y)), h)
            add.append(W.River(points=R(((10, 230), (-8, 150), (6, 80), (0, 9))), levels=(1.2, 0.4, -0.35, -1.03), width=16.0,
                               depth=2.0, id="river 1", look=K.pick("FLOOD").text()))
        view = {"eye": ((-14, 3.5, 1.7), (10, -26, -2.2), 26) if name == "bay" else ((-16, 26, 2.2), (6, -14, -1.6), 26), "air": ((-10, 60, 30), (6, -30, -1), 30), "top": ((0, -40, 200), (0, -39.99, 0), 32)}
        sun = (52, 20)
    else:                                                          # meet
        h = 1.6 * n + 0.4
        a = np.arange(-170, 171, 17)
        add.append(W.River(points=R([(float(v), 22 * math.sin(v / 60.0)) for v in a]), levels=tuple(-0.2 - 0.004 * (v + 170) for v in a), width=13.0,
                           depth=2.2, id="river 1", look=K.pick("SPRING", stops=((0.05, "SPRING", 6.0), (0.55, "RIVER", 1.6), (1.0, "PEAT", 0.0))).text()))
        view = {"eye": ((-30, -26, 2.4), (-8, -4, -1), 26), "air": ((-20, -75, 42), (10, 0, 0), 28), "top": ((0, 0, 330), (0, 0.01, 0), 40)}
        sun = (45, 150)
    W.FREEBOARD = -1.0 if name == "mouth" else 0.15                # no bank across the mouth (a river knows no sea to end in yet)
    t.base[:] = h
    t.h[:] = t.base
    if name in ("tarn", "bay", "mouth", "peat", "meet"):
        slot = {"tarn": 1, "bay": 2, "mouth": 2, "peat": 6, "meet": 1}[name]
        level = {"tarn": -0.9, "bay": -1.0, "mouth": -1.0}.get(name, -0.2)
        near = s(level + (3.5 if name != "tarn" else 2.0), level + 0.5, h + 0.5 * noise(X, Y, 6.0, 31)) if name in ("tarn", "bay", "mouth") else 0 * X
        if name in ("peat", "meet"):
            r = add[0]
            d = W._seg_dist(X, Y, r._P(), closed=False)[0]
            near = s(0.5 * r.width + 1.6, 0.5 * r.width + 0.3, d + 0.8 * noise(X, Y, 3.0, 33))
        t.paint[slot] = np.clip(near * 255, 0, 255).astype(t.paint.dtype) if t.paint.dtype == np.uint8 else near
        t.paint[0] = (255 - t.paint[slot]) if t.paint.dtype == np.uint8 else 1.0 - near
    if name == "tarn":                                             # bare rock where it is steep
        gy, gx = np.gradient(h, t.step)
        steep = s(0.42, 0.72, np.hypot(gx, gy) + 0.25 * noise(X, Y, 12.0, 41)) * s(4.0, 9.0, h) * (1.0 - near)
        t.paint[5], t.paint[0] = steep, 1.0 - near - steep
    t = T.Terrain(step=t.step, tiles=t.tiles, base=np.array(t.base), paint=np.array(t.paint))      # (its shares worked out)
    MT.make(sc, made=t)
    MT.take_the_floor(sc)
    t = MT.current(sc)
    for b in add:
        W.add_body(t, b)
    MW._changed(sc, t)
    return MT, MW, t, add, view, sun


def plants(sc, name, t, water):
    """The plants of the place: where they stand is worked out from the distance to the water."""
    from fresing_render.blender import maker_scatter as MS
    want = {"polder": (("grass", 1.0, 0.4, 99),), "ditch": (("grass", 1.0, 0.3, 99),),
            "pond": (("grass", 1.0, 0.6, 99), ("broadleaf", 0.8, 12, 99), ("bush", 0.5, 5, 99)),
            "tarn": (("conifer", 0.9, 20, 99), ("stones", 0.6, 0, 20), ("grass", 0.8, 10, 99)),
            "peat": (("grass", 1.0, 0.3, 99), ("conifer", 0.7, 10, 99), ("stones", 1.0, 0, 1.5), ("bush", 0.6, 3, 99)),
            "bay": (("boulder", 0.35, 4, 40), ("grass", 0.8, 30, 99)), "mouth": (("grass", 0.8, 14, 99), ("bush", 0.4, 20, 99)),
            "meet": (("grass", 1.0, 0.8, 99), ("broadleaf", 0.7, 9, 99), ("stones", 1.0, 0, 3), ("bush", 0.5, 3, 99))}[name]
    wet = np.zeros(t.shape, bool)
    for b in water.bodies:
        wet[b.win] |= b.wet
    if name in ("bay", "mouth"):
        wet |= t.h < -1.0
    d = np.where(wet, 0.0, 1e3)
    for _ in range(int(32.0 / t.step)):                          # metres to the water, near enough
        for ax in (0, 1):
            for way in (-1, 1):
                q = np.roll(d, way, ax)
                d = np.minimum(d, q + t.step)
    from fresing_render.core import scatter as S
    for kind, much, lo, hi in want:
        if kind not in S.KINDS:
            print("no kind", kind, list(S.KINDS))
            continue
        ly = MS.add_layer(sc, kind)
        ch = next(k for k in t.channels if k.endswith(ly.id))
        a = much * ((d > lo) & (d < hi)) * (1.0 if kind == "grass" else
                                             (noise(np.arange(t.shape[1])[None, :] * t.step, np.arange(t.shape[0])[:, None] * t.step, 25.0, 71) > -0.02))
        c = t.channels[ch]
        c[:] = (a * (255 if c.dtype == np.uint8 else 1)).astype(c.dtype)
    t.dirty.update((i, j) for i in range(-9, 9) for j in range(-9, 9)) if False else None
    MT_all(sc, t)


def MT_all(sc, t):
    from fresing_render.blender import maker_terrain as MT
    t._dirty((slice(0, t.shape[0]), slice(0, t.shape[1])))
    MT.update(sc)


def main():
    q = argparse.ArgumentParser()
    q.add_argument("out")
    q.add_argument("scenes", nargs="+")
    q.add_argument("--view", default="eye")
    q.add_argument("--engine", default="C")
    q.add_argument("--size", default="960x640")
    q.add_argument("--samples", type=int, default=64)
    q.add_argument("--wear", default="")
    q.add_argument("--old", action="store_true")
    q.add_argument("--bare", action="store_true")
    q.add_argument("--grey", action="store_true")
    q.add_argument("--tag", default="")
    a = q.parse_args()
    fresing_render.register()
    from fresing_render.blender import maker_scatter as MS
    from fresing_render.blender import maker_terrain as MT
    from fresing_render.blender import maker_water as MW
    from fresing_render.blender import water_look as L
    from fresing_render.blender import world, workspaces
    for m in (MT, MW, MS):
        m.register()
    from fresing_render.core import ground_looks as GL
    sand = GL._LOOKS["sand"]["swatch"]
    for name in a.scenes:
        GL._LOOKS["sand"]["swatch"] = (0.62, 0.55, 0.43) if name == "bay" else sand      # coral sand, for the picture only
        bpy.ops.wm.read_homefile(use_empty=True)
        sc = bpy.context.scene
        workspaces.use_all(sc)
        _MT, _MW, t, add, view, sun = build(name, sc)
        if a.wear or a.old:
            MW.move(sc, add[0].id, look=a.wear and K.pick(a.wear).text())
        if not a.bare:
            plants(sc, name, t, MW.water(sc))
        if name == "bay":                                          # coral sand, for the picture only
            for ob in MT.tiles(sc):
                at = ob.data.attributes["fr_tt"].data
                v = np.zeros(len(at) * 4, np.float32)
                at.foreach_get("color", v)
                v = v.reshape(-1, 4) * (1.55, 1.95, 2.6, 1.0)
                at.foreach_set("color", v.astype(np.float32).ravel())
                ob.data.update()
        basin.engine(sc, a)
        if name in ("bay", "mouth"):
            s = sc.fresing
            s.env_detail, s.background, s.sea_moving, s.sea_foam = "DETAILED", "SEA", True, True
            from fresing_render.blender import sea_settings
            sea_settings.apply_type(sc, "TROPICAL")
            s.water_level, s.sea_depth = -1.0, 12.0
            if not a.old:
                L.set_sea(sc, K.pick("LAGOON" if name == "bay" else "MEDITERRANEAN"))
            world.apply(sc, s)
        else:
            s = sc.fresing
            s.background, s.lighting, s.sky_weather, s.sun_elevation = "SKY", "SKY", "SUN", float(sun[0])
            world.apply(sc, s)
        for v in a.view.split(","):
            eye, at, lens = view[v]
            from mathutils import Vector
            cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
            sc.collection.objects.link(cam)
            z = 0.0
            if v == "eye":
                i, j = int(round((eye[0] - t.origin[0]) / t.step)), int(round((eye[1] - t.origin[1]) / t.step))
                z = float(t.h[j, i])
            cam.location = (eye[0], eye[1], eye[2] + z)
            cam.rotation_euler = (Vector(at) - cam.location).to_track_quat("-Z", "Y").to_euler()
            cam.data.lens, cam.data.clip_end = lens, 6000
            sc.camera = cam
            bpy.context.view_layer.update()
            if a.grey:
                bpy.context.view_layer.material_override = basin.mat("grey", (0.4, 0.4, 0.4))
            sc.render.filepath = os.path.join(a.out, f"{name}_{v}{a.tag}.jpg")
            k = time.time()
            bpy.ops.render.render(write_still=True)
            print("TIME", name, v, a.engine, round(time.time() - k, 2), flush=True)


if __name__ == "__main__":
    main()
