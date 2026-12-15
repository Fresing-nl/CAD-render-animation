"""The finer sea in a project (task 0404): the bake of the FFT detail tiles (``core/sea_detail.py``) into the app's
cache folder, and what the sea's build reads of it.

**Where a bake lives.** ``<the app's cache folder>/sea/<project>/<bake key>/`` – the cache folder of the STEP imports
(``ops_import.cache_root``), never the project: the project keeps only its choices (Sea quality, Foam fade) and the
project's own folder name (``FRSea.bake_project``, made at its first bake). One folder per sea a shot shows: the key
is the plan's (``core.sea_detail.plan``: the sea's numbers, the level, the frame rate, the foam fade), so a shot whose
sea is another gets its own bake, two shots with the same sea share one, and a bake of numbers that changed is never
read (stale). A bake is written into ``<key>.partial`` and renamed when it is whole.

**What the sea draws.** ``in_use(scene)`` = the plan whose bake is there and whole, or None: then the sea draws as
Low (the sines + the shader's ripples, as before 0404). The sea's build (``surroundings._build_sea``) asks it, and its
settings key holds it (``surroundings._settings_key``: ``fine``), so a bake made, deleted or gone stale builds the sea
again (load: ``check``). Nothing is baked by itself – only the Make button (``ops_sea.FRESING_OT_sea_fine_make``),
the PC check and tests.
"""

from __future__ import annotations

import contextlib
import json
import os
import shutil
import time
import uuid

import bpy
import numpy as np

from ..core import sea_detail as D

CACHE = "sea"
TICK = 0.25                                # s of work per timer step of the modal job
SCENE = "FR sea bake"                      # a scene of its own for the EXR writer's settings (removed afterwards)
_STATE = {"running": False, "cancel": False, "progress": 0.0, "scene": "", "key": ""}


def running() -> bool:
    return bool(_STATE["running"])


def reset() -> None:
    """No fine sea is being made (the job ended, was cancelled, or another project was opened: task 0702)."""
    _STATE.update(running=False, cancel=False, progress=0.0, scene="", key="")


def progress() -> float:
    return float(_STATE["progress"])


_CACHE_IN: list = []                       # a folder of its own (the PC check): ``cache_in``


def cache_dir() -> str:
    if _CACHE_IN:
        return _CACHE_IN[-1]
    from .ops_import import cache_root
    return os.path.join(cache_root(), CACHE)


@contextlib.contextmanager
def cache_in(path: str):
    """Inside it, fine seas are made and read in ``path`` instead of the app's cache folder (the PC check)."""
    _CACHE_IN.append(path)
    try:
        yield path
    finally:
        _CACHE_IN.remove(path)


def project_id(scene, make: bool = False) -> str:
    """The project's own folder name under the sea cache ("" until its first bake)."""
    sea = scene.fresing.sea
    if not sea.bake_project and make:
        sea.bake_project = uuid.uuid4().hex[:12]
    return sea.bake_project


def fps(scene) -> float:
    r = scene.render
    return float(r.fps) / float(r.fps_base or 1.0)


def plan_of(scene):
    """The bake the scene's sea asks for (its quality, frame rate, foam fade), or None (Low, Custom, no short
    waves)."""
    from . import sea_settings
    sea = scene.fresing.sea
    if sea.type == "CUSTOM" or sea.quality == "LOW":
        return None
    spec = sea_settings.spec(scene)
    return D.plan(spec, sea.quality, fps(scene), float(sea.foam_fade))


def folder(scene, p, make: bool = False) -> str:
    pid = project_id(scene, make)
    return os.path.join(cache_dir(), pid or "unsaved", p.key)


