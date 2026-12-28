"""Concrete pump with its long arm (task 0894h; the first one: 0883i): six reaches from 24 to 60 m, three ways of folding, two makes of legs, and poses the
arm really can take – each worked out by ``pump_reach``, so nothing of it passes through the truck, the ground or itself.

Where what is: ``pump_arm`` the arm's numbers · ``pump_stand`` the legs' and what stands in the way · ``pump_reach`` "bring the hose there" and the way of unfolding ·
``pump_look`` draws the arm, ``pump_truck`` the rest. The sizes are the makers' (``tasks/0894/REF-special.md``, links only). Hand-over: ``tasks/layout/0894h.md``.
"""
from __future__ import annotations

import functools
from dataclasses import dataclass

from ..paint import Ready
from ..spec import Field, Number, Option
from ..spots import Spot
from ..truck_frame import Body
from . import pump_arm as PA, pump_drum as DR, pump_look as LK, pump_reach as R, pump_stand as PS, pump_truck as TR
from ._works import Works, np

NODES = tuple(g + s for g in ("front", "rear") for s in (".L", ".R"))
ALL = ("front.L", "front.R", "rear.L", "rear.R")
MASS = {24: 9.8, 28: 13.4, 36: 16.6, 42: 20.8, 52: 29.5, 60: 37.5}              # tonnes, all that stands on the frame


# --------------------------------------------------------------------------------------------- how it stands
@dataclass(frozen=True)
class Stance:
    site: R.Site
    pose: R.Pose
    out: tuple                      # legs swung out
    down: tuple                     # feet on the ground
    why: str = ""                   # it cannot be held that way: a sentence (then it stands folded on its legs)


def _plan(a, pose):
    """Where the hose goes in the ready poses: metres from the turret's axis, height of its end; the wall (place, height) and the roof (place, underside)."""
    r = a.reach
    if pose == "work":
        return dict(far=.66 * r, high=max(1.0, .09 * r), wall=(.40 * r, max(4.0, .24 * r)))
    if pose == "low":
        return dict(far=.70 * r, high=.35, roof=(max(5.5, .30 * r), max(4.4, .085 * r + 2.4)), hose=1.6)
    if pose == "far":
        return dict(far=r - .15, high=1.0)
    return dict(far=.60 * r, high=1.0)


@functools.lru_cache(512)
def stance(size, fold, make, support, pose, hose, turn, far, high, wall_at, wall_high, cab_roof, frame_z, gap) -> Stance:
    a = PA.arm(size, fold)
    zero = R.Pose(0.0, (0.0,) * a.n, 0.0)
    site = R.Site(size, fold, make, (), (), (), hose, cab_roof, frame_z, gap)
    if pose == "road":
        return Stance(site, zero, (), ())
    out = tuple(n for n in ALL if not (support == "left" and n.endswith(".R") or support == "right" and n.endswith(".L") or support == "none"))
    side = -90.0 if support == "left" else 90.0                                 # to the side that has its legs out
    turn = side if turn is None else turn
    plan = _plan(a, pose)
    own = plan.get("hose", hose)
    wall = (wall_at, wall_high or 4.0, turn) if wall_at else (*plan["wall"], turn) if "wall" in plan else ()
    roof = (*plan["roof"], turn) if "roof" in plan else ()
    site = R.Site(size, fold, make, out, wall, roof, own, cab_roof, frame_z, gap)
    if pose == "legs":
        return Stance(site, zero, out, ALL)
    if pose == "unfold":
        q = [88.0, 118.0, *(34.0 for _ in range(a.n - 2))]
        p = R.Pose(turn, tuple(q), 0.0)
        why = R.allowed(site, turn) or R.clear(site, p)
        return Stance(site, p if not why else zero, out, ALL, "" if not why else why if why[0].isupper() else f"The arm cannot unfold there: {why}")
    t = np.radians(turn)
    d = far if far is not None else plan["far"]
    try:
        p = R.reach(site, (-d * np.cos(t), -d * np.sin(t), high if high is not None else plan["high"]), own)
    except R.CannotReach as e:
        return Stance(site, zero, out, ALL, str(e))
    return Stance(site, p, out, ALL)


