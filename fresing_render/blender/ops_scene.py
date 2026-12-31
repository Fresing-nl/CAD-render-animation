"""Operators of panel 5 Scene & Render added by task 0017: light looks, the sharp spot, the
turntable video. (Background, camera and render buttons of earlier versions: ops_main.py.)"""

from __future__ import annotations

import math

import bpy
from bpy.props import BoolProperty, EnumProperty

from ..core import studio
from ..core import surroundings as env
from . import build, cameras, hover, turntable, view_colours, world


def _redraw(context) -> None:
    for area in getattr(context.screen, "areas", []) if context.screen else []:
        area.tag_redraw()


class FRESING_OT_light_look(bpy.types.Operator):
    """Sets light, background and floor to a ready-made look in one click. Fine-tune it below
    (Turn light, Brightness, colour)"""

    bl_idname = "fresing.light_look"
    fr_client_view = "the light and background are the Client view's own looks"
    bl_label = "Light look"
    bl_options = {"REGISTER", "UNDO"}

    look: EnumProperty(items=[(k, v[0], v[2]) for k, v in studio.LOOKS.items()], default="PRODUCT",
                       options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        return studio.LOOKS.get(properties.look, ("", "", cls.__doc__))[2]

    def execute(self, context):
        scene = context.scene
        s = scene.fresing
        values = studio.look_settings(self.look, s.background, env.SEA_KINDS)
        live = s.live_update
        s.live_update = False                    # one rebuild, not one per setting
        try:
            for k, v in values.items():
                # task 0834f: the same background set again would count as a click on it (the outdoor Look)
                if k != "background" or s.background != v:
                    setattr(s, k, v)
        finally:
            s.live_update = live
        view_colours.by_the_app(s)
        world.apply(scene, s)
        s.last_message = f"Light look: {studio.LOOKS[self.look][0]}"
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_focus_pick(bpy.types.Operator):
    """Click the spot on the machine that should be sharp; what is far in front of or behind it gets
    blurred. In pictures the spot moves with its part. Esc cancels"""

    bl_idname = "fresing.focus_pick"
    fr_with_try = "looks or selects only – nothing of the project changes"  # task 0777
    bl_label = "Pick the sharp spot"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return cameras.can_blur(context.scene.camera)

    def invoke(self, context, event):
        if context.area is None or context.area.type != "VIEW_3D":
            self.report({"WARNING"}, "Use this from the 3D view")
            return {"CANCELLED"}
        cam = context.scene.camera
        if cam is not None and cam.get("fr_anim_camera"):
            self.report({"WARNING"}, "This is the animation's own camera: pick one of your cameras above first")
            return {"CANCELLED"}
        context.window.cursor_modal_set("EYEDROPPER")
        hover.start(context, self, "Click the spot on the machine that should be sharp.  Esc / right-click: cancel.  "
                                   "Middle mouse / scroll: move the view", point=True,
                    note=lambda ob, name, *_a: f"Sharp spot here – {name}")
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _end(self, context):
        hover.end(self, context)
        context.window.cursor_modal_restore()
        context.workspace.status_text_set(None)

    def modal(self, context, event):
        from .ops_motion import over_panel
        hover.on_event(self, context, event)
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            self._end(context)
            return {"CANCELLED"}
        if event.type != "LEFTMOUSE" or event.value != "PRESS" or over_panel(context, event):
            return {"PASS_THROUGH"}
        res = hover.pick(context, event)
        if res is None or res[0].get(build.PROP_KIND) != "part":
            hover.prompt(context, "Missed the machine: click a part. Esc: cancel")
            return {"RUNNING_MODAL"}
        ob, _index, loc, _normal = res
        self._end(context)
        scene = context.scene
        cameras.set_focus(scene.camera, scene, ob, loc)
        msg = f"Sharp at '{cameras.focus_label(scene.camera)}' ({scene.camera.data.dof.focus_distance:.2f} m " \
              f"from '{scene.camera.name}')"
        scene.fresing.last_message = msg
        self.report({"INFO"}, msg)
        _redraw(context)
        return {"FINISHED"}

    def execute(self, context):              # scripts and tests: the middle of the machine
        scene = context.scene
        if not cameras.can_blur(scene.camera):
            return {"CANCELLED"}
        mid = cameras._model_middle(scene)
        cameras.set_focus(scene.camera, scene, None, mid)
        return {"FINISHED"}


class FRESING_OT_focus_clear(bpy.types.Operator):
    """Makes the middle of the machine the sharp spot again (instead of the spot you clicked)"""

    bl_idname = "fresing.focus_clear"
    fr_with_try = "looks or selects only – nothing of the project changes"  # task 0777
    bl_label = "Sharp in the middle"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        cam = context.scene.camera
        if cameras.focus_marker(cam) is None:
            return {"CANCELLED"}
        cameras.clear_focus(cam, context.scene)
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_env_simple(bpy.types.Operator):
    """Builds the surroundings with fewer things around the machine (Detail: Simple): renders
    faster, which counts in a video with hundreds of frames"""

    bl_idname = "fresing.env_simple"
    bl_label = "Use Simple (faster)"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        context.scene.fresing.env_detail = "SIMPLE"
        return {"FINISHED"}


class FRESING_OT_turntable(bpy.types.Operator):
    """Makes a video of the camera going once round the machine and renders it in the background
    (7 Render queue). The machine looks as it does now. Click it again after changing the machine, or
    the size, shape or frame rate in 6 Animation, 'Turntable'"""

    bl_idname = "fresing.turntable"
    fr_client_view = "renders a picture or a video – changes nothing in the model"
    bl_label = "Make turntable video"
    bl_options = {"REGISTER", "UNDO"}

    checked: BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"})     # task 0513: its time was said

    @classmethod
    def poll(cls, context):
        from . import surroundings_first as SF        # task 0746: made of the machine (not the doors / cranes)
        return SF.machine_count(context.scene) > 0

    def invoke(self, context, event):
        from . import estimate                       # task 0513 (V3): about N min on this PC; over ~1 h it asks
        if turntable.is_turntable_running(context.scene):
            return self.execute(context)  # same refusal before timing or offering smaller settings
        if not estimate.before(self, context, estimate.Make("TURNTABLE", self.bl_idname)):
            return {"CANCELLED"}
        return self.execute(context)

    def execute(self, context):
        from . import estimate, queue
        scene = context.scene
        s = scene.fresing
        if turntable.is_turntable_running(scene):
            self.report({"WARNING"}, "A turntable video is already in the queue: wait for it, or remove it in "
                                     "7 Render queue")
            return {"CANCELLED"}
        took = estimate.said(self.bl_idname)
        info = turntable.make(scene)
        s.rendered_once = True
        a = info["animation"]
        turntable.drop_unfinished_jobs(scene, a)     # else Start queue would render an old one again
        job_id = queue.add_job(scene, "ANIMATION", animation=a.name).job_id
        msg = (f"Turntable video in 7 Render queue: {info['seconds']:.0f} s, {info['frames']} frames, "
               f"{info['size'].width} × {info['size'].height}" + (f" – {took}" if took else ""))
        note = turntable.slow_note(s)
        # task 0698 (0665 #9): a turn above the workshop's roof says so
        shell = cameras.blocked_words(scene, cameras.orbit_positions(scene, info["camera"], 2 * math.pi, 12))
        if shell:
            note = f"{note}. {shell}" if note else shell
        if queue.is_running(scene):
            msg += ". It starts when you press Start queue (another render is running)"
        else:
            try:                             # a delayed start keeps the other jobs for later (0068 row 5)
                queue.start(context, only={job_id} if queue.delay_pending() else None)
            except (RuntimeError, OSError) as exc:
                for i in reversed(range(len(s.queue))):     # nothing started: no job left waiting
                    if s.queue[i].job_id == job_id:
                        s.queue.remove(i)
                self.report({"ERROR"}, str(exc))
                return {"CANCELLED"}
        s.last_message = msg
        self.report({"WARNING"} if note else {"INFO"}, msg + (f". {note}" if note else ""))
        _redraw(context)
        return {"FINISHED"}


LOCKED_PRODUCT = ("There is no product video in this project yet: it is made in the full app (Make a product video), "
                  "then its Time test works here too")


class FRESING_OT_output_time_test(bpy.types.Operator):
    """Renders 2 frames of this video with the quality and size it will have (only this job starts, other waiting jobs
    stay waiting), then shows how long the whole video will take. The turntable's animation is made first; the product
    video is tested as it is"""

    bl_idname = "fresing.output_time_test"
    fr_client_view = ("renders 2 frames – the Product video is tested as it is, never made (tasks 0698, 0851b)")
    bl_label = "Time test"
    bl_options = {"REGISTER", "UNDO"}

    output: EnumProperty(items=[("TURNTABLE", "Turntable video", ""), ("PRODUCT", "Product video", "")],
                         default="TURNTABLE", options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        if properties.output == "PRODUCT":
            return ("Renders 2 frames of the product video as it is, with its quality and size, then shows how long "
                    "the whole video will take. Your active animation stays the same")
        return ("Renders 2 frames of the turntable video with the length, quality and size set here, then shows how "
                "long the whole video will take. The turntable is made first, as Make turntable video does")

    @classmethod
    def poll(cls, context):
        from . import surroundings_first as SF        # task 0746: made of the machine (not the doors / cranes)
        return SF.machine_count(context.scene) > 0

    def execute(self, context):
        from . import product_video
        scene = context.scene
        if self.output == "PRODUCT":
            a = product_video.find_animation(scene)
            if a is None:                                  # task 0851b: never made or changed by a Time test
                from . import workspaces
                self.report({"WARNING"}, LOCKED_PRODUCT if workspaces.locked(scene) else
                            "Make a product video first: the button above")
                return {"CANCELLED"}
        else:
            if turntable.is_turntable_running(scene):
                self.report({"WARNING"}, "A turntable video is in the queue: wait for it, or remove it in "
                                         "7 Render queue")
                return {"CANCELLED"}
            a = turntable.make(scene)["animation"]        # (keeps the animation picked in 6 Animation picked)
        return bpy.ops.fresing.queue_add("INVOKE_DEFAULT", kind="TEST", name=a.name, start=True)


# ---------------------------------------------------------------------------
# camera steps that ride along, fly a path or keep a part in the middle (task 0087)
# ---------------------------------------------------------------------------

def _path_step(context):
    """The selected step of the animation when it is a Fly a path camera step, else None."""
    from .ops_motion import _active_block
    b = _active_block(context)
    if b is None or b.kind != "CAMERA" or b.camera_mode != "PATH":
        return None
    return b


def _after_path_change(context, b, op=None) -> None:
    """The path's points changed: the built camera follows at once (task 0528). Task 0551d (review 0551, 0528 #3): a
    path left with too few points to fly takes the Build off, with the reason (as before 0528) – never a silent re-key."""
    from ..core import camera_path as P
    from ..core.words import plural
    from . import animation, camera_path
    scene = context.scene
    pts = [tuple(p.co) for p in b.path_points]
    flyable = len(P.clean(pts)) + (1 if b.path_from_here else 0) >= 2
    if flyable or camera_path.built_anim(scene, b) is None:
        camera_path.changed(scene, b)
    else:
        camera_path.show_path(scene, b)
        animation.clear_keys(scene)                  # the built camera no longer matches: build again
        need = "one point" if b.path_from_here else "two points"
        msg = (f"The path has {plural(len(pts), 'point')} – it needs at least {need}, so the animation is taken off. "
               "Add points (Add this view), then Build & play")
        scene.fresing.last_message = msg
        if op is not None:
            op.report({"WARNING"}, msg)
    _redraw(context)


class FRESING_OT_path_from_cameras(bpy.types.Operator):
    """Makes the path go through every saved camera (5 Scene & Render > Cameras), in the order of that list. The
    camera flies through their places; where it looks is set by Look"""

    bl_idname = "fresing.path_from_cameras"
    bl_label = "Make path from saved cameras"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _path_step(context) is not None

    def execute(self, context):
        from . import camera_path
        b = _path_step(context)
        pts = camera_path.from_cameras(context.scene)
        if len(pts) < 2:
            self.report({"WARNING"}, "Save at least two cameras first (5 Scene & Render > Cameras)")
            return {"CANCELLED"}
        b.path_points.clear()
        b.path_round = False                         # (a new path, no arc made a curve: task 0854d)
        for p in pts:
            b.path_points.add().co = p
        _after_path_change(context, b)
        self.report({"INFO"}, f"Path through {len(pts)} cameras")
        return {"FINISHED"}


class FRESING_OT_path_add_view(bpy.types.Operator):
    """Adds the place you look from in the 3D view as the next point of the path. Move the view to the next spot
    (or look through a camera) and click again"""

    bl_idname = "fresing.path_add_view"
    bl_label = "Add this view"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _path_step(context) is not None

    def execute(self, context):
        from . import camera_path
        b = _path_step(context)
        p = camera_path.view_point(context)
        if p is None:
            self.report({"WARNING"}, "No 3D view found")
            return {"CANCELLED"}
        b.path_points.add().co = tuple(p)
        _after_path_change(context, b)
        return {"FINISHED"}


class FRESING_OT_path_remove_point(bpy.types.Operator):
    """Removes the last point of the path"""

    bl_idname = "fresing.path_remove_point"
    bl_label = "Remove last point"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        b = _path_step(context)
        return b is not None and len(b.path_points) > 0

    def execute(self, context):
        b = _path_step(context)
        b.path_points.remove(len(b.path_points) - 1)
        _after_path_change(context, b, self)
        return {"FINISHED"}


class FRESING_OT_path_clear(bpy.types.Operator):
    """Removes every point of the path, to start it again"""

    bl_idname = "fresing.path_clear"
    bl_label = "Clear path"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        b = _path_step(context)
        return b is not None and len(b.path_points) > 0

    def execute(self, context):
        b = _path_step(context)
        b.path_points.clear()
        b.path_round = False
        _after_path_change(context, b, self)
        return {"FINISHED"}


class FRESING_OT_aim_target(bpy.types.Operator):
    """Uses the selected part or subassembly as the part the camera keeps in the middle of the picture. Click it in
    the view (or pick it in 2 Structure) first"""

    bl_idname = "fresing.aim_target"
    bl_label = "Use selected"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        from .ops_motion import _active_block, _target_subassembly
        b = _active_block(context)
        ob = _target_subassembly(context)
        if b is None or ob is None:
            return {"CANCELLED"}
        b.aim_uid = ob.get(build.PROP_UID, ob.name)
        b.aim_name = ob.get(build.PROP_NAME, ob.name)
        return {"FINISHED"}



class FRESING_OT_save_into_start_scene(bpy.types.Operator):
    """Saves the background, light look, sea, water level and weather you set now into the start scene of the
    animation, so Build keeps them. Without it, Build puts the start scene's values back (and says so in its
    warnings)"""

    bl_idname = "fresing.save_into_start_scene"
    bl_label = "Save into start scene"
    bl_options = {"REGISTER", "UNDO"}

    keys: bpy.props.StringProperty(default="", options={"SKIP_SAVE"})   # comma list; empty: all of them

    def execute(self, context):
        from . import states
        scene = context.scene
        shot = start_shot(scene)
        if not shot:
            self.report({"WARNING"}, "The animation has no start scene")
            return {"CANCELLED"}
        keys = [k for k in self.keys.split(",") if k] or None
        saved = states.save_into_start_scene(scene, shot, keys)
        msg = (f"Saved into the start scene '{shot}': {', '.join(dict.fromkeys(saved))}" if saved
               else f"The start scene '{shot}' has these values already")
        scene.fresing.last_message = msg
        self.report({"INFO"}, msg)
        return {"FINISHED"}


class FRESING_OT_weather_see_model(bpy.types.Operator):
    """The air (Visibility) hides the model from the camera: makes the air clear enough that the camera sees all of
    it again – a mist stays, thinner"""

    bl_idname = "fresing.weather_see_model"
    bl_label = "Clear the air"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def description(cls, context, properties):
        from . import weather
        info = weather.air_hides(context.scene) if context is not None and context.scene is not None else None
        if info is None:
            return " ".join((cls.__doc__ or "").split())
        return (f"{weather.air_words(info)}. Click: Visibility becomes "
                f"{_see_words(info)} so the camera sees all of it; a mist stays, thinner")

    def execute(self, context):
        from . import weather
        from .states import distance_words
        scene = context.scene
        info = weather.air_hides(scene)
        if info is None:
            return {"CANCELLED"}
        see = weather.clear_to_see(scene)
        msg = f"Visibility {distance_words(see)}: camera '{info['camera']}' sees the whole model"
        scene.fresing.last_message = msg
        self.report({"INFO"}, msg)
        _redraw(context)
        return {"FINISHED"}


def _see_words(info) -> str:
    import math
    from .states import distance_words
    return distance_words(math.ceil(info["far"] * 1.25 / 100.0) * 100.0)


def start_shot(scene) -> str:
    """The start scene of the animation picked in 6 Animation ('' when it has none)."""
    s = scene.fresing
    if not len(s.animations):
        return ""
    a = s.animations[min(max(s.animations_index, 0), len(s.animations) - 1)]
    return a.start_shot if a.start_shot and s.shots.get(a.start_shot) is not None else ""


def draw_start_scene(layout, context, keys) -> None:
    """Under a background, light look, sea, water or weather setting: when Build would put the start scene's value
    back, say so and offer 'Save into start scene' (task 0160; background and light look: task 0452)."""
    from . import states
    from .ui import wrap
    scene = context.scene
    shot = start_shot(scene)
    changes = states.start_scene_changes(scene, shot, keys) if shot else []
    if not changes:
        return
    box = layout.box()
    wrap(box, context, f"Build puts back the start scene '{shot}': {states.start_scene_words(changes)}",
         icon="INFO")
    op = box.operator("fresing.save_into_start_scene", icon="FILE_TICK")
    op.keys = ",".join(keys)

CLASSES = (FRESING_OT_light_look, FRESING_OT_focus_pick, FRESING_OT_focus_clear, FRESING_OT_env_simple,
           FRESING_OT_turntable, FRESING_OT_output_time_test, FRESING_OT_path_from_cameras, FRESING_OT_path_add_view, FRESING_OT_path_remove_point,
           FRESING_OT_path_clear, FRESING_OT_aim_target, FRESING_OT_save_into_start_scene,
           FRESING_OT_weather_see_model)
