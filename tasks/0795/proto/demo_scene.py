"""The prototype's scenes: an invented trencher (sled, share, cable guide) or an invented wheeled carrier on sand, moved
by the app's own slide / rotate joints when the app is there, else by plain keys. All shapes are made up."""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import soil_live as SL  # noqa: E402
import tools_shapes as TS  # noqa: E402


def app():
    try:
        import addon_utils
        name = next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)
        if name:
            return __import__(name + ".blender.joints", fromlist=["joints"])
    except Exception:
        pass
    try:
        sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
        from fresing_render.blender import joints
        return joints
    except Exception:
        return None


def mat(name, col, rough=0.45, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*col, 1)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def obj(name, vf, material, bevel=0.0, smooth=False):
    v, f = vf
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in v], [], [tuple(int(k) for k in t) for t in f])
    me.update()
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if bevel:
        w = ob.modifiers.new("Weld", "WELD")
        w.merge_threshold = 1e-4
        b = ob.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 2
        b.limit_method = "ANGLE"
        b.harden_normals = False
    if smooth:
        me.shade_smooth()
    return ob


def tube(points, r, n=16):
    p = np.asarray(points, float)
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    s = np.cross(d, (0, 1.0, 0))
    s /= np.linalg.norm(s, axis=1, keepdims=True)
    u = np.cross(s, d)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    v = (p[:, None] + r * (np.cos(a)[None, :, None] * s[:, None] + np.sin(a)[None, :, None] * u[:, None])).reshape(-1, 3)
    f = []
    for k in range(len(p) - 1):
        for i in range(n):
            q, w = k * n + i, k * n + (i + 1) % n
            f += [(q, w, w + n), (q, w + n, q + n)]
    return v, np.array(f)


def trencher():
    """(parts, tools): the share cuts, the sled's two skids press."""
    yel, dark, steel = mat("Paint", (0.78, 0.36, 0.03), 0.35), mat("Dark", (0.03, 0.035, 0.04), 0.5), \
        mat("Steel", (0.42, 0.42, 0.43), 0.32, 1.0)
    parts = [obj("SHARE", TS.plough(depth=0.8, width=0.42, above=0.55), steel, 0.008)]
    for s, n in ((-1, "L"), (1, "R")):
        a = [(-1.5, 0.02), (1.25, 0.02), (1.65, 0.3), (1.6, 0.34), (1.2, 0.1), (-1.5, 0.1)]
        y0, y1 = s * 1.15 - 0.2, s * 1.15 + 0.2
        v = [(x, y, z - 0.05) for y in (y0, y1) for x, z in a]
        m = len(a)
        f = [(i, (i + 1) % m, m + (i + 1) % m) for i in range(m)] + [(i, m + (i + 1) % m, m + i) for i in range(m)]
        f += [(0, i + 1, i) for i in range(1, m - 1)] + [(m, m + i, m + i + 1) for i in range(1, m - 1)]
        parts.append(obj("SKID " + n, (np.array(v), np.array(f)), dark, 0.01))
        parts.append(obj("SIDE BEAM " + n, TS.box(2.6, 0.14, 0.2, (0, s * 1.15, 0.72)), yel, 0.015))
        for x in (-1.1, 1.0):
            parts.append(obj(f"LEG {n}{x:.0f}", TS.box(0.16, 0.12, 0.6, (x, s * 1.15, 0.36)), yel, 0.012))
    parts.append(obj("CROSS BEAM F", TS.box(0.2, 2.44, 0.2, (0.95, 0, 0.9)), yel, 0.015))
    parts.append(obj("CROSS BEAM R", TS.box(0.2, 2.44, 0.2, (-0.95, 0, 0.9)), yel, 0.015))
    parts.append(obj("SHARE POST", TS.box(0.36, 0.3, 0.75, (-0.28, 0, 0.8)), yel, 0.02))
    parts.append(obj("POWER PACK", TS.box(0.7, 0.9, 0.45, (0.35, 0, 1.22)), dark, 0.03))
    t = np.linspace(0, 1, 30)
    x = -0.55 - 1.2 * (1 - t) ** 1.6 * 0.4
    parts.append(obj("CABLE GUIDE", tube([(-0.62 - 0.25 * math.sin(math.pi * k), 0, -0.62 + 2.0 * k) for k in t], 0.07),
                     steel, 0, True))
    del x
    tools = [parts[0], parts[1], next(p for p in parts if p.name == "SKID R")]
    return parts, tools, tools[1:]


