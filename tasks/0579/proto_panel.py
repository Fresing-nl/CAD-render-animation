"""Task 0579 prototype: an invented machine-control desk with screens that play a video, in real Blender 5.2.3.

Everything is made here (nothing of the app is imported): a hall corner, a control desk whose sloped front face gets
a 15" touch panel placed ON the face (the "video on a picked face" case: a rectangle fitted into the face by
screen_core.fit_in, lifted 0.2 mm), two 24" monitors on stands, a 55" wall screen, and the screen material:

    Principled BSDF  base near-black, roughness / specular / coat = the glass type (screen_core.GLASS)
                     emission colour = standby picture or video (state 1 / 2), strength x (state > 0)
    Attribute node   OBJECT "fr_screen_state" (0 off, 1 standby, 2 video) – keyed CONSTANT, scripts-off safe
    Image Texture    the movie; its image_user.frame_offset keyed by screen_core.plan_keys (play / pause / go on)

Jobs (each writes into <out>):
    glass    the six glass types side by side in the day hall (1280 px each) + 100 % crops (border renders at 2560 px)
    light    day hall / night / outdoors x emission strength 1, 2.5, 6 (640 px)
    states   off / standby / playing (960 px)
    colour   AgX vs Standard: the HMI's colours as rendered vs the video's own pixels (numbers)
    stills   play from 0, pause at 2 s, go on at 4 s: stills at 0 / 3 / 6 s (+ an exact check by an ortho read-back)
    clip     10 s clip (PNG frames + ffmpeg mp4), time per frame
    lineup   the ready-made sizes: 4.3" status, 7" + 15" HMI, 10" pendant, 24" desktop, 55" wall, with a 1.75 m pole
    face     fit / fill / stretch and 16:9 / 4:3 / 21:9 on the desk's face, and an L-shaped face (largest rectangle)

    ~/venv/bin/python tasks/0579/proto_panel.py --out <dir> --jobs glass,light [--engine CYCLES|EEVEE] [--samples 32]
    xvfb-run -a blender -b --factory-startup --python tasks/0579/proto_panel.py -- --out <dir> --engine EEVEE …
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_test_video as mtv  # noqa: E402
import screen_core as S  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--jobs", default="glass,light,states,colour,stills,lineup,face")
ap.add_argument("--engine", default="CYCLES")
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--video", default=os.path.join(HERE, "hmi_720p25.mp4"))
ap.add_argument("--standby", default=os.path.join(HERE, "standby.png"))
ap.add_argument("--eevee-samples", type=int, default=0, help="0 = EEVEE's default (64)")
ap.add_argument("--clip-seconds", type=float, default=10)
ap.add_argument("--clip-size", default="640x360")
A = ap.parse_args(argv)
OUT = os.path.abspath(A.out)
os.makedirs(os.path.join(OUT, "tmp"), exist_ok=True)
JOBS = A.jobs.split(",")
ENGINE = "BLENDER_EEVEE" if A.engine.upper().startswith("EEVEE") else "CYCLES"
TAG = "eevee" if ENGINE == "BLENDER_EEVEE" else "cycles"
NUM = {}


def load_rgb(path):
    """A rendered picture as H x W x 3 (top row first): Pillow where there is one, else Blender's own loader."""
    try:
        from PIL import Image
        return np.asarray(Image.open(path).convert("RGB"))
    except ImportError:
        im = bpy.data.images.load(path, check_existing=False)
        w, h = im.size
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        bpy.data.images.remove(im)
        return (a.reshape(h, w, 4)[::-1, :, :3] * 255).round()


def log(*a):
    print("[0579]", *a, flush=True)


# ------------------------------------------------------------------------------------------------------- scene basics
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = ENGINE
    if ENGINE == "CYCLES":
        sc.cycles.device = "CPU"
        sc.cycles.samples = A.samples
        sc.cycles.use_denoising = True
        sc.cycles.max_bounces = 6
    elif A.eevee_samples:
        sc.eevee.taa_render_samples = A.eevee_samples
    sc.render.fps = 25
    sc.view_settings.view_transform = "AgX"
    sc.render.image_settings.file_format = "PNG"
    sc.frame_start, sc.frame_end = 1, 250
    return sc


