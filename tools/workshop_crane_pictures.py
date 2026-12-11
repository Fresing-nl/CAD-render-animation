"""Task 0617: the pictures of the overhead crane for the owner's OK – the whole crane in a plain hall shell, the
trolley, the hook block, an end carriage on its rail, single against double girder, 5 t against 32 t – and a short
clip of the lead motion "Lift and move". Rendered with the app's own render (Cycles, the quality asked for).

    ~/venv/bin/python tools/workshop_crane_pictures.py <out folder> [--px 2560] [--quality final]
        [--only whole,trolley,hook,carriage,girders,capacity,colours] [--clip] [--samples N]

The hall shell (floor, two walls, plain columns with a corbel under each runway beam) is only this script's: the
halls are task 0618's. Blender as a Python module (the venv's ``bpy``); no graphics card needed.
"""

from __future__ import annotations

import argparse
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def start():
    import addon_utils
    import bpy

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    try:
        fresing_render.register()
    except Exception:                                            # (registered by an earlier scene of this run)
        pass
    sc = bpy.context.scene
    s = sc.fresing
    bpy.ops.fresing.light_look(look="PRODUCT")
    s.background = "COLOR"
    s.background_color = (0.86, 0.88, 0.9)
    s.floor = "NONE"
    s.use_gpu = False
    return sc


def plain(name, rgb, rough):
    import bpy
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    return m


def slab(sc, name, lo, hi, mat):
    """A plain box of the shell, by its corners."""
    import bpy
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    return ob


def shell(sc, roots, corbels=True):
    """Floor, a back wall and an end wall round the cranes; for a crane carried by the hall, a column with a corbel
    under its runway beams at every bay."""
    import numpy as np

    from fresing_render.blender import workshop_crane as wc
    from fresing_render.core import workshop_crane as core
    floor, wall, col = plain("Shell floor", (0.36, 0.36, 0.35), 0.55), plain("Shell wall", (0.78, 0.79, 0.8), 0.8), \
        plain("Shell column", (0.62, 0.63, 0.64), 0.7)
    lo, hi = np.array((1e9, 1e9)), np.array((-1e9, -1e9))
    top = 0.0
    for root in roots:
        c = wc.crane_of(root)
        o = np.array(root.matrix_world.translation)
        half = c.span / 2.0
        lo = np.minimum(lo, (o[0], o[1] - half))
        hi = np.maximum(hi, (o[0] + c.length, o[1] + half))
        top = max(top, c.rail_z + 6.0)
        if corbels and c.supports == "HALL":
            beams = wc.objects(root)["runway/Runway beams"]
            zb = min((beams.matrix_world @ v.co).z for v in beams.data.vertices)
            s = core.sizes(c)
            n = max(1, round(c.length / c.bay))
            for i in range(n + 1):
                x = o[0] + c.length * i / n
                for sy in (-1.0, 1.0):
                    y = o[1] + sy * (half + s.beam[1] / 2.0 + 0.2)
                    slab(sc, "Column", (x - 0.2, y - 0.2, 0.0), (x + 0.2, y + 0.2, top), col)
                    yb = o[1] + sy * half
                    slab(sc, "Corbel", (x - 0.16, min(y, yb - sy * 0.25), zb - 0.35), (x + 0.16, max(y, yb - sy * 0.25), zb),
                         col)
    slab(sc, "Floor", (lo[0] - 32.0, lo[1] - 22.0, -0.2), (hi[0] + 6.0, hi[1] + 2.0, 0.0), floor)
    slab(sc, "Back wall", (lo[0] - 32.0, hi[1] + 1.0, 0.0), (hi[0] + 6.0, hi[1] + 1.3, top), wall)
    slab(sc, "End wall", (hi[0] + 2.0, lo[1] - 22.0, 0.0), (hi[0] + 2.3, hi[1] + 1.3, top), wall)


