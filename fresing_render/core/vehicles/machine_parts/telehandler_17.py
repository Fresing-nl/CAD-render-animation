"""The site telehandler in its finished look (task 0891d), in the pieces of the frame: ``machine_looks/telehandler_site.py`` drew the 17 m one whole and is
still where its shapes are made; here each module takes its own. A plan that says ``look`` = LOOK (``machine_kinds/telehandlers.py``) gets them. The 12 m and
14 m machines are the same chassis with three sections: the boom, the nose and the back come in, arches, cab and lamps keep their size."""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache

import numpy as np

from .. import kit
from ..kit import Door, Model, cross, prism, solid
from ..machine_arm import Node, Put, Ram, Rig, hose
from ..machine_frame import Mount, Plan, Shape
from . import telehandler_inside as I
from ._kit import math
from .forklift_35 import named

LOOK = "telehandler_17"
WEARS = (LOOK, "tele_turning")          # the looks that have its wheels, axles and lamps
MOST = {"body": (49000, 10500, 1250), "cab": (48000, 9300, 1300), "wheel": (7500, 1650, 130), "axle": (3400, 420, 30), "outer": (11800, 2700, 200), "inner": (5200, 900, 60), "head": (8200, 2000, 90),
        "carriage": (7800, 1900, 160), "forks": (5100, 1500, 60), "leg": (5200, 1500, 110), "lamp": (1300, 330, 40), "sign": (420, 420, 0)}
FLOOR = {"close": 160, "near": 60, "light": 24}
WB, FACE, REAR, WIDE, TOP, NOSE = 2.75, 1.94, -4.325, 2.44, 2.69, 1.0                     # as drawn
BACK = .0285                            # the carriage stands this much further back than drawn: a tool's hooks reach that far
RAISED = 73.0
FRONT = 106.0                           # its carriage tips so far forward against the boom: further its links meet the head


def drawn():
    from ..machine_looks import telehandler_site
    return telehandler_site


@lru_cache(24)
def group(name: str, level: str) -> Model:
    """A group of the drawing at a level, the boom down and in, the legs up."""
    from .. import machine_kit as K
    was, K.DETAIL[0] = K.DETAIL[0], level
    try:
        with kit.at_level("light" if level == "light" else "near"), kit.flats_keep():
            m = K.MachineModel([])
            drawn().make(m, {"only": name})
            return Model([p for p in m.parts if p is not None and len(p.T)], None, m.lamps)
    finally:
        K.DETAIL[0] = was


def thin(parts: list, level: str, kind: str) -> list:
    from .. import machine_kit as K
    with kit.at_level("light" if level == "light" else "near"), kit.flats_keep():
        whole = [p for p in parts if p.name == "BOOM"]                                                  # (a box with a wall inside and out: thinned, the one comes through the other)
        parts = [p for p in parts if p.name != "BOOM"]
        return whole + K.fewer(parts, MOST[kind][("close", "near", "light").index(level)] - kit.triangles(whole), FLOOR[level])


class Fit:
    """From the drawing's places to this machine's. Along the machine the stretch between the wheels gives way, the counterweight behind the boom's pin and
    the nose before the front wheels; across, what lies outside the boom's channel; up, the panes."""
    def __init__(self, v, n=None):
        n = dict(v.n) if n is None else n
        dx, front, rear = WB - v.wheelbase, n.get("front", NOSE), n.get("back", REAR)          # (``back``: with the usual wheelbase)
        self.x = (np.array([-4.60, REAR, -3.95, -2.05, -.66, .46, .72, 2.0]), np.array([rear - .275, rear, -3.95, -2.05, -.66, .46, .72 + front - NOSE, 2.0 + front - NOSE]))
        self.x[1][:4] += dx
        k = v.width / 2 - (WIDE / 2 - 1.22) - .285
        self.y = (np.array([-1.72, -1.22, -.285, .285, 1.22, 1.72]), np.array([-.785 - k, -.285 - k, -.285, .285, .285 + k, .785 + k]))
        self.z = (np.array([0.0, 1.72, 2.48, 4.0]), np.array([0.0, 1.72, 2.48 + v.top - TOP, 4.0 + v.top - TOP]))
        self.dx = dx
        self.same = all(abs(a - b).max() < 1e-6 for a, b in (self.x, self.y, self.z))

    def at(self, P):
        P = np.atleast_2d(np.asarray(P, float))
        return np.stack([np.interp(P[:, k], *m) for k, m in enumerate((self.x, self.y, self.z))], 1)

    def one(self, p) -> tuple:
        return tuple(round(float(c), 5) for c in self.at(p)[0])

    def part(self, p):
        if self.same:
            return replace(p)
        def k(q, a):
            i = np.clip(np.searchsorted(a[0], q) - 1, 0, len(a[0]) - 2)
            return np.diff(a[1])[i] / np.diff(a[0])[i]
        N = p.N / np.stack([k(p.V[:, j], m) for j, m in enumerate((self.x, self.y, self.z))], 1)
        return replace(p, V=self.at(p.V), N=N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12))

    def model(self, parts, lamps=()) -> Model:
        return Model([self.part(p) for p in parts], None, [replace(q, at=self.one(q.at)) for q in lamps])


