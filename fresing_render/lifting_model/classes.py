"""The crane classes of the Lifting lane (task 0191): parameters, the layout in the model's frame, the joints and the
forward kinematics of the hook – plain Python, no OpenCascade, no Blender.

Model frame (every kind): STEP in mm, Z up, the ground at z = 0, the slew axis is the z axis, the boom points along +x
in the CAD pose (y across). Joint values are 0 in the CAD pose; degrees and mm, as the render-kit sheet writes them
(``site/render_kit/projects.py``). A joint that ``rides_on`` another moves with it (its axis is carried); a joint that
``follows`` another takes ``ratio`` x that joint's value – the app's own rules (4 Motion > Joints).

The numbers are invented, in the range of public brochures for each size class (study 0180 section 2), never one
maker's. Masses in t; the makers work out where each mass group's centre of gravity is from its solids.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

KINDS = {"AT": "mobile_crane", "CC": "crawler_crane", "KB": "knuckle_boom_crane"}
KIND_WORDS = {"AT": "mobile telescopic crane (all-terrain)", "CC": "crawler lattice-boom crane",
              "KB": "knuckle-boom crane (truck-mounted loader crane)"}
UP = (0.0, 0.0, 1.0)
DOWN = (0.0, 0.0, -1.0)
LUFF_AXIS = (0.0, -1.0, 0.0)     # about -y: a positive angle raises a boom that points along +x


# ---------------------------------------------------------------------------------------------------------------------
# Parameter sets

@dataclass(frozen=True)
class Mobile:
    """Mobile telescopic crane (all-terrain): carrier on axles, 4 outriggers, slewing superstructure, box boom of N
    sections (section 1 = base), luff cylinder, hook block on the hoist rope."""
    name: str
    rated: float                  # t at the shortest radius (the class number)
    axles: int
    wheel_r: float                # mm
    width: float                  # carrier width, mm
    sections: int                 # boom sections, base included
    L0: float                     # boom retracted: luff pin -> head sheave centre along the boom, mm
    Lmax: float                   # boom fully out, mm
    boom_w: float                 # base section outside width x height, mm
    boom_h: float
    wall: float                   # box wall, mm
    gap: float                    # gap between nested sections, mm
    spread: tuple                 # outrigger spreads across (pad centre to pad centre), mm: (full, middle, narrow)
    span_x: float                 # front -> rear outrigger pads, mm
    counterweights: tuple         # t, the chart steps; the model carries the largest
    cw_x: float                   # mm behind the slew axis: the counterweight's centre
    mass_carrier: float           # t, with the outriggers
    mass_upper: float             # t, superstructure without counterweight and boom
    mass_boom: float              # t, every section + head
    hook_mass: float              # t
    hook_falls: int
    line_pull: float              # t per fall (the hoist's max line pull)
    block_h: float                # hook block height (top of its sheaves -> hook saddle), mm
    luff_max: float = 82.0        # deg
    wind_max: float = 9.8         # m/s, the charts' wind speed (3 s gust at the boom head)
    pad: float | None = None      # mm, an outrigger pad's side (task 0533; None = the class rule, ``mobile_pad``)
    kind: str = "AT"


@dataclass(frozen=True)
class Crawler:
    """Crawler lattice-boom crane: two tracks (links + shoes), carbody, slewing upper works with counterweight and
    gantry, lattice boom luffed by pendants (drawn as two pendant bars that slide), optional luffing jib."""
    name: str
    rated: float
    boom_cad: float               # model's main boom: foot pin -> head sheave centre, mm
    boom_lengths: tuple           # main boom lengths of the charts, m
    boom_w: float                 # lattice section (square), chord centre to chord centre, mm
    jib_cad: float = 0.0          # model's luffing jib, mm (0 = none)
    jib_lengths: tuple = ()       # m, jib charts (with the boom at jib_boom)
    jib_boom: float = 0.0         # m, main boom of the jib charts (= boom_cad / 1000)
    pitch: float = 250.0          # track link pitch, mm
    teeth: int = 12               # sprocket teeth
    run_links: int = 30           # links on the ground run
    shoe_w: float = 1000.0        # mm
    gauge: float = 6000.0         # track centre to track centre, mm
    counterweights: tuple = ()    # t (largest in the model)
    cw_x: float = 6000.0          # mm behind the slew axis
    mass_lower: float = 0.0       # t, carbody + tracks
    mass_upper: float = 0.0       # t, without counterweight
    mass_boom: float = 0.0        # t, the model's boom
    mass_jib: float = 0.0
    hook_mass: float = 0.0
    hook_falls: int = 6
    line_pull: float = 12.0
    block_h: float = 1800.0
    luff_cad: float = 60.0        # deg: the boom's angle in the CAD pose
    luff_min: float = 30.0
    luff_max: float = 84.0
    jib_angle: float = -20.0      # deg: the jib against the boom's line in the CAD pose
    wind_max: float = 9.8
    kind: str = "CC"


@dataclass(frozen=True)
class Knuckle:
    """Knuckle-boom (loader) crane on a truck: column (slew), main boom + cylinder, outer boom + cylinder at the
    knuckle, hydraulic extensions, 4 stabilisers, a small winch and hook."""
    name: str
    moment: float                 # t·m, the class number (gross lifting moment)
    axles: int
    wheel_r: float
    width: float
    main_len: float               # column pin -> knuckle pin, mm
    outer_len: float              # knuckle pin -> tip (extensions in), mm
    extensions: int
    ext_stroke: float             # mm per extension
    boom_w: float                 # main boom box width x height, mm
    boom_h: float
    spread: tuple                 # stabiliser spreads (full, narrow), mm
    mass_truck: float             # t
    mass_column: float            # t (column + base)
    mass_main: float              # t
    mass_outer: float             # t (outer boom + extensions)
    hook_mass: float
    block_h: float
    line_pull: float              # t, the winch (one fall)
    max_cap: float                # t at the shortest outreach
    main_cad: float = 20.0        # deg: main boom angle in the CAD pose
    main_range: tuple = (0.0, 75.0)
    knuckle_cad: float = -40.0    # deg: outer boom relative to the main boom (0 = in line, negative = folded down)
    knuckle_range: tuple = (-90.0, 0.0)
    wind_max: float = 12.5
    pad: float | None = None      # mm, a stabiliser pad's side (task 0533; None = the class rule, ``knuckle_pad``)
    hook_falls: int = 1           # the rope hook's falls (task 0833e); the chart's largest loads hang on the fixed hook
    kind: str = "KB"


CLASSES: dict = {}


def _add(c):
    CLASSES[c.name] = c
    return c


# The hoists (task 0833e, tasks/0833/REEVING.md): falls and line pull as real cranes of the size have them, so that the
# rope carries what the hook's plate says. From about 30 falls on the block hangs on two ropes, each from its own winch.
# Mobile: GVW AT-40 ~36 t (3 axles), AT-100 ~60 t (5), AT-250 ~72 t (6), AT-500 ~96 t (8)
_add(Mobile("AT-40", 40.0, 3, 600.0, 2550.0, 4, 10800.0, 34000.0, 600.0, 800.0, 10.0, 20.0,
            (6000.0, 4600.0, 3400.0), 7900.0, (0.0, 4.0, 8.0), 2900.0, 22.0, 6.0, 8.0, 0.45, 10, 4.5, 900.0))
_add(Mobile("AT-100", 100.0, 5, 690.0, 2750.0, 7, 12800.0, 60000.0, 850.0, 1150.0, 12.0, 25.0,
            (7600.0, 5800.0, 4200.0), 8500.0, (0.0, 15.0, 30.0), 3700.0, 33.0, 10.0, 17.0, 1.0, 14, 8.5, 1400.0))
_add(Mobile("AT-250", 250.0, 6, 690.0, 3000.0, 7, 15200.0, 70000.0, 1050.0, 1450.0, 14.0, 30.0,
            (8800.0, 6600.0, 4800.0), 10800.0, (0.0, 40.0, 80.0), 4400.0, 40.0, 12.0, 20.0, 3.5, 26, 12.5, 2000.0))
_add(Mobile("AT-500", 500.0, 8, 690.0, 3000.0, 8, 16500.0, 84000.0, 1250.0, 1700.0, 16.0, 30.0,
            (10000.0, 7600.0, 5400.0), 11000.0, (0.0, 80.0, 165.0), 5100.0, 52.0, 16.0, 28.0, 9.0, 52, 12.5, 2600.0))

# Crawler: base machine (no counterweight) CC-100 ~ 75 t, CC-300 ~ 160 t, CC-750 ~ 330 t, CC-1600 ~ 650 t
_add(Crawler("CC-100", 100.0, 36000.0, (18, 24, 30, 36, 42, 48, 54, 60), 1500.0, pitch=200.0, teeth=12, run_links=28,
             shoe_w=800.0, gauge=4300.0, counterweights=(20.0, 38.0), cw_x=4600.0, mass_lower=36.0, mass_upper=26.0,
             mass_boom=11.0, hook_mass=1.3, hook_falls=10, line_pull=12.0, block_h=1500.0))
_add(Crawler("CC-300", 300.0, 54000.0, (24, 30, 36, 42, 48, 54, 60, 72, 84), 2100.0, pitch=250.0, teeth=12,
             run_links=30, shoe_w=1000.0, gauge=5900.0, counterweights=(60.0, 100.0), cw_x=6200.0, mass_lower=78.0,
             mass_upper=52.0, mass_boom=28.0, hook_mass=4.5, hook_falls=22, line_pull=17.5, block_h=2100.0))
_add(Crawler("CC-750", 750.0, 72000.0, (36, 48, 60, 72, 84, 96, 108, 120), 2800.0, jib_cad=42000.0,
             jib_lengths=(30, 42, 54), jib_boom=72.0, pitch=300.0, teeth=12, run_links=31, shoe_w=1200.0,
             gauge=7300.0, counterweights=(160.0, 240.0), cw_x=7800.0, mass_lower=165.0, mass_upper=110.0,
             mass_boom=70.0, mass_jib=24.0, hook_mass=14.0, hook_falls=52, line_pull=19.0, block_h=2800.0))
_add(Crawler("CC-1600", 1600.0, 96000.0, (48, 60, 72, 84, 96, 108, 120, 132, 144), 3600.0, jib_cad=54000.0,
             jib_lengths=(42, 54, 66), jib_boom=96.0, pitch=350.0, teeth=12, run_links=32, shoe_w=1500.0,
             gauge=9100.0, counterweights=(360.0, 520.0), cw_x=9800.0, mass_lower=330.0, mass_upper=220.0,
             mass_boom=150.0, mass_jib=48.0, hook_mass=44.0, hook_falls=52, line_pull=40.0, block_h=3400.0))

# Knuckle-boom: truck + crane; outreach with every extension out ~10.5 / 16 / 21 / 26 m
_add(Knuckle("KB-20", 20.0, 2, 520.0, 2500.0, 3300.0, 2600.0, 3, 1550.0, 260.0, 340.0, (5200.0, 2600.0), 9.5,
             0.7, 0.6, 0.9, 0.05, 450.0, 1.2, 8.0, hook_falls=2))
_add(Knuckle("KB-50", 50.0, 3, 540.0, 2550.0, 4300.0, 3400.0, 5, 1700.0, 340.0, 440.0, (6400.0, 3200.0), 15.0,
             1.4, 1.3, 2.2, 0.1, 600.0, 2.0, 16.0, hook_falls=2))
_add(Knuckle("KB-100", 100.0, 4, 540.0, 2550.0, 5300.0, 4200.0, 6, 1950.0, 420.0, 540.0, (8600.0, 4300.0), 26.0,
             2.6, 2.4, 4.2, 0.25, 750.0, 3.5, 30.0, hook_falls=4))
_add(Knuckle("KB-200", 200.0, 4, 560.0, 2550.0, 6300.0, 5000.0, 7, 2250.0, 520.0, 680.0, (10200.0, 5100.0), 32.0,
             4.4, 4.2, 7.6, 0.4, 900.0, 5.0, 52.0, hook_falls=4))


def kind_of(name: str) -> str:
    return CLASSES[name].kind


# How an all-terrain crane steers (task 0847b): all axles steer; on the road the front ones by the wheel, the rear ones held straight at
# speed; 85 km/h. The published cranes behind it, with links: tasks/0847/CRANE-SOURCES.md.
# Not published, chosen here: the wheel's largest angle, the crab angle, the speed on site.
STEER_MOST, CRAB_MOST = 38.0, 20.0             # degrees
ROAD_TOP, SITE_TOP, BACKWARDS = 85.0, 20.0, 7.0      # km/h


def steering(L) -> dict:
    """How a mobile crane's carrier steers, from its layout: ``axles`` (mm along x, front to back), ``wheelbase`` (mm, first
    to last), ``road`` = how many axles from the front steer on the road (the group before the largest gap), ``site`` = all."""
    xs = sorted((float(x) for x in L.pts["axles"]), reverse=True)
    gaps = [a - b for a, b in zip(xs, xs[1:])]
    return {"axles": xs, "wheelbase": xs[0] - xs[-1], "road": gaps.index(max(gaps)) + 1, "site": len(xs),
            "most": STEER_MOST, "crab": CRAB_MOST}


def names(kind: str | None = None) -> list[str]:
    return [n for n, c in CLASSES.items() if kind is None or c.kind == kind]


# ---------------------------------------------------------------------------------------------------------------------
# Geometry helpers (mm)

def rot(axis, deg: float) -> np.ndarray:
    """3 x 3 rotation about a unit axis (right hand)."""
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def M4(R=None, t=(0.0, 0.0, 0.0)) -> np.ndarray:
    M = np.eye(4)
    if R is not None:
        M[:3, :3] = R
    M[:3, 3] = t
    return M


def about(point, axis, deg: float) -> np.ndarray:
    """4 x 4: a turn of ``deg`` about the line through ``point`` along ``axis``."""
    p = np.asarray(point, float)
    R = rot(axis, deg)
    return M4(R, p - R @ p)


def along(axis, dist: float) -> np.ndarray:
    a = np.asarray(axis, float)
    return M4(None, a / np.linalg.norm(a) * dist)


def boom_dir(deg: float) -> np.ndarray:
    """A boom's direction in the x-z plane at an angle above horizontal."""
    t = math.radians(deg)
    return np.array([math.cos(t), 0.0, math.sin(t)])