def camera(sc, pos, target, lens):
    import bpy
    from mathutils import Matrix, Vector
    cam = bpy.data.cameras.new("Picture")
    cam.lens = lens
    cam.clip_end = 500.0
    ob = bpy.data.objects.new("Picture", cam)
    sc.collection.objects.link(ob)
    p, t = Vector(pos), Vector(target)
    ob.matrix_world = Matrix.Translation(p) @ (t - p).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    sc.camera = ob
    return ob


def set_values(sc, root, bridge, trolley, hoist):
    import bpy

    from fresing_render.blender import joints
    from fresing_render.blender import workshop_crane as wc
    for key, v in (("bridge", bridge), ("trolley", trolley), ("hoist", hoist)):
        joints.set_value(wc.joint(sc, root, key), v)
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def still(sc, path, px, quality, samples):
    import bpy

    from fresing_render.blender import render
    s = sc.fresing
    s.out_format = "custom"
    s.out_custom_w, s.out_custom_h = px, round(px * 9 / 16)
    t0 = time.time()
    if samples:                                                  # a quicker look: the quality's set-up, fewer samples
        render.prepare_still(sc, s, quality)
        sc.cycles.samples = samples
        sc.render.resolution_percentage = 100
        target = path + ".tmp.png" if render.needs_composite(s) else path
        sc.render.filepath = target
        bpy.ops.render.render(write_still=True, scene=sc.name)
        render.finish_still(sc, s, target, path, False)
    else:
        render.render_still(sc, s, quality, filepath=path, watermark=False)
    print(f"[pictures] {os.path.basename(path)}: {time.time() - t0:.0f} s", flush=True)


def WHOLE(c):
    """The whole crane as someone standing in the hall sees it: (camera, target, lens)."""
    return (-6.0, -(c.span / 2.0 - 2.2), 2.4), (c.length * 0.44, 0.6, c.rail_z - 0.9), 21.0


def scene_one(sc):
    """The crane of pictures 1–4 and the clip: 15 m span, 10 t, double girder, carried by the hall."""
    from fresing_render.blender import workshop_crane as wc
    from fresing_render.core import workshop_crane as core
    root = wc.make(sc, core.Crane(span=15.0, length=24.0, rail_z=6.5, capacity_t=10.0, girders=2))
    shell(sc, [root])
    return root


def pictures(out, px, quality, only, samples):
    from fresing_render.blender import workshop_crane as wc
    from fresing_render.core import workshop_crane as core

    def want(name):
        return not only or name in only

    if any(want(n) for n in ("whole", "trolley", "hook", "carriage")):
        sc = start()
        root = scene_one(sc)
        c = wc.crane_of(root)
        s = core.sizes(c)
        half, L = c.span / 2.0, c.length
        b, t, h = 9.0 - s.park, 2.5, 2.4                         # the bridge half way between two columns
        set_values(sc, root, b, t, h)
        X, hk = s.park + b, s.hook_high - h
        views = {
            "whole": WHOLE(c),
            "trolley": ((X + 3.0, t - 3.6, s.z_gt + 2.3), (X, t, s.z_gt + 0.3), 35.0),
            "hook": ((X + 1.9, t - 2.3, hk + 0.6), (X, t, hk + 0.33), 45.0),
            "carriage": ((X - 3.0, -(half + 2.7), c.rail_z + 1.35), (X - 0.2, -half, c.rail_z + 0.22), 40.0),
        }
        for n, name in enumerate(("whole", "trolley", "hook", "carriage"), 1):
            if want(name):
                camera(sc, *views[name])
                still(sc, os.path.join(out, f"{n}_{name}.png"), px, quality, samples)
    for n, name, cranes, gap in ((5, "girders", (dict(span=10.0, length=14.0, rail_z=5.0, capacity_t=5.0, girders=1),
                                                 dict(span=10.0, length=14.0, rail_z=5.0, capacity_t=5.0, girders=2)),
                                  12.5),
                                 (6, "capacity", (dict(span=16.0, length=16.0, rail_z=7.0, capacity_t=5.0, girders=2),
                                                  dict(span=16.0, length=16.0, rail_z=7.0, capacity_t=32.0, girders=2)),
                                  18.5)):
        if not want(name):
            continue
        sc = start()
        roots = []
        for i, kw in enumerate(cranes):
            root = wc.make(sc, core.Crane(supports="COLUMNS", bay=kw["length"] / 2.0, **kw), at=(0.0, (i - 0.5) * gap, 0.0))
            lim = core.sizes(wc.crane_of(root)).limits
            set_values(sc, root, 0.42 * lim["bridge"][1], 0.3 * lim["trolley"][1], 1.6)
            roots.append(root)
        shell(sc, roots, corbels=False)
        kw = cranes[0]
        L, z = kw["length"], kw["rail_z"]
        sp = kw["span"]
        camera(sc, (-0.55 * (gap + sp), 0.0, z + 1.8), (0.4 * L, 0.0, z - 0.3), 24.0)       # both bridges broadside
        still(sc, os.path.join(out, f"{n}_{name}.png"), px, quality, samples)
    if want("colours"):                                          # picture 8: colours by section, the radio remote
        sc = start()
        root = wc.make(sc, core.Crane(span=15.0, length=24.0, rail_z=6.5, capacity_t=10.0, girders=2,
                                      control="RADIO", colour="RAL 5010", colour_trolley="RAL 2004",
                                      colour_hook="RAL 1003", colour_runway="RAL 7016"))
        shell(sc, [root])
        c = wc.crane_of(root)
        s = core.sizes(c)
        set_values(sc, root, 10.0 - s.park, -1.5, 2.6)
        x, y, zs = core.remote_place(c)
        camera(sc, (x - 2.4, y - 0.5, zs + 0.6), (x + 7.5, y + 5.6, zs + 1.85), 22.0)  # over the remote's stand
        still(sc, os.path.join(out, "8_colours_remote.png"), px, quality, samples)


