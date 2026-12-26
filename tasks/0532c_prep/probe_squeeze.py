"""Probe: test_lay with the cable drawn (0532b) + the four tensioner tracks; where the cable runs against the pads."""
import os, sys, json, time, tempfile
import numpy as np
import bpy, addon_utils
ROOT = "/home/user/CAD-render-animation"
sys.path.insert(0, ROOT); sys.path.insert(0, ROOT + "/tools")
import fresing_render
from fresing_render.blender import paths, tracks, joints, build, flex
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
sc.fresing.out_folder = tempfile.mkdtemp()
assert bpy.ops.fresing.import_step(filepath=ROOT + "/tests/data/test_lay.step", quality="draft") == {"FINISHED"}
bpy.context.view_layer.update()
uids = {o.get(build.PROP_UID): o for o in sc.objects if o.get(build.PROP_UID)}
tens = sorted({u.split("/TENSIONER.ASM#")[1].split("/")[0] for u in uids if "/TENSIONER.ASM#" in u})
print("tensioners", tens)
t0 = time.time()
out = paths.set_up_lay_line(sc, sea=False)
print("lay line", round(time.time() - t0, 2), "s", out["notes"][:3])
it = paths.find(sc, out["cable"])
print("contacts:", [(c.name, c.kind, round(c.wrap * 57.3, 2)) for c in it.contacts])
for k in tens:
    base = f"TEST.LAY#1/TENSIONER.ASM#{k}/"
    for name, asm in (("bottom", "BOTTOM TRACK.ASM#1/"), ("top", "TOP CARRIAGE.ASM#1/TOP TRACK.ASM#1/")):
        p = base + asm
        wheels = [uids[p + "DRIVE SPROCKET#1"], uids[p + "SUPPORT ROLLER#1"], uids[p + "SUPPORT ROLLER#2"], uids[p + "IDLER SPROCKET#1"]]
        t0 = time.time()
        tr = tracks.add(sc, wheels, uids[p + "TRACK CHAIN LINK#2"], [uids[p + "TRACK PAD#2"]], name=f"T{k} {name}")
        print(tr.name, round(time.time() - t0, 2), "s joint", tr.joint, "flip", tr.flip, tr.notes.replace("\n", " | ")[:200])
bpy.context.view_layer.update()
pts = paths.shape_now(sc, it)
pts = np.asarray(pts, float)
print("cable points", pts.shape)
# where the cable's middle passes each tensioner's middle x (world, m)
for k, xm in zip(tens, (12.8, 9.0)):
    for x in (xm - 0.6, xm, xm + 0.6, xm - 1.4, xm + 1.4):
        i = np.argmin(abs(pts[:, 0] - x))
        print(f"T{k} x {x:.2f}: cable middle z {pts[i,2]*1000:.2f} y {pts[i,1]*1000:.2f}")
# pad faces: the pads' world z extremes on the gripping runs at the CAD pose (pads near the cable)
for o in sc.objects:
    nm = o.get(build.PROP_NAME, "")
    if nm == "TRACK PAD" and o.type == "MESH":
        pass
def pad_faces(k, which):
    zs = []
    for u, o in uids.items():
        if u.startswith(f"TEST.LAY#1/TENSIONER.ASM#{k}/") and "TRACK PAD" in u and (("TOP CARRIAGE" in u) == (which == "top")):
            w = np.array(o.matrix_world); v = np.array([w @ np.r_[vv.co[:], 1.0] for vv in o.data.vertices])[:, :3]
            zs.append((v[:, 2].min(), v[:, 2].max(), v[:, 0].mean()))
    zs = np.array(zs)
    near = zs[np.abs(zs[:, 0 if which == "top" else 1] - 4.5) < 0.2]
    return near
for k in tens:
    b, t = pad_faces(k, "bottom"), pad_faces(k, "top")
    print(f"T{k}: bottom pad faces z {b[:,1].max()*1000:.1f} ({len(b)} pads), top pad faces z {t[:,0].min()*1000:.1f} ({len(t)}), x {b[:,2].min():.2f}..{b[:,2].max():.2f}")
print("joints:", [(j.name, j.kind) for j in sc.fresing.joints])

# --- squeeze joint made AFTER the tracks: does the top track follow it?
from mathutils import Vector
def ev_minz(o):
    dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg); me = e.to_mesh()
    w = np.array(e.matrix_world); v = np.array([vv.co[:] for vv in me.vertices]); e.to_mesh_clear()
    return float((v @ w[:3, :3].T + w[:3, 3])[:, 2].min())
car = uids["TEST.LAY#1/TENSIONER.ASM#1/TOP CARRIAGE.ASM#1"]
tr = tracks.find(sc, "T1 top")
pad = uids["TEST.LAY#1/TENSIONER.ASM#1/TOP CARRIAGE.ASM#1/TOP TRACK.ASM#1/TRACK PAD#2"]
c0 = np.array(tr.carrier.matrix_world)[:3, 3].copy(); z0 = ev_minz(pad)
t0 = time.time()
with joints._batch(sc, objs=[car]):
    j = joints.create(sc, "SLIDE", [car], car.matrix_world.translation.copy(), Vector((0, 0, -1)), name="T1 squeeze")
jn = j.name
print("squeeze joint made in", round(time.time() - t0, 2), "s")
joints.set_value(joints.find(sc, jn), 0.03)
bpy.context.view_layer.update(); bpy.context.view_layer.update()
c1 = np.array(tr.carrier.matrix_world)[:3, 3]; z1 = ev_minz(pad)
print("carrier moved (mm)", np.round((c1 - c0) * 1000, 2), "pad #2 min z moved (mm)", round((z1 - z0) * 1000, 2))
# links on loop?
lk = [uids[u] for u in uids if u.startswith("TEST.LAY#1/TENSIONER.ASM#1/TOP CARRIAGE.ASM#1/TOP TRACK.ASM#1/TRACK CHAIN LINK")]
hw = [tracks.hinge_world(sc, tr, o) for o in lk[:6]]
print("hinges off loop (mm)", np.round(np.array(tracks.off_loop(sc, tr, [h[0] for h in hw])) * 1000, 3))
