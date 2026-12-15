"""Task 0579b3 (Screens S2 P3): the video's file of a screen.

* ``fresing.screen_video`` – Add video… / Use another: the file browser for videos and pictures. A video Fresing
  Render cannot read is refused with one sentence (nothing changes); up to 100 MB it goes inside the project (pick 1,
  ``screens.carry`` – every save and backup carries it); above, ``fresing.screen_beside`` asks "Keep it beside the
  project": a copy in the folder ``<project> screens`` next to the .blend, the screen pointing at it by a relative
  path (owner's answer 5). A picture is the screen's still picture (state "Picture", owner's answer 4).
* ``fresing.screen_lighter`` – "Make a lighter copy" of a video above 1920 px (pick 2): ``screens.lighter_copy`` in a
  Blender of its own (``screen_lighter_run.py``), a modal job with its progress and Cancel; the copy then replaces the
  video (inside when it fits, else beside), the old carrier goes when no screen uses it.
* Save As / Save Copy: a video kept beside the project goes along – the save handlers copy the used files into the
  new project's own ``<name> screens`` folder and the copy points there. The app's own copies (a backup, the render
  queue's copy) keep a full path instead (nothing copied). At load a moved project finds its videos again.
* ``travel_items`` – the travel check's "videos" rows: a video kept beside the project and missing (what to do), and
  for a project copy the folder that must go along.
* ``web_begin`` / ``web_end`` – the 3D page's still (pick 14): for the bake each shown screen gets a stand-in look
  whose colour is the picture its screen shows at the animation's first frame (``screens.frame_pixels`` – the screen's
  own movie never moves), put back after.

The handlers are installed by ``FRESING_OT_screen_video.register`` (Blender calls a class's ``register`` when it
registers the class), so this file needs no line in ``fresing_render/__init__.py``.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys

import bpy
import numpy as np
from bpy.app.handlers import persistent
from bpy.props import StringProperty

from ..core import screens as core
from ..core import travel_check as travel_core
from . import longjob, screens

VIDEO_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm", ".mpg", ".mpeg", ".wmv", ".ogv", ".gif")
PICTURE_EXT = (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp", ".exr", ".tga", ".hdr")
FILTER = ";".join("*" + e for e in VIDEO_EXT + PICTURE_EXT)
BESIDE_SUFFIX = " screens"                # the folder beside the project: "<project> screens"
STILL_NAME = "FR screen still"            # the 3D page's stand-in looks and pictures (removed after the export)
LIGHTER_DONE = "FR-LIGHTER-DONE"
RUNNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "screen_lighter_run.py")
PACKAGE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_JOB: dict = {}                           # the lighter copy running now: {"job": LighterJob, "key": screen key}


# =============================================================================================== words


def cannot_read(name: str) -> str:
    return (f"Fresing Render cannot read this video ({name}). Save it as MP4 (H.264) – most screen recorders and "
            f"phones do.")


def mb(size: int) -> str:
    return f"{size / 1024 / 1024:.0f} MB"


INSIDE_NOTE = "kept inside the project – every save and every backup carries it"


# =============================================================================================== the file


def is_picture(path: str) -> bool:
    return os.path.splitext(path)[1].lower() in PICTURE_EXT


def read_problem(path: str) -> str:
    """"" when Blender reads the video (frames > 0), else the refusal sentence."""
    name = os.path.basename(path)
    if not os.path.isfile(path):
        return f"There is no file {name}"
    try:
        frames = screens.video_info(path)[1]
    except (RuntimeError, OSError):
        frames = 0
    return "" if frames > 0 else cannot_read(name)


def project_path() -> str:
    return bpy.data.filepath


def beside_folder(blend: str = "") -> str:
    """The folder ``<project> screens`` next to the project (``blend``: another project file, e.g. a copy)."""
    blend = blend or project_path()
    stem = os.path.splitext(os.path.basename(blend))[0]
    return os.path.join(os.path.dirname(os.path.abspath(blend)), stem + BESIDE_SUFFIX)


def beside_rel(name: str, blend: str = "") -> str:
    """The screen's path to a video in the folder beside ``blend``, relative to it ("//Mill screens/hmi.mp4")."""
    blend = blend or project_path()
    stem = os.path.splitext(os.path.basename(blend))[0]
    return "//" + stem + BESIDE_SUFFIX + "/" + name


