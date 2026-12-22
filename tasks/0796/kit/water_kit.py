"""The owner's water test (task 0796): the Live water in Blender's own window on this PC – speed at three sizes, the
card's numbers against the processor's, films of the view, two renders. Started by "Run water test.bat"."""
import json, os, sys, time, traceback, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, "proto")):
    if os.path.isdir(p) and p not in sys.path:
        sys.path.insert(0, p)
if not os.path.isdir(os.path.join(HERE, "proto")):
    sys.path.insert(0, os.path.join(HERE, "..", "proto"))
import bpy
import numpy as np

OUT = os.environ["FR0796_OUT"]
QUICK = bool(os.environ.get("FR0796_QUICK"))          # our own check on a machine without a card
os.makedirs(OUT, exist_ok=True)
R, L = {"rows": []}, []


def say(t=""):
    print(t, flush=True)
    L.append(t)
    with open(os.path.join(OUT, "results.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


def win():
    return bpy.context.window_manager.windows[0]


def view():
    a = max((a for a in win().screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return a, next(r for r in a.regions if r.type == "WINDOW")


def look(case, i, shading):
    import scenes
    sc = bpy.context.scene
    x, y, z = *i["at"], i["level"]
    eye, at, lens = {"rock": ((x + 4.6, y - 5.0, z + 2.6), (x + 1.6, y + .2, z), 28),
                     "wheels": ((x + 6.0, y + 5.2, z + 2.1), (x - .2, y + .1, z + .1), 30)}[case]
    scenes.light(sc, (1280, 720), 64)
    scenes.camera(sc, eye, at, lens)
    a, _r = view()
    sp = a.spaces.active
    sp.region_3d.view_perspective = "CAMERA"
    sp.region_3d.view_camera_zoom = 28
    sp.shading.type = shading
    if shading == "MATERIAL":
        sp.shading.use_scene_lights = sp.shading.use_scene_world = True
    sp.overlay.show_overlays = False


def ctx():
    a, r = view()
    return bpy.context.temp_override(window=win(), area=a, region=r)


def compare():
    """The card's water against the processor's, the same river and post for 60 pictures."""
    import flowpatch as FP, flow_gpu as FG, shapes
    n, m, dx, h, U, man = 256, 128, .05, .6, 1.2, .03
    X = (np.arange(n) + .5) * dx
    s = np.broadcast_to(-(man * U / h ** (2 / 3)) ** 2 * X, (m, n)).astype("f")
    M = np.eye(4)
    M[:2, 3] = 4, 3.2
    b = FP.Body(shapes.cylinder(.4, -2, 1, .02))
    P = [c(0, 0, dx, s - h, s, np.full((m, n + 1), U), np.zeros((m + 1, n)), manning=man) for c in (FP.Patch, FG.GpuPatch)]
    for f in range(60):
        for p in P:
            p.frame([(b, M, (0, 0))])
    d = float(np.abs(P[0].h - P[1].h).max())
    R["card against processor, mm"] = d * 1e3
    say(f"Card against processor after 60 pictures: largest difference {d * 1e3:.4f} mm  {'OK' if d < 1e-3 else 'DIFFERENT'}")


def steps():
    import gpu
    import live, scenes, flowpatch
    live.SLICE = 1e9                                    # every picture finished before it is shown and timed
    yield 2.0
    say("Fresing water test (task 0796)")
    say(f"Card: {gpu.platform.renderer_get()} ({gpu.platform.backend_type_get()}, {gpu.platform.version_get()})")
    say(f"Blender {bpy.app.version_string}, {os.cpu_count()} processor threads")
    R["card"] = gpu.platform.renderer_get()
    try:
        compare()
    except Exception as e:                              # noqa: BLE001
        say(f"The card's water did not work: {type(e).__name__}: {str(e)[:300]}")
        R["card error"] = traceback.format_exc()
    say("")
    say('"pict./s" = pictures a second in the 3D view, everything included. Aim: 25.')
    say(f"{'':<34}{'cells':>12}{'pict./s':>9}{'water ms':>10}{'of it: card':>12}{'surface':>9}{'waves':>8}{'into view':>10}")
    todo = [("rock", dx, w) for dx in ((.1,) if QUICK else (.05, .025, .0125)) for w in ("card",)]
    todo += [("rock", .1 if QUICK else .05, "processor"), ("wheels", .1 if QUICK else .05, "card")]
    for case, dx, who in todo:
        if who == "processor":
            os.environ["FR0796_CPU"] = "1"
        else:
            os.environ.pop("FR0796_CPU", None)
        try:
            sc, W, i = getattr(scenes, case)(dx)
        except Exception as e:                          # noqa: BLE001
            say(f"{case} {dx * 100:g} cm: did not work – {type(e).__name__}: {str(e)[:200]}")
            continue
        look(case, i, "SOLID" if QUICK else "MATERIAL")
        yield 4.0
        T = {k: [] for k in ("run", "surf", "waves", "pic", "show")}
        W.p._run = timed(W.p._run, T["run"])
        W.p._surface = timed(W.p._surface, T["surf"])
        if W.p.waves is not None:
            W.p.waves.frame = timed(W.p.waves.frame, T["waves"])
        W.show = timed(W.show, T["show"])
        stamps, own = [], []

        def stamp(s, d=None):
            stamps.append(time.perf_counter())
            own.append(live.W.times.get("frame", 0) if live.W else 0)
        bpy.app.handlers.frame_change_post.append(stamp)
        sc.sync_mode = "NONE"
        sc.render.fps = 24
        start = 1 if case == "rock" else 36
        sc.frame_set(start)
        yield .5
        stamps.clear()
        own.clear()
        for v in T.values():
            v.clear()
        wall = sc.render.fps
        sc.render.fps = 240                             # not held back by the film's own speed; the water keeps its 24
        with ctx():
            bpy.ops.screen.animation_play()
        n = 12 if QUICK else 68
        t0 = time.time()
        while len(stamps) < n and time.time() - t0 < 60 and sc.frame_current < sc.frame_end - 1:
            yield .1
        with ctx():
            if win().screen.is_animation_playing:
                bpy.ops.screen.animation_cancel(restore_frame=False)
        sc.render.fps = wall
        bpy.app.handlers.frame_change_post.remove(stamp)
        k = len(stamps)
        rate = (k - 1) / (stamps[-1] - stamps[0]) if k > 1 else 0
        med = lambda v: 1e3 * float(np.median(v)) if v else 0.0        # noqa: E731
        name = f"{case}, cells {dx * 100:g} cm, {who if type(W.p).__name__ != 'Patch' else 'processor'}"
        row = dict(name=name, cells=[W.p.nx, W.p.ny], rate=rate, water_ms=med(own[2:]), steps=W.p.nsub, kept_mb=W.bytes() / 1e6,
                   **{q: med(v) for q, v in T.items()})
        R["rows"].append(row)
        say(f"{name:<34}{W.p.nx:>6} x{W.p.ny:>4}{rate:>9.1f}{row['water_ms']:>10.1f}{row['run']:>12.1f}{row['surf']:>9.1f}"
            f"{row['waves']:>8.1f}{row['show']:>10.1f}")
        yield .5
        # by hand: the first thing moved to and fro, as a mouse does
        ob = bpy.data.objects[W.things[0][0]]
        if case == "rock":
            n0, t0, x0 = W.p.t, time.perf_counter(), ob.location.copy()
            while time.perf_counter() - t0 < (2 if QUICK else 5):
                a = time.perf_counter() - t0
                ob.location.x = x0.x + .8 * np.sin(2.2 * a)
                ob.location.y = x0.y - .5 * np.sin(1.3 * a)
                yield .01
            rate = (W.p.t - n0) * W.p.fps / (time.perf_counter() - t0)
            row["drag_rate"] = rate
            say(f"   moved by hand:{rate:>41.1f}")
            ob.location = x0
            yield .5
        if (case == "wheels" or dx == .05) and who == "card" or QUICK and who == "card":
            # a film of the view, and one render
            f0 = 1 if case == "rock" else 44
            sc.frame_start = 1
            W.read_path(sc)
            for f in range(1, f0):
                sc.frame_set(f)
            sc.render.resolution_x, sc.render.resolution_y = 1280, 720
            im = sc.render.image_settings
            try:
                im.media_type = "VIDEO"
            except (AttributeError, TypeError):
                pass
            im.file_format = "FFMPEG"
            sc.render.ffmpeg.format = "MPEG4"
            sc.render.ffmpeg.codec = "H264"
            sc.render.ffmpeg.constant_rate_factor = "HIGH"
            keep = sc.frame_start, sc.frame_end
            path = os.path.join(OUT, f"view_{case}.mp4")
            sc.render.filepath = path
            sc.render.use_file_extension = False
            sc.frame_start, sc.frame_end = f0, f0 + (5 if QUICK else 71)
            with ctx():
                bpy.ops.render.opengl(animation=True, view_context=True)
            sc.frame_start, sc.frame_end = keep
            yield .5
            try:
                im.media_type = "IMAGE"
            except (AttributeError, TypeError):
                pass
            im.file_format = "PNG"
            pr = bpy.context.preferences.addons["cycles"].preferences
            for kind in ("OPTIX", "CUDA", "HIP"):
                try:
                    pr.compute_device_type = kind
                    pr.get_devices()
                    on = [d for d in pr.devices if d.type == kind]
                    if on:
                        for d in pr.devices:
                            d.use = d.type == kind
                        sc.cycles.device = "GPU"
                        break
                except TypeError:
                    continue
            if not QUICK:
                sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
                sc.cycles.samples = 256
            else:
                sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples = 320, 180, 4
            sc.frame_set(f0 + (3 if QUICK else 20))
            sc.render.filepath = os.path.join(OUT, f"render_{case}.png")
            t = time.time()
            bpy.ops.render.render(write_still=True)
            row["render_s"] = time.time() - t
            say(f"   one render, {sc.render.resolution_x} x {sc.render.resolution_y}, {sc.cycles.samples} samples ({sc.cycles.device}): {row['render_s']:.1f} s")
            yield .5


def timed(fn, into):
    def g(*a, **k):
        t = time.perf_counter()
        try:
            return fn(*a, **k)
        finally:
            into.append(time.perf_counter() - t)
    return g


G = steps()


def tick():
    bad = False
    try:
        return next(G)
    except StopIteration:
        say("")
        say("The Live water: done.")
    except Exception:                                   # noqa: BLE001
        bad = True
        say("Something stopped the test:")
        say(traceback.format_exc())
    json.dump(R, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    sys.stdout.flush()
    os._exit(1 if bad else 0)


bpy.app.timers.register(tick, first_interval=2.0, persistent=True)
