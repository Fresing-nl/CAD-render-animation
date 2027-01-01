"""The short clip of the straddling machines (task 0889e): a boat lifted out of the water and driven off; a container picked and stacked, by a straddle
carrier and by a gantry. The moves are the app's own (``blender/straddle_moves.py``), as ordinary animation steps.

    ~/venv/bin/python tools/straddle_clip.py --film boat --out /tmp/clip --frames 1:20          # a part of the frames: several can run side by side
"""
from __future__ import annotations

import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spmt_sheet as S                                                                         # noqa: E402


def box(scene, at, ft=40, mat="red_hose", high=2.591, turned=False, name="Container"):
    """A container standing with its middle on ``at``."""
    import bpy
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import bake, modular
    from fresing_render.core.vehicles.heavy_kinds import _straddle as K
    m = K.SHELF.get("shape", "box")
    d = tuple(sorted(dict(ft=ft, high=high, mat=mat).items()))
    p = modular.Turned(m, modular.values(m, {}, {"d": d}), (0, 0, 0), (1, 1), "body", "load")
    key = f"clip {p.key}"
    me = bpy.data.meshes.get(key)
    if me is None:
        a, names = bake._arrays(modular.model_of(p, "near", False, K.BUDGET).parts, modular.model_of(p, "near", False, K.BUDGET), {})
        me = B._mesh(key, a, names, [])
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    ob.location, ob.rotation_euler = at, (0, 0, math.pi if turned else 0)
    for k, v in B.numbers({**V.new("boat_lift"), "dirt": .25}).items():
        ob[k] = v
    ob["fr_v_at"], ob["fr_v_sg"] = (0, 0, 0), (0, 0, 0)
    return ob


