"""Task 0603: the pictures – the six scenes of study 0504 from the same cameras, with the slings of
``core/lifting_shapes.sling_round_part`` and the app's sling looks. Run in the real Blender 5.2.3:

    ~/blender-5.2.3/blender-5.2.3-linux-x64/blender -b --factory-startup --python tasks/0603/scenes.py -- <out dir>
        [a b c d e f g] [--small] [--eevee] [--far] [--plain]

Every load is invented (tasks/0504/models.py). The wrap paths come from the study's prototype (tasks/0504/wrap.py,
rig.py) and are handed over in the dict form of tasks/0602/WRAP-PATH.md (``path_from_end``) – the picture script is
the only place that knows the prototype. Writes <name>.png (2560 x 1440), <name>.json (numbers, crop boxes, times).
``g`` = a leaning choke (the lean drawn) and a padded web basket on a beam – two cases the study had no picture of.
"""

from __future__ import annotations

import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.join(os.path.dirname(HERE), "0504")
sys.path.insert(0, HERE)
sys.path.insert(0, STUDY)
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
FAR = "--far" in argv
PLAIN = "--plain" in argv
CROPS_ONLY = "--crops" in argv      # only the 100 % crops (a border render each): quick looks while building
CLOSE_ONLY = "--close" in argv      # only the close-ups (the camera moved up to each crop's point)
NO_CLOSE = "--noclose" in argv
flags = [a for a in argv if a.startswith("--")]
names = [a for a in argv if not a.startswith("--")]
OUT = os.path.abspath(names[0] if names else "/tmp/0603_out")
ONLY = set(names[1:])
keep = sys.argv
sys.argv = keep[:keep.index("--") + 1] + [OUT, "__none__"] + [f for f in flags if f in ("--small", "--eevee")] \
    if "--" in keep else keep + ["--", OUT, "__none__"]
import scenes as S0          # noqa: E402  (the study's helpers: scene, camera, click, render; runs no scene here)
sys.argv = keep
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tests"))
import sling_paths as H      # noqa: E402  (the hand-made paths' helper the tests use)
from fresing_render.core import lifting_shapes as LS   # noqa: E402

R, W, M = S0.R, S0.W, S0.M
DETAIL = "far" if FAR else "near"
CROPS: list = []
TIMES: list = []


# ---------------------------------------------------------------------------------------------------------------------
# the slings: 0603's sizes on the study's sling records, the wrap handed over as a WRAP-PATH dict

def round_sling(wll_t, length):
    s = R.round_sling(wll_t, length)
    z = H.sling("round_sling", wll_t, length)
    s.update(thickness=z["thickness"], width=z["lay_width"], sizes=z)
    return s


def web_sling(wll_t, length):
    s = R.web_sling(wll_t, length)
    z = H.sling("web_sling", wll_t, length)
    s.update(thickness=z["thickness"], width=z["lay_width"], sizes=z)
    return s


def chain_sling(d_mm, wll_t, length):
    s = R.chain_sling(d_mm, wll_t, length)
    s["sizes"] = H.sling("chain", wll_t, length, d_mm)
    return s


def curve_normals(hull, cur, step_deg: float = 6.0):
    """The part's outward normal at every point of the prototype's curve, as 0602's core hands it over: on a flat of
    the outline that flat's own normal, round a vertex turning from one flat's to the next (the prototype's curve
    keeps no normals – this walks its construction again and checks the points are the same)."""
    Hh = np.asarray(hull, float)
    e = np.roll(Hh, -1, axis=0) - Hh
    d = e / np.linalg.norm(e, axis=1)[:, None]
    nrm = np.c_[d[:, 1], -d[:, 0]]
    pts, nor = [], []
    for i in range(len(Hh)):
        a0 = math.atan2(nrm[i - 1][1], nrm[i - 1][0])
        da = (math.atan2(nrm[i][1], nrm[i][0]) - a0) % (2 * math.pi)
        k = max(1, int(math.ceil(math.degrees(da) / step_deg)))
        for j in range(k + 1):
            u = np.array([math.cos(a0 + da * j / k), math.sin(a0 + da * j / k)])
            pts.append(Hh[i] + cur.r * u)
            nor.append(u)
    Pp, Nn = np.array(pts), np.array(nor)
    keep = np.r_[True, np.linalg.norm(np.diff(Pp, axis=0), axis=1) > 1e-9]
    Pp, Nn = Pp[keep], Nn[keep]
    if np.linalg.norm(Pp[0] - Pp[-1]) < 1e-9:
        Pp, Nn = Pp[:-1], Nn[:-1]
    assert len(Pp) == len(cur.P) and np.abs(Pp - cur.P).max() < 1e-9, "the prototype's curve changed"
    return Nn


