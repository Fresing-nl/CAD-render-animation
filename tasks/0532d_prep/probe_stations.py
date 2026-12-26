"""Prep 0532d probe 1: the lay line today – bends and tensions station by station over the 10 s lay, the curvature of
the drawn cable as a cross-check, the cut-away against a camera (n6), timings. Prints JSON lines for DESIGN.md.

    ~/venv/bin/python tasks/0532d_prep/probe_stations.py            (DIAM=0.12 default; CAM=view|side|low)
"""
import os, sys, json, time, tempfile, math
import numpy as np
import bpy, addon_utils
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT); sys.path.insert(0, ROOT + "/tools")
import fresing_render
from fresing_render.blender import paths, paths_sea, spool, build, flex, animation, surroundings
from fresing_render.core import spool as S, catenary as C
DIAM = float(os.environ.get("DIAM", "0.12"))
OUT = {}
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
sc.fresing.out_folder = tempfile.mkdtemp()
assert bpy.ops.fresing.import_step(filepath=ROOT + "/tests/data/test_lay.step", quality="draft") == {"FINISHED"}
bpy.context.view_layer.update()
t = time.perf_counter()
made = paths.set_up_lay_line(sc, sea=True)
OUT["set_up_s"] = round(time.perf_counter() - t, 2)
it = paths.find(sc, made["cable"])
if abs(DIAM - 0.12) > 1e-9:
    it.diameter = DIAM
OUT["notes"] = made["notes"]
OUT["problem_before_build"] = it.problem
t = time.perf_counter()
r = animation.bake(sc, sc.fresing.animations[made["animation"]])
OUT["build_s"] = round(time.perf_counter() - t, 2)
OUT["build_warnings"] = r.get("warnings", [])
it = paths.find(sc, made["cable"])
slots = paths._inputs_of(it)[1]
rel, first = paths._stored_places(sc, it, slots)
t = time.perf_counter()
res = paths._solve_item(sc, it, rel, first=first)
OUT["solve_all_frames_s"] = round(time.perf_counter() - t, 3)
sea = paths_sea._STATE["sea"][paths._k(sc, it)]
F = len(res["ok"])
wheels = paths._wheels(it)
part_m = np.array(paths._world(it.part))
scale = res["scale"]