# --------------------------------------------------------------------------------------------- where things go
def plan(g) -> Plan:
    T, f = drawn(), Fit(g, vars(g))
    x = lambda q: f.one((q, 0, 0))[0]                                                            # noqa: E731
    y = f.one((0, T.MID, 0))[1]
    mounts = {"hood": Mount(f.one((-1.30, -.72, 1.60)), (0, 0, 1), .34), "back": Mount(f.one((REAR + .06, 0, 1.30)), (-1, 0, 0), .60), "side_l": Mount(f.one((-1.25, 1.215, .92)), (0, 1, 0), .24)}
    r = g.r1
    return Plan(x(REAR) - .095, x(NOSE), .40, 1.165, 1.62, (x(-1.42), y), (x(-.62) - x(-2.33), .92), (x(T.PIVOT[0]), 0.0, T.PIVOT[1]), .60, g.face, legs=((x(.70), x(1.0) + .13),), leg_z=T.HINGE[1], mounts=mounts, look=LOOK, carriage=1.42, link=steered_by, angle=turns_by(g.wheelbase, (g.width - g.w1) / 2),        # (with the eye for a trailer)
                solids=((x(REAR), x(NOSE), .30, .42, .95, False), (-g.wheelbase - r, r, g.width / 2, 0.0, 2 * r, False), (x(-2.33), x(-.62), g.width / 2, 1.1, g.top, False)))


def mounts(v, f=None) -> dict:
    T, f = drawn(), f or Fit(v)
    return {"roof_front": Mount(f.one((-.960, T.MID, 2.610)), (0, 0, 1), .42), "roof_rear": Mount(f.one((-2.060, T.MID, 2.645)), (0, 0, 1), .42), "post_rear": Mount(f.one((-2.15, 1.225, 1.30)), (0, 1, 0), .10)}


# --------------------------------------------------------------------------------------------- the frame, its hood, the cab
OF_DRIVE = ("EXHAUST", "SHIELD SLOT", "PRE-CLEANER", "FILLER CAP")
CAB_LAMPS = ("WORK LAMP FOOT", "WORK LAMP BOW", "BEACON", "MIRROR")
OF_FRAME = ("FUEL TANK", "SIDE BOX")


def _on_roof(p) -> bool:
    return p.name.startswith(CAB_LAMPS) or p.name.startswith(("WORK LAMP", "BOLT")) and p.V[:, 2].min() > 2.5


def body(v) -> Model:
    """The chassis plates with the tower the boom hangs in, the weight behind it, the engine beside it, mudguards, lamps."""
    level, f = v.level, Fit(v)
    rest = group("weight+rest", level)
    ps = named(group("chassis", level), but=("LEG BRACKET",)) + named(group("engine", level), but=OF_DRIVE) + named(group("wheels", level), "FENDER") + named(group("shell", level), *OF_FRAME)
    ps += [p for p in named(rest, but=("LETTERS", *OF_DRIVE)) if not _on_roof(p)] + named(group("boom", level), "RAM FOOT", "PIN", "FITTING BLOCK", "GREASE")
    # only the cab's panes give way when the machine is lower or higher: the tower and the boom's pin in it stay where the boom is; the beam with the legs is as wide as their hinges stand
    f.z = (f.z[0], f.z[0])
    f.same = all(abs(a - b).max() < 1e-6 for a, b in (f.x, f.y))
    g = Fit(v)
    g.y, g.z, g.same = (f.y[0], f.y[0]), f.z, False
    ps = thin(ps, level, "body")
    out = f.model([p for p in ps if p.name != "FRONT BEAM"], [q for q in rest.lamps if q.kind != "work" and "beacon" not in q.name])
    out.parts += g.model([p for p in ps if p.name == "FRONT BEAM"]).parts
    x = lambda q: f.one((q, 0, 0))[0]                                                            # noqa: E731
    w = f.one((0, 1.0, 0))[1]
    out.boxes = [((x(1.0) - x(-3.5), .50, .56), ((x(1.0) + x(-3.5)) / 2, 0.0, .68)), ((.82, 2 * w, .66), (x(-3.92), 0.0, 1.05)), ((1.72, .92, .94), (x(-1.28), -(w + .285) / 2 - .10, 1.10))]
    return out


SCREENS = ("WINDSCREEN", "REAR WINDOW", "QUARTER PANE", "SIDE PANE", "WIPER")


def place(v, sort="cabin", f=None, but=OF_FRAME) -> Model:
    """The cab with its seat, mirrors and door; ``canopy`` = the same without panes and door. ``f`` = where it stands, ``but`` = what of it stays away."""
    level, f = v.level, f or Fit(v)
    ps = named(group("shell", level), but=but) + named(group("inside", level)) + named(group("weight+rest", level), "MIRROR")
    ps = [replace(p, node="steer") if p.name.startswith("STEERING") else p for p in ps]
    doors, panes = {}, group("panes", level)
    if sort == "cabin":
        ps += named(panes)
        mine = [p for p in panes.parts if p.node == "door_fl"]
        at, axis = np.array([-1.672, 1.247, 1.85]), np.array([0, -.006, 1.0])
        if getattr(v, "doors", "") == "open":
            a = math.radians(95.0)
            R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
            mine = [p.moved(R, at - R @ at) for p in mine]
        ps += mine
        doors["door_fl"] = Door(f.one(at), tuple(axis.tolist()), 95.0)
    else:
        ps += named(panes, "ROOF")
    if level == "light":                                                     # a plain box for each mirror, so that it is as wide from far away
        lone = [p for p in group("weight+rest", "near").parts if p.name == "MIRROR"]
        ps = [*ps, *(kit.rbox("MIRROR", "plastic", tuple(np.ptp(p.V, axis=0)), (p.V.min(0) + p.V.max(0)) / 2, 0, 0) for p in lone)]
    out = f.model(thin(ps, level, "cab"))
    a = np.array([-.50, 0, .866])
    out.steer, out.doors = (f.one((-1.200, drawn().MID, 1.985)), tuple((a / np.linalg.norm(a)).tolist())), doors
    x0, x1, y = f.one((-2.28, 0, 0))[0], f.one((-.68, 0, 0))[0], f.one((0, .755, 0))[1]
    out.boxes = [((x1 - x0, .92, v.top - 1.15), ((x0 + x1) / 2, y, (v.top + 1.10) / 2))]
    return out


