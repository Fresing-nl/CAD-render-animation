"""Run from either checkout with the Blender 5.2.3 Python module. Invented plots only."""
from pathlib import Path
import sys
import time
import math

import bpy

ROOT = Path.cwd()
DEST = Path(__file__).resolve().parents[2] / "1043_page/h"
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tasks/1035/f")]
import fresing_render
from fresing_render.blender import world
from fresing_render.core import barrier_kinds as BK, extra_pieces as X
import barrier_pictures as pic


def finish(scene, key, light="noon", width=840):
    s = scene.fresing
    s.live_update = False
    s.background = "SKY"
    if key.endswith("town"):
        s.floor = "NONE"
        s.env_look = "PLAIN"  # This benchmark supplies its own land, roads and buildings.
    s.light_rotation = 148
    s.sky_weather = "OVERCAST" if light == "grey" else "SUN"
    s.sun_elevation = 18 if light == "morning" else 45
    world.apply(scene, s)
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.samples = 3 if key.startswith("plot") else 5
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, int(width*.64), 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 87
    r.filepath = str(DEST / (key + ".jpg"))
    start = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print("Seconds", key, time.perf_counter()-start, flush=True)


def boundary(key):
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    t = pic.land()
    old = key.startswith("old")
    hedge = "hedge" in key
    if key == "profiles":
        from fresing_render.core.fence_rules import TOPS
        for j, top in enumerate(TOPS):
            st = X.Barrier(points=((1.24*j-3.72, 0), (1.24*j-2.53, 0)), style="wood",
                           height=1.36, details={"top": top, "board": .12, "gap": .022},
                           age=.16, id=str(j))
            pic.put(scene, t, st, BK.CLOSE)
        pic.camera(scene, (-.9, -6.05, 1.58), (0, 0, 1.02), 26)
    elif hedge:
        kinds = ["beech", "holly", "hazel", "yew", "hawthorn"]
        if old:
            kinds = ["beech", "hedge", "mixed", "conifer", "hawthorn"]
        for j, k in enumerate(kinds):
            cut = "trimmed" if old else ("square", "round", "wild", "high", "wild")[j]
            b = X.Barrier(points=((2*j-4.98, 0), (2*j-3.02, 0)), style=k, height=1.38,
                          details={"cut": cut}, season="scene", id=str(j))
            pic.put(scene, t, X.in_month(b, 1 if "winter" in key else 5), BK.CLOSE)
        pic.camera(scene, (-4.65, -4.25, 1.59), (-.8, 0, .93), 24)
    else:
        kinds = ["wood"] * 3 if old else ["arched", "cottage", "trellis"]
        for j, k in enumerate(kinds):
            b = X.Barrier(points=((4*j-6, 0), (4*j-2.02, 0)), style=k, height=1.38,
                          gates=((2., 1.16, "swing", .21),) if j == 1 else (), age=.42, id=str(j))
            pic.put(scene, t, b, BK.CLOSE)
        pic.camera(scene, (-3., -3.4, 1.58), (-.45, 0, 1.03), 30)
    if not hedge and key != "profiles":
        # A garden path through the opening, clear of the moving gate.
        for j in range(12):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0, (j-5)*.49, .005))
            slab = bpy.context.object
            slab.dimensions = (.97, .48, .027)
            pic.plain("Path", (.24, .20, .16))
    for i, k in enumerate(() if hedge else ("conifer", "conifer", "laurel")):
        pic.put(scene, t, X.Barrier(points=((i*10-15, 7), (i*10-5, 7)), style=k, height=1.86,
                                     id=f"background{i}"), BK.NORMAL)
    def bare(x, y):
        import numpy as np
        thin = np.clip((y - 3 + np.sin(x * 1.8)) / 6, 0, 1)
        return (np.random.default_rng(42).random(len(y)) < thin) | (
            (not hedge and key != "profiles") & (abs(x) < .48) & (abs(y) < 2.45))
    pic.ground(scene, t, (-11, -5, 12, 10), 12000, bare=bare)
    finish(scene, key, "grey" if "winter" in key else "morning" if hedge else "noon")


