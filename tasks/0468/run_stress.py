"""Study 0465: the PC check's Stress lines on an invented ship (or the 0315 topside), in a real Blender.

    xvfb-run -a <blender> --background --python tasks/0465/run_stress.py -- <out dir> <model> [only=a,b] [quick]

<model>: ``topside`` (0315's stress model, as the app makes it) or ``ship:<size>`` (``ship_scene.py`` here:
11k / 25k / 50k / 100k / 100k-simple ...). The app must be installed in BLENDER_USER_RESOURCES (ci_real_app.install).
What it changes for the study, nothing in the app:
- ``stress.make_model`` makes the ship (revision B too) when the model is a ship;
- ``stress._animation`` moves the ship's joints (crane slew / luff / hoist, carousel, A-frame, overboarding wheel,
  tensioner squeeze, the doors);
- ``stress.solid`` turns 2 pictures, not 12 (software OpenGL here: 16 s a picture at 11k – the view's speed on a real
  graphics card comes from 0415's per-object costs, not from this machine);
- three study lines at the end: ``ship.stages`` (where the Normal import's time goes, 0366's stage clocks),
  ``ship.eevee`` (an EEVEE still) and ``ship.sea`` (the moving Simple sea, ms a frame, as 0396 measured it).
"""
import json
import math
import os
import sys
import time

import addon_utils

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(argv[0])
MODEL = argv[1]
OPTS = dict(a.split("=", 1) if "=" in a else (a, "1") for a in argv[2:])
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)

