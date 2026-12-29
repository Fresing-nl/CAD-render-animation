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
import bmesh  # noqa: E402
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
    """How far the hose's swivel is turned when it hangs plumb, degrees."""
    off = a.angles(np.asarray(q, float))[-1] - a.angles(PA.folded(a))[-1]
    X = a.frames(PA.folded(a))[1]
    return (math.degrees(-math.pi / 2 - off - math.atan2(-X[-1][1], -X[-1][0])) + 180) % 360 - 180


LOOSE, LINKS = 4.36, 12                                                          # s: the folded arm stands upright, the hose hangs plumb already and comes off its holder; pieces of the hose


def smooth(x, y, at):
    """A soft curve through points, from their slopes (cubic)."""
    m = np.gradient(y, x)
    k = np.clip(np.searchsorted(x, at) - 1, 0, len(x) - 2)
    h = x[k + 1] - x[k]
    u = (at - x[k]) / h
    return (1 + 2 * u) * (1 - u) ** 2 * y[k] + u * (1 - u) ** 2 * h * m[k] + u * u * (3 - 2 * u) * y[k + 1] + u * u * (u - 1) * h * m[k + 1]


def tip(q):
    """Where the hose hangs, out from the turret and up from the frame, and the last section's direction."""
    a = SITE.arm
    J = a.frames(np.asarray(q, float)[None])[0]
    e = J[0, -1] - J[0, -2]
    return R.swivel(a, J)[0], e / np.linalg.norm(e)


def hose_way(V, F):
    """The hose's points (frames, LINKS + 1, 2), out and up. Tied along the last section until ``LOOSE``; from then on a chain of short pieces with weight, some stiffness and
    some damping that hangs from the coupling. The film shows two minutes' work in seconds: only a part of the arm's jerks is handed on to the hose."""
    n, l, k, own, turn, pull = LINKS, SITE.hose / LINKS, 120.0, 12.0, 20.0, .08       # stiffness (N m), damping between pieces, damping of the swing
    m, g, h, sub = 16.0 * l, 9.81, 1 / 2000, 80
    cnt = n - np.maximum.outer(np.arange(n), np.arange(n))
    at = lambda t: tip(at_time(t, V, F)["q"])                                   # noqa: E731
    e = at(LOOSE)[1]
    th = np.full(n, math.atan2(-e[0], e[1]))                                    # from straight down, outward positive: along the section, back from its end
    w = np.zeros(n)
    B = (np.diag(np.r_[np.full(n - 1, 2.0), 1.0]) - np.diag(np.ones(n - 1), 1) - np.diag(np.ones(n - 1), -1))
    B[0, 0] = 1.0                                                               # (the swivel turns freely)
    out, last = [], int(LONG * FPS)
    first = math.ceil(LOOSE * FPS)
    for f in range(first):
        c, e = at(f / FPS)
        out.append(c - np.outer(np.arange(n + 1) * l, e))
    t = LOOSE
    jerk = lambda t: (at(t + .06)[0] - 2 * at(t)[0] + at(t - .06)[0]) / .0036          # noqa: E731
    for f in range(first, last):
        while t < f / FPS - 1e-9:
            acc = pull * jerk(t)
            d = th[:, None] - th[None]
            for _ in range(20):
                d = th[:, None] - th[None]
                M = m * l * l * cnt * np.cos(d) + np.eye(n) * m * l * l * .1
                Q = (-m * l * l * (cnt * np.sin(d)) @ (w * w) - m * l * (n - np.arange(n)) * ((g + acc[1]) * np.sin(th) + acc[0] * np.cos(th)) - k * B @ th - own * B @ w - turn * w)
                w = w + h * np.linalg.solve(M, Q)
                th = th + h * w
                t += h
        c = at(f / FPS)[0]
        out.append(np.concatenate([c[None], c + np.cumsum(np.column_stack([np.sin(th), -np.cos(th)]) * l, 0)]))
    return np.array(out)


def camera(t, tx):
    """Eye, what it looks at, lens: near the truck while the legs come out, further and higher for the arm, at last over the wall, where the hose comes down."""
    near, wide, over = ease(t, 2.6, 4.7), ease(t, 4.3, 6.0), ease(t, 7.3, 9.4)
    eye = Vector((tx + 12.8, 9.4, 4.4)).lerp(Vector((tx + 27.0, 13.0, 15.5)), near).lerp(Vector((tx + 31.0, 8.5, 19.5)), wide)
    to = Vector((tx - 2.0, -1.0, 1.6)).lerp(Vector((tx - 2.5, -3.6, 7.0)), near).lerp(Vector((tx - 3.0, -7.4, 10.4)), wide)
    return eye.lerp(Vector((tx + 23.0, -4.0, 24.0)), over), to.lerp(Vector((tx - 2.0, -11.5, 6.6)), over), 28.0 - 5.0 * wide