def drive(v, sort="diesel") -> Model:
    f, ps = Fit(v), []
    if sort == "diesel":
        ps = named(group("engine", v.level), *OF_DRIVE) + named(group("weight+rest", v.level), "FILLER CAP")
        return f.model(ps or [kit.tube("EXHAUST", "steel", [(-2.0, -.44, 1.60), (-2.0, -.44, 1.95)], .035, 5)])
    ps = [kit.rbox("CHARGING PLUG", "black", (.16, .030, .12), (-1.62, -1.212, .82), .014, 2 if v.near else 0)]
    if v.near:
        ps += [kit.rbox("CHARGE LAMP", "mark_green", (.06, .008, .012), (-1.62, -1.227, .862), .002, 1)]
    return f.model(ps)


def _at_level(v, fn):
    from .. import machine_kit as K
    was, K.DETAIL[0] = K.DETAIL[0], v.level
    try:
        with kit.at_level("light" if v.level == "light" else "near"), kit.flats_keep():
            return fn(drawn())
    finally:
        K.DETAIL[0] = was


def wheel(v) -> Model:
    """The lugged tyre on its deep rim, its middle at 0."""
    from .. import machine_kit as K
    T = drawn()
    ps = _at_level(v, lambda T: [p for p in T.traction_tyre() + T.rim_24() if p is not None])
    if v.level == "near":
        ps = [K.thinned(p, T.MOST[p.name] / len(p.T)) if len(p.T) > T.MOST.get(p.name, 1e9) else p for p in ps]
    if v.level == "close":
        ps = [T.lean(p) for p in ps]
    k = np.array([v.tyre_r / T.R, v.tyre_w / T.W, v.tyre_r / T.R])
    N = lambda p: (p.N / k) / np.linalg.norm(p.N / k, axis=1, keepdims=True)                     # noqa: E731
    return Model([replace(p, V=p.V * k, N=N(p), node="body") for p in thin(ps, v.level, "wheel")])


TYRES = ((.645, .41), (.575, .445))      # the site ones' and the turning ones': radius, width
TALL, ROUND = .62, .42                   # half the gap between the yoke's ears; how far they go round the upright pin: both x the axle's gauge
MOST_TURN = 42.0                         # degrees the inner wheel turns: further its tie rod would touch the rim


def hub_numbers(R, w) -> tuple:
    """(the axle's gauge its castings are drawn from, how far the turning hub goes out from the upright pin to the wheel's disc)."""
    return .155 * R, .0475 * w / drawn().W                         # (to the boss in the pocket behind the wheel's hub, in which yoke and knuckle turn)


def steered_by(ahead, y, R, w):
    """``Plan.link``: the steering cylinder on top of the axle, away from the machine's middle."""
    from .steering import Link
    r, root = hub_numbers(R, w)
    beam, c, rim = r * .88, .062 * R, .298 / drawn().R * R
    # the rim's inner edge lies .1 w further out than the tyre's side, where ``fitted`` looks for it: with the outer wheel turned it stands .018 further ahead
    return Link(round(.03 * R, 4), round(beam + c + .003, 4), round(c, 4), round(root, 4), round(r * TALL, 4), round(beam, 4), round(math.sqrt(rim * rim - (beam + c * 1.48 + .003) ** 2) + .018, 4), round(.325 * R, 4))


def turns_by(base, y, room=.870) -> dict:
    """How far each way of steering goes, so that the inner wheel turns ``MOST_TURN``: ``Plan.angle``. A machine so narrow that its wheels stand nearer to the middle than ``room`` steers less: the tyres would touch the frame."""
    k = 1 / math.tan(math.radians(MOST_TURN - 190 * max(0.0, room - y)))
    a = {s: math.floor(math.degrees(math.atan(1 / (k + y / far))) * 2) / 2 for s, far in (("front", base), ("all", base / 2))}
    return {**a, "crab": 32.0}