def mat(name, colour, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def obj(sc, name, verts, faces, material=None, bevel=0.0, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    if material:
        me.materials.append(material)
    if bevel:
        md = ob.modifiers.new("bevel", "BEVEL")
        md.width = bevel
        md.segments = 3
        md.limit_method = "ANGLE"
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return ob


def box(sc, name, size, at, material=None, bevel=0.0, rot=None):
    x, y, z = (s / 2 for s in size)
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    ob = obj(sc, name, v, f, material, bevel)
    ob.location = at
    if rot:
        ob.rotation_euler = rot
    return ob


# ------------------------------------------------------------------------------------------------- the screen
_IMG = {}


def image(path, movie=False):
    key = (path, movie)
    try:
        ok = key in _IMG and _IMG[key].name in bpy.data.images
    except ReferenceError:
        ok = False
    if not ok:
        img = bpy.data.images.load(path, check_existing=False)
        if movie:
            img.source = "MOVIE"
        _IMG[key] = img
    return _IMG[key]


def screen_material(name, glass_key="matt", strength=2.5, uv=(0, 0, 1, 1)):
    g = S.GLASS[glass_key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N = nt.nodes
    L = nt.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    bsdf = N.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.004, 0.005, 0.006, 1)
    bsdf.inputs["Roughness"].default_value = g.roughness
    bsdf.inputs["Specular IOR Level"].default_value = g.specular
    bsdf.inputs["Coat Weight"].default_value = g.coat
    bsdf.inputs["Coat Roughness"].default_value = g.coat_roughness
    bsdf.inputs["Coat Tint"].default_value = (g.tint, g.tint, g.tint, 1)
    L.new(bsdf.outputs[0], out.inputs["Surface"])
    # the video, its UVs (fit / fill / stretch)
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    u0, v0, u1, v1 = uv
    mp.inputs["Scale"].default_value = (u1 - u0, v1 - v0, 1)
    mp.inputs["Location"].default_value = (u0, v0, 0)
    L.new(tc.outputs["UV"], mp.inputs["Vector"])
    vid = N.new("ShaderNodeTexImage")
    vid.name = "Movie"
    vid.extension = "CLIP"
    # one Image per screen: EEVEE keeps ONE frame per Image datablock – screens sharing one at different offsets all
    # showed the same frame there (measured); Cycles was right either way
    vid.image = bpy.data.images.load(A.video, check_existing=False)
    vid.image.source = "MOVIE"
    iu = vid.image_user
    iu.frame_duration = vid.image.frame_duration
    iu.frame_start = 1
    L.new(mp.outputs[0], vid.inputs["Vector"])
    sb = N.new("ShaderNodeTexImage")
    sb.name = "Standby"
    sb.image = image(A.standby)
    L.new(tc.outputs["UV"], sb.inputs["Vector"])
    # state: 0 off, 1 standby, 2 video
    at = N.new("ShaderNodeAttribute")
    at.attribute_type = "OBJECT"
    at.attribute_name = "fr_screen_state"
    is_vid = N.new("ShaderNodeMath")
    is_vid.operation = "GREATER_THAN"
    is_vid.inputs[1].default_value = 1.5
    L.new(at.outputs["Fac"], is_vid.inputs[0])
    is_on = N.new("ShaderNodeMath")
    is_on.operation = "GREATER_THAN"
    is_on.inputs[1].default_value = 0.5
    L.new(at.outputs["Fac"], is_on.inputs[0])
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    L.new(is_vid.outputs[0], mix.inputs["Factor"])
    L.new(sb.outputs["Color"], mix.inputs[6])
    L.new(vid.outputs["Color"], mix.inputs[7])
    L.new(mix.outputs[2], bsdf.inputs["Emission Color"])
    st = N.new("ShaderNodeMath")
    st.name = "Strength"
    st.operation = "MULTIPLY"
    st.inputs[1].default_value = strength
    L.new(is_on.outputs[0], st.inputs[0])
    L.new(st.outputs[0], bsdf.inputs["Emission Strength"])
    if g.bump:
        nz = N.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 900.0
        bp = N.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = g.bump
        bp.inputs["Distance"].default_value = 0.0002
        L.new(nz.outputs["Fac"], bp.inputs["Height"])
        L.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
        L.new(bp.outputs["Normal"], bsdf.inputs["Coat Normal"])
    return m


def cover_material():
    m = bpy.data.materials.get("cover glass") or bpy.data.materials.new("cover glass")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.95, 0.98, 0.97, 1)
    b.inputs["Roughness"].default_value = 0.0
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.52
    return m


def screen_quad(sc, name, w, h, matrix, material, state=2):
    """The lit screen: a quad w x h centred on matrix (its local +Z = the screen's normal)."""
    v = [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)]
    ob = obj(sc, name, v, [(0, 1, 2, 3)], material)
    uvl = ob.data.uv_layers.new(name="UVMap")
    for i, uv in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uvl.data[i].uv = uv
    ob.matrix_world = matrix
    ob["fr_screen_state"] = float(state)
    ob.visible_shadow = False
    return ob


