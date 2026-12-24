"""Task 0857b, the independent tester's file: written to BREAK "follows by a curve, two joints, stops at its limits", by
someone who did not write it. The expected values are plain sums worked out here (own Steffen cubic, own rounds, own
ratio units); the real place of the arrow comes from Blender's evaluated scene. Tests named ``test_fault_…`` prove a
fault found; they fail until it is mended.
"""

import bisect
import itertools
import math
import random

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, copy, joints  # noqa: E402

TURN = 2.0 * math.pi
CAM = [(0, 0), (90, 20), (180, 20), (270, 0), (360, 0)]
PER = {"ROTATE": 180.0 / math.pi, "SLIDE": 1000.0}          # degrees per rad, mm per m


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def new_scene(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(folder)
    root = bpy.data.objects.new("MACHINE", None)
    root[build.PROP_KIND], root[build.PROP_NAME], root[build.PROP_UID] = "assembly", "MACHINE", "root"
    root[build.PROP_ROOT] = True
    sc.collection.objects.link(root)
    return sc


@pytest.fixture()
def scene(tmp_path):
    return new_scene(tmp_path)


def J(sc, name):
    return joints.find(sc, name)


def make(sc, name, kind="ROTATE", at=0.0, base=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, y, z) for x in (0, .1) for y in (0, .1) for z in (0, .1)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    o = bpy.data.objects.new(name + " part", me)
    o[build.PROP_KIND], o[build.PROP_NAME], o[build.PROP_UID] = "part", name + " part", name
    sc.collection.objects.link(o)
    o.location.x = at
    o.parent = sc.objects["MACHINE"]
    build.set_mat(o, build.PROP_REST_BASIS, o.matrix_basis)
    bpy.context.view_layer.update()
    joints.create(sc, kind, [o], Vector((at, 0, 0)), Vector((0, 0, 1)), name=name, base=base)
    return J(sc, name)


def read(sc, name) -> float:
    """Where the arrow stands in the evaluated scene (rad, wrapped / m); the scene is up to date."""
    j = J(sc, name)
    dg = bpy.context.evaluated_depsgraph_get()
    f, m = (np.array(x.evaluated_get(dg).matrix_world) for x in (j.frame, j.motion))
    loc = np.linalg.inv(f) @ m
    return math.atan2(loc[1, 0], loc[0, 0]) if j.kind == "ROTATE" else float(loc[2, 3])


def stands(sc, name) -> float:
    bpy.context.view_layer.update()
    return read(sc, name)


def off_by(kind, got, want) -> float:
    return abs(math.remainder(got - want, TURN) if kind == "ROTATE" else got - want)


def check(sc, name, want, tol=3e-6):
    got, said = stands(sc, name), joints.get_value(J(sc, name))
    assert off_by(J(sc, name).kind, got, want) < tol, (name, "stands", got, "wanted", want)
    assert abs(said - want) < tol, (name, "the panel says", said, "wanted", want)


def put(sc, name, v):
    joints.set_value(J(sc, name), v)


# ---- the plain sums ---------------------------------------------------------------------------------------------------

def gear(lead, own, ratio):
    """What the panel's ratio means, in rad / m of this joint per rad / m of the leader."""
    return {("ROTATE", "ROTATE"): ratio, ("SLIDE", "SLIDE"): ratio, ("ROTATE", "SLIDE"): ratio / 1000.0 / TURN,
            ("SLIDE", "ROTATE"): math.radians(ratio) * 1000.0}[(lead, own)]


class Plain:
    """The smooth curve through points, from Steffen's paper: slope = (sign a + sign b) min(|a|, |b|, |p| / 2)."""

    def __init__(self, pts, repeat, length=360.0):
        pts = sorted(pts)
        self.repeat, self.length = repeat, length
        if repeat and pts[-1][0] - pts[0][0] < length - 1e-4:
            pts.append((pts[0][0] + length, pts[0][1]))
        self.x, self.y = [p[0] for p in pts], [p[1] for p in pts]
        n = len(pts) - 1
        h = [self.x[i + 1] - self.x[i] for i in range(n)]
        s = [(self.y[i + 1] - self.y[i]) / h[i] for i in range(n)]

        def inner(a, b, ha, hb):
            if a * b <= 0.0:
                return 0.0
            return math.copysign(2.0 * min(abs(a), abs(b), 0.5 * abs((a * hb + b * ha) / (ha + hb))), a)

        def border(a, b, ha, hb):
            q = a + (a - b) * ha / (ha + hb)
            return 0.0 if q * a <= 0.0 else math.copysign(min(abs(q), 2.0 * abs(a)), a)
        if repeat:
            first = inner(s[-1], s[0], h[-1], h[0])
            self.m = [first] + [inner(s[i - 1], s[i], h[i - 1], h[i]) for i in range(1, n)] + [first]
        elif n == 1:
            self.m = [s[0], s[0]]
        else:
            self.m = [border(s[0], s[1], h[0], h[1])] + [inner(s[i - 1], s[i], h[i - 1], h[i]) for i in range(1, n)] \
                + [border(s[-1], s[-2], h[-1], h[-2])]

    def __call__(self, x):
        more = 0.0
        if self.repeat:
            n = math.floor((x - self.x[0]) / self.length)
            x, more = x - n * self.length, n * (self.y[-1] - self.y[0])
        elif x <= self.x[0]:
            return self.y[0]
        elif x >= self.x[-1]:
            return self.y[-1]
        i = min(max(bisect.bisect_right(self.x, x) - 1, 0), len(self.x) - 2)
        h = self.x[i + 1] - self.x[i]
        t = (x - self.x[i]) / h
        a, b, c, d = self.y[i], self.y[i + 1], h * self.m[i], h * self.m[i + 1]
        return (a * (1 + 2 * t) * (1 - t) ** 2 + c * t * (1 - t) ** 2 + b * t * t * (3 - 2 * t) - d * t * t * (1 - t)) + more

    def neighbours(self, x):
        """(lowest, highest) of the two points ``x`` lies between."""
        more = 0.0
        if self.repeat:
            n = math.floor((x - self.x[0]) / self.length)
            x, more = x - n * self.length, n * (self.y[-1] - self.y[0])
        x = min(max(x, self.x[0]), self.x[-1])
        i = min(max(bisect.bisect_right(self.x, x) - 1, 0), len(self.x) - 2)
        lo, hi = sorted(self.y[i:i + 2])
        return lo + more, hi + more


def shaky(plain, x, per) -> float:
    """How much the curve changes over the last digit of Blender's 32-bit leader value (it adds 2 before it rounds)."""
    e = 2.0 * float(np.spacing(np.float32(abs(x / per) + 2.0))) * per
    return max(abs(plain(x + e) - plain(x)), abs(plain(x - e) - plain(x)))


def f32(v):
    return float(np.float32(v))


# ---- A. a thousand random curves -------------------------------------------------------------------------------------

def _case(rng, i):
    lead, own = rng.choice(["ROTATE", "SLIDE"]), rng.choice(["ROTATE", "SLIDE"])
    n, repeat = rng.randint(2, 12), rng.random() < 0.55
    span = 360.0 if lead == "ROTATE" and repeat else rng.choice([10.0, 200.0, 360.0, 900.0, 1500.0])
    start = rng.uniform(-200, 200)
    whole = repeat and (lead == "SLIDE" or rng.random() < 0.5)
    xs = [start] + sorted(start + span * rng.uniform(0.01, 0.99) for _ in range(n - 2)) + \
        [start + span * (1.0 if whole else rng.uniform(0.991, 0.998) if repeat else 1.0)]
    size = rng.choice([0.5, 5.0, 40.0, 300.0]) if own == "SLIDE" else rng.choice([1.0, 30.0, 170.0, 700.0])
    ys, y = [], rng.uniform(-size, size)
    for _ in xs:
        y = rng.choice([y, rng.uniform(-size, size), rng.uniform(-size, size)])         # (a third of them a rest)
        ys.append(y)
    if whole and rng.random() < 0.5:
        ys[-1] = ys[0]
    pts = [(f32(a), f32(b)) for a, b in zip(xs, ys)]
    second = None
    kind2 = rng.choice(["ROTATE", "SLIDE"])
    if rng.random() < 0.4:
        second = f32(rng.uniform(-3, 3) * {("ROTATE", "SLIDE"): 10.0, ("SLIDE", "ROTATE"): 1.0}.get((kind2, own), 1.0))
    c = f32(rng.uniform(-0.5, 0.5)) if rng.random() < 0.5 else 0.0
    hold = None
    if second is None and rng.random() < 0.4:
        a, b = sorted(rng.uniform(-size, size) / PER[own] for _ in range(2))
        hold = (f32(a), f32(b))
    return dict(lead=lead, own=own, pts=pts, repeat=repeat, kind2=kind2, second=second, c=c, hold=hold,
                length=360.0 if lead == "ROTATE" else max(p[0] for p in pts) - min(p[0] for p in pts))


def test_a_thousand_random_curves_stand_where_plain_sums_say(tmp_path):
    rng = random.Random(85702)
    sc = new_scene(tmp_path)
    slots = {}
    n = 0
    for a in ("ROTATE", "SLIDE"):                           # 3 of each: leader, second leader, follower
        for b in ("ROTATE", "SLIDE"):
            for c in ("ROTATE", "SLIDE"):
                slots[(a, b, c)] = []
                for k in range(3):
                    names = (f"L{n}", f"S{n}", f"F{n}")
                    for nm, kd in zip(names, (a, b, c)):
                        make(sc, nm, kd, n)
                    if a == "ROTATE":
                        joints.set_motor(sc, J(sc, names[0]), True)
                    slots[(a, b, c)].append(names)
                    n += 1
    waiting = [_case(rng, i) for i in range(1000)]
    done, bad, worst = 0, [], {"ROTATE": 0.0, "SLIDE": 0.0}
    calm, refused = {"ROTATE": 0.0, "SLIDE": 0.0}, 0
    while waiting:
        free = {k: list(v) for k, v in slots.items()}
        now, later = [], []
        for cs in waiting:
            here = free[(cs["lead"], cs["kind2"], cs["own"])]
            (now if here else later).append((cs, here.pop()) if here else cs)
        waiting = later
        for cs, (l, s, f) in now:
            j = J(sc, f)
            if j.hold_at_limits:
                j["hold_at_limits"] = False
            joints.set_follows(sc, j, l, ratio=1.0, offset_value=cs["c"])
            j = J(sc, f)
            if cs["hold"]:
                j["use_limits"] = True
                lo, hi = ("rot_min", "rot_max") if cs["own"] == "ROTATE" else ("slide_min", "slide_max")
                j[lo], j[hi] = cs["hold"]
            else:
                j["use_limits"] = False
            pts = list(cs["pts"])
            rng.shuffle(pts)                               # (typed in any order)
            joints.set_curve(sc, j, pts, cs["repeat"])
            if cs["second"] is not None:
                joints.set_second(sc, J(sc, f), s, cs["second"])
            if cs["hold"]:
                try:
                    joints.set_hold(sc, J(sc, f), True)
                except RuntimeError as exc:                 # (a curve that creeps on: thousands of rounds to a stop)
                    assert "too long" in str(exc) and cs["repeat"] and cs["pts"][0][1] != cs["pts"][-1][1], exc
                    assert not J(sc, f).hold_at_limits
                    cs["hold"], refused = None, refused + 1
            cs["plain"] = Plain(cs["pts"], cs["repeat"], cs["length"])
            cs["seen"] = []
        assert joints.couplings_simple(sc)
        moments = 26
        for t in range(moments):
            for cs, (l, s, f) in now:
                a, b = cs["pts"][0][0], cs["pts"][0][0] + cs["length"] if cs["repeat"] else cs["pts"][-1][0]
                if t < 6:
                    x = cs["pts"][rng.randrange(len(cs["pts"]))][0]               # on a point
                    if cs["repeat"] and t > 2:
                        x += rng.choice([-10, -3, -1, 1, 2, 10]) * cs["length"]
                elif cs["repeat"]:
                    x = rng.uniform(a - 10 * cs["length"], a + 10 * cs["length"])
                else:
                    x = rng.uniform(a - 0.3 * (b - a), b + 0.3 * (b - a))
                y = rng.uniform(-3, 3) if cs["kind2"] == "ROTATE" else rng.uniform(-0.8, 0.8)
                cs["x"], cs["two"] = x, y
                put(sc, l, x / PER[cs["lead"]])
                put(sc, s, y)
            bpy.context.view_layer.update()
            for cs, (l, s, f) in now:
                pl, own = cs["plain"], cs["own"]
                want = pl(cs["x"]) / PER[own] + cs["c"]
                if cs["second"] is not None:
                    want += gear(cs["kind2"], own, cs["second"]) * cs["two"]
                if cs["hold"]:
                    want = min(max(want, cs["hold"][0]), cs["hold"][1])
                got, said = read(sc, f), joints.get_value(J(sc, f))
                d = off_by(own, got, want)
                height = max(pl.y) - min(pl.y)
                soft = shaky(pl, cs["x"], PER[cs["lead"]]) / PER[own]
                ok = max(0.001, 2e-5 * height) / PER[own] + 3e-6 + soft  # (straight pieces beside the smooth curve)
                if d <= ok:
                    worst[own] = max(worst[own], d)
                    if soft < 1e-6 and height < 50.0:
                        calm[own] = max(calm[own], d)
                if d > ok or abs(said - want) > ok:
                    bad.append((round(d * 1e6, 2), cs["lead"], own, cs["repeat"], cs["x"], want, got, said, cs["second"],
                                cs["hold"], cs["pts"]))
                if cs["second"] is None and not cs["hold"]:                 # between its two neighbours, real place
                    lo, hi = (v / PER[own] + cs["c"] for v in pl.neighbours(cs["x"]))
                    if own == "SLIDE" and not lo - 3e-6 - soft <= got <= hi + 3e-6 + soft:
                        bad.append(("beyond its neighbours", cs["x"], got, lo, hi, cs["pts"]))
        done += len(now)
    print(f"26,000 places: {len(bad)} wrong; of the others the worst {worst}, of lifts under 50 mm / degrees that are "
          f"not steep {calm} (rad / m); stops refused: {refused}")
    assert refused <= 10
    assert done == 1000
    for b in bad:
        print(' ', b[:9])
    assert not bad, (len(bad), sorted(bad, key=lambda b: str(b[0]), reverse=True)[:4])


# ---- B. any order of changes ------------------------------------------------------------------------------------------

def settings(sc) -> dict:
    """All that says how each joint follows, read from the panel's own fields."""
    return {j.name: (j.kind, bool(j.is_motor), j.follows, round(j.couple_ratio, 6), round(joints.offset(j), 7), j.follows2,
                     round(j.ratio2, 6) if j.follows2 else None, tuple((p.x, p.y) for p in j.curve),
                     bool(j.curve_repeat) if len(j.curve) else None, bool(j.hold_at_limits)) for j in sc.fresing.joints}


def circle(sc) -> bool:
    up = {j.name: [n for n in (j.follows, j.follows2 if j.follows else "") if n] for j in sc.fresing.joints}

    def loops(n, above):
        return n in above or any(loops(m, above | {n}) for m in up.get(n, []))
    return any(loops(n, frozenset()) for n in up)


def plain_value(sc, name) -> float:
    """The value the fields promise, worked out one joint after the other by the plain sums above."""
    j = J(sc, name)
    if not j.follows:
        return float(j.motion["fr_value"])
    lead = J(sc, j.follows)
    x = plain_value(sc, lead.name)
    if len(j.curve):
        pts = [(p.x, p.y) for p in j.curve]
        length = 360.0 if lead.kind == "ROTATE" else max(p[0] for p in pts) - min(p[0] for p in pts)
        v = Plain(pts, j.curve_repeat, length)(x * PER[lead.kind]) / PER[j.kind]
    else:
        v = gear(lead.kind, j.kind, j.couple_ratio) * x
    if j.follows2:
        v += gear(J(sc, j.follows2).kind, j.kind, j.ratio2) * plain_value(sc, j.follows2)
    v += joints.offset(j)
    if j.hold_at_limits and j.use_limits and not (j.is_motor and j.kind == "ROTATE"):
        lo, hi = sorted((j.rot_min, j.rot_max) if j.kind == "ROTATE" else (j.slide_min, j.slide_max))
        v = min(max(v, lo), hi)
    return v


def some_points(rng, lead, own):
    n = rng.randint(2, 6)
    span = 360.0 if lead == "ROTATE" else rng.choice([100.0, 250.0, 400.0])
    xs = [round(span * i / (n - 1) + (rng.uniform(-0.2, 0.2) * span / n if 0 < i < n - 1 else 0.0), 2) for i in range(n)]
    ys = [round(rng.uniform(0, 60 if own == "ROTATE" else 40), 2) for _ in xs]
    ys[0], ys[-1] = 0.0, rng.choice([0.0, 0.0, 60.0 if own == "ROTATE" else 20.0])
    return list(zip(xs, ys))


def change(rng, sc, most=20):
    """(words, what to do): one thing a user does in 4 Motion > Joints."""
    names = [j.name for j in sc.fresing.joints]
    n = rng.choice(names)
    j, what = J(sc, n), rng.randrange(most)
    other = rng.choice(names)
    if what < 3:
        return f"{n}.follows = {other}", lambda: setattr(J(sc, n), "follows", other)
    if what < 5:
        return f"{n}.follows2 = {other}", lambda: setattr(J(sc, n), "follows2", other)
    if what == 5:
        return f"{n}.follows = ''", lambda: setattr(J(sc, n), "follows", "")
    if what < 8 and j.follows:
        pts, rep = some_points(rng, J(sc, j.follows).kind, j.kind), rng.random() < 0.6
        return f"{n} curve {pts} {rep}", lambda: joints.set_curve(sc, J(sc, n), pts, rep)
    if what == 8:
        r = rng.choice([0.5, 1.0, -1.0, 2.0, 0.25, 3.0])
        return f"{n}.ratio = {r}", lambda: setattr(J(sc, n), "couple_ratio", r)
    if what == 9:
        r = rng.choice([0.5, 1.0, -1.0, 2.0])
        return f"{n}.ratio2 = {r}", lambda: setattr(J(sc, n), "ratio2", r)
    if what == 10:
        on, a, b = rng.random() < 0.7, rng.uniform(-0.5, 0.0), rng.uniform(0.0, 0.5)

        def limits():
            k = J(sc, n)
            if k.kind == "ROTATE":
                k.rot_min, k.rot_max = a, b
            else:
                k.slide_min, k.slide_max = a * 0.1, b * 0.1
            k.use_limits = on
        return f"{n} limits {on} {a:.3f} {b:.3f}", limits
    if what < 13:
        return f"{n}.hold = {not j.hold_at_limits}", lambda: setattr(J(sc, n), "hold_at_limits", not J(sc, n).hold_at_limits)
    if what == 13:
        return f"{n}.repeat = {not j.curve_repeat}", lambda: setattr(J(sc, n), "curve_repeat", not J(sc, n).curve_repeat)
    if what == 18 and len(names) > 4 and rng.random() < 0.5:
        return f"{n} removed", lambda: joints.remove(sc, J(sc, n))
    if what == 16:
        kind = "SLIDE" if j.kind == "ROTATE" else "ROTATE"
        return f"{n} becomes {kind}", lambda: joints.set_kind(sc, J(sc, n), kind)
    if what == 17:
        def again():                                                       # (what a model update does)
            by = {o[build.PROP_UID]: o for o in sc.objects if o.get(build.PROP_UID)}
            specs = joints.dissolve_all(sc)
            rng.shuffle(specs)
            assert joints.rebuild_from_specs(sc, specs, by) == []
        return "taken apart and built again", again
    if what == 14:
        c = rng.uniform(-0.05, 0.05)
        return f"{n}.offset = {c:.3f}", lambda: setattr(J(sc, n), "couple_offset_angle" if J(sc, n).kind == "ROTATE" else
                                                        "couple_offset_dist", c)
    new = f"N{rng.randrange(10 ** 6)}"
    return f"{n}.name = {new}", lambda: setattr(J(sc, n), "name", new)


def near(sc, name, got, tol) -> bool:
    """Is ``got`` this joint's value for leaders within 0.12 mm / mrad of where they stand? (Blender takes a place that
    near a key for the key itself: ``test_fault_the_last_tenth_…`` below holds that fault, not this test.)"""
    at = [(t.name, float(t.motion["fr_value"])) for t in joints.tops(sc, J(sc, name))]
    seen = []
    for step in itertools.product((-1.2e-4, -6e-5, 0.0, 6e-5, 1.2e-4), repeat=len(at)):
        for (n, v), e in zip(at, step):
            J(sc, n).motion["fr_value"] = v + e
        seen.append(plain_value(sc, name))
    for n, v in at:
        J(sc, n).motion["fr_value"] = v
    return min(seen) - tol <= got <= max(seen) + tol


class Fault(AssertionError):
    """What went wrong, with the steps that led there (pytest leaves its arguments alone)."""


def need(ok, *why) -> None:
    if not ok:
        raise Fault(*why)


def fuzz(folder, seed, steps, strict):
    rng, log = random.Random(seed), []
    sc = new_scene(folder)
    for i in range(6):
        make(sc, "ABCDEF"[i], rng.choice(["ROTATE", "ROTATE", "SLIDE"]), i)
    for _ in range(steps):
        words, do = change(rng, sc, 16 if strict else 20)
        before, stuck = settings(sc), {j.name for j in sc.fresing.joints if joints.cannot(sc, j)}
        for j in sc.fresing.joints:
            j["_follow_error"] = ""
        why = ""
        try:
            do()
        except RuntimeError as exc:
            why = str(exc)
        why = why or next((j["_follow_error"] for j in sc.fresing.joints if j.get("_follow_error")), "")
        log.append(words + (f"   REFUSED: {why}" if why else ""))
        told = (seed, log)
        need(not circle(sc), "a circle", told)
        if why:
            after = settings(sc)
            need(not strict or after == before, "refused, but changed",
                 [(before[n], after.get(n)) for n in before if after.get(n) != before[n]], told)
        now = {j.name for j in sc.fresing.joints if joints.cannot(sc, j)}
        if ".name" not in words:
            need(not strict or now <= stuck, "made a joint stand still without a word", now, told)
        for j in sc.fresing.joints:
            if not j.follows:
                joints.set_value(j, rng.uniform(-0.6, 0.6) * (1.0 if j.kind == "ROTATE" else 0.4))
        bpy.context.view_layer.update()
        need(joints.couplings_simple(sc), "not a simple expression", told)
        for j in sc.fresing.joints:
            if j.name in now:
                continue
            want, got, said = plain_value(sc, j.name), read(sc, j.name), joints.get_value(j)
            tol = 2e-4 if j.kind == "ROTATE" else 3e-5              # (pieces of up to three curves one behind another)
            need(abs(said - want) < tol, "the panel", j.name, said, want, told)
            need(off_by(j.kind, got, want) < tol or near(sc, j.name, got, tol), "the arrow", j.name, got, want, told)


@pytest.mark.parametrize("part", range(4))
def test_any_order_of_changes_the_arrow_stands_where_the_fields_say(tmp_path, part):
    """Follow, second leader, curve, stop, ratio, limits, rename, remove, type, model update, in any order."""
    for seed in range(100 * part, 100 * part + 15):
        fuzz(tmp_path, seed, 60, strict=False)


def test_fault_any_order_refused_means_unchanged_and_nothing_freezes_unsaid(tmp_path):
    faults = {}
    for seed in range(120):
        try:
            fuzz(tmp_path, seed, 60, strict=True)
        except Fault as exc:
            faults.setdefault(exc.args[0], []).append((seed, exc.args[1], exc.args[-1][1][-1]))
    assert not faults, {k: (len(v), v[:3]) for k, v in faults.items()}


# ---- C. what holds ----------------------------------------------------------------------------------------------------

def test_extreme_curves(scene):
    make(scene, "A")
    make(scene, "S", "SLIDE", 1.0)
    joints.set_motor(scene, J(scene, "A"), True)
    joints.set_follows(scene, J(scene, "S"), "A")
    many = [(i * 0.9, round(20.0 * math.sin(math.radians(i * 2.7)), 3)) for i in range(400)]
    tiny = [(0, 0), (90, 0.001), (180, 0.001), (270, 0), (360, 0)]
    for pts, turns in ((many, 10), (tiny, 10), (CAM, 500), (CAM, -500)):
        rng = random.Random(1)
        rng.shuffle(pts := list(pts))
        joints.set_curve(scene, J(scene, "S"), pts, True)
        plain = Plain([(f32(a), f32(b)) for a, b in pts], True)
        for x in [360.0 * turns + a for a in (0, 1, 45, 90, 137, 200, 300, 359)]:
            put(scene, "A", math.radians(x))
            check(scene, "S", plain(x) * 1e-3, 1.3e-6 + 1e-5 * (abs(turns) > 10) if pts is not many else 5e-6)
    joints.set_curve(scene, J(scene, "S"), [(0, 0), (90, 100000), (180, 0)])               # 100 m
    put(scene, "A", math.radians(90))
    check(scene, "S", 100.0, 2e-5)
    for pts in ([(10, 5)], [(10, 5), (10, 9)]):                                               # one place only
        for again in (False, True):
            joints.set_curve(scene, J(scene, "S"), pts, again)
            for x in (-400, 10, 200):
                put(scene, "A", math.radians(x))
                check(scene, "S", 0.005)
    was = joints.more_of(J(scene, "S"))
    for pts in ([(0, 0), (math.nan, 1)], [(0, 0), (1, math.inf)], [(i, 0) for i in range(401)]):
        with pytest.raises(RuntimeError):
            joints.set_curve(scene, J(scene, "S"), pts, True)
        assert joints.more_of(J(scene, "S")) == was


def test_stops_at_one_place_and_the_wrong_way_round(scene):
    for i, n in enumerate("ABC"):
        make(scene, n, "SLIDE", i)
    joints.set_follows(scene, J(scene, "B"), "A", ratio=1.0)
    j = J(scene, "B")
    j.slide_min, j.slide_max, j.use_limits = 0.01, 0.01, True
    joints.set_hold(scene, J(scene, "B"), True)
    joints.set_follows(scene, J(scene, "C"), "B")
    joints.set_curve(scene, J(scene, "C"), [(0, 0), (20, 100)], True)
    for v in (-0.5, 0.0, 0.01, 0.5):
        put(scene, "A", v)
        check(scene, "B", 0.01)
        check(scene, "C", 0.05)
    j = J(scene, "B")
    j.slide_min, j.slide_max = 0.02, -0.02
    for v, want in ((-0.5, -0.02), (0.01, 0.01), (0.5, 0.02)):
        put(scene, "A", v)
        check(scene, "B", want)


def test_removed_in_any_order_nothing_jumps(scene, tmp_path):
    for order in itertools.permutations("ABCDE", 2):
        sc = new_scene(tmp_path)
        for i, (n, k) in enumerate(zip("ABCDE", ("ROTATE", "ROTATE", "SLIDE", "ROTATE", "SLIDE"))):
            make(sc, n, k, i)
        joints.set_motor(sc, J(sc, "A"), True)
        joints.set_follows(sc, J(sc, "C"), "A")
        joints.set_curve(sc, J(sc, "C"), CAM, True)
        joints.set_second(sc, J(sc, "C"), "B", 10.0)
        joints.set_follows(sc, J(sc, "D"), "C", ratio=2.0)
        joints.set_second(sc, J(sc, "D"), "B", 0.5)
        joints.set_follows(sc, J(sc, "E"), "B", ratio=3.0)
        j = J(sc, "E")
        j.slide_min, j.slide_max, j.use_limits = 0.0, 0.0002, True
        joints.set_hold(sc, J(sc, "E"), True)
        put(sc, "A", 1.0 + 4 * TURN)
        put(sc, "B", 0.7)
        was = {j.name: stands(sc, j.name) for j in sc.fresing.joints}
        for n in order:
            joints.remove(sc, J(sc, n))
            bpy.context.view_layer.update()
            for j in sc.fresing.joints:
                assert off_by(j.kind, read(sc, j.name), was[j.name]) < 5e-6, (order, n, j.name)


def test_copy_save_and_reopen(scene, tmp_path):
    for i, (n, k) in enumerate(zip("ABCD", ("ROTATE", "ROTATE", "SLIDE", "SLIDE"))):
        make(scene, n, k, i)
    joints.set_motor(scene, J(scene, "A"), True)
    joints.set_follows(scene, J(scene, "C"), "A")
    joints.set_curve(scene, J(scene, "C"), CAM, True)
    joints.set_second(scene, J(scene, "C"), "B", 10.0)
    joints.set_follows(scene, J(scene, "D"), "B", ratio=30.0)
    j = J(scene, "D")
    j.slide_min, j.slide_max, j.use_limits = 0.0, 0.002, True
    joints.set_hold(scene, J(scene, "D"), True)
    copy.paste(scene, [scene.objects["MACHINE"]])
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "t.blend"))
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "t.blend"))
    sc = bpy.context.scene
    for a, b, tail in ((400.0, 20.0, ""), (-300.0, 60.0, " (2)")):
        put(sc, "A" + tail, math.radians(a))
        put(sc, "B" + tail, math.radians(b))
    for a, b, tail in ((400.0, 20.0, ""), (-300.0, 60.0, " (2)")):
        check(sc, "C" + tail, Plain(CAM, True)(a) * 1e-3 + 0.01 * b / 360.0)
        check(sc, "D" + tail, min(0.03 * b / 360.0, 0.002))


