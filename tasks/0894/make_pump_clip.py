"""Task 0894h: the clip for the owner's OK – the 42 m concrete pump drives up, puts its legs out, unfolds the way a real one does and reaches over a wall; a mixer backs to its hopper.

    ~/venv/bin/python tasks/0894/make_pump_clip.py frames <out folder> [part] [of] [step]     (frames as PNG; part 0 … of - 1)
    ~/venv/bin/python tasks/0894/make_pump_clip.py film <out folder> <clip.mp4>               (puts them together; the clip goes to the private Fresing-nl/fresing-render-clips, 0894h/)
    ~/venv/bin/python tasks/0894/make_pump_clip.py check <out folder>                         (every frame: what the solver says stands in the way)

Every place comes from the app's own numbers: ``pump_reach.reach`` and ``unfold``, the parts' hinges, ``concrete_pump.follows`` for the cylinders.
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Quaternion, Vector  # noqa: E402

what, out = sys.argv[1], sys.argv[2]
FPS, LONG = 25, 10.0
SIZE, FOLD, WALL_AT, WALL_HIGH, THERE, HIGH = 42, "both", 11.5, 6.4, 21.5, 1.3
ease = lambda t, a, b: (lambda u: u * u * (3 - 2 * u))(min(1.0, max(0.0, (t - a) / (b - a))))              # noqa: E731
from fresing_render.core.vehicles.bodies import pump_arm as PA, pump_look as LK, pump_reach as R, pump_stand as PS       # noqa: E402

SITE = R.Site(SIZE, FOLD, "swing", wall=(WALL_AT, WALL_HIGH, 90.0), hose=3.0)


def way():
    """The arm's poses over the time its unfolding takes, as many degrees a second for the joint that turns most."""
    goal = R.reach(SITE, (0.0, -THERE, HIGH))
    poses = [R.Pose(0.0, (0.0,) * SITE.arm.n, 0.0), *(p for _w, part in R.unfold(SITE, goal) for p in part)]
    v = np.array([[p.turn, *p.q] for p in poses])
    far = np.concatenate([[0], np.cumsum(np.abs(np.diff(v, axis=0)).max(1))])
    return v, far / far[-1]


def hang(a, q):
    off = a.angles(np.asarray(q, float))[-1] - a.angles(PA.folded(a))[-1]
    X = a.frames(PA.folded(a))[1]
    return (math.degrees(-math.pi / 2 - off - math.atan2(-X[-1][1], -X[-1][0])) + 180) % 360 - 180


def at_time(t, V, F):
    """Everything that moves at ``t`` seconds: metres still to drive, legs, feet, the arm, how far the hose hangs, the mixer's metres to go."""
    u = ease(t, 3.1, 8.6)
    v = np.array([np.interp(u, F, c) for c in V.T])
    return {"drive": -11.0 * (1 - min(1.0, t / 1.7)) ** 2, "leg": ease(t, 1.7, 2.6), "beam": ease(t, 2.0, 2.9), "foot": ease(t, 2.6, 3.08), "turn": v[0], "q": v[1:], "hose": ease(t, 7.6, 8.7), "mixer": 16.0 * (1 - ease(t, 2.8, 8.4))}


class Mover:
    """The parts of one vehicle in the scene, moved about their hinges from where they stand on the road."""

    def __init__(self, root, meta):
        from fresing_render.blender import vehicles as B
        self.root, self.doors = root, meta["doors"]
        self.obs = {o[B.PART]: o for o in root.children_recursive if B.PART in o}
        self.at = {n: o.location.copy() for n, o in self.obs.items()}

    def turn(self, node, deg):
        how = self.doors[node]["how"]
        axis = {"z": (0, 0, 1), "x": (1, 0, 0), "y": (0, 1, 0)}[how] if isinstance(how, str) else how
        ob = self.obs[node]
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = Quaternion(Vector(axis), math.radians(deg))

    def slide(self, node, share):
        self.obs[node].location = self.at[node] + Vector(self.doors[node]["far"]) * share

    def far(self, node):
        return self.doors[node]["far"]


