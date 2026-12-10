"""Task 0637: one hall round the test crane, as a user gets it – build time, triangles, memory, render time.

Runs with Blender 5.2.3 as a Python module (the web machine's venv: 4 cores, no graphics card, Cycles on the
processor). ``--repo`` picks the code: the working tree (default) or a worktree of ``main`` before the task, so
"before" and "after" are timed by the same script, from the same camera.

    ~/venv/bin/python tasks/0637/measure.py --kind WAREHOUSE --detail DETAILED --size 1280x720 --quality preview \
        --out /tmp/out/warehouse.png [--repo <worktree of main>] [--floor CLEAN] [--view front|feet|racks]

Prints one line ``RESULT {json}``.
"""

from __future__ import annotations

import argparse
import json
import os
import resource
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def _args(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=os.path.abspath(os.path.join(HERE, "..", "..")))
    ap.add_argument("--kind", default="FACTORY")
    ap.add_argument("--detail", default="DETAILED")
    ap.add_argument("--size", default="1280x720")
    ap.add_argument("--quality", default="preview")
    ap.add_argument("--samples", type=int, default=0)
    ap.add_argument("--view", default="front")
    ap.add_argument("--floor", default="", help="USED / CLEAN (only code that has the setting)")
    ap.add_argument("--light", default="", help="the hall light try: ON / OFF (only code that has it)")
    ap.add_argument("--out", default="")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--builds", type=int, default=1, help="build the hall this many times, report the fastest")
    return ap.parse_args(argv)


A = _args(sys.argv[1:])
sys.path.insert(0, A.repo)

import bpy  # noqa: E402
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402

DATA = os.path.join(A.repo, "fresing_render", "data")
# camera: direction from the machine towards the camera, lens, margin – "front" is study 0570's camera
VIEWS = {
    "front": ((1.0, -1.35, 0.55), 35.0, 2.1),
    "wide": ((1.0, -1.1, 0.45), 24.0, 2.6),
}


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    scene = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_crane_a.step"),
                                       quality="normal") == {"FINISHED"}
    bpy.context.view_layer.update()
    return scene


def model_points(scene):
    from fresing_render.blender import build
    mn, mx = build.world_bounds(list(build.iter_parts(scene)))
    return np.array([[x, y, z] for x in (mn[0], mx[0]) for y in (mn[1], mx[1]) for z in (mn[2], mx[2])])


def camera(scene, view: str):
    from fresing_render.blender import cameras
    pts = model_points(scene)
    if view in VIEWS:
        direction, lens, margin = VIEWS[view]
        ob = cameras.add_camera(scene, "ISO", lens, f"0637 {view}", points=pts, margin=margin)
        cameras.fit(ob, scene, Vector(direction).normalized(), margin=margin, points=pts)
        return ob
    ob = cameras.add_camera(scene, "ISO", 50.0, f"0637 {view}", points=pts, margin=1.5)
    mn, mx = pts.min(axis=0), pts.max(axis=0)
    if view == "feet":              # a close shot of the machine's feet: low, near, looking at the base's corner
        target = Vector((float(mx[0]) - 0.2, float(mn[1]) + 0.1, float(mn[2]) + 0.05))
        eye = target + Vector((1.9, -2.3, 0.85))
        ob.data.lens = 40.0
    elif view == "racks":           # a rack close up: from the aisle, a little along the row
        from fresing_render.blender import surroundings
        root = surroundings.root_object()
        # the first row's place, from the layout's own numbers (the same camera before and after)
        y = root.location.y + float(mx[1] - mn[1]) / 2 + max(2.0, 0.25 * float(max(mx[0] - mn[0], mx[1] - mn[1]))) \
            + 2.6 + 0.4 + 0.55
        target = Vector((root.location.x - 6.5, y, root.location.z + 2.6))
        eye = Vector((root.location.x - 1.0, y - 5.2, root.location.z + 1.7))
        ob.data.lens = 28.0
    elif view in ("top", "lane"):
        from fresing_render.blender import surroundings
        root = surroundings.root_object()
        if view == "top":           # the whole floor from above (the roof is see-through from outside)
            floor = next(o for o in scene.objects if o.get(surroundings.TAG) == "floor")
            target = Vector((root.location.x, root.location.y, root.location.z))
            eye = target + Vector((0.0, -0.01, 60.0))
            ob.data.type = "ORTHO"
            ob.data.ortho_scale = max(floor.dimensions.x, floor.dimensions.y * 16 / 9) + 1.0
        else:                       # along a lane, eye height: what a visitor sees
            target = Vector((root.location.x - 12.0, root.location.y - float(mx[1] - mn[1]) / 2 - 3.0, root.location.z))
            eye = Vector((root.location.x + 9.0, root.location.y - float(mx[1] - mn[1]) / 2 - 4.5, root.location.z + 1.6))
            ob.data.lens = 28.0
    else:
        raise SystemExit(f"unknown view {view}")
    ob.matrix_world = (eye - target).to_track_quat("Z", "Y").to_matrix().to_4x4()
    ob.matrix_world.translation = eye
    return ob


