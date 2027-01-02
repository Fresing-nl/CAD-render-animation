"""Pictures of the walking excavator put together from modules (task 0908b), in the yard of ``tools/machine_sheet.py``: ``excavator_sheet.py`` with its own places.

    ~/venv/bin/python tools/walker_sheet.py --shots corner,side --out /tmp/look --width 1000 --samples 10
    ~/venv/bin/python tools/walker_sheet.py --only leg,wheel,ram,line --shots leg --out /tmp/look             (some pieces only)
"""
from __future__ import annotations

import sys

import excavator_sheet as E

# standing as it drives, digging before itself, a leg up on a bank, stretched out
WIDE = {f"side_{i}": 25 for i in ("fl", "fr", "rl", "rr")} | {f"turn_{i}": a for i, a in (("fl", -25), ("fr", 25), ("rl", 25), ("rr", -25))}
WIDE = {k: (v if k.startswith("side") else 0) for k, v in WIDE.items()}
E.POSES = {"rest": {}, "dig": {"raise": 30, "stick": -105, "curl": -45, "out": .5}, "reach": {"raise": 22, "stick": -62, "curl": -40, "out": 1.0}, "wide": {**WIDE, "raise": 34, "stick": -112, "curl": -45, "out": .5}}
# a shot: the camera's place, what it looks at, lens in mm, picture's height by its width, the pose
E.SHOTS = {
    "corner": ((6.6, 7.0, 1.85), (-1.35, .15, 1.75), 34, .72, "dig"), "side": ((-1.15, 30.0, 1.7), (-1.15, 0, 1.95), 96, .56, "dig"), "rear": ((-11.4, 6.4, 2.2), (-2.55, 0, 1.45), 42, .72, "dig"), "right": ((-1.15, -30.0, 1.7), (-1.15, 0, 1.95), 96, .56, "dig"),
    "front": ((19, 0, 1.7), (0, 0, 1.75), 105, 1.0, "dig"), "back": ((-24, 0, 1.7), (-2, 0, 1.55), 130, 1.0, "dig"), "above": ((3.4, 5.2, 5.6), (-2.3, .05, 1.35), 38, .80, "dig"), "wide": ((6.6, 7.4, 2.4), (-1.5, .15, 1.55), 32, .72, "wide"),
    "leg": ((1.0, 2.9, 1.75), (-1.0, .55, .80), 38, .75, "dig"), "leg_in": ((.9, -.55, 1.55), (-.9, .55, .80), 30, .80, "dig"), "wheel": ((1.55, 2.75, .95), (.05, 1.05, .66), 48, .85, "dig"), "tyre": ((2.6, 1.5, .9), (.05, .95, .66), 55, .85, "dig"),
    "foot": ((1.5, .25, .75), (-.15, .25, .50), 40, 1.0, "dig"), "frame": ((-2.6, 3.1, .95), (-2.6, .4, .85), 30, .66, "dig"), "under": ((1.8, .4, .55), (-2.0, 0, .85), 34, .66, "dig"),
    # a leg from the side, from below and from the front (round 3: its lift cylinder lies on top), and the machine on rocks
    "leg_side": ((-1.25, 3.7, .75), (-.80, .55, .80), 50, .66, "dig"), "leg_below": ((-.95, 2.35, .10), (-1.0, .55, .88), 32, .75, "dig"), "leg_front": ((-5.35, .50, 1.22), (-3.05, .60, .78), 36, .75, "dig"), "leg_his": ((-.35, 2.9, 1.45), (-1.15, .55, .95), 45, .75, "dig"),
    "rocks": ((6.6, 7.4, 1.6), (-.9, .15, 1.55), 32, .72, "dig"), "rocks_low": ((2.6, 4.6, .75), (-1.2, .3, .95), 34, .66, "dig"), "cab": ((-.45, 3.9, 2.35), (-2.15, .75, 1.95), 38, .84, "dig"),
    "inside": ((-.3, 1.9, 2.35), (-2.0, .7, 1.85), 40, .84, "dig"), "bucket": ((4.7, 2.6, 1.5), (2.4, -.15, .95), 45, .80, "dig"), "joint": ((3.9, 3.4, 3.4), (1.3, -.2, 2.9), 45, .80, "dig"), "boom": ((.9, 3.2, 3.1), (-.6, -.2, 2.35), 36, .75, "dig"),
    "engine": ((-6.3, 2.9, 3.3), (-3.3, 0, 1.75), 40, .72, "dig"), "tail": ((-7.4, -3.4, 1.9), (-3.4, -.1, 1.45), 40, .72, "dig"), "tank": ((-.6, -3.9, 2.3), (-2.4, -.8, 1.6), 36, .75, "dig"),
    "reach": ((8.5, 13.0, 2.2), (1.3, 0, 1.85), 40, .55, "reach")}


