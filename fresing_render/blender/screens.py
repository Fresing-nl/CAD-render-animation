"""Screens (PROTOTYPE of prep 0579b – branch prep/0579b-screens-s2 only, never merged).

Proves in Blender 5.2.3 the parts of task 0579b the study did not wire up in the app's own terms:

* **the carrier** – a video's bytes kept inside the project in a hidden packed Image (``carry``), written out to
  ``<cache>/screens/<sha256>.<ext>`` when a project opens (``on_load``, a ``load_post`` handler – also in the render
  queue's background Blender, which registers the app before it opens the saved copy) and the screen's movie Image
  pointed there (``write_out`` / ``relink``);
* **a video's numbers** – frame rate and length from a MovieClip loaded for a moment (``video_info``; an Image has no
  frame rate);
* **one frame as a picture** – ``frame_pixels``: a helper Image + an IMAGE texture whose ``image_user.frame_current``
  is set and ``evaluate``d; ``Image.pixels`` then holds exactly that frame (no render, no graphics card);
* **a screen on a CAD face** – ``add_on_face``: decals' anchor frame, the face's ordered outline and its holes
  (``core/screens.face_outline``), the largest rectangle (``fit_in``), a quad 0.2 mm over the face as a child of the part
  with decals' MAX hide drivers;
* **the material** – Principled (glass numbers), emission = standby picture or the video by the keyed object property
  ``fr_screen_state``; strength = the scene's ``fr_screen_light`` (Attribute VIEW_LAYER, set from the light look) ×
  the object's ``fr_screen_bright`` (Attribute OBJECT, the slider) × (state > 0); one Image per screen (EEVEE);
* **the start** – the screen's start state as the plan's ``Event(0, …)``, keys from ``core/screens.plan_keys``.

Settings live as plain custom properties here; the build puts them in a property group (DESIGN.md).
"""

from __future__ import annotations

import hashlib
import os

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import decal_geometry as G
from ..core import screens as core
from . import build, decals

KIND = "screen"                       # fr_kind of a screen object
CARRIER_TAG = "fr_video_sha"          # on the carrier Image: sha256 of the bytes
MOVIE_TAG = "fr_screen_video"         # on a screen's movie Image: the sha256 it plays
LIGHT_PROP = "fr_screen_light"        # scene: emission strength of the light class (VIEW_LAYER attribute)
STATE_PROP = "fr_screen_state"        # object: OFF / STANDBY / VIDEO / PICTURE (keyed CONSTANT)
BRIGHT_PROP = "fr_screen_bright"      # object: the slider 0.25 – 4
INSIDE_MAX = 100 * 1024 * 1024        # pick 1: inside the project up to 100 MB


# ------------------------------------------------------------------------------------------------- the video's file
def cache_dir() -> str:
    from .ops_import import cache_root
    d = os.path.join(cache_root(), "screens")
    os.makedirs(d, exist_ok=True)
    return d


def carry(path: str):
    """The carrier of a video file (made once per content): an Image of source FILE packed with the file's bytes."""
    with open(path, "rb") as f:
        data = f.read()
    sha = hashlib.sha256(data).hexdigest()
    for im in bpy.data.images:
        if im.get(CARRIER_TAG) == sha and im.packed_file is not None:
            return im
    ext = os.path.splitext(path)[1].lower() or ".mp4"
    im = bpy.data.images.new(f"FR video {os.path.basename(path)}", 1, 1)
    im.source = "FILE"
    im.pack(data=data, data_len=len(data))
    im.use_fake_user = True
    im[CARRIER_TAG] = sha
    im["fr_video_ext"] = ext
    im["fr_video_name"] = os.path.basename(path)
    return im


def out_path(carrier) -> str:
    return os.path.join(cache_dir(), carrier[CARRIER_TAG] + carrier.get("fr_video_ext", ".mp4"))


def write_out(carrier) -> str:
    """The carrier's bytes as a file in the cache (written once; a half-written file never takes the name)."""
    return _write(carrier)[0]


