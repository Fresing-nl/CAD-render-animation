"""A cable-drum trailer: a low frame open at the rear that lifts one drum by its shaft (task 0884g); a jeep dolly that takes part of a heavy trailer's front.

Real sizes (tasks/0884/REF-trailers.md, part g): drums 2.5 – 5.0 m across, 30 – 40 t, two axles; the frame widens for the drum. The jeep: two axles 1.31 –
1.51 m apart, its fifth wheel at 1.27 m. x = 0 the eye or the king pin, z = 0 the road.
"""
from __future__ import annotations

import math

from ..trailer_frame import Axle, Chassis, Coupling, Front, Lay, Stand
from ._heavy import SMALL, spots
from ._kit import SIDE, Bench, Door, plate, revolve
from .stands import support

BEAM = .30                               # how wide a side beam is; it lies over the wheels
SIDE_Z = 1.16                            # its upper side


def _drum(q):
    """(across, wide) of the drum it carries, or is made for."""
    c = q.carried()
    return (c[0], c[1]) if c else (3.6, 2.0)


def _beside(q) -> float:
    """What the wheels and their arms take on each side of the drum."""
    return .15 + q.tyre.w + q.tyre.twin


def _wide(q) -> float:
    return min(4.2, max(2.5, math.ceil((_drum(q)[1] + 2 * _beside(q)) * 20 - 1e-6) / 20))


def lay_drum(q):
    big, wide = _drum(q)
    inside = q.width - 2 * _beside(q)
    if wide > inside + 1e-6:
        q.clash(f"Between the side beams {inside:.2f} m are free, the drum is {wide:.2f} m wide", "width", "load", "load_wide")
    a, r = q.front_d, q.tyre.r
    shaft = round(big / 2 + .30, 3)                                   # lifted: 0.30 m under it are free
    mid = round(a + .62 + big / 2, 4)
    whole = (q.n - 1) * q.pitch
    ax = tuple(round(mid + .10 - whole / 2 + k * q.pitch, 4) for k in range(q.n))
    R, back, up = big / 2, mid - a - .52, shaft - SIDE_Z - .16        # let down, the drum still clears the bar with the lamps
    rear = round(max(ax[-1] + r + .32, mid + math.sqrt(R * R - (R - .69) ** 2) + .30 * max(0.0, up) / back + .16), 4)
    if ax[0] - r < a + .25:
        q.clash("The axles stand under the front beam: too many of them for a drum this small", "axles", "spacing", "load")
    return Lay((), rear, ax, (), seat=(mid, mid), laid=(shaft, round(mid, 4), round(big, 3)))


