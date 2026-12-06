"""The gear pictures in the app (task 0544, Lifting G2p; study 0503 pick 3 "app"): every piece of lifting gear drawn from
the app's own shapes the first time it is needed, kept as PNGs in the app's cache folder, handed to the canvas (0545) as
GPU textures and to panels as icon ids. What a picture shows: ``core/lifting_pictures.py``.

The interface for 0545 / 0546 (keep it):

* ``texture(kind, node, size=128, item=None)`` -> ``gpu.types.GPUTexture`` (the canvas draws it in its own layer); the
  stand-in's texture while the picture is being made; None where there is no graphics context (background).
* ``icon_id(kind, node, size=128, item=None)`` -> a ``bpy.utils.previews`` icon id for ``template_icon`` /
  ``layout.label(icon_value=)``; the stand-in's while it is being made (0 in the background).
* ``ready(kind, node, item=None)`` -> True when both sizes are there (memory or cache).
* ``stand_in(size=128)`` -> the stand-in's texture (a quiet grey ring); ``stand_in_icon(size)`` its icon id.
* ``on_ready.append(f)`` -> ``f(key)`` after a picture was made (the canvas redraws; every 3D view, node editor and
  side panel is tagged anyway).
* ``image(kind, node, size, item=None, wait=False)`` -> the picture as (size, size, 4) float RGBA (rows bottom to top),
  None until made; ``wait=True`` makes it now (tests, the PC check, the contact sheet).

Nothing blocks the UI: a picture not made yet is queued and made in a timer step (~15–55 ms a picture on the web
machine, at most ~30 ms of work a step, then the next step), the stand-in shows meanwhile. A cached PNG is read at once
(~1 ms). ``node`` is a node of the set's text (``core/lifting_set``); ``item`` a library item (``core/lifting_library``)
when the caller has it – a node whose ``ref`` names a file of the user's library is read too. An item with a model gets
its picture from the model (the STEP / mesh reader in its own process, the app's import way – no OpenCascade inside
Blender), keyed by the model file's content hash; until it is read the kind's own picture shows; a model that cannot be
read keeps the kind's picture.

The cache: ``<the app's cache folder>/gear_pictures/v<SHAPES_VERSION>/<key>_<size>.png`` beside the STEP imports'
caches (``ops_import.cache_root``); older version folders not used for 30 days are removed (never a newer one's). Never inside a project. A folder that cannot be
written: the pictures are kept in memory only, one line in the System Console.
"""

from __future__ import annotations

import os
import shutil
import time

import numpy as np

from ..core import lifting_pictures as LP

STEP_BUDGET = 0.030            # s of picture work per timer step
on_ready: list = []            # f(key) after a picture was made

_S: dict = {"mem": {}, "icons": {}, "tex": {}, "queue": {}, "jobs": {}, "failed": set(), "folder": None,
            "checked": False, "coll": None, "timer": False, "items": {}, "times": {}, "gpu": None}
FOLDER_OVERRIDE: list = []     # tests: [folder] (or [None] = cannot be written)


def _say(text: str) -> None:
    print(f"Fresing Render: {text}", flush=True)


# ---------------------------------------------------------------------------------------------------------------------
# the cache folder

def folder() -> str | None:
    """The version's picture folder, made once; None when it cannot be written (memory only)."""
    if _S["checked"]:
        return _S["folder"]
    _S["checked"] = True
    try:
        if FOLDER_OVERRIDE:
            base = FOLDER_OVERRIDE[0]
            if base is None:
                raise OSError("no folder")
        else:
            from . import ops_import
            base = os.path.join(ops_import.cache_root(), "gear_pictures")
        d = os.path.join(base, f"v{LP.SHAPES_VERSION}")
        os.makedirs(d, exist_ok=True)
        probe = os.path.join(d, f".probe-{os.getpid()}")
        with open(probe, "wb") as fh:                  # try for real (Windows says yes to every folder)
            fh.write(b"x")
        os.remove(probe)
        _touch(d)
        _remove_old(base)
        _S["folder"] = d
    except OSError as exc:
        _S["folder"] = None
        _say(f"gear pictures are kept in memory only – the cache folder cannot be written ({exc})")
    return _S["folder"]