def fold_of(v) -> str:
    return "roll" if v.drum == "yes" else v.fold


def legs_of(v) -> str:
    return "slide" if v.drum == "yes" else v.legs


def of(v) -> Stance:
    return stance(int(v.size), fold_of(v), legs_of(v), v.support, v.pose, float(v.hose), v.turn, v.reach, v.lift, v.wall_at, v.wall_high, round(v.cab_roof, 3), round(v.frame_z, 3), round(max(.05, v.gap), 3))


# --------------------------------------------------------------------------------------------- drawn
FAINT = ("BOOM CHEEK", "HOPPER SIDE INSIDE", "HOPPER INSIDE", "HOPPER RIM", "HOPPER LIP", "LIP FLAT", "DECK WALL", "LID EDGE", "WALKWAY EDGE", "FRONT DECK EDGE", "HAND RAIL", "REAR BEAM ARM", "CONTOUR TAPE",
         "DELIVERY CYLINDER", "DRIVE CYLINDER", "AGITATOR", "LEG POST", "RAM ROD", "LEG BOX")


def make(v):
    size, fold, st = int(v.size), fold_of(v), of(v)
    a, q, b, legs = PA.arm(size, fold), st.pose.q, Works(v), legs_of(v)
    b.keep = ("BOOM", "BOOM FLANGE", "BOOM CHEEK", "BOOM LINK", "BOOM ROCKER", "BOOM ROOT", "CONCRETE PIPE", "RAM ROD", "RAM BARREL", "JACK TUBE", "JACK LEG", "JACK FOOT", "TIMBER", "TURRET CHEEK", "HAND RAIL", "HOPPER RIM", "END HOSE")
    pipe = {"paint": "body", "steel": "worn_steel", "galv": "galv"}[v.pipe]
    work = v.pose not in ("road",)
    TR.deck(b, v, size, fold, legs, pipe)
    TR.legs(b, v, size, fold, legs, {n: float(n in st.out) for n in NODES}, {n: float(n in st.down) for n in NODES})
    TR.hopper(b, v, size, fold, work, v.drum != "yes")
    TR.rear_end(b, v, size, fold, work, v.drum == "yes")
    if v.drum == "yes":
        DR.draw(b, v, size, fold)
    with b.move("turret", (PA.TURRET, 0, 0), "z", PA.TURN, st.pose.turn):
        TR.turret(b, a, q, pipe)
        LK.Boom(b, a, q, st.pose.hose, pipe).draw(lambda: TR.ram_ear(b, a))
    L = PS.length(size, fold)
    if v.lights == "yes":
        g = TR.rear(size, fold)
        b.beacon(g["h0"] + .16, .93, 1.135, "body_beacon")                      # (on the control stand's roof: the arm lies low over the walkway of the long ones)
        if v.drum != "yes":
            b.work_lamp(g["h0"] - .20, .80, 1.24, "hopper_work", (-1, 0, -.75))
            b.pipe("LAMP STAY", "galv", [(g["h0"] - .20, TR.RAIL_Y, 1.16), (g["h0"] - .20, .80, 1.16)], .012, 8)
    hf, hr = PS.hinges(size, fold)
    y = PS.HINGE_Y + .152 if legs == "swing" else 1.0
    if legs == "swing" and not st.out:
        b.tape(1.35, hf - .25, y + .024, .27, .035)
    b.side_markers(1.05, .13, 1.35, L - 2.3)
    folded = v.pose in ("road", "legs") or bool(st.why)
    low = min((s[:, 1] - s[:, 2]).min() for s in a.skeleton(PA.folded(a)))
    b.boxes = [((L - .3, 2.2, .72), (-L / 2, 0, .50)), ((.9, .75, 1.6), (-PA.TURRET, 0, 1.75)), ((1.0, 1.5, .5), (-(L - .75), 0, .20))]
    if folded:
        b.boxes.append(((a.rear - .4, 1.0, PA.TOP - low), (-(a.rear + .8) / 2, 0, (PA.TOP + low) / 2)))
    else:
        t = np.radians(st.pose.turn)
        P = a.at(np.array(q))
        for p, r, w in zip(P, P[1:], a.root):                                   # (from far off: slabs along the arm, cut short)
            m = max(1, round(float(np.hypot(*(r - p))) / 1.2))
            for i in range(m):
                c = p + (r - p) * (i + .5) / m
                b.boxes.append(((1.0, .6, float(w) + .5) if abs(r[0] - p[0]) > abs(r[1] - p[1]) else (float(w) + .4, .6, 1.2), (-PA.TURRET - c[0] * np.cos(t), -c[0] * np.sin(t), float(c[1]))))
    m = b.done(1)
    if v.level == "light":                                                      # (inside something, or thinner than a hand)
        m.parts = [p for p in m.parts if p.lamp or not p.name.startswith(FAINT) and not (p.name == "LEG BEAM" and "front" + p.node[-2:] not in st.out or
                                                                                          p.name == "JACK LEG" and p.node.split("_")[-1] not in st.down)]
    for p in m.parts:
        if p.mat != "body":
            continue
        if p.name.startswith(("BOOM", "RAM", "LIFTING")) and p.node not in ("body",) or p.name.startswith("PIPE BRACKET"):
            p.zone = 4
        elif p.name.startswith(("CONCRETE PIPE", "PIPE CLAMP", "HOSE ELBOW", "DELIVERY LINE")):
            p.zone = 5
        elif p.name.startswith(("LEG", "JACK")):
            p.zone = 6
        elif p.name == "PANEL FIELD":
            p.zone = 0 if v.panel == "cab" else 5 if v.panel == "pipe" else 6
    return m