def monitor(sc, mon: S.Monitor, matrix, glass="matt", strength=2.5, stand=True, name="monitor", state=2,
            offset=0):
    """A screen body made by code from its size: body, recessed lit quad, (cover pane), stand. matrix = the
    screen's centre (local +Z out of the screen, +Y up)."""
    body_m = bpy.data.materials.get("bezel") or mat("bezel", (0.025, 0.027, 0.03), 0.45)
    w, h = mon.active
    ow, oh = mon.outer
    b = mon.bezel
    bottom = oh - h - b
    d = mon.depth
    cy = (bottom - b) / 2            # body centre below the screen centre by half the chin difference
    body = box(sc, f"{name} body", (ow, oh, d), (0, 0, 0), body_m, bevel=min(0.004, b / 4))
    body.matrix_world = matrix @ Matrix.Translation((0, -cy, -d / 2 - 0.0004))
    m = screen_material(f"{name} screen", glass, strength)
    q = screen_quad(sc, f"{name} screen", w, h, matrix, m, state)
    q.parent = None
    nt = m.node_tree
    nt.nodes["Movie"].image_user.frame_offset = offset
    if S.GLASS[glass].cover:
        gap = S.GLASS[glass].cover_gap_mm / 1000
        cv = box(sc, f"{name} cover", (w + b * 1.2, h + b * 1.2, 0.004), (0, 0, 0), cover_material())
        cv.matrix_world = matrix @ Matrix.Translation((0, 0, gap + 0.002))
    if stand and mon.kind == "desktop":
        neck = box(sc, f"{name} neck", (0.05, 0.30, 0.03), (0, 0, 0), body_m, bevel=0.004)
        neck.matrix_world = matrix @ Matrix.Translation((0, -cy - oh / 2 + 0.06, -d - 0.02))
        foot = box(sc, f"{name} foot", (0.24, 0.012, 0.18), (0, 0, 0), body_m, bevel=0.004)
        foot.matrix_world = matrix @ Matrix.Translation((0, -cy - oh / 2 - 0.085, -d - 0.04))
    return q


def place(at, normal, up=(0, 0, 1)):
    n = Vector(normal).normalized()
    u = Vector(up)
    u = (u - n * u.dot(n)).normalized()
    r = u.cross(n)
    M = Matrix((r, u, n)).transposed().to_4x4()
    M.translation = Vector(at)
    return M


# ---------------------------------------------------------------------------------------------------------- the set
def world(sc, light="day"):
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    for o in [o for o in sc.objects if o.get("fr_light")]:
        bpy.data.objects.remove(o)
    if light == "day":
        bg.inputs["Color"].default_value = (0.75, 0.8, 0.85, 1)
        bg.inputs["Strength"].default_value = 0.12
        for i, x in enumerate((-1.2, 0.0, 1.2)):
            lt = bpy.data.lights.new(f"strip{i}", "AREA")
            lt.shape = "RECTANGLE"
            lt.size, lt.size_y = 0.25, 1.6
            lt.energy = 90
            lo = bpy.data.objects.new(f"strip{i}", lt)
            lo.location = (x, 0.4, 3.2)
            lo["fr_light"] = 1
            sc.collection.objects.link(lo)
        # a tall window on the left: bright, seen in glossy glass
        wl = bpy.data.lights.new("window", "AREA")
        wl.shape = "RECTANGLE"
        wl.size, wl.size_y = 1.2, 1.8
        wl.energy = 320
        wl.color = (0.85, 0.92, 1.0)
        wo = bpy.data.objects.new("window", wl)
        wo.location = (-2.6, -1.6, 1.6)
        wo.rotation_euler = (0, math.radians(-80), math.radians(-30))
        wo["fr_light"] = 1
        sc.collection.objects.link(wo)
        wl.use_shadow = True
    elif light == "night":
        bg.inputs["Color"].default_value = (0.2, 0.25, 0.35, 1)
        bg.inputs["Strength"].default_value = 0.01
        lt = bpy.data.lights.new("lamp", "AREA")
        lt.size = 0.4
        lt.energy = 25
        lo = bpy.data.objects.new("lamp", lt)
        lo.location = (2.0, -1.0, 3.0)
        lo["fr_light"] = 1
        sc.collection.objects.link(lo)
    else:  # outdoors: sun + bright sky (a deck)
        bg.inputs["Color"].default_value = (0.55, 0.7, 1.0, 1)
        bg.inputs["Strength"].default_value = 1.6
        sl = bpy.data.lights.new("sun", "SUN")
        sl.energy = 4.0
        sl.angle = math.radians(1)
        so = bpy.data.objects.new("sun", sl)
        so.rotation_euler = (math.radians(40), 0, math.radians(200))
        so["fr_light"] = 1
        sc.collection.objects.link(so)