UNUSED_DAYS = 30               # an older version's folder nobody used for this long is removed


def _touch(d: str) -> None:
    """Mark a version folder as used now (another install with an older version looks at this)."""
    try:
        with open(os.path.join(d, ".used"), "wb") as fh:
            fh.write(b"x")
    except OSError:
        pass


def _remove_old(base: str) -> None:
    """Remove the folders of OLDER shape versions not used for ``UNUSED_DAYS``; never a newer version's (two installs
    with other versions share this cache folder) and never one used lately."""
    now = time.time()
    for name in os.listdir(base):
        if not (name.startswith("v") and name[1:].isdigit()) or int(name[1:]) >= LP.SHAPES_VERSION:
            continue
        path = os.path.join(base, name)
        try:
            used = os.path.getmtime(os.path.join(path, ".used"))
        except OSError:
            try:
                used = os.path.getmtime(path)
            except OSError:
                continue
        if now - used > UNUSED_DAYS * 86400:
            shutil.rmtree(path, ignore_errors=True)


def forget(memory_only: bool = False) -> None:
    """Drop every picture held in memory (and the cache folder's answer): tests, a changed folder."""
    _S["mem"].clear()
    _S["queue"].clear()
    _S["failed"].clear()
    _S["items"].clear()
    _S["own_failed"] = set()
    _free_gpu()
    if not memory_only:
        _S["checked"] = False
        _S["folder"] = None


def _free_gpu() -> None:
    _S["tex"].clear()
    if _S["coll"] is not None:
        try:
            import bpy.utils.previews
            bpy.utils.previews.remove(_S["coll"])
        except Exception:  # noqa: BLE001
            pass
        _S["coll"] = None
    _S["icons"].clear()


# ---------------------------------------------------------------------------------------------------------------------
# which picture

def _item_of(node: dict | None, item=None):
    if item is not None:
        return item
    ref = str((node or {}).get("ref") or "")
    if not ref or ref.startswith("builtin:") or not os.path.exists(ref):
        return None
    try:
        sig = (ref, os.path.getmtime(ref))
    except OSError:
        return None
    if sig not in _S["items"]:
        from ..core import lifting_library as LL
        try:
            _S["items"][sig] = LL.read_item(ref)
        except Exception:  # noqa: BLE001 – unreadable: the kind's own picture
            _S["items"][sig] = None
    return _S["items"][sig]


def _model_of(node, item):
    it = _item_of(node, item)
    m = getattr(it, "model", None) if it is not None else None
    return m if m and os.path.isfile(m) else None


def key(kind: str, node: dict | None = None, item=None) -> str:
    """The picture's key (``lifting_pictures.key_of``); an item with a model: its content hash."""
    model = _model_of(node, item)
    if model:
        try:
            return LP.key_of(kind, node, model_hash=LP.own_hash(model))
        except OSError:
            pass
    return LP.key_of(kind, node)


def _kind_key(kind, node):
    return LP.key_of(kind, node)


# ---------------------------------------------------------------------------------------------------------------------
# memory, disk, queue

def _have(k: str) -> bool:
    return all((k, s) in _S["mem"] for s in LP.SIZES)


def _from_disk(k: str) -> bool:
    d = folder()
    if not d:
        return False
    got = {}
    for s in LP.SIZES:
        p = os.path.join(d, LP.file_name(k, s))
        if not os.path.isfile(p):
            return False
        try:
            with open(p, "rb") as fh:
                got[s] = LP.png_read(fh.read())
        except (OSError, ValueError, Exception):  # noqa: BLE001 – a broken file: made again
            return False
    for s, img in got.items():
        _S["mem"][(k, s)] = img
    return True


def _store(k: str, imgs: dict) -> None:
    for s, img in imgs.items():
        _S["mem"][(k, s)] = img
        _S["tex"].pop((k, s), None)
        _S["icons"].pop((k, s), None)
    d = folder()
    if d:
        try:
            for s, img in imgs.items():
                p = os.path.join(d, LP.file_name(k, s))
                tmp = f"{p}.{os.getpid()}.tmp"
                with open(tmp, "wb") as fh:
                    fh.write(LP.png_bytes(img))
                os.replace(tmp, p)
        except OSError as exc:
            _say(f"a gear picture could not be saved – kept in memory ({exc})")
    for f in list(on_ready):
        try:
            f(k)
        except Exception:  # noqa: BLE001
            pass
    _redraw()


