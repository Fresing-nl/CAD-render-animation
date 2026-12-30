"""Click-to-select-subassembly behaviour (Inventor-like) via Blender's message bus.

When the header row (Pick) is on a sub-assembly level, clicking a part also selects the rest of
its subassembly. The clicked part stays the active object, so the part info in the
Looks panel and "Rule from active part" keep working.

Message-bus callbacks run after the change, also when an operator (not a click)
changes the active object. Operators that set the active object themselves call
``ignore_next(ob)`` so their selection is left alone.
"""

from __future__ import annotations

import bpy
from bpy.app.handlers import persistent

from . import backups, build, logic, models_listing, panel_cache

_OWNER = object()
_IGNORE: set[str] = set()


def ignore_next(ob) -> None:
    """Do not expand the selection for the next active-object change to ``ob``."""
    if ob is not None:
        _IGNORE.add(ob.name)


_LAST = {"key": None}


_PAUSED_LISTS = ("depsgraph_update_pre", "depsgraph_update_post", "frame_change_pre", "frame_change_post")


class pause_live:
    """``with pause_live():`` the app's own live handlers (cables, hoses, vessel motion, drums, tracks, mechanisms, section,
    milling ...) do not run: a scene that is only a working copy (the web 3D bake scene) carries the project's data, and
    a handler acting on it crashed Blender (task 0136). The handlers are put back, in place, on the way out. One that only
    notes what Blender did (``runs_always``: ``hide_later._watch``, task 0875b) stays on."""

    def __enter__(self):
        pkg = __name__.rsplit(".", 2)[0]               # "fresing_render"
        self._saved = []
        for name in _PAUSED_LISTS:
            lst = getattr(bpy.app.handlers, name)
            mine = [(i, fn) for i, fn in enumerate(lst) if getattr(fn, "__module__", "").startswith(pkg)
                    and not getattr(fn, "runs_always", False)]
            for _i, fn in reversed(mine):
                lst.remove(fn)
            self._saved.append((lst, mine))
        return self

    def __exit__(self, *exc):
        for lst, mine in self._saved:
            for i, fn in mine:                          # ascending: each goes back to its old place
                if fn not in lst:
                    lst.insert(min(i, len(lst)), fn)
        return False


def _key():
    """What a click changes: the active object and whether it is selected."""
    try:
        vl = bpy.context.view_layer
        ob = vl.objects.active if vl is not None else None
        return (ob.name, ob.select_get()) if ob is not None else None
    except (AttributeError, ReferenceError, RuntimeError):
        return None


def _on_change():
    """Shared by both triggers; whichever comes first does the work, the other sees no change."""
    key = _key()
    if key != _LAST["key"]:
        _on_active_changed()


def _keep_or_drop(depsgraph) -> None:
    """A kept part tree (``logic.cached_tree``) through an update (task 0488a, study 0468 row 7).

    The tree is the CAD structure: who is whose CAD parent, by name. A move changes none of it – a joint dragged,
    Place, vessel motion, a frame change – so the tree is kept; ``logic._TREE["gen"]`` still goes up, so what depends
    on places (the selection's size, 0482's panel answers) is worked out again. Measured in Blender 5.2.3: a re-parent,
    a new, removed, linked or hidden object updates the scene and its collections (Blender rebuilds its relations); a
    move updates only objects, each with ``is_updated_transform``; a rename updates only its object, with no flag; a
    selection change (a click on a row or a part, task 0556) updates the scene alone, one update without a flag. So:
    a selection only -> keep (no ``gen`` raise); the scene or a collection updated otherwise -> drop (re-parent,
    import, model update, copy, 0482's one-in-one-out);
    an update with no flag (a rename, or something not known) -> drop; only flagged updates -> keep. No ``u.id`` is read
    (a freed mesh's can crash, CLAUDE.md section 8). Cost of the keep: one pass over the flags, ~3 ms per 10,000
    moved objects (a dragged joint's parts)."""
    if depsgraph.id_type_updated("SCENE") or depsgraph.id_type_updated("COLLECTION"):
        if not depsgraph.id_type_updated("COLLECTION") and _only_selection(depsgraph):
            return                           # a click: the tree and every answer kept (task 0556)
        logic.drop_tree_cache()
        return
    if not depsgraph.id_type_updated("OBJECT"):
        return                               # materials, meshes …: the structure is the same, and nothing moved
    if any(not (u.is_updated_transform or u.is_updated_geometry or u.is_updated_shading) for u in depsgraph.updates):
        logic.drop_tree_cache()              # a rename (the tree is kept by name), or a change not known
        return
    logic._TREE["gen"] += 1                  # moved: the tree stays, answers that depend on places are made again


