"""The sea's buttons (task 0402): back to the type's values, save the sea as a preset, use a preset. Task 0404: Make /
Cancel / Delete the fine sea (``sea_detail``)."""

from __future__ import annotations

import os
import time

import bpy
from bpy.props import EnumProperty, StringProperty

from . import locations, sea_detail, sea_settings


def _redraw(context) -> None:
    screen = getattr(context, "screen", None)
    for area in (screen.areas if screen else []):
        if area.type == "VIEW_3D":
            area.tag_redraw()


class FRESING_OT_sea_reset(bpy.types.Operator):
    """Puts the ocean type's own numbers back: every change you made to the waves, the swell, the current, the
    depth and the clarity is undone (Ctrl+Z brings them back)"""

    bl_idname = "fresing.sea_reset"
    bl_label = "Back to the type"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and context.scene.fresing.sea.type != "CUSTOM"

    def execute(self, context):
        sea_settings.reset(context.scene, context)
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_sea_preset_load(bpy.types.Operator):
    """Uses a sea you saved (a Sea preset): its ocean type and every number of it. Presets of your company or
    department show here too (Fresing Settings > Locations > Sea presets)"""

    bl_idname = "fresing.sea_preset_load"
    bl_label = "Use sea preset"
    bl_options = {"REGISTER", "UNDO"}

    path: StringProperty(name="Preset", subtype="FILE_PATH", options={"SKIP_SAVE"},
                         description="The sea preset file (.frsea) to use")

    def execute(self, context):
        if not self.path or not os.path.isfile(self.path):
            self.report({"ERROR"}, "That sea preset is not there any more")
            return {"CANCELLED"}
        from ..core import sea_types
        try:
            notes = sea_settings.load_preset(context.scene, self.path, context)
        except (OSError, sea_types.PresetError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        name = os.path.splitext(os.path.basename(self.path))[0]
        self.report({"WARNING"} if notes else {"INFO"},
                    f"Sea preset '{name}' used" + (": " + "; ".join(notes) if notes else ""))
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_sea_preset_save(bpy.types.Operator):
    """Saves this sea – its ocean type and every number – as a preset you can use in any project. Saved in your Sea
    presets folder (Fresing Settings > Locations), or a company or department folder you may write to"""

    bl_idname = "fresing.sea_preset_save"
    fr_form = "window"
    bl_label = "Save as my sea preset"
    bl_options = {"REGISTER"}

    name: StringProperty(name="Name", description="The preset's name, e.g. 'Our site in winter'")
    where: EnumProperty(name="Save in", items=locations.where_items(sea_settings.KIND),
                        description="The folder the preset goes into: your own folders first, then the company's or "
                                    "department's folders you may write to (Fresing Settings > Locations)")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and context.scene.fresing.sea.type != "CUSTOM"

    def invoke(self, context, event):
        names = {n for _k, n, _p, _l in sea_settings.presets()}
        base = sea_settings.title(context.scene).replace(" (changed)", "")
        name, i = f"My {base.lower()}" if base else "My sea", 2
        first = name
        while name in names:
            name = f"{first} {i}"
            i += 1
        self.name = name
        from . import form_window
        return form_window.open(self, context, width=420, height=200, title="Save as my sea preset", confirm="Save",
                                icon="FILE_TICK")

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "name")
        if len(locations.save_choices(sea_settings.KIND)) > 1:
            layout.prop(self, "where")
        else:
            folder = locations.save_folder(sea_settings.KIND, make=False)
            layout.label(text=f"Saved in {folder}" if folder else locations.no_folder_text(sea_settings.KIND))

    def execute(self, context):
        try:
            path = sea_settings.save_preset(context.scene, self.name, where=locations.where_value(self.where))
        except (OSError, ValueError) as exc:
            self.report({"ERROR"}, str(exc) or exc.__class__.__name__)
            return {"CANCELLED"}
        self.report({"INFO"}, f"Sea preset saved: {path}")
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_sea_fine_make(bpy.types.Operator):
    """Makes the fine sea for this shot: real short waves and white water from the squeezed water, worked out once
    and kept in the app's cache folder (not in the project). It first says how big it gets and how long it takes;
    you can keep working meanwhile, and Cancel stops it. Until it is made the sea is drawn as Low"""

    bl_idname = "fresing.sea_fine_make"
    bl_label = "Make the fine sea"
    bl_options = {"REGISTER", "UNDO"}

    _timer = None
    _gen = None

    @classmethod
    def poll(cls, context):
        scene = context.scene
        if scene is None or sea_detail.running():
            return False
        if sea_detail.plan_of(scene) is None:
            cls.poll_message_set("Pick Quality Medium or High under Sea > More first (a sea with short waves)")
            return False
        return True

    def execute(self, context):
        if not bpy.app.background and context.window is not None:
            return self._start(context)                # (after the question: a job you can keep working beside)
        info = sea_detail.bake_now(context.scene)
        sea_detail.check(context.scene)
        if info:
            self.report({"INFO"}, f"Fine sea made in {info.get('seconds', 0):.0f} s "
                                  f"({info.get('bytes', 0) / 1e6:,.0f} MB)")
        return {"FINISHED"}

    def invoke(self, context, event):
        p = sea_detail.plan_of(context.scene)
        if p is None:
            return {"CANCELLED"}
        mb, secs = sea_detail.D.estimate(p)
        return context.window_manager.invoke_confirm(
            self, event, title="Make the fine sea?",
            message=(f"It takes about {sea_detail._secs(secs)} and about {mb:,.0f} MB in the app's cache folder "
                     f"(not in the project). You can keep working meanwhile."),
            confirm_text="Make it", icon="INFO")

    def _start(self, context):
        scene = context.scene
        p = sea_detail.plan_of(scene)
        self._notes = []
        self._gen = sea_detail.steps(scene, p, notes=self._notes)
        sea_detail._STATE.update(running=True, cancel=False, progress=0.0, scene=scene.name, key=p.key)
        wm = context.window_manager
        self._timer = wm.event_timer_add(0.01, window=context.window)
        wm.modal_handler_add(self)
        self._status(context)
        return {"RUNNING_MODAL"}

    def _status(self, context, text=None) -> None:
        try:
            context.workspace.status_text_set(
                text if text is not None else
                f"Making the fine sea: {100.0 * sea_detail.progress():.0f} % – Cancel to stop it")
        except Exception:                              # noqa: BLE001 - (no workspace: no status line)
            pass

    def _stop(self, context) -> None:
        sea_detail.reset()
        if self._timer is not None:
            try:
                context.window_manager.event_timer_remove(self._timer)
            except Exception:                          # noqa: BLE001 - (the window went with another project)
                pass
            self._timer = None
        try:
            context.workspace.status_text_set(None)
        except Exception:                              # noqa: BLE001
            pass
        _redraw(context)

    def cancel(self, context):
        """Task 0702 (review 0666 C 9): Blender ends the job without a word when another project is opened – the
        half-made fine sea is thrown away and Make can be pressed again (else it stayed greyed until a restart)."""
        if self._gen is not None:
            self._gen.close()                          # (the half-made folder is deleted)
            self._gen = None
        self._stop(context)

    def modal(self, context, event):
        from . import longjob
        if longjob.swallow_undo(self, context, event, "fine sea"):
            return {"RUNNING_MODAL"}
        if sea_detail._STATE["cancel"] or event.type == "ESC":
            self._gen.close()                          # (the half-made folder is deleted)
            self._stop(context)
            self.report({"WARNING"}, "The fine sea was not made (stopped)")
            return {"CANCELLED"}
        if event.type != "TIMER":
            return {"PASS_THROUGH"}
        t0 = time.perf_counter()
        try:
            while time.perf_counter() - t0 < sea_detail.TICK:
                sea_detail._STATE["progress"] = next(self._gen)
        except StopIteration:
            self._stop(context)
            sea_detail.check(context.scene)
            info = self._notes[0] if self._notes else {}
            self.report({"INFO"}, f"Fine sea made in {info.get('seconds', 0):.0f} s "
                                  f"({info.get('bytes', 0) / 1e6:,.0f} MB)")
            return {"FINISHED"}
        except Exception as exc:                       # noqa: BLE001 - a full disk, a folder that cannot be written
            self._stop(context)
            self.report({"ERROR"}, f"The fine sea could not be made: {exc}")
            return {"CANCELLED"}
        self._status(context)
        _redraw(context)
        return {"RUNNING_MODAL"}