def _write(carrier) -> tuple[str, bool]:
    """(path, written now)."""
    path = out_path(carrier)
    pf = carrier.packed_file
    if pf is None:
        return "", False
    if os.path.exists(path) and os.path.getsize(path) == pf.size:
        return path, False
    tmp = path + ".part"
    with open(tmp, "wb") as f:
        f.write(pf.data)
    os.replace(tmp, path)
    return path, True


def relink(scene=None) -> int:
    """Every screen's movie Image pointed at its carrier's file in the cache. Returns how many were pointed."""
    by_sha = {im[CARRIER_TAG]: im for im in bpy.data.images if CARRIER_TAG in im and im.packed_file is not None}
    n = 0
    for im in bpy.data.images:
        sha = im.get(MOVIE_TAG)
        if sha and sha in by_sha:
            path, written = _write(by_sha[sha])
            if path and bpy.path.abspath(im.filepath) != path:
                im.filepath = path               # (setting the path reloads it)
            elif written:
                im.reload()                      # it was looked for at the open, before the file was there
            n += 1
    return n


@persistent
def on_load(_dummy=None):
    try:
        relink()
    except Exception as exc:  # noqa: BLE001
        print(f"Fresing Render: screens' videos not written out: {exc}")


def install():
    if on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(on_load)


def uninstall():
    if on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(on_load)


def video_info(path: str) -> tuple[float, int, int, int]:
    """(frame rate, frames, width, height) of a video, from a MovieClip loaded for a moment."""
    clip = bpy.data.movieclips.load(path, check_existing=False)
    try:
        return float(clip.fps), int(clip.frame_duration), int(clip.size[0]), int(clip.size[1])
    finally:
        bpy.data.movieclips.remove(clip)


def frame_pixels(path: str, frame: int) -> np.ndarray:
    """The video's frame ``frame`` (0-based) as an (h, w, 4) float array, top row first. A helper Image of its own,
    so no screen's Image changes the frame it holds."""
    img = bpy.data.images.load(path, check_existing=False)
    tex = bpy.data.textures.new("FR screen still", "IMAGE")
    try:
        tex.image = img
        tex.image_user.frame_start = 1
        tex.image_user.frame_duration = max(1, img.frame_duration)
        tex.image_user.frame_current = frame + 1
        tex.evaluate((0.5, 0.5, 0.0))
        w, h = img.size
        a = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(a)
        return a.reshape(h, w, 4)[::-1]
    finally:
        bpy.data.textures.remove(tex)
        bpy.data.images.remove(img)


# ------------------------------------------------------------------------------------------------------- the light
def light_class(scene) -> str:
    s = scene.fresing
    return core.light_class(s.lighting, s.background, s.sky_weather)


def update_light(scene) -> float:
    """The scene's screen light (read by every screen's material) from its light look; set only on change."""
    v = core.strength(light_class(scene), 1.0)
    if scene.get(LIGHT_PROP) != v:
        scene[LIGHT_PROP] = v
    return v


# ---------------------------------------------------------------------------------------------------- the material
def _attr(nt, name, kind):
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_type = kind
    a.attribute_name = name
    return a


