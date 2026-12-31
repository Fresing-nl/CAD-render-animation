"""Backgrounds, lighting and the floor.

What the camera sees (background) and what lights the model (lighting) are
set separately, so a solid colour or transparent background can still have
realistic studio or HDRI light and reflections.

Background: COLOR | HDRI | SKY | TRANSPARENT, or a built-in surrounding (sea, vessel deck, quayside,
            factory halls, warehouse: see surroundings.py)
Lighting:   PRODUCT | WHITE | DARK | STUDIO (studio light pictures) | HDRI | SKY (offshore surroundings
            are always lit by the sky). The sky is sunny or overcast (sky_weather). The light designs
            and the one-click looks are in core/studio.py (task 0017).
Floor:      NONE | SHADOW (shadow catcher) | VISIBLE  (not used when a surrounding or the ground
            of a 360° photo is the floor)
"""

from __future__ import annotations

import json
import math
import os

import bpy
import numpy as np

from ..core import sea as sea_core
from ..core import studio
from ..core import surroundings as env
from . import build

WORLD_NAME = "FR World"
GROUND_RADIANCE = 4.0   # ground brightness under the physical sky (before the 0.08 strength)
FLOOR_NAME = "FR Floor"
STUDIO_IMAGE = "FR Studio"
FLOOR_MATERIAL = "FR Floor"


# --------------------------------------------------------------------------
# Procedural studio environment (no download needed)
# --------------------------------------------------------------------------

def _studio_pixels(width: int = 2048, height: int = 1024) -> np.ndarray:
    """Equirectangular HDR studio: soft gradient dome + three softboxes + floor bounce."""
    v = (np.arange(height) + 0.5) / height            # 0 bottom .. 1 top (Blender image rows go bottom-up)
    u = (np.arange(width) + 0.5) / width
    lat = (v - 0.5) * math.pi                          # -pi/2 .. pi/2
    lon = (u - 0.5) * 2 * math.pi                      # -pi .. pi
    LON, LAT = np.meshgrid(lon, lat)

    sky = 0.18 + 0.55 * np.clip(np.sin(LAT), 0, 1) ** 0.6   # brighter towards the top
    ground = 0.05 + 0.04 * np.clip(-np.sin(LAT), 0, 1)
    base = np.where(LAT >= 0, sky, ground)
    img = np.repeat(base[:, :, None], 3, axis=2).astype(np.float32)

    def softbox(center_lon, center_lat, w, h, power, tint=(1.0, 1.0, 1.0)):
        dlon = np.angle(np.exp(1j * (LON - center_lon)))
        dlat = LAT - center_lat
        edge = 0.02
        fx = np.clip((w / 2 - np.abs(dlon)) / edge, 0, 1)
        fy = np.clip((h / 2 - np.abs(dlat)) / edge, 0, 1)
        mask = fx * fy
        for c in range(3):
            img[:, :, c] += mask * power * tint[c]

    # key (front-left, high), fill (front-right), rim (back), top strip
    softbox(math.radians(-50), math.radians(35), math.radians(38), math.radians(28), 9.0, (1.0, 0.98, 0.95))
    softbox(math.radians(60), math.radians(20), math.radians(45), math.radians(25), 3.5, (0.95, 0.97, 1.0))
    softbox(math.radians(170), math.radians(30), math.radians(30), math.radians(40), 6.0)
    softbox(0.0, math.radians(80), math.radians(120), math.radians(8), 4.0)
    alpha = np.ones((height, width, 1), dtype=np.float32)
    return np.concatenate([img, alpha], axis=2)


# --------------------------------------------------------------------------
# Pictures from the Fresing assets pack (task 0361): the same names, today's pictures the free fallback
# --------------------------------------------------------------------------

PHOTO_PREFIX = "fresing:"       # a 360° photo setting that names the pack's photo ``hdri:<id>``, not a file