def feet(front):
    """Where the feet stand (x, y); ``front`` = the body's front."""
    return {g.node: (front - g.at(1.0)[0], g.at(1.0)[1]) for g in PS.legs(SIZE, FOLD, "swing")}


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


def timber(x, y, k, mat):
    """Boards laid crosswise where a foot comes down, as the truck's own model has them (``pump_truck.timber``)."""
    r, h = PS.PLATE, PS.TIMBER / 2
    w = 2 * r / 3
    for i in range(3):
        for lo, hi in (((-r, -r + i * w + .006, .001), (r, -r + (i + 1) * w - .006, h - .001)), ((-r + i * w + .006, -r, h), (-r + (i + 1) * w - .006, r, 2 * h))):
            ob = box("Timber", lo, hi, mat)
            ob.location, ob.rotation_euler.z = (x, y, 0.0), math.radians((7, -5, 4, -8)[k % 4])


def soft_hose(ob):
    """The drawn hose taken off its swivel (its bend and clamp stay) and a tube in its place, whose points ``pose`` sets."""
    graph = bpy.context.evaluated_depsgraph_get()
    drawn = [(i.object.original.data, i.object.original.name, len(i.object.data.vertices)) for i in graph.object_instances if i.is_instance and i.parent and i.parent.original == ob and i.object.type == "MESH"]
    print("drawn:", [d[1:] for d in drawn], flush=True)
    me = max(drawn, key=lambda d: d[2])[0]
    down = max((v.co for v in me.vertices), key=lambda c: c.length).normalized()
    start = LK.BEND * 1.25
    bm = bmesh.new()
    bm.from_mesh(me)
    far = {f.material_index for f in bm.faces if max(v.co.dot(down) for v in f.verts) > 1.5}                # (the rubber's look, whatever its number)
    gone, seen = set(), set()
    for f in bm.faces:                                                          # whole pieces: what reaches further down than the clamp
        if f in seen:
            continue
        piece, todo = {f}, [f]
        while todo:
            for e in todo.pop().edges:
                for g in e.link_faces:
                    if g not in piece:
                        piece.add(g)
                        todo.append(g)
        seen |= piece
        if max(v.co.dot(down) for g in piece for v in g.verts) > .6:
            gone |= piece
    print("the hose:", len(gone), "of", len(bm.faces), "faces taken off, looks", far, "its way in the part:", [round(c, 3) for c in down], flush=True)
    bmesh.ops.delete(bm, geom=list(gone), context="FACES")
    bm.to_mesh(me)
    bm.free()
    cu = bpy.data.curves.new("Hose", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", .078, 4, True
    cu.splines.new("POLY").points.add(4 * LINKS)
    cu.materials.append(look("Rubber", (.018, .018, .020), .55))
    tube = bpy.data.objects.new("Hose", cu)
    bpy.context.scene.collection.objects.link(tube)
    return tube, start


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
    hoses, (tube, start) = hose_way(VV, FF), soft_hose(pump.obs["end_hose"])
    planks = look("Timber", (.33, .19, .08), .8, .3, 5.0)
    for k, (x, y) in enumerate(feet(lay.body_front).values()):
        timber(x, y, k, planks)
    if os.environ.get("CLIP_CHUTE"):
        rear_m = float(os.environ["CLIP_CHUTE"])
    wheels = [n for n in pump.obs if n.startswith("wheel")], [n for n in mix.obs if n.startswith("wheel")]
    print("nodes", sorted(pump.obs), "rear", rear_m, hopper, "poses", len(VV), flush=True)

    at_side = R.HOSE_Y + LK.BEND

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
                pump.slide(n, g["foot"])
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
        H = hoses[min(len(hoses) - 1, round(t * FPS))]                         # (out, up) in the arm's own upright plane
        swing = math.degrees(math.atan2(H[1][0] - H[0][0], H[0][1] - H[1][1]))       # the first piece, outward from plumb
        pump.turn("end_hose", hang(a, g["q"]) + swing)
        bpy.context.view_layer.update()
        M, out_, side = pump.obs["end_hose"].matrix_world, *R._way(g["turn"])
        at = M.translation
        want = Vector((tx + g["drive"] + out_[0] * H[0][0] + side[0] * at_side, out_[1] * H[0][0] + side[1] * at_side, H[0][1] + SITE.frame_z))
        if (want - at).length > .03:
            print("the hose is not at the arm's end", t, tuple(want), tuple(at))
        own = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))])
        way_down = np.linspace(start - .05, own[-1], 4 * LINKS + 1)
        flat = np.stack([smooth(own, H[:, c], way_down) for c in (0, 1)], 1) - H[0]
        for pt, (d, z) in zip(tube.data.splines[0].points, flat):
            pt.co = (at.x + out_[0] * d - side[0] * LK.BEND, at.y + out_[1] * d - side[1] * LK.BEND, at.z + z, 1.0)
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
        eye, to, cam.data.lens = camera(t, tx)
        cam.location = eye
        cam.rotation_euler = (to - eye).to_track_quat("-Z", "Y").to_euler()
        r.filepath = path
        bpy.ops.render.render(write_still=True)


