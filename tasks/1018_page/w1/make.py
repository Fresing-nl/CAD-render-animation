"""From root, PYTHONPATH=.:tools ~/venv/bin/python tasks/1018_page/w1/make.py folder details|fronts|street|bench|cold [new]"""

import resource
import sys
import time
from pathlib import Path

import bpy
import building_picture as P
from count import size, street

from fresing_render.blender import building_looks as L
from fresing_render.blender import buildings as BL
from fresing_render.core import building_draw as D
from fresing_render.core import building_gen as G
from fresing_render.core import building_pieces as pieces
from fresing_render.core.building_pieces import windows as W
from fresing_render.core.building_pieces.mesh import Mesh

P.WEATHER["cloud"] = {"hour": 12.0, "clouds": 1.0, "low_clouds": 0.98, "north": 50.0}
out = Path(sys.argv[1]).absolute()
out.mkdir(parents=True, exist_ok=True)


def scene(width, height, samples=5):
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = width, height, 100
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.color = (0.42, 0.5, 0.63)
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 4
    sc.render.use_persistent_data = True
    sc.cycles.max_bounces = 3
    sc.cycles.transparent_max_bounces = 6
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 86
    return sc


def shoot(sc, name, eye, aim, lens):
    from mathutils import Vector

    if not sc.camera:
        sc.camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
        sc.collection.objects.link(sc.camera)
    cam = sc.camera
    cam.data.lens = lens
    cam.location = eye
    cam.rotation_euler = (Vector(aim) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cpu = time.process_time()
    seconds = P.render(sc, str(out / (name + ".jpg")))
    print(
        "SHOT",
        name,
        round(seconds, 3),
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        round(time.process_time() - cpu, 3),
        flush=True,
    )
    return seconds


def sky(sc, kind="day"):
    if not bpy.data.objects.get("Sun"):
        light = bpy.data.lights.new("Sun", "SUN")
        sun = bpy.data.objects.new("Sun", light)
        sc.collection.objects.link(sun)
        sun.rotation_euler = (0.87, -0.53, 0.05)
    sun = bpy.data.objects["Sun"].data
    sun.angle, sun.energy = (0.85, 1.3) if kind == "cloud" else (0.06, 3.8)
    sc.world.color = (0.72, 0.79, 0.92) if kind == "cloud" else (0.42, 0.5, 0.63)


def background(sc):
    P.ground(sc, 8, 2)
    for light in bpy.data.lights:
        if light.type == "POINT":
            light.energy = 0
    # A row opposite to catch in the glass. Same backdrop for either house.
    wall = P.plain("opposite wall", (0.52, 0.38, 0.26), 0.8)
    dark = P.plain("opposite openings", (0.045, 0.065, 0.09), 0.4)
    for i in range(-4, 5):
        h = 8.5 + (i % 3) * 1.25
        for mat, x, z, width, height, depth in [(wall, 5 * i, 0, 5, h, -6)] + [
            (dark, 5 * i + j, k, 1.28, 1.84, -5.95) for j in (0.65, 3.0) for k in (1, 4, 7) if k + 1.84 < h
        ]:
            ob = P.slab("opposite", x, x + width, z, z + height, 0, mat)
            ob.rotation_euler.x = 1.57079633
            ob.location.y = depth
            ob.visible_shadow = False


def details():
    sc = scene(448, 448, 3)
    b = G.make("row", 8, "nl_thirties")
    b.looks.update(door="paint #254b54", frame="timber white", shutter="paint #406352")
    house = D._House(b, D.CLOSE)
    background(sc)
    sky(sc)
    light = bpy.data.lights.new("Room", "AREA")
    fill = bpy.data.objects.new("Room", light)
    fill.location = (0.76, 6.37, 2.24)
    light.size = 0.72
    sc.collection.objects.link(fill)
    for family, count in zip("WDSBIOF", (9, 7, 4, 3, 10, 4, 3)):
        for i in range(count + 1):
            name = f"{family}{i:02}"
            if len(sys.argv) > 3 and name not in sys.argv[3:]:
                continue
            light.energy = 9 if family in "IOF" else 2
            door = family == "D"
            w, h = (0.98, 2.14) if door else (2.0, 1.4) if family == "B" else (1.55, 1.45)
            m = Mesh()
            words = {"depth": 0.09, "opens": "leaf" if door else "casement"}
            if door:
                words.update(joinery=i, panel="panelled")
            else:
                words.update(ledge="stone", interior=[5, 1, -1, 0, 0])
            if family == "W":
                words.update(division=i, ajar=i == 1)
            if family == "B":
                words["from"] = -0.86
                words.update(box={"form": ("splayed", "half cant", "nose")[i - 1], "d": 0.61, "roof": "flat"}, leaves=4)
            if family == "I":
                words.update(interior=[9 + i, 0, -1, 1, 1])
            if family == "O":
                words.update(interior=[5, 1, 2 + i, 0, 1])
            if family == "F":
                words.update(interior=[5, 2 + i, -1, 0, 1])
            if i == 0:
                words.pop("interior", None)
                words.pop("joinery", None)
                words.pop("division", None)
                words.pop("ajar", None)
                if family == "B":
                    words["box"]["form"] = "slant"
            obj = pieces.opening("door" if door else "window", w, h, D.CLOSE, words, number=1)[1]
            wall = ("wall", "brick #884834")
            m.box(-4, 0, 0, 0.25, -2, 4, wall)
            m.box(w, w + (30 if family == "B" else 4), 0, 0.25, -2, 4, wall)
            m.box(0, w, 0, 0.25, -2, 0, wall)
            m.box(0, w, 0, 0.25, h, 4, wall)
            # Keep horizontal bed joints on the four cut wall strips. The
            # longest side of a box is not necessarily the course direction.
            m.UV = [(u + v, t) for u, v, t in m.V]
            # Pale painted returns carry light into the reveal.
            lining = ("frame", "paint #b4a58c")
            m.box(0, 0.002, 0, 0.088, 0, h, lining)
            m.box(w - 0.002, w, 0, 0.088, 0, h, lining)
            m.box(0.002, w - 0.002, 0, 0.088, h - 0.002, h, lining)
            if door:
                # The test pavement finishes at y=0. Carry it across the
                # reveal up to the front of the metal threshold.
                m.box(0, w, 0, 0.062, -0.01, 0.002, ("sill", "concrete grey"))
            packs = [m.pack(), obj.shared, obj.body]
            if family == "S":
                shutter = ("louvred", "half vent", "brace", "split", "bifold")[i]
                packs.append(
                    pieces.single("shutters/" + shutter, 0.75, h, -1, (0.025, 0), level=D.CLOSE)[1].shared.moved(
                        (-0.76, -0.019, 0)
                    )
                )
            pack = pieces.Pack.join(packs)
            pack.looks = house.resolve(pack.looks, b.parts[0])
            data = BL.mesh(name, pack, 0.45)
            L.close_mesh(data)
            ob = bpy.data.objects.new(name, data)
            sc.collection.objects.link(ob)
            base = 0.1 if door else 0.86
            ob.location = (0, 6, base)
            x, z = w / 2, base + h / 2
            lens = 15 if door else 19
            if family == "S":
                x, lens = -0.32, 21
            if family == "O":
                z, lens, x = base + 0.15, 47, w * 0.30
            if family == "F":
                z, lens = base + 0.37, 34
            if family == "I":
                lens = 23
            if family == "B":
                # Sight across the angled cheek. The camera is one metre
                # in front of the furthest plane shared by all four plans.
                shoot(sc, name, (-0.12, 6 - 1.61, z + 0.43), (x - 0.18, 5.47, z + 0.05), 13)
            else:
                shoot(sc, name, (x + 0.115, 5, z + (0.56 if family == "O" else 0.105)), (x, 6, z), lens)
            bpy.data.objects.remove(ob, do_unlink=True)
            bpy.data.meshes.remove(data)


def fronts():
    views = [
        ("nl_thirties", 8),
        ("plain", 15),
        ("gb_thirties", 8),
        ("it_old_town", 8),
        ("plain", 10),
        ("gb_thirties", 4),
        ("nl_thirties", 5),
        ("it_old_town", 19),
        ("plain", 27),
        ("nl_thirties", 22),
    ]
    sc = scene(736, 464, 4)
    P.ground(sc, 8, 2)
    for i, (style, n) in enumerate(views):
        if len(sys.argv) > 3 and str(i) not in sys.argv[3:]:
            continue
        b = G.make("semi" if style.startswith("gb") else "row", n, style)
        x = max(u for u, v in b.parts[0].outline) / 2
        y = 6 + b.plot["front"]
        b.at = (0, y)
        for k, house in enumerate([b, W.for_number(b)]):
            group = BL.add(house, "close")
            sky(sc, "cloud" if i % 2 else "day")
            shoot(sc, f"front{i}-{k}", (x + 0.23, y - 3, 1.61), (x, y, 1.96), 16)
            if i == 0:
                P.grey(sc)
                shoot(sc, f"grey-{k}", (x + 0.23, y - 3, 1.61), (x, y, 1.96), 16)
                bpy.context.view_layer.material_override = None
            for ob in group:
                data = ob.data
                bpy.data.objects.remove(ob, do_unlink=True)
                bpy.data.meshes.remove(data)


def walk(bench, new):
    sc = scene(640, 360, 3) if bench else scene(1600, 900, 4)
    if bench:
        sc.render.threads = 2
    cold = sys.argv[2] == "cold"
    sc.render.use_persistent_data = not cold
    houses = street(0)[: 200 if bench else 40]
    levels = ["close"] * 2 + ["full"] * 8 + ["light"] * 38 + ["block"] * 152
    if new:
        houses = list(map(W.for_number, houses))
    here = {id(b): lv for b, lv in zip(houses, levels)}
    start = time.perf_counter()
    cpu = time.process_time()
    BL.street(houses, lambda b: here[id(b)])
    P.ground(sc, 7, 2)
    sky(sc)
    print(
        "BUILD",
        time.perf_counter() - start,
        time.process_time() - cpu,
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        flush=True,
    )
    for i in range(3 if cold else 4 if bench else 2):
        if i and not bench:
            sky(sc, "cloud")
        eye = (1.3, 4.1, 1.62)
        aim = (13, 8.35, 2.9)
        shoot(sc, ("bench" if bench else "street") + str(int(new)) + str(i), eye, aim, 30)
    if cold:
        return
    unique = {}
    own = 0
    for b in houses:
        d = D.draw(b, here[id(b)])
        own += size(d.mesh)
        for p in d.puts:
            unique[p.key] = size(p.pack)
    print("ARRAYS", own, sum(unique.values()), len(unique), flush=True)


if __name__ == "__main__":
    if sys.argv[2] == "details":
        details()
    elif sys.argv[2] == "fronts":
        fronts()
    else:
        walk(sys.argv[2] in ("bench", "cold"), "new" in sys.argv)
