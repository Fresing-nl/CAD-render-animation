"""Task 0676: prototype fixes, applied to a scene before the render (``render_one.py --fix name``).

Nothing in ``fresing_render/`` is changed: each fix patches the app's own code at run time or changes the built scene,
the way a build task would change the code. Every fix keeps the app's ids and saved data as they are.
"""
from __future__ import annotations

import math

import bpy


# ---------------------------------------------------------------------------
# V · the view transform: true paint colours (Khronos PBR Neutral instead of AgX Medium High Contrast)
# ---------------------------------------------------------------------------

def _after_quality(set_view):
    from fresing_render.blender import render
    orig = render.apply_quality

    def patched(scene, quality, use_gpu=True):
        dev = orig(scene, quality, use_gpu)
        set_view(scene)
        return dev
    render.apply_quality = patched


def view_neutral(scene):
    """AgX bends every bright, saturated colour towards white: RAL 1007-ish #F9A800 rendered as #E0AD70. Khronos PBR
    Neutral is made for product pictures: a base colour lit by about 1.0 comes out as itself, highlights still roll
    off softly."""
    def setv(sc):
        sc.view_settings.view_transform = "Khronos PBR Neutral"
        sc.view_settings.look = "None"
    _after_quality(setv)


def view_agx_punchy(scene):
    """The milder alternative: AgX kept, its 'Punchy' look (more saturation)."""
    def setv(sc):
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Punchy"
    _after_quality(setv)


# ---------------------------------------------------------------------------
# E · rounded edges: every part's material gets Cycles' Bevel node in its normal (1 mm)
# ---------------------------------------------------------------------------

EDGE_RADIUS = 0.001       # m: a real flame-cut / sawn / machined edge is broken by about 0.5–2 mm


def _part_materials(scene):
    from fresing_render.blender import build
    mats = set()
    for ob in scene.objects:
        if ob.type == "MESH" and ob.get(build.PROP_KIND) == "part":
            for sl in ob.material_slots:
                if sl.material is not None and sl.material.node_tree is not None:
                    mats.add(sl.material)
    return mats


