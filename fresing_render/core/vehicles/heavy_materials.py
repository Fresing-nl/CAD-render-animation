"""What a support under a heavy load is made of, what lies on it, what that weighs and may carry (task 0889d, round 2; no Blender).

``BODIES`` = the support itself, ``TOPS`` = the layer under the load, ``SECTIONS`` = real beams. ``weight(piece)`` tonnes, ``carries(piece)`` tonnes on it at most and what gives
first, ``bends(beam, …)`` the same for a beam. A piece says its material in ``size["body"]`` and ``size["top"]`` (none said = painted steel, timber).

**Every number says where it comes from**; one that no paper was read for says "estimate". It is no strength calculation (``spmt.SAID``)."""
from __future__ import annotations

import math
from dataclasses import dataclass

G = 9.81e-3                             # MN a tonne
EST = "estimate"


@dataclass(frozen=True)
class Body:
    label: str
    kg: float                           # kg a m³
    press: float                        # MPa it may be pressed with
    bend: float                         # MPa it may be bent with; 0 = no beam of it
    kinds: tuple                        # the supports that are made of it
    kg_from: str
    press_from: str
    fill: float = 1.0                   # how much of a stack is material


ALL = ("stool", "cross", "along", "saddle", "cradle", "trestle", "tower")
STEEL = "S235 steel gives way at 235 MPa (EN 10025-2), divided by 1.5"
BODIES = {
    "steel": Body("Steel, painted", 7850, 157, 157, ALL, "steel", STEEL),
    "bare": Body("Steel, bare", 7850, 157, 157, ALL, "steel", STEEL),
    "galv": Body("Steel, galvanised", 7850, 157, 157, ALL, "steel", STEEL),
    "hard": Body("Hardwood", 640, 3.0, 14.0, ("stool", "cross", "along", "saddle", "cradle", "trestle"), "Engineering ToolBox, timber class D30: 640", EST),
    "soft": Body("Softwood", 420, 1.5, 11.0, ("stool", "cross", "along", "saddle", "cradle", "trestle"), "EN 338:2016, class C24, mean: 420", EST),
    "mats": Body("Timber mats", 1100, 6.0, 25.0, ("stool", "cross", "along"), "Schmidbauer, sheet of its bongossi crane mats: 1100", EST),
    "blocks": Body("Stacked blocks", 640, 3.0, 0.0, ("stool",), "Engineering ToolBox, timber class D30: 640", EST, .62),
    "concrete": Body("Concrete blocks", 2400, 8.0, 2.0, ("stool", "cross", "along", "saddle", "cradle"), "the app's own table of materials", EST),
    "rubber": Body("Rubber blocks", 1200, 4.0, 0.0, ("stool",), "the app's own table of materials", EST),
}


@dataclass(frozen=True)
class Top:
    label: str
    kg: float
    press: float
    thick: float                        # m, the layer itself
    source: str


TOPS = {
    "timber": Top("Timber", 640, 3.0, .045, EST), "rubber": Top("Rubber", 1200, 5.5, .045, "800 psi, the limit for a bridge's rubber bearing (Caltrans)"),
    "plywood": Top("Plywood", 680, 4.0, .036, EST), "felt": Top("Felt", 300, 2.0, .012, EST), "none": Top("Nothing", 0, 157, 0.0, STEEL),
}
WOODEN = ("hard", "soft", "mats", "blocks")
METAL = ("steel", "bare", "galv")
#: rolled wide-flange beams (EN 10365): height, width, web, flange in metres
SECTIONS = {"HEB 200": (.200, .200, .009, .015), "HEB 300": (.300, .300, .011, .019), "HEB 400": (.400, .300, .0135, .024), "HEB 500": (.500, .300, .0145, .028),
            "HEB 600": (.600, .300, .0155, .030), "HEB 800": (.800, .300, .0175, .033), "HEB 1000": (1.000, .300, .019, .036)}
WEB, FLANGE = .018, .028                # of a load beam that is no rolled one (``support_shapes._i_beam``)


def body_of(p) -> str:
    got = p.size.get("body", "steel")
    return got if got in BODIES else "steel"


def top_of(p) -> str:
    got = p.size.get("top", "timber")
    return got if got in TOPS else "timber"


def may(kind: str, body: str) -> bool:
    return kind in BODIES[body].kinds


def steel_area(p) -> float:
    """m² of a load beam's cut."""
    s = p.size
    fl, web = s.get("fl", FLANGE), s.get("web", WEB)
    return 2 * s["wide"] * fl + (s["high"] - 2 * fl) * web


def _modulus(p) -> float:
    """m³: how it stands up to bending."""
    s = p.size
    h, w = s["high"], s["wide"]
    if body_of(p) not in METAL:
        return w * h * h / 6
    fl, web = s.get("fl", FLANGE), s.get("web", WEB)
    return (w * h ** 3 - (w - web) * (h - 2 * fl) ** 3) / 12 / (h / 2)


