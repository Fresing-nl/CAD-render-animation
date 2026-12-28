"""The clip for the owner's OK (task 0907a): a truck and a van get onto the track at a level crossing, a crane truck lifts sleepers, the truck's platform works
at the overhead line, off the track again.

    ~/venv/bin/python tools/road_rail_clip.py --out /tmp/clip --shot onto --only 3     # a look: 3 frames of one shot
    ~/venv/bin/python tools/road_rail_clip.py --out /tmp/clip --shot onto              # its frames (those that are there are kept)
    ~/venv/bin/python tools/road_rail_clip.py --out /tmp/clip --check                  # numbers of every shot, no pictures
    ~/venv/bin/python tools/road_rail_clip.py --out /tmp/clip --join                   # all frames -> clip.mp4

The vehicles and their way are the app's own (``core/road_rail.py``, ``blender/road_rail.py``); track: ``blender/rails.py``. The crossing's road, the
overhead line, the pile of sleepers and the slings are plain shapes for this clip.
"""
from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spmt_proof as P                                                                        # noqa: E402
import spmt_sheet as S                                                                        # noqa: E402
import numpy as np                                                                            # noqa: E402

FPS = 20
GROUND, X, HEAD = -.62, 60.0, math.radians(65.0)                 # the grass below the rails' top; the crossing's middle; the road's way over it
WIRE, MAST_Y, MASTS = 5.55, 3.6, (32.0, 82.0, 132.0, 182.0)
SHOTS = {"onto": 7.0, "front": 4.0, "rear": 4.0, "away": 5.0, "van": 6.0, "platform": 6.0, "crane": 8.0, "up": 7.0, "off": 5.0}
ORANGE = {"scheme": "one", "c1": "RAL 2009"}


# --------------------------------------------------------------------------------------------- the place
def clip(poly, side, y):
    """The part of a polygon with side * (its y) >= side * y."""
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        ina, inb = side * a[1] >= side * y, side * b[1] >= side * y
        if ina:
            out.append(a)
        if ina != inb:
            u = (y - a[1]) / (b[1] - a[1])
            out.append((a[0] + u * (b[0] - a[0]), y))
    return out


def trees(y):
    """A wood far away, so that there is a horizon."""
    rng = np.random.default_rng(3)
    y.mats["wood"] = P.material("wood", (.045, .068, .030), .95, 0, .6)
    for ring, high in ((235.0, 11.0), (255.0, 15.0)):
        a = np.linspace(0, 2 * math.pi, 900, endpoint=False)
        h = high * (.72 + .14 * np.sin(a * 9 + ring) + .10 * np.sin(a * 31 + 1)) + rng.normal(0, .55, len(a)) + .9 * np.abs(np.sin(a * 170 + rng.normal(0, .6, len(a))))
        c = np.stack([X + ring * np.cos(a), ring * np.sin(a)], -1)
        n = len(a)
        y.add("wood", [*((*q, GROUND) for q in c), *((*q, float(z)) for q, z in zip(c, h))], [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)])


