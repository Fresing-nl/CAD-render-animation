"""Task 0857f, the independent test: closed rings on mechanisms the brief does not name, made and broken at random by someone who
did not write them. Every distance is read from the parts' own places on the screen, against the points as drawn.

The machines (small invented STEP models, mm, all pins and balls drawn in place): a crank with a slider; a crank and a rocker on
crossed axes with a ball rod; a quick-return (a pin in a slotted lever that pushes a ram with a rod: two ties that share a lever);
a double wishbone with a steering rod; a table on three cranks; a five-bar with two motors; and a four-bar that rides on a slewing
column, driven by a joint that follows another, with a second ring that follows the first one's rocker."""

import glob
import math
import os
import random
import subprocess
import sys

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, copy, cylinders, joints, lead_motions, loops, states  # noqa: E402
from fresing_render.demo_model import geom as G  # noqa: E402

LIVE, FILM = 0.01, 0.2                    # mm (the brief)
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
D = math.radians


def _pol(o, r, deg, y=0.0):
    """A point at ``r`` and an angle in the x-z plane round ``o`` (x, z)."""
    return (o[0] + r * math.cos(D(deg)), y, o[1] + r * math.sin(D(deg)))


def _meet2(p, r, q, s, up=1):
    """Where two circles in the x-z plane meet (``up``: which one of the two)."""
    p, q = np.array((p[0], p[2])), np.array((q[0], q[2]))
    d = np.linalg.norm(q - p)
    a = (r * r - s * s + d * d) / (2 * d)
    h = math.sqrt(r * r - a * a)
    e = (q - p) / d
    m = p + a * e + up * h * np.array((-e[1], e[0]))
    return (float(m[0]), 0.0, float(m[1]))


def slider():
    a = _pol((0, 0), 100, 50)
    b = (a[0] + math.sqrt(300 ** 2 - (a[2] - 40) ** 2), 0, 40)
    return dict(bodies={"CRANK": [(0, 0, 0), a], "CONROD": [a, b], "SLIDER": [b, (b[0] + 120, 0, 40)], "BASE": [(0, 60, 0), (400, 60, 0)]},
                joints=[("Crank", "ROTATE", "CRANK", (0, 0, 0), Y, None), ("Rod turn", "ROTATE", "CONROD", a, Y, "CRANK"),
                        ("Slide", "SLIDE", "SLIDER", b, X, None)],
                rods={}, ties=[("Wrist pin", "PIN", "CONROD", b, "SLIDER", b, Y)],
                mine={"Crank": (-400, 400)})


def spatial():
    a, b = (40, 0, 0), (420, 225, 280)
    return dict(bodies={"CRANK": [(0, 0, 0), a], "ROCKER": [(420, 0, 150), b], "BASE": [(0, 0, -80), (420, 0, -80)]},
                joints=[("Crank", "ROTATE", "CRANK", (0, 0, 0), Z, None), ("Rocker", "ROTATE", "ROCKER", (420, 0, 150), X, None)],
                rods={"LINK": (a, "CRANK", b, "ROCKER")}, ties=[], mine={"Crank": (-400, 400)})


def quick():
    c, p = _pol((0, 200), 70, 20), (0, 0, 0)
    n = Vector((c[0], 0, c[2])).normalized()
    top = tuple(np.array(n) * 420)
    ram = (top[0] + 260, 0, 440)
    return dict(bodies={"CRANK": [(0, 0, 200), c], "LEVER": [p, top], "RAM": [ram, (ram[0] + 200, 0, 440)], "BASE": [(0, 80, 0), (0, 80, 400)]},
                joints=[("Crank", "ROTATE", "CRANK", (0, 0, 200), Y, None), ("Lever", "ROTATE", "LEVER", p, Y, None),
                        ("Ram", "SLIDE", "RAM", ram, X, None)],
                rods={"PUSH": (top, "LEVER", ram, "RAM")},
                ties=[("Block in slot", "SLOT", "CRANK", c, "LEVER", c, (-n.z, 0, n.x))], mine={"Crank": (-400, 400)})


def wishbone():
    lo, up, arm, rack = (0, 400, 0), (20, 350, 260), (-120, 390, 100), (-120, 60, 110)
    return dict(bodies={"LOWER": [(0, 100, 0), lo], "UPPER": [(0, 130, 230), up], "UPRIGHT": [lo, up, arm], "RACK": [rack, (-120, -200, 110)],
                        "BASE": [(0, 0, 0), (0, 0, 230)]},
                joints=[("Lower arm", "ROTATE", "LOWER", (0, 100, 0), X, None), ("Upper arm", "ROTATE", "UPPER", (0, 130, 230), X, None),
                        ("Steer", "ROTATE", "UPRIGHT", lo, Z, "LOWER"), ("Camber", "ROTATE", "UPRIGHT", lo, X, None),
                        ("Caster", "ROTATE", "UPRIGHT", lo, Y, None), ("Rack", "SLIDE", "RACK", rack, Y, None)],
                rods={"TRACK ROD": (rack, "RACK", arm, "UPRIGHT")}, ties=[("Top ball", "BALL", "UPRIGHT", up, "UPPER", up, None)],
                mine={"Lower arm": (-14, 14), "Rack": (-25, 25)})


