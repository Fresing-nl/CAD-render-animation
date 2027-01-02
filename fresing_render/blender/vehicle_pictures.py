"""The vehicles' pictures on their page (task 0836g): drawn beside the app in a thread of their own, kept as PNGs per PC.

``icon_id(sp)`` -> the picture's icon; 0 while it is being made (the page is drawn again when it is there). ``live=True``: the vehicle being
put together now, larger – it goes before the others and only the newest one counts. ``plain``: a picture of one choice, zoomed in on what it changes. ``warm(sp)`` makes the shape itself ahead of the click that
puts it down. Nothing of this is in a project. The folder: ``<the app's cache folder>/vehicle_pictures/``.
What is drawn: ``core/vehicles/picture.py``. The thread touches no ``bpy``."""
from __future__ import annotations

import os
import threading

import bpy
import numpy as np

from ..core import lifting_pictures as LP
from ..core.vehicles import combination, lettering, picture as P, spec as SP
from . import vehicle_ahead

FOLDER: list = [None]                      # tests: another folder, "" = kept in memory only
_LOCK = threading.Condition()
S: dict = {"todo": [], "mem": {}, "bad": {}, "icons": {}, "coll": None, "shapes": {}, "thread": None, "stop": False, "busy": "", "new": False,
           "warm": None, "warmed": set(), "large": [], "held": {}, "turn": 0, "logos": {}}
LARGE = 12                                 # large pictures remembered
BEND, BENDS = 112, "bend"                  # the small picture from above: pixels, and its places
SHAPES = 12                                # shapes remembered: another colour of the same vehicle is there in 0.3 s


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


def _shape_of(sp: dict, shapes: str, level: str = "light") -> dict:
    key = SP.shape_key(sp) + level
    a = S["shapes"].get(key)
    if a is None:
        more = max(0, vehicle_ahead.clash_pool.default_helpers() - 1)     # the next pictures' shapes with it: one per helper
        vehicle_ahead.ensure([sp, *(j[1] for j in list(S["todo"])[:more])], (level,), shapes, stop=lambda: S["stop"])
        a = P.shape(sp, shapes, level)
        S["shapes"][key] = a
        while len(S["shapes"]) > SHAPES:
            S["shapes"].pop(next(iter(S["shapes"])))
    return a


def _row(sp: dict, shapes: str) -> list:
    """What the picture of a whole vehicle shows: itself, or a truck and what hangs behind it (task 0884m), a train."""
    those = combination.placed(sp) if P.many(sp) else [(sp, 0.0, False)]
    vehicle_ahead.ensure([q for q, _x, _t in those], ("light",), shapes, stop=lambda: S["stop"])
    return [(_shape_of(q, shapes), q, x, t) for q, x, t in those]


def make(sp: dict, base: str, shapes: str = "", plain: dict | None = None, live: bool = False) -> np.ndarray:
    """The picture, made now or taken from the disk (any thread). ``shapes``: the folder of the vehicles' own shapes. ``plain``: the same vehicle
    without the choice the picture is about – it shows, large, what is different."""
    k = _key(sp, plain, live)
    base = "" if live else base                                          # (the one being put together changes at every click)
    img = _disk(k, base) if base else None
    if img is not None:
        return img
    if plain is None:
        img = P.draw_row(_row(sp, shapes), P.LIVE if live else P.SIZE)
    else:
        img = P.option(plain, sp, lambda q, level: _shape_of(q, shapes, level))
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


def _key(sp: dict, plain: dict | None = None, live: bool = False) -> str:
    return P.option_key(plain, sp) if plain is not None else P.key(sp) + ("L" if live else "")