def boom_up(deg: float) -> np.ndarray:
    """Square to ``boom_dir`` in the x-z plane, pointing up."""
    t = math.radians(deg)
    return np.array([-math.sin(t), 0.0, math.cos(t)])


def fit_cylinder(pivot, barrel_pin, rod_pin, angles, axis=LUFF_AXIS, rod_r=100.0, barrel_r=140.0) -> dict:
    """Pin-to-pin length of a cylinder whose rod pin turns about ``pivot`` with a joint (``angles`` = the joint's range
    relative to the CAD pose, deg) while its barrel pin stays; the barrel and rod lengths that keep the rod in the barrel
    over the whole range (an overlap of 2 barrel radii at full stroke, the rod's end clear of the barrel's eye when
    closed). Raises ValueError when no cylinder fits (the range is too large for the pins)."""
    pv, b, r = (np.asarray(v, float) for v in (pivot, barrel_pin, rod_pin))
    ds = []
    for a in np.linspace(angles[0], angles[1], 61):
        q = (about(pv, axis, a) @ np.r_[r, 1.0])[:3]
        ds.append(float(np.linalg.norm(q - b)))
    dmin, dmax = min(ds), max(ds)
    eye, cap, overlap, gap = 1.5 * rod_r, 1.5 * barrel_r, 2.0 * barrel_r, 0.25 * rod_r
    barrel_len = dmin - eye - gap                   # from the barrel pin to its gland (clear of the rod's eye)
    rod_len = (dmax - dmin) + eye + gap + overlap   # from the rod pin into the barrel: overlap left at full stroke
    if dmin - rod_len < cap:
        raise ValueError(f"no cylinder fits: {dmin:.0f} … {dmax:.0f} mm pin to pin (ratio {dmax / dmin:.2f})")
    return {"dmin": dmin, "dmax": dmax, "cad": float(np.linalg.norm(r - b)), "rod_len": rod_len,
            "barrel_len": barrel_len, "rod_r": rod_r, "barrel_r": barrel_r, "stroke": dmax - dmin}


# ---------------------------------------------------------------------------------------------------------------------
# The hoist rope's sizes (task 0833e)

ROPE_SAFETY = 4.5             # a running rope's breaking force / the winch's line pull (EN 13000 / ISO 4308-1 M5)
ROPE_KN_MM2 = 0.86            # kN of breaking force per mm² of d² (a compacted rotation-resistant rope)
ONE_ROPE = 30                 # a block with more falls than this hangs on two ropes
PITCH = 2.2                   # rope diameters from sheave to sheave
DEAD = 3.0                    # rope diameters from the last sheave to the rope's fixed end


def rope_d(line_pull: float) -> float:
    """The hoist rope's diameter (mm, even) for a winch's line pull (t)."""
    return 2.0 * math.ceil(math.sqrt(ROPE_SAFETY * float(line_pull) * 9.80665 / ROPE_KN_MM2) / 2.0)