def frame(v):
    s = Bench(v, "body")
    (shaft, mid, big), w, r, z, a = v.laid, v.wide / 2, v.rear, SIDE_Z, max(0.0, v.bar_long)
    y0, y1 = w - BEAM - .04, w - .04
    under = 2 * v.tyre_r + .02
    s.box("SIDE BEAM", "body", (a + .30, r), (y0, y1), (under + .04, z), .018, 2, both=True)
    s.box("FRONT BEAM", "body", (a, a + .34), (-y1 - .004, y1 + .004), (under + .02, z + .02), .018, 2)
    s.box("FRONT WALL", "body", (a + .02, a + .10), (-y1 + .1, y1 - .1), (z + .02, z + .55), .010)
    for y in spots(-y1, y1, .6, .3):
        s.box("FRONT WALL RIB", "body", (a - .02, a + .02), (y - .04, y + .04), (z + .02, z + .53), .004)
    for q in (1, -1):                                                 # the arms that lift the drum: a hinge ahead, a hook for the shaft
        ym = q * (y0 - .055)
        hinge = (a + .52, z + .16)
        out = [(hinge[0] - .13, hinge[1] - .12), (hinge[0] + .10, hinge[1] - .15), (mid + .16, shaft - .20), (mid + .20, shaft + .02), (mid + .075, shaft + .02), (mid + .075, shaft - .070), (mid - .075, shaft - .070), (mid - .075, shaft + .14),
               (mid - .20, shaft + .14), (hinge[0] - .13, hinge[1] + .14)]
        s.side_plate("DRUM ARM", "body", out, sorted((ym - .045, ym + .045)), both=False, node="drum_arms", bevel=.008)
        s.box("ARM HINGE", "steel", (hinge[0] - .06, hinge[0] + .06), sorted((q * (y0 - .13), q * (y0 + .06))), (hinge[1] - .06, hinge[1] + .06), .02, 2)
        s.box("ARM HINGE BLOCK", "body", (hinge[0] - .15, hinge[0] + .15), sorted((q * y0, q * (y0 + .16))), (z - .01, hinge[1] + .13), .010)
        k = .62
        foot, head = (a + .95 + .10 * big, z + .04), (hinge[0] + (mid - hinge[0]) * k, hinge[1] + (shaft - hinge[1]) * k - .02)
        m = (foot[0] + (head[0] - foot[0]) * .55, foot[1] + (head[1] - foot[1]) * .55)
        s.tube("DRUM RAM", "black", [(foot[0], q * (y0 + .07), foot[1]), (m[0], q * (y0 + .07), m[1])], .070, 14)
        s.tube("DRUM RAM", "chrome", [(m[0], q * (y0 + .07), m[1]), (head[0], q * (y0 + .07), head[1])], .042, 12)
        s.box("RAM PIN", "steel", (head[0] - .04, head[0] + .04), sorted((q * (y0 - .02), q * (y0 + .13))), (head[1] - .04, head[1] + .04), .01, node="drum_arms")
    back, up = mid - a - .52, shaft - z - .16                         # they let it down until it stands on the road: 0.30 m
    down = math.atan2(up, back) - math.asin((up - .30) / math.hypot(back, up))
    s.m.doors["drum_arms"] = Door((s.x(a + .52), 0.0, z + .16), "y", round(math.degrees(down), 2))
    if v.carried and v.carried[1] / 2 + .302 < y0 - .02:              # a narrow drum: its shaft goes on, out to the arms
        s.tube("SHAFT SLEEVE", "steel", [(mid, v.carried[1] / 2 + .302, shaft), (mid, y0 + .02, shaft)], .069, 16, both=True, node="drum_arms")
    s.box("SHAFT LOCK", "yellow_hose", (mid - .10, mid + .06), (y0 - .10, y0 - .008), (shaft + .06, shaft + .11), .008, both=True, node="drum_arms")
    s.box("HYDRAULIC BOX", "black", (a - .46, a - .02), (-.46, .46), (z - .22, z + .24), .03, 2)          # motor and pump: the drum is driven
    s.box("DRUM MOTOR", "black", (mid - .15, mid + .15), (-y0 - .02, -y0 + .115), (shaft - .15, shaft - .055), .02, node="drum_arms")
    for d in v.axles:                                                 # over the wheels
        s.box("WHEEL COVER", "body", (d - v.tyre_r - .02, d + v.tyre_r + .02), (w - .56, w - .001), (under, under + .042), .006, both=True)
    s.box("BEAM END", "body", (r - .02, r), (y0 - .02, y1 + .02), (under + .02, z + .02), .008, both=True)
    s.box("REAR POST", "body", (r - .10, r), (y0 + .06, y1 - .06), (.50, under + .04), .012, both=True)
    s.box("TOOL BOX", "black", (a + .40, a + .95), (y0 + .02, y1 - .02), (under - .36, under + .038), .02, 2, both=True) if v.axles[0] - v.tyre_r - .05 > a + .95 else None
    if s.near:
        s.tube("HOSE", "black", [(a - .06, .30, z + .1), (a + .16, .5, z + .10), (a + .30, y0 - .02, z + .06), (a + .9, y0 + .03, z + .03), (a + .95 + .10 * big, y0 + .07, z + .10)], .014, 6)
    far = [plate("w", "body", [(s.x(d), h) for d, h in ((a + .45, z), (a + .60, z + .25), (mid - .2, shaft + .1), (mid + .2, shaft), (mid, shaft - .25), (a + .8, z))], SIDE, q * y0 - .05, q * y0 + .05) for q in (1, -1)]
    return s.ready([(a, a + .34, y1, under, z + .5)], far + [_far_box(s, a, r, q * (w - BEAM / 2 - .04), under, z) for q in (1, -1)])


def _far_box(s, d0, d1, y, z0, z1):
    from ._kit import rbox
    return rbox("w", "body", (d1 - d0, BEAM, z1 - z0), (s.x((d0 + d1) / 2), y, (z0 + z1) / 2), 0, 0)


def drum_axle(v):
    """Beside the drum nothing goes across: each pair of wheels on a short arm under the side beam."""
    s = Bench(v, "body")
    z = v.tyre_r - .012
    y = (v.inner if v.twin else v.track) - v.tyre_w / 2 - .055
    s.side_plate("WHEEL ARM", "body", [(-.40, z + .30), (-.28, z + .30), (.10, z + .07), (.10, z - .08), (-.06, z - .08), (-.42, z + .16)], (y - .035, y + .035))
    if s.near:
        s.tube("AXLE", "castiron", [(0, y - .03, z), (0, v.track - .09, z)], .055, 12, both=True)
        s.tube("RUBBER SPRING", "black", [(-.34, y - .035, z + .20), (-.34, y + .10, z + .20)], .075, 14, both=True)
    return s.ready()