def _scene(scene):
    return scene if scene is not None else getattr(bpy.context, "scene", None)


def _image(idb):
    return idb if isinstance(idb, bpy.types.Image) and idb.size[0] > 0 else None


def pack_light(kind: str, scene=None):
    """The pack's picture of the light ``kind`` (``light:<kind>``): the project's own copy, or brought now (packed at
    2k inside the project, task 0355) when the project uses the pack; None = build today's picture."""
    sc = _scene(scene)
    if sc is None:
        return None
    from . import assets
    return _image(assets.get(sc, "light:" + kind).datablock)


def photo_id(path: str) -> str:
    """The pack's 360° photo a setting names (``fresing:test_hall`` -> ``test_hall``), or ''."""
    if isinstance(path, str) and path.startswith(PHOTO_PREFIX):
        return path[len(PHOTO_PREFIX):].strip()
    return ""


def pack_photo(code_id: str, scene=None):
    """The image of the pack's 360° photo ``hdri:<code_id>``. The user picked it, so it is brought whatever the
    project's source (only with the switch on and the pack there); without it, its fallback's light picture
    (``light:OVERCAST``) or None. Never raises."""
    sc = _scene(scene)
    if sc is None or not code_id:
        return None
    from . import assets
    full = "hdri:" + code_id
    try:
        a = assets.get(sc, full)
        img = _image(a.datablock)
        if img is not None:
            return img
        reg = assets.registry()
        if assets.use_pack() and reg.has(full) and (full, reg.version) not in assets.STATE["refused"]:
            img = _image(assets.bring(sc, full))
            if img is not None:
                return img
        fb = a.code_id if a.id.startswith("light:") else ""
        return look_image(fb, sc) if fb in LOOK_IMAGES else None
    except Exception as exc:  # noqa: BLE001 - a missing photo shows the studio light, never a traceback
        print("Fresing Render (world): the Fresing photo", code_id, "–", exc)
        return None


def photo_brought(code_id: str, scene=None) -> bool:
    """True when the project holds the pack's photo ``hdri:<code_id>`` (brought now if needed) – not its fallback."""
    sc = _scene(scene)
    if sc is None or pack_photo(code_id, sc) is None:
        return False
    from . import assets
    return assets.own_copy(sc, "hdri:" + code_id) is not None


def pack_photos(scene=None) -> list:
    """(setting value, label, picker picture path) of every 360° photo of the pack – the Backgrounds level
    "Fresing". Empty without the pack or with the switch off (Fresing Settings > Assets)."""
    from . import assets
    try:
        reg = assets.registry()
        if reg.pack is None or not assets.use_pack():
            return []
        out = []
        for a in sorted(reg.items("hdri"), key=lambda x: x.code_id):
            label = a.code_id.replace("_", " ").strip().capitalize()
            pic = reg.pack.path(a.picture) if a.picture else ""
            out.append((PHOTO_PREFIX + a.code_id, f"{label}  ·  Fresing", pic))
        return out
    except Exception:  # noqa: BLE001
        return []


def studio_image(scene=None) -> bpy.types.Image:
    img = pack_light("STUDIO", scene)
    if img is not None:
        return img
    img = bpy.data.images.get(STUDIO_IMAGE)
    if img is not None and img.size[0] > 0:
        return img
    w, h = 2048, 1024
    img = bpy.data.images.new(STUDIO_IMAGE, w, h, alpha=True, float_buffer=True)
    img.pixels.foreach_set(_studio_pixels(w, h).ravel())
    img.pack()
    return img


# the light pictures of the looks (task 0017): made once, kept inside the project file
LOOK_IMAGES = {"PRODUCT": ("FR Light product studio", 2048), "WHITE": ("FR Light white studio", 1024),
               "DARK": ("FR Light dark studio", 2048), "OVERCAST": ("FR Light overcast sky", 1024)}


