"""How doors, windows, hatches … stand in a closed body's walls (task 0893a; no Blender). Where they stand: ``body_places.py``.

Everything is drawn once, as if it stood in the left wall (``Closed``: ``d`` backwards, y out, z up), and then put where it belongs
(``apart``): the right wall, the rear, the front, the roof; hinges at the front edge are the mirror image. ``set_in`` = all of them. What a body with
such walls says to ``Body`` is in ``walls``, ``opens``, ``quick``.
"""
from __future__ import annotations

import contextlib
import math
from dataclasses import replace

import numpy as np

from .. import body_places as P
from .. import contour, kit
from ..kit import FRONT, Door, plate, rbox, rect
from ..spec import LEGAL
from ..truck_frame import Option
from ._closed import FLOOR, SUB, pressed, rear, rear_frame, strip, tape

BASE = FLOOR + P.SILL                     # where "0 above the floor" is
INSET = .18                               # metres from the roof's edge to where its places are counted from
PLACES = P.field_()
CLOSED = Option("wall", "Closed wall", 0)              # one more choice of a body's ``rear``: then things can stand there
FLAT = .012                               # a wall's face lies this much behind its rails


# --------------------------------------------------------------------------------------------- the walls a body has
def walls(v, lay, high, wide, top=.22, over=False, unit=None) -> dict:
    """Its five walls for ``body_places``: ``high`` and ``wide`` of the body, ``top`` = from the highest opening to the roof, ``over`` = the body goes over the
    cab, ``unit`` = (half its width, its lower edge, its upper edge) above the frame of what hangs on the front wall."""
    L, H = lay.bed, round(SUB + high - top - BASE, 4)
    up = lambda z: z - BASE                                                                          # noqa: E731
    out = {}
    for i, s in (("left", 1), ("right", -1)):
        out[i] = P.Wall(i, L, H, flip=s < 0, under=lay.beside_frame(s, .12, L - .12))
    lift = next((p for p in lay.puts if p.field == "rear" and p.thing.id == "tail_lift"), None)
    kept = (P.Keep(0, wide, -1, up(1.78 + FLOOR), "the tail lift stands there when it is put away"),) if lift is not None and lift.own.get("kind") != "under" else ()
    out["rear"] = P.Wall("rear", wide, H, kept, "" if v.rear == "wall" else "The rear is one large door; with a closed wall there (Rear) things can be set in it", ends=(.11, .11))
    kept = [P.Keep(0, wide, -1, up(lay.top - lay.frame_z + .02), "the cab stands there")]
    if unit:
        kept.append(P.Keep(wide / 2 - unit[0] - .03, wide / 2 + unit[0] + .03, up(unit[1] - .06), up(unit[2] + .06), "the cooling unit hangs there"))
    out["front"] = P.Wall("front", wide, H, tuple(kept), "The body goes on over the cab there" if over else "", ends=(.14, .14), flip=True)
    now, most = lay.frame_z + SUB + high, LEGAL["height"]
    nots = tuple((s.id, f"{s.label}: with it on the roof the truck is {math.ceil((now + above(s.id)) * 100 - .005) / 100:.2f} m high, at most {most:.2f} m") for s in P.SORTS if "roof" in s.walls and now + above(s.id) > most + 9e-5)
    out["roof"] = P.Wall("roof", L, round(wide - 2 * INSET, 4), ends=(.20, .24), nots=nots)
    return out


def opens(v) -> bool:
    """Does it have something in its sides that opens?"""
    return any(i["wall"] in ("left", "right") and P.sort_of(i["sort"]).opens for i in v.places or ())


def above(sort: str) -> float:
    return .085 if sort == "vent" else .035


def tops(v) -> float:
    """How far what stands on the roof reaches above it (put away)."""
    return max([0.0] + [above(i["sort"]) for i in v.places or () if i["wall"] == "roof"])


def shows(v) -> bool:
    """Can one look inside?"""
    return v.open != "closed" or any(i["open"] > 0 and P.sort_of(i["sort"]).hole or i["sort"] == "window" for i in v.places or ())


def share(v, i) -> float:
    """How far it stands open, 0 … 1: its own, or what the whole body says."""
    all_of = {"left": ("side", "all"), "right": ("side", "all"), "rear": ("rear", "all")}.get(i.wall, ("all",))
    return max(i.open, 1.0 if v.open in all_of and P.sort_of(i.sort).opens and not (i.sort == "window" and i.hinge == "fixed") else 0.0)


def nothing_opens(v, short="side_door"):
    """Says when it is to stand open where nothing opens."""
    if v.open == "side" and getattr(v, short) == "none" and not opens(v):
        yield "This body has no door in its side", ("body_open", "body_" + short) if v.places is None else ("body_open",)
    if v.open == "rear" and v.rear == "wall" and not any(i["wall"] == "rear" and P.sort_of(i["sort"]).opens for i in v.places or ()):
        yield "The rear is a closed wall: nothing opens there", ("body_open", "body_rear")


