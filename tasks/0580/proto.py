"""Task 0580 prototype (findings only): the Cameras window's hard parts with the app's own code, Blender as a module.

Nothing in ``fresing_render/`` changes: the window's helpers live here (``inventory``, ``used_by``, ``take_view``,
``seat_from_view``, ``point_from_view``) and call the app's functions as a build would.

Jobs (``--jobs a,b``; numbers to ``--json``):
    inventory   the cameras of a project and what uses each (saved scenes, steps, the active camera) – the window's list
    take        "Take the current view" onto a camera with 0308's ``ops_render_view.place_camera`` against today's
                "Where I look now" (``cameras.add_from_view``: lens / 2): how much of the view each picture shape loses
    rekey       a camera a built Move to step flies to, moved: what the built animation does (nothing follows today),
                and the cost of Build again vs. the camera keys alone (``rebake.cameras`` – today only for Ride / Path /
                Watch part steps)
    seat        Ride along: "Take the current view" on the seat camera while the animation shows frame f (the boom up):
                taken as it is (today) vs. carried back to the part's place at Build – where the Animation camera
                really is at frame f after Build
    point       Fly a path: "this point = the current view" (``camera_path.move_point``) on a built animation – the
                camera follows at once (no Build), how close it passes, how long it takes
    speed       opening the window and clicking through cameras on a big project (``--blend``): inventory, a click
                (active camera + update), a small picture per camera (Workbench), Build of a camera-only animation,
                the camera keys alone

    ~/venv/bin/python tasks/0580/proto.py --jobs inventory,take,rekey,seat,point --json /tmp/0580/crane.json
    ~/venv/bin/python tasks/0580/proto.py --blend /tmp/w/stress.blend --jobs speed --json /tmp/0580/stress.json
"""
from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")
os.environ.setdefault("FRESING_NO_USAGE", "1")
os.environ.setdefault("FRESING_NO_WELCOME", "1")

import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, camera_path, cameras, ops_render_view, rebake,  # noqa: E402
                                    states, tour)
from fresing_render.core import view_camera  # noqa: E402

CRANE = os.path.join(ROOT, "tests", "data", "test_crane_a.step")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("--jobs", default="inventory,take,rekey,seat,point")
ap.add_argument("--blend", default="")
ap.add_argument("--json", default="")
ap.add_argument("--cameras", type=int, default=8)
A = ap.parse_args(argv)
OUT: dict = {}


def log(*a):
    print("[0580]", *a, flush=True)


def ms(t0):
    return round((time.perf_counter() - t0) * 1000.0, 2)


# ---------------------------------------------------------------------------
# the window's helpers (what a build would put in blender/cameras_window.py)
# ---------------------------------------------------------------------------

GROUPS = ("Your cameras", "Moving cameras", "Made by the app")


def group_of(ob) -> str:
    if ob.get("fr_anim_camera"):
        return "Moving cameras"
    if ob.get("fr_turntable") or ob.get("fr_product_video_cam") or ob.name == cameras.TURNTABLE_CAMERA \
            or ob.get("fr_queue_only") or ob.get(ops_render_view.VIEW_MARK):
        return "Made by the app"
    return "Your cameras"


def used_by(scene) -> dict:
    """camera name -> [(kind, label, where)] – one pass over the saved scenes and every animation's steps (never over
    the parts)."""
    out: dict = {}

    def add(cam, row):
        if cam is not None and cam.type == "CAMERA":
            out.setdefault(cam.name, []).append(row)
    s = scene.fresing
    for sh in s.shots:
        add(sh.camera, ("scene", sh.name, sh.name))
    for a in s.animations:
        start = s.shots.get(a.start_shot) if getattr(a, "start_shot", "") else None
        if start is not None:
            add(start.camera, ("start", f"{a.name}: starts here", a.name))
        for i, b in enumerate(a.blocks):
            if b.kind != "CAMERA":
                continue
            label = animation.block_label(b)
            if b.camera_mode in ("CUT", "MOVE"):
                add(b.camera, ("step", f"{a.name} · {label}", (a.name, i)))
            elif b.camera_mode == "RIDE":
                add(b.ride_camera, ("seat", f"{a.name} · {label} (seat)", (a.name, i)))
    if scene.camera is not None:
        add(scene.camera, ("active", "Render image uses it", ""))
    return out