def ropes_of(falls: int) -> int:
    """On how many ropes a block with that many falls hangs: two need a multiple of 4 (each rope ends on the head)."""
    return 2 if int(falls) > ONE_ROPE and int(falls) % 4 == 0 else 1


def rope_middle(sheave_r: float) -> float:
    """The rope's middle round a sheave of that outside radius."""
    return sheave_r - 1.2 * max(6.0, 0.06 * sheave_r)


def standard_hoist(c) -> bool:
    """The twelve built-in layouts have room for the M5 roller set. Keep bespoke layouts unchanged."""
    return c == CLASSES.get(c.name)


def pitch_radius(d):
    from ..core.flex_kinds import rope_min_radius
    return rope_min_radius(d)


def head_sheave_r(c, largest: float) -> float:
    """A head sheave's radius (mm): about 10 rope diameters, as real ones, at most ``largest`` (what the boom's head has
    room for; a loader crane's stand on the boom's end: no such limit) and never less than half of it."""
    d = rope_d(c.line_pull)
    if standard_hoist(c):
        # Invert rope_middle, including the minimum groove on the smallest loader.
        r = pitch_radius(d)
        return max(r + 7.2, r / (1 - 1.2 * .06))
    if c.kind == "KB":
        return 10.0 * d
    return min(largest, max(10.5 * d, 0.5 * largest))


