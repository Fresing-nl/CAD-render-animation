"""Task 0905e2: the clip for the owner's OK – a goods train goes through a yard's turnouts, close at a bogie, then from above. Real time, 20 pictures a second.

    ~/venv/bin/python tasks/0905/clip_e2.py --out /tmp/clip --only 2           # two pictures of each shot, a look
    ~/venv/bin/python tasks/0905/clip_e2.py --out /tmp/clip [--shot bogie] [--part 0 --of 2]     # every picture (a program per half)
    ~/venv/bin/python tasks/0905/clip_e2.py --out /tmp/clip --join
"""

import argparse
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FPS = 20
SHOTS = {"toe": 7.0, "bogie": 9.0, "above": 8.0}


def scene_of(samples, width):
    import addon_utils
    import bpy
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    from fresing_render.blender import animation, maker_rails as MR, maker_terrain as MT, rail_drive as T, rails
    from fresing_render.core import rail_draw as D, rail_drive as R
    from fresing_render.core.rail_net import Place
    sc = bpy.context.scene
    t = MT.make(sc, 120.0, 120.0, 0.5)
    MT.take_the_floor(sc)
    cx, cy = MT._middle(t)
    MT.make_room(sc, (cx - 260.0, cy - 70.0, cx + 260.0, cy + 90.0))
    t = MT.current(sc)
    t.hills(amp=2.0, scale=45.0, seed=5, keep_flat=30.0, centre=(cx, cy))
    MT.update(sc)
    line = MR.draw(sc, [(cx - 255.0, cy), (cx + 255.0, cy)], D.Want("main", count=2))
    w = MR.worked(sc).tracks["t1"]
    z = float(w.height(w.length / 2)[0])
    net = MR.kept(sc)
    MR.apply(sc, net.put(D.replace(net.track("t1"), heights=((0.0, z), (w.length, z)), follow=False)), line)
    on = line[1] if MR.worked(sc).tracks[line[1]].line.at(10.0)[0][1] > cy else line[0]
    MR.yard(sc, on, 215.0, 4, 130.0, "left", 1, False, D.Want("yard"))
    w = MR.worked(sc)
    print("tracks", {k: round(q.length) for k, q in w.tracks.items()}, "problems", [p.words for p in w.problems], flush=True)
    item = T.put(sc, T.ready_cars("GOODS", 6), Place(on, 150.0, 1))
    far = max((k for k in w.tracks if k not in line and "/" not in k), key=lambda k: w.tracks[k].length)      # (the ladder: over every turnout)
    T.write(sc, item, R.Trip(at=T.read(item).at, goals=(R.Goal(far, w.tracks[far].length - 14.0),)))
    a, _b = T.add_step(sc, item)
    a.fps = "25" if "25" in a.bl_rna.properties["fps"].enum_items else a.fps
    print("built", animation.bake(sc, a)["warnings"], T.summary(sc, item), T.STATS, "goes to", far, flush=True)
    cam = bpy.data.objects.new("Clip camera", bpy.data.cameras.new("Clip camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end = 3000.0
    sun = bpy.data.objects.new("Clip sun", bpy.data.lights.new("Clip sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.data.energy, sun.data.angle, sun.rotation_euler = 4.5, 0.02, (math.radians(55), 0.0, math.radians(28))
    sc.world = bpy.data.worlds.new("Clip sky")
    nt = sc.world.node_tree
    nt.nodes.clear()
    out, bg, ramp, sep, co = (nt.nodes.new("ShaderNode" + q) for q in ("OutputWorld", "Background", "ValToRGB", "SeparateXYZ", "TexCoord"))
    nt.links.new(co.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs[2], ramp.inputs[0])
    e = ramp.color_ramp.elements
    for i, (at, c) in enumerate([(0, (.42, .45, .47, 1)), (.012, (.60, .65, .70, 1)), (.045, (.84, .88, .94, 1)), (.30, (.50, .67, .93, 1)), (1, (.18, .35, .70, 1))]):
        q = e[i] if i < 2 else e.new(at)
        q.position, q.color = at, c
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = .80
    nt.links.new(bg.outputs[0], out.inputs[0])
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = "CPU", samples, True, 4
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.use_persistent_data = width, width * 9 // 16, 100, True
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 93
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "AgX", "AgX - Medium High Contrast", 0.5
    from fresing_render.blender import vehicles as V
    for top in T.cars(sc, item):                                 # the clip shows it in full detail
        for o in [top, *top.children_recursive]:
            if V.GROUP in o.modifiers:
                V._slot(o.modifiers[V.GROUP], "Level").value = 1
                o.update_tag()
    paint_marks(sc, T.cars(sc, item)[0], T)
    return sc, item, a, cam, w, on, far


def paint_marks(sc, loco, T):
    """A white stripe on the locomotive's wheels, for the clip only: a plain round wheel looks as if it stood still. It hangs on the wheelset Build turns."""
    import bpy
    import numpy as np
    white = bpy.data.materials.new("Clip mark")
    white.diffuse_color = (.9, .9, .85, 1.0)
    white.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.9, .9, .85, 1.0)
    rolls = T.ride_of(sc, T.active(sc)).on([0.0]).roll(0)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for node, part in T._nodes(sc, [loco])[loco.name].items():
        if node not in rolls:
            continue
        inv, V = part.matrix_world.inverted(), []
        for q in dg.object_instances:                            # (its drawn shape comes from its modifier)
            o = q.object
            if o.type == "MESH" and len(o.data.vertices) and (o.original == part or (q.parent is not None and q.parent.original == part)):
                M = np.array(inv @ q.matrix_world)
                V.append(np.array([v.co for v in o.data.vertices]) @ M[:3, :3].T + M[:3, 3])
        V = np.concatenate(V)
        r = np.hypot(V[:, 0], V[:, 2])
        big = float(r.max())
        ring = V[(r > 0.55 * big) & (r < 0.86 * big)]
        for s in (1.0, -1.0):
            y = float((ring[:, 1] * s).max()) + 0.006
            x0, x1, h = 0.45 * big, 0.88 * big, 0.035
            me = bpy.data.meshes.new("Clip mark")
            me.from_pydata([(x0, s * y, -h), (x1, s * y, -h), (x1, s * y, h), (x0, s * y, h)], [], [(0, 1, 2, 3)])
            me.materials.append(white)
            ob = bpy.data.objects.new("Clip mark", me)
            sc.collection.objects.link(ob)
            ob.parent = part
        print("mark", node, "wheel", round(big, 3), "face", round(y, 3), flush=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True)
    p.add_argument("--shot", action="append", choices=list(SHOTS))
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--only", type=int, default=0)
    p.add_argument("--part", type=int, default=0)
    p.add_argument("--of", type=int, default=1)
    p.add_argument("--join", action="store_true")
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    if a.join:
        return join(a.out)
    import time

    import bpy
    import numpy as np
    from mathutils import Vector
    from fresing_render.blender import animation, rail_drive as T
    sc, item, anim, cam, w, on, far = scene_of(a.samples, a.width)
    ride, fps = T.ride_of(sc, item), animation.fps_of(anim)
    ts = np.arange(0.0, ride.seconds, 0.04)
    front = ride.on(ts)
    P = front.body(0)[0]                                        # the locomotive's middle
    side = w.tracks[on].at(np.array([215.0]))
    toe, up = np.asarray(side.mid[0]), np.array([0.0, 0.0, 1.0])
    left, ahead = np.asarray(side.left[0]), np.cross(np.asarray(side.left[0]), up)
    at_toe = float(ts[np.linalg.norm(P - toe, axis=1).argmin()])
    print("the locomotive's middle is at the toe after", at_toe, "s of", ride.seconds, flush=True)

    def place(shot, u, second):
        body = ride.on([second]).body(0)
        c, A = body[0][0], body[1][0]
        fwd, lf = A[:, 0], A[:, 1]
        if shot == "toe":
            here = toe + 27.0 * ahead - left * 8.6 + up * 1.7
            return here, 0.6 * (toe + 7.0 * ahead + 1.3 * up) + 0.4 * (c + 1.3 * up), 30.0
        if shot == "bogie":                                      # beside the first bogie, goes along
            b = c + 5.2 * fwd
            return b - lf * 5.4 + fwd * (2.6 - 1.4 * u) + up * 0.95, b - fwd * 0.2 + up * 0.62, 38.0
        mid = toe + (40.0 + 26.0 * u) * ahead + 4.0 * left
        return mid - 46.0 * ahead - 26.0 * left + up * 62.0, mid, 34.0

    start = {"toe": at_toe - 3.8, "bogie": at_toe - 1.0, "above": at_toe + 4.0}
    for shot in a.shot or list(SHOTS):
        n = round(SHOTS[shot] * FPS)
        t0 = time.time()
        rows = np.linspace(0, n - 1, a.only).round().astype(int).tolist() if a.only else range(a.part, n, a.of)
        for i in rows:
            path = os.path.join(a.out, f"{shot}_{i:04d}.jpg")
            if os.path.isfile(path):
                continue
            second = start[shot] + i / FPS
            f = 1.0 + second * fps
            sc.frame_set(int(f), subframe=f - int(f))
            here, aim, lens = place(shot, i / (n - 1), second)
            here, aim = Vector(here), Vector(aim)
            cam.location, cam.rotation_euler, cam.data.lens = here, (aim - here).to_track_quat("-Z", "Y").to_euler(), lens
            sc.render.filepath = path
            bpy.ops.render.render(write_still=True)
        print(shot, len(rows), "pictures", round(time.time() - t0), "s", flush=True)


def join(out):
    parts = []
    for shot in SHOTS:
        part = os.path.join(out, f"{shot}.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(out, f"{shot}_%04d.jpg"), "-c:v", "libx264", "-crf", "19",
                        "-pix_fmt", "yuv420p", part], check=True)
        parts.append(part)
    lst = os.path.join(out, "list.txt")
    with open(lst, "w") as fh:
        fh.write("".join(f"file '{q}'\n" for q in parts))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", os.path.join(out, "clip.mp4")], check=True)
    print(os.path.join(out, "clip.mp4"))


if __name__ == "__main__":
    main()