def _warm(those: list, base: str, parts: bool = False) -> None:
    """``parts``: they will be coupled – with wheels that turn."""
    from ..core.vehicles import assembly, bake
    vehicle_ahead.ensure(those, base=base, stop=lambda: S["stop"] or bool(S["todo"]), parts=parts)      # (a picture that is asked for goes before)
    for i, sp in enumerate(those):
        if S["stop"] or S["todo"]:
            S["warmed"].difference_update((SP.shape_key(q), parts) for q in those[i:])
            return
        d = SP.design_of(sp)
        if d.frame is None:
            bake.cached(sp, base, parts) if parts else bake.cached(sp, base)
        else:
            lay = d.frame.layout(sp)
            assembly.put_together(d.frame.drawn(sp, parts).pieces(), lay.axle_list(), lay.size(), *d.frame.limits, base, parts)
        _shape_of(sp, base)


def _quick(sp: dict, shapes: str) -> np.ndarray | None:
    """The large picture with a quarter of the work, or None when the sharp one is as quick (only its colours are new)."""
    parts = _row(sp, shapes)
    if all(any(k[0] == 2 * P.LIVE for k in a.get("seen", ())) for a, *_rest in parts):
        return None
    return P.draw_row(parts, P.LIVE // 2).repeat(2, 0).repeat(2, 1)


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
                k, sp, base, live, shapes, plain = job
                quick = _quick(sp, shapes) if live else None
                if quick is not None:                         # a new shape: coarse at once, sharp a moment later
                    S["mem"][k] = quick
                    S["new"] = True
                S["mem"][k] = make(sp, base, shapes, plain, live)
                if quick is not None:
                    S["icons"].pop(k, None)
                if live:                                          # (large ones: the last few are enough)
                    S["large"].append(k)
                    while len(S["large"]) > LARGE:
                        S["mem"].pop(S["large"].pop(0), None)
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


def ask(sp: dict, live: bool = False, plain: dict | None = None) -> str:
    """The picture is wanted. Returns its key. ``plain``: see ``make``."""
    k = _key(sp, plain, live)
    if k in S["mem"] or k in S["bad"] or k in S["icons"]:
        return k
    base = folder()
    with _LOCK:
        if live:
            S["todo"] = [j for j in S["todo"] if not j[3]]
        have = next((j for j in S["todo"] if j[0] == k), None)
        if have is None and S["busy"] != k:
            S["todo"].insert(0 if live else len(S["todo"]), (k, dict(sp), base, live, vehicle_ahead.folder(), plain))
        _start()
        _LOCK.notify_all()
    return k


def first(specs) -> None:
    """Ask for the visible vehicles in reading order, ahead of other thumbnails, after the live preview."""
    keys = [ask(sp) for sp in specs if sp is not None]
    rank = {key: i for i, key in enumerate(dict.fromkeys(keys))}
    with _LOCK:
        S["todo"].sort(key=lambda job: -1 if job[3] else rank.get(job[0], len(rank)))


def drop_waiting() -> None:
    """The page shows other pictures now: those asked for before and not begun are not wanted any more."""
    with _LOCK:
        S["todo"] = [j for j in S["todo"] if j[3]]


def letters() -> None:
    """The picture of the letters, once (main thread, not from a draw: it takes an image for a moment)."""
    if P.LETTERS[0] is None:
        px = _pixels(lettering.PICTURE)
        P.LETTERS[0] = px[..., :2].copy() if px is not None else np.zeros((lettering.HIGH, lettering.WIDE, 2), np.float32)


def _pixels(path: str, most: int = 0) -> np.ndarray | None:
    """A picture file as RGBA, rows bottom to top, its colours as they stand in the file. Leaves nothing in the project."""
    try:
        img = bpy.data.images.load(path, check_existing=False)
    except RuntimeError:
        return None
    try:
        img.colorspace_settings.name = "Non-Color"
        img.alpha_mode = "STRAIGHT"
        w, h = img.size
        if not w or not h:
            return None
        if most and max(w, h) > most:
            img.scale(max(1, w * most // max(w, h)), max(1, h * most // max(w, h)))
            w, h = img.size
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        return px.reshape(h, w, 4)
    finally:
        bpy.data.images.remove(img)


def logo(kit: str, colour: str) -> None:
    """A brand kit's logo for the pictures, or its name in letters of this colour, as ``vehicles._logo`` puts it on (main thread, not from a draw)."""
    from . import vehicles
    path = vehicles.logo_file(kit)
    try:
        stamp = path, os.path.getmtime(path) if path else 0
    except OSError:
        stamp = path, 0
    if S["logos"].get((kit, colour)) == stamp:
        return
    S["logos"][(kit, colour)] = stamp
    px = _pixels(path, 512) if path else None
    if px is None:
        ink, rgb = vehicles.name_art(kit, colour)
        px = np.dstack([np.broadcast_to(np.array(rgb, np.float32), (*ink.shape, 3)), ink])[::-1].astype(np.float32)
    P.LOGOS[(kit, colour)] = px


def _coupled(sp: dict) -> bool:
    """Will it stand on wheels that turn (a truck with its trailer; a train stands still, 0905e2 makes it run)?"""
    return isinstance(sp.get("trailer"), dict)


def _warm_key(sp: dict, q: dict) -> tuple:
    return SP.shape_key(q), _coupled(sp)


def warm(sp: dict) -> None:
    """Make its shape ready on the disk while the user is still looking (when the pictures are done); of a combination each one's."""
    from . import vehicles
    base = vehicles._folder()
    those = [q for q in combination.row(sp) if _warm_key(sp, q) not in S["warmed"]] if base else []
    if not those:
        return
    S["warmed"].update(_warm_key(sp, q) for q in those)
    with _LOCK:
        S["warm"] = (those, base, _coupled(sp))
        _start()
        _LOCK.notify_all()


def image(sp: dict, live: bool = False) -> np.ndarray | None:
    return S["mem"].get(ask(sp, live))


def icon_id(sp: dict, live: bool = False, plain: dict | None = None) -> int:
    k = ask(sp, live, plain)
    if k in S["icons"]:
        return S["icons"][k]
    img = S["mem"].get(k)
    if img is None:
        return 0
    return _icon(k, img, "live" if live else "")


def _icon(k: str, img: np.ndarray, turns: str = "") -> int:
    """The picture as an icon. ``turns``: one of the few places of this name, taken in turn – Blender keeps every picture it was ever given."""
    try:
        if S["coll"] is None:
            import bpy.utils.previews
            S["coll"] = bpy.utils.previews.new()
        if turns:
            S["turn"] = (S["turn"] + 1) % LARGE
            name = f"{turns}{S['turn']}"
            for old in [o for o, n in S["held"].items() if n == name]:
                del S["held"][old]
                S["icons"].pop(old, None)
            S["held"][k] = name
        name = S["held"].get(k, k)
        p = S["coll"].get(name) or S["coll"].new(name)
        n = img.shape[0]
        p.image_size = (n, n)
        p.image_pixels_float.foreach_set(np.ascontiguousarray(img, np.float32).ravel())
        small = img.reshape(n // 7, 7, n // 7, 7, 4).mean(axis=(1, 3)).astype(np.float32)
        p.icon_size = small.shape[:2]
        p.icon_pixels_float.foreach_set(small.ravel())
        S["icons"][k] = p.icon_id
        if turns != BENDS and S["mem"].get(k) is not img:        # (the sharp one came while this one was put in: next time)
            S["icons"].pop(k)
            return p.icon_id
    except Exception:  # noqa: BLE001 - a Blender without a window
        S["icons"][k] = 0
    return S["icons"][k]


def bend_id(sp: dict) -> int:
    """The small picture of the bend a truck with its trailer needs, from above; its sums take a few ms, so it is made at once (task 0884m). 0 = none."""
    import json
    k = "bend " + json.dumps([SP.shape_key(q) for q in combination.row(sp)])
    if k in S["icons"]:
        return S["icons"][k]
    return _icon(k, combination.bend_picture(sp, BEND), BENDS)


def failed(sp: dict, live: bool = False, plain: dict | None = None) -> bool:
    return _key(sp, plain, live) in S["bad"]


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
    S.update(coll=None, icons={}, mem={}, bad={}, shapes={}, warmed=set(), large=[], held={}, logos={})
