"""About N min on this PC (task 0513, user tests V3): before a picture, a video, a turntable or the render queue starts,
a short measurement in the open project says how long it will take, and a long one asks first: Start / Make it
smaller / Cancel. The numbers and words are in ``core/estimate.py``.

The measurement: two small renders of the active camera at the chosen quality (16 samples, adaptive sampling off), the
second one with the scene still loaded; a video also times one frame change of the built animation. The render
settings are put back afterwards. It is kept for this session only (never in the project) and taken again when the
project, the camera, the looks or what is shown change. A finished Time test of the same quality and size is used
instead when no step changed since.

Only a Make clicked by the user measures and asks (``invoke``): scripts, background runs and the real-app tests'
simulated clicks start at once (``FRESING_ESTIMATE_TEST=1`` lets a test measure and ask)."""

from __future__ import annotations

import os
import time
import uuid
from dataclasses import dataclass, field

import bpy

from ..core import estimate as E
from ..core import presets
from . import render

ENV_TEST = "FRESING_ESTIMATE_TEST"
ENV_OFF = "FRESING_NO_ESTIMATE"
KEEP_FOR = 30 * 60                    # a measurement is used again for half an hour while nothing it depends on changed

_CACHE: dict = {}                     # key -> (time, Speed)
_PENDING: dict = {}                   # token -> Make (a question shown, waiting for an answer)
_LAST: dict = {}                      # Make.what -> (time, words) of the last estimate (the panels show it)


def active() -> bool:
    """True when a clicked Make measures and asks first."""
    if os.environ.get(ENV_OFF):
        return False
    if os.environ.get(ENV_TEST):
        return True
    return not bpy.app.background and not getattr(bpy.app, "use_event_simulate", False)


# ---------------------------------------------------------------------------
# the measurement
# ---------------------------------------------------------------------------

_SETTINGS = {
    "render": ("engine", "resolution_x", "resolution_y", "resolution_percentage", "use_persistent_data"),
    "cycles": ("device", "samples", "use_adaptive_sampling", "adaptive_threshold", "use_denoising", "denoiser",
               "denoising_use_gpu", "max_bounces", "diffuse_bounces", "transmission_bounces", "glossy_bounces",
               "caustics_reflective", "caustics_refractive"),
    "view_settings": ("view_transform", "look"),
    "eevee": ("taa_render_samples",),
}


def _kept(scene) -> list:
    out = []
    for part, names in _SETTINGS.items():
        data = getattr(scene, part, None)
        if data is None:
            continue
        for n in names:
            if hasattr(data, n):
                out.append((data, n, getattr(data, n)))
    return out


def _put_back(kept: list) -> None:
    for data, n, v in reversed(kept):
        try:
            render._set(data, n, v)
        except (AttributeError, TypeError, ValueError):
            pass
    from . import round_edges
    round_edges.off()                                # task 0855b: measured with them, the project is without


def _signature(scene, eevee: bool, gpu: bool, video: bool) -> tuple:
    """What the measured speed depends on: the project, its camera, the parts shown and their faces, the looks."""
    shown = faces = 0
    for ob in scene.objects:
        if ob.type == "MESH" and not ob.hide_render:
            shown += 1
            faces += len(ob.data.polygons) if ob.data is not None else 0
    cam = scene.camera
    where = ()
    if cam is not None:
        data = cam.data
        where = (tuple(x for row in cam.matrix_world for x in row), data.type, data.lens, data.ortho_scale,
                 data.sensor_fit, data.sensor_width, data.sensor_height, data.shift_x, data.shift_y,
                 data.clip_start, data.clip_end)
    from . import queue
    try:
        looks = hash(repr(sorted((k, str(v)) for k, v in queue._scene_settings(scene.fresing))))
    except Exception:  # noqa: BLE001 - a key that misses a look only measures again
        looks = 0
    return (bpy.data.filepath, scene.name, eevee, gpu, video, shown, faces, cam.name if cam else "", where, looks,
            bool(scene.fresing.anim_baked))


