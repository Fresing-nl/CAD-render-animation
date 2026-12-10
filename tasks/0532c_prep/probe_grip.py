"""Prep 0532c probe 2: grips on the lay line (prototype) – Ø 100, the top tracks close, the cable through the grips,
Build 10 s. Prints numbers for DESIGN.md."""
import os, sys, json, time, tempfile, math
import numpy as np
import bpy, addon_utils
ROOT = "/home/user/CAD-render-animation"
sys.path.insert(0, ROOT); sys.path.insert(0, ROOT + "/tools")
import fresing_render
from fresing_render.blender import paths, paths_sea, tracks, joints, build, flex, animation
from mathutils import Vector
DIAM = float(os.environ.get("DIAM", "0.10"))
GRIP = os.environ.get("GRIP", "1") == "1"
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
sc.fresing.out_folder = tempfile.mkdtemp()
assert bpy.ops.fresing.import_step(filepath=ROOT + "/tests/data/test_lay.step", quality="draft") == {"FINISHED"}
bpy.context.view_layer.update()
uids = {o.get(build.PROP_UID): o for o in sc.objects if o.get(build.PROP_UID)}
out = paths.set_up_lay_line(sc, sea=True)
cab = out["cable"]
it = paths.find(sc, cab)
print("sea before:", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in paths_sea.numbers(sc, it).items()})
for k in ("1", "2"):
    base = f"TEST.LAY#1/TENSIONER.ASM#{k}/"
    for name, asm in (("bottom", "BOTTOM TRACK.ASM#1/"), ("top", "TOP CARRIAGE.ASM#1/TOP TRACK.ASM#1/")):
        p = base + asm
        wheels = [uids[p + n] for n in ("DRIVE SPROCKET#1", "SUPPORT ROLLER#1", "SUPPORT ROLLER#2", "IDLER SPROCKET#1")]
        tracks.add(sc, wheels, uids[p + "TRACK CHAIN LINK#2"], [uids[p + "TRACK PAD#2"]], name=f"T{k} {name}")
bpy.context.view_layer.update()

def run_face(tr):
    """(points of the gripping run's pad faces – world, the outward unit, the run's unit direction) of a track: the
    straight run whose pads face the other track (the prototype: the run nearest the tensioner's middle line z 4.5)."""
    A, X, Z = tracks.table_of(sc, tr)
    C = np.array(tr.carrier.matrix_world)
    Aw, Xw, Zw = A @ C[:3, :3].T + C[:3, 3], X @ C[:3, :3].T, Z @ C[:3, :3].T
    rows = json.loads(tr.data)
    h = 0.0
    for r in rows:
        if r["kind"] != "rider":
            continue
        ob = bpy.data.objects.get(r["name"])
        L = np.array(r["local"]).reshape(4, 4)
        v = np.array([vv.co[:] for vv in ob.data.vertices])
        h = max(h, float((v @ L[:3, :3].T + L[:3, 3])[:, 2].max()))
        break
    straight = np.linalg.norm(np.diff(Xw, axis=0), axis=1) < 1e-6
    face = Aw + Zw * h
    d = np.abs(face[:, 2] - 4.5)
    sel = np.r_[straight, False] & (d < 0.2)
    f = face[sel]
    u = Xw[sel][0]
    return f, Zw[sel][0], u, h

grips, closes = [], {}
for k in ("1", "2"):
    fb, zb, ub, hb = run_face(tracks.find(sc, f"T{k} bottom"))
    ft, zt, ut, ht = run_face(tracks.find(sc, f"T{k} top"))
    gap = float((ft.mean(axis=0) - fb.mean(axis=0)) @ zb)
    # the overlap of the two runs along the line
    lo = max(fb[:, 0].min(), ft[:, 0].min()); hi = min(fb[:, 0].max(), ft[:, 0].max())
    length = hi - lo
    mid_face = np.array([(lo + hi) / 2, fb[:, 1].mean(), fb[:, 2].mean()])
    print(f"T{k}: pad height {hb*1000:.1f} mm, gap {gap*1000:.2f} mm, gripping length {length*1000:.1f} mm, outward bottom {np.round(zb,3)}, run dir {np.round(ub,3)}")
    closes[k] = gap - DIAM
    carrier = tracks.find(sc, f"T{k} bottom").carrier
    Ci = np.linalg.inv(np.array(carrier.matrix_world))
    grips.append({"carrier": carrier.name, "centre": list(Ci[:3, :3] @ mid_face + Ci[:3, 3]),
                  "axis": list(Ci[:3, :3] @ np.array([-1.0, 0, 0])), "normal": list(Ci[:3, :3] @ zb), "length": length})
# k: SHAPING contacts before each grip (guide sheave + inlet roller = 2; the second tensioner too)
if os.environ.get("NOROLL") == "1":    # a tensioner whose own cable rollers are not in the route
    for i in reversed(range(len(it.contacts))):
        if it.contacts[i].name == "CABLE ROLLER":
            paths.remove_contact(sc, it, i)
            it = paths.find(sc, cab)
