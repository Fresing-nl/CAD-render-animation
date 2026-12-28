"""The vehicles' pictures on their page (task 0836g): drawn beside the app in a thread of their own, kept as PNGs per PC.

``icon_id(sp)`` -> the picture's icon; 0 while it is being made (the page is drawn again when it is there). ``live=True``: the vehicle being
put together now – it goes before the others and only the newest one counts. ``warm(sp)`` makes the shape itself ahead of the click that
puts it down. Nothing of this is in a project. The folder: ``<the app's cache folder>/vehicle_pictures/``.
What is drawn: ``core/vehicles/picture.py``. The thread touches no ``bpy``."""
from __future__ import annotations

import os
import threading

import bpy
import numpy as np

from ..core import lifting_pictures as LP
from ..core.vehicles import picture as P, spec as SP
from . import vehicle_ahead

FOLDER: list = [None]                      # tests: another folder, "" = kept in memory only
_LOCK = threading.Condition()
S: dict = {"todo": [], "mem": {}, "bad": {}, "icons": {}, "coll": None, "shapes": {}, "thread": None, "stop": False, "busy": "", "new": False,
           "warm": None, "warmed": set()}
SHAPES = 6                                 # shapes remembered: another colour of the same vehicle is there in 0.3 s


def folder() -> str:
    if FOLDER[0] is not None:
        return FOLDER[0]
    from . import ops_import
    return os.path.join(ops_import.cache_root(), "vehicle_pictures")


def _disk(k: str, base: str) -> np.ndarray | None:
    try:
        with open(os.path.join(base, k + ".png"), "rb") as fh:
            return LP.png_read(fh.read())
    except (OSError, ValueError, IndexError, KeyError):
        return None
    except Exception:  # noqa: BLE001 - a broken file: made again
        return None


def make(sp: dict, base: str, shapes: str = "") -> np.ndarray:
    """The picture, made now or taken from the disk (any thread). ``shapes``: the folder of the vehicles' own shapes."""
    k = P.key(sp)
    img = _disk(k, base) if base else None
    if img is not None:
        return img
    key = SP.shape_key(sp)
    a = S["shapes"].get(key)
    if a is None:
        more = max(0, vehicle_ahead.clash_pool.default_helpers() - 1)     # the next pictures' shapes with it: one per helper
        vehicle_ahead.ensure([sp, *(j[1] for j in list(S["todo"])[:more])], ("light",), shapes, stop=lambda: S["stop"])
        a = P.shape(sp, shapes)
        S["shapes"][key] = a
        while len(S["shapes"]) > SHAPES:
            S["shapes"].pop(next(iter(S["shapes"])))
    img = P.draw(a, sp)
    if base:
        tmp = os.path.join(base, f"{k}.{os.getpid()}.tmp")
        try:
            os.makedirs(base, exist_ok=True)
            with open(tmp, "wb") as fh:
                fh.write(LP.png_bytes(img))
            os.replace(tmp, os.path.join(base, k + ".png"))
        except OSError:                                          # a full or read-only disk: this time from memory
            pass
    return img


def _warm(sp: dict, base: str) -> None:
    vehicle_ahead.ensure([sp], base=base, stop=lambda: S["stop"] or bool(S["todo"]))      # (a picture that is asked for goes before)
    if S["stop"] or S["todo"]:
        S["warmed"].discard(SP.shape_key(sp))
        return
    from ..core.vehicles import assembly, bake
    d = SP.design_of(sp)
    if d.frame is None:
        bake.cached(sp, base)
    else:
        lay = d.frame.layout(sp)
        assembly.put_together(lay.pieces(), lay.axle_list(), lay.size(), *d.frame.limits, base)
    key = SP.shape_key(sp)                                       # task 0927: what is drawn on the mouse, also when its picture came from the disk
    if key not in S["shapes"]:
        S["shapes"][key] = P.shape(sp, base)
        while len(S["shapes"]) > SHAPES:
            S["shapes"].pop(next(iter(S["shapes"])))


