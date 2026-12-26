"""Pictures of the cars (task 0836e3): every design from the same three cameras, in one mid grey and in its colour, at dusk with its lamps on, its set-ups, and all of them side by side.

    ~/venv/bin/python tools/car_sheet.py --out tasks/0836_page/e3/img --car hatchback [--only grey,colour,dusk,setup] [--level near] [--width 960] [--samples 24]
    ~/venv/bin/python tools/car_sheet.py --out tasks/0836_page/e3/img --line-up

One car takes about a minute on 4 cores at 960 px; start two at a time. The light and the yard are ``tools/van_sheet.py``'s."""
from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
ORDER = ("small", "hatchback", "estate", "saloon", "electric_small", "electric_large", "people", "old")        # as on the page
SETUPS = {"small": ({"sign": "school"}, {"doors": "driver"}, {"tow": "ball", "on_roof": "bars", "view": "rear"}), "hatchback": ({"sign": "school"}, {"doors": "all"}, {"doors": "tailgate", "view": "rear"}),
          "estate": ({"on_roof": "box"}, {"sign": "taxi"}, {"doors": "tailgate", "tow": "ball", "view": "rear"}), "saloon": ({"sign": "taxi"}, {"doors": "all"}, {"doors": "tailgate", "view": "rear"}),
          "electric_small": ({"on_roof": "bars"}, {"doors": "driver"}, {"doors": "tailgate", "view": "rear"}), "electric_large": ({"sign": "taxi"}, {"doors": "all"}, {"doors": "tailgate", "view": "rear"}),
          "people": ({"sign": "none"}, {"sign": "none", "on_roof": "box"}, {"doors": "tailgate", "view": "rear"}), "old": ({"on_roof": "bars"}, {"doors": "driver"}, {"tow": "ball", "doors": "tailgate", "view": "rear"})}
SHAPE = .56
READY = None


def shots(c) -> dict:
    """The three cameras, 5 m away: at, to, lens."""
    from fresing_render.core.vehicles.car_kit import CarForm
    f = CarForm(**c.form)
    mid = (f.front + f.rear) / 2
    return {"front": ((f.front + 4.3, 3.9, 1.45), (mid + .25, .05, .70), 58), "side": ((mid, 14.0, 1.25), (mid, 0, .72), 92), "rear": ((f.rear - 4.3, 3.9, 1.45), (mid - .25, .05, .72), 58)}


def put(scene, name, level="near", colour="", state="OFF", at=(0, 0, 0), grey=False, stripes=False, **choices):
    """The car in the scene -> its object."""
    import bpy
    from fresing_render.blender import lamps as L, vehicles as B
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import bake, looks
    sp = V.new("car", design="car_" + name, dirt=0.0, seed=3, **choices)
    m = V.design_of(sp).make(sp, level)
    a, names = bake._arrays(m.parts, m, {})
    me = B._mesh(f"{name} {level}", a, names, m.lamps)
    ob = bpy.data.objects.new(me.name, me)
    scene.collection.objects.link(ob)
    ob.location = at
    sp["paint"] = {**sp["paint"], "scheme": "one", "c1": colour or V.design_of(sp).colour}
    for k, v in B.numbers(sp).items():
        ob[k] = v
    ob["fr_far"] = 0
    if not grey and not stripes:
        L.add(scene, ob, state, lights=state != "OFF")
        return ob

    def plain(n, c, rough, metal=0.0):
        q = bpy.data.materials.new(n)
        q.use_nodes = True
        b = next(x for x in q.node_tree.nodes if x.bl_idname == "ShaderNodeBsdfPrincipled")
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = (*c, 1), rough, metal
        return q
    key = lambda s: s.name.removeprefix("FR vehicle ") if s else ""                                         # noqa: E731
    if stripes:
        g = plain("mirror", (.8, .8, .8), .06, 1.0)
        for i, s in enumerate(me.materials):
            if key(s) in ("body", "bumper_black"):
                me.materials[i] = g
        return ob
    g, d, away = plain("grey", (.33,) * 3, .55), plain("grey pane", (.10,) * 3, .25), plain("grey cover", (1,) * 3, 0)
    nt = away.node_tree
    nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], next(x for x in nt.nodes if x.bl_idname == "ShaderNodeOutputMaterial").inputs[0])
    for i, s in enumerate(me.materials):
        me.materials[i] = away if key(s) == "clear" else d if key(s) in looks.GLASS else g
    return ob


