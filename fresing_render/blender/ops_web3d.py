"""Operators of 5 Scene & Render > Web 3D model (task 0099)."""

from __future__ import annotations

import os
import time

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, StringProperty

from ..core import picture_file
from . import longjob
from . import web3d, web3d_env
from . import travel_check                 # task 0512

TICK = 0.1                     # s of work between two redraws of the panel


def _redraw(context) -> None:
    wm = getattr(context, "window_manager", None)
    for win in getattr(wm, "windows", []) or []:
        for area in win.screen.areas:
            area.tag_redraw()


def _done(scene, out: dict) -> tuple[set, str]:
    """(the report's kind, the line). A copy that failed is said in the window and stays in the panel (task 0849)."""
    from ..core import customer as outputs
    send = out.get("send") or out.get("html") or out["path"]       # task 0516: the one file to send, where it went
    msg = "Web 3D model saved" + outputs.saved_words(send)[len("Saved"):] + f" ({out['text']})"
    from . import locations
    also, failed = locations.also_words(scene, [out.get(k, "") for k in ("html", "zip")])      # task 0272
    if also:
        msg += f"; {also}"
    web3d.remember(scene, dict(out, text=f"{out['text']} · {also}") if failed else out)
    scene.fresing.last_message = msg
    return {"WARNING"} if failed or out.get("kept_zip") else {"INFO"}, msg