# ---- D. the faults ----------------------------------------------------------------------------------------------------

def geneva(slots):
    from fresing_render.core import follow_curve
    return follow_curve.shape("GENEVA", slots=slots)


def test_fault_a_curve_that_goes_on_jumps_a_whole_round_at_whole_turns(scene):
    """0 -> 30 mm per turn: at exactly 11, 12, 15 … turns the arrow stands a whole round (30 mm) wrong."""
    make(scene, "Pin")
    make(scene, "Rack", "SLIDE", 1.0)
    make(scene, "Wheel", "ROTATE", 2.0)
    joints.set_motor(scene, J(scene, "Pin"), True)
    for n, pts in (("Rack", [(0, 0), (180, 10), (360, 30)]), ("Wheel", geneva(4))):
        joints.set_follows(scene, J(scene, n), "Pin")
        joints.set_curve(scene, J(scene, n), pts, True)
    bad = []
    for n in range(-60, 61):
        put(scene, "Pin", n * TURN)
        if abs(stands(scene, "Rack") - 0.03 * n) > 1e-5:
            bad.append(("Rack", n, round(read(scene, "Rack") * 1000 - 30 * n, 2)))
        if off_by("ROTATE", read(scene, "Wheel"), math.radians(90 * n)) > 1e-3:
            bad.append(("Wheel", n))
    assert not bad, (len(bad), bad[:12])


