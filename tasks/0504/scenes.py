"""Task 0504: the pictures – run in the real Blender 5.2.3 (background, Cycles on the processor):

    ~/blender-5.2.3/blender-5.2.3-linux-x64/blender -b --factory-startup --python tasks/0504/scenes.py -- <out dir> [a b …]
        [--small]

Every load is invented (models.py). Per scene: the load, the hook (G1's hook shape) on a hook block with its wires, the
sling(s) worked out by wrap.py / rig.py in the real Blender (the 'click' is a ray cast from the camera through a pixel
on the part, as the app's picker does), drawn by slingmesh.py and written with foreach_set. Writes <name>.png (2560 x
1440) and <name>.json (the numbers, the crop box, the timings).
"""

from __future__ import annotations

import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import models as M          # noqa: E402
import rig as R             # noqa: E402
import slingmesh as SM      # noqa: E402
import wrap as W            # noqa: E402
from fresing_render.core import lifting_shapes as LS   # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SMALL = "--small" in argv
EEVEE = "--eevee" in argv           # the same scenes in EEVEE (needs a GL context: run under xvfb-run)
argv = [a for a in argv if not a.startswith("--")]
OUT = os.path.abspath(argv[0] if argv else "/tmp/0504_out")
ONLY = set(argv[1:])
os.makedirs(OUT, exist_ok=True)

RAL = {"violet": (0.30, 0.10, 0.45), "green": (0.05, 0.40, 0.12), "yellow": (0.95, 0.70, 0.02),
       "grey": (0.45, 0.45, 0.45), "red": (0.65, 0.04, 0.03), "brown": (0.30, 0.15, 0.06),
       "blue": (0.03, 0.15, 0.55), "orange": (0.95, 0.30, 0.02)}


