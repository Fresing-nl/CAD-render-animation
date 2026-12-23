"""Write the two invented test vehicles of "Set up a vehicle" as STEP assemblies (task 0847a; study 0306 / 0598).

    python tools/make_test_vehicles.py car out.step      Test car    (tests/data/test_car.step, copy in fresing_render/data/)
    python tools/make_test_vehicles.py truck out.step    Test truck  (tests/data/test_truck.step, copy in fresing_render/data/)
    python tools/make_test_vehicles.py check             parts of either that lie in each other (none expected)

Real size, mm. Invented and generic, plain on purpose: no real make or model. Frame: x forward, y left, z up, origin on
the ground under the front axle's middle; the parts stand flat under the assembly at the identity, each ONE solid. The
names carry the side ("Front L Tyre", "Rear R Damper rod").

* **Test car** – front axle steered on double wishbones (tie rods, a rack), rear axle on trailing arms, every damper a
  tube and a rod, coil springs, a steering wheel in an open cabin.
* **Test truck** – two rigid axles on leaf springs; the front one steered at two kingpins with a track rod, the rear one
  on twin tyres.

``CAR`` and ``TRUCK`` hold every size and hard point (metres, left side): the tests compare the app's findings with them.
"""

from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass, field

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from fresing_render.demo_model import geom as G  # noqa: E402


def mm(v):
    """Metres -> millimetres."""
    if isinstance(v, (tuple, list)):
        return tuple(1000.0 * x for x in v)
    return 1000.0 * v


@dataclass
class Axle:
    name: str
    x: float                     # m, axle line (front axle 0, rear axles negative)
    track: float                 # m, wheel-centre to wheel-centre (twin tyres: the middle of the pair)
    kind: str                    # DOUBLE_WISHBONE / MACPHERSON / TRAILING_ARM / SOLID_LEAF / SOLID_COIL / MULTILINK
    steered: bool
    wheel_r: float               # m, loaded radius of the tyre
    tyre_w: float                # m, tyre width
    rim_r: float                 # m
    twin: bool = False           # twin tyres on each side
    unsprung: float = 50.0       # kg per side (a solid axle: half the axle)
    k_spring: float = 30e3       # N/m at the wheel (wheel rate)
    c_damp: float = 3.0e3        # N s/m at the wheel
    k_tyre: float = 250e3        # N/m per side
    k_arb: float = 0.0           # N/m anti-roll bar, at the wheel (left-right difference)
    travel: tuple = (-0.09, 0.09)  # m, wheel travel rebound / bump from the CAD pose (bump stops)
    # hard points of the LEFT side, (x, y, z) in m, vehicle frame – see each kind below
    points: dict = field(default_factory=dict)


@dataclass
class Vehicle:
    name: str
    mass: float                  # kg, whole vehicle
    cog_h: float                 # m, centre of mass height above the ground
    i_pitch: float               # kg m^2 sprung mass about y
    i_roll: float                # kg m^2 sprung mass about x
    axles: list
    max_steer: float             # rad, inner wheel at full lock
    a_lat: float                 # m/s^2 comfortable lateral acceleration (speed profile)
    a_acc: float                 # m/s^2 accelerating
    a_brake: float               # m/s^2 braking
    v_max: float                 # m/s
    body: dict = field(default_factory=dict)   # outline for the maker: length, width, height, overhangs

    @property
    def wheelbase(self) -> float:
        xs = [a.x for a in self.axles]
        steer = [a.x for a in self.axles if a.steered]
        rear = [a.x for a in self.axles if not a.steered]
        return (sum(steer) / len(steer)) - (sum(rear) / len(rear)) if steer and rear else max(xs) - min(xs)

    @property
    def rear_x(self) -> float:
        """The x of the turning centre's line (the middle of the unsteered axles)."""
        rear = [a.x for a in self.axles if not a.steered]
        return sum(rear) / len(rear)

    @property
    def sprung(self) -> float:
        return self.mass - sum(2 * a.unsprung for a in self.axles)

    @property
    def min_radius(self) -> float:
        """Turning radius of the rear axle's middle at full lock (outer wheels a little more)."""
        import math
        a = self.axles[0]
        # inner wheel at max_steer: R_in = L / tan(d); the middle lies track/2 further out
        return self.wheelbase / math.tan(self.max_steer) + a.track / 2


