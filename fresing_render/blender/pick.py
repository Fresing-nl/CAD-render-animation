"""The app's own left click in the 3D view (task 0553a, study 0553 – the owner's picks q2 "deeper" and q6 "under").

* **The part under the pointer:** a plain left click in Object Mode takes the front part under the pixel with the app's
  own ray (``hover.pick`` – the same ray and part as the hover highlight), never Blender's pick, which takes the
  nearest object in a box of a few pixels round the pointer and, clicked again without moving, the next object behind
  the active one ("click cycling": the owner's "often it selects a part behind").
* **The level:** it selects the level of the part's chain the user picks with (``logic.pick_level``: the row Part · Sub ·
  1 · 2 · 3 · Top in the 3D view's header, ``blender/pick_header.py``, task 0553b) with the clicked part active, and the
  2 Structure list follows. Page Up / Page Down (``fresing.pick_step``) and the breadcrumb (``fresing.pick_crumb``) pick
  another level of the same chain; the row follows.
* **A click again** on the same part within 4 px, with no other click in between and the selection still as the click
  left it, goes one level deeper – down to the part, then back to the start level (``core/pick.py``). Never a part
  behind.
* **Shift+click** adds that level (or takes it away when the part is selected already).

Everything else stays Blender's: the item is on the left button's CLICK (a press and a release without moving), so a
drag is still Blender's box select; a click on empty space, on something that is not a part (the floor, a person, a
label), on a part that cannot be selected, Ctrl+click and Alt+click pass on to Blender's own select. A gizmo or a
running tool (Measure, Place, People, Paint faces, the axis pickers) takes the click before the keymap ever does. A
Blender user whose keymap is right-click select keeps Blender's (as ``context_menu`` does). In the Client view the
click picks nothing (the lock keeps the model unselected) but tells Measure which part was clicked
(``lock.LAST_PICK``).

Own keymap items in the add-on keyconfig's "3D View" keymap, at its head (before Blender's own ``view3d.select``),
added at register and removed at unregister (``ITEMS``, ``items()``). Nothing is stored in the project.
"""

from __future__ import annotations

import time

import bpy
from bpy.props import BoolProperty

from ..core import pick as core
from . import build, logic

_S: dict = {"last": None}              # core.Last of the app's last click, or None
TIMES: list = []                       # the last clicks' work: dicts of ms (tests, the PC check)
_KEYMAPS: list = []


def _remember(t: dict) -> None:
    TIMES.append(t)
    del TIMES[:-50]


def forget() -> None:
    """No click to go deeper from (a load, an undo)."""
    _S["last"] = None
    logic.PICKED.update(part="", node="")
    _drop_sel()


def right_click_select(context) -> bool:
    """The user's keymap selects with the right mouse button (Blender's own preference)."""
    try:
        kc = context.window_manager.keyconfigs.active
        return kc.preferences is not None and getattr(kc.preferences, "select_mouse", "LEFT") == "RIGHT"
    except AttributeError:
        return False


def _client(scene) -> bool:
    from . import context_menu
    try:
        return bool(context_menu.client(scene))
    except Exception:  # noqa: BLE001
        return False


def members(node, tree) -> list:
    """``node`` and everything under it in the CAD tree (kept per node with the tree, ``logic.Tree.members`` – task
    0553d). A shared list: never change it."""
    return tree.members(node)


# Task 0553d: what the app's last click left selected (a set of objects), so the next click changes only the
# difference instead of reading the whole selection. Valid while nothing else changed the selection: any update that
# touches the scene (a selection, the eye, a hide, an import …) other than the click's own drops it (``_on_update``);
# a move keeps it. None = not known: the next click reads ``context.selected_objects``.
_SEL: dict = {"objs": None, "mine": None, "ok": None}   # ok: the selectable set, kept by the same rule
MINE_S = 2.0
SMALL = 256        # a level this small asks its objects one by one; a bigger one reads the selectable set once


def _keep_sel(objs, changed: bool) -> None:
    _SEL["objs"] = objs
    if changed:
        _SEL["mine"] = time.monotonic()           # the update this change causes is the click's own


