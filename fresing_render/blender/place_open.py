"""Refill derived meshes in a window after the ground has opened (1054e).

Only plain identifiers cross timer ticks. A file switch discards the work, undo
uses the restored stamps and meshes, and a render must have the complete scene.
"""
from collections import deque
import time

import bpy
from bpy.app.handlers import persistent

from ..core.words import plural

_jobs = deque()
_plants = deque()
_total = 0
_loading = False
_deferred_plants = False


def interactive():
    return not bpy.app.background and bpy.context.window_manager.windows


def target():
    """The centre of the first 3D view, in metres on the ground."""
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                return tuple(area.spaces.active.region_3d.view_location[:2])
    return 0., 0.


def pending():
    return len(_jobs) + len(_plants)


@persistent
def cancel(*_args):
    global _total, _loading
    _jobs.clear()
    _plants.clear()
    _total = 0
    _loading = False
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)


@persistent
def begin(*_args):
    global _loading, _deferred_plants
    cancel()
    _deferred_plants = False
    _loading = bool(interactive())


def loading():
    return _loading


def schedule(scene, objects, levels):
    """Near pieces first. Only the meshes left empty by the save are candidates."""
    from . import maker_extras as extras
    x, y = target()
    for ob in sorted(objects, key=lambda o: (o.location.x - x)**2 + (o.location.y - y)**2):
        key = ob[extras.TAG]
        _jobs.append((scene.session_uid, ob.session_uid, ob.name, key, levels.get(key)))
    _start()


def plants(meshes):
    """Render detail is shared. Grow adjacent levels of the same plant together."""
    global _deferred_plants
    _deferred_plants = bool(meshes)
    _plants.extend((me.session_uid, me.name) for me in meshes)
    _start()


def had_deferred_plants():
    # Undo can return to a partially populated step even after the timer ends.
    return _deferred_plants


def _start():
    global _total
    _total = pending()
    if pending() and not bpy.app.timers.is_registered(_tick):
        bpy.app.timers.register(_tick, first_interval=0.01)


def loaded():
    global _loading
    _loading = False


def _draw(self, _context):
    left = pending()
    if left:
        what = "fences and other pieces" if _jobs else "plant detail"
        self.layout.progress(factor=1 - left / _total, type="BAR",
                             text=f"Opening {what} · {plural(left, 'shape')} left")


def step(seconds=0.03):
    from . import maker_extras as extras, maker_terrain
    end = time.perf_counter() + seconds
    while _jobs:
        uid, oid, name, key, level = _jobs[0]
        scene = next((sc for sc in bpy.data.scenes if sc.session_uid == uid), None)
        ob = bpy.data.objects.get(name)
        if scene is not None and (ob is None or ob.session_uid != oid):
            ob = next((o for o in extras.objects(scene) if o.session_uid == oid), None)
        if (scene is not None and ob is not None and ob.get(extras.TAG) == key and ob.data is not None
                and not len(ob.data.vertices) and ob.name in scene.objects):
            t = maker_terrain.current(scene)
            if t is not None:
                st = t.stamp(key)
                if isinstance(st, extras.X.DRAWN):
                    extras._write_piece(t, st, ob, level, False, None)
        _jobs.popleft()
        if time.perf_counter() >= end:
            return
    if _plants:
        from . import maker_scatter
        while _plants:
            uid, name = _plants[0]
            me = bpy.data.meshes.get(name)
            if me is None or me.session_uid != uid:
                me = next((m for m in maker_scatter._shape_meshes() if m.session_uid == uid), None)
            if me is not None and me.get(maker_scatter.SHAPE_KEY) and not len(me.vertices):
                maker_scatter.fill_shapes([me], keep_slots=True)
            _plants.popleft()
            if time.perf_counter() >= end:
                return


def _tick():
    from . import make_place
    step()
    make_place.redraw()
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                for region in area.regions:
                    if region.type == "WINDOW":
                        region.tag_redraw()
    return 0.01 if pending() else None


@persistent
def finish(*_args):
    if pending():
        step(float("inf"))
        cancel()
        from . import make_place
        make_place.redraw()


def register():
    if begin in bpy.app.handlers.load_post:
        return
    for name, fn in _HANDLERS:
        hooks = getattr(bpy.app.handlers, name)
        if fn not in hooks:
            hooks.append(fn)
    bpy.types.VIEW3D_HT_header.append(_draw)


def unregister():
    cancel()
    for name, fn in _HANDLERS:
        hooks = getattr(bpy.app.handlers, name)
        if fn in hooks:
            hooks.remove(fn)
    bpy.types.VIEW3D_HT_header.remove(_draw)


_HANDLERS = (("load_post", begin), ("undo_post", cancel), ("redo_post", cancel), ("render_init", finish))