def mm(v):
    """Metres -> millimetres for the STEP maker."""
    if isinstance(v, (tuple, list)):
        return tuple(1000.0 * x for x in v)
    return 1000.0 * v


# ---------------------------------------------------------------------------------------------------------------
# Test car: an invented mid-size SUV. Front double wishbone (steered), rear trailing arm.
# ---------------------------------------------------------------------------------------------------------------
#
# DOUBLE_WISHBONE points (left side, front view at the axle; x = 0 except the steering points):
#   wheel        wheel centre
#   lca_in_f, lca_in_r   lower arm's two inner pivots on the body (front / rear bush)
#   lca_out      lower ball joint (on the upright)
#   uca_in_f, uca_in_r   upper arm's inner pivots
#   uca_out      upper ball joint
#   spring_low   coil-over's lower eye (on the lower arm)
#   spring_top   coil-over's top mount (on the body)
#   tie_in       tie rod's inner end (on the steering rack)
#   tie_out      tie rod's outer end (on the upright's steering arm)
# TRAILING_ARM points (left side, side view):
#   wheel, arm_pivot (on the body; the arm turns about y), spring_low (on the arm), spring_top (body)

CAR = Vehicle(
    name="Test car",
    mass=1850.0, cog_h=0.62, i_pitch=2600.0, i_roll=650.0,
    max_steer=0.62,               # 35.5 deg inner wheel
    a_lat=3.0, a_acc=2.0, a_brake=3.5, v_max=25.0,
    body=dict(front=0.95, rear=1.05, width=1.90, height=1.70, floor=0.42, roof=1.70),
    axles=[
        Axle("Front", x=0.0, track=1.62, kind="DOUBLE_WISHBONE", steered=True,
             wheel_r=0.36, tyre_w=0.235, rim_r=0.24, unsprung=48.0,
             k_spring=32e3, c_damp=3.4e3, k_tyre=260e3, k_arb=12e3, travel=(-0.09, 0.08),
             points=dict(
                 wheel=(0.0, 0.81, 0.36),
                 lca_in_f=(0.18, 0.36, 0.20), lca_in_r=(-0.20, 0.36, 0.20), lca_out=(0.0, 0.72, 0.17),
                 uca_in_f=(0.12, 0.47, 0.55), uca_in_r=(-0.12, 0.47, 0.55), uca_out=(0.0, 0.69, 0.56),
                 spring_low=(0.0, 0.60, 0.20), spring_top=(0.0, 0.55, 0.78),
                 tie_in=(-0.14, 0.38, 0.30), tie_out=(-0.14, 0.70, 0.30),
             )),
        Axle("Rear", x=-2.85, track=1.62, kind="TRAILING_ARM", steered=False,
             wheel_r=0.36, tyre_w=0.235, rim_r=0.24, unsprung=45.0,
             k_spring=36e3, c_damp=3.2e3, k_tyre=260e3, k_arb=6e3, travel=(-0.10, 0.09),
             points=dict(
                 wheel=(-2.85, 0.81, 0.36),
                 arm_pivot=(-2.40, 0.70, 0.40),
                 spring_low=(-2.70, 0.56, 0.36), spring_top=(-2.70, 0.56, 0.72),
             )),
    ],
)

# ---------------------------------------------------------------------------------------------------------------
# Test truck: an invented 2-axle rigid truck, ~18 t. Solid axles on leaf springs; twin tyres at the rear.
# ---------------------------------------------------------------------------------------------------------------
#
# SOLID_LEAF points (left side):
#   wheel        wheel centre (twin: middle of the pair)
#   kingpin      a point on the kingpin axis at wheel-centre height (steered axle only)
#   leaf_front   front eye of the leaf (pin on the frame bracket)
#   leaf_rear    rear eye (on the shackle)
#   shackle_top  the shackle's pin on the frame
#   leaf_seat    where the axle sits on the leaf (U-bolts)

