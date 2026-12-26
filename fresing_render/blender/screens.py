"""Screens: a video playing on a flat face of the model (task 0579b0 – the API; study 0579, prep 0579b).

Where things are stored (as decals, ``decals.py``)
--------------------------------------------------
* A screen on every copy of a part: an item of ``Mesh.fresing_screens`` on the part's CAD mesh; on one copy only: an
  item of ``Object.fresing_screens`` on that copy. Each item (``FRScreen``) holds the user's choices: the face, a point
  on it (``anchor``), the face's ``normal`` and the screen's ``up`` (part coordinates), the rectangle ``rect`` in that
  face frame, shape, fit, glass, brightness, the start state, the video (``video`` = its **carrier**, or
  ``video_beside``) and the still picture.
* What shows: one quad mesh per item ("FR screen <name>", shared by the copies, 0.2 mm over the face; a second quad
  in front for the rugged cover glass), one material per item, one movie Image per item (EEVEE: one Image per screen),
  and per copy an object, child of the part (``decals.new_child``), ``fr_kind = "screen"``, ``fr_screen = key``,
  ``fr_on_face`` (a click on it counts as a click on that face, ``decals.surface_hit``), hidden with its part.
* **The carrier** – a video's bytes kept inside the project: a hidden Image of source FILE packed with the file's bytes
  (``fr_video_sha`` = their sha256). When a project opens (``load_post``, also in the render queue's background
  Blender) the bytes are written to ``<cache>/screens/<sha>.<ext>`` once and every screen's movie Image is pointed
  there (``relink``). Above ``INSIDE_MAX`` a video stays beside the project (``video_beside``, task 0579b3).
* **Light** – the material's emission strength = (state on) x the scene's ``fr_screen_light`` (an Attribute node of
  type VIEW_LAYER, set from the light look by this module's own depsgraph handler, only on change) x the object's
  ``fr_screen_bright`` (the slider). Nothing touches a material when the light look changes.
* **Keys** – the start state as the play plan's first event (``core/screens.Plan``) → keys on the movie node's
  ``image_user.frame_offset`` (the material's node tree) and on each object's ``fr_screen_state``. The offset curve
  extrapolates LINEAR after its last key, so a longer film needs no new keys; a change of the film's frame rate or
  first frame writes every screen's keys again (the stamp ``fr_screen_keys`` on the scene, the same handler).
* Everything but the choices is derived: made again by ``rebuild`` / ``sync`` / ``write_keys``.
"""

from __future__ import annotations

import hashlib
import os
import uuid

import bpy
import numpy as np
from bpy.app.handlers import persistent
from bpy.props import (BoolProperty, CollectionProperty, EnumProperty, FloatProperty, FloatVectorProperty,
                       IntProperty, PointerProperty, StringProperty)

from ..core import decal_geometry as G
from ..core import screens as core
from . import build, decals

KIND = "screen"                       # fr_kind of a screen object
PROP_KEY = "fr_screen"                # on a screen object: the key of its screen
PROP_OFF = decals.PROP_OFF            # on a screen object: 1 when the screen is switched off in the list
ON_FACE = decals.ON_FACE              # on a screen object: the CAD face it lies on
CARRIER_TAG = "fr_video_sha"          # on a carrier Image: sha256 of the video's bytes
CARRIER_EXT = "fr_video_ext"          # on a carrier Image: the file's ending (".mp4")
CARRIER_NAME = "fr_video_name"        # on a carrier Image: the file's name as the user picked it
MOVIE_TAG = "fr_screen_video"         # on a screen's movie Image: the sha256 of the carrier it plays
MOVIE_INFO = "fr_video_info"          # on a screen's movie Image: (fps, frames, width, height)
STANDBY_TAG = "fr_screen_standby"     # on the project's one standby picture
MATERIAL_TAG = "fr_screen_material"   # on a screen's material
MESH_TAG = "fr_screen_mesh"           # on a screen's quad mesh
COVER_TAG = "fr_screen_cover"         # on the shared material of the rugged cover glass
LIGHT_PROP = "fr_screen_light"        # scene: the light class's emission strength (VIEW_LAYER attribute)
KEYS_STAMP = "fr_screen_keys"         # scene: (fps, first frame) the screens' keys were written for
STATE_PROP = "fr_screen_state"        # object: OFF / STANDBY / VIDEO / PICTURE (keyed CONSTANT)
BRIGHT_PROP = "fr_screen_bright"      # object: the slider 0.25 – 4
INSIDE_MAX = 100 * 1024 * 1024        # pick 1: a video up to 100 MB goes inside the project
OFFSET_PATH = 'nodes["Video"].image_user.frame_offset'

# The operators of the screen pieces (P1 – P3 draw each other's buttons by these ids).
OP_ADD, OP_REMOVE, OP_TURN = "fresing.screen_add", "fresing.screen_remove", "fresing.screen_turn"          # 0579b1
OP_WINDOW, OP_PICK, OP_VIEW = "fresing.screens_window", "fresing.screen_pick", "fresing.screen_view"      # 0579b2
OP_VIDEO, OP_BESIDE, OP_LIGHTER = "fresing.screen_video", "fresing.screen_beside", "fresing.screen_lighter"  # 0579b3

# Explicit numbers: Blender stores an enum by its number (tests/data/compat/fields.json freezes them).
SHAPE_ITEMS = [
    ("W16_9", "16:9", "Wide screen: most monitors, TVs and HMI panels", 0),
    ("W16_10", "16:10", "A little taller than 16:9: many tablets and office monitors", 1),
    ("W4_3", "4:3", "The older square-ish shape: older HMI panels", 2),
    ("W21_9", "21:9", "Ultra-wide: control-room and curved monitors", 3),
    ("OWN", "Own", "Your own shape: type its width and height", 4),
]
SHAPE_ASPECT = {"W16_9": "16:9", "W16_10": "16:10", "W4_3": "4:3", "W21_9": "21:9"}
FIT_ITEMS = [
    ("FIT", "Fit", "The whole video, with black bars where its shape differs from the screen's", 0),
    ("FILL", "Fill", "The screen full, the video's edges cut off where its shape differs", 1),
    ("STRETCH", "Stretch", "The whole video stretched to the screen's shape", 2),
]
GLASS_ITEMS = [(k, g.title, g.note, i) for i, (k, g) in enumerate(
    (k, core.GLASS[k]) for k in ("MATT", "GLOSSY", "FILM", "RUGGED", "DARK", "BARE"))]
START_ITEMS = [
    ("OFF", "Off", "The screen is dark at the start: you see its glass", core.OFF),
    ("STANDBY", "Standby", "A calm standby picture made by the app", core.STANDBY),
    ("VIDEO", "Video", "The video plays from the start of the animation", core.VIDEO),
    ("PICTURE", "Picture", "A still picture you pick", core.PICTURE),
]
_START_EVENT = {"OFF": core.TURN_OFF, "STANDBY": core.GO_STANDBY, "VIDEO": core.PLAY, "PICTURE": core.SHOW_PICTURE}


# =============================================================================
# what a screen is (stored in the project)
# =============================================================================

_GUARD: set = set()


def _changed(what: str):
    """Update callback: what shows the screen follows a changed setting."""
    def update(self, context):
        if self.key in _GUARD:
            return
        try:
            if what == "shape":
                refit(self)
            elif what == "mesh":
                rebuild(self)
            elif what == "material":
                update_material(self)
            elif what == "keys":
                write_keys(self)
            elif what == "objects":
                for ob in objects_of(self):
                    _object_values(ob, self)
            elif what == "name":
                from .steps import screen as screen_step
                screen_step.forget()                 # task 0579d: the steps' labels
                for ob in objects_of(self):
                    ob.name = _object_name(self, ob.parent)
        except Exception as exc:          # a setting must never break the panel
            print("Fresing screen:", exc)
    return update