def _info(path: str) -> dict:
    try:
        with open(os.path.join(path, D.INFO), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def is_ready(path: str, p) -> bool:
    """The bake at ``path`` is whole and of this plan (its key, its frame count, the last frame's files there)."""
    info = _info(path)
    if not info.get("done") or info.get("key") != p.key or int(info.get("frames", -1)) != p.frames:
        return False
    return all(os.path.isfile(os.path.join(path, D.FILE.format(tile=i, frame=p.frames))) for i in range(2))


def in_use(scene):
    """(plan, folder) of the finer sea the scene's sea draws, or None (it draws as Low)."""
    p = plan_of(scene)
    if p is None or not scene.fresing.sea.bake_project:
        return None
    path = folder(scene, p)
    return (p, path) if is_ready(path, p) else None


def key(scene) -> str:
    """The finer sea's part of the sea's settings key: its bake key when one is used, else ""."""
    use = in_use(scene)
    return use[0].key if use else ""


def size_of(path: str) -> int:
    total = 0
    for root, _dirs, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total


def project_size(scene) -> int:
    pid = scene.fresing.sea.bake_project
    return size_of(os.path.join(cache_dir(), pid)) if pid else 0


def status(scene) -> tuple[str, str]:
    """(state, words) for the Sea panel: "low" / "none" / "missing" / "made" / "running"."""
    sea = scene.fresing.sea
    if sea.type == "CUSTOM":
        return "none", ""
    if sea.quality == "LOW":
        return "low", "Low: the waves and the shader's ripples (no bake)"
    p = plan_of(scene)
    if p is None:
        return "none", "This sea has no short wind waves: it looks the same at every quality"
    if running() and _STATE["key"] == p.key:
        return "running", f"Making the fine sea: {100 * progress():.0f} %"
    if in_use(scene):
        mb = size_of(folder(scene, p)) / 1e6
        return "made", f"Fine sea made for this shot ({mb:,.0f} MB)"
    mb, s = D.estimate(p)
    return "missing", f"Fine sea not made for this shot – Make it (~{mb:,.0f} MB, ~{_secs(s)})"


def _secs(s: float) -> str:
    return f"{s:.0f} s" if s < 90 else f"{s / 60:.0f} min"


# ---------------------------------------------------------------------------
# the bake
# ---------------------------------------------------------------------------

def _writer_scene(codec: str):
    sc = bpy.data.scenes.get(SCENE) or bpy.data.scenes.new(SCENE)
    st = sc.render.image_settings
    st.file_format = "OPEN_EXR"
    st.color_mode = "RGBA"
    st.color_depth = "16"
    st.exr_codec = codec
    return sc


def _clean(sc, imgs) -> None:
    for im in imgs:
        try:
            bpy.data.images.remove(im)
        except (ReferenceError, RuntimeError):
            pass
    try:
        if sc is not None and sc.name in bpy.data.scenes:
            bpy.data.scenes.remove(sc)
    except (ReferenceError, RuntimeError):
        pass


def write_frame(sc, imgs, path: str, k: int, rgba) -> None:
    for i, (im, px) in enumerate(zip(imgs, rgba)):
        im.pixels.foreach_set(np.ascontiguousarray(px, np.float32).ravel())
        im.save_render(os.path.join(path, D.FILE.format(tile=i, frame=k)), scene=sc)


def steps(scene, p=None, path: str | None = None, notes: list | None = None):
    """The bake as a generator (the modal job's steps; progress 0 … 1 per yield). Writes ``<folder>.partial`` and
    renames it when whole; a closed generator (Cancel) deletes the partial folder."""
    p = p or plan_of(scene)
    if p is None:
        return
    final = path or folder(scene, p, make=True)
    part = final + ".partial"
    shutil.rmtree(part, ignore_errors=True)
    os.makedirs(part, exist_ok=True)
    t0 = time.perf_counter()
    sc, imgs = None, []
    done = False
    try:
        sc = _writer_scene(p.level.codec)
        imgs = [bpy.data.images.new(f"FR sea bake {i}", p.n, p.n, alpha=True, float_buffer=True) for i in range(2)]
        for im in imgs:
            im.colorspace_settings.is_data = True
        tiles = D.Tiles(p)
        yield 0.02
        for k, rgba in tiles.frames():
            write_frame(sc, imgs, part, k, rgba)
            yield 0.02 + 0.98 * k / p.frames
        info = tiles.info()
        info.update(done=True, seconds=round(time.perf_counter() - t0, 1), bytes=size_of(part))
        with open(os.path.join(part, D.INFO), "w", encoding="utf-8") as f:
            json.dump(info, f, indent=1)
        shutil.rmtree(final, ignore_errors=True)
        os.replace(part, final)
        done = True
        if path is None and bpy.data.filepath:           # task 0702: this saved file uses the folder
            on_save(bpy.data.filepath)
        if notes is not None:
            notes.append(info)
    finally:
        _clean(sc, imgs)
        if not done:
            shutil.rmtree(part, ignore_errors=True)


def bake_now(scene, p=None, path: str | None = None) -> dict:
    """The whole bake at once (background, the PC check, tests). Returns bake.json's numbers ({} when nothing to
    bake)."""
    notes: list = []
    for _ in steps(scene, p, path, notes):
        pass
    return notes[0] if notes else {}


def remove(scene) -> int:
    """Deletes every fine sea of this project from the cache folder; the bytes freed. Task 0702: while another saved
    project (a "Save as" copy) uses the same folder, this project only lets go of it (it draws as Low, the other keeps
    its fine sea): 0 bytes freed."""
    pid = scene.fresing.sea.bake_project
    if not pid:
        return 0
    others = other_users(scene)
    if others:
        _write_users(pid, others)
        scene.fresing.sea.bake_project = ""
        return 0
    path = os.path.join(cache_dir(), pid)
    n = size_of(path)
    shutil.rmtree(path, ignore_errors=True)
    return n


# ---------------------------------------------------------------------------
# the sea follows its bake (made, deleted, gone stale)
# ---------------------------------------------------------------------------

def check(scene) -> bool:
    """Builds the sea again (only the sea) when the finer sea it draws is not the one it should: a bake was made or
    deleted, or the sea's numbers no longer fit the bake it drew (then it draws as Low). True when it did. A sea
    built before task 0404, or one whose other settings changed too, is left as it is (``world.apply`` builds it)."""
    from . import surroundings as S
    root = S.root_object()
    if root is None or not root.get("fr_key") or not root.get("fr_kind"):
        return False
    try:
        old = json.loads(root["fr_key"])
    except (TypeError, ValueError):
        return False
    if "spec" not in old or old.get("fine", "") == key(scene):
        return False
    s = scene.fresing
    kind = S.wanted(s)
    if not kind:
        return False
    new = json.dumps(S._settings_key(s, kind), sort_keys=True)
    models = json.dumps(S._models_key(scene))
    if not S._sea_only(root, new, models, scene):
        return False
    S._rebuild_sea(scene, s, kind, root)
    S.drop_fine_images()
    return True


@bpy.app.handlers.persistent
def _on_load(_dummy=None):
    for scene in bpy.data.scenes:
        if scene.name == SCENE or not hasattr(scene, "fresing"):
            continue
        try:
            if scene.fresing.sea.bake_project:
                check(scene)
        except Exception as exc:                  # never in the way of opening a project
            print("Fresing Render: the fine sea could not be checked:", exc)


@bpy.app.handlers.persistent
def _before_load(_dummy=None, *_args):
    """Task 0702: the job of the project being closed ends with it (its operator's ``cancel`` throws the half-made
    bake away; this makes sure Make and Cancel are free in the next project, whatever order Blender runs them in)."""
    reset()


# task 0702 (review 0666 C 10): a project's fine-sea folder is shared by its copies ("Save as", a backup, the render
# queue's copy: the same sea, the same bake, read by all). Its file ``USERS`` lists the saved files that use it, so
# Delete in one project takes only that project off it – the folder goes once no other project uses it.
USERS = "projects.txt"                      # in a project's folder: the saved files that use it, one a line


def _norm(path: str) -> str:
    return os.path.normcase(os.path.abspath(path)) if path else ""


def users(pid: str) -> list[str]:
    try:
        with open(os.path.join(cache_dir(), pid, USERS), encoding="utf-8") as f:
            return [ln.strip() for ln in f if ln.strip()]
    except OSError:
        return []


def _write_users(pid: str, paths: list) -> None:
    folder = os.path.join(cache_dir(), pid)
    if os.path.isdir(folder):
        with open(os.path.join(folder, USERS), "w", encoding="utf-8") as f:
            f.write("".join(p + "\n" for p in dict.fromkeys(paths)))


def other_users(scene) -> list[str]:
    """The other saved projects that still use this project's fine-sea folder – not its backups, not the render
    queue's copies (``<output>/_queue/copies``): those are the project's own, not a project of their own."""
    from ..core import backups as backups_core
    pid = scene.fresing.sea.bake_project
    me = _norm(bpy.data.filepath)
    queue = os.path.normcase(os.sep + "_queue" + os.sep)
    return [p for p in users(pid) if pid and p != me and os.path.isfile(p) and queue not in p
            and backups_core.parse_any(os.path.basename(p)) is None]


def on_save(filepath: str) -> None:
    """Before a save to ``filepath``: the file joins the users of each scene's fine-sea folder."""
    target = _norm(filepath)
    if not target:
        return
    for scene in bpy.data.scenes:
        sea = getattr(getattr(scene, "fresing", None), "sea", None)
        pid = getattr(sea, "bake_project", "")
        if pid and os.path.isdir(os.path.join(cache_dir(), pid)):
            have = users(pid)
            if target not in have:
                _write_users(pid, have + [target])


@bpy.app.handlers.persistent
def _before_save(filepath=None, *_args):
    try:
        on_save(filepath if isinstance(filepath, str) else "")
    except Exception as exc:                     # noqa: BLE001 - never stop a save
        print("Fresing Render: the fine sea's projects were not written down:", exc)


def _handlers() -> tuple:
    from . import sea_settings
    return (("load_post", _on_load), ("load_pre", _before_load), ("save_pre", _before_save),
            ("load_post", sea_settings.new_project))      # task 0702: a new project's sea is an ocean type


def _after_start():
    from . import sea_settings
    try:
        sea_settings.new_project()
    except Exception as exc:  # noqa: BLE001 - never stop the app's start
        print("Fresing Render (sea):", exc)
    return None


def register():
    for name, fn in _handlers():
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)
    if not bpy.app.background:              # the app's first start enables the extension inside load_post
        bpy.app.timers.register(_after_start, first_interval=0.2)


def unregister():
    for name, fn in _handlers():
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
    _STATE.update(running=False, cancel=True)
