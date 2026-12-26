"""0847a's real rig texts (test car, truck; mirrored, turned round, turned about z; made-up forklift, 4-axle, all-wheel) ->
0846b's from_rig -> a steady circle: every wheel's angle and rolling against 0847's own roll_step (exact arc), and the place of
the top object. Also: rolls + top object against an independent no-slip sum on a planned S-bend with reversing."""
from _here import say, ROOT
import json, math, os, tempfile
import numpy as np
from fresing_render.core import auto_contacts as AC, vehicle_find as F, vehicle_rig as V, drive as D, drive_car as C, drive_models, drive_plan as P
from fresing_render.importer import step_reader
def parts(name):
    d = tempfile.mkdtemp(); step_reader.read_step(os.path.join(ROOT, "tests", "data", f"test_{name}.step"), d, "draft", workers=0)
    return AC.from_cache(d)
def moved(ps, M): return [AC.Part(p.key, p.name, p.shape, M @ p.matrix) for p in ps]
def spec(ps, **k): return json.loads(json.dumps(F.spec_of(F.look(ps, **k), "T")))
def veh(steer, xs, hw=0.6, r=0.3):
    return {"format": 1, "name": "v", "axles": [{"steered": k in steer, "suspension": V.NONE, "sides": {s: {"wheel": {"parts": [f"{k}{s}"],
        "at": [x, hw * V.SIDES[s], r], "r": r}} for s in "LR"}} for k, x in enumerate(xs)]}
car, truck = parts("car"), parts("truck")
rigs = {"car": (spec(car), "car"), "truck": (spec(truck), "truck"), "car mirrored": (spec(moved(car, np.diag([1.0, -1, 1, 1]))), "car"),
    "car turned round": (spec(car, forward=(-1.0, 0, 0)), "car"), "car 250 deg": (spec(moved(car, V.turn_about((0, 0, 0), V.Z, math.radians(250)))), "car"),
    "truck 90 deg": (spec(moved(truck, V.turn_about((0, 0, 0), V.Z, math.radians(90)))), "truck"),
    "forklift": (veh({1}, (0.0, -1.6)), "forklift"), "four axles": (veh({0, 1}, (0, -1.95, -5.6, -6.97), 1.0, .5), "truck"),
    "all steer 5": (veh(range(5), (0, -1.65, -3.3, -10.15, -11.8), 1.2, .69), "crane"),
    "front+rear steer": (veh({0, 2}, (0, -3, -6), 1.0, .5), "crane")}
for n, (rig, like) in rigs.items():
    m = C.from_rig(rig, drive_models.make(like))
    lim = V.largest_steer(rig); kr = V.curve_of(rig, lim)
    say(f"{n:18s} line {m.line:7.3f} rig {V.turn_line(rig):7.3f}  base {m.chassis.base:.3f} rig {V.steer_base(rig):.3f}  tightest bend model {m.kmax:.4f} rig {kr:.4f}  Steer at kmax {math.degrees(float(m.steer_angle(m.kmax))):.2f} rig limit {math.degrees(lim):.2f}")
    worst_a = worst_r = 0.0
    for k in (0.6 * min(m.kmax, kr), -0.9 * min(m.kmax, kr), 0.0):
        for sg in (1.0, -1.0):                                       # ahead, astern
            fps, v, N = 25.0, 1.0, 101
            t = np.arange(N) / fps; h = 0.7 + sg * k * v * t; z = np.zeros(N)
            x = np.array([(math.sin(a) - math.sin(0.7)) / k for a in h]) if k else sg * v * t * math.cos(0.7)
            y = np.array([-(math.cos(a) - math.cos(0.7)) / k for a in h]) if k else sg * v * t * math.sin(0.7)
            tr = P.Track(*([t, x, y, h, z + sg * v, z, z + sg * k * v] + [z] * 13), fps=fps)
            w = C.wheels(m, tr)
            _M, rolls = V.roll_step(rig, V.steer_of(rig, k), sg * v * t[-1])
            for i, s, d in V.stations(rig):
                st, ro = w.of(f"{i + 1}{s}")
                want = V.wheel_turn(rig, rig["axles"][i], s, k)[1] if i in V.steered(rig) else 0.0
                worst_a = max(worst_a, abs(st[50] - want)); worst_r = max(worst_r, abs(ro[-1] / rolls[f"{i + 1}{s}.roll"] - 1))
    say(f"{'':18s} worst wheel angle off {math.degrees(worst_a):.3f} deg, rolling off {100 * worst_r:.2f} %")
one = veh({0}, (0.0, -2.5)); del one["axles"][1]["sides"]["R"]
say("one wheel missing on the rear axle: the rig's own check says", [q.text for q in V.check(one)], "bad" if any(q.bad for q in V.check(one)) else "can be made")
m = C.from_rig(one, drive_models.make("car")); names = [q[0] for q in m.chassis.stations()]
say("  rig joints", [f"{i + 1}{s}.roll" for i, s, _d in V.stations(one)], " model's wheels", names, " where the model has that wheel: y =", m.chassis.stations()[-1][2], "rig y =", one["axles"][1]["sides"]["L"]["wheel"]["at"][1])
try: C.wheels(m, tr).of("2L")
except Exception as e: say("  w.of('2L') ->", type(e).__name__, e)
two = veh({0}, (0.0, -2.5, -4)); two["axles"][1]["sides"] = {}
say("an axle with no wheel ticked: rig check", [q.text for q in V.check(two)], V.problems(two))
try: C.from_rig(two, drive_models.make("car")); say("  model made")
except Exception as e: say("  from_rig ->", type(e).__name__, e)
