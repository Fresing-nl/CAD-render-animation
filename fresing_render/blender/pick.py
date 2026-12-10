"""The app's own left click in the 3D view (task 0553a, study 0553 – the owner's picks q2 "deeper" and q6 "under").

* **The part under the pointer:** a plain left click in Object Mode takes the front part under the pixel with the app's
  own ray (``hover.pick`` – the same ray and part as the hover highlight), never Blender's pick, which takes the
  nearest object in a box of a few pixels round the pointer and, clicked again without moving, the next object behind
  the active one ("click cycling": the owner's "often it selects a part behind").
* **The level:** it selects the level of the part's chain the user picks with (``logic.pick_level``: 2 Structure's
  "Click selects" today – Subassembly = level 1, Part = the part; task 0553b puts a row in the header) with the clicked
  part active, and the 2 Structure list follows.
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
    """``node`` and everything under it in the CAD tree (kept per node with the tree – prep 0553bd)."""
    return tree.members(node)


_SEL: dict = {"names": None}       # prep 0553bd: what the app's last click selected (names), for selecting by difference


def select_level(context, node, part, tree, extend: bool = False, times: dict | None = None) -> int:
    """Select ``node`` and what is under it object by object (Blender's "select children" is ~100 x slower on a big
    model, study 0553), ``part`` the active object; the app's widening is told to leave it (``handlers.ignore_next``);
    2 Structure follows. ``extend``: Shift+click – add it, or take it away when the part is selected already. Returns
    how many objects are selected by the click."""
    from . import handlers
    from . import tree as tree_mod
    t0 = time.perf_counter()
    objs = members(node, tree)
    vl = context.view_layer
    if extend and part.select_get():
        for o in objs:
            try:
                o.select_set(False)
            except RuntimeError:
                pass
        if vl.objects.active is not None and not vl.objects.active.select_get():
            vl.objects.active = None
        logic.PICKED.update(part="", node="")
        if times is not None:
            times["select_ms"] = (time.perf_counter() - t0) * 1000
        return 0
    want = objs
    if not extend:
        keep = {o.name for o in objs}
        before = context.selected_objects       # prep 0553bd: off only what is not wanted, on only what is not on
        for o in before:
            if o.name not in keep:
                o.select_set(False)
    n = 0
    for o in want:
        if o.hide_select or not o.visible_get():
            continue
        try:
            if not o.select_get():
                o.select_set(True)
            n += 1
        except RuntimeError:
            pass
    if handlers._LAST["key"] != (part.name, True):
        handlers.ignore_next(part)          # the handler would run for this change: it must keep exactly this
    vl.objects.active = part
    logic.PICKED.update(part=part.name, node=node.name)
    t1 = time.perf_counter()
    tree_mod.follow_view(context.scene, node)
    if times is not None:
        times["select_ms"] = (t1 - t0) * 1000
        times["list_ms"] = (time.perf_counter() - t1) * 1000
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
    """(part, chain, depth) of what is picked now: the active part and the chain node the app's last click picked (or
    the user's level); None when no part is active."""
    part = context.view_layer.objects.active if context.view_layer else None
    if part is None or part.get(build.PROP_KIND) != "part":
        return None
    tree = logic.cached_tree(context.scene)
    chain = logic.chain_of(part, tree)
    node = logic.picked_node(part)
    depth = chain.index(node) if node in chain else core.depth_of(logic.pick_level(context.scene), len(chain))
    return part, chain, depth


def set_row(ident: str) -> None:
    from . import prefs
    p = prefs.get()
    if p is not None and p.pick_level != ident:
        p.pick_level = ident


def pick_depth(context, part, chain, depth, follow_row=True) -> None:
    """Select the chain's node at ``depth`` with ``part`` active (Page Up / Down, a crumb); the row follows."""
    tree = logic.cached_tree(context.scene)
    select_level(context, chain[depth], part, tree)
    _S["last"] = None
    if follow_row:
        set_row(core.id_of_depth(depth, len(chain)))
    for a in context.screen.areas if context.screen is not None else ():
        if a.type == "VIEW_3D":
            a.tag_redraw()


class FRESING_OT_pick_step(bpy.types.Operator):
    """Selects one level up (Page Up) or down (Page Down) from what is picked; the level row in the header follows.
    On many compact and laptop keyboards: Fn + Up / Down. You can give it other keys in Fresing Settings > Keys"""
    bl_idname = "fresing.pick_step"
    bl_label = "Pick one level up / down"
    bl_options = {"REGISTER", "UNDO"}

    up: BoolProperty(name="Up", default=True, options={"SKIP_SAVE"})

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and context.view_layer is not None

    def execute(self, context):
        got = picked_depth(context)
        if got is None:
            return {"CANCELLED"}
        part, chain, depth = got
        new = core.step(depth, len(chain), self.up)
        if new != depth:
            pick_depth(context, part, chain, new)
        return {"FINISHED"}


class FRESING_OT_pick_crumb(bpy.types.Operator):
    """Selects this level of the picked part's chain (the breadcrumb in the header)"""
    bl_idname = "fresing.pick_crumb"
    bl_label = "Pick this level"
    bl_options = {"REGISTER", "UNDO"}

    depth: bpy.props.IntProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        got = picked_depth(context)
        if got is None:
            return {"CANCELLED"}
        part, chain, _depth = got
        pick_depth(context, part, chain, max(0, min(self.depth, len(chain) - 1)))
        return {"FINISHED"}


class FRESING_OT_click_pick(bpy.types.Operator):
    """Selects what you click in the view: the part right under the pointer – never one beside or behind it – or its
    sub-assembly, as "Click selects" says. Click the same part again to go one level deeper, down to the part, then
    back. Shift+click adds or takes away; drag for a box"""
    bl_idname = "fresing.click_pick"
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
            return {"FINISHED"}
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


def _add_step_keys() -> None:
    """Prep 0553bd: Page Up / Page Down in Object Mode (the real task puts them in lock.APP_KEYS + core/keys.OWN so
    Settings > Keys can change them)."""
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None:
        return
    km = kc.keymaps.new(name="Object Mode")
    for key, up in (("PAGE_UP", True), ("PAGE_DOWN", False)):
        kmi = km.keymap_items.new(FRESING_OT_pick_step.bl_idname, key, "PRESS", head=True)
        kmi.properties.up = up
        _KEYMAPS.append((km, kmi))


@bpy.app.handlers.persistent
def _on_load(_dummy=None):
    forget()


def register() -> None:
    if not bpy.app.background:
        _add_keys()
        _add_step_keys()
    from . import pick_header
    pick_header.register()
    for lst in (bpy.app.handlers.load_post, bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
        if _on_load not in lst:
            lst.append(_on_load)


def unregister() -> None:
    _remove_keys()
    from . import pick_header
    pick_header.unregister()
    for lst in (bpy.app.handlers.load_post, bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
        if _on_load in lst:
            lst.remove(_on_load)
