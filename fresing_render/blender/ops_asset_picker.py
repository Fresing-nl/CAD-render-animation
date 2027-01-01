"""The asset picker's buttons (task 0508): pick, Use (per kind), download a "⤓" item, make a prop 1:1.

The window itself is 0273's (``ops_material_picker.FRESING_OT_materials`` opens it, now with ``tab``); its page for
Environments, 360° photos and Props is ``ui_asset_picker.py``.

**Client view** (the material picker's rule, 0273, and 5 Scene & Render's photo button): Use of a 360° photo is
allowed (``fresing.asset_use_photo`` is in ``lock.ALLOWED`` like ``fresing.pick_hdri`` – the background is a look of
the picture, not the model); Use of an environment, a prop or a material changes the model's scene and is refused
there (``fresing.asset_use`` is not in ``lock.ALLOWED``: its button is greyed), as are Keep… and + Add my own….
"""

from __future__ import annotations

import time

import bpy
from bpy.props import StringProperty

from ..core import asset_picker as AP
from . import asset_use, libraries

DOUBLE = 1.0                          # seconds: a second click on the same name uses it (as in the Materials window)
_LAST = {"key": "", "time": 0.0}
SEEN: dict = {}                       # key -> Item, of what the window listed last (the buttons look items up here)


def find_item(key: str):
    it = SEEN.get(key)
    if it is not None:
        return it
    for kind in AP.KINDS:
        for it in libraries.items(kind):
            SEEN[it.key] = it
    return SEEN.get(key)


def _state(context):
    wm = context.window_manager
    return getattr(wm, "fresing_matpick", None)


def _online() -> bool:
    from . import asset_sources
    return asset_sources.online()


def _redraw():
    from . import material_picker
    material_picker.redraw()


def run_use(context, op, item) -> set:
    """Use ``item`` now, or download it first and use it when it is in (a progress line shows in the window)."""
    from . import prop_hold
    if item.on_pc and prop_hold.picked(item):            # task 0927: Keep open – it hangs on the mouse; nothing is changed yet
        return {"CANCELLED"}
    if item.on_pc:
        try:
            text = asset_use.use(context, item)
        except (ValueError, OSError, RuntimeError) as exc:
            op.report({"ERROR"}, " ".join(str(exc).split()) or type(exc).__name__)
            return {"CANCELLED"}
        op.report({"WARNING"} if asset_use.LAST.get("scale") and item.kind == "prop" else {"INFO"}, text)
        _redraw()
        return {"FINISHED"}
    if not _online():
        op.report({"WARNING"}, f"\"{item.name}\" is not on this PC and this PC is offline – only items on this PC "
                               "can be used now")
        return {"CANCELLED"}
    key = item.key

    def done(path, error):
        if error:
            print("Fresing Render: download of", item.name, "–", error)
            _redraw()
            return
        SEEN.pop(key, None)
        got = find_item(key)
        if got is None or not got.on_pc:
            _redraw()
            return
        if prop_hold.picked(got):
            _redraw()
            return
        try:
            asset_use.use(bpy.context, got)
            if not bpy.app.background:
                bpy.ops.ed.undo_push(message=f"Use {got.name}")
        except (ValueError, OSError, RuntimeError) as exc:
            libraries.DOWNLOADS.setdefault(key, {})["error"] = " ".join(str(exc).split())
        _redraw()

    if not libraries.download(item, done):
        op.report({"WARNING"}, f"\"{item.name}\" cannot be downloaded now")
        return {"CANCELLED"}
    op.report({"INFO"}, f"Downloading \"{item.name}\" – it is used as soon as it is in")
    _redraw()
    return {"FINISHED"}


class _UseBase:
    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        it = find_item(properties.key)
        if it is None:
            return cls.__doc__
        where = "" if it.on_pc else " It is downloaded first (a line in the window shows how far)."
        return f"{cls.__doc__.split('.')[0]}: {it.name} ({it.source_label}).{where}"

    def execute(self, context):
        it = find_item(self.key)
        if it is None:
            self.report({"WARNING"}, "That item is not there any more")
            return {"CANCELLED"}
        if it.kind not in self.KINDS:
            self.report({"WARNING"}, "This button uses another kind of item")
            return {"CANCELLED"}
        return run_use(context, self, it)


