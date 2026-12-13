"""Task 0646: the four edges of the app's sea, built from Python with the app's own functions (nothing in
``fresing_render/`` is changed; the prototypes in ``proto.py`` patch the BUILT scene at run time).

Scenes (all invented):
  quay  – Quayside background round the test crane (concrete quay wall at y = 8.5 m, water 3 m below the quay)
  hull  – Vessel deck background round the test crane (the deck's hull box at the waterline)
  pile  – Open sea, the test crane standing on the water plane (0570's case) + an invented monopile with a yellow
          transition piece 30 m away
  shore – Open sea + an invented sloping sand beach (1:12) made of simple shapes; the crane is hidden

    scene, info = build("quay", sea="NORTH_SEA", w=1280, h=720, samples=24)
"""

from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402,I001
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402

CACHE = os.environ.get("FR0646_CACHE", "/tmp/claude-0/s/058072049114/scratchpad/cache")
_REG = []

# camera (location, look-at, lens mm) per scene and view
CAMS = {
    "quay": {"main": ((14.0, 30.0, 2.2), (-6.0, 8.6, -3.4), 30.0),
             "wall": ((6.0, 16.5, -1.2), (-4.0, 8.5, -3.2), 35.0),
             "top": ((2.0, 30.0, 14.0), (2.0, 14.0, -3.0), 30.0)},
    "hull": {"main": None},          # worked out from the hull box
    "pile": {"main": ((6.0, -32.0, 9.0), (22.0, 8.0, 0.0), 32.0),
             "pile": ((22.0, -8.0, 4.0), (30.0, 10.0, 1.0), 45.0),
             "foot": ((-14.0, -20.0, 6.0), (0.0, 0.0, 0.0), 35.0)},
    "shore": {"main": ((-25.0, 85.0, 9.0), (5.0, 128.0, -0.5), 30.0),
              "above": ((0.0, 62.0, 16.0), (0.0, 86.0, -6.0), 32.0),
              "swash": ((-6.0, 106.0, 3.5), (6.0, 125.0, 0.3), 35.0),
              "under": ((0.0, 88.0, -1.5), (0.0, 116.0, -0.3), 24.0)},
}

PILE = {"x": 30.0, "y": 10.0, "r": 3.5, "bottom": -25.0, "tp_from": -4.0, "top": 14.0}
SHORE = {"y0": 0.0, "z0": -10.0, "slope": 1.0 / 12.0, "y1": 210.0, "half": 220.0}


def _start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    if not _REG:
        fresing_render.register()
        _REG.append(1)
    from fresing_render.blender import ops_import
    ops_import._ROOT_OVERRIDE[:] = [CACHE]
    bpy.ops.wm.read_homefile(use_empty=True)
    step = os.path.join(ROOT, "fresing_render", "data", "test_crane_a.step")
    assert bpy.ops.fresing.import_step(filepath=step, quality="normal") == {"FINISHED"}
    return bpy.context.scene


def _mat(name, colour, rough=0.6, metal=0.0, noise=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*colour, 1.0)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if noise:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 1.7
        tex.inputs["Detail"].default_value = 8.0
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (*[c * (1 - noise) for c in colour], 1.0)
        mix.inputs["B"].default_value = (*[min(c * (1 + noise), 1.0) for c in colour], 1.0)
        nt.links.new(tex.outputs["Fac"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], p.inputs["Base Color"])
    return m


def _cylinder(name, r, z0, z1, mat, segs=64, at=(0.0, 0.0)):
    me = bpy.data.meshes.new(name)
    verts, faces = [], []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        verts += [(at[0] + r * math.cos(a), at[1] + r * math.sin(a), z0),
                  (at[0] + r * math.cos(a), at[1] + r * math.sin(a), z1)]
    for i in range(segs):
        j = (i + 1) % segs
        faces.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
    faces.append(tuple(2 * i + 1 for i in range(segs)))
    me.from_pydata(verts, [], faces)
    me.shade_smooth()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def add_pile():
    """An invented monopile (Ø7 m, grey) with a yellow transition piece and a boat landing (two tubes)."""
    p = PILE
    grey = _mat("0646 pile steel", (0.18, 0.19, 0.2), 0.45, 0.3, noise=0.15)
    yellow = _mat("0646 tp yellow", (0.75, 0.55, 0.02), 0.4, 0.0, noise=0.1)
    obs = [_cylinder("0646 monopile", p["r"], p["bottom"], p["tp_from"], grey, at=(p["x"], p["y"])),
           _cylinder("0646 transition piece", p["r"] + 0.15, p["tp_from"], p["top"], yellow, at=(p["x"], p["y"]))]
    for dx in (-0.6, 0.6):          # the boat landing on the -y side
        obs.append(_cylinder("0646 boat landing", 0.18, -6.0, 9.0, yellow, segs=16,
                             at=(p["x"] + dx, p["y"] - p["r"] - 0.9)))
    return obs


