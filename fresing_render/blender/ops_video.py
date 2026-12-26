"""Operators for the brand kit (6 Animation > Brand kit & logo; task 0018, moved there by 0062)."""

from __future__ import annotations

import time

import bpy
from bpy.props import BoolProperty, EnumProperty, StringProperty

from ..core import brand
from . import longjob, video


class FRESING_OT_brand_save(bpy.types.Operator):
    """Saves this brand kit (logo, colours, font, contact line) in your Brand kits folder under the name above.
    Other projects and colleagues can then load it with 'Load a kit'. An older kit of the same name is replaced"""
    bl_idname = "fresing.brand_save"
    bl_label = "Save kit"
    bl_options = {"REGISTER"}

    @classmethod
    def poll(cls, context):
        return bool(context.scene.fresing.brand_name.strip())

    def execute(self, context):
        s = context.scene.fresing
        if brand.is_shipped(s.brand_name):
            self.report({"ERROR"}, f"'{brand.SHIPPED_NAME}' is the kit that comes with the app and cannot be "
                                   "replaced: type another name for your copy")
            return {"CANCELLED"}
        folder, _shared, problem = video.kit_folder()
        if problem:
            self.report({"ERROR"}, problem)
            return {"CANCELLED"}
        kit = video.kit_from_settings(s)
        source = bpy.path.abspath(s.brand_logo) if s.brand_logo else ""
        try:
            stored = brand.save_kit(folder, kit, source)
        except (ValueError, OSError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        s.brand_logo = brand.logo_path(folder, stored) or s.brand_logo
        self.report({"INFO"}, f"Brand kit '{stored.name}' saved")
        return {"FINISHED"}


class FRESING_OT_brand_load(bpy.types.Operator):
    """Fills in the brand kit from one saved in the library: its logo, colours, font and contact line.
    This project keeps its own copy of the settings"""
    bl_idname = "fresing.brand_load"
    bl_label = "Load a kit"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(options={"HIDDEN"})
    folder: StringProperty(options={"HIDDEN"})

    def execute(self, context):
        folder, _shared, problem = video.kit_folder()
        folder = self.folder or folder
        kit = brand.shipped_kit() if brand.is_shipped(self.name) else brand.load_kit(folder, self.name)
        if kit is None:
            self.report({"ERROR"}, problem or f"Brand kit '{self.name}' cannot be read")
            return {"CANCELLED"}
        video.load_into_settings(context.scene.fresing, folder, kit)
        self.report({"INFO"}, f"Brand kit '{kit.name}' loaded")
        return {"FINISHED"}


class FRESING_OT_brand_delete(bpy.types.Operator):
    """Deletes the kit with the name above from the library (its logo copy too). This project keeps its settings"""
    bl_idname = "fresing.brand_delete"
    bl_label = "Delete from library"
    bl_options = {"REGISTER"}

    @classmethod
    def poll(cls, context):
        folder, _shared, problem = video.kit_folder()
        name = context.scene.fresing.brand_name.strip()
        return bool(name) and not brand.is_shipped(name) and not problem and brand.load_kit(folder, name) is not None

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        folder, _shared, problem = video.kit_folder()
        name = context.scene.fresing.brand_name.strip()
        if brand.is_shipped(name) or problem or not brand.delete_kit(folder, name):
            self.report({"ERROR"}, problem or "Nothing to delete")
            return {"CANCELLED"}
        self.report({"INFO"}, f"Brand kit '{name}' deleted from the library")
        return {"FINISHED"}


class FRESING_OT_brand_auto_colors(bpy.types.Operator):
    """Gives the card and text colour back to the app: it makes the title and end card light or dark by itself so that
    the logo and the words read. Greyed out while you have not chosen a colour"""
    bl_idname = "fresing.brand_auto_colors"
    bl_label = "Pick the card colours for me"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = context.scene.fresing
        s.property_unset("brand_color1")
        s.property_unset("brand_color2")
        s.brand_contact = s.brand_contact          # the same value: the stand in the showroom wears the kit again
        context.area and context.area.tag_redraw()
        return {"FINISHED"}


class FRESING_MT_brand_kits(bpy.types.Menu):
    bl_label = "Load a kit"
    bl_description = ("The Fresing kit that comes with the app and the brand kits in your Brand kits folders (Company, "
                      "Department, Mine). Pick one to fill in the logo, colours, font and contact line")

    def draw(self, context):
        layout = self.layout
        kits = video.all_kits()
        if len(kits) == 1:
            layout.label(text="No kits of your own yet: fill in a kit and press Save kit", icon="INFO")
        for kit, folder, badge in kits:
            op = layout.operator("fresing.brand_load", text=f"{kit.name}  ·  {badge}", icon="BOOKMARKS")
            op.name, op.folder = kit.name, folder


# ---------------------------------------------------------------------------
# task 0513: Quick look (V1) and the question before a long Make (V3)
# ---------------------------------------------------------------------------

def _active_anim(context):
    from . import animation
    return animation.active(context.scene)


QUICK_TICK = 0.25                      # s of pictures between two redraws of the panel (one picture may take longer)


class FRESING_OT_make_quick_look(bpy.types.Operator):
    """Records the 3D view's own drawing of this animation through its camera as an MP4 in the Renders folder: a quick
    look at the motion before the real render, without real light. It says how far it is and how long it takes; Cancel
    or Esc stops it. With 'Only a piece' on, only that piece"""
    bl_idname = "fresing.make_quick_look"
    bl_label = "Quick look"
    # task 0683 (0670 C2): Quick look builds the film first when it is not built (new actions, keys) – its own undo
    # step after that, so Ctrl+Z and Ctrl+Shift+Z land on whole states (a redo onto a freed action crashed)
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    _timer = None
    _window = None
    _job = None
    _gen = None

    @classmethod
    def poll(cls, context):
        from . import quick_look
        if _active_anim(context) is None:
            cls.poll_message_set("Make an animation first in 6 Animation")
            return False
        if quick_look.RUN["job"] is not None:
            cls.poll_message_set("A Quick look runs already: wait for it, or Cancel it first")
            return False
        return True

    def _start(self, context):
        """The job, or None (the reason is said)."""
        from . import queue, quick_look
        s = context.scene.fresing
        a = s.animations.get(self.name) if self.name else _active_anim(context)
        busy = queue.busy_job(context.scene)
        try:
            if a is None:
                raise RuntimeError("Make an animation first in 6 Animation")
            if busy:
                raise RuntimeError(f"The {busy} is running: start the Quick look when it is done (or Cancel it first)")
            return quick_look.Job(context, a)
        except RuntimeError as exc:
            self._say(context, str(exc), "WARNING")
            return None

    def _say(self, context, msg: str, level: str = "INFO") -> None:
        context.scene.fresing.last_message = msg
        self.report({level}, msg)

    def _done(self, context, info: dict) -> set:
        from ..core import quick_look as Q
        context.scene.fresing.last_quick_look = info["path"]
        self._say(context, f"Quick look saved in {info['seconds']:.0f} s ({info['frames']} frames in "
                           f"{Q.LOOKS[info['look']]}" + (", built first" if info["built"] else "") + f"): {info['path']}")
        return {"FINISHED"}

    def execute(self, context):
        """In one go: scripts and tests."""
        job = self._start(context)
        if job is None:
            return {"CANCELLED"}
        try:
            for _ in job.steps():
                pass
        except (RuntimeError, OSError) as exc:
            from ..core import picture_file
            self._say(context, picture_file.refused(exc, "The quick look"), "WARNING")
            return {"FINISHED"} if job.built else {"CANCELLED"}
        return self._done(context, job.result)

    def invoke(self, context, event):
        """A click: a job in steps (task 0852c; before it the app stood still, 21 minutes once)."""
        from . import quick_look
        if bpy.app.background or context.window is None:
            return self.execute(context)
        self._job = self._start(context)
        if self._job is None:
            return {"CANCELLED"}
        self._gen = self._job.steps()
        quick_look.RUN["job"] = self._job
        wm = context.window_manager
        self._window = context.window
        self._timer = wm.event_timer_add(0.01, window=context.window)
        wm.modal_handler_add(self)
        for win in wm.windows:                       # Esc and Ctrl+Z in the other windows (Make, the main one)
            if win != context.window and win.screen is not None:
                with context.temp_override(window=win, screen=win.screen):
                    bpy.ops.fresing.quick_look_keys("INVOKE_DEFAULT")
        _redraw_all(context)
        return {"RUNNING_MODAL"}

    def _stop(self, context) -> None:
        from . import quick_look
        try:
            self._gen.close()                        # puts the frame and the views back, takes the pictures away
        finally:
            quick_look.RUN["job"] = None
            if self._timer is not None:
                context.window_manager.event_timer_remove(self._timer)
                self._timer = None
            for ws in bpy.data.workspaces:
                ws.status_text_set(None)
            _redraw_all(context)

    def modal(self, context, event):
        job = self._job
        if longjob.swallow_undo(self, context, event, "Quick look"):
            return {"RUNNING_MODAL"}
        if job.cancel or (event.type == "ESC" and event.value == "PRESS"):
            self._stop(context)
            self._say(context, "Quick look cancelled: no file was written"
                      + (". The film stays built" if job.built else ""))
            return {"FINISHED"} if job.built else {"CANCELLED"}
        if event.type != "TIMER":
            return {"PASS_THROUGH"}
        t0 = time.perf_counter()
        try:
            while time.perf_counter() - t0 < QUICK_TICK and not job.cancel:
                was = job.text
                next(self._gen)
                if not job.text.startswith("Quick look ") and job.text != was:
                    break                            # a long piece comes next: its words are drawn first
        except StopIteration:
            self._stop(context)
            return self._done(context, job.result)
        except Exception as exc:  # noqa: BLE001 - said in words, never a panel that stays "running"
            self._stop(context)
            if not isinstance(exc, RuntimeError):
                import traceback
                traceback.print_exc()
            from ..core import picture_file              # task 0849: a full disk, in plain words
            self._say(context, str(exc) if isinstance(exc, RuntimeError) else
                      f"Quick look stopped: {picture_file.words(exc)}", "WARNING")
            return {"FINISHED"} if job.built and not job.gone else {"CANCELLED"}
        if context.workspace is not None:
            context.workspace.status_text_set(job.text + "  ·  Esc stops it")
        _redraw_all(context)
        return {"RUNNING_MODAL"}

    def cancel(self, context):
        """Blender ends the job (another project is opened, the window it was started in is closed)."""
        try:
            self._stop(context)
        except Exception:  # noqa: BLE001
            pass


class FRESING_OT_quick_look_keys(bpy.types.Operator):
    """Esc stops the Quick look from this window too, and Ctrl+Z waits until it is done"""
    bl_idname = "fresing.quick_look_keys"
    bl_label = "Quick look keys"
    bl_options = {"INTERNAL"}

    def invoke(self, context, event):
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        from . import quick_look
        job = quick_look.RUN["job"]
        if job is None:
            return {"CANCELLED", "PASS_THROUGH"}
        if longjob.swallow_undo(self, context, event, "Quick look"):
            return {"RUNNING_MODAL"}
        if event.type == "ESC" and event.value == "PRESS":
            job.cancel = True
            return {"RUNNING_MODAL"}
        return {"PASS_THROUGH"}


class FRESING_OT_quick_look_cancel(bpy.types.Operator):
    """Stops the Quick look. No file is written, the last one stays; the 3D view and the frame are as before"""
    bl_idname = "fresing.quick_look_cancel"
    bl_label = "Cancel"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        from . import quick_look
        if quick_look.RUN["job"] is not None:
            quick_look.RUN["job"].cancel = True
        return {"FINISHED"}


class FRESING_OT_quick_look_solid(bpy.types.Operator):
    """Starts this Quick look again in Solid, which is drawn much quicker: the motion, the camera and the timing are
    the same, without the materials. The button keeps Solid until you pick the other look or close the app"""
    bl_idname = "fresing.quick_look_solid"
    bl_label = "Start again in Solid"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        from . import quick_look
        job = quick_look.RUN["job"]
        if job is None or job.look == "SOLID":
            return {"CANCELLED"}
        job.to_solid = True
        quick_look.pick_look("SOLID")
        return {"FINISHED"}


class FRESING_OT_quick_look_look(bpy.types.Operator):
    """Picks what the Quick look draws: plain shapes in their colours, or the materials with a simple light"""
    bl_idname = "fresing.quick_look_look"
    bl_label = "Look of the Quick look"
    bl_options = {"INTERNAL"}

    look: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        if properties.look == "SOLID":
            return ("Quick look draws the plain shapes in their colours: the quickest, and enough for the motion, the "
                    "camera and the timing. Without a graphics card this is picked by itself")
        return ("Quick look draws the materials with a simple light: closer to the real render. Quick with a graphics "
                "card; without one about 6 to 8 times slower than Solid")

    def execute(self, context):
        from ..core import quick_look as Q
        from . import quick_look
        if self.look not in Q.LOOKS:
            return {"CANCELLED"}
        quick_look.pick_look(self.look)
        _redraw_all(context)
        return {"FINISHED"}


class FRESING_OT_eevee_slow(bpy.types.Operator):
    """Fast preview (EEVEE) is not fast on this PC: it has no graphics card, so the processor draws it, slower than
    Draft (measured on a test machine: 22 to 31 s a picture against 14 s). Click to pick Draft"""
    bl_idname = "fresing.eevee_slow"
    bl_label = "Pick Draft"
    bl_options = {"UNDO", "INTERNAL"}

    def execute(self, context):
        a = _active_anim(context)
        if a is None:
            return {"CANCELLED"}
        a.quality = "draft"
        self.report({"INFO"}, "Quality is Draft now")
        return {"FINISHED"}


def _redraw_all(context) -> None:
    """The panels of every window (the progress is shown in the Make window and in the side panel); never the 3D
    drawing itself, which moves with the frame anyway."""
    for win in context.window_manager.windows:
        for area in win.screen.areas if win.screen else ():
            for region in area.regions:
                if area.type != "VIEW_3D" or region.type != "WINDOW":
                    region.tag_redraw()


class FRESING_OT_make_estimate_start(bpy.types.Operator):
    """Starts it as it is, with the time said above"""
    bl_idname = "fresing.make_estimate_start"
    bl_label = "Start"
    bl_options = {"UNDO", "INTERNAL"}

    token: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        from . import estimate
        make = estimate.pending(self.token)
        if make is None:
            self.report({"WARNING"}, "This question is out of date: click the button again")
            return {"CANCELLED"}
        estimate.start(make)
        return {"FINISHED"}


class FRESING_OT_make_estimate_cancel(bpy.types.Operator):
    """Starts nothing: the picture or video stays as it is, and you can change its settings first"""
    bl_idname = "fresing.make_estimate_cancel"
    bl_label = "Cancel"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        return {"CANCELLED"}


class FRESING_OT_make_smaller(bpy.types.Operator):
    """Makes it smaller and asks again with the new time: only a piece of the film (From – to), Draft quality, or
    half the size. The change is kept in the settings, so you can put it back there"""
    bl_idname = "fresing.make_smaller"
    bl_label = "Make it smaller"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    token: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    what: EnumProperty(items=[("PIECE", "Only a piece", ""), ("DRAFT", "Draft", ""), ("HALF", "Half size", "")],
                       default="DRAFT", options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        from . import estimate
        make = estimate.pending(self.token)
        if make is None:
            self.report({"WARNING"}, "This question is out of date: click the button again")
            return {"CANCELLED"}
        words = estimate.smaller(context.scene, make, self.what)
        if words:
            context.scene.fresing.last_message = words
            self.report({"INFO"}, words)
        estimate.start(make, checked=False)          # the time again, with the change
        return {"FINISHED"}


# ---------------------------------------------------------------------------
# task 0514: Short clip for e-mail (V5)
# ---------------------------------------------------------------------------

class FRESING_OT_email_clip(bpy.types.Operator):
    """Makes a 5-second video small enough to send by e-mail (960 × 540, about 4 MB): the model turning once round, or
    the first 5 s of your film, with the brand kit's title card, end card and logo. The camera is fitted so the whole
    model stays in the picture. It says how long it takes first – when that is long, Half size makes it 480 × 270 –
    then renders in the background (7 Render queue)"""
    bl_idname = "fresing.email_clip"
    fr_client_view = "makes a small clip to send – changes nothing in the model"
    bl_label = "Short clip for e-mail"
    bl_options = {"REGISTER", "UNDO"}

    mode: EnumProperty(items=[("ASK", "Ask", ""), ("TURN", "Turn round the model", ""),
                              ("FILM", "Start of my film", "")], default="ASK", options={"SKIP_SAVE", "HIDDEN"})
    checked: BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"})        # its time was said

    @classmethod
    def poll(cls, context):
        if context.scene.fresing.model_count <= 0:
            cls.poll_message_set("Import a model first")
            return False
        return True

    @staticmethod
    def _locked(context) -> bool:
        from . import workspaces
        return workspaces.locked(context.scene)

    def _mode(self, context) -> str:
        from . import email_clip
        if self.mode != "ASK":
            return self.mode
        return "FILM" if email_clip.film_of(context.scene) is not None else "TURN"

    def invoke(self, context, event):
        from ..core import email_clip as EC
        from . import email_clip, estimate
        if self.mode == "ASK" and email_clip.film_of(context.scene) is not None:
            def draw(menu, _context):                    # one question: turn round, or the start of the film
                layout = menu.layout
                layout.operator_context = "INVOKE_DEFAULT"
                for key, icon in ((EC.TURN, "FILE_REFRESH"), (EC.FILM, "SEQUENCE")):
                    op = layout.operator(self.bl_idname, text=EC.MODE_WORDS[key], icon=icon)
                    op.mode = key
            context.window_manager.popup_menu(draw, title=EC.QUESTION, icon="URL")
            return {"CANCELLED"}
        mode = self._mode(context)
        if self._locked(context) and mode == EC.FILM:
            self.report({"WARNING"}, email_clip.LOCKED_FILM)
            return {"CANCELLED"}
        # task 0551e: the time first – nothing is made, changed or taken off before the answer (a cancel at
        # the question leaves the project as it was; the estimate needs no animation: ``estimate.email_seconds``)
        make = estimate.Make("EMAIL", self.bl_idname, {"mode": mode})
        if not estimate.before(self, context, make):
            return {"CANCELLED"}
        try:
            info = email_clip.make(context.scene, mode, keep_build=self._locked(context))
        except RuntimeError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return self._queue(context, info)

    def execute(self, context):
        from . import email_clip
        try:
            info = email_clip.make(context.scene, self._mode(context), keep_build=self._locked(context))
        except RuntimeError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return self._queue(context, info)

    def _queue(self, context, info):
        from . import email_clip, estimate, queue, turntable
        scene = context.scene
        s = scene.fresing
        a = info["animation"]
        s.rendered_once = True
        took = estimate.said(self.bl_idname)
        if any(j.animation == a.name and j.status in ("WAITING", "RUNNING") for j in s.queue):
            self.report({"WARNING"}, "An e-mail clip is already in the queue: wait for it, or remove it in "
                                     "7 Render queue")
            return {"CANCELLED"}
        turntable.drop_unfinished_jobs(scene, a)
        job_id = queue.add_job(scene, "ANIMATION", animation=a.name).job_id
        msg = email_clip.summary(info) + (f" – {took}" if took else "")
        if queue.is_running(scene) or bpy.app.background:
            if queue.is_running(scene):
                msg += ". It starts when you press Start queue (another render is running)"
        else:
            try:
                queue.start(context, only={job_id} if queue.delay_pending() else None)
            except (RuntimeError, OSError) as exc:
                for i in reversed(range(len(s.queue))):
                    if s.queue[i].job_id == job_id:
                        s.queue.remove(i)
                self.report({"ERROR"}, str(exc))
                return {"CANCELLED"}
        s.last_message = msg
        self.report({"INFO"}, msg)
        return {"FINISHED"}


CLASSES = (FRESING_OT_brand_save, FRESING_OT_brand_load, FRESING_OT_brand_delete, FRESING_OT_brand_auto_colors,
           FRESING_MT_brand_kits, FRESING_OT_make_quick_look, FRESING_OT_quick_look_keys, FRESING_OT_quick_look_cancel,
           FRESING_OT_quick_look_solid, FRESING_OT_quick_look_look, FRESING_OT_eevee_slow, FRESING_OT_make_estimate_start, FRESING_OT_make_estimate_cancel,
           FRESING_OT_make_smaller, FRESING_OT_email_clip)
