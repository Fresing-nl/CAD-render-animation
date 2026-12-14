"""Task 0740: the demo clip's scene – the test mill in its enclosure in the prototype background "Workshop with
overhead crane" (prep P0639), the crane's Lift and move with an invented load on the hook, one slow camera move.
Writes a render-ready .blend that plain Blender 5.2 renders without the extension (keys, simple drivers, packed).

Run on the branch demo/0740-workshop-lift:
    PYTHONPATH=. ~/venv/bin/python tasks/0740/make_scene.py <out.blend> [samples]
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

import fresing_render
fresing_render.register()
from fresing_render.blender import bg_workshop, build, logic, maker_workshop as MW, workspaces, world  # noqa: E402
from fresing_render.blender import surroundings as SB, workshop_crane as WC, lead_motions, joints  # noqa: E402

OUT = os.path.abspath(sys.argv[1])
SAMPLES = int(sys.argv[2]) if len(sys.argv) > 2 else 20
FPS = 24
HOLD0, MOVE, HOLD1 = 0.75, 11.0, 1.25          # s: still at the start, the lift, still at the end
PICK_DY = 2.2                                   # m: the load stands this far off the hall's middle, so the trolley runs

bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
MW.forget()
sc.fresing.out_folder = os.path.join(os.path.dirname(OUT), "work")
bpy.ops.fresing.import_step(filepath=os.path.abspath("fresing_render/data/test_mill_cabinet.step"), quality="normal")
bpy.context.view_layer.update()
mn, _ = logic.cached_bounds(sc)
for r in build.model_roots(sc):
    r.location.z -= float(mn[2])                # (P0639 F2: the workshop's floor is z = 0)
sc.fresing.bounds_valid = False
bpy.context.view_layer.update()
# the enclosure in a darker blue-grey so the machine reads against the hall's white walls (an invented model)
g = sc.fresing.groups.get("Electrical enclosures #D1D4D6")
if g is not None:
    g.color = "#3A4A5C"
sc.fresing.lighting = "SKY"
sc.fresing.background = "WORKSHOP_CRANE"
world.apply(sc, sc.fresing)
print("HALL", bg_workshop.TIMES["hall"], flush=True)

# --- no cut-away: the camera is inside the hall all the time
for ob in bpy.data.objects:
    if "fr_cut_r" in ob:
        ob["fr_cut_r"] = 0.0

croot = bg_workshop._crane_root(sc)
mmn, mmx = SB._model_box(sc)
cx, cy = (mmn[0] + mmx[0]) / 2, (mmn[1] + mmx[1]) / 2
top = float(mmx[2])
# the pick: the plan's load bay (hook seat 1 m up), a little off the middle; the place: the load 0.35 m over the machine
ox, oy = MW.get(sc).nodes["A"]
L, Wd, eaves = bg_workshop.TIMES["hall"]
SEAT = 1.0                                      # m: the hook's seat above the load's underside (slings + load)
pick = Vector((ox + 3.0, cy + PICK_DY, SEAT))
place = Vector((cx, cy, top + 0.35 + SEAT))
idx = next(i for i, m in enumerate(sc.fresing.lead_motions) if m.name == WC.LIFT_AND_MOVE)
sc.fresing.lead_motions.remove(idx)
lm = WC.lift_and_move(sc, croot, pick, place, clear=0.5, seconds=MOVE)
lm.position = 0.0
bpy.context.view_layer.update()
print("HOOK at pick", tuple(WC.hook_point(sc, croot)), "want", tuple(pick), flush=True)


# --- the load: a steel pallet frame with a machine part (a rotary table), on four chain legs (invented)
def mat(name, rgb, rough, metal=0.0, noise=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if noise:
        nt = m.node_tree
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 40.0
        tex.inputs["Detail"].default_value = 6.0
        ramp = nt.nodes.new("ShaderNodeMapRange")
        ramp.inputs["To Min"].default_value = rough - noise
        ramp.inputs["To Max"].default_value = rough + noise
        nt.links.new(tex.outputs["Fac"], ramp.inputs["Value"])
        nt.links.new(ramp.outputs["Result"], p.inputs["Roughness"])
    return m


M_PAL = mat("Load: pallet frame", (0.05, 0.12, 0.30), 0.45, 0.0, 0.1)       # blue painted steel
M_CAST = mat("Load: cast body", (0.55, 0.57, 0.56), 0.5, 0.0, 0.12)          # RAL 7035-ish casting paint
M_STEEL = mat("Load: machined steel", (0.75, 0.75, 0.74), 0.22, 1.0, 0.05)
M_CHAIN = mat("Load: chain", (0.30, 0.27, 0.05), 0.35, 1.0, 0.1)             # grade 80 chain, yellow-ish
M_WOOD = mat("Load: wood blocks", (0.42, 0.28, 0.14), 0.75, 0.0, 0.1)


def box(name, size, at, m, parent):
    me = bpy.data.meshes.new(name)
    sx, sy, sz = (s / 2 for s in size)
    v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
         (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(v, [], f)
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    ob.location = at
    ob.parent = parent
    col.objects.link(ob)
    bev = ob.modifiers.new("bevel", "BEVEL")
    bev.width, bev.segments, bev.limit_method = min(size) * 0.08, 2, "ANGLE"
    return ob


def cyl(name, r, h, at, m, parent, n=48, rot=None):
    me = bpy.data.meshes.new(name)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    v = [(r * math.cos(t), r * math.sin(t), z) for z in (-h / 2, h / 2) for t in a]
    f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    me.from_pydata(v, [], f)
    for p in me.polygons:
        p.use_smooth = len(p.vertices) == 4
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    ob.location = at
    if rot is not None:
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = rot
    ob.parent = parent
    col.objects.link(ob)
    return ob


col = bpy.data.collections.new("FR demo load")
sc.collection.children.link(col)
load = bpy.data.objects.new("Load", None)       # the load's frame: its underside's middle
col.objects.link(load)
H_FRAME = 0.12
# pallet frame: two long skids, three cross members, a deck plate
for s in (-1, 1):
    box("Load skid", (1.25, 0.10, H_FRAME), (0, s * 0.40, H_FRAME / 2), M_PAL, load)
for x in (-0.55, 0.0, 0.55):
    box("Load cross member", (0.10, 0.90, 0.08), (x, 0, H_FRAME + 0.04), M_PAL, load)
box("Load deck", (1.25, 0.95, 0.012), (0, 0, H_FRAME + 0.086), M_PAL, load)
z0 = H_FRAME + 0.092
for x in (-0.33, 0.33):
    box("Load wood block", (0.12, 0.70, 0.06), (x, 0, z0 + 0.03), M_WOOD, load)
z0 += 0.06
# the machine part: a rotary table – a square cast base, the round table, a motor box at its side
box("Load table base", (0.78, 0.70, 0.20), (0, 0, z0 + 0.10), M_CAST, load)
cyl("Load table plate", 0.32, 0.07, (0, 0, z0 + 0.235), M_STEEL, load)
for k in range(4):                              # T-slots drawn as dark grooves
    t = k * math.pi / 4
    box("Load T-slot", (0.60, 0.018, 0.012), (0, 0, z0 + 0.268), M_PAL, load).rotation_euler = (0, 0, t)
box("Load motor", (0.24, 0.22, 0.20), (0.50, 0.12, z0 + 0.12), M_CAST, load)
cyl("Load motor end", 0.085, 0.04, (0.64, 0.12, z0 + 0.12), M_STEEL, load,
    rot=Matrix.Rotation(math.pi / 2, 4, "Y").to_quaternion())
# four chain legs from the frame's corners to the master link at the hook's seat
corners = [Vector((sx * 0.58, sy * 0.44, H_FRAME + 0.05)) for sx in (-1, 1) for sy in (-1, 1)]
ring = Vector((0, 0, SEAT - 0.06))
cyl("Load master link", 0.06, 0.022, ring + Vector((0, 0, 0.03)), M_CHAIN, load, n=24,
    rot=Matrix.Rotation(math.pi / 2, 4, "X").to_quaternion())
for c in corners:
    d = ring - c
    q = d.to_track_quat("Z", "Y")
    cyl("Load chain leg", 0.009, d.length, c + d / 2, M_CHAIN, load, n=12, rot=q)
    box("Load lifting lug", (0.04, 0.02, 0.07), c + Vector((0, 0, 0.0)), M_PAL, load)

# on the hook: the load's frame stands so that its master link sits in the hook's seat
seat = WC.hook_point(sc, croot)
hook = WC.objects(croot)["hook"]
bpy.context.view_layer.update()
load.matrix_world = Matrix.Translation(seat - Vector((0, 0, SEAT)))
load.parent = hook
load.matrix_parent_inverse = hook.matrix_world.inverted()

# --- the animation: the app's Build of a Lead motion step (keys per frame, played without Python)
assert bpy.ops.fresing.anim_add() == {"FINISHED"}
a = sc.fresing.animations[sc.fresing.animations_index]
a.fps = str(FPS)
lead_motions.add_step(sc, a, lm, 0.0, 100.0, start=HOLD0, seconds=MOVE)
assert bpy.ops.fresing.anim_build() == {"FINISHED"}, sc.fresing.last_message
sc.render.fps = FPS
sc.frame_start = 1
sc.frame_end = int(round((HOLD0 + MOVE + HOLD1) * FPS))
print("FRAMES", sc.frame_start, sc.frame_end, flush=True)

# --- the camera: one slow move along the front of the hall, the target following the load, no cuts
cam = bpy.data.objects.new("Film camera", bpy.data.cameras.new("Film camera"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.lens = 24.0
cam.data.sensor_width = 36.0
cam.data.clip_start, cam.data.clip_end = 0.05, 300.0
aim = bpy.data.objects.new("Film camera aim", None)
sc.collection.objects.link(aim)
tr = cam.constraints.new("TRACK_TO")
tr.target, tr.track_axis, tr.up_axis = aim, "TRACK_NEGATIVE_Z", "UP_Y"

E0 = Vector((ox - 1.6, cy + 0.9, 2.1))                  # in the open end door, looking down the hall
E1 = Vector((cx - 5.8, cy - 4.6, 3.6))                  # close on the set-down, three-quarter view of the machine
mid = Vector((cx, cy, top * 0.6))


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * t * (t * (6 * t - 15) + 10)


pts = []
for f in range(sc.frame_start, sc.frame_end + 1):
    sc.frame_set(f)
    pts.append(load.matrix_world.translation.copy() + Vector((0, 0, 0.45)))
pts = np.array([tuple(p) for p in pts])
k = 9                                                   # a little smoothing of the followed point (no jerks)
pad = np.pad(pts, ((k, k), (0, 0)), mode="edge")
pts = np.array([pad[i:i + 2 * k + 1].mean(axis=0) for i in range(len(pts))])
n = len(pts)


def blur(arr, k):
    pad = np.pad(arr, ((k, k), (0, 0)), mode="edge")
    return np.array([pad[i:i + 2 * k + 1].mean(axis=0) for i in range(len(arr))])


# the eye goes with the load across the hall (its progress along the runway), a little ahead of it in time
x0, x1 = pts[0][0], pts[-1][0]
ts = np.linspace(0.0, 1.0, n)
prog = np.clip((pts[:, 0] - x0) / (x1 - x0), 0.0, 1.0)
u = 0.2 * np.array([smooth(t) for t in ts]) + 0.8 * prog
eyes = np.array([tuple(E0.lerp(E1, float(v))) for v in u])
eyes[:, 2] += 0.35 * np.clip(pts[:, 2] - pts[0][2], 0.0, None) * (1.0 - u)   # up with the load while it rises
eyes = blur(eyes, 14)
eyes[0], eyes[-1] = tuple(E0), tuple(E1)
for i, f in enumerate(range(sc.frame_start, sc.frame_end + 1)):
    w = 0.10 + 0.45 * smooth(ts[i]) ** 2                  # from the load to the load and the machine together
    at = Vector(pts[i]).lerp(mid, w)
    cam.location = Vector(eyes[i])
    aim.location = at
    cam.keyframe_insert("location", frame=f)
    aim.keyframe_insert("location", frame=f)
for ob in (cam, aim):
    for fc in ob.animation_data.action.fcurves if hasattr(ob.animation_data.action, "fcurves") else []:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"

# --- render settings (Cycles on the processor; the owner's PC: switch Device to GPU Compute)
r = sc.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
r.image_settings.file_format = "PNG"
r.image_settings.color_depth = "8"
r.use_persistent_data = True
r.filepath = "//frames/frame_####"
r.use_overwrite = False                         # a stopped render goes on where it stopped
r.use_placeholder = False
cy_ = sc.cycles
cy_.device = "CPU"
cy_.samples = SAMPLES
cy_.use_adaptive_sampling = True
cy_.adaptive_threshold = 0.05
cy_.use_denoising = True
cy_.denoiser = "OPENIMAGEDENOISE"
cy_.denoising_input_passes = "RGB_ALBEDO_NORMAL"
cy_.max_bounces, cy_.diffuse_bounces, cy_.glossy_bounces = 4, 2, 2
cy_.transmission_bounces, cy_.volume_bounces = 4, 0
cy_.transparent_max_bounces = 16
cy_.caustics_reflective = cy_.caustics_refractive = False
cy_.sample_clamp_indirect = 10.0
cy_.use_light_tree = True
sc.frame_set(1)

# --- self-contained: pictures packed, paths relative; report drivers that are not simple expressions
bpy.ops.file.pack_all()
bad = []
for idb in list(bpy.data.objects) + list(bpy.data.meshes) + list(bpy.data.shape_keys) + list(bpy.data.node_groups) \
        + list(bpy.data.materials):
    ad = getattr(idb, "animation_data", None)
    for d in (ad.drivers if ad else []):
        if d.driver.type == "SCRIPTED" and not d.driver.is_simple_expression:
            bad.append((idb.name, d.data_path, d.driver.expression))
print("NOT SIMPLE DRIVERS", bad, flush=True)
print("HANDLERS", [h.__name__ for h in bpy.app.handlers.frame_change_pre + bpy.app.handlers.frame_change_post])
bpy.ops.wm.save_as_mainfile(filepath=OUT, relative_remap=True, compress=True)
print("SAVED", OUT, os.path.getsize(OUT) / 1e6, "MB", flush=True)