def table():
    bodies, js, rods = {"TABLE": [(0, 0, 400), (0, 0, 460)], "BASE": [(0, 0, 0), (0, 0, 60)]}, [], {}
    bodies["TABLE"] += [(200, 0, 400), (0, 0, 400), (-100, 173.2, 400), (0, 0, 400), (-100, -173.2, 400)]
    for k in range(3):
        c, s = math.cos(D(120 * k)), math.sin(D(120 * k))
        o, e, t = (180 * c, 180 * s, 100), (260 * c, 260 * s, 110), bodies["TABLE"][2 + 2 * k]
        bodies[f"CRANK {k + 1}"] = [o, e]
        js.append((f"Crank {k + 1}", "ROTATE", f"CRANK {k + 1}", o, (-s, c, 0), None))
        rods[f"LEG {k + 1}"] = (e, f"CRANK {k + 1}", t, "TABLE")
    js += [("Heave", "SLIDE", "TABLE", (0, 0, 400), Z, None), ("Roll", "ROTATE", "TABLE", (0, 0, 400), X, None),
           ("Pitch", "ROTATE", "TABLE", (0, 0, 400), Y, None)]
    return dict(bodies=bodies, joints=js, rods=rods, ties=[], mine={f"Crank {k}": (-35, 35) for k in (1, 2, 3)})


def fivebar():
    a, b = _pol((0, 0), 120, 100), _pol((250, 0), 120, 70)
    c = _meet2(a, 220, b, 200, 1)
    return dict(bodies={"LEFT": [(0, 0, 0), a], "RIGHT": [(250, 0, 0), b], "LEFT ROD": [a, c], "RIGHT ROD": [b, c],
                        "BASE": [(0, 60, 0), (250, 60, 0)]},
                joints=[("Left", "ROTATE", "LEFT", (0, 0, 0), Y, None), ("Right", "ROTATE", "RIGHT", (250, 0, 0), Y, None),
                        ("Left rod", "ROTATE", "LEFT ROD", a, Y, "LEFT"), ("Right rod", "ROTATE", "RIGHT ROD", b, Y, "RIGHT")],
                rods={}, ties=[("Tool pin", "PIN", "LEFT ROD", c, "RIGHT ROD", c, Y)], mine={"Left": (-30, 30), "Right": (-30, 30)})


def carried():
    o, q = (0, 0, 300), (400, 0, 300)
    a = _pol((0, 300), 90, 70)
    b = _meet2(a, 380, q, 200, 1)
    r2 = (400, 150, 300)
    c2 = (r2[0] + 80, 150, 340)
    ram = (r2[0] + 380, 150, 360)
    return dict(bodies={"COLUMN": [(0, 0, 0), (0, 0, 250)], "KNOB": [(-150, 0, 300), (-150, 0, 340)], "CRANK": [o, a], "COUPLER": [a, b],
                        "ROCKER": [q, b], "CRANK 2": [r2, c2], "RAM": [ram, (ram[0] + 90, 150, 360)], "BASE": [(0, 0, -100), (300, 0, -100)]},
                joints=[("Slew", "ROTATE", "COLUMN", (0, 0, 0), Z, None), ("Knob", "ROTATE", "KNOB", (-150, 0, 300), Z, "COLUMN"),
                        ("Crank", "ROTATE", "CRANK", o, Y, "COLUMN"), ("Coupler", "ROTATE", "COUPLER", a, Y, "CRANK"),
                        ("Rocker", "ROTATE", "ROCKER", q, Y, "COLUMN"), ("Crank 2", "ROTATE", "CRANK 2", r2, Y, "COLUMN"),
                        ("Ram", "SLIDE", "RAM", ram, X, "COLUMN")],
                follows=[("Crank", "Knob", 0.5), ("Crank 2", "Rocker", -1.5)],
                rods={"RAM ROD": (c2, "CRANK 2", ram, "RAM")}, ties=[("Elbow", "PIN", "COUPLER", b, "ROCKER", b, Y)],
                mine={"Slew": (-170, 170), "Knob": (-700, 700)})


DRAWN: dict = {}                          # {machine: {body: where it stood in the model as imported}}
MACHINES = {"slider": slider, "spatial": spatial, "quick": quick, "wishbone": wishbone, "table": table, "fivebar": fivebar, "carried": carried}
SPEC = {k: f() for k, f in MACHINES.items()}


def _body(pts, r=8.0):
    out = []
    for p, q in zip(pts, pts[1:]):
        out.append(G.rod(p, q, r))
    return G.fuse(*out, *[G.xform(G.sphere(r * 1.5), G.on_axis(p, (0.13, 0.57, -0.81))) for p in dict.fromkeys(tuple(p) for p in pts)])


def _step(name, path):
    m, root = SPEC[name], G.Asm(f"RINGTEST {name.upper()}")
    for n, pts in {**m["bodies"], **{r: (v[0], v[2]) for r, v in m["rods"].items()}}.items():
        a = G.Asm(n + ".ASM")
        a.add(G.Part(n, _body(pts), (0.5, 0.5, 0.5)))
        root.add(a)
    G.write_step(root, path)


def N(sc, name, root=None):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name + ".ASM" and (root is None or joints._root(o) == root))


