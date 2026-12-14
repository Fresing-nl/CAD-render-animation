"""Task 0675 (study, prototype – not app code): the moves of ``moves.py`` as short clips on the test crane
(``fresing_render/data/test_crane_a.step``, 8 x 3 x 3.2 m) and the invented 130 m work vessel at size tiny
(``pccheck/stress_ship.py --size tiny``, 2,863 placed parts), plus 2560 px stills of key frames and the timings.

    ~/venv/bin/python fresing_render/pccheck/stress_ship.py <scratch>/ship_tiny.step --size tiny
    SHIP=<scratch>/ship_tiny.step ~/venv/bin/python tasks/0675/clips.py

Blender 5.2.3 as a Python module, no graphics card. Env: CLIPS_OUT (default /tmp/clips0675), CLIPS_ONLY (comma list of
clip names), CLIPS_MODELS (crane,ship), CLIPS_FPS (20), STILLS (1: a 2560 px still of each clip's key frames).
Workbench (the 3D view's own look: what a preview shows), 480 x 270; the focus pulls in Workbench with its depth of
field. The camera is a plain camera keyed the way Build keys the Animation camera (a key per frame).
"""
import json
import math
import os
import subprocess
import sys
import time

import bpy  # noqa: I001 (bpy first)
import addon_utils
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import fresing_render  # noqa: E402
from fresing_render.blender import build, cameras  # noqa: E402

import moves as M  # noqa: E402

OUT = os.environ.get("CLIPS_OUT", "/tmp/clips0675")
ONLY = {x for x in os.environ.get("CLIPS_ONLY", "").split(",") if x}
MODELS = os.environ.get("CLIPS_MODELS", "crane,ship").split(",")
FPS = int(os.environ.get("CLIPS_FPS", "20"))
STILLS = os.environ.get("STILLS", "1") == "1"
SHIP = os.environ.get("SHIP", "")
W, H = 480, 270
ASPECT = W / H
WATER_Z = 6.0          # the invented ship's waterline (m above its keel), set for these clips
os.makedirs(OUT, exist_ok=True)
TIMES: dict = {}


def log(*a):
    print("[CLIPS]", *a, flush=True)


# ---------------------------------------------------------------------------
# set-up
# ---------------------------------------------------------------------------