def axle(v) -> Model:
    """One axle, its middle at 0: a tapered tube with the gear's housing hung low, so that the steering cylinder passes over it, at each end a yoke whose ears hold the upright pins the wheel's hub turns on, its drive joint in
    between on the same line. The hub, the cylinder and its rods come from the frame (``steering.py``)."""
    R, w = min(TYRES, key=lambda q: abs(q[0] - v.r / .19))
    r, root = hub_numbers(R, w)
    y = v.track + v.wide + .13 - .4 * w                                                          # the wheel's middle
    e = y - w / 2 - .03
    if v.level == "light":
        return Model([kit.rbox("AXLE", "castiron", (.24 * R, 2 * e, .26 * R), (0, 0, 0), 0, 0)])

    def one(T):
        n, close = 24 if T.close() else 14, T.close()
        ps = [T.revolve("AXLE", "castiron", [(0, -e), (r * .80, -e), (r * .88, -e * .75), (r * .88, e * .75), (r * .80, e), (0, e)], n, "y"),
              T.revolve("AXLE HOUSING", "castiron", [(0, -r * 1.9), (r * .62, -r * 1.9), (r * .66, -r * 1.5), (r * 1.15, -r * 1.05), (r * 1.40, -r * .55), (r * 1.46, 0), (r * 1.40, r * .55), (r * 1.15, r * 1.05), (r * .66, r * 1.5), (r * .62, r * 1.9), (0, r * 1.9)], n, "x").moved(t=(0, 0, -r * .62))]
        t, o = r * TALL, r * .86
        c = [(e - .02, -r * .78), (e + .035, -o), (y + r * .5, -o), (y + r * .5, -t), (y - r * 1.02, -t), (y - r * 1.17, -t * .72), (y - r * 1.17, t * .72), (y - r * 1.02, t), (y + r * .5, t), (y + r * .5, o), (e + .035, o), (e - .02, r * .78)]
        for s in (1, -1):
            # from above each ear narrows to a round end about its pin: the wheel turns round it with a pocket in its hub
            a = np.linspace(-math.pi / 2, math.pi / 2, 13 if close else 7)
            top = [(-r * .62, e - .03), (-r * .62, y - r * .95), *((r * ROUND * math.sin(q), y + r * ROUND * math.cos(q)) for q in a), (r * .62, y - r * .95), (r * .62, e - .03)]
            ps.append(solid("AXLE YOKE", "castiron", prism(cross([(s * a, b) for a, b in c][::s]), kit.FRONT, -1, 1) ^ prism(cross([(a, s * b) for a, b in top][::-s]), kit.TOP, -1, 1), 40))
            for u in (1, -1):
                ps.append(T.tube("KINGPIN", "castiron", [(0, s * y, u * (t - .010)), (0, s * y, u * (o + r * .06))], r * .34, 16 if close else 8))
                ps += [q for f in (-1, 1) if close for q in T.bolt((f * r * .17, s * y, u * (o + r * .06)), (0, 0, u), .008, washer=False)]
            # the drive shaft's joint, its middle on the pins' line, seen between the ears; the hub's housing goes round it
            ps += [T.tube("DRIVE JOINT", "greased", [(0, s * (e - .01), 0), (0, s * (y - r * .20), 0)], r * .34, 10 if close else 6), T.revolve("DRIVE JOINT", "seal", [(0, -r * .52), (r * .42, -r * .40), (r * .58, 0), (r * .42, r * .40), (0, r * .52)], 12 if close else 8, "y").moved(t=(0, s * (y - r * .72), 0))]
        if R == TYRES[0][0]:                                           # the site ones': a cradle through each of the frame's plates, the tube lies in it, held down by two bolts
            q = np.linspace(math.pi, 2 * math.pi, 15 if close else 9)
            o = [(r * 1.45, 0), (r * .8815, 0), *((r * .8815 * math.cos(a), r * .8815 * math.sin(a)) for a in q[::-1][1:-1]), (-r * .8815, 0), (-r * 1.45, 0), (-r * 1.35, -r * 1.52), (r * 1.35, -r * 1.52)]
            for s in (1, -1):
                ps.append(T.slab("AXLE CRADLE", "body", o, kit.SIDE, *sorted((s * .222, s * .292)), 0))
                ps += [b for f in (-1, 1) if close for b in T.bolt((f * r * 1.17, s * .277, 0), (0, 0, 1), .012)]
        return ps
    out = _at_level(v, one)
    if not v.steered:                                                  # its wheels turn with nothing: their hubs are the axle's own
        from types import SimpleNamespace as V
        out += [q.moved(R=np.diag([1.0, s, 1.0]), t=(0, s * y, 0)) for q in _hub(V(r=r, root=root), v) for s in (1, -1)]
    return Model(out)


def _hub(k, v) -> list:
    t = k.r * .74
    return [kit.revolve("AXLE HUB", "castiron", [(0, -t * .7), (t * .74, -t * .7), (t * .86, .010), (t * 1.02, k.root * .62), (t * 1.02, k.root), (0, k.root)], v.pick(30, 16, 5), "y")]


def spindle(v) -> Model:
    """Nothing: what turns with a steered wheel comes with its arm from the frame (``steer_knuckle``)."""
    return Model([])


def lamp(v, look: int, name: str) -> Model:
    """A work lamp over the windscreen or behind on the roof, on its foot."""
    from .. import machine_kit as K
    m = K.MachineModel([])

    def one(T):
        at, to, size = ((.020, 0, .095), (1, 0, -.20), (.130, .095, .050)) if look > 0 else ((-.070, 0, .045), (-1, 0, -.35), (.120, .090, .050))
        if v.level != "light":
            return T.lamp_pod(m, name, at, to)
        foot = np.array(at) - np.array(to) * size[2] * .45
        m.parts.append(K.rbox("WORK LAMP FOOT", "blackpaint", (.030, .040, .110), (foot[0], 0, foot[2] - size[1] / 2 - .070), .004, 1))
        T.work_lamp(m, name, at, to, size, "work", bow=False)
    _at_level(v, one)
    return Model(thin([p for p in m.parts if p is not None], v.level, "lamp"), None, m.lamps)