def _only_selection(depsgraph) -> bool:
    """The update is a selection change: select / deselect, the active object, the eye (``hide_set``) – task 0556.

    Measured in Blender 5.2.3 (bpy module, test crane): such a change updates the SCENE alone and lists exactly one
    update, without a flag, and no object or collection. A re-parent, a new, removed or linked object, ``hide_viewport``
    list the collections too and many objects; a rename lists its object with no flag but not the scene. A selection
    that comes in one update with anything else (two entries or more) is not taken for one: the tree is dropped.
    The tree is the CAD structure by name, so neither the selection nor the eye changes it, and ``logic._TREE["gen"]``
    stays: 0482's kept panel answers (model roots, the part count) do not depend on the selection either."""
    ups = depsgraph.updates
    if len(ups) != 1:
        return False
    u = ups[0]
    return not (u.is_updated_transform or u.is_updated_geometry or u.is_updated_shading)


@persistent
def _on_depsgraph(scene, _depsgraph=None):
    if _depsgraph is None or _depsgraph.id_type_updated("COLLECTION"):
        panel_cache.changed()                # an object came, went, was re-parented or hidden (task 0875a)
    logic.drop_driven()                      # parents / drivers may have changed (Hide's map of decals, task 0415 V2)
    if not logic.tree_kept():
        pass                                 # nothing to drop: the updates are not looked at (a joint drag, task 0326)
    elif _depsgraph is not None:
        try:
            _keep_or_drop(_depsgraph)
        except (AttributeError, ReferenceError, RuntimeError):
            logic.drop_tree_cache()
    else:
        logic.drop_tree_cache()
    # Second trigger next to the message bus: the bus is only handled when the next input
    # event arrives; a selection change updates the scene straight away.
    _on_change()


def _on_active_changed():
    ctx = bpy.context
    scene = getattr(ctx, "scene", None)
    view_layer = getattr(ctx, "view_layer", None)
    if scene is None or view_layer is None or not hasattr(scene, "fresing"):
        return
    ob = view_layer.objects.active
    _LAST["key"] = _key()
    if ob is not None and ob.name in _IGNORE:
        _IGNORE.discard(ob.name)
        return
    _IGNORE.clear()
    if ob is not None and ob.get(build.PROP_KIND) in build.CYLINDER_KINDS:
        s = scene.fresing                    # clicking a cylinder's pin marker selects it in the cylinder list
        i = s.cylinders.find(ob.get("fr_cylinder", ""))
        if i >= 0:
            s.cylinders_index = i
        return
    if ob is not None and ob.get(build.PROP_KIND) in build.JOINT_KINDS:
        s = scene.fresing                    # clicking a joint arrow selects it in the joint list
        for i, j in enumerate(s.joints):
            if ob is j.frame or ob is j.motion:
                s.joints_index = i
                break
        return
    from . import tree as tree_mod
    if ob is None or ob.get(build.PROP_KIND) not in build.MODEL_KINDS or not ob.select_get():
        return
    if ob.get(build.PROP_KIND) != "part":
        tree_mod.follow_view(scene, ob)      # the list opens down to what was clicked
        return
    tree = logic.cached_tree(scene)
    sub = logic.pick_target(scene, ob, tree)  # the app's one pick rule (task 0553a): the user's level of its chain
    if sub is None or sub is ob:
        tree_mod.follow_view(scene, ob)
        return
    for d in [sub] + logic.descendants(sub, tree):
        if d.visible_get() and not d.hide_select:
            d.select_set(True)
    tree_mod.follow_view(scene, sub)