def clip(out, px=960, samples=24, seconds=8.0, fps=12):
    """The lead motion "Lift and move" as a short video (every second frame of 25 a second, played at 12)."""
    import bpy

    from fresing_render.blender import animation, lead_motions, render
    from fresing_render.blender import workshop_crane as wc
    from mathutils import Vector
    sc = start()
    root = scene_one(sc)
    c = wc.crane_of(root)
    lm = wc.lift_and_move(sc, root, Vector((5.0, -4.5, 1.2)), Vector((18.0, 4.0, 1.6)))
    lm.position = 0.0
    bpy.context.view_layer.update()
    camera(sc, *WHOLE(c))
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "Lift and move", "25", 0.0
    lead_motions.add_step(sc, a, lm, 0.0, 100.0, start=0.0, seconds=seconds)
    animation.bake(sc, a)
    s = sc.fresing
    s.out_format = "custom"
    s.out_custom_w, s.out_custom_h = px, round(px * 9 / 16)
    render.prepare_still(sc, s, "preview")
    sc.cycles.samples = samples
    r = sc.render
    r.resolution_percentage = 100
    r.film_transparent = False
    r.frame_map_old, r.frame_map_new = 100, 100
    sc.frame_step = 2
    r.fps = fps
    try:
        r.image_settings.media_type = "VIDEO"
    except (AttributeError, TypeError):
        pass
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format = "MPEG4"
    r.ffmpeg.codec = "H264"
    r.ffmpeg.constant_rate_factor = "MEDIUM"
    r.filepath = os.path.join(out, "7_lift_and_move.mp4")
    t0 = time.time()
    bpy.ops.render.render(animation=True, scene=sc.name)
    print(f"[pictures] clip: {time.time() - t0:.0f} s, frames {sc.frame_start}–{sc.frame_end} step 2", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out")
    ap.add_argument("--px", type=int, default=2560)
    ap.add_argument("--quality", default="final")
    ap.add_argument("--only", default="")
    ap.add_argument("--samples", type=int, default=0)
    ap.add_argument("--clip", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    only = [x for x in a.only.split(",") if x]
    if not a.clip or only:
        pictures(a.out, a.px, a.quality, only, a.samples)
    if a.clip:
        clip(a.out)


if __name__ == "__main__":
    main()