def open_model(path: str, key: str, ground_z: float, ground_rgb):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = os.path.join(OUT, "cache")
    t = time.perf_counter()
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    TIMES.setdefault(key, {})["import_s"] = round(time.perf_counter() - t, 2)
    TIMES[key]["objects"] = len(sc.objects)
    bpy.ops.fresing.light_look(look="PRODUCT")      # the lights Cycles uses for the focus pulls
    r = sc.render
    r.engine = "BLENDER_WORKBENCH"
    r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
    r.fps = FPS
    r.image_settings.file_format = "PNG"
    sh = sc.display.shading
    sh.light, sh.color_type = "STUDIO", "MATERIAL"
    sh.show_shadows, sh.show_cavity = True, True
    sh.cavity_type, sh.curvature_ridge_factor, sh.curvature_valley_factor = "WORLD", 0.6, 0.8
    sh.background_type = "WORLD"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("World")
    sc.world.color = (0.62, 0.66, 0.70)
    sc.display.render_aa = os.environ.get("CLIPS_AA", "8")     # the ship: "FXAA" (4.7 s a frame with 8 samples)
    if os.environ.get("CLIPS_AA"):
        sh.show_cavity = False
    sc.display.shadow_focus = 0.6
    # the ground the model stands on: a floor for the crane, the sea for the ship (drawn only for these clips)
    me = bpy.data.meshes.new("ground")
    s = 4000.0
    me.from_pydata([(-s, -s, ground_z), (s, -s, ground_z), (s, s, ground_z), (-s, s, ground_z)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new("ground", me)
    mat = bpy.data.materials.new("ground")
    mat.diffuse_color = (*ground_rgb, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (*ground_rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.8
    me.materials.append(mat)
    sc.collection.objects.link(g)
    cd = bpy.data.cameras.new("Operator")
    cam = bpy.data.objects.new("Operator", cd)
    sc.collection.objects.link(cam)
    cd.sensor_fit, cd.sensor_width = "AUTO", M.SENSOR
    cd.clip_start, cd.clip_end = 0.05, 3000.0
    sc.camera = cam
    return sc, cam


def by_name(sc, *names):
    out = [o for o in sc.objects if o.get(build.PROP_NAME) in names]
    assert out, names
    return out


def subject(sc, objs=None, ground=None) -> M.Subject:
    if objs is None:
        return M.Subject(cameras._points(sc), ground=ground)
    pts = []
    for ob in objs:
        for o in [ob] + list(ob.children_recursive):
            if o.type == "MESH" and o.data is not None:
                mw = np.array(o.matrix_world)
                bb = np.array([list(c) + [1.0] for c in o.bound_box])
                pts.append((mw @ bb.T).T[:, :3])
    return M.Subject(np.concatenate(pts), ground=ground)


# ---------------------------------------------------------------------------
# keys, clips, stills
# ---------------------------------------------------------------------------

def key_camera(cam, sampled: dict, start: int = 1) -> float:
    """Keys the camera on every frame (place, turn as quaternions, lens, focus), as Build does; returns ms."""
    t = time.perf_counter()
    mats = M.matrices(sampled)
    n = len(mats)
    frames = np.arange(start, start + n, dtype=float)
    for idb in (cam, cam.data):
        if idb.animation_data and idb.animation_data.action:
            bpy.data.actions.remove(idb.animation_data.action)
    cam.rotation_mode = "QUATERNION"
    loc = mats[:, :3, 3]
    quats = np.array([tuple(Matrix(m.tolist()).to_quaternion()) for m in mats])
    for i in range(1, n):                       # keep one hemisphere so the turn never flips
        if np.dot(quats[i], quats[i - 1]) < 0:
            quats[i] = -quats[i]

    def write(idb, path, idx, values):
        if idb.animation_data is None:
            idb.animation_data_create()
        if idb.animation_data.action is None:
            idb.animation_data.action = bpy.data.actions.new(idb.name + " keys")
        fc = idb.animation_data.action.fcurve_ensure_for_datablock(idb, path, index=idx)
        fc.keyframe_points.add(n)
        fc.keyframe_points.foreach_set("co", np.column_stack([frames, values]).ravel().tolist())
        fc.keyframe_points.foreach_set("interpolation", [1] * n)          # LINEAR: one key per frame
        fc.update()

    for i in range(3):
        write(cam, "location", i, loc[:, i])
    for i in range(4):
        write(cam, "rotation_quaternion", i, quats[:, i])
    write(cam.data, "lens", -1, sampled["lens"])
    write(cam.data, "dof.focus_distance", -1, sampled["focus"])
    return (time.perf_counter() - t) * 1000


def render_clip(sc, cam, name: str, sampled: dict, per_frame=None, dof=None, key_frames=(0.0, 0.5, 1.0),
                only_keys=False) -> None:
    if ONLY and name not in ONLY:
        return
    n = len(sampled["pos"])
    ms = key_camera(cam, sampled)
    rec = TIMES.setdefault("clips", {})[name] = {"frames": n, "seconds": round(n / FPS, 2), "key_ms": round(ms, 1)}
    d = np.linalg.norm(np.diff(sampled["pos"], axis=0), axis=1) * FPS
    rec["camera_speed_mps_max"] = round(float(d.max()), 2) if len(d) else 0.0
    if os.environ.get("NORENDER"):              # numbers only (keys, speeds, place times), no pictures
        log(name, rec)
        return
    folder = os.path.join(OUT, "frames", name)
    os.makedirs(folder, exist_ok=True)
    for f in os.listdir(folder):
        os.remove(os.path.join(folder, f))
    sc.frame_start, sc.frame_end = 1, n
    cd = cam.data
    cd.dof.use_dof = dof is not None
    sc.display.shading.use_dof = dof is not None
    if dof is not None:
        cd.dof.aperture_fstop = dof
        sc.render.engine = "CYCLES"           # Workbench's depth of field did not show in the module's render
        sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.device = 16, True, "CPU"
        sc.cycles.preview_samples = 16
    t = time.perf_counter()
    todo = [min(n - 1, int(round(k * (n - 1)))) for k in key_frames] if only_keys else range(n)
    if only_keys:
        sc.render.resolution_x, sc.render.resolution_y = 960, 540
    for i in todo:
        if per_frame is not None:
            per_frame(i)
        sc.frame_set(i + 1)
        sc.render.filepath = os.path.join(folder, f"{i:04d}.png")
        bpy.ops.render.render(write_still=True)
    rec["render_s"] = round(time.perf_counter() - t, 1)
    rec["engine"] = sc.render.engine
    if only_keys:                          # (Cycles: three key frames at 960 px, no clip)
        picks = [os.path.join(folder, f"{i:04d}.png") for i in todo]
        subprocess.run(["convert", *picks, "+append", "-resize", "1440x", "-quality", "82",
                        os.path.join(OUT, name + "_strip.jpg")], check=True)
        sc.render.resolution_x, sc.render.resolution_y = W, H
        sc.render.engine = "BLENDER_WORKBENCH"
        log(name, rec)
        return
    mp4 = os.path.join(OUT, name + ".mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i",
                    os.path.join(folder, "%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "30",
                    "-preset", "slow", "-movflags", "+faststart", mp4], check=True)
    # a strip of the key frames (start · middle · end) for the page
    picks = [os.path.join(folder, f"{min(n - 1, int(round(k * (n - 1)))):04d}.png") for k in key_frames]
    subprocess.run(["convert", *picks, "+append", "-resize", "960x", "-quality", "80",
                    os.path.join(OUT, name + "_strip.jpg")], check=True)
    subprocess.run(["convert", picks[len(picks) // 2], "-quality", "80", os.path.join(OUT, name + ".jpg")], check=True)
    if STILLS:
        big_still(sc, cam, name, int(round(0.5 * (n - 1))) + 1, per_frame, dof)
    sc.render.engine = "BLENDER_WORKBENCH"
    log(name, n, "frames", rec)


def big_still(sc, cam, name, frame, per_frame, dof):
    """The key frame (the middle) at 2560 x 1440 + a 100 % crop of its middle (640 x 360)."""
    r = sc.render
    r.resolution_x, r.resolution_y = 2560, 1440
    if per_frame is not None:
        per_frame(frame - 1)
    sc.frame_set(frame)
    t = time.perf_counter()
    r.filepath = os.path.join(OUT, "stills", name + "_2560.png")
    bpy.ops.render.render(write_still=True)
    TIMES["clips"][name]["still_2560_s"] = round(time.perf_counter() - t, 1)
    png = r.filepath
    subprocess.run(["convert", png, "-quality", "78", png[:-4] + ".jpg"], check=True)
    subprocess.run(["convert", png, "-gravity", "center", "-crop", "640x360+0+0", "+repage", "-quality", "85",
                    png[:-9] + "_crop100.jpg"], check=True)
    os.remove(png)
    r.resolution_x, r.resolution_y = W, H


def made(key, name, fn, *a, **kw):
    """Make a move and sample it, timed (placing a move = these two)."""
    t = time.perf_counter()
    mv = fn(*a, **kw)
    s = mv.sample(FPS) if isinstance(mv, M.Move) else mv
    TIMES.setdefault(key, {}).setdefault("place_ms", {})[name] = round((time.perf_counter() - t) * 1000, 2)
    if isinstance(mv, M.Move):
        TIMES[key].setdefault("options", {})[name] = {**mv.options, "seconds": mv.seconds}
    return mv, s


def turn_about(ob, pivot, axis, angle):
    """Sets ``ob``'s world matrix to its rest matrix turned by ``angle`` about ``axis`` through ``pivot``."""
    if "rest" not in ob:
        ob["rest"] = [list(r) for r in ob.matrix_world]
    rest = Matrix(ob["rest"])
    T = Matrix.Translation(Vector(pivot)) @ Matrix.Rotation(angle, 4, Vector(axis)) @ Matrix.Translation(-Vector(pivot))
    ob.matrix_world = T @ rest


def shift(ob, by):
    if "rest" not in ob:
        ob["rest"] = [list(r) for r in ob.matrix_world]
    ob.matrix_world = Matrix.Translation(Vector(by)) @ Matrix(ob["rest"])


# ---------------------------------------------------------------------------
# the set of moves, one function for both models
# ---------------------------------------------------------------------------

def the_moves(key, sc, cam, S, part, near, far, motion, focus_fstop, shake_kind):
    """``part``: the detail to push in to / orbit; ``near`` / ``far``: the focus pull's parts; ``motion``: (per-frame
    function setting the moving parts at frame i of n, a function giving the followed part's middle)."""
    tag = key + "_"
    A = ASPECT
    # 1 orbit 180, two heights side by side + a person's eye
    for h in ("MIDDLE", "HIGH", "EYE"):
        _, s = made(key, f"orbit_{h.lower()}", M.orbit, S, turn=180, height=h, aspect=A)
        render_clip(sc, cam, tag + f"orbit_{h.lower()}", s)
    # 1b the same orbit at an even speed (no slow start / stop)
    mv, _ = made(key, "orbit_even", M.orbit, S, turn=180, height="MIDDLE", aspect=A)
    mv.easing = "LINEAR"
    render_clip(sc, cam, tag + "orbit_even", mv.sample(FPS))
    # 1c a closed loop (360, plays on and on)
    _, s = made(key, "loop", M.orbit, S, turn=360, height="HIGH", distance="ROOMY", aspect=A)
    render_clip(sc, cam, tag + "loop", s)
    # 1d orbit a part
    _, s = made(key, "orbit_part", M.orbit, S, turn=120, height="MIDDLE", distance="ROOMY", aspect=A, around=part)
    render_clip(sc, cam, tag + "orbit_part", s)
    # 2 push in / pull out
    _, s = made(key, "push_in", M.push_in, S, part, closeness=0.8, aspect=A)
    render_clip(sc, cam, tag + "push_in", s)
    _, s = made(key, "pull_out", M.push_in, S, part, closeness=0.95, aspect=A, reverse=True)
    render_clip(sc, cam, tag + "pull_out", s)
    # 3 crane up
    _, s = made(key, "crane_up", M.crane, S, rise="UP", aspect=A)
    render_clip(sc, cam, tag + "crane_up", s)
    # 4 hero arc, 24 mm
    _, s = made(key, "hero", M.hero, S, lens=24.0, aspect=A)
    render_clip(sc, cam, tag + "hero", s)
    # 5 slide past
    _, s = made(key, "slide", M.slide, S, aspect=A)
    render_clip(sc, cam, tag + "slide", s)
    # 6 top-down to side
    _, s = made(key, "top_down", M.top_down, S, aspect=A)
    render_clip(sc, cam, tag + "top_down", s)
    # 7 fly-over
    _, s = made(key, "fly_over", M.fly_over, S, aspect=A)
    render_clip(sc, cam, tag + "fly_over", s)
    # 8 follow a moving part: today's Ride along (no lag) and the chase (lag)
    drive, middle_at, n_follow = motion
    track = []
    for i in range(n_follow):
        drive(i)
        bpy.context.view_layer.update()
        track.append(middle_at())
    track = np.array(track)
    drive(0)
    bpy.context.view_layer.update()
    fpart = M.Subject(np.array([track[0] - part_half(key), track[0] + part_half(key)]))
    for lag, nm in ((0.0, "follow_ride"), (0.8, "follow_chase")):
        _, s = made(key, nm, M.follow, track, fpart, lag=lag, fps=FPS, aspect=A, distance=1.0)
        render_clip(sc, cam, tag + nm, s, per_frame=drive)
    drive(0)
    bpy.context.view_layer.update()
    # 9 focus pull
    _, s = made(key, "focus_pull", M.focus_pull, S, near, far, lens=50.0, aspect=A)
    TIMES[key]["focus_blur_px_2560"] = {
        f"f/{fs}": {"far_part_when_near_sharp": round(M.blur_px(50, fs, s["focus"][0], s["focus"][-1]), 1),
                    "near_part_when_far_sharp": round(M.blur_px(50, fs, s["focus"][-1], s["focus"][0]), 1)}
        for fs in (1.4, 2.8, 5.6)}
    render_clip(sc, cam, tag + "focus_pull", s, dof=focus_fstop, key_frames=(0.0, 1.0), only_keys=True)
    # 10 shake on a push in (angular: the same look at both sizes)
    mv, _ = made(key, "push_in_shake", M.push_in, S, part, closeness=0.8, aspect=A)
    mv.shake = dict(kind=shake_kind, strength=1.0, seed=3, fps=FPS)
    render_clip(sc, cam, tag + "push_in_shake", mv.sample(FPS))


HALVES = {}


def part_half(key):
    return HALVES[key]


def crane_clips():
    path = os.path.join(ROOT, "fresing_render", "data", "test_crane_a.step")
    sc, cam = open_model(path, "crane", 0.0, (0.55, 0.56, 0.57))
    t = time.perf_counter()
    for _ in range(20):
        S = subject(sc, ground=0.0)
    TIMES["crane"]["subject_ms"] = round((time.perf_counter() - t) * 50, 2)
    TIMES["crane"]["size_m"] = [round(float(x), 2) for x in S.size]
    trolley = subject(sc, by_name(sc, "TROLLEY.ASM"), ground=0.0)
    near = trolley
    far = subject(sc, by_name(sc, "PEDESTAL"), ground=0.0)
    HALVES["crane"] = trolley.size / 2
    boom = by_name(sc, "BOOM.ASM")[0]
    tro = by_name(sc, "TROLLEY.ASM")[0]
    n = int(round(M.seconds_for(S, 6.0) * FPS)) + 1
    pivot = (0.5, 1.5, 2.4)

    def drive(i):            # the boom luffs up 25°, then the trolley runs out 2 m along it
        p = i / (n - 1)
        a = math.radians(25) * M.smooth(p / 0.5)
        shift(tro, (0, 0, 0))
        r = Matrix(tro["rest"])
        out = 2.0 * M.smooth((p - 0.45) / 0.55)
        turn_about(boom, pivot, (0, -1, 0), a)
        T = Matrix.Translation(Vector(pivot)) @ Matrix.Rotation(a, 4, Vector((0, -1, 0))) @ Matrix.Translation(-Vector(pivot))
        tro.matrix_world = T @ Matrix.Translation(Vector((out, 0, 0))) @ r

    def middle():
        return np.array(subject(sc, [tro]).centre)
    the_moves("crane", sc, cam, S, trolley, near, far, (drive, middle, n), focus_fstop=1.4, shake_kind="HANDHELD")


def ship_clips():
    sc, cam = open_model(SHIP, "ship", WATER_Z, (0.28, 0.40, 0.48))
    t = time.perf_counter()
    for _ in range(5):
        S = subject(sc, ground=WATER_Z)
    TIMES["ship"]["subject_ms"] = round((time.perf_counter() - t) * 200, 2)
    TIMES["ship"]["size_m"] = [round(float(x), 2) for x in S.size]
    crane_parts = by_name(sc, "DECK CRANE DC-40")
    dcrane = subject(sc, crane_parts, ground=WATER_Z)
    near = subject(sc, by_name(sc, "BOLLARD DB-300")[:1], ground=WATER_Z)
    far = dcrane
    slew = by_name(sc, "SLEWING UNIT")[0]
    hook = by_name(sc, "HOOK BLOCK HB-40")[0]
    HALVES["ship"] = np.array([2.0, 2.0, 2.0])
    n = int(round(M.seconds_for(S, 6.0) * FPS)) + 1
    pivot = (72.0, -8.8, 14.0)

    def drive(i):            # the deck crane slews 70° while its hook comes down 8 m
        p = i / (n - 1)
        a = math.radians(70) * M.smooth(p)
        turn_about(slew, pivot, (0, 0, 1), a)
        if "rest_b" not in hook:
            hook["rest_b"] = [list(r) for r in hook.matrix_basis]
        hook.matrix_basis = Matrix(hook["rest_b"])
        bpy.context.view_layer.update()
        hook.matrix_world = Matrix.Translation(Vector((0, 0, -8.0 * M.smooth(p)))) @ hook.matrix_world

    def middle():
        return np.array(subject(sc, [hook]).centre)
    the_moves("ship", sc, cam, S, dcrane, near, far, (drive, middle, n), focus_fstop=1.4, shake_kind="HANDHELD")


def main():
    fresing_render.register()
    os.makedirs(os.path.join(OUT, "stills"), exist_ok=True)
    try:
        if "crane" in MODELS:
            crane_clips()
        if "ship" in MODELS and SHIP:
            ship_clips()
    finally:
        with open(os.path.join(OUT, "timings_" + "_".join(MODELS) + ".json"), "w") as fh:
            json.dump(TIMES, fh, indent=1, default=float)
        log("timings written")


if __name__ == "__main__":
    main()
