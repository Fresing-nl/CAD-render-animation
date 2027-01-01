"""The shore's maps in the scene (task 0842b): when they are needed, making them in the background, showing them.

``core/shore.steps`` takes 3–10 s. It runs in a thread of its own on a copy of the ground; until it is done the sea keeps the
maps it has, and a line in the 3D view and under the Sea's rows says so (``words``). The maps and their pictures lie in the
cache folder (``<key>…``), so a project that is opened again, or a render in the background, finds them there; one that does
not (another PC) makes them again.

* ``later(scene)`` – something changed (the sea, the ground, a project opened, an undo): look again in a moment. In a
  background Blender nothing is started by itself: ``sync_for_render`` makes what is missing before a render.
* ``_tick`` – the timer: starts, stops and follows the job, puts its result on (``apply``). Never during a brush
  stroke, an undo or while a film plays.
* ``apply`` writes only into datablocks that are there (``shore.frame``); where they are missing (a coast made after the sea)
  they are made with an undo step of their own – not again after the user has undone just that.
"""

from __future__ import annotations

import copy
import os
import threading
import time

import bpy
from bpy.app.handlers import persistent

from ..core import shore as Q
from ..core import water as W
from . import shore

KEEP = 8                           # maps kept in the cache folder (about 35 MB each)
WAIT = 0.6                         # s without another change before the work starts
STEP = "Waves on the shore"        # the undo step's name

_ASKED: dict = {}                  # scene name -> when something changed last
_JOBS: dict = {}                   # scene name -> the ``Job`` that runs
_SIGS: dict = {}                   # scene name -> the signature the maps shown were made for ("" = no coast)
_UNDONE: dict = {}                 # scene name -> (ground, version) at the undo that took the frame away
_FAULT: dict = {}                  # scene name -> (signature, words): not tried again
_FILL: dict = {}                   # scene name -> ``shore.fill`` under way
_DRAW = [None]


# ---------------------------------------------------------------------------------------------------- what is needed

def _sea_shore(scene):
    """(terrain, the sea's shore on it) or (None, None): nothing to draw. Cached by ``maker_water``."""
    from . import maker_terrain as MT
    from . import maker_water as MW
    s = getattr(scene, "fresing", None)
    if s is None or s.background not in MW.SEA_KINDS or s.env_detail != "DETAILED" or MT.collection(scene) is None:
        return None, None
    t = MT.current(scene)
    sh = MW.shore(scene, t) if t is not None else None
    if sh is None or not sh.sea.any() or not sh.line.any():
        return None, None
    return t, sh


def coast(scene) -> bool:
    """Does the sea meet the ground here?"""
    return _sea_shore(scene)[0] is not None


def _signature(scene):
    """(what the maps depend on, terrain, shore, level, spec) – ("", …) without a coast."""
    from . import maker_water as MW
    t, sh = _sea_shore(scene)
    if t is None:
        return "", None, None, 0.0, None
    spec, level = MW._sea_spec(scene), float(sh.level)
    return (id(t), t.version, round(level, 4), repr(spec), shore.place(scene)), t, sh, level, spec


# ---------------------------------------------------------------------------------------------------- the work

def moved(t, at):
    """A copy of the terrain ``t`` with its places counted from ``at`` (x, y): the ground as the sea sees it."""
    class Moved(type(t)):
        origin = property(lambda self: (t0[0] - at[0], t0[1] - at[1]))
    t0 = t.origin
    out = copy.copy(t)
    out.h = t.h.copy()                              # (the user goes on brushing)
    out.__class__ = Moved
    return out