# --------------------------------------------------------------------------------------------- what the truck asks
def long(own) -> float:
    return PS.length(int(own.get("size") or 42), "roll" if own.get("drum") == "yes" else own.get("fold") or "both")


def side_of_arm(v, k=0):
    """The stretch of section k where a name has room: from, to (metres from its root), the middle line there, half its height."""
    a = PA.arm(int(v.size), fold_of(v))
    b, L = a.bones[k], float(a.long[k])
    x0, x1 = float(b[2 if len(b) < 12 else 6, 0]) + .5, L - 7.2 * float(a.tip[k])
    m = (x0 + x1) / 2
    return x0, x1, float(np.interp(m, b[:, 0], b[:, 1])), float(np.interp(x1, b[:, 0], b[:, 2]))


def spots(v):
    """Where the user's own logo goes: on both sides of the first two sections, on the hopper behind."""
    a = PA.arm(int(v.size), fold_of(v))
    if v.pose != "road":
        return []
    J, X, N = a.frames(PA.folded(a))
    out = []
    for k in (0, 1):
        x0, x1, n, h = side_of_arm(v, k)
        c = J[k] + X[k] * (x0 + (x1 - x0) * .5) + N[k] * n
        w = float(a.wide[k]) + .002
        u = X[k] if X[k][0] > 0 else -X[k]
        for s in (1, -1):                                                       # (on the left one reads to the rear, on the right to the front)
            out.append(Spot("boom", (-PA.TURRET - float(c[0]), s * w, float(c[1])), (-s * float(u[0]), 0.0, s * float(u[1])), (float(u[1]), 0.0, float(u[0])), min(x1 - x0, 4.6), 1.42 * h, ("flat",), f"boom_{k + 1}"))
    g = TR.rear(int(v.size), fold_of(v))
    out.append(Spot("hopper", (-(g["h1"] + .03), 0.0, .355), (0.0, -1.0, 0.0), (0.0, 0.0, 1.0), 1.1, .13))
    return out