# ---------------------------------------------------------------------------------------------------------------------
# scene basics

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 16 if SMALL else 64
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.render.resolution_x = 960 if SMALL else 2560
    sc.render.resolution_y = 540 if SMALL else 1440
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("World")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes.get("Background")
    grad = nt.nodes.new("ShaderNodeTexGradient")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(coord.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs[0])
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = (0.55, 0.57, 0.6, 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (0.33, 0.48, 0.72, 1)
    nt.links.new(ramp.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.9
    del grad
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 3.2
    sun.angle = math.radians(4)
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = (math.radians(48), 0, math.radians(-35))
    sc.collection.objects.link(so)
    # ground
    me = bpy.data.meshes.new("Ground")
    s = 400.0
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("Ground", me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat_concrete())
    return sc


def mat(name, colour, rough=0.5, metal=0.0, sheen=0.0, weave=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*colour, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if sheen:
        p.inputs["Sheen Weight"].default_value = sheen
    if weave:
        # a fine woven rib (fabric): a wave texture as bump, along the band
        wav = nt.nodes.new("ShaderNodeTexWave")
        wav.inputs["Scale"].default_value = weave
        wav.inputs["Distortion"].default_value = 1.5
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.25
        nt.links.new(wav.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


def mat_concrete():
    m = bpy.data.materials.new("Concrete")
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.30, 0.30, 0.29, 1)
    ramp.color_ramp.elements[1].color = (0.46, 0.45, 0.43, 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.9
    return m


def add_mesh(name, V, T, material, smooth=True):
    """Write a mesh with foreach_set (the app's way), return the object."""
    V = np.asarray(V, np.float32)
    T = np.asarray(T, np.int32)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.add(T.size)
    me.loops.foreach_set("vertex_index", T.ravel())
    me.polygons.add(len(T))
    me.polygons.foreach_set("loop_start", np.arange(0, T.size, 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.validate()
    if smooth:
        me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if material is not None:
        ob.data.materials.append(material)
    return ob


def camera(loc, look, lens=40.0):
    cam = bpy.data.cameras.new("Cam")
    cam.lens = lens
    ob = bpy.data.objects.new("Cam", cam)
    bpy.context.scene.collection.objects.link(ob)
    d = Vector(look) - Vector(loc)
    ob.matrix_world = Matrix.Translation(loc) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4()
    bpy.context.scene.camera = ob
    return ob


def frame(cam, pts, az_deg, el_deg, margin=1.15):
    """Point the camera from (azimuth, elevation) so every point fits (a sphere round them)."""
    P = np.asarray(pts, float)
    c = 0.5 * (P.min(axis=0) + P.max(axis=0))
    rad = float(np.max(np.linalg.norm(P - c, axis=1))) * margin
    sc = bpy.context.scene
    fov = 2 * math.atan(cam.data.sensor_width / 2 / cam.data.lens) * min(1.0, sc.render.resolution_y / sc.render.resolution_x)
    dist = rad / math.sin(fov / 2)
    az, el = math.radians(az_deg), math.radians(el_deg)
    loc = c + dist * np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    d = Vector(c) - Vector(loc)
    cam.matrix_world = Matrix.Translation(loc) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4()
    bpy.context.view_layer.update()


def bbox_world(ob):
    return [np.array(ob.matrix_world @ Vector(c)) for c in ob.bound_box]


def click(cam, part, px, py):
    """The app's picker: a ray from the camera through pixel (px, py) – the hit on ``part`` (world) or None."""
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    rx, ry = sc.render.resolution_x, sc.render.resolution_y
    fr = [cam.matrix_world @ v for v in cam.data.view_frame(scene=sc)]
    # view_frame: top-right, bottom-right, bottom-left, top-left
    u, v = px / rx, 1.0 - py / ry
    top = fr[3].lerp(fr[0], u)
    bot = fr[2].lerp(fr[1], u)
    p = bot.lerp(top, v)
    o = cam.matrix_world.translation
    ok, loc, nrm, idx, ob, _ = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), o, (p - o).normalized())
    return np.array(loc) if ok and ob == part else None


def mesh_arrays(ob):
    me = ob.data
    V = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", V)
    me.calc_loop_triangles()
    T = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", T)
    Mw = np.array(ob.matrix_world)
    V = V.reshape(-1, 3).astype(float) @ Mw[:3, :3].T + Mw[:3, 3]
    return V, T.reshape(-1, 3)


def hook_block(at, wll_t=5.0, height=6.0):
    """G1's hook (seat at ``at``), a block above it and two wires up out of the picture."""
    r = 0.045 * math.sqrt(wll_t / 5.0) + 0.02
    hk = LS.hook(r, latch=True, style="eye_latch")
    Mh = np.eye(4)
    Mh[:3, 3] = at
    hk = hk.moved(Mh)
    top = np.asarray(at) + np.array([0, 0, 3.25 * r])
    blk = LS.box(top + np.array([0, 0, 0.22]), (0.34, 0.16, 0.36))
    w1 = LS.tube([top + np.array([-0.08, 0, 0.36]), top + np.array([-0.08, 0, height])], 0.009, n=8)
    w2 = LS.tube([top + np.array([0.08, 0, 0.36]), top + np.array([0.08, 0, height])], 0.009, n=8)
    add_mesh("Hook", hk.verts, hk.tris, mat("Hook", (0.85, 0.55, 0.02), 0.45))
    add_mesh("Block", blk.verts, blk.tris, mat("Block", (0.85, 0.55, 0.02), 0.45), smooth=False)
    wires = LS.join(w1, w2)
    add_mesh("Wires", wires.verts, wires.tris, mat("Wire", (0.5, 0.5, 0.5), 0.35, 1.0))
    return r


def draw_sling(e, pose, top, name, seat_up=(0, 0, 1)):
    """A sling of an End in the world: its kind's look; returns (object, triangles)."""
    path = R.world_path(e, pose, top)
    across = np.asarray(pose)[:3, :3] @ e.sec.n
    s = e.sling
    t0 = time.perf_counter()
    parts = []
    if s["kind"] == "round_sling":
        P = SM.smooth(path, s["d"], 2)
        parts.append(SM.round_sling(P, s["d"] * 0.8))
        m = mat(f"Round sling {s['colour']}", RAL[s["colour"]], 0.72, 0.0, 0.6, 180.0)
        # the bight over the hook
        parts.append(SM.bight(top, seat_up, across, 0.05, s["d"] * 0.8))
        if e.hitch == "choke":
            C = path[len(path) - 2] if False else path[0]
            up = top - C
            parts.append(SM.bight(C - up / np.linalg.norm(up) * 0.06, up, across, 0.06, s["d"] * 0.8))
    elif s["kind"] == "web_sling":
        P = SM.smooth(path, s["width"], 2)
        parts.append(SM.band(P, s["width"], s["thickness"], across))
        m = mat(f"Web sling {s['colour']}", RAL[s["colour"]], 0.75, 0.0, 0.5, 260.0)
        parts.append(SM.eye_loop(top - np.array([0, 0, s["eye"] * 0.55]), (0, 0, 1), across, s["eye"] * 0.6,
                                 s["width"] * 0.6, s["thickness"]))
        if e.hitch == "choke":
            C = path[0]
            up = top - C
            parts.append(SM.eye_loop(C - up / np.linalg.norm(up) * 0.03, up, across, s["eye"] * 0.7,
                                     s["width"] * 0.7, s["thickness"]))
    else:
        P = SM.smooth(path, s["d"], 1)
        parts.append(SM.chain(P, s["d"]))
        m = mat("Chain grade 8", (0.55, 0.05, 0.04), 0.4, 0.6)
        C = path[0]
        up = top - C
        up /= np.linalg.norm(up)
        hk = LS.hook(1.6 * s["d"], latch=False, style="clevis_self_locking")
        z = -up
        x = np.cross(z, across)
        x /= np.linalg.norm(x)
        Mh = np.eye(4)
        Mh[:3, 0], Mh[:3, 1], Mh[:3, 2], Mh[:3, 3] = x, np.cross(z, x), z, C + up * 0.02
        parts.append(hk.moved(Mh))
        ml = LS.master_link(1.6 * s["d"] * 1000 / 1000, 10 * s["d"], 5.6 * s["d"])
        Mm = np.eye(4)
        Mm[:3, 3] = top + np.array([0, 0, -0.02])
        parts.append(ml.moved(Mm))
    mesh = LS.join(*parts)
    ob = add_mesh(name, mesh.verts, mesh.tris, m)
    return ob, mesh.triangles, time.perf_counter() - t0


def mark_edges(e, pose, length=0.5):
    """Red marks along the sharp edges the sling lies on (the edge-protection warning)."""
    cs = W.corners(e.sec.hull)
    lo, hi = e.wrap.contact
    parts = []
    for c in cs:
        if c.turn < math.radians(20) or c.radius >= e.sling["thickness"]:
            continue
        if not R._on_arc(c, lo, hi, e):
            continue
        p = e.sec.to3(c.at)[0]
        Mw = np.asarray(pose)
        p = Mw[:3, :3] @ p + Mw[:3, 3]
        n = Mw[:3, :3] @ e.sec.n
        parts.append(LS.tube([p - n * length / 2, p + n * length / 2], 0.012, n=10))
    if parts:
        mm = LS.join(*parts)
        m = bpy.data.materials.new("Warn")
        m.use_nodes = True
        p = m.node_tree.nodes.get("Principled BSDF")
        p.inputs["Base Color"].default_value = (1.0, 0.05, 0.02, 1)
        p.inputs["Emission Color"].default_value = (1.0, 0.05, 0.02, 1)
        p.inputs["Emission Strength"].default_value = 4.0
        add_mesh("Sharp edges", mm.verts, mm.tris, m)
    return len(parts)


def posed(ob, pose):
    ob.matrix_world = Matrix(np.asarray(pose).tolist()) @ ob.matrix_world


def crop_box(cam, point, w=1000, h=640):
    sc = bpy.context.scene
    co = world_to_camera_view(sc, cam, Vector(point))
    rx, ry = sc.render.resolution_x, sc.render.resolution_y
    cx, cy = co.x * rx, (1 - co.y) * ry
    x0 = int(min(max(0, cx - w / 2), rx - w))
    y0 = int(min(max(0, cy - h / 2), ry - h))
    return [x0, y0, w, h]


def render(name, info):
    sc = bpy.context.scene
    t = time.perf_counter()
    if EEVEE:
        sc.render.engine = "BLENDER_EEVEE"
        name += "_eevee"
    sc.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    info["render_s"] = round(time.perf_counter() - t, 1)
    with open(os.path.join(OUT, name + ".json"), "w") as f:
        json.dump(info, f, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
    print("RENDERED", name, info.get("render_s"))


def rating_info(res):
    out = []
    for name, rr, f, strand, betas, lean in res.ratings:
        out.append({"sling": name, "leg_kg": round(f), "strand_kg": round(strand), "betas": [round(b, 1) for b in betas],
                    "lean": round(lean, 1), "wll_t": round(rr.wll / 1000, 2), "words": rr.words, "checks": rr.checks})
    return out


def load_obj(V, T, name, colour, rough=0.45):
    return add_mesh(name, V, T, mat(name, colour, rough), smooth=True)


# ---------------------------------------------------------------------------------------------------------------------
# the scenes

def common_pipe(length=2.6):
    V, T, info = M.pipe(length=length)
    info["mass"] = 186.0 * length
    return V, T, info


def scene_single(name, hitch, sling, double=False, cam_loc=(3.1, -3.4, 1.9), title=""):
    reset()
    V, T, info = common_pipe()
    ob = load_obj(V, T, "Pipe", (0.55, 0.58, 0.6), 0.5)
    cam = camera(cam_loc, (0, 0, 1.25), 38)
    rx, ry = bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y
    hit = None
    # the 'click': the pipe's top in the middle, found by a ray through the pixel over it
    co = world_to_camera_view(bpy.context.scene, cam, Vector((0, 0, 0.6)))
    hit = click(cam, ob, co.x * rx, (1 - co.y) * ry)
    t_click = time.perf_counter()
    Vw, Tw = mesh_arrays(ob)
    hook = np.array([0.0, 0.0, 0.61 + 2.6])
    # the spot as clicked tips the pipe (a single sling: the load pivots on it); measure that, then put the spot over
    # the balance point along the part's axis (the proposed "Over the balance point" button) for the picture
    raw = R.solve([R.End("A", Vw, Tw, hit.copy(), hitch, sling, double=double)], info["mass"], info["cog"], hook)
    tilt_clicked = raw.hang.tilts[0]
    off_clicked = float(hit[0] - info["cog"][0])
    hit = hit.copy()
    hit[0] = info["cog"][0]
    e = R.End("A", Vw, Tw, hit, hitch, sling, double=double)
    res = R.solve([e], info["mass"], info["cog"], hook)
    t_solve = time.perf_counter() - t_click
    pose = np.asarray(res.hang.poses[0])
    posed(ob, pose)
    top = np.asarray(res.hang.hook)
    hook_block(top, 5.0, 9.0)
    sob, tris, t_draw = draw_sling(e, pose, top, "Sling A")
    frame(cam, bbox_world(ob) + [top + np.array([0, 0, 0.35])], -48, 12, 0.78)
    C = e.sec.to3(e.wrap.legs[0])[0]
    cp = (pose[:3, :3] @ C + pose[:3, 3])
    info_out = {"title": title, "hit": hit, "axis_how": e.sec.how, "rounds": res.rounds, "solve_ms": round(t_solve * 1000, 1),
                "timings": e.timings, "sling_tris": tris, "draw_ms": round(t_draw * 1000, 1),
                "choke_angle": e.wrap.choke_angle, "wrap_angle": e.wrap.wrap_angle, "tilt": res.hang.tilts[0],
                "clicked_off_cog_m": off_clicked, "tilt_as_clicked": tilt_clicked, "problems": res.hang.problems, "notes": res.hang.notes, "ratings": rating_info(res),
                "crop": crop_box(cam, cp)}
    render(name, info_out)


def scene_beam_web():
    reset()
    V, T, info = M.box_beam(length=5.0)
    info["mass"] = 2100.0
    ob = load_obj(V, T, "Box beam", (0.93, 0.62, 0.05), 0.4)
    cam = camera((4.6, -4.9, 2.4), (0.0, 0, 1.2), 34)
    Vw, Tw = mesh_arrays(ob)
    sc = bpy.context.scene
    rx, ry = sc.render.resolution_x, sc.render.resolution_y
    ends = []
    for nm, x in (("A", -1.2), ("B", 1.2)):
        co = world_to_camera_view(sc, cam, Vector((x, 0, 0.3)))
        hit = click(cam, ob, co.x * rx, (1 - co.y) * ry)
        ends.append(R.End(nm, Vw, Tw, hit, "choke", R.web_sling(2.0, 6.0)))
    hook = np.array([0.0, 0.0, 5.2])
    t = time.perf_counter()
    res = R.solve(ends, info["mass"], info["cog"], hook)
    t_solve = time.perf_counter() - t
    pose = np.asarray(res.hang.poses[0])
    posed(ob, pose)
    top = np.asarray(res.hang.hook)
    hook_block(top, 5.0, 9.0)
    # a master link on the hook for the two eyes
    ml = LS.master_link(0.022, 0.16, 0.09)
    Mm = np.eye(4)
    Mm[:3, 3] = top + np.array([0, 0, -0.06])
    mlm = ml.moved(Mm)
    add_mesh("Master link", mlm.verts, mlm.tris, mat("Fitting red", (0.6, 0.04, 0.03), 0.4, 0.4))
    tris = 0
    for e in ends:
        _, n, _ = draw_sling(e, pose, top - np.array([0, 0, 0.13]), "Sling " + e.name)
        tris += n
    marks = sum(mark_edges(e, pose, 0.32) for e in ends)
    frame(cam, bbox_world(ob) + [top + np.array([0, 0, 0.35])], -52, 10, 0.8)
    C = ends[0].sec.to3(ends[0].wrap.legs[0])[0]
    cp = pose[:3, :3] @ C + pose[:3, 3]
    render("d_web_choke_beam", {"title": "web slings choked round a box beam", "rounds": res.rounds,
                                "solve_ms": round(t_solve * 1000, 1), "sling_tris": tris, "marks": marks,
                                "choke_angles": [e.wrap.choke_angle for e in ends], "tilt": res.hang.tilts[0],
                                "problems": res.hang.problems, "ratings": rating_info(res), "crop": crop_box(cam, cp)})


def scene_chain():
    reset()
    V, T, info = M.pipe(length=2.4, od=0.324)
    info["mass"] = 2.4 * 97.0
    ob = load_obj(V, T, "Pipe", (0.18, 0.2, 0.22), 0.55)
    cam = camera((2.0, -2.3, 1.2), (0, 0, 0.75), 40)
    sc = bpy.context.scene
    co = world_to_camera_view(sc, cam, Vector((0.0, 0, 0.324)))
    hit = click(cam, ob, co.x * sc.render.resolution_x, (1 - co.y) * sc.render.resolution_y)
    Vw, Tw = mesh_arrays(ob)
    e = R.End("A", Vw, Tw, hit, "choke", R.chain_sling(10, 3.15, 2.0))
    hook = np.array([0.0, 0.0, 2.1])
    t = time.perf_counter()
    res = R.solve([e], info["mass"], info["cog"], hook)
    t_solve = time.perf_counter() - t
    pose = np.asarray(res.hang.poses[0])
    posed(ob, pose)
    top = np.asarray(res.hang.hook)
    hook_block(top + np.array([0, 0, 0.09]), 5.0, 6.0)
    _, tris, t_draw = draw_sling(e, pose, top, "Chain A")
    frame(cam, bbox_world(ob) + [top + np.array([0, 0, 0.3])], -40, 14, 0.8)
    C = e.sec.to3(e.wrap.legs[0])[0]
    cp = pose[:3, :3] @ C + pose[:3, 3]
    render("e_chain_choke", {"title": "chain sling choked round a pipe", "rounds": res.rounds,
                             "solve_ms": round(t_solve * 1000, 1), "sling_tris": tris, "draw_ms": round(t_draw * 1000, 1),
                             "choke_angle": e.wrap.choke_angle, "ratings": rating_info(res),
                             "crop": crop_box(cam, cp, 900, 600)})


def scene_spool():
    reset()
    V, T, info = M.spool()
    ob = load_obj(V, T, "Pipe spool", (0.45, 0.16, 0.1), 0.55)
    cam = camera((5.2, -6.3, 3.6), (0.4, 0.6, 1.4), 33)
    sc = bpy.context.scene
    rx, ry = sc.render.resolution_x, sc.render.resolution_y
    Vw, Tw = mesh_arrays(ob)
    zc = 0.3
    # the spreader frame's two hooks, over the two spots (x = −1.7 on the run, the leg at y = 1.6)
    spots = [(-1.7, 0.0, zc + 0.2), (2.5, 0.617, zc + 0.2)]
    # (y = 0.617: the line through the two spots passes over the balance point – measured: 0.60 or 0.64 tilts the spool 2–3°, 0.68 8°;
    # tasks/0504/measure_balance.py)
    hooks = []
    ends = []
    for nm, (x, y, z) in zip("AB", spots):
        co = world_to_camera_view(sc, cam, Vector((x, y, z)))
        hit = click(cam, ob, co.x * rx, (1 - co.y) * ry)
        if hit is None:                                   # the ray hit another side: take the spot itself
            hit = np.array([x, y, z])
        top = np.array([x, y, 3.0])
        hooks.append(top)
        ends.append(R.End(nm, Vw, Tw, hit, "choke", R.round_sling(4.0, 3.0), top=top))
    t = time.perf_counter()
    res = R.solve(ends, info["mass"], info["cog"], np.array([0.4, 0.8, 5.5]))
    t_solve = time.perf_counter() - t
    pose = np.asarray(res.hang.poses[0])
    posed(ob, pose)
    tris = 0
    parts = []
    for e, top in zip(ends, hooks):
        hk = LS.hook(0.05, True, "eye_latch")
        Mh = np.eye(4)
        Mh[:3, 3] = top
        parts.append(hk.moved(Mh))
        _, n, _ = draw_sling(e, pose, top, "Sling " + e.name)
        tris += n
    # the spreader frame: a beam from hook A over to hook B, two top legs to the crane hook
    a, b = hooks[0] + np.array([0, 0, 0.36]), hooks[1] + np.array([0, 0, 0.36])
    beam = LS.tube([a + np.array([0, 0, 0.12]), b + np.array([0, 0, 0.12])], 0.11, n=4)
    crane = np.array([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 5.4])
    legs = LS.join(LS.tube([a + np.array([0, 0, 0.24]), crane], 0.014, 8), LS.tube([b + np.array([0, 0, 0.24]), crane], 0.014, 8))
    pad = LS.join(*[LS.box(p + np.array([0, 0, 0.18]), (0.03, 0.12, 0.2)) for p in (a, b)])
    hk = LS.join(*parts)
    add_mesh("Spreader hooks", hk.verts, hk.tris, mat("Hook", (0.85, 0.55, 0.02), 0.45))
    add_mesh("Spreader", beam.verts, beam.tris, mat("Spreader", (0.95, 0.75, 0.05), 0.4), smooth=False)
    add_mesh("Spreader pads", pad.verts, pad.tris, mat("Spreader", (0.95, 0.75, 0.05), 0.4), smooth=False)
    add_mesh("Top legs", legs.verts, legs.tris, mat("Chain grade 8", (0.55, 0.05, 0.04), 0.4, 0.6))
    hook_block(crane, 10.0, 10.0)
    frame(cam, bbox_world(ob) + [crane + np.array([0, 0, 0.4])], -55, 14, 0.8)
    C = ends[1].sec.to3(ends[1].wrap.legs[0])[0]
    cp = pose[:3, :3] @ C + pose[:3, 3]
    render("f_spool_two_chokes", {"title": "two round slings choked round a pipe spool from a spreader's hooks",
                                  "rounds": res.rounds, "solve_ms": round(t_solve * 1000, 1), "sling_tris": tris,
                                  "tilt": res.hang.tilts[0], "problems": res.hang.problems, "notes": res.hang.notes,
                                  "axis_how": [e.sec.how for e in ends], "axes": [e.sec.n for e in ends],
                                  "choke_angles": [e.wrap.choke_angle for e in ends], "ratings": rating_info(res),
                                  "crop": crop_box(cam, cp)})


SCENES = {
    "a": lambda: scene_single("a_basket", "basket", R.round_sling(3.0, 2.6), title="round sling basket under a pipe"),
    "b": lambda: scene_single("b_choke", "choke", R.round_sling(2.0, 2.6), title="round sling choked round a pipe"),
    "c": lambda: scene_single("c_double_basket", "basket", R.round_sling(3.0, 4.6), double=True,
                              title="double wrap basket"),
    "d": scene_beam_web,
    "e": scene_chain,
    "f": scene_spool,
}

for k, fn in SCENES.items():
    if ONLY and k not in ONLY:
        continue
    try:
        fn()
    except Exception as ex:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        print("FAILED", k, ex)