def check():
    V, F = way()
    hose, every = hose_way(V, F), R.obstacles
    from fresing_render.core import vehicles as VE
    from fresing_render.core.vehicles import truck_frame as TF
    front = TF.FRAME.layout(VE.change(VE.new("truck", design="truck_site"), axles="8x4", cab="day", guards="metal", body="concrete_pump", body_size=str(SIZE), body_fold=FOLD)).body_front
    tx, bad, least, edge = front - PA.TURRET, 0, {}, {}
    for f in range(int(LONG * FPS)):
        t = f / FPS
        g = at_time(t, V, F)
        p = R.Pose(float(g["turn"]), tuple(float(c) for c in g["q"]), 0.0)
        legs = g["beam"] > .999 and g["foot"] > .999
        said = R.clear(SITE, p, -.02)
        if said or not legs and max(p.q) > .01:
            bad += 1
            print(f, t, said or "the arm moves before the legs stand")
        for name, u0, u1, z0, z1 in every(SITE, p.turn):                        # the loose hose, against everything but the ground
            if name != "ground" and t >= LOOSE and (np.hypot(np.maximum(np.maximum(u0 - hose[f][:, 0], hose[f][:, 0] - u1), 0), np.maximum(np.maximum(z0 - hose[f][:, 1], hose[f][:, 1] - z1), 0)) < .15).any():
                bad += 1
                print(f + 1, "the hose touches the", name)
        if max(p.q) > .01:                                                      # the real gaps: whole seconds of the way, to one thing at a time
            for what in ("cab", "wall"):
                for u0, u1, z0, z1 in [o[1:] for o in every(SITE, p.turn) if o[0] == what]:
                    pts, r = [], []
                    rows, _ = R._marks(SIZE, FOLD)
                    for k, P in enumerate(R._placed(SITE.arm, np.array([p.q]), rows)[0]):
                        pts.append(P[0])
                        r.append(rows[k][:, 2] + R.ALONG[0])
                    pts, r = np.concatenate([*pts, hose[f]]), np.concatenate([*r, np.full(LINKS + 1, .08)])
                    gap = float((np.hypot(np.maximum(np.maximum(u0 - pts[:, 0], pts[:, 0] - u1), 0), np.maximum(np.maximum(z0 - pts[:, 1], pts[:, 1] - z1), 0)) - r).min())
                    for name, on in (("all the way", True), ("pictures 119 - 142", 118 <= f <= 141)):
                        if on and gap < least.get((what, name), (99,))[0]:
                            least[what, name] = (round(gap, 2), f + 1)
        eye, to, lens = camera(t, tx)                                           # is everything in the picture
        M = (to - eye).to_track_quat("-Z", "Y").to_matrix().transposed()
        u = R._way(p.turn)[0]
        J = R._placed(SITE.arm, np.array([p.q]), R._marks(SIZE, FOLD)[0])[1][0]
        what = {**{n: (x + g["drive"], y, 0.0) for n, (x, y) in feet(front).items() if g["foot"] > 0}, **{f"arm {k}": (tx + g["drive"] + u[0] * c[0], u[1] * c[0], c[1] + SITE.frame_z) for k, c in enumerate([*J, hose[f][-1]])}}
        for n, P in what.items():
            v = M @ (Vector(P) - eye)
            h = max(abs(v.x / -v.z) * lens / 18.0, abs(v.y / -v.z) * lens / 18.0 * 16 / 9)
            if h > edge.get(n, (0,))[0]:
                edge[n] = (round(h, 2), f + 1)
    print("beside the arm the hose has", round(min(float(y - w) for y, w in zip(SITE.arm.y, SITE.arm.wide)) - R.HOSE_Y - .08, 3), "m")
    low = hose[:, :, 1].min(1) + SITE.frame_z
    print("pictures that touch:", bad, "· the hose ends at", [round(float(c), 2) for c in hose[-1][-1]], "lowest", round(float(low.min()), 2))
    print("the smallest gap (m, picture):", least)
    print("how near the edge of the picture (1 = on it):", edge)
    way_ = np.degrees(np.unwrap(np.arctan2(*(hose[:, -1] - hose[:, 0]).T)))
    first = int(LOOSE * FPS)
    print("the hose's end, degrees from plumb:", [round(float((180 - c + 180) % 360 - 180)) for c in way_[first::6]], "most from one picture to the next", round(float(np.abs(np.diff(way_[first:])).max()), 1))


def film():
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", os.path.join(out, "%04d.png"), "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", sys.argv[3]], check=True)


{"frames": frames, "film": film, "check": check}[what]()
