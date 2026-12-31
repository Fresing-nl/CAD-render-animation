"""1034a - the pictures of the page. ``python shots.py <what> <folder> [names] [--w 1600] [--n 96]``: what = a thing, "terrace" or "dash".

Every camera stands in the thing's own metres, so a picture can be made again after a change of the thing. The distances are true: 30 cm and
10 cm from the lens to the place that is sharp.
"""
import importlib
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K          # noqa: E402  (Blender first)
import scenes            # noqa: E402
import stage as S        # noqa: E402
import numpy as np       # noqa: E402

PLACE = {                       # where each stands in its scene: place, turn
    "bike": ((-.95, 1.15, 0), 5), "chair": ((.62, -.35, 0), 26), "barbecue": ((1.45, .75, 0), -20),
    "radio": ((.10, -.186, 0), 0), "gloves": ((.40, -.09, .001), -16), "bag": ((.36, .21, .001), -14)}
GARDEN, CAB = ("bike", "chair", "barbecue"), ("radio", "gloves", "bag")


def off(at, to, d):
    """A camera on the line from ``to`` to ``at``, d metres away."""
    a, b = np.array(at, float), np.array(to, float)
    return tuple(b + (a - b) / np.linalg.norm(a - b) * d)


def near(at, to, d, lens, stop):
    return off(at, to, d), to, lens, stop


SHOTS = {                       # name: camera, looks at, lens, f-number, picture height for 1600 wide
    "chair": {"whole": ((1.35, -2.05, 1.12), (0, 0, .44), 78, 8, 1500), "a30": (*near((.52, -.15, .86), (.225, .06, .62), .30, 40, 9), 1067),
              "b30": (*near((-.02, -.60, .70), (.10, -.24, .45), .30, 40, 9), 1067), "c10": (*near((.36, -.14, .50), (.226, -.008, .421), .10, 45, 11), 1067)},
    "barbecue": {"whole": ((1.05, -2.35, 1.35), (0, 0, .50), 74, 8, 1600), "a30": (*near((.26, -.34, 1.17), (.02, -.01, .955), .30, 38, 9), 1067),
                 "b30": (*near((.62, -.16, .24), (.285, .12, .09), .30, 38, 9), 1067), "c10": (*near((.17, -.44, .83), (.055, -.325, .742), .10, 42, 11), 1067)},
    "bike": {"whole": ((.75, -3.3, 1.15), (-.01, 0, .53), 52, 8, 1067), "a30": (*near((.12, -.42, .47), (-.09, -.07, .33), .30, 38, 9), 1067),
             "b30": (*near((-.12, -.02, 1.24), (.17, .20, 1.075), .30, 38, 9), 1067), "c10": (*near((.10, .14, 1.17), (.215, .224, 1.088), .10, 42, 11), 1067)},
    "radio": {"whole": ((-.20, -.66, .27), (.025, -.08, -.005), 52, 9, 1067), "a30": (*near((-.13, -.36, .13), (-.015, -.09, .046), .30, 40, 11), 1067),
              "b30": (*near((.33, -.30, .15), (.125, -.09, .035), .30, 40, 11), 1067), "c10": (*near((-.075, -.20, .10), (-.035, -.09, .054), .10, 45, 13), 1067)},
    "gloves": {"whole": ((.06, -.46, .42), (.0, -.005, .01), 45, 9, 1067), "a30": (*near((.02, -.36, .17), (.07, -.09, .015), .30, 40, 11), 1067),
               "b30": (*near((-.26, .05, .24), (-.09, .03, .02), .30, 40, 11), 1067), "c10": (*near((-.08, -.07, .10), (-.085, .005, .024), .10, 45, 13), 1067)},
    "bag": {"whole": ((.62, -.92, .52), (.01, 0, .115), 50, 9, 1067), "a30": (*near((.26, -.40, .38), (.105, -.08, .2), .30, 40, 9), 1067),
            "b30": (*near((.58, -.22, .36), (.262, 0, .20), .30, 40, 9), 1067), "c10": (*near((-.15, -.10, .33), (-.195, -.003, .229), .10, 45, 13), 1067)},
    "terrace": {"scene": ((.25, -4.0, 1.42), (.22, .5, .55), 44, 7, 1000)},
    "dash": {"scene": ((-.04, -1.12, .42), (.235, -.03, .055), 45, 8, 1067)},
}
EXPOSURE = {"garden": .35, "cab": .6}