def build(sc, glass="matt", strength=2.5, light="day", wall=True, cover_all=False):
    grey = mat("desk RAL 7035", (0.45, 0.47, 0.46), 0.42)
    dark = mat("desk dark", (0.08, 0.09, 0.1), 0.5)
    floor = mat("floor", (0.32, 0.32, 0.31), 0.7)
    wallm = mat("wall", (0.55, 0.56, 0.55), 0.8)
    box(sc, "floor", (8, 8, 0.02), (0, 0, -0.01), floor)
    if wall:
        box(sc, "back wall", (8, 0.1, 4), (0, 1.25, 2), wallm)
    # control desk: a body and a sloped front face (the face the HMI goes on)
    box(sc, "desk body", (1.8, 0.7, 0.72), (0, 0.35, 0.36), grey, bevel=0.006)
    box(sc, "desk top", (1.9, 0.75, 0.03), (0, 0.38, 0.735), dark, bevel=0.004)
    # the sloped console in front of the monitors: a wedge whose top face tilts 25° towards the operator
    y0, y1, z0, z1 = -0.05, 0.30, 0.75, 0.91
    wv = [(-0.45, y0, z0), (0.45, y0, z0), (0.45, y1, z0), (-0.45, y1, z0), (-0.45, y0, z0 + 0.03),
          (0.45, y0, z0 + 0.03), (0.45, y1, z1), (-0.45, y1, z1)]
    wf = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    wedge = obj(sc, "console", wv, wf, grey, bevel=0.004)
    # the picked face = the wedge's top (verts 4 5 6 7); its plane, outline in face coordinates, fitted 16:10 rect
    p = [Vector(wv[i]) for i in (4, 5, 6, 7)]
    n = (p[1] - p[0]).cross(p[3] - p[0]).normalized()
    xa = (p[1] - p[0]).normalized()
    ya = n.cross(xa)
    o = p[0]
    poly = [((q - o).dot(xa), (q - o).dot(ya)) for q in p]
    r = S.fit_in(poly, 16 / 10, margin=0.035)
    c = o + xa * ((r.x0 + r.x1) / 2) + ya * ((r.y0 + r.y1) / 2) + n * 0.0002
    M = Matrix((xa, ya, n)).transposed().to_4x4()
    M.translation = c
    # a thin bezel frame on the face (screen-on-a-face keeps the face, adds only the lit area + a frame)
    frame_m = bpy.data.materials.get("bezel") or mat("bezel", (0.025, 0.027, 0.03), 0.45)
    fr = box(sc, "hmi frame", (r.w + 0.03, r.h + 0.03, 0.003), (0, 0, 0), frame_m, bevel=0.001)
    fr.matrix_world = M @ Matrix.Translation((0, 0, 0.0013))
    hm = screen_material("hmi screen", glass, strength)
    hmi = screen_quad(sc, "hmi screen", r.w, r.h, M @ Matrix.Translation((0, 0, 0.0029)), hm)
    hm.node_tree.nodes["Movie"].image_user.frame_offset = 40
    NUM["face_fit"] = {"face_mm": [round((p[1] - p[0]).length * 1000), round((p[3] - p[0]).length * 1000)],
                       "screen_mm": [round(r.w * 1000), round(r.h * 1000)],
                       "diagonal_in": round(math.hypot(r.w, r.h) / S.INCH, 1)}
    # a few push buttons beside the HMI (invented)
    for k, col in enumerate([(0.1, 0.6, 0.2), (0.85, 0.55, 0.05), (0.8, 0.1, 0.08)]):
        bm = mat(f"button{k}", col, 0.3)
        bt = box(sc, f"button{k}", (0.03, 0.03, 0.012), (0, 0, 0), bm, bevel=0.003)
        bt.matrix_world = place(o + xa * (0.81 + 0.0 * k) + ya * (0.06 + 0.055 * k) + n * 0.006, n, ya)
    # two monitors on stands on the desk, a wall screen behind
    mons = []
    for k, x in enumerate((-0.33, 0.33)):
        m = S.Monitor(24, (16, 9), "desktop")
        ang = math.radians(12 if k == 0 else -12)
        nrm = (math.sin(ang), -math.cos(ang), 0.05)
        M2 = place((x, 0.46, 0.75 + 0.06 + 0.04 + m.outer[1] / 2 + 0.035), nrm, (0, 0, 1))
        mons.append(monitor(sc, m, M2, glass, strength, name=f"monitor {k + 1}", offset=90 * k))
    wall_q = None
    if wall:
        tv = S.Monitor(55, (16, 9), "tv")
        wall_q = monitor(sc, tv, place((0.0, 1.19, 2.05), (0, -1, 0)), glass, strength, stand=False, name="wall",
                         offset=150)
    world(sc, light)
    return {"hmi": hmi, "monitors": mons, "wall": wall_q, "face_rect": r, "face_M": M}


