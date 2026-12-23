"""Quick look (task 0513, user tests V1): the 3D view's own drawing of the animation through its camera, saved as an
MP4 in the Renders folder in seconds – Blender's viewport render (Playblast), not a real render. The film's frames, or
only its From – to piece. It looks as the 3D view looks (Solid or Material preview; a Rendered view is drawn as Material
preview), without the view's grid and arrows. Needs the app's window: in a background run it says so and does nothing.

Task 0514 (V4): the recorded frames go through the same finishing as the real video – title card, end card, logo,
captions and labels (``queue.encode_mp4``), so the quick look shows them where the MP4 will.

Everything it changes for the recording – the output file and format, the size, the timeline's Start / End, the view's
camera view, shading and overlays – is put back afterwards."""

from __future__ import annotations

import os
import shutil
import tempfile
import time

import bpy

from ..core import estimate as E
from ..core import picture_file
from ..core import presets
from . import render

NOTE = "Quick look: the 3D view's own drawing (its look, not a real render), saved as an MP4 in seconds"
PANEL_NOTE = "The 3D view's own drawing through the camera – its look, not a real render – as an MP4 in seconds."
NO_WINDOW = "Quick look needs the app's window: it records the 3D view (in a background run there is none)"
SHORT_SIDE = 540                    # the quick look's size: the video's shape, 540 px on the short side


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


def make(context, a) -> dict:
    """Record the quick look of animation ``a``. Returns {"path", "seconds", "frames", "built"}; raises RuntimeError
    with a plain reason."""
    from . import animation, queue
    scene = context.scene
    found = _view(context)
    if bpy.app.background or found is None:
        raise RuntimeError(NO_WINDOW)
    win, area, region, space = found
    s = scene.fresing
    built = False
    # the film's keys first, as Build & play makes them; also when another camera than the film's is active (task 0852b)
    if s.anim_baked != a.name or animation.is_stale(scene) or not animation.shows_film_camera(scene, a):
        info = animation.bake(scene, a)
        built = True
        frames = info["frames"]
    else:
        frames = animation.frame_of(a, animation.length_seconds(a))
    if scene.camera is None:
        raise RuntimeError("Add a camera first: the quick look records the animation's camera")
    first, last = queue.piece_of(a)
    if not first:
        first, last = 1, frames
    path = output_path(scene, a, first, last, frames)
    r = scene.render
    im = r.image_settings
    ff = r.ffmpeg
    keep = [(scene, "frame_start"), (scene, "frame_end"), (r, "resolution_x"), (r, "resolution_y"),
            (r, "resolution_percentage"), (r, "filepath"), (r, "use_file_extension"), (r, "fps"), (r, "fps_base"),
            (im, "file_format"), (ff, "format"), (ff, "codec"), (ff, "constant_rate_factor"), (ff, "ffmpeg_preset"),
            (ff, "gopsize"), (ff, "audio_codec")]
    media = getattr(im, "media_type", None)
    old = [(d, n, getattr(d, n)) for d, n in keep]
    rv3d = space.region_3d
    view_old = (rv3d.view_perspective, space.shading.type, space.overlay.show_overlays,
                space.show_gizmo)
    here = scene.frame_current
    work = tempfile.mkdtemp(prefix="quick_look_")
    t0 = time.time()
    try:
        w, h = size_of(a)
        r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
        r.fps, r.fps_base = int(a.fps), 1.0
        scene.frame_start, scene.frame_end = first, last
        try:
            im.media_type = "VIDEO"
        except (AttributeError, TypeError):
            pass
        try:
            im.media_type = "IMAGE"
        except (AttributeError, TypeError):
            pass
        im.file_format = "PNG"                        # frames first; the finishing is put on as in the real video
        r.filepath = os.path.join(work, "frame_")
        r.use_file_extension = True
        rv3d.view_perspective = "CAMERA"
        if space.shading.type == "RENDERED":          # a real render per frame would not be quick
            space.shading.type = "MATERIAL"
        space.overlay.show_overlays = False
        space.show_gizmo = False
        from . import finish_view
        finish_view.RECORDING[0] += 1                 # the camera view's own drawing of the finishing stays out
        try:
            with context.temp_override(window=win, area=area, region=region):
                bpy.ops.render.opengl(animation=True, view_context=True)
        finally:
            finish_view.RECORDING[0] -= 1
        if not any(f.startswith("frame_") and f.endswith(".png") for f in os.listdir(work)):
            raise RuntimeError("The quick look wrote no frames")
        fin, steps = _finishing(scene, a, first, last, frames, (w, h))
        made = os.path.join(work, "quick.mp4")
        queue.encode_mp4(work, made, w, h, int(a.fps), finishing=fin, steps=steps, last=last, first=first)
        path = picture_file.put(made, path, replace=True)   # task 0849: the older one stays until then
    finally:
        if media is not None:                         # the kind of file first: PNG is no video format
            try:
                im.media_type = media
            except (AttributeError, TypeError):
                pass
        for d, n, v in reversed(old):
            try:
                setattr(d, n, v)
            except (AttributeError, TypeError, ValueError):
                pass
        try:
            rv3d.view_perspective, space.shading.type = view_old[0], view_old[1]
            space.overlay.show_overlays, space.show_gizmo = view_old[2], view_old[3]
        except (AttributeError, TypeError, ReferenceError):
            pass
        scene.frame_set(here)
        shutil.rmtree(work, ignore_errors=True)
    return {"path": path, "seconds": time.time() - t0, "frames": last - first + 1, "built": built}


def _finishing(scene, a, first: int, last: int, frames: int, size):
    """(Finishing, captions) of the quick look: what the real video of this film (or piece) has on top."""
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
        track = callouts.track_for_animation(scene, a, frames, fps, size, fin.font)
        fin.label_track = {f - first + 1: v for f, v in track.items() if first <= f <= last} if piece else track
    fin.lift_track = video_lift.track(scene, a, frames, first, last)             # task 0613d
    return fin, steps