def ready(kind: str, node: dict | None = None, item=None) -> bool:
    """Both sizes of the picture are there (in memory or the cache)."""
    k = key(kind, node, item)
    return _have(k) or _from_disk(k)


def _want(kind, node, item) -> str:
    """The key to show now: the picture's own when it is there; else it is queued and the kind's picture (an own item
    still being read) or "" (the stand-in) is shown."""
    k = key(kind, node, item)
    if _have(k) or _from_disk(k):
        return k
    if k not in _S["failed"]:
        _S["queue"].setdefault(k, (kind, dict(node or {}), item))
        _start_timer()
    if k.startswith("own/"):
        kk = _kind_key(kind, node)
        if _have(kk) or _from_disk(kk):
            return kk
        if kk not in _S["failed"]:
            _S["queue"].setdefault(kk, (kind, {x: v for x, v in (node or {}).items() if x != "ref"}, None))
    return ""


def image(kind: str, node: dict | None = None, size: int = LP.NODE, item=None, wait: bool = False):
    """The picture (size, size, 4) float RGBA, rows bottom to top; None until it is made (``wait``: make it now)."""
    k = key(kind, node, item)
    if not (_have(k) or _from_disk(k)):
        if not wait:
            _want(kind, node, item)
            return None
        make_now(kind, node, item)
    return _S["mem"].get((k, size))


# ---------------------------------------------------------------------------------------------------------------------
# drawing

def _gpu_ok() -> bool:
    if _S["gpu"] is None:
        try:
            import gpu
            off = gpu.types.GPUOffScreen(8, 8)
            off.free()
            _S["gpu"] = True
        except Exception:  # noqa: BLE001 – background / no graphics context: NumPy draws
            _S["gpu"] = False
    return _S["gpu"]


def draw(parts, view=LP.DEFAULT_VIEW) -> dict:
    """The parts drawn at every size: {size: (size, size, 4)}. On the graphics card (4 x 4 samples at the largest size),
    else with NumPy (2 x 2)."""
    pos, col = LP.shade(parts, view)
    top = max(LP.SIZES)
    if _gpu_ok():
        try:
            return LP.sizes_from(_draw_gpu(pos, col, top * LP.SAMPLES))
        except Exception:  # noqa: BLE001
            _S["gpu"] = False
    return LP.sizes_from(LP.raster(pos, col, top * 2))


def _draw_gpu(pos, col, W: int) -> np.ndarray:
    import gpu
    from gpu_extras.batch import batch_for_shader
    from mathutils import Matrix
    off = gpu.types.GPUOffScreen(W, W)
    try:
        shader = gpu.shader.from_builtin("SMOOTH_COLOR")
        batch = batch_for_shader(shader, "TRIS", {"pos": pos.astype(np.float32), "color": col.astype(np.float32)})
        with off.bind():
            fb = gpu.state.active_framebuffer_get()
            fb.clear(color=(0.0, 0.0, 0.0, 0.0), depth=1.0)
            gpu.state.depth_test_set("LESS_EQUAL")
            gpu.state.depth_mask_set(True)
            with gpu.matrix.push_pop():
                gpu.matrix.load_matrix(Matrix.Identity(4))
                gpu.matrix.load_projection_matrix(Matrix(LP.projection(pos).tolist()))
                batch.draw(shader)
            buf = fb.read_color(0, 0, W, W, 4, 0, "UBYTE")      # 8 bits a sample: 4 x less to read back
            gpu.state.depth_test_set("NONE")
            gpu.state.depth_mask_set(False)
        return np.asarray(buf, np.uint8).reshape(W, W, 4).astype(np.float32) * (1.0 / 255.0)
    finally:
        off.free()


def _parts(kind, node, item):
    """The meshes to draw: an own item's model once it is read (None: still reading), else the kind's shapes."""
    model = _model_of(node, item)
    if model:
        mesh = _own_mesh(model)
        if mesh is None:
            return None
        return [(mesh, LP.STEEL)]
    return LP.parts_of(kind, node)