def beacon(v) -> Model:
    from .. import machine_kit as K
    m = K.MachineModel([])
    _at_level(v, lambda T: T.beacon(m, (.060, 0, .027), .052, .100))
    return Model([p for p in m.parts if p is not None], None, m.lamps)


# --------------------------------------------------------------------------------------------- the boom
MIDDLE = ((.140, .181), -.010)          # the middle one of three sections: half its width and height, how much lower it lies
TAIL = (0.0, .15, .22, .29)             # where each section begins, everything in
STAYS = .48                             # what stays of a section in the one before it at least


def sections(v, n) -> list:
    """[(half width, half height, how much lower, begins, ends), …] along the boom from its pin, everything in."""
    T, d = drawn(), shorter(v)
    if n == 4:
        return [(*T.SECTION[k], T.OFF[k], TAIL[k], T.FRONTS[k] + d) for k in range(4)]
    return [(*T.SECTION[0], 0.0, TAIL[0], T.FRONTS[0] + d), (*MIDDLE[0], MIDDLE[1], TAIL[1], T.FRONTS[1] + d), (*T.SECTION[3], T.OFF[3], TAIL[2], T.FRONTS[3] + d)]


def shorter(v) -> float:
    """How much shorter (< 0) the boom is than drawn: the carriage stands where the plan wants it."""
    return round(v.face - BACK - FACE - (v.arm[0] - drawn().PIVOT[0]), 4)


def along(p) -> np.ndarray:
    """A point (x, z) of the drawing, the boom down -> along the boom and up from its pin."""
    T = drawn()
    a = math.radians(-T.DOWN)
    x, z = p[0] - T.PIVOT[0], p[1] - T.PIVOT[1]
    return np.array([x * math.cos(a) - z * math.sin(a), 0.0, x * math.sin(a) + z * math.cos(a)])


def way(v, n) -> float:
    s = sections(v, n)
    return min(s[k - 1][4] - s[k][3] - STAYS for k in range(1, n))


def height(v, out: float, angle: float = RAISED) -> float:
    """The forks' underside over the road, the boom up and so far out."""
    T, a = drawn(), math.radians(angle)
    q = along(T.KNEE) + [shorter(v) + out, 0, 0]
    return v.arm[2] + q[0] * math.sin(a) + q[2] * math.cos(a) + .012 - T.KNEE[1]


def highest(v, n) -> float:
    return height(v, way(v, n) * (n - 1))


def finished(v) -> bool:
    return v.look == LOOK and str(v.sections) in ("auto", "3", "4")


def work(v):
    bad, want = [], v.height
    n = None if v.sections == "auto" else int(v.sections)
    want = want or min(dict(v.n).get("lift") or 16.7, highest(v, n or 4))
    if n is None:
        n = 3 if want <= highest(v, 3) + .005 else 4
    most = highest(v, n)
    if want > most + .005:
        bad.append((f"Three sections do not reach {want:g} m: take four" if n == 3 and want <= highest(v, 4) + .005 else f"This boom reaches at most {highest(v, 4):.1f} m, not {want:g}", ("height", "sections")))
        want = math.floor(most * 10) / 10
    least = height(v, .5 * (n - 1))
    if want < least - .005:
        bad.append((f"This boom reaches {least:.1f} m with hardly anything slid out: it cannot be made for {want:g} m", ("height",)))
        want = math.ceil(least * 10) / 10
    out = min(way(v, n) * (n - 1), (want - height(v, 0.0)) / math.sin(math.radians(RAISED)))
    return {"height": round(float(want), 3), "sections": str(n), "out": round(float(out), 3)}, bad


