"""What an axle hangs on (tasks 0883e, 0896b): every kind of spring with its arms, rods, brackets and dampers. x = 0 the axle's middle, z = 0 the road.

``KINDS`` = the kinds with what each brings: ``Kind.travel`` (metres down and up from where it stands), ``sinks`` (metres the frame comes down
with a full load), ``mass`` (tonnes more than air on four bellows, an axle). ``springs(b, v, z)`` draws the one ``v.springs`` says.

**What moves.** A leaf cannot bend in the rig, so it is drawn in two halves that turn on their eyes and meet in the clamp; a bellow's piston
goes up into its bag; arms and rods turn on their pin at the frame. Each such piece is a node of its own ("leaf_front.L", "arm.R", "stay" …), and
``hung(v)`` says for each where it is pinned and which point of it goes with the axle (``truck_rig.suspension`` hands that to the rig).
Everything is drawn between ``v.axle_z`` and ``v.frame_z``: a loaded truck has a lower frame, so its leaves are flatter and its bellows shorter.
Real ones: ``tasks/0896/REF-axles.md``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..kit import SIDE, plate, revolve, rounded, tube
from . import _steel as S
from ._steel import rbox
from .rails import BAG, HIGH, MID, WIDE

RAIL = .385                                                           # the middle of a rail: the springs stand under it
DAMP = (.20, .490, -.02)                                              # the damper's lower eye: x, y, above the axle
PACK = .492                                                           # … of two axles on one pack beside it, clear of its bracket
PIN = .200                                                            # the king pin stands this far inside the tyre's middle


@dataclass(frozen=True)
class Kind:
    label: str
    travel: tuple                       # metres the axle may go down and up from where it stands empty
    sinks: float = 0.0                  # metres the frame comes down with a full load; 0 = it is held level
    mass: float = 0.0                   # tonnes more than air springs, an axle (estimates)
    air: bool = False
    rise: float = 0.0                   # metres an empty frame stands higher than on air: a full load brings it down again
    pair: tuple = ()                    # the same for two axles that share a beam or a pack


KINDS = {
    "air": Kind("Air, four bellows an axle", (.10, .08), air=True),
    "air_two": Kind("Air, two bellows an axle", (.11, .08), mass=-.03, air=True),
    "steel": Kind("Steel, parabolic leaves", (.09, .08), .050, 0.0, rise=.04, pair=(.12, .10)),
    "leaves": Kind("Steel, leaves in a pack", (.07, .07), .040, .12, rise=.04, pair=(.11, .09)),
    "rubber": Kind("Rubber blocks on a walking beam", (.10, .08), .015, .06, pair=(.10, .08)),
    "hydraulic": Kind("Hydraulic, with levelling", (.13, .11), mass=.09),
    "independent": Kind("Independent, double arms on air", (.10, .09), mass=.04, air=True)}



def arm_drop(v) -> float:
    """How far under the rail an arm is pinned: deep, and deeper under a raised frame, so that it lies nearly level and an axle that goes up does not pull at it."""
    under = v.frame_z - HIGH
    if not v.lead and v.springs == "air":
        # Below the forward spring seat even with the beam at rebound.
        return round(under - v.axle_z + .19, 4)
    return round(max(.12, under - v.axle_z - .13) if v.lead else max(.22, under - v.axle_z - .03), 4)


def pin_y(v) -> float:
    return round(v.track - PIN - (.02 if not v.lead else 0), 4)


def heights(v) -> dict:
    """The heights drawing and rig share: the frame's lower edge, the springs' eyes and seats."""
    z, under = v.axle_z, v.frame_z - HIGH
    out = {"under": under, "low": z - (.03 if v.lead else .05 if v.pusher else .115)}
    if v.springs in ("steel", "leaves"):
        out["half"] = .80 if v.lead else .74
        out["seat"] = z - .155 + .087 if v.lead and not v.driven else z + (.145 if v.lead else .085)
        out["eye"] = max(under - (.075 if v.lead else .042), out["seat"] + .04)
    return out


def steady_tip(v, side):
    """The front arm passes below the track rod. Keep its 21 mm radius clear of the road on small wheels."""
    z = v.axle_z - (.232 if v.lead else .165 if v.driven else .12)
    return (-.155, side * .225, max(.166, z))


def hung(v) -> dict:
    """{node: {"at": where it is pinned, "to": its point that goes with the axle, "on": "body"; "bends": a spring, stiff here}} – the left ones ("….L"); the right ones are their mirror."""
    z, zf, h = v.axle_z, v.frame_z, heights(v)
    under, low, y = h["under"], h["low"], RAIL + .02
    if v.springs == "independent":
        return {}                                                     # (its arms are the rig's own kind: ``points``)
    out = {}

    def add(node, at, to, on="body", bends=False):
        out[node] = {"at": at, "to": to, "on": on, "bends": bends}

    def turns(y, back):                                               # an end of the stabiliser
        add("steady.L", (-back, .225, z - .215), steady_tip(v, 1))
    k = v.springs
    if k in ("steel", "leaves", "rubber") and v.partner:
        P, w, yy, pin = v.partner, 1 if v.partner < 0 else -1, .470 if k == "rubber" else PACK, z - (.02 if k != "rubber" else .165)
        add("pack.L", (P, yy, pin), (0.0, yy, pin), bends=k != "rubber")
        if k != "rubber":
            add("rod.L", (P + w * .10, yy, z - .18), (w * .02, yy, z - .20))
        add("rod_up", (P + w * .10, 0.0, z + .243), (w * .02, 0.0, z + .27))
        return out
    if k in ("steel", "leaves"):
        add("leaf_front.L", (h["half"], RAIL, h["eye"]), (0.0, RAIL, h["seat"] + .06), bends=True)
        add("leaf_rear.L", (-h["half"], RAIL, h["eye"]), (0.0, RAIL, h["seat"] + .06), bends=True)
        turns(RAIL + .09, .42)
        return out
    if v.lead:
        add("arm.L", (.66, RAIL, under - arm_drop(v)), (.03, RAIL, z - .13))
        turns(.47, .36)
        return out
    add("arm.L", (MID, y, under - arm_drop(v)), (BAG - .17 if k == "air" else .10, y, z - .155 if k == "air" else low - .015))
    if v.driven:
        add("stay", (.72, 0.0, zf - .315), (.03, 0.0, top_of(v) + .040))
    else:
        add("panhard", (-.12, .34, under + .02), (-.12, -.40, z + .03))
    turns(RAIL + .10, BAG + .20)
    return out


def top_of(v) -> float:
    """The upper side of a driven housing with the stay's seat on it."""
    return v.axle_z + (.235 if v.final != "hub" else .165)


