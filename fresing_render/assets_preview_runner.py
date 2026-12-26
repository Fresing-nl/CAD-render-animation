"""The two Draft pictures of "Use the new Fresing looks" (task 0359, see blender/ops_assets.py).

Started by the app as:
    blender --background --python assets_preview_runner.py -- <job folder> <package name>
or, with Blender as a Python module (tests):
    python assets_preview_runner.py <job folder> <package name>

``<job folder>/job.json`` names the COPY of the project (never the project itself), the camera, the pictures' size and
the project's source. The runner opens the copy, renders "now.png", makes the change in the copy
(``assets.apply(backup=False)``), renders "after.png" and writes ``result.json`` – then deletes the copy.
"""

import importlib
import json
import os
import sys
import time
import traceback


def _args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    return argv[0], argv[1]


def _write(folder: str, data: dict) -> None:
    tmp = os.path.join(folder, "result.json.tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    os.replace(tmp, os.path.join(folder, "result.json"))


def _draft(bpy, scene, job: dict, path: str) -> None:
    r, c = scene.render, scene.cycles
    r.engine = "CYCLES"
    c.device = "CPU"
    c.samples = int(job.get("samples", 8))
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.1
    c.use_denoising = True
    try:
        c.denoiser = "OPENIMAGEDENOISE"
    except TypeError:
        pass
    c.max_bounces = 4
    r.resolution_x, r.resolution_y = int(job["width"]), int(job["height"])
    r.resolution_percentage = 100
    r.use_motion_blur = False
    r.use_border = False
    r.use_simplify = True                              # a small picture: 2k pictures read at 512 px, a coarse sky map
    try:
        c.texture_limit_render = "512"
    except (AttributeError, TypeError):
        pass
    w = scene.world
    if w is not None and getattr(w, "cycles", None) is not None:
        try:
            w.cycles.sampling_method = "MANUAL"
            w.cycles.sample_map_resolution = 256
        except (AttributeError, TypeError):
            pass
    r.image_settings.file_format = "PNG"
    try:
        r.image_settings.color_depth = "8"
    except TypeError:
        pass
    r.filepath = path
    bpy.ops.render.render(write_still=True, scene=scene.name)


def main() -> int:
    folder, package = _args()
    t0 = time.time()
    out = {"ok": False, "error": "", "now": "", "after": "", "done": 0, "failed": 0}
    try:
        with open(os.path.join(folder, "job.json"), encoding="utf-8") as fh:
            job = json.load(fh)
        import bpy

        import addon_utils
        if "cycles" not in bpy.context.preferences.addons:
            addon_utils.enable("cycles", default_set=False)
        pkg = importlib.import_module(package)
        if not hasattr(bpy.types.Scene, "fresing"):
            pkg.register()
        assets = importlib.import_module(package + ".blender.assets")
        bpy.ops.wm.open_mainfile(filepath=job["blend"], load_ui=False)
        scene = bpy.data.scenes.get(job.get("scene", "")) or bpy.context.scene
        if bpy.context.window is not None:
            bpy.context.window.scene = scene
        cam = bpy.data.objects.get(job.get("camera", ""))
        if cam is not None:
            scene.camera = cam
        if job.get("source") and not getattr(scene.fresing, "assets_source", ""):
            assets._set_source(job["source"], job.get("version", ""))     # an unsaved project: what the app reads
        assets.forget()
        out["t_open"] = round(time.time() - t0, 2)
        now = os.path.join(folder, "now.png")
        _draft(bpy, scene, job, now)
        out["now"] = now
        out["t_now"] = round(time.time() - t0, 2)
        res = assets.apply(scene, backup=False)
        out["done"], out["failed"], out["note"] = len(res.done), len(res.failed), res.note
        after = os.path.join(folder, "after.png")
        _draft(bpy, scene, job, after)
        out["after"] = after
        out["ok"] = True
    except Exception as exc:  # noqa: BLE001 - the window says so in one line
        traceback.print_exc()
        out["error"] = str(exc) or exc.__class__.__name__
    out["seconds"] = round(time.time() - t0, 2)
    _write(folder, out)
    try:
        os.remove(job["blend"])
    except Exception:  # noqa: BLE001
        pass
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    code = main()
    if "--" not in sys.argv:            # module mode: exit with the code; Blender exits by itself
        sys.exit(code)