def camera(sc, at, look, lens=35, name="cam"):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    cam.data.lens = lens
    sc.collection.objects.link(cam)
    cam.location = at
    d = Vector(look) - Vector(at)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    return cam


def render(sc, path, w, h, border=None):
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.use_border = bool(border)
    sc.render.use_crop_to_border = bool(border)
    if border:
        sc.render.border_min_x, sc.render.border_min_y, sc.render.border_max_x, sc.render.border_max_y = border
    sc.render.filepath = path
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    dt = time.perf_counter() - t
    log("rendered", os.path.basename(path), f"{dt:.1f} s")
    return dt


def set_strength(strength):
    for m in bpy.data.materials:
        if m.node_tree and "Strength" in m.node_tree.nodes:
            m.node_tree.nodes["Strength"].inputs[1].default_value = strength


def frame_all(sc, f):
    sc.frame_set(f)


# ------------------------------------------------------------------------------------------------------------ jobs
T = {}
CAM_MAIN = ((0.75, -1.25, 1.42), (-0.08, 0.38, 0.93))

if "glass" in JOBS:
    T["glass"] = {}
    for g in S.GLASS:
        sc = reset()
        build(sc, g, 2.5, "day")
        camera(sc, *CAM_MAIN, lens=32)
        sc.frame_set(60)
        T["glass"][g] = render(sc, os.path.join(OUT, f"glass_{g}_{TAG}.png"), 1280, 720)
        # 100 % crops at 2560 px: the left monitor (window light across it) and the HMI on the console (strip lights)
        render(sc, os.path.join(OUT, f"glass_{g}_{TAG}_crop.png"), 2560, 1440, border=(0.36, 0.50, 0.60, 0.80))
        render(sc, os.path.join(OUT, f"glass_{g}_{TAG}_crop2.png"), 2560, 1440, border=(0.28, 0.20, 0.52, 0.42))

if "light" in JOBS:
    T["light"] = {}
    for light in ("day", "night", "outdoors"):
        for s in (1.0, 2.5, 6.0):
            sc = reset()
            build(sc, "matt", s, light, wall=(light != "outdoors"))
            camera(sc, *CAM_MAIN, lens=32)
            sc.frame_set(60)
            T["light"][f"{light} {s}"] = render(sc, os.path.join(OUT, f"light_{light}_{s:g}_{TAG}.png"), 640, 360)

if "states" in JOBS:
    T["states"] = {}
    for name, st in (("off", 0), ("standby", 1), ("video", 2)):
        sc = reset()
        build(sc, "glossy", 2.5, "day")
        for ob in sc.objects:
            if "fr_screen_state" in ob:
                ob["fr_screen_state"] = float(st)
        camera(sc, *CAM_MAIN, lens=32)
        sc.frame_set(60)
        T["states"][name] = render(sc, os.path.join(OUT, f"state_{name}_{TAG}.png"), 960, 540)