def moving(scene) -> list:
    """The moving cameras: every camera step that moves the Animation camera itself (Orbit, Ride, Path, Watch)."""
    rows = []
    for a in scene.fresing.animations:
        for i, b in enumerate(a.blocks):
            if b.kind == "CAMERA" and b.camera_mode in ("ORBIT", "RIDE", "PATH", "AIM"):
                rows.append((a.name, i, b.camera_mode, animation.block_label(b), len(b.path_points)))
    return rows


def inventory(scene) -> list:
    users = used_by(scene)
    rows = []
    obs = list(cameras.fr_cameras(scene))
    anim_cam = rebake._anim_camera()
    if anim_cam is not None and anim_cam not in obs:
        obs.append(anim_cam)
    for ob in obs:
        rows.append({"name": ob.name, "group": group_of(ob), "type": ob.data.type, "lens": round(ob.data.lens, 1),
                     "blur": cameras.blur_level(ob), "used_by": [u[1] for u in users.get(ob.name, [])],
                     "active": scene.camera == ob})
    return rows


def take_view(cam_ob, area, rv3d, scene):
    """Take the current view: 0308's place_camera on an existing camera (its blur / sharp spot kept)."""
    w, h = ops_render_view.picture_size(scene)
    spec = ops_render_view.place_camera(cam_ob, area.spaces.active, rv3d, w, h)
    cameras._see_far_enough(scene)
    return spec


def seat_from_view(view: Matrix, part_now: Matrix, part_at_build: Matrix) -> Matrix:
    """A Ride along seat taken from a view while the part stands elsewhere than at Build: carried back to where the part
    stands when Build starts, so the riding camera passes exactly through the view at this frame."""
    return part_at_build @ part_now.inverted_safe() @ view


# ---------------------------------------------------------------------------
# set-up
# ---------------------------------------------------------------------------

def fresh_crane():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = "/tmp/0580_out"
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    return sc


def stand_in_view(scene, eye, target, lens_view, area_w, area_h):
    """A stand-in for a 3D view (Blender's own projection: the view's lens on a 72 mm sensor fitted to the longer side
    of the area) looking from ``eye`` at ``target``."""
    from types import SimpleNamespace
    m = camera_path.look_at(Vector(eye), Vector(target))
    half_long = 36.0 / lens_view                          # tan of half the angle along the area's longer side
    asp = area_w / area_h
    tx, ty = (half_long, half_long / asp) if asp >= 1 else (half_long * asp, half_long)
    n, f = 0.01, 1000.0
    win = Matrix(((1 / tx, 0, 0, 0), (0, 1 / ty, 0, 0), (0, 0, -(f + n) / (f - n), -2 * f * n / (f - n)),
                  (0, 0, -1, 0)))
    rv3d = SimpleNamespace(view_matrix=m.inverted(), window_matrix=win, is_perspective=True, view_perspective="PERSP")
    space = SimpleNamespace(clip_start=n, clip_end=f, lens=lens_view, camera=None, use_local_camera=False,
                            region_3d=rv3d)
    area = SimpleNamespace(type="VIEW_3D", spaces=SimpleNamespace(active=space), regions=())
    return area, rv3d, (tx, ty)


def picture_halves(cam_ob, aspect):
    """tan of half the picture's angle (x, y) of a perspective camera for a picture of ``aspect``."""
    d = cam_ob.data
    if d.sensor_fit == "HORIZONTAL" or (d.sensor_fit == "AUTO" and aspect >= 1):
        tx = d.sensor_width / 2 / d.lens
        return tx, tx / aspect
    ty = (d.sensor_width if d.sensor_fit == "AUTO" else d.sensor_height) / 2 / d.lens
    return ty * aspect, ty


# ---------------------------------------------------------------------------
# jobs
# ---------------------------------------------------------------------------

def job_inventory():
    sc = fresh_crane()
    a_iso = cameras.add_camera(sc, "ISO", name="Front right")
    a_low = cameras.add_camera(sc, "LOW", name="Hero low")
    cameras.add_camera(sc, "TOP", name="Top")
    sc.camera = a_iso
    states.save_shot(sc, "Brochure", "", "", "")
    sc.camera = a_low
    states.save_shot(sc, "Hero", "", "", "")
    tour._boom_joint(sc)
    a = sc.fresing.animations.add()
    a.name = "Boom up"
    tour.camera_rides(sc, a)
    mv = a.blocks.add()
    mv.kind, mv.camera_mode, mv.start, mv.duration, mv.camera = "CAMERA", "MOVE", 4.0, 1.5, a_low
    mv.name = "Fly to the hero view"
    sc.camera = a_iso
    animation.bake(sc, a)
    t0 = time.perf_counter()
    rows = inventory(sc)
    t_inv = ms(t0)
    mov = moving(sc)
    OUT["inventory"] = {"rows": rows, "moving": [list(r) for r in mov], "ms": t_inv}
    for r in rows:
        log(f"{r['group']:16s} {r['name']:18s} {r['type']} used by: {'; '.join(r['used_by']) or '-'}")
    for r in mov:
        log("moving:", r)


