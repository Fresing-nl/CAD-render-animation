"""Skip loader (task 0883h): two arms with chains that lift a skip over the rear."""
import math

import numpy as np

from ..trailer_parts import revolve
from ..truck_frame import Body, Field, Number, Option
from . import _loads as G
from ._open import BARE, COVERS, FILL, HALF, OVER_THE_REAR, SUB, Bed, cargo, draped, full, grounded, loose, mark, outriggers, ram, subframe

DECK = SUB + .05
SKIP = (3.50, 1.90, 1.50, .875)             # top length, bottom length, height, half width: 7 m3
ARM_Y = 1.10


def sizes(v):
    """The skip of so many cubic metres (DIN 30720 goes from 5 to 10): it grows in length and height."""
    if v.size is None:
        return SKIP
    a = 3.50 + (v.size - 7) * .22
    return round(a, 3), round(a - 1.60, 3), round(1.50 * v.size / 7 * 2.70 / (a - .80), 3), SKIP[3]


def outline(d, z, a, b, h, flap):
    """Its long side, from the front rim round to the rear one: both ends slope, or the rear one stands upright (a flap)."""
    rear = [(d + a / 2, z), (d + a / 2, z + h)] if flap else [(d + b / 2, z), (d + a / 2 - .10, z + h * .80), (d + a / 2, z + h)]
    return [(d - a / 2, z + h), (d - a / 2 + .10, z + h * .80), (d - b / 2, z), *rear]


def skip(s, d, z, lid=False, load="empty", stacked=False, scale=1.0, own="body", size=SKIP, flap=False, much=1.0, net="none"):
    """One skip, its middle at ``d``, its underside at ``z``. The ends slope, the long sides stand upright."""
    a, b, h, y = (q * scale for q in size)
    t = .008
    side = outline(d, z, a, b, h, flap)
    s.side_plate("SKIP SIDE", own, side, (y - t, y))
    for k in range(len(side) - 1):                                                          # ends and floor as plates between the sides
        (d0, z0), (d1, z1) = side[k], side[k + 1]
        n = np.array([z0 - z1, d1 - d0]) / math.hypot(d1 - d0, z1 - z0) * t
        s.side_plate("SKIP FLOOR", own, [(d0, z0), (d1, z1), (d1 + n[0], z1 + n[1]), (d0 + n[0], z0 + n[1])], (-y + t, y - t), both=False)
    for q in (1, -1):
        s.box("SKIP RIM", own, (d - a / 2 - .02, d + a / 2 + .02), (q * y - .035, q * y + .035), (z + h - .05, z + h + .02), .012)
        s.box("SKIP RIM", own, (d + q * a / 2 - .035, d + q * a / 2 + .035), (-y + .036, y - .036), (z + h - .05, z + h + .02), .012)
    if s.near:
        for q in np.linspace(-b / 2 + .12, b / 2 - .12, 4):                                    # posts on the sides
            s.box("SKIP POST", own, (d + q - .03, d + q + .03), (y - .001, y + .035), (z + .04, z + h - .05), .008, both=True)
        s.box("SKIP BELT", own, (d - b / 2 - .28, d + b / 2 + .28), (y - .001, y + .022), (z + h * .55 - .04, z + h * .55 + .04), .008, both=True)
        for q in (-b / 2 + .15, b / 2 - .15):
            s.box("SKIP FOOT", own, (d + q - .05, d + q + .05), (-y + .06, y - .06), (z - .06, z - .001), .008)
    if flap:                                                                                # beams, hinges below, a catch on each side
        e = d + a / 2
        for q in np.linspace(z + .10, z + h - .16, 4 if s.near else 2):
            s.box("SKIP FLAP BEAM", own, (e + .009, e + .055), (-y + .05, y - .05), (q - .035, q + .035), .008)
        s.box("SKIP FLAP GAP", "dark", (e + .0085, e + .0095), (y - .034, y - .026), (z + .02, z + h - .05), 0, both=True)
        for q in (.30, .70):
            s.box("SKIP FLAP HINGE", "steel", (e - .02, e + .065), (q * y - .05, q * y + .05), (z - .035, z + .035), .008, both=True)
        s.box("SKIP FLAP CATCH", "steel", (e - .12, e + .070), (y + .002, y + .024), (z + h * .78 - .025, z + h * .78 + .025), .006, both=True)
        s.tube("SKIP FLAP LEVER", "steel", [(e - .10, y + .030, z + h * .78), (e - .16, y + .034, z + h * .45)], .012, 6, both=True)
    for q in (-1, 1):                                                                       # four lugs for the chains
        c = d + q * b * .46
        s.box("SKIP LUG PLATE", own, (c - .10, c + .10), (y, y + .014), (z + h * .52, z + h * .72), .004, both=True)
        s.pin("SKIP LUG", c, (y + .01, y + .13), z + h * .62, .032, both=True)
        s.add(revolve("SKIP LUG HEAD", "steel", [(0, .0), (.055, .0), (.055, .018), (0, .018)], 14).moved(t=(s.x(c), y + .13, z + h * .62)), both=True)
    if lid:
        s.box("SKIP LID BEAM", own, (d - .04, d + .04), (-y, y), (z + h + .02, z + h + .11), .010)
        for q in (1, -1):
            s.side_plate("SKIP LID", own, [(d + q * .045, z + h + .085), (d + q * a / 2, z + h + .03), (d + q * a / 2, z + h + .05), (d + q * .045, z + h + .105)], (.02, y))
            for w in (.45,):
                s.tube("LID HANDLE", "steel", [(d + q * a * .43, w - .12, z + h + .04), (d + q * a * .43, w - .12, z + h + .10), (d + q * a * .43, w + .12, z + h + .10), (d + q * a * .43, w + .12, z + h + .04)], .011, 6, both=True)
    elif load != "empty":
        f = max(.12, much)
        edge = h * .86 * f                                                                   # (its ends slope: a low heap is shorter)
        x0, x1 = (sum(q) for q in zip((d, d), _across(a, b, h, edge, flap)))
        G.heap(s, x0 + .06, x1 - .06, y - .012, z + edge, z + edge + (.28 + h * .14) * min(1, .3 + f), load)
    if not lid:
        draped(s, d - a / 2, d + a / 2, y, z + h + .032, z + (h + .38 if load != "empty" and much > .6 else h + .05), net)
    if stacked:
        skip(s, d, z + .16, scale=.985, size=size)


