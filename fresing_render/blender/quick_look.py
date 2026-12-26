"""Quick look (task 0513, user tests V1): the 3D view's own drawing of the animation through its camera, saved as an
MP4 in the Renders folder – not a real render. The film's frames, or only its From – to piece. Needs the app's window:
in a background run it says so and does nothing.

Task 0514 (V4): the recorded frames go through the same finishing as the real video – title card, end card, logo,
captions and labels (``queue.encode_mp4``), so the quick look shows them where the MP4 will.

Task 0852c: a job in steps (``Job.steps``, one picture each) instead of one call that let the app stand still. The
pictures are drawn into an off-screen buffer that lives as long as the job: ``render.opengl`` called per picture starts
the Material preview anew each time (3.4 s more on the test machine without a graphics card). The view's shading is
switched only while a picture is drawn, so the user's view stays his own; what is held for the whole job is the frame,
and a calmer shading in the views that would draw every frame in Material preview or Cycles too (``_calm``). Both are
put back at the end, also after Cancel or an error."""

from __future__ import annotations

import os
import shutil
import tempfile
import time

import bpy

from ..core import estimate as E
from ..core import picture_file
from ..core import presets
from ..core import quick_look as Q
from . import render

PANEL_NOTE = ("The 3D view's own drawing through the camera as an MP4: not a real render. Solid is the quickest look; "
              "it shows the motion, not the materials.")
NO_WINDOW = "Quick look needs the app's window: it records the 3D view (in a background run there is none)"
NO_CAMERA = "Add a camera first: the quick look records the animation's camera"
CHANGED = "Quick look stopped: the film was changed meanwhile. Press Quick look again"
OTHER_CAMERA = "Quick look stopped: another camera was picked meanwhile. Press Quick look again"
WENT_BACK = "Quick look stopped: the project was changed by Undo or Redo. Press Quick look again"
SHORT_SIDE = 540                    # the quick look's size: the video's shape, 540 px on the short side

RUN: dict = {"job": None}           # the job that runs (one at a time)
_S: dict = {"look": None, "kind": None}      # this session: the look he picked; what draws the window


def window_kind() -> str:
    """What draws the window: "card", "built-in", "software" (the processor) or "unknown"; asked once a start."""
    if bpy.app.background:
        return "unknown"
    if _S["kind"] is None:
        from . import gpu_choice
        try:
            _S["kind"] = gpu_choice.look().get("kind") or "unknown"
        except Exception:  # noqa: BLE001 - never break the panel over this
            _S["kind"] = "unknown"
    return _S["kind"]


def no_card() -> bool:
    return window_kind() in ("software", "built-in")


def eevee_is_slow() -> bool:
    """Fast preview (EEVEE) is slower than Draft here: the processor draws it (measured, task 0830a: 22 - 31 s against
    14 s a picture). Built-in graphics were not measured: nothing is said there."""
    return window_kind() == "software"


def look_now(context) -> str:
    """The look the button draws: the one he picked in this session, else ``Q.default_look``."""
    if _S["look"]:
        return _S["look"]
    found = _view(context)
    return Q.default_look(found[3].shading.type if found else "SOLID", no_card())


def pick_look(look: str) -> None:
    _S["look"] = look


def runtime(scene) -> dict:
    """{"running": True} while a Quick look of ``scene`` runs (``queue.busy_job``)."""
    job = RUN["job"]
    return {"running": job is not None and job.scene_name == scene.name}


def draw_quality(col, a) -> None:
    """The Quality row of a video; where Fast preview is the slow one a warning sign stands before the word Quality:
    the same row, so nothing under it moves, and the choice keeps its whole width."""
    if a.quality != "eevee" or not eevee_is_slow():
        col.prop(a, "quality", text="Quality")
        return
    row = col.split(factor=0.4, align=True)                      # as ``ui.split_props`` divides it
    left = row.row(align=True)
    left.alignment = "RIGHT"
    left.operator("fresing.eevee_slow", text="Slow here", icon="ERROR", emboss=False)
    row.prop(a, "quality", text="")


def _view(context):
    """(window, area, region, space) of the largest 3D view of the main window; None without a window."""
    wm = context.window_manager
    best = None
    for win in wm.windows:
        screen = win.screen
        if screen is None:
            continue
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            region = next((r for r in area.regions if r.type == "WINDOW"), None)
            if region is None:
                continue
            size = area.width * area.height
            if best is None or size > best[0]:
                best = (size, win, area, region, area.spaces.active)
    return None if best is None else best[1:]