def place(scene, wire):
    import bpy
    from fresing_render.blender import rails
    from fresing_render.core import rail_net as N
    T = N.Track
    rails.put(scene, N.Net("NL", (T("a", ((-60, 0), (X - 9, 0)), use="main", type="nl_main"), T("x", ((X - 9, 0), (X + 9, 0)), use="main", type="port_paved"),
                                  T("b", ((X + 9, 0), (260, 0)), use="main", type="nl_main"))))
    m = P.material
    y = P.Yard(scene)
    y.mats = {"road": m("asphalt", (.075, .075, .078), .92, 0, .25), "verge": m("verge", (.115, .135, .05), .95, 0, .45), "line": m("road paint", (.72, .72, .70), .7, 0, .2),
              "galv": m("galvanised", (.50, .51, .52), .45, .8), "copper": m("wire", (.16, .10, .07), .4, .7), "isolator": m("isolator", (.23, .07, .04), .3), "concrete": m("sleeper", (.46, .45, .42), .85, 0, .25),
              "timber": m("batten", (.36, .23, .12), .85, 0, .3)}
    grass = scene.objects["yard"]
    grass.location.z = GROUND
    grass.data.materials[0] = m("grass", (.105, .140, .045), .95, 0, .5)
    c, s = math.cos(HEAD), math.sin(HEAD)

    def turned(x, w):
        return (X + c * x - s * w, s * x + c * w)
    half, top, low = 45.0, -.004, GROUND + .004
    road = [turned(*q) for q in ((-half, -7.0), (half, -7.0), (half, 7.0), (-half, 7.0))]
    foot = [turned(*q) for q in ((-half - 1, -8.6), (half + 1, -8.6), (half + 1, 8.6), (-half - 1, 8.6))]
    for side in (1, -1):
        q = clip(road, side, side * 1.552)
        y.add("road", [(*p, top) for p in q], [tuple(range(len(q)))])
        for w in (-6.75, 6.75):                                                     # the lines along its edges
            q = clip([turned(-half, w - .06), turned(half, w - .06), turned(half, w + .06), turned(-half, w + .06)], side, side * 1.75)
            y.add("line", [(*p, top + .002) for p in q], [tuple(range(len(q)))])
        q = clip([turned(-half, -.06), turned(half, -.06), turned(half, .06), turned(-half, .06)], side, side * 4.2)
        y.add("line", [(*p, top + .002) for p in q], [tuple(range(len(q)))])
    for k in range(4):                                                              # its banks; under the track they lie below the paving
        j = (k + 1) % 4
        y.add("verge", [(*road[k], top - .02), (*road[j], top - .02), (*foot[j], low), (*foot[k], low)], [(0, 3, 2, 1)])
    y.box("road", (18.0, 3.16, .50), (X, 0, -.36))                                # what the paving lies on
    trees(y)
    if wire:
        for x in MASTS:
            y.beam("galv", (x, MAST_Y, GROUND), (x, MAST_Y, 7.6), .24, .20, .012, .016, up=(0, 1, 0))
            y.rod("galv", (x, MAST_Y, 6.95), (x, .55, 6.95), .030)
            y.rod("isolator", (x, MAST_Y - .2, 6.95), (x, MAST_Y - .65, 6.95), .075, 12)
            y.rod("galv", (x, MAST_Y, 5.85), (x, .15, 6.93), .026)
            y.rod("isolator", (x, MAST_Y - .2, 5.915), (x, MAST_Y - .62, 6.05), .075, 12)
            y.rod("galv", (x, 2.35, 6.24), (x, .10, WIRE + .16), .018)                # the arm that holds the contact wire
            y.rod("galv", (x, .10, WIRE + .16), (x, 0, WIRE + .012), .012)
        for a, b in zip(MASTS, MASTS[1:]):
            xs = np.linspace(a, b, 21)
            zs = 6.93 - .95 * (1 - ((xs - (a + b) / 2) / ((b - a) / 2)) ** 2)
            for p, q in zip(zip(xs, zs), zip(xs[1:], zs[1:])):
                y.rod("copper", (p[0], 0, p[1]), (q[0], 0, q[1]), .008, 6)
            y.rod("copper", (a, 0, WIRE), (b, 0, WIRE), .0075, 6)
            for x_, z in list(zip(xs, zs))[1:-1:2]:
                y.rod("copper", (x_, 0, WIRE), (x_, 0, z), .004, 5)
    y.done()
    bpy.context.view_layer.update()