def _drop_sel() -> None:
    _SEL["objs"] = None
    _SEL["mine"] = None
    _SEL["ok"] = None


def _selectable(context) -> set:
    """Every object a click may select: shown and not "not selectable" – one call for the whole view layer (~2 ms at
    11,500 objects, ~36 ms at 100,000; asking ``visible_get`` and ``hide_select`` object by object cost ~20 ms at
    11,500, task 0553d). Kept while the last click's selection is known: whatever changes it (the eye, Hide, "not
    selectable", objects added or removed) updates the scene or its collections and drops both (``_on_update``)."""
    got = _SEL["ok"]
    if got is not None:
        return got
    try:
        got = set(context.selectable_objects)
    except (AttributeError, TypeError):
        vl = context.view_layer
        got = {o for o in vl.objects if o.visible_get() and not o.hide_select}
    _SEL["ok"] = got
    return got


def warm_levels(scene, tree):
    """Prepare large top selections in idle pieces. Keep only membership on the CAD tree, never visibility."""
    from . import panel_cache
    levels = tree.__dict__.setdefault("_top_sets", {})
    for root in panel_cache.model_roots(scene):
        top = logic.top_level(root, tree)
        if top.name in levels or top.name in getattr(tree, "_members", {}):
            continue
        stack, level = [top], set()
        while stack:
            ob = stack.pop()
            level.add(ob)
            stack.extend(tree.children(ob))
            if len(level) % 2000 == 0:
                yield len(level)
        if len(level) > SMALL:
            levels[top.name] = level


def select_level(context, node, part, tree, extend: bool = False, times: dict | None = None) -> int:
    """Select ``node`` and what is under it (``part`` the active object), changing only what differs from what is
    selected now (task 0553d): objects that stay selected are not touched, the last click's selection is known
    (``_SEL``) so the whole selection is not read again. Blender's "select children" is ~100 x slower on a big model
    (study 0553). The app's widening is told to leave it (``handlers.ignore_next``); 2 Structure follows. ``extend``:
    Shift+click – add it, or take it away when the part is selected already. Returns how many objects the level has
    selected."""
    from . import handlers, hover
    from . import tree as tree_mod
    t0 = time.perf_counter()
    objs = getattr(tree, "_top_sets", {}).get(node.name) or members(node, tree)
    vl = context.view_layer
    before = _SEL["objs"]
    changed = 0
    if extend and part.select_get():
        for o in objs:
            try:
                if o.select_get():
                    o.select_set(False)
                    changed += 1
            except RuntimeError:
                pass
        if vl.objects.active is not None and not vl.objects.active.select_get():
            vl.objects.active = None
            changed += 1
        _keep_sel(None if before is None else before - set(objs), bool(changed))
        if changed:
            hover.own_selection()
        logic.PICKED.update(part="", node="")
        if times is not None:
            times["select_ms"] = (time.perf_counter() - t0) * 1000
        return 0
    if len(objs) <= SMALL:
        wanted = {o for o in objs if not o.hide_select and o.visible_get()}
    else:
        wanted = _selectable(context).intersection(objs)      # set operations run in C: ~1 µs an object less
    if before is None:
        before = set(context.selected_objects)
        if times is not None:
            times["read_selection"] = True
    if not extend:
        for o in before - wanted:
            try:
                o.select_set(False)
                changed += 1
            except (RuntimeError, ReferenceError):
                pass
    n = len(wanted)
    for o in wanted - before:
        try:
            o.select_set(True)
            changed += 1
        except RuntimeError:
            n -= 1
    if handlers._LAST["key"] != (part.name, True):
        handlers.ignore_next(part)          # the handler would run for this change: it must keep exactly this
    if vl.objects.active != part:
        vl.objects.active = part
        changed += 1
    _keep_sel((before | wanted) if extend else wanted, bool(changed))
    if changed:
        hover.own_selection()               # the boxes of the hover / click ray stay through this update
    logic.PICKED.update(part=part.name, node=node.name)
    t1 = time.perf_counter()
    tree_mod.follow_view(context.scene, node)
    if times is not None:
        times["select_ms"] = (t1 - t0) * 1000
        times["list_ms"] = (time.perf_counter() - t1) * 1000
        times["changed"] = changed
    return n