def rocks(x, y):
    """The height of a ground with boulders: each a lump with uneven faces and rounded edges."""
    import numpy as np
    x, y = np.asarray(x, float), np.asarray(y, float)
    h = .035 * np.sin(1.7 * x + .6) * np.cos(1.3 * y) + .02 * np.sin(5.1 * x + 2.0 * y)
    rng = np.random.default_rng(5)
    big = [(-.05, 1.10, .70, .62), (-.10, -1.15, .60, .16), (-2.9, 1.15, .52, .12), (-3.0, -1.15, .75, .66), (-1.35, .55, .40, .34), (-1.6, -.5, .42, .30), (1.2, 2.2, .5, .45), (-1.7, 2.5, .40, .26), (2.4, .9, .42, .30)]
    small = [(*rng.uniform((-5.5, -4.5), (4.5, 4.5)), r, r * .75) for r in rng.uniform(.08, .26, 90)]
    for a, b, r, up in big + small:
        t = np.full(np.shape(x), up)
        for k in range(8):
            w, lean, d = k * np.pi / 4 + rng.uniform(-.3, .3), rng.uniform(.75, 1.9), r * rng.uniform(.85, 1.2)
            q = (d - (x - a) * np.cos(w) - (y - b) * np.sin(w)) * lean
            t = -np.logaddexp(-t * 75 / up, -q * 75 / up) * up / 75     # (a rounded edge)
        w = rng.uniform(0, 6.28)
        t = np.minimum(t, up * .93 + .16 * ((x - a) * np.cos(w) + (y - b) * np.sin(w)))
        h = np.logaddexp(h * 60, np.clip(t, -2, 9) * 60) / 60
    return h + .012 * np.sin(13 * x + 4 * np.sin(6 * y)) * np.sin(11 * y + 3 * np.sin(7 * x))


def on_rocks(put):
    """The sheet's machine, standing on ``rocks`` with its legs as the app sets them (``machine_stand``)."""
    def placed(scene, sp, *a, **k):
        import bpy
        import numpy as np
        from mathutils import Matrix
        from fresing_render.core.vehicles import machine_stand as MS
        S = MS.stand(sp, rocks)
        print("legs", {k: round(v) for k, v in S.pose.items() if "lift" in k}, "leans", round(S.lean, 1), S.words)
        ob = put(scene, {**sp, **{k: v for k, v in S.pose.items() if k.startswith("to_")}}, *a, **k)
        ob.matrix_world = Matrix(S.matrix().tolist())
        q, n = np.arange(-7, 7.01, .025), len(np.arange(-7, 7.01, .025))
        X, Y = np.meshgrid(q, q, indexing="ij")
        i = np.arange((n - 1) * n).reshape(n - 1, n)[:, :-1].ravel()
        me = bpy.data.meshes.new("rocks")
        me.from_pydata(np.stack([X, Y, rocks(X, Y)], -1).reshape(-1, 3).tolist(), [], np.stack([i, i + n, i + n + 1, i + 1], 1).tolist())
        m = bpy.data.materials.new("rock")
        m.use_nodes = True
        nt = m.node_tree
        b = next(x for x in nt.nodes if x.bl_idname == "ShaderNodeBsdfPrincipled")
        noise, ramp, bump = (nt.nodes.new("ShaderNode" + w) for w in ("TexNoise", "ValToRGB", "Bump"))
        noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 3.0, 10.0
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (.045, .040, .032, 1), (.21, .19, .155, 1)
        bump.inputs["Distance"].default_value = .06
        nt.links.new(noise.outputs[0], ramp.inputs[0])
        nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
        nt.links.new(noise.outputs[0], bump.inputs["Height"])
        nt.links.new(bump.outputs[0], b.inputs["Normal"])
        b.inputs["Roughness"].default_value = .9
        co = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(co.outputs["Object"], noise.inputs["Vector"])
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.materials.append(m)
        scene.collection.objects.link(bpy.data.objects.new("rocks", me))
        for o in scene.objects:
            if o.name.startswith("floor"):
                o.location.z = -.12
        return ob
    return placed


if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--rocks" in argv:
        argv.remove("--rocks")
        E.put = on_rocks(E.put)
    sys.exit(E.main(argv if "--kind" in argv else ["--kind", "walker", *argv]))
