"""Render settings, GPU selection and still renders."""

from __future__ import annotations

import errno
import functools
import os
import re
import shutil
import sys
import tempfile
import time

import bpy
import numpy as np

from ..core import gpu_choice, picture_file, presets
from ..core import render_time

QUALITY = {
    # samples, resolution %, adaptive threshold
    "draft": (48, 50, 0.05),
    "preview": (128, 100, 0.03),
    "final": (512, 100, 0.01),
    "best": (2048, 100, 0.005),
}

_DEVICE_ORDER = gpu_choice.ORDER              # OPTIX, CUDA, HIP, ONEAPI, METAL
_SEEN: dict = {}                              # task 0296: Cycles' devices, read once per start
LAST: dict = {"plan": None}                   # the last plan setup_gpu used (Settings > General > Graphics)


def _refresh(prefs) -> None:
    try:
        prefs.refresh_devices()
    except Exception:  # noqa: BLE001 - older Cycles add-ons
        prefs.get_devices()


def cycles_devices(prefs=None, fresh: bool = False) -> list:
    """Every GPU device Cycles can use, of every backend, as ``gpu_choice.Device`` (read once per start: switching
    through the backends starts their libraries)."""
    if "devices" in _SEEN and not fresh:
        return list(_SEEN["devices"])
    if prefs is None:
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
        except KeyError:
            return []
    found = []
    # In 5.2 refresh_devices scans *every* backend, and prefs.devices retains
    # cards from earlier starts. Ask once per backend for the live list.
    if hasattr(prefs, "get_device_list"):
        for backend in _DEVICE_ORDER:
            try:
                devices = prefs.get_device_list(backend)
            except (TypeError, RuntimeError) as exc:
                print(f"Fresing Render: could not read {backend} devices: {exc}")
                continue
            found.extend(gpu_choice.Device(kind, name, ident)
                         for name, kind, ident, *_ in devices if kind == backend)
        _SEEN["devices"] = found
        return list(found)
    for backend in _DEVICE_ORDER:
        try:
            prefs.compute_device_type = backend
        except TypeError:
            continue
        _refresh(prefs)
        found += [gpu_choice.Device(backend, d.name, d.id) for d in prefs.devices if d.type == backend]
    _SEEN["devices"] = found
    return list(found)


def known_devices() -> list | None:
    """Cycles' devices when they were read in this start, else None (a panel's draw must not read them)."""
    return list(_SEEN["devices"]) if "devices" in _SEEN else None


def setup_gpu(choice: str | None = None, prefs=None) -> str:
    """Use the graphics card (task 0296): the plan of ``core/gpu_choice.render_plan`` – only graphics cards when the
    PC has one (an AMD processor's built-in Radeon and the AMD card are both HIP devices, and Cycles ticks both), else
    what there is; or the device picked in Settings > General > Graphics. Returns a short description: "GPU (HIP):
    AMD Radeon RX 6700 XT (built-in AMD Radeon Graphics left out)" or "CPU"."""
    if prefs is None:
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
        except KeyError:
            return "CPU (Cycles add-on not loaded)"
    if choice is None:
        from . import gpu_choice as gpu_state
        choice = gpu_state.render_choice()
    plan = gpu_choice.render_plan(cycles_devices(prefs), choice)
    LAST["plan"] = plan
    if plan.gpu:
        if prefs.compute_device_type != plan.backend:
            prefs.compute_device_type = plan.backend
        if not hasattr(prefs, "get_device_list"):
            _refresh(prefs)
        for d in prefs.devices:
            _set(d, "use", d.id in plan.ids)
        return plan.text()
    try:
        _set(prefs, "compute_device_type", "NONE")
    except TypeError:
        pass
    return "CPU"


def _set(data, attr: str, value) -> None:
    """Assign only when the value changes: every assignment runs Blender's update code,
    and changing e.g. the render engine stops running preview jobs."""
    try:
        if getattr(data, attr) == value:
            return
    except AttributeError:
        pass
    setattr(data, attr, value)


PREVIEW_SAMPLES = 64


def preview_settings(scene) -> None:
    """Common to every 3D view of this scene. Avoid touching still quality,
    output size, world nodes and animation when restoring a saved view."""
    c = scene.cycles
    gpu = setup_gpu().startswith("GPU") and scene.fresing.use_gpu
    _set(c, "device", "GPU" if gpu else "CPU")
    _set(c, "preview_samples", PREVIEW_SAMPLES)
    _set(c, "use_preview_denoising", True)
    if hasattr(c, "preview_denoising_use_gpu"):
        _set(c, "preview_denoising_use_gpu", gpu)
    _set(scene.render, "engine", "CYCLES")