def edges(scene, radius: float = EDGE_RADIUS, samples: int = 6):
    """CAD edges are razor sharp, real ones never are: no line of light runs along them, so every part looks cut from
    paper. A Bevel node (shader only – the mesh stays as it is) rounds the shading by ``radius``."""
    n = 0
    for mat in _part_materials(scene):
        nt = mat.node_tree
        for bsdf in [nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"]:
            sock = bsdf.inputs["Normal"]
            bev = nt.nodes.new("ShaderNodeBevel")
            bev.samples = samples
            bev.inputs["Radius"].default_value = radius
            bev.location = (bsdf.location.x - 220, bsdf.location.y - 400)
            if sock.is_linked:
                src = sock.links[0].from_socket
                nt.links.remove(sock.links[0])
                nt.links.new(src, bev.inputs["Normal"])
            nt.links.new(bev.outputs["Normal"], sock)
            n += 1
    print("FIX edges: bevel in", n, "BSDFs")


# ---------------------------------------------------------------------------
# P · paint that is not perfect: a faint orange peel and roughness that varies (no dirt, no wear)
# ---------------------------------------------------------------------------

PAINT_IDS = ("paint_gloss", "paint_satin", "paint_matte", "powder_coat", "paint_marine", "cast_iron_painted")


def paint(scene, peel: float = 0.04, rough_var: float = 0.06):
    """A new machine is still not a CG surface: sprayed paint has orange peel (a 1–3 mm wave that breaks up the
    reflections) and its gloss varies a little from panel to panel and with fingerprints. Object-space, so it stays
    on the part; strength small enough that nobody sees 'a texture'."""
    n = 0
    for mat in _part_materials(scene):
        if not _is_paint(mat, scene):
            continue
        nt = mat.node_tree
        for bsdf in [nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"]:
            if bsdf.inputs["Metallic"].default_value > 0.5 or bsdf.inputs["Metallic"].is_linked:
                continue
            coord = nt.nodes.new("ShaderNodeTexCoord")
            fine = nt.nodes.new("ShaderNodeTexNoise")
            fine.inputs["Scale"].default_value = 450.0         # object space: ~2 mm waves on a part in metres
            fine.inputs["Detail"].default_value = 1.0
            nt.links.new(coord.outputs["Object"], fine.inputs["Vector"])
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = peel
            bump.inputs["Distance"].default_value = 0.0005
            nt.links.new(fine.outputs["Fac"], bump.inputs["Height"])
            sock = bsdf.inputs["Normal"]
            if sock.is_linked:
                nt.links.new(sock.links[0].from_socket, bump.inputs["Normal"])
            nt.links.new(bump.outputs["Normal"], sock)
            big = nt.nodes.new("ShaderNodeTexNoise")
            big.inputs["Scale"].default_value = 3.0
            big.inputs["Detail"].default_value = 3.0
            nt.links.new(coord.outputs["Object"], big.inputs["Vector"])
            r = bsdf.inputs["Roughness"]
            if not r.is_linked:
                base = r.default_value
                mr = nt.nodes.new("ShaderNodeMapRange")
                mr.inputs["To Min"].default_value = max(0.02, base - rough_var)
                mr.inputs["To Max"].default_value = base + rough_var
                nt.links.new(big.outputs["Fac"], mr.inputs["Value"])
                nt.links.new(mr.outputs["Result"], r)
            n += 1
    print("FIX paint: orange peel in", n, "BSDFs")


def _is_paint(mat, scene) -> bool:
    s = scene.fresing
    for g in s.groups:
        mid = getattr(g, "material", "")
        if mat.name == "FR " + g.name and any(str(mid).startswith(p) for p in PAINT_IDS):
            return True
    return False


# ---------------------------------------------------------------------------
# K · the studio's key light: a smaller, stronger key (a shadow the eye can read)
# ---------------------------------------------------------------------------

def studio_key(scene):
    """Today's studio dome lights the machine from everywhere at once: the boom casts almost no shadow on the base and
    nothing reads as 'lit from the left'. A real product photo has a soft but clear key shadow. Here: the key softbox
    half as wide and twice as bright, the dome under it a third darker; fill and rims as they are."""
    from fresing_render.blender import world
    import numpy as np
    orig = world._studio_pixels

    def pixels(width=2048, height=1024):
        v = (np.arange(height) + 0.5) / height
        u = (np.arange(width) + 0.5) / width
        lat = (v - 0.5) * math.pi
        lon = (u - 0.5) * 2 * math.pi
        LON, LAT = np.meshgrid(lon, lat)
        sky = 0.12 + 0.36 * np.clip(np.sin(LAT), 0, 1) ** 0.6
        ground = 0.05 + 0.04 * np.clip(-np.sin(LAT), 0, 1)
        base = np.where(LAT >= 0, sky, ground)
        img = np.repeat(base[:, :, None], 3, axis=2).astype(np.float32)

        def softbox(cl, ca, w, h, power, tint=(1.0, 1.0, 1.0)):
            dlon = np.angle(np.exp(1j * (LON - cl)))
            dlat = LAT - ca
            fx = np.clip((w / 2 - np.abs(dlon)) / 0.02, 0, 1)
            fy = np.clip((h / 2 - np.abs(dlat)) / 0.02, 0, 1)
            for c in range(3):
                img[:, :, c] += fx * fy * power * tint[c]
        softbox(math.radians(-50), math.radians(40), math.radians(20), math.radians(16), 30.0, (1.0, 0.98, 0.95))
        softbox(math.radians(60), math.radians(20), math.radians(45), math.radians(25), 3.0, (0.95, 0.97, 1.0))
        softbox(math.radians(170), math.radians(30), math.radians(30), math.radians(40), 6.0)
        softbox(0.0, math.radians(80), math.radians(120), math.radians(8), 3.0)
        alpha = np.ones((height, width, 1), dtype=np.float32)
        return np.concatenate([img, alpha], axis=2)
    world._studio_pixels = pixels
    img = bpy.data.images.get(world.STUDIO_IMAGE)
    if img is not None:
        bpy.data.images.remove(img)
    _ = orig


# ---------------------------------------------------------------------------
# D · a little depth of field (the app's own 'A little' blur) on the start camera
# ---------------------------------------------------------------------------

def blur_little(scene):
    """Every lens has some depth of field; a picture that is sharp from the nearest bolt to the horizon reads as CG
    at once on a small machine. The app's own 'A little' (cameras.PROP_BLUR), sharp spot = the model's middle."""
    from fresing_render.blender import cameras
    cam = scene.camera
    cam[cameras.PROP_BLUR] = "LITTLE"
    cameras.update_blur(cam, scene)


def light_product(scene):
    """A fresh import is lit by the old 'Soft studio' (STUDIO, the picture of before task 0017): its main light sits
    at the back right, behind the import's own front-right camera, so the side the camera sees is lit by the dome
    alone. The Product studio (0017) was designed for the app's cameras – main light front left. The background stays
    the user's (white)."""
    scene.fresing.lighting = "PRODUCT"


# ---------------------------------------------------------------------------
# X · the Sky background picked by itself: the Outdoor sun look's exposure (−1)
# ---------------------------------------------------------------------------

def sky_exposure(scene):
    """The Outdoor sun look sets exposure −1 ('the bright sun washes light colours out at exposure 0'); a click on
    the Sky background itself keeps 0, and the picture is a stop too bright (the yellow boom nearly white)."""
    s = scene.fresing
    if s.background in ("SKY", "SEA", "DECK", "QUAY") and s.sky_weather == "SUN":
        s.exposure = -1.0


# ---------------------------------------------------------------------------
# M · grey CAD colours on plates, blocks, tables: bare metal, not grey paint
# ---------------------------------------------------------------------------

METAL_GROUPS = ("Plates, blocks & brackets", "Colour #")      # the groups a neutral grey CAD colour lands in


def _neutral_grey(hex_text: str) -> bool:
    t = hex_text.strip().lstrip("#")
    if len(t) != 6:
        return False
    r, g, b = (int(t[i:i + 2], 16) for i in (0, 2, 4))
    return max(r, g, b) - min(r, g, b) <= 14 and 110 <= max(r, g, b) <= 215


def metal_greys(scene):
    """A light neutral grey that the CAD program gave a part (no RAL, no paint colour) is most often its *metal*
    appearance – a machined table, an aluminium block – and today becomes grey satin paint: plastic. Prototype: such
    groups get bare metal (light greys aluminium, mid greys machined steel). Paint greys with a RAL stay paint."""
    s = scene.fresing
    changed = []
    for g in s.groups:
        col = getattr(g, "color", "")
        if g.material != "paint_satin" or not _neutral_grey(col) or not g.name.startswith(METAL_GROUPS):
            continue
        v = int(col.strip().lstrip("#")[0:2], 16)
        g.material = "aluminium_machined" if v >= 0xB0 else "steel_machined"
        changed.append(f"{g.name} -> {g.material}")
    print("FIX metal_greys:", changed)


def edges3(scene):
    """Fix E with a 3 mm radius: at 1 mm the line of light is under a pixel on a machine 2 m long at 1280 px."""
    edges(scene, radius=0.003)