# --------------------------------------------------------------------------------------------- from the left wall to the others
def frame_of(b, wall: str) -> tuple:
    """(R, t): from the left wall's coordinates (x forward, y left, z up) to this wall's."""
    L, h = b.L, b.h
    if wall == "right":
        return np.diag([1.0, -1, 1]), np.zeros(3)
    if wall == "rear":
        return np.array([[0., -1, 0], [1, 0, 0], [0, 0, 1]]), np.array([h - L, h, 0])
    if wall == "front":
        return np.array([[0., 1, 0], [1, 0, 0], [0, 0, 1]]), np.array([-h, h, 0])
    if wall == "roof":
        return np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]]), np.array([0, h, b.top + FLAT - h])
    return np.eye(3), np.zeros(3)


_AXIS = {"x": (0, 1), "y": (1, -1), "z": (2, 1)}                      # how ``kit.Door`` turns: its axis, and the way round it


def moved_door(d: Door, R, t) -> Door:
    at = tuple(float(c) for c in R @ np.asarray(d.pivot, float) + t)
    if d.how == "slide":
        return replace(d, pivot=at, far=tuple(float(c) for c in R @ np.asarray(d.far, float)))
    k, way = _AXIS[d.how]
    u = R[:, k] * d.far * way * round(np.linalg.det(R))
    k = int(np.abs(u).argmax())
    how = "xyz"[k]
    return replace(d, pivot=at, how=how, far=float(u[k]) * _AXIS[how][1])


@contextlib.contextmanager
def apart(b, wall: str, turned=None):
    """What is drawn in here as standing in the left wall stands in ``wall``; ``turned`` = the place (d) round which front and rear change."""
    kept = b.out, b.lamps, b.doors, b.shares, b.sides
    b.out, b.lamps, b.doors, b.shares, b.sides = [], [], {}, {}, (1,)
    yield
    (out, lamps, doors, shares), (b.out, b.lamps, b.doors, b.shares, b.sides) = (b.out, b.lamps, b.doors, b.shares), kept
    R, t = frame_of(b, wall)
    if turned is not None:
        R, t = R @ np.diag([-1.0, 1, 1]), t + R @ np.array([-2 * turned, 0, 0])
    b.out += [p.moved(R, t) for p in out]
    b.lamps += [replace(q, at=tuple(float(c) for c in R @ np.asarray(q.at, float) + t), aim=tuple(float(c) for c in R @ np.asarray(q.aim, float))) for q in lamps]
    b.doors.update({n: moved_door(d, R, t) for n, d in doors.items()})
    b.shares.update(shares)


# --------------------------------------------------------------------------------------------- the holes they need
class Things:
    """What stands in the walls of one body while it is drawn."""
    def __init__(self, b, v):
        self.b, self.v = b, v
        self.items = [P.item_of(d, k) for k, d in enumerate(v.places or ())]
        b.few = not v.close and len(self.items) > 5                          # many things: rounder edges only from close by

    def on(self, wall):
        return [i for i in self.items if i.wall == wall]

    def holes(self, wall) -> tuple:
        """((d0, d1, z0, z1), …) of a side wall, as ``_closed.wall`` takes them."""
        return tuple((i.at, i.end, BASE + i.up, BASE + i.top) for i in self.on(wall) if P.sort_of(i.sort).hole)

    def last(self) -> float:
        """How near to the rear something stands out from a side, a leaf that lies along it when it is open too."""
        return max([0.0] + [i.room()[1] for w in ("left", "right") for i in self.on(w)] + [e for w in ("left", "right") for i in self.on(w) if i.swing == P.FAR for _a, e in P.leaves(i)])

    def draw(self):
        for i in self.items:
            with apart(self.b, i.wall, (i.at + i.end) / 2 if i.hinge == "front" else None):
                z0 = (INSET if i.wall == "roof" else BASE) + i.up
                DRAW[i.sort](self.b, i, z0, z0 + i.high, share(self.v, i), f"place{i.number + 1}")
        for wall in ("left", "right"):
            for i in self.on(wall):
                if i.step:
                    with apart(self.b, wall):
                        tread(self.b, *i.step, i.open if i.sort == "step" else float(share(self.v, i) > 0))

    def sticker(self, m) -> None:
        """The sticker goes to the widest free piece of each side; when there is none, there is none."""
        out = []
        for s, _x, z, w, h, y in m.logo:
            lo, hi = z - h / 2 - BASE, z + h / 2 - BASE
            cuts = sorted((a, e) for a, e, q0, q1 in (i.room() for i in self.on("left" if s > 0 else "right")) if q0 < hi and lo < q1)
            free, at = [], .25
            for a, e in cuts:
                free.append((at, a))
                at = max(at, e)
            a, e = max([*free, (at, self.b.L - .25)], key=lambda q: q[1] - q[0])
            if e - a > 1.0:
                f = min(1.0, (e - a - .20) / w)
                out.append((s, -(a + e) / 2 if f < 1 or cuts else _x, z, w * f, h * f if f < 1 else h, y))
        m.logo = out


# --------------------------------------------------------------------------------------------- walls with holes at any height
def spans(a, e, holes, z0, z1, m=.06) -> list:
    """What is left of a rail from ``a`` to ``e`` at the height z0 … z1."""
    out, at = [], a
    for h0, h1, q0, q1 in sorted(holes):
        if q0 - m < z1 and z0 < q1 + m:
            if h0 - m > at:
                out.append((at, h0 - m))
            at = max(at, h1 + m)
    return [(x, y) for x, y in [*out, (at, e)] if y - x > .03]