def _same_file(a: str, b: str) -> bool:
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def _copy_into(src: str, folder: str) -> str:
    """``src`` copied into ``folder`` (made when missing): the same name, or "<name> 2.mp4" when another file of that
    name is there; a file that is already there (same file, or same name and size) is not copied again."""
    os.makedirs(folder, exist_ok=True)
    name = os.path.basename(src)
    stem, ext = os.path.splitext(name)
    k = 1
    while True:
        dst = os.path.join(folder, name)
        if not os.path.exists(dst):
            break
        if _same_file(src, dst) or os.path.getsize(dst) == os.path.getsize(src):
            return dst
        k += 1
        name = f"{stem} {k}{ext}"
    tmp = dst + ".part"
    shutil.copyfile(src, tmp)
    os.replace(tmp, dst)
    return dst


def keep_beside(item, path: str) -> str:
    """The video kept beside the project: copied into ``<project> screens`` (unless it is there already) and shown
    by a relative path. Raises ValueError when the project is not saved yet. Returns the file's path."""
    if not project_path():
        raise ValueError("Save the project first: a video above 100 MB is kept in a folder beside it")
    folder = beside_folder()
    dst = path if os.path.normcase(os.path.dirname(os.path.abspath(path))) == os.path.normcase(folder) \
        else _copy_into(path, folder)
    old = item.video
    screens._set_quiet(item, "video", None)
    item.video_beside = beside_rel(os.path.basename(dst))
    screens.rebuild(item)
    if old is not None and old.users == 0:
        bpy.data.images.remove(old)
    return dst


def use_file(item, path: str) -> str:
    """What "Add video…" does with a picked file: "picture" (the screen's still picture), "inside" (the video carried
    in the project) or "beside" (above 100 MB: nothing done yet – ask first). Raises ValueError with the refusal."""
    if is_picture(path):
        screens.set_picture(item, path)
        if item.start == "VIDEO" and screens.movie_info(item) is None:
            item.start = "PICTURE"                       # (writes the keys)
        return "picture"
    why = read_problem(path)
    if why:
        raise ValueError(why)
    if os.path.getsize(path) > screens.INSIDE_MAX:
        return "beside"
    screens.set_video(item, path)
    return "inside"


def is_beside(item) -> bool:
    return bool(item.video_beside) and item.video is None


def resolve(item, blend: str = "") -> str:
    """Where a video kept beside the project is now: its own path, else a file of that name in the open project's
    ``<name> screens`` folder (a project renamed or moved with its folder), else the movie's own path (a copy Blender
    remapped). "" when it is missing."""
    if not is_beside(item):
        return ""
    blend = blend or project_path()
    p = item.video_beside
    cands = []
    if p.startswith("//"):
        if blend:
            cands.append(os.path.join(os.path.dirname(os.path.abspath(blend)), p[2:]))
    else:
        cands.append(p)
    name = os.path.basename(p.replace("\\", "/"))
    if blend:
        cands.append(os.path.join(beside_folder(blend), name))
    if item.movie is not None and item.movie.filepath:
        cands.append(bpy.path.abspath(item.movie.filepath))
    for c in cands:
        if c and os.path.isfile(c):
            return os.path.normpath(c)
    return ""


def needs_lighter(item) -> bool:
    info = screens.movie_info(item)
    return info is not None and core.needs_lighter_copy(info[2], info[3])


def lighter_width(w: int, h: int) -> int:
    """The copy's width: its long side 1920 px, an even number."""
    long = max(w, h)
    return max(2, int(round(w * core.LIGHTER_ABOVE_PX / long / 2)) * 2)


def _all_items() -> list:
    return [it for me in bpy.data.meshes for it in me.fresing_screens] + \
           [it for ob in bpy.data.objects for it in ob.fresing_screens]


# =============================================================================================== load and save