class Job:
    """The maps for one signature, made in a thread. ``result``: ``shore.write``'s, or None (no coast, stopped)."""

    def __init__(self, sig, t, sh, level: float, spec, folder: str, old=None, beyond=None,
                 place=(0.0, 0.0)):
        self.sig, self.sh, self.level, self.spec, self.folder, self.old = sig, sh, level, spec, folder, old
        self.place = place                          # the sea's own (0, 0): the maps count from there
        # heights of a coast that goes on past the terrain
        self.beyond = None if beyond is None else lambda x, y: beyond(x + place[0], y + place[1])
        self.t = moved(t, place)
        self.done, self.result, self.error, self._stop = 0.0, None, "", False
        self.ended, self.at = False, time.monotonic()
        self.working = False                        # the waves are really other ones (a hill inland changes nothing)
        self.thread = None

    def start(self) -> "Job":
        self.thread = threading.Thread(target=self.run, name="Fresing shore", daemon=True)
        self.thread.start()
        return self

    def stop(self) -> None:
        self._stop = True

    def run(self) -> None:
        try:
            self.result = self._work()
        except Exception as e:  # noqa: BLE001 – said in words; the sea stays as it is
            self.error = str(e) or type(e).__name__
        self.ended = True

    def _work(self):
        name = Q.key(self.t, self.level, self.spec, shore=self.sh)
        if not name or self._stop:
            return None
        path = os.path.join(self.folder, f"{name}.npz")
        m = self.old if self.old is not None and self.old.key == name else Q.Maps.load(path)
        if m is None:
            self.working = True
            job = Q.steps(self.t, self.level, self.spec, shore=self.sh, old=self.old)
            while True:
                if self._stop:
                    return None
                try:
                    self.done, _words = next(job)
                except StopIteration as e:
                    m = e.value
                    break
            if m is None:
                return None
            os.makedirs(self.folder, exist_ok=True)
            m.save(path)
        elif os.path.isfile(path):
            os.utime(path)
        got = shore.write(m, self.t, self.level, self.folder, self.beyond)
        got["at"] = self.place
        tidy(self.folder, name)
        return got


def tidy(folder: str, keep: str = "", n: int = KEEP) -> int:
    """Takes the oldest maps and their pictures out of the cache folder, all but ``n``; returns how many files."""
    at: dict = {}
    try:
        names = os.listdir(folder)
    except OSError:
        return 0
    for f in names:
        if f.endswith((".npz", ".exr", ".part")):
            k = f.split(".")[0].split("_")[0]
            try:
                at[k] = max(at.get(k, 0.0), os.path.getmtime(os.path.join(folder, f)))
            except OSError:
                pass
    old = [k for k in sorted(at, key=at.get, reverse=True) if k != keep][max(n - 1, 0):]
    gone = 0
    for f in names:
        if f.split(".")[0].split("_")[0] in old:
            try:
                os.remove(os.path.join(folder, f))
                gone += 1
            except OSError:                          # (open in another Fresing Render)
                pass
    return gone


def _job(scene, sig, t, sh, level, spec) -> Job:
    old = shore.INFO.get(scene.name)
    from . import maker_coast
    return Job(sig, t, sh, level, spec, shore.cache_dir(), old["maps"] if old else None, maker_coast.goes_on(scene),
               sig[-1])


# ---------------------------------------------------------------------------------------------------- putting them on

def _shown(scene, sig) -> bool:
    """Are the maps of ``sig`` on the sea?"""
    info = shore.INFO.get(scene.name)
    ob = shore.sea_of(scene)
    mod = ob.modifiers.get(shore.MOD) if ob is not None else None
    return bool(info is not None and _SIGS.get(scene.name) == sig and mod is not None and mod.show_render
                and ob.get(shore.STAMP) == info["stamp"])


def apply(scene) -> bool:
    """The maps in ``shore.INFO`` onto the sea that is there, in place. False: the sea has to be built again first."""
    from . import flex
    from . import surroundings as S
    root = S.root_object()
    if root is None or not root.get("fr_key") or not shore.framed(scene):
        return False
    s = scene.fresing
    shore._LIVE[0] = True
    try:
        if getattr(s, "anim_baked", "") and scene.frame_current != scene.frame_start:
            with flex.at_first_frame(scene):             # (as ``world.apply``: the hull is measured there)
                return S._sea_values(scene, s, root.get("fr_kind"), root, root["fr_key"])
        return S._sea_values(scene, s, root.get("fr_kind"), root, root["fr_key"])
    finally:
        shore._LIVE[0] = False