def uprights(b, ds, holes, z0, z1, half, one) -> None:
    """Uprights at ``ds`` as far as no hole is in their way: ``one(d, z0, z1)`` draws a piece."""
    for d in ds:
        cuts = sorted((q0 - .05, q1 + .05) for h0, h1, q0, q1 in holes if h0 - .05 - half < d < h1 + .05 + half)
        at = z0
        for q0, q1 in [*cuts, (z1, z1)]:
            if q0 - at > .20 and not (at > z0 and q0 >= z1 and cuts and min(c[0] for c in cuts) <= z0):       # (nothing above a door)
                one(d, at, q0)
            at = max(at, q1)


def side_wall(b, style, holes, n=None, mat="body", trim="alu", thick=.030, d0=.07, inside="plate_white"):
    """``_closed.wall`` for holes at any height: posts and ribs stop above and below them. ``n`` = how many posts."""
    h, d1, z0, z1 = b.h, b.L - .09, FLOOR - .02, b.top - .10
    at = h - FLAT
    cut = [rect(a, c, e, f, .012, 2) for a, e, c, f in holes]
    if style == "ribbed":
        at = h - .006
        k = len(b.out)
        pressed(b, d0, d1, at, z0, z1, .232 if b.near else .464, .032, mat)
        if b.near and holes:                                                 # one sheet with its ribs, the holes cut through it
            sheet = b.out.pop(k)
            M = kit.manifold(sheet)
            for a, e, q0, q1 in holes:
                M = M - kit.manifold(rbox("", mat, (e - a + .05, .3, q1 - q0 + .05), (-(a + e) / 2, b.sides[0] * at, (q0 + q1) / 2), 0, 0))
            q = kit.solid(sheet.name, mat, M, 30)
            q.zone = sheet.zone
            b.out.insert(k, q)
        b.across("BOX WALL INNER", inside, rect(d0, z0, d1, z1, 0, 1), h - .056, h - .046, both=True, holes=cut)
        return
    b.across("BOX WALL", mat, [(d0, z0), (d1, z0), (d1, z1), (d0, z1)], at - thick, at, both=True, holes=cut)
    if b.near:
        b.across("BOX LINING", inside, [(d0, FLOOR), (d1, FLOOR), (d1, z1), (d0, z1)], at - thick - .005, at - thick, both=True, holes=cut)
    if style == "posts" and b.near:
        def post(d, q0, q1):
            b.upright("WALL POST", trim, [(d - .040, at - .002), (d - .040, at + .002), (d - .022, at + .003), (d - .016, at + .011), (d + .016, at + .011), (d + .022, at + .003), (d + .040, at + .002), (d + .040, at - .002)], q0, q1, both=True)
            b.rivets([(d + q, at + .002, z) for z in np.arange(q0 + .07, q1 - .04, .12) for q in (-.031, .031)], .006)
        uprights(b, np.linspace(d0, d1, (n or max(2, round((d1 - d0) / .61)) - 1) + 2)[1:-1], holes, .212, z1 - .03, .040, post)
    b.rivets([(d, h - .010, .200) for a, e in spans(d0 + .1, d1 - .05, holes, .19, .21, .05) for d in np.arange(a, e, .15)], .006)
    b.rivets([(d, h - .002, b.top - .105) for d in np.arange(d0 + .1, d1 - .05, .15)], .006)


def rear_wall(b, things, frame_mat, mat="body", **kw) -> tuple:
    """The rear frame with a closed wall in it."""
    fr = y1, z0, z1 = rear_frame(b, frame_mat, **kw)
    f, holes = b.L - FLAT, [rect(b.h - i.end, BASE + i.up, b.h - i.at, BASE + i.top, .012, 2) for i in things.on("rear") if P.sort_of(i.sort).hole]
    zone, b.zone = b.zone, 2
    b.put(plate("REAR WALL", mat, rect(-y1 - .02, z0 - .02, y1 + .02, z1 + .02, 0, 1), FRONT, -f, -f + .032, 0, "body", tuple(holes)))
    b.zone = zone
    if b.near:
        b.put(plate("BOX LINING", "plate_white", rect(-y1, FLOOR, y1, z1, 0, 1), FRONT, -f + .032, -f + .038, 0, "body", tuple(holes)))
    return fr


def rear_of(b, v, things, behind, frame_mat, tape_y=None, face=-.0105, **kw) -> tuple:
    """The rear as it was chosen: doors, a roller door, or a closed wall with things in it; and the body's reflecting tape. ``face`` = where the sides' face
    lies against the body's own width."""
    if v.rear == "wall":
        fr = rear_wall(b, things, frame_mat, **{k: kw[k] for k in ("post", "head", "sill") if k in kw})
    else:
        if v.rear == "double" and things.last() > b.L - 1.35:                # (else its leaves lie along the sides: something stands there)
            kw["far"] = -100
        fr = rear(b, v.rear, behind, frame_mat, **kw)
    y, z = (b.h - .009, .188) if tape_y is None else tape_y
    red = (fr[0], FLOOR + .10, fr[2] - .07)
    n = len(b.out), len(b.lamps)
    tape(b, y, z, (b.L + .010, *red) if v.rear == "double" and not behind else None, b.h + face)
    _corners_give_way(b, things, *n)
    if v.rear == "wall":
        tape_wall(b, things, *red)
    return fr