def rig(v, base, moves) -> Rig:
    T, d = drawn(), shorter(v)
    got = work(v)[0]
    n, out = int(got["sections"]), got["out"]
    S, (px, _y, pz) = sections(v, n), v.arm
    o = np.array([px, 0.0, pz])
    L = lambda s, y=0.0, z=0.0: tuple((o + [s, y, z]).tolist())                                  # noqa: E731
    names = ["boom"] + [f"boom_{k + 1}" for k in range(1, n)]
    last = names[-1]
    nodes = [Node("boom", "Boom", base, L(0), "y", lambda p, at: p["raise"])]
    nodes += [Node(names[k], f"Boom, section {k + 1}", names[k - 1], L(S[k][3]), "slide", lambda p, at: p["extend"] / (n - 1), (1.0, 0.0, 0.0)) for k in range(1, n)]
    knee = o + along(T.KNEE) + [d, 0, 0]
    nodes.append(Node("head", "Fork carriage", last, tuple(knee.tolist()), "y", lambda p, at: p["tip"] - p["raise"]))
    q = {"count": n, "long": d}
    code = int(round(v.lifts * 10)) * 100 + int(round(got["height"]))
    puts = [Put("tele17_outer", {**q, "part": code}, "boom", L(0), "arm")] + [Put("tele17_inner", {**q, "part": k}, names[k], L(0), "arm") for k in range(1, n)]
    puts += [Put("tele17_neck", {"long": d}, last, L(0), "arm"), Put("tele17_carriage", {}, "head", tuple(knee.tolist()), "arm"), Put("tele17_sign", {"count": int(round(got["height"]))}, base, (px - T.PIVOT[0], 0.0, 0.0), "arm")]
    b = along(T.LIFT_B)
    neck, lever = along((1.310, .960)), np.array([1.405 - T.KNEE[0], 0, .150 - T.KNEE[1]])
    s1 = S[1][4] + .055
    rams = [Ram("raise", "Lifting cylinder", (base, (T.LIFT_A[0] + px - T.PIVOT[0], 0.0, T.LIFT_A[1])), ("boom", L(b[0], 0, b[2])), .076),
            Ram("extend", "Cylinder that slides the boom out", ("boom", L(.60, 0, .066)), (names[1], L(s1 + .035, 0, .066)), .060),
            Ram("tip", "Tipping cylinder", (last, L(neck[0] + d, 0, neck[2])), ("head", tuple((knee + lever).tolist())), .050)]
    lines, x0 = [], px - T.PIVOT[0]
    w = T.SECTION[0][0]
    for k in range(3):
        lines.append(hose(f"boom_hose_{k + 1}", "Hose to the boom", base, (base, (x0 - 2.90 - .062 * k, .300 + .022 * k, 1.545)), (.33, 0, .94), ("boom", L(.41 - .06 * k, w + .062, .046)), (0, 1, .3 - .3 * k), .0125, 1.12 - .06 * k))      # one inside the other: 58 mm apart over the whole travel
    lines += I.lines(S, T.AXIS, names, L, out / (n - 1))
    marks = [("boom", L(.40, 0, .166)), ("boom", L(-.20, 0, .10))] + [(names[k], L(S[k][4], 0, T.AXIS + S[k][2] + S[k][1] + .013)) for k in range(n)] + [(names[1], L(s1, 0, .14)), (last, L(along((1.602, 1.342))[0] + d, 0, along((1.602, 1.342))[2]))]
    head = ("head", tuple((knee + [FACE + BACK - T.KNEE[0], 0, .012 - T.KNEE[1]]).tolist()))
    return Rig([replace(moves[0], lo=T.DOWN, hi=RAISED, rest=T.DOWN), replace(moves[1], hi=round(out, 2)), moves[2]], nodes, puts, rams, lines, head, marks, look=LOOK)


def _boom_frame(parts) -> list:
    """Pieces of the drawing -> along the boom from its pin."""
    T = drawn()
    A, c = T._ry(-T.DOWN), np.array([T.PIVOT[0], 0, T.PIVOT[1]])
    return [p.moved(A, -A @ c, node="body") for p in parts]


def _tube(T, v, S, k, n, mat):
    (w, h, off, s0, s1), r = S[k], [.075 - .036 * k / (n - 1)] * 2 + [.040 - .018 * k / (n - 1)] * 2
    mid = T.AXIS + off
    box = lambda g: [(-w + g, mid - h + g), (w - g, mid - h + g), (w - g, mid + h - g), (-w + g, mid + h - g)]                      # noqa: E731
    o = T.soft(box(0), r, 5.0 if T.close() else 11.0 if not k else 15.0)
    if k == 0:
        s0 = -.10
    if T.light():
        return [T.slab("BOOM", mat, o, kit.FRONT, s0, s1, 0)]
    bore, cuts = T.soft(box(I.WALL), [max(q - I.WALL, .008) for q in r], 9.0 if T.close() else 22.5), I.slots(S, T.AXIS, k)
    nose, heel = [c for c in cuts if c[1] == s1], [c for c in cuts if c[1] != s1]
    a, b = max([c[1] for c in heel], default=s0), min([c[0] for c in nose], default=s1)
    ps = [T.slab("BOOM", mat, o, kit.FRONT, a, b, 0 if nose else .0025, holes=[bore], seg=1)]
    ps += [q for c, x0, x1 in ((heel, s0, a), (nose, b, s1)) if c for q in _notched(T, "BOOM", mat, o, bore, c, mid + h - .025, x0, x1)]
    if k:
        ps += lanes(T, S, k)
    if k == n - 1:
        return ps
    ring = "body" if k == 0 else "blackpaint"
    w2, h2, low = S[k + 1][0], S[k + 1][1], T.AXIS + S[k + 1][2]
    rim = T.soft(box(0), r, 5.0)
    if nose:
        ps += _notched(T, "BOOM COLLAR", ring, T.grown(rim, I.RIM), T.grown(rim, -.002), nose, mid + h - .025, s1 - .085, s1)
    else:
        ps.append(T.slab("BOOM COLLAR", ring, T.grown(rim, I.RIM), kit.FRONT, s1 - .085, s1, .004, holes=[T.grown(rim, -.002)], seg=1))
    ps += pads(T, S, k)
    for y in (-.06, .06):
        ps += T.bolt((s1 - .042, y, mid + h + .013), (0, 0, 1), .013)
        ps += [q for sg in (1, -1) for q in T.bolt((s1 - .042, sg * (w + .013), mid + y), (0, sg, 0), .013)]
    return [p for p in ps if p is not None]