def sleepers(scene, name, n, at, turn=0.0, slings=False):
    """A bundle of concrete sleepers on two battens, its middle's underside at 0. -> the object they hang on"""
    import bpy
    from mathutils import Matrix
    top = bpy.data.objects.new(name, None)
    scene.collection.objects.link(top)
    before = set(scene.objects)
    y = P.Yard(scene)
    y.mats = {"concrete": bpy.data.materials["sleeper"], "timber": bpy.data.materials["batten"], "sling": P.material("sling", (.62, .20, .02), .7), "steel": P.material("ring", (.3, .3, .3), .35, 1)}
    for k in range(n):
        w = (k - (n - 1) / 2) * .34
        for a, b, h0, h1 in ((-1.26, -.45, .215, .215), (-.45, .45, .175, .175), (.45, 1.26, .215, .215)):
            V = [(x, w + q * f, z + .08) for x, h in ((a, h0), (b, h1)) for q, f, z in ((-1, .15, 0), (1, .15, 0), (1, .11, h), (-1, .11, h))]
            y.add("concrete", V, [(0, 1, 2, 3)[::-1], (4, 5, 6, 7), (0, 4, 7, 3), (1, 2, 6, 5), (3, 7, 6, 2), (0, 1, 5, 4)])
    for x in (-.70, .70):
        y.box("timber", (.08, .34 * n, .08), (x, 0, .04))
    if slings:
        for x in (-.95, .95):
            for s in (-1, 1):
                y.rod("sling", (x, s * (.17 * n - .01), .30), (x, s * (.17 * n - .01), .06), .012, 7)
            y.box("sling", (.05, .34 * n, .014), (x, 0, .072))
    y.done()
    if slings:
        ring = P.Yard(scene)
        ring.mats = {"ring": y.mats["steel"]}
        ring.rod("ring", (0, -.03, 0), (0, .03, 0), .05, 14)
        ring.done()
        legs = bpy.data.objects.new("legs", bpy.data.meshes.new("legs"))
        legs.data.materials.append(y.mats["sling"])
        scene.collection.objects.link(legs)
    for o in set(scene.objects) - before:
        o.parent = top
    top.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, "Z")
    return top


LEGS = [np.array((x, s * .50, .30)) for x in (-.95, .95) for s in (-1, 1)]         # where the four slings leave the bundle
RING = 2.05                                                                       # their ring above the bundle's underside when they are tight


def leg(a, h, n=28):
    """One sling from ``a`` to its ring at height ``h``: as long as ever, so it hangs through when the ring is lower. -> points"""
    long = np.linalg.norm(np.array((0, 0, RING)) - a)
    t = np.linspace(0, 1, n)[:, None]

    def line(sag):                                                                  # hanging through and out to the side, lying on the sleepers where it reaches them
        p = a + t * (np.array((0, 0, h)) - a) + (np.array((math.copysign(.45, a[0]), math.copysign(.25, a[1]), -4.0)) * sag) * t * (1 - t)
        p[:, 2] = np.maximum(p[:, 2], .312)
        return p
    lo, hi = 0.0, 2.0
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if np.linalg.norm(np.diff(line(mid), axis=0), axis=1).sum() < long else (lo, mid)
    return line(lo if h < RING - .002 else 0.0)


def hang(scene, h, r=.012, k=8):
    """The four slings and their ring with the ring ``h`` above the bundle's underside."""
    V, F = [], []
    for a in LEGS:
        q, base = leg(a, h), len(V)
        for i, p in enumerate(q):
            d = q[min(i + 1, len(q) - 1)] - q[max(i - 1, 0)]
            d /= np.linalg.norm(d)
            u = np.cross(d, (d[1], -d[0], 0))
            u /= np.linalg.norm(u)
            w = np.cross(d, u)
            V += [tuple(p + r * (math.cos(f) * u + math.sin(f) * w)) for f in np.arange(k) * 2 * math.pi / k]
        F += [(base + i * k + j, base + i * k + (j + 1) % k, base + (i + 1) * k + (j + 1) % k, base + (i + 1) * k + j) for i in range(len(q) - 1) for j in range(k)]
    me = scene.objects["legs"].data
    if len(me.vertices) != len(V):
        me.clear_geometry()
        me.from_pydata(V, [], F)
        me.shade_smooth()
    else:
        me.vertices.foreach_set("co", np.array(V, np.float32).ravel())
        me.update()
    scene.objects["ring"].location = (0, 0, h)