def size_of(a) -> tuple[int, int]:
    """The quick look's size: the video's shape at 540 px on the short side."""
    size = presets.compute(a.out_format, "preview", "auto", 300, 0.0, 1920, 1080)
    k = min(1.0, SHORT_SIDE / max(1, min(size.width, size.height)))
    return max(16, int(size.width * k) // 2 * 2), max(16, int(size.height * k) // 2 * 2)


def output_path(scene, a, first: int, last: int, frames: int) -> str:
    folder = render.default_output_dir(scene)
    os.makedirs(folder, exist_ok=True)
    suffix = E.piece_suffix(first, last, int(a.fps), frames)
    return os.path.join(folder, f"{render._stem(scene)}_{render._safe(a.name)}_quick_look{suffix}.mp4")


class Stopped(RuntimeError):
    """The job cannot go on; the text says why."""


class Job:
    """One Quick look. ``steps`` yields after every piece of work and leaves ``text`` / ``progress``; closing it early
    (Cancel) puts everything back and leaves no file. ``result`` is there when it is done."""

    def __init__(self, context, a, look: str = "", background: bool = False):
        found = _view(context)
        if (bpy.app.background and not background) or found is None:
            raise RuntimeError(NO_WINDOW)
        self.scene = context.scene
        self.scene_name = self.scene.name
        self.name = a.name
        self.look = look or look_now(context)
        self.area = found[1].as_pointer()
        self.text, self.progress = "Quick look: starting", 0.0
        self.offer = ""                      # the long-time words, once it is known to be long
        self.solid_seconds = None            # what Solid would take (offered)
        self.to_solid = False                # he took the offer: start again in Solid
        self.cancel = False
        self.gone = False                    # an undo, a redo or another project: the old references are dead
        self.built = False
        self.camera = ""                     # the film's camera, once it is built
        self.piece = False
        self.result: dict = {}
        self.close = None                    # what comes close to the camera (``close_up.Film``)
        self._calmed: list = []              # (area pointer, the shading it had, the one it has meanwhile)
        self._off = None

    # -- what is found anew at every step: windows, areas and animations come and go while the job runs

    def _anim(self):
        from . import animation
        s = self.scene.fresing
        a = s.animations.get(self.name)
        if a is None or s.anim_baked != self.name or animation.is_stale(self.scene):
            raise Stopped(CHANGED)
        cam = self.scene.camera
        if cam is None or cam.name != self.camera:
            raise Stopped(OTHER_CAMERA)                      # else the film would go on through another camera
        return a

    def _space(self):
        """(window, region, space) to draw with: the view it started with, else the largest one there is now."""
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas if win.screen else ():
                if area.type == "VIEW_3D" and area.as_pointer() == self.area:
                    region = next((r for r in area.regions if r.type == "WINDOW"), None)
                    if region is not None:
                        return win, region, area.spaces.active
        found = _view(bpy.context)
        if found is None:
            raise Stopped("Quick look stopped: there is no 3D view any more to draw it with")
        self.area = found[1].as_pointer()
        return found[0], found[2], found[3]

    def _calm(self) -> None:
        """The views that show this scene draw every frame too: a Rendered one starts Cycles anew each time, and
        without a graphics card Material preview costs up to 1.5 s a frame. They stand in Solid meanwhile."""
        types = {"RENDERED", "MATERIAL"} if no_card() else {"RENDERED"}
        for win in bpy.context.window_manager.windows:
            if win.scene != self.scene or win.screen is None:
                continue
            for area in win.screen.areas:
                if area.type == "VIEW_3D" and area.spaces.active.shading.type in types:
                    shading = area.spaces.active.shading
                    self._calmed.append((area.as_pointer(), shading.type))
                    shading.type = "SOLID"

    def _uncalm(self) -> None:
        old = dict(self._calmed)
        self._calmed = []
        if not old:
            return
        for screen in bpy.data.screens:
            for area in screen.areas:
                was = old.get(area.as_pointer())
                if was and area.type == "VIEW_3D" and area.spaces.active.shading.type == "SOLID":
                    area.spaces.active.shading.type = was

    # -- one picture

    def _draw(self, size, look: str):
        """The scene's frame through its camera as an 8-bit RGBA array (rows bottom to top)."""
        import gpu
        import numpy as np

        from . import finish_view, maker_scatter_view
        scene = self.scene
        cam = scene.camera
        if cam is None:
            raise Stopped(NO_CAMERA)
        win, region, space = self._space()
        layer = win.view_layer if win.scene == scene else scene.view_layers[0]
        w, h = size
        if self._off is None:
            self._off = gpu.types.GPUOffScreen(w, h)
        dg = layer.depsgraph
        dg.update()
        if maker_scatter_view.settle_camera(scene, w, dg):      # big woods: far and near plants are the camera's
            dg.update()
        eye = cam.evaluated_get(dg)
        shading, overlay, rv3d = space.shading, space.overlay, space.region_3d
        old = shading.type, overlay.show_overlays, space.show_gizmo, rv3d.view_perspective
        finish_view.RECORDING[0] += 1                 # the camera view's own drawing of the finishing stays out
        try:
            render._set(shading, "type", look)
            render._set(overlay, "show_overlays", False)
            render._set(space, "show_gizmo", False)
            render._set(rv3d, "view_perspective", "CAMERA")        # the sharp spot: only a camera view blurs
            self._off.draw_view3d(scene, layer, space, region, eye.matrix_world.inverted(),
                                  eye.calc_matrix_camera(dg, x=w, y=h), do_color_management=True)
            with self._off.bind():
                buf = gpu.state.active_framebuffer_get().read_color(0, 0, w, h, 4, 0, "UBYTE")
        finally:
            finish_view.RECORDING[0] -= 1
            render._set(rv3d, "view_perspective", old[3])
            render._set(space, "show_gizmo", old[2])
            render._set(overlay, "show_overlays", old[1])
            render._set(shading, "type", old[0])
        return np.asarray(buf, np.uint8).reshape(h, w, 4)

    def _stop_playing(self) -> None:
        for win in bpy.context.window_manager.windows:
            if win.screen is not None and win.screen.is_animation_playing:
                with bpy.context.temp_override(window=win, screen=win.screen):
                    bpy.ops.screen.animation_cancel(restore_frame=False)

    def _time_solid(self, size, pace, drawing: float, f: int) -> float | None:
        """What Solid would take from the start: the next frame ``f`` in it, and the rest of a picture's time as it is
        (``drawing`` = the seconds a frame's move and drawing take now). The frame has to change: a frame drawn twice
        costs a fraction (11,500 objects: 32 s said for 2.5 min). None when Solid is not much quicker."""
        self._draw(size, Q.SOLID)                            # the first one also starts the drawing
        t0 = time.perf_counter()
        self.scene.frame_set(f)
        self._draw(size, Q.SOLID)
        each = time.perf_counter() - t0 + max(0.0, pace.per_picture() - drawing)
        return each * pace.total if each <= Q.QUICKER * pace.per_picture() else None

    def _on_undo(self, *_args) -> None:
        self.gone = True

    def _on_load(self, *_args) -> None:
        self.gone, self.scene_name = True, ""                # another project: nothing of it is ours to put back

    def steps(self):
        """The whole job, a piece at a time."""
        handlers = bpy.app.handlers
        hooks = ((handlers.undo_pre, self._on_undo), (handlers.redo_pre, self._on_undo),
                 (handlers.load_pre, self._on_load))
        for hl, fn in hooks:
            hl.append(fn)
        scene = self.scene
        here = scene.frame_current
        t0 = time.time()
        work = tempfile.mkdtemp(prefix="quick_look_")
        try:
            yield
            yield from self._record(work, t0)
        finally:
            if self.close is not None:
                self.close.end()
            for hl, fn in hooks:
                if fn in hl:
                    hl.remove(fn)
            if self._off is not None:
                self._off.free()
                self._off = None
            shutil.rmtree(work, ignore_errors=True)
            if self.gone:                                    # the project was read again: its scene is another one
                scene = bpy.data.scenes.get(self.scene_name)
            self._uncalm()
            if scene is not None:
                scene.frame_set(here)

    def _check(self) -> None:
        if self.gone:
            raise Stopped(WENT_BACK)

    def _record(self, work: str, t0: float):
        from . import animation, callouts, close_up, moving_water, queue, video
        scene = self.scene
        s = scene.fresing
        a = s.animations.get(self.name)
        if a is None:
            raise Stopped(CHANGED)
        self._stop_playing()
        # the film's keys first, as Build & play makes them; also when another camera than the film's is active (0852b)
        if s.anim_baked != self.name or animation.is_stale(scene) or not animation.shows_film_camera(scene, a):
            self.text = "Quick look: building the film first"
            yield
            self._check()
            a = s.animations.get(self.name)
            if a is None:
                raise Stopped(CHANGED)
            frames = animation.bake(scene, a)["frames"]
            self.built = True
        else:
            frames = animation.frame_of(a, animation.length_seconds(a))
        if scene.camera is None:
            raise RuntimeError(NO_CAMERA)
        self.camera = scene.camera.name
        first, last = queue.piece_of(a)
        if not first:
            first, last = 1, frames
        self.piece = (first, last) != (1, frames)
        fps, size, total = int(a.fps), size_of(a), last - first + 1
        font = video.finishing_for_animation(scene, a).font
        boxes = callouts.PartBoxes(scene) if callouts.any_labels(scene) else None
        # task 0918: the same things in Close-up as in the film, so by the film's own size
        whole_size = presets.compute(a.out_format, a.out_resolution, "auto", 300, 0.0, 1920, 1080)
        self.close = close_up.Film(scene, a, frames, (whole_size.width, whole_size.height), in_view=True,
                                   fit=(a.shape_fit, a.out_format))
        self._calm()
        while True:                                          # a second time only when he takes the offer: Solid
            pace, labels, drawn, f = Q.Pace(total), {}, [], first
            self.offer, self.solid_seconds, self.to_solid = "", None, False
            while f <= last and not self.to_solid:
                self._check()
                if bpy.app.is_job_running("RENDER"):         # Render image runs in this app: the frame is its own now
                    self.text = "Quick look: waits for the picture that renders"
                    yield
                    continue
                self._stop_playing()
                a = self._anim()
                t1 = time.perf_counter()
                self.close.at(f)
                scene.frame_set(f)
                moving_water.sync(scene)                     # task 0862b: the water at this frame, worked out to the end
                pixels = self._draw(size, self.look)
                drawn.append(time.perf_counter() - t1)
                with open(os.path.join(work, f"frame_{f:04d}.png"), "wb") as fh:
                    fh.write(Q.png_bytes(pixels))
                if boxes is not None:                        # as ``callouts.track_for_animation``, on the way
                    d = callouts.draws_at(scene, size, (f - 1) / fps, a, font, boxes)
                    if d:
                        labels[f - first + 1] = d
                f += 1
                pace.tick(time.perf_counter())
                self.progress = pace.done / total
                self.text = Q.progress_words(pace.done, total, pace.left())
                whole = pace.whole()
                if not self.offer and pace.done < total and whole is not None and whole > Q.LONG:
                    if self.look != Q.SOLID:
                        self.solid_seconds = self._time_solid(size, pace, sum(drawn[1:]) / len(drawn[1:]), f)
                    self.offer = Q.long_words(whole, self.look, self.solid_seconds, self.piece)
                yield
            if not self.to_solid:
                break
            self.look = Q.SOLID
        self.text = "Quick look: writing the MP4"
        self.offer, self.solid_seconds = "", None
        yield
        self._check()
        a = self._anim()
        path = output_path(scene, a, first, last, frames)
        fin, steps = _finishing(scene, a, first, last, frames, size, labels)
        made = os.path.join(work, "quick.mp4")
        queue.encode_mp4(work, made, *size, fps, finishing=fin, steps=steps, last=last, first=first)
        self.result = {"path": _put(made, path), "seconds": time.time() - t0, "frames": total, "built": self.built,
                       "look": self.look, "each": pace.per_picture()}


def _put(made: str, path: str) -> str:
    """The finished file at its place, in one go: until then the older one stays whole. Windows does not replace a
    file that a player has open: then it gets the next free name. Read back there (task 0849)."""
    try:
        return picture_file.put(made, path, replace=True)
    except (OSError, picture_file.Broken) as exc:
        raise RuntimeError(picture_file.refused(exc, "The quick look")) from exc


def make(context, a, look: str = "", background: bool = False) -> dict:
    """Record the quick look of animation ``a`` in one go (the PC check, the tour, scripts). Returns {"path", "seconds",
    "frames", "built", "look", "each" (seconds a picture)}; raises RuntimeError with a plain reason. ``background``: also in a run
    without a window (the PC check starts the graphics card itself, ``gpu.init``)."""
    job = Job(context, a, look, background)
    for _ in job.steps():
        pass
    return job.result


def _finishing(scene, a, first: int, last: int, frames: int, size, labels: dict | None = None):
    """(Finishing, captions) of the quick look: what the real video of this film (or piece) has on top.
    ``labels``: their places per frame when they are known (else the film is stepped through once more)."""
    from . import callouts, video, video_lift
    fps = int(a.fps)
    fin = video.finishing_for_animation(scene, a)
    steps = video.captions_of(a, scene)
    piece = (first, last) != (1, frames)
    if piece:
        video.for_piece(fin, first, fps)
        steps = video.steps_for_piece(steps, first, fps)
    if callouts.any_labels(scene):
        fin.label_px = callouts.C.font_px(size[1], scene.fresing.callout_size)
        if labels is None:
            track = callouts.track_for_animation(scene, a, frames, fps, size, fin.font)
            labels = {f - first + 1: v for f, v in track.items() if first <= f <= last} if piece else track
        fin.label_track = labels
    fin.lift_track = video_lift.track(scene, a, frames, first, last)             # task 0613d
    return fin, steps