def _corners_give_way(b, things, n, k) -> None:
    """The tape's upper corners (their strips come after the line's, left and right by turns) go where something stands in the wall."""
    gone = set()
    for m, (x, u, dx, dz) in enumerate(contour.side(-b.L + .15, -.15, 0, b.top - .14)):
        for r, name in enumerate(("left", "right")):
            if m and any(i.at - .04 < -x + dx / 2 and -x - dx / 2 < i.end + .04 and BASE + i.up - .04 < u + dz / 2 and u - dz / 2 < BASE + i.top + .04 for i in things.on(name)):
                gone |= {2 * q + r for q in ((1, 2) if m < 3 else (3, 4))}       # both strips of that corner
    b.out[n:] = [p for j, p in enumerate(b.out[n:]) if j not in gone]
    b.lamps[k:] = [q for j, q in enumerate(b.lamps[k:]) if j not in gone]


def tape_wall(b, things, y1, z0, z1) -> None:
    """The red tape on a closed rear wall, round its edge; what is left of it beside the things that stand there."""
    for k, (w, u, dy, dz) in enumerate(contour.rear(y1 - .05, z0, z1, middle=0.0)):
        for s, side in ((1, "L"), (-1, "R")):
            flat = dy > dz
            a, e = (s * w - dy / 2, s * w + dy / 2) if flat else (u - dz / 2, u + dz / 2)
            stand = []
            for i in things.on("rear"):
                ys, zs = (b.h - i.end, b.h - i.at), (BASE + i.up, BASE + i.top)
                stand.append((*ys, *zs) if flat else (*zs, *ys))
            c, half = (u, dz / 2) if flat else (s * w, dy / 2)
            for j, (p, q) in enumerate(spans(a, e, stand, c - half, c + half, .03)):
                if q - p > .10:
                    size, at = ((.002, q - p, dz), (-b.L + .010, (p + q) / 2, u)) if flat else ((.002, dy, q - p), (-b.L + .010, s * w, (p + q) / 2))
                    parts, lamps = strip(f"tape_rear{k or ''}{'abcdefgh'[j - 1] if j else ''}.{side}", "red", size, at, (-1, 0, 0))
                    b.out += parts
                    b.lamps += lamps


def cut_front(b, things) -> None:
    """The front wall with what stands in it: its sheet and lining cut."""
    holes = [i for i in things.on("front") if P.sort_of(i.sort).hole]
    _cut(b, ("BOX FRONT", "BOX LINING"), [((1.2, i.wide, i.high), (0, b.h - (i.at + i.end) / 2, BASE + (i.up + i.top) / 2)) for i in holes], lambda p: p.V[:, 0].min() > -.2)


def cut_roof(b, things) -> None:
    holes = [i for i in things.on("roof") if P.sort_of(i.sort).hole]
    _cut(b, ("ROOF SHEET", "ROOF BOW"), [((i.wide, i.high, 1.0), (-(i.at + i.end) / 2, b.h - INSET - (i.up + i.top) / 2, b.top)) for i in holes], lambda p: True)


def _cut(b, names, boxes, mine) -> None:
    if not boxes or not b.near:
        return
    for k, p in enumerate(b.out):
        if p.name not in names or not mine(p):
            continue
        lo, hi = p.V.min(0), p.V.max(0)
        hit = [q for q in boxes if all(abs(q[1][a] - (lo[a] + hi[a]) / 2) < (q[0][a] + hi[a] - lo[a]) / 2 for a in range(3))]
        if hit:
            M = kit.manifold(p)
            for size, at in hit:
                M = M - kit.manifold(rbox("", p.mat, size, at, 0, 0))
            q = kit.solid(p.name, p.mat, M, 30)
            q.zone = p.zone
            b.out[k] = q


# --------------------------------------------------------------------------------------------- what stands in them
def nr(b, n: int, few: int = 1) -> int:
    """How many pieces a rounding gets."""
    return few if b.few else n


def frame(b, d, e, z0, z1, lip=.045, out=.008, mat="alu", seal=True, deep=.040):
    y = b.h - FLAT
    if not b.near:
        return
    b.across("SIDE DOOR FRAME", mat, rect(d - lip, z0 - lip, e + lip, z1 + lip, .03, nr(b, 3)), y - deep, y + out, holes=(rect(d, z0, e, z1, .02, nr(b, 3)),))
    if seal:
        b.across("SIDE DOOR SEAL", "black", rect(d - .002, z0 - .002, e + .002, z1 + .002, .02, nr(b, 3)), y - .036, y - .004, holes=(rect(d + .016, z0 + .016, e - .016, z1 - .016, .016, nr(b, 3)),))


def pin(b, d0, d1, y, z0, z1):
    b.rod("SIDE DOOR HINGE", "stainless", [(d0, y, z0), (d1, y, z1)], .011, nr(b, 8, 4))