def test_fault_a_geneva_wheel_jumps_a_slot_in_a_film(scene):
    make(scene, "Pin")
    make(scene, "Wheel", "ROTATE", 2.0)
    joints.set_motor(scene, J(scene, "Pin"), True)
    joints.set_follows(scene, J(scene, "Wheel"), "Pin")
    joints.set_curve(scene, J(scene, "Wheel"), geneva(4), True)
    a = scene.fresing.animations.add()
    a.name = "Run"
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.speed_rpm, b.easing = "MOTOR", "Pin", 0.0, 60.0, 60.0, "LINEAR"
    animation.bake(scene, a)
    bad = []
    for f in range(1, scene.frame_end + 1, 25):                        # (once a second: the pin at a whole turn)
        scene.frame_set(f)
        turns = J(scene, "Pin").motion.evaluated_get(bpy.context.evaluated_depsgraph_get())["fr_value"] / TURN
        d = off_by("ROTATE", read(scene, "Wheel"), math.radians(90 * round(turns)))
        if d > 1e-3:
            bad.append((f, round(turns, 5), round(math.degrees(d), 1)))
    assert not bad, bad


def frozen_chain(sc):
    """Shaft -> Wheel (Geneva) -> Gear (ratio) -> Valve (cam)."""
    for i, (n, k) in enumerate((("Shaft", "ROTATE"), ("Wheel", "ROTATE"), ("Gear", "ROTATE"), ("Valve", "SLIDE"))):
        make(sc, n, k, i)
    joints.set_motor(sc, J(sc, "Shaft"), True)
    joints.set_follows(sc, J(sc, "Wheel"), "Shaft")
    joints.set_curve(sc, J(sc, "Wheel"), geneva(4), True)
    joints.set_follows(sc, J(sc, "Gear"), "Wheel", ratio=1.0)
    joints.set_follows(sc, J(sc, "Valve"), "Gear")
    joints.set_curve(sc, J(sc, "Valve"), CAM, True)


