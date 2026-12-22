"""Task 0796 prototype: the two cases on the app's own test site (public, invented)."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import bpy                                         # noqa: E402
import numpy as np                                 # noqa: E402
import fr                                          # noqa: E402


def mat(name, col, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*col, 1)
    return m


def obj(sc, name, V, T, m, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], [tuple(int(i) for i in t) for t in T])
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    return ob


def rock_mesh(seed=3, size=(0.62, 0.52, 0.62)):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
    rng = np.random.default_rng(seed)
    V = np.array([v.co for v in bm.verts])
    T = np.array([[v.index for v in f.verts] for f in bm.faces])
    bm.free()
    for _ in range(16):                                 # flat chips
        n = rng.normal(size=3)
        n /= np.linalg.norm(n)
        d = rng.uniform(0.62, 0.9)
        s = V @ n - d
        V = V - np.clip(s, 0, None)[:, None] * n * 0.9
    for k, a in ((3.1, .05), (7.3, .025), (15.7, .012)):
        ph = rng.uniform(0, 6.28, (3, 3))
        V = V * (1 + a * sum(np.sin(k * V[:, i] * 1.3 + k * V[:, (i + 1) % 3] + ph[i, 0]) for i in range(3)))[:, None]
    return V * np.array(size), T


def rock_mat(level):
    m = mat("Rock", (0.16, 0.145, 0.125), 0.85)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 4.0
    n.inputs["Detail"].default_value = 8
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = (0.055, 0.05, 0.043, 1)
    r.color_ramp.elements[0].position = 0.35
    r.color_ramp.elements[1].color = (0.27, 0.25, 0.22, 1)
    r.color_ramp.elements[1].position = 0.68
    nt.links.new(n.outputs[0], r.inputs[0])
    g = nt.nodes.new("ShaderNodeNewGeometry")
    x = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(g.outputs["Position"], x.inputs[0])
    w = nt.nodes.new("ShaderNodeMapRange")              # wet up to a hand above the water
    nt.links.new(x.outputs[2], w.inputs[0])
    w.inputs["From Min"].default_value = level + 0.16
    w.inputs["From Max"].default_value = level + 0.24
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "MULTIPLY"
    mx.inputs["Factor"].default_value = 1
    c = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(w.outputs[0], c.inputs[0])
    c.inputs["To Min"].default_value = 0.42
    nt.links.new(r.outputs[0], mx.inputs["A"])
    nt.links.new(c.outputs[0], mx.inputs["B"])
    nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    q = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(w.outputs[0], q.inputs[0])
    q.inputs["To Min"].default_value = 0.16
    q.inputs["To Max"].default_value = 0.85
    nt.links.new(q.outputs[0], b.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.5
    bp.inputs["Distance"].default_value = 0.04
    nt.links.new(n.outputs[0], bp.inputs["Height"])
    nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


def wheel_mesh(r=0.55, w=0.36, lugs=22):
    """A chunky off-road tyre about its own y axis."""
    prof = [(-w / 2, r * 0.55), (-w / 2, r * 0.86), (-w * 0.42, r * 0.95), (w * 0.42, r * 0.95), (w / 2, r * 0.86),
            (w / 2, r * 0.55)]
    n = 72
    V, T = [], []
    for k in range(n):
        a = 2 * math.pi * k / n
        for y, q in prof:
            V.append((q * math.cos(a), y, q * math.sin(a)))
    m = len(prof)
    for k in range(n):
        for i in range(m - 1):
            a, b = k * m + i, ((k + 1) % n) * m + i
            T += [(a, a + 1, b + 1), (a, b + 1, b)]
    for k in range(lugs):
        for side in (-1, 1):
            a0 = 2 * math.pi * (k + (0.25 if side > 0 else -0.25)) / lugs
            o = len(V)
            for y0, sk in ((0.02 * side, 0.10), (side * w * 0.47, 0.0)):
                for da in (-0.055, 0.055):
                    for q in (r * 0.93, r * (1.0 if abs(y0) < 0.1 else 0.975)):
                        a = a0 + da + sk
                        V.append((q * math.cos(a), y0, q * math.sin(a)))
            for f in ((0, 1, 3, 2), (4, 6, 7, 5), (1, 5, 7, 3), (0, 2, 6, 4), (0, 4, 5, 1), (2, 3, 7, 6)):
                q = [o + i for i in f]
                T += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    return np.array(V), np.array(T)


def hub_mesh(r=0.31, w=0.30, n=48):
    V, T = [], []
    prof = [(-w / 2, 0.0), (-w / 2, r * 0.45), (-w * 0.25, r * 0.6), (-w * 0.3, r * 0.9), (-w / 2, r), (w / 2, r),
            (w * 0.3, r * 0.9), (w * 0.25, r * 0.6), (w / 2, r * 0.45), (w / 2, 0.0)]
    for k in range(n):
        a = 2 * math.pi * k / n
        V += [(q * math.cos(a), y, q * math.sin(a)) for y, q in prof]
    m = len(prof)
    for k in range(n):
        for i in range(m - 1):
            a, b = k * m + i, ((k + 1) % n) * m + i
            T += [(a, a + 1, b + 1), (a, b + 1, b)]
    return np.array(V), np.array(T)


def site(depth=0.8, width=5.0):
    MT, MW, workspaces = fr.mod("blender.maker_terrain"), fr.mod("blender.maker_water"), fr.mod("blender.workspaces")
    CW = fr.mod("core.water")
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MT.forget()
    MW.forget()
    MT.set_up_test(sc)
    MW.set_up_test(sc)
    t = MT.current(sc)
    if (depth, width) != (0.8, 5.0):
        CW.move_body(t, "river 1", depth=depth, width=width)
        MW._changed(sc, t)
    sc.render.fps = 24
    sc.frame_start = 1
    sc.frame_end = 72
    return sc, t, t.stamp("river 1")


def light(sc, size=(960, 540), samples=16):
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.rotation_euler = 3.2, 0.01, (0.95, 0.12, 2.5)
    sc.collection.objects.link(sun)
    w = bpy.data.worlds.new("World")
    w.use_nodes = True
    sky = w.node_tree.nodes.new("ShaderNodeTexSky")
    bg = w.node_tree.nodes["Background"]
    w.node_tree.links.new(sky.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 0.10
    sc.world = w
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    c = sc.cycles
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.volume_bounces = 5, 1, 2, 4, 0
    c.transparent_max_bounces = 8
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = size[0], size[1], 100
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -0.6


def camera(sc, eye, at, lens=28.0):
    from mathutils import Vector
    cam = sc.camera
    if cam is None:
        cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
        sc.collection.objects.link(cam)
        sc.camera = cam
    cam.data.lens, cam.data.clip_end = lens, 2000.0
    eye, at = Vector(eye), Vector(at)
    cam.matrix_world = (eye - at).to_track_quat("Z", "Y").to_matrix().to_4x4()
    cam.location = eye


def ground(t, x, y):
    return float(t.height(x, y))


def rock(dx=0.05, live=True, **kw):
    sc, t, r = site()
    x, y = -1.0, 22.1
    lv = float(r.surface(np.array([[x]]), np.array([[y]]))[0, 0])
    V, T = rock_mesh()
    ob = obj(sc, "Rock", V, T, rock_mat(lv))
    ob.location = (x, y, lv - 0.22)
    V, T = rock_mesh(8, (0.36, 0.42, 0.40))
    o2 = obj(sc, "Rock 2", V, T, ob.data.materials[0])
    o2.location = (x + 2.4, y + 1.05, lv - 0.30)
    bpy.context.view_layer.update()
    W = None
    if live:
        import live as LV
        W = LV.add(sc, "river 1", [(ob, 0), (o2, 0)], (x - 3.5, y - 5.0, x + 9.0, y + 5.5), dx, **kw)
    return sc, W, dict(level=lv, at=(x, y))


def wheels(dx=0.05, speed=3.0, live=True, depth=0.45, **kw):
    """A small invented carrier (four wheels, a plain body) drives through the river."""
    sc, t, r = site(depth, 6.0)
    X, y0 = 3.0, 14.5
    rub, steel, paint = mat("Rubber", (0.018, 0.018, 0.018), 0.75), mat("Steel", (0.45, 0.45, 0.46), 0.35, 1.0), \
        mat("Paint", (0.62, 0.26, 0.03), 0.35)
    V, T = wheel_mesh()
    HV, HT = hub_mesh()
    obs = []
    wb, tr = 2.5, 1.7
    for i, (a, b) in enumerate(((wb / 2, tr / 2), (wb / 2, -tr / 2), (-wb / 2, tr / 2), (-wb / 2, -tr / 2))):
        ob = obj(sc, f"Wheel {i + 1}", V, T, rub, smooth=False)
        h = obj(sc, f"Rim {i + 1}", HV, HT, steel)
        h.parent = ob
        obs.append((ob, a, b))
    import bmesh
    me = bpy.data.meshes.new("Body")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(3.7, 1.15, 0.42), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.06, segments=3, affect="EDGES")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(paint)
    body = bpy.data.objects.new("Body", me)
    sc.collection.objects.link(body)
    ax = []
    for a in (wb / 2, -wb / 2):
        c = bpy.data.meshes.new("Axle")
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, segments=24, radius1=0.09, radius2=0.09, depth=tr, cap_ends=True)
        bm.to_mesh(c)
        bm.free()
        c.materials.append(steel)
        o = bpy.data.objects.new("Axle", c)
        sc.collection.objects.link(o)
        ax.append((o, a))
    sc.frame_end = int(16.5 / speed * 24)
    R = 0.55
    for f in range(1, sc.frame_end + 1):
        y = y0 + speed * (f - 1) / 24
        zs = []
        for ob, a, b in obs:                             # driving to +y; the wheel's axle lies along x
            wy, wx = y + a, X - b
            z = max(ground(t, wx, wy + d) + math.sqrt(R * R - d * d) for d in np.linspace(-0.4, 0.4, 9))
            zs.append(z)
            ob.location = (wx, wy, z)
            ob.rotation_mode = "ZYX"
            ob.rotation_euler = (0, 0, math.pi / 2)
            ob.rotation_mode = "XYZ"
            ob.rotation_euler = (0, (wy - y0) / R, math.pi / 2)
            ob.keyframe_insert("location", frame=f)
            ob.keyframe_insert("rotation_euler", frame=f)
        zf, zr = (zs[0] + zs[1]) / 2, (zs[2] + zs[3]) / 2
        body.location = (X, y, (zf + zr) / 2 + 0.38)
        body.rotation_euler = (0, -math.atan2(zf - zr, wb), math.pi / 2)
        body.keyframe_insert("location", frame=f)
        body.keyframe_insert("rotation_euler", frame=f)
        for o, a in ax:
            o.location = (X, y + a, zf if a > 0 else zr)
            o.rotation_euler = (0, math.pi / 2, 0)
            o.keyframe_insert("location", frame=f)
    sc.frame_set(1)
    W = None
    if live:
        import live as LV
        W = LV.add(sc, "river 1", [(o, R) for o, _a, _b in obs], (X - 5.5, 16.0, X + 7.0, 28.5), dx, **kw)
    return sc, W, dict(level=float(r.surface(np.array([[X]]), np.array([[22.2]]))[0, 0]), at=(X, 22.2))


def _lathe(sc, name, prof, m, n=64):
    V = [(q * math.cos(2 * math.pi * k / n), q * math.sin(2 * math.pi * k / n), z) for k in range(n) for z, q in prof]
    w = len(prof)
    T = []
    for k in range(n):
        for i in range(w - 1):
            a, b = k * w + i, ((k + 1) % n) * w + i
            T += [(a, b, b + 1), (a, b + 1, a + 1)]
    return obj(sc, name, V, T, m)


def pile(dx=0.05, live=True, **kw):
    """A round concrete post, 0.8 m, standing in the river."""
    sc, t, r = site()
    x, y = -1.0, 22.05
    lv = float(r.surface(np.array([[x]]), np.array([[y]]))[0, 0])
    m = mat("Concrete", (0.33, 0.32, 0.30), 0.8)
    ob = _lathe(sc, "Pile", [(-3.0, 0.0), (-3.0, 0.4), (1.5, 0.4), (1.52, 0.38), (1.52, 0.0)], m)
    ob.location = (x, y, lv)
    bpy.context.view_layer.update()
    W = None
    if live:
        import live as LV
        W = LV.add(sc, "river 1", [(ob, 0)], (x - 3.5, y - 5.0, x + 9.0, y + 5.5), dx, **kw)
    return sc, W, dict(level=lv, at=(x, y))


def hull(dx=0.05, live=True, **kw):
    """A small invented work barge (4.6 x 1.8 m, 0.35 m deep in the water) moored in the river."""
    sc, t, r = site(1.2, 8.0)
    x, y = 0.5, 22.2
    lv = float(r.surface(np.array([[x]]), np.array([[y]]))[0, 0])
    L, B, D, H = 4.6, 1.8, 0.35, 0.45
    paint = mat("Hull", (0.30, 0.035, 0.03), 0.4)
    st = []
    for u in np.linspace(0, 1, 25):                      # stations: a raked bow (against the stream) and a transom
        e = min(1.0, u / 0.16)
        zb = -D + (D + 0.12) * (1 - e) ** 1.6
        b = B / 2 * (0.86 + 0.14 * min(1.0, u / 0.25))
        st.append([(-L / 2 + L * u, -b, H), (-L / 2 + L * u, -b * 0.94, zb), (-L / 2 + L * u, b * 0.94, zb), (-L / 2 + L * u, b, H)])
    V = [p for s in st for p in s]
    T = []
    for k in range(len(st) - 1):
        for i in range(4):
            a, b_ = 4 * k + i, 4 * k + (i + 1) % 4
            T += [(a, a + 4, b_ + 4), (a, b_ + 4, b_)]
    n = 4 * (len(st) - 1)
    T += [(0, 1, 2), (0, 2, 3), (n, n + 2, n + 1), (n, n + 3, n + 2)]
    ob = obj(sc, "Barge", V, T, paint, smooth=False)
    ob.location = (x, y, lv)
    ob.rotation_euler[2] = 0.05
    bpy.context.view_layer.update()
    W = None
    if live:
        import live as LV
        W = LV.add(sc, "river 1", [(ob, 0)], (x - 5.0, y - 6.0, x + 9.5, y + 6.0), dx, **kw)
    return sc, W, dict(level=lv, at=(x, y))
