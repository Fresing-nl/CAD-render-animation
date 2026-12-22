"""Study 0793, the yardstick: runs INSIDE the installed Fresing Render, with a window, on one test project.

  blender.exe -p 0 0 2560 1440 --app-template fresing_render project.blend --python yardstick.py -- <result.json> <pictures folder>

Live pictures: the 3D view through the study's camera, turned 3 degrees a picture as a mouse turn draws it, one pixel
read back so the clock stops only when the graphics card is done: Solid, Material preview's engine EEVEE, and EEVEE while
a joint moves. Cycles draws its live view on its own threads, so its speed is measured as pictures of the same size at
1 and 16 samples with everything kept in memory. Two stills for the comparison: EEVEE and Cycles, same camera.
Nothing is saved; the app is closed at the end.
"""
import json
import math
import os
import statistics
import sys
import time
import traceback

import bpy

OUT, PICS = sys.argv[sys.argv.index("--") + 1:][:2]
T0 = time.perf_counter()
S = {"first": None}
SIZE = tuple(int(v) for v in os.environ.get("FR0793_SIZE", "2560x1440").split("x"))
R = {"program": "Fresing Render", "blender": bpy.app.version_string, "notes": []}


def save(done=False):
    R["done"] = done
    with open(OUT + ".part", "w", encoding="utf-8") as fh:
        json.dump(R, fh, indent=1)
    for _ in range(40):
        try:
            os.replace(OUT + ".part", OUT)
            return
        except OSError:
            time.sleep(0.1)


def view():
    best = None
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == "VIEW_3D":
                r = next(r for r in a.regions if r.type == "WINDOW")
                if best is None or r.width * r.height > best[2].width * best[2].height:
                    best = (w, a, r)
    return best


def on_draw():
    if S["first"] is None:
        S["first"] = time.perf_counter()
    try:
        import gpu
        fb = gpu.state.active_framebuffer_get()
        fb.read_color(0, 0, 1, 1, 4, 0, "UBYTE")
    except Exception:  # noqa: BLE001
        R["no read back"] = True


HANDLE = bpy.types.SpaceView3D.draw_handler_add(on_draw, (), "WINDOW", "POST_PIXEL")


def draw(w, a, r):
    r.tag_redraw()
    with bpy.context.temp_override(window=w, area=a, region=r):
        t = time.perf_counter()
        bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
        return (time.perf_counter() - t) * 1000


def numbers(ms):
    s = sorted(ms)
    med = statistics.median(s)
    return {"n": len(s), "median_ms": round(med, 2), "slowest10_ms": round(statistics.mean(s[int(len(s) * .9):]), 2),
            "pictures_per_s": round(1000 / med, 1)}


def turning(w, a, r, cam, pivot, n, budget=25.0):
    """The camera turned about the model's middle, seen through the camera; stops after ``budget`` seconds."""
    from mathutils import Matrix
    m0 = cam.matrix_world.copy()
    P = Matrix.Translation(pivot)
    out, t = [], time.perf_counter()
    for k in range(n):
        cam.matrix_world = P @ Matrix.Rotation(math.radians(3 * (k + 1)), 4, "Z") @ P.inverted() @ m0
        out.append(draw(w, a, r))
        if time.perf_counter() - t > budget and len(out) >= 5:
            break
    cam.matrix_world = m0
    return numbers(out)


def joint_name(sc):
    names = [j.name for j in sc.fresing.joints]
    return next((n for want in ("Slew", "Carousel") for n in names if n.endswith(want)), names[0] if names else "")


def moving(w, a, r, sc, n=60, budget=20.0):
    """A joint moved a little before every picture: the joint's own value, as the slider sets it."""
    name = joint_name(sc)
    j = next((x for x in sc.fresing.joints if x.name == name), None)
    if j is None:
        return None
    motion, axis = j.motion, 2
    prop = motion.get("fr_value")
    if prop is None:
        R["notes"].append("the joint has no value to set")
        return None
    v0, out, t = float(prop), [], time.perf_counter()
    for k in range(n):
        t1 = time.perf_counter()
        motion["fr_value"] = v0 + math.radians(1.0) * (k + 1)
        motion.update_tag(refresh={"OBJECT", "DATA"})
        draw(w, a, r)
        out.append((time.perf_counter() - t1) * 1000)
        if time.perf_counter() - t > budget and len(out) >= 5:
            break
    motion["fr_value"] = v0
    motion.update_tag(refresh={"OBJECT", "DATA"})
    d = numbers(out)
    d["joint"] = name
    return d


def gpu_on(sc):
    p = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            p.compute_device_type = kind
            p.refresh_devices()
        except TypeError:
            continue
        got = [d for d in p.devices if d.type == kind]
        if got:
            for d in p.devices:
                d.use = d.type == kind
            sc.cycles.device = "GPU"
            return kind + " " + got[0].name
    sc.cycles.device = "CPU"
    return "CPU"


def still(sc, engine, path, samples=None):
    sc.render.engine = engine
    if engine == "CYCLES" and samples:
        sc.cycles.samples = samples
        sc.cycles.use_adaptive_sampling = samples > 16
        sc.cycles.adaptive_threshold = 0.01
        sc.cycles.use_denoising = True
    sc.render.filepath = path or ""
    t = time.perf_counter()
    bpy.ops.render.render(write_still=bool(path))
    return round(time.perf_counter() - t, 2)