def said(sc):
    return [j["_follow_error"] for j in sc.fresing.joints if j.get("_follow_error")]


def unsaid(sc):
    """The joints that stand still now although nothing was refused."""
    return [] if said(sc) else [(j.name, joints.cannot(sc, j)) for j in sc.fresing.joints if joints.cannot(sc, j)]


def test_fault_a_ratio_typed_in_the_panel_freezes_the_joint_behind(scene):
    frozen_chain(scene)
    J(scene, "Gear").couple_ratio = 0.7311
    assert not unsaid(scene), unsaid(scene)


def test_fault_a_point_typed_in_the_panel_freezes_the_joint_behind(scene):
    frozen_chain(scene)
    c = J(scene, "Wheel").curve
    c[len(c) - 1].y = 91.37
    assert not unsaid(scene), unsaid(scene)


def test_fault_limits_switched_on_with_the_stop_ticked_freeze_the_joint(scene):
    for i, (n, k) in enumerate((("A", "ROTATE"), ("B", "ROTATE"), ("S", "SLIDE"))):
        make(scene, n, k, i)
    joints.set_follows(scene, J(scene, "S"), "A")
    joints.set_curve(scene, J(scene, "S"), CAM, True)
    joints.set_second(scene, J(scene, "S"), "B", 10.0)
    J(scene, "S").use_limits = False
    J(scene, "S").hold_at_limits = True                         # (allowed: without limits there is no stop)
    J(scene, "S").use_limits = True
    assert not unsaid(scene), unsaid(scene)