def heads_of(c) -> int:
    """How many head sheaves ONE of the crane's ropes runs over."""
    return 1 + (max(int(c.hook_falls), 1) // ropes_of(c.hook_falls) - 1) // 2


def mobile_guyed(c) -> bool:
    """A large mobile crane carries guy masts on its boom (``mobile_carrier.look``)."""
    return c.rated > 350.0


def stack_half(c) -> float:
    """Half the width of the head's sheaves with the rope's fixed ends beside them (mm)."""
    d, n, k = rope_d(c.line_pull), max(int(c.hook_falls), 1), ropes_of(c.hook_falls)
    heads = k * (1 + (n // k - 1) // 2)
    return (heads - 1) / 2 * PITCH * d + (DEAD * d if n % 2 == 0 else 0.0)


def fall_line(R: float, a: float, deg: float) -> float:
    """How far above the pin - sheave line (square to the boom, towards its upper side) the falls on the boom's side hang
    ``a`` mm behind the head sheaves, the boom at ``deg``: they leave the sheaves at R behind the axle, plumb."""
    t = math.radians(deg)
    return (R - a * math.cos(t)) / math.sin(t)


def steel_back(R: float, under: float, clear: float, luff_max: float) -> float:
    """How far behind the head sheaves the boom's steel may begin when its underside lies ``under`` mm above the pin -
    sheave line (negative: below it): so that the falls pass in front of it with ``clear`` mm between, at every boom
    angle up to ``luff_max``."""
    out = 0.0
    for k in range(1, 41):
        t = math.radians(min(luff_max, 89.0) * k / 40.0)
        out = max(out, (R - (under - clear) * math.sin(t)) / math.cos(t))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Layouts: every point the makers, the rig and the kinematics share (mm, CAD pose)

@dataclass
class Layout:
    c: object
    pts: dict = field(default_factory=dict)        # named points / numbers
    joints: list = field(default_factory=list)     # the sheet's joints (render-kit form)
    cylinders: list = field(default_factory=list)  # {"name", "barrel", "rod", "barrel_pin", "rod_pin", fit}
    hook_asm: str = "HOOK BLOCK.ASM"
    hook_point: tuple = (0.0, 0.0, 0.0)            # CAD pose: the hook's saddle (where the sling goes)
    poses: list = field(default_factory=list)

    def joint(self, name: str) -> dict:
        return next(j for j in self.joints if j["name"] == name)


def _j(name, kind, parts, point, direction, limits=None, rides_on=None, follows=None, ratio=None, **extra):
    d = {"name": name, "kind": kind, "parts": list(parts), "point": [round(float(v), 4) for v in point],
         "direction": [round(float(v), 6) for v in direction], "rides_on": rides_on,
         "limits": None if limits is None else [round(float(limits[0]), 4), round(float(limits[1]), 4)]}
    if follows:
        d["follows"], d["ratio"] = follows, float(ratio)
    d.update(extra)
    return d


BOX_GAP = 12.0          # an outrigger beam's play in its box, mm (common.outrigger_set)


def box_half(beam_w: float) -> float:
    """Half the length (along x) of a pair's outrigger box (both beams side by side, a wall each end)."""
    return beam_w + 2 * BOX_GAP + 0.08 * beam_w


def box_clear(beam_w: float, pad_r: float) -> float:
    """How far from an outrigger box's middle (along x) a tyre must end: the box and the jack pads on the beams stay
    clear of the wheels (task 0214, bug hunt 0209 row 17: a beam ran 47 mm through a tyre)."""
    return max(box_half(beam_w), 0.5 * beam_w + pad_r) + 80.0


def mobile_pad(c) -> float:
    """An outrigger pad's side, mm: the crane's own (task 0533, Make a crane's Pad size) or the class rule."""
    own = getattr(c, "pad", None)
    return float(own) if own else (600.0 if c.rated <= 100 else 800.0)


def knuckle_pad(c) -> float:
    own = getattr(c, "pad", None)
    return float(own) if own else 400.0


def mobile_pad_r(c) -> float:
    own = getattr(c, "pad", None)
    return float(own) / 2.0 if own else (300.0 if c.rated <= 100 else 400.0)


def knuckle_pad_r(c) -> float:
    own = getattr(c, "pad", None)
    return float(own) / 2.0 if own else (200.0 if c.moment <= 50 else 260.0)


def _axle_xs(front: float, out_x, n: int, r: float, clear: float = 420.0) -> list:
    """Axle positions: the front half from the front back, the rear half from just ahead of the rear outrigger box
    forward, 2r + 270 apart; a tyre never nearer than ``clear`` to an outrigger box's middle."""
    step = 2 * r + 270.0
    nf = (n + 1) // 2
    xs = [front - 1.6 * r - 700.0 - k * step for k in range(nf)]
    xs += [out_x[1] + r + clear + k * step for k in range(n - nf)]
    xs = sorted(xs)
    for x in xs:
        for k in out_x:
            if abs(x - k) < r + clear - 1e-6:
                raise ValueError(f"axle at {x:.0f} too close to the outrigger box at {k:.0f}")
    for x0, x1 in zip(xs, xs[1:]):
        if x1 - x0 < 2 * r + 150.0:
            raise ValueError(f"axles at {x0:.0f} and {x1:.0f} overlap")
    return xs


KB_FRONT_GAP = 150.0   # mm between a knuckle-boom truck's cab front and its front stabiliser box (task 0349)
SLEW_IN = 0.30       # the rear outriggers stand at least this share of the front-to-rear pad distance behind the slew
                     # axis (task 0349)
STAGES = 2           # outrigger / stabiliser beams: two stages, each moving half the stroke


def _outrigger_joints(J, part, lead, word, leg_part, leg_lead, leg_word, out_x, beam_w, beam_z, pad_in, out_ext,
                      pad_z0):
    """Four two-stage beams and their jacks: the front-left beam's first stage leads (``lead``), every other stage
    follows it with ratio 1 along its own outward direction; the front-left jack leads its three."""
    stroke = out_ext / STAGES
    for fr in ("F", "R"):
        for side in ("L", "R"):
            x = (out_x[0] if fr == "F" else out_x[1]) + (0.5 if side == "L" else -0.5) * beam_w
            yd = 1.0 if side == "L" else -1.0
            first = fr == "F" and side == "L"
            name = lead if first else f"{word} {fr}{side}"
            J.append(_j(name, "SLIDE", [f"{part} BEAM {fr}{side}.ASM"], (x, 0, beam_z), (0, yd, 0), (0.0, stroke),
                        **({} if first else {"follows": lead, "ratio": 1.0})))
            J.append(_j(f"{word} {fr}{side} 2", "SLIDE", [f"{part} BEAM {fr}{side} 2.ASM"], (x, 0, beam_z),
                        (0, yd, 0), (0.0, stroke), rides_on=name, follows=lead, ratio=1.0))
            jn = leg_lead if first else f"{leg_word} {fr}{side}"
            J.append(_j(jn, "SLIDE", [f"{leg_part} {fr}{side}.ASM"], (x, yd * pad_in, beam_z), DOWN, (0.0, pad_z0),
                        rides_on=f"{word} {fr}{side} 2", **({} if first else {"follows": leg_lead, "ratio": 1.0})))


OVERLAP = 0.14      # what a telescopic section keeps of itself in the one below, fully out


def foot_outline(c) -> np.ndarray:
    """The rear end of a mobile crane's base section, side view: (along the boom, above the pin line) mm, closely spaced
    points – what swings over the winch when the boom goes up."""
    h = c.boom_h
    pts = np.array([(0.05 * h, -0.19 * h), (-0.20 * h, 0.0), (-0.20 * h, 0.35 * h), (0.25 * h, h), (0.9 * h, h)])
    return np.concatenate([np.linspace(a, b, 12) for a, b in zip(pts, pts[1:])])


def mobile_layout(c: Mobile) -> Layout:
    L = Layout(c)
    p = L.pts
    deck = 2 * c.wheel_r + 140.0                       # chassis top
    cab_top = deck + 1650.0
    zp = cab_top + c.boom_h / 2 + 140.0                # luff pin: the boom rests just above the carrier cab
    xp = -0.075 * c.L0                                 # luff pin behind the slew axis
    turn_top = deck + 260.0
    n = c.sections
    s = (c.Lmax - c.L0) / (n - 1)                      # stroke of every telescopic section
    rs = 0.34 * (c.boom_h - 2 * (n - 1) * (c.wall + c.gap))     # head sheave radius (fits the tip section)
    sheave = np.array([xp + c.L0, 0.0, zp])
    d0 = rs + 700.0 + c.block_h                        # sheave centre -> hook saddle at hoist 0
    block_w = 0.5 * c.boom_w + 250.0
    front = sheave[0] - block_w / 2 - 450.0            # the hook block hangs in front of the bumper
    # task 0349: the outrigger boxes at the carrier's ends – the front pair right behind the front axles, the rear
    # pair span_x behind it – so the carrier's own centre of gravity (between its axles) and the slew axis both lie
    # inside the outrigger base (they were symmetric round the slew axis, the carrier's CoG 4.2 m forward of AT-40's
    # front pads: 0348's C5 said "outside the outriggers" at 96 % of the chart).
    clear = box_clear(0.16 * c.width + 60.0, mobile_pad_r(c))
    step = 2 * c.wheel_r + 270.0
    nf = (c.axles + 1) // 2
    x_front = front - 1.6 * c.wheel_r - 700.0 - (nf - 1) * step - c.wheel_r - clear
    out_x = (x_front, x_front - c.span_x)             # front / rear outrigger boxes
    if x_front < SLEW_IN * c.span_x:
        raise ValueError(f"{c.name}: the front axles push the front outriggers to {x_front / 1000.0:.2f} m from the "
                         "slew axis")
    if out_x[1] > -SLEW_IN * c.span_x:
        raise ValueError(f"{c.name}: the rear outriggers stand {-out_x[1] / 1000.0:.2f} m behind the slew axis")
    rear = min(-c.cw_x - 900.0, out_x[1] - 750.0)
    axles = _axle_xs(front, out_x, c.axles, c.wheel_r, clear)
    pad_in = c.width / 2 + 180.0                       # pad centre across, outriggers in
    out_ext = c.spread[0] / 2 - pad_in
    if out_ext <= 300:
        raise ValueError(f"{c.name}: outrigger stroke {out_ext:.0f} mm")
    pad_z0 = 0.62 * c.wheel_r                          # pad underside above the ground, jacks up
    beam_z = deck - 420.0
    # task 0833e: the boom's box lies with its underside on the line luff pin - head sheaves (its middle was on it): the
    # falls pass in front of the steel however steep the boom stands. Every joint, the hook and the charts stay.
    zb = zp + c.boom_h / 2
    rh = head_sheave_r(c, rs)
    d, R = rope_d(c.line_pull), rope_middle(rh)
    p.update(deck=deck, cab_top=cab_top, xp=xp, zp=zp, zb=zb, turn_top=turn_top, stroke=s, sheave=sheave.tolist(),
             sheave_r=rs, head_sheave_r=rh, head_r=R, d0=d0, block_w=block_w, front=front, rear=rear, axles=axles, out_x=out_x, pad_in=pad_in,
             out_ext=out_ext, pad_z0=pad_z0, beam_z=beam_z, beam_w=0.16 * c.width + 60.0)
    # the boom: section k (1 = base) – outside size, its span along the boom (a = 0 at the luff pin); each mouth as far
    # back as the falls at the steepest angle want it
    q = c.wall + c.gap
    secs = []
    back = 0.0
    for k in range(n, 0, -1):
        under = (k - 1) * q if k == n else (k - 2) * q if k > 1 else -22.0       # with its collar or stiffening ring
        need = steel_back(R, under, d / 2 + 20.0, c.luff_max)
        back = max(need, R + 1.6 * d + 12.0) + 30.0 if k == n else max(need, back + 45.0)
        rear_k = -0.20 * c.boom_h if k == 1 else 290.0 + (k - 2) * 25.0
        secs.insert(0, {"k": k, "w": c.boom_w - 2 * (k - 1) * q, "h": c.boom_h - 2 * (k - 1) * q, "a0": rear_k,
                        "a1": c.L0 - back})
    # a made crane with few long sections: what a section must keep in the one below comes first – its mouth stays as far in
    # front as that wants; fully in and at its steepest the boom then stands closer to the falls (none of the 12)
    ahead = 0.0
    for sct in secs[1:-1]:
        want = max(sct["a0"] + s / (1.0 - OVERLAP), ahead)
        if want > sct["a1"]:
            sct["a1"] = min(want, max(sct["a1"], secs[-1]["a1"] - 25.0 * (n - sct["k"])))
        ahead = sct["a1"] + 25.0
    p["sections"] = secs
    # the hoist winch behind the boom's foot, low on the superstructure; moved back where the base section's rear end
    # would swing into it while the boom luffs (task 0204: found by the clash check of a made crane's own motion)
    frame_top = turn_top + 300.0
    wr = 0.22 * c.boom_h + 120.0
    l_cw = 0.45 * c.cw_x + 600.0
    wx = (-c.cw_x + l_cw / 2 + xp) / 2
    wz = frame_top + wr + 60.0
    from .equipment import full_drum                   # (it reads this module)
    ropes = ropes_of(c.hook_falls)
    w_all = c.boom_w + 20.0
    w_one = w_all if ropes == 1 else (w_all - 100.0) / 2       # two winches on one shaft: two flanges between them
    full = full_drum(d, wr, w_one, c.hook_falls // ropes, zp + c.Lmax - d0 + 3000.0)
    pin = np.array([xp, zp])
    foot = foot_outline(c)
    room = -c.cw_x + l_cw / 2 + 40.0

    def place(full):
        """(x, z, does it stand free there) of a winch whose full drum has this radius."""
        z = max(wz, turn_top + 60.0 + full)            # the full drum lies in the frame's well

        def free(x):
            for t in np.radians(np.linspace(0.0, c.luff_max, 24)):
                turned = pin + foot @ np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]])
                if np.min(np.hypot(turned[:, 0] - x, turned[:, 1] - z)) < full + 60.0:
                    return False
            return True
        x = wx
        while not free(x):
            x -= 20.0
            if x - full < room:
                break
        return x, z, x - wr >= room and free(x)
    # a made crane of extreme numbers: no room for the whole rope on the drum – the winch still stands there, for as much
    # rope as fits
    for share in (1.0, 0.75, 0.5, 0.25, 0.0):
        x, z, ok = place(wr + share * (full - wr))
        if ok:
            wx, wz, full = x, z, wr + share * (full - wr)
            break
    else:
        raise ValueError(f"{c.name}: no room for the hoist winch between the counterweight and the boom's foot")
    p["winch"] = (wx, wz, wr)
    p.update(winch_full=full, winch_w=w_one, winch_side=0.0 if ropes == 1 else (w_one + 100.0) / 2)
    for sct in secs[1:]:
        over = sct["a1"] - sct["a0"] - s
        if over < (OVERLAP - 0.02) * (sct["a1"] - sct["a0"]):
            raise ValueError(f"{c.name}: section {sct['k']} keeps only {over:.0f} mm in the one below at full stroke")
    # the luff cylinder: barrel pin low on the superstructure, rod pin under the base section
    a_q = 0.40 * c.L0
    rod_pin = np.array([xp + a_q, 0.0, zp - 200.0])
    barrel_pin = np.array([xp + 0.07 * c.L0, 0.0, turn_top + 600.0])
    rr = 0.07 * c.boom_w + 40.0
    fit = fit_cylinder((xp, 0, zp), barrel_pin, rod_pin, (0.0, c.luff_max), rod_r=rr, barrel_r=1.45 * rr)
    L.cylinders.append({"name": "Luff cylinder", "barrel": ["LUFF CYLINDER BARREL"], "rod": ["LUFF CYLINDER ROD"],
                        "barrel_pin": {"point": barrel_pin.tolist(), "axis": [0.0, 1.0, 0.0],
                                       "carrier": "SUPERSTRUCTURE.ASM"},
                        "rod_pin": {"point": rod_pin.tolist(), "axis": [0.0, 1.0, 0.0], "carrier": "BOOM BASE.ASM"},
                        "fit": fit})
    hmax = zp + c.Lmax - d0 + 3000.0
    # joints
    J = L.joints
    J.append(_j("Slew", "ROTATE", ["SUPERSTRUCTURE.ASM"], (0, 0, turn_top), UP, (-180.0, 180.0)))
    J.append(_j("Luff", "ROTATE", ["BOOM BASE.ASM"], (xp, 0, zp), LUFF_AXIS, (0.0, c.luff_max), rides_on="Slew"))
    J.append(_j("Telescope", "SLIDE", ["BOOM SECTION 2.ASM"], (xp, 0, zp), (1, 0, 0), (0.0, s), rides_on="Luff"))
    for k in range(3, n + 1):
        J.append(_j(f"Telescope {k}", "SLIDE", [f"BOOM SECTION {k}.ASM"], (xp, 0, zp), (1, 0, 0), (0.0, s),
                    rides_on="Telescope" if k == 3 else f"Telescope {k - 1}", follows="Telescope", ratio=1.0))
    tip = "Telescope" if n == 2 else f"Telescope {n}"
    J.append(_j("Hook swing", "ROTATE", ["HOOK SWING.ASM"], sheave, LUFF_AXIS, None, rides_on=tip, follows="Luff",
                ratio=-1.0))
    J.append(_j("Hoist", "SLIDE", ["HOOK BLOCK.ASM"], sheave, DOWN, (0.0, hmax), rides_on="Hook swing"))
    _outrigger_joints(J, "OUTRIGGER", "Outriggers", "Outrigger", "JACK", "Jacks", "Jack", out_x, p["beam_w"],
                      beam_z, pad_in, out_ext, pad_z0)
    L.hook_point = (float(sheave[0]), 0.0, float(sheave[2] - d0))
    p["hmax"] = hmax
    # the rope's rollers (task 0833e): at the base section's rear and mouth, over the boom's top and what lies on it, and
    # on the head, from where the rope comes down in front of the tip section to the lead sheave
    rg = pitch_radius(d) if standard_hoist(c) else 4.0 * d
    top = zp + c.boom_h
    up = 2.0 * rg + d + 25.0
    if mobile_guyed(c):                                # (over the guy masts' winch)
        up = max(up, 100.0 + 0.26 * c.boom_w + 0.5 * d + 45.0)
    first = -(heads_of(c) - 1) / 2 * PITCH * d if ropes == 1 else 0.5 * PITCH * d
    drop = zp + c.boom_h - (n - 1) * q + max(2.0 * q + d / 2 + 30.0, 1.2 * rg)       # the rope's height over the head
    al = math.radians(8.0)
    x_t = sheave[0] + (R - rg - (drop - rg - zp) * math.sin(al)) / math.cos(al)
    # small sheaves on a slim boom: in front of the head's back plate all the same
    x_t = max(x_t, min(xp + secs[-1]["a1"] + 30.0 + rg + 0.75 * d + 4.0, sheave[0] + R - rg))
    if standard_hoist(c):
        # The larger rim passes above the back plate. Leave a slight descent even at full extension.
        drop = top + 2 * rg + d + 8.0
        up += 50.0
        # Both wheels have the same pitch radius. Aim the common tangent
        # past the cross bar at 30 degrees, allowing for the rope skin.
        guard = max(12., .055 * rh)
        angle = math.radians(30) - math.acos((R + guard + d / 2 + 5.) / (rh + 48.))
        x_t = sheave[0] - (drop - rg - zp) * math.tan(max(angle, math.radians(1)))
    p["rollers"] = [
        {"name": "boom foot", "joint": "Luff", "at": (xp + 0.10 * c.boom_h, top + up - rg), "r": rg, "y": first},
        {"name": "boom mouth", "joint": "Luff", "at": (xp + secs[0]["a1"] - 95.0, top + up - rg), "r": rg, "y": first},
        {"name": "boom head", "joint": tip, "at": (x_t, drop - rg), "r": rg, "y": first}]
    p["head_joint"] = tip
    # named poses (render-kit form: joints not named stay 0)
    tele_half = round(s / 2, 1)
    L.poses = [
        {"name": "Travel", "values": {}},
        {"name": "Set up", "values": {"Outriggers": out_ext / STAGES, "Jacks": pad_z0}},
        {"name": "Working", "values": {"Outriggers": out_ext / STAGES, "Jacks": pad_z0, "Luff": 60.0, "Telescope": tele_half,
                                       "Hoist": round(0.35 * hmax, 1)}},
        {"name": "Long reach", "values": {"Outriggers": out_ext / STAGES, "Jacks": pad_z0, "Luff": 35.0, "Telescope": s,
                                          "Slew": 90.0, "Hoist": round(0.25 * hmax, 1)}},
    ]
    return L


def crawler_track(c: Crawler) -> dict:
    """The track's loop (local x-z, track centre y = 0): pin centres one pitch apart, as ``demo_model.machines``."""
    R = c.pitch / (2 * math.sin(math.pi / c.teeth))
    hh = 0.32 * c.pitch                                # link plates reach this far in and out of the pin line
    shoe_t = 0.22 * c.pitch + 20.0                     # shoe plate + grouser under the link
    z_pin = hh + shoe_t                                # bottom run's pin line (shoes on the ground)
    zs = z_pin + R                                     # sprocket centres
    a = c.run_links * c.pitch / 2
    pins = [(-a + k * c.pitch, zs - R) for k in range(c.run_links)]          # ground run, towards +x
    step = 2 * math.pi / c.teeth
    for k in range(c.teeth // 2):                                            # round the front idler, upwards
        t = -math.pi / 2 + k * step
        pins.append((a + R * math.cos(t), zs + R * math.sin(t)))
    pins += [(a - k * c.pitch, zs + R) for k in range(c.run_links)]          # top run, back
    for k in range(c.teeth // 2):                                            # round the rear sprocket, down
        t = math.pi / 2 + k * step
        pins.append((-a + R * math.cos(t), zs + R * math.sin(t)))
    return {"R": R, "hh": hh, "shoe_t": shoe_t, "z_pin": z_pin, "zs": zs, "a": a, "pins": pins,
            "contact": c.run_links * c.pitch}


LATTICE_BASE, LATTICE_HEAD, LATTICE_END = 2.6, 2.3, 0.95      # widths: a boom's base and head section, where its head piece begins


def lattice_lean(W: float, length: float, R: float, clear: float, lo: float, hi: float, neck: bool) -> tuple:
    """(offset mm, lean rad) of a lattice boom behind the line foot pin - head sheaves, so that the falls hang ``clear`` mm
    in front of its front chords between the boom angles ``lo`` and ``hi`` (deg). A boom leans a degree or two; a jib that
    may stand upright (``neck``) starts beside its foot pin and leans one degree."""
    deg = np.radians(np.linspace(max(lo, 5.0), min(hi, 89.4), 60))
    x = np.linspace(LATTICE_BASE * W, length - 0.67 * W, 80)
    a = length - x
    full, slim = 0.545 * W, 0.325 * W                  # half the lattice with its chords: whole, at the head piece
    half = np.clip(slim + (full - slim) * (a / W - LATTICE_END) / LATTICE_HEAD, slim, full)
    need = np.max((R - np.outer(np.cos(deg), a)) / np.sin(deg)[:, None], axis=0) + clear + half
    if not neck:
        return 0.0, math.atan(max(0.0, float(np.max(need / x))))
    lean = math.radians(1.0)
    return max(0.0, float(np.max(need - x * math.tan(lean)))), lean


def crawler_layout(c: Crawler) -> Layout:
    L = Layout(c)
    p = L.pts
    tr = crawler_track(c)
    top = tr["zs"] + tr["R"] + tr["hh"] + 80.0         # carbody top: over the tracks' top run
    turn_top = top + 0.06 * c.boom_w + 260.0
    xp = 0.42 * c.boom_w + 500.0
    zp = turn_top + 0.45 * c.boom_w + 400.0
    W = c.boom_w
    rs = 0.30 * W
    p.update(track=tr, top=top, turn_top=turn_top, xp=xp, zp=zp, sheave_r=rs)
    th0 = c.luff_cad
    u, n_up = boom_dir(th0), boom_up(th0)
    pv = np.array([xp, 0.0, zp])
    head = pv + c.boom_cad * u
    p["boom_head"] = head.tolist()
    jib = c.jib_cad > 0
    d = rope_d(c.line_pull)
    rh = head_sheave_r(c, rs * (0.55 if jib else 1.0))
    R = rope_middle(rh)
    ropes = ropes_of(c.hook_falls)
    p.update(head_sheave_r=rh, head_r=R)
    # task 0833e: the lattice stands a little behind the line foot pin - head sheaves, the falls hang free in front of it
    # Preserve the lattice and its pendant pin coordinates. The extra pitch radius
    # uses part of the 30 mm clearance already built into these four booms.
    datum = rope_middle(10.5 * d) if standard_hoist(c) else R
    lean = 0.0 if jib else lattice_lean(W, c.boom_cad, datum, d / 2 + 30.0, c.luff_min, c.luff_max, False)[1]
    p["boom_lean"] = lean
    ul, nl = boom_dir(th0 + math.degrees(lean)), boom_up(th0 + math.degrees(lean))
    J = L.joints
    J.append(_j("Travel", "SLIDE", ["CRANE.ASM"], (0, 0, 0), (1, 0, 0), (-30000.0, 30000.0)))
    J.append(_j("Slew", "ROTATE", ["UPPER WORKS.ASM"], (0, 0, turn_top), UP, (-180.0, 180.0), rides_on="Travel"))
    J.append(_j("Luff", "ROTATE", ["LATTICE BOOM.ASM"], pv, LUFF_AXIS, (c.luff_min - th0, c.luff_max - th0),
                rides_on="Slew"))
    # gantry top (the pendants' upper pins) and the boom tip lugs (their lower pins)
    gantry = np.array([-0.55 * c.cw_x, 0.0, zp + 0.9 * W + 2600.0])
    tip_lug = pv + (c.boom_cad - 0.75 * W) * ul + (0.5 * W + 0.06 * W + 150.0) * nl
    p.update(gantry=gantry.tolist(), tip_lug=tip_lug.tolist())
    pend_y = 0.5 * W + 0.1 * W + 140.0
    pr = max(40.0, 0.025 * W)
    for side, y in (("L", pend_y), ("R", -pend_y)):
        b, r = gantry + (0, y, 0), tip_lug + (0, y, 0)
        fit = fit_cylinder(pv, b, r, (c.luff_min - th0, c.luff_max - th0), rod_r=pr, barrel_r=1.5 * pr)
        L.cylinders.append({"name": f"Boom pendant {side}", "barrel": [f"BOOM PENDANT BAR {side}"],
                            "rod": [f"BOOM PENDANT ROD {side}"],
                            "barrel_pin": {"point": b.tolist(), "axis": [0.0, 1.0, 0.0], "carrier": "UPPER WORKS.ASM"},
                            "rod_pin": {"point": r.tolist(), "axis": [0.0, 1.0, 0.0], "carrier": "LATTICE BOOM.ASM"},
                            "fit": fit})
    if c.jib_cad > 0:
        Wj = 0.55 * W
        jp = head - 0.42 * W * n_up                    # jib foot pin under the boom head
        ju = boom_dir(th0 + c.jib_angle)
        jib_tip = jp + c.jib_cad * ju
        rsj = 0.30 * Wj
        p.update(jib_pin=jp.tolist(), jib_tip=jib_tip.tolist(), jib_w=Wj, jib_sheave_r=rsj)
        jib_rng = (-55.0 - c.jib_angle, 5.0 - c.jib_angle)      # jib from 55° below the boom's line to 5° above it
        J.append(_j("Jib", "ROTATE", ["LUFFING JIB.ASM"], jp, LUFF_AXIS, jib_rng, rides_on="Luff"))
        strut = head + (0.9 * W + 0.12 * c.jib_cad) * n_up - 0.6 * W * u          # the jib strut's top (on the boom)
        off, jl = lattice_lean(Wj, c.jib_cad, datum, d / 2 + 30.0, 5.0, c.luff_max + 5.0, True)
        jul, jnl = boom_dir(th0 + c.jib_angle + math.degrees(jl)), boom_up(th0 + c.jib_angle + math.degrees(jl))
        jlug = jp + (c.jib_cad - 0.75 * Wj) * jul + (off + 0.5 * Wj + 120.0) * jnl
        p.update(strut=strut.tolist(), jib_lug=jlug.tolist(), jib_offset=off, jib_lean=jl)
        jy = 0.5 * Wj + 0.1 * Wj + 120.0
        for side, y in (("L", jy), ("R", -jy)):
            b, r = strut + (0, y, 0), jlug + (0, y, 0)
            fit = fit_cylinder(jp, b, r, jib_rng, rod_r=0.8 * pr, barrel_r=1.2 * pr)
            L.cylinders.append({"name": f"Jib pendant {side}", "barrel": [f"JIB PENDANT BAR {side}"],
                                "rod": [f"JIB PENDANT ROD {side}"],
                                "barrel_pin": {"point": b.tolist(), "axis": [0.0, 1.0, 0.0],
                                               "carrier": "LATTICE BOOM.ASM"},
                                "rod_pin": {"point": r.tolist(), "axis": [0.0, 1.0, 0.0],
                                            "carrier": "LUFFING JIB.ASM"},
                                "fit": fit})
        sheave = jib_tip
        rs = rsj
        J.append(_j("Hook swing", "ROTATE", ["HOOK SWING.ASM"], sheave, LUFF_AXIS, None, rides_on="Jib",
                    follows="Luff", ratio=-1.0))
        J.append(_j("Hook swing 2", "ROTATE", ["HOOK SWING 2.ASM"], sheave, LUFF_AXIS, None, rides_on="Hook swing",
                    follows="Jib", ratio=-1.0))
        last = "Hook swing 2"
        reach = c.boom_cad + c.jib_cad
    else:
        sheave = head
        J.append(_j("Hook swing", "ROTATE", ["HOOK SWING.ASM"], sheave, LUFF_AXIS, None, rides_on="Luff",
                    follows="Luff", ratio=-1.0))
        last = "Hook swing"
        reach = c.boom_cad
    d0 = rs + 1200.0 + c.block_h
    hmax = zp + reach - d0 + 3000.0
    J.append(_j("Hoist", "SLIDE", ["HOOK BLOCK.ASM"], sheave, DOWN, (0.0, hmax), rides_on=last))
    p.update(sheave=sheave.tolist(), hook_sheave_r=rs, d0=d0, hmax=hmax)
    # the hoist winch behind the boom's foot (two side by side for two ropes): high enough for all its rope
    from .equipment import full_drum                   # (it reads this module)
    wr = 0.22 * W
    w_one = 0.9 * W if ropes == 1 else (0.9 * W - 100.0) / 2
    full = full_drum(d, wr, w_one, c.hook_falls // ropes, hmax)
    p.update(winch=(xp - 1.3 * W - wr, turn_top + max(wr + 300.0, full), wr), winch_full=full, winch_w=w_one,
             winch_side=0.0 if ropes == 1 else (w_one + 100.0) / 2)
    # the rope's rollers (task 0833e): over the boom's upper side, over the jib's strut foot, down in front of the head
    rg = pitch_radius(d) if standard_hoist(c) else 4.0 * d
    first = -(heads_of(c) - 1) / 2 * PITCH * d if ropes == 1 else 0.5 * PITCH * d
    over = 0.545 * W + max(0.06 * W + 0.5 * d + 30.0, 2.0 * rg + d + 20.0)       # the rope above the boom's middle
    # On a crawler the line rises more steeply after the foot. Run under
    # the keeper there, with the bottom tangent just over the lattice.
    foot_r = -rg if standard_hoist(c) else rg
    rows = [("boom foot", "Luff", pv + (LATTICE_BASE * W + 0.12 * W) * ul + (over - foot_r - (0.22 * W if standard_hoist(c) else 0)) * nl)]
    if jib:
        rows.append(("boom head", "Luff", pv + (c.boom_cad - 0.30 * W) * u + (over - rg + (0.11 * W if standard_hoist(c) else 0)) * n_up))
        lift = off + 0.545 * Wj + max(0.06 * Wj + 0.5 * d + 30.0, 2.0 * rg + d + 20.0)              # (a jib hanging down)
        rows.append(("jib foot", "Jib", jp + (LATTICE_BASE * Wj + 0.12 * Wj) * jul + (lift - foot_r - (0.28 * Wj if standard_hoist(c) else 0)) * jnl))
        high, un, nn, jn_, w = off + c.jib_cad * math.sin(jl) + 0.5 * Wj + 120.0, jul, jnl, "Jib", Wj
    else:
        high, un, nn, jn_, w = c.boom_cad * math.sin(lean) + 0.56 * W + 150.0, ul, nl, "Luff", W
    rows.append(("hook head", jn_, sheave - (0.81 if jib and standard_hoist(c) else 0.72) * w * un + (high + rg + 0.8 * d + 30.0) * nn))       # on the head's top beam
    p["rollers"] = [{"name": nm, "joint": j, "at": (float(q[0]), float(q[2])), "r": rg, "y": first} for nm, j, q in rows]
    if standard_hoist(c):
        for roller in p["rollers"]:
            roller["under"] = roller["name"].endswith("foot")
    p["head_joint"] = jn_
    L.hook_point = (float(sheave[0]), 0.0, float(sheave[2] - d0))
    L.poses = [{"name": "Working", "values": {"Hoist": round(0.4 * hmax, 1)}},
               {"name": "Steep", "values": {"Luff": c.luff_max - th0 - 4.0, "Hoist": round(0.6 * hmax, 1)}},
               {"name": "Long reach", "values": {"Luff": c.luff_min - th0 + 5.0, "Slew": -60.0,
                                                 "Hoist": round(0.3 * hmax, 1), "Travel": 4000.0}}]
    if c.jib_cad > 0:
        L.poses[1]["values"]["Jib"] = 15.0
        L.poses[2]["values"]["Jib"] = -20.0
    return L


def fixed_hook_mass(c: Knuckle) -> float:
    """The loader crane's hook without rope, on the boom's end (t)."""
    return round(0.012 * c.max_cap ** 0.9, 3)


def extension_sizes(c: Knuckle) -> dict:
    """The outer boom's telescope: how much smaller section k is all round (``d``), its walls, the extension cylinders that
    lie on top of it (``rb``: a barrel's radius; ``top``: how high they and their brackets reach over the box) (mm)."""
    wall, ewall, gap = 0.05 * c.boom_w, max(6.0, 0.025 * c.boom_w), 10.0
    d = [0.0]
    for k in range(1, c.extensions + 1):
        d.append(d[-1] + (wall if k == 1 else ewall) + gap)
    rb = max(18.0, 0.10 * c.boom_w)
    rows = (c.extensions + 1) // 2
    return {"d": d, "wall": wall, "ewall": ewall, "gap": gap, "rb": rb, "top": 14.0 + 2 * rb + (rows - 1) * (2 * rb + 12.0) + 4.0}


def extension_fronts(c: Knuckle, R: float, d: float) -> list:
    """How far behind the tip's sheaves the outer boom (0) and every extension end, so that the falls hang free in front of
    them however steep the boom stands (task 0833e; the box's underside lies on the line knuckle pin - tip)."""
    s = extension_sizes(c)
    steep = max(5.0, c.main_range[1] + c.knuckle_range[1])
    out, back = [], 0.0
    for k in range(c.extensions, -1, -1):
        under = s["d"][k - 1] - 2.0 if k else -10.0    # with its collar
        need = steel_back(R, under, d / 2 + 15.0, steep)
        back = max(need, R + 1.6 * d + 10.0) if k == c.extensions else max(need, back + 30.0)
        if k == c.extensions and standard_hoist(c):
            back = max(back, 3.8 * R + 25.0)
        out.insert(0, back)
    return out


def knuckle_layout(c: Knuckle) -> Layout:
    L = Layout(c)
    p = L.pts
    deck = 2 * c.wheel_r + 280.0                       # truck frame top
    col_top = deck + 1350.0 + 0.6 * c.boom_h
    p1 = np.array([0.0, 0.0, col_top])                 # main boom pin (on the column's top, over the slew axis)
    a0, k0 = c.main_cad, c.knuckle_cad
    um, nm = boom_dir(a0), boom_up(a0)
    p2 = p1 + c.main_len * um                          # knuckle pin
    uo, no = boom_dir(a0 + k0), boom_up(a0 + k0)
    tip = p2 + c.outer_len * uo                        # the outer boom's tip (extensions in): the hook sheave
    rs = 0.30 * (c.boom_h - 2 * (c.extensions + 1) * 22.0)
    d0 = rs + 450.0 + c.block_h
    p.update(deck=deck, col_top=col_top, p1=p1.tolist(), p2=p2.tolist(), tip=tip.tolist(), sheave_r=rs, d0=d0)
    J = L.joints
    J.append(_j("Slew", "ROTATE", ["COLUMN.ASM"], (0, 0, deck + 300.0), UP, (-200.0, 200.0)))
    J.append(_j("Main boom", "ROTATE", ["MAIN BOOM.ASM"], p1, LUFF_AXIS,
                (c.main_range[0] - a0, c.main_range[1] - a0), rides_on="Slew"))
    J.append(_j("Knuckle", "ROTATE", ["OUTER BOOM.ASM"], p2, LUFF_AXIS,
                (c.knuckle_range[0] - k0, c.knuckle_range[1] - k0), rides_on="Main boom"))
    J.append(_j("Extension", "SLIDE", ["EXTENSION 1.ASM"], p2, uo, (0.0, c.ext_stroke), rides_on="Knuckle"))
    for k in range(2, c.extensions + 1):
        J.append(_j(f"Extension {k}", "SLIDE", [f"EXTENSION {k}.ASM"], p2, uo, (0.0, c.ext_stroke),
                    rides_on="Extension" if k == 2 else f"Extension {k - 1}", follows="Extension", ratio=1.0))
    last_ext = "Extension" if c.extensions == 1 else f"Extension {c.extensions}"
    J.append(_j("Hook swing", "ROTATE", ["HOOK SWING.ASM"], tip, LUFF_AXIS, None, rides_on=last_ext,
                follows="Main boom", ratio=-1.0))
    J.append(_j("Hook swing 2", "ROTATE", ["HOOK SWING 2.ASM"], tip, LUFF_AXIS, None, rides_on="Hook swing",
                follows="Knuckle", ratio=-1.0))
    hmax = 0.75 * (col_top + c.main_len + c.outer_len + c.extensions * c.ext_stroke)
    J.append(_j("Hoist", "SLIDE", ["HOOK BLOCK.ASM"], tip, DOWN, (0.0, hmax), rides_on="Hook swing 2"))
    # task 0833e: the outer boom's box lies with its underside on the line knuckle pin - tip, its rope winch on top of it (as
    # real loader cranes have it), over the extension cylinders; one roller on the tip leads the rope down to the sheave
    d = rope_d(c.line_pull)
    rh = head_sheave_r(c, 0.0)
    R = rope_middle(rh)
    ext = extension_sizes(c)
    back = extension_fronts(c, R, d)
    from .equipment import full_drum                   # (it reads this module)
    wr, w_one = 9.0 * d, 0.5 * c.boom_w
    full = full_drum(d, wr, w_one, c.hook_falls, hmax)
    a_w = min(0.95 * c.boom_h, 0.40 * (c.outer_len - back[0])) + 80.0 + full
    at = p2 + a_w * uo + (c.boom_h + ext["top"] + full + 25.0) * no
    rg = pitch_radius(d) if standard_hoist(c) else 4.0 * d
    z_t = c.boom_h + ext["top"] + d / 2 + 25.0
    at_t = tip - (back[-1] - 30.0 - rg - d) * uo + (z_t - rg) * no
    first = -(heads_of(c) - 1) / 2 * PITCH * d
    p.update(head_sheave_r=rh, head_r=R, ext_back=back, winch=(float(at[0]), float(at[2]), wr), winch_joint="Knuckle",
             winch_full=full, winch_w=w_one, winch_side=0.0, head_joint=last_ext,
             rollers=[{"name": "boom tip", "joint": last_ext, "at": (float(at_t[0]), float(at_t[2])), "r": rg, "y": first}])
    if standard_hoist(c):
        # The outer arm can point straight down. A second, lower return roller
        # brings the lead in from behind the sheave even in that folded pose.
        upper = tip - 2.45 * R * uo + (z_t + 1.3 * R) * no
        lower = tip - 2.3 * R * uo + 1.96 * R * no
        p["rollers"] = [dict(name=name, joint=last_ext, at=(float(pt[0]), float(pt[2])), r=rg, y=first, under=under)
                        for name, pt, under in (("boom tip", upper, False), ("tip return", lower, True))]
    # cylinders: main (column -> under the main boom), knuckle (on top of the main boom -> the outer boom's lever)
    q1 = p1 + 0.42 * c.main_len * um - (c.boom_h / 2 + 200.0) * nm
    b1 = np.array([0.45 * c.boom_w, 0.0, deck + 600.0])
    rr = 0.16 * c.boom_w + 15.0
    fit1 = fit_cylinder(p1, b1, q1, (c.main_range[0] - a0, c.main_range[1] - a0), rod_r=rr, barrel_r=1.45 * rr)
    angles = (c.knuckle_range[0] - k0, c.knuckle_range[1] - k0)
    if c == CLASSES.get(c.name):
        # The four 90° elbows pull to lift. In the main arm's frame the eye
        # travels from (-a,a) to (a,a) over the hinge. The barrel pin is
        # level with both ends, so the perpendicular arm is at least a.
        a = 1.4 * c.boom_h
        b2 = p1 + 0.25 * c.main_len * um + a * nm
        q2 = p2 + a * (no - uo)
        # Allow the entire chart moment plus outer arm and block at full
        # reach. Size the annulus for 300 bar (30 N/mm²), not the full bore.
        reach = (c.outer_len + c.extensions * c.ext_stroke) / 1000.0
        pull = (c.moment + (c.mass_outer + c.hook_mass) * reach) * 9.80665e6 / a
        rod = 0.165 * c.boom_h
        bore = math.ceil(math.sqrt(rod**2 + pull / (30.0 * math.pi)))
        fit2 = fit_cylinder(p2, b2, q2, angles, rod_r=rod, barrel_r=1.27 * bore)
        fit2.update(bore_r=bore, pin_r=0.7 * rod, eye_w=2.1 * rod, plate=0.11 * c.boom_h)
    else:
        # Made cranes can have different proportions and fold past 90°.
        b2 = p1 + 0.40 * c.main_len * um + 1.1 * c.boom_h * nm
        q2 = p2 + 1.5 * c.boom_h * no
        fit2 = fit_cylinder(p2, b2, q2, angles, rod_r=0.85 * rr, barrel_r=1.25 * rr)
    p.update(b1=b1.tolist(), q1=q1.tolist(), b2=b2.tolist(), q2=q2.tolist(), hmax=hmax)
    L.cylinders.append({"name": "Main boom cylinder", "barrel": ["MAIN CYLINDER BARREL"], "rod": ["MAIN CYLINDER ROD"],
                        "barrel_pin": {"point": b1.tolist(), "axis": [0.0, 1.0, 0.0], "carrier": "COLUMN.ASM"},
                        "rod_pin": {"point": q1.tolist(), "axis": [0.0, 1.0, 0.0], "carrier": "MAIN BOOM.ASM"},
                        "fit": fit1})
    L.cylinders.append({"name": "Knuckle cylinder", "barrel": ["KNUCKLE CYLINDER BARREL"],
                        "rod": ["KNUCKLE CYLINDER ROD"],
                        "barrel_pin": {"point": b2.tolist(), "axis": [0.0, 1.0, 0.0], "carrier": "MAIN BOOM.ASM"},
                        "rod_pin": {"point": q2.tolist(), "axis": [0.0, 1.0, 0.0], "carrier": "OUTER BOOM.ASM"},
                        "fit": fit2})
    # stabilisers (task 0349): the front pair ahead of the cab, on the chassis' front end, the rear pair at the bed's
    # end – the slew axis and the truck's own centre of gravity inside the base (the front pair stood under the column,
    # so the base's edge ran through the slew axis: anything ahead of the column tipped it)
    rear = c.main_len * 0.25 + c.outer_len + 1500.0
    p["rear"] = rear
    beam_w = 0.08 * c.width + 60.0
    pad_in = c.width / 2 + 160.0
    out_ext = c.spread[0] / 2 - pad_in
    pad_z0 = 0.55 * c.wheel_r
    beam_z = deck - 330.0
    cab_len = 2300.0
    r = c.wheel_r
    step = 2 * r + 300.0
    # task 0214: tyres clear of the stabiliser boxes and their pads
    clear = box_clear(beam_w, knuckle_pad_r(c)) + r
    front = -cab_len - 450.0
    nf = 2 if c.axles == 4 else 1
    axles = [front + 1250.0 + k * step for k in range(nf)]
    out_x = (min(front - box_half(beam_w) - KB_FRONT_GAP, axles[0] - clear), rear - 650.0)
    p.update(out_x=out_x, pad_in=pad_in, out_ext=out_ext, pad_z0=pad_z0, beam_z=beam_z, beam_w=beam_w)
    nr = c.axles - nf
    rc = min(rear - 1500.0, out_x[1] - clear - (nr - 1) * step / 2)
    axles += [rc + (k - (nr - 1) / 2) * step for k in range(nr)]
    if axles[nf] < axles[nf - 1] + step:
        raise ValueError(f"{c.name}: the rear axles reach the front axles (load bed too short)")
    p.update(front=front, cab_len=cab_len, axles=axles)
    _outrigger_joints(J, "STABILISER", "Stabilisers", "Stabiliser", "STABILISER LEG", "Legs", "Leg", out_x,
                      p["beam_w"], beam_z, pad_in, out_ext, pad_z0)
    L.hook_point = (float(tip[0]), 0.0, float(tip[2] - d0))
    L.poses = [{"name": "Travel", "values": {}},
               {"name": "Set up", "values": {"Stabilisers": out_ext / STAGES, "Legs": pad_z0}},
               {"name": "Working", "values": {"Stabilisers": out_ext / STAGES, "Legs": pad_z0, "Main boom": 25.0,
                                              "Knuckle": 15.0, "Extension": round(0.5 * c.ext_stroke, 1),
                                              "Hoist": 1500.0}},
               {"name": "Long reach", "values": {"Stabilisers": out_ext / STAGES, "Legs": pad_z0, "Main boom": -15.0,
                                                 "Knuckle": 35.0, "Extension": c.ext_stroke, "Slew": -90.0,
                                                 "Hoist": 1000.0}}]
    return L


def layout(name_or_cls) -> Layout:
    c = CLASSES[name_or_cls] if isinstance(name_or_cls, str) else name_or_cls
    return {"AT": mobile_layout, "CC": crawler_layout, "KB": knuckle_layout}[c.kind](c)


# ---------------------------------------------------------------------------------------------------------------------
# Forward kinematics (the app's joint rules, in plain NumPy)

def joint_values(L: Layout, values: dict) -> dict:
    """Every joint's value: the given ones (deg / mm), followers ``ratio`` x their leader, the rest 0."""
    out = {}
    for j in L.joints:
        if j.get("follows"):
            out[j["name"]] = j["ratio"] * float(values.get(j["follows"], 0.0))
        else:
            out[j["name"]] = float(values.get(j["name"], 0.0))
    return out


def motions(L: Layout, values: dict) -> dict:
    """Joint name -> 4 x 4 world motion (mm) of what it moves, relative to the CAD pose."""
    vals = joint_values(L, values)
    by = {j["name"]: j for j in L.joints}
    out: dict = {}

    def m(name):
        if name in out:
            return out[name]
        j = by[name]
        base = m(j["rides_on"]) if j.get("rides_on") else np.eye(4)
        v = vals[name]
        local = about(j["point"], j["direction"], v) if j["kind"] == "ROTATE" else along(j["direction"], v)
        out[name] = base @ local
        return out[name]
    for j in L.joints:
        m(j["name"])
    return out


def moved_by(L: Layout, asm: str) -> str | None:
    """The joint whose motion carries a sub-assembly (its own joint, else the nearest one it sits in)."""
    for j in L.joints:
        if asm in j["parts"]:
            return j["name"]
    return None


def hook_point(L: Layout, values: dict) -> np.ndarray:
    """The hook's saddle in the model frame (mm) for joint values (deg / mm)."""
    M = motions(L, values)["Hoist"]
    return (M @ np.r_[np.asarray(L.hook_point, float), 1.0])[:3]


def hook_radius_height(L: Layout, values: dict) -> tuple[float, float]:
    """(radius from the slew axis, height above the ground) of the hook, m. A crawler's radius is from its slew axis
    where it stands (after Travel)."""
    p = hook_point(L, values)
    centre = motions(L, values)["Slew"] @ np.array([0.0, 0.0, 0.0, 1.0])
    return float(math.hypot(p[0] - centre[0], p[1] - centre[1]) / 1000.0), float(p[2] / 1000.0)


def boom_length(L: Layout, values: dict) -> float:
    """Mobile: pin -> head sheave (m); crawler: the model's boom; knuckle: column pin -> tip along the booms."""
    c = L.c
    v = joint_values(L, values)
    if c.kind == "AT":
        return (c.L0 + (c.sections - 1) * v["Telescope"]) / 1000.0
    if c.kind == "CC":
        return c.boom_cad / 1000.0
    return (c.main_len + c.outer_len + c.extensions * v["Extension"]) / 1000.0