def _size_of_measure(width: int, height: int) -> tuple[int, int]:
    """A quarter of the width and height, at least 160 px on the short side (never more than the picture)."""
    k = max(0.25, min(1.0, 160.0 / max(1, min(width, height))))
    return max(16, int(width * k)), max(16, int(height * k))


def _one_render(scene, log: list) -> dict:
    log.clear()
    t0 = time.time()
    bpy.ops.render.render(scene=scene.name)
    t1 = time.time()
    from ..core import render_time
    samples = []
    for t, text in log:
        st = render_time.read(text)
        if st.sample >= 1:
            samples.append((t, st.sample))
    return {"t0": t0, "end": t1, "samples": samples}


def measure(scene, quality: str, width: int, height: int, video: bool = False) -> E.Speed | None:
    """This PC's speed for this project's picture at ``quality`` (kept for the session); None when it cannot render
    here (no camera, an engine that does not start)."""
    if scene.camera is None:
        return None
    s = scene.fresing
    eevee = quality == "eevee"
    from . import vehicle_blur                       # task 0847e: measured without, added by the drives' share of the film
    blur = vehicle_blur.longer(scene) if video else 1.0
    vehicle_blur.off(scene, forget=False)
    key = (_signature(scene, eevee, bool(s.use_gpu), video), blur)
    hit = _CACHE.get(key)
    if hit is not None and time.time() - hit[0] < KEEP_FOR:
        return hit[1]
    kept = _kept(scene)
    r = scene.render
    log: list = []

    def stats(*args):
        text = next((a for a in args if isinstance(a, str)), "")
        if text:
            log.append((time.time(), text))

    bpy.app.handlers.render_stats.append(stats)
    sp = None
    try:
        if eevee:
            render._set(r, "engine", "BLENDER_EEVEE")
            render._set(scene.eevee, "taa_render_samples", 64)
        else:
            render.apply_quality(scene, quality, s.use_gpu)
            if video:
                render.apply_motion_settings(scene)
            render._set(scene.cycles, "samples", E.SAMPLES_MEASURED)
            render._set(scene.cycles, "use_adaptive_sampling", False)
        w, h = _size_of_measure(width, height)
        render._set(r, "resolution_x", w)
        render._set(r, "resolution_y", h)
        render._set(r, "resolution_percentage", 100)
        render._set(r, "use_persistent_data", True)
        mp = w * h / 1e6
        cold = _one_render(scene, log)
        warm = _one_render(scene, log)
        sp = _speed(cold, warm, mp, eevee)
        if sp is not None and video and s.anim_baked:
            sp.frame_work = _frame_work(scene)
        if sp is not None:
            sp.rate *= blur
    except Exception as exc:  # noqa: BLE001 - an estimate must never stop a Make
        print("Fresing Render: the time could not be measured:", exc)
        sp = None
    finally:
        while stats in bpy.app.handlers.render_stats:
            bpy.app.handlers.render_stats.remove(stats)
        _put_back(kept)
        from . import last_picture
        last_picture.tested(scene)                   # task 0822: Blender now holds the small test picture
    if sp is not None:
        _CACHE[key] = (time.time(), sp)
    return sp


def _speed(cold: dict, warm: dict, mp: float, eevee: bool) -> E.Speed | None:
    def first(run):
        return (run["samples"][0][0] - run["t0"]) if run["samples"] else None

    if eevee or len(warm["samples"]) < 2:
        # no samples seen: the whole render's time per megapixel (EEVEE)
        return E.Speed(setup=cold["end"] - cold["t0"], warm=0.0,
                       rate=max(1e-6, (warm["end"] - warm["t0"]) / mp), eevee=True)
    (ta, na), (tb, nb) = warm["samples"][0], warm["samples"][-1]
    rate = (tb - ta) / max(1, nb - na) / mp
    tail = max(0.0, warm["end"] - tb) / mp
    return E.Speed(setup=first(cold) or (cold["end"] - cold["t0"]), warm=first(warm) or 0.0, rate=max(0.0, rate),
                   tail=tail)