TRUCK = Vehicle(
    name="Test truck",
    mass=18000.0, cog_h=1.45, i_pitch=95000.0, i_roll=14000.0,
    max_steer=0.70,               # 40 deg inner wheel
    a_lat=1.8, a_acc=0.8, a_brake=2.5, v_max=22.0,
    body=dict(front=1.45, rear=2.40, width=2.50, height=3.70, frame_h=1.05, frame_w=0.86,
              cab_len=2.20, box_len=6.40),
    axles=[
        Axle("Front", x=0.0, track=2.05, kind="SOLID_LEAF", steered=True,
             wheel_r=0.52, tyre_w=0.385, rim_r=0.29, unsprung=420.0,
             k_spring=300e3, c_damp=18e3, k_tyre=1.0e6, k_arb=0.0, travel=(-0.10, 0.09),
             points=dict(
                 wheel=(0.0, 1.025, 0.52), kingpin=(0.0, 0.88, 0.52),
                 leaf_front=(0.80, 0.43, 0.86), leaf_rear=(-0.80, 0.43, 0.86), shackle_top=(-0.80, 0.43, 1.00),
                 leaf_seat=(0.0, 0.43, 0.66),
             )),
        Axle("Rear", x=-4.80, track=1.82, kind="SOLID_LEAF", steered=False,
             wheel_r=0.52, tyre_w=0.315, rim_r=0.29, twin=True, unsprung=650.0,
             k_spring=650e3, c_damp=30e3, k_tyre=2.0e6, k_arb=0.0, travel=(-0.10, 0.10),
             points=dict(
                 wheel=(-4.80, 0.91, 0.52),
                 leaf_front=(-3.95, 0.43, 0.86), leaf_rear=(-5.65, 0.43, 0.86), shackle_top=(-5.65, 0.43, 1.00),
                 leaf_seat=(-4.80, 0.43, 0.68),
             )),
    ],
)

# ------------------------------------------------------------------------------------------------ shapes
Y = (0.0, 1.0, 0.0)
X = (1.0, 0.0, 0.0)
Z = (0.0, 0.0, 1.0)
BLACK, GREY, SILVER = (0.08, 0.08, 0.09), (0.35, 0.36, 0.38), (0.78, 0.8, 0.82)
TYRE, SPRING, STEEL = (0.1, 0.1, 0.1), (0.95, 0.8, 0.15), (0.45, 0.47, 0.5)
DZ = lambda v: np.array([0.0, 0.0, v])  # noqa: E731


def pt(p, side=1):
    """A hard point (m, left side) -> mm array, mirrored for side -1."""
    return np.array(mm((p[0], side * p[1], p[2])), float)


def at_y(p, y):
    p = np.array(p, float)
    p[1] = y
    return p


def eye(p, r, w, d=Y):
    """Round eye (cylinder) of width w centred on p along d."""
    return G.cyl(r, w, np.array(p, float) - G.D_(d) * w / 2, d)


# ------------------------------------------------------------------------------------------------ wheels
def tyre(c, r_out, r_in, w):
    ch = 0.12 * (r_out - r_in)
    h = w / 2
    prof = [(r_in, -h), (r_out - ch, -h), (r_out, -h + ch), (r_out, h - ch), (r_out - ch, h), (r_in, h)]
    return G.revolve(prof, c, Y)


def rim(c, rim_r, w):
    """Barrel ring + a dished disc with 5 holes + a hub, one solid."""
    c = np.array(c, float)
    ring_w = 0.6 * w
    ring = G.tube(rim_r - 2, rim_r - 17, ring_w, c - np.array([0, ring_w / 2, 0]), Y)
    dw = 0.12 * rim_r + 8
    disc = G.cyl(rim_r - 10, dw, c - np.array([0, dw / 2, 0]), Y)
    holes = []
    for k in range(5):
        a = 2 * math.pi * k / 5
        hc = c + np.array([0.6 * rim_r * math.cos(a), -30.0, 0.6 * rim_r * math.sin(a)])
        holes.append(G.cyl(0.2 * rim_r, 60, hc, Y))
    hub = G.cyl(0.3 * rim_r, 90, c - np.array([0, 45, 0]), Y)
    return G.fuse(ring, G.cut(disc, *holes), hub)


def coil(p0, p1, r, wire, turns):
    """A coil spring (a helix swept with a round wire: one solid) from p0 to p1."""
    d = np.array(p1, float) - np.array(p0, float)
    pitch = (float(np.linalg.norm(d)) - 2 * wire) / turns
    return G.xform(G.sweep_round(G._helix_edge(r, wire, pitch, turns), wire), G.on_axis(p0, d))