class FRESING_OT_web3d_export(bpy.types.Operator):
    """Saves the machine as it is shown now as a page (.html) that shows it in any web browser: drag to turn, scroll
    to zoom. The page is ONE file with the model inside – send it, it opens by double-click. It goes to the project's
    "for the customer" folder; the 3D file (.glb) stays in Renders as a working file. Above 100 MB a .zip of the page
    is made too: send that one"""

    bl_idname = "fresing.web3d_export"
    fr_try_gate = "writes the model out to a file"  # task 0777
    fr_form = "popup"                 # a question before the file browser: bake the shadows anyway
    bl_label = "Export web 3D model"
    bl_options = {"REGISTER"}

    filepath: StringProperty(subtype="FILE_PATH", options={"SKIP_SAVE"})
    filter_glob: StringProperty(default="*.html", options={"HIDDEN", "SKIP_SAVE"})   # task 0516: the page is the file
    check_existing: BoolProperty(default=True, options={"HIDDEN", "SKIP_SAVE"})   # task 0450: asks before overwriting
    modal_run: BoolProperty(default=False, options={"HIDDEN", "SKIP_SAVE"})
    asked: BoolProperty(default=False, options={"HIDDEN", "SKIP_SAVE"})
    asking: BoolProperty(default=False, options={"HIDDEN", "SKIP_SAVE"})
    travel: StringProperty(options={"HIDDEN", "SKIP_SAVE"})       # task 0512: the travel check's answer
    # task 0742: a light bake estimated over ~2 min asks once – bake it, or Live only for this export
    long_answer: EnumProperty(
        name="Light for this export", default="BAKE", options={"SKIP_SAVE"},
        description="What this export does with the long light bake. The project's Light setting does not change",
        items=[("BAKE", "Export with baked light", "Bake the light as set (Soft light baked, sun live is the "
                                                     "standard): the nicest page, but the bake takes a while"),
               ("LIVE", "Live only for this export", "No bake this time: the page lights the parts itself – quick, "
                                                     "smallest file. Light stays as it is for the next export")])
    long_seconds: FloatProperty(default=0.0, options={"HIDDEN", "SKIP_SAVE"})
    live_once: BoolProperty(default=False, options={"HIDDEN", "SKIP_SAVE"})


    _timer = None
    _gen = None
    _job = None
    _travel = None

    @classmethod
    def poll(cls, context):
        return context.scene is not None and not web3d.runtime(context.scene).get("running")

    @classmethod
    def description(cls, context, props):
        why = web3d.can_export(context.scene) if context is not None and context.scene is not None else ""
        doc = " ".join(cls.__doc__.split())
        return doc + (f". Now: {why}" if why else "")

    def invoke(self, context, event):
        why = web3d.can_export(context.scene)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        if travel_check.ask(context, "page", self):          # task 0512: an asset that may not travel – ask first
            return {"CANCELLED"}
        if not self.asked:                       # task 0107 / 0742: one ask at most – moving shadows, a long bake
            moving = web3d.needs_light_question(context.scene)
            w = web3d.settings(context.scene)
            from . import web3d_around               # task 0852n: as this PC's last bake went, when there was one
            secs = web3d_around.bake_seconds(web3d.light_estimate(context.scene)) if w.light != "LIVE" else 0.0
            if moving or web3d.long_bake(secs):
                self.asking = True
                self.long_seconds = secs if web3d.long_bake(secs) else 0.0
                if moving and not self.long_seconds:
                    return context.window_manager.invoke_props_dialog(self, title="Baked shadows will not move",
                                                                      confirm_text="Bake them anyway")
                return context.window_manager.invoke_props_dialog(self, title="The light bake takes a while",
                                                                  confirm_text="Export", width=380)
        self.modal_run = True
        self.filepath = web3d.start_path(context.scene)                  # task 0516: the page, in the customer folder
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def draw(self, context):
        if self.asking:
            col = self.layout.column(align=True)
            if web3d.needs_light_question(context.scene):
                col.label(text="Everything baked puts the sun's shadows into the file.")
                col.label(text="The animation or the vessel motion moves the parts,")
                col.label(text="but their baked shadows stay where they are.")
                col.label(text="Soft light baked, sun live keeps the sun's shadows moving.")
            if self.long_seconds:                        # task 0742: the long bake's ask
                from . import lightbake
                if web3d.needs_light_question(context.scene):
                    col.separator()
                from . import web3d_around
                est = web3d.light_estimate(context.scene)
                known = web3d_around.light_time(context.scene, est)[2]
                words = lightbake.duration(self.long_seconds) if known else web3d_around.words(est)
                col.label(text=f"The light bake takes {words} on this PC.", icon="TIME")
                self.layout.prop(self, "long_answer", expand=True)

    def execute(self, context):
        context.scene.fresing.rendered_once = True       # task 0062: the What's next card is done
        if self.asking:                                  # the answer to the question: go on
            self.asking = False
            bpy.ops.fresing.web3d_export("INVOKE_DEFAULT", asked=True, travel=self.travel,
                                         live_once=bool(self.long_seconds) and self.long_answer == "LIVE")
            return {"FINISHED"}
        scene = context.scene
        why = web3d.can_export(scene)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        w = web3d.settings(scene)
        page = self.filepath or web3d.default_page_path(scene)
        if page.lower().endswith(".glb"):                # a .glb named (scripts, tests): both side by side, as before
            path, page = page, ""
        else:
            path = web3d.glb_for_page(scene, page)      # task 0516: the .glb is a working file (Renders)
        self._travel = travel_check.apply(scene, "page", self.travel)     # task 0512: put back in _stop / below
        self._job = web3d.Job(scene, path, size=int(w.texture_size), hide_names=w.hide_names, page_path=page,
                              animation=web3d.include_animation(scene), compress=None if w.compress else False,
                              surroundings=self._travel.surroundings(web3d_env.choice(scene)),
                              light="LIVE" if self.live_once else w.light,      # task 0742: Live only, once
                              light_quality=w.light_quality,
                              light_texels=w.light_texels, marine_detail=w.marine_detail,
                              faces=w.measure_faces, view_names=w.view_names, film_captions=w.film_captions,
                              film_labels=w.film_labels, film_cards=w.film_cards,
                              lead_motions=w.lead_sliders)
        self._job.attended = bool(self.modal_run)        # task 0742: the window asked (or had nothing to ask)
        if not self.modal_run or context.window is None:
            try:
                out = self._job.run()
            except Exception as exc:  # noqa: BLE001 - say what went wrong
                self.report({"ERROR"}, f"The web 3D model could not be saved: {picture_file.words(exc)}")
                return {"CANCELLED"}
            finally:
                self._travel.restore()
            self.report(*_done(scene, out))
            return {"FINISHED"}
        self._gen = self._job.steps()
        rt = web3d.runtime(scene)
        rt.update(running=True, cancel=False, progress=0.0, text="Starting")
        wm = context.window_manager
        self._timer = wm.event_timer_add(0.01, window=context.window)
        wm.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _stop(self, context) -> None:
        if self._travel is not None:
            self._travel.restore()
        rt = web3d.runtime(context.scene)
        rt["running"] = False
        rt.pop("progress", None)
        if self._timer is not None:
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None
        _redraw(context)

    def modal(self, context, event):
        rt = web3d.runtime(context.scene)
        if longjob.swallow_undo(self, context, event, "web 3D export"):   # bug hunt 0118 row 13
            return {"RUNNING_MODAL"}
        if event.type == "ESC" or rt.get("cancel"):
            self._gen.close()
            self._stop(context)
            context.scene.fresing.last_message = "The web 3D export was cancelled: no file was written"
            self.report({"INFO"}, "Web 3D export cancelled")
            return {"CANCELLED"}
        if event.type != "TIMER":
            return {"PASS_THROUGH"}
        t0 = time.perf_counter()
        try:
            while time.perf_counter() - t0 < TICK:
                rt["progress"] = next(self._gen)
                rt["text"] = self._job.text
        except StopIteration:
            self._stop(context)
            try:
                out = self._job.finish()
            except Exception as exc:  # noqa: BLE001 - say what went wrong
                self.report({"ERROR"}, f"The web 3D model could not be written: {picture_file.words(exc)}")
                return {"CANCELLED"}
            self.report(*_done(context.scene, out))
            return {"FINISHED"}
        except Exception as exc:  # noqa: BLE001 - never leave the panel "running"
            self._gen.close()
            self._stop(context)
            self.report({"ERROR"}, f"The web 3D export failed: {picture_file.words(exc)}")
            return {"CANCELLED"}
        _redraw(context)
        return {"RUNNING_MODAL"}