def repoint(blend: str = "") -> int:
    """Every screen whose video is kept beside the project pointed at the file where it is now (a project moved or
    renamed with its folder, a copy). A video that is missing is left as it is (the travel check names it). Returns
    how many were changed."""
    n = 0
    blend = blend or project_path()
    for it in _all_items():
        if not is_beside(it):
            continue
        found = resolve(it, blend)
        if not found:
            continue
        here = os.path.join(beside_folder(blend), os.path.basename(found)) if blend else ""
        if here and os.path.normcase(here) == os.path.normcase(found):
            rel = beside_rel(os.path.basename(found), blend)
            if it.video_beside != rel:
                it.video_beside = rel
        elif os.path.normcase(bpy.path.abspath(it.video_beside)) != os.path.normcase(found):
            it.video_beside = found
        m = it.movie
        if m is not None and os.path.normcase(bpy.path.abspath(m.filepath)) != os.path.normcase(found):
            m.filepath = it.video_beside
            n += 1
    return n


@persistent
def on_load(_dummy=None):
    try:
        repoint()
        screens.check_videos()                  # 0668 FG 2: a video still missing shows standby, never pink
    except Exception as exc:  # noqa: BLE001 - a load must never stop here
        print("Fresing Render (screens): could not find the videos beside the project:", exc)


_SAVED: list = []        # (screen, its path before the save) – put back after a copy


def _app_copy(target: str) -> bool:
    """A copy the app makes for itself (a backup, the render queue's copy, a temporary file): it keeps full paths,
    nothing is copied for it."""
    try:
        from . import backups
        if backups.saving():
            return True
    except Exception:  # noqa: BLE001
        pass
    parts = os.path.normcase(os.path.abspath(target)).replace("\\", "/").split("/")
    return "_queue" in parts


@persistent
def on_save_pre(target="", *_args):
    _SAVED.clear()
    old = project_path()
    if not isinstance(target, str) or not target or not old:
        return
    if os.path.normcase(os.path.abspath(target)) == os.path.normcase(os.path.abspath(old)):
        return
    items = [it for it in _all_items() if is_beside(it)]
    if not items:
        return
    app = _app_copy(target)
    for it in items:
        src = resolve(it, old)
        if not src:
            continue                                    # missing: the travel check named it
        try:
            new = src if app else beside_rel(os.path.basename(_copy_into(src, beside_folder(target))), target)
        except OSError as exc:
            print("Fresing Render (screens): could not copy", src, "beside the copy:", exc)
            new = src
        _SAVED.append((it, it.video_beside))
        it.video_beside = new


@persistent
def on_save_post(target="", *_args):
    if not _SAVED:
        return
    saved_as = isinstance(target, str) and os.path.normcase(os.path.abspath(target)) == os.path.normcase(
        os.path.abspath(project_path() or "."))
    for it, before in _SAVED:
        try:
            if not saved_as:
                it.video_beside = before                # a copy: the open project keeps its own paths
        except ReferenceError:
            pass
    _SAVED.clear()
    if saved_as:
        repoint()


_HANDLERS = (("load_post", on_load), ("save_pre", on_save_pre), ("save_post", on_save_post))


def install() -> None:
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        for h in [h for h in lst if getattr(h, "__name__", "") == fn.__name__
                  and getattr(h, "__module__", "") == fn.__module__]:
            lst.remove(h)
        lst.append(fn)


def uninstall() -> None:
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        for h in [h for h in lst if getattr(h, "__name__", "") == fn.__name__
                  and getattr(h, "__module__", "") == fn.__module__]:
            lst.remove(h)


# =============================================================================================== the travel check


def missing(scene=None) -> list:
    """(part, screen) of every screen whose video is kept beside the project and cannot be found."""
    return [(p, it) for p, it in screens.all_screens(scene) if is_beside(it) and not resolve(it)]


def travel_items(scene, target: str) -> list:
    """The travel check's "videos" (task 0579b3): a video kept beside the project and missing, with what to do; for
    a project copy, the folder that goes along with it."""
    out, seen = [], set()
    for _p, it in screens.all_screens(scene):
        if not is_beside(it) or it.key in seen:
            continue
        seen.add(it.key)
        name = os.path.basename(it.video_beside.replace("\\", "/"))
        folder = os.path.basename(beside_folder()) if project_path() else "screens"
        if not resolve(it):
            out.append(travel_core.item_of_video(it.name, name, folder, missing=True))
        elif target == "project":
            out.append(travel_core.item_of_video(it.name, name, folder, missing=False))
    return out