def damper(p0, p1, r=22.0, low=0.55, start=0.40, d=X):
    """A damper as two parts: the tube with its lower eye (closed at the bottom, open at the top) and the rod that
    slides in it, up to the top mount. ``low``: the tube's length, ``start``: where the rod begins, as shares."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    L = float(np.linalg.norm(p1 - p0))
    u = (p1 - p0) / L
    tube = G.cut(G.fuse(G.cyl(r, low * L, p0, u), eye(p0, 0.9 * r, 70, d)), G.cyl(0.6 * r, low * L, p0 + u * 30, u))
    rod = G.fuse(G.cyl(0.5 * r, (1 - start) * L, p0 + u * start * L, u), G.cyl(r * 0.9, 20, p1 - u * 20, u))
    return tube, rod


def aarm(a, b, out, r_eye=20.0, w=36.0, h=18.0):
    """A-arm: two beams from the inner pivots to the outer joint, round bushes along x at the inner pivots."""
    a, b, out = (np.array(v, float) for v in (a, b, out))
    return G.fuse(G.beam(a, out, w, h), G.beam(b, out, w, h), G.sphere(26, out),
                  eye(a, r_eye, 60, X), eye(b, r_eye, 60, X))


class Collect:
    def __init__(self, name):
        self.asm = G.Asm(name)
        self.parts = {}
        self.pts = {}

    def add(self, name, shape, color):
        self.parts[name] = shape
        self.asm.add(G.Part(name, shape, color))

    def points(self, axle_name, S, side, ax):
        for k, v in ax.points.items():
            self.pts[f"{axle_name} {S} {k}"] = [round(c, 4) for c in (v[0], side * v[1], v[2])]


# ------------------------------------------------------------------------------------------------ car
def car_body():
    b = CAR.body
    front_x = 1000 * b["front"]
    rear_x = 1000 * (CAR.rear_x - b["rear"])
    half = 1000 * b["width"] / 2
    floor = 460.0               # spec floor 0.42 + 3 cm: the trailing arm's eye clears the body
    lower = G.box(rear_x, -half, floor, front_x - rear_x, 2 * half, 1000 - floor)
    cabin = G.box(-3300, -800, 1000, 3400, 1600, 1000 * b["roof"] - 1000)
    body = G.fuse(lower, cabin)
    cuts = [G.box(-3100, -740, 700, 3000, 1480, 940),                    # the open cabin …
            G.box(-3400, -640, 1060, 3600, 1280, 500),                   # … its front and rear windows
            G.box(-3000, -1000, 1060, 1250, 2000, 500), G.box(-1650, -1000, 1060, 1350, 2000, 500)]     # … the sides
    for ax in CAR.axles:
        for s in (1, -1):
            c = pt(ax.points["wheel"], s)
            y0 = 400.0 if s > 0 else -1100.0
            cuts.append(G.cyl(1000 * (ax.wheel_r + 0.12), 700, (c[0], y0, c[2]), Y))   # (room to go up and steer)
            cuts.append(G.box(c[0] - 420, y0, 0, 840, 700, 740))   # wheel well for the springs and arms
    return G.cut(body, *cuts)


WHEEL_AT, WHEEL_AXIS, WHEEL_D = (-0.78, 0.37, 1.04), (-0.8, 0.0, 0.6), 0.37     # the steering wheel (m): centre, the
#                                                     axis towards the driver, diameter


def steering_wheel():
    """Rim, three spokes, hub and a piece of the column: one solid."""
    c, a = np.array(mm(WHEEL_AT)), np.array(WHEEL_AXIS) / np.linalg.norm(WHEEL_AXIS)
    r = 1000 * WHEEL_D / 2 - 14
    e1 = np.array([0.0, 1.0, 0.0])
    e2 = np.cross(a, e1)
    ring = G.revolve([(r - 14, -10), (r + 14, -10), (r + 14, 10), (r - 14, 10)], c, a)
    spokes = [G.beam(c, c + (e1 * math.cos(t) + e2 * math.sin(t)) * r, 26, 12, up=a)
              for t in (0.0, math.pi, 1.5 * math.pi)]
    return G.fuse(ring, *spokes, G.cyl(38, 40, c - a * 20, a), G.cyl(16, 330, c - a * 330, a))


def build_car():
    C = Collect("Test car")
    C.add("Body", car_body(), (0.15, 0.3, 0.6))
    fr, rr = CAR.axles
    racks = []
    for side, S in ((1, "L"), (-1, "R")):
        for ax, A in ((fr, "Front"), (rr, "Rear")):
            C.points(A, S, side, ax)
            w = pt(ax.points["wheel"], side)
            C.add(f"{A} {S} Tyre", tyre(w, 1000 * ax.wheel_r, 1000 * ax.rim_r, 1000 * ax.tyre_w), TYRE)
            C.add(f"{A} {S} Rim", rim(w, 1000 * ax.rim_r, 1000 * ax.tyre_w), SILVER)
        p = {k: pt(v, side) for k, v in fr.points.items()}
        lo, up, wc = p["lca_out"], p["uca_out"], p["wheel"]
        stub0 = lo + (up - lo) * (wc[2] - lo[2]) / (up[2] - lo[2])
        C.add(f"Front {S} Upright", G.fuse(G.rod(lo, up, 25), G.rod(stub0, at_y(wc, wc[1] - side * 60), 28),
                                           G.beam(stub0 - DZ(60), p["tie_out"], 24, 16),
                                           G.sphere(30, lo), G.sphere(30, up)), GREY)
        C.add(f"Front {S} Lower arm", aarm(p["lca_in_f"], p["lca_in_r"], lo), BLACK)
        C.add(f"Front {S} Upper arm", aarm(p["uca_in_f"], p["uca_in_r"], up, 16, 30, 14), BLACK)
        for n, sh in zip(("tube", "rod"), damper(p["spring_low"], p["spring_top"])):
            C.add(f"Front {S} Damper {n}", sh, GREY)
        C.add(f"Front {S} Spring", coil(p["spring_low"] + DZ(40), p["spring_top"] - DZ(30), 40, 4, 8), SPRING)
        C.add(f"Front {S} Tie rod", G.fuse(G.rod(p["tie_in"], p["tie_out"], 10), G.sphere(14, p["tie_in"]),
                                           G.sphere(14, p["tie_out"])), STEEL)
        racks.append(p["tie_in"])
        q = {k: pt(v, side) for k, v in rr.points.items()}
        wc, a = q["wheel"], q["arm_pivot"]
        k1 = np.array([a[0] - 100, side * 620.0, 390.0])     # the arm runs inboard of the tyre (y < 692 mm, clear of the spring too)
        k2 = at_y(wc, side * 620.0)
        C.add(f"Rear {S} Trailing arm", G.fuse(eye(a, 25, 60), G.beam(a, k1, 40, 50), G.beam(k1, k2, 40, 50),
                                               G.sphere(25, k1), G.sphere(25, k2),
                                               G.rod(k2, at_y(wc, side * 750.0), 30),
                                               G.beam(np.array([q["spring_low"][0], side * 620.0, q["spring_low"][2]]),
                                                      q["spring_low"], 70, 20)), BLACK)   # the spring's seat
        for n, sh in zip(("tube", "rod"), damper(q["spring_low"], q["spring_top"], start=0.30, d=Y)):
            C.add(f"Rear {S} Damper {n}", sh, GREY)
        C.add(f"Rear {S} Spring", coil(q["spring_low"] + DZ(40), q["spring_top"] - DZ(30), 40, 4, 7), SPRING)
    C.add("Steering wheel", steering_wheel(), BLACK)
    C.add("Steering rack", G.cyl(20, abs(racks[0][1] - racks[1][1]) - 50, racks[1] + 25 * np.array(Y), Y), GREY)     # (its ends: a few mm of play beside the tie rods)
    return C


# ------------------------------------------------------------------------------------------------ truck
def leaf_pack(front, rear, seat, n=5, t=12.0, width=80.0):
    """Leaf spring through three points (parabola in x-z), n leaves under each other, eyes at the ends, one solid."""
    f, r, s = (np.array(v, float) for v in (front, rear, seat))
    cz = np.polyfit([f[0], s[0], r[0]], [f[2], s[2], r[2]], 2)
    leaves = []
    for k in range(n):
        if k == 0:
            xa, xb = f[0], r[0]
        else:
            frac = 1.0 - 0.17 * k
            xa, xb = s[0] + (f[0] - s[0]) * frac, s[0] + (r[0] - s[0]) * frac
        xx = np.linspace(xb, xa, 15)                       # rear -> front
        zz = np.polyval(cz, xx) - k * t
        poly = [(x, z + t / 2) for x, z in zip(xx, zz)] + [(x, z - t / 2) for x, z in zip(xx[::-1], zz[::-1])]
        leaves.append(G.polygon_prism(poly, width, G.T(0, s[1] + width / 2, 0) @ G.Rot(X, 90)))
    eyes = [G.tube(30, 16, width, np.array([x, s[1] - width / 2, np.polyval(cz, x)]), Y) for x in (f[0], r[0])]
    pack = G.fuse(*leaves, *eyes)
    holes = [G.cyl(16, width + 20, np.array([x, s[1] - width / 2 - 10, np.polyval(cz, x)]), Y) for x in (f[0], r[0])]
    return G.cut(pack, *holes)             # the leaf's flat end filled the eye: bore it out for the pin


def build_truck():
    b = TRUCK.body
    fr, rr = TRUCK.axles
    C = Collect("Test truck")
    fh, fw = 1000 * b["frame_h"], 1000 * b["frame_w"] / 2
    rail_h, tk = 150.0, 12.0
    x_front, x_rear = 1000 * b["front"], 1000 * (rr.x - b["rear"])
    shack = [(1000 * a.points["shackle_top"][0], 1000 * a.points["shackle_top"][2]) for a in (fr, rr)]
    rails = []
    for side in (1, -1):                       # C channel: web inside, flanges open outwards
        ya, yb = (fw - 40, fw + 40) if side > 0 else (-fw - 40, -fw + 40)
        wy = ya if side > 0 else yb - tk
        rail = G.fuse(G.box(x_rear, wy, fh - rail_h, x_front - x_rear, tk, rail_h),
                      G.box(x_rear, ya, fh - rail_h, x_front - x_rear, yb - ya, tk),
                      G.box(x_rear, ya, fh - tk, x_front - x_rear, yb - ya, tk))
        rails.append(G.cut(rail, *[G.cyl(16.5, 120, (x, ya - 20, z), Y) for x, z in shack]))
    cross = [G.box(x - 40, -(fw - 40), fh - rail_h, 80, 2 * (fw - 40), rail_h) for x in (1300, -1000, -3000, -6000, -7100)]
    C.add("Frame", G.fuse(*rails, *cross), (0.12, 0.12, 0.13))
    prof = [(1200, fh), (1200, 2300), (750, 3200), (-1000, 3200), (-1000, fh)]
    cab = G.polygon_prism(prof, 2400, G.T(0, 1200, 0) @ G.Rot(X, 90))
    C.add("Cab", G.cut(cab, *[G.cyl(1000 * (fr.wheel_r + 0.16), 700, (0, y0, 1000 * fr.wheel_r), Y) for y0 in (500, -1200)]),
          (0.85, 0.85, 0.88))
    bx = G.box(-1150 - 1000 * b["box_len"], -1250, fh, 1000 * b["box_len"], 2500, 1000 * b["height"] - fh)
    C.add("Box body", G.cut(bx, *[G.cyl(1000 * (rr.wheel_r + 0.15), 900, (1000 * rr.x, y0, 1000 * rr.wheel_r), Y)
                                  for y0 in (400, -1300)]), (0.9, 0.55, 0.1))

    # axles: front I-beam between the kingpins, rear tube housing with a differential bulge
    p = {k: pt(v) for k, v in fr.points.items()}
    kp = abs(p["kingpin"][1])
    L = 2 * (kp - 35)
    ibeam = G.fuse(G.box(-50, -L / 2, 440, 100, L, 20), G.box(-50, -L / 2, 580, 100, L, 20), G.box(-10, -L / 2, 460, 20, L, 120))
    pads = [G.box(-60, s * 430 - 60, 600, 120, 120, 1000 * fr.points["leaf_seat"][2] - 54 - 600) for s in (1, -1)]
    C.add("Front Axle", G.fuse(ibeam, *pads), (0.2, 0.2, 0.22))
    rp = pt(rr.points["wheel"])
    axle = G.fuse(G.tube(70, 55, 1320, (rp[0], -660, rp[2]), Y), G.sphere(220, (rp[0], 0, rp[2])))
    rpads = [G.box(rp[0] - 60, s * 430 - 60, rp[2] + 60, 120, 120, 1000 * rr.points["leaf_seat"][2] - 54 - rp[2] - 60)
             for s in (1, -1)]
    C.add("Rear Axle", G.fuse(axle, *rpads), (0.2, 0.2, 0.22))

    for side, S in ((1, "L"), (-1, "R")):
        for ax, A in ((fr, "Front"), (rr, "Rear")):
            C.points(A, S, side, ax)
            w = pt(ax.points["wheel"], side)
            off = 1000 * (ax.tyre_w / 2 + 0.02)
            if ax.twin:
                cs = [(at_y(w, w[1] - side * off), "inner"), (at_y(w, w[1] + side * off), "outer")]
            else:
                cs = [(w, "")]
            for c, io in cs:
                tag = f"{A} {S}" + (f" {io}" if io else "")
                C.add(f"{tag} Tyre", tyre(c, 1000 * ax.wheel_r, 1000 * ax.rim_r, 1000 * ax.tyre_w), TYRE)
                C.add(f"{tag} Rim", rim(c, 1000 * ax.rim_r, 1000 * ax.tyre_w), SILVER)
            q = {k: pt(v, side) for k, v in ax.points.items()}
            C.add(f"{A} {S} Leaf spring", leaf_pack(q["leaf_front"], q["leaf_rear"], q["leaf_seat"]), (0.3, 0.3, 0.3))
            lr, st = q["leaf_rear"], q["shackle_top"]
            plates = [G.beam(at_y(lr, lr[1] + d), at_y(st, st[1] + d), 30, 12, up=Y) for d in (-52, 52)]
            pin = lambda base: G.cyl(15, 116, at_y(base, base[1] - 58), Y)   # noqa: E731
            C.add(f"{A} {S} Shackle", G.fuse(*plates, pin(lr), pin(st)), STEEL)
            lf = q["leaf_front"]
            hp = [G.box(lf[0] - 50, lf[1] + s * 52 - 6, lf[2] - 30, 100, 12, 150) for s in (1, -1)]
            C.add(f"{A} {S} Spring hanger", G.fuse(*hp, pin(lf)), STEEL)
        q = {k: pt(v, side) for k, v in fr.points.items()}
        kpt = q["kingpin"]
        C.add(f"Front {S} Stub axle", G.fuse(G.cyl(35, 260, kpt - DZ(130), Z), G.rod(kpt, at_y(kpt, q["wheel"][1] - side * 50), 30),
                                             G.beam(kpt, np.array([-200.0, kpt[1] - side * 20, kpt[2]]), 30, 30)),
              (0.25, 0.25, 0.28))
    C.add("Track rod", G.rod(np.array([-200.0, -kp + 20, 485.0]), np.array([-200.0, kp - 20, 485.0]), 15), STEEL)
    return C


# ------------------------------------------------------------------------------------------------ main
def check(parts, pairs):
    """Volume of the common part of the given pairs (name fragments), mm^3; returns the overlapping ones."""
    bad = []
    for a_pat, b_pat in pairs:
        for na, sa in parts.items():
            for nb, sb in parts.items():
                if a_pat in na and b_pat in nb and na != nb:
                    try:
                        v = G.volume(G.common(sa, sb))
                    except Exception:
                        v = -1
                    if v > 1.0:
                        bad.append((na, nb, round(v)))
    return bad


CAR_PAIRS = [("Tyre", k) for k in ("Body", "arm", "Upright", "Spring", "Damper", "Tie rod", "rack", "Rim")] + \
            [("Rim", k) for k in ("arm", "Upright", "Body", "Spring", "Damper")] + [("Damper", "Spring"), ("tube", "rod"), ("Steering wheel", "Body")]
TRUCK_PAIRS = [("Tyre", k) for k in ("Frame", "Box", "Cab", "Axle", "Leaf", "Shackle", "hanger", "Stub", "Track", "Rim")] + \
              [("Rim", k) for k in ("Axle", "Stub", "Leaf", "Frame", "Track")]


BUILD = {"car": build_car, "truck": build_truck}


def main() -> int:
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "check":
        bad = check(build_car().parts, CAR_PAIRS) + check(build_truck().parts, TRUCK_PAIRS)
        for b in bad:
            print("OVERLAP", b)
        print(f"{len(bad)} overlapping pairs")
        return 1 if bad else 0
    if what not in BUILD or len(sys.argv) < 3:
        print(__doc__)
        return 2
    C = BUILD[what]()
    G.write_step(C.asm, sys.argv[2])
    print(f"{sys.argv[2]}: {G.count_parts(C.asm)} parts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
