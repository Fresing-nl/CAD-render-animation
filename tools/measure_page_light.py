"""Measure the web 3D page's light against the app's render (task 0382, the method of 0369's swatch table).

    ~/venv/bin/python tools/measure_page_light.py [--case STUDIO,PRODUCT,...] [--samples 64] [--out DIR]
        [--json results.json]

Blender as a Python module builds a row of 0.4 m cubes in the colours of 0369's table (roughness 0.6) and a polished
stainless post (row C), a camera looking at them from the front left, sets the case's light (a studio look with a plain
background, or the sky with its weather), renders it with Cycles as the app does (the new colours; ``--old``: AgX "Medium High Contrast") and
exports the 3D page of the same project. The page is shot in headless Chromium (``tools/web3d_env_shot.js``: the
camera's saved view, the free-area framing off) at the render's size. For every cube the mean colour (11 x 11 px) of
its top and of its two faces seen from the camera is read in both pictures; the post's middle too. Prints one table per
case (app · page, 0 … 255) and the mean difference per channel; ``--json`` writes everything.

Cases: STUDIO, PRODUCT, WHITE, DARK (the light looks, background a plain colour), SKY (clear, sun 30°; SKY12, SKY60
… another sun height), SOME (the page's
"Some clouds" against the app's weather with clouds 0.45 – only with ``--case SOME``), OVERCAST (the sky's Overcast).
Headless Chromium draws with SwiftShader (no graphics card): fine for colours, not for speed.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

SWATCHES = (                                     # 0369's colours (linear)
    ("sand", (0.25, 0.19, 0.11)), ("rust", (0.20, 0.07, 0.025)), ("brown", (0.09, 0.045, 0.02)),
    ("dark blue", (0.03, 0.05, 0.09)), ("mid grey", (0.18, 0.18, 0.18)), ("yellow", (0.75, 0.50, 0.02)),
    ("red", (0.55, 0.03, 0.02)), ("matte grey", (0.18, 0.18, 0.18)),
)
MATTE = {"matte grey"}                            # roughness 1: the light alone, hardly any reflection
STEEL = (0.8, 0.79, 0.77)                         # the polished post: metallic 1, roughness 0.12
CASES = ("STUDIO", "PRODUCT", "WHITE", "DARK", "SKY", "OVERCAST")
W, H = 720, 400


def _material(name, rgb, metal=0.0, rough=0.6):
    import bpy
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1.0)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    return m


def _part(name, verts, faces, mat):
    import bpy
    from fresing_render.blender import build
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob[build.PROP_KIND] = "part"
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _cube(name, x, y, s, mat):
    v = [(x + dx * s, y + dy * s, dz * s) for dz in (0, 1) for dy in (0, 1) for dx in (0, 1)]
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return _part(name, v, f, mat)


def _post(name, x, y, r, h, mat, n=48):
    import math
    v, f = [], []
    for k in range(n):
        a = 2 * math.pi * k / n
        v += [(x + r * math.cos(a), y + r * math.sin(a), 0.0), (x + r * math.cos(a), y + r * math.sin(a), h)]
    for k in range(n):
        a, b = 2 * k, 2 * ((k + 1) % n)
        f.append((a, b, b + 1, a + 1))
    f.append(tuple(range(1, 2 * n, 2)))
    f.append(tuple(range(2 * n - 2, -1, -2)))
    ob = _part(name, v, f, mat)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def build_scene():
    """The cubes, the post and the camera; returns the points to read [(label, world point, normal)]."""
    import bpy
    import mathutils
    from fresing_render.blender import cameras, web3d
    sc = bpy.context.scene
    s = 0.4
    points = []
    for k, (name, rgb) in enumerate(SWATCHES):
        x = (k - len(SWATCHES) / 2) * 0.6 + 0.5
        _cube(name, x, 0.0, s, _material(name, rgb, rough=1.0 if name in MATTE else 0.6))
        c = mathutils.Vector((x + s / 2, s / 2, s / 2))
        points += [(name + " top", c + mathutils.Vector((0, 0, s / 2)), (0, 0, 1)),
                   (name + " front", c + mathutils.Vector((0, -s / 2, 0)), (0, -1, 0)),
                   (name + " side", c + mathutils.Vector((-s / 2, 0, 0)), (-1, 0, 0))]
    _post("steel post", 0.6, 1.3, 0.15, 1.1, _material("steel", STEEL, metal=1.0, rough=0.12))
    points.append(("steel post", mathutils.Vector((0.6 - 0.15 * 0.7071, 1.3 - 0.15 * 0.7071, 0.8)),
                   (-0.7071, -0.7071, 0)))
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    cam = cameras.add_camera(sc, "ISO", lens=50.0, name="Measure")
    eye = mathutils.Vector((-2.4, -5.2, 2.6))
    at = mathutils.Vector((0.4, 0.2, 0.3))
    rot = (at - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.matrix_world = mathutils.Matrix.Translation(eye) @ rot
    cam.data.sensor_fit = "HORIZONTAL"
    sc.camera = cam
    web3d.set_on_page(cam, True)
    return cam, points


def set_case(sc, case: str):
    from fresing_render.blender import world
    s = sc.fresing
    s.exposure = 0.0
    s.light_strength = 1.0
    s.light_rotation = 0.0
    if case.startswith(("SKY", "SOME", "OVERCAST")):
        s.background = "SKY"
        s.sky_weather = "OVERCAST" if case == "OVERCAST" else "SUN"
        s.sun_elevation = float(case[3:]) if case[3:].isdigit() else 30.0
        if case == "SOME":
            sc.fresing.weather.enabled = True
            sc.fresing.weather.clouds = 0.45
    else:
        s.background = "COLOR"
        s.background_color = (0.9, 0.92, 0.95)
        s.lighting = case
    world.apply(sc, s)


def render_app(sc, path: str, samples: int):
    import bpy
    from fresing_render.blender import render
    render.apply_quality(sc, "final", use_gpu=False)
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = False
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "8"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def export_page(sc, case: str, path: str) -> str:
    from fresing_render.blender import web3d, web3d_env
    w = sc.fresing.web3d
    if case.startswith(("SKY", "SOME", "OVERCAST")):
        w.env_mode = "PROJECT"
        web3d_env.fill_from_project(sc)
        w.env_sea, w.env_vessel, w.env_haze, w.env_rain = False, False, False, False
        if case == "SOME":
            w.env_clouds = "SOME"
        ch = web3d_env.choice(sc)
    else:
        w.env_mode = "NONE"
        ch = None
    out = web3d.export(sc, path, size=256, surroundings=ch, light="LIVE")
    return out["html"]


def shoot_page(html: str, png: str):
    js = os.path.join(HERE, "web3d_env_shot.js")
    ev = ("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'h', bubbles: true})); "
          "frPage.setFree({}); frPage.goView(0)")
    r = subprocess.run(["node", js, html, png, str(W), str(H), "--query=quality=BEST&auto=0&soft=0",
                        "--wait=4000", f"--eval={ev}"], capture_output=True, text=True, timeout=600)
    line = (r.stdout.strip().splitlines() or ["{}"])[-1]
    return json.loads(line)


def read_png(path: str) -> np.ndarray:
    import bpy
    img = bpy.data.images.load(path, check_existing=False)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return np.flipud(a.reshape(h, w, 4))[..., :3] * 255.0


def pixel_of(sc, cam, p):
    from bpy_extras.object_utils import world_to_camera_view
    v = world_to_camera_view(sc, cam, p)
    return int(round(v.x * W)), int(round((1 - v.y) * H))


def patch(img, x, y, r=5):
    return img[max(0, y - r): y + r + 1, max(0, x - r): x + r + 1].reshape(-1, 3).mean(axis=0)


def measure(case: str, out_dir: str, samples: int, old: bool = False) -> dict:
    import bpy  # noqa: I001 (bpy first: it brings addon_utils)
    import addon_utils
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    try:
        fresing_render.register()
    except ValueError:                           # already registered in this process
        pass
    sc = bpy.context.scene
    sc.fresing.true_colours = not old
    if old:
        sc.fresing.property_unset("exposure_auto")
    cam, points = build_scene()
    set_case(sc, case)
    app_png = os.path.join(out_dir, f"{case.lower()}_app.png")
    page_png = os.path.join(out_dir, f"{case.lower()}_page.png")
    html = export_page(sc, case, os.path.join(out_dir, f"{case.lower()}.glb"))
    shot = shoot_page(html, page_png)
    render_app(sc, app_png, samples)
    a, p = read_png(app_png), read_png(page_png)
    rows = []
    for label, pt, _n in points:
        x, y = pixel_of(sc, cam, pt)
        rows.append({"what": label, "xy": [x, y], "app": [round(float(v)) for v in patch(a, x, y)],
                     "page": [round(float(v)) for v in patch(p, x, y)]})
    return {"case": case, "rows": rows, "page_ok": shot.get("ok"), "errors": shot.get("errors"),
            "html": html, "app_png": app_png, "page_png": page_png}


def report(res: dict) -> str:
    lines = [f"== {res['case']}  (page ok: {res['page_ok']})"]
    d = []
    for r in res["rows"]:
        diff = [pv - av for av, pv in zip(r["app"], r["page"])]
        d.append(diff)
        lines.append(f"  {r['what']:<16} app {'/'.join(map(str, r['app'])):<12} page {'/'.join(map(str, r['page'])):<12}"
                     f" diff {'/'.join(f'{v:+d}' for v in diff)}")
    open_ = np.array([x for x, r in zip(d, res["rows"]) if r["what"].endswith((" top", " front"))])
    side = np.array([x for x, r in zip(d, res["rows"]) if r["what"].endswith(" side")])
    lines.append(f"  tops + fronts: mean diff {'/'.join(f'{v:+.1f}' for v in open_.mean(axis=0))}"
                 f"   mean |diff| {np.abs(open_).mean():.1f}   (sides, next to a neighbour: mean diff "
                 f"{side.mean():+.1f})")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--case", default=",".join(CASES))
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--out", default=os.path.join(tempfile.gettempdir(), "fr_page_light"))
    ap.add_argument("--json", default="")
    ap.add_argument("--old", action="store_true", help="an older project's colours (AgX; task 0855a)")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    allres = []
    for case in a.case.split(","):
        res = measure(case.strip().upper(), a.out, a.samples, a.old)
        allres.append(res)
        print(report(res), flush=True)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(allres, fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
