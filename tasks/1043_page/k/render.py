"""From the repository root with Blender's Python. Pass 'old' on 9f42aee4, 'cost' for the 1 km² check."""
import math
from pathlib import Path
import resource
import sys
import time

import bpy
import manifold3d as m
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(Path.cwd()), "tests", "tasks/1035/z"]
import fresing_render
from fresing_render.blender import buildings, world
from fresing_render.core import real_parts as rp
from fresing_render.core.building_kinds import worship
from real_parts_examples import example, piece, ring, sites


def towns():
    for title, data in sites():
        if title in ("Cathedral", "Mosque", "Town hall", "Castle", "Station", "Stadium", "Weaving mill"):
            yield title, data
    yield "Temple", example("temple", "#e7d5bc", "#475368", "plaster",
        piece("wing", (-11, 0, 22, 16), 11, "hipped", 5),
        piece("porch", (-6, -4, 12, 4), 6, "hipped", 2),
        *(piece("wing", (x, 2, 5, 13), 7, "hipped", 2.7) for x in (-16, 11)))
    yield "Water tower", example("water_tower", "#bd7952", "#426673", "brick",
        piece("tower", ring(0, 0, 6, 16), 28, "cone", 5),
        piece("porch", (-2, -8, 4, 3), 4, "gabled", 1.4))
    yield "Museum", example("museum", "#e2d3bb", "#658987", "limestone",
        piece("wing", (-20, 0, 40, 17), 10),
        piece("dome", ring(0, 8, 7), 19, "dome", 6, base=10),
        piece("porch", (-8, -5, 16, 5), 10, "gabled", 2, "E"))


def obj(name, data):
    o = bpy.data.objects.new(name, data)
    sc.collection.objects.link(o)
    return o


def form(solid, rgb):
    src = solid.to_mesh64()
    mesh = bpy.data.meshes.new("Form")
    mesh.from_pydata(src.vert_properties.tolist(), [], src.tri_verts.tolist())
    mat = bpy.data.materials.new("Stone")
    mat.diffuse_color = (*rgb, 1)
    mesh.materials.append(mat)
    return obj("Form", mesh)


def light(sky):
    s = sc.fresing
    s.live_update = False
    s.background, s.floor = "SKY", "NONE"
    s.sky_weather = "OVERCAST" if sky == "grey" else "SUN"
    s.sun_elevation = 17 if sky == "morning" else 56
    s.light_rotation = 135
    world.apply(sc, s)


def shoot(eye, target, lens, path, size=(740, 520)):
    cam = sc.camera
    cam.data.lens = lens
    cam.location = eye
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def draw(title, rows, b, level):
    if title in ("Cathedral", "Mosque", "Temple"):
        d = worship.draw(tags=rows[0]["tags"], parts=b, solid=rp.solid, level=level)
        mesh = buildings.mesh(title, d.mesh, d.number)
        worship.apply_glass(d, mesh, lambda n: bpy.data.materials.get(n) or bpy.data.materials.new(n))
    else:
        d = rp.draw(b, level)
        mesh = buildings.mesh(title, d.whole(), d.number)
    print(title, level, d.triangles(), flush=True)
    return obj(title, mesh)


def sheet(title, rows, old, out):
    b = rp.make(*rows)
    plan = m.CrossSection(rows[0]["rings"], m.FillRule.EvenOdd)
    x, y, X, Y = plan.bounds()
    cx, cy = (x + X) / 2, (y + Y) / 2
    top = float(rows[0]["tags"]["height"])
    dist = max(math.hypot(X - x, Y - y), top * 1.44) * 1.35
    # Clearance strip for the samples. The place builder owns the path to the road.
    if not old and title in ("Cathedral", "Mosque", "Temple"):
        court = plan.hull().offset(3.2)
        # Shallow joints on a single level court, laid in staggered courses.
        joints = []
        for i in range(math.ceil((Y-y+8)/.85)):
            v = y-4+.85*i
            joints.append(m.CrossSection.square((X-x+8, .016)).translate((x-4, v)))
            for j in range(math.ceil((X-x+8)/1.4)):
                joints.append(m.CrossSection.square((.016, .85)).translate((x-4+1.4*j+.7*(i%2), v)))
        cuts = m.CrossSection.batch_boolean(joints, m.OpType.Add)
        ground = form(court.extrude(.24).translate((0, 0, -.235))
                      - cuts.extrude(.025).translate((0, 0, -.012)), (.048, .044, .038))
    else:
        ground = form(plan.offset(3.2).extrude(.24).translate((0, 0, -.25 if old else -.235)), (.39, .355, .29))
    light("noon")
    key = title.lower().replace(" ", "-")
    close = {
        "Cathedral": ((13.5, -11, 1.65), (15.5, -6, 2.0)),
        "Temple": ((-3, -9, 1.65), (0, -4, 2.05)),
        "Town hall": ((19, 16, 1.65), (17, 11, 1.94)),
        "Mosque": ((-6, -26, 1.65), (0, -5, 13)),
    }
    if title in close:
        home = draw(title, rows, b, "near")
        if title == "Town hall":
            light("grey")
        shoot(*close[title], 24, out / (key + ("-old.jpg" if old else "-eye.jpg")))
        if not old and title == "Cathedral":
            light("morning")
            shoot((-41, -75, 30), (16, 5, 20), 30, out / "morning.jpg")
            light("grey")
            shoot((19, -24, 94), (15, 5, 5), 38, out / "grey.jpg")
            light("noon")
        home.hide_render = True
        light("noon")
    if not old:
        stages = Image.new("RGB", (1480, 454), "#f6f3eb")
        pen = ImageDraw.Draw(stages)
        for i, caption in enumerate(("Map parts", "Dressed", "Detailed")):
            if i:
                objects = [draw(title, rows, b, ("", "normal", "near")[i])]
            else:
                objects = [form(rp.solid(b, p, "near"), (.56, .53, .47)) for p in b.parts]
            eye = (cx - .56 * dist, cy - dist, dist * (.78 if title == "Stadium" else .42))
            path = out / (key + ".jpg")
            shoot(eye, (cx, cy, top * .39), 41, path, (488, 404))
            with Image.open(path) as im:
                stages.paste(im, (496*i, 0))
            pen.text((496*i + 12, 413), caption, fill="#23343a", font=ImageFont.load_default(size=23))
            for o in objects:
                o.hide_render = True
        stages.save(path, quality=91)
    ground.hide_render = True