def click(context, part, x: int, y: int, extend: bool = False, times: dict | None = None):
    """The click's work once the part under the pointer is known (also the PC check's and the tests' way in, without
    a window): the level (the user's, or one deeper for a click again), the selection. Returns the picked node."""
    times = {} if times is None else times
    scene = context.scene
    t0 = time.perf_counter()
    tree = logic.cached_tree(scene)
    chain = logic.chain_of(part, tree)
    start = core.depth_of(logic.pick_level(scene), len(chain))
    last = _S["last"]
    if extend or last is None or logic.picked_node(part) is None:
        last = None                         # the selection changed since (a row, a box, another click): a new pick
    depth = core.next_depth(last, x, y, part.name, len(chain), start)
    node = chain[depth]
    times["chain_ms"] = (time.perf_counter() - t0) * 1000
    times["selected"] = select_level(context, node, part, tree, extend=extend, times=times)
    _S["last"] = None if extend else core.Last(x, y, part.name, depth)
    times.update(level=core.level_name(depth, len(chain)), depth=depth, node=node.name, part=part.name)
    return node


def picked_depth(context):
    """(part, chain, depth) of what is picked now: the active part and the place on its chain that the app's last
    click picked (else the user's level); None when no part is active, or a sub-assembly picked in the list is."""
    part = context.view_layer.objects.active if context.view_layer else None
    if part is None or part.get(build.PROP_KIND) != "part":
        return None
    tree = logic.cached_tree(context.scene, trust=True)     # a header draw: no count of 50,000 objects (0711)
    chain = logic.chain_of(part, tree)
    node = logic.picked_node(part)
    depth = chain.index(node) if node in chain else core.depth_of(logic.pick_level(context.scene), len(chain))
    return part, chain, depth


def listed_depth(context):
    """Page Up / Page Down after a sub-assembly was picked in the 2 Structure list (no part active; task 0553b Q4):
    (node, chain, depth) – the active sub-assembly and its own chain (top … it) – or None."""
    node = context.view_layer.objects.active if context.view_layer else None
    if node is None or node.get(build.PROP_KIND) == "part" or not node.select_get():
        return None
    tree = logic.cached_tree(context.scene, trust=True)
    chain = logic.chain_of(node, tree)
    if len(chain) < 2 or chain[-1] != node:
        return None
    return node, chain, len(chain) - 1


def row_id() -> str:
    """The header row's id now (``core.ROW``); level 1 without preferences."""
    from . import prefs
    p = prefs.get()
    return p.pick_level if p is not None else core.DEFAULT_ID


def set_row(ident: str, create: bool = False) -> None:
    """Put the header row on ``ident`` (a ``core.ROW`` id). ``create``: make the add-on's preferences entry when there
    is none (a module test, a background Blender)."""
    from . import prefs
    p = prefs.get()
    if p is None and create:
        bpy.context.preferences.addons.new().module = prefs.ADDON_ID
        p = prefs.get()
    if p is not None and p.pick_level != ident:
        p.pick_level = ident


def pick_depth(context, part, chain, depth, follow_row: bool = True) -> None:
    """Select the chain's node at ``depth`` with ``part`` active (Page Up / Down, a crumb); the row follows (q3)."""
    tree = logic.cached_tree(context.scene)
    select_level(context, chain[depth], part, tree)
    _S["last"] = None
    if follow_row:
        set_row(core.id_of_depth(depth, len(chain)))
    for a in context.screen.areas if context.screen is not None else ():
        if a.type == "VIEW_3D":
            a.tag_redraw()


def _select_node(context, node) -> None:
    """A sub-assembly picked from the list (no part): select it and what is under it, as the list's click does."""
    tree = logic.cached_tree(context.scene)
    objs = [node] + tree.descendants(node)
    for o in list(context.selected_objects):
        o.select_set(False)
    for o in objs:
        if not o.hide_select and o.visible_get():
            o.select_set(True)
    from . import handlers
    handlers.ignore_next(node)
    context.view_layer.objects.active = node
    from . import tree as tree_mod
    tree_mod.follow_view(context.scene, node)


