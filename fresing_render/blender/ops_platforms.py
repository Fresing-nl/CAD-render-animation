"""Buttons of "Platform on cylinders" in the Set-up window and of 4 Motion > Platforms on cylinders (task 0857e). The work:
platforms.py; the pages: ui_platforms.py. Every button also runs without a mouse (``"EXEC_DEFAULT"`` with ``names`` =
object names in place of what is clicked)."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty, StringProperty

from ..core.words import plural
from . import build, platforms as PL
from .ops_vehicle_rig import _Op as _Base, clicked

SEP = ";"


def the_part(context, names: str) -> list:
    """The one part under the mouse at the last click: a click selects its whole sub-assembly, with that part active."""
    obs = clicked(context, names)
    act = getattr(context.view_layer.objects, "active", None)
    return [act] if not names and len(obs) > 1 and act in obs else obs


def in_one(context, names: str) -> list:
    """What is clicked with a sub-assembly that is selected whole as one thing."""
    from . import logic
    obs = clicked(context, names)
    if names or len(obs) < 2:
        return obs
    have, tree, out = {o.name for o in obs}, logic.cached_tree(), []

    def whole(ob) -> bool:
        return all(d.name in have for d in tree.descendants(ob) if d.get(build.PROP_KIND) == "part")
    for o in obs:
        up = build.logical_parent(o)
        while up is not None and build.logical_parent(up) is not None and whole(up):
            o, up = up, build.logical_parent(up)
        if o not in out:
            out.append(o)
    return out


class _Op(_Base):
    names: StringProperty(default="", options={"SKIP_SAVE"},
                          description="Object names in place of the clicked parts, separated by ;")

    def execute(self, context):
        try:
            text = self.work(context, context.scene, PL.active(context.scene))
        except RuntimeError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        if text:
            self.report({"INFO"}, text)
        from .ops_setup import redraw_all
        redraw_all()
        return {"FINISHED"}


class _OnOne(_Op):
    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        item = PL.active(context.scene)
        if item is None or item.base is None or item.plat is None:
            cls.poll_message_set("Click the base and the platform first: steps 1 and 2 of Platform on cylinders")
            return False
        return True


def found_words(item) -> str:
    legs = PL.draft(item)["legs"]
    n, open_ = sum(1 for g in legs if g["use"]), sum(1 for g in legs if not g["use"])
    return f"{plural(n, 'cylinder')} found" + (f", {open_} not certain" if open_ else "")


class FRESING_OT_platform_setup(bpy.types.Operator):
    """Opens the Set-up window on Platform on cylinders: click the base, click the platform – the three or six cylinders
    between them are found, and the platform gets sliders they follow"""

    bl_idname = "fresing.platform_setup"
    bl_label = "Platform on cylinders"
    bl_options = set()

    new: BoolProperty(default=False, options={"SKIP_SAVE"}, description="Another platform, from step 1")

    @classmethod
    def poll(cls, context):
        return _Op.poll.__func__(cls, context)

    def execute(self, context):
        from . import ops_setup
        s = context.scene.fresing
        if self.new and PL.active(context.scene) is not None:
            s.platforms_index = -1
        ops_setup.set_kind(context.scene, "PLATFORM")
        if self.new:
            ops_setup.go(context.scene, 0)
        if bpy.app.background:
            return {"FINISHED"}
        return bpy.ops.fresing.setup_window(kind="PLATFORM")


class FRESING_OT_platform_pick(_Op, bpy.types.Operator):
    """The part under your last click in the main window is the one the cylinders stand on, or the one they carry. Once both are known the
    cylinders between them are looked for"""

    bl_idname = "fresing.platform_pick"
    bl_label = "Use clicked"

    what: EnumProperty(items=[("base", "The base", "The part the cylinders stand on"),
                              ("plat", "The platform", "The part the cylinders carry")], default="base",
                       options={"SKIP_SAVE"}, description="Which of the two was clicked")

    def work(self, context, scene, item):
        item = PL.pick(scene, item, self.what, the_part(context, self.names))
        return f"{item.name}: {found_words(item)}" if item.base is not None and item.plat is not None else ""


class FRESING_OT_platform_find(_OnOne, bpy.types.Operator):
    """Looks for the cylinders between the base and the platform again. Ticks you changed stay"""

    bl_idname = "fresing.platform_find"
    bl_label = "Find them again"

    def work(self, context, scene, item):
        PL.find(scene, item)
        return f"{item.name}: {found_words(item)}"


class FRESING_OT_platform_leg(_OnOne, bpy.types.Operator):
    """Click the barrel or the rod of a cylinder in the main window, then press this: it joins the list, with its other half
    and the balls it hangs on"""

    bl_idname = "fresing.platform_leg"
    bl_label = "Add clicked"

    def work(self, context, scene, item):
        return f"'{PL.add_leg(scene, item, the_part(context, self.names))}' carries the platform too"


class FRESING_OT_platform_use(_OnOne, bpy.types.Operator):
    """Whether this cylinder carries the platform. Without a tick it is left alone"""

    bl_idname = "fresing.platform_use"
    bl_label = "Carries the platform"

    index: IntProperty(default=0, options={"SKIP_SAVE"}, description="Which cylinder")
    on: BoolProperty(default=True, options={"SKIP_SAVE"}, description="Carries it, or not")

    def work(self, context, scene, item):
        PL.use(item, self.index, self.on)
        return ""


class FRESING_OT_platform_also(_OnOne, bpy.types.Operator):
    """The parts clicked in the main window ride on the platform too"""

    bl_idname = "fresing.platform_also"
    bl_label = "Clicked rides along"

    def work(self, context, scene, item):
        PL.also(scene, item, in_one(context, self.names))
        return ""


class FRESING_OT_platform_not_also(_OnOne, bpy.types.Operator):
    """This part does not ride on the platform"""

    bl_idname = "fresing.platform_not_also"
    bl_label = "Take off the platform"

    uid: StringProperty(default="", options={"SKIP_SAVE"}, description="The part's id")

    def work(self, context, scene, item):
        PL.not_also(item, self.uid)
        return ""


class FRESING_OT_platform_show(_Op, bpy.types.Operator):
    """Selects this in the main window: the platform with its cylinders, or the cylinder of this line"""

    bl_idname = "fresing.platform_show"
    bl_label = "Show in the model"

    parts: StringProperty(default="", options={"SKIP_SAVE"}, description="The parts' ids, separated by ;")

    @classmethod
    def poll(cls, context):
        return super().poll(context) and PL.active(context.scene) is not None

    def work(self, context, scene, item):
        from .ops_flex import _select
        d = PL.draft(item)
        want = self.parts.split(SEP) if self.parts else [u for g in d["legs"] if g["use"] for k in ("b", "r", "s")
                                                         for u in g[k]] + d["move"] + d["also"]
        from . import ball_pick
        if not _select(context, ball_pick.parts_of(PL._objs(scene, want))):
            raise RuntimeError("These parts are hidden or no longer in the model")
        return ""


class FRESING_OT_platform_make(_OnOne, bpy.types.Operator):
    """Gives every cylinder its two balls and the platform its joints. Made before: they are made again, with their names. A
    built animation is taken off: press Build & play again"""

    bl_idname = "fresing.platform_make"
    bl_label = "Set it up"

    def work(self, context, scene, item):
        had = PL.is_made(item)
        item = PL.set_up(scene, item)
        n = len(PL.cylinders_of(scene, item))
        return f"{item.name} is set up {'again ' if had else ''}on {plural(n, 'cylinder')}. Move its sliders"


class FRESING_OT_platform_remove(_Op, bpy.types.Operator):
    """Takes this platform's set-up off: its sliders and the cylinders made for it go, its parts stand as the model has them"""

    bl_idname = "fresing.platform_remove"
    bl_label = "Remove set-up"

    @classmethod
    def poll(cls, context):
        return super().poll(context) and PL.active(context.scene) is not None

    def work(self, context, scene, item):
        name = item.name
        PL.take_off(scene, item)
        return f"The set-up of '{name}' was taken off"


class FRESING_OT_platform_start(_OnOne, bpy.types.Operator):
    """Puts the platform back where the model has it: every slider to 0"""

    bl_idname = "fresing.platform_start"
    bl_label = "Back to start"

    def work(self, context, scene, item):
        PL.back_to_start(scene, item)
        return ""


CLASSES = (FRESING_OT_platform_setup, FRESING_OT_platform_pick, FRESING_OT_platform_find, FRESING_OT_platform_leg,
           FRESING_OT_platform_use, FRESING_OT_platform_also, FRESING_OT_platform_not_also, FRESING_OT_platform_show,
           FRESING_OT_platform_make, FRESING_OT_platform_remove, FRESING_OT_platform_start)
