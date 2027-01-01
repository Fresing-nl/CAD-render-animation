"""0858h · Dry, static foundation lifts. SI, degrees above deck. All catalogue values are samples.

The same steel take-off drives the drawing and the mass moments. The top flange is
inside the shell. Its underside is the flange tool's bearing face. Origin at the heel.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from . import lifting as C

STEEL = 7850.0
KINDS = {"flange": "Flange head", "internal": "Internal grip", "cradle": "Deck hinge",
         "ring": "Roller ring", "yoke": "Transition yoke", "guide": "Guide and bumper"}
RANGES = {"S": (1., 4.), "M": (3.5, 8.), "L": (7., 13.)}
# Rated payload (lateral reaction for ring and guide), own weight in t, pin above end face in m.
SAMPLES = {
    "flange": ((350, 9, .68), (1650, 56, 1.4), (3200, 107, 2.2)),
    "internal": ((300, 11, .75), (1500, 63, 1.5), (3000, 125, 2.4)),
    "cradle": ((220, 14, 0), (1100, 91, 0), (2100, 185, 0)),
    "ring": ((60, 25, 0), (200, 190, 0), (360, 330, 0)),
    "yoke": ((170, 6, 1.25), (600, 29, 2.5), (1200, 52, 4.1)),
    "guide": ((12, .45, 0), (30, 1.5, 0), (55, 3.2, 0)),
}


@dataclass(frozen=True)
class Tool:
    kind: str
    size: str
    capacity: float
    mass: float
    eye: float

    @property
    def name(self):
        return f"{KINDS[self.kind]} {self.size}"

    def fit(self, diameter):
        lo, hi = RANGES[self.size]
        if not lo <= diameter <= hi:
            raise ValueError(f"{self.name} fits {lo:g}–{hi:g} m. This diameter is {diameter:g} m.")

    def line(self):
        lo, hi = RANGES[self.size]
        eye = f"eye +{self.eye:g} m" if self.eye else "no lifting eye"
        duty = {"guide": "lateral", "ring": "lateral", "cradle": "reaction"}.get(self.kind, "payload")
        return (f"{self.name} · sample {duty} {self.capacity/1000:g} t · own {self.mass/1000:g} t · "
                f"OD {lo:g}–{hi:g} m · {eye}")


def tool(kind, size):
    if kind not in KINDS or size not in RANGES:
        raise ValueError("Choose a foundation tool and size.")
    rated, mass, eye = SAMPLES[kind][tuple(RANGES).index(size)]
    return Tool(kind, size, rated * 1000, mass * 1000, eye)


@dataclass(frozen=True)
class Pile:
    diameter: float = 6.
    wall: float = .05
    length: float = 50.
    taper: float = .5
    flange: float = .18

    def __post_init__(self):
        if not all(map(math.isfinite, vars(self).values())) or not (
                0 < self.wall < self.top * .25 and 0 <= self.taper and
                0 <= self.flange < self.length / 4 and self.length > self.diameter):
            raise ValueError("Check length, taper and flange. Leave an open bore at the small end.")

    @property
    def top(self):
        return self.diameter - self.taper

    @property
    def throat(self):
        return self.top / 2 - self.wall - (.065 * self.top if self.flange else 0)

    def radius(self, z):
        return .5 * (self.diameter - self.taper * z / self.length)

    def weight(self):
        # Annulus with radial wall t: area pi*t*(D-t), linear in axial station z.
        a = math.pi * self.wall * (self.diameter - self.wall)
        b = math.pi * self.wall * (self.top - self.wall)
        shell = (a+b) * self.length / 2
        moment = (a+2*b) * self.length**2 / 6
        # Integrate the extra annulus (quadratic area) and first moment exactly by Simpson.
        for u, w in ((0, 1), (.5, 4), (1, 1)):
            z = self.length - self.flange * u
            v = math.pi * ((self.radius(z)-self.wall)**2 - self.throat**2) * self.flange*w/6
            shell += v
            moment += v*z
        return STEEL * shell, moment / shell


@dataclass(frozen=True)
class Steel:
    """Straight hollow member between face centres. Rails and rungs use the same cut list."""
    name: str
    a: tuple
    b: tuple
    radius: float
    wall: float

    def weight(self):
        area = math.pi * self.wall * (2*self.radius - self.wall)
        return STEEL * area * math.dist(self.a, self.b), tuple((x+y)/2 for x, y in zip(self.a, self.b))


def transition(p):
    """Tube, flange rings, platform plate, knees, handrails, ladder flights and landing."""
    d = p.top
    r, h = d/2, d*2.7
    f = max(.025*d, p.flange)
    parts = []

    def add(name, a, b, rad, t):
        parts.append(Steel(name, tuple(a), tuple(b), rad, t))

    def band(name, z, height, outer, inner):
        add(name, (0, 0, z), (0, 0, z+height), outer, outer-inner)

    wall = min(p.wall, d*.009)
    band("Can", 0, h, r, r-wall)
    for z in (0, h-f):
        band("Flange", z, f, r-wall, r-wall-.065*d)
    level = h - .48*d
    deck = r+.24*d
    band("Platform", level-.016, .016, deck, r)
    band("Toe board", level, .14, deck, deck-.005*d)
    for z in (level+.55, level+1.1):
        band("Rail", z, .038, deck, deck-.008)
    for i in range(24):
        a = (i+.5)*math.tau/24
        x, y = math.cos(a), math.sin(a)
        add("Post", ((deck-.02)*x, (deck-.02)*y, level),
            ((deck-.02)*x, (deck-.02)*y, level+1.1), .022, .004)
        if i % 2:
            add("Knee", (r*x, r*y, level-.24*d), ((deck-.055)*x, (deck-.055)*y, level-.016), .016*d, .003*d)
    for side in (-1, 1):
        y = side*.12*d
        add("Landing", (deck, y, .12*d), (deck, y, level-.016), .027*d, .003*d)
        for z in (.18*d, level*.52, level-.12*d):
            add("Stay", (math.sqrt(r*r-y*y), y, z), (deck, y, z), .018*d, .003*d)
    for x, lo, hi in ((deck-.06*d, .12*d, level), (r+.06*d, level, h)):
        half = min(.24, .085*d)
        for y in (-half, half):
            add("Ladder", (x, y, lo), (x, y, hi), .026, .005)
            for z in (lo+.08, hi-.08):
                add("Stay", (math.sqrt(r*r-y*y), y, z), (x, y, z), .016, .004)
        for i in range(1, math.ceil((hi-lo)/.3)):
            z = lo+i*(hi-lo)/math.ceil((hi-lo)/.3)
            add("Rung", (x, -half, z), (x, half, z), .014, .014)
    return parts


def tp_weight(p):
    weights = [part.weight() for part in transition(p)]
    mass = sum(m for m, _ in weights)
    return mass, tuple(sum(m*c[i] for m, c in weights)/mass for i in range(3))


def reaction(pile, gear, angle, *, inverted=False, cog=None):
    if inverted or gear.kind not in ("flange", "internal") or gear.eye <= 0:
        raise ValueError("Fit a lifting head with its eye facing away from the pile.")
    if gear.kind == "flange" and not pile.flange:
        raise ValueError("The flange head needs a flange. Use the internal grip on a plain end.")
    gear.fit(pile.top)
    mass, centre = pile.weight()
    if cog is not None:
        centre = cog
    if not 0 < centre < pile.length:
        raise ValueError("The centre of gravity must lie between the heel and head of the pile.")
    # Tool mass acts at its sample axial CoG. The bail above the pin stays plumb.
    return C.upending([(mass, centre), (gear.mass, pile.length + .35*gear.eye)],
                      pile.length + gear.eye, angle, off_hinge=angle == 90)


def kit(pile, gear):
    if gear.kind == "yoke":
        gear.fit(pile.top)
        return [gear]
    reaction(pile, gear, 0)
    result = [gear]
    for kind in ("cradle", "ring", "guide"):
        other = tool(kind, gear.size)
        other.fit(pile.diameter)
        if kind != "cradle":
            other.fit(pile.top)
        result.append(other)
    return result


def sheet(pile, gear, angle, *, tandem=False, afloat=False):
    p = pile
    tools = kit(p, gear)
    lines = ["Foundation lift · SAMPLE · dry static loads · planning aid",
             *(g.line() for g in tools),
             "Eye height from the end face to the load pin. Steel density 7850 kg/m³ (sample).",
             f"Heel OD {p.diameter:g} m · top OD {p.top:g} m · wall {p.wall:g} m · length {p.length:g} m",
             f"Diameter reduction {p.taper:g} m · inward flange thickness {p.flange:g} m"]
    if gear.kind == "yoke":
        mass, centre = tp_weight(p)
        can, flange = transition(p)[:2]
        lines += [f"TP tube {can.b[2]:g} m · wall {can.wall:g} m · end flanges {flange.b[2]:g} m (sample)",
                  f"Transition piece {mass:.3f} kg · CoG from foot (m) {centre[0]:.5f}, {centre[1]:.5f}, {centre[2]:.5f}",
                  f"Slide along landing axis {centre[0]*mass/(mass+gear.mass):.5f} m · suspended {mass+gear.mass:.3f} kg",
                  "C9 does not apply to a vertical set-down. Bearing and bolts not checked."]
    else:
        row = reaction(p, gear, angle)
        (mass, cg), (own, gc) = row.inputs["items"]
        lines += [f"Bail eye {p.top*.66:.4f} m vertically above the pin (sample).",
                  f"Pile {mass:.3f} kg at {cg:.6f} m · tool {own:.3f} kg at {gc:.6f} m from heel",
                  f"C9 · {angle:.12g}° above deck · vertical rope at {row.inputs['hook_s']:.6f} m from heel",
                  "Hook = 9.80665 × sum(kg × station) / pin station. Hinge = weight less hook.",
                  "Upright or free, hook takes all. Dry load before touchdown.",
                  f"Hook {row.value:.3f} N · hinge {row.details['hinge']:.3f} N",
                  f"Whole suspended load {mass+own:.3f} kg"]
    lines += ["OVER sample payload" if mass > gear.capacity else "Sample payload only. Tool strength not checked.",
              "Hinge structure not checked · gripper not checked · water on pile not checked · ovalisation not checked",
              "C1 crane use, C2–C4 rigging, C10 line pull and clearance need the crane plan. Not checked here.",
              "C5–C7 depend on the machine and support. Dynamics and load transfer not checked.",
              ("C8 and C11–C16 need the sea and winch checks. Not checked here." if afloat else
               "C8 and C11–C16 do not apply on land.")]
    if tandem:
        force = (mass+gear.mass)*9.80665 if gear.kind == "yoke" else row.value
        lines += [f"Two hooks · centred equaliser included in head mass · ideal vertical load {force/2:.3f} N each",
                  "Actual share and skew not checked."]
    return "\n".join(lines)


def ramp(x, a, b):
    t = min(1., max(0., (x-a)/(b-a)))
    return t*t*(3-2*t)


@dataclass(frozen=True)
class Move:
    pile: Pile
    gear: Tool
    depth: float = 25.       # metres below the working deck
    reach: float = 12.       # outboard offset from heel axis

    def __post_init__(self):
        kit(self.pile, self.gear)
        if not .1 <= self.depth < self.pile.length - self.pile.diameter*.5:
            raise ValueError("Keep the top of the pile above the gripper at the seabed.")
        if not self.pile.diameter * 1.65 <= self.reach < 1000:
            raise ValueError("Leave at least 1.65 pile diameters from hinge to ring.")

    @property
    def tp(self):
        return self.gear.kind == "yoke"

    def pose(self, x):
        """Heel xyz and rotation about +Y. x is the lead motion slider (percent)."""
        d = self.pile.diameter
        if self.tp:
            return (d*1.6*(1-ramp(x, 12, 57)), self.reach,
                    self.pile.length-self.depth+d*(1-ramp(x, 57, 100)), 0.)
        return (0., self.reach*ramp(x, 53, 68),
                d*(.72+.65*ramp(x, 44, 53))-(1.37*d+self.depth)*ramp(x, 76, 100),
                math.pi/2*(1-ramp(x, 5, 44)))

    @property
    def slide(self):
        if not self.tp:
            return 0.
        mass, centre = tp_weight(self.pile)
        return centre[0]*mass/(mass+self.gear.mass)

    def hook(self, x, slide=0.):
        a, b, z, tilt = self.pose(x)
        if self.tp:
            return (a-.2*self.pile.top+(slide+.2*self.pile.top)*ramp(x, 0, 12), b, z+self.pile.top*2.7+self.gear.eye)
        arm = self.pile.length + self.gear.eye
        return (a+arm*math.sin(tilt), b, z+arm*math.cos(tilt)+self.pile.top*.66)


def hook_path(crane, targets, kg):
    """Continue the crane's hook solutions across the move, keeping every joint inside its stops.

    Picking a shortest boom independently at every sample can switch elbows abruptly.
    Interpolate sparse reach solutions, then project onto the requested hook points with
    a bounded least squares step in the crane frame. Check each answer with forward kinematics.
    """
    import numpy as np
    rig = crane.rig
    names = [name for role, name in rig.role.items()
             if role in ("slew", "luff", "second", "tele", "hoist") and name in crane.start]
    if not names:
        raise ValueError(f"{crane.key} has no moving hook for this lift.")
    sample = np.arange(len(targets))
    knots = list(range(0, len(targets), 20))
    if knots[-1] != sample[-1]:
        knots.append(sample[-1])
    points = np.array([crane.to_model(t) for t in targets])
    current = crane.start
    values = []
    for i in knots:
        current = crane.hook_to(targets[i], current, kg)
        values.append([current[k] for k in names])
    q = np.stack([np.interp(sample, knots, col) for col in np.array(values).T], axis=1)
    lo, hi = np.array([rig.solve_range(k) for k in names]).T
    # Degree and mm columns scaled to similar changes of hook position.
    scale = np.array([5. if rig.by[k]["kind"] == "ROTATE" else 1000. for k in names])

    def hooks(a):
        return rig.hook({**crane.start, **dict(zip(names, a.T))})

    for _ in range(24):
        here = hooks(q)
        live = np.linalg.norm(points-here, axis=1) > .05
        if not live.any():
            break
        v, error = q[live], (points-here)[live]
        columns = [(hooks(v+step)-here[live]) * 10000 for step in np.diag(scale/10000)]
        jac = np.stack(columns, axis=-1)
        # Freeze a column at a stop and let the remaining joints take the residual.
        for _ in names:
            dq = (np.linalg.pinv(jac) @ error[..., None])[..., 0] * scale
            freeze = ((v <= lo+1e-7) & (dq < 0)) | ((v >= hi-1e-7) & (dq > 0))
            if not freeze.any():
                break
            jac *= (~freeze)[:, None, :]
        q[live] = np.clip(v+np.clip(dq, -scale, scale), lo, hi)
    for i in np.flatnonzero(np.linalg.norm(points-hooks(q), axis=1) > .1):
        exact = crane.hook_to(targets[i], {**crane.start, **dict(zip(names, q[i]))}, kg)
        q[i] = [exact[k] for k in names]
    if (not np.isfinite(q).all() or np.max(np.linalg.norm(points-hooks(q), axis=1)) > 1.
            or (np.abs(np.diff(q, axis=0)) > 2*scale).any()):
        raise ValueError(f"{crane.key} cannot follow this path continuously. Move the hinge or the crane.")
    return dict(zip(names, q.T))
