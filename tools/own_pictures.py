"""1046c. Run with the project Python and an output folder. All dimensions invented."""
import sys
import time
from pathlib import Path
from statistics import median

import bpy
import mathutils
import numpy as np

import block_pictures
from fresing_render.core import block_body, block_building as bb, own_opening as own
from fresing_render.blender import buildings


def examples():
    steel, green, red, brass = [("own", c) for c in ("#253039", "#26534b", "#a33924", "#bd9058")]
    glass, sky = ("own", "#2f4856g"), ("own", "#658694g")
    m = own.Mesh()
    m.box(0, 1.05, .06, .16, 0, 2.25, red)
    for x in (0, .975):
        m.box(x, x+.075, .018, .06, 0, 2.25, green)
    m.box(.075, .975, .018, .06, 2.17, 2.25, green)
    for z, top in ((.17, .68), (.80, 2.04)):
        m.box(.17, .88, .04, .06, z, top, brass)
        m.box(.194, .856, .034, .04, z+.024, top-.024, glass if z > .7 else red)
    for z in (1.1, 1.41, 1.72):
        for a, end in ((.205, .51), (.54, .844)):
            m.box(a, end, .018, .034, z, z+.025, red)
    m.box(.51, .54, .015, .034, .832, 2.008, red)
    for x in (.189, .844):
        m.box(x, x+.016, .018, .034, .815, 2.024, red)
    for z in (.816, 2.008):
        m.box(.205, .844, .022, .034, z, z+.016, red)
    m.box(.109, .147, -.012, .06, .95, 1.21, brass)
    m.box(.116, .263, -.049, 0, 1.11, 1.14, brass)
    m.box(.20, .85, .01, .06, .024, .106, brass)
    door = own.snapshot(m, "door")

    m = own.Mesh()
    m.box(-1.04, 1.04, -1.05, 0, 0, .14, ("own", "#cfc3aa"))
    for x in (-.98, .98):
        for y in np.linspace(-1., -.045, 9):
            m.box(x-.011, x+.011, y-.011, y+.011, .14, 1.18, steel)
        m.box(x-.024, x+.024, -1., 0, 1.18, 1.22, steel)
        m.box(x-.014, x+.014, -1., 0, .205, .23, steel)
    for x in np.linspace(-.88, .88, 17):
        m.box(x-.01, x+.01, -1.01, -.99, .14, 1.18, steel)
    m.box(-1.004, 1.004, -1.024, -.976, 1.18, 1.22, green)
    m.box(-.98, .98, -1.014, -.986, .205, .23, steel)
    balcony = own.snapshot(m, "balcony")

    m = own.Mesh()
    m.box(0, 3, .044, .115, 0, 2.6, steel)
    for k in range(6):
        z = k*2.6/6
        m.box(.04, 2.96, .009, .044, z+.007, z+.43, ("own", "#30577a"))
        if k == 4:
            for x in np.linspace(.16, 2.26, 4):
                m.box(x, x+.58, -.02, .009, z+.074, z+.355, steel)
                m.box(x+.032, x+.548, -.021, -.02, z+.106, z+.323, sky)
                m.box(x+.28, x+.30, -.03, -.02, z+.10, z+.33, steel)
        else:
            for i in range(1, 4):
                m.box(.04, 2.96, .004, .009, z+i*.106, z+i*.106+.009, ("own", "#496e90"))
    for x in (0, 2.96):
        m.box(x, x+.04, -.005, .044, 0, 2.6, steel)
    gate = own.snapshot(m, "gate")

    m = own.Mesh()
    m.box(-.065, .065, -.025, 0, .095, .32, steel)
    m.box(-.022, .022, -.18, -.025, .24, .285, steel)
    m.box(-.08, .08, -.31, -.15, .06, .34, ("own", "#ffe4a6"))
    for x in (-.08, .08):
        for y in (-.31, -.15):
            m.box(x-.01, x+.01, y-.01, y+.01, .055, .35, steel)
    m.lathe([(.045, 0), (.137, .06), (.137, .074)], steel, (0, -.23), 8, caps=(True, True))
    m.lathe([(.16, .335), (.16, .355), (.045, .43), (.024, .46)], steel, (0, -.23), 8, caps=(True, True))
    lamp = own.snapshot(m, "lamp", front="-Y")
    return {p["kind"]: p for p in (own.sample(), door, balcony, gate, lamp)}


def cases():
    p = examples()
    for i, (kind, style, span, height, parts) in enumerate((
        ("row", "nl_thirties", 9, 6.4, {"style:nl_thirties": ["window", "door"]}),
        ("flats", "town_gallery", 12, 9.6, {"side:0.0": ["balcony"], "floor:0.0.0": ["door"]}),
        ("industry", "sheet_depot", 14, 5, {"side:0.0": ["gate", "lamp"]}),
        ("detached", "gb_thirties", 8, 6.2, {"floor:0.0.0": ["door", "lamp"], "floor:0.0.1": ["window"]}),
    ), 1):
        fittings = {key: {k: p[k] for k in kinds} for key, kinds in parts.items()}
        blocks = [block_body.box(-span/2, 0, span/2, 8, height, rise=1.6 if i == 3 else 0)]
        yield i, dict(blocks=blocks, kind=kind, style=style, number=113, fittings=fittings)


def render(sc, root, i, data):
    used = set()
    d = bb.draw(**data, used=used)
    print(i, used, d.said, [s for s in d.slots if s.startswith("0.0.")][:18], flush=True)
    ob = bpy.data.objects.new("House", buildings.mesh("Front", d.whole(), d.number))
    sc.collection.objects.link(ob)
    cam = sc.camera
    for view in ("street", "near"):
        cam.data.lens = 42
        x, y, z, target, up = [(1.75, -5.6, 1.7, -1.3, 1.36), (3, -6.3, 2.2, 0, 4.4),
                               (6.45, -5.8, 1.65, 3.43, 1.45), (-3.65, -4.4, 1.55, -1.65, 1.22)][i-1]
        if view == "street":
            x, y, z, target, up = 7, -(18 if i in (1, 4) else 25), 1.7, 0, (3, 4.7, 2.8, 3)[i-1]
        cam.location = (x, y, z)
        cam.rotation_euler = (mathutils.Vector((target, 0, up))-cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.resolution_x, sc.render.resolution_y = 840, 600
        sc.render.filepath = str((root / f"{i}-{view}.jpg").resolve())
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(ob, do_unlink=True)


def measure():
    """Warm median, core draw including joining the mesh. No Blender materials or rendering."""
    for i, data in cases():
        for label, kwargs in (("original", dict(data, fittings={})), ("mine", data)):
            for level in ("full", "light"):
                times = []
                for _ in range(6):
                    start = time.perf_counter()
                    d = bb.draw(**kwargs, level=level)
                    pack = d.whole()
                    times.append(1000*(time.perf_counter()-start))
                print(i, label, level, round(median(times[1:]), 1), pack.triangles())
    for name, p in examples().items():
        w, _, h = p["size"]
        print(name, len(p["t"]), len(own.twin(np.array(p["v"]), np.array(p["t"]))[1]))


if __name__ == "__main__":
    if sys.argv[1:] == ["--measure"]:
        measure()
        sys.exit()
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=True, parents=True)
    sc = block_pictures.scene()
    sc.cycles.samples = 8
    for i, data in cases():
        if len(sys.argv) == 2 or str(i) in sys.argv[2:]:
            render(sc, root, i, data)