def _off(scene) -> None:
    """No coast any more: the sea without its shore."""
    shore.INFO.pop(scene.name, None)
    _SIGS[scene.name] = ""
    ob = shore.sea_of(scene)
    mod = ob.modifiers.get(shore.MOD) if ob is not None else None
    if mod is not None and (mod.show_viewport or mod.show_render):
        mod.show_viewport = mod.show_render = False
    from . import shore_sand
    shore_sand.off(scene)


def _make_frame(scene) -> bool:
    from . import surroundings as S
    ob, root = shore.sea_of(scene), S.root_object()
    if ob is None or root is None:
        return False
    shore.frame(scene, ob, S._collection(scene), root)
    return True


# ---------------------------------------------------------------------------------------------------- when

def later(scene, changed: bool = False) -> None:
    """The sea or the ground may have changed: look in a moment. ``changed``: by the user (not read back by an undo)."""
    if changed:
        _UNDONE.pop(scene.name, None)
    _ASKED[scene.name] = time.monotonic()
    if not bpy.app.background and not bpy.app.timers.is_registered(_tick):
        bpy.app.timers.register(_tick, first_interval=0.2, persistent=True)


def _busy() -> bool:
    from . import live_made, maker_water
    if live_made.undoing() or maker_water._stroking():
        return True
    wm = bpy.context.window_manager
    return any(w.screen is not None and w.screen.is_animation_playing for w in wm.windows)


def _tick():
    try:
        if _busy():
            return 0.3
        more = False
        for name in list(_ASKED):
            scene = bpy.data.scenes.get(name)
            if scene is None:
                _ASKED.pop(name)
                _drop(name)
                continue
            if _follow(scene):
                more = True
            else:
                _ASKED.pop(name, None)
        return 0.25 if more else None
    except Exception as e:  # noqa: BLE001 – never break the app over the surf
        print("Fresing Render: the waves on the shore were not worked out:", e)
        _ASKED.clear()
        return None


def _drop(name: str) -> None:
    job = _JOBS.pop(name, None)
    _FILL.pop(name, None)
    if job is not None:
        job.stop()
        _redraw()


def _follow(scene) -> bool:
    """One look at ``scene``; True while there is more to do."""
    name = scene.name
    sig, t, sh, level, spec = _signature(scene)
    job = _JOBS.get(name)
    if not sig:
        _drop(name)
        if _SIGS.get(name) != "" or shore.INFO.get(name) is not None:
            _off(scene)
        return False
    if job is not None and job.sig != sig:
        _drop(name)
        job = None
    if _shown(scene, sig) or _FAULT.get(name, ("",))[0] == sig or _gone_by_undo(name, t):
        return False
    if job is None:
        if shore.INFO.get(name) is not None and _SIGS.get(name) == sig:
            return _put(scene, sig)                          # (an undo brought an older sea back)
        if time.monotonic() - _ASKED.get(name, 0.0) < WAIT:
            return True
        _JOBS[name] = _job(scene, sig, t, sh, level, spec).start()
        _redraw()
        return True
    if not job.ended:
        _redraw()
        return True
    if name not in _FILL:
        if not _finish(scene, job):
            _JOBS.pop(name)
            _redraw()
            return False
        _FILL[name] = shore.fill(scene)
    for _ in _FILL[name]:                                    # (one piece a tick)
        return True
    del _FILL[name]
    _JOBS.pop(name)
    _redraw()
    return _put(scene, sig)


def _finish(scene, job: Job) -> bool:
    if job.error or job.result is None:
        if job.error:
            print("Fresing Render: the waves on the shore could not be worked out:", job.error)
        _FAULT[scene.name] = (job.sig, job.error)
        return False
    _FAULT.pop(scene.name, None)
    shore.INFO[scene.name] = job.result
    _SIGS[scene.name] = job.sig
    return True