def job_take():
    """How much of the view each picture shape keeps: today's 'Where I look now' (lens / 2, Blender's AUTO sensor fit)
    against 0308's place_camera (the picture fitted round the view)."""
    sc = fresh_crane()
    area_w, area_h = 1600, 1000                         # the main 3D view beside the side panel
    lens_view = 50.0
    s = sc.fresing
    mn, mx = Vector(s.bounds_min), Vector(s.bounds_max)
    c = (mn + mx) / 2
    size = (mx - mn).length
    eye = c + Vector((1.1, -1.6, 0.8)) * size
    res = []
    for label, (w, h) in (("16:9 1920 × 1080", (1920, 1080)), ("4:3 1600 × 1200", (1600, 1200)),
                          ("square 1080", (1080, 1080)), ("A4 portrait 2480 × 3508", (2480, 3508))):
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
        area, rv3d, (vx, vy) = stand_in_view(sc, eye, c, lens_view, area_w, area_h)
        # today: a new camera, lens = view lens / 2, Blender's AUTO fit (36 mm on the longer side of the PICTURE)
        old = bpy.data.objects.new("old", bpy.data.cameras.new("old"))
        old.data.lens = lens_view / 2
        old.matrix_world = rv3d.view_matrix.inverted()
        ox, oy = picture_halves(old, w / h)
        new = bpy.data.objects.new("new", bpy.data.cameras.new("new"))
        sc.collection.objects.link(new)
        t0 = time.perf_counter()
        take_view(new, area, rv3d, sc)
        t_take = ms(t0)
        nx, ny = picture_halves(new, w / h)
        kept = lambda px, py: min(1.0, px / vx) * min(1.0, py / vy)   # noqa: E731 (share of the view's area shown)
        extra = lambda px, py: (px * py) / (vx * vy)                  # noqa: E731
        row = {"picture": label, "view": f"{area_w} × {area_h}, lens {lens_view:g}",
               "today_kept": round(kept(ox, oy) * 100, 1), "today_width": round(min(1, ox / vx) * 100, 1),
               "today_height": round(min(1, oy / vy) * 100, 1),
               "take_kept": round(kept(nx, ny) * 100, 1), "take_more": round((extra(nx, ny) - 1) * 100, 1),
               "take_ms": t_take,
               "pos_err_mm": round((new.matrix_world.translation - Vector(eye)).length * 1000, 4)}
        res.append(row)
        log(row)
        bpy.data.objects.remove(old)
        bpy.data.objects.remove(new)
    OUT["take"] = res


def _cam_at(sc, f):
    sc.frame_set(f)
    bpy.context.view_layer.update()
    return sc.camera.matrix_world.copy()


def job_rekey():
    sc = fresh_crane()
    start = cameras.add_camera(sc, "ISO", name="Start")
    goal = cameras.add_camera(sc, "LOW", name="Hero low")
    sc.camera = start
    a = sc.fresing.animations.add()
    a.name = "Fly to the hero"
    mv = a.blocks.add()
    mv.kind, mv.camera_mode, mv.start, mv.duration, mv.camera = "CAMERA", "MOVE", 0.0, 2.0, goal
    t0 = time.perf_counter()
    animation.bake(sc, a)
    t_build = ms(t0)
    end = animation.frame_of(a, 2.0)
    before = _cam_at(sc, end)
    goal.location = goal.location + Vector((0.0, 0.0, 0.5))      # the user moves the hero camera up 0.5 m
    bpy.context.view_layer.update()
    after = _cam_at(sc, end)
    stale = bool(sc.get(animation.STALE))
    t0 = time.perf_counter()
    warn = rebake.cameras(sc)
    t_rebake = ms(t0)
    after_rebake = _cam_at(sc, end)
    t0 = time.perf_counter()
    animation.bake(sc, a)
    t_build2 = ms(t0)
    after_build = _cam_at(sc, end)
    OUT["rekey"] = {
        "build_ms": t_build, "build_again_ms": t_build2,
        "moved_mm": 500.0,
        "anim_camera_moved_mm_without_build": round((after.translation - before.translation).length * 1000, 2),
        "marked_out_of_date": stale,
        "rebake_cameras_ms": t_rebake, "rebake_warnings": warn,
        "anim_camera_moved_mm_after_rebake": round((after_rebake.translation - before.translation).length * 1000, 2),
        "anim_camera_moved_mm_after_build": round((after_build.translation - before.translation).length * 1000, 2)}
    log(OUT["rekey"])