def test_fault_letting_the_second_leader_go_freezes_the_joint(scene):
    for i, (n, k) in enumerate((("A", "ROTATE"), ("B", "ROTATE"), ("S", "SLIDE"))):
        make(scene, n, k, i)
    joints.set_follows(scene, J(scene, "B"), "A", ratio=2.0)
    joints.set_follows(scene, J(scene, "S"), "A")
    joints.set_curve(scene, J(scene, "S"), CAM, True)
    joints.set_second(scene, J(scene, "S"), "B", 10.0)
    j = J(scene, "S")
    j.slide_min, j.slide_max, j.use_limits = 0.0, 0.015, True
    joints.set_hold(scene, J(scene, "S"), True)
    J(scene, "B").follows = ""                                   # B by itself: S cannot be worked out any more
    assert not unsaid(scene), unsaid(scene)


def test_fault_a_refused_leader_throws_the_curve_away(scene):
    """The user picks another joint in "Follows"; it is refused – and the points of the curve are gone."""
    for i, (n, k) in enumerate((("A", "ROTATE"), ("B", "ROTATE"), ("X", "SLIDE"), ("C", "ROTATE"), ("S", "SLIDE"))):
        make(scene, n, k, i)
    joints.set_follows(scene, J(scene, "X"), "A")
    joints.set_curve(scene, J(scene, "X"), CAM, True)
    joints.set_second(scene, J(scene, "X"), "B", 10.0)
    joints.set_follows(scene, J(scene, "C"), "A")
    joints.set_curve(scene, J(scene, "C"), CAM, True)
    J(scene, "C").couple_offset_angle = 0.1
    joints.set_follows(scene, J(scene, "S"), "C")
    joints.set_curve(scene, J(scene, "S"), CAM, True)
    before = settings(scene)
    J(scene, "C").follows = "X"
    assert said(scene), "not refused"
    after = settings(scene)
    assert after == before, [(before[n], after[n]) for n in before if before[n] != after[n]]


