"""Study 0808 step 4: how the swashplate gets on with the rest of today's app. python fits.py <result.json>"""
import sys
import traceback

from app import *  # noqa: F401,F403
from app import GEO, Vector, animation, bpy, joints, json, math, np, ob, swashplate, time, update
from fresing_render.blender import clash, lead_motions, review_motions, states
from fresing_render.core import lead_motions as core

sc, w, links = swashplate()
s, g, out = sc.fresing, GEO["swash"], {}
V = lambda o, p: (o, o.matrix_world.inverted() @ Vector([1e-3 * c for c in p]))                       # noqa: E731
pairs = [(V(ob(sc, "SWASH.TURNING RING"), g["link_a"][k]), V(ob(sc, f"BLADE.{k + 1}"), g["link_b"][k])) for k in range(4)]


def rods():
    """Worst error of a pitch link's length, mm."""
    update()
    update()
    return max(abs(1e3 * (a.matrix_world @ p - b.matrix_world @ q).length - 1e3 * L0) for ((a, p), (b, q)), L0 in zip(pairs, LEN))


LEN = [(a.matrix_world @ p - b.matrix_world @ q).length for (a, p), (b, q) in pairs]
put = lambda **v: [joints.set_value(s.joints[n.replace("_", " ")], x, use_limits=False) for n, x in v.items()]   # noqa: E731


def try_(name, fn):
    try:
        out[name] = fn()
    except Exception as e:                                                # noqa: BLE001
        traceback.print_exc()
        out[name] = "stopped: " + repr(e)[:300]
    print(name, "->", out[name], flush=True)


def poses():
    put(Height=.02, Tilt_X=math.radians(6), Rotor=1.0)
    w.live()
    a = rods()
    states.save_pose(sc, "Tilted")
    put(Height=0, Tilt_X=0, Rotor=0)
    w.live()
    states.apply_pose(sc, "Tilted")
    return dict(before=a, after_go_to_pose=rods(), after_live_too=(w.live(), rods())[1])


def lead():
    put(Height=0, Tilt_X=0, Rotor=0)
    w.live()
    lm = lead_motions.add(sc, "All blades up", rows=[core.Row("Height", 0, .03, 0, 60), core.Row("Tilt X", 0, math.radians(8), 40, 100)])
    e = e0 = 0
    for p in range(0, 101, 10):
        lead_motions.apply(sc, lm, p)
        e0 = max(e0, rods())
        w.live()
        e = max(e, rods())
    return dict(slider_alone_mm=e0, slider_with_live_solver_mm=e)


def built():
    a = s.animations.add()
    a.name = "Fit"
    for kind, joint, start, dur, v in (("MOTOR", "Rotor", 0, 2.4, 0), ("JOINT", "Height", .2, .9, .036), ("JOINT", "Tilt X", 1.2, .9, 10)):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration = kind, joint, start, dur
        if kind == "MOTOR":
            b.speed_rpm = 30
        elif joint == "Height":
            b.to_dist = v
        else:
            b.to_angle = math.radians(v)
    animation.bake(sc, a)
    w.keys(sc.frame_end)
    return sc.frame_end


def clashes():
    t = time.perf_counter()
    rows = clash.check(sc, store=False).rows
    return dict(s=round(time.perf_counter() - t, 1), rows=[[getattr(r, "a", ""), getattr(r, "b", ""), round(1000 * getattr(r, "depth", 0), 2)] if not isinstance(r, dict) else r for r in rows][:12], n=len(rows))


def review():
    animation.clear_keys(sc)
    r = {}
    for st in review_motions.steps(sc):
        c = review_motions.checks(sc, st)
        words = [str(x) for x in c]
        r[st["name"] + " · " + st["kind"]] = words[:4]
    return r


for n, f in (("poses", poses), ("lead motion", lead), ("frames", built), ("clash check", clashes), ("review checks", review)):
    try_(n, f)
json.dump(out, open(sys.argv[1], "w"), indent=1, default=str)
