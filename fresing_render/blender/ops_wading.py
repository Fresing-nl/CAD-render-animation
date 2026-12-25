"""The rows "In the sea" of 4 Motion > Drive along a path, and their buttons (task 0874). The work is ``wading_machine.py``'s."""

from __future__ import annotations

import bpy

from . import wading_machine as WM

FOLD = "FRESING_FOLD_wading"


def _own_part(context):
    """(the drive's machine, the selected part of it) or (machine or None, None)."""
    from . import build
    from . import drive as DR
    item = DR.active(context.scene)
    top = DR.thing_of(context.scene, item) if item is not None else None
    ob = context.view_layer.objects.active if context.view_layer is not None else None
    if top is None or ob is None or not ob.select_get() or ob.type != "MESH":
        return top, None
    o = ob
    while o is not None and o != top:
        o = build.above(o)
    return top, ob if o is not None and ob != top else None


class FRESING_OT_wading_deck(bpy.types.Operator):
    """The selected part is this machine's deck: "How deep" measures from the water to its underside. Without one the app takes
    the largest flat part that lies clear of the ground"""

    bl_idname = "fresing.wading_deck"
    bl_label = "Use selected as its deck"
    bl_options = {"REGISTER", "UNDO"}

    clear: bpy.props.BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"},
                                  description="Let the app find the deck by itself again")

    @classmethod
    def description(cls, context, properties):
        return "Let the app find the deck by itself again" if properties.clear else " ".join(cls.__doc__.split())

    @classmethod
    def poll(cls, context):
        from . import lock
        if lock.ON[0]:
            cls.poll_message_set(lock.MESSAGE)
            return False
        return getattr(context.scene, "fresing", None) is not None and context.mode == "OBJECT"

    def execute(self, context):
        from . import build
        top, ob = _own_part(context)
        if top is None:
            self.report({"WARNING"}, "This path moves nothing: select a thing and press Use selected")
            return {"CANCELLED"}
        if self.clear:
            if WM.DECK in top:
                del top[WM.DECK]
            return {"FINISHED"}
        if ob is None:
            self.report({"WARNING"}, "Click a part of this machine first")
            return {"CANCELLED"}
        top[WM.DECK] = str(ob.get(build.PROP_UID) or ob.name)
        return {"FINISHED"}


class FRESING_OT_wading_cut(bpy.types.Operator):
    """Takes the water away round this machine where it is now, so its tracks, its tool and the slot show. Go to the moment you
    want to see first. Untick Cut-away behind the stern in Background & surroundings to close the sea again"""

    bl_idname = "fresing.wading_cut"
    bl_label = "Cut the sea open here"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return FRESING_OT_wading_deck.poll.__func__(cls, context)

    def execute(self, context):
        top, _ob = _own_part(context)
        if top is None:
            self.report({"WARNING"}, "This path moves nothing: select a thing and press Use selected")
            return {"CANCELLED"}
        try:
            WM.cut_open(context.scene, top)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


def draw(layout, context, scene, item) -> None:
    """The line "How deep" and the fold under it – at the bottom of the drive's panel, always there while the ground has a sea."""
    from . import build
    from . import drive as DR
    from .ui import fold, hint, wrap
    top = DR.thing_of(scene, item)
    if top is None or WM._sea(scene)[0] is None:
        return
    body = fold(layout, FOLD, "In the sea", icon="MOD_OCEAN", closed=False)
    if body is None:
        return
    try:
        text = WM.words(scene, item)
    except (ValueError, RuntimeError) as exc:
        text = str(exc)
    wrap(body, context, text, icon="INFO")
    hint(body, context, "From the shapes only: no stability or strength calculation")
    deck, picked = WM.deck_of(scene, top)
    name = str(deck.get(build.PROP_NAME) or deck.name) if deck is not None else "none found"
    body.label(text=f"Deck: {name}", icon="MESH_PLANE")
    row = body.row(align=True)
    row.operator("fresing.wading_deck", text="Use selected", icon="EYEDROPPER")
    sub = row.row(align=True)
    sub.enabled = picked
    sub.operator("fresing.wading_deck", text="", icon="X").clear = True
    s = WM.settings(scene)
    col = body.column(align=True)
    col.prop(s, "wet")
    sub = col.row()
    sub.enabled = s.wet
    sub.prop(s, "dries")
    col.prop(s, "sand")
    body.operator("fresing.wading_cut", icon="MOD_BOOLEAN")
    if WM.other_sea(scene):                              # (at the bottom: nothing above it moves)
        hint(body, context, "The sea changed since Build: build again, and the parts are wet as high as it comes now")


CLASSES = (FRESING_OT_wading_deck, FRESING_OT_wading_cut)