def carrier():
    yel, dark = mat("Paint", (0.05, 0.16, 0.30), 0.3), mat("Rubber", (0.025, 0.025, 0.026), 0.75)
    ty = TS.tyre(radius=0.6, width=0.42)
    parts, wheels = [], []
    for i, (x, y) in enumerate(((1.4, -1.0), (1.4, 1.0), (-1.4, -1.0), (-1.4, 1.0))):
        w = obj(f"WHEEL {i + 1}", ty, dark, 0, False)
        w.location = (x, y, 0.6)
        wheels.append(w)
        parts.append(w)
    parts.append(obj("CHASSIS", TS.box(4.0, 1.1, 0.35, (0, 0, 0.85)), yel, 0.03))
    parts.append(obj("DECK", TS.box(3.2, 1.9, 0.12, (0, 0, 1.3)), yel, 0.02))
    for x in (1.4, -1.4):
        parts.append(obj(f"AXLE {x:.0f}", TS.box(0.14, 1.7, 0.14, (x, 0, 0.6)), dark, 0.01))
    return parts, wheels, wheels


def hills(x, y):
    return 0.05 * np.sin(x * 0.9 + 0.4) + 0.035 * np.sin(y * 1.3 + x * 0.5) + 0.02 * np.sin(x * 2.3 - y * 1.7)


def light(scene, engine=None):
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.6
    sun.data.angle = math.radians(0.7)
    sun.data.color = (1.0, 0.93, 0.83)
    sun.rotation_euler = (math.radians(58), 0, math.radians(-38))
    scene.collection.objects.link(sun)
    w = scene.world or bpy.data.worlds.new("World")
    scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.50, 0.66, 0.90, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    scene.view_settings.view_transform = "AgX"


def camera(scene, at, eye, lens=40.0, follow=None):
    from mathutils import Vector
    c = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    c.data.lens = lens
    c.data.sensor_width = 36
    scene.collection.objects.link(c)
    c.location = eye
    c.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = c
    if follow is not None:
        c.parent = follow
    return c


def as_model(scene, parts, name):
    """The parts as an imported model: a root and one sub-assembly (the app's joints take only those)."""
    root, asm = (bpy.data.objects.new(n, None) for n in (name, name + " ASM"))
    for i, ob in enumerate([root, asm, *parts]):
        if ob.name not in scene.objects:
            scene.collection.objects.link(ob)
        ob["fr_uid"], ob["fr_name"] = f"{name}/{i}", ob.name
        ob["fr_kind"] = "assembly" if i < 2 else "part"
        ob["fr_color"] = ob["fr_cad_material"] = ob["fr_instance"] = ""
        ob.parent = None if i == 0 else root if i == 1 else asm
    root["fr_root"], root["fr_source"], root["fr_uid_scope"] = True, "", ""
    scene.fresing.model_count += 1
    bpy.context.view_layer.update()
    return asm


def set_up(scene, which="trencher", kind="Dry sand", base=None, frames=150, speed=0.6, sink=0.07, use_app=True):
    scene.render.fps = 25
    scene.frame_start, scene.frame_end = 1, frames
    parts, tools, press = (trencher if which == "trencher" else carrier)()
    bpy.context.view_layer.update()
    J = app() if use_app and hasattr(bpy.types.Scene, "fresing") else None
    mover = None
    length = speed * frames / 25
    if J is not None:
        root = as_model(scene, parts, "TEST " + which.upper())
        parts, tools, press = [root], tools, press
        J.create(scene, "SLIDE", parts, (0, 0, 0), (0, 0, 1), name="Lift")
        J.create(scene, "SLIDE", parts, (0, 0, 0), (1, 0, 0), name="Travel")
        mover = ("Lift", "Travel")
    else:
        e = bpy.data.objects.new("MOVER", None)
        scene.collection.objects.link(e)
        for p in parts:
            p.parent = e
        mover = e
    return dict(parts=parts, tools=tools, press=press, mover=mover, J=J, length=length, frames=frames, sink=sink)


