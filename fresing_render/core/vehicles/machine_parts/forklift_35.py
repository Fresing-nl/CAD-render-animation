"""The 3.5 t forklift in its finished look (task 0891b), in the pieces of the frame: ``machine_looks/forklift_diesel.py`` drew it whole and is still where
its shapes are made; here each module takes its own. A plan that says ``look`` = LOOK (``machine_kinds/forklift.py``) gets them; any other
machine keeps the plain ones. Another wheelbase, width or roof: the straight stretches between the wheels, and the posts, grow; arches, lamps
and roundings keep their size along the machine."""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache

import numpy as np

from .. import kit
from ..kit import Door, Model
from ..machine_arm import Line, Node, Put, Ram, Rig, hose
from ..machine_frame import Mount, Plan, Shape
from ._kit import Bench, math

LOOK = "forklift_35"
MOST = {"body": (39500, 8900, 1200), "weight": (50000, 9900, 600), "cab": (35000, 9600, 1400), "wheel": (5700, 1400, 110), "lamp": (1700, 580, 60),
        "forks": (5400, 2000, 100), "mast": (9900, 2350, 280), "carriage": (7300, 1800, 100)}     # one casting with long lights on it: what the check for smooth surfaces needs
FLOOR = {"close": 160, "near": 60, "light": 40}
WB, FACE, REAR, WIDE, TOP, DECK = 2.03, .512, -2.539, 1.446, 2.414, 1.262            # as drawn


def drawn():
    from ..machine_looks import forklift_diesel
    return forklift_diesel


# --------------------------------------------------------------------------------------------- the drawing, group by group
@lru_cache(24)
def group(name: str, level: str, lift_top: float = 0.0) -> Model:
    """One group of the drawing at a level, the forks down."""
    from .. import machine_kit as K
    F = drawn()
    was, K.DETAIL[0] = K.DETAIL[0], level
    try:
        with kit.at_level("light" if level == "light" else "near"), kit.flats_keep():
            m = K.MachineModel([])
            g = getattr(F, name)
            g(m, {"lift": 0.0, "tilt": 0.0, "top": lift_top or F.TOPZ})
            F.taller(m, g)
            return Model([p for p in m.parts if p is not None and len(p.T)], None, m.lamps)
    finally:
        K.DETAIL[0] = was


def thin(parts: list, level: str, kind: str) -> list:
    """Within what the module may have; the long lights stay with the large skins."""
    from .. import machine_kit as K
    with kit.at_level("light" if level == "light" else "near"), kit.flats_keep():
        return K.fewer(parts, MOST[kind][("close", "near", "light").index(level)], FLOOR[level])


class Fit:
    """From the drawing's places to this machine's. Along the machine only what lies between the wheel arches grows, up only what stands on the hood."""
    def __init__(self, v):
        self.x = (np.array([-3.0, -1.52, -.50, 1.0]), np.array([-3.0 - v.wheelbase + WB, -1.52 - v.wheelbase + WB, -.50, 1.0]))
        self.y = v.width / WIDE
        self.z = (np.array([0.0, DECK, 4.0]), np.array([0.0, DECK, DECK + (4.0 - DECK) * (v.top - DECK) / (TOP - DECK)]))
        self.same = abs(v.wheelbase - WB) + abs(v.width - WIDE) + abs(v.top - TOP) < 1e-6

    def at(self, P):
        P = np.atleast_2d(np.asarray(P, float))
        return np.stack([np.interp(P[:, 0], *self.x), P[:, 1] * self.y, np.interp(P[:, 2], *self.z)], 1)

    def one(self, p) -> tuple:
        return tuple(round(float(c), 5) for c in self.at(p)[0])

    def part(self, p):
        if self.same:
            return replace(p)
        k = lambda q, a: np.diff(a[1])[np.clip(np.searchsorted(a[0], q) - 1, 0, len(a[0]) - 2)] / np.diff(a[0])[np.clip(np.searchsorted(a[0], q) - 1, 0, len(a[0]) - 2)]       # noqa: E731
        N = p.N / np.stack([k(p.V[:, 0], self.x), np.full(len(p.V), self.y), k(p.V[:, 2], self.z)], 1)
        return replace(p, V=self.at(p.V), N=N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12))

    def model(self, parts, lamps=()) -> Model:
        return Model([self.part(p) for p in parts], None, [replace(q, at=self.one(q.at)) for q in lamps])