def leaf(b, d, e, z0, z1, node, front=False, grip=True, mat="body", y=None, seal=False):
    """A leaf that turns about its rear edge (``front``: its front edge), its hinges there and a handle in its bowl at the other."""
    y, tall = b.h - FLAT if y is None else y, z1 - z0
    u = (lambda a, c: (d + e - c, d + e - a)) if front else (lambda a, c: (a, c))                      # noqa: E731
    hand = z0 + min(.94, tall * .5)
    bowl = rect(u(d + .06, d + .20)[0], hand - .08, u(d + .06, d + .20)[1], hand + .08, .02, nr(b, 3))
    grip = grip and tall > .5 and e - d > .40
    if not b.near:
        return b.box("SIDE DOOR", mat, (d + .008, e - .008), (y - .034, y + .006), (z0 + .008, z1 - .008), 0, node=node, seg=0)
    b.across("SIDE DOOR", mat, rect(d + .008, z0 + .008, e - .008, z1 - .008, .018, nr(b, 3)), y - .034, y + .006, node=node, holes=(bowl,) if grip else (), bevel=.003 if b.v.close else 0)
    b.across("SIDE DOOR LINING", "plate_white", rect(d + .040, z0 + .040, e - .040, z1 - .040, .018, 1), y - .038, y - .033, node=node)
    if tall > 1.2:
        b.box("DOOR RIB", "alu", (d + .06, e - .06), (y - .050, y - .037), ((z0 + z1) / 2 - .035, (z0 + z1) / 2 + .035), .005, node=node)
    if seal:                                                                 # the rubber where two leaves meet
        b.box("SIDE DOOR SEAL", "rubber", u(d - .008, d + .010), (y - .010, y + .010), (z0 + .01, z1 - .01), .003, node=node)
    if grip:
        b.across("DOOR BOWL", "black", bowl, y - .030, y - .022, node=node)
        b.box("DOOR CATCH", "stainless", u(d + .07, d + .19), (y - .012, y + .004), (hand - .015, hand + .015), .006, node=node)
    for z in ((z0 + .18, (z0 + z1) / 2, z1 - .18) if tall > 1.2 else (z0 + .14, z1 - .14)):
        b.box("SIDE DOOR HINGE", "stainless", u(e - .13, e + .035), (y + .006, y + .013), (z - .022, z + .022), .003, node=node)
        p = u(e + .006, e + .006)[0]
        pin(b, p, p, y + .014, z - .045, z + .045)


def swings(b, node, d, e, front, far, k):
    p = d - .006 if front else e + .006
    b.hinge(node, (p, b.h - FLAT + .014, 0), "z", -far if front else far, k)


def door(b, i, z0, z1, k, node):
    """Drawn with its hinges at the rear; ``apart`` turns it round."""
    d, e, y = i.at, i.end, b.h - FLAT
    frame(b, d, e, z0, z1)
    leaf(b, d, e, z0, z1, node)
    if b.near and i.high >= 1.5:
        b.rod("GRAB HANDLE", "stainless", [(d - .09, y + .002, z0 + .35), (d - .09, y + .045, z0 + .38), (d - .09, y + .045, z0 + .87), (d - .09, y + .002, z0 + .90)], .011, nr(b, 8, 5))
    swings(b, node, d, e, False, i.swing, k)


def double(b, i, z0, z1, k, node):
    d, e, m = i.at, i.end, (i.at + i.end) / 2
    frame(b, d, e, z0, z1)
    leaf(b, d, m, z0, z1, node + "a", front=True, grip=False)
    leaf(b, m, e, z0, z1, node + "b", seal=True)
    swings(b, node + "a", d, m, True, i.swing, k)
    swings(b, node + "b", m, e, False, i.swing, k)


def sliding(b, i, z0, z1, k, node):
    """Its leaf hangs outside the wall and runs to the rear on two rails."""
    d, e, y, w = i.at, i.end, b.h - FLAT, i.wide
    frame(b, d, e, z0, z1, lip=.035, out=.005)
    a, c = d - .030, e + .030
    grip = i.high > .8
    hand = z0 + min(.94, i.high * .5)
    bowl = rect(d + .05, hand - .09, d + .17, hand + .09, .02, 3)
    if not b.near:
        b.box("SLIDING LEAF", "body", (a, c), (y + .012, y + .044), (z0 - .025, z1 + .015), 0, node=node, seg=0)
        return b.hinge(node, (d, y, 0), "slide", (-w, 0, 0), k)
    b.across("SLIDING LEAF", "body", rect(a, z0 - .025, c, z1 + .015, .012, 2), y + .012, y + .044, node=node, holes=(bowl,) if grip else (), bevel=.003 if b.v.close else 0)
    if b.near:
        for q0, q1 in ((a, a + .035), (c - .035, c)):
            b.box("DOOR EDGING", "alu", (q0, q1), (y + .010, y + .047), (z0 - .025, z1 + .015), .003, node=node)
        if grip:
            b.across("DOOR BOWL", "black", bowl, y + .014, y + .022, node=node)
            b.box("DOOR CATCH", "stainless", (d + .06, d + .16), (y + .030, y + .043), (hand - .015, hand + .015), .006, node=node)
        for q in (a + .10, c - .10):                                         # the carriers over the upper rail
            b.box("SLIDE CARRIER", "galv", (q - .035, q + .035), (y + .014, y + .050), (z1 + .005, z1 + .045), .004, node=node)
        for q in (.25, .5, .75) if w > 1.2 else (.5,):
            b.box("DOOR EDGING", "alu", (a + (c - a) * q - .012, a + (c - a) * q + .012), (y + .040, y + .047), (z0 + .02, z1 - .02), .003, node=node)
        b.box("SLIDE STOP", "rubber", (c + w + .010, c + w + .035), (y - .002, y + .040), (z0 - .040, z0 + .02), .005)
    b.run("SLIDE RAIL", "alu", [(y - .002, z1 + .030), (y + .006, z1 + .030), (y + .006, z1 + .052), (y + .044, z1 + .052), (y + .044, z1 + .035), (y + .052, z1 + .035), (y + .052, z1 + .066), (y - .002, z1 + .066)], a - .01, c + w + .035)
    b.run("SLIDE RAIL", "alu", [(y - .002, z0 - .056), (y + .040, z0 - .056), (y + .040, z0 - .030), (y + .032, z0 - .030), (y + .032, z0 - .046), (y - .002, z0 - .046)], a - .01, c + w + .035)
    b.hinge(node, (d, y, 0), "slide", (-w, 0, 0), k)