# --------------------------------------------------------------------------------------------- the vehicles
def worked():
    from fresing_render.core import rail_net as N
    w = N.work(N.Net("NL", (N.Track("t", ((-60, 0), (260, 0))),)))
    assert not w.problems, w.problems
    return w, lambda x: x + 60.0                                                    # metres along it at x


def vehicle(scene, kind):
    """-> its root, its gear, how it drives (``Done``), put on its wheels."""
    from fresing_render.blender import road_rail as RR, vehicle_rig as VR, vehicles as B
    from fresing_render.core import drive_car as C, drive_models, rail_drive as D, rail_net as N, road_rail as R, vehicles as V
    if kind == "truck":
        sp = V.new("truck", design="truck_site", seed=4, paint=ORANGE, dirt=.2)
        sp, said = V.change_said(sp, axles="4x2", cab="day", body="line_platform", front=["rail_front"], rear=["lamps", "underrun", "rail_rear"])
    else:
        sp = V.new("van", seed=11, paint={"scheme": "one", "c1": "RAL 1003"}, dirt=.15)
        sp, said = V.change_said(sp, at_front=["rail_front"], at_rear=["rail_rear"])
    root = B.add(scene, sp, parts=True)
    text = B.rig(root)
    VR.set_up(scene, root, text)
    gear = RR.gear_of(root)
    assert RR.why_not(root) == "", RR.why_not(root)
    size = V.design_of(sp).size(sp)
    w, m = worked()
    nose, tail = size.front, size.rear
    print(kind, said, "nose", nose, "tail", tail, "gear", [round(a, 2) for a in gear.axles()], flush=True)
    mdl = C.from_rig(text, drive_models.make("truck") if kind == "truck" else drive_models.make("car", "Van"))
    at = X + (nose + tail) / -2 + nose + .3                                          # its middle on the crossing's
    far = 70.0
    mv = R.Move(gear, N.Place("t", m(at), 1), start=(X - 14.0, -28.0, HEAD), goals=(D.Goal("t", m(at + far), wait=3), D.Goal("t", m(at) - (nose - tail))),
                leave=(X + 13.0, 28.0, HEAD), nose=nose, tail=tail, width=size.width, speed=25.0)
    done = R.work(w, mv, mdl, floors=R.crossing(w, "t", m(X), wide=13.6, long=90.0, heading=HEAD, panel=9))
    print(kind, round(done.seconds, 1), done.notes, [(n, round(a, 1), round(b, 1)) for n, a, b in done.parts], flush=True)
    return root, gear, done


def crane_truck(scene):
    """The owner's own vehicle, as it were: a crane truck of the lifting library gets its gear from numbers alone and stands on the track."""
    import bpy
    from mathutils import Matrix
    from fresing_render.blender import lifting as L, road_rail as RR
    from fresing_render.core import rail_gear as G, road_rail as R
    c = L.place(bpy.context, next(i.path for i in L.library() if i.name == "KB-20"))
    c = L.active_crane(scene)
    L.apply_pose(scene, c, "Travel")                                                 # on the rails it lifts without its legs
    top = c.root
    F = np.array(Matrix.Translation((-1.5, 0, 0)) @ Matrix.Rotation(math.pi, 4, "Z"))
    T = G.Tyre
    g = G.fit((T(0, .52, 1.095, .29, steered=True), T(-4.845, .52, 1.095, .29, .775)), nose=2.30, tail=-6.43, clear=.44, name="Crane truck")
    print("crane truck", g.way, g.why_not() or "fits", [round(math.degrees(a)) for a in g.down()], flush=True)
    RR.fit_on(scene, top, g, frame=F, level="close")
    a, b = g.down()
    st, z = g.stand(a, b), np.zeros(1)
    M = np.array(Matrix.Translation((96.0, 0, st.z)) @ Matrix.Rotation(-st.pitch, 4, "Y"))
    pose = R.Pose(z, M[None], z, {}, z[None], np.array([a]), np.array([b]), z, z, z)
    for ob, q in RR.rows(top, g, pose).items():
        ob.matrix_basis = Matrix(q[0].tolist())
    bpy.context.view_layer.update()
    return c, L


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


