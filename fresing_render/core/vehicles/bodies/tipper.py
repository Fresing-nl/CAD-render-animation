"""Tipper to the rear (task 0883h): a square, a half-round or an insulated body on a ram behind the cab."""
import numpy as np

from dataclasses import replace

from ..kit import FRONT, Door, cross, plate, prism, solid
from ..trailer_walls import half_pipe, tarp_roof
from ..truck_frame import Body, Field, Number, Option
from . import _loads as G
from ._open import BARE, FILL, HALF, MORE, OVER_THE_REAR, SUB, Bed, arms, cargo, full, hinge, holds, ladder, loose, ram, rear_lid, subframe, tipped

D0, TILT = .34, 50.0                        # the ram stands before the front wall
Z0 = SUB + .05                              # the body's lowest line, on rubber blocks
TH = .16                                    # the hinge above the frame


GATES = {o.id: o for o in (Option("top", "Hangs from above", 6), Option("chute", "With a chute", 1), Option("bottom", "Folds down", .5), Option("doors", "Two doors", .5))}
GATE = Field("tailgate", "Tailgate", tuple(GATES.values()))


def tilt(v):
    return v.tilt or TILT


def _high(v):
    return v.height or {"square": 1.00, "half_round": 1.40, "insulated": 1.45}[v.shape]


def square(s, L, h, w, z0, floor, look="ribs", node="tip"):
    """A steel tub of plates: floor on cross beams, sides with posts, a rim. -> (inside half width)."""
    y, z1 = w / 2, floor + h
    s.box("TIPPER FLOOR", "body", (D0, L - .02), (-y + .05, y - .05), (floor - .012, floor), 0, node=node)
    for q in np.arange(D0 + .20, L - .15, .36 if s.near else 1.4):
        s.box("TIPPER BEARER", "body", (q - .03, q + .03), (-y + .06, y - .06), (floor - .10, floor - .013), .004, node=node)
    s.box("TIPPER RUNNER", "body", (D0 + .02, L - .10), (.335, .455), (z0, floor - .02), .008, both=True, node=node)
    s.box("TIPPER SILL", "body", (D0, L - .03), (y - .09, y - .004), (floor - .10, floor + .06), .012, both=True, node=node)
    s.box("TIPPER SIDE", "body", (D0 + .01, L - .05), (y - .058, y - .048), (floor + .05, z1 - .06), 0, both=True, node=node)
    s.box("TIPPER RIM", "body", (D0 - .02, L - .03), (y - .10, y), (z1 - .11, z1), .018, 2 if s.close else 1, both=True, node=node)
    n = max(3, round((L - D0) / (.62 if look == "ribs" else 1.5)))
    for k, q in enumerate(np.linspace(D0 + .05, L - .08, n + 1)):
        thick = .06 if 0 < k < n else .09
        s.box("TIPPER POST", "body", (q - thick / 2, q + thick / 2), (y - .049, y - .006), (floor + .05, z1 - .10), .010, both=True, node=node)
    if look == "smooth" and s.near:                                               # pressed edges along instead of many posts
        for z in np.linspace(floor + .05, z1 - .11, max(2, round(h / .33)) + 1)[1:-1]:
            s.box("TIPPER FOLD", "body", (D0 + .10, L - .13), (y - .050, y - .030), (z - .022, z + .022), .010, both=True, node=node)
    s.box("TIPPER FRONT", "body", (D0, D0 + .010), (-y + .06, y - .06), (floor, z1 + .12), 0, node=node)
    s.box("TIPPER FRONT RIM", "body", (D0 - .05, D0 + .03), (-y, y), (z1 + .06, z1 + .15), .014, node=node)
    for q in (.30, .62, y - .06):
        s.box("TIPPER FRONT POST", "body", (D0 - .055, D0 - .001), (q - .035, q + .035), (floor - .06, z1 + .07), .008, both=True, node=node)
    for z in np.arange(floor + .30, z1, .36) if s.near else ():
        s.box("TIPPER FRONT FOLD", "body", (D0 - .030, D0 - .001), (-y + .10, -.665), (z - .03, z + .03), .008, both=True, node=node)
    return y - .06