def _set_quiet(item, attr: str, value) -> None:
    """Set a setting without running its update."""
    _GUARD.add(item.key)
    try:
        setattr(item, attr, value)
    finally:
        _GUARD.discard(item.key)


class FRScreen(bpy.types.PropertyGroup):
    # ---- identity ----
    name: StringProperty(name="Name", default="Screen", update=_changed("name"),
                         description="Name of this screen in the lists (only for you: it is not shown on the model)")
    key: StringProperty()

    # ---- where it lies (part coordinates) ----
    face: IntProperty(default=-1)
    anchor: FloatVectorProperty(size=3)
    normal: FloatVectorProperty(size=3, default=(0.0, 0.0, 1.0))
    up: FloatVectorProperty(size=3, default=(0.0, 1.0, 0.0))
    rect: FloatVectorProperty(size=4, unit="LENGTH", default=(-0.08, -0.045, 0.08, 0.045))   # x0, y0, x1, y1 (m)

    # ---- its shape and the video on it ----
    shape: EnumProperty(name="Shape", items=SHAPE_ITEMS, default="W16_9", update=_changed("shape"),
                        description="The screen's shape (width : height). The screen is made as large as fits on "
                                    "its face in this shape")
    own_w: FloatProperty(name="Width", default=16.0, min=0.1, max=1000.0, update=_changed("shape"),
                         description="Your own shape: the width part (16 for 16:9)")
    own_h: FloatProperty(name="Height", default=9.0, min=0.1, max=1000.0, update=_changed("shape"),
                         description="Your own shape: the height part (9 for 16:9)")
    turned: BoolProperty(name="Turned 90°", default=False, update=_changed("shape"),
                         description="A portrait screen: the shape stands on its short side. The video stays upright")
    fit: EnumProperty(name="Fit", items=FIT_ITEMS, default="FIT", update=_changed("mesh"),
                      description="How the video fills the screen when their shapes differ")
    glass: EnumProperty(name="Glass", items=GLASS_ITEMS, default=core.FACE_GLASS, update=_changed("mesh"),
                        description="The glass in front of the picture: how it reflects the room")
    brightness: FloatProperty(name="Brightness", default=1.0, min=core.SLIDER_MIN, max=core.SLIDER_MAX,
                              update=_changed("objects"),
                              description="How bright the screen shines, on top of what the scene's light asks "
                                          "(1 = as a real screen would be set in this light)")

    # ---- what it shows when the animation starts ----
    start: EnumProperty(name="At the start", items=START_ITEMS, default="VIDEO", update=_changed("keys"),
                        description="What the screen shows when the animation starts")
    start_at: FloatProperty(name="Start at", default=0.0, min=0.0, unit="TIME_ABSOLUTE", update=_changed("keys"),
                            description="Where in the video it starts playing (seconds)")
    loop: BoolProperty(name="Loop", default=True, update=_changed("keys"),
                       description="The video starts again at its end. Off: it stops on its last frame")
    speed: FloatProperty(name="Speed", default=1.0, min=0.25, max=4.0, update=_changed("keys"),
                         description="How fast the video plays (1 = its own speed)")
    video: PointerProperty(type=bpy.types.Image)                # the carrier (inside the project)
    video_beside: StringProperty(name="Video", subtype="FILE_PATH",
                                 description="A video kept beside the project (above 100 MB): where it is")
    picture: PointerProperty(type=bpy.types.Image)              # "Show a picture": a still kept inside the project
    hidden: BoolProperty(name="Off", default=False, update=_changed("objects"),
                         description="Switches the screen off in the view and in renders (it is kept)")
    lost: BoolProperty(default=False)             # its face changed in a model update: place it again

    # ---- what shows it (made again from the settings above) ----
    mesh: PointerProperty(type=bpy.types.Mesh)
    material: PointerProperty(type=bpy.types.Material)
    movie: PointerProperty(type=bpy.types.Image)
    standby: PointerProperty(type=bpy.types.Image)


class FRScreenSettings(bpy.types.PropertyGroup):
    """5 Scene & Render > Screens: how the next screen is added."""
    only_copy: BoolProperty(
        name="Only this copy", default=False,
        description="The screen goes on the copy you click only. Off: on every copy of that part")
    placing: BoolProperty(default=False)
    count: IntProperty(default=0)                 # screens in the project (for the panel header)


REGISTERS_ITSELF = True                     # task 0585e: its register() registers CLASSES (blender/registry.py)
CLASSES = (FRScreen, FRScreenSettings)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.Mesh.fresing_screens = CollectionProperty(type=FRScreen)
    bpy.types.Object.fresing_screens = CollectionProperty(type=FRScreen)
    bpy.types.Scene.fresing_screen = PointerProperty(type=FRScreenSettings)
    install()
    from . import screen_models                 # task 0579e: the ready-made screens' choices
    screen_models.register()


def unregister():
    from . import screen_models
    try:
        screen_models.unregister()
    except (RuntimeError, AttributeError):
        pass
    uninstall()
    for owner, attr in ((bpy.types.Scene, "fresing_screen"), (bpy.types.Object, "fresing_screens"),
                        (bpy.types.Mesh, "fresing_screens")):
        if hasattr(owner, attr):
            delattr(owner, attr)
    for c in reversed(CLASSES):
        try:
            bpy.utils.unregister_class(c)
        except RuntimeError:
            pass


# =============================================================================
# finding screens
# =============================================================================


def is_screen(ob) -> bool:
    return ob is not None and ob.get(build.PROP_KIND) == KIND


def on_all_copies(item) -> bool:
    return isinstance(item.id_data, bpy.types.Mesh)


def part_mesh(item):
    owner = item.id_data
    return decals.cad_mesh(owner) if isinstance(owner, bpy.types.Object) else owner


def users(item) -> list:
    """The part copies this screen is on."""
    owner = item.id_data
    if isinstance(owner, bpy.types.Object):
        return [owner]
    return [ob for ob in bpy.data.objects if ob.type == "MESH" and ob.data is not None
            and ob.get(build.PROP_KIND) == "part" and (ob.data is owner or decals.cad_mesh(ob) is owner)]


def items_of(part) -> list:
    """Screens on this copy: those on every copy first, then those on this copy only."""
    if part is None or part.type != "MESH" or part.data is None:
        return []
    return list(decals.cad_mesh(part).fresing_screens) + list(part.fresing_screens)


def all_screens(scene=None) -> list[tuple]:
    """(part copy to show it on, screen) for every screen in the file (``scene``: only parts in that scene)."""
    names = {o.name for o in scene.objects} if scene is not None else None
    out = []
    first_user: dict = {}
    meshes = [me for me in bpy.data.meshes if len(me.fresing_screens)]
    wanted = {me.name for me in meshes}
    for ob in bpy.data.objects:
        if ob.type != "MESH" or ob.data is None or ob.get(build.PROP_KIND) != "part":
            continue
        if names is not None and ob.name not in names:
            continue
        if wanted:
            me = decals.cad_mesh(ob)
            if me.name in wanted:
                first_user.setdefault(me.name, ob)
        for it in ob.fresing_screens:
            out.append((ob, it))
    for me in meshes:
        ob = first_user.get(me.name)
        if ob is None and names is not None:
            continue
        for it in me.fresing_screens:
            out.append((ob, it))
    return out