class FRESING_OT_sea_fine_cancel(bpy.types.Operator):
    """Stops making the fine sea: what was made so far is thrown away and the sea stays as it was"""

    bl_idname = "fresing.sea_fine_cancel"
    bl_label = "Cancel"
    bl_options = {"REGISTER"}

    @classmethod
    def poll(cls, context):
        return sea_detail.running()

    def execute(self, context):
        sea_detail._STATE["cancel"] = True
        return {"FINISHED"}


class FRESING_OT_sea_fine_delete(bpy.types.Operator):
    """Deletes this project's fine seas from the app's cache folder (every shot's): the sea is drawn as Low again
    until you make it again. The project itself does not change. A copy saved under another name that uses the same
    fine seas keeps them"""

    bl_idname = "fresing.sea_fine_delete"
    bl_label = "Delete"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return (context.scene is not None and not sea_detail.running()
                and bool(context.scene.fresing.sea.bake_project) and sea_detail.project_size(context.scene) > 0)

    def execute(self, context):
        others = sea_detail.other_users(context.scene)
        n = sea_detail.remove(context.scene)
        sea_detail.check(context.scene)
        if others:                                     # task 0702: a copy of this project still uses it
            self.report({"INFO"}, f"This project no longer uses its fine sea; it is kept for "
                                  f"{os.path.basename(others[0])}, which uses it too")
        else:
            self.report({"INFO"}, f"Fine sea deleted ({n / 1e6:,.0f} MB freed)")
        _redraw(context)
        return {"FINISHED"}


CLASSES = (FRESING_OT_sea_reset, FRESING_OT_sea_preset_load, FRESING_OT_sea_preset_save,
           FRESING_OT_sea_fine_make, FRESING_OT_sea_fine_cancel, FRESING_OT_sea_fine_delete)