def make_now(kind: str, node: dict | None = None, item=None) -> str:
    """Make one picture now (both sizes) and keep it; an own item's model is read and waited for. Returns its key."""
    k = key(kind, node, item)
    t0 = time.perf_counter()
    model = _model_of(node, item)
    if model:
        while _own_mesh(model) is None and _fail_key(model) not in _S.get("own_failed", set()):
            time.sleep(0.05)
    try:
        parts = _parts(kind, node, item)
        if parts is None:
            raise ValueError("the model could not be read")
        _store(k, draw(parts, LP.VIEW.get(kind, LP.DEFAULT_VIEW)))
        _S["times"][k] = time.perf_counter() - t0
    except Exception as exc:  # noqa: BLE001 – the stand-in stays
        _S["failed"].add(k)
        _say(f"no picture for {k}: {exc}")
    return k


def _work() -> float | None:
    """One timer step: pictures made for up to ``STEP_BUDGET``; an own item whose model is still read waits."""
    t0 = time.perf_counter()
    for k in list(_S["queue"]):
        if time.perf_counter() - t0 > STEP_BUDGET:
            break
        kind, node, item = _S["queue"][k]
        if _have(k):
            _S["queue"].pop(k, None)
            continue
        model = _model_of(node, item)
        if model and _own_mesh(model) is None:
            if _fail_key(model) in _S.get("own_failed", set()):
                _S["queue"].pop(k, None)
                _S["failed"].add(k)
            continue                                   # still reading: look again next step
        _S["queue"].pop(k, None)
        t1 = time.perf_counter()
        try:
            parts = _parts(kind, node, item)
            _store(k, draw(parts, LP.VIEW.get(kind, LP.DEFAULT_VIEW)))
            _S["times"][k] = time.perf_counter() - t1
        except Exception as exc:  # noqa: BLE001
            _S["failed"].add(k)
            _say(f"no picture for {k}: {exc}")
    if _S["queue"]:
        return 0.02 if not any(_model_of(n, i) for _, n, i in _S["queue"].values()) else 0.1
    _S["timer"] = False
    return None


def _start_timer() -> None:
    """Start the picture timer unless it runs. Blender drops a timer that is not persistent at File > Open, so ask
    Blender, never a flag (task 0551f)."""
    import bpy
    if bpy.app.timers.is_registered(_work):
        _S["timer"] = True
        return
    _S["timer"] = True
    bpy.app.timers.register(_work, first_interval=0.0, persistent=True)


def work_all(timeout: float = 60.0) -> None:
    """Make every queued picture now (tests, the PC check): the timer's steps run here until the queue is empty."""
    end = time.time() + timeout
    while _S["queue"] and time.time() < end:
        if _work() is None:
            break
        time.sleep(0.01)


def _redraw() -> None:
    try:
        import bpy
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                if area.type in ("NODE_EDITOR", "VIEW_3D", "PROPERTIES"):
                    area.tag_redraw()
    except Exception:  # noqa: BLE001 – background
        pass


# ---------------------------------------------------------------------------------------------------------------------
# your own items: the model read by the import's reader in its own process

def _fail_key(model: str) -> tuple:
    """A model that failed is remembered by its path AND the file's stamp: a fixed file is tried again."""
    try:
        st = os.stat(model)
        return (model, st.st_mtime_ns, st.st_size)
    except OSError:
        return (model, 0, 0)


def _own_mesh(model: str):
    """The model as one mesh, or None while it is being read (started on the first ask)."""
    sig = LP.own_hash(model)
    done = _S.setdefault("own_mesh", {})
    if sig in done:
        return done[sig]
    jobs = _S["jobs"]
    job = jobs.get(sig)
    if job is None:
        from ..importer.runner import ImportJob
        base = folder()
        root = os.path.join(os.path.dirname(base), "models") if base else os.path.join(
            _tmp_root(), "fresing_gear_models")
        job = ImportJob(model, "draft", root)
        jobs[sig] = job
        _S.setdefault("own_t0", {})[sig] = time.perf_counter()
        if job.cached:
            job.done = True
        else:
            job.start()
    if not job.done and not job.poll():
        return None
    jobs.pop(sig, None)
    if job.error:
        _S.setdefault("own_failed", set()).add(_fail_key(model))
        _say(f"the model {os.path.basename(model)} could not be read for its picture: {job.error}")
        return None
    try:
        mesh = LP.mesh_from_cache(job.cache_dir)
    except Exception as exc:  # noqa: BLE001
        _S.setdefault("own_failed", set()).add(_fail_key(model))
        _say(f"the model {os.path.basename(model)} has no shape for its picture: {exc}")
        return None
    done[sig] = mesh
    _S["times"]["read " + sig] = time.perf_counter() - _S.get("own_t0", {}).get(sig, time.perf_counter())
    return mesh