def letters(v):
    """A name on A, left and right."""
    a = PA.arm(int(v.size), fold_of(v))
    if v.pose != "road":
        return []
    x0, x1, n, h = side_of_arm(v)
    z = float(a.joints[0, 1]) + n
    return [["side", -(PA.TURRET + x0), -(PA.TURRET + x1), z - .68 * h, z + .68 * h, 0.0]]


def check(v, lay):
    st, L = of(v), PS.length(int(v.size), fold_of(v))
    for d, text, fields in ((PS.FRONT_JACK[0], "The pump's front legs hang where a wheel turns: a shorter cab fits", ("cab", "axles", "behind", "body")),
                            (L - PS.REAR_JACK, "The pump's rear legs hang where a wheel turns: other axles fit", ("axles", "wheelbase", "body"))):
        if any(abs(x - lay.body_front + d) < lay.tyre[0] + .17 for x, *_ in lay.xs):
            return ((text, fields),)
    if v.drum == "yes" and int(v.size) != 24:
        return (("Only the 24 m pump has room for its own mixer drum under the arm", ("body_size", "body_drum", "body")),)
    return ((st.why, ("body_pose", "body_turn", "body_reach", "body_lift", "body_support", "body_wall_at", "body_wall_high")),) if st.why else ()


def far(v) -> float:
    """At work it reaches further than the truck is long; the sizes for the road do not count then."""
    return PA.arm(int(v.size), fold_of(v)).reach if v.pose not in ("road", "legs") else 0.0


def follows(v) -> dict:
    """Which moving parts go along with a joint by a table: ``pump_look.followers``."""
    return LK.followers(PA.arm(int(v.size), fold_of(v)))


NAMES = {"turret": "Turret", **{f"boom_{k + 1}": f"Arm, section {'ABCDEF'[k]}" for k in range(6)}, "end_hose": "End hose", "hopper_lid": "Hopper lid", "agitator": "Agitator", "drum": "Mixer drum",
         **{f"outrigger_{p}{s}": f"{w} {h} leg out" for p, w in (("front", "Front"), ("rear", "Rear")) for s, h in ((".L", "left"), (".R", "right"))},
         **{f"outrigger_beam_{k}{s}": f"Front {h} leg, beam {k}" for k in (1, 2) for s, h in ((".L", "left"), (".R", "right"))},
         **{f"outrigger_jack_{p}{s}": f"{w} {h} foot down" for p, w in (("front", "Front"), ("rear", "Rear")) for s, h in ((".L", "left"), (".R", "right"))}}