def gate(s, L, w, floor, z1, outline=None, node="tip"):
    """The tailgate: a plate in a frame, hung from two pins above, hooks below. -> number of its first part."""
    y = w / 2
    s.box("TAILGATE BRACKET", "body", (L - .115, L - .030), (y - .125, y - .102), (z1 - .06, z1 + .13), .006, both=True, node=node)      # on the body: it holds the pin
    since = s.count
    zone, s.zone = s.zone, 2
    if outline is None:
        s.box("TAILGATE", "body", (L - .010, L + .002), (-y + .03, y - .03), (floor - .04, z1 + .04), 0, node=node)
        s.box("TAILGATE FRAME", "body", (L + .003, L + .062), (y - .11, y - .02), (floor - .05, z1 + .10), .012, both=True, node=node)
        for z in np.linspace(floor + .0, z1 + .02, max(3, round((z1 - floor) / .42) + 1)):
            s.box("TAILGATE BEAM", "body", (L + .003, L + .055), (-y + .112, y - .112), (z - .045, z + .045), .012, node=node)
        for q in (.42,):
            s.box("TAILGATE POST", "body", (L + .003, L + .045), (q - .04, q + .04), (floor, z1), .010, both=True, node=node)
    else:
        s.end_plate("TAILGATE", "body", outline, (L - .008, L + .006), node=node)
        for z in np.linspace(floor + .50, z1 - .06, 3):
            m = max(abs(a) for a, b in outline if abs(b - z) < .20) if any(abs(b - z) < .20 for a, b in outline) else y
            s.box("TAILGATE BEAM", "body", (L + .007, L + .062), (-m + .07, m - .07), (z - .045, z + .045), .012, node=node)
        for q in (0, .62):
            s.box("TAILGATE POST", "body", (L + .007, L + .050), (q - .04, q + .04), (floor + (.10 if q == 0 else .30), z1 + .02), .010, both=bool(q), node=node)
    if outline is not None:
        s.box("TAILGATE FRAME", "body", (L + .003, L + .062), (y - .10, y - .035), (z1 - .32, z1 + .14), .012, both=True, node=node)
    s.box("TAILGATE ARM", "body", (L - .11, L + .062), (y - .10, y - .035), (z1 + .05, z1 + .14), .014, both=True, node=node)
    s.pin("TAILGATE PIN", L - .07, (y - .13, y - .01), z1 + .095, .030, node=node, both=True)
    if s.near and outline is None:
        for q in (y - .32,):
            s.box("TAILGATE HOOK", "steel", (L - .02, L + .080), (q - .03, q + .03), (floor - .13, floor - .02), .010, both=True, node=node)
    s.zone = zone
    return since


def tailgate(s, v, L, w, floor, z1, out=None, up=0.0, node="tip"):
    """The tailgate as it was chosen, where it is when the body is tipped by ``up`` degrees."""
    kind = v.tailgate
    since = gate(s, L, w, floor, z1, out, node)
    if kind == "chute":                                                              # a slide in the gate, a trough below it
        zone, s.zone = s.zone, 2
        c = floor + .06
        s.box("CHUTE FRAME", "body", (L + .003, L + .075), (-.36, .36), (c - .10, c + .56), .010, node=node)
        s.box("CHUTE SLIDE", "steel", (L + .076, L + .084), (-.27, .27), (c - .02 + (.30 if up else 0), c + .46 + (.30 if up else 0)), 0, node=node)
        s.box("CHUTE GUIDE", "steel", (L + .070, L + .096), (.27, .31), (c - .04, c + .82), .004, both=True, node=node)
        s.box("CHUTE LEVER", "steel", (L + .096, L + .116), (-.02, .02), (c + .40, c + .98), .005, node=node)
        s.side_plate("CHUTE SIDE", "body", [(L + .06, c + .06), (L + .42, c - .26), (L + .42, c - .40), (L + .06, c - .10)], (.262, .270), node=node)
        s.side_plate("CHUTE FLOOR", "body", [(L + .06, c - .10), (L + .42, c - .40), (L + .42, c - .408), (L + .06, c - .108)], (-.268, .268), both=False, node=node)
        s.zone = zone
    elif kind in ("bottom", "doors") and s.near:                                       # its hinges
        for q in (.35, .95) if kind == "bottom" else ():
            s.box("TAILGATE HINGE", "steel", (L - .03, L + .075), (q - .06, q + .06), (floor - .13, floor - .05), .010, both=True, node=node)
        for z in np.linspace(floor + .15, z1 - .15, 3) if kind == "doors" else ():
            s.box("TAILGATE HINGE", "steel", (L - .03, L + .075), (w / 2 - .035, w / 2 + .008), (z - .06, z + .06), .008, both=True, node=node)
        if kind == "doors":
            s.box("TAILGATE JOINT", "dark", (L + .001, L + .0635), (-.004, .004), (floor - .04, z1 + .04), 0, node=node)
            s.tube("TAILGATE BAR", "steel", [(L + .078, .12, floor - .08), (L + .078, .12, z1 + .06)], .016, 8, both=True, node=node)
    if up:
        if kind == "top":
            s.turned(since, "y", (L - .07, z1 + .095), -up * .92)
        elif kind == "bottom":
            over = getattr(v, "frame_z", None) or .95
            hang = np.degrees(np.arcsin(min(1.0, (over + floor - .09 - .34 * np.sin(np.radians(up)) - .12) / (z1 - floor + .16))))      # it stops above the road
            s.turned(since, "y", (L + .02, floor - .09), min(90.0 + (90 - up) * .55, 90 - up + hang))
        elif kind == "doors":
            _apart(s, since, L, w)
    return since