def named(m: Model, *words, but=(), node="body") -> list:
    """The pieces of a group whose name begins with one of the words (none = all)."""
    return [p for p in m.parts if (not words or p.name.startswith(words)) and not (but and p.name.startswith(but)) and (node is None or p.node == node)]


# --------------------------------------------------------------------------------------------- where things go
def plan(g) -> Plan:
    f = Fit(g)
    back, x = f.one((-2.478, 0, .52)), lambda q: f.one((q, 0, 0))[0]                             # noqa: E731
    mounts = {"hood": Mount(f.one((-2.10, 0, 1.279)), (0, 0, 1), .38), "back": Mount(back, (-1, 0, 0), .38 * f.y), "side_l": Mount(f.one((-1.10, .697, .80)), (0, 1, 0), .20)}
    return Plan(x(REAR), .020, .262, .840, DECK, (x(-.95), 0.0), (x(-.10) - x(-1.80), 1.20 * f.y), (0.0, 0.0, g.r1), .946 * f.y, g.face, mounts=mounts, bottle=(x(-2.13), 0.0, 1.272), look=LOOK,
                solids=((x(REAR), .20, .71 * f.y, .262, DECK - .05, False), (x(-1.75), x(-.32), .55 * f.y, DECK, g.top, False)))


def mounts(v) -> dict:
    f = Fit(v)
    return {"roof_front": Mount(f.one((-.285, 0, 1.996)), (0, 0, 1), .745 * f.y), "roof_rear": Mount(f.one((-1.45, 0, 2.324)), (0, 0, 1), .50 * f.y), "post_rear": Mount(f.one((-1.525, .628, 1.40)), (0, 1, 0), .14)}


# --------------------------------------------------------------------------------------------- the modules
OF_WEIGHT = ("REAR LAMP", "BADGE")
OF_PLACE = ("FRONT INDICATOR", "MIRROR", "GRIP")
CAP = ("FILLER",)


def body(v) -> Model:
    level, f = v.level, Fit(v)
    m = group("rest", level)
    ps = named(group("covers", level), but=CAP) + named(group("frame", level), "FRONT WALL") + named(m, "LETTERS", "STICKER")
    out = f.model(thin(ps, level, "body"))
    out.boxes = [((f.one((-.80, 0, 0))[0] - f.one((-1.62, 0, 0))[0], 1.36 * f.y, .90), f.one((-1.21, 0, .74))), ((.80, 1.0 * f.y, .56), (-.42, 0.0, .56))]
    return out


def weight(v) -> Model:
    level, f = v.level, Fit(v)
    m = group("rest", level)
    out = f.model(thin(named(group("weight", level)) + named(m, *OF_WEIGHT), level, "weight"), [q for q in m.lamps if q.at[0] < -1.8])
    out.boxes = [((.90, 1.32 * f.y, .80), f.one((-2.06, 0, .86)))]
    return out


DOOR = ("CAB DOOR", "DOOR PANE", "PANE", "DOOR HANDLE", "LOCK", "DOOR HINGE", "BOLT")


