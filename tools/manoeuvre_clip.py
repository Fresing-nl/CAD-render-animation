"""The clip for the owner's OK (task 0843c): the five ready manoeuvres, made with the app's own functions and Built, each a shot.

    ~/venv/bin/python tools/manoeuvre_clip.py --models /tmp/clip                     # once: the quay and a turbine as STEP files
    ~/venv/bin/python tools/manoeuvre_clip.py --out /tmp/clip --shot side --only 3   # three pictures of a shot, to look at
    ~/venv/bin/python tools/manoeuvre_clip.py --out /tmp/clip --shot side            # its frames
    ~/venv/bin/python tools/manoeuvre_clip.py --out /tmp/clip --join                 # all of them -> clip.mp4

The boats are the app's own invented ones (``core/boats``), made into models a vessel can be; quay and turbine are the public demo's.
"""
from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), "tests")]

FPS = 16
SHOTS = {"side": "Come alongside", "bow": "Push on", "spin": "Turn on the spot", "tow": "Tow", "hold": "Hold place in 1 m/s of current"}


def models(out: str) -> None:
    from fresing_render.demo_model import deck, geom as g, turbine as tb
    from fresing_render.lifting_model.common import write_step
    for name, node in (("quay", deck.quay(-70000.0, 90000.0, 0.0, 30000.0, 3200.0)), ("turbine", tb.turbine(tb.Kit(), "T1", 0.0, 20.0, 200.0))):
        root = g.Asm(name.upper())
        root.add(node, instance=name.upper())
        write_step(root, os.path.join(out, name + ".step"))
        print(name, flush=True)


def boat(sc, design: str, x: float, y: float, deg: float, name: str):
    """One of the app's boats as a model that can be a vessel."""
    from fresing_render.blender import boats, build
    from fresing_render.core import boats as core
    import bpy
    root = boats.add(sc, core.new(core.design(design).kind, design=design), (0.0, 0.0, 0.0), 0.0, lights=False)
    root.name = name
    adopt(root, build)
    from mathutils import Matrix
    root.matrix_basis = Matrix.Translation((x, y, 0.0)) @ Matrix.Rotation(math.radians(deg), 4, "Z")
    bpy.context.view_layer.update()
    return root


def afloat(sc, ship, deg: float, ocean: str) -> None:
    """The sea at height 0 (the app counts its level from the lowest part of what stands there), ``ship`` a vessel with her bow at ``deg``."""
    import sail_scenes as S
    from mathutils import Vector
    from fresing_render.blender import build, drive_sea, vessel_sail
    low = min((o.matrix_world @ Vector(c)).z for o in build.iter_parts(sc) for c in o.bound_box)
    S.sea(sc, level=-low, ocean=ocean)
    drive_sea.make(sc, ship)
    sh = drive_sea.vessel_of(sc, ship)
    h = vessel_sail.hull(sc, sh)
    if math.cos(h.psi - math.radians(deg)) < 0.0:                 # her wider end is her bow (a catamaran's): said by hand, as a user would
        sh.bow_turn = math.pi
    print("water at", round(h.mid.z, 3), "length", round(h.length, 1), "beam", round(h.beam, 1), flush=True)


def adopt(root, build) -> None:
    root[build.PROP_KIND], root[build.PROP_ROOT], root[build.PROP_UID], root[build.PROP_NAME], root[build.PROP_INSTANCE] = "assembly", True, root.name, root.name, ""
    root[build.PROP_UID_SCOPE] = root.name
    for i, o in enumerate(root.children_recursive):
        if o.type == "MESH":
            o[build.PROP_KIND], o[build.PROP_UID], o[build.PROP_NAME], o[build.PROP_INSTANCE] = "part", f"{root.name}/{i}", o.name, ""