def _apart(s, since, L, w):
    """The tailgate cut in the middle: both leaves stand open along the sides."""
    got, s.m.parts[since:] = s.m.parts[since:], []
    for p in got:
        if p.name in ("TAILGATE BRACKET", "TAILGATE ARM", "TAILGATE PIN", "TAILGATE HINGE"):
            s.m.parts.append(p)
            continue
        for q in (1, -1):
            V = p.V.copy()
            if V[:, 1].min() * q >= -.02 or V[:, 1].max() * q <= .02:
                if p.V[:, 1].mean() * q < 0 or p.name == "TAILGATE JOINT":
                    continue
            V[:, 1] = np.where(V[:, 1] * q < .01, .01 * q, V[:, 1])                      # (a plate or a beam across: its half)
            a, c = np.radians(255.0) * q, np.array([s.x(L - .01), q * (w / 2 + .012), 0])
            R = np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]])
            s.m.parts.append(replace(p, V=(V - c) @ R.T + c, N=p.N @ R.T))


def make(v):
    s, L, h = Bed(v), v.length, _high(v)
    TILT = tilt(v)
    w, up = 2 * HALF - .01, v.pose == "up"
    subframe(s, .04, L - .06)
    hinge(s, L - .32, TH, .56)
    pin = (L - .32, TH)
    if s.near:
        for d in np.arange(.8, L - .7, .9):                                          # rubber blocks the body lies on
            s.box("REST BLOCK", "black", (d - .06, d + .06), (.345, .445), (SUB, Z0 - .002), .008, both=True)
    s.box("RAM CRADLE", "chassis", (.03, .31), (-.355, .355), (-.06, SUB + .02), .010)
    arms(s, L)
    if v.shape == "square":
        floor = Z0 + .20
        half = square(s, L, h, w, Z0, floor, v.look)
        z1, out = floor + h, None
    else:
        floor, z1 = Z0 + .05, Z0 + .05 + h
        hull = v.shape == "insulated"
        thick, W = (.085, w - .11) if hull else (.03, w - .12)
        out = half_pipe(s, D0 + .16, L, W, floor, z1, thick, node="tip", rake=.16, round_=min(.86, (h - .25) / (W / 2)))
        half = W / 2 - thick - .01
        s.box("TIPPER RUNNER", "body", (D0 + .20, L - .15), (.335, .455), (Z0, floor + .16), .008, both=True, node="tip")
        n = max(3, round((L - D0) / (1.05 if not hull else 1.3)))
        for q in np.linspace(D0 + .42, L - .22, n):                                  # saddles under the round floor; bands round the insulated one
            M = prism(cross([(-.98, floor + .42), (-.50, Z0 + .01), (.50, Z0 + .01), (.98, floor + .42)]), FRONT, s.x(q) - .03, s.x(q) + .03) - prism(cross(out), FRONT, s.x(q) - 1, s.x(q) + 1)
            if s.near and not hull:
                s.add(solid("TIPPER SADDLE", "body", M, 30, "tip"))
            if hull:
                band = cross([(a * 1.007, b if b > z1 - .001 else b - .009) for a, b in out]) - cross(out)
                s.add(solid("INSULATION BAND", "alu", prism(band, FRONT, s.x(q) - .025, s.x(q) + .025), 30, "tip"))
        a = W / 2
        s.box("TIPPER RIM", "body", (D0 - .02, L - .01), (a - .05, a + .055), (z1 - .10, z1 + .012), .020, 2 if s.close else 1, both=True, node="tip")
        s.box("TIPPER RIM", "body", (D0 - .06, D0 + .02), (-a - .04, a + .04), (z1 - .10, z1 + .012), .016, node="tip")
        for q in (.24, .30):
            s.side_plate("RAM BRACKET", "body", [(D0 + .12, floor + .5), (D0 + .02, floor + .5), (D0 - .03, z1 - .06), (D0 + .02, z1 - .06)], (q - .008, q + .008), node="tip")
        if hull and s.near:                                                          # two thermometer holes with caps: the law for hot asphalt
            for q in (.33, .67):
                s.box("THERMOMETER", "steel", (D0 + (L - D0) * q - .03, D0 + (L - D0) * q + .03), (a - .002, a + .022), (z1 - .42, z1 - .36), .008, both=True, node="tip")
    top = z1 + (.15 if v.shape == "square" else .02)
    free = v.frame_z + top - v.cab_roof                                              # over the cab's roof only when there is room
    ahead = .62 if free > .12 and not up else .0
    if ahead:
        s.box("TIPPER CANOPY", "body", (-ahead, D0 + .02), (-w / 2 + .06, w / 2 - .06), (top + .002, top + .014), .003, node="tip")
        for q in (.35, 1.05):
            s.side_plate("CANOPY RIB", "body", [(-ahead + .02, top + .001), (D0, top + .001), (D0, top - .07), (-ahead + .3, top - .03)], (q - .006, q + .006), node="tip")
    tailgate(s, v, L, w - (0 if out is None else .14), floor, z1, None if out is None else [(a * .985, b) for a, b in out], TILT if up else 0.0)
    extra = v.boards or 0.0
    if extra:                                                                        # planks in brackets on the sides' edge
        y = w / 2 - .055
        m = max(1, round(extra / .20)) if s.near else 1
        for k in range(m):
            s.box("TOP BOARD", "wood", (D0 + .02, L - .06), (y - .015, y + .015), (z1 + .004 + extra * k / m, z1 + extra * (k + 1) / m - .004), .004, both=True, node="tip")
        for d in np.linspace(D0 + .25, L - .30, max(2, round((L - D0) / 1.1))):
            s.box("TOP BOARD HOLDER", "steel", (d - .03, d + .03), (y + .015, y + .025), (z1 - .08, z1 + extra - .02), .003, both=True, node="tip")
    if v.cover == "tarp" and not up and v.cargo == "empty" or v.cover == "tarp" and v.cargo != "empty" and not up:
        tarp_roof(s, -(D0 + .02), L - .02, z1 + .03, w - .04, .16, node="tip", mat="black")
    elif v.cover == "tarp":
        s.tube("COVER ROLL", "black", [(D0 + .1, w / 2 - .02, z1 + .06), (L - .1, w / 2 - .02, z1 + .06)], .055, 12, node="tip")
    if v.cargo != "empty":
        a, b = (D0 + (L - D0) * .42, L - .03) if up else (D0 + (.02 if out is None else .20), L - .02)
        f, tall = full(v), h + extra
        fill = floor + (h * .42 if up else tall * .70 if v.cover == "none" else h * .66) * f
        if out is not None:                                                          # as wide as the round body is at that height
            half = min([half] + [abs(y) for y, z in out if abs(z - fill) < .08]) - thick - .005 if fill < z1 - .1 else half
        G.heap(s, a, b, half, fill, min(fill + h * .34 * min(1, .4 + f), z1 + extra + (.30 if v.cover == "none" else .02)), v.cargo, "tip")
    if s.near and not up and v.ladder == "yes":
        ladder(s, D0 - .06, -.95, floor, z1, -.34, "tip")
    head = (.17, z1 - .10)
    s.m.doors["tip"] = Door((s.x(pin[0]), 0.0, pin[1]), "y", TILT)
    s.pin("RAM HEAD PIN", head[0], (-.30, .30), head[1], .032, node="tip")
    if out is None:
        s.box("RAM BRACKET", "body", (head[0] - .05, D0), (.22, .25), (head[1] - .07, head[1] + .07), .006, both=True, node="tip")
    if up:
        ram(s, (.17, .05), tipped(head, pin, TILT), .098, 4, .30)
    else:
        ram(s, (.17, .05), head, .098, 1, .86)
    far = [plate("w", "body", ([(-w / 2, z1), (-w / 2, floor), (w / 2, floor), (w / 2, z1)] if out is None else [(-w / 2, z1), (-w / 2, floor + .6), (-w / 4, floor), (w / 4, floor), (w / 2, floor + .6), (w / 2, z1)]),
                 FRONT, s.x(L), s.x(D0), node="tip")]
    return s.finish([(0, L, .45, 0, Z0)], {"tip": 1.0} if up else None, far)