def _tmp_root() -> str:
    import tempfile
    return tempfile.gettempdir()


# ---------------------------------------------------------------------------------------------------------------------
# icons and textures

def _coll():
    if _S["coll"] is None:
        import bpy.utils.previews
        _S["coll"] = bpy.utils.previews.new()
    return _S["coll"]


def _icon_of(name: str, img: np.ndarray) -> int:
    try:
        c = _coll()
        p = c.get(name) or c.new(name)
        px = img.shape[0]
        p.image_size = (px, px)
        p.image_pixels_float.foreach_set(np.ascontiguousarray(img, np.float32).ravel())
        s = max(1, px // 32)                           # Blender's small icon: 32 px
        small = img.reshape(px // s, s, px // s, s, 4).mean(axis=(1, 3)).astype(np.float32)
        p.icon_size = (small.shape[1], small.shape[0])
        p.icon_pixels_float.foreach_set(small.ravel())
        return p.icon_id
    except Exception:  # noqa: BLE001 – background: no icons
        return 0


def _tex_of(img: np.ndarray):
    try:
        import gpu
        buf = gpu.types.Buffer("FLOAT", img.size, np.ascontiguousarray(img, np.float32).ravel())
        return gpu.types.GPUTexture((img.shape[1], img.shape[0]), format="RGBA16F", data=buf)
    except Exception:  # noqa: BLE001 – no graphics context
        return None


def stand_in(size: int = LP.NODE):
    """The stand-in's texture (a quiet grey ring) while a picture is being made; None without a graphics context."""
    k = ("", int(size))
    if k not in _S["tex"]:
        _S["tex"][k] = _tex_of(LP.stand_in(int(size)))
    return _S["tex"][k]


def stand_in_icon(size: int = LP.NODE) -> int:
    k = ("", int(size))
    if k not in _S["icons"]:
        _S["icons"][k] = _icon_of(f"stand_in_{int(size)}", LP.stand_in(int(size)))
    return _S["icons"][k]


def _size(size) -> int:
    s = int(size or LP.NODE)
    return s if s in LP.SIZES else min(LP.SIZES, key=lambda x: abs(x - s))


def texture(kind: str, node: dict | None = None, size: int = LP.NODE, item=None):
    """The picture as a GPU texture (the canvas draws it in its own layer); the stand-in's while it is being made."""
    size = _size(size)
    k = _want(kind, node, item)
    if not k:
        return stand_in(size)
    if (k, size) not in _S["tex"]:
        _S["tex"][(k, size)] = _tex_of(_S["mem"][(k, size)])
    return _S["tex"][(k, size)]


def icon_id(kind: str, node: dict | None = None, size: int = LP.NODE, item=None) -> int:
    """The picture's icon id for ``template_icon`` / ``label(icon_value=)``; the stand-in's while it is being made."""
    size = _size(size)
    k = _want(kind, node, item)
    if not k:
        return stand_in_icon(size)
    if (k, size) not in _S["icons"]:
        _S["icons"][(k, size)] = _icon_of(f"{k}_{size}", _S["mem"][(k, size)])
    return _S["icons"][(k, size)]


def times() -> dict:
    """Seconds per picture made in this session (and "read <hash>" for own items' models)."""
    return dict(_S["times"])


def register() -> None:
    pass


def unregister() -> None:
    _free_gpu()
    for job in list(_S["jobs"].values()):
        try:
            if job.proc and job.proc.poll() is None:
                job.proc.kill()
        except Exception:  # noqa: BLE001
            pass
    _S["jobs"].clear()