def V(p):
    return Vector(p) / 1000


def tie_data(sc, name, t):
    """The tie as two clicks give it (``loops.meet``), from the points as drawn, wherever the model stands by now."""
    _n, kind, a, p, b, q, d = t
    A, B = (DRAWN[name][x].inverted() for x in (a, b))
    return dict(kind=kind, a=N(sc, a), b=N(sc, b), point=A @ V(p), seat=B @ V(q), along=(B.to_3x3() @ Vector(d or Z)).normalized(),
                size=0.008)


def add_tie(sc, name, tie):
    t = next(t for t in SPEC[name]["ties"] if t[0] == tie)
    return loops.add(sc, tie_data(sc, name, t), tie)


def set_up(sc, name):
    m = SPEC[name]
    for n, kind, body, o, d, on in m["joints"]:
        joints.create(sc, kind, [N(sc, body)], V(o), Vector(d), name=n, base=N(sc, on) if on else None)
    for a, b, ratio in m.get("follows", ()):
        joints.set_follows(sc, J(sc, a), b, ratio)
    for n, (p, a, q, b) in m["rods"].items():
        cylinders.create_rod(sc, [N(sc, n)], (V(p), N(sc, a)), (V(q), N(sc, b)), name=n)
    for t in m["ties"]:
        add_tie(sc, name, t[0])
    from fresing_render.blender.ops_loops import add_rods
    done, _text, left = add_rods(sc, list(m["rods"]))
    assert not left, left
    for n in m["mine"]:
        if loops.is_worked(J(sc, n)):
            loops.keep(sc, n, True)
    update()


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    fresing_render.register()
    folder = tmp_path_factory.mktemp("rings_ind")
    kept: dict = {}

    def get(name):
        if name not in kept:
            step = str(folder / f"{name}.step")
            _step(name, step)
            bpy.ops.wm.read_factory_settings(use_empty=True)
            addon_utils.enable("cycles", default_set=True)
            assert bpy.ops.fresing.import_step(filepath=step, quality="draft") == {"FINISHED"}
            sc = bpy.context.scene
            update()
            DRAWN[name] = {n: N(sc, n).matrix_world.copy() for n in (*SPEC[name]["bodies"], *SPEC[name]["rods"])}
            set_up(sc, name)
            kept[name] = str(folder / f"{name}.blend")
            bpy.ops.wm.save_as_mainfile(filepath=kept[name])
        return opened(kept[name])
    yield get
    fresing_render.unregister()