def tris(objs) -> tuple:
    """(triangles drawn, triangles stored: a mesh many objects share counts once)."""
    drawn, stored, seen = 0, 0, set()
    for ob in objs:
        if ob.type != "MESH":
            continue
        me = ob.data
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        drawn += n
        if me.name not in seen:
            seen.add(me.name)
            stored += n
    return drawn, stored


def try_light(scene, pitch: float, watts: float, shell: bool = True) -> int:
    """The hall light try (task 0637, Do 4), on the BUILT scene – nothing of the app is changed: the shell blocks
    light for every ray but the camera's (its panels stay see-through from behind for camera rays only, and the shell
    object is seen by diffuse rays and casts shadows), and a high-bay spot lamp hangs every ``pitch`` metres under
    each light line, ``watts`` each. ``world.py`` is not touched: the studio light simply no longer gets in."""
    import math
    from fresing_render.blender import surroundings as SB

    def output_camera_only(t, shader, one_sided=False, cutaway=True):
        if one_sided:
            geo = t.node("ShaderNodeNewGeometry")
            cam = t.node("ShaderNodeLightPath")
            both = t.node("ShaderNodeMath", _operation="MULTIPLY")
            t.link(geo.outputs["Backfacing"], both.inputs[0])
            t.link(cam.outputs["Is Camera Ray"], both.inputs[1])
            tr = t.node("ShaderNodeBsdfTransparent")
            mix = t.node("ShaderNodeMixShader")
            t.link(both.outputs[0], mix.inputs["Fac"])
            t.link(shader, mix.inputs[1])
            t.link(tr.outputs[0], mix.inputs[2])
            shader = mix.outputs[0]
            cutaway = False
        if cutaway:
            tr = t.node("ShaderNodeBsdfTransparent")
            mix = t.node("ShaderNodeMixShader", Fac=SB._cutaway(t))
            t.link(shader, mix.inputs[1])
            t.link(tr.outputs[0], mix.inputs[2])
            shader = mix.outputs[0]
        out = t.node("ShaderNodeOutputMaterial")
        t.link(shader, out.inputs["Surface"])

    env = [ob for ob in scene.objects if ob.get(SB.TAG)]
    if shell:
        old = SB._output
        SB._output = output_camera_only
        try:
            for key in SB.ONE_SIDED:
                mat = bpy.data.materials.get(SB.MAT_PREFIX + key)
                if mat is not None:
                    SB._make(key, mat)
        finally:
            SB._output = old
        for ob in env:
            if ob[SB.TAG] == "shell":
                ob.visible_diffuse = True
                ob.visible_shadow = True
    lines = []
    for ob in env:
        if ob[SB.TAG] != "lights" or ob.type != "MESH":
            continue
        me = ob.data
        mi = [i for i, m in enumerate(me.materials) if m is not None and m.name == SB.MAT_PREFIX + "light"]
        ys = {}
        for p in me.polygons:
            if p.material_index in mi:
                ys.setdefault(round(p.center.y, 1), []).append((p.center.x, p.center.z))
        for y, pts in ys.items():
            xs = [x for x, z in pts]
            if max(xs) - min(xs) > 1.0:
                lines.append((y, min(xs), max(xs), min(z for x, z in pts)))
    root = SB.root_object()
    col = SB._collection(scene)
    k = 0
    for y, x0, x1, z in lines:
        n = max(1, round((x1 - x0) / pitch))
        for i in range(n):
            d = bpy.data.lights.new(f"FR 0637 lamp {k}", "SPOT")
            d.spot_size = math.radians(120.0)
            d.spot_blend = 0.8
            d.shadow_soft_size = 0.35
            d.energy = watts
            d.color = (1.0, 0.95, 0.86)
            ob = bpy.data.objects.new(d.name, d)
            ob[SB.TAG] = "lights"
            col.objects.link(ob)
            ob.parent = root
            ob.location = (x0 + (i + 0.5) * (x1 - x0) / n, y, z - 0.05)
            k += 1
    return k