SLACK, TIGHT, STANDS = .80, .16, .78                                               # the crane's shot: how far the slings hang through, when they are tight, when the load stands


class Shot:
    """One shot: what is in the scene, where the camera is, what happens at ``u`` = 0 … 1."""
    def __init__(self, scene, name):
        self.scene, self.name, self.speed = scene, name, 1.0
        place(scene, name in ("platform",))
        getattr(self, "make_" + ("truck" if name in ("onto", "front", "rear", "away", "up", "off") else name))()

    def timed(self, t0, t1):
        self.t0, self.t1 = t0, t1
        self.speed = (t1 - t0) / SHOTS[self.name]

    def make_truck(self):
        self.kind = "truck"
        self.root, self.gear, self.done = vehicle(self.scene, "truck")
        d, part = self.done, self.done.part
        self.timed(*{"onto": (max(part("road_on")[1] - 26.0, .2), part("lock_on")[1] + .2), "front": (part("front_down")[1] - 5.4, part("front_down")[1] + .4), "rear": (part("rear_down")[1] - 5.4, part("rear_down")[1] + .4),
                     "away": (part("ride")[0] + 2.0, part("ride")[0] + 21.0), "up": (part("ride")[1] - 3.5, part("front_up")[1] + .6), "off": (part("front_up")[1] + .6, min(part("road_off")[1] + 17.0, d.seconds))}[self.name])

    def make_van(self):
        self.kind = "van"
        self.root, self.gear, self.done = vehicle(self.scene, "van")
        part = self.done.part
        self.timed(part("lock_on")[1], part("ride")[0] + 7.0)

    def make_platform(self):
        import bpy
        from mathutils import Matrix
        from fresing_render.blender.vehicles import PART
        self.kind = "truck"
        self.root, self.gear, self.done = vehicle(self.scene, "truck")
        self.timed(0, 14.0)
        a, b = self.done.part("ride")
        ts = np.linspace(a, b, 2000)
        x = self.done.at(ts).place[:, 0, 3]
        ts, x = ts[:np.argmax(x) + 1], x[:np.argmax(x) + 1]
        self.on = float(ts[np.argmin(abs(x - x[-1] + 8.0))])                           # 8 m before the trip turns round under a mast: its arm hides nobody
        got = {o[PART]: o for o in self.root.children_recursive if o.get(PART) in ("mast_1", "mast_2", "platform")}
        self.moving = {k: (o, o.matrix_basis.copy()) for k, o in got.items()}
        before = set(self.scene.objects)
        P.people(self.scene, [(-1.6, .44, 0, "STANDING", 0, False), (-2.75, .44, 180, "POINTING", 1, False)])
        for o in set(self.scene.objects) - before:
            M = o.matrix_world.copy()
            o.parent = got["platform"]
            o.matrix_parent_inverse = Matrix()
            o.matrix_basis = M
        bpy.context.view_layer.update()

    def make_crane(self):
        from mathutils import Vector
        self.timed(0, 26.0)
        self.crane, self.L = crane_truck(self.scene)
        self.pile = [sleepers(self.scene, f"Pile {k}", 3, (94.2, -4.6 - .0 * k, GROUND + .30 * k), math.pi / 2) for k in range(2)]
        self.load = sleepers(self.scene, "Bundle", 3, (94.2, -4.6, GROUND + .60), math.pi / 2, slings=True)
        self.from_, self.to = Vector((94.2, -4.6, GROUND + .60)), None
        root = self.crane.root.matrix_world
        self.bed = root @ Vector((3.05, 0, 1.455))
        self.ways = self.plan_crane()
        self.straight = self.ways[0][1]["Slew"]

    def plan_crane(self):
        """The crane's joint values at a few moments, worked out by the app from where the hook has to be."""
        from mathutils import Vector
        up = Vector((0, 0, 2.02))
        hold, a, b = [], self.from_, self.bed
        low = Vector((0, 0, -SLACK))                                                     # the ring hangs in the hook from the start, the slings slack
        for u, p in ((0.0, a + low), (.06, a + low), (TIGHT, a), (.40, a + Vector((0, 0, 2.6))), (.66, b + Vector((0, 0, .75))), (STANDS, b), (.92, b + low), (1.0, b + low)):
            got = self.L.hook_to(self.scene, self.crane, p + up)
            v = dict(self.L.values(self.scene, self.crane))
            h = self.L.hook_world(self.scene, self.crane)
            print("hook", u, [round(float(q), 2) for q in p + up], [round(float(q), 3) for q in h], getattr(got, "why", ""), {k: round(q, 1) for k, q in v.items() if abs(q) > 1e-6}, flush=True)
            hold.append((u, v))
        return hold

    # ---- one moment
    def at(self, u):
        from mathutils import Matrix, Vector
        from fresing_render.blender import road_rail as RR
        t = self.t0 + u * (self.t1 - self.t0)
        if self.name == "crane":
            k = next(i for i in range(len(self.ways) - 1) if u <= self.ways[i + 1][0] + 1e-9)
            (u0, a), (u1, b) = self.ways[k], self.ways[k + 1]
            e = ease((u - u0) / (u1 - u0))
            self.L.set_values(self.scene, self.crane, {n: a[n] + e * (b[n] - a[n]) for n in a})
            import bpy
            bpy.context.view_layer.update()
            h = Vector(self.L.hook_world(self.scene, self.crane))
            slew = {n: a[n] + e * (b[n] - a[n]) for n in a}["Slew"] - self.straight
            at = self.from_ if u <= TIGHT else self.bed if u >= STANDS else h - Vector((0, 0, 2.02))
            self.load.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.pi / 2 + math.radians(slew), 4, "Z")
            hang(self.scene, h.z + RING - 2.02 - at.z)
            return Matrix.Translation((96.0, 0, 0))
        pose = RR.put(self.scene, self.root, self.done, self.on if self.name == "platform" else t)
        if self.name == "platform":
            # a little up, out beside the wire, and only then the helmets go up past it
            rise, turn = .45 * ease(u / .28) + .47 * ease((u - .64) / .30), math.radians(74.0) * ease((u - .24) / .44)
            for k, (o, M) in self.moving.items():
                o.matrix_basis = Matrix.Translation((0, 0, rise * (1 if k == "mast_1" else 2))) @ M @ (Matrix.Rotation(-turn if k == "platform" else 0.0, 4, "Z"))
        return Matrix(pose.place[0].tolist())

    def camera(self, u, M):
        """(place, aim, lens); M = the vehicle's place."""
        from mathutils import Vector as Q
        e = ease(u)
        gx = lambda end: M @ Q((end.hinge[0] + end.way * .25, 0, .30))       # noqa: E731
        o = M.translation
        if self.name == "onto":
            return Q((77.0, -17.0, 7.5)).lerp(Q((75.0, -14.5, 5.6)), e), Q((56.0, -7.5, .8)).lerp(Q((60.0, -.3, 1.0)), e), 27
        if self.name == "front":
            a = gx(self.gear.front)
            return a + Q((2.0, -1.9, .62)), a + Q((0, .05, .13)), 27
        if self.name == "rear":
            a = gx(self.gear.rear)
            return a + Q((-1.9, -2.0, .20)), a + Q((.15, .05, .10)), 25
        if self.name == "away":
            return Q((90.0, -5.4, .75)), Q((66.0, 0, 1.3)).lerp(Q((104.0, 0, 1.3)), min(1, max(0, (o.x - 64.0) / 40.0))), 26
        if self.name == "van":
            return Q((69.5, -7.0, 1.9)).lerp(Q((70.5, -7.0, 1.7)), e), Q((62.0, 0, .75)).lerp(Q((66.0, 0, .85)), ease((u - .75) / .25)), 28
        if self.name == "platform":                                                  # up beside the wire and along it: one sees how far they are from it
            k = ease(u / .45)
            return Q((o.x + 9.5, -11.0, 2.6)).lerp(Q((o.x + 7.5, -.25, 8.8)), k), Q((o.x - 2.2, .3, 2.9)).lerp(Q((o.x - 2.4, .9, 4.3)), k), 25 + 3 * k
        if self.name == "crane":                                                     # up over the side board before the load comes down
            a, b = ease((u - .10) / .28), ease((u - .46) / .30)
            at = Q((88.6, -12.6, 3.3)).lerp(Q((86.0, -14.0, 4.0)), a).lerp(Q((87.9, -6.0, 5.0)), b)
            return at, Q((94.0, -3.2, 1.9)).lerp(Q((93.6, -1.6, 3.1)), a).lerp(Q((91.6, 0, 2.5)), b), 32 - 6 * a + 6 * b
        if self.name == "up":                                                        # square from the side, both axles in the picture
            return Q((58.2, -10.5, 1.5)).lerp(Q((60.2, -10.0, 1.4)), e), Q((59.2, 0, 1.25)).lerp(Q((60.4, 0, 1.2)), e), 30
        return Q((71.0, -15.0, 3.0)).lerp(Q((73.5, -13.0, 4.0)), e), Q((61.0, 0, 1.2)).lerp(Q((66.0, 9.0, 1.2)), ease((u - .35) / .65)), 27