def preview_device(scene) -> tuple[str, bool]:
    """Read the selected devices without starting a driver from a draw function."""
    plan = LAST["plan"]
    if scene.cycles.device == "GPU" and plan and plan.gpu:
        return " + ".join(dict.fromkeys(gpu_choice.short(n) for n in plan.names)), False
    return "Processor", bool(known_devices())


def apply_output(scene, s) -> presets.OutputSize:
    size = presets.compute(s.out_format, s.out_resolution, s.out_orientation, int(s.out_dpi),
                           s.out_bleed_mm if s.out_use_bleed else 0.0, s.out_custom_w, s.out_custom_h)
    r = scene.render
    _set(r, "resolution_x", size.width)
    _set(r, "resolution_y", size.height)
    _set(r, "resolution_percentage", 100)
    _set(r, "pixel_aspect_x", 1.0)
    _set(r, "pixel_aspect_y", 1.0)
    return size


def apply_quality(scene, quality: str, use_gpu: bool = True) -> str:
    from . import weather_fx
    weather_fx.render_quality(scene, quality)
    samples, pct, threshold = QUALITY.get(quality, QUALITY["final"])
    c = scene.cycles
    _set(scene.render, "engine", "CYCLES")
    device = setup_gpu() if use_gpu else "CPU"
    _set(c, "device", "GPU" if device.startswith("GPU") else "CPU")
    _set(c, "samples", samples)
    _set(c, "use_adaptive_sampling", True)
    _set(c, "adaptive_threshold", threshold)
    _set(c, "use_denoising", True)
    try:
        _set(c, "denoiser", "OPENIMAGEDENOISE")
    except TypeError:
        pass
    if hasattr(c, "denoising_use_gpu"):          # Blender's default denoises on the processor
        _set(c, "denoising_use_gpu", device.startswith("GPU"))
    _set(c, "max_bounces", 12)
    _set(c, "diffuse_bounces", 4)
    _set(c, "transmission_bounces", 12)
    _set(c, "glossy_bounces", 6)
    _set(c, "caustics_reflective", True)
    _set(c, "caustics_refractive", True)
    _set(c, "use_light_tree", True)              # (a picture inside a hall: ``maker_lamps.sync_for_render``)
    _set(scene.render, "resolution_percentage", pct)
    from . import view_colours
    view_colours.apply(scene)                    # task 0855a: the project's own colour view
    from . import round_edges                    # task 0855b: in for Final and Best, out for every other quality
    round_edges.for_quality(scene, quality)
    return device


@functools.lru_cache(maxsize=1)
def pictures_dir() -> str:
    """The user's Pictures folder (on Windows asked from the system: OneDrive may have moved it).
    Asked once per session: each ctypes structure type made here stays in memory for good."""
    if sys.platform == "win32":
        try:
            import ctypes
            import uuid
            from ctypes import wintypes

            class GUID(ctypes.Structure):
                _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD), ("Data3", wintypes.WORD),
                            ("Data4", ctypes.c_ubyte * 8)]

            u = uuid.UUID("33E28130-4E1E-4676-835A-98395C3BC3BB")      # FOLDERID_Pictures
            guid = GUID(u.fields[0], u.fields[1], u.fields[2], (ctypes.c_ubyte * 8)(*u.bytes[8:]))
            path = ctypes.c_wchar_p()
            shell32 = ctypes.WinDLL("shell32")
            shell32.SHGetKnownFolderPath.argtypes = [ctypes.POINTER(GUID), wintypes.DWORD, wintypes.HANDLE,
                                                     ctypes.POINTER(ctypes.c_wchar_p)]
            shell32.SHGetKnownFolderPath.restype = ctypes.c_long
            if shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(path)) == 0 and path.value:
                result = path.value
                ctypes.windll.ole32.CoTaskMemFree(path)
                if os.path.isdir(result):
                    return result
        except Exception:
            pass
    return os.path.join(os.path.expanduser("~"), "Pictures")