def points(v) -> dict:
    """What the rig needs to know, on the left: king pin, the damper's ends, the track rod's end; of an independent axle its arms."""
    z, y, zf = v.axle_z, pin_y(v), v.frame_z
    if v.springs == "independent":
        a = ARMS
        out = {"lca_in_f": [a["x_low"], a["in_low"], z + a["low"]], "lca_in_r": [-a["x_low"], a["in_low"], z + a["low"]], "lca_out": [0.0, a["out"], z + a["low"]],
               "uca_in_f": [a["x_up"], a["in_up"], z + a["up"]], "uca_in_r": [-a["x_up"], a["in_up"], z + a["up"]], "uca_out": [0.0, a["out"] - .012, z + a["up"]],
               "tie_in": [a["rack"], a["tie"], z + a["rack_z"]], "tie_out": [a["rack"], a["out"] - .02, z + a["rack_z"]],
               "spring_low": [.07, .53, z + a["low"] + .045], "spring_top": [.07, WIDE + .065, zf - .05]}
        return out
    back = -1 if v.lead else 1
    # On steel front springs the damper stands upright beside the exhaust bend.
    upright = v.springs == "hydraulic" or (v.first and v.springs == "steel")
    # With dual tyres hang the shock on the inside of the channel,
    # clear of its lower flange even at full suspension travel.
    low, high = (.195, .195) if v.twin else (DAMP[1], WIDE + .055)
    out = {"spring_low": [back * DAMP[0], low, z + DAMP[2]], "spring_top": [back * DAMP[0] * (1.0 if upright else 1.5), high, zf - .07]}
    if v.twin:
        out["spring_top"][0] = .37 if v.through else .31
    if v.steered:
        out.update(kingpin=[0.0, y, z - .10], kingpin_top=[0.0, y - .012, z + .10], tie_out=[-.20, y - .03, tie_height(v)])
    return out


def tie_height(v):
    """The steering arm on a tag drops below the trailing spring beam."""
    if v.lead or "to_axle" in v._got:
        return v.axle_z - .09
    # The clamp reaches 74 mm below the pin. Shorten the drop on small wheels.
    return max(.220, v.axle_z - .198)


def travel(v) -> tuple:
    """(down, up) in metres from where it stands now: a loaded spring has less left on its way up."""
    k = KINDS[v.springs]
    if v.springs in ("air", "air_two"):
        # A lifted axle has already used part of the bellows stroke.
        foot = (-.010 if v.driven else -.0675) if v.lead else (-.024 if v.springs == "air" else -.044)
        height = v.frame_z - HIGH - .012 - v.axle_z - foot
        scale = min(1., (height - .065) / sum(k.travel))
        return tuple(round(t * scale, 4) for t in k.travel)
    return k.pair if v.partner and k.pair else k.travel


# --------------------------------------------------------------------------------------------- what several kinds use
def hanger(b, x, s, under, drop, wide, y=None):
    """A cast bracket on the rail's outside that reaches down to the eye of an arm or a spring."""
    c = b.v.close
    w = wide / 2
    o = rounded([(x - w, under + .16), (x + w, under + .16), (x + w, under + .02), (x + .045, under - drop - .045), (x - .045, under - drop - .045), (x - w, under + .02)], [.02, .02, .04, .045, .045, .04], 3 if c else 1)
    b.add(S.bracket("SPRING HANGER", "castiron", o, *sorted((s * WIDE, s * (WIDE + .020))), bevel=.003 if c else 0))
    if not b.near:
        return
    b.add(S.bracket("SPRING HANGER", "castiron", rounded([(x - .06, under - .002), (x + .06, under - .002), (x + .045, under - drop - .045), (x - .045, under - drop - .045)], .03, 2), *sorted((s * (WIDE - .100), s * (WIDE - .085))), bevel=0),
          rbox("SPRING HANGER", "castiron", (wide * .9, .115, .016), (x, s * (WIDE - .05), under - .008), .003, 1))
    if c:
        b.add(tube("SPRING HANGER PIN", "steel", [(x, s * (WIDE - .115), under - drop), (x, s * (WIDE + .034), under - drop)], .017, 10),
              S.bolts("SPRING HANGER NUT", "steel", [(x, s * (WIDE + .020), under - drop)], (0, s, 0), .036, .022),
              S.bolts("FRAME BOLT", "chassis", [(x + dx, s * (WIDE + .020), under + z) for dx in (-w + .028, w - .028) for z in (.13, .055)] + [(x, s * (WIDE + .020), under + .095)], (0, s, 0), .024, .015))


def steady(b, z, way, y, c, under, back=.36):
    """The stabiliser: a bent round bar behind the axle, its ends linked to the frame."""
    if not b.near:
        return
    x = way * back
    # Cross under the shaft. Turn the arms inside the bellows and connect
    # their eyes to the moving housing on short drop brackets.
    low = z - .215
    b.add(tube("STABILISER", "chassis", [(x, -.37, low), (x, .37, low)], .021, 10 if c else 5))
    for s, side in ((1, "L"), (-1, "R")):
        tip = steady_tip(b.v, s)
        b.add(tube("STABILISER", "chassis", [(x, s * .225, low), (x + .06, s * .225, low), tip],
                   .021, 10 if c else 5, f"steady.{side}"),
              tube("STABILISER CLEVIS", "chassis", [(-.04, s * .225, z - .04), tip], .023, 8, "beam"))
    # Leave the inside edge of the rail clear for the retarder hoses.
    eye = .347 if b.v.first else .325
    for s in (1, -1):                                                 # a link a side, up to an eye under the rail; it stays with the frame, the bar's arms turn
        lo, up = (x, s * .37, low), (x, s * .37, under - .045)
        if c:
            b.add(*S.rod("STABILISER LINK", "chassis", lo, up, .013, "body", 10, .030, "x"), S.bracket("STABILISER EYE", "chassis", rounded([(x - .040, under), (x + .040, under), (x + .025, under - .065), (x - .025, under - .065)], .012, 2), *sorted((s * eye, s * (eye + .007)))),
                  rbox("STABILISER EYE", "chassis", (.09, .075, .008), (x, s * .365, under - .004), .002, 1), tube("STABILISER PIN", "steel", [(x, s * .322, under - .045), (x, s * .405, under - .045)], .010, 8))
        else:
            b.add(tube("STABILISER LINK", "chassis", [lo, (up[0], up[1], under)], .016, 4))