def add_shore():
    """An invented sand beach: a slope of 1:12 from z0 at y0 up to the dunes, made of a grid (so it bends nowhere)."""
    s = SHORE
    sand = _mat("0646 sand", (0.44, 0.37, 0.27), 0.85, 0.0, noise=0.12)
    n_x, n_y = 120, 160
    verts, faces = [], []
    for j in range(n_y + 1):
        y = s["y0"] - 40.0 + (s["y1"] - s["y0"] + 40.0) * j / n_y
        z = s["z0"] + max(y - s["y0"], 0.0) * s["slope"]
        z = min(z, 6.0)
        for i in range(n_x + 1):
            x = -s["half"] + 2 * s["half"] * i / n_x
            verts.append((x, y, z))
    for j in range(n_y):
        for i in range(n_x):
            a = j * (n_x + 1) + i
            faces.append((a, a + 1, a + n_x + 2, a + n_x + 1))
    me = bpy.data.meshes.new("0646 beach")
    me.from_pydata(verts, [], faces)
    me.materials.append(sand)
    ob = bpy.data.objects.new("0646 beach", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _hull_box(scene):
    for ob in scene.objects:
        if ob.get("fr_env") == "structure" and ob.type == "MESH":
            if any(m and m.name.startswith("FR_env hull") for m in ob.data.materials):
                return ob
    return None


def _camera(scene, loc, at, lens):
    cam = bpy.data.objects.get("0646 camera")
    if cam is None:
        cam = bpy.data.objects.new("0646 camera", bpy.data.cameras.new("0646 camera"))
        scene.collection.objects.link(cam)
    cam.location = Vector(loc)
    d = Vector(at) - Vector(loc)
    cam.rotation_mode = "XYZ"
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.clip_start = 0.05
    cam.data.clip_end = 30000.0
    scene.camera = cam
    return cam


def set_view(scene, name: str, view: str = "main"):
    if name == "hull" and view == "main":
        # the deck's hull side (water level -FREEBOARD): along the hull, low over the water
        from fresing_render.core import surroundings as cs
        fb = cs.FREEBOARD
        return _camera(scene, (-22.0, -24.0, -fb + 2.0), (-2.0, -9.6, -fb - 0.4), 35.0)
    if name == "hull" and view == "close":
        from fresing_render.core import surroundings as cs
        fb = cs.FREEBOARD
        return _camera(scene, (-10.0, -15.0, -fb + 1.0), (-2.0, -9.6, -fb - 0.2), 45.0)
    loc, at, lens = CAMS[name][view]
    return _camera(scene, loc, at, lens)


def build(name: str, sea: str = "NORTH_SEA", w: int = 1280, h: int = 720, samples: int = 24, threads: int = 4,
          view: str = "main", clarity: float = 12.0, depth: float = 0.0):
    scene = _start()
    s = scene.fresing
    from fresing_render.blender import sea_settings, world
    s.env_detail = "DETAILED"
    s.background = {"quay": "QUAY", "hull": "DECK", "pile": "SEA", "shore": "SEA"}[name]
    s.sea_moving = s.sea_foam = True
    s.use_gpu = False
    sea_settings.apply_type(scene, sea)
    if clarity:
        s.sea_clarity = clarity
    if depth:
        s.sea_depth = depth
    world.apply(scene, s)
    extra = []
    if name == "pile":
        extra = add_pile()
    if name == "shore":
        extra = [add_shore()]
        from fresing_render.blender import build as fb
        for ob in fb.iter_parts(scene):
            ob.hide_render = True
    set_view(scene, name, view)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    scene.render.threads_mode = "FIXED"
    scene.render.threads = threads
    st = scene.render.image_settings
    st.file_format, st.quality = "JPEG", 90
    from fresing_render.blender import render
    render._set(scene.cycles, "caustics_reflective", True)      # the app's still settings (render.py)
    render._set(scene.cycles, "caustics_refractive", True)
    return scene, extra