# Animation frames (Cycles): measured on the EGR line, interior close-up: 44 % less render
# time, mean difference 1.3/255 against the still settings (no caustics, fewer bounces,
# adaptive sampling stops a bit earlier). Fast GI was tried and darkened the image.
MOTION = {"caustics_reflective": False, "caustics_refractive": False, "max_bounces": 8,
          "diffuse_bounces": 3, "glossy_bounces": 4, "transmission_bounces": 8}
MOTION_THRESHOLD_FACTOR = 5.0 / 3.0          # preview 0.03 -> 0.05


def apply_motion_settings(scene) -> None:
    """Cycles settings for animation frames, on top of apply_quality."""
    c = scene.cycles
    for key, value in MOTION.items():
        _set(c, key, value)
    _set(c, "adaptive_threshold", round(min(0.1, c.adaptive_threshold * MOTION_THRESHOLD_FACTOR), 4))


QUALITY_NAMES = {"draft": "Draft", "preview": "Preview", "final": "Final", "best": "Best"}
SPEED_FILE = "fresing_render_speed.json"      # task 0444: how fast this PC rendered its last picture


def size_line(s, size=None, quality: str | None = None) -> str:
    """The Picture's size line (task 0444, B2 row 13): names the size that is SAVED – "960 × 540 px – Draft saves
    half: 480 × 270" at Draft, "1920 × 1080 px  (2.1 MP)" at the other qualities."""
    if size is None:
        size = picture_size(s)
    q = quality or getattr(s, "quality", "final")
    pct = QUALITY.get(q, QUALITY["final"])[1]
    return render_time.size_words(size.width, size.height, pct, QUALITY_NAMES.get(q, q.title()))


def picture_size(s) -> presets.OutputSize:
    return presets.compute(s.out_format, s.out_resolution, s.out_orientation, int(s.out_dpi),
                           s.out_bleed_mm if s.out_use_bleed else 0.0, s.out_custom_w, s.out_custom_h)


def saved_size(s, quality: str) -> tuple[int, int]:
    size = picture_size(s)
    pct = QUALITY.get(quality, QUALITY["final"])[1]
    return size.width * pct // 100, size.height * pct // 100


def _speed_path() -> str:
    return os.path.join(bpy.utils.user_resource("CONFIG"), SPEED_FILE)


def speed_kind(device: str) -> str:
    return "gpu" if str(device).startswith("GPU") else "cpu"


def remember_speed(device: str, speed: dict | None) -> None:
    """Keep how fast this PC rendered its last picture (``render_time.speed_of``), for the next picture's estimate."""
    if not speed:
        return
    import json
    path = _speed_path()
    try:
        data = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
        if not isinstance(data, dict):
            data = {}
        data[speed_kind(device)] = {"rate": float(speed["rate"]), "setup": float(speed.get("setup", 0.0))}
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
    except (OSError, ValueError, TypeError, KeyError) as exc:      # an estimate must never fail a render
        print("Fresing Render: the render speed was not kept:", exc)


def known_speed(use_gpu: bool) -> dict | None:
    """The kept speed for the graphics card (use_gpu) or the processor; None before the first picture."""
    import json
    path = _speed_path()
    try:
        data = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
        v = data.get("gpu" if use_gpu else "cpu") if isinstance(data, dict) else None
        if isinstance(v, dict) and float(v.get("rate", 0)) > 0:
            return {"rate": float(v["rate"]), "setup": float(v.get("setup", 0.0))}
    except (OSError, ValueError, TypeError):
        pass
    return None


def plan_line(s, quality: str | None = None) -> str:
    """Make > Picture's line before it starts (task 0444 row 2): "Final, 1920 × 1080 – about 6 min (from your last
    picture)"."""
    q = quality or s.quality
    w, h = saved_size(s, q)
    samples = QUALITY.get(q, QUALITY["final"])[0]
    secs = render_time.expected_seconds(known_speed(bool(s.use_gpu)), samples, w, h)
    return render_time.plan_words(QUALITY_NAMES.get(q, q.title()), w, h, secs)


def saved_note(path: str) -> str:
    """The status line after a picture was saved (task 0444 row 12): an unsaved project's picture goes to Pictures, and
    the line says so."""
    from ..core import customer as outputs
    if outputs.is_customer_folder(os.path.dirname(path)):     # task 0516: "Saved to <project> – for the customer: …"
        return outputs.saved_words(path)
    return render_time.saved_words(path, pictures_dir(), bool(bpy.data.filepath), os.sep)