def ears(b, x, y, z0, z1, c, w=.050):
    """A fork on an axle for a rod's eye at (x, y, z1); it stands on the axle at z0."""
    d = .035 if z1 > z0 else -.035
    o = [(x - w - .02, z0), (x + w + .02, z0), (x + w * .8, z1 + d), (x - w * .8, z1 + d)]
    for q in (-.049, .049) if c else (0,):
        b.add(S.bracket("ROD BRACKET", "castiron", rounded(o, .02, 2) if c else o, y + q - .006, y + q + .006, node="beam"))
    if c:
        b.add(S.bolts("ROD BRACKET NUT", "steel", [(x, y + .055, z1)], (0, 1, 0), .034, .020, "beam"))


def stay(b, v, c):
    """The V-shaped stay: from the top of the axle to both rails; it holds the axle across and against turning over."""
    zf, on = v.frame_z, top_of(v)
    top = (0.0, 0.0, on + .040)
    b.add(rbox("V-STAY SEAT", "castiron", (.15, .15, .06), (0, 0, on), .02, 1, "beam"))
    for s in (1, -1):
        b.add(*S.rod("V-STAY", "castiron", (.72, s * .33, zf - .315), (.03, s * .035, top[2]), .027, "stay", 12 if c else 6, .042, "z", c))
        # On the fully plumbed truck the flange carries the bracket
        # underneath. Its upper web must leave the cable channel open.
        low = v._got.get("plumbed")
        b.add(rbox("V-STAY BRACKET", "chassis", (.105, .10, .075 if low else .145),
                   (.72, s * .36, zf - (.307 if low else .272)), .009, 1))
    b.add(S.turned("V-STAY EYE", "castiron", [(0, 0), (.058, 0), (.062, .006), (.062, .064), (.058, .07), (0, .07)], (0, 0, top[2] - .035), (0, 0, 9), 18 if c else 8, node="beam"))
    if c:
        b.add(S.bolts("V-STAY BOLT", "steel", [(0, 0, top[2] + .035)], (0, 0, 1), .046, .026, "beam"))


def across(b, v, c, z1):
    """The rod that holds an axle sideways when there is no V-shaped stay: from the left rail to the right end of the axle."""
    b.add(*S.rod("PANHARD ROD", "castiron", (-.12, -.40, z1), (-.12, .34, heights(v)["under"] + .02), .022, "panhard", 10 if c else 6, .036, "x", c))


def dampers(b, v, z, c):
    if not b.near:
        return
    p = points(v)
    for s, side in ((1, ".L"), (-1, ".R")):
        a, e = [np.array(p[k]) * [1, s, 1] for k in ("spring_low", "spring_top")]
        b.add(*S.damper(a, e, .034, ("damper_low" + side, "damper_high" + side), 14 if c else 7, c, rebound=travel(v)[0]))
        if v.twin:
            b.add(rbox("DAMPER BRACKET", "castiron", (.17, .05, .05), (a[0] * .64, a[1], a[2] - .02), .006, 1, "beam"))
        elif v.springs != "independent":
            b.add(rbox("DAMPER BRACKET", "castiron", (.07, .055, .05), (a[0], a[1] - s * .032, a[2] - .005), .012, 1 if c else 0, "beam"))
        damper_top(b, a if v.springs != "independent" else None, e, s, c)


def damper_top(b, a, e, s, c):
    if c:
        outward = -s if abs(e[1]) < WIDE else s
        b.add(S.bracket("DAMPER BRACKET", "castiron", rounded([(e[0] - .06, e[2] - .06), (e[0] + .06, e[2] - .06), (e[0] + .05, e[2] + .05), (e[0] - .05, e[2] + .05)], .02, 2), *sorted((s * WIDE, s * (WIDE + .016)))),
              tube("DAMPER PIN", "steel", [(e[0], s * WIDE, e[2]), (e[0], e[1] + outward * .045, e[2])], .013, 8),
              S.bolts("DAMPER NUT", "steel", [(e[0], e[1] + outward * .030, e[2])], (0, outward, 0), .026, .016), *([S.bolts("DAMPER NUT", "steel", [(a[0], a[1] + s * .030, a[2])], (0, s, 0), .026, .016, "beam")] if a is not None else []),
              S.bolts("FRAME BOLT", "chassis", S.pattern(e[0], e[2] - .005, .075, .065, s * (WIDE + .016)), (0, s, 0), .018, .012))


# --------------------------------------------------------------------------------------------- air
def bag_plate(b, d, y, s, under):
    """The plate under the rail a bellow is bolted to, with its air fitting."""
    b.add(rbox("AIR SPRING BRACKET", "chassis", (.20, .19, .012), (d, s * (y - .01), under - .006), .003, 1), S.bracket("AIR SPRING BRACKET", "chassis", [(d - .09, under), (d + .09, under), (d + .06, under + .12), (d - .06, under + .12)], *sorted((s * WIDE, s * (WIDE + .010)))),
          S.bolts("FRAME BOLT", "chassis", S.pattern(d, under + .065, .075, .06, s * (WIDE + .010)), (0, s, 0), .022, .014),
          S.turned("AIR FITTING", "steel", [(0, 0), (.012, 0), (.012, .02), (0, .02)], (d + .07, s * (y - .05), under - .004), (d + .07, s * (y - .05), under + 1), 8))


def seat(b, d, y, s, z, c):
    if b.near:
        b.add(revolve("AIR SPRING SEAT", "castiron", [(0, .006), (.085, .006), (.095, 0), (.095, -.030), (0, -.034)] if c else [(.09, .006), (.09, -.034)], 16 if c else 8, "z", 32, "beam").moved(t=(d, s * y, z)))


def air_front(b, v, z):
    """One large bellow a side above the beam, a long arm to the front."""
    c, under, low = b.v.close, heights(v)["under"], heights(v)["low"]
    for s, side in ((1, ".L"), (-1, ".R")):
        foot = low+.02 if v.driven else z-.0675
        b.add(*S.bellows(foot, under-.012, (0, s * RAIL), .125, 22 if c else 10, c, "beam", "body", travel(v)))
        if c:
            bag_plate(b, 0., RAIL, s, under)
        front_arm(b, v, z, s, side)
    steady(b, z, -1, .47, c, under)
    dampers(b, v, z, c)


def front_arm(b, v, z, s, side):
    c, under = b.v.close, heights(v)["under"]
    b.add(*S.rod("SUSPENSION ARM", "castiron", (.66, s * RAIL, under - arm_drop(v)), (.03, s * RAIL, z - .13), .028, "arm" + side, 12 if c else 6, .042, close=c))
    hanger(b, .66, s, under, arm_drop(v), .13)