def path_from_end(e, pose, top, target="crane_hook", padded=False) -> dict:
    """The prototype's wrap of an End, posed, as the hand-over dict (in the world: its ``pose`` is the identity)."""
    cur, sec, w2 = e.curve, e.sec, e.wrap
    n = len(cur.P)
    r, l = w2.contact
    idx = np.array([(r + k) % n for k in range(((l - r) % n) + 1)])
    step = 1
    if w2.hitch == "choke" and np.linalg.norm(w2.path[1] - cur.P[idx[0]]) > np.linalg.norm(w2.path[1] - cur.P[idx[-1]]):
        idx, step = idx[::-1], -1
    n2 = curve_normals(sec.hull, cur)
    z = e.sling["sizes"]
    shift = None
    wraps = 2 if e.double else 1
    if e.double:
        full = (idx[0] + step * np.arange(n + 1)) % n
        idx = np.r_[full[:-1], idx]
        pitch = z["lay_width"] * 1.1
        run = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(cur.P[idx], axis=0), axis=1))]
        turn = float(np.linalg.norm(np.diff(cur.P[full], axis=0), axis=1).sum())
        shift = (run - run[-1] / 2) / turn * pitch       # a helix: the turns lie beside each other, a lay width a turn
    Mw = np.asarray(pose, float)
    Rm, tv = Mw[:3, :3], Mw[:3, 3]
    o3 = sec.to3(np.zeros((1, 2)))[0]
    e1 = Rm @ (sec.to3(np.array([[1.0, 0.0]]))[0] - o3)
    e2 = Rm @ (sec.to3(np.array([[0.0, 1.0]]))[0] - o3)
    axis = Rm @ np.asarray(sec.n, float)
    body = sec.to3(cur.P[idx])
    if shift is not None:
        body = body + shift[:, None] * np.asarray(sec.n, float)
    body = body @ Rm.T + tv
    nrm = n2[idx][:, :1] * e1 + n2[idx][:, 1:] * e2
    C3 = None
    if w2.hitch == "choke":
        C3 = sec.to3(w2.path[:1])[0] @ Rm.T + tv
    corners = []
    if padded:
        for c in W.corners(sec.hull):
            if c.turn >= math.radians(20) and c.radius < e.sling["thickness"] * 2:
                corners.append({"at": (sec.to3(np.array([c.at]))[0] @ Rm.T + tv).tolist(), "radius": float(c.radius),
                                "turn": math.degrees(c.turn), "sharp": True, "padded": True})
    return H.assemble(z, w2.hitch, body, nrm, axis, e1, e2, Rm @ o3 + tv, np.asarray(top, float), C3, wraps, target,
                      corners)


# ---------------------------------------------------------------------------------------------------------------------
# meshes and looks