def place(v, sort="cab") -> Model:
    """The guard with its seat; ``half`` = with panes in front and behind; ``cab`` = with doors too."""
    level, f = v.level, Fit(v)
    rest, cab = group("rest", level), group("cab", level)
    ps = named(group("frame", level), but=("FRONT WALL",)) + named(group("inside", level)) + named(rest, *OF_PLACE) + [p for p in named(rest, "LAMP ARM") if p.V[:, 0].min() > -1.0]
    ps = [replace(p, node="steer") if p.name.startswith("STEERING") else p for p in ps]
    if sort != "guard":
        ps += named(cab, "WINDSCREEN", "REAR WINDOW", "WIPER")
    doors = {}
    if sort == "cab":
        ps += named(cab, but=(*DOOR, "WINDSCREEN", "REAR WINDOW", "WIPER"))
        for s, node in ((1, "door_fl"), (-1, "door_fr")):
            at = np.array([-1.395, s * .640, .95])
            mine = [replace(p, node=node) for p in named(cab, *DOOR) if s * p.V[:, 1].mean() > 0]
            if s > 0 and getattr(v, "doors", "") == "open":
                a = math.radians(-72.0)
                R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
                mine = [p.moved(R, at - R @ at) for p in mine]
            ps += mine
            doors[node] = Door(f.one(at), "z", -s * 75.0)
    out = f.model(thin(ps, level, "cab"), [q for q in rest.lamps if q.kind == "indicator" and q.at[0] > -1.0])
    c, a = np.array([-.505, .10, 1.505]), np.array([-.50, 0, .866])
    out.steer, out.doors = (f.one(c), tuple((a / np.linalg.norm(a)).tolist())), doors
    h = f.one((0, 0, TOP))[2]
    out.boxes = [((1.0, 1.10 * f.y, .10), (f.one((-1.02, 0, 0))[0], 0.0, h - .11))] + ([((1.25, 1.16 * f.y, h - DECK - .12), (f.one((-1.0, 0, 0))[0], 0.0, (h + DECK) / 2 - .06))] if sort == "cab" else [])
    return out


def drive(v, sort="diesel") -> Model:
    """The filler's cap on the tank's cover, a socket in its place, or the gas bottle on the counterweight (``drives.gas``)."""
    f = Fit(v)
    if sort == "diesel":
        return f.model(named(group("covers", v.level), *CAP) or [kit.revolve("FILLER CAP", "plastic", [(0, .02), (.05, .02), (.05, 0), (0, 0)], 8).moved(t=(-.655, .69, .69))])
    b = Bench(v)
    b.add(kit.rbox("CHARGING PLUG", "black", (.12, .040, .10), (-.655, -.675, .69), .012, 2 if v.near else 1))
    if v.near:
        b.add(kit.rbox("CHARGE LAMP", "mark_green", (.05, .006, .012), (-.655, -.6965, .725), .002, 1))
    m = b.done()
    return f.model(m.parts)


def wheel(v) -> Model:
    """The solid tyre on its pressed disc; the driven ones in front have the larger hub."""
    from .. import machine_kit as K
    F = drawn()
    was, K.DETAIL[0] = K.DETAIL[0], v.level
    try:
        with kit.flats_keep():
            ps = F.solid_tyre() + (F.disc_wheel(10, .108, .128, True) if v.driven else F.disc_wheel(6, .098, .118, False))
            some = {"close": {"TYRE": .44, "TYRE BLOCK": .42, "WHEEL NUT": .55, "TYRE LETTERS": .6}, "near": {"TYRE": .22, "TYRE BLOCK": .16, "WHEEL NUT": .5, "RIM": .5, "DISC": .5, "HUB": .5}}.get(v.level, {})
            return Model([replace(K.thinned(p, some[p.name]) if p.name in some else p, node="body") for p in ps if p is not None])            # (a rim's round lights need their points, a tread block does not)
    finally:
        K.DETAIL[0] = was


def lamp(v, look: int, name: str) -> Model:
    """A work lamp of today on its bow; the rear ones stand out behind the guard on an arm (on a hood, whose edge is short, on their foot)."""
    from .. import machine_kit as K
    F, m = drawn(), K.MachineModel([])
    was, K.DETAIL[0] = K.DETAIL[0], v.level
    out = look < 0 and v.half > .42
    try:
        at, size = ((.025, 0, .061), (.135, .120, .055)) if look > 0 else ((-.190, 0, .007) if out else (0, 0, .075), (.135, .100, .050))
        with kit.flats_keep():
            F.work_lamp(m, name, at, (1, 0, -.12) if look > 0 else (-1, 0, -.45), size, "work")
        if out and v.near:
            m.parts.append(K.tube("LAMP ARM", "blackpaint", [(-.080, 0, -.0615), (-.162, 0, -.0547)], .010, 10))
        return Model(thin([p for p in m.parts if p is not None], v.level, "lamp"), None, m.lamps)
    finally:
        K.DETAIL[0] = was