def air_rear(b, v, z):
    """Two bellows on each side under the rail, on a beam that hangs from a bracket before it."""
    c, h = b.v.close, heights(v)
    under, low, y = h["under"], h["low"], RAIL + .02
    at = z - .03
    for s, side in ((1, ".L"), (-1, ".R")):
        zs = [(BAG + .10, at - .035), (BAG - .10, at - .035), (.17, low), (-.17, low), (-BAG + .10, at - .035), (-BAG - .10, at - .035)]
        o = [(x, q) for x, q in zs] + [(x, q - (.050 if abs(x) > .3 else .075)) for x, q in zs[::-1]]
        b.add(S.bracket("SPRING BEAM", "castiron", rounded(o, .025, 2 if c else 1), *sorted((s * (y - .040), s * (y + .040))), node="beam", bevel=.004 if c else 0))
        for d in (BAG, -BAG):
            seat(b, d, y, s, at, c)
            b.add(*S.bellows(at + .006, under - .012, (d, s * y), .135, 18 if c else 10 if b.near else 6, c, "beam", "body", travel(v)))
            if c:
                bag_plate(b, d, y, s, under)
        if b.near:
            b.add(*S.u_bolts(0, s * y, low - .085, z + .11 if v.driven else z + .085, .105, .17, .011, "beam", c))
        b.add(*S.rod("RADIUS ROD", "castiron", (MID, s * y, under - arm_drop(v)), (BAG - .17, s * y, z - .155), .030, "arm" + side, 12 if c else 6, .044, close=c))
        hanger(b, MID, s, under, arm_drop(v), .15)
    hold(b, v, z, BAG + .20)


def hold(b, v, z, back):
    """What holds a rear axle across, its stabiliser and dampers."""
    c = b.v.close
    if v.driven:
        stay(b, v, c)
    else:
        across(b, v, c, z + .03)
    steady(b, z, -1, RAIL + .10, c, heights(v)["under"], back)
    if v.springs != "hydraulic":
        dampers(b, v, z, c)


def air_two(b, v, z):
    """One bellow a side behind the axle, on an arm shaped like a flat Z that is clamped to the axle and pinned to a bracket before it."""
    c, h = b.v.close, heights(v)
    under, low, y = h["under"], h["low"], RAIL + .02
    at = z - .05
    for s, side in ((1, ".L"), (-1, ".R")):
        t = np.linspace(0, 1, 9 if c else 4)
        x = .14 + (-BAG - .11 - .14) * t                              # the arm's rear half, clamped under the axle, drops to the bellow's seat
        q = low - .015 + (at - .045 - low + .015) * (3 * t ** 2 - 2 * t ** 3)
        th = .046 - .014 * t
        b.add(plate("SPRING ARM", "chassis", np.r_[np.c_[x, q + th / 2], np.c_[x, q - th / 2][::-1]], SIDE, *sorted((s * (y - .050), s * (y + .050))), .003 if c else 0, "beam"))
        x = np.array([MID, MID - .10, .30, .10])                      # … and its front half turns on the pin
        q = np.array([under - arm_drop(v), under - arm_drop(v) - .012, low + .010, low - .015])
        if c:
            k = np.linspace(0, 1, 9)
            x, q = MID + (.10 - MID) * k, under - arm_drop(v) + (low - .015 - under + arm_drop(v)) * (3 * k ** 2 - 2 * k ** 3)
        th = np.linspace(.026, .046, len(x))
        b.add(plate("SPRING ARM", "chassis", np.r_[np.c_[x, q + th / 2], np.c_[x, q - th / 2][::-1]], SIDE, *sorted((s * (y - .050), s * (y + .050))), .003 if c else 0, "arm" + side))
        if c:
            b.add(*S.eye("SPRING ARM EYE", "chassis", (MID, s * y, under - arm_drop(v)), .040, .10, node="arm" + side))
        seat(b, -BAG, y, s, at, c)
        b.add(*S.bellows(at + .006, under - .012, (-BAG, s * y), .150, 22 if c else 10 if b.near else 6, c, "beam", "body", travel(v)))
        if c:
            bag_plate(b, -BAG, y, s, under)
        if b.near:
            b.add(rbox("SPRING CLAMP", "castiron", (.24, .13, .040), (0, s * y, low - .060), .010, 1, "beam"), *S.u_bolts(0, s * y, low - .090, z + .11 if v.driven else z + .085, .125, .17, .012, "beam", c))
        hanger(b, MID, s, under, arm_drop(v), .17)
    hold(b, v, z, BAG + .20)


# --------------------------------------------------------------------------------------------- leaves
def half_leaf(name, x0, x1, z0, z1, y, w, thick, node, n, bow=.0):
    """Half a spring from its eye (x0, z0), thin, to the clamp (x1, z1), thick: it leaves the clamp level and bends towards its eye."""
    t = np.linspace(0, 1, n)
    x = x0 + (x1 - x0) * t
    z = z1 + (z0 - z1) * (1 - t) ** 1.7
    th = thick[1] + (thick[0] - thick[1]) * np.sqrt(t)
    return plate(name, "chassis", np.r_[np.c_[x, z + th / 2], np.c_[x, z - th / 2][::-1]], SIDE, y - w / 2, y + w / 2, .002 if n > 5 else 0, node)