def _ready(key, label, cab, body, boom=None, pipe=None, legs=None, **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": body, **({"vessel": boom} if boom else {}), **({"second": pipe} if pipe else {}), **({"works": legs} if legs else {}), **more}, {})


READY = (
    _ready("white_all", "White, all of it", "RAL 9016", "RAL 9016", frame="RAL 7043"),
    _ready("grey_yellow", "White cab, dark grey arm, yellow pipe and legs", "RAL 9010", "RAL 7016", "RAL 7016", "RAL 1003", "RAL 1003", frame="RAL 7021"),
    _ready("red_white", "Red, the arm white", "RAL 3020", "RAL 3020", "RAL 9016", "RAL 3020", "RAL 9016", frame="RAL 7021"),
    _ready("blue_white", "Blue cab, white arm, blue pipe", "RAL 5005", "RAL 9016", "RAL 9016", "RAL 5005", "RAL 5005", frame="RAL 7043"),
    _ready("green_grey", "Green and light grey", "RAL 6029", "RAL 7035", "RAL 7035", "RAL 6029", "RAL 6029", frame="RAL 7043"),
    _ready("orange_black", "Orange, the arm black", "RAL 2004", "RAL 2004", "RAL 9005", "RAL 2004", "RAL 2004", frame="RAL 9005"),
    _ready("yellow_grey", "Yellow, grey legs and pipe", "RAL 1021", "RAL 1021", "RAL 1021", "RAL 7037", "RAL 7037", frame="RAL 7037"),
    _ready("lime_graphite", "Graphite with a lime pipe", "RAL 7024", "RAL 7024", "RAL 7024", "RAL 6018", "RAL 7024", frame="RAL 9005"),
)

O = Option
MODULE = Body("concrete_pump", "Concrete pump", make, weight=0, version=2, hangs=.90, over=1.05, lamps_out=True, length=(6.9, 12.3, .05, 9.4), long=long, special=lambda own: int(own.get("size") or 42) > 42, clear=.02, beside=lambda v: ((PS.FRONT_JACK[0] - .22, PS.FRONT_JACK[0] + .22),), high=lambda v: PA.TOP + .015, width=lambda v: 2.50,
              usual={"rear": ("lamps",), "left": ("side_locker",), "right": ("side_locker",)}, gives=("closed", "pump"), least=lambda v: 2.4 * DR.CUBES if v.drum == "yes" else .3, standing=lambda v: v.pose != "road", reach=far,
              fields=(Field("size", "Reach upwards", tuple(O(str(s), f"{s} m", w) for s, w in ((42, 6), (24, 3), (28, 3), (36, 6), (52, 2), (60, 1)))),
                      Field("fold", "The arm folds", (O("both", "Rolled in, then zigzag", 6), O("roll", "Rolled in", 4), O("z", "Zigzag", 3))),
                      Field("pose", "Stands", (O("road", "Folded for the road", 9), O("legs", "On its legs, the arm folded", 0), O("unfold", "Unfolding", 0), O("work", "Over a wall", 0), O("low", "Low under a roof", 0),
                                               O("far", "As far as it goes", 0), O("point", "Hose at a place (the numbers below)", 0))),
                      Field("legs", "Front legs", (O("swing", "Swing out, then slide", 6), O("curve", "Slide out in a bow", 5))),
                      Field("drum", "Own mixer drum", (O("no", "None", 9), O("yes", f"{DR.CUBES} m³, on the 24 m pump", 0))),
                      Field("support", "Legs at work", (O("full", "Both sides out", 9), O("left", "Only the left side out: narrow", 0), O("right", "Only the right side out: narrow", 0))),
                      Number("turn", "At work: arm turned from the rear, + to the right", -180, 180, 5, "°"),
                      Number("reach", "At work: hose from the turret", 3, 56, .5),
                      Number("lift", "At work: hose above the ground", 0, 56, .5),
                      Number("wall_at", "At work: a wall stands this far from the turret", 3, 50, .5),
                      Number("wall_high", "At work: the wall's height", 1, 30, .5),
                      Field("panel", "Field on the legs' panels", (O("cab", "In the cab's colour", 6), O("plain", "None", 3), O("pipe", "In the pipe's colour", 1))),
                      Field("hose", "End hose", (O("3", "3 m", 6), O("4", "4 m", 4), O("2", "2 m", 1))),
                      Field("pipe", "Concrete pipe", (O("paint", "Painted", 7), O("steel", "Bare steel", 2), O("galv", "Galvanised", 1))),
                      Field("lights", "Beacon and work light", (O("yes", "Yes", 6), O("no", "None", 1))),
                      Field("used", "Dried concrete", (O("worked", "Some", 6), O("new", "None: new", 2), O("caked", "Much", 2)))),
              check=check, mass=lambda v: MASS[int(v.size)] + (1.8 if v.drum == "yes" else 0), asks=("bed", "frame_z", "cab_roof", "gap"), letters=letters, spots=spots, logo_at=("boom", "hopper"), ready=READY,
              painted={"vessel": "Arm", "second": "Concrete pipe", "works": "Legs"})