mod = next(m for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
addon_utils.enable(mod.__name__, default_set=True)
import importlib  # noqa: E402
P = mod.__name__
stress = importlib.import_module(P + ".pccheck.stress")
runner = importlib.import_module(P + ".pccheck.runner")
heavy = importlib.import_module(P + ".pccheck.heavy")

if MODEL.startswith("ship:"):
    SIZE = MODEL.split(":", 1)[1]
    import subprocess

    def make_model(out, revision="A", timeout=7200):
        info = os.path.splitext(out)[0] + ".info.json"
        py = importlib.import_module(P + ".importer.runner").python_executable()
        env = dict(os.environ)
        for var in ("PYTHONHOME", "PYTHONSTARTUP", "PYTHONUSERBASE"):
            env.pop(var, None)
        env["PYTHONPATH"] = os.pathsep.join(p for p in sys.path if p and os.path.isdir(p))
        subprocess.run([py, os.path.join(HERE, "ship_scene.py"), out, "--size", SIZE, "--revision", revision,
                        "--json", info], check=True, env=env, stdout=subprocess.DEVNULL, timeout=timeout)
        with open(info, encoding="utf-8") as fh:
            got = json.load(fh)
        try:
            os.link(out, os.path.join(OUT, f"ship_{revision}.step"))        # kept for the contact sheet
        except OSError:
            pass
        with open(os.path.join(OUT, f"model_{revision}.json"), "w", encoding="utf-8") as fh:
            json.dump(got, fh, indent=1)
        return got

    stress.make_model = make_model

    def _animation(scene, seconds):
        a = scene.fresing.animations.get("Stress") or scene.fresing.animations.add()
        a.name, a.fps, a.tail, a.quality, a.video = "Stress", "25", 0.0, "preview", "MP4"
        while len(a.blocks):
            a.blocks.remove(0)
        t = seconds
        want = [(": Slew", 0.0, 0.6, {"to_angle": math.radians(120)}),
                (": Boom luff", 0.2, 0.3, {"to_angle": math.radians(20)}),
                (": Hoist", 0.4, 0.2, {"to_dist": 4.0}),
                (": Carousel turn", 0.0, 1.0, {"to_angle": math.radians(90)}),
                (": A-frame tilt", 0.3, 0.5, {"to_angle": math.radians(-40)}),
                (": Wheel turn", 0.0, 1.0, {"to_angle": math.radians(60)}),
                (": Squeeze", 0.1, 0.3, {"to_dist": -0.05}),
                (": Swing", 0.1, 0.3, {"to_angle": math.radians(90)})]
        for end, start, dur, extra in want:
            for j in scene.fresing.joints:
                if not j.name.endswith(end):
                    continue
                b = a.blocks.add()
                b.kind, b.joint, b.start, b.duration, b.easing, b.use_from = "JOINT", j.name, t * start, t * dur, "LINEAR", False
                for k, v in extra.items():
                    setattr(b, k, v)
        return a

    stress._animation = _animation

import bpy  # noqa: E402

# --- study lines --------------------------------------------------------------------------------------------
line = stress.stress_line


@line("ship.stages", "Study: where the Normal import's time goes", 60, 999, requires=("stress.model",),
      what="Imports the model at Normal once more from its STEP with a clock round every stage (0366)",
      shows="Reader parse / transfer / meshing / cache and Blender's meshes / objects / sorting", not_shown="-")
def ship_stages(ctx):
    step = stress._step(ctx)
    got = heavy.import_stages(lambda: ctx.fresh(step, quality="normal", read_again=True))
    for k, v in sorted(got["reader"].items()):
        if isinstance(v, (int, float)):
            ctx.metric("reader: " + k, float(v), "")
    for k, v in got["blender"].items():
        ctx.metric(k, float(v), "s")
    ctx.metric("import, whole", got["total"], "s")
    with open(os.path.join(OUT, "stages.json"), "w", encoding="utf-8") as fh:
        json.dump({"reader": got["reader"], "blender": got["blender"], "total": got["total"]}, fh, indent=1)
    return f"{got['total']:.0f} s"


@line("ship.eevee", "Study: an EEVEE still", 30, 999, requires=("stress.import_normal",),
      what="An EEVEE picture 960 x 540 of the whole model", shows="EEVEE time and memory", not_shown="-")
def ship_eevee(ctx):
    scene = bpy.context.scene
    if scene.camera is None:
        stress._camera(scene)
    r = scene.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 960, 540, 100
    try:
        scene.eevee.taa_render_samples = 16
    except AttributeError:
        pass
    r.filepath = os.path.join(OUT, "eevee.png")
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    ctx.metric("eevee still", time.time() - t0, "s")
    return f"{time.time() - t0:.1f} s"


@line("ship.sea", "Study: the moving sea with the model in it", 30, 999, requires=("stress.import_normal",),
      what="Background Sea, Simple, Rough; frame_set over 30 frames, ms a frame (0396's way)", shows="-", not_shown="-")
def ship_sea(ctx):
    world = importlib.import_module(P + ".blender.world")
    scene = bpy.context.scene
    s = scene.fresing

    def cost(n=30):
        scene.frame_set(1)
        t0 = time.perf_counter()
        for f in range(2, 2 + n):
            scene.frame_set(f)
        return (time.perf_counter() - t0) / n * 1000
    ctx.metric("still, no sea", cost(), "ms/frame")
    t0 = time.time()
    s.background, s.env_detail, s.sea_state = "SEA", "SIMPLE", "ROUGH"
    world.apply(scene, s)
    bpy.context.view_layer.update()
    ctx.metric("make the sea", time.time() - t0, "s")
    ms = cost()
    ctx.metric("moving sea", ms, "ms/frame")
    hf = bpy.data.objects.get("FR Sea: hull foam")
    if hf is not None:
        hf.hide_viewport = True
        ctx.metric("moving sea, hull foam hidden", cost(), "ms/frame")
        hf.hide_viewport = False
    return f"{ms:.1f} ms a frame"


def main():
    os.environ.setdefault("FRESING_PCCHECK_NO_OPEN", "1")
    os.environ["FRESING_PCCHECK_DIR"] = os.path.join(OUT, "history")
    checks = importlib.import_module(P + ".pccheck.checks")
    if "solid12" not in OPTS:                 # 2 turning pictures, not 12
        for ln in checks.LINES:
            if ln.id == "stress.solid":
                real = ln.fn

                def few(ctx, _real=real):
                    import builtins
                    rng = builtins.range

                    def short(*a):
                        return rng(2) if a == (12,) else rng(*a)
                    stress.range = short          # the line's loop reads the module's global ``range``
                    try:
                        return _real(ctx)
                    finally:
                        del stress.range
                ln.fn = few
    order = ["stress.model", "stress.import_draft", "stress.import_normal", "ship.stages", "stress.lists",
             "stress.select", "stress.solid", "stress.live", "stress.build", "stress.drag", "stress.clash",
             "ship.sea", "stress.save", "stress.backup", "stress.undo", "stress.render", "ship.eevee",
             "stress.web3d", "stress.update"]
    only = OPTS.get("only", "")
    want = [x for x in order if not only or x in only.split(",") or x == "stress.model"]
    by_id = {ln.id: ln for ln in checks.LINES}
    lines = [by_id[i] for i in want if i in by_id]
    t0 = time.time()

    def dump(run, final=False):
        rows = []
        for r in run.results:
            rows.append({"id": r.id, "status": r.status, "seconds": round(r.seconds or (time.time() - r.started), 1),
                         "reason": r.reason, "note": r.note, "metrics": {k: v[0] for k, v in r.metrics.items()}})
        with open(os.path.join(OUT, "results.json"), "w", encoding="utf-8") as fh:
            json.dump({"model": MODEL, "minutes": round((time.time() - t0) / 60, 1), "finished": final,
                       "lines": rows}, fh, indent=1)

    for ln in lines:                          # results so far after every line: a run the machine stops still counts
        real_fn = ln.fn

        def logged(ctx, _real=real_fn):
            try:
                return _real(ctx)
            finally:
                dump(ctx.run)
        ln.fn = logged
    run = runner.run("stress", desktop=OUT, open_report=False, lines=lines)
    dump(run, final=True)
    print("STUDY DONE", OUT, flush=True)


main()