def add_sling_mesh(name, m, material):
    """A sling mesh of the core with its normals and its ``fr_sling`` attribute, written as the app's meshes are."""
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(m.verts))
    me.attributes["position"].data.foreach_set("vector", np.ascontiguousarray(m.verts, np.float32).reshape(-1))
    me.loops.add(len(m.tris) * 3)
    me.attributes[".corner_vert"].data.foreach_set("value", np.ascontiguousarray(m.tris, np.int32).reshape(-1))
    me.polygons.add(len(m.tris))
    me.polygons.foreach_set("loop_start", np.arange(0, len(m.tris) * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    if "normal" in m.attrs:
        a = me.attributes.new("custom_normal", "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", np.ascontiguousarray(m.attrs["normal"], np.float32).reshape(-1))
    else:
        me.shade_smooth()
    for key in (LS.SLING_ATTR, LS.SLING_WIDTH):
        if key in m.attrs:
            a = me.attributes.new(key, "FLOAT_VECTOR", "POINT")
            a.data.foreach_set("vector", np.ascontiguousarray(m.attrs[key], np.float32).reshape(-1))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(material)
    return ob


def sling_material(path):
    col = LS.sling_colour(path)
    nm = f"Sling {path['kind']} {path.get('colour')} {int(path.get('wll') or 0)}"
    m = bpy.data.materials.get(nm)
    if m:
        return m
    if PLAIN:
        return S0.mat(nm, col, 0.8, 0.0, 0.5)
    import looks                                   # the app's own sling looks
    return looks.sling(nm, path)


def draw(path, name, seats=None):
    if os.environ.get("FR_DUMP"):                       # the path as handed over, to look at a fault
        with open(os.path.join(OUT, name.replace(" ", "_") + ".path.json"), "w") as fh:
            json.dump({"path": path, "seats": seats}, fh, default=lambda o: np.asarray(o).tolist())
    t = time.perf_counter()
    out = LS.sling_round_part(path, seats, DETAIL)
    ms = (time.perf_counter() - t) * 1000
    tris = 0
    if out["textile"] is not None:
        add_sling_mesh(name, out["textile"], sling_material(path))
        tris += out["textile"].triangles
    if out["steel"] is not None:
        add_sling_mesh(name + " steel", out["steel"], S0.mat("Chain grade 8", (0.035, 0.035, 0.04), 0.45, 0.8))
        tris += out["steel"].triangles
    if out["fittings"] is not None:
        add_sling_mesh(name + " hook", out["fittings"], S0.mat("Fitting red", (0.6, 0.04, 0.03), 0.4, 0.4))
        tris += out["fittings"].triangles
    if out["pads"] is not None:
        add_sling_mesh(name + " pads", out["pads"], S0.mat("Edge pad", (0.035, 0.035, 0.04), 0.7))
        tris += out["pads"].triangles
    TIMES.append({"sling": name, "kind": path["kind"], "hitch": path["hitch"], "detail": DETAIL, "tris": tris,
                  "build_ms": round(ms, 1)})
    return tris


def hook_at(seat, size, turn_deg=0.0, height=6.0, block=True):
    """G1's hook with its bowl's seat at ``seat`` (turned about z: 0 = the bowl's bar along x), a block and wires
    above; returns the sling's seat record."""
    r = size
    hk = LS.hook(r, latch=True, style="eye_latch")
    Mh = np.array(LS.rot((0, 0, 1), math.radians(turn_deg)))
    at = np.asarray(seat, float) - np.array([0, 0, 0.23 * r])
    Mh[:3, 3] = at
    hk = hk.moved(Mh)
    top = at + np.array([0, 0, 3.25 * r])
    S0.add_mesh("Hook", hk.verts, hk.tris, S0.mat("Hook", (0.85, 0.55, 0.02), 0.45))
    if block:
        blk = LS.box(top + np.array([0, 0, 0.22]), (0.34, 0.16, 0.36))
        w1 = LS.tube([top + np.array([-0.08, 0, 0.36]), top + np.array([-0.08, 0, height])], 0.009, n=8)
        w2 = LS.tube([top + np.array([0.08, 0, 0.36]), top + np.array([0.08, 0, height])], 0.009, n=8)
        S0.add_mesh("Block", blk.verts, blk.tris, S0.mat("Block", (0.85, 0.55, 0.02), 0.45), smooth=False)
        wires = LS.join(w1, w2)
        S0.add_mesh("Wires", wires.verts, wires.tris, S0.mat("Wire", (0.5, 0.5, 0.5), 0.35, 1.0))
    seat_ = LS.hook_seat(r)
    seat_.update(up=(0.0, 0.0, 1.0), axis=tuple(Mh[:3, 0]))
    return seat_, top


def crop(cam, name, point, w=1000, h=640, dist=1.1):
    CROPS.append({"name": name, "box": S0.crop_box(cam, point, w, h), "point": [float(x) for x in point],
                  "dist": dist})


def closeups(name):
    """The same view from close by: the camera moved along its own line of sight up to each crop's point."""
    from mathutils import Matrix
    sc = bpy.context.scene
    cam = sc.camera
    keep = cam.matrix_world.copy(), cam.data.lens, sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples
    small = sc.render.resolution_x < 2000
    sc.render.resolution_x, sc.render.resolution_y = (640, 420) if small else (1600, 1050)
    sc.render.use_border = False
    cam.data.lens = 55
    for c in CROPS:
        p = Vector(c["point"])
        d = (keep[0].translation - p).normalized()
        loc = p + d * c["dist"]
        cam.matrix_world = Matrix.Translation(loc) @ (p - loc).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        sc.render.filepath = os.path.join(OUT, f"{name}_close_{c['name'].replace(' ', '_')}"
                                               + ("_eevee" if S0.EEVEE else "") + ".png")
        bpy.ops.render.render(write_still=True)
        print("CLOSE", sc.render.filepath)
    cam.matrix_world, cam.data.lens = keep[0], keep[1]
    sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples = keep[2], keep[3], keep[4]


def render(name, info):
    info["crops"] = [c for c in CROPS]
    info["slings"] = [t for t in TIMES]
    sc = bpy.context.scene
    if S0.EEVEE:
        sc.render.engine = "BLENDER_EEVEE"
    if CLOSE_ONLY:
        closeups(name)
    elif CROPS_ONLY:
        sc.cycles.samples = 24
        rx, ry = sc.render.resolution_x, sc.render.resolution_y
        for c in CROPS:
            x0, y0, w, h = c["box"]
            sc.render.use_border, sc.render.use_crop_to_border = True, True
            sc.render.border_min_x, sc.render.border_max_x = x0 / rx, (x0 + w) / rx
            sc.render.border_min_y, sc.render.border_max_y = 1 - (y0 + h) / ry, 1 - y0 / ry
            sc.render.filepath = os.path.join(OUT, f"{name}_{c['name'].replace(' ', '_')}.png")
            bpy.ops.render.render(write_still=True)
            print("CROP", sc.render.filepath)
    else:
        S0.render(name, info)
        if not NO_CLOSE:
            closeups(name)
    CROPS.clear()
    TIMES.clear()


def facing(cam, path):
    """Where the sling lies on the part and faces the camera best (the far side of a basket is hidden)."""
    P, N = np.asarray(path["points"], float), np.asarray(path["normal"], float)
    on = np.asarray(path["on_part"], bool)
    to = np.asarray(cam.matrix_world.translation, float) - P
    to /= np.linalg.norm(to, axis=1)[:, None]
    score = np.where(on, (N * to).sum(axis=1), -2.0)
    return P[int(np.argmax(score))]


def choke_point(path):
    return np.asarray(path["choke"]["point"], float)


# ---------------------------------------------------------------------------------------------------------------------
# the scenes (the study's loads, spots, hooks and cameras)

def scene_single(name, hitch, sling, double=False, cam_loc=(3.1, -3.4, 1.9), title="", hook_off=0.0):
    S0.reset()
    V, T, info = S0.common_pipe()
    ob = S0.load_obj(V, T, "Pipe", (0.55, 0.58, 0.6), 0.5)
    cam = S0.camera(cam_loc, (0, 0, 1.25), 38)
    sc = bpy.context.scene
    rx, ry = sc.render.resolution_x, sc.render.resolution_y
    co = world_to_camera_view(sc, cam, Vector((0, 0, 0.6)))
    hit = S0.click(cam, ob, co.x * rx, (1 - co.y) * ry)
    Vw, Tw = S0.mesh_arrays(ob)
    hook = np.array([hook_off, 0.0, 0.61 + 2.6])
    hit = hit.copy()
    hit[0] = info["cog"][0]
    e = R.End("A", Vw, Tw, hit, hitch, sling, double=double)
    res = R.solve([e], info["mass"], info["cog"], hook)
    pose = np.asarray(res.hang.poses[0])
    S0.posed(ob, pose)
    top = np.asarray(res.hang.hook)
    seat, _ = hook_at(top, 0.085, 90.0, 9.0)
    path = path_from_end(e, pose, top)
    tris = draw(path, "Sling A", [seat, seat])
    S0.frame(cam, S0.bbox_world(ob) + [top + np.array([0, 0, 0.35])], -48, 12, 0.78)
    crop(cam, "hook", top - np.array([0, 0, 0.12]))
    if hitch == "choke":
        crop(cam, "choke", choke_point(path))
    else:
        crop(cam, "under", facing(cam, path), 1000, 640)
    render(name, {"title": title, "sling_tris": tris, "tilt": res.hang.tilts[0],
                  "choke_angle": e.wrap.choke_angle, "wrap_angle": e.wrap.wrap_angle})


def scene_beam_web():
    S0.reset()
    V, T, info = M.box_beam(length=5.0)
    info["mass"] = 2100.0
    ob = S0.load_obj(V, T, "Box beam", (0.93, 0.62, 0.05), 0.4)
    cam = S0.camera((4.6, -4.9, 2.4), (0.0, 0, 1.2), 34)
    Vw, Tw = S0.mesh_arrays(ob)
    sc = bpy.context.scene
    rx, ry = sc.render.resolution_x, sc.render.resolution_y
    ends = []
    for nm, x in (("A", -1.2), ("B", 1.2)):
        co = world_to_camera_view(sc, cam, Vector((x, 0, 0.3)))
        hit = S0.click(cam, ob, co.x * rx, (1 - co.y) * ry)
        ends.append(R.End(nm, Vw, Tw, hit, "choke", web_sling(2.0, 6.0)))
    res = R.solve(ends, info["mass"], info["cog"], np.array([0.0, 0.0, 5.2]))
    pose = np.asarray(res.hang.poses[0])
    S0.posed(ob, pose)
    top = np.asarray(res.hang.hook)
    hook_at(top, 0.075, 0.0, 9.0)
    # a master link on the hook for the two eyes (wide enough for two 60 mm eyes side by side)
    bar, lin, win = 0.026, 0.27, 0.15
    ml = LS.master_link(bar, lin, win)
    Mm = np.eye(4)
    Mm[:3, 3] = top + np.array([0, 0, bar / 2 - lin / 2 - bar / 2])
    mlm = ml.moved(Mm)
    S0.add_mesh("Master link", mlm.verts, mlm.tris, S0.mat("Fitting red", (0.6, 0.04, 0.03), 0.4, 0.4))
    seat_pt = Mm[:3, 3] - np.array([0, 0, lin / 2])
    tris = 0
    paths = []
    for e, sh in zip(ends, (-0.034, 0.034)):
        seat = LS.link_seat(bar, win)
        seat.update(up=(0.0, 0.0, 1.0), axis=(1.0, 0.0, 0.0), shift=sh)
        path = path_from_end(e, pose, seat_pt, "master_link")
        paths.append(path)
        tris += draw(path, "Sling " + e.name, [seat])
    marks = sum(S0.mark_edges(e, pose, 0.32) for e in ends)
    S0.frame(cam, S0.bbox_world(ob) + [top + np.array([0, 0, 0.35])], -52, 10, 0.8)
    crop(cam, "choke A", choke_point(paths[0]))
    crop(cam, "choke B", choke_point(paths[1]))
    crop(cam, "eyes", seat_pt - np.array([0, 0, 0.2]))
    render("d_web_choke_beam", {"title": "web slings choked round a box beam", "sling_tris": tris, "marks": marks,
                                "choke_angles": [e.wrap.choke_angle for e in ends], "tilt": res.hang.tilts[0]})


def scene_chain():
    S0.reset()
    V, T, info = M.pipe(length=2.4, od=0.324)
    info["mass"] = 2.4 * 97.0
    ob = S0.load_obj(V, T, "Pipe", (0.18, 0.2, 0.22), 0.55)
    cam = S0.camera((2.0, -2.3, 1.2), (0, 0, 0.75), 40)
    sc = bpy.context.scene
    co = world_to_camera_view(sc, cam, Vector((0.0, 0, 0.324)))
    hit = S0.click(cam, ob, co.x * sc.render.resolution_x, (1 - co.y) * sc.render.resolution_y)
    Vw, Tw = S0.mesh_arrays(ob)
    e = R.End("A", Vw, Tw, hit, "choke", chain_sling(10, 3.15, 2.0))
    res = R.solve([e], info["mass"], info["cog"], np.array([0.0, 0.0, 2.1]))
    pose = np.asarray(res.hang.poses[0])
    S0.posed(ob, pose)
    top = np.asarray(res.hang.hook)
    d = 0.010
    bar, lin, win = 1.6 * d, 11 * d, 6 * d
    ml = LS.master_link(bar, lin, win)
    Mm = np.array(LS.rot((0, 0, 1), math.pi / 2))
    Mm[:3, 3] = top + np.array([0, 0, lin / 2 + bar / 2 - 1.2 * d])
    mlm = ml.moved(Mm)
    S0.add_mesh("Master link", mlm.verts, mlm.tris, S0.mat("Fitting red", (0.6, 0.04, 0.03), 0.4, 0.4))
    hook_at(Mm[:3, 3] + np.array([0, 0, lin / 2]), 0.06, 0.0, 6.0)
    path = path_from_end(e, pose, top, "master_link")
    tris = draw(path, "Chain A")
    S0.frame(cam, S0.bbox_world(ob) + [top + np.array([0, 0, 0.3])], -40, 14, 0.8)
    crop(cam, "choke", choke_point(path), 900, 600)
    render("e_chain_choke", {"title": "chain sling choked round a pipe", "sling_tris": tris,
                             "choke_angle": e.wrap.choke_angle})


def scene_spool():
    S0.reset()
    V, T, info = M.spool()
    ob = S0.load_obj(V, T, "Pipe spool", (0.45, 0.16, 0.1), 0.55)
    cam = S0.camera((5.2, -6.3, 3.6), (0.4, 0.6, 1.4), 33)
    sc = bpy.context.scene
    rx, ry = sc.render.resolution_x, sc.render.resolution_y
    Vw, Tw = S0.mesh_arrays(ob)
    zc = 0.3
    spots = [(-1.7, 0.0, zc + 0.2), (2.5, 0.617, zc + 0.2)]
    hooks, ends = [], []
    for nm, (x, y, z) in zip("AB", spots):
        co = world_to_camera_view(sc, cam, Vector((x, y, z)))
        hit = S0.click(cam, ob, co.x * rx, (1 - co.y) * ry)
        if hit is None:
            hit = np.array([x, y, z])
        top = np.array([x, y, 3.0])
        hooks.append(top)
        ends.append(R.End(nm, Vw, Tw, hit, "choke", round_sling(4.0, 3.0), top=top))
    res = R.solve(ends, info["mass"], info["cog"], np.array([0.4, 0.8, 5.5]))
    pose = np.asarray(res.hang.poses[0])
    S0.posed(ob, pose)
    tris = 0
    paths = []
    tops = []
    for e, top in zip(ends, hooks):
        path0 = path_from_end(e, pose, top, "spreader")
        e1 = np.asarray(path0["plane"]["e1"], float)
        turn = math.degrees(math.atan2(e1[1], e1[0]))
        seat, htop = hook_at(top, 0.07, turn, block=False)
        tops.append(htop)
        paths.append(path0)
        tris += draw(path0, "Sling " + e.name, [seat])
    a, b = tops[0] + np.array([0, 0, 0.1]), tops[1] + np.array([0, 0, 0.1])
    beam = LS.tube([a + np.array([0, 0, 0.12]), b + np.array([0, 0, 0.12])], 0.11, n=4)
    crane = np.array([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 5.4])
    legs = LS.join(LS.tube([a + np.array([0, 0, 0.24]), crane], 0.014, 8),
                   LS.tube([b + np.array([0, 0, 0.24]), crane], 0.014, 8))
    pad = LS.join(*[LS.box(p + np.array([0, 0, 0.1]), (0.03, 0.12, 0.34)) for p in (a, b)])
    S0.add_mesh("Spreader", beam.verts, beam.tris, S0.mat("Spreader", (0.95, 0.75, 0.05), 0.4), smooth=False)
    S0.add_mesh("Spreader pads", pad.verts, pad.tris, S0.mat("Spreader", (0.95, 0.75, 0.05), 0.4), smooth=False)
    S0.add_mesh("Top legs", legs.verts, legs.tris, S0.mat("Chain grade 8", (0.42, 0.045, 0.035), 0.42, 0.7))
    S0.hook_block(crane, 10.0, 10.0)
    S0.frame(cam, S0.bbox_world(ob) + [crane + np.array([0, 0, 0.4])], -55, 14, 0.8)
    crop(cam, "choke A", choke_point(paths[0]))
    crop(cam, "choke B", choke_point(paths[1]))
    crop(cam, "hook B", hooks[1] - np.array([0, 0, 0.12]))
    render("f_spool_two_chokes", {"title": "two round slings choked round a pipe spool from a spreader's hooks",
                                  "sling_tris": tris, "tilt": res.hang.tilts[0],
                                  "choke_angles": [e.wrap.choke_angle for e in ends]})


def scene_extra():
    """A leaning choke (the hook 0.9 m along the pipe) and a padded web basket round a box beam."""
    S0.reset()
    V, T, info = M.box_beam(length=3.0)
    ob = S0.load_obj(V, T, "Box beam", (0.93, 0.62, 0.05), 0.4)
    ob.location = (0.0, 0.0, 0.9)
    bpy.context.view_layer.update()
    Vw, Tw = S0.mesh_arrays(ob)
    cam = S0.camera((3.4, -3.6, 2.2), (0.0, 0, 1.4), 36)
    seatp = np.array([0.9, 0.0, 3.6])
    seat, _ = hook_at(seatp, 0.13, 90.0, 8.0)             # a hook wide enough for three loops side by side
    e = R.End("A", Vw, Tw, np.array([-0.6, 0.0, 1.2]), "choke", round_sling(2.0, 3.0))
    R.prepare(e)
    R.place_end(e, seatp)
    path = path_from_end(e, np.eye(4), seatp)
    tris = draw(path, "Sling lean", [dict(seat, shift=-0.07)])
    e2 = R.End("B", Vw, Tw, np.array([0.9, 0.0, 1.2]), "basket", web_sling(3.0, 4.0))
    R.prepare(e2)
    R.place_end(e2, seatp)
    path2 = path_from_end(e2, np.eye(4), seatp, padded=True)
    tris += draw(path2, "Web basket", [dict(seat, shift=0.0), dict(seat, shift=0.055)])
    S0.frame(cam, S0.bbox_world(ob) + [seatp + np.array([0, 0, 0.3])], -50, 12, 0.8)
    crop(cam, "lean choke", choke_point(path))
    crop(cam, "pads", np.array([0.9, 0.0, 0.75]))
    crop(cam, "hook", seatp - np.array([0, 0, 0.12]))
    render("g_lean_and_pads", {"title": "a leaning choke; a web basket on edge pads", "sling_tris": tris})


SCENES = {
    "a": lambda: scene_single("a_basket", "basket", round_sling(3.0, 2.6), title="round sling basket under a pipe"),
    "b": lambda: scene_single("b_choke", "choke", round_sling(2.0, 2.6), title="round sling choked round a pipe"),
    "c": lambda: scene_single("c_double_basket", "basket", round_sling(3.0, 4.6), double=True,
                              title="double wrap basket"),
    "d": scene_beam_web,
    "e": scene_chain,
    "f": scene_spool,
    "g": scene_extra,
}

if __name__ == "__main__":
    for k, fn in SCENES.items():
        if ONLY and k not in ONLY:
            continue
        try:
            fn()
        except Exception as ex:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            print("FAILED", k, ex)