def _frame_work(scene) -> float:
    """The app's own work to move to another frame of the built animation (milling, chips, cables …)."""
    here, sub = scene.frame_current, scene.frame_subframe
    mid = max(scene.frame_start, (scene.frame_start + scene.frame_end) // 2)
    if mid == here:
        mid = min(scene.frame_end, here + 1)
    t0 = time.time()
    scene.frame_set(mid)
    t1 = time.time()
    scene.frame_set(here, subframe=sub)
    return max(0.0, t1 - t0)


def forget() -> None:
    _CACHE.clear()
    _PENDING.clear()
    _LAST.clear()


# ---------------------------------------------------------------------------
# what a Make will take
# ---------------------------------------------------------------------------

@dataclass
class Make:
    """One Make waiting for its estimate: what it is and how to start it again."""
    what: str                        # PICTURE / VIDEO / TURNTABLE / QUEUE
    op: str                          # "fresing.render"
    props: dict = field(default_factory=dict)
    anim: str = ""                   # VIDEO: the animation's name


def _samples(quality: str) -> int:
    return 0 if quality == "eevee" else render.QUALITY.get(quality, render.QUALITY["final"])[0]


def _anim(scene, name: str):
    s = scene.fresing
    return s.animations.get(name) if name else None


def _video_size(fmt: str, res: str) -> tuple[int, int]:
    size = presets.compute(fmt, res, "auto", 300, 0.0, 1920, 1080)
    return size.width, size.height


def _film(a) -> tuple[int, int]:
    """(fps, frames) of an animation."""
    from . import animation
    return animation.fps_of(a), animation.frame_of(a, animation.length_seconds(a))


def _test_per_frame(scene, a, quality: str, w: int, h: int, piece) -> float | None:
    """Seconds per frame of a finished Time test of the same quality, size and piece with no step changed since.
    Task 0698 (0663 #7): a test of the whole film holds for a From – to piece of it too (the same seconds per
    frame); a test of a piece only for that piece."""
    from . import animation, queue
    test = queue.last_time_test(scene, a.name)
    if test is None or test.status != "DONE" or a.get(animation.TEST_OLD) == test.job_id:
        return None
    if test.quality != quality or f"at {w}x{h}" not in (test.message or ""):
        return None
    if test.piece_first and (test.piece_first, test.piece_last) != tuple(piece or (0, 0)):
        return None
    return E.per_frame_of_test(test.message)


def video_seconds(scene, a, quality: str | None = None, resolution: str | None = None, piece=None,
                  fmt: str | None = None, queued: bool = True) -> float | None:
    """A video of animation ``a`` (its own settings, or the ones given)."""
    from . import queue
    q = quality or a.quality
    w, h = _video_size(fmt or a.out_format, resolution or a.out_resolution)
    fps, frames = _film(a)
    if piece is None:
        piece = queue.piece_of(a)
    if piece and piece[0] and not queue.piece_fits(*piece, frames):
        return None
    n = (piece[1] - piece[0] + 1) if piece and piece[0] else frames
    per = _test_per_frame(scene, a, q, w, h, piece if piece and piece[0] else (0, 0))
    if per is not None:
        return (E.START if queued else 0.0) + per * n
    sp = measure(scene, q, w, h, video=True)
    if sp is None:
        return None
    return E.video_seconds(sp, _samples(q), w, h, n, queued)


def picture_seconds(scene, quality: str | None = None, resolution: str | None = None,
                    dpi: str | None = None) -> float | None:
    """The Picture (Render image, Render this view) at its own settings, or the ones given."""
    s = scene.fresing
    q = quality or s.quality
    size = presets.compute(s.out_format, resolution or s.out_resolution, s.out_orientation, int(dpi or s.out_dpi),
                           s.out_bleed_mm if s.out_use_bleed else 0.0, s.out_custom_w, s.out_custom_h)
    pct = render.QUALITY.get(q, render.QUALITY["final"])[1]
    w, h = size.width * pct // 100, size.height * pct // 100
    sp = measure(scene, q, w, h)
    return None if sp is None else E.picture_seconds(sp, _samples(q), w, h)


def instructions_seconds(scene, quality: str, pictures: int, size: tuple) -> float | None:
    """Task 0534: the assembly instructions' pictures in the queue (Blender started, then one picture after the other)."""
    sp = measure(scene, quality, int(size[0]), int(size[1]), video=True)
    return None if sp is None else E.video_seconds(sp, _samples(quality), int(size[0]), int(size[1]), int(pictures))


def turntable_seconds(scene, quality: str | None = None, resolution: str | None = None) -> float | None:
    from ..core import studio
    from . import queue, turntable
    s = scene.fresing
    a = turntable.find_animation(scene)
    fps = int(a.fps) if a is not None else 25
    fmt = a.out_format if a is not None else "presentation"
    res = resolution or (a.out_resolution if a is not None else "hd")
    q = quality or s.turntable_quality
    frames = studio.turntable_timing(s.turntable_seconds, fps)[0]
    w, h = _video_size(fmt, res)
    per = None if a is None else _test_per_frame(scene, a, q, w, h, (0, 0))      # task 0566: a finished Time test
    if per is not None and E.test_facts(queue.last_time_test(scene, a.name).message) in (None, (frames, w, h)):
        return E.START + per * frames
    sp = measure(scene, q, w, h, video=True)
    return None if sp is None else E.video_seconds(sp, _samples(q), w, h, frames)


def email_seconds(scene, mode: str | None = None, quality: str | None = None,
                  resolution: str | None = None) -> float | None:
    """The e-mail clip's render time, worked out BEFORE anything is made (task 0551e): its picture size, the film's
    quality (a turn: the turntable's) and its 5 s – the cards are not rendered."""
    from ..core import email_clip as EC
    from ..core import studio
    from . import email_clip
    s = scene.fresing
    film = email_clip.film_of(scene) if mode == EC.FILM else None
    fps = int(film.fps) if film is not None else 25
    q = quality or (film.quality if film is not None else s.turntable_quality)
    frames = studio.turntable_timing(EC.SECONDS, fps)[0] if film is None else int(round(EC.SECONDS * fps)) + 1
    w, h = _video_size("presentation" if film is None else film.out_format, resolution or email_clip.size_of(scene))
    sp = measure(scene, q, w, h, video=True)
    return None if sp is None else E.video_seconds(sp, _samples(q), w, h, frames)


def queue_seconds(scene, pace: dict | None = None) -> float | None:
    """Every job Start queue renders, one after the other – task 0567: each with its own graphics-card limits from
    when it starts (a later start at 22:00 counts the quiet hours)."""
    from . import queue, render_pace
    total, known = 0.0, False
    start = time.time() + (queue.delay_remaining() if queue.delay_pending() else 0.0)
    for j in queue.pending(scene):
        size = queue.job_size(scene, j)
        if size is None:
            continue
        if j.kind in ("ANIMATION", "TEST"):
            a = _anim(scene, j.animation) if queue.is_own(scene, j) else None
            piece = (j.piece_first, j.piece_last) if j.piece_first else (0, 0)
            if a is None:                           # task 0515: another project's film – its length is not known here
                secs = queue.expected(scene, j)     # (task 0852g: what that project worked out, when it did)
            else:
                secs = video_seconds(scene, a, quality=j.quality, piece=piece)
            if secs is not None and a is not None and j.kind == "TEST":            # two frames
                fps, frames = _film(a)
                n = (piece[1] - piece[0] + 1) if piece[0] else frames
                secs = E.START + (secs - E.START) * min(1.0, 2.0 / max(1, n))
        else:
            sp = measure(scene, j.quality or "final", size[0], size[1])
            secs = None if sp is None else E.picture_seconds(sp, _samples(j.quality or "final"), *size)
            if secs is not None and j.kind == "INSTRUCTIONS":     # task 0534: a picture per step and the whole
                n = int((queue._EXTRA.get(j.job_id) or {}).get("pictures", 1) or 1)
                secs = E.video_seconds(sp, _samples(j.quality or "draft"), size[0], size[1], n)
        if secs is not None:
            if j.status == "WAITING":
                queue.note_guess(scene, j, secs)       # task 0852g: each row and "Ready about …" say it
            if j.kind == "ANIMATION":             # a picture or a Time test's two frames: no rests
                secs = render_pace.paced(secs, pace if pace is not None else queue.job_pace(j), start + total,
                                         cpu=E.START)
            total += secs
            known = True
    return total if known else None


def paced(scene, make: Make, secs: float | None, key: str | None = None) -> float | None:
    """Task 0567: a Make's time with the rests of the graphics card's choice (``key`` = the question's row, None =
    the standard). A picture is one frame (no rest after it); the queue counts each job's own (``queue_seconds``)."""
    from . import render_pace
    if make.what == "QUEUE" and key:
        return queue_seconds(scene, render_pace.choice_value(key))
    if secs is None or make.what in ("PICTURE", "QUEUE"):
        return secs
    choice = render_pace.choice_value(key) if key else render_pace.for_new_job()
    from . import queue
    start = time.time() + (queue.delay_remaining() if queue.delay_pending() else 0.0)
    return render_pace.paced(secs, choice, start, cpu=E.START)


def seconds(scene, make: Make, **change) -> float | None:
    """The time of ``make``, with a change (quality=, resolution=, piece=) when given."""
    if make.what == "VIDEO":
        a = _anim(scene, make.anim)
        return None if a is None else video_seconds(scene, a, **change)
    if make.what == "TURNTABLE":
        change.pop("piece", None)
        return turntable_seconds(scene, **change)
    if make.what == "EMAIL":
        change.pop("piece", None)
        return email_seconds(scene, make.props.get("mode"), **change)
    if make.what == "QUEUE":
        return queue_seconds(scene)
    change.pop("piece", None)
    if "quality" not in change and make.props.get("quality", "SETTING") != "SETTING":
        change["quality"] = make.props["quality"]          # a button with its own quality (Render image's Draft …)
    if change.get("resolution", "").endswith("dpi"):
        change["dpi"] = change.pop("resolution")[:-3]
    return picture_seconds(scene, **change)


# ---------------------------------------------------------------------------
# before a Make starts: measure, say, ask
# ---------------------------------------------------------------------------

def _piece_choice(scene, a):
    """The piece "Make it smaller" offers for a video: the timeline's Start – End when it is shorter than the film,
    else the first 5 s of a film longer than 10 s; None when it already is a piece or is short."""
    from . import queue
    if queue.piece_of(a)[0]:
        return None
    fps, frames = _film(a)
    length = (frames - 1) / fps
    lo, hi = E.timeline_piece(scene.frame_start, scene.frame_end, fps, length)
    first, last = E.piece_frames(lo, hi, fps, frames)
    if E.is_whole(first, last, frames):
        if length <= 10.0:
            return None
        lo, hi = 0.0, 5.0
        first, last = E.piece_frames(lo, hi, fps, frames)
    a0, b0 = E.piece_seconds(first, last, fps, frames)
    return f"Only {a0:.1f} – {b0:.1f} s", (first, last)


def choices(scene, make: Make) -> list[E.Choice]:
    s = scene.fresing
    if make.what == "QUEUE":
        return []
    if make.what == "EMAIL":                       # task 0698 (0663 #7): on a slow PC the clip at 480 x 270
        from . import email_clip
        half = E.EMAIL_SMALLER.get(email_clip.size_of(scene))
        if not half:
            return []
        secs = paced(scene, make, seconds(scene, make, resolution=half))
        return [] if secs is None else [E.Choice("HALF", f"Half size ({E.SIZE_NAMES.get(half, half)})", secs)]
    if make.what == "VIDEO":
        a = _anim(scene, make.anim)
        if a is None:
            return []
        return E.smaller(True, lambda **c: paced(scene, make, seconds(scene, make, **c)), a.quality, a.out_resolution,
                         _piece_choice(scene, a))
    if make.what == "TURNTABLE":
        from . import turntable
        a = turntable.find_animation(scene)
        return E.smaller(True, lambda **c: paced(scene, make, seconds(scene, make, **c)), s.turntable_quality,
                         a.out_resolution if a is not None else "hd", None)
    quality = make.props.get("quality", "SETTING")
    quality = s.quality if quality == "SETTING" else quality
    if presets.FORMATS.get(s.out_format, {}).get("kind") == "paper":
        out = E.smaller(False, lambda **c: paced(scene, make, seconds(scene, make, **c)), quality, "", None)
        if s.out_dpi == "300":
            out.append(E.Choice("HALF", "Half size (150 dpi)", paced(scene, make, seconds(scene, make, resolution="150dpi"))))
        return [c for c in out if c.seconds is not None]
    if s.out_format == "custom":
        return E.smaller(False, lambda **c: paced(scene, make, seconds(scene, make, **c)), quality, "", None)
    return E.smaller(False, lambda **c: paced(scene, make, seconds(scene, make, **c)), quality, s.out_resolution, None)


def before(op, context, make: Make) -> bool:
    """Call at the top of a Make's ``invoke``: True = start it now (``op`` then says its time); False = a question was
    shown and the operator should end (CANCELLED)."""
    op_said[op.bl_idname] = ""
    if make.what == "PICTURE" and not getattr(op, "checked", False) and not bpy.app.background:
        from . import render_pace                       # task 0567: the temperature guard before the picture
        hot = render_pace.too_hot()
        if hot:
            render_pace.ask_hot(context, make, hot)
            return False
    if not active() or getattr(op, "checked", False):
        return True
    scene = context.scene
    secs = paced(scene, make, seconds(scene, make))   # task 0567: with the graphics card's rests
    if make.what == "EMAIL" and secs is None:
        _ask(context, make, None)
        return False
    if secs is None:
        return True
    _LAST[make.what if make.what != "VIDEO" else "VIDEO:" + make.anim] = (time.time(), E.words(secs))
    if make.what == "EMAIL" or E.asks(make.what != "PICTURE", secs):
        _ask(context, make, secs)
        return False
    if E.says(secs):
        op_said[op.bl_idname] = E.words(secs)
    return True


op_said: dict = {}                    # operator id -> "about 14 min on this PC" of the Make that just started


def said(op_id: str) -> str:
    """The time a Make said when it started ('' when quick or not known); taken once."""
    return op_said.pop(op_id, "")


def last_words(what: str) -> str:
    """The last estimate of a Make in this session ('' when none): "about 14 min on this PC"."""
    hit = _LAST.get(what)
    return hit[1] if hit else ""


def _ask(context, make: Make, secs: float | None) -> None:
    scene = context.scene
    token = uuid.uuid4().hex[:8]
    _PENDING.clear()                  # only the last question can be answered
    _PENDING[token] = make
    opts = choices(scene, make) if secs is not None else []
    raw = seconds(scene, make) if secs is not None else None
    what = {"PICTURE": "This picture", "VIDEO": "This video", "TURNTABLE": "This turntable video", "EMAIL": "This e-mail clip",
            "QUEUE": "The render queue"}.get(make.what, "This")
    title = f"{what} takes {E.words(secs)}" if secs is not None else what

    def draw(menu, _context):
        layout = menu.layout
        layout.operator_context = "EXEC_DEFAULT"
        from . import render_pace                  # task 0567: the graphics card for this render
        from . import server_link
        there = server_link.is_on()                # task 0878b: this PC's times and limits are not the server's
        if there:
            layout.label(text="It goes to the render server – the times here are this PC's", icon="NETWORK_DRIVE")
        if make.what == "EMAIL":
            import textwrap
            from . import email_clip
            for line in email_clip.card_lines(scene, make.props.get("mode")):
                for part in textwrap.wrap(line, width=48, replace_whitespace=False):
                    layout.label(text=part)
        std = render_pace.RP.short(render_pace.for_new_job())
        mine = "" if make.what in ("PICTURE", "QUEUE") or std == "Full speed" else f" – graphics card {std}"
        time_text = f" ({E.short(secs)})" if secs is not None else ""
        layout.operator("fresing.make_estimate_start", text=f"Start{mine}{time_text}", icon="PLAY").token = token
        for key, text, _tip in render_pace.question_rows(make.what):
            if key == "STANDARD" or there:
                continue                               # = Start above
            t = paced(scene, make, raw, key) if raw is not None else None
            o = layout.operator("fresing.make_estimate_start_paced", icon="MEMORY",
                                text=f"Start – graphics card {text}" + (f" ({E.short(t)})" if t else ""))
            o.token, o.key = token, key
        if opts:
            layout.separator()
            layout.label(text="Make it smaller:")
            for c in opts:
                o = layout.operator("fresing.make_smaller", text=f"{c.label} – about {E.short(c.seconds)}",
                                    icon={"PIECE": "SEQ_STRIP_DUPLICATE", "DRAFT": "SHADING_SOLID"}.get(
                                        c.key, "FULLSCREEN_EXIT"))
                o.token, o.what = token, c.key
        layout.separator()
        layout.operator("fresing.make_estimate_cancel", text="Cancel", icon="CANCEL")

    context.window_manager.popup_menu(draw, title=title, icon="TIME")


def pending(token: str) -> Make | None:
    return _PENDING.get(token)


def start(make: Make, checked: bool = True):
    """Start the Make again (from the question): ``checked`` = without measuring again."""
    if "_OT_" in make.op:                              # an operator's own bl_idname inside invoke: FRESING_OT_x
        cat, name = make.op.split("_OT_", 1)
        cat = cat.lower()
    else:
        cat, name = make.op.split(".", 1)
    fn = getattr(getattr(bpy.ops, cat), name)
    props = dict(make.props)
    props["checked"] = checked
    return fn("INVOKE_DEFAULT", **props)


def smaller(scene, make: Make, what: str) -> str:
    """Make it smaller: change the setting (the user's choice, kept in the project); returns what changed in words."""
    s = scene.fresing
    if make.what == "VIDEO":
        a = _anim(scene, make.anim)
        if a is None:
            return ""
        if what == "PIECE":
            choice = _piece_choice(scene, a)
            if choice is None:
                return ""
            fps, frames = _film(a)
            lo, hi = E.piece_seconds(*choice[1], fps, frames)
            a.piece_on = True
            a.piece_from, a.piece_to = lo, hi
            return f"Only a piece: {lo:.1f} – {hi:.1f} s"
        if what == "DRAFT":
            a.quality = "draft"
            return "Quality: Draft"
        if what == "HALF" and a.out_resolution in E.SMALLER_SIZE:
            a.out_resolution = E.SMALLER_SIZE[a.out_resolution]
            return f"Size: {E.SIZE_NAMES.get(a.out_resolution, a.out_resolution)}"
        return ""
    if make.what == "EMAIL":
        from . import email_clip
        half = E.EMAIL_SMALLER.get(email_clip.size_of(scene))
        if what == "HALF" and half:
            email_clip.set_size(scene, half)
            return f"Size: {email_clip.size_words(scene)}"
        return ""
    if make.what == "TURNTABLE":
        from . import turntable
        if what == "DRAFT":
            s.turntable_quality = "draft"
            return "Quality: Draft"
        a = turntable.find_animation(scene)
        if what == "HALF" and a is not None and a.out_resolution in E.SMALLER_SIZE:
            a.out_resolution = E.SMALLER_SIZE[a.out_resolution]
            return f"Size: {E.SIZE_NAMES.get(a.out_resolution, a.out_resolution)}"
        return ""
    if what == "DRAFT":
        s.quality = "draft"
        make.props["quality"] = "SETTING"
        return "Quality: Draft"
    if what == "HALF":
        if presets.FORMATS.get(s.out_format, {}).get("kind") == "paper":
            s.out_dpi = "150"
            return "150 dpi"
        if s.out_resolution in E.SMALLER_SIZE:
            s.out_resolution = E.SMALLER_SIZE[s.out_resolution]
            return f"Size: {presets.RESOLUTIONS[s.out_resolution]['label']}"
    return ""