# =============================================================================================== the 3D page's still


def still_pixels(scene, item) -> np.ndarray | None:
    """The picture the screen shows at the animation's first frame as (h, w, 4) floats, row 0 at the BOTTOM
    (Blender's order); None for a screen that is off there."""
    shown = screens.shows(scene, item, int(scene.frame_start))
    if shown.state == core.VIDEO:
        path = screens.video_path(item) or (resolve(item) if is_beside(item) else "")
        if not path:
            return None
        return screens.frame_pixels(path, shown.video_frame)[::-1]
    if shown.state in (core.STANDBY, core.PICTURE):
        img = item.picture if (shown.state == core.PICTURE and item.picture is not None) else \
            (item.standby or screens.standby_image())
        w, h = img.size
        if not w or not h:
            return None
        a = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(a)
        return a.reshape(h, w, 4)
    return None


def _still_material(px):
    mat = bpy.data.materials.new(STILL_NAME)
    mat[STILL_NAME] = True
    nt = mat.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if px is None:                                       # off: the dark glass
        b.inputs["Base Color"].default_value = (0.004, 0.004, 0.004, 1.0)
        return mat, None
    h, w = px.shape[:2]
    img = bpy.data.images.new(STILL_NAME, w, h, alpha=False)
    img[STILL_NAME] = True
    img.pixels.foreach_set(np.ascontiguousarray(px, dtype=np.float32).ravel())
    img.pack()                                           # a packed PNG for the bake only
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UV"
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.2
    return mat, img


class WebStill:
    """What ``web_begin`` changed for the export; ``web_end`` puts it back."""

    def __init__(self):
        self.undo: list = []
        self.temp: list = []


def web_objects(scene) -> list:
    """The screens the 3D page shows (shown in the view, with their quad)."""
    out = []
    for ob in scene.objects:
        if not screens.is_screen(ob) or ob.type != "MESH" or ob.data is None or not len(ob.data.polygons):
            continue
        try:
            if not ob.visible_get():
                continue
        except RuntimeError:
            continue
        out.append(ob)
    return out


def web_begin(scene) -> WebStill:
    """For the 3D page's bake: every shown screen gets a stand-in look (its first-frame picture as colour) and, for
    rugged glass, its picture quad only. The screens' own material, mesh and movie never change."""
    st = WebStill()
    pics: dict = {}
    for ob in web_objects(scene):
        _part, it = screens.find(ob.get(screens.PROP_KEY, ""))
        if it is None:
            continue
        if it.key not in pics:
            try:
                px = still_pixels(scene, it)
            except Exception as exc:  # noqa: BLE001 - a still that cannot be made shows the dark glass
                print("Fresing Render (screens): no still for the 3D page:", exc)
                px = None
            mat, img = _still_material(px)
            st.temp += [m for m in (mat, img) if m is not None]
            pics[it.key] = mat
        me = ob.data
        if len(me.polygons) > 1:                         # the rugged cover pane: the picture quad only on the page
            one = me.copy()
            one.name = STILL_NAME
            st.temp.append(one)
            import bmesh
            bm = bmesh.new()
            bm.from_mesh(one)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != 0], context="FACES")
            bm.to_mesh(one)
            bm.free()
            st.undo.append((ob, "data", me))
            ob.data = one
        slot = ob.material_slots[0]
        st.undo.append((slot, "link", slot.link))
        st.undo.append((slot, "material", slot.material))
        slot.link = "OBJECT"
        slot.material = pics[it.key]
    return st


def web_end(st: WebStill | None) -> None:
    if st is None:
        return
    while st.undo:
        owner, attr, value = st.undo.pop()
        try:
            setattr(owner, attr, value)
        except (ReferenceError, AttributeError, TypeError) as exc:
            print("Fresing Render (screens): could not put back", attr, exc)
    for idb in st.temp:
        try:
            coll = bpy.data.materials if isinstance(idb, bpy.types.Material) else \
                bpy.data.images if isinstance(idb, bpy.types.Image) else bpy.data.meshes
            coll.remove(idb)
        except (ReferenceError, RuntimeError):
            pass
    st.temp.clear()