if "colour" in JOBS:
    # the HMI video's own pixels against the rendered screen, seen straight on, no reflections (world black)
    out = {}
    from PIL import Image
    src = None
    for vt in ("AgX", "Standard"):
        for s in (1.0, 2.5):
            sc = reset()
            sc.view_settings.view_transform = vt
            q = screen_quad(sc, "flat", 1.6, 0.9, Matrix.Identity(4), screen_material("flat", "bare", s))
            q.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0
            sc.world = bpy.data.worlds.new("black")
            cam = camera(sc, (0, 0, 3), (0, 0, 0))
            cam.data.type = "ORTHO"
            cam.data.ortho_scale = 1.6
            sc.frame_set(76)
            p = os.path.join(OUT, "tmp", f"colour_{vt}_{s:g}.png")
            os.makedirs(os.path.dirname(p), exist_ok=True)
            render(sc, p, 640, 360)
            a = np.asarray(Image.open(p).convert("RGB")).astype(int)
            if src is None:
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", A.video, "-vf", "select=eq(n\\,75)",
                                "-vframes", "1", "-s", "640x360", os.path.join(OUT, "tmp", "src75.png")], check=True)
                src = np.asarray(Image.open(os.path.join(OUT, "tmp", "src75.png")).convert("RGB")).astype(int)
            # sample spots: the green START button outline, the amber HOLD button, white text, background
            spots = {"amber HOLD": (240, 245), "background": (300, 330), "gauge text": (58, 148),
                     "green bar": (300, 150)}
            res = {}
            for k, (y, x) in spots.items():
                res[k] = {"video": src[y - 2:y + 3, x - 2:x + 3].reshape(-1, 3).mean(0).round().tolist(),
                          "render": a[y - 2:y + 3, x - 2:x + 3].reshape(-1, 3).mean(0).round().tolist()}
            out[f"{vt} strength {s:g}"] = res
    NUM["colour"] = out
    log("colour", json.dumps(out))

