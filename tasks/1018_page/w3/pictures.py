"""1018w3. Run from either checkout with Blender's Python. Pass output folder and shot names."""
import math
import os
from pathlib import Path
import resource
import runpy
import bpy
import sys
import time

sys.path.insert(0, os.getcwd())
from tools import building_picture as P
from fresing_render.blender import buildings as BL
from fresing_render.core import building_gen as G, building_rows as R
from fresing_render.core.building_pieces import shell

NL, IT, GB = "nl_thirties", "it_old_town", "gb_thirties"
# code, house number, target on the front, description
SHOTS = {
    "F01": (9, 1, -2.75, .65, "Recessed panels between capped piers"),
    "F02": (53, 1, -3.25, .65, "Iron bars set into a dwarf wall"),
    "F03": (74, 1, -2.25, .65, "Pales in front of a hedge"),
    "F04": (51, 4.1, -2.25, .65, "Boards on alternate sides of the rails"),
    "F05": (24, 1, -3.25, .65, "Overlapping boards"),
    "F06": (14, 1, -3.75, .65, "Clipped hedge with masonry stops"),
    "F07": (2, 1, -2.25, .65, "Split pales between wire pairs"),
    "G01": (30, 4.50, -2.50, .72, "Pales rising to a crown"),
    "G02": (4, 4.31, -4, .67, "Boarded and braced garden gate"),
    "G03": (26, 4.42, -3, .88, "Hoops over an iron gate"),
    "D01": (7, 1.625, -.56, .14, "Landing falling away from the door"),
    "D02": (8, 1.425, -.56, .14, "Grate recessed in the landing"),
    "D03": (117, 4.3125, -.56, .20, "Bottom step with side returns"),
    "R01": (142, .84, -1, 3.55, "Paired rods"),
    "R02": (4, .98, -1, 3.56, "Low kick plate"),
    "R03": (84, 3.05, -1, 3.96, "Double neck rail"),
    "R04": (57, .81, -1, 3.6, "Flat bars on edge"),
    "B01": (27, .7, -.12, 3.70, "French guard on jamb plates"),
    "B03": (27, 2.8, -1.2, 2.98, "Two bays on three brackets"),
    "B06": (67, 2.9, -1.25, 3.1, "Gallery with an open rain slot"),
    "B02": (106, 2.82, -.52, 4.28, "Side screen"),
    "B04": (24, .33, -.52, 3.65, "Closed returns"),
    "B05": (14, .79, -.80, 2.92, "Stepped corbels under the deck"),
    "B10": (142, .49, -.8, 2.83, "Twin outriggers"),
    "H01": (28, 3.87, 0, 2.59, "Gauged flat arch"),
    "H02": (4, 3.828, 0, 2.54, "Two rows of soldiers"),
    "H03": (95, .53, 0, 2.57, "Lintel on projecting end pads"),
    "H04": (43, 4.12, 0, 4.94, "Spring blocks under an arch ring"),
    "H05": (2, 4.25, 0, 2.98, "Shallow relieving arch"),
    "H06": (38, 3.22, 0, 2.43, "Recessed head and steel toe"),
    "W01": (8, 1.425, 0, 4.13, "Recessed spandrel"),
    "W02": (58, 3.03, 0, 1.45, "V joints"),
    "W03": (11, 1.61, 0, 3.67, "Hanging tiles"),
    "W04": (14, 1.5, 0, 4.16, "Framed panel between pilasters"),
    "W05": (2, 2.65, 0, 2.65, "Two corbel courses"),
    "W06": (4, 4.31, 0, 4.03, "Boarded apron and cover strips"),
    "P01": (21, 1.0, 0, .14, "Engineering brick foot"),
    "P02": (14, 2.9, 0, .14, "Battered foot"),
    "P03": (26, 5.63, 0, .14, "Rolled tile skirt"),
    "C01": (85, 0, .24, 1.4, "Rebated corner"),
    "C02": (12, .20, 0, 1.4, "Paired quoins"),
    "C03": (7, .20, 0, 1.4, "Chamfered quoins"),
    "L01": (15, .7, 0, 3.9, "Double string course"),
    "L02": (5, .7, 0, 4, "Slotted string course"),
    "L03": (1, .7, 0, 3.9, "Header band"),
    "I01": (28, 1.35, 0, .98, "Folded tray with turned ends"),
    "I02": (4, 1.325, 0, .96, "Sill ears"),
    "I03": (14, .57, 0, 1.06, "Hooked tile lip"),
    "I49": (3, 3.74, -.72, .94, "Bay apron and perimeter joint"),
    "M01": (55, 2.72, 0, 1.5, "Rock faces with dressed margins"),
    "M02": (18, 4.78, 0, 1.5, "Alternating deep and shallow courses"),
    "M03": (28, .4, 0, 1.2, "Levelling courses in rubble"),
}
FRONTS = "F01 G02 D02 D03 R02 B05 B03 B06 B04 H02 W03 C02 M02 L01".split()
ITALIAN = {"I01", "I02", "W02", "W04"}