def default_output_dir(scene=None) -> str:
    """THE folder outputs go to (task 0272): the project's own folder when one was typed in, else its export place
    (Fresing Settings > Exports; the standard is 'Renders' next to the project, Pictures\\Fresing Render before it
    is saved). Every output asks here – no output builds its own path."""
    from . import locations
    return locations.output_dir(scene if scene is not None else bpy.context.scene)


def output_dir(scene) -> str:
    return default_output_dir(scene)


def finished_dir(scene=None) -> str:
    """Task 0516 (S1): where a FINISHED output goes – ``<project> – for the customer`` next to a saved project on the
    standard place (Fresing Settings > Exports: Next to the project); an own folder, another place or a project not
    saved yet: the outputs' folder as before. Working files (Draft, Time tests, quick looks, frames) keep
    ``default_output_dir``."""
    from ..core import customer as outputs
    from . import locations
    scene = scene if scene is not None else bpy.context.scene
    s = getattr(scene, "fresing", None)
    own = getattr(s, "out_folder", "") if s is not None else ""
    return outputs.finished_folder(locations.output_dir(scene), locations._project_file(), locations.place_of(scene).key,
                                   own)


def dir_for(scene, kind: str, quality: str = "final") -> str:
    """The folder an output of this kind and quality goes to (task 0516)."""
    from ..core import customer as outputs
    return outputs.folder_for(kind, quality, default_output_dir(scene), finished_dir(scene))