def forks(v, long: float) -> list:
    """The two forks, their front faces at x = 0. Their hooks reach back as far as every tool's."""
    ps = []
    for p in named(group("forks", v.level), "FORK", node=None):
        V = p.V - np.array([FACE, 0, 0])
        V[:, 0] += -BACK * np.clip((-.0505 - V[:, 0]) / .008, 0, 1) + (long - 1.2) * np.clip((V[:, 0] - .10) / .70, 0, 1)
        ps.append(replace(p, V=V, node="body"))
    return thin(ps, v.level, "forks")


# --------------------------------------------------------------------------------------------- the mast
STAY = .805                             # what stays of a section in the other
BACK = .025                             # the carriage's bars this much further back than drawn: a tool's hooks reach that far


def lowered(lift: float) -> float:
    return .07 + STAY + lift / 2


def lifts(top: float) -> float:
    return 2 * (top - .07 - STAY)


def mast_rig(v, base, moves) -> Rig:
    F, k, lift = drawn(), v.arm_wide / .946, v.height
    top = round(lowered(lift), 4)
    d, q = top - F.TOPZ, {"high": top, "wide": round(k, 4)}
    px, _y, pz = F.PIVOT
    o = (0.0, 0.0, 0.0)
    half = lambda p, at: p["lift"] / 2                                                          # noqa: E731
    nodes = [Node("mast", "Mast", base, (px, 0.0, pz), "y", lambda p, at: p["tilt"]), Node("mast_2", "Mast, section 2", "mast", (F.X0, 0.0, .172), "slide", half),
             Node("carriage", "Fork carriage", "mast_2", (v.face, 0.0, .07), "slide", half), Node("side", "Side shift", "carriage", (v.face, 0.0, .27), "slide", lambda p, at: p["side"], (0.0, 1.0, 0.0))]
    puts = [Put("mast35_outer", q, "mast", o, "arm"), Put("mast35_inner", q, "mast_2", o, "arm"), Put("mast35_carriage", {"wide": q["wide"]}, "carriage", (-BACK, 0.0, 0.0), "arm"),
            Put("mast35_bars", {"wide": q["wide"]}, "side", (-BACK, 0.0, 0.0), "arm"), Put("mast35_ears", {"wide": q["wide"]}, base, o, "arm")]
    rams, lines = [], []
    sx, sy, sz, sr = F.SHEAVE
    sz, rr = sz + d, sr - .002
    a = np.linspace(0, math.pi, 12)

    def over(name, y, low, more, kind, v_):
        """Up from the carriage, over the wheel on the inner section, down to the outer one."""
        wheel, rest_ = [(sx + rr * math.cos(t), y, sz + rr * math.sin(t)) for t in a], [("mast", p) for p in more]

        def path(at, p):
            return np.array([at("carriage", (sx + rr, y, low), "mast"), *(at("mast_2", w, "mast") for w in wheel), *(at(n, w, "mast") for n, w in rest_)])
        lines.append(Line(name, "Chain" if kind == "chain" else "Hose", "mast", path, kind, v_))
    for s, t in ((1, "left"), (-1, "right")):
        y = s * .340 * k
        rams.append(Ram(f"lift_{t}", f"Lifting cylinder, {t}", ("mast", (.104, y, .165)), ("mast_2", (.104, y, 2.372 + d)), .037))
        rams.append(Ram(f"tilt_{t}", f"Tilting cylinder, {t}", (base, (-.385, s * .436 * k, .610)), ("mast", (.118, s * .436 * k, .805)), .034))
        over(f"chain_{t[0]}", s * sy * k, .690, [(sx - rr, s * sy * k, 1.300)], "chain", {"wide": .034, "thick": .0180})
        hy = .130 * k + s * .0115
        over(f"mast_hose_{t[0]}", hy, .600, [(sx - rr, hy, 1.10), (sx - rr - .02, hy, .95), (F.X0 - .052, hy, .84), (F.X0 - .052, hy, .60), (F.X0 - .044, hy, .345)], "hose", {"r": .0098})
        lines.append(hose(f"tilt_hose_{t[0]}", f"Hose to the mast, {t}", base, (base, (-.030, hy, .560)), (0, 0, -1), ("mast", (F.X0 - .078, .130 * k + s * .0135, .284)), (-1, 0, 0), .0098, 1.05))
    marks = [("mast", (F.X0, 0.0, top)), ("mast_2", (F.X0, 0.0, top - .004))]
    return Rig([replace(moves[0], hi=lift, rest=.10), moves[1], moves[2]], nodes, puts, rams, lines, ("side", (v.face, 0.0, 0.0)), marks, look=LOOK)