class FRESING_OT_web3d_cancel(bpy.types.Operator):
    """Stops the web 3D export. No file is written; the project does not change"""

    bl_idname = "fresing.web3d_cancel"
    bl_label = "Cancel"

    def execute(self, context):
        web3d.runtime(context.scene)["cancel"] = True
        return {"FINISHED"}


class FRESING_OT_web3d_build(bpy.types.Operator):
    """Builds the active animation (Build & play) so the page can have its Film and its motion. It runs in the main
    window, also when pressed in the Make window. Then tick Animation"""

    bl_idname = "fresing.web3d_build"
    bl_label = "Build & play first"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):                # task 0454 (0457 row 6): the Make window's button did nothing
        from . import animation, ops_setup
        scene = context.scene
        if animation.active(scene) is None:
            msg = "Nothing to build: make an animation first in 6 Animation"
            scene.fresing.last_message = msg
            self.report({"WARNING"}, msg)
            return {"CANCELLED"}
        win, area, region = ops_setup.main_view(context)
        override = {"window": win, "screen": win.screen, "area": area, "region": region} if win is not None else {}
        try:
            with context.temp_override(**override):
                res = bpy.ops.fresing.anim_build("EXEC_DEFAULT", not bpy.app.background and win is not None, play=False)
        except RuntimeError as exc:
            msg = f"Build did not work: {str(exc).strip() or 'see 6 Animation'}"
            scene.fresing.last_message = msg
            self.report({"WARNING"}, msg)
            return {"CANCELLED"}
        _redraw(context)
        return {"FINISHED"} if "FINISHED" in res else {"CANCELLED"}


class FRESING_OT_web3d_env_from_project(bpy.types.Operator):
    """Sets the ticks of Surroundings on the page back to what the project has now: its sea, vessel motion, sky
    and sun. Only this export's settings change, not the project"""

    bl_idname = "fresing.web3d_env_from_project"
    bl_label = "Take from the project"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        web3d_env.fill_from_project(context.scene)
        return {"FINISHED"}


class FRESING_OT_web3d_view(bpy.types.Operator):
    """Ticks or unticks this camera as a saved view on the page: the visitor gets a button (or a name in the list)
    that flies to it. Cameras the app makes for its own work (the video's Animation camera, the product video's, the
    turntable's) start unticked"""

    bl_idname = "fresing.web3d_view"
    bl_label = "View on the page"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    every: BoolProperty(default=False, options={"HIDDEN", "SKIP_SAVE"})
    on: BoolProperty(default=True, options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def description(cls, context, props):
        if props.every:
            return ("Ticks every camera of the project: each becomes a saved view on the page" if props.on else
                    "Unticks every camera: the page gets no saved views (the visitor still turns and zooms)")
        return " ".join(cls.__doc__.split())

    def execute(self, context):
        scene = context.scene
        if self.every:
            for ob in web3d.all_cameras(scene):
                web3d.set_on_page(ob, self.on)
        else:
            ob = bpy.data.objects.get(self.name)
            if ob is None or ob.type != "CAMERA":
                self.report({"WARNING"}, f"No camera called {self.name}")
                return {"CANCELLED"}
            web3d.set_on_page(ob, not web3d.on_page(ob))
        _redraw(context)
        return {"FINISHED"}


CLASSES = (FRESING_OT_web3d_export, FRESING_OT_web3d_cancel, FRESING_OT_web3d_build, FRESING_OT_web3d_env_from_project,
           FRESING_OT_web3d_view)
