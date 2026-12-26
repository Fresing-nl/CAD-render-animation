"""The pictures of Fresing's own environments and props (task 0508, the owner's OK round): small flat-shaded drawings of
the app's own models, made the first time they are shown and kept as PNGs per PC – the way 0544's gear pictures are
(``blender/gear_pictures.py``: the same drawing on the graphics card, the NumPy drawing without one, the same PNGs).
What is drawn: ``core/asset_pictures.py``.

* ``icon_id(kind, code)`` -> an icon id for ``template_icon``; 0 while the picture is being made (the caller then
  shows Blender's icon) or for a kind without pictures.
* ``image(kind, code, wait=False)`` -> (SIZE, SIZE, 4) float RGBA, rows bottom to top; None until made.
* ``ready(kind, code)``, ``work_all()`` (tests, the PC check), ``forget()``.

Nothing blocks the UI: a picture not made yet is queued and made in a timer step (one picture a step), a cached PNG is
read at once. Never in a project – nothing is added to ``bpy.data``. The cache:
``<the app's cache folder>/asset_pictures/v<VERSION>/<kind>__<code>_256.png``; a folder that cannot be written keeps them
in memory only (one line in the System Console).
"""
from __future__ import annotations

import os
import time
from types import SimpleNamespace

import numpy as np

from ..core import asset_pictures as AP
from ..core import lifting_pictures as LP

_S: dict = {"mem": {}, "icons": {}, "queue": {}, "failed": set(), "folder": None, "checked": False, "coll": None,
            "times": {}}
FOLDER_OVERRIDE: list = []     # tests: [folder] (or [None] = cannot be written)


def _say(text: str) -> None:
    print(f"Fresing Render: {text}", flush=True)


def folder() -> str | None:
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
            base = os.path.join(ops_import.cache_root(), "asset_pictures")
        d = os.path.join(base, f"v{AP.VERSION}")
        os.makedirs(d, exist_ok=True)
        probe = os.path.join(d, f".probe-{os.getpid()}")
        with open(probe, "wb") as fh:                  # try for real (Windows says yes to every folder)
            fh.write(b"x")
        os.remove(probe)
        _S["folder"] = d
    except OSError as exc:
        _S["folder"] = None
        _say(f"asset pictures are kept in memory only – the cache folder cannot be written ({exc})")
    return _S["folder"]


def forget(memory_only: bool = False) -> None:
    _S["mem"].clear()
    _S["queue"].clear()
    _S["failed"].clear()
    _S["icons"].clear()
    if _S["coll"] is not None:
        try:
            import bpy.utils.previews
            bpy.utils.previews.remove(_S["coll"])
        except Exception:  # noqa: BLE001
            pass
        _S["coll"] = None
    if not memory_only:
        _S["checked"] = False
        _S["folder"] = None


# ---------------------------------------------------------------------------------------------------------------------
# what is drawn

def _triangles(m) -> tuple:
    """A ``surroundings._Mesh`` as (points, triangles): every face a fan."""
    V = np.concatenate(m.verts)
    tris = []
    for f in m.faces:
        f = np.atleast_2d(np.asarray(f))
        for j in range(1, f.shape[1] - 1):
            tris.append(np.stack([f[:, 0], f[:, j], f[:, j + 1]], axis=1))
    return V, (np.concatenate(tris).astype(np.int64) if tris else np.zeros((0, 3), np.int64))


def _meshes(shapes, code: str = "", cull_roles=(), view=None) -> list:
    """[(mesh, rgb)] – one triangle mesh per colour – from code shapes (the surroundings' own mesher)."""
    from .surroundings import _Mesh
    by_mat: dict = {}
    for role, sh in shapes:
        by_mat.setdefault((sh.mat, role in cull_roles), []).append(sh)
    out = []
    for (mat, cull), group in sorted(by_mat.items()):
        m = _Mesh()
        for sh in group:
            m.shape(sh, 0)
        if not m.verts:
            continue
        V, T = _triangles(m)
        V, T = AP.clamp(V, T, code)
        if cull and len(T):
            T = T[AP.facing(V, T, view)]
        if len(T):
            out.append((SimpleNamespace(verts=V, tris=T), AP.colour(mat)))
    return out


def parts_of(kind: str, code: str) -> list:
    from ..core import surroundings as S
    view = AP.VIEW[kind]
    if kind == "part":                                          # task 0859b: the parts library's own shapes (mm)
        from ..core.parts import Look, shapes
        k, s, own = AP.part_of(code)
        return [(SimpleNamespace(verts=m.v, tris=m.t), AP.part_look(Look("", *own[f"{a}/{n}"]) if f"{a}/{n}" in own else k.look(look)))
                for a, ps in k.parts(AP.part_settings(k, s)).items() for n, (look, pieces) in ps.items() for m in (shapes.mesh_of(pieces),)]
    if kind == "prop":
        return _meshes([("prop", sh) for sh in S.prop_shapes(code)])
    if code == "SEA":
        V, T = AP.sea_grid()
        parts = [(SimpleNamespace(verts=V, tris=T), AP.SEA_RGB)]
    else:
        lay = S.build(code, AP.MACHINE, AP.DETAIL.get(code, "DETAILED"))
        shapes = [(r, sh) for r in AP.ENV_ROLES for sh in lay.parts.get(r, [])]
        parts = _meshes(shapes, code, cull_roles=("shell",), view=view)
        sea = AP.water(code)
        if sea is not None:
            parts.append((SimpleNamespace(verts=sea[0], tris=sea[1]), AP.SEA_RGB))
    w, d, h = AP.MACHINE
    box = S.Box("machine", 0.0, 0.0, 0.0, w, d, h)
    from .surroundings import _Mesh
    m = _Mesh()
    m.shape(box, 0)
    V, T = _triangles(m)
    parts.append((SimpleNamespace(verts=V, tris=T), AP.MACHINE_RGB))
    return parts