def test_fault_a_refused_change_takes_the_built_film_off(scene):
    frozen_chain(scene)
    a = scene.fresing.animations.add()
    a.name = "Run"
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.speed_rpm = "MOTOR", "Shaft", 0.0, 2.0, 60.0
    animation.bake(scene, a)
    with pytest.raises(RuntimeError, match="never fit together"):
        joints.set_follows(scene, J(scene, "Gear"), "Wheel", ratio=0.7311)
    assert animation.has_keys(scene) and J(scene, "Gear").couple_ratio == 1.0


def test_fault_the_type_button_that_is_on_already_loses_the_curve(scene):
    """4 Motion > Joints, a joint of two leaders: a click on Slide, which is lit already."""
    for i, (n, k) in enumerate((("A", "ROTATE"), ("B", "ROTATE"), ("S", "SLIDE"))):
        make(scene, n, k, i)
    joints.set_follows(scene, J(scene, "S"), "A")
    joints.set_curve(scene, J(scene, "S"), CAM, True)
    joints.set_second(scene, J(scene, "S"), "B", 10.0)
    put(scene, "A", math.radians(45))
    put(scene, "B", math.radians(36))
    check(scene, "S", 0.011)
    scene.fresing.joints_index = 2
    assert bpy.ops.fresing.joint_kind(kind="SLIDE") == {"FINISHED"}
    check(scene, "S", 0.011)