def shutter(b, i, z0, z1, k, node):
    """A curtain of slats between two guides, its drum inside above it."""
    d, e, y = i.at, i.end, b.h - FLAT
    frame(b, d, e, z0, z1, seal=False)
    foot = z0 + (z1 - z0 - .10) * k
    if not b.near:
        if z1 - foot > .05:
            b.box("SHUTTER", "plate_white", (d, e), (y - .034, y + .004), (foot, z1), 0, seg=0)
        return
    for q in (d, e):
        b.box("SHUTTER GUIDE", "alu", (q - .004 if q == d else q - .034, q + .034 if q == d else q + .004), (y - .044, y - .004), (z0, z1), .003)
    n = max(1, round((z1 - foot) / (.040 if b.v.close else .080)))
    p, o = (z1 - foot) / n, []
    for q in range(n):
        z = foot + q * p
        o += [(y - .028, z), (y - .016, z + .22 * p), (y - .016, z + .78 * p), (y - .028, z + .96 * p)]
    b.run("SHUTTER", "plate_white", [*o, (y - .028, z1), (y - .036, z1), (y - .036, foot)], d + .004, e - .004)
    b.box("SHUTTER FOOT", "alu", (d + .036, e - .036), (y - .040, y - .008), (foot - .012, foot + .050), .005)
    b.box("SHUTTER GRIP", "black", ((d + e) / 2 - .10, (d + e) / 2 + .10), (y - .010, y + .002), (foot + .008, foot + .032), .004)
    b.box("SHUTTER DRUM", "plate_white", (d - .02, e + .02), (y - .28, y - .046), (z1 - .03, min(z1 + .16, b.top - .10)), .01)


def flat_leaf(b, i, z0, z1, node, mat="body"):
    """The leaf of a hatch or flap: a panel in a thin rim."""
    d, e, y = i.at, i.end, b.h - FLAT
    if not b.near:
        return b.box("SIDE FLAP", mat, (d + .006, e - .006), (y - .026, y + .005), (z0 + .006, z1 - .006), 0, node=node, seg=0)
    b.across("SIDE FLAP", mat, rect(d + .006, z0 + .006, e - .006, z1 - .006, .015, nr(b, 3)), y - .026, y + .005, node=node, bevel=.003 if b.v.close else 0)
    b.across("SIDE FLAP RIM", "alu", rect(d + .006, z0 + .006, e - .006, z1 - .006, .015, nr(b, 3)), y - .034, y - .025, node=node, holes=(rect(d + .046, z0 + .046, e - .046, z1 - .046, .01, nr(b, 2)),))


def turned_about(top: bool, y, z, a, py, pz) -> tuple:
    """A point (y, z) of a flap that stands ``a`` degrees open about its upper (or lower) edge."""
    a = math.radians(a if top else -a)
    c, s = math.cos(a), math.sin(a)
    return py + (y - py) * c - (z - pz) * s, pz + (y - py) * s + (z - pz) * c


def tilts(b, i, z0, z1, k, node, far, n=2, stay=True):
    """Hinges along the upper or lower edge, a catch at the other, and stays when it stands open."""
    d, e, y, top = i.at, i.end, b.h - FLAT, i.hinge != "bottom"
    pz, py, q = (z1 + .006, y + .012, z0 + .05) if top else (z0 - .006, y + .012, z1 - .05)
    if b.near:
        s = -1 if top else 1
        for c in np.linspace(d + min(.12, i.wide * .2), e - min(.12, i.wide * .2), n):
            b.box("SIDE DOOR HINGE", "stainless", (c - .030, c + .030), (y + .005, y + .011), tuple(sorted((pz, pz + s * .075))), .003, node=node)
            pin(b, c - .035, c + .035, py, pz, pz)
        for c in ((d + e) / 2,) if i.wide < 1.0 else (d + .15, e - .15):
            b.box("FLAP CATCH", "black", (c - .035, c + .035), (y + .004, y + .016), (q - .022, q + .022), .005, node=node)
            b.box("FLAP CATCH", "stainless", (c - .010, c + .010), (y + .014, y + .021), (q - .016, q + .016), .003, node=node)
        if k > 0 and stay:
            r = min(.62, .6 * i.high)
            for c in (d + .035, e - .035):
                far_y, far_z = turned_about(top, y - .034, pz + s * r, far * k, py, pz)
                foot = (c, y - .045, pz + s * min(i.high - .05, r * 1.25))
                m = (c, (foot[1] + far_y) / 2, (foot[2] + far_z) / 2)
                b.rod("GAS STRUT", "black", [foot, m], .011, nr(b, 8, 5))
                b.rod("GAS STRUT", "stainless", [m, (c, far_y, far_z)], .005, nr(b, 6, 4))
    b.hinge(node, (d, py, pz), "x", far if top else -far, k)


