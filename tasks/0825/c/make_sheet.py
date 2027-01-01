"""Task 0825c's pictures of one piece of gear at a time, from about 3 m and close by.

    ~/venv/bin/python tasks/0825/c/make_sheet.py <out dir> <item> … [--root <another checkout>] [--quick]

``--root``: the shapes of another checkout (how it was before). Items: ``ITEMS`` below."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = [a for a in sys.argv[1:]]
ROOT = os.path.abspath(ARGS[ARGS.index("--root") + 1] if "--root" in ARGS else os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import addon_utils  # noqa: E402
import fresing_render  # noqa: E402

from fresing_render.blender import gear_looks  # noqa: E402
from fresing_render.core import lifting_hoist as LH  # noqa: E402
from fresing_render.core import lifting_shapes as SH  # noqa: E402


def scene_new():
    if not hasattr(bpy.types.Scene, "fresing"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        addon_utils.enable("cycles", default_set=True)
        fresing_render.register()
    else:
        bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.device = (12 if "--quick" in sys.argv else 48), True, "CPU"
    sc.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.8, 0.88, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 3.2, 0.15
    sun.rotation_euler = (math.radians(48), math.radians(8), math.radians(35))
    sc.collection.objects.link(sun)
    me = bpy.data.meshes.new("floor")
    me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
    fl = bpy.data.objects.new("floor", me)
    mat = bpy.data.materials.new("floor")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1)
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.6
    me.materials.append(mat)
    sc.collection.objects.link(fl)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.clip_start, cam.data.clip_end = 0.005, 500
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc


def shoot(sc, eye, at, lens, path, size):
    sc.camera.matrix_world = Matrix.Translation(eye) @ (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    sc.camera.data.lens = lens
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = *size, 100
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def T(x=0.0, y=0.0, z=0.0):
    M = np.eye(4)
    M[:3, 3] = (x, y, z)
    return M


def hoist(cls):
    kind, wll, falls, head = LH.HOISTS[cls][:4]
    b = SH.hoist(head, wll, kind)
    o = b.points["out"]
    d = 0.0062 * (wll / falls) ** 0.44
    return SH.join(b, *[SH.chain_link(d).moved(M) for M in SH.chain_along(o, np.asarray(o) + [0, 0, -0.25], d)])


def hung():
    """A chain hoist in a beam clamp under a steel beam (now only: [(shape, material kind or colour)])."""
    from fresing_render.core import gear_beams as GB
    from fresing_render.core import gear_hardware as HW
    s = GB.heb(200)
    clamp = SH.beam_clamp(s.b, s.tf, 1.0)
    turn = T(*clamp.points["eye"]) @ SH.rot((0, 0, 1), math.pi / 2)
    h = SH.hoist(0.32, 1.0)
    o, g = h.points["out"], h.points["grip"]
    chain = [SH.chain_link(0.0062).moved(M) for M in SH.chain_along(o, o + [0, 0, -0.22], 0.0062)]
    hook = HW.hook(GB.hook_size(1.0), True, "eye_latch").moved(T(0, 0, o[2] - 0.22 - 3.5 * GB.hook_size(1.0)))
    hand = [SH.chain_link(0.005).moved(M) for x in (-1, 1) for M in SH.chain_along((x * g[0], g[1], g[2] - 0.02), (x * g[0], g[1], g[2] - 0.42), 0.005)]
    return [(GB.h_beam(s, 0.7).moved(T(0, 0, s.h / 2)), "steel"), (clamp, "spreader"), (SH.join(h, hook).moved(turn), "spreader"),
            (SH.join(*chain, *hand).moved(turn), "chain")]


ITEMS = {"hung": hung,
    "CH-1": lambda: hoist("CH-1"), "CH-3": lambda: hoist("CH-3"), "CH-20": lambda: hoist("CH-20"), "CH-0.5": lambda: hoist("CH-0.5"),
    "LH-0.75": lambda: hoist("LH-0.75"), "LH-3": lambda: hoist("LH-3"), "LH-6": lambda: hoist("LH-6"),
    "clamp-1": lambda: SH.beam_clamp(0.10, 0.010), "clamp-10": lambda: SH.beam_clamp(0.30, 0.019),
    "block-20": lambda: SH.crane_hook_block(20.0), "block-1": lambda: SH.crane_hook_block(1.0, 1), "block-200": lambda: SH.crane_hook_block(200.0, 4),
    "beam-10": lambda: SH.spreader([[-2, 0], [2, 0]], 10.0, [[0, 0, 0.35]]),
    "beam-50": lambda: SH.spreader([[-4, 0], [4, 0]], 50.0, [[-1, 0, 0.6], [1, 0, 0.6]]),
    "beam-1": lambda: SH.spreader([[-0.4, 0], [0.4, 0]], 1.0),
    "frame-20": lambda: SH.spreader([[-3, -1.2], [3, -1.2], [3, 1.2], [-3, 1.2]], 20.0),
}
# item: [(which part is looked at, from which side), …] – "all" whole, "end" its +x end close by, "mid" its middle close by


def main():
    out = os.path.abspath(ARGS[0])
    os.makedirs(out, exist_ok=True)
    skip = {ARGS.index("--root") + 1} if "--root" in ARGS else set()
    names = [a for i, a in enumerate(ARGS[1:], 1) if not a.startswith("--") and i not in skip]
    size = (480, 360) if "--quick" in ARGS else (800, 600)
    for item in names or ITEMS:
        sc = scene_new()
        m = ITEMS[item]()
        rows = m if isinstance(m, list) else [(m, "spreader")]
        lo, hi = np.min([q.verts.min(0) for q, _k in rows], 0), np.max([q.verts.max(0) for q, _k in rows], 0)
        z = 0.6 - lo[2]
        for q, kind in rows:
            if getattr(q, "far", None) is not None:                  # (this sheet shows the near form only)
                q.far = None
            if kind == "steel":
                kind = bpy.data.materials.new("beam")
                kind.use_nodes = True
                kind.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.16, 0.20, 0.25, 1)
            sc.collection.objects.link(bpy.data.objects.new(item, gear_looks.mesh(item, q, T(0, 0, z), kind)))
        c = Vector(((lo + hi) / 2).tolist()) + Vector((0, 0, z))
        r = float(np.linalg.norm(hi - lo)) / 2
        long = item.startswith(("beam", "frame"))
        d = Vector((0.55, -0.80, 0.30)).normalized()
        shoot(sc, c + d * r * (3.0 if long else 3.6), c, 50, f"{out}/{item}_all.png", size)
        if long:
            e = Vector((float(hi[0]), float(lo[1]) + 0.1, float(c.z)))
            shoot(sc, e + Vector((0.75, -1.05, 0.55)), e + Vector((-0.12, 0, 0)), 35, f"{out}/{item}_end.png", size)
            e = Vector((0, float(lo[1]), float(c.z)))
            shoot(sc, e + Vector((0.35, -1.5, 0.45)), e, 35, f"{out}/{item}_mid.png", size)
        else:
            d = Vector((-0.75, 0.65, 0.25)).normalized()
            shoot(sc, c + d * r * 3.6, c, 50, f"{out}/{item}_back.png", size)
        print(item, "triangles", sum(q.triangles for q, _k in rows), flush=True)


main()