def sides(p) -> tuple:
    """(along, across) of the body of a stool."""
    s = p.size
    return s.get("dx", s["d"]), s["d"]


def head(p) -> tuple:
    s = p.size
    return (s["head"], s["head"]) if s.get("head") else sides(p)


def weight(p) -> float:
    """About how many tonnes it weighs."""
    s, b = p.size, BODIES[body_of(p)]
    metal = body_of(p) in METAL
    if p.kind in ("cross", "along"):
        return s["long"] * (steel_area(p) * 1.12 if metal else s["wide"] * s["high"]) * b.kg / 1000        # (with the plates in it)
    if p.kind == "stool":
        dx, dy = sides(p)
        return .02 + .11 * (dx + dy) * s["high"] if metal else max(.002, dx * dy * s["high"] * b.kg * b.fill / 1000)
    if p.kind in ("saddle", "cradle"):
        if metal:
            return 7.85 * s["wide"] * (2 * .5 * .06 * .5 + .035 * .5) * 1.6
        high = s.get("base", .38) + .25 * s["r"]
        return s["long"] * s["wide"] * high * .75 * b.kg / 1000
    if p.kind == "tower":
        return 1.0 + 1.1 * s["high"]
    if p.kind == "trestle":
        return .15 if metal else (4 * .04 * s["high"] + .10 * s["wide"] * s["long"]) * b.kg / 1000
    return .15


def carries(p) -> tuple:
    """(tonnes it may carry, what gives first). A beam: ``bends``."""
    s, body, top = p.size, body_of(p), top_of(p)
    b, t = BODIES[body], TOPS[top]
    press = min(t.press, b.press if top == "none" else 1e9)
    if p.kind == "stool":
        hx, hy = head(p)
        dx, dy = sides(p)
        a = 2 * (dx - .06 + dy - .06) * .018 if body in METAL else dx * dy * b.fill
        low = min(hx, dx + .1) * min(hy, dy + .1)                    # a top much wider than its foot bends away
        got = [(low * press / G, "its top layer"), (a * b.press / G, BODIES[body].label.split(",")[0].lower())]
        if body in METAL and s["high"] < .22:                        # so low that it is timber alone
            got[1] = (dx * dy * TOPS["timber"].press / G, "timber")
    elif p.kind == "tower":
        got = [(float(s.get("tonnes", 127)), "the tower"), (max(.36, s.get("head") or 0) ** 2 * press / G if not s.get("head") else s["head"] ** 2 * press / G, "its top layer")]
    elif p.kind in ("saddle", "cradle"):
        wide = 1.5 * min(s["r"], s["wide"] / 2) if p.kind == "saddle" else 4 * s.get("pad", min(.55, .55 * s["r"] + .08)) * math.cos(math.radians(48))
        got = [(s["long"] * wide * press / G, "its lining" if p.kind == "saddle" else "its pads"), (s["long"] * wide * b.press * (.12 if body in METAL else 1) / G, b.label.split(",")[0].lower())]
    elif p.kind == "trestle":
        got = [(s["wide"] * s["long"] * press * .5 / G, "its top layer"), ((4 * .0044 if body in METAL else 4 * .04) * b.press / G, b.label.split(",")[0].lower())]
    else:
        return math.inf, ""
    return min(got)


def bends(p, loads, holds) -> tuple:
    """A beam under ``loads`` [(place along it, tonnes)], held by ``holds`` [(from, to)] along it: (how much of what it may carry is used, 0 …; what is wrong in words or "").
    Between two holds it is a beam on two ends, beyond the last one it sticks out."""
    b = BODIES[body_of(p)]
    if not b.bend:
        return math.inf, "is no beam"
    holds = sorted(holds)
    if not holds:
        return math.inf, "lies on nothing"
    W, m = _modulus(p), {}
    for x, t in loads:
        if any(a <= x <= c for a, c in holds):
            continue
        left, right = [c for _a, c in holds if c < x], [a for a, _c in holds if a > x]
        if left and right:
            u, v = x - max(left), min(right) - x
            m[max(left)] = m.get(max(left), 0.0) + t * u * v / (u + v)
        else:
            key = "left" if right else "right"
            m[key] = m.get(key, 0.0) + t * (min(right) - x if right else x - max(left))
    worst = max(m.values(), default=0.0) * G                          # MNm
    # under one stool: a steel beam's web is pressed over about half a metre, a beam of anything else under the stool's own foot
    foot = .5 * p.size.get("web", WEB) if body_of(p) in METAL else .42 * min(.5, p.size["wide"])
    press = max((t for _x, t in loads), default=0.0) * G / foot / b.press
    return max(worst / W / b.bend, press), ""