def _safe(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", text).strip("_") or "render"


def _stem(scene) -> str:
    """The project's name for output files: the saved file's name, else the model's."""
    from . import locations
    stem = os.path.splitext(os.path.basename(locations._project_file()))[0]     # task 0706: not "1281_autosave"
    if not stem:
        from . import build
        roots = build.model_roots(scene)
        src = roots[0].get(build.PROP_SOURCE, "") if roots else ""
        stem = os.path.splitext(os.path.basename(src))[0] or "model"
    return _safe(stem)


def view_output_path(scene, s, when: float | None = None, quality: str | None = None) -> str:
    """Task 0308: the file of Render this view – ``<project>_View_<date>-<time>`` in the outputs' folder, never an
    earlier file. Task 0516: a finished picture (not Draft) goes to the customer folder."""
    folder = dir_for(scene, "VIEW", quality or s.quality)       # (made when the picture is saved, task 0822)
    ext = ".jpg" if s.out_file_type == "JPEG" else ".png"
    base = f"{_stem(scene)}_View_{time.strftime('%Y-%m-%d_%H%M%S', time.localtime(when))}"
    return free_name(os.path.join(folder, base + ext))


free_name = picture_file.free_name           # ``path``, or the first ``_002`` … that is not there yet


def output_path(scene, s, suffix: str = "", finished: bool = False) -> str:
    """``finished`` (task 0516): a finished picture – it goes to the customer folder (``finished_dir``)."""
    folder = finished_dir(scene) if finished else default_output_dir(scene)     # (made when it is saved, task 0822)
    stem = _stem(scene)
    cam = _safe(scene.camera.name) if scene.camera else "view"
    ext = ".jpg" if s.out_file_type == "JPEG" else ".png"
    pct = scene.render.resolution_percentage
    w = scene.render.resolution_x * pct // 100
    h = scene.render.resolution_y * pct // 100
    base = f"{stem}_{cam}_{w}x{h}{suffix}"
    return free_name(os.path.join(folder, base + ext))           # never overwrite an earlier render


def _composite_over_color(png_path: str, color_srgb, out_path: str, file_type: str) -> None:
    """Put a transparent render on an exact background colour (no tone mapping on the colour).

    The input is an 8-bit PNG straight from the renderer (display values); it is read
    as data so Blender does not convert it, and written back as display values.
    """
    img = bpy.data.images.load(png_path, check_existing=False)
    res = None
    try:
        img.colorspace_settings.is_data = True
        w, h = img.size
        if not w or not h:                               # (a full disk cut it off: Blender loads it without a word)
            raise picture_file.Broken("the rendered picture is cut off")
        px = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(h, w, 4)
        a = px[:, :, 3:4]
        bg = np.array(color_srgb[:3], dtype=np.float32).reshape(1, 1, 3)
        rgb = px[:, :, :3] * a + bg * (1 - a)
        out = np.concatenate([rgb, np.ones((h, w, 1), np.float32)], axis=2)
        res = bpy.data.images.new("fr_out", w, h, alpha=False)
        res.colorspace_settings.is_data = True
        res.pixels.foreach_set(out.ravel())
        res.filepath_raw = out_path
        res.file_format = "JPEG" if file_type == "JPEG" else "PNG"
        res.save()
    finally:
        if res is not None:
            bpy.data.images.remove(res)
        bpy.data.images.remove(img)


def linear_to_srgb(c: float) -> float:
    return c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def needs_composite(s) -> bool:
    return s.background == "COLOR" or s.out_file_type == "JPEG"


def prepare_still(scene, s, quality: str) -> tuple[str, str, str]:
    """``_prepare_still``; when it fails the Close-up forms it made go again (task 0918)."""
    try:
        return _prepare_still(scene, s, quality)
    except BaseException:
        from . import close_up, round_edges
        round_edges.off()
        close_up.drop()
        raise


def _prepare_still(scene, s, quality: str) -> tuple[str, str, str]:
    """Set up output, quality, world and file settings. Returns (final path, file to render to, device)."""
    from . import review_try, world

    review_try.gate(scene, "The render")         # task 0777: a picture never shows a tried value as if it counted
    if scene.camera is None:
        raise RuntimeError("No camera: add a camera first")
    apply_output(scene, s)
    device = apply_quality(scene, quality, s.use_gpu)
    world.apply(scene, s)
    from . import ship_moves
    ship_moves.check_water(scene)               # Fit can move the sea after Build
    from . import soil                               # task 0861b: the live ground at the frame shown
    soil.sync_for_render(scene)
    from . import section                        # cut-away in step here, on the main thread (bug hunt 0118 row 15)
    section.sync_for_render(scene)
    from . import ground_pieces                      # task 0800: the terrain's tufts, stones, clods near the camera
    ground_pieces.sync_for_render(scene)
    from . import rails                              # task 0904b: the stones of railway tracks near the camera
    rails.sync_for_render(scene)
    from . import shore_maps                         # task 0842b: the waves on the terrain's own coast
    shore_maps.sync_for_render(scene)
    from . import maker_lamps                        # task 0820c: the hall's lamps as they are cheapest for this camera
    maker_lamps.sync_for_render(scene)
    from . import moving_water                       # task 0862b: the water at this frame worked out to the end
    moving_water.sync(scene)
    from . import cameras
    cameras.update_blur(scene.camera, scene)   # the camera may have been moved by hand since
    from . import vehicle_blur                       # task 0847e: a drive's motion blur, as its film has it at this frame
    vehicle_blur.apply(scene, scene.frame_current)
    from . import close_up                           # task 0918: what stands close to the camera, last: at the picture's size
    close_up.still(scene)
    from ..core import customer as outputs
    final = output_path(scene, s, "" if quality == "final" else f"_{quality}",
                        finished=outputs.is_finished("STILL", quality))
    r = scene.render
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    # 8-bit when the image is composited afterwards (exact colours); 16-bit otherwise
    r.image_settings.color_depth = "8" if needs_composite(s) else "16"
    if s.background == "COLOR":
        r.film_transparent = True
    target = final + ".tmp.png" if needs_composite(s) else final
    return final, target, device


def finish_still(scene, s, rendered: str, final: str, watermark: bool | None = None) -> str:
    """Composite the background colour / convert to JPEG where needed, then the logo and the watermark
    (task 0018). ``watermark``: None = as the switch in 6 Animation > Watermark says. Task 0835b: ``final`` is only
    written once the picture is whole; returns where it is (another name when an older picture there is held open)."""
    from . import video
    like = _like(recipe(scene, s))

    def make(work: str) -> str:
        copy = os.path.join(work, "rendered.png")
        if not os.path.exists(rendered):
            raise RuntimeError("Blender wrote no file")
        try:
            size = picture_file.check(rendered)
        except picture_file.Broken as exc:
            raise _full_or(exc, os.path.dirname(os.path.abspath(rendered)), _room(scene)) from exc
        shutil.copyfile(rendered, copy)
        return _finished(scene, like, copy, size, video.finishing_for_still(scene, s.wm_on if watermark is None else watermark))
    whole = False
    try:
        out = _make_and_put(scene, make, final, replace=True)
        whole = True
        return out
    finally:
        if rendered != final or not (whole or _is_whole(rendered)):
            _remove(rendered)


def _finish_still_file(scene, s, rendered: str, final: str) -> None:
    if s.background == "COLOR":
        col = tuple(linear_to_srgb(c) for c in s.background_color[:3])
        _composite_over_color(rendered, col, final, s.out_file_type)
        os.remove(rendered)
        scene.render.film_transparent = False
    elif s.out_file_type == "JPEG":
        _composite_over_color(rendered, (1, 1, 1), final, "JPEG")
        os.remove(rendered)
    elif rendered != final:
        os.replace(rendered, final)


# ---------------------------------------------------------------------------
# task 0822: the picture in memory -> a file, from what was chosen when it was rendered
# ---------------------------------------------------------------------------

_VIEW_KEYS = ("view_transform", "look", "exposure", "gamma")


def recipe(scene, s) -> dict:
    """How this picture is written, kept as plain values: Save picture… uses them when the settings moved on (Render
    this view puts its borrowed file type and light back). ``fin`` (logo, labels, watermark) is worked out when the
    render ended, while its camera is still there: ``add_finishing``."""
    return {"file_type": s.out_file_type, "background": s.background, "color": tuple(s.background_color[:3]),
            "depth": "8" if needs_composite(s) else "16", "fin": None,
            "view": {k: getattr(scene.view_settings, k) for k in _VIEW_KEYS}}


def add_finishing(scene, rcp: dict) -> None:
    from . import video
    rcp["fin"] = video.finishing_for_still(scene, scene.fresing.wm_on)


def ending(rcp: dict) -> str:
    return ".jpg" if rcp["file_type"] == "JPEG" else ".png"


def _like(rcp: dict):
    """A recipe as the settings ``_finish_still_file`` reads."""
    from types import SimpleNamespace
    return SimpleNamespace(out_file_type=rcp["file_type"], background=rcp["background"], background_color=rcp["color"])


def _remove(path: str) -> None:
    try:
        os.remove(path)
    except OSError:
        pass


def _is_whole(path: str) -> bool:
    try:
        picture_file.check(path)
    except (OSError, picture_file.Broken):
        return False
    return True


def _finished(scene, like, rendered: str, size: tuple, fin) -> str:
    """The rendered PNG in a working folder -> the finished picture beside it (background, JPEG, logo …), read whole."""
    from . import video
    made = os.path.join(os.path.dirname(rendered), "picture" + (".jpg" if like.out_file_type == "JPEG" else ".png"))
    _finish_still_file(scene, like, rendered, made)
    picture_file.check(made, size)
    if fin is not None:
        video.finish_picture(made, fin, like.out_file_type)
        picture_file.check(made, size)
    return made


def _room(scene) -> int:
    """The picture's bytes without any packing: with less free than this, a file that came out short met a full disk."""
    r = scene.render
    return 8 * (r.resolution_x * r.resolution_percentage // 100) * (r.resolution_y * r.resolution_percentage // 100)


def _full_or(exc: Exception, folder: str, room: int) -> Exception:
    """``exc``, or "the disk is full" when ``folder`` has no room for a picture (Blender itself does not say)."""
    if isinstance(exc, OSError) and exc.errno is not None:
        return exc
    free = picture_file.free_space(folder)
    return OSError(errno.ENOSPC, os.strerror(errno.ENOSPC), folder) if free is not None and free < room else exc


def _make_and_put(scene, make, final: str, replace: bool) -> str:
    """Task 0835b: ``make(working folder)`` makes the finished picture and returns its file; it is brought to ``final``
    whole or not at all. The working folder is the PC's own temporary one; when that has no room, one beside the target."""
    room = _room(scene)
    places = [os.path.dirname(os.path.abspath(final))]
    try:
        temp = tempfile.gettempdir()
        free = picture_file.free_space(temp)
        places.insert(1 if free is not None and free < 3 * room else 0, temp)
    except OSError:                                      # no temporary folder that works
        pass
    error = None
    for place in places:
        work = ""
        try:
            work = tempfile.mkdtemp(prefix=".fr_saving_", dir=place)
            made = make(work)
        except Exception as exc:  # noqa: BLE001 - the other place may have the room
            error = _full_or(exc, place, room)
            if work:
                shutil.rmtree(work, ignore_errors=True)
            continue
        try:
            return picture_file.put(made, final, replace)
        finally:
            shutil.rmtree(work, ignore_errors=True)
    raise error


def write_picture(scene, rcp: dict, final: str, replace: bool = False) -> str:
    """Write the picture Blender holds for this scene to ``final`` (background, JPEG, logo, labels, watermark); returns
    the file. ``replace``: over an older picture of that name; else – and when that one is open in another program – the
    next free name. Raises when the file is refused: an older picture is as it was, nothing half is left behind."""
    img = bpy.data.images.get("Render Result")
    if img is None:
        raise RuntimeError("the picture is not in memory any more")
    like = _like(rcp)
    r, vs = scene.render, scene.view_settings
    im = r.image_settings
    kept = [(im, k, getattr(im, k)) for k in ("file_format", "color_mode", "color_depth")]
    kept += [(vs, k, getattr(vs, k)) for k in _VIEW_KEYS] + [(r, "film_transparent", r.film_transparent)]

    def make(work: str) -> str:
        _set(im, "file_format", "PNG")
        _set(im, "color_mode", "RGBA")
        _set(im, "color_depth", rcp["depth"])
        for k, v in rcp["view"].items():
            _set(vs, k, v)
        rendered = os.path.join(work, "rendered.png")
        img.save_render(rendered, scene=scene)
        if not os.path.exists(rendered):
            raise RuntimeError("Blender wrote no file")
        return _finished(scene, like, rendered, picture_file.check(rendered), rcp.get("fin"))
    try:
        return _make_and_put(scene, make, final, replace)
    finally:
        for data, k, v in kept:
            try:
                _set(data, k, v)
            except (TypeError, ValueError, AttributeError):
                pass


def rescue_dir() -> str:
    """Where a picture goes when its own folder refuses it."""
    return os.path.join(pictures_dir(), "Fresing Render")


def save_picture(scene, rcp: dict, final: str) -> tuple[str, str]:
    """Save the finished picture to ``final``; when that folder refuses it, to Pictures\\Fresing Render. Returns (the
    file, '' or why its own folder refused it); raises when both refused."""
    from . import last_picture
    try:
        picture_file.make_folder(os.path.dirname(final))
        return write_picture(scene, rcp, final), ""      # (a name taken while it rendered: the next free one)
    except Exception as exc:  # noqa: BLE001 - rights, a drive that is gone, a folder Windows guards, a full disk
        last_picture.log(f"{final} was refused: {exc!r}")
        why, folder = last_picture.reason(exc), rescue_dir()
        if os.path.normpath(folder) == os.path.normpath(os.path.dirname(final)):
            raise
        first = exc
    try:
        picture_file.make_folder(folder)
        path = write_picture(scene, rcp, os.path.join(folder, os.path.basename(final)))
    except Exception as exc:  # noqa: BLE001
        last_picture.log(f"{folder} was refused too: {exc!r}")
        raise first from exc
    return path, why


def write_frame(scene) -> None:
    """Render a still or film frame without requiring a graphics context for CPU jobs."""
    r = scene.render
    # Cycles and the compositor pick devices independently. Even a compute card on a
    # Linux server need not have EGL. Blender can abort before returning to Python.
    cpu = r.engine == "CYCLES" and scene.cycles.device == "CPU"
    fallback = (cpu or (bpy.app.background and sys.platform == "linux")) and (
        scene.compositing_node_group is not None and r.use_compositing and r.compositor_device == "GPU")
    if fallback:
        r.compositor_device = "CPU"
    try:
        bpy.ops.render.render(write_still=True, scene=scene.name)
    finally:
        if fallback:
            r.compositor_device = "GPU"


def render_still(scene, s, quality: str = "final", filepath: str | None = None,
                 watermark: bool | None = None) -> dict:
    """Render the active camera to a file and wait for it (scripts, self-test, background mode)."""
    final, _target, device = prepare_still(scene, s, quality)
    if filepath:
        final = filepath
    target = final + ".tmp.png"                          # never straight over an older picture (task 0835b)
    r = scene.render
    t0 = time.time()
    try:
        r.filepath = target
        os.makedirs(os.path.dirname(os.path.abspath(final)), exist_ok=True)
        write_frame(scene)
    finally:
        from . import close_up, round_edges
        round_edges.off()
        close_up.drop()
    final = finish_still(scene, s, target, final, watermark)
    from . import last_picture
    last_picture.ended(scene, "saved", saved_note(final), path=final)
    return {"path": final, "seconds": round(time.time() - t0, 1), "device": device,
            "size": (r.resolution_x * r.resolution_percentage // 100, r.resolution_y * r.resolution_percentage // 100)}
