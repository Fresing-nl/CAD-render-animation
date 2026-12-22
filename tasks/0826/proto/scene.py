"""Parts -> Blender objects, a quick studio, render. (prototype, task 0826)"""
import math, time
import bpy, numpy as np
from mathutils import Vector, Matrix


def reset():
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    return bpy.context.scene


AXLES = []          # (x, y, radius) of every wheel: the spray behind them


def spray(V):
    f = np.zeros(len(V))
    for x, y, r in AXLES:
        d = x - V[:, 0]                                     # behind the wheel
        up = V[:, 2] / (r * 1.1 + np.clip(d, 0, 9) * .55)
        f += np.where(d > -r * .6, np.exp(-np.clip(d, 0, 9) / .75) * np.clip(1 - up, 0, 1) * (V[:, 1] * y > 0), 0)
    back = V[:, 0].min() if len(V) else 0
    return np.clip(f, 0, 1)


def mesh_of(name, parts, material):
    """One mesh of many parts: material slots by key, normals as given."""
    mats = sorted({p.mat for p in parts})
    V = np.concatenate([p.V for p in parts]); N = np.concatenate([p.N for p in parts])
    T, M, n = [], [], 0
    for p in parts:
        T.append(p.T + n); M.append(np.full(len(p.T), mats.index(p.mat))); n += len(p.V)
    T, M = np.concatenate(T), np.concatenate(M)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(3 * len(T)); me.loops.foreach_set("vertex_index", T.astype(np.int32).ravel())
    me.polygons.add(len(T)); me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(T), 3, dtype=np.int32))
    me.polygons.foreach_set("material_index", M.astype(np.int32))
    me.update(calc_edges=True)
    a = me.attributes.new("custom_normal", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", N.astype(np.float32).ravel())
    a = me.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", V.astype(np.float32).ravel())
    a = me.attributes.new("spray", "FLOAT", "POINT"); a.data.foreach_set("value", spray(V).astype(np.float32))
    me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
    for k in mats:
        me.materials.append(material(k))
    me.validate()
    return me


def pivot_of(node, ps, doors):
    """Where a node turns: a wheel about its own middle, a door about its hinge."""
    if node in doors: return np.array(doors[node][3], float)
    if node.startswith("wheel"):
        V = np.concatenate([p.V for p in ps]); return (V.min(0) + V.max(0)) / 2
    return np.zeros(3)


def build(name, parts, material, col=None, paint=(.80, .81, .80), doors={}, opened=0.0):
    """One object per node (body, wheel_fl, door_fl …) with its origin where it turns, all under an empty."""
    sc = bpy.context.scene
    root = bpy.data.objects.new(name, None); (col or sc.collection).objects.link(root)
    for node in sorted({p.node for p in parts}):
        ps = [p for p in parts if p.node == node]
        me, at = mesh_of(f"{name} {node}", ps, material), pivot_of(node, ps, doors)
        if at.any(): me.transform(Matrix.Translation(-at)); at = Vector(at)
        ob = bpy.data.objects.new(f"{name} {node}", me)
        (col or sc.collection).objects.link(ob); ob.parent = root; ob.color = (*paint, 1); ob.location = at
        if node in doors and opened:
            kind, how = doors[node][4:6]
            if kind == "z": ob.rotation_euler.z = math.radians(how) * opened
            else: ob.location = Vector(at) + Vector(how) * opened
    return root


def clay(key):
    mat = bpy.data.materials.get("clay " + key)
    if mat: return mat
    mat = bpy.data.materials.new("clay " + key); mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    c = {"glass": .02, "frit": .01, "black": .03, "rubber": .02, "dark": .01, "lens": .8}.get(key, .5)
    b.inputs["Base Color"].default_value = (c, c, c, 1); b.inputs["Roughness"].default_value = .25
    return mat


def studio(sc):
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky"); sky.sun_elevation = math.radians(32); sky.sun_rotation = math.radians(200)
    sky.sun_intensity = .4
    nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .12
    me = bpy.data.meshes.new("floor"); s = 400
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("floor", me); sc.collection.objects.link(ob)
    m = bpy.data.materials.new("floor"); m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.18, .18, .18, 1)
    me.materials.append(m)
    sc.view_settings.view_transform = "AgX"


def camera(sc, eye, to, lens=50):
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
    cam.data.lens = lens; cam.data.clip_end = 5000
    cam.matrix_world = Matrix.Translation(eye) @ (Vector(eye) - Vector(to)).to_track_quat("Z", "Y").to_matrix().to_4x4()
    sc.camera = cam
    return cam


def render(sc, path, w=960, h=540, spp=24):
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = spp
    sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .02
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.render.image_settings.file_format = "PNG" if path.endswith("png") else "JPEG"
    sc.render.image_settings.quality = 92
    sc.render.filepath = path
    t = time.time(); bpy.ops.render.render(write_still=True)
    return time.time() - t


def put(root, x, y, z, heading_deg, pitch=0.0):
    root.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(heading_deg), 4, "Z") @ Matrix.Rotation(math.radians(pitch), 4, "Y")
    return root


def copy(root, name=None):
    """Another one of the same (the meshes are shared)."""
    sc = bpy.context.scene
    r = root.copy(); sc.collection.objects.link(r)
    for c in root.children:
        d = c.copy(); sc.collection.objects.link(d); d.parent = r
    return r


def single(name, me, paint=(.80, .81, .80)):
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    ob = bpy.data.objects.new(name + " far", me); bpy.context.scene.collection.objects.link(ob); ob.parent = root; ob.color = (*paint, 1)
    return root