def make_material(name: str, movie, standby, glass_id: str = core.FACE_GLASS):
    g = core.GLASS[glass_id]
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.004, 0.004, 0.004, 1)
    bsdf.inputs["Roughness"].default_value = g.roughness
    bsdf.inputs["Specular IOR Level"].default_value = g.specular
    bsdf.inputs["Coat Weight"].default_value = g.coat
    bsdf.inputs["Coat Roughness"].default_value = g.coat_roughness
    bsdf.inputs["Coat Tint"].default_value = (g.tint, g.tint, g.tint, 1)
    uv = nt.nodes.new("ShaderNodeUVMap")
    vid = nt.nodes.new("ShaderNodeTexImage")
    vid.name = "Video"
    vid.image = movie
    vid.extension = "CLIP"
    vid.interpolation = "Linear"
    iu = vid.image_user
    iu.frame_start = 1
    iu.frame_duration = max(1, movie.frame_duration)
    iu.use_auto_refresh = True
    sb = nt.nodes.new("ShaderNodeTexImage")
    sb.name = "Standby"
    sb.image = standby
    nt.links.new(uv.outputs["UV"], vid.inputs["Vector"])
    state = _attr(nt, STATE_PROP, "OBJECT")
    light = _attr(nt, LIGHT_PROP, "VIEW_LAYER")
    bright = _attr(nt, BRIGHT_PROP, "OBJECT")
    is_video = nt.nodes.new("ShaderNodeMath")
    is_video.operation = "COMPARE"
    is_video.inputs[1].default_value = core.VIDEO
    is_video.inputs[2].default_value = 0.5
    nt.links.new(state.outputs["Fac"], is_video.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(is_video.outputs[0], mix.inputs["Factor"])
    nt.links.new(sb.outputs["Color"], mix.inputs["A"])
    nt.links.new(vid.outputs["Color"], mix.inputs["B"])
    on = nt.nodes.new("ShaderNodeMath")
    on.operation = "GREATER_THAN"
    on.inputs[1].default_value = 0.5
    nt.links.new(state.outputs["Fac"], on.inputs[0])
    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    nt.links.new(on.outputs[0], m1.inputs[0])
    nt.links.new(light.outputs["Fac"], m1.inputs[1])
    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    nt.links.new(m1.outputs[0], m2.inputs[0])
    nt.links.new(bright.outputs["Fac"], m2.inputs[1])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Emission Color"])
    nt.links.new(m2.outputs[0], bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------------------------- a screen on a face
def face_outline_2d(part, face: int, fr: dict):
    """(outer loop, holes) of a flat CAD face in the anchor's face frame (metres)."""
    pos, _nrm = decals.face_triangles(decals.cad_mesh(part), face)
    q = np.round(pos / 1e-7).astype(np.int64)
    count: dict = {}
    pts: dict = {}
    for t in range(len(pos)):
        for i in range(3):
            a, b = tuple(q[t, i]), tuple(q[t, (i + 1) % 3])
            k = (a, b) if a < b else (b, a)
            count[k] = count.get(k, 0) + 1
            pts[a], pts[b] = pos[t, i], pos[t, (i + 1) % 3]
    border = [(pts[a], pts[b]) for (a, b), c in count.items() if c == 1]
    flat = np.array([p for seg in border for p in seg]).reshape(-1, 3)
    xy, _ = G.chart(flat, fr)
    segs = [(tuple(xy[2 * i]), tuple(xy[2 * i + 1])) for i in range(len(border))]
    return core.face_outline(segs)


def quad_mesh(name: str, fr: dict, rect: core.Rect, video_aspect: float, fit: str = core.DEFAULT_FIT):
    a, r, u, n = (np.asarray(fr[k]) for k in ("anchor", "right", "up", "normal"))
    corners = [a + x * r + y * u + n * G.OFFSET for x, y in rect.corners()]
    u0, v0, u1, v1 = core.video_uv(rect.w / rect.h, video_aspect, fit)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(c) for c in corners], [], [(0, 1, 2, 3)])
    uvl = me.uv_layers.new(name="UV")
    for li, (uu, vv) in enumerate(((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
        uvl.data[li].uv = (uu, vv)
    return me


def add_on_face(scene, part, face: int, point, normal, video_path: str, standby_path: str, aspect=16 / 9,
                start: str = core.PLAY, view_up=None):
    """A screen on a CAD face playing a video from the animation's start. Returns the screen object."""
    if decals.wraps_round(part, face):
        raise ValueError("Screens go on flat faces")
    up = decals._upright(normal, decals.up_hints(part, view_up))
    fr = G.frame(point, normal, up, None)
    got = face_outline_2d(part, face, fr)
    if got is None:
        raise ValueError("This face has no outline a screen can fit in")
    outer, holes = got
    rect = core.fit_in(outer, aspect, margin=core.face_margin(outer), holes=holes)
    carrier = carry(video_path)
    fps, frames, w, h = video_info(video_path)
    movie = bpy.data.images.load(write_out(carrier), check_existing=False)   # one Image per screen (EEVEE)
    movie[MOVIE_TAG] = carrier[CARRIER_TAG]
    standby = bpy.data.images.load(standby_path, check_existing=True)
    if standby.packed_file is None:
        standby.pack()
    mat = make_material(f"FR screen on {part.name}", movie, standby)
    me = quad_mesh(f"FR screen {part.name}", fr, rect, w / h)
    me.materials.append(mat)
    ob = bpy.data.objects.new(f"Screen on {part.get(build.PROP_NAME, part.name)}", me)
    (list(part.users_collection) or [scene.collection])[0].objects.link(ob)
    ob.parent = part
    ob[build.PROP_KIND] = KIND
    ob[decals.PROP_OFF] = 0
    ob[STATE_PROP] = core.OFF
    ob[BRIGHT_PROP] = 1.0
    ob.hide_select = True
    ob.visible_shadow = False
    decals._add_hide_driver(ob, part, "hide_render")
    decals._add_hide_driver(ob, part, "hide_viewport")
    update_light(scene)
    s = scene
    plan = core.Plan(film_fps=s.render.fps / s.render.fps_base, video_fps=fps, video_frames=frames,
                     film_frames=s.frame_end - s.frame_start + 1, first_frame=s.frame_start,
                     events=[core.Event(0.0, start, 0.0 if start == core.PLAY else None)])
    write_keys(ob, plan)
    ob["fr_screen_rect"] = (rect.x0, rect.y0, rect.x1, rect.y1)
    return ob


def write_keys(ob, plan: core.Plan) -> None:
    """The plan's offset keys on the video node's image user and its state keys on the object."""
    mat = ob.data.materials[0]
    iu = mat.node_tree.nodes["Video"].image_user
    iu.frame_start = plan.first_frame
    iu.use_cyclic = plan.loop
    offs, states = core.plan_keys(plan)
    path = 'nodes["Video"].image_user.frame_offset'
    nt = mat.node_tree
    for f, v, interp in offs:
        iu.frame_offset = int(v)
        nt.keyframe_insert(path, frame=f)
    for f, v, _interp in states:
        ob[STATE_PROP] = int(v)
        ob.keyframe_insert(f'["{STATE_PROP}"]', frame=f)
    for idb, keys in ((nt, offs), (ob, states)):
        ad = idb.animation_data
        for fc in _fcurves(ad):
            for kp, (_f, _v, interp) in zip(fc.keyframe_points, keys):
                kp.interpolation = interp


def _fcurves(ad):
    act = ad.action if ad else None
    if act is None:
        return []
    try:                                     # 5.x layered actions
        slot = ad.action_slot
        for layer in act.layers:
            for strip in layer.strips:
                cb = strip.channelbag(slot)
                if cb is not None:
                    return list(cb.fcurves)
    except AttributeError:
        pass
    return list(getattr(act, "fcurves", []))


def lighter_copy(src: str, out: str, width: int = core.LIGHTER_ABOVE_PX) -> str:
    """A smaller copy of a video (pick 2: "Make a lighter copy" above 1920 px) made by Blender's own video editor in a
    scene of its own: the strip scaled to the new width, Standard view (colours as they are), H.264, no sound, the
    same frame rate and frame count. Returns the file written."""
    fps, n, sw, sh = video_info(src)
    sc = bpy.data.scenes.new("FR lighter copy")
    try:
        sc.render.fps, sc.render.fps_base = round(fps), round(fps) / fps
        sc.frame_start, sc.frame_end = 1, n
        st = sc.sequence_editor_create().strips.new_movie("video", src, channel=1, frame_start=1)
        r = sc.render
        r.resolution_x, r.resolution_y, r.resolution_percentage = width, max(2, round(sh * width / sw / 2) * 2), 100
        st.transform.scale_x = st.transform.scale_y = width / sw
        sc.view_settings.view_transform = "Standard"
        r.use_sequencer, r.use_compositing = True, False
        r.image_settings.media_type = "VIDEO"        # 5.x: the video formats are behind the media type
        r.image_settings.file_format = "FFMPEG"
        r.ffmpeg.format, r.ffmpeg.codec = "MPEG4", "H264"
        r.ffmpeg.constant_rate_factor, r.ffmpeg.audio_codec = "HIGH", "NONE"
        r.filepath = out
        r.use_file_extension = False
        bpy.ops.render.render(animation=True, scene=sc.name)
        return out
    finally:
        bpy.data.scenes.remove(sc)