def slab(name, x0, x1, y0, y1, z0, z1, mat):
    import bpy
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def water(z, frames):
    import bpy
    me = bpy.data.meshes.new("water")
    me.from_pydata([(-300, -300, z), (300, -300, z), (300, 300, z), (-300, 300, z)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new("water")
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(q for q in N if q.bl_idname == "ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["IOR"].default_value = (.012, .040, .045, 1), .06, 1.33
    no, bp, co = N.new("ShaderNodeTexNoise"), N.new("ShaderNodeBump"), N.new("ShaderNodeTexCoord")
    no.noise_dimensions = "4D"
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 1.3, 3.0
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .55, .06
    L.new(co.outputs["Object"], no.inputs["Vector"]), L.new(no.outputs[0], bp.inputs["Height"]), L.new(bp.outputs[0], b.inputs["Normal"])
    for f, w in ((1, 0.0), (frames, frames / 45)):
        no.inputs["W"].default_value = w
        no.inputs["W"].keyframe_insert("default_value", frame=f)
    me.materials.append(m)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("water", me))


def machine(scene, kind, **kw):
    from fresing_render.blender import straddle_moves as M, vehicles as B
    from fresing_render.core import vehicles as V
    root = B.add(scene, V.new(kind, dirt=.12, **kw), parts=True)
    M.set_up(scene, root)
    B.set_level(root, "NEAR")
    return root


def film(scene, which):
    """The scene and its animation -> (animation, [(share of the film, camera, target, lens)]: the camera glides between them)."""
    import bpy
    from fresing_render.blender import straddle_moves as M
    if which == "boat":
        yard = bpy.data.objects["yard"]
        mat = yard.data.materials[0]
        bpy.data.objects.remove(yard)
        root = machine(scene, "boat_lift", tonnes=35, load="motor")
        slab("land", 4.6, 300, -300, 300, -4, 0, mat)
        for s in (1, -1):
            slab("pier", -17, 4.6, *sorted((s * 2.62, s * 4.5)), -4, 0, mat)
        water(-1.05, 420)
        a = M.boat_out(scene, root, up=.35, ahead=21.0, pace=3.4)
        return a, [(0, (12.5, -12.5, 3.2), (-1.8, 0, 1.7), 34), (.42, (15.5, -14.5, 3.0), (0.5, 0, 2.2), 34), (1, (34.5, -17.0, 2.6), (17.5, 0, 2.9), 34)]
    colours = ["red_hose", "mark_green", "panel_grey", "panel_grey", "red_hose"]
    if which == "carrier":
        root = machine(scene, "straddle_container", load="none", lift=4.2)
        top = 2.591
        pick = box(scene, (8.5, 0, 0), mat="red_hose")
        box(scene, (31.0, 0, 0), mat="mark_green")
        for r, y in enumerate((5.4, -5.4)):
            for i, x in enumerate((8.5, 31.0, 44.0) if y > 0 else ()):
                for k in range(1 + (i + r) % 2):
                    box(scene, (x, y, k * top), mat=colours[(i * 2 + r + k) % 5], turned=bool((i + k) % 2))
        load = M.loose(scene, [pick], "Red container")
        a = M.stack(scene, root, load, (8.5, 0, top), 22.5, top, pace=5.0)
        return a, [(0, (19, -15.5, 3.4), (3.0, 0, 5.2), 30), (.50, (24, -16.5, 3.6), (7.0, 0, 5.4), 30), (.78, (46, -17.0, 4.2), (27.0, 0, 5.8), 30)]
    root = machine(scene, "yard_gantry", rows=6, load="none", lift=9.0, trolley=0.0)
    top, x = 2.591, -3.6
    lane = -9.1 + .7
    pick = box(scene, (x, lane, 1.25), mat="red_hose")
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    try:
        B.add(scene, V.new("semi_container", dirt=.3, load="none"), (x + 5.0, lane, 0))
    except Exception as e:                                                                     # noqa: BLE001 – the clip goes without it
        print("no trailer:", e)
    rows = [lane + 4.2 + 2.85 * i for i in range(5)]
    for i, y in enumerate(rows):
        for k in range((2, 3, 1, 3, 2)[i]):
            box(scene, (x, y, k * top), mat=colours[(i + 2 * k + 1) % 5], turned=bool((i + k) % 2))
    load = M.loose(scene, [pick], "Red container")
    a = M.stack(scene, root, load, (x, lane, 1.25 + top), 0.0, top - 1.25, across=rows[2] - lane, over=3 * top - 1.25, pace=4.5)
    return a, [(0, (23, -18, 7.5), (-3, -1.5, 8.8), 25), (1, (24, -13, 8.5), (-3, 0, 8.6), 25)]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--film", default="boat", choices=("boat", "carrier", "gantry"))
    p.add_argument("--out", required=True)
    p.add_argument("--frames", default="")
    p.add_argument("--step", type=int, default=1)
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=10)
    q = p.parse_args(argv)
    scene, cam, sun = S.ready(q.samples)
    import bpy
    from mathutils import Matrix, Vector
    from fresing_render.blender import animation
    a, views = film(scene, q.film)
    got = animation.bake(scene, a)
    print(q.film, got, flush=True)
    os.makedirs(q.out, exist_ok=True)
    last = scene.frame_end
    lo, _, hi = (q.frames or f"1:{last}").partition(":")
    scene.camera = cam
    r = scene.render
    r.resolution_x, r.resolution_y = q.width, round(q.width * 9 / 32) * 2
    r.use_persistent_data = True
    scene.cycles.max_bounces = 5
    sun.matrix_world = Matrix.Rotation(math.radians(-62), 4, "Z") @ Matrix.Rotation(math.radians(48), 4, "Y")
    for f in range(int(lo), min(int(hi or lo), last) + 1, q.step):
        path = os.path.join(q.out, f"{q.film}_{f:04d}.jpg")
        if os.path.exists(path):
            continue
        scene.frame_set(f)
        t = (f - 1) / (last - 1)
        i = max([k for k, v in enumerate(views) if v[0] <= t] or [0])
        u, w = views[i], views[min(i + 1, len(views) - 1)]
        s = 0.0 if w[0] <= u[0] else (t - u[0]) / (w[0] - u[0])
        s = s * s * (3 - 2 * s)
        at, to = Vector(u[1]).lerp(Vector(w[1]), s), Vector(u[2]).lerp(Vector(w[2]), s)
        cam.data.lens = u[3] + (w[3] - u[3]) * s
        cam.matrix_world = Matrix.Translation(at) @ (to - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        r.filepath = path
        bpy.ops.render.render(write_still=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
