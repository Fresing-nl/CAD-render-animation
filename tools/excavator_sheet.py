"""Pictures of the excavators put together from modules (task 0908b), in the yard of ``tools/machine_sheet.py``.

    ~/venv/bin/python tools/excavator_sheet.py --shots corner,side --out /tmp/look --width 640 --samples 12           (a quick look)
    ~/venv/bin/python tools/excavator_sheet.py --pose raise=30,stick=-90,curl=-60 --cam "6,5,2 -1,0,1.5 40 .7" --out /tmp/look
    ~/venv/bin/python tools/excavator_sheet.py --only arm,ram --shots links --grey --out /tmp/look                    (some pieces only)
"""
from __future__ import annotations

import argparse
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import machine_sheet as S                                                                                  # noqa: E402

# the poses of the page: digging, stretched out, folded for the lorry
POSES = {"dig": {"raise": 24.3, "stick": -96, "curl": -38}, "reach": {"raise": 11.3, "stick": -38, "curl": -52}, "lorry": {"raise": -3.3, "stick": -157, "curl": -112}, "rest": {}}
# a shot: the camera's place, what it looks at, lens in mm, picture's height by its width, the pose
SHOTS = {
    "corner": ((8.9, 7.9, 1.75), (.35, .10, 2.05), 33, .72, "dig"), "side": ((.4, 30.0, 1.7), (.4, 0, 2.05), 100, .56, "dig"), "rear": ((-11.2, 6.6, 2.0), (-1.3, 0, 1.70), 40, .72, "dig"), "right": ((.4, -30.0, 1.7), (.4, 0, 2.05), 100, .56, "dig"),
    "front": ((22, 0, 1.7), (0, 0, 1.9), 110, 1.0, "dig"), "back": ((-24, 0, 1.7), (-2, 0, 1.75), 130, 1.0, "dig"), "above": ((4.6, 4.4, 5.2), (-1.7, .05, 1.70), 38, .80, "dig"),
    "links": ((6.1, 2.9, 1.7), (3.95, .05, .95), 48, .80, "dig"), "foot": ((1.9, -1.0, 2.3), (-.9, -.1, 1.35), 40, .80, "dig"), "tracks": ((1.9, 3.7, .95), (-.55, 1.0, .45), 38, .66, "dig"), "cab": ((1.35, 3.6, 2.35), (-1.15, .75, 2.05), 36, .84, "dig"),
    "joint": ((5.2, 3.9, 3.0), (3.15, 0, 3.0), 45, .80, "dig"), "engine": ((-6.6, 3.1, 3.5), (-3.3, 0, 2.0), 38, .72, "dig"), "tail": ((-7.8, -3.6, 1.8), (-3.6, -.1, 1.65), 40, .72, "dig"),
    # an eye's height above the ground: 3 m and 10 m from the machine; then closer than anybody of the first round
    "metres_3": ((2.6, 4.7, 1.65), (-1.35, .60, 1.55), 27, .66, "dig"), "metres_10": ((9.0, -8.6, 1.65), (.6, 0, 2.0), 38, .66, "dig"),
    "upper": ((-2.1, 4.6, 2.55), (-3.05, 1.1, 1.75), 42, .66, "dig"), "right_side": ((-.9, -4.7, 2.9), (-2.1, -.8, 1.8), 36, .66, "dig"), "right_front": ((5.9, -7.2, 2.3), (-.55, -.10, 1.75), 34, .70, "dig"), "right_rear": ((-9.6, -6.3, 2.5), (-1.7, -.1, 1.70), 38, .70, "dig"), "rail_foot": ((-.35, -3.0, 2.75), (-1.75, -1.15, 2.20), 45, .70, "dig"),
    "rail_step": ((.75, -3.2, 1.75), (-.72, -1.1, 1.32), 45, .70, "dig"), "arm": ((5.9, 2.5, 3.1), (3.95, 0, 2.75), 40, .66, "dig"),
    "under": ((3.0, 2.0, .62), (-.6, 0, .82), 32, .62, "dig"), "drive": ((-1.45, 3.3, 1.0), (-1.95, 1.15, .52), 40, .66, "dig"), "teeth": ((2.0, 1.9, .95), (3.6, .05, .40), 42, .66, "dig"),
    "seat": ((-1.55, .80, 2.62), (-.72, .62, 1.75), 20, .66, "dig"), "front_pane": ((.9, 1.35, 2.35), (-1.1, .7, 2.0), 38, .66, "dig"),
    "reach": ((9.5, 15.0, 2.2), (2.6, 0, 1.75), 42, .50, "reach"), "lorry": ((2.0, 22.0, 1.8), (.15, 0, 1.45), 75, .40, "lorry")}


WEAR = ["nearly"]                                                      # how worn: ``core/vehicles/wear.READY``


