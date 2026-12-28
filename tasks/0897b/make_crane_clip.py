"""Task 0897b: the clip for the owner's OK – a small truck's crane sets a pump set down, a large one unloads pallets over a wall (the tour set
"truck_crane", rendered on the processor).

    ~/venv/bin/python tasks/0897b/make_crane_clip.py small|large <out folder> [part] [of] [step]    (frames as PNG; part 0 … of - 1)
    ~/venv/bin/python tasks/0897b/make_crane_clip.py film <out folder> <clip.mp4>                   (puts them together)
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
which, out = sys.argv[1], sys.argv[2]
STEP = {"small": 5, "large": 8}                                       # every so many-th picture: 2.5 and 4 times as fast at 12.5 pictures a second
VIEW = {"small": ((4.2, 11.0, 2.7), (-1.9, 0.6, 1.9), 30.0), "large": ((5.5, 77.0, 6.6), (-3.0, 62.0, 2.3), 30.0)}


def frames(only=()):
    import bpy
    import addon_utils
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    import fresing_render
    fresing_render.register()
    from fresing_render.blender import animation, vehicles, workspaces
    from fresing_render.blender.tour_sets import truck_crane as T
    if os.environ.get("FRESING_TEST_VEHICLES"):
        vehicles.FOLDER[0] = os.environ["FRESING_TEST_VEHICLES"]
    part, of, step = (int(q) for q in (sys.argv[3:6] + ["0", "1", str(STEP[which])][len(sys.argv[3:6]):]))
    folder = os.path.join(out, which)
    os.makedirs(folder, exist_ok=True)
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    yard = T.mesh(scene, "Test yard", [(x, y, 0.0) for x in (-400.0, 400.0) for y in (-400.0, 400.0)], [(0, 2, 3, 1)], (0.17, 0.17, 0.165))
    yard["fr_prop"] = "yard"
    a = getattr(T, which)(scene)
    info = animation.bake(scene, a)
    print(which, scene.frame_end, "frames;", info["warnings"], T.check(scene, a.name), flush=True)
    eye, at, lens = VIEW[which]
    cam = bpy.data.objects.new("Clip", bpy.data.cameras.new("Clip"))
    scene.collection.objects.link(cam)
    cam.data.lens, cam.location = lens, eye
    cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sun = bpy.data.objects.new("Clip sun", bpy.data.lights.new("Clip sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.rotation_euler = 3.4, 0.03, (-0.75, 0.30, 0.0)
    scene.collection.objects.link(sun)
    w = bpy.data.worlds.new("Clip sky")
    scene.world = w
    next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (0.60, 0.72, 0.88, 1.0)
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = 8, True, "CPU"
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.use_persistent_data = 960, 540, 100, True
    r.image_settings.file_format = "PNG"
    todo = list(range(1, scene.frame_end + 1, step))
    print(len(todo), "pictures", flush=True)
    pick = [int(q) for q in os.environ.get("ONLY", "").split(",") if q]
    for i, f in enumerate(todo):
        path = os.path.join(folder, f"{i:04d}.png")
        if i % of != part or (os.path.exists(path) and not pick) or pick and i not in pick:
            continue
        scene.frame_set(f)
        scene.camera = cam
        r.filepath = path
        bpy.ops.render.render(write_still=True)


def film() -> None:
    import subprocess
    word = lambda t: (f"drawtext=text='{t}':fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:fontsize=20:fontcolor=white:"      # noqa: E731
                      "box=1:boxcolor=0x20262dcc:boxborderw=10:x=24:y=24")
    still = "tpad=stop_mode=clone:stop_duration=1.2,setsar=1"
    graph = (f"[0]{word('Small truck - 2.5 times as fast')},{still}[a];[1]{word('Large crane, three pallets over a wall - 4 times as fast')},{still}[b];[a][b]concat=n=2:v=1,format=yuv420p[v]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "12.5", "-i", os.path.join(out, "small", "%04d.png"), "-framerate", "12.5", "-i", os.path.join(out, "large", "%04d.png"),
                    "-filter_complex", graph, "-map", "[v]", "-r", "25", "-c:v", "libx264", "-crf", "22", "-movflags", "+faststart", sys.argv[3]], check=True)


film() if which == "film" else frames()