def draw(parts, view) -> np.ndarray:
    from . import gear_pictures as GP
    pos, col = LP.shade(parts, view)
    if GP._gpu_ok():
        try:
            return LP.sizes_from(GP._draw_gpu(pos, col, AP.SIZE * LP.SAMPLES), sizes=(AP.SIZE,))[AP.SIZE]
        except Exception:  # noqa: BLE001
            GP._S["gpu"] = False
    return LP.sizes_from(LP.raster(pos, col, AP.SIZE * 2), sizes=(AP.SIZE,), ss=2)[AP.SIZE]


# ---------------------------------------------------------------------------------------------------------------------
# memory, disk, queue

def _from_disk(k: str) -> bool:
    d = folder()
    p = os.path.join(d, AP.file_name(k)) if d else ""
    if not p or not os.path.isfile(p):
        return False
    try:
        with open(p, "rb") as fh:
            _S["mem"][k] = LP.png_read(fh.read())
        return True
    except Exception:  # noqa: BLE001 – a broken file: made again
        return False


def _store(k: str, img: np.ndarray) -> None:
    _S["mem"][k] = img
    _S["icons"].pop(k, None)
    d = folder()
    if d:
        p = os.path.join(d, AP.file_name(k))
        tmp = f"{p}.{os.getpid()}.tmp"
        try:
            with open(tmp, "wb") as fh:
                fh.write(LP.png_bytes(img))
            os.replace(tmp, p)
        except OSError as exc:
            _say(f"an asset picture could not be saved – kept in memory ({exc})")


def ready(kind: str, code: str) -> bool:
    k = AP.key(kind, code)
    return k in _S["mem"] or _from_disk(k)


def make_now(kind: str, code: str) -> str:
    k = AP.key(kind, code)
    t0 = time.perf_counter()
    try:
        _store(k, draw(parts_of(kind, code), AP.VIEW[kind]))
        _S["times"][k] = time.perf_counter() - t0
    except Exception as exc:  # noqa: BLE001 – Blender's icon stays
        _S["failed"].add(k)
        _say(f"no picture for {k}: {exc}")
    return k


def image(kind: str, code: str, wait: bool = False):
    if kind not in AP.KINDS or not code:
        return None
    k = AP.key(kind, code)
    if not ready(kind, code):
        if not wait:
            _queue(kind, code)
            return None
        make_now(kind, code)
    return _S["mem"].get(k)


def _queue(kind: str, code: str) -> None:
    k = AP.key(kind, code)
    if k in _S["failed"] or k in _S["queue"]:
        return
    _S["queue"][k] = (kind, code)
    import bpy
    if not bpy.app.timers.is_registered(_work):
        bpy.app.timers.register(_work, first_interval=0.05, persistent=True)


def _work():
    """One timer step: one picture (a hall takes ~0.05–0.3 s on the graphics card), then the panels redraw."""
    if not _S["queue"]:
        return None
    k = next(iter(_S["queue"]))
    kind, code = _S["queue"].pop(k)
    if k not in _S["mem"]:
        make_now(kind, code)
    _redraw()
    return 0.02 if _S["queue"] else None


def work_all(timeout: float = 120.0) -> None:
    end = time.time() + timeout
    while _S["queue"] and time.time() < end:
        _work()


def _redraw() -> None:
    try:
        import bpy
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                area.tag_redraw()
    except Exception:  # noqa: BLE001 – background
        pass


def times() -> dict:
    return dict(_S["times"])


# ---------------------------------------------------------------------------------------------------------------------
# icons

def _coll():
    if _S["coll"] is None:
        import bpy.utils.previews
        _S["coll"] = bpy.utils.previews.new()
    return _S["coll"]


def icon_id(kind: str, code: str) -> int:
    """The picture's icon id; 0 while it is being made or where there is no picture (the caller draws its icon)."""
    img = image(kind, code)
    if img is None:
        return 0
    k = AP.key(kind, code)
    if k not in _S["icons"]:
        try:
            c = _coll()
            p = c.get(k) or c.new(k)
            px = img.shape[0]
            p.image_size = (px, px)
            p.image_pixels_float.foreach_set(np.ascontiguousarray(img, np.float32).ravel())
            s = max(1, px // 32)
            small = img.reshape(px // s, s, px // s, s, 4).mean(axis=(1, 3)).astype(np.float32)
            p.icon_size = (small.shape[1], small.shape[0])
            p.icon_pixels_float.foreach_set(small.ravel())
            _S["icons"][k] = p.icon_id
        except Exception:  # noqa: BLE001 – background: no icons
            _S["icons"][k] = 0
    return _S["icons"][k]


def register() -> None:
    pass


def unregister() -> None:
    try:
        import bpy
        if bpy.app.timers.is_registered(_work):
            bpy.app.timers.unregister(_work)
    except Exception:  # noqa: BLE001
        pass
    forget(memory_only=True)