def _notched(T, name, mat, outline, bore, cuts, z, x0, x1) -> list:
    """A piece of a box with slots cut down into its roof: what is left of its section, straight from x0 to x1."""
    flat = kit.cross(outline) - kit.cross(bore)
    for _a, _b, y, half in cuts:
        flat = flat - kit.cross([(y - half, z), (y + half, z), (y + half, z + .10), (y - half, z + .10)])
    return [T.slab(name, mat, np.asarray(q), kit.FRONT, x0, x1, 0) for q in flat.simplify(.0002).to_polygons()]


def lanes(T, S, k) -> list:
    """What the pads before a section have rubbed on its flanks: a satin lane 65 wide low on each side, along its lower edge the thin bright line the pad's end leaves. """
    (w, h, off, s0, s1), mid = S[k], T.AXIS + S[k][2]
    a, b = s0 + STAYS - .02, S[k - 1][4] + .004                                                  # from where the pad stands with the boom out to where it stands with it in
    z = mid - h + .042
    out = []
    for q in (1, -1):
        out.append(kit.rbox("RUB LANE", "worn", (b - a, .0010, .065), ((a + b) / 2, q * w, z + .0325), 0, 0))
        if T.close():
            out.append(kit.rbox("RUB LANE", "worn_steel", (b - a, .0014, .0045), ((a + b) / 2, q * w, z + .0015), 0, 0))
    return out


def pads(T, S, k) -> list:
    """The wear pads in section ``k``'s mouth: each fills what lies between the two boxes but for ``PAD`` on its side, so they slide and do not shake."""
    (w, h, off, _s, s1), (w2, h2, o2, _t, _e) = S[k], S[k + 1]
    mid, low, W = T.AXIS + off, T.AXIS + o2, I.WALL
    wide = min([.060] + [c.lane - I.WIDE / 2 - .005 for c in I.cascades(S, T.AXIS) if c.of == k + 1])        # the chains pass beside it
    out = [T.rbox("WEAR PAD", "plate_white", (.030, 2 * y, max(z1 - z0, .003)), (s1 - .008, 0, (z0 + z1) / 2), 0, 0) for z0, z1, y in ((low + h2 + I.PAD, mid + h - W, wide), (mid - h + W, low - h2 - I.PAD, .045))]
    a, b = w2 + I.PAD, w - W
    return out + [T.rbox("WEAR PAD", "plate_white", (.030, max(b - a, .003), .160), (s1 - .008, q * (a + b) / 2, low), 0, 0) for q in (1, -1)]


OUTER_NOT = ("BOOM COLLAR", "WEAR PAD", "BOLT", "EXTEND RAM", "LETTERS", "CHAIN", "WHEEL", "MANIFOLD", "MANIFOLD BRACKET", "SUPPLY HOSE", "FERRULE")


def outer(v) -> Model:
    T, S = drawn(), sections(_V(v), v.count)
    keep = [p for p in group("boom", v.level).parts if p.node == "boom" and p.name != "BOOM" and not p.name.startswith(OUTER_NOT)]
    ps = []
    for p in _boom_frame(keep):
        x = p.V[:, 0]
        ps.append(replace(p, V=np.stack([x + v.long * np.clip((x - 2.25) / .85, 0, 1), p.V[:, 1], p.V[:, 2]], 1)))

    def more(T):
        out = _tube(T, v, S, 0, v.count, "body")
        if v.near:
            text, w = f"FR {v.part}", T.SECTION[0][0]
            out += I.behind(T, S, T.AXIS) + I.on_box(T, S, T.AXIS, 0)
            for s in (1, -1):
                U = T.plane(((3.47 if s < 0 else 4.33) + v.long, s * (w + .0005), T.AXIS + .030), (-s, 0, 0), (0, 0, 1))
                out += [T.laid(p, U) for p in T.letters(text, .128, "white", .19, .0014, .16)]
        return out
    out = Model(thin(ps + _at_level(v, more), v.level, "outer"))
    w, h, _o, _s, s1 = S[0]
    out.boxes = [((s1 + .10, 2 * w, 2 * h), ((s1 - .10) / 2, 0, T.AXIS))]
    return out


class _V:
    """Enough of a machine for ``sections``: its boom's own length is said by ``long``."""
    def __init__(self, v):
        T = drawn()
        self.face, self.arm = v.long + BACK + FACE, (T.PIVOT[0], 0.0, T.PIVOT[1])


def inner(v) -> Model:
    T, S, k = drawn(), sections(_V(v), v.count), v.part
    ps = _at_level(v, lambda T: _tube(T, v, S, k, v.count, "greypaint") + I.on_box(T, S, T.AXIS, k))
    if k == 1:
        w, h, off, _s, s1 = S[1]
        ps += _at_level(v, lambda T: T.yoke(s1 + .055, T.AXIS + off + h, S))
    out = Model(thin(ps, v.level, "inner"))
    w, h, off, s0, s1 = S[k]
    out.boxes = [((s1 - s0, 2 * w, 2 * h), ((s0 + s1) / 2, 0, T.AXIS + off))]
    return out


def neck(v) -> Model:
    """The gooseneck at the last section's end, with the couplings for a tool's hoses."""
    ps = [p for p in group("head", v.level).parts if p.node == "boom_4" and not p.name.startswith("TIP RAM")]
    out = Model([p.moved(t=(v.long, 0, 0)) for p in thin(_boom_frame(ps), v.level, "head")])
    a, b = along((1.10, 1.20)), along((1.50, .30))
    out.boxes = [((abs(b[0] - a[0]) + .10, .24, abs(a[2] - b[2]) + .20), ((a[0] + b[0]) / 2 + v.long, 0, (a[2] + b[2]) / 2))]
    return out