def _across(a, b, h, up, flap):
    """From where to where the inside goes at this height, from its middle."""
    f = up / (h * .8) if up < h * .8 else None
    x = b / 2 + (a / 2 - .10 - b / 2) * f if f is not None else a / 2 - .10 + .10 * (up / h - .8) / .2
    x = a / 2 if up >= h * .859 else x
    return -x, a / 2 if flap else x


def chain(s, a, b, y0, y1):
    """A chain between two points (d, z): links one after the other, every second one turned."""
    p, q = np.array([a[0], y0, a[1]]), np.array([b[0], y1, b[1]])
    n = np.linalg.norm(q - p)
    if not s.close:
        s.tube("SKIP CHAIN", "steel", [p, q], .013, 5, both=True)
        return
    u = (q - p) / n
    side = np.cross(u, [0, 1.0, 0])
    side /= np.linalg.norm(side)
    up = np.cross(side, u)
    k = max(3, int(n / .085))
    for i in range(k):
        c, o = p + u * n * (i + .5) / k, side if i % 2 else up
        s.tube("SKIP CHAIN", "steel", [c + u * x + o * w for x, w in ((-.036, -.020), (-.052, 0), (-.036, .020), (.036, .020), (.052, 0), (.036, -.020))], .008, 5, closed=True, both=True)