class FRESING_OT_pick_step(bpy.types.Operator):
    """Selects one level up (Page Up) or down (Page Down) from what is picked; the level row in the header follows.
    On many compact and laptop keyboards: Fn + Up / Down. You can give it other keys in Fresing Settings > Keys"""
    bl_idname = "fresing.pick_step"
    fr_client_view = "changes the level the row shows; nothing is selected in the Client view (task 0553b)"
    bl_label = "Pick one level up / down"
    bl_options = {"REGISTER", "UNDO"}

    up: BoolProperty(name="Up", default=True, options={"SKIP_SAVE"},
                     description="Go one level up (towards the whole model) – off: one level down (towards the part)")

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and context.view_layer is not None

    def execute(self, context):
        from . import lock
        if lock.ON[0]:                         # the Client view selects nothing: the row alone moves
            return self._client_row(context)
        got = picked_depth(context)
        if got is None:
            listed = listed_depth(context)     # a sub-assembly picked in the list: up from it; down does nothing
            if listed is None or not self.up:
                return {"CANCELLED"}
            node, chain, depth = listed
            _select_node(context, chain[depth - 1])
            return {"FINISHED"}
        part, chain, depth = got
        new = core.step(depth, len(chain), self.up)
        if new == depth:
            return {"CANCELLED"}
        pick_depth(context, part, chain, new)
        return {"FINISHED"}

    def _client_row(self, context):
        from . import prefs
        p = prefs.get()
        order = [i for i, _l, _v in core.ROW]
        k = order.index(p.pick_level if p is not None else core.DEFAULT_ID) + (-1 if self.up else 1)
        if p is None or not 0 <= k < len(order):
            return {"CANCELLED"}
        set_row(order[k])
        return {"FINISHED"}


class FRESING_OT_pick_crumb(bpy.types.Operator):
    """Selects this level of the picked part's chain (the breadcrumb in the header); the level row follows"""
    bl_idname = "fresing.pick_crumb"
    fr_client_view = "changes the level the row shows; nothing is selected in the Client view (task 0553b)"
    bl_label = "Pick this level"
    bl_options = {"REGISTER", "UNDO"}

    depth: bpy.props.IntProperty(options={"SKIP_SAVE"}, description="The place on the chain: 0 = the whole model")

    def execute(self, context):
        got = picked_depth(context)
        if got is None:
            return {"CANCELLED"}
        part, chain, _depth = got
        pick_depth(context, part, chain, max(0, min(self.depth, len(chain) - 1)))
        return {"FINISHED"}


class FRESING_OT_click_pick(bpy.types.Operator):
    """Selects what you click in the view: the part right under the pointer – never one beside or behind it – or its
    sub-assembly, as the row in the header says. Click the same part again to go one level deeper, down to the part, then
    back. Shift+click adds or takes away; drag for a box"""
    bl_idname = "fresing.click_pick"
    fr_client_view = "a click tells Measure the part, no selection (task 0553a)"
    bl_label = "Select what you click"
    bl_options = {"REGISTER", "UNDO"}

    extend: BoolProperty(name="Add", default=False, options={"SKIP_SAVE"},
                         description="Add what you click to the selection, or take it away when it is selected "
                                     "already (Shift+click)")

    @classmethod
    def poll(cls, context):
        area = context.area
        if area is None or area.type != "VIEW_3D" or context.mode != "OBJECT":
            return False
        if context.region is None or context.region.type != "WINDOW":
            return False
        scene = context.scene
        if scene is None or getattr(scene, "fresing", None) is None:
            return False
        return not right_click_select(context)

    def invoke(self, context, event):
        from . import hover
        t0 = time.perf_counter()
        times: dict = {}
        hit = hover.pick(context, event)
        times["ray_ms"] = (time.perf_counter() - t0) * 1000
        part = hit[0] if hit else None
        if part is None or part.get(build.PROP_KIND) != "part":
            _S["last"] = None                # empty space, the floor, a label …: Blender's own select
            return {"PASS_THROUGH"}
        if _client(context.scene):
            from . import lock
            lock.LAST_PICK[0] = part.name   # the Client view selects nothing; Measure's size follows the click
            _S["last"] = None
            return {"CANCELLED"}            # task 0711 (0668 D 5): nothing changed, so no empty undo step
        if part.hide_select:
            _S["last"] = None                # a part that cannot be selected: as before (Blender's own)
            return {"PASS_THROUGH"}
        click(context, part, event.mouse_x, event.mouse_y, extend=self.extend, times=times)
        times["total_ms"] = (time.perf_counter() - t0) * 1000
        _remember(times)
        for a in context.screen.areas if context.screen is not None else ():
            if a.type == "VIEW_3D":
                a.tag_redraw()
        return {"FINISHED"}

    def execute(self, context):
        return {"CANCELLED"}                 # only a click in the view (needs the pointer)