def find(key: str):
    """(part copy, screen) with this key, or (None, None)."""
    if not key:
        return None, None
    for me in bpy.data.meshes:
        for it in me.fresing_screens:
            if it.key == key:
                us = users(it)
                return (us[0] if us else None), it
    for ob in bpy.data.objects:
        for it in ob.fresing_screens:
            if it.key == key:
                return ob, it
    return None, None


def find_on(part_name: str, key: str):
    """The screen with this key among those on the part copy of that name, or None – no pass over the file (0668
    FG 5: ``find`` walks every object for a screen on every copy, 22.7 ms at 25,000 objects, at every mouse move and
    redraw of the Shape)."""
    part = bpy.data.objects.get(part_name) if part_name else None
    if part is None or not key:
        return None
    return next((it for it in items_of(part) if it.key == key), None)


def objects_of(item) -> list:
    """The screen's objects (one per copy it is on)."""
    return [ob for ob in bpy.data.objects if ob.get(PROP_KEY) == item.key and is_screen(ob)]


def count(scene=None) -> int:
    n = sum(len(me.fresing_screens) for me in bpy.data.meshes) + sum(len(ob.fresing_screens)
                                                                      for ob in bpy.data.objects)
    sc = scene or bpy.context.scene
    if sc is not None and hasattr(sc, "fresing_screen") and sc.fresing_screen.count != n:
        sc.fresing_screen.count = n
    _set_active(n > 0)
    return n


def unique_name(part, base: str = "Screen") -> str:
    names = {it.name for it in items_of(part)}
    if base not in names:
        return base
    k = 2
    while f"{base} {k}" in names:
        k += 1
    return f"{base} {k}"


# =============================================================================
# the video's file: the carrier inside the project, written out at load
# =============================================================================


def cache_dir() -> str:
    from .ops_import import cache_root
    d = os.path.join(cache_root(), "screens")
    os.makedirs(d, exist_ok=True)
    return d


def carry(path: str):
    """The carrier of a video file (made once per content): an Image of source FILE packed with the file's bytes.
    Raises ValueError above ``INSIDE_MAX`` (such a video stays beside the project, task 0579b3)."""
    size = os.path.getsize(path)
    if size > INSIDE_MAX:
        raise ValueError(f"{os.path.basename(path)} is {size / 1024 / 1024:.0f} MB – larger than the "
                         f"{INSIDE_MAX // 1024 // 1024} MB a project carries inside")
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
    im.use_fake_user = False                     # kept by the screens that point at it
    im[CARRIER_TAG] = sha
    im[CARRIER_EXT] = ext
    im[CARRIER_NAME] = os.path.basename(path)
    _write(im)
    return im


def out_path(carrier) -> str:
    return os.path.join(cache_dir(), carrier[CARRIER_TAG] + carrier.get(CARRIER_EXT, ".mp4"))


def write_out(carrier) -> str:
    """The carrier's bytes as a file in the cache (written once; a half-written file never takes the name)."""
    return _write(carrier)[0]


def _write(carrier) -> tuple[str, bool]:
    """(path, written now)."""
    pf = carrier.packed_file
    if pf is None or CARRIER_TAG not in carrier:
        return "", False
    path = out_path(carrier)
    if os.path.exists(path) and os.path.getsize(path) == pf.size:
        return path, False
    tmp = path + ".part"
    with open(tmp, "wb") as f:
        f.write(pf.data)
    os.replace(tmp, path)
    return path, True


def relink() -> int:
    """Every screen's movie Image pointed at its carrier's file in the cache (written there first when it is not).
    Returns how many were pointed."""
    by_sha = {im[CARRIER_TAG]: im for im in bpy.data.images if CARRIER_TAG in im and im.packed_file is not None}
    n = 0
    for im in bpy.data.images:
        sha = im.get(MOVIE_TAG)
        if not sha or sha not in by_sha:
            continue
        path, written = _write(by_sha[sha])
        if path and os.path.normcase(bpy.path.abspath(im.filepath)) != os.path.normcase(path):
            im.filepath = path                   # (setting the path reloads it)
        elif written:
            im.reload()                          # it was looked for at the open, before the file was there
        n += 1
    return n


def video_path(item) -> str:
    """Where the screen's video is now (the cache, or beside the project); "" when it has none or it is missing."""
    if item.video is not None and CARRIER_TAG in item.video:
        return write_out(item.video)
    if item.video_beside:
        p = bpy.path.abspath(item.video_beside)
        return p if os.path.isfile(p) else ""
    return ""


def video_missing(item) -> bool:
    """The screen's video is kept beside the project and is not there (a client's PC, the folder not sent along).
    Its screen shows the standby picture instead of Blender's pink (task 0579f, 0668 FG 2); the row says "missing"."""
    if item.video is not None or not item.video_beside:
        return False
    return not os.path.isfile(bpy.path.abspath(item.video_beside))


def check_videos() -> int:
    """Every screen whose beside-video is missing (or back again) gets the right picture on its Video node – at load
    (after the paths were pointed again) and before a render. Returns how many are missing."""
    n = 0
    for it in [it for me in bpy.data.meshes for it in me.fresing_screens] + \
            [it for ob in bpy.data.objects for it in ob.fresing_screens]:
        if not it.video_beside or it.video is not None:
            continue
        miss = video_missing(it)
        n += miss
        mat = it.material
        if mat is None or "Video" not in mat.node_tree.nodes:
            continue
        want = (it.standby or standby_image()) if miss else it.movie
        vid = mat.node_tree.nodes["Video"]
        if vid.image is not want:
            vid.image = want
    return n


def video_info(path: str) -> tuple[float, int, int, int]:
    """(frame rate, frames, width, height) of a video, from a MovieClip loaded for a moment (an Image has no frame
    rate). Frames 0: Blender cannot read it."""
    clip = bpy.data.movieclips.load(path, check_existing=False)
    try:
        return float(clip.fps), int(clip.frame_duration), int(clip.size[0]), int(clip.size[1])
    finally:
        bpy.data.movieclips.remove(clip)


def frame_pixels(path: str, frame: int) -> np.ndarray:
    """The video's frame ``frame`` (0-based) as an (h, w, 4) float array, top row first – without a render (prep
    0579b: a helper Image of its own and an IMAGE texture evaluated at that frame; no screen's Image changes)."""
    img = bpy.data.images.load(path, check_existing=False)
    tex = bpy.data.textures.new("FR screen still", "IMAGE")
    try:
        tex.image = img
        tex.image_user.frame_start = 1
        tex.image_user.frame_duration = max(1, img.frame_duration)
        tex.image_user.frame_current = int(frame) + 1
        tex.evaluate((0.5, 0.5, 0.0))
        w, h = img.size
        a = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(a)
        return a.reshape(h, w, 4)[::-1]
    finally:
        bpy.data.textures.remove(tex)
        bpy.data.images.remove(img)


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


def _movie_for(item):
    """The screen's own movie Image at its video (one per screen: EEVEE shows one frame per Image), its numbers
    stored on it; None when it has no video. An old movie of another video is replaced."""
    path = video_path(item)
    old = item.movie
    if not path:
        return None
    sha = item.video.get(CARRIER_TAG) if item.video is not None else ""
    if old is not None and old.get(MOVIE_TAG, "") == sha and (
            sha or os.path.normcase(bpy.path.abspath(old.filepath)) == os.path.normcase(path)):
        if MOVIE_INFO not in old:
            old[MOVIE_INFO] = list(video_info(path))
        return old
    info = video_info(path)
    if info[1] <= 0:
        raise ValueError(f"Fresing Render cannot read this video ({os.path.basename(path)})")
    movie = bpy.data.images.load(path, check_existing=False)
    movie.name = f"FR screen video {item.name}"
    if item.video_beside and not sha:
        movie.filepath = item.video_beside           # relative to the project
    movie[MOVIE_TAG] = sha
    movie[MOVIE_INFO] = list(info)
    item.movie = movie
    if old is not None and old.users == 0:
        bpy.data.images.remove(old)
    return movie