def house(code):
    n = SHOTS[code][0]
    b = G.make("row", n, IT if code[0] in "CLM" or code in ITALIAN else NL)
    if code == "P03":
        b = G.change(b, "things/main/0", "")
    if code == "H04":
        b = G.change(b, "things/main/0/1/1", "")
    if code in ("B03", "B06"):
        for i in (0, 1):
            b = G.change(b, f"main/0/1/{i}", "B")
    return b


def select(b):
    return shell.new_front(b) if hasattr(shell, "new_front") else b


lighting = runpy.run_path(str(Path(__file__).resolve().parents[1] / "n" / "pictures.py"))


def render(folder, name, scene=None):
    bench = name == "time"
    street = bench or name.startswith("walk")
    size = 800 if bench else int(os.getenv("WIDTH", "800"))
    if street:
        sc = P.scene(size, size * 5 // 8, 4 if bench else 3)
    elif scene is not None:
        sc = scene
        bpy.context.view_layer.material_override = None
        for ob in list(sc.objects):
            if ob.type == "MESH":
                bpy.data.meshes.remove(ob.data, do_unlink=True)
    else:
        sc = lighting["setup"](size, int(os.getenv("SAMPLES", "3")), True)
        sc.render.image_settings.file_format = "PNG"
        sc.render.resolution_y = size * 5 // 8
    sc.render.threads_mode = "FIXED"
    sc.render.threads = int(os.getenv("THREADS", "4"))
    sc.cycles.max_bounces = 3
    sc.cycles.transparent_max_bounces = 5
    sc.render.use_persistent_data = True
    P.WEATHER["cloud"] = dict(hour=12., clouds=1., north=50.)
    if street:
        bs = R.street([(0, 0), (3000, 0)], 1018, {"row": 1}, {NL: 1}, sides=(1,)).buildings[:200 if bench else 40]
        x = 14 if bench else int(name[4:])
        eye, target, lens = (x, 3.5, 1.65), (x + 8, 7.6, 2.25), 27
        P.CLOSE = 8
        P.ground(sc, 5, 2)
        levels = [P.level_of(b, eye) for b in bs]
        print(name, {k: levels.count(k) for k in set(levels)}, flush=True)
        start = time.perf_counter()
        BL.street([select(b) for b in bs], lambda b: P.level_of(b, eye))
        print("assembly", time.perf_counter() - start, "peak KiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, flush=True)
        sky = "cloud" if x == 31 else "dusk" if x == 49 else "day"
    else:
        code = name[:3]
        _, x, y, z, title = SHOTS[code]
        target = x, y, z
        r = 3 if name.endswith("front") else 1
        axis = (-.46, -1, .22 if z < 1.8 else -.18)
        if code[0] in "DP":
            axis = (.38, -1, .63)
        if code[0] == "C":
            axis = (-1, -.38, .15) if code == "C01" else (-.85, -1, .15)
        if code[0] in "BI":
            axis = (-.65, -1, -.4)
        if code == "B06":
            axis = (.4, -1, .6) if r == 3 else (.25, -1, 2)
        if code == "B04":
            axis = (-1, -.55, .12) if r == 1 else (-.22, -1, .10)
        if code == "B02":
            axis = (-1, -.10, .12)
            sc.cycles.max_bounces = 10
            sc.cycles.transmission_bounces = 8
            sc.cycles.transparent_max_bounces = 10
        eye = tuple(p + a * r / math.hypot(*axis) for p, a in zip(target, axis))
        lens = 23 if r == 1 else 20
        P.slab("paving", -100, 100, -100, 100, .005, P.plain("paving", (.48, .47, .44), .9, .18, 8))
        BL.add(select(house(code)), "close")
        sky = "cloud" if int(code[1:]) % 2 == 0 else "day"
    P.camera(sc, eye, target, lens)
    if street:
        P.sky(sc, sky)
    else:
        bpy.data.lights["Sun"].energy = 3.5 if sky == "day" else 0
        bg = sc.world.node_tree.nodes["Background"]
        bg.inputs[0].default_value = (.44, .61, .87, 1) if sky == "day" else (.89, .93, .98, 1)
        bg.inputs[1].default_value = 1.08 if sky == "day" else 1.24
    if name.endswith("grey"):
        P.grey(sc)
    for _ in range(3 if bench else 1):
        seconds = P.render(sc, str(folder / (name + ".png")))
        print("seconds", name, round(seconds, 3), "peak KiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, flush=True)

    return None if street else sc


if __name__ == "__main__":
    scene = None
    for shot in sys.argv[2:] or [*SHOTS, *(s + "front" for s in FRONTS), "B05grey", "walk14", "walk31", "walk49"]:
        scene = render(Path(sys.argv[1]).resolve(), shot, scene)