def put(scene, sp, level="close", colour="", grey=False, only=(), at=(0, 0, 0)):
    """The machine in the scene -> its object."""
    import bpy
    from fresing_render.blender import vehicles as B
    from fresing_render.core.vehicles import bake, looks, machine_frame as F, modular as M
    lay = F.FRAME.layout(sp)
    pieces = [p for p in lay.pieces() if not only or p.kind in only or p.module.id in only]
    m = M.joined(pieces, lay.axle_list(), level, False, F.BUDGET)
    a, names = bake._arrays(m.parts, m, {})
    me = B._mesh("excavator " + level, a, names, m.lamps)
    ob = bpy.data.objects.new(me.name, me)
    scene.collection.objects.link(ob)
    ob.location = at
    sp = {**sp, "dirt": 0.0}
    if colour:
        sp["paint"] = {**sp["paint"], "scheme": "one", "c1": colour}
    for k, v in B.numbers(sp).items():
        ob[k] = v
    ob["fr_far"] = 0
    from fresing_render.core.vehicles import wear
    for k, v in wear.numbers(WEAR[0]).items():
        ob[k] = v
    if grey:
        g, d = (bpy.data.materials.new(n) for n in ("grey", "grey pane"))
        for q, c, r in ((g, (.33, .33, .33, 1), .55), (d, (.10, .10, .10, 1), .25)):
            q.use_nodes = True
            b = next(x for x in q.node_tree.nodes if x.bl_idname == "ShaderNodeBsdfPrincipled")
            b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = c, r
        for i, s in enumerate(me.materials):
            me.materials[i] = d if s and s.name.removeprefix("FR vehicle ") in looks.GLASS else g
    return ob


def stripes(scene, ob):
    """Every surface a plain mirror under a sky of even bands: a bump, a flat or a kink bends or breaks them (the rule "Smooth surfaces" of 0885)."""
    import bpy
    nt = scene.world.node_tree
    nt.nodes.clear()
    n, link = nt.nodes.new, nt.links.new
    co, sep, angle, wave, bg, out = (n("ShaderNode" + k) for k in ("TexCoord", "SeparateXYZ", "Math", "Math", "Background", "OutputWorld"))
    link(co.outputs["Generated"], sep.inputs[0])
    angle.operation, wave.operation = "ARCSINE", "SINE"
    link(sep.outputs[2], angle.inputs[0])
    mul = n("ShaderNodeMath")
    mul.operation, mul.inputs[1].default_value = "MULTIPLY", 44.0
    link(angle.outputs[0], mul.inputs[0])
    link(mul.outputs[0], wave.inputs[0])
    ramp = n("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .42, .58
    add = n("ShaderNodeMath")
    add.operation, add.inputs[1].default_value, add.inputs[2].default_value = "MULTIPLY_ADD", .5, .5
    link(wave.outputs[0], add.inputs[0])
    link(add.outputs[0], ramp.inputs[0])
    link(ramp.outputs[0], bg.inputs[0])
    link(bg.outputs[0], out.inputs[0])
    m = bpy.data.materials.new("mirror")
    m.use_nodes = True
    b = next(x for x in m.node_tree.nodes if x.bl_idname == "ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value, b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = (.8, .8, .8, 1), 1.0, .03
    for i in range(len(ob.data.materials)):
        ob.data.materials[i] = m
    for o in scene.objects:
        if o.type == "LIGHT" or o.name.startswith("floor"):
            o.hide_render = True


def machine(design, size="", **choices):
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import machine_frame                                                 # noqa: F401
    d = V.design("machine_" + design)
    return V.new(d.kind, design=d.id, **({"size": size} if size else {}), **choices)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--kind", default="excavator")
    p.add_argument("--size", default="")
    p.add_argument("--set", default="", help="tool=hammer,coupler=hitch")
    p.add_argument("--shots", default="")
    p.add_argument("--cam", action="append", default=[])
    p.add_argument("--pose", default="", help="dig, reach, lorry, rest, or raise=30,stick=-90")
    p.add_argument("--only", default="")
    p.add_argument("--out", required=True)
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--level", default="close")
    p.add_argument("--colour", default="")
    p.add_argument("--grey", action="store_true")
    p.add_argument("--stripes", action="store_true", help="a mirror under striped light")
    p.add_argument("--wear", default="nearly", help="new, nearly, used, worn")
    p.add_argument("--tag", default="")
    a = p.parse_args(argv)
    WEAR[0] = a.wear
    os.makedirs(a.out, exist_ok=True)
    t = time.time()
    scene = S.ready(a.samples)
    cam, sun = S.stage(scene, False, a.grey)
    if not a.grey:
        scene.view_settings.exposure -= .55                           # yellow paint in full sun: any brighter and it washes out
    pairs = lambda text: {k: float(v) if v.replace(".", "", 1).lstrip("-").isdigit() else v for k, v in (q.split("=") for q in text.split(",") if q)}                              # noqa: E731
    extra = {k: v if k != "size" else f"{v:g}" for k, v in pairs(a.set).items()}
    given = None if not a.pose else POSES[a.pose] if a.pose in POSES else pairs(a.pose)
    shots = [(n, *SHOTS[n]) for n in a.shots.split(",") if n] + [(f"cam{i}", *S.cam_text(c), "dig") for i, c in enumerate(a.cam)]
    obs = {}
    for n, at, to, lens, shape, pose in shots:
        q = given if given is not None else POSES[pose]
        key = tuple(sorted(q.items()))
        if key not in obs:
            obs[key] = put(scene, {**machine(a.kind, a.size, **extra), **{"to_" + k: v for k, v in q.items()}}, a.level, a.colour, a.grey, tuple(x for x in a.only.split(",") if x))
            if a.stripes:
                stripes(scene, obs[key])
            print(len(obs[key].data.polygons), "triangles", round(time.time() - t, 1), "s", flush=True)
        for k, ob in obs.items():
            ob.hide_render = k != key
        t = time.time()
        f = os.path.join(a.out, "_".join(x for x in (a.tag, "" if a.level == "close" else a.level, "grey" if a.grey else "", "stripes" if a.stripes else "", n) if x) + ".jpg")
        S.shoot(scene, cam, sun, f, at, to, lens, shape, a.width, *((.55, 62) if a.grey else ()))
        print(f, round(time.time() - t, 1), "s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