# ---- the wheels: radius, how far round, where (world z of the arc's middle)
rows = []
for i, c in enumerate(wheels):
    lo, n = int(res["first"][i]), int(res["counts"][i])
    mid = res["points"][:, lo + n // 2] * scale            # (F, 3) cable-part coordinates
    zw = (mid @ part_m[:3, :3].T + part_m[:3, 3])[:, 2]
    w = np.degrees(res["wrap"][:, i])
    rows.append({"name": c.name, "kind": c.kind, "r": round(paths.radius_of(it, c), 4),
                 "wrap_deg": [round(float(w.min()), 2), round(float(w.max()), 2)],
                 "z_mid": [round(float(zw.min()), 3), round(float(zw.max()), 3)],
                 "lifted_frames": int(np.asarray(res["lifted"])[:, i].sum()) if "lifted" in res else None})
OUT["wheels"] = rows

# ---- the carousel: the wound path's layer radii (its inner turn = the tightest bend on it)
sp = spool.find(sc, made["spools"][0])
path = spool.path_of(sc, sp)
kc = S._curvature(path, np.arange(len(path.L0)))
Rp = 1.0 / np.maximum(kc, 1e-12)
on = float(sp.on_spool)
wound = path.L0 < on                                   # the pieces still on the carousel now
kinds = np.asarray(path.kind)
by_kind = {str(k): round(float(Rp[(kinds == k) & wound].min()), 4) for k in set(kinds[wound].tolist())}
j = int(np.argmin(np.where(wound, Rp, np.inf)))
OUT["carousel"] = {"ring_radii": S.ring_radii(path.spool), "pieces": int(len(Rp)), "on_spool": round(on, 2),
                   "layer": int(sp.layer), "tightest_on": round(float(Rp[j]), 4), "at_L": round(float(path.L0[j]), 2),
                   "kind": str(kinds[j]), "layer_of": int(path.layer[j]), "by_kind": by_kind,
                   "inner_turn_r": round(float(Rp[(kinds != "CLIMB") & wound].min()), 4)}

# ---- the sea: catenary radius at the touch-down (a), tensions, hang-off height
OUT["sea"] = {k: [round(float(np.min(sea[k])), 3), round(float(np.max(sea[k])), 3)]
              for k in ("a", "top", "bottom", "layback", "h", "suspended")}
OUT["min_bend"] = paths_sea.min_bend(it)
OUT["weights"] = {"wet": paths_sea.weight(it), "dry": paths_sea.weight(it) + 1025.0 * math.pi * DIAM ** 2 / 4}

# ---- cross-check: the radius of curvature of the drawn cable, from three points 0.5 m apart along it
def tight_along(pts, s, step=0.5):
    out = []
    for k in range(0, len(pts), max(1, len(pts) // 6)):
        p, ss = pts[k] * scale, s[k] * scale
        good = np.r_[True, np.diff(ss) > 1e-6]
        p, ss = p[good], ss[good]
        q = np.linspace(ss[0] + step, ss[-1] - step, int((ss[-1] - ss[0]) / 0.05))
        a = np.stack([np.interp(q - step, ss, p[:, d]) for d in range(3)], 1)
        b = np.stack([np.interp(q, ss, p[:, d]) for d in range(3)], 1)
        c = np.stack([np.interp(q + step, ss, p[:, d]) for d in range(3)], 1)
        ab, bc, ca = (np.linalg.norm(x, axis=1) for x in (b - a, c - b, a - c))
        area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
        R = ab * bc * ca / np.maximum(4 * area, 1e-12)
        j = int(np.argmin(R))
        out.append({"frame": first + k, "R_min": round(float(R[j]), 3), "s": round(float(q[j]), 2),
                    "z": round(float((b[j] @ part_m[:3, :3].T + part_m[:3, 3])[2]), 2)})
    return out
OUT["drawn_curvature"] = tight_along(res["points"], res["s"])

# ---- the cut-away and a camera (n6): is the hanging cable seen through the cut, or behind the sea outside it?
sc.fresing.sea_cutaway = True
box = paths_sea.cut_box(sc)              # (what the Sea surroundings take when "Place it by the cable" is on)
OUT["box"] = box
wl = paths_sea.waterline(sc) or 0.0
def seen(cam_loc, P, box):
    """For each point under water: does the line from the camera to it cross the waterline inside the box?"""
    o, u = np.array(box["origin"]), np.array(box["dir"]); v = np.array([-u[1], u[0]])
    out = []
    for p in P:
        if p[2] >= wl:
            out.append(True); continue
        tq = (cam_loc[2] - wl) / (cam_loc[2] - p[2])
        q = cam_loc + tq * (p - cam_loc)
        d = q[:2] - o
        out.append(bool(0.0 <= d @ u <= box["length"] and abs(d @ v) <= box["width"] / 2))
    return np.array(out)
sc.frame_set(sc.frame_start)
line = paths.shape_now(sc, it)
under = line[line[:, 2] < wl]
m = paths_sea.view_matrix(sc, it)
cams = {"view_matrix": np.array(m.translation)}
T, tdp = paths_sea.tdp_world(sc, it)
u = np.array(it.sea_dir, float); u[2] = 0; u /= np.linalg.norm(u); side = np.cross([0, 0, 1.0], u)
mid = 0.5 * (T + tdp)
cams["side_40m_up15"] = mid + side * 40.0 + np.array([0, 0, 15.0 - mid[2]])
cams["aft_side_up8"] = tdp + u * 25.0 + side * 25.0 + np.array([0, 0, 8.0 - tdp[2]])
OUT["seen"] = {}
for k, loc in cams.items():
    s_ = seen(loc, under, box)
    OUT["seen"][k] = {"cam": [round(float(x), 1) for x in loc], "under_water_points": int(len(under)),
                      "seen_share": round(float(s_.mean()), 3), "tdp_seen": bool(seen(loc, [tdp], box)[0])}
OUT["T"], OUT["tdp"] = [round(float(x), 2) for x in T], [round(float(x), 2) for x in tdp]
print("RESULT " + json.dumps(OUT, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