def carriage(v) -> Model:
    K = drawn().KNEE
    ps = [p.moved(t=(-K[0], 0, -K[1]), node="body") for p in group("head", v.level).parts if p.node == "carriage" and not p.name.startswith("FORK ") and p.name != "FORK"]
    ps += [p.moved(t=(-K[0], 0, -K[1]), node="body") for p in group("head", v.level).parts if p.name in ("FORK SHAFT", "FORK REST")]
    out = Model(thin(ps, v.level, "carriage"))
    out.boxes = [((.14, 1.41, .86), (1.79 - K[0], 0, .47 - K[1]))]
    return out


def sign(v) -> Model:
    """How high it lifts, on the tower."""
    if not v.near:
        return Model([])
    T = drawn()
    return Model(_at_level(v, lambda T: [T.laid(q, T.plane((-3.62 if s > 0 else -3.86, s * .2628, 1.690), (-s, 0, 0), (0, 0, 1))) for s in (1, -1) for q in T.letters(f"{v.count} M", .070, "white", .19, .0012, .18)]))


def forks(v, long: float) -> list:
    """The two forks with their eyes on the carriage's shaft, their front faces at x = 0."""
    ps = []
    for p in group("head", v.level).parts:
        if p.name not in ("FORK", "FORK TIP"):
            continue
        V = p.V - np.array([FACE, 0, .012])
        V[:, 0] += -BACK * np.clip((-.0505 - V[:, 0]) / .008, 0, 1) + (long - 1.2) * np.clip((V[:, 0] - .10) / .70, 0, 1)
        ps.append(replace(p, V=V, node="body"))
    return thin(ps, v.level, "forks")


# --------------------------------------------------------------------------------------------- the stabilisers
def leg_rig(v, base, moves) -> Rig:
    """Two that fold down in front of the front wheels; the foot lies flat on the ground at the end."""
    T = drawn()
    h, f = np.array(T.HINGE), np.array(T.FOOT)
    k = (v.legs[0][1] - .13 + v.legs[0][0]) / 2 - .85                                            # the nose came in: they with it
    nodes, puts, rams, marks = [], [Put("tele17_leg_frame", {}, base, (k, 0.0, 0.0), "leg")], [], []
    for s, t, i in ((1, "left", "l"), (-1, "right", "r")):
        hinge, foot = (.852 + k, s * h[0], h[1]), (.852 + k, s * f[0], f[1])
        nodes += [Node(f"leg_{i}", f"Leg, {t}", base, hinge, "x", lambda p, at, s=s: s * T.SWING * p["legs"] / 100),
                  Node(f"foot_{i}", f"Foot, {t}", f"leg_{i}", foot, "x", lambda p, at, s=s: -s * (T.SWING + 90) * p["legs"] / 100)]              # a quarter turn in all: folded its sole looks outwards, down it looks at the ground
        puts += [Put("tele17_leg", {}, f"leg_{i}", (k, 0.0, 0.0), "leg", (1, s)), Put("tele17_foot", {}, f"foot_{i}", (k, 0.0, 0.0), "leg", (1, s))]
        rams.append(Ram(f"leg_{i}", f"Leg cylinder, {t}", (base, (.852 + k, s * .560, .895)), (f"leg_{i}", (.852 + k, s * .915, 1.622)), .046, (1.0, 0.0, 0.0)))
        marks += [(f"foot_{i}", (x + k, s * (f[0] + .083), f[1] + q)) for x in T.SOLE for q in (.24, -.24)]
    return Rig(moves, nodes, puts, rams, marks=marks)


def leg(v) -> Model:
    ps = [p for p in group("legs", v.level).parts if p.node == "leg_l" and not p.name.startswith(("LEG RAM", "LEG FOOT"))]
    out = Model([p.moved(node="body") for p in thin(ps, v.level, "leg")])
    out.boxes = [((.18, .62, .95), (.85, .85, 1.05))]
    return out


def foot(v) -> Model:
    return Model([p.moved(node="body") for p in group("legs", v.level).parts if p.node == "leg_l" and p.name.startswith("LEG FOOT")])


def leg_frame(v) -> Model:
    """What of them stays on the frame: brackets, pins, the valve block."""
    ps = named(group("legs", v.level), but=("HOSE",)) + named(group("chassis", v.level), "LEG BRACKET")
    return Model(thin(ps, v.level, "leg"))


SIZES = ("count", "long", "part")
MODULES = (
    Shape("tele17_outer", "Boom, outer section", outer, budget=MOST["outer"], asks=SIZES), Shape("tele17_inner", "Boom section", inner, budget=MOST["inner"], asks=SIZES), Shape("tele17_neck", "Boom head", neck, budget=MOST["head"], asks=("long",)),
    Shape("tele17_carriage", "Fork carriage", carriage, budget=MOST["carriage"]), Shape("tele17_sign", "How high it lifts", sign, budget=(900, 900, 0), asks=("count",)), Shape("tele17_leg", "Leg", leg, budget=MOST["leg"]),
    Shape("tele17_foot", "Foot", foot, budget=(1100, 500, 60)), Shape("tele17_leg_frame", "Legs' brackets", leg_frame, budget=MOST["leg"]))