def _gone_by_undo(name: str, t) -> bool:
    """The user undid the step that made the shore: not made again before something changes."""
    at = _UNDONE.get(name)
    if at is None:
        return False
    if at == ():
        _UNDONE[name] = (id(t), t.version)
        return True
    if at == (id(t), t.version):
        return True
    del _UNDONE[name]
    return False


def _put(scene, sig) -> bool:
    """The maps made onto the sea; False: done (or it cannot be done before the sea is built again)."""
    new = not shore.framed(scene)
    if new and not _make_frame(scene):
        return False
    ob = shore.sea_of(scene)
    if not new and ob.get(shore.STAMP) == shore.INFO[scene.name]["stamp"] and ob.modifiers[shore.MOD].show_render:
        from . import shore_sand
        info = shore.INFO[scene.name]                        # (the same maps by another way: an undo, a hill inland)
        if info["new"]:                                      # (the cache folder had lost their pictures)
            for layer, path in info["files"].items():
                shore._picture(layer, path).reload()
        shore_sand.write(scene)
        return False
    ok = apply(scene)
    if not ok:
        print("Fresing Render: the waves on the shore show once the sea is built again")
    if new and not bpy.app.background:
        from . import ops_panels
        ops_panels.undo_step(STEP)
    _redraw()
    return False


_AT_IT: list = []               # the scenes ``sync`` is busy with: what asks for the shore on the way gets it as it is


def sync(scene) -> bool:
    """The maps as they must be, now (waits for them). True when the sea has its shore."""
    _AT_IT.append(scene.name)
    try:
        return _sync(scene)
    finally:
        _AT_IT.pop()


def _sync(scene) -> bool:
    sig, t, sh, level, spec = _signature(scene)
    name = scene.name
    if not sig:
        _drop(name)
        _off(scene)
        return False
    if _shown(scene, sig):
        return True
    job = _JOBS.pop(name, None)
    _FILL.pop(name, None)
    if job is not None and job.sig != sig:
        job.stop()
        job = None
    if shore.INFO.get(name) is None or _SIGS.get(name) != sig:
        if job is None:
            job = _job(scene, sig, t, sh, level, spec)
            job.run()
        else:
            job.thread.join()
        if not _finish(scene, job):
            return False
    _put(scene, sig)
    return _shown(scene, sig)


def sync_for_render(scene) -> None:
    """``sync`` that never stops a render. Whoever starts a render calls it first (as ``ground_pieces``')."""
    try:
        # (putting the maps on measures the ships' waterlines, that asks which water a hull lies in, and that comes here: 0862e)
        if scene is not None and hasattr(scene, "fresing") and scene.name not in _AT_IT:
            sync(scene)
    except Exception as e:  # noqa: BLE001
        print("Fresing Render: the waves on the shore are left out of this render:", e)


# ---------------------------------------------------------------------------------------------------- saying so

def words(scene) -> str:
    """What the sea on show is not yet ("" = it is right)."""
    job = _JOBS.get(scene.name)
    if job is not None and job.working:
        old = shore.INFO.get(scene.name) is not None
        return (f"Waves on the shore are being worked out – {int(100 * job.done)} %"
                + (". Until then you see the old ones" if old else ""))
    fault = _FAULT.get(scene.name, ("", ""))[1]
    return f"No waves on the shore: {fault}" if fault else ""


def _redraw() -> None:
    for win in getattr(bpy.context.window_manager, "windows", ()):
        for area in win.screen.areas if win.screen is not None else ():
            if area.type == "VIEW_3D":
                area.tag_redraw()