def leaves(b, v, z):
    """Leaf springs under the rail: a fixed eye before the axle, a shackle behind it. ``steel`` = two or four parabolic leaves with air between
    them; ``leaves`` = a pack of thin ones, each shorter than the one above, held together by clips."""
    c, h = b.v.close, heights(v)
    under, half, at, eye, y = h["under"], h["half"], h["seat"], h["eye"], RAIL
    pack = v.springs == "leaves"
    count = 7 if pack else 2 if v.lead else 3
    step, thick = (.0135, (.0125, .0115)) if pack else (.034, (.028, .013))
    pile = .012 + count * step if pack else .014 + count * step
    for s, side in ((1, ".L"), (-1, ".R")):
        for way, node in ((1, "leaf_front" + side), (-1, "leaf_rear" + side)):
            for k in range(count if b.near else 1):
                top = at + .020 + (count - 1 - k) * step
                if pack:                                              # each lies against the one above and ends short of it
                    cut = 1 - max(0, k - 1) * (.80 / count)
                    e = top + (eye - top) * cut ** 1.7 - (0 if k == 0 else k * step * (1 - cut ** 1.7))
                    x0 = way * half * cut
                else:
                    x0 = way * (half - k * (.02 if v.lead else .10))
                    e = eye - (0 if k == 0 else .045 * k * (1.0 if v.lead else .8))
                b.add(half_leaf("LEAF SPRING", x0, -way * .004, e, top, s * y, .085, thick, node, 9 if c and not (pack and k > 1) else 4 if c else 3))
                if c and k == 0:
                    b.add(*S.eye("LEAF SPRING EYE", "chassis", (way * half, s * y, eye), .034, .085, node=node))
            if c and pack:                                            # the clips that keep the pack together
                for q in (.42, .66):
                    k = sum(1 for i in range(count) if 1 - max(0, i - 1) * (.80 / count) >= q + .03)
                    zz = at + .020 + (count - 1) * step
                    up = zz + (eye - zz) * q ** 1.7 + .010
                    b.add(rbox("LEAF CLIP", "castiron", (.032, .098, .006), (way * half * q, s * y, up), .002, 1, node), *[rbox("LEAF CLIP", "castiron", (.032, .006, k * step + .010), (way * half * q, s * y + e, up - (k * step) / 2), 0, 0, node) for e in (-.046, .046)])
        if c and not pack:
            b.add(*[rbox("LEAF SPACER", "chassis", (.13, .080, .006), (0, s * y, at + .020 + (count - 1 - k) * step + .017), 0, 0, "beam") for k in range(1, count)])
        if not b.near:
            continue
        b.add(rbox("SPRING CLAMP", "castiron", (.17, .115, .022), (0, s * y, at + pile + .008), .008, 1, "beam"))
        b.add(*S.u_bolts(0, s * y, at - (.15 if v.lead and not v.driven else .26), at + pile + .034, .108, .11, .012, "beam", c))
        hanger(b, half, s, under, under - eye, .14)
        hanger(b, -half - .03, s, under, under - eye - .085 if under - eye > .13 else .0, .14)
        b.add(*[rbox("SPRING SHACKLE", "castiron", (.055, .014, .13), (-half - .012, s * y + q, eye + .035), .012, 1) for q in (-.056, .056)])
        if v.driven:
            b.add(rbox("SPRING SEAT", "castiron", (.18, .115, .05), (0, s * y, at - .016), .01, 1, "beam"))
        b.add(rbox("BUMP STOP", "rubber", (.09, .08, .05), (0, s * y, under - .028), .02, 1))
    steady(b, z, -1, RAIL + .09, c, under, .42)
    dampers(b, v, z, c)


# --------------------------------------------------------------------------------------------- two driven axles on one pack or beam
def bogie(b, v, z):
    """Two driven axles on one pack of leaves that turns on a pin between them: this axle's half of it (``v.partner`` = where the pin is)."""
    c, zf, P = b.v.close, v.frame_z, v.partner
    w, under, y = (1 if P < 0 else -1), zf - HIGH, PACK               # w: from the pin towards this axle
    pin = z - .02
    thin = v.springs == "leaves"
    pack, step = ((10, .0165) if thin else (5, .032)) if b.near else (1, .032)
    top0 = pin + .176
    for s, side in ((1, ".L"), (-1, ".R")):
        for k in range(pack):
            L = abs(P) + .10 - k * (.060 if thin else .13)
            top = top0 + k * step
            t = np.linspace(0, 1, (9 if k < 3 or not thin else 5) if c else 3 if thin else 4)
            x, q = P + w * L * t, top - .045 * t ** 2 * (L / (abs(P) + .1)) ** 2
            th = (.0155 - .001 * t) if thin and b.near else (.026 - .010 * t)
            b.add(plate("LEAF SPRING", "chassis", np.r_[np.c_[x, q + th / 2], np.c_[x, q - th / 2][::-1]], SIDE, *sorted((s * (y - .045), s * (y + .045))), .002 if c else 0, "pack" + side))
        if not b.near:
            continue
        b.add(rbox("SPRING SLIDE", "castiron", (.19, .13, .055), (0, s * y, top0 - .045 - .040), .012, 1, "beam"), *[rbox("SPRING SLIDE", "castiron", (.19, .014, .15), (0, s * y + q, top0 - .055), .006, 1, "beam") for q in (-.062, .062)])
        if thin and c:                                                # rubber under the pack's end
            b.add(rbox("SPRING RUBBER", "rubber", (.15, .10, .022), (0, s * y, top0 - .045 - .012), .006, 1, "beam"))
        yy = s * y                                                    # the rods to the bracket in the middle: two below, one above
        b.add(*S.rod("TORQUE ROD", "castiron", (P + w * .10, yy, z - .18), (w * .02, yy, z - .20), .030, "rod" + side, 12 if c else 6, .044, close=c))
        ears(b, w * .02, yy, z - .05, z - .20, c)
        upper_rod(b, v, z, s, w)
        if P < 0:                                                     # the first of the two brings the bracket and its pin
            member(b, v, z, s)
            o = rounded([(P - .22, zf - .03), (P + .22, zf - .03), (P + .22, under), (P + .13, pin - .24), (P - .13, pin - .24), (P - .22, under)], [.02, .02, .06, .05, .05, .06], 3 if c else 1)
            top = top0 + pack * step
            b.add(S.bracket("BOGIE BRACKET", "castiron", o, *sorted((s * WIDE, s * (WIDE + .024))), holes=[(P - .10, under - .03, .035), (P + .10, under - .03, .035)] if c else (), bevel=.004 if c else 0),
                  S.turned("BOGIE PIN", "castiron", [(0, 0), (.085, 0), (.085, .012), (.10, .016), (.10, .115), (.075, .125), (.070, .135), (0, .135)], (P, s * (WIDE + .010), pin), (P, s * 9, pin), 24 if c else 10),
                  rbox("SPRING CLAMP", "castiron", (.20, .115, .030), (P, s * y, top), .008, 1), rbox("SPRING CLAMP", "castiron", (.18, .100, .10), (P, s * (y + .004), top0 - .066), .010, 1), *S.u_bolts(P, s * y, pin - .03, top + .035, .108, .13, .012, "body", c))
            if c:
                b.add(S.bolts("BOGIE PIN BOLT", "steel", [(P + .055 * math.cos(a), s * (WIDE + .145), pin + .055 * math.sin(a)) for a in np.radians(np.arange(5) * 72 + 18)], (0, s, 0), .017, .012),
                      S.bolts("FRAME BOLT", "chassis", [(P + dx, s * (WIDE + .024), zf + dz) for dx in (-.18, -.09, 0, .09, .18) for dz in (-.06, -.17)], (0, s, 0), .026, .016))


def upper_rod(b, v, z, s, w):
    """The two upper rods of a driven axle that stands on a pivot, to the member between the axles."""
    c, P = b.v.close, v.partner
    b.add(*S.rod("TORQUE ROD", "castiron", (P + w * .10, s * .16, z + .243), (w * .02, s * .16, z + .27), .030, "rod_up", 12 if c else 6, .044, close=c))
    ears(b, w * .02, s * .16, z + (.14 if v.final != "hub" else .07), z + .27, c)