# =============================================================================================== the lighter copy job


def blender_exe() -> str:
    """The Blender program for the helper ("" in Blender as a Python module: the copy is made in this process)."""
    exe = bpy.app.binary_path or ""
    name = os.path.basename(exe).lower()
    return exe if exe and os.path.isfile(exe) and name.startswith("blender") else ""


class LighterJob:
    """``lighter_copy`` of ``src`` into ``out`` in a Blender of its own; ``poll()`` -> (share done, finished);
    ``cancel()`` stops it and deletes the half-written file. Without a Blender program it runs here at the first
    ``poll``."""

    def __init__(self, src: str, out: str, width: int, frames: int, exe: str | None = None):
        self.src, self.out, self.width, self.frames = src, out, int(width), max(1, int(frames))
        self.done = 0
        self.error = ""
        self.finished = False
        self._lines: list = []
        exe = blender_exe() if exe is None else exe
        self.proc = None
        if exe:
            cmd = [exe, "-b", "--factory-startup", "--python", RUNNER, "--",
                   os.path.dirname(PACKAGE_DIR), os.path.basename(PACKAGE_DIR), src, out, str(self.width)]
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
            self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                         encoding="utf-8", errors="replace", bufsize=1, creationflags=flags)
            import threading
            self._reader = threading.Thread(target=self._read, daemon=True)
            self._reader.start()

    def _read(self):
        for line in self.proc.stdout:
            self._lines.append(line)
            m = re.search(r"[Aa]ppend frame (\d+)", line)
            if m:
                self.done = int(m.group(1))

    def poll(self) -> tuple[float, bool]:
        if self.finished:
            return 1.0, True
        if self.proc is None:                            # here, at once
            try:
                screens.lighter_copy(self.src, self.out, self.width)
                self.done = self.frames
            except Exception as exc:  # noqa: BLE001
                self.error = str(exc)
            self.finished = True
            return 1.0, True
        if self.proc.poll() is None:
            return min(0.99, self.done / self.frames), False
        self._reader.join(timeout=2)
        self.finished = True
        if self.proc.returncode != 0 or not any(LIGHTER_DONE in ln for ln in self._lines) \
                or not os.path.isfile(self.out):
            tail = "".join(self._lines[-5:]).strip()
            self.error = f"the copy could not be made ({tail[-200:] or self.proc.returncode})"
        return 1.0, True

    def cancel(self) -> None:
        if self.proc is not None and self.proc.poll() is None:
            self.proc.kill()
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
        self.finished = True
        for p in (self.out,):
            try:
                if os.path.exists(p):
                    os.remove(p)
            except OSError:
                pass


def lighter_out(src: str) -> str:
    """Where the lighter copy is written: beside the project (its screens folder) when it is saved, else the cache."""
    stem = os.path.splitext(os.path.basename(src))[0]
    folder = beside_folder() if project_path() else screens.cache_dir()
    os.makedirs(folder, exist_ok=True)
    k, out = 1, os.path.join(folder, f"{stem} lighter.mp4")
    while os.path.exists(out):
        k += 1
        out = os.path.join(folder, f"{stem} lighter {k}.mp4")
    return out


def use_lighter(item, out: str) -> str:
    """The lighter copy replaces the screen's video: inside the project when it fits, else beside it. The old carrier
    goes when no other screen uses it. Returns "inside" or "beside"."""
    if os.path.getsize(out) <= screens.INSIDE_MAX:
        screens.set_video(item, out)
        try:
            if project_path() and os.path.normcase(os.path.dirname(out)) == os.path.normcase(beside_folder()):
                os.remove(out)                           # it is inside now: no copy left beside the project
                if not os.listdir(beside_folder()):
                    os.rmdir(beside_folder())
        except OSError:
            pass
        return "inside"
    keep_beside(item, out)
    return "beside"


# =============================================================================================== operators


def _item(op, context):
    _part, it = screens.find(op.key)
    if it is None:
        op.report({"WARNING"}, "That screen is no longer in the project")
    return it