def job_seat():
    sc = fresh_crane()
    tour._boom_joint(sc)
    start = cameras.add_camera(sc, "ISO", name="Start")
    sc.camera = start
    a = sc.fresing.animations.add()
    a.name = "Ride the boom"
    tour._joint_step(a, "Boom", 0.0, 3.0, math.radians(40), label="The boom goes up")
    boom = tour._ob(sc, "BOOM")
    seat = cameras.add_camera(sc, "SIDE", name="Seat on the boom")
    sc.camera = start
    ride = a.blocks.add()
    ride.kind, ride.camera_mode, ride.start, ride.duration, ride.cam_blend = "CAMERA", "RIDE", 0.0, 3.0, 0.0
    ride.target_uid, ride.target_name = boom[build.PROP_UID], "BOOM"
    ride.ride_camera = seat
    animation.bake(sc, a)
    f = animation.frame_of(a, 2.2)                     # the boom well up
    sc.frame_set(f)
    bpy.context.view_layer.update()
    part_now = boom.matrix_world.copy()
    sc.frame_set(1)
    bpy.context.view_layer.update()
    part_build = boom.matrix_world.copy()
    # the view the user wants at frame f: 0.4 m nearer the boom's tip side and turned 10° – a fixed matrix
    sc.frame_set(f)
    bpy.context.view_layer.update()
    want = Matrix.Translation(part_now.translation + Vector((0.3, -1.2, 0.9))) @ \
        camera_path.look_at(Vector((0, 0, 0)), part_now.translation - (part_now.translation + Vector((0.3, -1.2, 0.9))))
    res = {}
    for how in ("as it is (today)", "carried back to Build's pose"):
        animation.clear_keys(sc)
        sc.camera = start
        seat.matrix_world = want if how.startswith("as") else seat_from_view(want, part_now, part_build)
        t0 = time.perf_counter()
        animation.bake(sc, a)
        t_b = ms(t0)
        got = _cam_at(sc, f)
        res[how] = {"error_mm": round((got.translation - want.translation).length * 1000, 3),
                    "error_deg": round(camera_path.angle_between(got, want), 3), "build_ms": t_b}
        log(how, res[how])
    OUT["seat"] = res


def job_point():
    sc = fresh_crane()
    tour._boom_joint(sc)
    a = sc.fresing.animations.add()
    a.name, a.tail, a.fps = tour.CURVE_ANIM, 0.0, "25"
    fly = tour.camera_curve(sc, a)
    t0 = time.perf_counter()
    animation.bake(sc, a)
    t_build = ms(t0)
    s = sc.fresing
    mn, mx = Vector(s.bounds_min), Vector(s.bounds_max)
    c, size = (mn + mx) / 2, (mx - mn).length
    view_eye = c + Vector((0.2, -1.8, 0.2)) * size           # "the current view": lower and further out
    times = []
    for _ in range(3):
        t0 = time.perf_counter()
        camera_path.move_point(sc, fly, 1, tuple(view_eye))
        times.append(ms(t0))
    end = animation.frame_of(a, tour.PATH_END)
    track = []
    for f in range(1, end + 1):
        sc.frame_set(f)
        track.append(tuple(sc.camera.matrix_world.translation))
    miss = tour._to_line(track, tuple(view_eye))
    OUT["point"] = {"build_ms": t_build, "move_point_ms": times, "passes_within_mm": round(miss * 1000, 2),
                    "still_built": bool(s.anim_baked) and not sc.get(animation.STALE)}
    log(OUT["point"])