def drum_bar(v):
    """A stiff drawbar from the front beam to the eye."""
    s = Bench(v, "body")
    z, L = v.pin, v.bar_long
    y = min(.95, .33 * v.wide)
    s.add(revolve("EYE", "steel", [(.026, -.035), (.068, -.035), (.068, .035), (.026, .035)], 24, "z", closed=True).moved(t=(0, 0, z)))
    s.box("EYE HEAD", "steel", (.05, .36), (-.055, .055), (z - .055, z + .055), .015, 2)
    for q in (1, -1):
        s.tube("DRAWBAR", "body", [(.30, q * .04, z), (L - .12, q * y, .98), (L + .02, q * y, .98)], .070, 10)
    s.tube("DRAWBAR BRACE", "body", [(L * .6, -y * .58, z + .1), (L * .6, y * .58, z + .1)], .040, 8)
    return s.ready([(.1, L, .4, z - .07, z + .1)])


# --------------------------------------------------------------------------------------------- the jeep dolly
FIFTH = 1.15                             # as high as most trailers want it


def lay_jeep(q):
    rear = q.whole - q.ahead
    ax = q.group(rear)
    if sum(ax) / len(ax) - .10 < 3.35:
        q.clash("The trailer behind it would swing against its neck: a longer jeep, or fewer axles", "length", "axles", "spacing", "overhang")
    return Lay((), rear, ax, ())


def _fifth(q):
    ax = q.at.axles if hasattr(q, "at") else (0.0,)
    return round(sum(ax) / len(ax) - .10, 4)                          # (its rear end stays short behind it: it swings under the next one)


def jeep(v):
    s = Bench(v, "body")
    a, r, p, ax, w = -v.ahead, v.rear, v.pin + .014, v.axles, v.wide / 2
    z = 2 * v.tyre_r + .19
    hi = max(p + .16, z)
    out = [(a, p), (1.35, p), (1.80, z - .30), (r - .30, z - .30), (r - .02, z - .20), (r - .02, z), (1.72, z), (1.42, hi), (a, hi)]
    s.side_plate("JEEP BEAM", "body", out, (.40, .56), bevel=.008)
    s.box("NOSE PLATE", "body", (a, 1.0), (-.56, .56), (p, p + .03), .006)
    for d, h in ((a + .10, hi), (1.15, hi), (ax[0] - .70, z), ((ax[0] + ax[-1]) / 2, z), (r - .12, z)):
        s.box("CROSS MEMBER BEAM", "body", (d - .06, d + .06), (-.40, .40), (h - .15, h - .01), .008)
    for d in ax:
        s.box("AXLE BEAM", "body", (d - .12, d + .12), (-w + .22, w - .22), (z - .16, z - .03), .008)
    s.box("WHEEL COVER", "body", (ax[0] - v.tyre_r - .10, ax[-1] + v.tyre_r + .10), (.58, w), (z - .030, z - .010), .004, both=True)
    s.box("WHEEL COVER EDGE", "body", (ax[0] - v.tyre_r - .10, ax[-1] + v.tyre_r + .10), (w - .03, w), (z - .10, z - .009), .006, both=True)
    d = sum(ax) / len(ax) - .10
    for y in (.44, -.44):
        s.box("SLIDE RAIL", "steel", (d - .60, r - .12), (y - .06, y + .06), (z, z + .025), .004)
        s.box("FIFTH WHEEL STAND", "body", (d - .20, d + .20), (y - .045, y + .045), (z + .02, FIFTH - .04), .008)
    m = [(0, -.05), (.44, -.05), (.46, -.02), (.46, 0), (0, 0)]
    s.add(revolve("FIFTH WHEEL", "steel", m, 36, "z", node="fifth").moved(t=(s.x(d), 0, FIFTH)))
    s.box("FIFTH WHEEL SLOT", "dark", (d + .05, d + .47), (-.05, .05), (FIFTH - .03, FIFTH + .002), 0, 0, node="fifth")
    s.side_plate("FIFTH WHEEL TAIL", "steel", [(d + .28, FIFTH - .045), (d + .28, FIFTH - .002), (d + .66, FIFTH - .075), (d + .66, FIFTH - .11)], (.09, .36), node="fifth")
    s.m.doors["fifth"] = Door((s.x(d), 0.0, FIFTH - .06), "y", 10.0)
    s.box("AIR TANK BOX", "black", (r - .42, r - .06), (-.36, .36), (z + .002, z + .02), .004)
    far = [plate("w", "body", [(s.x(q), h) for q, h in out], SIDE, -.56, .56)]
    return s.ready([(ax[0] - .5, ax[-1] + .5, w, z - .1, z), (d - .45, d + .45, .45, z, FIFTH)], far)