def keep_live(w, a, r, name):
    """What the live view shows, as a picture: Blender's own "Render viewport" (the view's shading, 16 passes)."""
    rd = bpy.context.scene.render
    rd.filepath = os.path.join(PICS, name)
    with bpy.context.temp_override(window=w, area=a, region=r):
        bpy.ops.render.opengl(write_still=True, view_context=True)


def stage(text):
    R["stage"] = text
    save()


def bare():
    """Only the picture: the panels and headers of the main view away (from a timer, once the app has settled)."""
    stage("panels away")
    sp = view()[1].spaces.active
    for reg in ("show_region_header", "show_region_toolbar", "show_region_ui", "show_region_tool_header"):
        if hasattr(sp, reg):
            setattr(sp, reg, False)


def measure():
    import gpu
    from mathutils import Matrix
    sc = bpy.context.scene
    cam = sc.camera
    w, a, r = view()
    sp = a.spaces.active
    stage("measuring")
    sp.overlay.show_overlays = False
    sp.show_gizmo = False
    sp.region_3d.view_perspective = "CAMERA"
    rd = sc.render
    rd.resolution_x, rd.resolution_y, rd.resolution_percentage = *SIZE, 100
    rd.image_settings.file_format = "PNG"
    with open(os.path.join(os.path.dirname(bpy.data.filepath), "model.json"), encoding="utf-8") as fh:
        info = json.load(fh)
    c = info["camera"]["target"]
    R.update(model=info["model"], parts=info["parts"], triangles=info["triangles"], window=[w.width, w.height],
             card=gpu.platform.renderer_get(), first_picture_s=round(S["first"] - T0, 1))
    sp.shading.type = "SOLID"
    with bpy.context.temp_override(window=w, area=a, region=r):
        bpy.ops.view3d.view_center_camera()            # the camera's picture fills the view
    for _ in range(3):
        draw(w, a, r)
    R["view"] = [r.width, r.height]
    R["solid"] = turning(w, a, r, cam, c, 60)
    save()
    ee = sc.eevee
    for k, v in (("use_raytracing", True), ("use_shadows", True), ("taa_samples", 16)):
        if hasattr(ee, k):
            setattr(ee, k, v)
    if os.environ.get("FR0793_PASSES"):                # a machine without a graphics card: only to see that it runs
        ee.taa_render_samples = ee.taa_samples = int(os.environ["FR0793_PASSES"])
    stage("EEVEE still")
    # the still first: it waits until EEVEE's shaders are made, the live view would show an unfinished picture instead
    os.makedirs(PICS, exist_ok=True)
    R["eevee_still_first_s"] = still(sc, "BLENDER_EEVEE", os.path.join(PICS, "eevee.png"))
    R["eevee_still_s"] = still(sc, "BLENDER_EEVEE", os.path.join(PICS, "eevee.png"))
    save()
    stage("EEVEE live")
    t = time.perf_counter()
    sp.shading.type = "RENDERED"
    warm = [draw(w, a, r) for _ in range(5)]
    R["eevee_first_ms"] = round(warm[0])
    # shaders are made in the background: wait until the pictures stop getting slower / faster (at most 60 s)
    while time.perf_counter() - t < 60:
        draw(w, a, r)
        if hasattr(bpy.app, "is_job_running") and not bpy.app.is_job_running("SHADER_COMPILATION") and \
                time.perf_counter() - t > 8:
            break
    R["eevee_ready_s"] = round(time.perf_counter() - t, 1)
    keep_live(w, a, r, "eevee_live.png")
    R["eevee"] = turning(w, a, r, cam, c, 60)
    save()
    stage("EEVEE, joint moving")
    R["eevee_joint"] = moving(w, a, r, sc)
    save()
    sp.shading.type = "SOLID"
    R["solid_joint"] = moving(w, a, r, sc)
    save()
    stage("Cycles")
    R["cycles_device"] = gpu_on(sc)
    rd.use_persistent_data = True
    if hasattr(sc.cycles, "denoising_use_gpu"):
        sc.cycles.denoising_use_gpu = True
    R["cycles_first_s"] = still(sc, "CYCLES", "", 1)
    m0, P = cam.matrix_world.copy(), Matrix.Translation(c)
    for n, times in ((1, 5), (16, 3)):
        got = []
        for k in range(times):
            cam.matrix_world = P @ Matrix.Rotation(math.radians(3 * (k + 1)), 4, "Z") @ P.inverted() @ m0
            got.append(still(sc, "CYCLES", "", n))
            if sum(got) > 40:
                break
        cam.matrix_world = m0
        R[f"cycles_{n}_samples_s"] = round(statistics.median(got), 2)
        save()
    R["cycles_still_s"] = still(sc, "CYCLES", os.path.join(PICS, "cycles.png"), int(os.environ.get("FR0793_PASSES") or 512))


def finish():
    try:
        bpy.types.SpaceView3D.draw_handler_remove(HANDLE, "WINDOW")
    except Exception:  # noqa: BLE001
        pass
    save(True)
    bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=0.3)


def tick():
    if S["first"] is None or time.perf_counter() - S["first"] < 8:
        if time.perf_counter() - T0 > 200:
            R["error"] = "the 3D view was never drawn"
            finish()
            return None
        return 0.3
    if "bare" not in S:
        S["bare"] = True
        bare()
        return 2.0
    try:
        measure()
    except Exception as exc:  # noqa: BLE001
        R["error"] = f"{type(exc).__name__}: {exc}"
        R["trace"] = traceback.format_exc()[-1500:]
    finish()
    return None


bpy.app.timers.register(tick, first_interval=0.5, persistent=True)