class FRESING_OT_screen_video(bpy.types.Operator):
    """Picks the video (or a still picture) the screen shows. A video up to 100 MB goes inside the project; a larger
    one is kept in a folder beside the project. Videos Fresing Render cannot read are refused with what to do"""

    bl_idname = "fresing.screen_video"
    bl_label = "Add video…"
    bl_options = {"REGISTER", "UNDO"}

    key: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    filepath: StringProperty(subtype="FILE_PATH", options={"SKIP_SAVE"})
    filter_glob: StringProperty(default=FILTER, options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def register(cls):                   # the save and load handlers of the screens' video files (see the docstring)
        install()

    @classmethod
    def unregister(cls):
        uninstall()

    @classmethod
    def description(cls, context, props):
        _part, it = screens.find(getattr(props, "key", ""))
        if it is not None and (it.video is not None or it.video_beside):
            return ("Shows another video (or a still picture) on this screen. A video up to 100 MB goes inside the "
                    "project; a larger one is kept in a folder beside the project")
        return " ".join(cls.__doc__.split())

    def invoke(self, context, event):
        if _item(self, context) is None:
            return {"CANCELLED"}
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        it = _item(self, context)
        if it is None:
            return {"CANCELLED"}
        path = bpy.path.abspath(self.filepath)
        try:
            what = use_file(it, path)
        except (ValueError, RuntimeError, OSError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        if what == "beside":
            if not project_path():
                self.report({"WARNING"}, f"{os.path.basename(path)} is {mb(os.path.getsize(path))}: save the "
                                         f"project first – a video above 100 MB is kept in a folder beside it")
                return {"CANCELLED"}
            if bpy.app.background or context.window is None:
                bpy.ops.fresing.screen_beside(key=self.key, filepath=path)
            else:
                bpy.ops.fresing.screen_beside("INVOKE_DEFAULT", key=self.key, filepath=path)
            return {"FINISHED"}
        name = os.path.basename(path)
        if what == "picture":
            self.report({"INFO"}, f"{name}: the screen's still picture (shown in the state \"Picture\")")
            return {"FINISHED"}
        note = f"{name} ({mb(os.path.getsize(path))}) is {INSIDE_NOTE}"
        if needs_lighter(it):
            note += ". It is wider than 1920 px: Make a lighter copy plays more smoothly"
        self.report({"INFO"}, note)
        return {"FINISHED"}


class FRESING_OT_screen_beside(bpy.types.Operator):
    """Keeps a video above 100 MB in a folder beside the project ("<project> screens") instead of inside it. Send that
    folder along when you send the project – File > Save Copy puts a copy of it next to the copy"""

    bl_idname = "fresing.screen_beside"
    bl_label = "Keep it beside the project"
    bl_options = {"REGISTER", "UNDO"}

    key: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    filepath: StringProperty(subtype="FILE_PATH", options={"HIDDEN", "SKIP_SAVE"})

    def invoke(self, context, event):
        if _item(self, context) is None:
            return {"CANCELLED"}
        path = bpy.path.abspath(self.filepath)
        folder = os.path.basename(beside_folder()) if project_path() else "<project> screens"
        return context.window_manager.invoke_confirm(
            self, event, title="Keep it beside the project",
            message=(f"{os.path.basename(path)} is {mb(os.path.getsize(path))} – more than the 100 MB a project "
                     f"carries inside. It is copied into the folder \"{folder}\" next to the project; send that "
                     f"folder along with the project."),
            confirm_text="Keep it beside the project", icon="INFO")

    def execute(self, context):
        it = _item(self, context)
        if it is None:
            return {"CANCELLED"}
        path = bpy.path.abspath(self.filepath)
        why = read_problem(path)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        try:
            dst = keep_beside(it, path)
        except (ValueError, OSError, RuntimeError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        note = f"{os.path.basename(dst)} is kept beside the project, in \"{os.path.basename(os.path.dirname(dst))}\""
        if needs_lighter(it):
            note += ". It is wider than 1920 px: Make a lighter copy plays more smoothly"
        self.report({"INFO"}, note)
        return {"FINISHED"}


class FRESING_OT_screen_lighter(bpy.types.Operator):
    """Makes a lighter copy of the screen's video – 1920 px on its long side, the same frames – and shows it instead.
    A 4K video plays far more smoothly in the 3D view this way. Runs in the background: Cancel stops it"""

    bl_idname = "fresing.screen_lighter"
    bl_label = "Make a lighter copy"
    bl_options = {"REGISTER"}

    key: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    _timer = None

    @classmethod
    def poll(cls, context):
        return not _JOB

    def invoke(self, context, event):
        return self._start(context, modal=context.window is not None and not bpy.app.background)

    def execute(self, context):
        return self._start(context, modal=False)

    def _start(self, context, modal: bool):
        it = _item(self, context)
        if it is None:
            return {"CANCELLED"}
        info = screens.movie_info(it)
        src = screens.video_path(it) or resolve(it)
        if info is None or not src:
            self.report({"WARNING"}, "This screen has no video to make a lighter copy of")
            return {"CANCELLED"}
        if not core.needs_lighter_copy(info[2], info[3]):
            self.report({"INFO"}, f"The video is {info[2]} x {info[3]} px – already light enough")
            return {"CANCELLED"}
        job = LighterJob(src, lighter_out(src), lighter_width(info[2], info[3]), info[1],
                         exe=None if modal else "")
        _JOB.update(job=job, key=it.key, text="Making a lighter copy")
        if not modal:
            job.poll()
            return self._finish(context)
        wm = context.window_manager
        self._timer = wm.event_timer_add(0.25, window=context.window)
        wm.modal_handler_add(self)
        context.scene.fresing.last_message = "Making a lighter copy of the video …"
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if longjob.swallow_undo(self, context, event, "lighter copy"):
            return {"RUNNING_MODAL"}
        job = _JOB.get("job")
        if job is None or event.type == "ESC" or _JOB.get("cancel"):
            if job is not None:
                job.cancel()
            self._end(context)
            context.scene.fresing.last_message = "Lighter copy cancelled – the screen keeps its video"
            self.report({"INFO"}, "Lighter copy cancelled")
            return {"CANCELLED"}
        if event.type != "TIMER":
            return {"PASS_THROUGH"}
        share, finished = job.poll()
        _JOB["text"] = f"Making a lighter copy: frame {job.done} of {job.frames}"
        _JOB["share"] = share
        for area in context.screen.areas if context.screen else ():
            area.tag_redraw()
        if not finished:
            return {"PASS_THROUGH"}
        return self._finish(context)

    def _end(self, context):
        if self._timer is not None:
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None
        _JOB.clear()

    def _finish(self, context):
        job, key = _JOB.get("job"), _JOB.get("key")
        self._end(context)
        if job.error:
            self.report({"WARNING"}, f"No lighter copy: {job.error}")
            return {"CANCELLED"}
        _part, it = screens.find(key)
        if it is None:                                   # the screen went while the copy was made
            job.cancel()
            return {"CANCELLED"}
        where = use_lighter(it, job.out)
        if not bpy.app.background:
            bpy.ops.ed.undo_push(message="Make a lighter copy")      # its one undo step (task 0565's rule)
        info = screens.movie_info(it)
        note = f"The screen shows a lighter copy now ({info[2]} x {info[3]} px, " \
               f"{'inside the project' if where == 'inside' else 'beside the project'})"
        context.scene.fresing.last_message = note
        self.report({"INFO"}, note)
        return {"FINISHED"}


class FRESING_OT_screen_lighter_cancel(bpy.types.Operator):
    """Stops making the lighter copy. The screen keeps the video it has"""

    bl_idname = "fresing.screen_lighter_cancel"
    bl_label = "Cancel"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return bool(_JOB)

    def execute(self, context):
        _JOB["cancel"] = True
        return {"FINISHED"}


def lighter_progress() -> tuple[str, float] | None:
    """(text, share) of the lighter copy running now, for a panel; None when none runs."""
    if not _JOB:
        return None
    return _JOB.get("text", "Making a lighter copy"), float(_JOB.get("share", 0.0))


CLASSES = (FRESING_OT_screen_video, FRESING_OT_screen_beside, FRESING_OT_screen_lighter,
           FRESING_OT_screen_lighter_cancel)