def look_image(kind: str, scene=None) -> bpy.types.Image:
    """The light picture of a look: the pack's under the same name when the project uses the pack (task 0361),
    else today's, made once and kept inside the project file."""
    img = pack_light(kind, scene)
    if img is not None:
        return img
    name, w = LOOK_IMAGES[kind]
    img = bpy.data.images.get(name)
    if img is not None and img.size[0] > 0:
        return img
    h = w // 2
    img = bpy.data.images.new(name, w, h, alpha=True, float_buffer=True)
    img.pixels.foreach_set(studio.env_pixels(kind, w, h).ravel())
    img.pack()
    return img


# --------------------------------------------------------------------------
# World node tree
# --------------------------------------------------------------------------

def _load_hdri(path: str, scene=None):
    if not path:
        return None
    if photo_id(path):
        return pack_photo(photo_id(path), scene)
    path = bpy.path.abspath(path)
    if not os.path.isfile(path):
        return None
    for img in bpy.data.images:
        if bpy.path.abspath(img.filepath) == path:
            return _stamped(img, path)
    return _stamped(bpy.data.images.load(path, check_existing=True), path)


def _stamped(img, path: str):
    """Task 0507: a photo kept from a library or added as one's own carries its ``asset.json`` facts (``fr_lib``)."""
    from . import libraries
    libraries.stamp_from_file(img, path)
    return img


def _env_branch(nt, kind: str, hdri_path: str, rotation_deg: float, strength: float, sun_elev_deg: float, y: float,
                scene=None):
    """Create a light source branch; returns its colour output socket."""
    if kind == "SKY":
        sky = nt.nodes.new("ShaderNodeTexSky")
        sky.location = (-400, y)
        for t in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
            try:
                sky.sky_type = t
                break
            except TypeError:
                continue
        if hasattr(sky, "sun_elevation"):
            sky.sun_elevation = math.radians(sun_elev_deg)
            sky.sun_rotation = math.radians(rotation_deg)
        # Below the horizon the physical sky is black; looking down at a machine that reads
        # as night. Show a neutral ground there instead. (The physical sky types ignore the
        # vector input, so the ground is a colour scaled to the sky's brightness.)
        coord = nt.nodes.new("ShaderNodeTexCoord")
        coord.location = (-1100, y)
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        sep.location = (-900, y)
        nt.links.new(coord.outputs["Generated"], sep.inputs["Vector"])
        below = nt.nodes.new("ShaderNodeMath")
        below.operation = "LESS_THAN"
        below.inputs[1].default_value = -sea_core.SKY_BELOW   # task 0405: the sky meets the curved sea's horizon
        below.location = (-700, y + 120)
        nt.links.new(sep.outputs["Z"], below.inputs[0])
        ground = nt.nodes.new("ShaderNodeMix")
        ground.data_type = "RGBA"
        ground.blend_type = "MIX"
        ground.location = (-250, y)
        g = GROUND_RADIANCE
        ground.inputs["B"].default_value = (g * 1.0, g * 0.97, g * 0.92, 1.0)
        nt.links.new(below.outputs["Value"], ground.inputs["Factor"])
        nt.links.new(sky.outputs["Color"], ground.inputs["A"])
        bg = nt.nodes.new("ShaderNodeBackground")
        bg.location = (-50, y)
        bg.inputs["Strength"].default_value = 0.08 * strength
        nt.links.new(ground.outputs["Result"], bg.inputs["Color"])
        return bg.outputs["Background"]

    img = _load_hdri(hdri_path, scene) if kind == "HDRI" else None
    if kind in LOOK_IMAGES:
        img = look_image(kind, scene)
    if img is None:
        img = studio_image(scene)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    coord.location = (-900, y)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-700, y)
    mapping.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(rotation_deg))
    nt.links.new(coord.outputs["Generated"], mapping.inputs["Vector"])
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.location = (-450, y)
    env.image = img
    nt.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (-150, y)
    bg.inputs["Strength"].default_value = strength
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    return bg.outputs["Background"]


