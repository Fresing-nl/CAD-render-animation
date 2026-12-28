"""Task 0888f: the clip for the owner's OK – a bus at its stop, how each kind of door goes, what a coach opens, an articulated bus through a bend and
round a roundabout (the tour set "bus_moves", rendered on the processor).

    ~/venv/bin/python tasks/0888/make_moves_clip.py stop|ramp|arm|leave|doors_<kind>|wipers|coach|lift|bend|guide <out folder> [part] [of] [step]     (frames as PNG)
    ~/venv/bin/python tasks/0888/make_moves_clip.py film <out folder> <clip.mp4>                                          (puts them together)
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

which, out = sys.argv[1], sys.argv[2]
FPS = 25
DOORS = {"swing_in": "city", "plug": "city", "swing_out": "regional", "folding": "old_city"}


def frames():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    import fresing_render
    fresing_render.register()
    from fresing_render.blender import animation, lead_motions as LM, ops_vehicle_moves as OPS, vehicle_moves as VM, workspaces
    from fresing_render.blender.tour_sets import bus_moves as T
    part, of, step = (int(q) for q in (sys.argv[3:6] + ["0", "1", "4"][len(sys.argv[3:6]):]))
    folder = os.path.join(out, which)
    os.makedirs(folder, exist_ok=True)
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    r = scene.render
    size, move = (960, 540), None
    if which in ("stop", "ramp", "arm", "leave", "guide"):
        _root, a = T.at_the_stop(scene)
        k = next(b.start for b in a.blocks if b.kind == "LEAD")
        eye, at, lens, t0, t1 = {"stop": ((12.5, -12.0, 4.6), (-3.0, -.3, 1.6), 27.0, k - 6.5, k + 3.0), "ramp": ((-7.4, -4.9, 1.8), (-3.7, -1.5, .85), 30.0, k, k + 14.0),
                                 "arm": ((6.5, -6.5, 5.4), (.6, -.7, 3.6), 45.0, k + 2.0, k + 9.0),
                                 "leave": ((-6.6, -8.6, 4.7), (-1.2, -.6, 1.75), 21.0, k + 16.5, k + 36.0),                          # ramp in, arm down, up it goes, away
                                 "guide": ((-10.2, -7.6, 4.3), (-1.7, -.7, 1.9), 25.0, k + 12.0, k + 12.0)}[which]
    elif which.startswith("doors_"):
        kind = which[6:]
        T._mesh(scene, "Ground", [(x, y, 0.0) for x in (-30, 30) for y in (-30, 30)], [(0, 2, 3, 1)], (.16, .165, .17))
        root = OPS.add_bus(scene, DOORS[kind], (0, 0, 0), door=kind)
        a, lm = T._anim(scene, "Doors"), VM.leads_of(scene, root)["doors"]
        LM.add_step(scene, a, lm, 0.0, 100.0, start=.4)
        LM.add_step(scene, a, lm, 100.0, 0.0, start=4.0)
        from fresing_render.core.vehicles import bus_frame
        g = next(q for q in bus_frame.FRAME.layout(VM.B.spec(root)).gaps if q.slot == ("middle"))
        x = (g.x0 + g.x1) / 2
        eye, at, lens, t0, t1 = (x + 2.7, -5.2, 2.0), (x, -1.2, 1.25), 30.0, 0.0, 7.2
    elif which in ("coach", "lift", "wipers"):
        _root, a = T.coach_opens(scene)
        x, y = T.FAR[T.COACH]
        eye, at, lens, t0, t1 = ((x + 3.6, y - 12.5, 3.0), (x - 4.2, y, 1.5), 27.0, 1.9, 9.0) if which == "coach" else ((x + 6.4, y - 2.6, 2.3), (x + 2.7, y - .15, 1.62), 42.0, .3, 2.1) if which == "wipers" else ((x - .6, y - 7.6, 2.7), (x - 5.0, y - 1.4, 1.1), 32.0, 9.0, 33.0)
    else:
        root, a = T.round_about(scene)
        eye, at, lens, t0, t1 = None, None, 30.0, 11.0, 47.0
        move = root
    animation.bake(scene, a)
    cam = bpy.data.objects.new("Clip", bpy.data.cameras.new("Clip"))
    scene.collection.objects.link(cam)
    cam.data.lens, cam.data.clip_end = lens, 1000.0

    def look(e, p):
        cam.location, cam.rotation_euler = e, (Vector(p) - Vector(e)).to_track_quat("-Z", "Y").to_euler()
    if eye:
        look(eye, at)
    sun = bpy.data.objects.new("Clip sun", bpy.data.lights.new("Clip sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.rotation_euler = 3.2, 0.03, (0.75, 0.25, 0.4)
    scene.collection.objects.link(sun)
    w = bpy.data.worlds.new("Clip sky")
    scene.world = w
    next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (0.55, 0.68, 0.85, 1.0)
    r.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = 8, True, "CPU"
    r.threads_mode, r.threads = "FIXED", 1
    r.resolution_x, r.resolution_y = size
    r.resolution_percentage, r.use_persistent_data = 100, True
    r.image_settings.file_format = "PNG"
    todo = list(range(animation.frame_of(a, max(t0, 0.0)), min(animation.frame_of(a, t1), scene.frame_end) + 1, step))
    print(len(todo), "frames", flush=True)
    for i, f in enumerate(todo):
        path = os.path.join(folder, f"{i:04d}.png")
        if i % of != part or os.path.exists(path):
            continue
        scene.frame_set(f)
        scene.camera = cam
        if move is not None:                                            # from above, along with the joint
            p = VM._parts(move)["bellows_2"].evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation
            look((p.x + 13.0, p.y - 15.0, 21.0), (p.x, p.y, .5))
        r.filepath = path
        bpy.ops.render.render(write_still=True)


SCENES = [("stop", "It stops at the kerb"), ("ramp", "Kneel, doors, ramp"), ("arm", "Charging arm to the mast"), ("leave", "All of it back, and away (2x)"), ("doors", ""), ("wipers", "Coach - wipers (half speed)"), ("coach", "Coach - door, luggage flaps"),
          ("lift", "Wheelchair lift"), ("bend", "Articulated bus - bend and roundabout (3x)")]


def film() -> None:
    import subprocess
    word = lambda t, x=24, s=22: (f"drawtext=text='{t}':fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:fontsize={s}:fontcolor=white:"      # noqa: E731
                                  f"box=1:boxcolor=0x20262dcc:boxborderw=10:x={x}:y=24")
    take, graph, tops = [], [], []
    for name, text in SCENES:
        if name == "doors":
            n = []
            for kind, t in (("swing_in", "Swings inwards"), ("folding", "Folds"), ("plug", "Slides along the side"), ("swing_out", "Swings out")):
                take.append(f"doors_{kind}")
                graph.append(f"[{len(take) - 1}]scale=480:270,{word(t, 12, 16)}[d{len(n)}]")
                n.append(kind)
            graph.append("[d0][d1]hstack[da];[d2][d3]hstack[db];[da][db]vstack,setsar=1,tpad=stop_mode=clone:stop_duration=0.6[vd]")
            tops.append("[vd]")
            continue
        take.append(name)
        graph.append(f"[{len(take) - 1}]{word(text)},setsar=1,tpad=stop_mode=clone:stop_duration=0.6[v{name}]")
        tops.append(f"[v{name}]")
    rate = {"coach": "12.5", "lift": "18.75", "bend": "25", "leave": "25", "wipers": "12.5"}
    args = [q for n in take for q in ("-framerate", rate.get(n, "12.5" if not n.startswith("doors") else "8"), "-i", os.path.join(out, n, "%04d.png"))]
    graph = [g.replace("setsar=1", "fps=25,setsar=1", 1) for g in graph]
    subprocess.run(["ffmpeg", "-y", "-v", "error", *args, "-filter_complex", ";".join(graph) + f";{''.join(tops)}concat=n={len(tops)}:v=1,format=yuv420p[v]", "-map", "[v]", "-r", "25",
                    "-c:v", "libx264", "-crf", "23", "-movflags", "+faststart", sys.argv[3]], check=True)


film() if which == "film" else frames()