def member(b, v, z, s):
    """… and the member under the frame that they push against."""
    P, under = v.partner, v.frame_z - HIGH
    if s > 0 and b.v.close:
        b.add(rbox("BOGIE MEMBER", "castiron", (.13, .62, .10), (P, 0, z + .235), .012, 1), *[rbox("BOGIE MEMBER", "castiron", (.24, .11, .070), (P, q * .355, under - .035), .010, 1) for q in (1, -1)])


def rubber(b, v, z):
    """Two driven axles on a walking beam: a cast beam a side below them that turns on a pin in the middle; the saddle over the pin carries
    the frame on rubber blocks. This axle's half of it."""
    c, zf, P = b.v.close, v.frame_z, v.partner
    w, under, y = (1 if P < 0 else -1), zf - HIGH, .470
    pin, n = z - .165, 16 if c else 8
    for s, side in ((1, ".L"), (-1, ".R")):
        node = "pack" + side
        st = [(P + w * .01, .052, .095), (P + w * .13, .050, .090), (P + w * .24, .036, .078), (w * .20, .034, .060), (w * .09, .042, .054), (w * -.03, .042, .054), (w * -.065, .034, .034)]
        b.add(S.loft("WALKING BEAM", "castiron", [(x, S.ring(hy, hz, 4.0, n, s * y, pin)) for x, hy, hz in st], "x", 35, node))
        if not b.near:
            continue
        b.add(S.turned("WALKING BEAM EYE", "castiron", [(.030, 0), (.066, 0), (.070, .005), (.070, .105), (.066, .11), (.030, .11)], (0, s * (y - .055), pin), (0, s * 9, pin), n, 30, node))
        b.add(*[S.bracket("AXLE BRACKET", "castiron", rounded([(-.075, z + .02), (.075, z + .02), (.055, pin - .055), (-.055, pin - .055)], .03, 2 if c else 1), *sorted((s * (y + q - .009), s * (y + q + .009))), node="beam") for q in (-.070, .070)])
        if c:
            b.add(tube("WALKING BEAM PIN", "steel", [(0, s * (y - .095), pin), (0, s * (y + .095), pin)], .026, 12, "beam"), S.bolts("WALKING BEAM NUT", "steel", [(0, s * (y + .085), pin)], (0, s, 0), .050, .028, "beam"))
        upper_rod(b, v, z, s, w)
        if P > 0:
            continue
        member(b, v, z, s)                                            # the first of the two brings what stands on the pin
        top = under - .130
        for q in (-.072, .072):                                       # the saddle: two cheeks over the beam, joined on top
            b.add(S.bracket("SADDLE", "castiron", rounded([(P - .24, top), (P + .24, top), (P + .22, top - .075), (P + .085, pin - .07), (P - .085, pin - .07), (P - .22, top - .075)], [.015, .015, .04, .05, .05, .04], 3 if c else 1), *sorted((s * (y + q - .011), s * (y + q + .011))), bevel=.003 if c else 0))
        b.add(rbox("SADDLE", "castiron", (.50, .20, .026), (P, s * y, top - .010), .006, 1),
              S.turned("WALKING BEAM PIN", "castiron", [(0, 0), (.055, 0), (.055, .010), (.040, .016), (.040, .205), (.055, .211), (.055, .221), (0, .221)], (P, s * (y - .110), pin), (P, s * 9, pin), n))
        for x in (-.165, 0.0, .165):                                  # rubber blocks with their steel plates, up to the frame's bracket
            hz = under - .010 - top - .003
            b.add(rbox("RUBBER SPRING", "rubber", (.125, .155, hz), (P + x, s * y, top + .003 + hz / 2), .010, 2 if c else 1))
            if c:
                b.add(*[rbox("RUBBER SPRING PLATE", "steel", (.137, .167, .004), (P + x, s * y, top + .003 + hz * q), 0, 0) for q in (.33, .67)])
        o = rounded([(P - .27, zf - .04), (P + .27, zf - .04), (P + .27, under - .010), (P - .27, under - .010)], .02, 2 if c else 1)
        b.add(S.bracket("BOGIE BRACKET", "castiron", o, *sorted((s * WIDE, s * (WIDE + .022))), bevel=.004 if c else 0), rbox("BOGIE BRACKET", "castiron", (.54, .24, .020), (P, s * (y - .010), under - .010), .004, 1))
        if c:
            b.add(S.bolts("FRAME BOLT", "chassis", [(P + dx, s * (WIDE + .022), zf + dz) for dx in (-.22, -.11, 0, .11, .22) for dz in (-.08, -.21)], (0, s, 0), .026, .016),
                  *[rbox("BOGIE BRACKET", "castiron", (.012, .130, .14), (P + dx, s * (WIDE + .075), under + .062), 0, 0) for dx in (-.165, 0, .165)],
                  S.bolts("WALKING BEAM NUT", "steel", [(P, s * (y + .111), pin)], (0, s, 0), .050, .028))