CLASSES = (FRESING_OT_click_pick, FRESING_OT_pick_step, FRESING_OT_pick_crumb)

# (key, value, modifiers, properties) – in the add-on keyconfig's "3D View" keymap, at its head
ITEMS = (("LEFTMOUSE", "CLICK", {}, {}),
         ("LEFTMOUSE", "CLICK", {"shift": True}, {"extend": True}))


def items() -> list:
    """The keymap items the app has added now: [(keymap, operator, key, value, modifiers)] (tests, the PC check)."""
    out = []
    for km, kmi in _KEYMAPS:
        try:
            mods = {m: True for m in ("ctrl", "shift", "alt") if getattr(kmi, m) == 1}
            out.append((km.name, kmi.idname, kmi.type, kmi.value, mods))
        except ReferenceError:
            pass
    return out


def _add_keys() -> None:
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None:
        return
    _remove_keys()
    km = kc.keymaps.new(name="3D View", space_type="VIEW_3D")
    for key, value, mods, props in reversed(ITEMS):           # head=True: the last one added comes first
        kmi = km.keymap_items.new(FRESING_OT_click_pick.bl_idname, key, value, head=True, **mods)
        for k, v in props.items():
            setattr(kmi.properties, k, v)
        _KEYMAPS.append((km, kmi))


def _remove_keys() -> None:
    for km, kmi in _KEYMAPS:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _KEYMAPS.clear()


@bpy.app.handlers.persistent
def _on_load(_dummy=None):
    forget()


@bpy.app.handlers.persistent
def _on_update(_scene=None, depsgraph=None):
    """Task 0553d: the last click's selection stays known through its own update and through moves; anything else that
    updates the scene (another selection, the eye, a hide, objects added or removed) makes it unknown."""
    if _SEL["objs"] is None and _SEL["ok"] is None:
        return
    try:
        scene_changed = depsgraph is None or depsgraph.id_type_updated("SCENE") or depsgraph.id_type_updated("COLLECTION")
    except (AttributeError, ReferenceError, RuntimeError, TypeError):
        scene_changed = True
    if not scene_changed:
        return                                   # a move, a mesh, a material: the selection is the same
    mine, _SEL["mine"] = _SEL["mine"], None
    if mine is not None and time.monotonic() - mine <= MINE_S:
        from . import handlers
        try:
            if not depsgraph.id_type_updated("COLLECTION") and handlers._only_selection(depsgraph):
                return                           # the click's own selection
        except (AttributeError, ReferenceError, RuntimeError, TypeError):
            pass
    _SEL["objs"] = None
    _SEL["ok"] = None


def register() -> None:
    if not bpy.app.background:
        _add_keys()
    for lst in (bpy.app.handlers.load_post, bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
        if _on_load not in lst:
            lst.append(_on_load)
    if _on_update not in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.append(_on_update)


def unregister() -> None:
    _remove_keys()
    for lst in (bpy.app.handlers.load_post, bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
        if _on_load in lst:
            lst.remove(_on_load)
    while _on_update in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.remove(_on_update)