def make(v):
    s, L = Bed(v), v.length
    down = v.pose == "setting"
    subframe(s, .03, L - .02)
    y = HALF - .04
    s.box("SKIP DECK", "body", (.05, L - .35), (-y, y), (SUB, DECK), .006)                   # a deck of chequer plate
    s.box("DECK EDGE", "body", (.03, L - .33), (y - .02, y + .035), (SUB - .10, DECK + .015), .010, both=True)
    s.box("DECK FRONT", "body", (.02, .10), (-y, y), (DECK, DECK + .30), .012)
    if s.near:
        for d in np.arange(.4, L - .4, .65):
            s.box("DECK BEARER", "chassis", (d - .03, d + .03), (.44, y - .03), (SUB - .09, SUB - .001), .004, both=True)
        for d in np.arange(.35, L - .5, .32):                                                 # strips the skip slides on
            s.box("DECK STRIP", "steel", (d - .02, d + .02), (-.72, .72), (DECK, DECK + .008), .002)
    mark(s, L, y + .037, SUB - .045)
    piv = (L - .62, DECK + .12)
    s.side_plate("ARM FOOT", "body", [(piv[0] - .30, SUB - .02), (piv[0] + .28, SUB - .02), (piv[0] + .12, piv[1] + .12), (piv[0] - .12, piv[1] + .12)], (ARM_Y - .115, ARM_Y - .095))
    s.side_plate("ARM FOOT", "body", [(piv[0] - .30, SUB - .02), (piv[0] + .28, SUB - .02), (piv[0] + .12, piv[1] + .12), (piv[0] - .12, piv[1] + .12)], (ARM_Y + .095, ARM_Y + .115))
    s.pin("ARM PIVOT", piv[0], (ARM_Y - .13, ARM_Y + .13), piv[1], .045, both=True)
    low, S_ = grounded(v), sizes(v)
    # where the skip is and where the arms' heads are: over its middle
    at = (.16 + S_[0] / 2, DECK + .06) if not down else (L + .55 + S_[0] / 2, low + .06)
    long = 2.65 if not down else max(3.15, (at[0] - .15 - piv[0]) / .885)                     # they slide out as far as the skip needs
    lean = -34.0 if not down else 0
    if down:
        want = at[0] - .15 - piv[0]
        lean = math.degrees(math.asin(min(.88, want / long)))
    a = math.radians(lean)
    tip = (piv[0] + long * math.sin(a), piv[1] + long * math.cos(a))
    u = np.array([math.sin(a), math.cos(a)])
    on = lambda f: tuple((np.array(piv) + u * long * f).tolist())                             # noqa: E731
    sec = 1 if s.near else 0
    n0 = s.count                                                                              # drawn upright, then turned
    top = piv[1] + long
    s.box("SKIP ARM", "body", (piv[0] - .095, piv[0] + .095), (ARM_Y - .075, ARM_Y + .075), (piv[1] - .10, piv[1] + long * .64), .014, 2 if s.close else sec, both=True)
    s.box("SKIP ARM INNER", "chassis", (piv[0] - .070, piv[0] + .070), (ARM_Y - .055, ARM_Y + .055), (piv[1] + long * .60, top - .05), .010, both=True)
    s.box("SKIP ARM COLLAR", "body", (piv[0] - .11, piv[0] + .11), (ARM_Y - .09, ARM_Y + .09), (piv[1] + long * .60, piv[1] + long * .645), .010, both=True)
    s.side_plate("ARM HEAD", "body", [(piv[0] - .16, top - .10), (piv[0] + .16, top - .10), (piv[0] + .16, top + .02), (piv[0] + .06, top + .08), (piv[0] - .06, top + .08), (piv[0] - .16, top + .02)], (ARM_Y - .05, ARM_Y + .05))
    s.turned(n0, "y", piv, lean)
    ram(s, (piv[0] - 1.55, DECK - .02), on(.40), .055, 1, .60 if not down else .46, y=ARM_Y, both=True)
    s.side_plate("RAM FOOT", "body", [(piv[0] - 1.75, SUB - .02), (piv[0] - 1.35, SUB - .02), (piv[0] - 1.48, DECK + .07), (piv[0] - 1.62, DECK + .07)], (ARM_Y - .10, ARM_Y - .085))
    s.zone = 1
    if v.kind != "none":
        skip(s, *at, lid=v.kind == "lid", load=v.cargo if v.kind != "stack" else "empty", stacked=v.kind == "stack", size=S_, flap=v.kind == "flap", much=full(v), net=v.net)
        for q in (-1, 1):
            chain(s, (tip[0] + q * .11, tip[1] - .04), (at[0] + q * S_[1] * .46, at[1] + S_[2] * .62), ARM_Y - .06, S_[3] + .10)
    else:
        for q in (-1, 1):
            chain(s, (tip[0] + q * .11, tip[1] - .04), (tip[0] + q * .13, tip[1] - 1.1), ARM_Y - .06, ARM_Y - .06)
    s.zone = 1
    outriggers(s, L - .12, down, low)
    boxes = [(0, L, y, 0, DECK)] + ([(at[0] - 1.35, at[0] + 1.35, S_[3], at[1], at[1] + S_[2])] if v.kind != "none" else [])
    boxes.append((min(piv[0], tip[0]), max(piv[0], tip[0]) + .15, ARM_Y + .05, DECK, tip[1]))
    return s.finish(boxes[:2] if v.kind != "none" else boxes)


def high(v):
    return DECK + .12 + (2.65 * math.cos(math.radians(34)) + .20 if v.pose == "rest" else 1.67 + .30 * max(0, (v.size or 7) - 7) / 3)


def inside(v):
    """The skip's inside for loose material (0898): it tips over its end, nothing has to open."""
    from ... import carried_marks as cm
    if v.kind not in ("open", "flap") or v.pose != "rest":
        return ()
    a, b, h, y = sizes(v)
    pts = [(round(-d, 4), round(z, 4)) for d, z in outline(.16 + a / 2, DECK + .06, a, b, h, v.kind == "flap")]
    e = -.16 - a
    lids = [cm.lid([(e, -y, DECK + .06), (e, y, DECK + .06), (e, y, DECK + .06 + h), (e, -y, DECK + .06 + h)], "top", "Flap", 90)] if v.kind == "flap" else []
    return (("body", cm.mark("BED", lids=lids, usual={"rubble": "Rubble", "sand": "Wet sand"}.get(v.cargo, "Gravel"), inside=("trough", {"outline": pts, "width": 2 * y - .016}))),)


MODULE = Body("skip_loader", "Skip loader", make, weight=2, length=(4.0, 5.4, .05, 4.4), asks=("bed", "frame_z"), usual=BARE, needs=OVER_THE_REAR, gives=("skip_loader",),
              fields=(Field("kind", "Skip", (Option("open", "Open", 4), Option("lid", "With lids", 1), Option("stack", "Two, one in the other", 1), Option("none", "None", 1), Option("flap", "With a flap at the rear", .5))),
                      Number("size", "Skip's size", 5, 10, 1, "m³"),
                      Field("pose", "Position", (Option("rest", "On the truck", 1), Option("setting", "Setting it down", 0))),
                      cargo(*loose("rubble", "soil", "sand")), FILL, COVERS), holds=inside, says=lambda v: {"fill": 100, "size": 7},
              high=high, mass=lambda v: 2.6 + (0 if v.kind == "none" else .6), least=lambda v: 4.0, standing=lambda v: v.pose == "setting",
              reach=lambda v: 4.1 + max(0, sizes(v)[0] - 3.5) if v.pose == "setting" and v.kind != "none" else .1)