def fresh(samples, **mode):
    import van_sheet as VS
    global READY
    if READY is None:
        READY = VS.ready(samples)
    import bpy
    scene = READY
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for k in [k for k in scene.keys() if k.startswith("fr_")]:                                              # (the last picture's evening)
        del scene[k]
    return (VS, scene, *VS.stage(scene, **mode))


def one(name, out, only, level, width, samples):
    from fresing_render.core.vehicles import car_frame as F
    S = shots(F.module("car", name).car)
    for mode in only:
        if mode in ("grey", "colour", "stripes", "dusk"):
            VS, scene, cam, sun = fresh(samples, grey=mode == "grey", dusk=mode == "dusk", stripes=mode == "stripes")
            if mode == "dusk":                                            # (light enough to see the car as well as its lamps)
                scene.view_settings.exposure = 1.9
            put(scene, name, level, grey=mode == "grey", stripes=mode == "stripes", state="DRIVING" if mode == "dusk" else "OFF")
            for k, (at, to, lens) in S.items():
                if mode != "dusk" or k != "side":
                    VS.shoot(scene, cam, sun, os.path.join(out, f"{name}_{mode}_{k}.jpg"), at, to, lens, SHAPE, width)
        elif mode.startswith("setup"):
            for i, q in enumerate(SETUPS[name], 1):
                if mode[5:] and int(mode[5:]) != i:
                    continue
                q = dict(q)
                view = q.pop("view", "front")
                VS, scene, cam, sun = fresh(samples)
                put(scene, name, level, **q)
                at, to, lens = S[view]
                if q.get("doors") == "tailgate":                              # (the open lid in the picture too)
                    to, lens = (to[0], to[1], to[2] + .22), lens * .86
                VS.shoot(scene, cam, sun, os.path.join(out, f"{name}_setup{i}.jpg"), at, (to[0], to[1], to[2] + (.12 if {"sign", "on_roof"} & set(q) else 0)), lens * .92, SHAPE, width)


def line_up(out, names, width, samples, grey):
    """All of them side by side, 2.6 m apart."""
    VS, scene, cam, sun = fresh(samples, grey=grey)
    from fresing_render.core.vehicles import car_frame as F
    n = len(names)
    for i, name in enumerate(names):
        c = F.module("car", name).car
        front = max(q[0] for q in c.form["outline"])
        put(scene, name, "near", at=(-front, (i - (n - 1) / 2) * -2.45, 0), grey=grey)
    VS.shoot(scene, cam, sun, os.path.join(out, f"line_up{'_grey' if grey else ''}.jpg"), (16.5, 6.5, 3.8), (-1.6, .85, .35), 34, .27, width)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--car", default="")
    ap.add_argument("--only", default="grey,colour,dusk,setup")
    ap.add_argument("--level", default="near")
    ap.add_argument("--width", type=int, default=960)
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--line-up", action="store_true")
    ap.add_argument("--grey", action="store_true")
    a = ap.parse_args(argv)
    import bpy  # noqa: F401 - first: it brings mathutils
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    from fresing_render.core.vehicles import car_frame as F
    names = [n for n in ORDER if F.module("car", n)]
    if a.line_up:
        line_up(out, names, a.width, a.samples, a.grey)
    for n in a.car.split(",") if a.car else ():
        one(n, out, a.only.split(","), a.level, a.width, a.samples)


if __name__ == "__main__":
    main()