FLOOR = {"radio": ("wood_table_001", 1.2), "gloves": ("white", 1.), "bag": ("wood_floor", 2.)}   # under the pictures from the photos' cameras


def as_photo(what, i, folder, w, n, tag=""):
    """The thing with the camera worked out from the photo ``photos.PHOTOS[what][i]``: the same view, the photo's shape."""
    import bpy
    import fit
    from mathutils import Matrix
    from photos import KNOWN, PHOTOS
    S.fresh()
    K.LEVEL = 0
    garden = what in GARDEN
    if garden:
        scenes.terrace(fence=False)
    else:
        scenes.room(*FLOOR[what])
    name, pw, ph, p = PHOTOS[what][i]
    if what == "gloves":
        k = dict(faces=("palm", "palm"), lay=(((0, 0, 0), 0, 1), ((148, 0, 0), 0, -1)))
    else:
        k = {"radio": dict(tilt=0.)}.get(what, {})     # the photo's set lies flat
    r = importlib.import_module(what).build(**k)
    bpy.context.view_layer.update()
    q = fit.solve([a[1] for a in p], [a[2] for a in p], pw, ph, **KNOWN.get(what, {}))
    cam = fit.camera(q, pw, ph)
    base = r
    if what == "gloves":
        base = next(o for o in r.children_recursive if o.name.startswith("glove L") and o.type == "EMPTY")
    if what == "radio":
        lo, _ = S.box_of(r)
        r.location.z = -lo[2]
        bpy.context.view_layer.update()
    cam.matrix_world = Matrix(base.matrix_world) @ cam.matrix_world
    S.shoot(os.path.join(folder, f"{what}_photo{i + 1}{tag}.jpg"), w, round(ph * w / pw), n, EXPOSURE["garden"] if garden else -.15)


def world(p, name):
    (x, y, z), t = PLACE[name]
    c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
    return (x + p[0] * c - p[1] * s, y + p[0] * s + p[1] * c, z + p[2])


def put(name, **k):
    r = importlib.import_module(name).build(**k)
    r.location = PLACE[name][0]
    r.rotation_euler[2] = math.radians(PLACE[name][1])
    return r


def main(what, folder, names=None, w=1600, n=96, tag=""):
    like = [x for x in names or () if x.startswith("photo")]
    for x in like:
        t = time.time()
        as_photo(what, int(x[5:]) - 1, folder, w, n, tag)
        print("SHOT", what, x, round(time.time() - t), "s", flush=True)
    names = [x for x in names or [] if x not in like]
    if like and not names:
        return
    S.fresh()
    K.LEVEL = 0
    garden = what in GARDEN or what == "terrace"
    (scenes.terrace if garden else scenes.dash)()
    t = time.time()
    for name in (GARDEN if what == "terrace" else CAB if what == "dash" else (what,)):
        put(name)
    print("MADE", what, round(time.time() - t, 1), "s", flush=True)
    for name in names or [*SHOTS[what], *(("grey",) if what in PLACE else ())]:
        at, to, lens, stop, h = SHOTS[what]["whole" if name == "grey" else name]
        if what in PLACE:
            at, to = world(at, what), world(to, what)
        S.camera(at, to, lens, stop)
        S.grey(name == "grey")
        t = time.time()
        S.shoot(os.path.join(folder, f"{what}_{name}{tag}.jpg"), w, round(h * w / 1600), n, EXPOSURE["garden" if garden else "cab"])
        S.grey(False)
        print("SHOT", what, name, round(time.time() - t), "s", flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = {k: a.pop(a.index(k) + 1) for k in ("--w", "--n") if k in a}
    a = [x for x in a if x not in ("--w", "--n")]
    main(a[0], a[1], a[2].split(",") if len(a) > 2 else None, int(opt.get("--w", 1600)), int(opt.get("--n", 96)))