def movie_info(item) -> tuple[float, int, int, int] | None:
    """(fps, frames, width, height) of the screen's video, None without one."""
    m = item.movie
    if m is None or MOVIE_INFO not in m:
        return None
    fps, frames, w, h = m[MOVIE_INFO]
    return float(fps), int(frames), int(w), int(h)


def set_video(item, path: str) -> None:
    """Show this video file on the screen (carried inside the project). Raises ValueError with a plain reason."""
    if video_info(path)[1] <= 0:
        raise ValueError(f"Fresing Render cannot read this video ({os.path.basename(path)})")
    old = item.video
    item.video = carry(path)
    _set_quiet(item, "video_beside", "")
    rebuild(item)
    write_keys(item)
    if old is not None and old is not item.video and old.users == 0:
        bpy.data.images.remove(old)


def set_picture(item, path: str) -> None:
    """The still picture the screen shows in its "Picture" state (owner's answer 4: one per screen, packed)."""
    old = item.picture
    img = bpy.data.images.load(path, check_existing=True)
    if img.packed_file is None:
        img.pack()
    item.picture = img
    update_material(item)
    if old is not None and old is not img and old.users == 0:
        bpy.data.images.remove(old)


def standby_image():
    """The project's one standby picture (pick 12), drawn by the app and packed once."""
    for im in bpy.data.images:
        if im.get(STANDBY_TAG):
            return im
    w, h = core.STANDBY_SIZE
    try:
        glyphs = decals.glyph_source("")
    except Exception:  # noqa: BLE001 - the mark alone still says it
        glyphs = None
    col = core.standby_art(glyphs)
    img = bpy.data.images.new("FR screen standby", w, h, alpha=False, float_buffer=False)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    lin = col[::-1]                                   # Blender's pictures start at the bottom row
    rgba[..., :3] = np.where(lin <= 0.0031308, lin * 12.92,             # linear -> the picture's sRGB numbers
                             1.055 * np.power(np.maximum(lin, 1e-9), 1 / 2.4) - 0.055)
    img.pixels.foreach_set(rgba.reshape(-1))
    img.update()
    img.file_format = "PNG"
    img.pack()
    img[STANDBY_TAG] = True
    return img


# =============================================================================
# the light
# =============================================================================


def light_class(scene) -> str:
    s = scene.fresing
    return core.light_class(s.lighting, s.background, s.sky_weather)


def update_light(scene) -> float:
    """The scene's screen light (read by every screen's material) from its light look; set only on change."""
    v = float(core.strength(light_class(scene), 1.0))
    if scene.get(LIGHT_PROP) != v:
        scene[LIGHT_PROP] = v
    return v


# =============================================================================
# the material
# =============================================================================


def _attr(nt, name, kind, label=""):
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_type = kind
    a.attribute_name = name
    a.label = label or name
    return a


def _math(nt, op, a=None, b=None, value=None):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, src in enumerate((a, b)):
        if src is not None:
            nt.links.new(src, n.inputs[i])
    if value is not None:
        n.inputs[1].default_value = value
    return n


def _compare(nt, src, state: int):
    n = _math(nt, "COMPARE", src)
    n.inputs[1].default_value = state
    n.inputs[2].default_value = 0.5
    return n


def _mix(nt, factor, a, b):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    nt.links.new(factor, m.inputs["Factor"])
    nt.links.new(a, m.inputs["A"])
    nt.links.new(b, m.inputs["B"])
    return m