def test_fault_the_last_tenth_of_a_mm_before_a_stop(scene):
    """Blender takes a place within 0.0001 of a key for the key: a sliding leader within 0.1 mm of a stop sticks."""
    for i, (n, k) in enumerate((("Rack", "SLIDE"), ("Section", "SLIDE"), ("Pinion", "ROTATE"))):
        make(scene, n, k, i)
    joints.set_follows(scene, J(scene, "Section"), "Rack", ratio=1.0)
    joints.set_follows(scene, J(scene, "Pinion"), "Rack", ratio=3.6)
    j = J(scene, "Section")
    j.slide_min, j.slide_max, j.use_limits = 0.0, 0.03, True
    joints.set_hold(scene, J(scene, "Section"), True)
    j = J(scene, "Pinion")
    j.rot_min, j.rot_max, j.use_limits = 0.0, math.radians(90), True
    joints.set_hold(scene, J(scene, "Pinion"), True)
    bad = []
    for mm in (0.02, 0.05, 0.09, 0.12, 24.91, 24.95, 29.92, 29.95):
        put(scene, "Rack", mm / 1000.0)
        a, b = stands(scene, "Section") * 1000.0, math.degrees(read(scene, "Pinion"))
        if abs(a - min(mm, 30.0)) > 0.003:
            bad.append((f"rack {mm} mm", "section", round(a, 4), "mm"))
        if abs(b - min(3.6 * mm, 90.0)) > 0.001:
            bad.append((f"rack {mm} mm", "pinion", round(b, 4), "wanted", round(min(3.6 * mm, 90.0), 4)))
    assert not bad, bad