def apply(scene, settings) -> None:
    """Build world + floor from the scene's FR settings (see props.FRSceneSettings)."""
    s = settings
    from . import view_colours
    view_colours.settle(scene, s)            # task 0855a: a sunny place starts a stop darker (new projects)
    if s.true_colours:
        view_colours.apply(scene)            # … and the view shows the colours of the picture before the first render
    world = bpy.data.worlds.get(WORLD_NAME) or bpy.data.worlds.new(WORLD_NAME)
    try:
        world.use_nodes = True
    except Exception:
        pass
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    if nt.animation_data is not None:       # the weather's drivers (task 0109) went with their nodes
        nt.animation_data_clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (600, 0)

    bg_mode = s.background
    light_kind = s.lighting
    if bg_mode == "HDRI":
        light_kind = "HDRI"
    elif bg_mode == "SKY" or bg_mode in env.SKY_LIT:
        light_kind = "SKY"
    if light_kind == "SKY" and s.sky_weather == "OVERCAST":
        light_kind = "OVERCAST"
    light_path = s.hdri_path if bg_mode == "HDRI" else s.light_hdri_path
    from . import weather
    if weather.sky_on(scene):               # task 0109: the sky by the clock, clouds, haze, the night
        from . import weather_sky
        light = weather_sky.world_branch(nt, scene, s, 0)
    else:
        light = _env_branch(nt, light_kind, light_path, s.light_rotation, s.light_strength, s.sun_elevation, 0,
                            scene=scene)

    scene.render.film_transparent = bg_mode == "TRANSPARENT"

    if bg_mode in ("HDRI", "SKY", "TRANSPARENT") or bg_mode in env.BUILT:
        nt.links.new(light, out.inputs["Surface"])
    else:  # solid colour seen by the camera, studio/HDRI light everywhere else
        cam_bg = nt.nodes.new("ShaderNodeBackground")
        cam_bg.location = (-150, 250)
        cam_bg.inputs["Color"].default_value = (*s.background_color[:3], 1.0)
        cam_bg.inputs["Strength"].default_value = 1.0
        lp = nt.nodes.new("ShaderNodeLightPath")
        lp.location = (-150, 500)
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.location = (300, 0)
        nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
        nt.links.new(light, mix.inputs[1])
        nt.links.new(cam_bg.outputs["Background"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    scene.view_settings.exposure = s.exposure
    _surroundings_and_after(scene, s)
    from . import soil
    soil.after_world(scene)                 # task 0861b: a floor just made makes room for the live ground's bed
    from . import ground_cut
    ground_cut.after_world(scene)           # task 0869b: … and is cut open where one looks into the ground


def apply_sea(scene, settings) -> None:
    """Task 0554: only the sea's own numbers changed (Hs, Tp, an ocean type, the swell …): the surroundings and what
    follows them, as ``apply`` – but the world's nodes stay. Making them again (``apply``) made Blender rebuild its
    relations: 1.4 s at 25k objects, ~5 s at 100k, every time Hs was typed. A scene without the app's world: ``apply``."""
    world = bpy.data.worlds.get(WORLD_NAME)
    if world is None or scene.world != world or world.node_tree is None or not len(world.node_tree.nodes):
        apply(scene, settings)
        return
    _surroundings_and_after(scene, settings)


def _surroundings_and_after(scene, s) -> None:
    """The end of ``apply``: the surroundings (at a built animation's first frame), the floor, the weather."""
    from . import weather
    from . import surroundings
    try:
        if _rebuilt_when_built(scene, s):
            # task 0160: a built animation's surroundings are made again at its first frame, as Build makes them –
            # measured at a late frame of the demo the sea came 0.24 m lower and the vessel's waves had another phase,
            # so the cables worked out again for it were not what a Build gives
            from . import flex
            with flex.at_first_frame(scene):
                surroundings.ensure(scene, s)
        else:
            surroundings.ensure(scene, s)
    except Exception as exc:            # a broken surrounding must never stop a render
        print("Fresing Render: surroundings not built:", exc)
    from . import underwater
    underwater.settings_changed(scene)      # task 0841: a camera in the water sees the sea from inside
    update_floor(scene, s)
    try:                                    # task 0109: lamps, looks, rain and snow follow (or go when it is off)
        weather.after_world(scene)
    except Exception as exc:
        print("Fresing Render: weather not set up:", exc)


def _rebuilt_when_built(scene, s) -> bool:
    """True when the animation is built and the surroundings are about to be made again (their settings changed)."""
    if not getattr(s, "anim_baked", "") or scene.frame_current == scene.frame_start and not scene.frame_subframe:
        return False
    from . import surroundings
    try:
        kind = surroundings.wanted(s)
        if not kind:
            return False
        root = surroundings.root_object()
        key = json.dumps(surroundings._settings_key(s, kind), sort_keys=True)
        return root is None or root.get("fr_key") != key
    except Exception:  # noqa: BLE001 - when in doubt: at the first frame
        return True


# --------------------------------------------------------------------------
# Floor
# --------------------------------------------------------------------------

def _floor_material(color) -> bpy.types.Material:
    mat = bpy.data.materials.get(FLOOR_MATERIAL) or bpy.data.materials.new(FLOOR_MATERIAL)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (*color[:3], 1.0)
    bsdf.inputs["Roughness"].default_value = 0.55
    mat.diffuse_color = (*color[:3], 1.0)
    return mat


def _set(ob, attr: str, v) -> None:
    """``ob.attr = v`` only on a change (task 0554: an object's visibility set again – even to what it is – makes
    Blender rebuild its relations: 1.7 s at 25k objects, at every change of the sea or the light)."""
    if getattr(ob, attr) != v:
        setattr(ob, attr, v)


def update_floor(scene, s) -> None:
    from . import surroundings
    floor = bpy.data.objects.get(FLOOR_NAME)
    if s.floor == "NONE" or surroundings.wanted(s):     # the surroundings bring their own floor
        if floor is not None:
            _set(floor, "hide_render", True)
            _set(floor, "hide_viewport", True)
        return
    from . import logic
    mn, mx = logic.cached_bounds(scene)
    size = float(np.max(mx - mn)) if s.bounds_valid else 2.0
    center = (mn + mx) / 2
    if floor is None:
        me = bpy.data.meshes.new(FLOOR_NAME)
        r = 1.0
        me.from_pydata([(-r, -r, 0), (r, -r, 0), (r, r, 0), (-r, r, 0)], [], [(0, 1, 2, 3)])
        floor = bpy.data.objects.new(FLOOR_NAME, me)
        scene.collection.objects.link(floor)
        floor["fr_helper"] = True
    elif floor.name not in scene.collection.objects and not any(floor.name in c.objects for c in scene.collection.children_recursive):
        scene.collection.objects.link(floor)
    _set(floor, "hide_render", False)
    _set(floor, "hide_viewport", False)
    _set(floor, "hide_select", True)
    pin = scene.get("fr_floor_pin_z")          # a queued picture of an animation frame: the video's floor (0060)
    floor.location = (center[0], center[1], float(pin) if pin is not None else mn[2] - s.floor_offset)
    floor.scale = (size * 4, size * 4, 1)
    _set(floor, "is_shadow_catcher", s.floor == "SHADOW")
    color = s.floor_color if s.floor_use_own_color else s.background_color
    mat = _floor_material(color)
    if floor.data.materials:
        if floor.data.materials[0] != mat:
            floor.data.materials[0] = mat
    else:
        floor.data.materials.append(mat)
    _set(floor, "display_type", "WIRE" if s.floor == "SHADOW" else "TEXTURED")