# --------------------------------------------------------------------------------------------- nothing goes through anything
def solids(obs):
    """[(name, world triangles)] of what these objects show."""
    import bpy
    from fresing_render.blender import vehicles as B
    out = []
    for o in obs:
        if o.type != "MESH" or o.hide_render:
            continue
        W = np.array(o.matrix_world)
        for lib, M in B.solid(o) or [(o, np.eye(4))]:
            me = lib.data
            v, t = np.empty(3 * len(me.vertices), np.float32), np.empty(3 * len(me.loop_triangles), np.int32)
            me.vertices.foreach_get("co", v), me.loop_triangles.foreach_get("vertices", t)
            if len(t):
                A = W @ np.array(M)
                out.append((o.name, v.reshape(-1, 3) @ A[:3, :3].T + A[:3, 3], t.reshape(-1, 3)))
    _ = bpy
    return out


def through(a, b) -> dict:
    """{(name, name): how many triangles cross} between two lists of ``solids``."""
    from mathutils.bvhtree import BVHTree
    tree = lambda q: BVHTree.FromPolygons(q[1].tolist(), q[2].tolist())             # noqa: E731
    out, A, B = {}, [(q, tree(q)) for q in a], [(q, tree(q)) for q in b]
    for p, s in A:
        for q, t in B:
            if (p[1].min(0) < q[1].max(0)).all() and (q[1].min(0) < p[1].max(0)).all():
                n = len(s.overlap(t))
                if n:
                    out[(p[0], q[0])] = n
    return out