TRADES = ("yard_tanks", "field_solar", "quay_cars", "yard_lumber", "field_hay",
          "quay_grain", "field_training", "yard_cable", "field_camp", "yard_containers")


def trade(key):
    kind, use = TRADES[int(key[-2:])-1].split("_")
    number = 5
    from mathutils import Vector

    from fresing_render.blender import cameras, maker_area, ops_maker_area as OA
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.fresing.import_step(filepath=str(ROOT / "tests/data/test_crane_a.step"), quality="draft")
    size = "M"
    OA.forget()
    OA.FORM.update(kind=kind, size=size, fixed={"use_" + kind: use, "busy": 0, "ship": True, "parking": False})
    OA.generate(scene, number)
    at = Vector(maker_area.record(scene)["at"])
    plan = maker_area.planned(scene, kind, size, number, OA.fixed())[0].data
    points = plan["outline"]
    xs, ys = zip(*points)
    width = max(xs) - min(xs)
    to = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2 + (10 if kind == "quay" else 0), 1))
    side = 1 if kind == "quay" else -1
    a = math.radians(72 * side)
    far = max(89, width * 1.14)
    eye = at + to + Vector((far * math.cos(a), far * math.sin(a), far * .86))
    if key.startswith("along"):
        a, b = plan["ways"][0][0], plan["ways"][0][45]
        direction = Vector((b[0]-a[0], b[1]-a[1], 0)).normalized()
        eye = at + Vector((*a, 1.58)) + direction * (7 if kind == "field" else 19)
        eye += Vector((-direction.y, direction.x, 0)) * (1.36 if kind == "field" else 3.2)
        to = eye - at + direction * 13 + Vector((0, 0, -1.73))
    cam = cameras.add_camera(scene, "HIGH", 36.0, "Tile")
    cam.matrix_world = (at + Vector(to) - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.matrix_world.translation = eye
    cam.data.clip_end = 5000.0
    scene.camera = cam
    finish(scene, key, width=770)


def frontage(key):
    # Reuse the invented street and building only. The parcel is built here.
    import runpy
    from plots import plot
    args = sys.argv
    sys.argv = args[:1]
    ctx = runpy.run_path(str(ROOT / "tasks/1035/f/render.py"))
    sys.argv = args
    fc = ctx["fc"]
    country = key[-2:]
    _, row = plot("House", country, garage=(14, 10), level=.12)
    if country == "JP":
        _, row = plot("House", country, width=12, depth=5.8, inset=1.5, garage=(8.5, 5.8), level=.12)
    out = fc.build(row, country=country, detail="near")
    assert not out["left_out"]
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    ctx["context"].__globals__.update(scene=scene, mats={}, grey=False)
    for p in out["pieces"]:
        m = p["mesh"]
        ctx["mesh"](p["id"], m["verts"], m["faces"], m["materials"])
    ctx["context"](row, out, fc._Site(row, country, 0, "near", {}, out))
    # Make the road surface win over the context lawn at street level.
    ctx["box"](10, -4, -.02, 110, 8, .021, "asphalt")
    if country == "JP":
        pic.camera(scene, (12, -6.4, 1.56), (6.2, 4, .8), 29)
    elif "30m" in key:
        pic.camera(scene, (18, -10, 30), (11, 9, 0), 33)
    elif "edge" in key:
        pic.camera(scene, (13.45, .55, 1.53), (12.66, 4.65, .21), 40)
    else:
        pic.camera(scene, (19, -6.45, 1.59), (12.4, 5, .48), 33)
    finish(scene, key, "grey" if country == "GB" else "noon")


if __name__ == "__main__":
    fresing_render.register()
    for name in sys.argv[1:]:
        if name.startswith(("drive", "old-drive", "edge", "30m")):
            frontage(name)
        elif name.startswith(("plot", "along")):
            trade(name)
        else:
            boundary(name)