# --------------------------------------------------------------------------------------------- hydraulic
def hydraulic(b, v, z):
    """A cylinder a side beside the rail, with its gas accumulator on the frame and a rod that tells the valve how high the frame stands."""
    c, h, zf = b.v.close, heights(v), v.frame_z
    under, low, y = h["under"], h["low"], RAIL + .02
    p = points(v)
    for s, side in ((1, ".L"), (-1, ".R")):
        n = 18 if c else 8
        a, e = [np.array(p[k]) * [1, s, 1] for k in ("spring_low", "spring_top")]
        L = S.drawn(e - a)
        up = "damper_high" + side
        b.add(S.turned("SUSPENSION CYLINDER", "chassis", [(0, .02), (.030, .02), (.046, .04), (.055, .055), (.055, L * .60), (.060, L * .60 + .004), (.060, L * .60 + .022), (.044, L * .60 + .028), (0, L * .60 + .028)], a, e, n, 30, "damper_low" + side),
              S.turned("CYLINDER ROD", "chrome", [(0, L * .20), (.036, L * .20), (.036, L - .03), (0, L - .03)], a, e, n, 30, up))
        if c:
            b.add(*S.eye("CYLINDER EYE", "chassis", a, .042, .070, node="damper_low" + side), *S.eye("CYLINDER EYE", "chassis", e, .042, .070, node=up),
                  *[S.turned("CYLINDER BAND", "steel", [(.055, 0), (.059, .001), (.059, .017), (.055, .018)], a + (e - a) * q, e, n, 30, "damper_low" + side) for q in (.20, .42)])
        b.add(rbox("CYLINDER BRACKET", "castiron", (.11, .15, .060), (a[0], a[1] - s * .060, a[2] - .010), .012, 1 if c else 0, "beam"))
        damper_top(b, a, e, s, c)
        if b.near:                                                    # accumulator: a ball of nitrogen on the rail, hose to the cylinder
            x = e[0] + (.21 if v.lead else -.22)
            m = np.array([x, s * (WIDE + .085), zf - .13])
            b.add(revolve("ACCUMULATOR", "chassis", [(0, .068), (.030, .062), (.055, .040), (.066, .012), (.070, .005), (.070, -.005), (.066, -.012), (.055, -.040), (.030, -.062), (0, -.068)], 20 if c else 8, "z", 40).moved(t=m),
                  rbox("ACCUMULATOR BRACKET", "chassis", (.05, .035, .050), (x, s * (WIDE + .017), zf - .13), .004, 1))
            if c:
                b.add(S.turned("ACCUMULATOR VALVE", "steel", [(0, 0), (.014, 0), (.014, .020), (.008, .022), (.008, .034), (0, .034)], m + [0, 0, .066], m + [0, 0, 1], 8),
                      S.hose("SUSPENSION HOSE", "black", [m + [0, 0, -.066], m + [0, s * .010, -.115], (m + a) / 2 + [0, s * .06, -.06], a + (e - a) * .16 + [.0, s * .050, 0]], .009, 6),
                      S.hose("SUSPENSION PIPE", "black", [m + [.02, 0, .064], m + [.07, -s * .02, .075], m + [.10, -s * .06, .060], m + [.10, -s * .10, .050]], .006, 6))
        if v.lead:
            front_arm(b, v, z, s, side)
        else:
            b.add(S.bracket("SPRING BEAM", "castiron", rounded([(-.13, low - .065), (.17, low - .065), (.17, low + .035), (-.13, low + .035)], .025, 2 if c else 1), *sorted((s * (y - .040), s * (y + .040))), node="beam", bevel=.004 if c else 0),
                  *S.rod("RADIUS ROD", "castiron", (MID, s * y, under - arm_drop(v)), (.10, s * y, low - .015), .032, "arm" + side, 12 if c else 6, .046, close=c))
            hanger(b, MID, s, under, arm_drop(v), .15)
            if b.near:
                b.add(*S.u_bolts(0, s * y, low - .085, z + .11 if v.driven else z + .085, .105, .17, .011, "beam", c))
        if b.near:
            b.add(rbox("BUMP STOP", "rubber", (.09, .08, .05), (0, s * RAIL, under - .028), .02, 1))
    if v.lead:
        steady(b, z, -1, .47, c, under)
    else:
        hold(b, v, z, BAG + .20)
    if c:                                                             # levelling: a small lever on the frame, a thin rod down to the axle
        x, q = (-.42, .30) if v.lead else (.30, .28)
        b.add(rbox("LEVEL VALVE", "alu", (.075, .045, .060), (x, q, under + .06), .006, 1), tube("LEVEL LEVER", "steel", [(x, q + .030, under + .055), (x + .13 * (1 if v.lead else -1), q + .030, under + .035)], .006, 6),
              tube("LEVEL ROD", "steel", [(x + .13 * (1 if v.lead else -1), q + .030, under + .035), (x + .16 * (1 if v.lead else -1), q + .030, z + .06)], .005, 6))


# --------------------------------------------------------------------------------------------- independent front wheels
ARMS = {"x_low": .25, "in_low": .295, "low": -.165, "x_up": .17, "in_up": .375, "up": .170, "out": .815, "rack": .335, "rack_z": -.105, "tie": .330}