def hatch(b, i, z0, z1, k, node):
    frame(b, i.at, i.end, z0, z1, lip=.040, seal=i.wide > .5)
    if i.hinge in ("top", "bottom"):
        flat_leaf(b, i, z0, z1, node)
        tilts(b, i, z0, z1, k, node, 75 if i.wall == "roof" else 88 if i.hinge == "top" else 90, stay=i.high >= .4)
    else:                                                                    # (drawn with its hinges at the rear: ``apart``)
        leaf(b, i.at, i.end, z0, z1, node, grip=i.wide > .5)
        swings(b, node, i.at, i.end, False, i.swing, k)


def flap(b, i, z0, z1, k, node):
    frame(b, i.at, i.end, z0, z1)
    flat_leaf(b, i, z0, z1, node)
    if b.near and i.wide > 1.4:                                              # stiffeners on its inside
        y = b.h - FLAT
        for q in np.linspace(i.at, i.end, max(2, round(i.wide / .8)) + 1)[1:-1]:
            b.box("FLAP RIB", "alu", (q - .02, q + .02), (y - .044, y - .025), (z0 + .05, z1 - .05), .004, node=node)
    tilts(b, i, z0, z1, k, node, 88, n=max(2, round(i.wide / 1.0) + 1))


def window(b, i, z0, z1, k, node):
    d, e, y = i.at, i.end, b.h - FLAT
    r, lip = .06, .035
    if not b.near:
        b.box("WINDOW", "smoke", (d, e), (y - .01, y + .006), (z0, z1), 0, seg=0)
        return
    b.across("WINDOW FRAME", "black", rect(d - lip, z0 - lip, e + lip, z1 + lip, r + lip, b.v.pick(6, 3, 1)), y - .036, y + .006, holes=(rect(d, z0, e, z1, r, b.v.pick(6, 3, 1)),))
    tilt = i.hinge != "fixed"
    f = y + .016 if tilt else y + .002
    b.across("WINDOW", "smoke", rect(d - .012 if tilt else d + .001, z0 - .012 if tilt else z0 + .001, e + .012 if tilt else e - .001, z1 + .012 if tilt else z1 - .001, r, b.v.pick(6, 3, 1)), f - .006, f, node=node)
    if tilt:
        for c in (d + .10, e - .10):
            b.box("WINDOW STAY", "black", (c - .015, c + .015), (y - .012, y + .010), (z0 + .012, z0 + .045), .004, node=node)
            pin(b, c - .05, c + .05, y + .012, z1 + .018, z1 + .018)
            if k > 0:
                yy, zz = turned_about(True, y + .008, z0 + .03, 40 * k, y + .012, z1 + .018)
                b.rod("WINDOW STAY", "black", [(c, y - .02, z0 + .02), (c, yy, zz)], .006, 6)
        b.hinge(node, (d, y + .012, z1 + .018), "x", 40, k)


def vent(b, i, z0, z1, k, node):
    d, e, y = i.at, i.end, b.h - FLAT
    if i.wall == "roof" and b.near:                                          # a low hood that turns with the wind's way
        b.box("ROOF VENT", "plate_white", (d - .025, e + .025), (y - .02, y + .012), (z0 - .025, z1 + .025), .006)
        b.box("ROOF VENT", "plate_white", (d + .015, e - .015), (y + .010, y + .085), (z0 + .015, z1 - .015), .035, seg=b.v.pick(4, 2, 0))
        return
    if not b.near:
        return
    b.across("VENT FRAME", "alu", rect(d - .028, z0 - .028, e + .028, z1 + .028, .012, 2), y - .034, y + .007, holes=(rect(d, z0, e, z1, .006, 1),))
    b.box("VENT BACK", "black", (d, e), (y - .034, y - .028), (z0, z1), 0, seg=0)
    n = max(2, round(i.high / (.030 if b.v.close else .05)))
    p = i.high / n
    for q in range(n):
        z = z0 + q * p
        b.run("VENT SLAT", "alu", [(y - .022, z + .62 * p), (y + .003, z + .10 * p), (y + .005, z + .16 * p), (y - .018, z + .74 * p)], d, e)