_PLAIN = {"guards": "none", "lamps": "small", "frame_paint": "body"}
_DRUM_NOSE = lambda q: {"lamp_z": 1.05, "lamp_y": q.width / 2 - .16}                    # noqa: E731
MODULES = (
    Coupling("drum_bar", "Stiff drawbar of a cable-drum trailer", drum_bar, weight=.2, asks=("pin", "bar_long", "wide"), how="drawbar", height=(.45, 1.05, .82), ahead=(1.6, 3.5, 2.10), fold=60.0, wide=(2.40, 4.20),
             needs=(("drum", "That drawbar belongs to a cable-drum trailer"),)),
    Front("drum_front", "Straight, behind the drawbar of a cable-drum trailer", None, weight=.2, couples=("drum_bar",), stands=("drum_leg",)),
    Front("jeep_front", "The jeep dolly's own", None, weight=.1, stands=("none",), high=lambda q: q.pin + .19),
    Stand("drum_leg", "A leg on the drawbar of a cable-drum trailer", support, weight=.1, asks=("pin", "legs", "paint"), at=(.8, .8, .80), y=0.0, high=lambda q: q.pin + .34, couples=("drum_bar",), moving={"legs": "The leg on the drawbar"}),
    Axle("drum_axle", "Wheels on short arms, nothing across", drum_axle, weight=.2, asks=("tyre_r", "tyre_w", "twin", "track", "inner"), guards=False,
         track=lambda t, w: (round(w / 2 - t.w / 2 - .01, 4), round(w / 2 - t.w / 2 - .01 - t.twin, 4) if t.twin else 0.0)),
    Chassis("drum_frame", "Frame that lifts one cable drum", frame, weight=.3, asks=("rear", "wide", "bar_long", "axles", "tyre_r", "laid", "carried"), lay=lay_drum, fronts=("drum_front",), axle=("drum_axle",), tyres=("235/75R17.5x2", "445/45R19.5"), lines=(1, 3), over=0.0,
            flat=SIDE_Z, girder=.9, legs=lambda q: .9, top=lambda q: max(SIDE_Z + .56, q.at.laid[0] + .15) if hasattr(q, "at") and q.at.laid else 2.4, nose=_DRUM_NOSE, marks=lambda q, d: (SIDE_Z - .10, 0.0), gives=("drum", "boards"), out=.0, slow=2.0, tare=lambda q, n: 2.2 + 1.1 * n + .5 * _drum(q)[0],
            usual={**_PLAIN, "body": "bare", "load": "one_drum", "stand": "drum_leg", "width": _wide, "axles": 2, "spacing": 1.31, "ahead": 2.10, "permit": "yes", "steering": "stiff"}),
    Chassis("jeep", "Jeep dolly", jeep, weight=.2, asks=("ahead", "rear", "pin", "wide", "axles", "tyre_r"), lay=lay_jeep, moving={"fifth": "The fifth wheel"}, numbers={"length": (5.0, 7.5, .01, 5.7)}, fronts=("jeep_front",), axle=("low_arm",), tyres=SMALL, lines=(1, 3),
            over=.0, flat=1.33, girder=.55, legs=lambda q: .95, under=lambda q: .60, top=lambda q: FIFTH + .01, nose=lambda q: {"head_z": q.pin + .09, "lamp_z": q.pin + .09, "lamp_y": .46, "out": .03}, marks=lambda q, d: (2 * q.tyre.r + .13, 0.0) if d > q.at.axles[0] - q.tyre.r - .1 else (q.pin + .09, .40) if d < 1.2 else None,
            gives=("second", "dolly", "narrow_nose"), couplings=lambda q: {"fifth_wheel": (q.rear - _fifth(q), FIFTH)}, tare=lambda q, n: 2.2 + 1.5 * n,
            usual={**_PLAIN, "body": "bare", "overhang": .55, "length": lambda q: 5.7 + .68 * max(0, int(q.num("axles") or 2) - 2), "ahead": .80, "axles": 2, "stand": "none", "permit": "yes", "steering": "led", "spacing": 1.36}),
)