def _top(v):
    h = _high(v)
    z1 = (Z0 + .20 if v.shape == "square" else Z0 + .05) + h
    if v.pose == "up":
        return max(tipped((D0 - .06, z1 + max(.16, .02 + (v.boards or 0))), (v.length - .32, TH), tilt(v))[1], z1 + .20)
    return z1 + (v.boards or 0) + (.35 if v.cargo != "empty" else .20)


def _top_down(v):
    return (Z0 + .20 if v.shape == "square" else Z0 + .05) + _high(v)


def reach(v):
    if v.pose == "rest":
        return .12 if v.tailgate != "chute" else .44
    pin = (v.length - .32, TH)
    out = max(0.0, tipped((v.length + .06, _top_down(v)), pin, tilt(v))[0] - v.length) + .35
    if v.tailgate == "top":
        return max(out, _swung(v))
    return out + {"bottom": _high(v) + .1, "chute": .55, "doors": .30}[v.tailgate]


def _swung(v):
    """The hanging tailgate's lower edge."""
    a = tilt(v)
    if a > 40:
        return 0.0
    h = _high(v) + .3
    return tipped((v.length + .06, _top_down(v)), (v.length - .32, TH), a)[0] - v.length + h * np.sin(np.radians(a * .1)) + .25


def check(v, lay):
    if v.shape != "square" and v.tailgate in ("bottom", "doors"):
        yield "The tailgate of a round body hangs from above", ("body_tailgate", "body_shape")