def build_material(item) -> None:
    """The screen's material made again: Principled with the glass's numbers; emission colour = the standby picture,
    the still picture or the video by the object's keyed ``fr_screen_state``; strength = (state on) x the scene's light
    x the object's slider."""
    mat = item.material
    if mat is None:
        mat = bpy.data.materials.new(f"FR screen {item.name}")
        mat[MATERIAL_TAG] = True
        item.material = mat
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "BSDF"
    bsdf.inputs["Base Color"].default_value = (0.004, 0.004, 0.004, 1)
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UV"
    vid = nt.nodes.new("ShaderNodeTexImage")
    vid.name = "Video"
    vid.extension = "CLIP"                           # outside the video's UVs: black bars
    vid.interpolation = "Linear"
    vid.image_user.frame_start = 1
    vid.image_user.use_auto_refresh = True
    sb = nt.nodes.new("ShaderNodeTexImage")
    sb.name = "Standby"
    pic = nt.nodes.new("ShaderNodeTexImage")
    pic.name = "Picture"
    pic.extension = "CLIP"
    for n in (vid, pic):
        nt.links.new(uv.outputs["UV"], n.inputs["Vector"])
    state = _attr(nt, STATE_PROP, "OBJECT", "State")
    light = _attr(nt, LIGHT_PROP, "VIEW_LAYER", "Scene light")
    bright = _attr(nt, BRIGHT_PROP, "OBJECT", "Brightness")
    m1 = _mix(nt, _compare(nt, state.outputs["Fac"], core.PICTURE).outputs[0], sb.outputs["Color"],
              pic.outputs["Color"])
    m2 = _mix(nt, _compare(nt, state.outputs["Fac"], core.VIDEO).outputs[0], m1.outputs["Result"],
              vid.outputs["Color"])
    on = _math(nt, "GREATER_THAN", state.outputs["Fac"], value=0.5)
    s1 = _math(nt, "MULTIPLY", on.outputs[0], light.outputs["Fac"])
    s2 = _math(nt, "MULTIPLY", s1.outputs[0], bright.outputs["Fac"])
    nt.links.new(m2.outputs["Result"], bsdf.inputs["Emission Color"])
    nt.links.new(s2.outputs[0], bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (0.01, 0.01, 0.012, 1.0)     # the Solid view: a dark screen
    update_material(item)


def update_material(item) -> None:
    """The glass's numbers and the pictures put into the screen's material (no nodes made)."""
    mat = item.material
    if mat is None or "BSDF" not in mat.node_tree.nodes:
        return
    nodes = mat.node_tree.nodes
    g = core.GLASS[item.glass]
    b = nodes["BSDF"]
    b.inputs["Roughness"].default_value = g.roughness
    b.inputs["Specular IOR Level"].default_value = g.specular
    b.inputs["Coat Weight"].default_value = g.coat
    b.inputs["Coat Roughness"].default_value = g.coat_roughness
    b.inputs["Coat Tint"].default_value = (g.tint, g.tint, g.tint, 1)
    sb = item.standby or standby_image()
    if item.standby is not sb:
        item.standby = sb
    nodes["Standby"].image = sb
    nodes["Picture"].image = item.picture or sb
    vid = nodes["Video"]
    vid.image = sb if video_missing(item) else item.movie        # 0668 FG 2: never Blender's pink
    info = movie_info(item)
    vid.image_user.frame_duration = max(1, info[1] if info else 1)
    vid.image_user.use_cyclic = False                # task 0579d: the keys wrap a loop
    me = item.mesh
    if me is not None:
        want = [mat] + ([cover_material()] if g.cover else [])
        if list(me.materials) != want:
            me.materials.clear()
            for m in want:
                me.materials.append(m)


def cover_material():
    """The rugged cover glass (shared by every screen): a thin clear pane – it reflects, it does not bend the picture."""
    for m in bpy.data.materials:
        if m.get(COVER_TAG):
            return m
    mat = bpy.data.materials.new("FR screen cover glass")
    mat[COVER_TAG] = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    fres = nt.nodes.new("ShaderNodeFresnel")
    fres.inputs["IOR"].default_value = 1.5
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Roughness"].default_value = 0.02
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fres.outputs["Fac"], mix.inputs[0])
    nt.links.new(clear.outputs["BSDF"], mix.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    mat.diffuse_color = (0.8, 0.85, 0.9, 0.1)
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    return mat


# =============================================================================
# the screen on its face
# =============================================================================


def aspect_of(item) -> float:
    """The screen's shape as width / height (turned: the other way round)."""
    if item.shape == "OWN":
        a = max(item.own_w, 1e-6) / max(item.own_h, 1e-6)
    else:
        w, h = core.ASPECTS[SHAPE_ASPECT[item.shape]]
        a = w / h
    return 1.0 / a if item.turned else a


def face_frame(item) -> dict:
    """The face frame the screen's rectangle is measured in (part coordinates; a flat face)."""
    return G.frame(tuple(item.anchor), tuple(item.normal), tuple(item.up), None)


def face_outline(part_or_mesh, face: int, fr: dict):
    """(outer loop, holes) of a flat CAD face in the face frame ``fr`` (metres), None without a closed outline."""
    me = part_or_mesh if isinstance(part_or_mesh, bpy.types.Mesh) else decals.cad_mesh(part_or_mesh)
    pos, _nrm = decals.face_triangles(me, face)
    if not len(pos):
        return None
    q = np.round(pos / 1e-7).astype(np.int64)                     # (T, 3, 3): a point's key, 0.1 um
    a, b = q.reshape(-1, 3), np.roll(q, -1, axis=1).reshape(-1, 3)    # every triangle edge, both ends
    pa, pb = pos.reshape(-1, 3), np.roll(pos, -1, axis=1).reshape(-1, 3)
    less = _lex_less(a, b)[:, None]
    keyed = np.concatenate([np.where(less, a, b), np.where(less, b, a)], axis=1)
    _u, inv, cnt = np.unique(keyed, axis=0, return_inverse=True, return_counts=True)
    once = cnt[inv.reshape(-1)] == 1                                  # an edge of one triangle: the border
    if not once.any():
        return None
    border = np.stack([pa[once], pb[once]], axis=1)
    xy, _ = G.chart(border.reshape(-1, 3), fr)
    xy = xy.reshape(-1, 2, 2)
    segs = [(tuple(s[0]), tuple(s[1])) for s in xy]
    return core.face_outline(segs)


def _lex_less(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Row-wise a < b in lexical order (x, then y, then z)."""
    less = np.zeros(len(a), dtype=bool)
    eq = np.ones(len(a), dtype=bool)
    for k in range(a.shape[1]):
        less |= eq & (a[:, k] < b[:, k])
        eq &= a[:, k] == b[:, k]
    return less


def fit_rect(item, part=None) -> core.Rect | None:
    """The largest rectangle of the screen's shape on its face, clear of the face's holes, with the margin of a new
    screen (``core.FACE_MARGIN``) – None when the face has no outline."""
    me = decals.cad_mesh(part) if part is not None else part_mesh(item)
    got = face_outline(me, item.face, face_frame(item))
    if got is None:
        return None
    outer, holes = got
    r = core.fit_in(outer, aspect_of(item), margin=core.face_margin(outer), holes=holes)
    return r if r.w > 0 and r.h > 0 else None


def _ready_made(item):
    """The ready-made screen (task 0579e, ``screen_models.py``) this screen is a picture of, or None."""
    owner = item.id_data
    if isinstance(owner, bpy.types.Object) and owner.get("fr_screen_model"):
        return owner
    return None


def refit(item) -> None:
    """The screen as large as fits on its face in its (new) shape. A ready-made screen's picture follows its
    model instead (a new shape or a turn makes the model again)."""
    if _ready_made(item) is not None:
        from . import screen_models
        screen_models.item_changed(item)
        return
    r = fit_rect(item)
    if r is not None:
        _set_quiet(item, "rect", (r.x0, r.y0, r.x1, r.y1))
    rebuild(item)


def add(part, face: int, point, normal, *, only_copy: bool = False, view_up=None, video: str = "",
        shape: str = "W16_9"):
    """A new screen on this flat CAD face of ``part`` (``point`` / ``normal`` in part coordinates), upright, as large
    as fits in its shape clear of holes; playing ``video`` from the animation's start (standby until it has one).
    Raises ValueError with a plain reason: a round face, a face without an outline, no room."""
    from .steps import screen as screen_step
    screen_step.forget()                             # task 0579d: the steps' labels
    if decals.wraps_round(part, face):
        raise ValueError("Screens go on flat faces – this face is round")
    owner = part.fresing_screens if only_copy else decals.cad_mesh(part).fresing_screens
    up = decals.upright_up(part, tuple(normal), view_up)
    fr = G.frame(tuple(point), tuple(normal), up, None)
    got = face_outline(decals.cad_mesh(part), face, fr)
    if got is None:
        raise ValueError("This face has no outline a screen can fit in")
    name = unique_name(part)
    it = owner.add()
    key = "s-" + uuid.uuid4().hex[:10]
    it.key = key
    _GUARD.add(key)
    try:
        it.name = name
        it.face = face
        it.anchor = tuple(point)
        it.normal = tuple(fr["normal"])
        it.up = tuple(up)
        it.shape = shape
    finally:
        _GUARD.discard(key)
    outer, holes = got
    r = core.fit_in(outer, aspect_of(it), margin=core.face_margin(outer), holes=holes)
    if not (r.w > 0 and r.h > 0):
        owner.remove(len(owner) - 1)
        raise ValueError("There is no room for a screen on this face")
    _set_quiet(it, "rect", (r.x0, r.y0, r.x1, r.y1))
    if video:
        it.video = carry(video)
        if not os.path.isfile(video_path(it)) or video_info(video_path(it))[1] <= 0:
            v = it.video
            owner.remove(len(owner) - 1)
            if v is not None and v.users == 0:
                bpy.data.images.remove(v)
            raise ValueError(f"Fresing Render cannot read this video ({os.path.basename(video)})")
    if bpy.context.scene is not None:
        update_light(bpy.context.scene)
    rebuild(it)
    sync_item(it)
    return it


def rebuild(item) -> None:
    """What shows the screen made again from its settings: its quad (and the rugged cover pane), its material, its
    movie, the keys."""
    if item.mesh is None:
        item.mesh = bpy.data.meshes.new(f"FR screen {item.name}")
        item.mesh[MESH_TAG] = True
    _movie_for(item)
    if item.material is None or "BSDF" not in item.material.node_tree.nodes:
        build_material(item)
    _write_mesh(item)
    update_material(item)
    write_keys(item)


def _write_mesh(item) -> None:
    """The quad 0.2 mm over the face (UVs: the video fitted), and for rugged glass a second quad in front."""
    me = item.mesh
    me.clear_geometry()
    if item.lost:
        me.update()
        return
    fr = face_frame(item)
    a, r, u, n = (np.asarray(fr[k], dtype=np.float64) for k in ("anchor", "right", "up", "normal"))
    x0, y0, x1, y1 = item.rect
    rect = core.Rect(x0, y0, x1, y1)
    info = movie_info(item)
    v_aspect = (info[2] / info[3]) if info and info[3] else rect.w / max(rect.h, 1e-9)
    u0, v0, u1, v1 = core.video_uv(rect.w / max(rect.h, 1e-9), v_aspect, item.fit)
    g = core.GLASS[item.glass]
    lifts = [G.OFFSET] + ([G.OFFSET + g.cover_gap_mm / 1000.0] if g.cover else [])
    co = np.array([a + x * r + y * u + n * lift for lift in lifts for x, y in rect.corners()], dtype=np.float32)
    k = len(lifts)
    me.vertices.add(4 * k)
    me.vertices.foreach_set("co", co.reshape(-1))
    me.loops.add(4 * k)
    me.loops.foreach_set("vertex_index", np.arange(4 * k, dtype=np.int32))
    me.polygons.add(k)
    me.polygons.foreach_set("loop_start", np.arange(0, 4 * k, 4, dtype=np.int32))
    me.polygons.foreach_set("material_index", np.arange(k, dtype=np.int32))
    me.update(calc_edges=True)
    uvl = me.uv_layers.new(name="UV")
    uv = np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)] * k, dtype=np.float32)
    uvl.data.foreach_set("uv", uv.reshape(-1))
    me.update()


def _object_name(item, part) -> str:
    owner = part.get(build.PROP_NAME, part.name) if part is not None else "?"
    return f"{item.name} on {owner}"


def _object_values(ob, item) -> None:
    """The per-object values the material reads (set only on change)."""
    for prop, v in ((PROP_OFF, 1 if item.hidden else 0), (BRIGHT_PROP, float(item.brightness)),
                    (ON_FACE, int(item.face))):
        if ob.get(prop) != v:
            ob[prop] = v
            if prop != ON_FACE:
                ob.update_tag(refresh={"OBJECT"})


def sync(parts) -> None:
    """Screen objects of these part copies: one per screen, made, updated or removed as needed. Only these parts'
    screens and objects are touched."""
    parts = [p for p in parts if p is not None]
    if not parts:
        return
    names = {p.name for p in parts}
    have: dict = {}
    for ob in bpy.data.objects:
        if not is_screen(ob):
            continue
        if ob.parent is None:
            bpy.data.objects.remove(ob)                 # its part is gone
        elif ob.parent.name in names:
            have.setdefault(ob.parent.name, {})[ob.get(PROP_KEY)] = ob
    new_for: list = []
    for part in parts:
        mine = have.get(part.name, {})
        wanted = {it.key: it for it in items_of(part) if not it.lost and it.mesh is not None}
        for key, ob in list(mine.items()):
            if key not in wanted:
                bpy.data.objects.remove(ob)
        for key, it in wanted.items():
            ob = mine.get(key)
            if ob is None:
                ob = decals.new_child(part, it.mesh, _object_name(it, part), KIND, PROP_KEY, it.key, it.hidden)
                ob[STATE_PROP] = core.OFF
                new_for.append(it)
            elif ob.data is not it.mesh:
                ob.data = it.mesh
            _object_values(ob, it)
    for it in {id(i): i for i in new_for}.values():
        _write_state_keys(it, plan_of(bpy.context.scene, it))
    count()


def sync_item(item) -> None:
    sync(users(item))


def remove(item) -> None:
    """The screen goes, with what shows it (mesh, material, movie, and the carrier when no other screen uses it). A
    ready-made screen's picture takes its whole ready-made screen with it."""
    from .steps import screen as screen_step
    screen_step.forget()                             # task 0579d: the steps' labels ("Screen ?")
    owner = item.id_data
    model = _ready_made(item)
    if model is not None:
        from . import screen_models
        if model.name not in screen_models._BUSY:
            screen_models.remove(model)
            return
    coll = owner.fresing_screens
    for ob in objects_of(item):
        bpy.data.objects.remove(ob)
    me, mat, movie, carrier, pic = item.mesh, item.material, item.movie, item.video, item.picture
    idx = next(i for i, it in enumerate(coll) if it.key == item.key)
    coll.remove(idx)
    for coll_, idb in ((bpy.data.meshes, me), (bpy.data.materials, mat), (bpy.data.images, movie),
                       (bpy.data.images, carrier), (bpy.data.images, pic)):
        if idb is not None and idb.users == 0:
            if idb is mat and mat.node_tree.animation_data is not None:
                mat.node_tree.animation_data_clear()
            coll_.remove(idb)
    count()


def copy_settings(src, dst) -> None:
    """Every setting of a screen onto another (what shows it is made again; the derived pointers are shared)."""
    _GUARD.add(dst.key or "")
    try:
        for p in src.bl_rna.properties:
            pid = p.identifier
            if pid in ("rna_type", "key", "mesh", "material", "movie") or p.is_readonly:
                continue
            val = getattr(src, pid)
            if p.type in ("FLOAT", "INT", "BOOLEAN") and getattr(p, "array_length", 0):
                val = tuple(val)
            try:
                setattr(dst, pid, val)
            except (TypeError, AttributeError, ValueError):
                pass
    finally:
        _GUARD.discard(dst.key or "")


# =============================================================================
# the play plan and its keys
# =============================================================================


def _film(scene) -> tuple[float, int, int]:
    r = scene.render
    return r.fps / r.fps_base, int(scene.frame_start), int(scene.frame_end - scene.frame_start + 1)


_BUILT = object()


def plan_of(scene, item, anim=_BUILT) -> core.Plan:
    """The screen's play plan: its start state as the first event, then the Screen steps (task 0579d) of ``anim`` –
    by default the built animation, none when nothing is built. Without a video a "Video" start shows the standby
    picture."""
    from .steps import screen as screen_step
    if anim is _BUILT:
        anim = screen_step.built_anim(scene)
    fps, first, frames = _film(scene)
    info = movie_info(item)
    start = item.start
    if start == "VIDEO" and info is None:
        start = "STANDBY"
    what = _START_EVENT[start]
    ev = core.Event(0.0, what, float(item.start_at) if what == core.PLAY else None, float(item.speed))
    return core.Plan(film_fps=fps, video_fps=info[0] if info else fps, video_frames=info[1] if info else 0,
                     film_frames=frames, first_frame=first, loop=bool(item.loop),
                     events=[ev] + screen_step.events(scene, anim, item))


def shows(scene, item, frame: int) -> core.Shown:
    """What the screen shows at a frame (the window's picture, the 3D page's still): the keys' own answer."""
    return core.shows_at(plan_of(scene, item), int(frame))


def _fcurves(id_block) -> list:
    ad = getattr(id_block, "animation_data", None)
    if ad is None or ad.action is None:
        return []
    try:
        from bpy_extras import anim_utils
        cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
        return list(cb.fcurves) if cb is not None else []
    except Exception:  # noqa: BLE001
        return list(getattr(ad.action, "fcurves", []))


def _set_interp(id_block, keys, path: str, extrapolate: bool) -> None:
    for fc in _fcurves(id_block):
        if fc.data_path != path:
            continue
        pts = fc.keyframe_points
        for i, (kp, (_f, _v, interp)) in enumerate(zip(pts, keys)):
            # LINEAR extrapolation needs the last key LINEAR (Blender holds a CONSTANT end key): the last key of a
            # stretch that runs on keeps the line it is on.
            if extrapolate and i == len(keys) - 1 and i > 0 and keys[i - 1][2] == "LINEAR":
                interp = "LINEAR"
            kp.interpolation = interp
        fc.extrapolation = "LINEAR" if extrapolate else "CONSTANT"
        fc.update()


def _rewrite_curve(id_block, path: str, keys, extrapolate: bool, put) -> None:
    """The curve ``path`` of ``id_block`` holds exactly ``keys`` – its action and curve KEPT, the points written again
    (task 0579d: a new action at every change crashed Ctrl+Z – memfile undo kept the node tree / object as in memory,
    pointing at the action that undo had just removed; CLAUDE.md §8, task 0565). ``put(v)`` sets the property."""
    keys = keys or [(0, core.OFF, "CONSTANT")]
    fc = next((c for c in _fcurves(id_block) if c.data_path == path), None)
    if fc is None:
        put(int(keys[0][1]))
        id_block.keyframe_insert(path, frame=keys[0][0])
        fc = next((c for c in _fcurves(id_block) if c.data_path == path), None)
        if fc is None:
            return
    pts = fc.keyframe_points
    if len(pts) != len(keys):
        pts.clear()
        pts.add(len(keys))
    co = [x for f, v, _i in keys for x in (float(f), float(v))]
    pts.foreach_set("co", co)
    pts.foreach_set("handle_left", co)
    pts.foreach_set("handle_right", co)
    put(int(keys[0][1]))
    _set_interp(id_block, keys, path, extrapolate)


def _write_state_keys(item, plan: core.Plan, objects=None) -> None:
    _offs, states = core.plan_keys(plan)
    path = f'["{STATE_PROP}"]'
    for ob in (objects if objects is not None else objects_of(item)):
        def put(v, ob=ob):
            ob[STATE_PROP] = v
        _rewrite_curve(ob, path, states, False, put)


def write_plan_keys(item, plan: core.Plan) -> None:
    """The plan's offset keys on the movie node's image user (the material's node tree) and its state keys on every
    object of the screen."""
    mat = item.material
    if mat is not None and "Video" in mat.node_tree.nodes:
        nt = mat.node_tree
        iu = nt.nodes["Video"].image_user
        iu.frame_start = plan.first_frame
        iu.use_cyclic = False                        # task 0579d: the keys wrap a loop (core._wrap_bounds)
        iu.frame_duration = max(1, plan.video_frames)
        offs, _st = core.plan_keys(plan)

        def put(v):
            iu.frame_offset = v
        _rewrite_curve(nt, OFFSET_PATH, offs, True, put)
    _write_state_keys(item, plan)


def write_keys(item, scene=None, anim=_BUILT, built: bool = True) -> None:
    """The screen's keys from its settings (the row: start, start at, speed, loop) and the Screen steps of ``anim``
    (default: the built animation; ``built`` False: the start alone – Stop)."""
    sc = scene or bpy.context.scene
    if sc is None:
        return
    write_plan_keys(item, plan_of(sc, item, anim if built else None))
    if item.material is not None:                    # 0668 FG 3: the keys are the material's, written for this scene
        item.material[KEYS_STAMP] = _stamp(sc)
    if sc.get(KEYS_STAMP) is None:                   # the first keys: written for the scene as it is now
        sc[KEYS_STAMP] = _stamp(sc)


def _stamp(scene) -> list:
    fps, first, _n = _film(scene)
    return [round(float(fps), 6), int(first)]


def rewrite_all_keys(scene) -> int:
    """Every screen's keys written again for this scene's frame rate and first frame. Returns how many."""
    n = 0
    for _part, it in all_screens():
        write_keys(it, scene)
        n += 1
    scene[KEYS_STAMP] = _stamp(scene)
    return n


# =============================================================================
# Pause / Play of all screens (task 0579f; the Client view's button – never saved)
# =============================================================================
# A pause is a simple-expression driver on each screen's ``image_user.frame_offset`` ("<frame + offset> - frame"):
# it holds the picture shown over Build's keys; taking it away gives the keys back (nothing of them changes). The
# drivers are the only record (an undo or redo takes them with it): taken away for a save and put back after it,
# taken away at load (an autosave or a crash file may hold them), and by Build / Stop before they write keys.

_SAVING: list = []           # (material name, expression) taken away by save_pre, put back by save_post


def _screen_trees() -> list:
    return [m.node_tree for m in bpy.data.materials
            if m.get(MATERIAL_TAG) and m.node_tree is not None and "Video" in m.node_tree.nodes]


def _hold_of(nt):
    ad = nt.animation_data
    if ad is None:
        return None
    return next((d for d in ad.drivers if d.data_path == OFFSET_PATH), None)


def paused() -> bool:
    """Some screen of the file is held by Pause."""
    return any(_hold_of(nt) is not None for nt in _screen_trees())


def _hold(nt, expression: str) -> None:
    fc = nt.driver_add(OFFSET_PATH)
    for mod in list(fc.modifiers):               # the driver's own value, nothing on top
        fc.modifiers.remove(mod)
    d = fc.driver
    d.type = "SCRIPTED"
    d.expression = expression


def pause_all(scene) -> int:
    """Every screen of the file holds the picture it shows at the scene's frame. Returns how many were held."""
    f = int(scene.frame_current)
    n = 0
    for nt in _screen_trees():
        if _hold_of(nt) is not None:
            continue
        fc = next((c for c in _fcurves(nt) if c.data_path == OFFSET_PATH), None)
        off = fc.evaluate(f) if fc is not None else nt.nodes["Video"].image_user.frame_offset
        _hold(nt, f"{int(round(off)) + f} - frame")
        n += 1
    return n


def held_frame(item) -> int | None:
    """The video frame a paused screen holds (None when it plays): what its picture shows at any film frame."""
    mat = item.material
    nt = mat.node_tree if mat is not None else None
    d = _hold_of(nt) if nt is not None and "Video" in nt.nodes else None
    if d is None:
        return None
    try:
        const = int(d.driver.expression.split("-")[0])
    except ValueError:
        return None
    return const - int(nt.nodes["Video"].image_user.frame_start)


def go_on_all() -> int:
    """Every held screen plays its keys again. Returns how many were held."""
    n = 0
    for nt in _screen_trees():
        if _hold_of(nt) is not None:
            nt.driver_remove(OFFSET_PATH)
            n += 1
    return n


@persistent
def on_save_pre(*_args):
    if _SAVING:                                  # (a test stands in for a save the pause did not see)
        return
    for nt in _screen_trees():
        d = _hold_of(nt)
        if d is not None:
            mat = next((m for m in bpy.data.materials if m.node_tree == nt), None)
            if mat is not None:
                _SAVING.append((mat.name, d.driver.expression))
    if _SAVING:
        go_on_all()


@persistent
def on_save_post(*_args):
    held, _SAVING[:] = list(_SAVING), []
    for name, expression in held:
        mat = bpy.data.materials.get(name)
        if mat is not None and mat.node_tree is not None and "Video" in mat.node_tree.nodes:
            _hold(mat.node_tree, expression)


# =============================================================================
# model update
# =============================================================================


def relocate(item, me) -> bool:
    """Find the screen's face again on a (new) part mesh. False when its spot is no longer on the part."""
    face = decals.locate_face(me, item.anchor, item.normal)
    if face < 0:
        return False
    _set_quiet(item, "face", face)
    return True


def carry_over(pairs, old_objects) -> list[str]:
    """After a model update (``reimport.py``, task 0579b1 wires it): screens of matched parts move to the new parts
    when their spot is still on the part; otherwise they are kept, switched off, until placed again. Report lines."""
    def copy(src, dst):
        dst.key = src.key
        copy_settings(src, dst)
        for attr in ("mesh", "material", "movie"):          # one set per screen: the copy takes them over
            setattr(dst, attr, getattr(src, attr))
    return decals.carry_over_items(
        pairs, old_objects, attr="fresing_screens", kind=KIND, copy=copy, relocate=relocate, rebuild=rebuild,
        sync=sync, set_lost=lambda it, lost: _set_quiet(it, "lost", lost),
        lost_note=lambda new, n: (f"{new.get(build.PROP_NAME, new.name)}: its face changed, screen '{n.name}' is "
                                  "off until you place it again (5 Scene & Render > Screens)"),
        gone_note=lambda ob, it: (f"Screen '{it.name}' was on {ob.get(build.PROP_NAME, ob.name)}, which is not in "
                                  "the new model: it is gone"))


# =============================================================================
# handlers (this module's own – not handlers.py)
# =============================================================================

_ACTIVE = [False]            # the file has screens (the handlers do nothing in a file without)


def _set_active(on: bool) -> None:
    """The file has screens or not. The depsgraph handler is in Blender's list only while it has: a file without
    screens keeps exactly the list it had before screens came (with it there – even doing nothing – the Blender
    switch's pill was not drawn after the setting went on, every time on GitHub's runners, never on a 4-core web
    machine; task 0579b0, `tools/ui_test_switch.py`)."""
    _ACTIVE[0] = bool(on)
    lst = bpy.app.handlers.depsgraph_update_post
    if on and on_depsgraph not in lst:
        lst.append(on_depsgraph)
    elif not on and not _IN_DEPSGRAPH[0]:
        while on_depsgraph in lst:
            lst.remove(on_depsgraph)


_IN_DEPSGRAPH = [False]      # never take the handler out of the list Blender is walking


def _has_screens() -> bool:
    return any(m.get(MATERIAL_TAG) for m in bpy.data.materials)


def _keys_for(scene) -> bool:
    """Every screen's keys were written for this scene's frame rate and first frame. The keys live on the screen's
    material and objects – shared by every scene that shows the part –, so the stamp is the material's (0668 FG 3: a
    second scene at another frame rate took the scene's stamp without its keys and played twice too fast)."""
    now = _stamp(scene)
    for m in bpy.data.materials:
        if m.get(MATERIAL_TAG):
            was = m.get(KEYS_STAMP)
            if was is None or [round(float(was[0]), 6), int(was[1])] != now:
                return False
    return True


def _keep_up(scene) -> None:
    """The scene's light and the keys kept in step with this scene (each set only on change)."""
    update_light(scene)
    now = _stamp(scene)
    if scene.get(KEYS_STAMP) is None:
        scene[KEYS_STAMP] = now
    if not _keys_for(scene):
        rewrite_all_keys(scene)


@persistent
def on_load(_dummy=None):
    try:
        for sc in bpy.data.scenes:               # 0668 FG 4: "Add screen…" saved while it waited never opens on
            st = getattr(sc, "fresing_screen", None)
            if st is not None and st.placing:
                st.placing = False
        _SAVING.clear()
        _set_active(_has_screens())
        if not _ACTIVE[0]:
            return
        go_on_all()                              # task 0579f: a pause is never kept in a file (an autosave held it)
        relink()
        check_videos()
        sc = bpy.context.scene                   # the keys follow the scene shown (and the one rendered)
        if sc is not None:
            _keep_up(sc)
    except Exception as exc:  # noqa: BLE001
        print(f"Fresing Render: screens' videos not written out: {exc}")


@persistent
def on_depsgraph(scene, depsgraph=None):
    if not _ACTIVE[0]:
        return
    _IN_DEPSGRAPH[0] = True
    try:
        if depsgraph is not None and not depsgraph.id_type_updated("SCENE"):
            return
        _keep_up(scene)
    except Exception as exc:  # noqa: BLE001
        print(f"Fresing Render: screens not kept up: {exc}")
    finally:
        _IN_DEPSGRAPH[0] = False


@persistent
def on_render(scene, _dummy=None):
    if not _ACTIVE[0] and not _has_screens():
        return
    _set_active(True)
    try:
        relink()
        check_videos()
        _keep_up(scene)                          # 0668 FG 3: the keys for the scene rendered
    except Exception as exc:  # noqa: BLE001
        print(f"Fresing Render: screens not ready for the render: {exc}")


def _forget(*_a):
    from .steps import screen as screen_step
    screen_step.forget()


_forget = persistent(_forget)
_HANDLERS = (("load_post", on_load), ("render_init", on_render), ("undo_post", _forget), ("redo_post", _forget),
             ("load_post", _forget), ("save_pre", on_save_pre), ("save_post", on_save_post))      # depsgraph_update_post: _set_active


def install():
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)


def uninstall():
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn in lst:
            lst.remove(fn)
    while on_depsgraph in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.remove(on_depsgraph)
    _ACTIVE[0] = False


# =============================================================================
# the test model's screen (task 0579b4: tour stop "screen", PC-check line scene.screens)
# =============================================================================


def test_video() -> str:
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", core.TEST_VIDEO)


def set_up_test_model(scene):
    """The test mill in its enclosure (test_mill_cabinet.step): a screen on its CONTROL PANEL's recessed screen face
    (340 x 270 mm), playing the test video from the animation's start. Returns the screen."""
    import numpy as np
    from . import faces, welds
    part = welds.part_named(scene, "CONTROL PANEL")
    if part is None:
        raise RuntimeError("the test model has no CONTROL PANEL")
    w = np.array(part.matrix_world)
    world = np.array((1.52, -0.598, 1.565))              # the recess's floor, facing the operator (-y)
    me = decals.cad_mesh(part)                            # the recess floor: the face facing -y whose middle is nearest
    face, best = -1, 1e9                                  # the point (the key field's recess lies in the same plane)
    for f in range(len(faces.face_starts(me)) - 1):
        pos, _nrm = decals.face_triangles(me, f)
        if not len(pos):
            continue
        v = pos @ w[:3, :3].T + w[:3, 3]
        n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
        area = np.linalg.norm(n, axis=1)
        if area.sum() <= 0 or (n.sum(axis=0) / area.sum())[1] > -0.999:
            continue
        d = float(np.linalg.norm((v.mean(axis=1) * area[:, None]).sum(axis=0) / area.sum() - world))
        if d < best:
            face, best = f, d
    if face < 0 or best > 0.02:
        raise RuntimeError("the control panel's screen face was not found")
    inv = np.linalg.inv(w)
    point = tuple(inv[:3, :3] @ world + inv[:3, 3])
    normal = tuple(inv[:3, :3] @ np.array((0.0, -1.0, 0.0)))
    nrm = np.linalg.norm(normal)
    return add(part, face, point, tuple(v / nrm for v in normal), video=test_video())


def check_test_model(scene) -> str:
    """Plain words for the tour / PC check: one screen on the panel, and 25 frames into the animation it shows the
    video frame one second in (25 or 26 – the scene's frame rate against the video's 25), which the frame code in the
    video's own picture confirms. Raises RuntimeError with the reason."""
    hits = [h for h in all_screens(scene) if not _ready_made(h[1])]       # task 0579e: ready-made ones apart
    if len(hits) != 1:
        raise RuntimeError(f"{len(hits)} screens on the model's faces, expected 1")
    _part, it = hits[0]
    path = video_path(it)
    if not path:
        raise RuntimeError("the screen's video is missing")
    frame = scene.frame_start + 25
    want = shows(scene, it, frame).video_frame
    code = core.frame_code(frame_pixels(path, want)[:, :, :3])
    vfps = video_info(path)[0]
    real = 25.0 / (scene.render.fps / scene.render.fps_base) * vfps
    if code != want or abs(want - real) > 1.01:
        raise RuntimeError(f"frame {frame} shows video frame {want} (the video's own code reads {code}); "
                           f"expected {real:.0f}")
    return f"a screen on the control panel; frame {frame} shows video frame {code}"
