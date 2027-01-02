"""Pictures from inside a metro car or a tram (task 0905h): one car at "Full", its neighbours plainer, a tunnel, a street or open land outside; many cameras from one load.

    ~/venv/bin/python tools/saloon_sheet.py rail_metro_mid --out /tmp/look --tag t --outside tunnel --cam "seat -9.45,.99,2.30 -7.17,-.48,2.3 17 .68" --cam "…"

``--cam`` = "name x,y,z x,y,z mm shape": the eye, what it looks at, the lens, height by width; x = 0 is the car's front coupling, the car reaches to minus its length. ``--before`` / ``--after`` = designs coupled
to it. Paint, dirt and choices as in ``coach_sheet.py``."""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]


def look(name, colour, rough=.8, light=0.0):
    import bpy
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = rough
    if light:
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*colour, 1), light
    return m


def tunnel(scene, half=60.0):
    """A bored tunnel: rings of concrete with their joints, a walkway, cables on brackets, a lamp every ten metres, gone soft with speed when the car drives."""
    import bpy
    wall, dark, lamp, steel = look("tunnel wall", (.23, .22, .205), .9), look("tunnel dark", (.05, .05, .05), .9), look("tunnel lamp", (1.0, .86, .62), .5, 9.0), look("tunnel cable", (.035, .035, .04), .55)
    n, r, c = 40, 2.75, 1.95
    arc = [(r * math.cos(a), c + r * math.sin(a)) for a in (math.radians(-40 + 260 * k / n) for k in range(n + 1))]
    V, F, M = [], [], []
    for x in [q for i in range(int(2 * half / 1.5)) for q in (-half + 1.5 * i + .012, -half + 1.5 * i + 1.488)]:
        V += [(x, y, z) for y, z in arc]
    k, rows = n + 1, len(V) // (n + 1)
    for j in range(rows - 1):
        F += [(j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i) for i in range(n)]
        M += [j % 2] * n
    me = bpy.data.meshes.new("tunnel")
    me.from_pydata(V, [], F)
    me.materials.append(wall), me.materials.append(dark)
    me.polygons.foreach_set("material_index", M)
    ob = bpy.data.objects.new("tunnel", me)
    scene.collection.objects.link(ob)

    def box(name, size, at, m):
        bpy.ops.mesh.primitive_cube_add(size=1, location=at)
        q = bpy.context.object
        q.name, q.scale = name, size
        q.data.materials.append(m)
        return q
    for s in (1, -1):
        box("walkway", (2 * half, .55, 1.0), (0, s * 2.35, .45), wall)
        for i, z in enumerate((1.62, 1.72, 1.82, 3.05, 3.13)):
            box("cable", (2 * half, .05, .05), (0, s * (math.sqrt(max(r * r - (z - c) ** 2, 0)) - .07), z), steel)
        for x in range(int(-half), int(half), 9):
            box("tunnel lamp", (.62, .05, .09), (x + 2.5 * s, s * (math.sqrt(r * r - (2.72 - c) ** 2) - .06), 2.72), lamp)
            box("bracket", (.05, .10, .36), (x + 5, s * (math.sqrt(r * r - (1.72 - c) ** 2) - .05), 1.72), steel)


def houses(scene, half=70.0, night=False):
    """A plain street front on both sides: storeys, windows, shops with their light on in the evening."""
    import bpy
    import random
    rnd = random.Random(4)
    walls = [look(f"house {i}", c, .9) for i, c in enumerate(((.42, .35, .27), (.30, .16, .11), (.52, .49, .43), (.24, .25, .26), (.38, .30, .20)))]
    glass, trim = look("house glass", (.03, .04, .05), .08), look("house trim", (.55, .54, .50), .7)
    lit = [look(f"house light {i}", c, .5, 2.2 if night else .25) for i, c in enumerate(((1.0, .72, .38), (1.0, .82, .56), (.80, .90, 1.0)))]

    def box(size, at, m):
        me = cube.copy()
        me.materials.clear()
        me.materials.append(m)
        q = bpy.data.objects.new("house", me)
        q.location, q.scale = at, size
        scene.collection.objects.link(q)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -50))
    cube = bpy.context.object.data
    for s in (1, -1):
        x = -half
        while x < half:
            w, n, m = rnd.uniform(7, 13), rnd.randint(3, 5), rnd.choice(walls)
            y, h = s * 14.5, 4.0 + 3.1 * n
            box((w - .05, 8, h), (x + w / 2, y + s * 4, h / 2), m)
            box((w - .05, .25, .30), (x + w / 2, y - s * .10, 3.9), trim)
            k = max(2, round(w / 2.4))
            for i in range(k):
                cx = x + w * (i + .5) / k
                box((w / k - .5, .05, 2.6), (cx, y - s * .02, 1.75), rnd.choice(lit) if rnd.random() < .8 else glass)
                for j in range(n):
                    cz = 5.6 + 3.1 * j
                    box((1.30, .06, 1.85), (cx, y - s * .02, cz), trim)
                    box((1.10, .08, 1.65), (cx, y - s * .03, cz), rnd.choice(lit) if rnd.random() < (.35 if night else 0) else glass)
            x += w
        for x in range(int(-half), int(half), 14):                                     # trees and lamps along the pavement
            bpy.ops.mesh.primitive_cylinder_add(radius=.12, depth=4, location=(x, s * 8.2, 2))
            bpy.context.object.data.materials.append(look("trunk", (.10, .07, .05)))
            for j in range(9):
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rnd.uniform(.7, 1.15), location=(x + rnd.uniform(-.9, .9), s * 8.2 + rnd.uniform(-.9, .9), 4.6 + rnd.uniform(-.7, 1.2)))
                bpy.context.object.data.materials.append(look("leaves", (.045 + .02 * rnd.random(), .095 + .03 * rnd.random(), .025)))
            box((.10, .10, 5.2), (x + 7, s * 5.2, 2.6), glass)
            box((.55, .22, .10), (x + 7, s * 5.1, 5.2), look("street lamp", (1, .80, .52), .5, 25 if night else 1))


