"""Task 0884j: the clip for the owner's OK – three ready sequences: tip and drive on, a digger drives up on a low loader, back in and unload (the tour
set "vehicle_moves", rendered on the processor).

    ~/venv/bin/python tasks/0884/make_moves_clip.py tip|load|deliver <out folder> [part] [of] [step] [first] [last] [scale]   (frames as PNG; part 0 … of - 1)
    ~/venv/bin/python tasks/0884/make_moves_clip.py film <out folder> <clip.mp4>                                      (puts them together)
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
which, out = sys.argv[1], sys.argv[2]
WORDS = {"tip": "Tip and drive on", "load": "Ramps down, a digger drives on", "deliver": "Back in, unload, drive away"}
VIEW = {"tip": ((-21.0, -20.0, 3.6), (-3.5, 0.0, 3.4), 32.0), "load": ((-31.0, -14.0, 5.0), (-13.0, 0.8, 1.2), 27.0), "deliver": ((1.6, -14.5, 3.6), (10.0, 0.5, 1.9), 25.0)}


def frames():
    import bpy
    import addon_utils
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    import fresing_render
    fresing_render.register()
    from fresing_render.blender import animation, workspaces
    from fresing_render.blender.tour_sets import vehicle_moves as T
    part, of, step, first, last, scale = (int(q) for q in (sys.argv[3:9] + ["0", "1", "4", "1", "0", "75"][len(sys.argv[3:9]):]))
    folder = os.path.join(out, which)
    os.makedirs(folder, exist_ok=True)
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    T.yard(scene)
    a = {"tip": T.tips, "load": T.loads, "deliver": T.delivers}[which](scene)
    print(animation.bake(scene, a), [(b.kind, round(b.start, 1), round(b.duration, 1)) for b in a.blocks], flush=True)
    x, y = {"tip": T.TIP_AT, "load": T.LOAD_AT, "deliver": T.HALL}[which]
    eye, at, lens = VIEW[which]
    cam = bpy.data.objects.new("Clip", bpy.data.cameras.new("Clip"))
    scene.collection.objects.link(cam)
    cam.data.lens, cam.data.clip_end = lens, 1000.0
    cam.location = (x + eye[0], y + eye[1], eye[2])
    cam.rotation_euler = (Vector((x + at[0], y + at[1], at[2])) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sun = bpy.data.objects.new("Clip sun", bpy.data.lights.new("Clip sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.rotation_euler = 3.2, 0.03, (0.75, -0.25, -0.5)
    scene.collection.objects.link(sun)
    w = bpy.data.worlds.new("Clip sky")
    scene.world = w
    next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (0.55, 0.68, 0.85, 1.0)
    r = scene.render
    r.engine, r.resolution_x, r.resolution_y = "CYCLES", 1280, 720
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = 6, True, "CPU"
    r.resolution_percentage, r.use_persistent_data = scale, True
    r.image_settings.file_format = "PNG"
    todo = list(range(first, (last or gone(scene, cam, step)) + 1, step))
    print(len(todo), "frames", flush=True)
    for i, f in enumerate(todo):
        path = os.path.join(folder, f"{i:04d}.png")
        if i % of != part or os.path.exists(path):
            continue
        scene.frame_set(f)
        scene.camera = cam
        r.filepath = path
        bpy.ops.render.render(write_still=True)


def gone(scene, cam, step) -> int:
    """The frame shortly after the truck has left the picture: no empty yard at the end."""
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    from fresing_render.blender import drive, vehicles
    lead = [i.object for i in drive.items(scene) if i.object is not None and vehicles.of(i.object) is not None and str(vehicles.spec(i.object)["kind"]).startswith("truck")]
    for f in range(scene.frame_end, 0, -step):
        scene.frame_set(f)
        for o in {q for ob in lead for q in [ob]}:
            size = vehicles.meta_of(vehicles._library(vehicles.spec(o), True))["size"]
            for x in np.linspace(-size[0] / 2 - 4, size[0] / 2, 6):
                p = world_to_camera_view(scene, cam, o.matrix_world @ Vector((x, 0, 1.0)))
                if p.z > 0 and 0 < p.x < 1:
                    return min(scene.frame_end, f + 5 * step)
    return scene.frame_end


def film() -> None:
    """One after the other under their words, 2.5 times as fast as in the app when every fifth picture was made."""
    import subprocess
    word = lambda t: (f"drawtext=text='{t}':fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:fontsize=22:fontcolor=white:"      # noqa: E731
                      "box=1:boxcolor=0x20262dcc:boxborderw=10:x=24:y=24")
    names = [n for n in WORDS if os.path.isdir(os.path.join(out, n))]
    src = [q for n in names for q in ("-framerate", "12.5", "-i", os.path.join(out, n, "%04d.png"))]
    graph = ";".join(f"[{i}]{word(WORDS[n])},scale=960:540,tpad=stop_mode=clone:stop_duration=1[v{i}]" for i, n in enumerate(names))
    graph += ";" + "".join(f"[v{i}]" for i in range(len(names))) + f"concat=n={len(names)}:v=1,format=yuv420p[v]"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *src, "-filter_complex", graph, "-map", "[v]", "-r", "25", "-c:v", "libx264", "-crf", "24", "-movflags", "+faststart", sys.argv[3]], check=True)


film() if which == "film" else frames()