def independent(b, v, z):
    """No beam: two arms a side from a cross member bolted between the rails, a bellow on the lower one, a steering rack in front."""
    c, zf, a = b.v.close, v.frame_z, ARMS
    under, n = zf - HIGH, 14 if c else 6
    lo, up = z + a["low"], z + a["up"]
    for x in (a["x_low"], -a["x_low"]):                               # the cradle: two tubes across under the engine, an upright each side to the rail
        b.add(rbox("AXLE CRADLE", "castiron", (.085, .56, .070), (x, 0, lo - .006), .018, 2 if c else 1))
    for s, side in ((1, ".L"), (-1, ".R")):
        o = rounded([(-.30, lo - .045), (.30, lo - .045), (.30, lo + .045), (.21, up - .05), (.24, under + .15), (-.24, under + .15), (-.21, up - .05), (-.30, lo + .045)], [.03, .03, .05, .05, .02, .02, .05, .05], 3 if c else 1)
        b.add(S.bracket("AXLE CRADLE", "castiron", o, *sorted((s * .318, s * .338)), holes=[(0, (lo + up) / 2, .075)] if c else (), bevel=.003 if c else 0))
        for low, zz, xi, yi, r, r1 in ((True, lo, a["x_low"], a["in_low"], .033, .046), (False, up, a["x_up"], a["in_up"], .026, .038)):
            node, name = ("lower_arm" if low else "upper_arm") + side, "LOWER ARM" if low else "UPPER ARM"
            for q in (1, -1):
                b.add(tube(name, "castiron", [(q * xi, s * (yi + .045), zz), (q * xi * .55, s * (yi + (a["out"] - yi) * .52), zz), (q * .012, s * (a["out"] - .035), zz)], [r, r * .92, r * 1.05], n, node))
                if c:
                    b.add(*S.eye(name + " EYE", "castiron", (q * xi, s * (yi + .015), zz), r1, .080, "x", node=node))
                    b.add(rbox("ARM BRACKET", "castiron", (.014, .080, r1 * 2.2), (q * (xi + .052), s * (yi + .010 if low else yi - .012), zz), .004, 1), rbox("ARM BRACKET", "castiron", (.014, .080, r1 * 2.2), (q * (xi - .052), s * (yi + .010 if low else yi - .012), zz), .004, 1))
            if b.near:
                b.add(rbox(name + " WEB", "castiron", (xi * 1.25, .10, .016), (0, s * (yi + (a["out"] - yi) * .36), zz), .004, 1, node))
            b.add(S.turned("BALL JOINT", "castiron", [(0, 0), (.036, 0), (.044, .008), (.044, .050), (.030, .062), (0, .062)], (0, s * (a["out"] - (0 if low else .012)), zz - .031), (0, s * a["out"], zz + 9), n, node=node))
        # the bellow stands on the lower arm behind the axle, its plate on a bracket outside the rail
        x, y, foot, top = -.205, .575, z + .055, zf - .165
        b.add(S.turned("SPRING FOOT", "castiron", [(0, 0), (.070, 0), (.045, .05), (.045, foot - lo - .060), (.085, foot - lo - .030), (.085, foot - lo - .020), (0, foot - lo - .020)], (x, s * y, lo + .015), (x, s * y, 9), n, node="lower_arm" + side),
              rbox("SPRING FOOT", "castiron", (.17, .17, .030), (x * .70, s * (y - .01), lo + .010), .010, 1, "lower_arm" + side),
              *S.bellows(foot, top, (x, s * y), .105, 22 if c else 8, c, "lower_arm" + side, "body"),
              rbox("AIR SPRING BRACKET", "castiron", (.20, .245, .022), (x, s * (WIDE + .120), top + .020), .006, 1),
              S.bracket("AIR SPRING BRACKET", "castiron", rounded([(x - .11, zf - .03), (x + .11, zf - .03), (x + .11, top + .010), (x - .11, top + .010)], .02, 2 if c else 1), *sorted((s * WIDE, s * (WIDE + .016)))))
        if c:
            f = np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]])
            b.add(*[plate("AIR SPRING BRACKET", "castiron", [(s * (WIDE + .012), top + .028), (s * (WIDE + .21), top + .028), (s * (WIDE + .012), zf - .045)], f, x + q - .006, x + q + .006) for q in (-.075, .075)],
                  S.bolts("FRAME BOLT", "chassis", S.pattern(x, zf - .085, .15, .07, s * (WIDE + .016)), (0, s, 0), .022, .014),
                  S.bolts("FRAME BOLT", "chassis", [(q, s * .338, under + d) for q in (-.19, -.07, .07, .19) for d in (.055, .115)], (0, s, 0), .022, .014))
        # the tie rod from the rack to the upright
        p = points(v)
        i, e = [np.array(p[k]) * [1, s, 1] for k in ("tie_in", "tie_out")]
        b.add(S.turned("TIE ROD", "chassis", [(0, .02), (.015, .02), (.018, .05), (.018, S.drawn(e - i) - .06), (.015, S.drawn(e - i) - .02), (0, S.drawn(e - i) - .02)], i, e, n, node="tie_rod" + side),
              S.turned("TRACK ROD END", "castiron", [(0, 0), (.022, 0), (.029, .01), (.029, .036), (.018, .046), (0, .046)], e - [0, 0, .023], e + [0, 0, 1], n, node="tie_rod" + side))
        if b.near:                                                    # its rubber boot
            k = 9 if c else 3
            b.add(S.turned("RACK BOOT", "rubber", [(0, 0)] + [(.034 + (.010 if q % 2 else 0) - .010 * q / k, .012 + .10 * q / k) for q in range(k + 1)] + [(0, .115)], i - [0, s * .03, 0], i + [0, s, 0], n, 45, "rack"))
    zz = z + a["rack_z"]
    b.add(S.turned("STEERING RACK", "alu", [(0, 0), (.036, 0), (.036, 2 * a["tie"] - .06), (0, 2 * a["tie"] - .06)], (a["rack"], -a["tie"] + .03, zz), (a["rack"], 1, zz), n),
          rbox("STEERING RACK", "alu", (.11, .13, .105), (a["rack"] + .012, .20, zz + .008), .022, 2 if c else 1), S.turned("STEERING RACK MOTOR", "black", [(0, 0), (.044, 0), (.048, .008), (.048, .15), (.040, .16), (0, .16)], (a["rack"] + .075, .10, zz - .004), (a["rack"] + .075, -1, zz - .004), n))
    if b.near:
        b.add(tube("STEERING SHAFT", "chassis", [(a["rack"] + .02, .20, zz + .05), (a["rack"] + .10, .27, zz + .20), (.60, .33, zf - .06)], .014, 8 if c else 5), *[rbox("RACK BRACKET", "castiron", (.060, .045, .085), (a["rack"] - .012, q * .245, zz - .055), .008, 1) for q in (1, -1)])
    dampers(b, v, z, c)


def upright(b, v, z, s, node):
    """What carries an independent wheel's hub: a cast upright between the two ball joints, its arm forward to the tie rod."""
    a, c = ARMS, b.v.close
    y = a["out"]
    o = [(-.050, z + a["low"] - .020), (.050, z + a["low"] - .020), (.095, z - .06), (.095, z + .06), (.050, z + a["up"] + .020), (-.050, z + a["up"] + .020), (-.095, z + .06), (-.095, z - .06)]
    b.add(S.bracket("KNUCKLE", "castiron", rounded(o, .03, 3 if c else 1), *sorted((s * (y + .018), s * (y + .058))), node=node, bevel=.004 if c else 0))
    for q in ("low", "up"):
        b.add(rbox("KNUCKLE ARM", "castiron", (.085, .070, .034), (0, s * (y + .012), z + a[q] + (.052 if q == "low" else -.052)), .008, 1, node))
    e = np.array(points(v)["tie_out"]) * [1, s, 1]
    b.add(tube("STEERING ARM", "castiron", [(.07, s * (y + .036), z - .035), (.18, s * (y + .025), e[2] - .040), (e[0], e[1], e[2] - .040)], [.026, .022, .024], 10 if c else 6, node))


# --------------------------------------------------------------------------------------------- lifting, and which one it is
def lift(b, v, z, c):
    """What lifts the axle: a short bellow a side on the bracket before it, that pushes the arm down in front of its pin."""
    under = v.frame_z - HIGH
    for s, side in ((1, ".L"), (-1, ".R")):
        # The small lift bellows sits alongside the load bag, clear of
        # the latter's seat at full bump. A cantilever carries its plate.
        y = s * .195
        b.add(rbox("LIFT BAG BRACKET", "chassis", (.17, .30, .012), (MID-.16, s*.26, under-.006), .002, 1),
              rbox("LIFT ARM", "castiron", (.24, .10, .035), (MID-.13, y, under-.20), .01, 1, "arm"+side),
              tube("LIFT ARM", "castiron", [(MID-.04, y, under-.20), (MID, y, under-arm_drop(v)),
                   (MID, s*(RAIL+.02), under-arm_drop(v))], .023, 10, "arm"+side),
              *S.bellows(under-.185, under-.012, (MID-.16, y), .085, 18 if c else 8, c,
                         "arm"+side, "body", (.048, .052)))


def springs(b, v, z):
    k = v.springs
    if k == "independent":
        independent(b, v, z)
    elif k == "hydraulic":
        hydraulic(b, v, z)
    elif k == "rubber":
        rubber(b, v, z)
    elif k in ("steel", "leaves"):
        (bogie if v.partner else leaves)(b, v, z)
    else:
        (air_front if v.lead else air_two if k == "air_two" else air_rear)(b, v, z)
    if v.lifts:
        lift(b, v, z, b.v.close)