def test_fault_a_stop_on_a_curve_that_creeps_on(scene):
    """0 -> 100 -> 10 mm per turn, stops at 0 and 30 mm: seven turns back its peak still reaches 30 mm, the app says 0."""
    make(scene, "A")
    make(scene, "S", "SLIDE", 1.0)
    joints.set_motor(scene, J(scene, "A"), True)
    joints.set_follows(scene, J(scene, "S"), "A")
    pts = [(0, 0), (180, 100), (360, 10)]
    joints.set_curve(scene, J(scene, "S"), pts, True)
    j = J(scene, "S")
    j.slide_min, j.slide_max, j.use_limits = 0.0, 0.03, True
    joints.set_hold(scene, J(scene, "S"), True)
    plain, bad = Plain(pts, True), []
    for x in range(-25 * 180, 25 * 180, 180):
        put(scene, "A", math.radians(x))
        want = min(max(plain(x), 0.0), 30.0)
        if abs(stands(scene, "S") * 1000.0 - want) > 0.01:
            bad.append((x, round(read(scene, "S") * 1000.0, 3), round(want, 3)))
    assert not bad, bad


def test_fault_a_rest_before_a_snap_is_not_level(scene):
    """Two points 0.001 degrees apart (a cam that lets go): the rest before them tilts by a tenth of a mm."""
    make(scene, "A")
    make(scene, "S", "SLIDE", 1.0)
    joints.set_follows(scene, J(scene, "S"), "A")
    joints.set_curve(scene, J(scene, "S"), [(0, 0), (100, 358), (180, 358), (180.001, 0)])
    off = []
    for x in np.linspace(100.0, 179.9, 40):
        put(scene, "A", math.radians(x))
        off.append(abs(stands(scene, "S") - 0.358) * 1e6)
    assert max(off) < 3.0, f"{max(off):.0f} um beside the rest"


def test_fault_a_point_typed_after_build_leaves_the_mechanism_behind(scene):
    """The curve's points move the drive joint of a built film at once, but its mechanism keeps the old keys."""
    import test_linkages as TL
    from fresing_render.blender import linkages
    assert bpy.ops.fresing.import_step(filepath=TL.MODEL_A, quality="draft") == {"FINISHED"}
    m = TL.scissor(scene)
    drive = linkages.input_joint(scene, m).name
    make(scene, "Shaft", "ROTATE", 5.0)
    joints.set_motor(scene, J(scene, "Shaft"), True)
    joints.set_follows(scene, J(scene, drive), "Shaft")
    joints.set_curve(scene, J(scene, drive), [(0, 0), (120, 40), (200, 40), (300, 0), (360, 0)], True)
    a = scene.fresing.animations.add()
    a.name = "Run"
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.speed_rpm = "MOTOR", "Shaft", 0.0, 3.0, 40.0

    def worst(peak):
        plain, out = Plain([(0, 0), (120, peak), (200, 40), (300, 0), (360, 0)], True), 0.0
        for f in range(1, scene.frame_end + 1, 4):
            scene.frame_set(f)
            s = J(scene, "Shaft").motion.evaluated_get(bpy.context.evaluated_depsgraph_get())["fr_value"]
            z = TL.Z0 + 3.0 * TL.L * math.sin(TL.PHI0 + math.radians(plain(math.degrees(s))))
            out = max(out, abs(TL.platform_z(scene) - z))
        return out
    animation.bake(scene, a)
    assert worst(40) < 1e-4                                          # (as built: right)
    J(scene, drive).curve[1].y = 20.0
    if animation.has_keys(scene):                                    # (or the film is taken off, as a ready shape does)
        assert worst(20) < 1e-4