def job_speed():
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(A.blend))
    sc = bpy.context.scene
    n_obj = len(bpy.data.objects)
    parts = sum(1 for _ in build.iter_parts(sc))
    res = {"objects": n_obj, "parts": parts, "blend": os.path.basename(A.blend)}
    log("opened", res)
    t0 = time.perf_counter()
    views = ("ISO", "LOW", "HIGH", "FRONT", "SIDE", "TOP", "ISO_LEFT", "ISO_BACK", "BACK", "ISOMETRIC")
    pts = cameras._points(sc)
    res["corner_points_ms"] = ms(t0)
    made = []
    t0 = time.perf_counter()
    for k in range(A.cameras):
        made.append(cameras.add_camera(sc, views[k % len(views)], name=f"Cam {k + 1}", points=pts))
    res["add_cameras_ms_each"] = round(ms(t0) / A.cameras, 1)
    for k, c in enumerate(made[:3]):
        sc.camera = c
        states.save_shot(sc, f"Scene {k + 1}", "", "", "")
    # opening the window = its list + what uses each
    t = []
    for _ in range(3):
        t0 = time.perf_counter()
        inventory(sc)
        t.append(ms(t0))
    res["open_window_list_ms"] = statistics.median(t)
    # clicking through: the active camera + one scene update (what a click does before the view redraws)
    t = []
    for c in made * 2:
        t0 = time.perf_counter()
        sc.camera = c
        bpy.context.view_layer.update()
        t.append(ms(t0))
    res["click_camera_ms_median"] = statistics.median(t)
    res["click_camera_ms_max"] = max(t)
    # what is NOT costly: an update with nothing changed, and a camera moved (its transform only) – a click that
    # only moves the 3D view to the camera's eye changes nothing in the scene at all
    t = []
    for _ in range(5):
        t0 = time.perf_counter()
        bpy.context.view_layer.update()
        t.append(ms(t0))
    res["update_nothing_ms_median"] = statistics.median(t)
    t = []
    for k in range(6):
        cam = made[k % len(made)]
        t0 = time.perf_counter()
        cam.location.z += 0.001
        bpy.context.view_layer.update()
        t.append(ms(t0))
    res["camera_moved_update_ms_median"] = statistics.median(t)
    # take the current view onto a camera (stand-in view)
    s = sc.fresing
    mn, mx = Vector(s.bounds_min), Vector(s.bounds_max)
    c, size = (mn + mx) / 2, (mx - mn).length
    area, rv3d, _ = stand_in_view(sc, c + Vector((1.0, -1.4, 0.6)) * size, c, 50.0, 1600, 1000)
    t = []
    for cam in made[:3]:
        t0 = time.perf_counter()
        take_view(cam, area, rv3d, sc)
        bpy.context.view_layer.update()
        t.append(ms(t0))
    res["take_view_ms_median"] = statistics.median(t)
    # a small picture per camera (Workbench, 192 × 108) – the list's thumbnails
    r = sc.render
    keep = (r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, sc.camera)
    r.engine = "BLENDER_WORKBENCH"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 192, 108, 100
    t = []
    for k, cam in enumerate(made[:3]):
        sc.camera = cam
        r.filepath = f"/tmp/0580_thumb_{k}.png"
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        t.append(ms(t0))
    res["thumbnail_ms"] = t
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, sc.camera = keep
    # a camera-only animation: Move to, Fly a path, Watch part – Build, and the camera keys alone
    a = s.animations.add()
    a.name = "Cameras only"
    sc.camera = made[0]
    mv = a.blocks.add()
    mv.kind, mv.camera_mode, mv.start, mv.duration, mv.camera = "CAMERA", "MOVE", 0.0, 2.0, made[1]
    fly = a.blocks.add()
    fly.kind, fly.camera_mode, fly.start, fly.duration, fly.path_look = "CAMERA", "PATH", 2.0, 4.0, "MODEL"
    for d in ((1.0, -1.2, 0.5), (-0.2, -1.5, 0.6), (-1.3, -0.4, 0.7)):
        fly.path_points.add().co = c + Vector(d) * size
    t0 = time.perf_counter()
    animation.bake(sc, a)
    res["build_camera_only_ms"] = ms(t0)
    t = []
    for k in range(3):
        t0 = time.perf_counter()
        camera_path.move_point(sc, fly, 1, tuple(c + Vector((-0.2, -1.5, 0.6 + 0.05 * (k + 1))) * size))
        t.append(ms(t0))
    res["path_point_from_view_ms"] = t
    OUT["speed"] = res
    log(res)


JOBS = {"inventory": job_inventory, "take": job_take, "rekey": job_rekey, "seat": job_seat, "point": job_point,
        "speed": job_speed}

if A.blend:
    fresing_render.register()
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
for j in A.jobs.split(","):
    t0 = time.perf_counter()
    JOBS[j]()
    log(f"job {j}: {time.perf_counter() - t0:.1f} s")
if A.json:
    os.makedirs(os.path.dirname(os.path.abspath(A.json)), exist_ok=True)
    with open(A.json, "w") as fh:
        json.dump(OUT, fh, indent=1, default=str)