def cylinders(v) -> tuple:
    """For another mast on this truck: how far out its tilting cylinders lie, where they stand (x, z), where they hold the mast, how far out the lifting ones."""
    k = v.arm_wide / .946
    return .436 * k, (-.385, .610), (.118, .805), .340 * k


NOT_RIG = ("LIFT CYLINDER", "LIFT ROD", "LIFT GLAND", "LIFT WIPER", "CHAIN", "CHAIN PIN", "MAST HOSE")        # cylinders, chains and hoses are the rig's


def piece(v, got, kind="") -> Model:
    out = []
    got = thin(got, v.level, kind) if kind else got
    for p in got:
        N = p.N / np.array([1.0, v.wide, 1.0])
        out.append(replace(p, node="body", V=p.V * [1, v.wide, 1], N=N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)))
    return Model(out)


def outer(v) -> Model:
    F = drawn()
    m = group("mast", v.level, v.high)
    low = min(v.high - F.TOPZ, 0.0)
    ps = [p for p in m.parts if p.node == "mast" and p.name not in NOT_RIG]
    signs = [p.moved(t=(0, 0, low)) if low else p for p in group("rest", v.level).parts if p.node == "mast"] if v.near else []
    out = piece(v, ps + signs, "mast")
    out.boxes = [((.17, .05, v.high - .16), (.234, s * .369 * v.wide, (v.high + .16) / 2)) for s in (1, -1)]
    return out


def inner(v) -> Model:
    out = piece(v, [p for p in group("mast", v.level, v.high).parts if p.node == "mast_in" and p.name not in NOT_RIG], "mast")
    out.boxes = [((.15, .05, v.high - .20), (.234, s * .31 * v.wide, (v.high + .20) / 2)) for s in (1, -1)]        # from far away too the raised mast shows
    return out


BARS = ("CARRIAGE BAR", "CARRIAGE END", "BOLT", "SHIFT PLATE")


def carriage(v) -> Model:
    got = [p for p in group("mast", v.level).parts if p.node == "forks" and p.name not in NOT_RIG]
    back = [p.moved(t=(BACK, 0, 0)) for p in got]                                               # (the chains' anchors stay under their wheels)
    def behind(p):
        """What is on its bars moves sideways: its webs and the chains' plate end behind that."""
        if not p.name.startswith(("CARRIAGE WEB", "CHAIN ANCHOR PLATE")):
            return p
        x = p.V[:, 0]
        return replace(p, V=np.stack([x - .037 * np.clip((x - FACE + .235) / .100, 0, 1), p.V[:, 1], p.V[:, 2]], 1))
    mine = [behind(p) for p in group("forks", v.level).parts if not p.name.startswith((*BARS, "FORK"))]
    out = piece(v, back + [p.moved(t=(BACK, 0, 0)) if p.name.startswith("CARRIAGE ROLLER") else p for p in mine] + ([kit.rbox("SLIDE PAD", "plastic", (.040, .040, .050), (FACE - .096, s * .243, z), .003, 1) for s in (1, -1) for z in (.500, .135)] if v.near else []), "carriage")                # (and its rollers in their rails)
    out.boxes = [((.05, .60 * v.wide, .50), (.42, 0.0, .34))]
    return out


def bars(v) -> Model:
    return piece(v, [p for p in group("forks", v.level).parts if p.name.startswith(BARS)])


def ears(v) -> Model:
    return piece(v, [p for p in group("mast", v.level).parts if p.node == "body"])


MODULES = (Shape("mast35_outer", "Mast, outer section", outer, budget=MOST["mast"], asks=("high", "wide")), Shape("mast35_inner", "Mast, inner section", inner, budget=MOST["mast"], asks=("high", "wide")), Shape("mast35_carriage", "Fork carriage", carriage, budget=MOST["carriage"], asks=("wide",)),
           Shape("mast35_bars", "Fork bars", bars, asks=("wide",)), Shape("mast35_ears", "Tilting cylinders' ears", ears, asks=("wide",)))
