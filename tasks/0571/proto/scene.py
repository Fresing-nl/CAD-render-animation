"""Study 0571 prototype: the invented two-room workshop in Blender, with the app loaded (Blender 5.2.3 as a module).

    ~/venv/bin/python scene.py --out DIR [--shots outside,hall,shop,tracing] [--size 1920x1080] [--quality final]
                               [--roof pitched|sawtooth|flat] [--clip N] [--measure] [--save FILE]

* The hall: ``workshop.build`` (no Blender) -> one object per part, the app's own surroundings materials
  (``blender/surroundings.material``) – the same look as today's halls.
* The crane: ``workshop_crane`` -> an app-made MODEL (root ``fr_root``, parts ``fr_kind``) with three real joints made
  by ``joints.create`` (bridge, trolley stacked on it, hoist stacked on that), limits on, ropes stretched by a
  simple-expression driver on the hook's height (works with scripts off).
* The roller door: a bottom bar moved by a real slide joint "Door 1"; the curtain is stretched from the drum to the bar
  by a driver, its slats drawn in the bar's own space so they rise with it.
* A lead motion (0309) "Lift and move" plays door + crane; the clip sets its slider per frame.
* The machine: the app's test mill in its cabinet (``test_mill_cabinet.step``), imported and put where the user clicked
  on the plan. The maker never touches its parts.
* The floor plan: the "phone photo" on the floor, scaled by two clicks + 40.3 m typed, turned straight; hidden in
  renders unless asked (the tracing shot asks).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import resource
import sys
import time

import bpy  # noqa: I001  (bpy first: addon_utils needs it)
import addon_utils
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, REPO)

import layout as L  # noqa: E402
import plan_trace as TR  # noqa: E402
import workshop as W  # noqa: E402
import workshop_crane as C  # noqa: E402

import fresing_render  # noqa: E402

PLAN_DIR = "/tmp/claude-0/s/522223590737/scratchpad/plan"
MILL = os.path.join(REPO, "fresing_render", "data", "test_mill_cabinet.step")
OWN = {}


def peak_mb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


# ----------------------------------------------------------------------------------------------------------------------
# materials
# ----------------------------------------------------------------------------------------------------------------------

def _principled(name, rgb, rough=0.5, metal=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def stripes(name, a, b, scale, axis="X", obj=None):
    """Bands of two colours along an axis of an object's space (hook block stripes, roller-door slats)."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if obj is not None:
        tc.object = obj
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = scale
    nt.links.new(sep.outputs[axis], mul.inputs[0])
    fr = nt.nodes.new("ShaderNodeMath")
    fr.operation = "FRACT"
    nt.links.new(mul.outputs[0], fr.inputs[0])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.5 if obj is None else 0.88
    nt.links.new(fr.outputs[0], gt.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (*a, 1)
    mix.inputs[7].default_value = (*b, 1)
    nt.links.new(gt.outputs[0], mix.inputs[0])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.45
    bsdf.inputs["Metallic"].default_value = 0.6 if obj is not None else 0.0
    return m


def mat(key):
    if key in OWN:
        return OWN[key]
    from fresing_render.blender import surroundings as S
    own = {"door_frame": ("galvanized",), "rope": None, "plate": None, "hook_stripes": None, "skylight": ("skylight",)}
    if key == "asphalt":
        OWN[key] = _principled("FR ws asphalt", (0.10, 0.095, 0.09), 0.9)
    elif key == "wall_panel_out":              # the facade colour is a setting of the building (0311: one material)
        OWN[key] = _principled("FR ws facade", (0.32, 0.36, 0.40), 0.5, 0.1)
    elif key == "roof_saw":
        OWN[key] = _principled("FR ws roof", (0.62, 0.64, 0.65), 0.45, 0.5)
    elif key == "rope":
        OWN[key] = _principled("FR ws rope", (0.25, 0.25, 0.26), 0.35, 1.0)
    elif key == "plate":
        OWN[key] = _principled("FR ws plate", (0.9, 0.9, 0.88), 0.4)
    elif key == "hook_stripes":
        OWN[key] = stripes("FR ws stripes", (0.95, 0.65, 0.0), (0.02, 0.02, 0.02), 6.0, "Y")
    else:
        try:
            OWN[key] = S.material(own.get(key, (key,))[0] if own.get(key) else key)
        except Exception as e:                     # a key the app does not have
            print("material", key, e)
            OWN[key] = _principled("FR ws " + key, (0.6, 0.6, 0.6))
    return OWN[key]


# ----------------------------------------------------------------------------------------------------------------------
# meshes
# ----------------------------------------------------------------------------------------------------------------------

def write_mesh(me, part: W.Part, offset=(0, 0, 0)):
    """A Part into a mesh with foreach_set (fast enough to rebuild while the mouse moves)."""
    me.clear_geometry()
    V = np.asarray(part.V, np.float32) - np.asarray(offset, np.float32)
    sizes = np.array([len(f) for f in part.F], np.int32)
    starts = np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32)
    loops = np.fromiter((i for f in part.F for i in f), np.int32, count=int(sizes.sum()))
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.add(len(loops))
    me.loops.foreach_set("vertex_index", loops)
    me.polygons.add(len(part.F))
    me.polygons.foreach_set("loop_start", starts)
    keys = list(dict.fromkeys(part.M))
    me.materials.clear()
    for k in keys:
        me.materials.append(mat(k))
    me.polygons.foreach_set("material_index", np.array([keys.index(k) for k in part.M], np.int32))
    me.update()
    me.validate(clean_customdata=False)
    return me