it = paths.find(sc, cab)
names = [(c.name, c.kind) for c in it.contacts]
print("contacts", names)
W_before = 1 if os.environ.get("NOROLL") == "1" else sum(1 for c in it.contacts[:2] if c.kind in paths.SHAPING)
for g in grips:
    g["k"] = W_before
# the squeeze joints (made after the tracks, on each top carriage, along -Z = towards the cable)
for k in ("1", "2"):
    car = uids[f"TEST.LAY#1/TENSIONER.ASM#{k}/TOP CARRIAGE.ASM#1"]
    with joints._batch(sc, objs=[car]):
        j = joints.create(sc, "SLIDE", [car], car.matrix_world.translation.copy(), Vector((0, 0, -1)), name=f"T{k} squeeze")
    joints.set_value(joints.find(sc, j.name), closes[k])
    print(f"T{k} squeeze: closes {closes[k]*1000:.1f} mm")
it = paths.find(sc, cab)
t0 = time.time()
it.diameter = DIAM
print("diameter set", round(time.time() - t0, 2), "s")
if GRIP:
    paths.find(sc, cab)[paths.GRIPS_PROTO] = json.dumps(grips)
    t0 = time.time()
    paths.changed(sc, paths.find(sc, cab))
    print("grips on, redraw", round(time.time() - t0, 2), "s")
bpy.context.view_layer.update()
it = paths.find(sc, cab)
print("problem:", repr(it.problem))
r = paths._solve_item(sc, it, paths._rel_now(it, paths._inputs_of(it)[1])[None]) if it.b_kind != "SEA" else None

pts = np.asarray(paths.shape_now(sc, it), float)

def at_x(x):
    i = np.argsort(np.abs(pts[:, 0] - x))[:2]
    a, b = pts[i[0]], pts[i[1]]
    t = (x - a[0]) / (b[0] - a[0]) if b[0] != a[0] else 0.0
    return a + t * (b - a)
for k, xm in (("1", 12.8), ("2", 9.0)):
    zs = [at_x(x)[2] * 1000 for x in (xm - 0.6, xm - 0.3, xm, xm + 0.3, xm + 0.6)]
    print(f"T{k}: cable middle z over the grip {np.round(zs, 2)} (want {(4.44 + DIAM/2)*1000:.1f}); rollers at {xm-1.4:.1f}/{xm+1.4:.1f}: {at_x(xm-1.4)[2]*1000:.2f} {at_x(xm+1.4)[2]*1000:.2f}")
def pad_faces(k, which):
    dg = bpy.context.evaluated_depsgraph_get(); zs = []
    for u, o in uids.items():
        if u.startswith(f"TEST.LAY#1/TENSIONER.ASM#{k}/") and "TRACK PAD" in u and (("TOP CARRIAGE" in u) == (which == "top")):
            e = o.evaluated_get(dg); me = e.to_mesh(); w = np.array(e.matrix_world)
            v = np.array([vv.co[:] for vv in me.vertices]) @ w[:3, :3].T + w[:3, 3]; e.to_mesh_clear()
            zs.append((v[:, 2].min(), v[:, 2].max()))
    zs = np.array(zs)
    return zs[np.abs(zs[:, 0 if which == "top" else 1] - 4.5) < 0.2]
for k in ("1", "2"):
    b, t = pad_faces(k, "bottom"), pad_faces(k, "top")
    print(f"T{k}: pads bottom face {b[:,1].max()*1000:.2f}, top face {t[:,0].min()*1000:.2f} -> gap {(t[:,0].min()-b[:,1].max())*1000:.2f} mm (Ø {DIAM*1000:.0f})")
nums = paths_sea.numbers(sc, it) if hasattr(paths_sea, "numbers") else None
print("sea after:", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in nums.items()})
# Build 10 s
sc.fresing.animations_index = len(sc.fresing.animations) - 1
t0 = time.time()
notes = animation.bake(sc, sc.fresing.animations[out["animation"]]).get("warnings")
print("Build", round(time.time() - t0, 2), "s", (notes or [])[:4] if isinstance(notes, list) else "")
for f in (1, 126, 251):
    sc.frame_set(f)
    pts = np.asarray(paths.shape_now(sc, paths.find(sc, cab)), float)
    zs = [at_x(x)[2] * 1000 for x in (12.2, 12.8, 13.4, 8.4, 9.0, 9.6)]
    print(f"frame {f}: cable middle over grips {np.round(zs, 2)}")
sc.frame_set(1)
pts = np.asarray(paths.shape_now(sc, paths.find(sc, cab)), float)
for xe in (13.299, 9.499):
    i = int(np.argmin(np.abs(pts[:, 0] - xe)))
    a = pts[i] - pts[i - 1]; b = pts[i + 1] - pts[i]
    ang = lambda v: math.degrees(math.atan2(v[2], -v[0]))
    print(f"at x {pts[i,0]:.3f}: in {ang(a):.2f}°, out {ang(b):.2f}°, kink {abs(ang(a)-ang(b)):.2f}°")