if "stills" in JOBS or "clip" in JOBS:
    plan = S.Plan(25, 25, 300, int(A.clip_seconds * 25), events=[S.Event(0, "play", 0.0), S.Event(2, "pause"),
                                                                    S.Event(4, "go_on")])
    off_keys, st_keys = S.plan_keys(plan)
    NUM["plan_keys"] = {"offset": off_keys, "state": st_keys}

    def key_screen(q, extra_offset=0):
        nt = q.data.materials[0].node_tree
        iu = nt.nodes["Movie"].image_user
        path = 'nodes["Movie"].image_user.frame_offset'
        for f, v, _i in off_keys:
            iu.frame_offset = v + extra_offset
            nt.keyframe_insert(path, frame=f)
        for f, v, _i in st_keys:
            q["fr_screen_state"] = float(v)
            q.keyframe_insert('["fr_screen_state"]', frame=f)

        def interp(idb, keys, dp):
            act = idb.animation_data.action
            for layer in act.layers:
                for strip in layer.strips:
                    for cb in strip.channelbags:
                        for fc in cb.fcurves:
                            if fc.data_path == dp:
                                want = {f: i for f, _v, i in keys}
                                for kp in fc.keyframe_points:
                                    kp.interpolation = want.get(int(round(kp.co[0])), "CONSTANT")
        interp(nt, off_keys, path)
        interp(q, st_keys, '["fr_screen_state"]')

    sc = reset()
    parts = build(sc, "matt", 2.5, "day")
    screens = [parts["hmi"], *parts["monitors"], parts["wall"]]
    for k, q in enumerate(screens):
        key_screen(q, extra_offset=[40, 0, 90, 150][k])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "tmp", f"panel_keys_{TAG}.blend"))

    if "stills" in JOBS:
        camera(sc, (0.35, -0.95, 1.30), (-0.1, 0.40, 0.98), lens=32)
        T["stills"] = {}
        for t in (0, 3, 6):
            T["stills"][t] = render(sc, os.path.join(OUT, f"still_{t}s_{TAG}.png"), 1280, 720) if \
                sc.frame_set(1 + t * 25) is None else 0
        # exact check: an ortho camera square on monitor 1's screen, the code strip read back
        m1 = parts["monitors"][0]
        w, h = S.Monitor(24).active
        cam = bpy.data.objects.new("check", bpy.data.cameras.new("check"))
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = w
        sc.collection.objects.link(cam)
        cam.matrix_world = m1.matrix_world @ Matrix.Translation((0, 0, 0.5))
        sc.camera = cam
        sv = sc.view_settings.view_transform
        sc.view_settings.view_transform = "Standard"
        for o in sc.objects:
            if o.get("fr_light"):
                o.hide_render = True
        m1.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0
        m1.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
        m1.data.materials[0].node_tree.nodes["Movie"].interpolation = "Closest"
        sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
        set_strength(1.0)
        got = {}
        for f in (1, 26, 51, 76, 101, 126, 151):
            sc.frame_set(f)
            p = os.path.join(OUT, "tmp", "check.png")
            render(sc, p, 320, 180)
            got[f] = mtv.read_code(load_rgb(p))
        want = {f: S.video_frame_at(plan, f)[1] for f in got}
        NUM["stills_check"] = {"got": got, "want": want, "ok": got == want}
        log("stills check", NUM["stills_check"])
        sc.view_settings.view_transform = sv

    if "clip" in JOBS:
        sc = reset()
        parts = build(sc, "matt", 2.5, "day")
        screens = [parts["hmi"], *parts["monitors"], parts["wall"]]
        for k, q in enumerate(screens):
            key_screen(q, extra_offset=[40, 0, 90, 150][k])
        cam = camera(sc, (0.9, -1.5, 1.48), (-0.08, 0.38, 0.95), lens=32)
        # a slow push-in that ends on the HMI (step 8: a camera move that ends on a screen)
        cam.keyframe_insert("location", frame=1)
        cam.location = (0.18, -0.42, 1.22)
        cam.rotation_euler = (Vector((0.0, 0.13, 0.86)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=int(A.clip_seconds * 25))
        r0 = cam.rotation_euler.copy()
        cam.rotation_euler = (Vector((-0.08, 0.38, 0.95)) - Vector((0.9, -1.5, 1.48))).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("rotation_euler", frame=1)
        cam.rotation_euler = r0
        cam.keyframe_insert("rotation_euler", frame=int(A.clip_seconds * 25))
        cw, ch = (int(v) for v in A.clip_size.split("x"))
        fdir = os.path.join(OUT, "tmp", f"clip_{TAG}")
        os.makedirs(fdir, exist_ok=True)
        times = []
        n = int(A.clip_seconds * 25)
        if ENGINE == "BLENDER_EEVEE":
            # one animation render: EEVEE keeps its shaders between frames (a render call each costs ~20 s here)
            sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = cw, ch, 100
            sc.render.use_border = False
            sc.frame_start, sc.frame_end = 1, n
            sc.render.filepath = os.path.join(fdir, "####")
            t0 = time.perf_counter()
            bpy.ops.render.render(animation=True)
            tot = time.perf_counter() - t0
            times = [tot / n] * n
        else:
            for f in range(1, n + 1):
                sc.frame_set(f)
                times.append(render(sc, os.path.join(fdir, f"{f:04d}.png"), cw, ch))
        mp4 = os.path.join(OUT, f"clip_{TAG}.mp4")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", "25", "-start_number", "1", "-i",
                        os.path.join(fdir, "%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", mp4],
                       check=True)
        ts = sorted(times)
        T["clip"] = {"frames": n, "size": A.clip_size, "first_s": round(times[0], 2), "median_s": round(ts[n // 2], 2),
                     "max_s": round(ts[-1], 2), "total_s": round(sum(times), 1)}
        log("clip", T["clip"])

if "lineup" in JOBS:
    sc = reset()
    floor = mat("floor", (0.32, 0.32, 0.31), 0.7)
    box(sc, "floor", (8, 8, 0.02), (0, 0, -0.01), floor)
    box(sc, "back", (8, 0.1, 4), (0, 0.9, 2), mat("wall", (0.55, 0.56, 0.55), 0.8))
    shelf = mat("stand", (0.6, 0.62, 0.6), 0.45)
    sizes = [("status 4.3in", S.Monitor(4.3, (16, 9), "status")), ("HMI 7in", S.Monitor(7, (16, 10), "hmi")),
             ("pendant 10in", S.Monitor(10.1, (16, 10), "pendant")), ("HMI 15in", S.Monitor(15.6, (16, 9), "hmi")),
             ("desktop 24in", S.Monitor(24, (16, 9), "desktop")), ("wall 55in", S.Monitor(55, (16, 9), "tv"))]
    x = -1.5
    NUM["lineup"] = {}
    for k, (nm, m) in enumerate(sizes):
        ow, oh = m.outer
        x += ow / 2
        if m.kind == "tv":
            zc = 1.05 + oh / 2
        else:
            zc = 1.0 + oh / 2 + (0.06 if m.kind == "desktop" else 0)
            box(sc, f"plinth {k}", (max(ow, 0.18) + 0.04, 0.4, 1.0 - (0.0 if m.kind != "desktop" else 0)),
                (x, 0.25, 0.5 if m.kind != "desktop" else 0.5), shelf, bevel=0.005)
        monitor(sc, m, place((x, 0.2 - m.depth if m.kind != "tv" else 0.82, zc), (0, -1, 0.0)), "matt", 2.5,
                name=nm, offset=37 * k)
        NUM["lineup"][nm] = m.describe()
        x += ow / 2 + 0.16
    pole = box(sc, "1.75 m pole", (0.03, 0.03, 1.75), (x + 0.1, 0.3, 0.875), mat("pole", (0.8, 0.15, 0.1), 0.4))
    world(sc, "day")
    camera(sc, (0.1, -4.2, 1.45), (0.1, 0.4, 1.1), lens=35)
    sc.frame_set(60)
    T["lineup"] = render(sc, os.path.join(OUT, f"lineup_{TAG}.png"), 1600, 800)

if "face" in JOBS:
    # fit / fill / stretch of a 16:9 video on a 4:3 screen area, and an L-shaped face, seen straight on
    T["face"] = {}
    from PIL import Image
    cases = [("fit", 4 / 3), ("fill", 4 / 3), ("stretch", 4 / 3), ("fit", 21 / 9)]
    for mode, asp in cases:
        sc = reset()
        sc.world = bpy.data.worlds.new("w")
        sc.world.color = (0.5, 0.5, 0.5)
        face = box(sc, "panel face", (0.5, 0.02, 0.36), (0, 0.011, 0), mat("panel", (0.6, 0.62, 0.6), 0.5))
        poly = [(-0.25, -0.18), (0.25, -0.18), (0.25, 0.18), (-0.25, 0.18)]
        r = S.fit_in(poly, asp, margin=0.02)
        uv = S.video_uv(asp, 16 / 9, mode)
        m = screen_material(f"face {mode}", "bare", 1.5, uv)
        q = screen_quad(sc, "screen", r.w, r.h, place(((r.x0 + r.x1) / 2, -0.0002, (r.y0 + r.y1) / 2), (0, -1, 0)),
                        m)
        cam = camera(sc, (0, -2, 0), (0, 0, 0))
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = 0.56
        sc.frame_set(76)
        T["face"][f"{mode} {asp:.2f}"] = render(sc, os.path.join(OUT, f"face_{mode}_{asp:.2f}_{TAG}.png"), 480, 360)
    # L-shaped face
    sc = reset()
    sc.world = bpy.data.worlds.new("w")
    sc.world.color = (0.5, 0.5, 0.5)
    L = [(-0.25, -0.18), (0.25, -0.18), (0.25, -0.02), (-0.05, -0.02), (-0.05, 0.18), (-0.25, 0.18)]
    v = [(x, 0.01, y) for x, y in L]
    obj(sc, "L face", v, [tuple(range(len(v)))[::-1]], mat("panel", (0.6, 0.62, 0.6), 0.5))
    r = S.fit_in(L, 16 / 9, margin=0.015)
    q = screen_quad(sc, "screen", r.w, r.h, place(((r.x0 + r.x1) / 2, -0.0002, (r.y0 + r.y1) / 2), (0, -1, 0)),
                    screen_material("L", "bare", 1.5))
    cam = camera(sc, (0, -2, 0), (0, 0, 0))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 0.56
    sc.frame_set(76)
    T["face"]["L"] = render(sc, os.path.join(OUT, f"face_L_{TAG}.png"), 480, 360)
    NUM["face_L"] = {"rect_mm": [round(r.w * 1000), round(r.h * 1000)]}

NUM["times_s"] = T
NUM["engine"] = ENGINE
NUM["machine"] = {"cpu": open("/proc/cpuinfo").read().split("model name")[1].split("\n")[0].strip(": "),
                  "threads": os.cpu_count(), "blender": bpy.app.version_string}
with open(os.path.join(OUT, f"numbers_{TAG}_{'_'.join(JOBS)}.json"), "w") as f:
    json.dump(NUM, f, indent=1, default=str)
log("done")