def main():
    a = A
    t0 = time.time()
    scene = setup()
    t_import = time.time() - t0
    s = scene.fresing
    s.use_gpu = False
    w, h = (int(v) for v in a.size.split("x"))
    s.out_format = "custom"
    s.out_custom_w, s.out_custom_h = w, h
    scene.render.resolution_x, scene.render.resolution_y = w, h
    from fresing_render.blender import surroundings
    if a.floor and hasattr(s, "env_floor"):
        s.env_floor = a.floor
    if a.light and hasattr(s, "env_hall_light"):
        s.env_hall_light = a.light == "ON"
    s.env_detail = a.detail
    times = []
    rss0 = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    for i in range(max(1, a.builds)):
        s.background = "COLOR"
        surroundings.ensure(scene, s)
        t1 = time.time()
        s.background = a.kind
        surroundings.ensure(scene, s)
        bpy.context.view_layer.update()
        times.append(time.time() - t1)
    rss1 = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    lamps = 0
    if a.light.startswith("TRY"):                     # --light TRY:<pitch m>:<watts>
        _, pitch, watts = a.light.split(":")
        lamps = try_light(scene, float(pitch), float(watts))
    if a.light.startswith("LAMPS"):                   # --light LAMPS:<pitch m>:<watts>:<world x>  (for the lead: what
        _, pitch, watts, world = a.light.split(":")   # a change in world.py would give – the shell stays open, the
        lamps = try_light(scene, float(pitch), float(watts), shell=False)      # studio light is dimmed)
        from fresing_render.blender import world as world_mod
        world_mod.apply(scene, s)
        for n in scene.world.node_tree.nodes:
            if n.type == "BACKGROUND":
                n.inputs["Strength"].default_value *= float(world)
    cam = camera(scene, a.view)
    scene.camera = cam
    env = [ob for ob in scene.objects if ob.get(surroundings.TAG)]
    drawn, stored = tris(env)
    info = {"kind": a.kind, "detail": a.detail, "view": a.view, "size": a.size, "floor": a.floor, "light": a.light,
            "repo": os.path.basename(a.repo), "import_s": round(t_import, 1), "build_s": round(min(times), 3),
            "build_first_s": round(times[0], 3), "env_objects": len(env), "env_meshes": len({o.data.name for o in env if o.type == "MESH"}),
            "tris_drawn": drawn, "tris_stored": stored, "build_mb": round((rss1 - rss0) / 1024, 1)}
    if not a.no_render:
        from fresing_render.blender import render
        if a.samples:
            orig = render.QUALITY[a.quality]
            render.QUALITY[a.quality] = (a.samples, orig[1], orig[2])
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        r = render.render_still(scene, s, a.quality, filepath=os.path.abspath(a.out))
        info["render_s"] = r["seconds"]
        info["samples"] = scene.cycles.samples
    info["peak_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    print("RESULT " + json.dumps(info), flush=True)


if __name__ == "__main__":
    main()