def opened(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    update()
    return bpy.context.scene


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def J(sc, n):
    return joints.find(sc, n)


def val(sc, n):
    return joints.get_value(J(sc, n))


def vals(sc):
    return {j.name: joints.get_value(j) for j in sc.fresing.joints}


def worked(sc):
    return {j.name for j in sc.fresing.joints if loops.is_worked(j)}


def put(sc, n, v):
    joints.set_value(J(sc, n), v)
    update()


def unit(sc, n, v):
    return D(v) if J(sc, n).kind == "ROTATE" else v / 1000


def note(sc):
    return sc.fresing.loops_note


def gaps(sc, name, root=None) -> dict:
    """{tie or rod: mm open}, from where the parts stand now against where their points were drawn (the model as imported)."""
    m, out, dg = SPEC[name], {}, bpy.context.evaluated_depsgraph_get()

    def at(body, p):
        return N(sc, body, root).evaluated_get(dg).matrix_world @ (DRAWN[name][body].inverted() @ V(p))
    for n, kind, a, p, b, q, d in m["ties"]:
        e = at(a, p) - at(b, q)
        if d is not None:
            w = (at(b, tuple(np.array(q) + 1000 * np.array(d))) - at(b, q)).normalized()
            e = w * e.dot(w) if kind == "SLOT" else e - w * e.dot(w)
        out[n] = e.length * 1000
    for n, (p, a, q, b) in m["rods"].items():
        c, e = at(a, p), at(b, q)
        out[n] = abs((c - e).length - (V(p) - V(q)).length) * 1000
        out[n + " itself"] = max((at(n, p) - c).length, (at(n, q) - e).length) * 1000
    return out


def worst(sc, name, root=None):
    return max(gaps(sc, name, root).values())


def film(sc, *rows, name="Film"):
    """rows: (joint, start s, seconds, to – degrees or mm); a tuple of 5 with "MOTOR": (joint, start, seconds, rpm, "MOTOR")."""
    a = sc.fresing.animations.add()
    a.name = name
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    for r in rows:
        b = a.blocks.add()
        b.kind = "MOTOR" if len(r) == 5 else "JOINT"
        b.joint, b.start, b.duration = r[:3]
        if len(r) == 5:
            b.speed_rpm = r[3]
        elif J(sc, r[0]).kind == "ROTATE":
            b.to_angle = D(r[3])
        else:
            b.to_dist = r[3] / 1000
    return a


def at_frame(sc, f):
    sc.frame_set(int(f), subframe=f - int(f))
    update()


def played(sc, name, last, step=0.37):
    """(the worst gap in mm, its moment) of a built film, also between its frames."""
    top, f = (0.0, 0.0), 1.0
    while f <= last:
        at_frame(sc, f)
        top = max(top, (worst(sc, name), f))
        f += step
    return top


# ------------------------------------------------------------------------------------------------------ edits at random

class Hands:
    """Somebody who edits a machine at random. After every edit: what is still tied is closed or the app says why not, what was
    refused changed nothing, and a joint that was moved stands where it was put unless the app says why."""

    def __init__(self, sc, name, seed):
        self.sc, self.name, self.rnd, self.log, self.n, self.warned = sc, name, random.Random(f"{name} {seed}"), [], 0, False
        self.root = build.model_roots(sc)[0]

    # what is tied now, by the names of the bodies: a joint, a rod or a tie may be called anything by now
    def open(self):
        rods, here = SPEC[self.name]["rods"], {}
        g = gaps(self.sc, self.name, self.root)
        for t in self.sc.fresing.loops:
            if loops.problem(self.sc, t):
                continue
            if t.kind == "ROD":
                n = loops.rod_of(self.sc, t).barrel
                key = next(r for r in rods if any(o.obj == N(self.sc, r, self.root) for o in n)) if n else None
                if key:
                    here[key], here[key + " itself"] = g[key], g[key + " itself"]
            else:
                a, b = (o.get(build.PROP_NAME)[:-4] for o in (t.a, t.b))
                key = next(x[0] for x in SPEC[self.name]["ties"] if (x[2], x[4]) == (a, b))
                here[key] = g[key]
        return here

    def state(self):
        s = self.sc.fresing
        return ({k: round(v, 7) for k, v in vals(self.sc).items()}, sorted(worked(self.sc)), [(t.name, t.kind, t.rod) for t in s.loops],
                s.loops_note, animation.has_keys(self.sc), [(j.name, j.follows, j.kind, j.use_limits) for j in s.joints])

    def users(self):
        return [j for j in self.sc.fresing.joints if not j.follows and not loops.is_worked(j)]

    def any(self, coll):
        coll = list(coll)
        return self.rnd.choice(coll) if coll else None

    # --- the edits: each gives back what it asked for, {joint: value}, or None ---
    def move(self, far=1.0):
        js = self.users()
        if not js or animation.has_keys(self.sc):
            return None
        j = self.any(js)
        v = self.rnd.uniform(-1, 1) * far * (0.6 if j.kind == "ROTATE" else 0.04)
        want = {j.name: joints.clamp(j, v)}
        joints.set_value(j, v)
        return want

    def far(self):
        return self.move(8.0)

    def two(self):
        got = self.move() or {}
        got.update(self.move() or {})
        return got or None

    def limits(self):
        j = self.any(self.sc.fresing.joints)
        a, b = (0.9, 0.5) if j.kind == "ROTATE" else (0.12, 0.06)
        lo, hi = -a * self.rnd.uniform(.3, 1), b * self.rnd.uniform(.3, 1)
        if joints.is_motor(j):
            return
        j.use_limits = self.rnd.random() < 0.6
        if j.kind == "ROTATE":
            j.rot_min, j.rot_max = lo, hi
        else:
            j.slide_min, j.slide_max = lo, hi

    def keep(self):
        r = loops.rows(self.sc)
        if r:
            loops.keep(self.sc, self.any(r)[0], self.rnd.random() < 0.6)

    def untie(self):
        if len(self.sc.fresing.loops):
            loops.remove(self.sc, self.rnd.randrange(len(self.sc.fresing.loops)))
            joints.tag_moved(self.sc.fresing.joints[0].motion)          # (test_a_ring_that_can_close_again_closes)

    def tie(self):
        if note(self.sc):                                                  # (test_a_refused_tie_keeps_what_was_said)
            return
        rod = self.any(loops.free_rods(self.sc))
        if rod is not None and self.rnd.random() < 0.7:
            loops.add_rod(self.sc, rod)
        elif SPEC[self.name]["ties"]:
            loops.add(self.sc, tie_data(self.sc, self.name, self.any(SPEC[self.name]["ties"])))

    def rename(self):
        self.n += 1
        j = self.any(self.sc.fresing.joints)
        j.name = f"{j.name.split(' #')[0]} #{self.n}"
        c = self.any(self.sc.fresing.cylinders)
        if c is not None:
            c.name = f"{c.name.split(' #')[0]} #{self.n}"

    def delete(self):
        if len(self.sc.fresing.joints) > 2:
            joints.remove(self.sc, self.any(self.sc.fresing.joints))

    def follow(self):
        a, b = self.any(self.sc.fresing.joints), self.any(self.sc.fresing.joints)
        joints.set_follows(self.sc, a, b.name, self.rnd.uniform(-1.2, 1.2) if a.kind == b.kind else None)

    def unfollow(self):
        j = self.any(j for j in self.sc.fresing.joints if j.follows)
        if j is not None:
            joints.set_follows(self.sc, j, "")

    def build(self):
        if animation.has_keys(self.sc):
            animation.clear_keys(self.sc)
            return
        rows = [(j.name, self.rnd.uniform(0, .5), .4, self.rnd.uniform(-25, 25) * (1 if j.kind == "ROTATE" else 1.2)) for j in self.users()]
        if rows:
            info = animation.bake(self.sc, film(self.sc, *rows))
            top = 0.0
            for f in (1, info["frames"] / 3 + .4, info["frames"] * .6 + .5, info["frames"]):
                at_frame(self.sc, f)
                top = max(top, max(self.open().values(), default=0.0))
            self.warned = bool(info["warnings"])
            assert top < FILM or self.warned or note(self.sc), f"a film opens {top} mm and nothing is said"

    def pose(self):
        """Saved and gone to at once, from another place: the machine stands as it stood."""
        if animation.has_keys(self.sc) or note(self.sc):
            return
        states.save_pose(self.sc, "P")
        was = vals(self.sc)
        self.move()
        update()
        states.apply_pose(self.sc, "P")
        update()
        now = vals(self.sc)
        mine = {j.name: j for j in self.users()}                 # (the worked ones: test_a_pose_keeps_the_way_it_was_assembled)
        off = {k: (was[k], now[k]) for k, j in mine.items() if abs(joints.clamp(j, was[k]) - now[k]) > 1e-5}
        assert not off or note(self.sc), f"the pose is another one: {off}"

    def root_moves(self):
        R = Matrix.Rotation(self.rnd.uniform(-2, 2), 4, "Z")
        self.root.matrix_world = Matrix.Translation((self.rnd.uniform(-2, 2), 1, .3)) @ R @ self.root.matrix_world

    def hide(self):
        from fresing_render.blender import logic
        body = N(self.sc, self.any(SPEC[self.name]["bodies"]), self.root)
        logic.set_visible_flags(body.children[0], self.rnd.random() < 0.5)

    def once(self, what):
        if what in ("tie", "keep", "limits") and animation.has_keys(self.sc):    # (three faults, a test each below)
            animation.clear_keys(self.sc)
            update()
        s = self.state()
        self.log.append(what)
        try:
            want = getattr(self, what)()
        except RuntimeError as exc:
            self.log[-1] += f" (refused: {exc})"
            update()
            return self.check(None, s)
        update()
        return self.check(want, None)

    def check(self, want, before):
        """What is wrong now, in words ('' = nothing)."""
        said, bad = note(self.sc), []
        if before is not None:
            for a, b, w in zip(before, self.state(), ("values", "worked out", "ties", "note", "animation", "joints")):
                if a != b and w != "note":
                    bad.append(f"refused, but its {w} changed: {a} -> {b}")
        o = {k: round(v, 4) for k, v in self.open().items() if v > (FILM if animation.has_keys(self.sc) else LIVE)}
        if o and not said and not (self.warned and animation.has_keys(self.sc)):
            bad.append(f"open and nothing said: {o}")
        for n, v in (want or {}).items():
            j = J(self.sc, n)
            if abs(joints.get_value(j) - v) > 1e-6 and not said and not loops.is_worked(j):
                bad.append(f"'{n}' was put at {v}, stands at {joints.get_value(j)}, nothing said")
        inring = {n for r in loops.plan(self.sc).rings for n in r.free}
        if inring != worked(self.sc):
            bad.append(f"marked {worked(self.sc)}, worked out {inring}")
        return "; ".join(bad)


EDITS = dict(move=10, far=3, two=4, limits=2, keep=4, untie=2, tie=4, rename=2, delete=1, follow=2, unfollow=2, build=2, pose=3,
             root_moves=1, hide=2)


# ------------------------------------------------------------------------------------------------------ what holds

@pytest.mark.parametrize("name", list(MACHINES))
def test_closed_by_hand(made, name):
    """Twenty places at random, the parts measured where they stand; and back at the drawing at the end."""
    sc, rnd = made(name), random.Random(name)
    for _ in range(20):
        for n, (lo, hi) in SPEC[name]["mine"].items():
            joints.set_value(J(sc, n), unit(sc, n, rnd.uniform(lo, hi)))
        update()
        assert worst(sc, name) < LIVE and not note(sc), (gaps(sc, name), note(sc))
    for n in SPEC[name]["mine"]:
        put(sc, n, 0.0)
    assert worst(sc, name) < LIVE and max(abs(v) for v in vals(sc).values()) < 1e-5


@pytest.mark.parametrize("name", list(MACHINES))
def test_films_are_closed_between_frames_and_equal_the_live_machine(made, name):
    sc, rnd = made(name), random.Random(name + " film")
    mine = SPEC[name]["mine"]
    a = film(sc, *[(n, .55 * k + .1 * i, .5, rnd.uniform(lo, hi)) for k in range(2) for i, (n, (lo, hi)) in enumerate(mine.items())])
    info = animation.bake(sc, a)
    assert not info["warnings"], info["warnings"]
    top = played(sc, name, info["frames"], 0.43)
    assert top[0] < FILM, top
    seen = {}
    for f in range(1, info["frames"] + 1, 5):
        at_frame(sc, f)
        seen[f] = vals(sc)
    before = None
    for f in seen:                                             # no jump to another way of assembling: small steps stay small
        at_frame(sc, f + .02)
        near = vals(sc)
        assert all(abs(near[k] - seen[f][k]) < .1 for k in near), f
        before = near
    assert before
    animation.clear_keys(sc)
    update()
    assert max(abs(v) for v in vals(sc).values()) < 1e-5       # Stop: as it stood before
    for f, want in seen.items():
        for n in mine:
            joints.set_value(J(sc, n), want[n])
        update()
        got = vals(sc)
        assert all(abs(got[k] - want[k]) < 1e-5 for k in got), (f, got, want)


@pytest.mark.parametrize("name", list(MACHINES))
def test_edits_at_random(made, name):
    for seed in range(5):
        hands = Hands(made(name), name, seed)
        for _ in range(40):
            what = hands.rnd.choices(list(EDITS), EDITS.values())[0]
            bad = hands.once(what)
            assert not bad, (seed, bad, hands.log)


@pytest.mark.parametrize("name", ["wishbone", "carried"])
def test_saved_reopened_copied_and_turned(made, name, tmp_path):
    sc = made(name)
    for n, (_lo, hi) in SPEC[name]["mine"].items():
        joints.set_value(J(sc, n), unit(sc, n, hi * .4))
    update()
    root = build.model_roots(sc)[0]
    root.matrix_world = Matrix.Translation((1, -2, .5)) @ Matrix.Rotation(1.1, 4, "X") @ root.matrix_world
    update()
    was = vals(sc)
    path = str(tmp_path / "again.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    sc = opened(path)
    assert vals(sc) == was and worst(sc, name) < LIVE
    root = build.model_roots(sc)[0]
    copy.paste(sc, [root])
    update()
    other = next(r for r in build.model_roots(sc) if r != root)
    for j in sc.fresing.joints:
        if j.name not in was and not j.follows and not loops.is_worked(j):
            joints.set_value(j, -.15 if j.kind == "ROTATE" else -.008)
    update()
    assert all(abs(vals(sc)[k] - v) < 1e-6 for k, v in was.items())      # the first one stands still
    assert worst(sc, name, root) < LIVE and worst(sc, name, other) < LIVE and not note(sc)
    assert len(worked(sc)) % 2 == 0


def test_a_lead_motion_drives_two_joints_of_one_ring(made):
    sc = made("fivebar")
    states.save_pose(sc, "A")
    for n, (_lo, hi) in SPEC["fivebar"]["mine"].items():
        put(sc, n, unit(sc, n, hi * .5))
    states.save_pose(sc, "B")
    joints.reset_all(sc)
    update()
    lead_motions.add(sc, "Both")
    lead = sc.fresing.lead_motions[0]
    assert lead_motions.from_poses(sc, lead, "A", "B") == 2
    for p in (30, 100):
        lead.position = p
        update()
        assert worst(sc, "fivebar") < LIVE and not note(sc)
    end = vals(sc)
    lead.position = 0
    a = film(sc)
    lead_motions.add_step(sc, a, lead, 0, 100, 0, 1.0)
    info = animation.bake(sc, a)
    assert not info["warnings"] and played(sc, "fivebar", info["frames"])[0] < FILM
    at_frame(sc, info["frames"])
    assert all(abs(end[k] - v) < 1e-5 for k, v in vals(sc).items())


def test_undo_at_random_in_a_real_blender(made):
    """Started again as a program of its own: 25 edits, then undo and redo to and fro – every state comes back as it was."""
    exe = os.environ.get("FRESING_TEST_BLENDER") or next(iter(glob.glob(os.path.expanduser("~/blender-5.2.3/*/blender"))), "")
    if not os.path.isfile(exe):
        pytest.skip("no real Blender here")
    made("carried")
    here = os.path.abspath(__file__)
    r = subprocess.run([exe, "-b", "--factory-startup", "--python", os.path.join(os.path.dirname(here), "loops_undo_random_child.py"),
                        "--", os.path.dirname(os.path.dirname(here)), bpy.data.filepath], capture_output=True, text=True, timeout=240)
    assert "ALL GOOD" in r.stdout, r.stdout[-3000:] + r.stderr[-3000:]


# ------------------------------------------------------------------------------------------------------ what does not (yet)
# Each of these showed a real fault when it was written (23 Dec 2026, commit b90579fd).

def under(sc):
    """The slider stands with its crank under the line, which 'Slide' moves from now on: Slide alone does not say where it is."""
    put(sc, "Crank", D(110))
    loops.keep(sc, "Slide", True)
    update()
    return vals(sc)


def test_a_film_starts_the_way_the_machine_is_assembled_now(made):
    sc = made("slider")
    was = under(sc)
    info = animation.bake(sc, film(sc, ("Slide", 0, 1, -60)))
    at_frame(sc, 1)
    off = {k: (round(v, 3), round(vals(sc)[k], 3)) for k, v in was.items() if abs(v - vals(sc)[k]) > 1e-4}
    assert not off or info["warnings"], f"the film stands another way than the machine did, and nothing is said: {off}"


def test_a_pose_keeps_the_way_it_was_assembled(made):
    sc = made("slider")
    was = under(sc)
    states.save_pose(sc, "Under")
    loops.keep(sc, "Crank", True)
    put(sc, "Crank", D(20))
    loops.keep(sc, "Slide", True)
    states.apply_pose(sc, "Under")
    update()
    off = {k: (round(v, 3), round(vals(sc)[k], 3)) for k, v in was.items() if abs(v - vals(sc)[k]) > 1e-4}
    assert not off or note(sc), f"the pose stands another way than when it was saved: {off}"


def test_a_pose_from_before_who_moves_it_changed(made):
    sc = made("slider")
    put(sc, "Crank", D(60))
    was = vals(sc)
    states.save_pose(sc, "Up")
    put(sc, "Crank", 0)
    loops.keep(sc, "Slide", True)
    put(sc, "Slide", -.01)
    states.apply_pose(sc, "Up")
    update()
    off = {k: (round(v, 3), round(vals(sc)[k], 3)) for k, v in was.items() if abs(v - vals(sc)[k]) > 1e-4}
    assert not off or note(sc), f"the pose is not reached and nothing is said: {off}"


def test_a_film_that_cannot_get_to_a_pose_the_same_way_round_says_so(made):
    """(added by the author with the fix) the pose hangs under, the film starts above: a ring cannot turn over on its way."""
    sc = made("slider")
    under(sc)
    states.save_pose(sc, "Under")
    loops.keep(sc, "Crank", True)
    put(sc, "Crank", D(20))
    loops.keep(sc, "Slide", True)
    a = sc.fresing.animations.add()
    b = a.blocks.add()
    b.kind, b.pose, b.duration = "POSE", "Under", 1.0
    said = animation.bake(sc, a)["warnings"]
    assert any("the other way round" in w and "'To pose Under'" in w for w in said), said


def test_a_very_fast_motor_says_how_far_it_opens(made):
    """(added by the author with the fix) 6000 rpm at 25 frames a second: four turns a frame."""
    sc = made("slider")
    loops.keep(sc, "Crank", True)
    for rpm in (900, 6000):
        a = film(sc, ("Crank", 0, .2, rpm, "MOTOR"), name=str(rpm))
        info = animation.bake(sc, a)
        top = played(sc, "slider", info["frames"] - 1, .0173)[0]
        said = [w for w in info["warnings"] if "so fast" in w]
        print(rpm, round(top, 3), info["warnings"])
        assert top < FILM or said, (rpm, top, info["warnings"])
        animation.clear_keys(sc)


def test_a_refused_tie_keeps_the_built_animation(made):
    sc = made("slider")
    animation.bake(sc, film(sc, ("Crank", 0, 1, 60)))
    with pytest.raises(RuntimeError):
        add_tie(sc, "slider", "Wrist pin")
    assert animation.has_keys(sc)


def test_a_refused_keep_keeps_the_built_animation(made):
    sc = made("carried")
    animation.bake(sc, film(sc, ("Knob", 0, 1, 40)))
    with pytest.raises(RuntimeError):
        loops.keep(sc, "Coupler", True)
    assert animation.has_keys(sc)


@pytest.mark.parametrize("joint", ["Crank", "Rod turn"])
def test_limits_set_while_an_animation_is_built(made, joint):
    """Blender cuts the keys to the new limits at once: the ring opens in every frame past them until the next Build."""
    sc = made("slider")
    info = animation.bake(sc, film(sc, ("Crank", 0, 1, 80)))
    at_frame(sc, info["frames"])
    j = J(sc, joint)
    j.rot_min, j.rot_max = -.2, .4
    j.use_limits = True
    update()
    top = played(sc, "slider", info["frames"], 5.3)
    assert top[0] < FILM or note(sc) or not animation.has_keys(sc), f"{top[0]:.0f} mm open and nothing said"


def test_a_ring_that_can_close_again_closes(made):
    """Two ties are too much and stand open, with a reason; one is taken away: the reason goes, the other stays open."""
    sc = made("wishbone")
    for n in ("Lower arm", "Upper arm"):
        joints.remove(sc, J(sc, n))
    update()
    for j in sc.fresing.joints:
        joints.set_value(j, .1 if j.kind == "ROTATE" else .02)
    update()
    assert note(sc)
    loops.remove(sc, sc.fresing.loops.find("Top ball"))
    update()
    g = gaps(sc, "wishbone")["TRACK ROD"]
    assert g < LIVE or note(sc), f"'TRACK ROD' is {g:.1f} mm open and nothing is said"


def test_a_leader_outside_the_ring_that_starts_to_follow_the_ring(made):
    """Knob drives the crank from outside; now Knob follows the rocker the ring works out: a circle nobody can solve."""
    sc = made("carried")
    put(sc, "Knob", .4751)
    try:
        joints.set_follows(sc, J(sc, "Knob"), "Crank 2", .5)
    except RuntimeError:
        return
    update()
    g = gaps(sc, "carried")["Elbow"]
    assert g < LIVE or note(sc), f"'Elbow' is {g:.1f} mm open and nothing is said"


def test_a_refused_tie_keeps_what_was_said(made):
    """The ring stands open and says why; a tie that is refused takes the reason away, the ring stays open."""
    sc = made("fivebar")
    joints.set_follows(sc, J(sc, "Right rod"), "Right", -.856)
    put(sc, "Right", .3636)
    joints.set_follows(sc, J(sc, "Right rod"), "Right", .3)           # with this ratio the pin cannot be reached any more
    update()
    assert worst(sc, "fivebar") > LIVE and note(sc)
    with pytest.raises(RuntimeError):
        add_tie(sc, "fivebar", "Tool pin")
    update()
    assert note(sc), f"{worst(sc, 'fivebar'):.0f} mm open and nothing is said any more"


def test_limits_without_the_drawn_place_do_not_let_go_without_saying_so(made):
    """Slide may go from 20 to 40 mm: the drawn place (0) lies outside. The whole ring is given up; the words must say that."""
    sc = made("slider")
    j = J(sc, "Slide")
    j.slide_min, j.slide_max = .02, .04
    j.use_limits = True
    update()
    put(sc, "Crank", .3)
    assert worst(sc, "slider") < LIVE or any(w in note(sc) for w in ("ring", "closed", "open")), (note(sc), worst(sc, "slider"))


def test_only_joints_that_follow_are_said_to_follow(made):
    sc = made("slider")
    joints.set_follows(sc, J(sc, "Slide"), "Crank")
    update()
    assert "'Crank' and 'Slide' follow" not in note(sc), note(sc)


# ------------------------------------------------------- 0857b's ways to follow (added by the author when both came together)

def two_leaders(sc):
    """The five-bar's right crank gets its angle from two joints outside the ring: a wheel and a fine wheel."""
    for n in ("Wheel", "Fine"):
        joints.create(sc, "ROTATE", [], (0, 0, 0), Y, name=n, base=N(sc, "BASE"), allow_empty=True)
    joints.set_follows(sc, J(sc, "Right"), "Wheel", .5)
    joints.set_second(sc, J(sc, "Right"), "Fine", .1)
    update()
    assert note(sc) == "" and not loops.is_worked(J(sc, "Right")) and len(loops.plan(sc).rings) == 1


def test_a_ring_follows_two_joints(made):
    sc = made("fivebar")
    two_leaders(sc)
    for wheel, fine in ((30, 0), (30, 90), (-20, -40)):
        put(sc, "Wheel", D(wheel))
        put(sc, "Fine", D(fine))
        assert vals(sc)["Right"] == pytest.approx(D(.5 * wheel + .1 * fine), abs=1e-6)
        assert note(sc) == "" and worst(sc, "fivebar") < LIVE
    put(sc, "Fine", 0)
    put(sc, "Wheel", 0)
    put(sc, "Left", D(-30))                                            # (with the left crank there the right one cannot go round)
    assert note(sc) == ""
    for n, far in (("Wheel", 360), ("Fine", 1800)):                    # out of reach: it goes back, the ring stays closed
        put(sc, n, D(far))
        assert "it stops at" in note(sc) and worst(sc, "fivebar") < LIVE, (n, note(sc))
        assert 5 < abs(math.degrees(vals(sc)[n])) < far - 5, (n, math.degrees(vals(sc)[n]))
        put(sc, n, 0)
        assert note(sc) == "" and worst(sc, "fivebar") < LIVE


def test_a_film_with_two_leaders_a_curve_and_a_stop(made):
    sc = made("fivebar")
    two_leaders(sc)
    a = film(sc, ("Wheel", 0, 1.0, 40), ("Fine", .2, .6, 100), ("Left", .1, .8, -15), name="Two")
    info = animation.bake(sc, a)
    assert not info["warnings"], info["warnings"]
    assert played(sc, "fivebar", info["frames"] - 1)[0] < FILM
    animation.clear_keys(sc)
    joints.set_second(sc, J(sc, "Right"), "")
    joints.set_curve(sc, J(sc, "Right"), [(0, 0), (90, 0), (180, 20), (270, 20), (360, 0)], True)      # a cam: rest, lift, rest
    a = film(sc, ("Wheel", 0, 1.2, 120, "MOTOR"), name="Cam")
    J(sc, "Wheel").use_limits = False
    info = animation.bake(sc, a)
    top = played(sc, "fivebar", info["frames"] - 1)[0]
    assert top < FILM and not any("ring" in w for w in info["warnings"]), (top, info["warnings"])
    animation.clear_keys(sc)
    joints.set_curve(sc, J(sc, "Right"), [], False)
    r = J(sc, "Right")
    r.rot_min, r.rot_max, r.use_limits = D(-12), D(12), True
    joints.set_hold(sc, r, True)
    a = film(sc, ("Wheel", 0, 1.0, 100), name="Stop")
    info = animation.bake(sc, a)
    top = played(sc, "fivebar", info["frames"] - 1)[0]
    assert top < FILM and not any("ring" in w for w in info["warnings"]), (top, info["warnings"])
    assert math.degrees(vals(sc)["Right"]) == pytest.approx(12, abs=.01)


def test_a_circle_by_the_second_leader(made):
    sc = made("carried")
    joints.set_second(sc, J(sc, "Crank"), "Slew", .2)
    update()
    assert note(sc) == ""
    put(sc, "Slew", D(35))
    assert worst(sc, "carried") < LIVE
    joints.set_second(sc, J(sc, "Crank"), "Crank 2", .5)               # which follows the rocker this ring works out
    update()
    assert "'Crank' follows 'Knob' and 'Crank 2', and 'Crank 2' follows 'Rocker'" in note(sc), note(sc)     # (so it goes round)
    joints.set_second(sc, J(sc, "Crank"), "")
    update()
    assert note(sc) == "" and worst(sc, "carried") < LIVE