def _subscribe():
    bpy.msgbus.clear_by_owner(_OWNER)
    bpy.msgbus.subscribe_rna(
        key=(bpy.types.LayerObjects, "active"),
        owner=_OWNER,
        args=(),
        notify=_on_change,
        options={"PERSISTENT"},
    )


def _upgrade_steps():
    def faces_off(sc):
        sc.fresing.face_painting = False         # 'Paint faces' does not survive a reload

    def film_camera(sc):
        from . import animation
        animation.after_load(sc)                 # task 0852b: nothing in the project's film changes

    # task 0350b: the old-project upgrades of Import and Looks are gone ("spindle run-up", "matrices", "part IDs",
    # "looks", "rule set"): before the baseline an older project only has to open (CLAUDE.md section 6)
    return (("paint faces", faces_off), ("film camera", film_camera))


@persistent
def _on_load(_dummy=None):
    from . import queue
    queue.loaded()
    models_listing.forget()
    from . import tagged
    tagged.bump()                            # task 0555: a loaded file may hold other stamped objects
    logic.drop_tree_cache()
    logic.drop_driven()
    logic.forget_bounds()                    # task 0686: the kept boxes of each model are this file's no more
    _IGNORE.clear()
    _subscribe()
    for sc in bpy.data.scenes:               # what a reload does not keep (Paint faces is off after an open)
        if hasattr(sc, "fresing") and sc.fresing.model_count:
            for step, fn in _upgrade_steps():
                try:                         # 0055: one failing step never skips the others
                    fn(sc)
                except Exception as exc:
                    print(f"Fresing Render: upgrade step '{step}' failed for scene '{sc.name}': {exc}")
    try:                                     # task 0381a: parts the app hid are disabled in viewports (faster)
        for sc in bpy.data.scenes:
            if hasattr(sc, "fresing") and sc.fresing.model_count:
                logic.sync_disabled(sc)
    except Exception as exc:
        print(f"Fresing Render: hidden parts kept as they were: {exc}")
    try:                                     # task 0193: the 3D views see the whole scene (old projects too)
        from . import surroundings
        for sc in bpy.data.scenes:
            if hasattr(sc, "fresing") and (sc.fresing.model_count or surroundings.far_clip(sc) > 0):
                surroundings.fix_view_clip(sc)
    except Exception as exc:
        print(f"Fresing Render: 3D view clip not set: {exc}")
    try:                                     # say so when a delayed queue start was lost with the old project
        from . import queue
        note = queue.take_note()
        if note and bpy.context.scene is not None and hasattr(bpy.context.scene, "fresing"):
            bpy.context.scene.fresing.last_message = note
    except Exception:
        pass
    try:                                     # a render queue started earlier may still be going
        scene = bpy.context.scene
        from . import queue
        if scene is not None and hasattr(scene, "fresing") and queue.pc_mode():
            queue.on_load(scene)             # task 0515: the list shows the PC's one queue
            if not bpy.app.background:
                queue.ensure_polling()
        elif scene is not None and hasattr(scene, "fresing"):
            if not queue.belongs_here(scene) and not queue.is_running(scene):
                queue.find_live(scene)       # its queue still renders, its folder not in the file (0068 row 4)
            if scene.fresing.queue_dir or queue.belongs_here(scene):
                queue.sync(scene)            # (only this project's own queue: bug hunt row 9)
                if queue.is_running(scene):
                    queue.ensure_polling()
    except Exception:
        pass


