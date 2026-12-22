"""Study 0808 step 8. python speed.py solver | app [stress.step]"""
import sys

if sys.argv[1] == "solver":
    import json
    import math
    import time

    import numpy as np

    import closed
    import loops
    from bodies import Bodies
    geo = json.load(open("/root/work0808/models/geo.json"))["swash"]
    N = 360
    rot = [2 * math.pi * k / N for k in range(1, N + 1)]
    lp = loops.swash(geo)
    lp.solve({"Height": .03})
    lp.solve({"Tilt X": math.radians(8)})
    best = []
    for _ in range(3):
        t = time.perf_counter()
        for a in rot:
            lp.solve({"Rotor": a})
        best.append(time.perf_counter() - t)
        lp.v = {**lp.v, "Rotor": 0.0, "Ring turn": lp.v["Ring turn"] - 2 * math.pi}
    print("joint-coordinate solver: %.2f ms a frame" % (1000 * min(best) / N))
    A = np.array(rot)
    best = []
    for _ in range(5):
        t = time.perf_counter()
        c = closed.swash(geo, np.full(N, .03), np.full(N, math.radians(8)), np.zeros(N), A)
        best.append(time.perf_counter() - t)
    print("exact formulas, all 360 frames at once: %.2f ms = %.4f ms a frame" % (1000 * min(best), 1000 * min(best) / N))
    B = Bodies(lp)
    v = dict(lp.v)
    t = time.perf_counter()
    for a in rot[:60]:
        B.solve({"Height": .03, "Tilt X": math.radians(8), "Tilt Y": 0.0, "Rotor": a})
    print("every part free (13 parts, least squares): %.2f ms a frame" % (1000 * (time.perf_counter() - t) / 60))
    raise SystemExit

import app
from app import MODELS, animation, bpy, joints, math, np, time, update

stress = sys.argv[2] if len(sys.argv) > 2 else None
if stress:
    plain = app.fresh

    def fresh(step, *a, **k):
        t = time.perf_counter()
        sc = plain(stress, quality="draft")
        print("stress model in %.0f s" % (time.perf_counter() - t), flush=True)
        assert bpy.ops.fresing.import_step(filepath=str(step), quality="normal") == {"FINISHED"}
        return sc
    app.fresh = fresh
sc, w, links = app.swashplate()
print("parts in the scene:", sum(1 for _ in app.build.iter_parts(sc)), "set-up", {k: round(v, 2) for k, v in w.times.items()}, flush=True)
j, J = sc.fresing.joints, lambda n: sc.fresing.joints[n]                   # noqa: E731
for _ in range(4):
    update()


def ms(fn, n=40):
    r = []
    for k in range(n):
        t = time.perf_counter()
        fn(k)
        r.append(1000 * (time.perf_counter() - t))
    return "%.1f" % float(np.median(r))


def drag(k, solve):
    joints.set_value(J("Tilt X"), math.radians(4 * math.sin(k / 5)), use_limits=False)
    if solve:
        w.live()
    update()


print("slider move (Tilt X), joint only:", ms(lambda k: drag(k, False)), "ms; with the loop solver:", ms(lambda k: drag(k, True)), "ms", flush=True)
s0 = ms(lambda k: (joints.set_value(J("Tilt X"), math.radians(4 * math.sin(k / 5)), use_limits=False), w.live()))
print("   of that solver + writing 9 joints:", s0, "ms")
update()
a = sc.fresing.animations.add()
a.name = "Speed"
for kind, n, st, du, v in (("MOTOR", "Rotor", 0, 3.0, 0), ("JOINT", "Tilt X", .3, 1.5, math.radians(8))):
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration = kind, n, st, du
    if kind == "MOTOR":
        b.speed_rpm = 32
    else:
        b.to_angle = v
t = time.perf_counter()
animation.bake(sc, a)
t1 = time.perf_counter()
w.keys(sc.frame_end)
print("Build: %.2f s, the loop's keys %.2f s for %d frames" % (t1 - t, time.perf_counter() - t1, sc.frame_end))
sc.frame_set(1)
print("frame change:", ms(lambda k: sc.frame_set(2 + k)), "ms", flush=True)