def grey(scene):
    """Everything of one grey but what is seen through and what gives light: a grey lamp would leave the car dark."""
    import bpy
    clay = look("clay", (.42, .42, .42), .75)
    names = {}
    for ob in scene.objects:
        for slot in ob.material_slots:
            m = slot.material
            if m is None:
                continue
            if m.name not in names:
                n = m.name.lower()
                names[m.name] = n.endswith("pane") or any(w in n for w in ("lamp", "lit", "clear", "glass", "window"))
            if not names[m.name]:
                slot.link = "OBJECT"
                slot.material = clay


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("car")
    p.add_argument("--cam", action="append", default=[])
    p.add_argument("--out", required=True)
    p.add_argument("--tag", default="in")
    p.add_argument("--outside", default="land", choices=("land", "tunnel", "street"))
    p.add_argument("--night", action="store_true")
    p.add_argument("--width", type=int, default=900)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--level", default="full")
    p.add_argument("--set", default="{}")
    p.add_argument("--before", default="")
    p.add_argument("--after", default="")
    p.add_argument("--paint", default="{}")
    p.add_argument("--dirt", type=float, default=.12)
    p.add_argument("--ev", type=float, default=1.3)
    p.add_argument("--plain", action="store_true", help="grey, without the materials")
    p.add_argument("--eyes", default="", help="the app's own places for a camera: seat,door,end,cab")
    p.add_argument("--keep", default="", help="also save the scene here")
    a = p.parse_args()
    import bpy
    import coach_sheet as C
    import machine_sheet as S
    import train_sheet as T
    from fresing_render.core.vehicles import train_frame as F
    T.DIRT[0] = a.dirt
    T.PAINT.update(json.loads(a.paint))
    t, scene = time.time(), S.ready(a.samples)
    cam, sun = S.stage(scene, a.night or a.outside == "tunnel", False)
    scene.view_settings.exposure += a.ev
    cam.data.clip_start = .02
    if a.outside == "tunnel" or a.night:
        sun.data.energy = 0
        for w in bpy.data.worlds:
            for q in w.node_tree.nodes if w.node_tree else ():
                if q.type == "BACKGROUND":
                    q.inputs["Strength"].default_value = .0 if a.outside == "tunnel" else .012
    scene.objects["floor"].location.z = -.75
    T.track(scene, 100.0)
    if a.outside == "street":
        C.street(scene)
        houses(scene, night=a.night)
    if a.outside == "tunnel":
        tunnel(scene)
    row = [(a.before, "near", {})] * bool(a.before) + [(a.car, a.level, json.loads(a.set))] + [(a.after, "near", {})] * bool(a.after)
    longs = [F.FRAME.layout(T.model(n.lstrip("="), "light", "body", **c)[0]).length for n, _l, c in row]
    x = longs[0] if a.before else 0.0
    for (n, level, c), long in zip(row, longs):
        ob = T.put(scene, n.lstrip("="), level, "", "DRIVING", False, "", **c)
        ob.location.x = x - long / 2
        ob.rotation_euler.z = math.pi if n[0] == "=" else 0
        for q in scene.objects:
            if q.name.startswith(("mark", "texts")) and q.parent is None:
                q.parent = ob
        if level == a.level and a.eyes:
            from fresing_render.core.vehicles import spec as SP
            from fresing_render.core.vehicles.trains.saloon.eyes import eyes
            g = lambda q: ",".join(f"{w + d:.3f}" for w, d in zip(q, (ob.location.x, 0, 0)))                       # noqa: E731
            sp = SP.change(SP.new(SP.design(n).kind, design=n), **c)
            a.cam += [f"{e.id} {g(e.at)} {g(e.to)} {e.lens:g} .62" for e in eyes(sp) if e.id in a.eyes.split(",")]
        x -= long
    if a.plain:
        grey(scene)
    os.makedirs(a.out, exist_ok=True)
    print(f"ready after {time.time() - t:.0f} s")
    if a.keep:
        bpy.ops.wm.save_as_mainfile(filepath=a.keep)
    for c in a.cam:
        name, rest = c.split(" ", 1)
        t1 = time.time()
        S.shoot(scene, cam, sun, os.path.join(a.out, f"{a.tag}_{name}{'_grey' if a.plain else ''}.jpg"), *S.cam_text(rest), a.width)
        print(f"{name}: {time.time() - t1:.0f} s")


if __name__ == "__main__":
    main()