def box(name, lo, hi, mat):
    me = bpy.data.meshes.new(name)
    c = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    me.from_pydata(c, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def look(name, colour, rough=.85, grain=0.0, scale=6.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    p = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (*colour, 1), rough
    if grain:
        co, no, mix = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeTexNoise"), t.nodes.new("ShaderNodeMixRGB")
        no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = scale, 8
        mix.inputs[1].default_value, mix.inputs[2].default_value = (*[c * (1 - grain) for c in colour], 1), (*[min(1, c * (1 + grain)) for c in colour], 1)
        t.links.new(co.outputs["Object"], no.inputs["Vector"])
        t.links.new(no.outputs["Fac"], mix.inputs[0])
        t.links.new(mix.outputs[0], p.inputs["Base Color"])
    return m


def bricks():
    m = look("Brick", (.42, .17, .10))
    t = m.node_tree
    p = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    co, sep, com, br = (t.nodes.new(n) for n in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeTexBrick"))
    add = t.nodes.new("ShaderNodeMath")
    t.links.new(co.outputs["Object"], sep.inputs[0])
    t.links.new(sep.outputs["X"], add.inputs[0])
    t.links.new(sep.outputs["Y"], add.inputs[1])
    t.links.new(add.outputs[0], com.inputs[0])
    t.links.new(sep.outputs["Z"], com.inputs[1])
    t.links.new(com.outputs[0], br.inputs["Vector"])
    for k, x in (("Scale", 1.0), ("Brick Width", .50), ("Row Height", .25), ("Mortar Size", .014)):
        br.inputs[k].default_value = x
    br.inputs["Color1"].default_value, br.inputs["Color2"].default_value, br.inputs["Mortar"].default_value = (.36, .13, .075, 1), (.46, .20, .12, 1), (.42, .40, .36, 1)
    t.links.new(br.outputs["Color"], p.inputs["Base Color"])
    return m


def stage(tx):
    """The street, a wall with window openings, behind it a floor between forms, waiting for the concrete. ``tx`` = the turret's x."""
    ground, slab, brick = look("Ground", (.23, .21, .18), grain=.25, scale=1.3), look("Concrete", (.42, .41, .39), grain=.16, scale=2.2), bricks()
    wood, steel = look("Form boards", (.50, .30, .10), .6, .2, 3.0), look("Bars", (.20, .11, .07), .6)
    road = look("Street", (.10, .10, .105), .8, .2, 5.0)
    box("Ground", (-120, -120, -.4), (120, 120, -.02), ground)
    box("Street", (-80, -5.4, -.02), (80, 7.0, 0.0), road)
    y1 = -WALL_AT
    y0, x0, x1 = y1 - .35, tx - 13.0, tx + 10.0
    holes = [(x0 + 2.2 + 4.0 * k, x0 + 4.0 + 4.0 * k) for k in range(5)]
    for z0, z1 in ((0, 1.0), (2.5, 4.0), (5.4, WALL_HIGH)):
        box("Wall", (x0, y0, z0), (x1, y1, z1), brick)
    for z0, z1 in ((1.0, 2.5), (4.0, 5.4)):
        for a, b in zip([x0, *(h[1] for h in holes)], [*(h[0] for h in holes), x1]):
            box("Wall", (a, y0, z0), (b, y1, z1), brick)
        for a, b in holes:
            box("Sill", (a - .1, y0 - .04, z0 - .09), (b + .1, y1 + .06, z0), slab)
    for x in (x0, x1 - .35):
        box("Wall", (x, y0 - 17.0, 0), (x + .35, y0, WALL_HIGH), brick)
    X0, X1, Y0, Y1 = x0 + 2.0, x1 - 2.0, y0 - 15.0, y0 - 3.0
    box("Floor", (X0, Y0, 0.0), (X1, Y1, .22), slab)
    for lo, hi in (((X0 - .05, Y0 - .05), (X1 + .05, Y0)), ((X0 - .05, Y1), (X1 + .05, Y1 + .05)), ((X0 - .05, Y0), (X0, Y1)), ((X1, Y0), (X1 + .05, Y1))):
        box("Form", (*lo, 0), (*hi, .55), wood)
    for k in range(int((X1 - X0) / .5)):
        box("Bar", (X0 + .25 + .5 * k - .01, Y0 + .1, .30), (X0 + .25 + .5 * k + .01, Y1 - .1, .32), steel)
    for k in range(int((Y1 - Y0) / .5)):
        box("Bar", (X0 + .1, Y0 + .25 + .5 * k - .01, .32), (X1 - .1, Y0 + .25 + .5 * k + .01, .34), steel)


def frames():
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import truck_frame as TF
    part, of, step = (int(q) for q in (sys.argv[3:6] + ["0", "1", "1"][len(sys.argv[3:6]):]))
    os.makedirs(out, exist_ok=True)
    B.FOLDER[0] = os.environ.get("CLIP_SHAPES") or os.path.join(out, "shapes")
    scene = bpy.context.scene
    sp = V.change(V.new("truck", design="truck_site"), axles="8x4", cab="day", guards="metal", body="concrete_pump", body_size=str(SIZE), body_fold=FOLD)
    sp = V.change(sp, paint={"scheme": "cab", "c1": "RAL 9010", "c2": "RAL 7016", "vessel": "RAL 7016", "second": "RAL 1003", "works": "RAL 1003", "frame": "RAL 7021"}, dirt=.18)
    root = B.add(scene, sp, parts=True)
    B.set_level(root, "NEAR")                                                   # (one shape all the way: nothing changes while the camera goes away)
    lay = TF.FRAME.layout(sp)
    tx = lay.body_front - PA.TURRET
    pump = Mover(root, B.meta_of(B._library(sp, True)))
    ms = V.change(V.new("truck", design="truck_town"), axles="8x4", cab="day", body="mixer")
    ms = V.change(ms, body_pose="work", paint={"scheme": "cab", "c1": "RAL 5010", "c2": "RAL 9016"}, dirt=.25)
    mixer = B.add(scene, ms, parts=True)
    mix = Mover(mixer, B.meta_of(B._library(ms, True)))
    lm = TF.FRAME.layout(ms)
    rear_m, hopper = max(0.0, -(lm.end - lm.over)), -(lay.body_front - PS.length(SIZE, FOLD))
    stage(tx)
    a = SITE.arm
    follow = LK.followers(a)
    VV, FF = way()
    if os.environ.get("CLIP_CHUTE"):
        rear_m = float(os.environ["CLIP_CHUTE"])
    wheels = [n for n in pump.obs if n.startswith("wheel")], [n for n in mix.obs if n.startswith("wheel")]
    print("nodes", sorted(pump.obs), "rear", rear_m, hopper, "poses", len(VV), flush=True)

    def pose(t):
        g = at_time(t, VV, FF)
        root.location.x = g["drive"]
        for n in wheels[0]:
            pump.obs[n].rotation_euler.y = g["drive"] / lay.tyre[0]
        for side in (".L", ".R"):
            for leg in ("front", "rear"):
                n = f"outrigger_{leg}{side}"
                if n in pump.obs:
                    pump.turn(n, pump.far(n) * g["leg"])
                n = f"outrigger_jack_{leg}{side}"
                pump.slide(n, g["foot"] * (1 + PS.TIMBER / -pump.far(n)[2]))                     # (no timber laid under them here: down to the ground)
            for k in (1, 2):
                pump.slide(f"outrigger_beam_{k}{side}", g["beam"])
        pump.turn("turret", g["turn"])
        for k in range(a.n):
            n = f"boom_{k + 1}"
            pump.turn(n, math.copysign(float(g["q"][k]), pump.far(n)))
        for n, (leader, q, x) in follow.items():
            now = float(np.interp(g["q"][int(leader[5:]) - 1], q, x))
            if n.startswith("rod"):
                far = Vector(pump.far(n))
                pump.obs[n].location = pump.at[n] + far.normalized() * (now - x[0])
            else:
                pump.turn(n, now - x[0])
        pump.turn("end_hose", hang(a, g["q"]) * g["hose"] + 9.0 * math.sin(max(0.0, t - 7.9) * 5.0) * math.exp(-1.6 * max(0.0, t - 7.9)) * (t > 7.9))
        if "agitator" in pump.obs:
            pump.turn("agitator", 60.0 * max(0.0, t - 7.0))
        pump.turn("hopper_lid", math.copysign(86.0, pump.far("hopper_lid")) * ease(t, 4.6, 5.4))
        mixer.location = (-(hopper + rear_m - .62) - g["mixer"], 0, 0)
        mixer.rotation_euler.z = math.pi
        for n in wheels[1]:
            mix.obs[n].rotation_euler.y = g["mixer"] / lm.tyre[0]
        if "drum" in mix.obs:
            mix.turn("drum", (-1 if t > 8.0 else 1) * 95.0 * t)
        return g
    r = scene.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.use_persistent_data = "CYCLES", 1280, 720, int(os.environ.get("CLIP_PERCENT", "75")), True
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = int(os.environ.get("CLIP_SAMPLES", "8")), True, "CPU"
    scene.cycles.max_bounces = 4
    scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
    r.image_settings.file_format = "PNG"
    cam = bpy.data.objects.new("Clip", bpy.data.cameras.new("Clip"))
    scene.collection.objects.link(cam)
    scene.camera, cam.data.clip_end = cam, 1000.0
    sun = bpy.data.objects.new("Clip sun", bpy.data.lights.new("Clip sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.rotation_euler = 5.2, .02, (.62, .50, .55)
    sun.data.color = (1.0, .93, .84)
    scene.collection.objects.link(sun)
    w = bpy.data.worlds.new("Clip sky")
    scene.world = w
    w.use_nodes = True
    t = w.node_tree                                                              # light at the horizon, blue above
    co, sep, ramp = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeSeparateXYZ"), t.nodes.new("ShaderNodeValToRGB")
    t.links.new(co.outputs["Generated"], sep.inputs[0])
    t.links.new(sep.outputs["Z"], ramp.inputs[0])
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color, ramp.color_ramp.elements[1].position = (.80, .84, .88, 1), (.16, .34, .72, 1), .22
    t.links.new(ramp.outputs[0], next(n for n in t.nodes if n.type == "BACKGROUND").inputs[0])
    todo = list(range(0, int(LONG * FPS), step))
    if os.environ.get("CLIP_ONLY"):
        todo = [int(float(q) * FPS) for q in os.environ["CLIP_ONLY"].split(",")]
    for i, f in enumerate(todo):
        path = os.path.join(out, f"{f:04d}.png")
        if i % of != part or os.path.exists(path):
            continue
        t = f / FPS
        pose(t)
        near, wide = ease(t, 2.6, 4.9), ease(t, 4.5, 6.2)                                       # near the truck while the legs come out, further and higher for the arm
        eye = Vector((tx + 12.8, 9.4, 4.4)).lerp(Vector((tx + 25.0, 12.0, 15.0)), near).lerp(Vector((tx + 28.5, 7.5, 19.0)), wide)
        to = Vector((tx - 2.0, -1.0, 1.6)).lerp(Vector((tx - 2.5, -4.6, 8.8)), near).lerp(Vector((tx - 3.0, -8.6, 11.4)), wide)
        over = ease(t, 7.3, 9.4)                                                                # and at last over the wall, where the hose comes down
        eye, to = eye.lerp(Vector((tx + 23.0, -4.0, 24.0)), over), to.lerp(Vector((tx - 2.0, -11.5, 6.6)), over)
        cam.location, cam.data.lens = eye, 28.0 - 5.0 * wide
        cam.rotation_euler = (to - eye).to_track_quat("-Z", "Y").to_euler()
        r.filepath = path
        bpy.ops.render.render(write_still=True)


def check():
    V, F = way()
    bad = 0
    for f in range(int(LONG * FPS)):
        g = at_time(f / FPS, V, F)
        p = R.Pose(float(g["turn"]), tuple(float(c) for c in g["q"]), 3.0 * float(g["hose"]))
        legs = g["beam"] > .999 and g["foot"] > .999
        said = R.clear(SITE, p, -.02)
        if said or not legs and max(p.q) > .01:
            bad += 1
            print(f, f / FPS, said or "the arm moves before the legs stand")
    end = R.hose_end(SITE, p)
    print("frames that touch:", bad, "· the hose ends at", [round(c, 2) for c in end])


def film():
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", os.path.join(out, "%04d.png"), "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", sys.argv[3]], check=True)


{"frames": frames, "film": film, "check": check}[what]()