@persistent
def _after_undo(_dummy=None):
    models_listing.forget()
    from . import tagged
    tagged.bump()                            # task 0555
    logic.drop_tree_cache()
    logic.drop_driven()
    logic.forget_bounds()                    # task 0686
    try:
        from . import queue
        if queue.pc_mode():                  # task 0515: an undo of Add / Remove, then the PC queue as it is
            queue.push(bpy.context.scene)
            queue.pull(bpy.context.scene, force=True)
            if queue.current(bpy.context.scene)[1]:
                queue.sync(bpy.context.scene)
        elif queue.belongs_here(bpy.context.scene):
            queue.sync(bpy.context.scene)    # put the running queue back into the restored scene
            queue.ensure_polling()
    except Exception:
        pass


@persistent
def _restore_queue(_dummy=None):
    from . import queue
    queue.after_save()


@persistent
def _after_save(_dummy=None):
    _restore_queue()
    if backups.saving():                 # task 0246: an automatic backup, not the project's own save
        return
    try:
        from . import flex
        flex.resume_read()
    except Exception:
        pass
    try:
        from . import queue
        queue.project_saved()            # a delayed start follows the project's new name (0068 row 1)
    except Exception:
        pass


@persistent
def _before_save(_dummy=None):
    from . import queue
    queue.before_save()
    if backups.saving():
        return
    try:
        from . import queue
        queue.warn_busy_save(bpy.context.scene)   # Ctrl+S during a House bake / web 3D export / clash check (0118)
    except Exception:
        pass
    try:
        from . import spool
        spool.web_sweep()                        # drum solids a scripted web export left (task 0187)
    except Exception:
        pass
    try:
        from . import flex
        flex.pause_read_for_save()               # the cable re-bake's hidden parts and frame (task 0187)
    except Exception:
        pass


@persistent
def _before_load(_dummy=None):
    logic.drop_tree_cache()
    try:
        from . import queue
        queue.delay_lost()               # a delayed queue start is not kept when the project closes (0050)
    except Exception:
        pass
    from .ops_import import cancel_running_job
    cancel_running_job()


def _at_exit():
    try:
        from . import queue
        queue.at_exit()                  # task 0515: a later start that waits is kept (the renderer waits for it)
    except Exception:
        pass
    try:
        from .ops_import import cancel_running_job
        cancel_running_job()
    except Exception:
        pass
    try:
        from .ops_lifting_make import cancel_all
        cancel_all()                     # task 0204: a crane being made is stopped, its temporary folder deleted
    except Exception:
        pass


def register():
    import atexit
    try:
        from . import queue
        queue.register_runtime()
    except Exception:
        pass
    _subscribe()
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)
    if _before_load not in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.append(_before_load)
    if _restore_queue not in bpy.app.handlers.save_post_fail:
        bpy.app.handlers.save_post_fail.append(_restore_queue)
    if _after_save not in bpy.app.handlers.save_post:
        bpy.app.handlers.save_post.append(_after_save)
    if _before_save not in bpy.app.handlers.save_pre:
        bpy.app.handlers.save_pre.append(_before_save)
    for lst in (bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
        if _after_undo not in lst:
            lst.append(_after_undo)
    if _on_depsgraph not in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.append(_on_depsgraph)
    atexit.register(_at_exit)


def unregister():
    import atexit
    bpy.msgbus.clear_by_owner(_OWNER)
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    if _before_load in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(_before_load)
    while _restore_queue in bpy.app.handlers.save_post_fail:
        bpy.app.handlers.save_post_fail.remove(_restore_queue)
    while _after_save in bpy.app.handlers.save_post:
        bpy.app.handlers.save_post.remove(_after_save)
    while _before_save in bpy.app.handlers.save_pre:
        bpy.app.handlers.save_pre.remove(_before_save)
    for lst in (bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
        while _after_undo in lst:
            lst.remove(_after_undo)
    while _on_depsgraph in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.remove(_on_depsgraph)
    atexit.unregister(_at_exit)