def barge(sc, x: float, y: float, deg: float):
    """An invented flat barge, 46 x 13 m, with a few loads on her deck."""
    import bmesh
    import bpy
    from mathutils import Matrix
    from fresing_render.blender import build
    root = bpy.data.objects.new("Barge", None)
    sc.collection.objects.link(root)

    def mat(name, c, rough=.55):
        m = bpy.data.materials.new(name)
        b = next(q for q in m.node_tree.nodes if q.bl_idname == "ShaderNodeBsdfPrincipled")
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*c, 1.0), rough
        return m

    def solid(name, outline, half, m, at=(0, 0, 0)):                      # outline (x, z) drawn across her beam
        me, bm = bpy.data.meshes.new(name), bmesh.new()
        a, b = ([bm.verts.new((px, s * half, pz)) for px, pz in outline] for s in (-1, 1))
        bm.faces.new(a), bm.faces.new(b[::-1])
        for i in range(len(outline)):
            j = (i + 1) % len(outline)
            bm.faces.new((a[i], b[i], b[j], a[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        me.materials.append(m)
        o = bpy.data.objects.new(name, me)
        sc.collection.objects.link(o)
        o.parent, o.location = root, at
    box = lambda l, h: [(-l / 2, 0), (l / 2, 0), (l / 2, h), (-l / 2, h)]    # noqa: E731
    red, deck, grey, wood, blue = mat("hull", (.16, .03, .02)), mat("deck", (.10, .11, .11), .8), mat("steel", (.42, .44, .45), .4), mat("wood", (.35, .22, .11), .8), mat("blue", (.03, .10, .26))
    solid("Hull", [(-23, 1.7), (-23, .4), (-18, -1.4), (18, -1.4), (23, .4), (23, 1.7)], 6.5, red)
    solid("Deck", box(45.6, .06), 6.3, deck, (0, 0, 1.7))
    for s in (-1, 1):
        solid("Coaming", box(44.0, .35), .08, grey, (0, 6.2 * s, 1.76))
        for x_ in (-21, -12, 12, 21):
            solid("Bollard", box(.35, .7), .18, grey, (x_, 5.4 * s, 1.76))
    for k, x_ in enumerate((-12.0, -5.0, 2.0)):
        solid("Bearer", box(.4, .4), 4.6, wood, (x_, 0, 1.76))
        solid("Box", box(6.05, 2.6), 1.2, (blue, grey, blue)[k], (x_, -2.2, 2.16))
        solid("Box", box(6.05, 2.6), 1.2, (grey, red, grey)[k], (x_, 2.2, 2.16))
    solid("Winch house", box(3.0, 2.4), 1.5, grey, (13.0, 0, 1.76))
    adopt(root, build)
    root.matrix_basis = Matrix.Translation((x, y, 0.0)) @ Matrix.Rotation(math.radians(deg), 4, "Z")
    bpy.context.view_layer.update()
    return root


def floats(sc) -> None:
    """A few orange floats that the current carries past, so it can be seen."""
    import bpy
    from fresing_render.blender import vessel_sail as VS
    cx, cy = VS.current(sc)
    m = bpy.data.materials.new("float")
    b = next(q for q in m.node_tree.nodes if q.bl_idname == "ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (.9, .16, .01, 1.0)
    for k in range(9):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.8)
        o = bpy.context.object
        o.data.materials.append(m)
        x, y = -52.0 + 14.0 * (k % 5 - 2) - 25 * cx - cy * 8, -52.0 + 9.0 * (k * 7 % 4) - 25 * cy
        for f in (1, 2001):
            o.location = (x + cx * f / 25.0, y + cy * f / 25.0, .1)
            o.keyframe_insert("location", frame=f)
        for fc in o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
            for q in fc.keyframe_points:
                q.interpolation = "LINEAR"


def stage(shot: str, out: str) -> dict:
    """The scene of a shot, its manoeuvre made and Built -> what the camera needs."""
    import numpy as np
    import sail_scenes as S
    import fresing_render
    from fresing_render.blender import animation, drive as DR, manoeuvres as MV, ops_import
    from fresing_render.core import manoeuvres as M
    fresing_render.register()
    ops_import._ROOT_OVERRIDE[:] = [os.path.join(out, "cache")]
    sc = S.empty()
    s = sc.fresing
    if shot in ("side", "spin"):
        S.model(os.path.join(out, "quay.step"))
    if shot in ("bow", "hold"):
        S.model(os.path.join(out, "turbine.step"))
    ocean = {"side": "HARBOUR", "spin": "HARBOUR"}.get(shot, "BALTIC")
    if shot == "side":
        a = boat(sc, "work_boat", -85.0, 42.0, -8.0, "Workboat")
        afloat(sc, a, -8.0, ocean)
        it = MV.alongside(sc, a, np.array((6.0, 0.0, 2.0)), np.array((0.0, 1.0, 0.0)), 15.0)
    elif shot == "spin":
        a = boat(sc, "ctv_large", 5.0, 32.0, 0.0, "Crew boat")
        afloat(sc, a, 0.0, ocean)
        it = MV.turn(sc, a, math.radians(180.0))
    elif shot == "bow":
        a = boat(sc, "ctv_long_foredeck", -95.0, -22.0, 10.0, "Crew boat")
        afloat(sc, a, 10.0, ocean)
        it = MV.push_on(sc, a, np.array((-4.0, 0.0, 3.0)), np.array((-1.0, 0.0, 0.0)), 40.0)
    elif shot == "tow":
        a = boat(sc, "work_boat", 45.0, 0.0, 0.0, "Tug")
        b = barge(sc, -25.0, -14.0, 18.0)
        afloat(sc, a, 0.0, ocean)
        it = MV.tow(sc, a, b, 45.0)
        d = DR.read(it)
        x0, y0 = d.pieces[0].points[0]
        d.pieces[0].points = [[x0, y0], [x0 + 90.0, y0], [x0 + 190.0, y0 + 60.0], [x0 + 230.0, y0 + 150.0]]
        DR.write(sc, it, d)
    else:
        a = boat(sc, "service_ship", -52.0, -30.0, 12.0, "Service ship")
        afloat(sc, a, 12.0, ocean)
        s.sea.current, s.sea.current_from = 1.0, 70.0
        it = MV.hold(sc, a, 40.0)
        floats(sc)
    print(shot, DR.summary(sc, it), "| in the way:", MV.in_the_way(sc, it), "|", [p.kind for p in DR.read(it).pieces], flush=True)
    an, st = DR.add_step(sc, it)
    an.fps, an.tail = "25", 1.0
    DR.changed(sc, it)
    info = animation.bake(sc, an)
    S.update()
    f0 = animation.frame_of(an, st.start)
    tr = DR.track_of(sc, it, 25.0)
    push = M.pushing(DR.read(it), tr)
    first = int(np.argmax(push > 0)) if push.any() else len(tr)
    print("built", info["frames"], info["warnings"], "touches from", first, "of", len(tr), "speeds", float(np.hypot(tr.u, tr.v).max()), flush=True)
    return {"sc": sc, "ship": a, "f0": f0, "n": len(tr), "touch": first, "track": tr, "item": it}


def plan(shot: str, G: dict) -> tuple:
    """-> [(first frame, last frame, seconds, camera, camera at the end)]; a camera = (place, aim, lens, goes along with the ship)."""
    f0, n = G["f0"], G["n"]
    end = f0 + n - 1
    if shot == "side":
        w = end - 15 * 25
        return [(max(f0, w - 70 * 25), w + 25, 6.0, ((52.0, 34.0, 13.0), (-16.0, 10.0, 0.0), 26, 0), ((36.0, 30.0, 9.0), (4.0, 4.0, 1.0), 28, 0))]
    if shot == "bow":
        t = f0 + G["touch"]
        return [(t - 16 * 25, t + 4 * 25, 4.0, ((-6.0, -34.0, 7.0), (-14.0, 0.0, 2.0), 30, 0), ((-4.0, -30.0, 6.0), (-9.0, 0.0, 2.0), 30, 0)),
                (t + 6 * 25, t + 22 * 25, 5.0, ((-9.0, -17.0, 4.2), (-7.0, 0.0, 2.2), 32, 0), ((-8.0, -16.0, 4.0), (-7.0, 0.0, 2.2), 32, 0))]
    if shot == "spin":
        return [(f0, end, 5.0, ((-34.0, -8.0, 19.0), (5.0, 30.0, 1.0), 30, 0), ((-30.0, -10.0, 19.0), (5.0, 30.0, 1.0), 30, 0))]
    if shot == "tow":
        return [(f0, f0 + int(.36 * n), 5.0, ((20.0, -84.0, 24.0), (20.0, 0.0, 0.0), 24, 0), ((74.0, -92.0, 27.0), (78.0, 0.0, 0.0), 24, 0)),
                (f0 + int(.45 * n), f0 + int(.95 * n), 6.0, ((-22.0, -58.0, 30.0), (-32.0, 0.0, 0.0), 24, 1), ((-30.0, -58.0, 32.0), (-34.0, 2.0, 0.0), 24, 1))]
    return [(f0 + 50, f0 + 50 + 20 * 25, 4.0, ((-120.0, -92.0, 22.0), (-40.0, -20.0, 6.0), 30, 0), ((-112.0, -96.0, 22.0), (-40.0, -20.0, 6.0), 30, 0))]


def frames(shot: str, a) -> None:
    import bpy
    import numpy as np
    from mathutils import Vector
    G = stage(shot, a.out)
    sc, ship = G["sc"], G["ship"]
    s = sc.fresing
    s.use_gpu = False
    from fresing_render.blender import cameras, world
    s.sun_elevation, s.light_rotation = 38, 215
    world.apply(sc, s)
    cam = cameras.add_camera(sc, "ISO", 30.0, name="Clip")
    cam.data.clip_end = 20000.0
    sc.camera = cam
    r = sc.render
    r.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", "CPU", a.samples, True
    sc.cycles.denoising_quality, sc.cycles.denoising_prefilter = "FAST", "FAST"
    sc.cycles.max_bounces, r.use_persistent_data, r.use_motion_blur = 4, True, False
    r.resolution_x, r.resolution_y, r.resolution_percentage = a.width, a.width * 9 // 16 // 2 * 2, 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 90
    r.threads_mode, r.threads = "FIXED", a.threads
    if a.blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, shot + ".blend"))
    for part, (fa, fb, seconds, one, two) in enumerate(plan(shot, G)):
        n = round(seconds * FPS)
        with open(os.path.join(a.out, f"{shot}{part}.txt"), "w") as fh:
            fh.write(f"{(fb - fa) / 25.0 / seconds:.2f}")
        for i in (range(n) if not a.only else np.linspace(0, n - 1, a.only).round().astype(int).tolist()):
            path = os.path.join(a.out, f"{shot}{part}_{i:04d}.jpg")
            if os.path.isfile(path):
                continue
            u = i / (n - 1)
            f = fa + u * (fb - fa)
            sc.frame_set(int(f), subframe=f - int(f))
            e = u * u * (3 - 2 * u)
            at, aim = Vector(one[0]).lerp(Vector(two[0]), e), Vector(one[1]).lerp(Vector(two[1]), e)
            if one[3]:
                k = min(max(int(round(f - G["f0"])), 0), G["n"] - 1)
                o = Vector((float(G["track"].x[k]), float(G["track"].y[k]), 0.0))
                from mathutils import Matrix
                M = Matrix.Translation(o) @ Matrix.Rotation(float(G["track"].heading[k]), 4, "Z")
                at, aim = M @ at, M @ aim
            cam.matrix_world = cam.matrix_world.LocRotScale(at, (aim - at).to_track_quat("-Z", "Y"), None)
            cam.data.lens = one[2] + e * (two[2] - one[2])
            r.filepath = path
            bpy.ops.render.render(write_still=True)
    print("done", shot, ship.name, flush=True)


def join(out: str) -> None:
    lst = []
    for shot, title in SHOTS.items():
        for part in range(9):
            t = os.path.join(out, f"{shot}{part}.txt")
            if not os.path.isfile(t):
                break
            speed = float(open(t).read())
            how = f"shown {speed:.0f} x as fast" if speed >= 1.5 else "as fast as it is"
            text = f"drawtext=text='{title}  -  {how}':x=20:y=h-40:fontsize=19:fontcolor=white@.9:box=1:boxcolor=black@.4:boxborderw=8"
            mp4 = os.path.join(out, f"{shot}{part}.mp4")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(out, f"{shot}{part}_%04d.jpg"), "-vf", text,
                            "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", mp4], check=True)
            lst.append(f"file '{mp4}'\n")
    with open(os.path.join(out, "list.txt"), "w") as fh:
        fh.write("".join(lst))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(out, "list.txt"), "-c", "copy",
                    "-movflags", "+faststart", os.path.join(out, "clip.mp4")], check=True)
    print(os.path.join(out, "clip.mp4"))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out")
    p.add_argument("--models")
    p.add_argument("--shot", action="append", choices=list(SHOTS))
    p.add_argument("--width", type=int, default=736)
    p.add_argument("--samples", type=int, default=4)
    p.add_argument("--threads", type=int, default=0)
    p.add_argument("--only", type=int, default=0)
    p.add_argument("--blend", action="store_true")
    p.add_argument("--join", action="store_true")
    a = p.parse_args(argv)
    if a.threads <= 0:
        a.threads = os.cpu_count() or 1
    if a.models:
        os.makedirs(a.models, exist_ok=True)
        return models(a.models)
    if a.join:
        return join(a.out)
    for shot in a.shot or list(SHOTS):
        frames(shot, a)


if __name__ == "__main__":
    main()