def _run() -> None:
    while True:
        with _LOCK:
            while not S["todo"] and S["warm"] is None and not S["stop"]:
                if not _LOCK.wait(20.0):                          # nothing asked for a while: the thread goes
                    S["thread"] = None
                    return
            if S["stop"]:
                S["thread"] = None
                return
            job, warm = (S["todo"].pop(0), None) if S["todo"] else (None, S["warm"])
            if job is None:
                S["warm"] = None
            S["busy"] = job[0] if job else ""
        try:
            if job is None:
                _warm(*warm)
            else:
                k, sp, base, _live, shapes = job
                S["mem"][k] = make(sp, base, shapes)
        except Exception as exc:  # noqa: BLE001 - its name stays without a picture
            print(f"Fresing Render: no picture of a vehicle: {exc}")
            if job is not None:
                S["bad"][job[0]] = str(exc)
        S["busy"] = ""
        S["new"] = S["new"] or job is not None


def _start() -> None:
    if S["thread"] is None:
        S["stop"] = False
        S["thread"] = threading.Thread(target=_run, name="FR vehicle pictures", daemon=True)
        S["thread"].start()
    if not bpy.app.background and not bpy.app.timers.is_registered(_look):
        bpy.app.timers.register(_look, first_interval=.1, persistent=True)


def _look():
    """Draw the windows again when a picture came."""
    if S["new"]:
        S["new"] = False
        from . import ops_setup
        ops_setup.redraw_all()
    return .1 if S["todo"] or S["busy"] or S["new"] else None


def ask(sp: dict, live: bool = False) -> str:
    """The picture is wanted. Returns its key."""
    k = P.key(sp)
    if k in S["mem"] or k in S["bad"]:
        return k
    base = folder()
    with _LOCK:
        if live:
            S["todo"] = [j for j in S["todo"] if not j[3]]
        have = next((j for j in S["todo"] if j[0] == k), None)
        if have is None and S["busy"] != k:
            S["todo"].insert(0 if live else len(S["todo"]), (k, dict(sp), base, live, vehicle_ahead.folder()))
        _start()
        _LOCK.notify_all()
    return k


def warm(sp: dict) -> None:
    """Make its shape ready on the disk while the user is still looking (when the pictures are done)."""
    from . import vehicles
    key = SP.shape_key(sp)
    base = vehicles._folder()
    if not base or key in S["warmed"]:
        return
    S["warmed"].add(key)
    with _LOCK:
        S["warm"] = (dict(sp), base)
        _start()
        _LOCK.notify_all()


def image(sp: dict, live: bool = False) -> np.ndarray | None:
    return S["mem"].get(ask(sp, live))


def icon_id(sp: dict, live: bool = False) -> int:
    k = ask(sp, live)
    if k in S["icons"]:
        return S["icons"][k]
    img = S["mem"].get(k)
    if img is None:
        return 0
    try:
        if S["coll"] is None:
            import bpy.utils.previews
            S["coll"] = bpy.utils.previews.new()
        p = S["coll"].get(k) or S["coll"].new(k)
        n = img.shape[0]
        p.image_size = (n, n)
        p.image_pixels_float.foreach_set(np.ascontiguousarray(img, np.float32).ravel())
        small = img.reshape(n // 7, 7, n // 7, 7, 4).mean(axis=(1, 3)).astype(np.float32)
        p.icon_size = small.shape[:2]
        p.icon_pixels_float.foreach_set(small.ravel())
        S["icons"][k] = p.icon_id
    except Exception:  # noqa: BLE001 - a Blender without a window
        S["icons"][k] = 0
    return S["icons"][k]


def failed(sp: dict) -> bool:
    return P.key(sp) in S["bad"]


def work_all(seconds: float = 60.0) -> bool:
    """Wait until every picture asked for is there (tests, the guide's pictures)."""
    import time
    end = time.time() + seconds
    while (S["todo"] or S["busy"]) and time.time() < end:
        time.sleep(.02)
    return not (S["todo"] or S["busy"])


def register() -> None:
    S["stop"] = False


def unregister() -> None:
    with _LOCK:
        S["stop"], S["todo"], S["warm"] = True, [], None
        _LOCK.notify_all()
        t = S["thread"]
    if t is not None:
        t.join(6.0)
    if S["coll"] is not None:
        import bpy.utils.previews
        bpy.utils.previews.remove(S["coll"])
    S.update(coll=None, icons={}, mem={}, bad={}, shapes={}, warmed=set())
