"""Study 0636 prototype: a converted real place (``place.dump``) as a Blender scene, built from the outdoor
prototype's own pieces (study 0571, ``tasks/0571/outdoor_proto``): its terrain grid with paint and scatter
attributes, its ground / road / water materials, its scatter node group and tree shapes. New here: several water
levels, many roads in one mesh, every building of the map in one mesh, the far ring to the horizon.

Run with the repository's Python that has ``bpy``:
    ~/venv/bin/python scene_real.py <place.pkl> <out folder> [--shots top,cam] [--w 1280 --h 720 --samples 48]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import pickle
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "0571", "outdoor_proto"))
import scene as S0      # noqa: E402
import terrain as TR    # noqa: E402

WALLS = {"HALL": [(0.62, 0.65, 0.68), (0.78, 0.78, 0.74), (0.30, 0.38, 0.46), (0.50, 0.52, 0.50), (0.72, 0.70, 0.62)],
         "HOUSE": [(0.42, 0.22, 0.16), (0.50, 0.28, 0.20), (0.80, 0.78, 0.72), (0.45, 0.42, 0.38), (0.60, 0.50, 0.40)],
         "SHED": [(0.35, 0.30, 0.25), (0.45, 0.45, 0.42), (0.25, 0.30, 0.25)]}
ROOFS = {"FLAT": [(0.22, 0.22, 0.23), (0.30, 0.30, 0.30), (0.40, 0.40, 0.38)],
         "GABLED": [(0.16, 0.17, 0.19), (0.28, 0.14, 0.10), (0.22, 0.22, 0.22)]}

# (camera place, look-at point, lens) in scene metres; "top" is made from the area's size
SHOTS = {
    "quay": {"cam": ((130.0, -190.0, 30.0), (-150.0, 160.0, 0.0), 30.0)},
    "estate": {"cam": ((-380.0, -420.0, 95.0), (0.0, 40.0, 0.0), 30.0)},
    "lake": {"cam": ((-330.0, -100.0, -43.0), (150.0, 80.0, -15.0), 26.0)},
}


def building_material():
    def build(t, m):
        col = t.n("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="fr_colour").outputs["Color"]
        win = t.n("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="fr_win").outputs["Fac"]
        sep = t.n("ShaderNodeSeparateXYZ", {0: t.n("ShaderNodeUVMap", uv_map="UVMap").outputs[0]})
        u, v = sep.outputs[0], sep.outputs[1]
        fu = S0._math(t, "FRACT", S0._math(t, "DIVIDE", u, 3.2))
        fv = S0._math(t, "FRACT", S0._math(t, "DIVIDE", S0._math(t, "SUBTRACT", v, 0.9), 3.0))
        a = S0._math(t, "MULTIPLY", S0._math(t, "GREATER_THAN", fu, 0.25), S0._math(t, "LESS_THAN", fu, 0.75))
        a = S0._math(t, "MULTIPLY", a, S0._math(t, "LESS_THAN", fv, 0.5))
        a = S0._math(t, "MULTIPLY", a, S0._math(t, "GREATER_THAN", v, 0.9))
        a = S0._math(t, "MULTIPLY", a, win)
        co = S0._coords(t)
        tone = S0._maprange(t, S0._noise(t, co, 0.6, 3), 0.3, 0.7, 0.8, 1.1)
        base = t.n("ShaderNodeVectorMath", {0: col, "Scale": tone}, operation="SCALE").outputs[0]
        c = S0._mix(t, a, base, S0.srgb(0.03, 0.04, 0.05))
        S0.principled(t, c, S0._mix(t, a, 0.7, 0.06, "FLOAT"))
    return S0.mat("FR real buildings", build)


def ring_material():
    """The far ring: its colour is a point attribute; it fades into the sky's haze with distance from the camera."""
    def build(t, m):
        col = t.n("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="fr_col").outputs["Color"]
        wat = t.n("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="fr_wat").outputs["Fac"]
        dist = t.n("ShaderNodeCameraData").outputs["View Distance"]
        haze = S0._math(t, "SUBTRACT", 1.0, S0._math(t, "POWER", 2.718, S0._math(t, "DIVIDE", dist, -22000.0)))
        tone = S0._maprange(t, S0._noise(t, S0._coords(t), 0.01, 5), 0.3, 0.7, 0.8, 1.15)
        base = t.n("ShaderNodeVectorMath", {0: col, "Scale": tone}, operation="SCALE").outputs[0]
        c = S0._mix(t, haze, base, S0.srgb(0.62, 0.70, 0.80))
        S0.principled(t, c, S0._mix(t, wat, 0.9, 0.08, "FLOAT"))
    return S0.mat("FR far ring", build)


def photo_material(path: str, reach: float, name: str):
    """A photo from above laid on the ground: the picture covers -reach … +reach, north up; it fades into the haze."""
    def build(t, m):
        uv = t.n("ShaderNodeVectorMath", {0: S0._coords(t), 1: (reach, reach, 0.0)}, operation="ADD").outputs[0]
        uv = t.n("ShaderNodeVectorMath", {0: uv, "Scale": 0.5 / reach}, operation="SCALE").outputs[0]
        tex = t.n("ShaderNodeTexImage", {"Vector": uv}, image=bpy.data.images.load(path, check_existing=True),
                  interpolation="Cubic", extension="EXTEND")
        col = t.n("ShaderNodeVectorMath", {0: tex.outputs["Color"], "Scale": 1.25}, operation="SCALE").outputs[0]
        dist = t.n("ShaderNodeCameraData").outputs["View Distance"]
        haze = S0._math(t, "SUBTRACT", 1.0, S0._math(t, "POWER", 2.718, S0._math(t, "DIVIDE", dist, -22000.0)))
        S0.principled(t, S0._mix(t, haze, col, S0.srgb(0.62, 0.70, 0.80)), 0.9)
    return S0.mat(name, build)


def quad_grid(n_r, n_c, keep=None):
    i = np.arange(n_r - 1)[:, None] * n_c + np.arange(n_c - 1)[None, :]
    F = np.stack([i.ravel(), i.ravel() + 1, i.ravel() + n_c + 1, i.ravel() + n_c], 1)
    return F if keep is None else F[keep.ravel()]


def compact(V, F, attrs):
    used = np.zeros(len(V), bool)
    used[F.ravel()] = True
    idx = np.cumsum(used) - 1
    return V[used], idx[F], {k: a.reshape(len(used), -1)[used] for k, a in attrs.items()}


def colour_attr(me, name, rgb, domain="POINT"):
    at = me.attributes.new(name, "FLOAT_COLOR", domain)
    at.data.foreach_set("color", np.column_stack([rgb, np.ones(len(rgb))]).astype(np.float32).ravel())


def buildings_mesh(D):
    rng = np.random.default_rng(7)
    V, F, UV, COL, WIN = [], [], [], [], []
    nv = 0
    for b in D["buildings"]:
        wall = S0.srgb(*WALLS[b["kind"]][rng.integers(len(WALLS[b["kind"]]))])[:3]
        roof = S0.srgb(*ROOFS[b["roof"]][rng.integers(len(ROOFS[b["roof"]]))])[:3]
        office = b["kind"] == "HALL" and b["height"] >= 11.0 and b["area"] < 3000.0
        win = 1.0 if b["kind"] == "HOUSE" or office else 0.0
        for ring, z in b["roofs"]:
            k = len(ring)
            V.append(np.column_stack([ring, z]))                       # the roof's corners
            V.append(np.column_stack([ring, np.full(k, b["base"] - 0.3)]))
            F.append(tuple(range(nv, nv + k)))
            UV.append(ring)
            COL.append(roof); WIN.append(0.0)
            seg = np.hypot(*(np.roll(ring, -1, 0) - ring).T)
            for i in range(k):
                j = (i + 1) % k
                if z[i] - b["base"] > b["height"] - 0.01 and z[j] - b["base"] > b["height"] - 0.01 and b["roof"] != "FLAT":
                    continue                                           # the cut along the ridge: no wall there
                F.append((nv + k + i, nv + k + j, nv + j, nv + i))
                UV.append(np.array([(0, 0), (seg[i], 0), (seg[i], z[j] - b["base"]), (0, z[i] - b["base"])]))
                COL.append(wall); WIN.append(win)
            nv += 2 * k
    if not V:
        return None
    me = bpy.data.meshes.new("FR real buildings")
    me.from_pydata(np.vstack(V), [], F)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.vstack(UV).astype(np.float32).ravel())
    colour_attr(me, "fr_colour", np.array(COL), "FACE")
    me.attributes.new("fr_win", "FLOAT", "FACE").data.foreach_set("value", np.array(WIN, np.float32))
    me.materials.append(building_material())
    return me


def roads_mesh(D):
    V, F, UV, nv = [], [], [], 0
    for r in D["roads"]:
        if not r["ribbon"] or r["tunnel"] or len(r["line"]) < 3:
            continue
        v, f, uv, _, _ = TR.ribbon(r["line"], r["width"], lift=0.04 + 0.004 * r["width"])
        V.append(v); F.append(f + nv); UV.append(uv)
        nv += len(v)
    if not V:
        return None
    me = S0.grid_mesh("FR real roads", np.vstack(V), np.vstack(F), {}, np.vstack(UV))
    me.materials.append(S0.road_material())
    return me


def build(D, grass=True, trees=True, ring=True, tm=None, photo=None, photo_on="ring"):
    tm = {} if tm is None else tm
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S0._MATS.clear()
    half, step, h = D["half"], D["step"], D["h"]
    n = h.shape[0]
    xs = np.linspace(-half, half, n)
    X, Y = np.meshgrid(xs, xs)
    V = np.stack([X.ravel(), Y.ravel(), h.ravel()], 1)
    attrs = {S0.LAYER_ATTR + k: a for k, a in D["layers"].items() if a.max() > 0.01}
    for kind, a in D["scatter"].items():
        attrs[S0.SCATTER_ATTR + kind] = a
    me = S0.grid_mesh("FR terrain", V, quad_grid(n, n), attrs, V[:, :2])
    used = [k for k in TR.LAYERS if (S0.LAYER_ATTR + k) in attrs]
    if "grass" in used:
        used.remove("grass"); used.insert(0, "grass")
    me.materials.append(photo_material(photo, 5000.0, "FR photo ground") if photo and photo_on == "all"
                        else S0.ground_material(used))
    terrain = S0.new_ob("FR terrain", me)
    tm["terrain"] = time.time() - t0
    t = time.time()
    wz = D["water_z"]
    ok = np.isfinite(wz)
    keep = ok[:-1, :-1] & ok[1:, :-1] & ok[:-1, 1:] & ok[1:, 1:]
    if keep.any():
        Vw, Fw, aw = compact(np.stack([X.ravel(), Y.ravel(), np.nan_to_num(wz).ravel()], 1), quad_grid(n, n, keep),
                             {"fr_depth": np.clip(np.nan_to_num(wz) - h, 0, None).ravel()})
        wme = S0.grid_mesh("FR water", Vw, Fw, {"fr_depth": aw["fr_depth"].ravel()})
        wme.materials.append(S0.water_material())
        S0.new_ob("FR water", wme)
    sv, sf, nv = [], [], 0
    for s in D["streams"]:
        line = s["line"][:, :2]
        if len(line) < 3:
            continue
        seg = np.hypot(*np.diff(line, axis=0).T)
        tt = np.concatenate([[0], np.cumsum(seg)])
        q = np.linspace(0, tt[-1], max(3, int(tt[-1] / 2.0)))
        line = np.column_stack([np.interp(q, tt, line[:, 0]), np.interp(q, tt, line[:, 1])])
        fx, fy = (line[:, 0] + half) / step, (line[:, 1] + half) / step
        z = h[np.clip(np.round(fy).astype(int), 0, n - 1), np.clip(np.round(fx).astype(int), 0, n - 1)]
        v, f, _, _, _ = TR.ribbon(np.column_stack([line, z]), s["width"], lift=0.05)
        sv.append(v); sf.append(f + nv); nv += len(v)
    if sv:
        sme = S0.grid_mesh("FR streams", np.vstack(sv), np.vstack(sf), {"fr_depth": np.full(nv, 0.3)})
        sme.materials.append(S0.water_material())
        S0.new_ob("FR streams", sme)
    tm["water"] = time.time() - t
    t = time.time()
    rme = roads_mesh(D)
    if rme:
        S0.new_ob("FR real roads", rme)
    tm["roads"] = time.time() - t
    t = time.time()
    bme = buildings_mesh(D)
    if bme:
        S0.new_ob("FR real buildings", bme)
    if D["tanks"]:
        from shapes import MeshBuf
        buf = MeshBuf()
        for k in D["tanks"]:
            a = np.linspace(0, 2 * math.pi, 33)[:-1]
            fx, fy = (k["x"] + half) / step, (k["y"] + half) / step
            z0 = float(h[int(np.clip(fy, 0, n - 1)), int(np.clip(fx, 0, n - 1))]) - 0.3
            circ = np.column_stack([k["x"] + k["r"] * np.cos(a), k["y"] + k["r"] * np.sin(a)])
            P = np.vstack([np.column_stack([circ, np.full(32, z0)]), np.column_stack([circ, np.full(32, z0 + k["height"])])])
            buf.add(P, [(i, (i + 1) % 32, 32 + (i + 1) % 32, 32 + i) for i in range(32)] + [tuple(range(32, 64))], "facade")
        ob = S0.new_ob("FR tanks", S0.mesh_from("tanks", buf, S0.scene_mats()))
        ob["fr_colour"] = (0.82, 0.82, 0.80)
    tm["buildings"] = time.time() - t
    t = time.time()
    if ring:
        for k, R in enumerate(D["rings"]):
            z, m = R["z"].astype(float), R["z"].shape[0]
            rx = np.linspace(-R["reach"], R["reach"], m)
            RX, RY = np.meshgrid(rx, rx)
            inner = half if k == 0 else D["rings"][k - 1]["reach"]
            inside = (np.abs(RX) < inner - R["step"]) & (np.abs(RY) < inner - R["step"])
            keep = ~(inside[:-1, :-1] & inside[1:, :-1] & inside[:-1, 1:] & inside[1:, 1:])
            # where the ring meets the finer ground inside it, it takes that ground's own edge heights (a little lower)
            fine = h if k == 0 else D["rings"][k - 1]["z"]
            band = (np.abs(RX) < inner + R["step"]) & (np.abs(RY) < inner + R["step"])
            fi = np.clip((RY[band] + inner) / (2 * inner) * (fine.shape[0] - 1), 0, fine.shape[0] - 1).round().astype(int)
            fj = np.clip((RX[band] + inner) / (2 * inner) * (fine.shape[1] - 1), 0, fine.shape[1] - 1).round().astype(int)
            z[band] = fine[fi, fj] - 0.4 * (k + 1)
            Vr, Fr, ar = compact(np.stack([RX.ravel(), RY.ravel(), z.ravel()], 1), quad_grid(m, m, keep),
                                 {"c": R["rgb"].reshape(-1, 3), "w": R["water"].astype(np.float32).ravel()})
            mr = S0.grid_mesh(f"FR far ring {k}", Vr, Fr, {"fr_wat": ar["w"].ravel()})
            colour_attr(mr, "fr_col", np.where(ar["c"] > 0.04045, ((ar["c"] + 0.055) / 1.055) ** 2.4, ar["c"] / 12.92))
            mr.materials.append(photo_material(photo, 5000.0, "FR photo ring") if photo and R["reach"] <= 5000.0
                                else ring_material())
            S0.new_ob(f"FR far ring {k}", mr)
    tm["ring"] = time.time() - t
    cam = S0.camera("FR camera", (0, -half, 60), (0, 0, 0))
    cam.data.clip_end = 80000.0
    t = time.time()
    kinds = [k for k in (("tree", "conifer", "bush", "rock") if trees else ()) if D["scatter"].get(
        S0.SCATTER[k].get("attr", k), np.zeros(1)).max() > 0.01]
    if grass:
        kinds.append("grass")
    if kinds:
        S0.add_scatter(terrain, S0.make_sources(), cam, kinds=kinds)
    tm["scatter"] = time.time() - t
    tm["build_total"] = time.time() - t0
    return terrain, cam


def stats():
    dg = bpy.context.evaluated_depsgraph_get()
    tris = inst = 0
    for oi in dg.object_instances:
        ob = oi.object
        if ob.type == "MESH" and ob.data and len(ob.data.polygons):
            me = ob.data
            me.calc_loop_triangles()
            tris += len(me.loop_triangles)
            inst += bool(oi.is_instance)
    own = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("FR ")
              and not o.name.startswith("FR scatter"))
    return dict(triangles_drawn=int(tris), instances=int(inst), faces_made=int(own), objects=len(bpy.data.objects))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("pkl")
    ap.add_argument("out")
    ap.add_argument("--shots", default="top,cam")
    ap.add_argument("--w", type=int, default=1280)
    ap.add_argument("--h", type=int, default=720)
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--sun", default="38,215", help="elevation, compass direction the sun stands in (degrees)")
    ap.add_argument("--no-grass", action="store_true")
    ap.add_argument("--no-ring", action="store_true")
    ap.add_argument("--save", action="store_true")
    ap.add_argument("--cam", default="", help="x,y,z,tx,ty,tz,lens instead of the place's own camera")
    ap.add_argument("--tag", default="")
    ap.add_argument("--photo", default="", help="a north-up picture of the 10 km square round the place")
    ap.add_argument("--photo-on", default="ring", choices=("ring", "all"))
    ap.add_argument("--exposure", type=float, default=-0.8)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    with open(a.pkl, "rb") as fh:
        D = pickle.load(fh)
    tm = {"rss_start_mb": S0.rss_mb()}
    _, cam = build(D, grass=not a.no_grass and a.photo_on != "all", ring=not a.no_ring, tm=tm, photo=a.photo or None,
                   photo_on=a.photo_on)
    sc = bpy.context.scene
    el, az = (float(v) for v in a.sun.split(","))
    S0.setup_render(sc, a.w, a.h, a.samples, sun=(el, 180.0 - az))      # its angle runs from south towards east
    key, half = D["key"], D["half"]
    sc.view_settings.exposure = a.exposure
    for shot in [s for s in a.shots.split(",") if s]:
        if shot == "top":
            sc.render.resolution_x = sc.render.resolution_y = a.h
            S0.camera("FR camera", (0, 0, 2.6 * half / (36.0 / 50.0) / 2 + 200), (0, 0.001, 0), 50.0)
            cam.data.lens = 50.0
            cam.location.z = 2 * half * 50.0 / 36.0 * 1.02 + float(D["h"].max())
        else:
            sc.render.resolution_x, sc.render.resolution_y = a.w, a.h
            loc, tgt, lens = SHOTS[key][shot] if not a.cam else (tuple(map(float, a.cam.split(",")[:3])), tuple(
                map(float, a.cam.split(",")[3:6])), float(a.cam.split(",")[6]))
            gz = float(D["h"][int((loc[1] + half) / D["step"]) % D["h"].shape[0],
                             int((loc[0] + half) / D["step"]) % D["h"].shape[0]])
            S0.camera("FR camera", (loc[0], loc[1], max(loc[2], gz + 1.7)), tgt, lens)
        cam.data.clip_end = 80000.0
        for ob in bpy.data.objects:                      # the scatter culls by the camera: give it the new view
            for mod in ob.modifiers:
                if mod.type == "NODES" and mod.node_group and mod.node_group.name == S0.GN_NAME:
                    tx, ty = S0.camera_tans(cam)
                    S0.set_input(mod, "Tan x", tx); S0.set_input(mod, "Tan y", ty)
        bpy.context.view_layer.update()
        S0.render(os.path.join(a.out, f"{key}{a.tag}_{shot}.jpg"), tm, shot)
        tm[shot + "_stats"] = stats()
    tm["rss_end_mb"], tm["rss_peak_mb"] = S0.rss_mb(), S0.peak_mb()
    if a.save:
        t = time.time()
        p = os.path.join(a.out, f"{key}{a.tag}.blend")
        bpy.ops.wm.save_as_mainfile(filepath=p, compress=True)
        tm["save_s"], tm["blend_mb"] = time.time() - t, os.path.getsize(p) / 1e6
    if not a.shots:
        bpy.context.view_layer.update()
        tm["stats"] = stats()
    with open(os.path.join(a.out, f"{key}{a.tag}_scene.json"), "w") as fh:
        json.dump({k: (round(v, 2) if isinstance(v, float) else v) for k, v in tm.items()}, fh, indent=1)
    print(json.dumps({k: v for k, v in tm.items() if not k.endswith(("_stats", "_mem", "_first"))}, default=str))


if __name__ == "__main__":
    main()