def check(scene, shot, n=24):
    import bpy
    from fresing_render.blender.vehicles import PART
    seen = {}
    for u in np.linspace(0, 1, n):
        shot.at(u)
        bpy.context.view_layer.update()
        place_ = [scene.objects[k] for k in ("galv", "copper", "isolator") if k in scene.objects]
        if shot.name == "platform":
            top = next(o for o in shot.root.children_recursive if o.get(PART) == "platform")
            truck = [o for o in shot.root.children_recursive if o.get(PART) in ("cab", "body", "chassis")]
            print(round(float(u), 2), "helmets", [(round(min(v.y for v in q), 2), round(max(v.z for v in q), 2)) for q in ([o.matrix_world @ type(o.location)(c) for c in o.bound_box] for o in top.children if o.name.startswith("man"))])
            got = through(solids([top, *top.children]), solids(place_ + truck))
        elif shot.name == "crane":
            got = through(solids(shot.load.children), solids([o for o in shot.crane.root.children_recursive]))
        else:
            tag = lambda o: str(o.get(PART, ""))                                    # noqa: E731
            gear = [o for o in shot.root.children_recursive if tag(o).startswith("rail_") and not tag(o).endswith(("_ram", "_rod"))]
            rest = [o for o in shot.root.children_recursive if o not in gear and not tag(o).startswith("rail_") and tag(o) != "body"]
            got = through(solids(gear), solids(rest))
        for k, v in got.items():
            seen.setdefault(k, []).append((round(float(u), 2), v))
    for k, v in seen.items():
        print("THROUGH", k, v[:6], len(v))
    print(shot.name, "checked at", n, "moments:", len(seen), "pairs go through each other", flush=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True)
    p.add_argument("--shot", choices=SHOTS)
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--only", type=int, default=0, help="so many frames of the shot, spread over it")
    p.add_argument("--part", default="", help="1/2 = every second frame from the first (two programs side by side)")
    p.add_argument("--check", action="store_true")
    p.add_argument("--join", action="store_true")
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    if a.join:
        return join(a.out)
    scene, cam, sun = S.ready(a.samples)
    import time
    import bpy
    from mathutils import Euler
    from fresing_render.blender import rails, vehicles as B
    r = scene.render
    sun.rotation_euler = Euler((math.radians(50), 0, math.radians(-32)))
    kept = scene.world, scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.exposure
    t0 = time.time()
    shot = Shot(scene, a.shot)
    scene.world, scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.exposure = kept      # (a crane's import sets the app's own)
    scene.camera, r.resolution_x, r.resolution_y, r.resolution_percentage, r.use_persistent_data = cam, a.width, a.width * 9 // 16, 100, True
    r.engine, scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces, r.use_motion_blur = "CYCLES", a.samples, True, 4, False
    for o in scene.objects:
        if o.type == "LIGHT" and o is not sun:
            o.hide_render = True
    if hasattr(shot, "root"):
        B.set_level(shot.root, "NEAR")
    print("made", round(time.time() - t0, 1), "s; shown", round(shot.speed, 2), "x", flush=True)
    if a.check:
        return check(scene, shot)
    n = round(SHOTS[a.shot] * FPS)
    with open(os.path.join(a.out, f"{a.shot}.txt"), "w") as fh:
        fh.write(f"{shot.speed:.1f}")
    which = np.linspace(0, n - 1, a.only).round().astype(int).tolist() if a.only else range(n)
    if a.part:
        k, of = map(int, a.part.split("/"))
        which = list(which)[k - 1::of]
    for i in which:
        path = os.path.join(a.out, f"{a.shot}_{i:04d}.jpg")
        if os.path.isfile(path) and not a.only:
            continue
        t0, u = time.time(), i / (n - 1)
        at, aim, lens = shot.camera(u, shot.at(u))
        cam.location, cam.rotation_euler, cam.data.lens = at, (aim - at).to_track_quat("-Z", "Y").to_euler(), lens
        bpy.context.view_layer.update()
        rails.sync_for_render(scene)
        r.filepath = path
        bpy.ops.render.render(write_still=True)
        print(a.shot, i, round(time.time() - t0, 1), "s", flush=True)


def join(out):
    """The shots one after another, each with how much faster it is shown."""
    parts = []
    for shot in SHOTS:
        speed = float(open(os.path.join(out, f"{shot}.txt")).read())
        text = f"drawtext=text='shown {speed:.1f} x as fast':x=20:y=h-40:fontsize=18:fontcolor=white@.85:box=1:boxcolor=black@.35:boxborderw=7" if speed > 1.25 else "null"
        part = os.path.join(out, f"{shot}.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(out, f"{shot}_%04d.jpg"), "-vf", text, "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", part], check=True)
        parts.append(part)
    lst = os.path.join(out, "list.txt")
    with open(lst, "w") as fh:
        fh.write("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", os.path.join(out, "clip.mp4")], check=True)
    print(os.path.join(out, "clip.mp4"))


if __name__ == "__main__":
    main()