def new_object(name, part, col, offset=(0, 0, 0), parent=None):
    me = bpy.data.meshes.new(name)
    write_mesh(me, part, offset)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ob.location = offset
    if parent is not None:
        ob.parent = parent
    return ob


def collection(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


# ----------------------------------------------------------------------------------------------------------------------
# the workshop
# ----------------------------------------------------------------------------------------------------------------------

def build_hall(plan, tm):
    t = time.perf_counter()
    specs = {}
    parts = W.build(plan, frames_x=L.RUNWAY_X, specs=specs)
    tm["geometry_s"] = round(time.perf_counter() - t, 4)
    t = time.perf_counter()
    col = collection("FR workshop")
    obs = {}
    for name, part in parts.items():
        if not part.F:
            continue
        obs[name] = new_object("FR ws " + name, part, col)
    # runway brackets on the columns (the hall's, not the crane's)
    br = W.Part("frame")
    for x in L.RUNWAY_X:
        for y in L.COL_Y:
            s = 1 if y < 11 else -1
            W.box(br, (x, y + s * 0.3, L.CRANE["rail_z"] - 0.95), (0.3, 0.3, 0.2), "steel_column")
    obs["brackets"] = new_object("FR ws brackets", br, col)
    tm["objects_s"] = round(time.perf_counter() - t, 4)
    tm["triangles_hall"] = sum(p.tris() for p in parts.values())
    return parts, specs, obs


def mark_model(ob, kind="part", root=False, name=""):
    ob["fr_kind"] = "assembly" if root else kind
    ob["fr_name"] = name or ob.name
    basis = [float(v) for r in ob.matrix_basis for v in r]
    ob["fr_cad_basis"] = basis
    ob["fr_rest_basis"] = basis
    if root:
        ob["fr_root"] = True


def build_crane(tm, crane: C.Crane):
    """The crane as an app-made model with three joints."""
    from fresing_render.blender import joints
    sc = bpy.context.scene
    t = time.perf_counter()
    parts, info = C.parts(crane)
    col = collection("FR crane")
    root = bpy.data.objects.new("Crane 1", None)
    col.objects.link(root)
    root.location = (L.CRANE["x0"], sum(L.CRANE["rails_y"]) / 2, 0.0)
    mark_model(root, root=True, name="Crane 1")
    obs = {}
    for g, part in parts.items():
        if g == "rope":
            continue
        ob = new_object(f"Crane 1 {g}", part, col, parent=root)
        mark_model(ob, "assembly", name=f"Crane 1 {g}")
        obs[g] = ob
    bpy.context.view_layer.update()
    rig = C.rig(crane)
    J = {}
    w0 = root.matrix_world
    for r in rig:
        o = w0 @ Vector(r["origin"])
        d = w0.to_3x3() @ Vector(r["direction"])
        moves = {"bridge": ["bridge", "trolley", "hook", "pendant"], "trolley": ["trolley", "hook"],
                 "hook": ["hook"]}[r["moves"]]
        objs = [obs[k] for k in moves]
        kw = {"base": obs["runway"]} if r["moves"] == "bridge" else {}
        j = joints.create(sc, "SLIDE", objs, o, d, name=r["name"], **kw)
        j.slide_min, j.slide_max = r["limits"]
        j.use_limits = True
        J[r["moves"]] = j
    # ropes: 4 falls hanging from the trolley, stretched to the hook block by a driver on the hook's height
    rope = new_object("Crane 1 ropes", parts["rope"], col, parent=None)
    rope.parent = obs["trolley"]
    rope.matrix_parent_inverse = obs["trolley"].matrix_world.inverted()
    rope.location = (L.CRANE["x0"], sum(L.CRANE["rails_y"]) / 2, info["rope_top"])
    bpy.context.view_layer.update()
    rope.matrix_world = Matrix.Translation(root.matrix_world @ Vector((0, 0, info["rope_top"])))
    fc = rope.driver_add("scale", 2)
    drv = fc.driver
    drv.type = "SCRIPTED"
    v = drv.variables.new()
    v.name = "z"
    v.type = "TRANSFORMS"
    v.targets[0].id = obs["hook"]
    v.targets[0].transform_type = "LOC_Z"
    v.targets[0].transform_space = "WORLD_SPACE"
    drv.expression = f"{info['rope_top'] - info['block_top']:.4f} - z"
    tm["crane_s"] = round(time.perf_counter() - t, 3)
    tm["crane_simple_expression"] = drv.is_simple_expression
    tm["triangles_crane"] = sum(p.tris() for p in parts.values())
    for k, j in J.items():
        joints.set_value(j, {"bridge": 6.0, "trolley": 2.0, "hook": 2.5}[k])
    return root, obs, J, rope


def build_door(specs, tm):
    """Opening 0 (the hall's roller door): the bar slides up on a real joint; the curtain follows by a driver."""
    from fresing_render.blender import joints
    sc = bpy.context.scene
    col = collection("FR doors")
    sp = specs["opening 0 curtain"]
    root = bpy.data.objects.new("Roller door 1", None)
    col.objects.link(root)
    mark_model(root, root=True, name="Roller door 1")
    bar_ob = bpy.data.objects.get("FR ws opening 0 bar")
    for c in list(bar_ob.users_collection):
        c.objects.unlink(bar_ob)
    col.objects.link(bar_ob)
    bar_ob.parent = root
    mark_model(bar_ob, "part", name="Door 1 bottom bar")
    # curtain: 1 m tall mesh hanging from the top of the opening, scaled to reach the bar
    o = np.array(sp["origin"])
    d = np.array(sp["along"] + (0,))
    nrm = np.array(sp["normal"] + (0,))
    part = W.Part("door")
    p0 = o + nrm * 0.0
    q = [p0, p0 + d * sp["width"], p0 + d * sp["width"] + np.array([0, 0, -1.0]), p0 + np.array([0, 0, -1.0])]
    part.face(q, "door")
    part.face(q[::-1], "door")
    top = np.array([0, 0, sp["height"]])
    cur = W.Part("door")
    for f in part.F:
        cur.face([np.array(part.V[i]) + top - np.array([0, 0, 0]) for i in f], "door")
    curtain = new_object("Door 1 curtain", cur, col, offset=tuple(o + top))
    curtain.parent = root
    slats = stripes("FR ws slats", (0.78, 0.79, 0.80), (0.45, 0.46, 0.47), 1 / 0.1, "Z", obj=bar_ob)
    curtain.data.materials.clear()
    curtain.data.materials.append(slats)
    bpy.context.view_layer.update()
    j = joints.create(sc, "SLIDE", [bar_ob], Vector(tuple(o + top / 2)), Vector((0, 0, 1)), name="Door 1",
                      base=root)
    j.slide_min, j.slide_max, j.use_limits = 0.0, sp["height"] - 0.15, True
    fc = curtain.driver_add("scale", 2)
    drv = fc.driver
    drv.type = "SCRIPTED"
    v = drv.variables.new()
    v.name = "z"
    v.type = "TRANSFORMS"
    v.targets[0].id = bar_ob
    v.targets[0].transform_type = "LOC_Z"
    v.targets[0].transform_space = "WORLD_SPACE"
    drv.expression = f"{sp['height'] - 0.1:.4f} - z"
    tm["door_simple_expression"] = drv.is_simple_expression
    return j


def import_machine(tm):
    t = time.perf_counter()
    before = set(bpy.data.objects)
    res = bpy.ops.fresing.import_step(filepath=MILL, quality="draft")
    tm["machine_import_s"] = round(time.perf_counter() - t, 2)
    new = [ob for ob in bpy.data.objects if ob not in before]
    for ob in list(new):                       # the app's own floor: the workshop's floor takes its place
        if ob.name.startswith("FR Floor"):
            new.remove(ob)
            bpy.data.objects.remove(ob)
    roots = [ob for ob in new if ob.get("fr_root")]
    root = roots[0]
    bpy.context.view_layer.update()
    pts = np.array([ob.matrix_world @ Vector(c) for ob in new if ob.type == "MESH" and ob.get("fr_kind") == "part"
                    for c in ob.bound_box])
    lo, hi = pts.min(0), pts.max(0)
    cx, cy = (lo[:2] + hi[:2]) / 2
    sx, sy = L.MACHINE_SPOT
    root.location = root.location + Vector((sx - cx, sy - cy, -lo[2]))
    root.rotation_euler[2] += 0.0
    tm["machine"] = {"result": list(res), "parts": len([o for o in new if o.type == "MESH"]),
                     "size_m": [round(float(v), 2) for v in hi - lo]}
    return root


def plan_overlay(tm, fade=0.97):
    """The phone photo of the plan on the floor, placed by the two clicks."""
    info = json.load(open(os.path.join(HERE, "..", "data", "plan_read.json")))["photo_clicks_ideal"]
    path = os.path.join(PLAN_DIR, "workshop_plan_photo.png")
    img = bpy.data.images.load(path)
    sc_ = TR.Scale(tuple(info["a"]), tuple(info["b"]), info["distance_m"])
    Wp, Hp = info["size"]
    # the picture's corners on the floor
    corners = [sc_.to_floor(p, align=True, origin_m=tuple(info["a_m"])) for p in ((0, Hp), (Wp, Hp), (Wp, 0), (0, 0))]
    me = bpy.data.meshes.new("FR plan")
    me.from_pydata([(x, y, 0.004) for x, y in corners], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for li, (u, v) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[li].uv = (u, v)
    m = bpy.data.materials.new("FR plan")
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    em.inputs["Strength"].default_value = 0.9
    out = nt.nodes.get("Material Output")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr_ = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix.inputs[0].default_value = fade
    nt.links.new(tr_.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    me.materials.append(m)
    ob = bpy.data.objects.new("FR plan", me)
    collection("FR plan").objects.link(ob)
    ob.hide_render = True                           # never renders unless asked
    tm["plan_m_per_px"] = round(sc_.m_per_px, 5)
    tm["plan_turn_deg"] = round(sc_.turn_deg, 3)
    return ob, img


def world_and_ground(sc):
    """Outdoor light: the app's 'Outdoor sun' look when it applies, else a sky + sun of its own; an asphalt yard."""
    w = bpy.data.worlds.new("FR ws sky")
    sc.world = w
    nt = w.node_tree
    nt.nodes.clear()
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_elevation = math.radians(38)
    sky.sun_rotation = math.radians(211)
    sky.sun_disc = False                       # 0311: the sky's own sun doubled the lamp's and washed out the picture
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.10
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(sky.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])
    sun = bpy.data.lights.new("FR ws sun", "SUN")
    sun.energy = 3.5
    sun.angle = math.radians(1.0)
    so = bpy.data.objects.new("FR ws sun", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = Vector((0.8, 0.3, -0.52)).to_track_quat("-Z", "Y").to_euler()   # from behind the camera
    g = W.Part("floor")
    g.face([(-400, -400, -0.01), (400, -400, -0.01), (400, 400, -0.01), (-400, 400, -0.01)], "asphalt")
    new_object("FR ws yard", g, collection("FR workshop"))


def lamps(sc):
    """High-bay lamps under the roofs (the app's light looks keep working on top)."""
    col = collection("FR lamps")
    housings = W.Part("frame")
    rows = [(x, y, 8.4) for x in (3.5, 10.0, 16.5, 23.0) for y in (5.0, 11.0, 17.0)]
    rows += [(x, y, 5.6) for x in (29.5, 33.5, 37.0) for y in (3.0, 8.5, 13.0)]
    rows += [(x, 18.5, 3.2 + 2.6) for x in (29.0, 33.0, 37.0)]
    for x, y, z in rows:
        W.cylinder(housings, (x, y, z), (x, y, z + 0.35), 0.28, "light_housing", n=16)
        L_ = bpy.data.lights.new("FR ws lamp", "AREA")
        L_.shape = "DISK"
        L_.size = 0.5
        L_.energy = 350 if z > 6 else 220
        L_.color = (1.0, 0.95, 0.88)
        lo = bpy.data.objects.new("FR ws lamp", L_)
        col.objects.link(lo)
        lo.location = (x, y, z - 0.02)
    new_object("FR ws lamp housings", housings, col)
    glow = W.Part("frame")
    for x, y, z in rows:
        glow.face([(x + 0.25 * math.cos(a), y + 0.25 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 16,
                                                                                            endpoint=False)][::-1],
                  "light")
    new_object("FR ws lamp glass", glow, col)


def load_on_hook(hook_ob):
    """A steel frame on four slings, hanging on the hook (it rides on the hoist joint)."""
    p = W.Part("load")
    zt = C.Crane().hook_high - 2.6
    for x in (-1.4, 1.4):
        W.beam(p, (x, -0.8, zt), (x, 0.8, zt), 0.2, 0.3, "primer")
    for y in (-0.8, 0.8):
        W.beam(p, (-1.5, y, zt + 0.25), (1.5, y, zt + 0.25), 0.2, 0.2, "primer")
    for x in (-1.4, 1.4):
        for y in (-0.8, 0.8):
            W.cylinder(p, (x, y, zt + 0.4), (0, 0, C.Crane().hook_high - 0.15), 0.012, "rope", n=6)
    ob = new_object("Crane 1 load", p, collection("FR crane"))
    ob.parent = hook_ob                    # same frame as the hook's mesh (the crane's), so no offset
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = Matrix.Identity(4)
    return ob


SHOTS = {
    # name: (camera place, look at, lens mm)
    "outside": ((-16.0, -24.0, 13.0), (18.0, 8.0, 3.0), 26.0),
    "hall": ((2.6, 20.4, 6.4), (15.0, 2.0, 3.0), 18.0),
    "shop": ((38.6, 0.9, 1.7), (30.0, 12.0, 2.4), 20.0),
    "tracing": ((-10.0, -18.0, 32.0), (18.0, 9.0, 0.0), 26.0),
    "crane": ((2.0, 19.5, 3.2), (12.0, 6.0, 5.0), 20.0),
}


def camera(name, loc, tgt, lens):
    cam = bpy.data.objects.get(name)
    if cam is None:
        cd = bpy.data.cameras.new(name)
        cam = bpy.data.objects.new(name, cd)
        bpy.context.scene.collection.objects.link(cam)
    d = Vector(tgt) - Vector(loc)
    cam.matrix_world = Matrix.Translation(loc) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.data.lens = lens
    cam.data.clip_start = 0.05
    cam.data.clip_end = 600
    bpy.context.scene.camera = cam
    return cam


def render(path, tm, key):
    sc = bpy.context.scene
    sc.render.filepath = path
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    tm[key] = round(time.perf_counter() - t, 1)
    print("rendered", path, tm[key], flush=True)


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    sc.fresing.out_folder = "/tmp/claude-0/s/522223590737/scratchpad/fr_out"
    return sc


def tracing_state(parts_obs, plan_ob):
    """The maker while drawing: the plan shows, the hall is traced (walls at drawing height), the shop is being traced
    (three corners clicked, a line to the cursor)."""
    for name, ob in parts_obs.items():
        keep = name.startswith("wall ") or name.startswith("node ") or name.startswith("floor ")
        ob.hide_render = not keep
        if name.startswith("floor"):
            ob.hide_render = True
    plan_ob.hide_render = False
    for c in ("FR crane", "FR doors", "FR lamps"):
        for ob in bpy.data.collections[c].objects:
            ob.hide_render = True
    # the shop's walls are not drawn yet; the hall's are scaled to drawing height (1.2 m)
    for name, ob in parts_obs.items():
        if name.startswith("wall ") or name.startswith("node "):
            if any(k in name for k in ("BC", "CD", "DE", "node B", "node E", "node C", "node D")):
                ob.hide_render = name not in ("wall BE",)
            ob.scale.z = 0.13
    mk = W.Part("marks")
    for x, y in ((26.0, 0.0), (40.0, 0.0), (40.0, 22.0)):
        W.cylinder(mk, (x, y, 0.0), (x, y, 0.6), 0.22, "rack_orange", n=20)
    for (ax, ay), (bx, by) in (((26.0, 0.0), (40.0, 0.0)), ((40.0, 0.0), (40.0, 22.0))):
        W.beam(mk, (ax, ay, 0.3), (bx, by, 0.3), 0.3, 0.6, "rack_orange")
    W.beam(mk, (40.0, 22.0, 0.15), (31.4, 22.0, 0.15), 0.08, 0.08, "line_yellow")      # to the cursor
    W.cylinder(mk, (31.4, 22.0, 0.0), (31.4, 22.0, 0.2), 0.12, "line_yellow", n=12)
    new_object("FR ws marks", mk, collection("FR workshop"))


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--shots", default="outside,hall,shop")
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--quality", default="final")
    ap.add_argument("--samples", type=int, default=0)
    ap.add_argument("--roof", default="pitched")
    ap.add_argument("--clip", type=int, default=0)
    ap.add_argument("--clip-size", default="960x540")
    ap.add_argument("--measure", action="store_true")
    ap.add_argument("--save", default="")
    ap.add_argument("--tag", default="")
    ap.add_argument("--crop", default="")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    tm = {}
    t0 = time.perf_counter()
    sc = setup()
    tm["setup_s"] = round(time.perf_counter() - t0, 2)
    machine = import_machine(tm)
    plan = W.from_layout(L)
    if a.roof != "pitched":
        plan.rooms["Hall"].roof = a.roof
    parts, specs, obs = build_hall(plan, tm)
    world_and_ground(sc)
    lamps(sc)
    crane_root, cobs, J, rope = build_crane(tm, C.Crane(span=L.COL_Y[1] - L.COL_Y[0], length=L.CRANE["x1"] -
                                                        L.CRANE["x0"], rail_z=L.CRANE["rail_z"]))
    load_on_hook(cobs["hook"])
    door = build_door(specs, tm)
    plan_ob, plan_img = plan_overlay(tm)
    from fresing_render.blender import joints, lead_motions
    from fresing_render.core import lead_motions as core
    lm = lead_motions.add(sc, "Lift and move", [
        core.Row("Door 1", 0.0, door.slide_max, 0, 25),
        core.Row("Crane 1 hoist", 3.4, 1.2, 10, 35),
        core.Row("Crane 1 bridge", 4.0, 17.0, 30, 85),
        core.Row("Crane 1 trolley", 5.0, -4.0, 45, 100)])
    tm["lead_motion"] = lm.name
    tm["build_total_s"] = round(time.perf_counter() - t0, 2)
    tm["triangles_total_scene"] = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    tm["peak_mb_built"] = round(peak_mb())
    # Final look (the app's own settings), on the processor
    from fresing_render.blender import render as R
    R.apply_quality(sc, a.quality, use_gpu=False)
    if a.samples:
        sc.cycles.samples = a.samples
    w, h = (int(v) for v in a.size.split("x"))
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    sc.cycles.transparent_max_bounces = 16
    if a.measure:
        measure(plan, parts, obs, tm, a)
    # poses for the stills
    lm.position = 60.0
    bpy.context.view_layer.update()
    for shot in [s for s in a.shots.split(",") if s]:
        camera("FR shot", *SHOTS[shot])
        if shot == "tracing":
            tracing_state(obs, plan_ob)
            sc.cycles.samples = min(sc.cycles.samples, 128)
        render(os.path.join(a.out, f"{a.tag}{shot}.jpg"), tm, f"render_{shot}_s")
        tm[f"peak_mb_{shot}"] = round(peak_mb())
    if a.clip:
        cw, ch = (int(v) for v in a.clip_size.split("x"))
        sc.render.resolution_x, sc.render.resolution_y = cw, ch
        sc.cycles.samples = a.samples or 24
        sc.cycles.adaptive_threshold = 0.05
        R.apply_motion_settings(sc)
        camera("FR shot", *SHOTS["crane"])
        d = os.path.join(a.out, "clip")
        os.makedirs(d, exist_ok=True)
        t = time.perf_counter()
        for f in range(a.clip):
            lm.position = 100.0 * f / (a.clip - 1)
            bpy.context.view_layer.update()
            sc.render.filepath = os.path.join(d, f"f{f:04d}.jpg")
            bpy.ops.render.render(write_still=True)
            if f == 0:
                tm["clip_first_frame_s"] = round(time.perf_counter() - t, 1)
        tm["clip_s_per_frame"] = round((time.perf_counter() - t) / a.clip, 1)
        tm["clip_joint_values_end"] = {n: round(joints.get_value(joints.find(sc, n)), 3) for n in
                                       ("Door 1", "Crane 1 bridge", "Crane 1 trolley", "Crane 1 hoist")}
    if a.save:
        bpy.ops.wm.save_as_mainfile(filepath=a.save)
    tm["peak_mb"] = round(peak_mb())
    with open(os.path.join(a.out, f"{a.tag}scene.json"), "w") as f:
        json.dump(tm, f, indent=1, default=str)
    print(json.dumps(tm, indent=1, default=str))


def measure(plan, parts, obs, tm, a):
    """One wall change: corner E moved 1.5 m along x – geometry again, only the touched parts' meshes rewritten."""
    rows = []
    for k in range(5):
        x = 26.0 + (1.5 if k % 2 == 0 else 0.0)
        plan.nodes["E"] = (x, 22.0)
        t = time.perf_counter()
        touched = W.parts_of_node(plan, "E")
        specs = {}
        new = W.build(plan, frames_x=L.RUNWAY_X, specs=specs)
        t1 = time.perf_counter()
        n = 0
        for name in touched:
            if name in obs and name in new:
                write_mesh(obs[name].data, new[name])
                n += 1
        t2 = time.perf_counter()
        bpy.context.view_layer.update()
        t3 = time.perf_counter()
        rows.append({"geometry_s": round(t1 - t, 4), "meshes_s": round(t2 - t1, 4), "update_s": round(t3 - t2, 4),
                     "parts_rewritten": n})
    plan.nodes["E"] = (26.0, 22.0)
    new = W.build(plan, frames_x=L.RUNWAY_X)
    for name in obs:
        if name in new:
            write_mesh(obs[name].data, new[name])
    tm["wall_change"] = rows
    # one door moved 1 m along its wall: only that wall and the door's own parts
    rows = []
    for k in range(5):
        plan.openings[0].at = 9.0 + (1.0 if k % 2 == 0 else 0.0)
        t = time.perf_counter()
        a_, b_ = plan.openings[0].wall
        touched = {f"wall {a_}{b_}", f"wall {b_}{a_}"} | {n for n in obs if n.startswith("opening 0 ")}
        new = W.build(plan, frames_x=L.RUNWAY_X)
        t1 = time.perf_counter()
        n = 0
        for name in touched:
            if name in obs and name in new:
                write_mesh(obs[name].data, new[name])
                n += 1
        t2 = time.perf_counter()
        bpy.context.view_layer.update()
        rows.append({"geometry_s": round(t1 - t, 4), "meshes_s": round(t2 - t1, 4),
                     "update_s": round(time.perf_counter() - t2, 4), "parts_rewritten": n})
    plan.openings[0].at = 9.0
    tm["door_move"] = rows
    # project size with and without the plan packed
    d = a.out
    p1 = os.path.join(d, "size_without_plan.blend")
    p2 = os.path.join(d, "size_with_plan.blend")
    img = bpy.data.images.get("workshop_plan_photo.png")
    bpy.ops.wm.save_as_mainfile(filepath=p1, copy=True, compress=True)
    img.pack()
    bpy.ops.wm.save_as_mainfile(filepath=p2, copy=True, compress=True)
    tm["blend_kb_without_plan"] = round(os.path.getsize(p1) / 1024)
    tm["blend_kb_with_plan_photo_png"] = round(os.path.getsize(p2) / 1024)
    img.unpack(method="REMOVE")
    clean = bpy.data.images.load(os.path.join(PLAN_DIR, "workshop_plan_150dpi.png"))
    clean.use_fake_user = True                 # in the app the plan's material uses it
    clean.pack()
    p3 = os.path.join(d, "size_pdf_page.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p3, copy=True, compress=True)
    tm["blend_kb_with_pdf_page_150dpi"] = round(os.path.getsize(p3) / 1024)
    clean.unpack(method="REMOVE")
    txt = bpy.data.texts.new("workshop_plan.dxf")
    txt.from_string(open(os.path.join(PLAN_DIR, "workshop_plan.dxf")).read())
    p4 = os.path.join(d, "size_dxf_text.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p4, copy=True, compress=True)
    tm["blend_kb_with_dxf_as_text"] = round(os.path.getsize(p4) / 1024)
    bpy.data.texts.remove(txt)
    # what the app-made meshes cost: the same project with the workshop, doors and crane meshes emptied
    # (a project stores the choices; the meshes are made again at load – CLAUDE.md 6)
    for c in ("FR workshop", "FR crane", "FR doors"):
        for ob in bpy.data.collections[c].all_objects:
            if ob.type == "MESH":
                ob.data.clear_geometry()
    p5 = os.path.join(d, "size_no_meshes.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p5, copy=True, compress=True)
    tm["blend_kb_workshop_meshes_emptied"] = round(os.path.getsize(p5) / 1024)
    for p in (p1, p2, p3, p4, p5):
        os.remove(p)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