def street(out):
    """Five metres off a wall or in front of the stands, camera 1.65 m above ground."""
    pairs = {
        "Castle": ((-9.2, -2, 1.65), (-3.7, 3, 5)),
        "Station": ((18, -8, 1.65), (24, -3, 3.75)),
        "Stadium": ((33, 38, 1.65), (40, 46, 2.8)),
        "Weaving mill": ((11, -11, 1.65), (6, -6, 3.5)),
        "Water tower": ((-4, -12, 1.65), (0, -6, 4.5)),
        "Museum": ((-7, -10, 1.65), (0, -5, 3.6)),
    }
    light("noon")
    for title, rows in towns():
        if title in pairs and (len(sys.argv) < 4 or title in sys.argv[3:]):
            home = draw(title, rows, rp.make(*rows), "near")
            shoot(*pairs[title], 24, out / (title.lower().replace(" ", "-")+"-eye.jpg"), (600, 420))
            home.hide_render = True
    for country, use, w, d in (("FI", "church", 15, 32), ("IE", "church", 14, 34),
                               ("CN", "temple", 27, 16), ("IR", "mosque", 25, 30)):
        if len(sys.argv) >= 4 and country not in sys.argv[3:]:
            continue
        ring = [(-w/2, 0), (w/2, 0), (w/2, d), (-w/2, d)]
        drawn = worship.draw(country=country, tags={"building": use}, outline=ring, yard=True)
        mesh = buildings.mesh(country, drawn.mesh, drawn.number)
        worship.apply_glass(drawn, mesh, lambda n: bpy.data.materials.get(n) or bpy.data.materials.new(n))
        home = obj(country, mesh)
        high = drawn.mesh.V[:, 2].max()
        shoot((w, -max(43, high*1.52), 1.65), (0, 7, high*.42), 30, out / (country+".jpg"), (640, 495))
        home.hide_render = True


def cost(out):
    import views
    from fresing_render.core import place_far
    start = time.perf_counter()
    views.make_place.make_now(sc, lambda: views.square("whole", 1000),
                              views.place_store.Square.of(views.sample.LAT, views.sample.LON, 1000),
                              far=(place_far.Invented(), False))
    print("Make", time.perf_counter()-start, "peak KiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, flush=True)
    light("noon")
    sc.cycles.samples = 3
    terrain = views.maker_terrain.current(sc)
    eye = (274., -58., float(terrain.height(274., -58.))+1.7)
    target = (285., 3., float(terrain.height(285., 3.))+16.)
    print("Camera", eye, target, flush=True)
    for i in range(3):
        start = time.perf_counter()
        shoot(eye, target, 29, out / "town.jpg", (640, 360))
        print("Picture", time.perf_counter()-start, "peak KiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
              flush=True)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.resolution_percentage = 100
    sc.cycles.samples = 5
    sc.cycles.max_bounces = 3
    sc.render.use_persistent_data = True
    sc.cycles.use_denoising = True
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 91
    sc.camera = obj("Eye", bpy.data.cameras.new("Eye"))
    sc.camera.data.clip_end = 20000
    out = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else HERE
    if "cost" in sys.argv:
        cost(out)
    elif "street" in sys.argv:
        light("noon")
        street(out)
    else:
        form(m.Manifold.cube((1600, 1600, .4)).translate((-800, -800, -.65)), (.115, .165, .06))
        for title, rows in towns():
            if len(sys.argv) < 4 or title in sys.argv[3:]:
                sheet(title, rows, "old" in sys.argv, out)
    fresing_render.unregister()