def key_plain(scene, d, down=25, start_z=1.0, which="trencher"):
    """Keys on the plain mover: down into the ground, then along; wheels roll."""
    e = d["mover"]
    n = d["frames"]
    if which == "trencher":
        for f, x, z in ((1, 0, start_z), (down, 0.25, 0.0), (n, d["length"], 0.0)):
            e.location = (x, 0, z)
            e.keyframe_insert("location", frame=f)
    else:
        for f, x in ((1, 0.0), (n, d["length"])):
            e.location = (x, 0, -d["sink"])
            e.keyframe_insert("location", frame=f)
            for w in d["tools"]:
                w.rotation_euler = (0, x / 0.6, 0)
                w.keyframe_insert("rotation_euler", frame=f)
    for ob in [e] + (d["tools"] if which != "trencher" else []):
        for fc in ob.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"


def under_water(scene, d):
    """The sea's light and haze (a look only): blue-green, everything fades within about 12 m; the sand cloud."""
    w = scene.world.node_tree
    w.nodes["Background"].inputs[0].default_value = (0.012, 0.075, 0.085, 1)
    w.nodes["Background"].inputs[1].default_value = 1.0
    for o in scene.objects:
        if o.type == "LIGHT":
            o.data.color, o.data.energy, o.data.angle = (0.35, 0.85, 0.85), 2.2, 0.25
            o.rotation_euler = (math.radians(18), math.radians(8), 0)
    for s in (-1, 1):                                               # the machine's own lamps
        l = bpy.data.objects.new(f"Lamp {s}", bpy.data.lights.new("Lamp", "SPOT"))
        l.data.energy, l.data.spot_size, l.data.color, l.data.shadow_soft_size = 260, 1.5, (1, 0.95, 0.85), 0.05
        l.location = (1.0, s * 0.9, 1.35)
        l.rotation_euler = (0, math.radians(38), 0)
        l.parent = d["mover"]
        scene.collection.objects.link(l)
    m = bpy.data.materials.new("Water haze")
    m.use_nodes = True
    n = m.node_tree.nodes
    n.clear()
    v, o = n.new("ShaderNodeVolumePrincipled"), n.new("ShaderNodeOutputMaterial")
    v.inputs["Color"].default_value = (0.10, 0.45, 0.45, 1)
    v.inputs["Density"].default_value = 0.10
    m.node_tree.links.new(v.outputs[0], o.inputs["Volume"])
    b = obj("WATER", TS.box(40, 40, 14, (2, 0, 6.0)), m, 0, False)
    b.visible_shadow = False
    c = bpy.data.materials.new("Sand cloud")
    c.use_nodes = True
    n, lk = c.node_tree.nodes, c.node_tree.links
    n.clear()
    v, o = n.new("ShaderNodeVolumePrincipled"), n.new("ShaderNodeOutputMaterial")
    v.inputs["Color"].default_value = (0.86, 0.78, 0.60, 1)
    v.inputs["Emission Color"].default_value = (0.10, 0.20, 0.17, 1)       # light scattered many times (not followed)
    v.inputs["Emission Strength"].default_value = 0
    v.inputs["Density"].default_value = 0
    at = n.new("ShaderNodeAttribute")
    at.attribute_name = "density"
    no = n.new("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Distortion"].default_value = 2.6, 5, 0.8
    no.noise_dimensions = "4D"
    ge = n.new("ShaderNodeNewGeometry")
    lk.new(ge.outputs["Position"], no.inputs["Vector"])
    r1 = n.new("ShaderNodeMapRange")
    r1.inputs["From Min"].default_value, r1.inputs["From Max"].default_value = 0.42, 0.72
    r1.inputs["To Max"].default_value = 9.0
    lk.new(no.outputs[0], r1.inputs["Value"])
    mu = n.new("ShaderNodeMath")
    mu.operation = "MULTIPLY"
    lk.new(at.outputs["Fac"], mu.inputs[0])
    lk.new(r1.outputs[0], mu.inputs[1])
    lk.new(mu.outputs[0], v.inputs["Density"])
    em = n.new("ShaderNodeMath")
    em.operation = "MULTIPLY"
    em.inputs[1].default_value = 0.55
    lk.new(mu.outputs[0], em.inputs[0])
    lk.new(em.outputs[0], v.inputs["Emission Strength"])
    lk.new(v.outputs[0], o.inputs["Volume"])
    d["cloud_noise"] = no
    me = bpy.data.meshes.new("SAND CLOUD")
    ob = d["cloud"] = bpy.data.objects.new("SAND CLOUD", me)
    scene.collection.objects.link(ob)
    g = bpy.data.node_groups.new("Sand cloud", "GeometryNodeTree")
    g.interface.new_socket("G", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("G", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n, lk = g.nodes, g.links
    a, z = n.new("NodeGroupInput"), n.new("NodeGroupOutput")
    p, q, s = n.new("GeometryNodeMeshToPoints"), n.new("GeometryNodePointsToVolume"), n.new("GeometryNodeSetMaterial")
    r = n.new("GeometryNodeInputNamedAttribute")
    r.data_type = "FLOAT"
    r.inputs["Name"].default_value = "rad"
    for k in q.inputs:
        if k.name == "Resolution Mode":
            k.default_value = "Size"
        if k.name == "Voxel Size":
            k.default_value = 0.07
        if k.name == "Density":
            k.default_value = 1.0
    s.inputs["Material"].default_value = c
    lk.new(a.outputs[0], p.inputs["Mesh"])
    lk.new(p.outputs[0], q.inputs["Points"])
    lk.new(r.outputs["Attribute"], q.inputs["Radius"])
    lk.new(q.outputs[0], s.inputs["Geometry"])
    lk.new(s.outputs[0], z.inputs[0])
    ob.modifiers.new("Cloud", "NODES").node_group = g


def cloud(scene, d, f):
    """The cloud at frame f, worked out from the frame alone: puffs let go at the share, rising, spreading, thinning."""
    rng = np.random.default_rng(7)
    n = 900
    born = np.sort(rng.random(n)) * 200 + 14                        # frame each puff is let go
    r3 = rng.normal(size=(n, 3))
    age = (f - born) / 25.0
    ok = (age > 0) & (age < 7)
    path = lambda q: np.interp(q, (1, 25, d["frames"]), (0, 0.25, d["length"]))
    x = path(born) - 0.45 - 0.10 * age + r3[:, 0] * (0.12 + 0.10 * age)
    y = r3[:, 1] * (0.22 + 0.17 * age)
    z = 0.10 + np.abs(r3[:, 2]) * (0.10 + 0.16 * np.sqrt(np.maximum(age, 0))) + 0.05 * age
    rad = np.minimum(0.05 + 0.13 * np.sqrt(np.maximum(age, 0)), 0.40) * np.clip((7 - age) / 3, 0, 1)
    me = d["cloud"].data
    me.clear_geometry()
    me.vertices.add(int(ok.sum()))
    me.vertices.foreach_set("co", np.stack([x, y, z], 1)[ok].astype(np.float32).ravel())
    at = me.attributes.get("rad") or me.attributes.new("rad", "FLOAT", "POINT")
    at.data.foreach_set("value", rad[ok].astype(np.float32))
    me.update()
    d["cloud_noise"].inputs["W"].default_value = f * 0.006