def inside(v):
    """Its inside for loose material (0898), with the tailgate as its lid."""
    floor, z1, w = _top_down(v) - _high(v), _top_down(v), 2 * HALF - .01
    half = w / 2 - .06 if v.shape == "square" else (w - .12) / 2 - .09
    by = {"top": "bottom", "bottom": "top", "doors": "side", "chute": "bottom"}[v.tailgate]
    lid = rear_lid(-v.length, half if v.tailgate != "chute" else .27, floor, z1 if v.tailgate != "chute" else floor + .46, "Tailgate", by)
    return holds(-v.length, -D0, half, floor, z1, v, (lid,))


MODULE = Body("tipper", "Tipper", make, weight=3, length=(3.6, 7.2, .05, 5.0), asks=("bed", "frame_z", "cab_roof"), usual=BARE, needs=OVER_THE_REAR, gives=("open", "tips"),
              fields=(Field("shape", "Shape", (Option("square", "Square", 3), Option("half_round", "Half round", 3), Option("insulated", "Insulated, for asphalt", 1))),
                      Number("height", "Side height", .60, 1.80, .10),
                      Field("look", "Square sides", (Option("ribs", "Posts", 2), Option("smooth", "Folded, few posts", 1))),
                      Field("cover", "Cover", (Option("none", "None", 2), Option("tarp", "Cloth", 1))),
                      Field("pose", "Position", (Option("rest", "Down", 1), Option("up", "Tipped", 0))),
                      cargo(*loose("sand", "gravel", "asphalt")), FILL,
                      GATE,
                      Number("tilt", "Tipped by", 5, 50, 5, "°", group=MORE), Number("boards", "Boards on top of the sides", 0, .40, .10, group=MORE),
                      Field("ladder", "Ladder at the front", (Option("yes", "Yes", 1), Option("none", "None", 0)), group=MORE)), check=check, holds=inside,
              says=lambda v: {"fill": 100, "tilt": 50, "boards": 0.0, "height": _high(v)},
              high=_top, mass=lambda v: .9 + .35 * v.bed, least=lambda v: 6.0, standing=lambda v: v.pose == "up",
              reach=reach, width=lambda v: 2.55 if v.pose != "up" else 3.25 if v.tailgate == "doors" else 2.62)