def lamp(b, i, z0, z1, k, node):
    d, e, y = i.at, i.end, b.h - FLAT
    b.box("WORK LAMP", "black", (d, e), (y - .002, y + .034), (z0, z1), .010, seg=2)
    b.lamp("WORK LAMP", node, "work", (i.wide - .016, .010, i.high - .016), (-(d + e) / 2, y + .034, (z0 + z1) / 2), (0, 1, 0), .004, "lens_white")
    b.out[-1].zone = b.zone
    if b.near:
        for q in (d - .006, e + .006):
            b.box("LAMP BRACKET", "stainless", (q - .006, q + .006), (y - .002, y + .024), ((z0 + z1) / 2 - .018, (z0 + z1) / 2 + .018), .003)


def ladder(b, i, z0, z1, k, node):
    d, e, y = i.at, i.end, b.h - FLAT
    if not b.near:
        b.box("LADDER", "dark", (d, e), (y - .01, y + .003), (z0, z1), 0, seg=0)
        return
    b.across("LADDER TROUGH", "alu", rect(d - .035, z0 - .035, e + .035, z1 + .035, .012, 2), y - .006, y + .006, holes=(rect(d, z0, e, z1, .006, 1),))
    b.box("LADDER TROUGH", "alu", (d - .006, e + .006), (y - .105, y - .099), (z0 - .006, z1 + .006), 0, seg=0)
    for q in (d - .006, e):
        b.box("LADDER TROUGH", "alu", (q, q + .006), (y - .100, y - .004), (z0, z1), 0, seg=0)
    for q in (z0 - .006, z1):
        b.box("LADDER TROUGH", "alu", (d, e), (y - .100, y - .004), (q, q + .006), 0, seg=0)
    n = max(2, round(i.high / .28))
    for q in range(n):
        z = z0 + i.high / n * (q + .5)
        b.box("LADDER RUNG", "galv", (d, e), (y - .040, y - .010), (z - .012, z + .012), .004)


def awning(b, i, z0, z1, k, node):
    """Its case lies in the wall; out, a cloth on two arms that fold."""
    d, e, y = i.at, i.end, b.h - FLAT
    b.box("AWNING CASE", "plate_white", (d, e), (y - .085, y + (.002 if k else -.002)), (z0, z1), .010)
    reach = k * min(2.5, .9 * (i.wide - .3))
    drop = .11 * reach
    at = y + .008 + reach
    b.box("AWNING RAIL", "alu", (d + .01, e - .01), (at - .006, at + .012 + .02 * (k > 0)), (z0 + .012 - drop, z1 - .012 - drop - .02 * (k > 0)), .006)
    if not k:
        return
    z = z0 + .065
    n = max(1, round(i.wide / .5)) if b.near else 1
    edges, thick = np.linspace(d + .03, e - .03, n + 1), .004 if b.near else .014       # (far off ``plate`` leaves out what is under 6 mm)
    for q, (a, c) in enumerate(zip(edges, edges[1:])):
        b.put(plate("AWNING CLOTH", "tarp" if q % 2 == 0 else "plate_white", [(y, z), (at, z - drop), (at, z - drop + thick), (y, z + thick)], FRONT, -c, -a, 0))
    half = min(2.5, .9 * (i.wide - .3)) * .51
    if b.near:
        for s, q in ((1, d + .12), (-1, e - .12)):
            side = math.sqrt(max(0.0, half ** 2 - (reach / 2) ** 2))
            b.rod("AWNING ARM", "plate_white", [(q, y - .02, z - .035), (q + s * side, y + reach / 2, z - .035 - drop / 2), (q, at, z - .035 - drop)], .018, 8)


def step(b, i, z0, z1, k, node):
    """(Its treads: ``tread``.)"""


def tread(b, kind, d, e, k):
    """A step below the floor, out by the share ``k``: "deep" = two treads, "slim" = one, where a wheel's side guard or a tank hangs."""
    h, y = b.h, .30 * k - .04
    if not b.near:
        if k:
            b.box("STEP TREAD", "alu", (d, e), (h - .30 + y, h - .02 + y), (-.24, -.21), 0, seg=0)
        return
    for z in (-.20, -.50) if kind == "deep" else (-.24 * k + .024,):
        b.box("STEP TREAD", "alu", (d + .012, e - .012), (h - .30 + y, h - .02 + y), (z - .015, z + .015), .004)
        if b.v.close:
            for q in np.linspace(h - .27 + y, h - .05 + y, 5):
                b.box("STEP GRIP", "dark", (d + .04, e - .04), (q - .006, q + .006), (z + .013, z + .018), 0, seg=0)
        b.box("STEP EDGE", "yellow_hose", (d + .012, e - .012), (h - .022 + y, h - .016 + y), (z - .012, z + .012), .002)
    for q in (d, e - .012):
        if kind == "deep":
            b.box("STEP SIDE", "chassis", (q, q + .012), (h - .28 + y, h - .08 + y), (-.52, .04), .004)
        elif k:
            b.rod("STEP SIDE", "chassis", [(q + .006, h - .08, .035), (q + .006, h - .16 + y, -.24 * k + .024)], .012, 8)


DRAW = {"door": door, "double": double, "sliding": sliding, "shutter": shutter, "hatch": hatch, "flap": flap, "window": window, "vent": vent, "lamp": lamp, "ladder": ladder,
        "awning": awning, "step": step}