class FRESING_OT_asset_use(_UseBase, bpy.types.Operator):
    """Puts this into the scene: an environment under the machine (its floor where the machine stands), a prop beside
    the machine at its real size, a material on the group picked in 3 Looks"""

    bl_idname = "fresing.asset_use"
    bl_label = "Use"
    bl_options = {"REGISTER", "UNDO"}
    KINDS = ("environment", "prop", "material")


class FRESING_OT_asset_use_photo(_UseBase, bpy.types.Operator):
    """Makes this 360° photo the background and the light. It is kept inside the project, so it opens on any PC"""

    bl_idname = "fresing.asset_use_photo"
    fr_client_view = "a 360° photo as background, as Pick HDRI (task 0508)"
    bl_label = "Use"
    bl_options = {"REGISTER", "UNDO"}
    KINDS = ("hdri",)


class FRESING_OT_asset_pick(bpy.types.Operator):
    """Shows this item large on the right with what it is. Click it a second time to use it"""

    bl_idname = "fresing.asset_pick"
    bl_label = "Pick"
    bl_options = {"UNDO"}         # (the second click changes the scene: one undo step, the button's own)

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        it = find_item(properties.key)
        if it is None:
            return cls.__doc__
        what = it.description or AP.KIND_WORDS.get(it.kind, "")
        return f"{it.name} ({it.source_label}): {what}. Click again to use it"

    def execute(self, context):
        st = _state(context)
        now = time.monotonic()
        again = _LAST["key"] == self.key and now - _LAST["time"] < DOUBLE
        _LAST.update(key=self.key, time=now)
        if st is not None:
            st.asset_picked = self.key
        if not again:
            _redraw()
            return {"FINISHED"}
        _LAST["key"] = ""
        it = find_item(self.key)
        if it is None:
            return {"CANCELLED"}
        from . import lock
        if lock.scene_locked(context) and it.kind != "hdri":
            self.report({"INFO"}, "Client view: only a 360° photo can be used here (the rest changes the model)")
            return {"CANCELLED"}
        if it.kind == "part":                        # task 0859b: it hangs on the mouse in the 3D view; nothing is changed yet
            from . import ops_parts
            why = ops_parts.start_key(it.key)
            if why:
                self.report({"WARNING"}, why)
            return {"CANCELLED"}
        if it.kind == "vehicle":                     # task 0883m: the same
            from . import ops_truck_page
            why = ops_truck_page.start_key(it.key)
            if why:
                self.report({"WARNING"}, why)
            return {"CANCELLED"}
        return run_use(context, self, it)


class FRESING_OT_asset_download(bpy.types.Operator):
    """Downloads this item onto this PC (into Blender's own cache of the library), without using it yet. Then it can
    be used offline and kept with Keep…"""

    bl_idname = "fresing.asset_download"
    bl_label = "Download"
    bl_options = {"REGISTER"}

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        it = find_item(self.key)
        if it is None or it.on_pc:
            return {"CANCELLED"}
        if not _online():
            self.report({"WARNING"}, "This PC is offline: only items on this PC can be used now")
            return {"CANCELLED"}

        def done(_path, _error):
            SEEN.pop(self_key, None)
            _redraw()
        self_key = it.key
        if not libraries.download(it, done):
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_asset_true_size(bpy.types.Operator):
    """Scales the prop just added to its real size (by the factor named in the line above). Nothing is ever scaled
    without this click"""

    bl_idname = "fresing.asset_true_size"
    bl_label = "Make it 1:1"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        sc = asset_use.LAST.get("scale")
        if not sc or not asset_use.make_true_size(context.scene, sc["object"], sc["factor"]):
            return {"CANCELLED"}
        self.report({"INFO"}, f"{sc['object']}: made 1:1")
        _redraw()
        return {"FINISHED"}


class FRESING_OT_asset_scale_ok(bpy.types.Operator):
    """Keeps the prop as it is: the size line goes away"""

    bl_idname = "fresing.asset_scale_ok"
    bl_label = "Keep this size"
    bl_options = {"REGISTER"}

    def execute(self, context):
        asset_use.LAST["scale"] = None
        _redraw()
        return {"FINISHED"}


CLASSES = (FRESING_OT_asset_use, FRESING_OT_asset_use_photo, FRESING_OT_asset_pick, FRESING_OT_asset_download,
           FRESING_OT_asset_true_size, FRESING_OT_asset_scale_ok)
