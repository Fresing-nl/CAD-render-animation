"""Study 0808: the prototypes in the real app (bpy as a module). Nothing of fresing_render is changed.
What is new here and not in the app: ``link`` / ``ball_cylinder`` (today's cylinder with a free aim), ``Worked`` (the loop
solver writing ordinary joint values: live and as keys)."""
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2])]
import bpy  # noqa: E402
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import ballfit  # noqa: E402
import loops  # noqa: E402
import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, cylinders, joints  # noqa: E402

MODELS = Path(os.environ.get("MODELS_0808", "/root/work0808/models"))
GEO = json.loads((MODELS / "geo.json").read_text())


def fresh(step, first=[True], quality="normal"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    if first[0]:
        fresing_render.register()
        first[0] = False
    sc = bpy.context.scene
    sc.fresing.out_folder = "/tmp"
    assert bpy.ops.fresing.import_step(filepath=str(step), quality=quality) == {"FINISHED"}
    return bpy.context.scene


def update():
    bpy.context.view_layer.update()


def ob(sc, name):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


def mm(p):
    return Vector([1e-3 * float(c) for c in p])


def _frame(p, q):
    """At p, X towards q."""
    x = (q - p).normalized()
    h = Vector((0, 0, 1)) if abs(x.z) < 0.9 else Vector((0, 1, 0))
    y = h.cross(x).normalized()
    m = Matrix((x, y, x.cross(y))).transposed().to_4x4()
    m.translation = p
    return m


def _free_aim(aim, target):
    for c in list(aim.constraints):
        aim.constraints.remove(c)
    c = aim.constraints.new("DAMPED_TRACK")            # the shortest turn from where it was drawn: no spin of its own
    c.name, c.target, c.track_axis = "Aim at the other ball", target, "TRACK_X"


def ball_cylinder(sc, name, barrel, rod, a, on_a, b, on_b):
    """Today's cylinder, its barrel free to aim any way."""
    fw = _frame(a, b)
    pw = fw.copy()
    pw.translation = b
    with joints.cad_pose(sc, objs=[barrel, rod, on_a, on_b]):
        c = cylinders._build(sc, name, [barrel], [rod], [], fw, pw, on_a, on_b)
        _free_aim(c.barrel_empty, c.pin)
    update()
    return c


def link(sc, name, part, a, on_a, b, on_b):
    """A rod of one part with a ball at both ends: sits on ball a, aims at ball b."""
    K = cylinders
    with joints.cad_pose(sc, objs=[part, on_a, on_b]):
        coll, size = part.users_collection[0], 0.02
        fw = _frame(a, b)
        pw = fw.copy()
        pw.translation = b
        frame = K._new_empty(f"Rod {name}", K.KIND_FRAME, coll, size, "SPHERE", name)
        K._place(frame, on_a, fw)
        pin = K._new_empty(f"Rod {name} (end)", K.KIND_PIN, coll, size, "SPHERE", name)
        K._place(pin, on_b, pw)
        aim = K._new_empty(f"Rod {name} (aim)", K.KIND_BARREL, coll, size, "PLAIN_AXES", name)
        K._place(aim, frame, fw, fw)
        _free_aim(aim, pin)
        update()
        joints._attach(part, aim, fw)
    for e in (frame, pin, aim):
        e.hide_set(True)
    update()
    return frame, pin, aim


class Worked:
    """The joints a closed loop decides: worked out from the user's joints, live (one call) or for every frame (keys)."""

    def __init__(self, sc, lp):
        self.sc, self.lp = sc, lp
        self.user = [n for n in lp.order if not lp.J[n].free and n in sc.fresing.joints]
        self.free = [n for n in lp.order if lp.J[n].free]
        self.last = ""

    def live(self):
        """What a slider move costs: read the user's joints, solve, set the others. Out of reach: put back, say why."""
        js = self.sc.fresing.joints
        try:
            v = self.lp.solve({n: joints.get_value(js[n]) for n in self.user})
            self.last = ""
        except loops.Unreachable as e:
            v = self.lp.v
            self.last = str(e)
            for n in self.user:
                joints.set_value(js[n], v[n], use_limits=False)
        for n in self.free:
            joints.set_value(js[n], v[n], use_limits=False)
        return self.last

    def keys(self, f_end):
        """After Build: every worked-out joint gets its value on every frame, read from the user's joints' curves."""
        js = self.sc.fresing.joints
        path = f'["{joints.VALUE}"]'
        cur = {}
        for n in self.user:
            ad = js[n].motion.animation_data
            fc = animation._channelbag(js[n].motion, "OBJECT").fcurves.find(path, index=0) if ad and ad.action else None
            cur[n] = fc.evaluate if fc is not None else (lambda _f, x=joints.get_value(js[n]): x)
        rows, stuck = {n: [] for n in self.free}, ""
        for f in range(1, f_end + 1):
            try:
                v = self.lp.solve({n: c(f) for n, c in cur.items()})
            except loops.Unreachable as e:
                stuck, v = stuck or f"frame {f}: {e}", self.lp.v
            for n in self.free:
                rows[n].append((f, v[n], "LINEAR", "AUTO"))
        for n, k in rows.items():
            animation._write(animation._channelbag(js[n].motion, "OBJECT"), path, 0, k)
        return stuck


def swashplate():
    """The whole set-up from the plain STEP. Returns (scene, Worked, links)."""
    t0 = time.perf_counter()
    sc = fresh(MODELS / "swashplate.step")
    t1 = time.perf_counter()
    g = GEO["swash"]
    lp = loops.swash(g)
    parts = {o[build.PROP_NAME]: o for o in build.iter_parts(sc)}
    A = lambda n: ob(sc, n + ".ASM")                                      # noqa: E731
    moves = {"Height": ("SWASH.BALL", "HOUSING"), "Tilt X": ("SWASH.FIXED", "SWASH.BALL"), "Tilt Y": ("SWASH.FIXED", None),
             "Ring twist": ("SWASH.FIXED", None), "Ring turn": ("SWASH.TURNING", "SWASH.FIXED"), "Rotor": ("ROTOR", "HOUSING"),
             "Scissor upper": ("SCISSOR.UPPER", "ROTOR"), "Scissor lower": ("SCISSOR.LOWER", "SCISSOR.UPPER"),
             **{f"Blade {k}": (f"BLADE.{k}", "ROTOR") for k in range(1, 5)}}
    for n in lp.order:
        j, (what, on) = lp.J[n], moves[n]
        joints.create(sc, "SLIDE" if j.kind == "slide" else "ROTATE", [A(what)], Vector(j.o), Vector(j.d), name=n,
                      base=A(on) if on else None)
        if n in ("Rotor", "Ring turn"):
            joints.set_motor(sc, sc.fresing.joints[n], True)
    t2 = time.perf_counter()
    links, found = {}, []
    owner = lambda p: build.logical_parent(p)                             # noqa: E731
    for k in range(1, 5):
        rod = parts[f"PITCH LINK.{k}"]
        es = ballfit.ends(rod, [p for p in parts.values() if p is not rod])
        found.append((rod.name, es))
        (a, _r, oa), (b, _q, obb) = es
        if "BLADE" in oa.name:
            a, oa, b, obb = b, obb, a, oa
        links[f"Pitch link {k}"] = link(sc, f"Pitch link {k}", rod, Vector(a), owner(oa), Vector(b), owner(obb))
    for k in range(1, 4):
        ba, ro = parts[f"ACTUATOR.{k}.BARREL"], parts[f"ACTUATOR.{k}.ROD"]
        others = [p for p in parts.values() if p not in (ba, ro)]
        ea = [e for e in ballfit.ends(ba, others) if e[2] is not None][0]
        eb = [e for e in ballfit.ends(ro, others) if e[2] is not None][0]
        found += [(ba.name, [ea]), (ro.name, [eb])]
        links[f"Actuator {k}"] = ball_cylinder(sc, f"Actuator {k}", ba, ro, Vector(ea[0]), owner(ea[2]), Vector(eb[0]), owner(eb[2]))
    t3 = time.perf_counter()
    w = Worked(sc, lp)
    w.found, w.times = found, dict(import_s=t1 - t0, joints_s=t2 - t1, balls_and_rods_s=t3 - t2)
    return sc, w, links