def _draw() -> None:
    scene = bpy.context.scene
    text = words(scene) if scene is not None and scene.name in _JOBS else ""
    if not text:
        return
    import blf
    import gpu
    from gpu_extras.batch import batch_for_shader

    from . import ui_colours
    from ..core import ui_colours as U
    look = ui_colours.palette().box(U.Box((0.12, 0.12, 0.13, 0.9), (0.30, 0.30, 0.32, 1.0), (0.92, 0.92, 0.92, 1.0),
                                          (0.68, 0.68, 0.70, 1.0), (0.30, 0.30, 0.33, 1.0), (0.38, 0.38, 0.43, 1.0)), 0.9)
    k = bpy.context.preferences.system.ui_scale
    region = bpy.context.region
    blf.size(0, 12 * k)
    w, h = blf.dimensions(0, text)
    x, y, pad = (region.width - w) / 2, 26 * k, 8 * k
    if w + 2 * pad > region.width:
        return
    sh = gpu.shader.from_builtin("UNIFORM_COLOR")
    box = [(x - pad, y - pad), (x + w + pad, y - pad), (x + w + pad, y + h + pad), (x - pad, y + h + pad)]
    gpu.state.blend_set("ALPHA")
    sh.uniform_float("color", look.bg)
    batch_for_shader(sh, "TRI_FAN", {"pos": box}).draw(sh)
    gpu.state.blend_set("NONE")
    blf.color(0, *look.text)
    blf.position(0, x, y, 0)
    blf.draw(0, text)


# ---------------------------------------------------------------------------------------------------- hooks

def after_surroundings(scene) -> None:
    """The end of ``surroundings.ensure`` (a button's own work): the sea just made has its shore's datablocks."""
    ob = shore.sea_of(scene)
    if ob is None or ob.modifiers.get(shore.MOD) is not None or not coast(scene):
        return
    _make_frame(scene)
    later(scene, changed=True)


def on_tiles(scene, _ids=None) -> None:
    from . import maker_water
    if not maker_water._stroking():
        later(scene)


def stroke_end(scene) -> None:
    later(scene, changed=True)


def _forget() -> None:
    from . import shore_sand
    for name in list(_JOBS):
        _drop(name)
    shore_sand.forget()
    for d in (_ASKED, _SIGS, _FAULT, _UNDONE, shore.INFO, shore.SEA):
        d.clear()


@persistent
def _load_pre(*_args) -> None:
    from . import shore_sand
    shore_sand.OPENING[0] = True


@persistent
def _load_fail(*_args) -> None:
    from . import shore_sand
    shore_sand.OPENING[0] = False


@persistent
def _load_post(*_args) -> None:
    _load_fail()
    _forget()
    for scene in bpy.data.scenes:
        if hasattr(scene, "fresing") and shore.sea_of(scene) is not None:
            later(scene)


@persistent
def _undo_post(*_args) -> None:
    from . import shore_sand
    shore_sand.forget()
    for scene in bpy.data.scenes:
        if scene.name in _SIGS and hasattr(scene, "fresing"):
            if _SIGS[scene.name] and not shore.framed(scene):
                _UNDONE[scene.name] = ()
            _FAULT.pop(scene.name, None)
            later(scene)


def _hooks():
    from . import maker_terrain, ops_maker_terrain
    h = bpy.app.handlers
    return ((h.load_pre, _load_pre), (h.load_post_fail, _load_fail), (h.load_post, _load_post), (h.undo_post, _undo_post), (h.redo_post, _undo_post),
            (maker_terrain.AFTER_UPDATE, on_tiles), (ops_maker_terrain.STROKE_END, stroke_end))


def register() -> None:
    for lst, fn in _hooks():
        if fn not in lst:
            lst.append(fn)
    if _DRAW[0] is None and not bpy.app.background:
        _DRAW[0] = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_PIXEL")


def unregister() -> None:
    for lst, fn in _hooks():
        while fn in lst:
            lst.remove(fn)
    if _DRAW[0] is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_DRAW[0], "WINDOW")
        _DRAW[0] = None
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
    _forget()
