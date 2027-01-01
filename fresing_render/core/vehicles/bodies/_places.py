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
from . import _fittings as H
from ._closed import FLOOR, HARD, SUB, frame, joints, leaf, pressed, rear, rear_frame, strip, tape, treads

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
    out["rear"] = P.Wall("rear", wide, H, kept, "" if getattr(v, "rear", "wall") == "wall" else "The rear is one large door; with a closed wall there (Rear) things can be set in it", ends=(.11, .11))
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
    said = [(i["sort"], i["wall"]) if isinstance(i, dict) else (i[0], i[1].get("wall")) for i in v.places or ()]      # (worked out, or still as it was said)
    return max([0.0] + [above(q) for q, w in said if w == "roof"])


def shows(v) -> bool:
    """Can one look inside?"""
    return v.open not in ("closed", "ramp") or any(i["open"] > 0 and P.sort_of(i["sort"]).hole or i["sort"] == "window" for i in v.places or ())


def share(v, i) -> float:
    """How far it stands open, 0 … 1: its own, or what the whole body says."""
    all_of = {"left": ("side", "all", "half", "set"), "right": ("side", "all", "half", "set"), "rear": ("rear", "all", "half", "set")}.get(i.wall, ("all",))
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
        return np.array([[0., -1, 0], [1, 0, 0], [0, 0, 1]]), np.array([h - L, b.half, 0])
    if wall == "front":
        return np.array([[0., 1, 0], [1, 0, 0], [0, 0, 1]]), np.array([-h, b.half, 0])
    if wall == "roof":
        return np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]]), np.array([0, b.half, b.top + FLAT - h])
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
        b.busy, b.few = v.close and len(self.items) > 7, not v.close and (b.few or len(self.items) > 5 or getattr(v, "cargo", "none") != "none" and shows(v))                          # many things: rounder edges only from close by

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
                if i.sort in ("double", "sliding"):
                    lie_flat(self.b, self.b.h - FLAT, self.b.h + HARD - .0005)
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
                out.append((at, min(e, h0 - m)))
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


def spaced(wants, lo, hi, blocked, gap):
    """Nearest free centres in order. Reserve room for the rest from the far end first."""
    spans = P._holes(lo, hi, blocked)
    latest = []
    for _ in wants:
        right = max((min(e, hi) for a, e in spans if a <= hi), default=None)
        if right is None:
            return []
        latest.append(right)
        hi = right - gap
    out = []
    for want, last in zip(wants, reversed(latest)):
        choices = [min(max(a, lo, want), e, last) for a, e in spans if e >= lo - 1e-9 and a <= last + 1e-9]
        at = min(choices, key=lambda x: abs(x - want))
        out.append(at)
        lo = at + gap
    return out


def post_positions(v, side, d0=.07, n=None):
    d1 = v.length - .09
    n = int(n or v.posts or max(2, round((d1 - d0) / .61)) - 1)
    wants = np.linspace(d0, d1, n + 2)[1:-1]
    # The bracket sticks out 12 mm on either side. Allow for the post's 40 mm flange too.
    blocked = [(i["at"] - .053, i["at"] + i["wide"] + .053) for i in v.places or () if i["wall"] == side and i["sort"] == "lamp"]
    return spaced(wants, d0 + .04, d1 - .04, blocked, .081) if blocked else wants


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
    if style == "plain" and thick < .05:
        joints(b, d0, d1, at, .212, z1, holes)
    if style == "posts" and b.near:
        def post(d, q0, q1):
            b.upright("WALL POST", trim, [(d - .040, at - .002), (d - .040, at + .002), (d - .022, at + .003), (d - .016, at + .011), (d + .016, at + .011), (d + .022, at + .003), (d + .040, at + .002), (d + .040, at - .002)], q0, q1, both=True)
            b.rivets([(d + q, at + .002, z) for z in np.arange(q0 + .07, q1 - .04, .12) for q in (-.031, .031)], .006)
        uprights(b, post_positions(b.v, "left" if b.sides[0] > 0 else "right", d0, n), holes, .212, z1 - .03, .040, post)
    b.rivets([(d, h - .010, .200) for a, e in spans(d0 + .1, d1 - .05, holes, .19, .21, .05) for d in np.arange(a, e, .15)], .006)
    b.rivets([(d, h - .002, b.top - .072) for d in np.arange(d0 + .1, d1 - .05, .15)], .006)


def rear_wall(b, things, frame_mat, mat="body", **kw) -> tuple:
    """The rear frame with a closed wall in it."""
    fr = y1, z0, z1 = rear_frame(b, frame_mat, **kw)
    f, holes = b.L - FLAT, [rect(b.half - i.end, BASE + i.up, b.half - i.at, BASE + i.top, .012, 2) for i in things.on("rear") if P.sort_of(i.sort).hole]
    zone, b.zone = b.zone, 2
    b.put(plate("REAR WALL", mat, rect(-y1 - .02, z0 - .02, y1 + .02, z1 + .02, 0, 1), FRONT, -f, -f + .032, 0, "body", tuple(holes)))
    b.zone = zone
    if b.near:
        b.put(plate("BOX LINING", "plate_white", rect(-y1, FLOOR, y1, z1, 0, 1), FRONT, -f + .032, -f + .038, 0, "body", tuple(holes)))
    return fr


def rear_of(b, v, things, behind, frame_mat, tape_y=None, face=-.0105, **kw) -> tuple:
    """The rear as it was chosen: doors, a roller door, or a closed wall with things in it; and the body's reflecting tape. ``face`` = where the sides' face
    lies against the body's own width."""
    kind = getattr(v, "rear", "wall")
    if kind == "wall":
        fr = rear_wall(b, things, frame_mat, **{k: kw[k] for k in ("post", "head", "sill", "brow") if k in kw})
    else:
        if kind == "double" and things.last() > b.L - 1.35:                # (else its leaves lie along the sides: something stands there)
            kw["far"] = -100
        fr = rear(b, kind, behind, frame_mat, **kw)
    y, z = (b.h - .009, .188) if tape_y is None else tape_y
    red = (fr[0], FLOOR + .10, fr[2] - .07)
    n = len(b.out), len(b.lamps)
    tape(b, y, z, (b.L + .010, *red) if kind == "double" and not behind else None, b.h + face)
    _corners_give_way(b, things, *n)
    if kind == "wall":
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
                ys, zs = (b.half - i.end, b.half - i.at), (BASE + i.up, BASE + i.top)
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
    _cut(b, ("BOX FRONT", "BOX LINING"), [((1.2, i.wide, i.high), (0, b.half - (i.at + i.end) / 2, BASE + (i.up + i.top) / 2)) for i in holes], lambda p: p.V[:, 0].min() > -.2)


def cut_roof(b, things) -> None:
    holes = [i for i in things.on("roof") if P.sort_of(i.sort).hole]
    _cut(b, ("ROOF SHEET", "ROOF LINING", "ROOF BOW"), [((i.wide, i.high, 1.0), (-(i.at + i.end) / 2, b.half - INSET - (i.up + i.top) / 2, b.top)) for i in holes], lambda p: True)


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


def lie_flat(b, y, most) -> None:
    """What was drawn just now (in ``apart``) and stands out of the wall's face ``y`` further than ``most`` is made as much flatter as it takes: the truck is no wider for it."""
    now = max((p.V[:, 1].max() for p in b.out), default=0.0)
    if now <= most:
        return
    s = (most - y) / (now - y)
    for k, p in enumerate(b.out):
        out = p.V[:, 1] > y
        if out.any():
            V, N = p.V.copy(), p.N.copy()
            V[out, 1] = y + (V[out, 1] - y) * s
            N[:, 1] /= s
            b.out[k] = replace(p, V=V, N=N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9))


# --------------------------------------------------------------------------------------------- what stands in them
def nr(b, n: int, few: int = 1) -> int:
    """How many pieces a rounding gets."""
    return few if b.few else n


def swings(b, node, d, e, front, far, k):
    p = d - .006 if front else e + .006
    b.hinge(node, (p, b.h - FLAT + .014, 0), "z", -far if front else far, k)


def door(b, i, z0, z1, k, node):
    """Drawn with its hinges at the rear; ``apart`` turns it round."""
    d, e, y = i.at, i.end, b.h - FLAT
    # A crowded wall at middle distance: keep the outline, hinges and handle,
    # leaving the recessed pan and the second rubber for the close view.
    simple = b.near and not b.v.close and len(b.v.places) > 5
    frame(b, d, e, z0, z1, seal=not simple)
    if simple:
        f = H.Face(b, node)
        f.box("SIDE DOOR", "body", (d + .008, e - .008), (y - .034, y + .006), (z0 + .008, z1 - .008), 0)
        z = z0 + min(.62, i.high / 2)
        f.box("DOOR CATCH", "black", (d + .06, d + .20), (y + .005, y + .011), (z - .04, z + .04), 0)
        for z in (z0 + .13, z1 - .13):
            H.hinge(f, f.on(), e, z, y + .006, (e + .006, y + .014))
    else:
        leaf(b, d, e, z0, z1, node, out=k if i.swing < 120 else 0)               # (back against the wall its handle lies in its pan)
    if b.near and i.high >= 1.5:
        H.grab(H.Face(b), d - .09, y + .001, z0 + .35, z0 + .90, k)
    swings(b, node, d, e, False, i.swing, k)


def double(b, i, z0, z1, k, node):
    """The leaf one opens first has a lock bar with its handle outside, the other one two bolts behind it."""
    d, e, m, y = i.at, i.end, (i.at + i.end) / 2, b.h - FLAT
    frame(b, d, e, z0, z1)
    leaf(b, d, m, z0, z1, node + "a", front=True, grip=False)
    leaf(b, m, e, z0, z1, node + "b", seal=True, grip=False)
    if b.near:
        f = H.Face(b, node + "b")
        H.lock_bar(f, f.on(), m + .085, y + .006, z0, z1, z0 + min(.62, i.high * .5), "stainless", y + .0085, guides=(.52,) if i.high > 1.5 else ())
        if b.v.close:
            q = H.Face(b, node + "a", flip=d + m)
            for z, s in ((z0 + .10, 1), (z1 - .10, -1)):                     # (behind the other leaf's edge: seen when both stand open)
                q.box("DOOR KEEPER", "galv", (d + .020, d + .060), (y - .046, y - .036), tuple(sorted((z - s * .06, z + s * .06))), .003)
                q.rod("DOOR KEEPER", "steel", [(d + .040, y - .046, z - s * .10), (d + .040, y - .046, z + s * .04)], .007, 8)
    swings(b, node + "a", d, m, True, i.swing, k)
    swings(b, node + "b", m, e, False, i.swing, k)


def sliding(b, i, z0, z1, k, node):
    """Its leaf hangs outside the wall on two carriers with rollers and runs to the rear; below, a guide on a second rail."""
    d, e, y, w = i.at, i.end, b.h - FLAT, i.wide
    frame(b, d, e, z0, z1, lip=.035, out=.005, drip=False)
    a, c = d - .030, e + .030
    if not b.near:
        b.box("SLIDING LEAF", "body", (a, c), (y + .012, y + .044), (z0 - .025, z1 + .015), 0, node=node, seg=0)
        return b.hinge(node, (d, y, 0), "slide", (-w, 0, 0), k)
    f, fix, close = H.Face(b, node), H.Face(b), b.v.close
    grip, hand, size = i.high > .8, z0 + min(.62, i.high * .5), H.PAN if w > .8 else (.200, .120)
    out = y + .044
    f.flat("SLIDING LEAF", "body", rect(a, z0 - .025, c, z1 + .015, .012, 2), y + .014, out, (H.pan_hole(d + .052, hand, *size),) if grip else (), .003)
    if close:
        f.ring("DOOR EDGING", "alu", a - .001, c + .001, z0 - .026, z1 + .016, .030, y + .012, out + .003, .012, 2, bevel=.0015)
        f.ring("SIDE DOOR SEAL", "rubber", d - .012, e + .012, z0 - .012, z1 + .010, .020, y + .003, y + .014, .012, 2, bevel=.004)
        f.flat("SIDE DOOR LINING", "plate_white", rect(a + .03, z0, c - .03, z1 - .01, .01, 1), y + .012, y + .015)
        f.heads([(u, out + .003, z) for z in np.arange(z0 + .05, z1 - .02, .20) for u in (a + .015, c - .015)], .004, "alu")
    else:
        for q0, q1 in ((a, a + .035), (c - .035, c)):
            f.box("DOOR EDGING", "alu", (q0, q1), (y + .010, y + .047), (z0 - .025, z1 + .015))
    if grip:
        H.pan(f, d + .052, hand, out, *size, deep=.025)
    for q in np.linspace(a, c, max(2, round(w / .45)) + 1)[1:-1]:             # beads pressed into the panel
        if not grip or q > d + .08 + size[0]:
            f.upright("DOOR BEAD", "body", [(q - .016, out - .001), (q - .008, out + .005), (q + .008, out + .005), (q + .016, out - .001)], z0 + .06, z1 - .07)
    top = z1 + .050                                                          # where the rollers run
    for q in (a + .12, c - .12):
        f.flat("SLIDE CARRIER", "galv", [(q - .050, z1 - .045), (q + .050, z1 - .045), (q + .050, z1 - .005), (q + .026, z1 + .026), (q - .026, z1 + .026), (q - .050, z1 - .005)], out + .001, out + .006, bevel=.001)
        f.box("SLIDE CARRIER", "galv", (q - .020, q + .020), (y + .026, out + .006), (z1 + .020, z1 + .026))
        if close:
            f.heads([(q + o, out + .006, z1 - .026) for o in (-.034, 0, .034)], .008, "steel", "bolt")
            f.rod("SLIDE CARRIER", "steel", [(q, y + .025, z1 + .020), (q, y + .025, top)], .006, 8)
            for o in (-.030, .030):
                f.rod("SLIDE ROLLER", "black", [(q + o, y + .014, top), (q + o, y + .036, top)], .0125, 14)
                f.rod("SLIDE ROLLER", "steel", [(q + o, y + .011, top), (q + o, y + .039, top)], .005, 8)
    r0, r1 = a - .01, c + w + .035
    if close:                                                                # a channel open below, its lips under the rollers; a flat one with a groove for the guide
        fix.along("SLIDE RAIL", "alu", [(y - .002, z1 + .030), (y + .012, z1 + .030), (y + .012, z1 + .036), (y + .008, z1 + .036), (y + .008, z1 + .068), (y + .042, z1 + .068), (y + .042, z1 + .036), (y + .034, z1 + .036), (y + .034, z1 + .031), (y + .047, z1 + .031), (y + .047, z1 + .068), (y + .043, z1 + .074), (y + .002, z1 + .082), (y - .002, z1 + .082)], r0, r1)
        fix.along("SLIDE RAIL", "alu", [(y - .002, z0 - .060), (y + .040, z0 - .060), (y + .040, z0 - .030), (y + .035, z0 - .030), (y + .035, z0 - .054), (y + .022, z0 - .054), (y + .022, z0 - .034), (y + .017, z0 - .034), (y + .017, z0 - .054), (y + .003, z0 - .054), (y + .003, z0 - .028), (y - .002, z0 - .028)], r0, r1)
        for q in (r0, r1):
            fix.box("SLIDE STOP", "black", (q - .004, q + .004), (y - .003, y + .049), (z1 + .029, z1 + .076), .002)
        for q in (a + .10, c - .10):
            f.box("SLIDE CARRIER", "galv", (q - .035, q + .035), (y + .024, y + .033), (z0 - .050, z0 - .018), .002)
    else:
        fix.along("SLIDE RAIL", "alu", [(y - .002, z1 + .030), (y + .047, z1 + .030), (y + .047, z1 + .068), (y - .002, z1 + .080)], r0, r1)
        fix.along("SLIDE RAIL", "alu", [(y - .002, z0 - .058), (y + .040, z0 - .058), (y + .040, z0 - .030), (y - .002, z0 - .030)], r0, r1)
    fix.box("SLIDE STOP", "rubber", (c + w + .010, c + w + .035), (y - .002, y + .040), (z0 - .040, z0 + .02), .006, 2)
    b.hinge(node, (d, y, 0), "slide", (-w, 0, 0), k)


def shutter(b, i, z0, z1, k, node):
    """A curtain of slats between two guides with their brushes, a foot with rubber, its lock and the strap one pulls it down with; inside, above it, the drum it rolls up on."""
    d, e, y = i.at, i.end, b.h - FLAT
    frame(b, d, e, z0, z1, seal=False)
    foot = z0 + (z1 - z0 - .10) * k
    if not b.near:
        if z1 - foot > .05:
            b.box("SHUTTER", "plate_white", (d, e), (y - .034, y + .004), (foot, z1), 0, seg=0)
        return
    f, close = H.Face(b), b.v.close
    for q, s in ((d, 1), (e, -1)):
        if close:                                                            # a U the slats' ends run in, a brush on its lip
            f.upright("SHUTTER GUIDE", "alu", [(q - s * .004, y - .044), (q + s * .036, y - .044), (q + s * .036, y - .040), (q, y - .040), (q, y - .008), (q + s * .036, y - .008), (q + s * .036, y - .004), (q - s * .004, y - .004)], z0, z1)
            f.box("SHUTTER BRUSH", "brush", tuple(sorted((q + s * .030, q + s * .036))), (y - .011, y - .0165), (z0, z1), 0, 0)
        else:
            f.box("SHUTTER GUIDE", "alu", tuple(sorted((q - s * .004, q + s * .034))), (y - .044, y - .004), (z0, z1), .003)
    n = max(1, round((z1 - foot) / (.045 if close else .10)))
    p, o, r = (z1 - foot) / n, [], .0145
    for q in range(n):                                                       # a slat: round to the outside, hooked into the next one
        z = foot + q * p
        o += [(y - .029, z), (y - .021, z + .10 * p), (y - .0165, z + .30 * p), (y - .0155, z + .50 * p), (y - .0165, z + .70 * p), (y - .021, z + .88 * p), (y - .029, z + .97 * p)] if close else [(y - .028, z), (y - .017, z + .22 * p), (y - .017, z + .78 * p), (y - .028, z + .96 * p)]
    f.along("SHUTTER", "plate_white", [*o, (y - .029, z1), (y - .036, z1), (y - .036, foot)], d + .004, e - .004)
    f.box("SHUTTER FOOT", "alu", (d + .036, e - .036), (y - .038, y - .008), (foot, foot + .062), .004)
    f.box("SHUTTER FOOT", "rubber", (d + .038, e - .038), (y - .032, y - .014), (foot - .014, foot + .002), .004)
    m, w = (d + e) / 2, y - .008
    f.flat("SHUTTER LOCK", "stainless", rect(m - .080, foot + .008, m + .080, foot + .056, .008, f.n(3, 1)), w - .001, w + .003, bevel=.001)
    if close:
        f.rod("SHUTTER LOCK", "chrome", [(m, w + .002, foot + .032), (m, w + .009, foot + .032)], .011, 14)
        f.flat("SHUTTER LOCK", "black", rect(m - .046, foot + .026, m + .046, foot + .038, .005, 3), w + .009, w + .017, bevel=.002)
        f.heads([(m + q, w + .003, foot + .032) for q in (-.070, .070)], .004)
        f.along("SHUTTER FOOT", "alu", [(w - .001, foot + .003), (w + .010, foot + .004), (w + .011, foot + .009), (w - .001, foot + .008)], d + .05, e - .05)
    else:
        f.box("SHUTTER LOCK", "black", (m - .046, m + .046), (w + .002, w + .014), (foot + .024, foot + .040))
    if e - d > .8:                                                           # the strap hangs from the foot, longer than the opening is high when it stands open
        q, low = m + (e - d) * .22, foot - (.10 if k < .3 else min(.75, .5 * (foot - z0) + .1))
        f.flat("SHUTTER STRAP", "black", [(q - .013, foot + .050), (q + .013, foot + .050), (q + .015, low), (q - .011, low)], w + .001, w + .004)
        f.box("SHUTTER STRAP", "galv", (q - .020, q + .020), (w, w + .007), (foot + .034, foot + .052), .002)
    zr = min(z1 + .070, b.top - .105 - .076)                                  # the drum: what is rolled up on it, its two cheeks
    fat = .052 + .022 * k
    ends = (d + .012, e - .012)
    if zr > z1 - .06:
        f.rod("SHUTTER DRUM", "plate_white", [(ends[0], y - .125, zr), (ends[1], y - .125, zr)], fat, 20, 8)
        if not close:
            for q in (d - .002, e - .012):
                f.box("SHUTTER DRUM", "galv", (q, q + .014), (y - .20, y - .042), (zr - .075, zr + .065), 0, 0)
        if close:
            f.rod("SHUTTER DRUM", "galv", [(d - .030, y - .125, zr), (e + .030, y - .125, zr)], .017, 12)
            for q in (d - .022, e + .016):
                f.flat("SHUTTER DRUM", "galv", rect(q - .0, zr - .078, q + .006, zr + .070, 0, 1), y - .205, y - .044)
            for t in np.linspace(0, 360, 9)[:-1]:                            # the slats' joints on the roll
                a = math.radians(t)
                f.rod("SHUTTER DRUM", "grey", [(ends[0] + .002, y - .125 + (fat - .0005) * math.cos(a), zr + (fat - .0005) * math.sin(a)), (ends[1] - .002, y - .125 + (fat - .0005) * math.cos(a), zr + (fat - .0005) * math.sin(a))], .0018, 4)


def flat_leaf(b, i, z0, z1, node, mat="body"):
    """The leaf of a hatch or flap: a panel with its rubber, a rim and a lining behind it."""
    d, e, y = i.at, i.end, b.h - FLAT
    if not b.near:
        return b.box("SIDE FLAP", mat, (d + .006, e - .006), (y - .026, y + .005), (z0 + .006, z1 - .006), 0, node=node, seg=0)
    f = H.Face(b, node)
    n, thin = f.n(4, 2, 1), min(i.wide, i.high) < .4
    f.flat("SIDE FLAP", mat, rect(d + .010, z0 + .010, e - .010, z1 - .010, .015, n), y - .026, y + .005, bevel=.003)
    if not f.few:
        f.ring("SIDE FLAP SEAL", "rubber", d + .003, e - .003, z0 + .003, z1 - .003, .0085, y - (.009 if f.close else .024), y + .0025, .018, n)
        if f.close:
            f.ring("SIDE FLAP RIM", "alu", d + .0045, e - .0045, z0 + .0045, z1 - .0045, .008, y - .026, y - .009, .017, 3)
    f.ring("SIDE FLAP RIM", "alu", d + .010, e - .010, z0 + .010, z1 - .010, .026 if thin else .036, y - .034, y - .025, .015, n, bevel=.0015)
    f.flat("SIDE FLAP LINING", "plate_white", rect(d + .030, z0 + .030, e - .030, z1 - .030, 0, 1), y - .029, y - .025)
    if f.close:
        f.ring("SIDE FLAP SEAL", "rubber", d + .008, e - .008, z0 + .008, z1 - .008, .014, y - .041, y - .033, .014, 3, bevel=.003)


def turned_about(top: bool, y, z, a, py, pz) -> tuple:
    """A point (y, z) of a flap that stands ``a`` degrees open about its upper (or lower) edge."""
    a = math.radians(a if top else -a)
    c, s = math.cos(a), math.sin(a)
    return py + (y - py) * c - (z - pz) * s, pz + (y - py) * s + (z - pz) * c


def tilts(b, i, z0, z1, k, node, far, n=2, stay=True):
    """Hinges along the upper or lower edge (on a long flap one that goes all along), latches at the other, and gas springs when it stands open."""
    d, e, y, top = i.at, i.end, b.h - FLAT, i.hinge != "bottom"
    pz, py, s = (z1 + .006, y + .012, -1) if top else (z0 - .006, y + .012, 1)
    if b.near:
        f, fix = H.Face(b, node), H.Face(b)
        if i.wide > 1.4:                                                     # one long hinge, its knuckles turn and turn about
            f.box("SIDE DOOR HINGE", "stainless", (d + .02, e - .02), (y + .004, y + .0075), tuple(sorted((pz, pz + s * .040))), .001)
            fix.box("SIDE DOOR HINGE", "stainless", (d + .02, e - .02), (y + .004, y + .0095), tuple(sorted((pz, pz - s * .030))), .001)
            fix.rod("SIDE DOOR HINGE", "stainless", [(d + .02, py, pz), (e - .02, py, pz)], .0075, 8, 5)
            if f.close:
                for q in np.linspace(d + .02, e - .02, max(2, round(i.wide / .12)) + 1)[1:-1:2]:
                    f.rod("SIDE DOOR HINGE", "stainless", [(q, py, pz), (q + .06, py, pz)], .0086, 10)
                f.heads([(q, y + .0075, pz + s * .024) for q in np.arange(d + .06, e - .04, .15)], .0045)
        else:
            for c in np.linspace(d + min(.12, i.wide * .2), e - min(.12, i.wide * .2), n):
                long = min(.075, i.high * .28)
                if f.close:
                    o = [(c - .030, pz), *H.arc(c - .020, pz + s * (long - .010), .010, 180, 180 - s * 90, 5), *H.arc(c + .020, pz + s * (long - .010), .010, s * 90, 0, 5), (c + .030, pz)]
                    f.flat("SIDE DOOR HINGE", "stainless", o, y + .005, y + .009, bevel=.001)
                    fix.box("SIDE DOOR HINGE", "stainless", (c - .030, c + .030), (y + .004, y + .0085), tuple(sorted((pz, pz - s * .030))), .002)
                    f.heads([(c + q, y + .009, pz + s * long * .66) for q in (-.017, .017)], .0052)
                    for a, q in ((c - .034, c - .012), (c - .011, c + .011), (c + .012, c + .034)):
                        fix.rod("SIDE DOOR HINGE", "stainless", [(a, py, pz), (q, py, pz)], .0095, 12)
                else:
                    f.box("SIDE DOOR HINGE", "stainless", (c - .030, c + .030), (y + .005, y + .010), tuple(sorted((pz, pz + s * long))))
                    fix.rod("SIDE DOOR HINGE", "stainless", [(c - .035, py, pz), (c + .035, py, pz)], .0105, 8, 4 if f.few else 5)
        wide, tall = min(.112, i.wide * .32), min(.086, i.high * .30)
        q = pz + s * (i.high - .020 - tall / 2)
        for c in ((d + e) / 2,) if i.wide < 1.0 else (d + .22, e - .22):
            H.paddle(f, c, q, y + .005, wide, tall)
        if k > 0 and stay:
            r = min(.62, .6 * i.high)
            for c in (d + .035, e - .035):
                far_y, far_z = turned_about(top, y - .038, pz + s * r, far * k, py, pz)
                H.gas_spring(b, (c, y - .055, pz + s * min(i.high - .05, r * 1.25)), (c, far_y, far_z))
    b.hinge(node, (d, py, pz), "x", far if top else -far, k)


def hatch(b, i, z0, z1, k, node):
    frame(b, i.at, i.end, z0, z1, lip=.040, seal=i.wide > .5, drip=i.wall not in ("roof",))
    if i.hinge in ("top", "bottom"):
        flat_leaf(b, i, z0, z1, node)
        tilts(b, i, z0, z1, k, node, 75 if i.wall == "roof" else 88 if i.hinge == "top" else 90, stay=i.high >= .4)
    else:                                                                    # (drawn with its hinges at the rear: ``apart``)
        leaf(b, i.at, i.end, z0, z1, node, grip=False)
        if b.near:
            wide, tall = min(.112, i.wide * .32), min(.086, i.high * .30)
            H.paddle(H.Face(b, node), i.at + .030 + wide / 2, (z0 + z1) / 2, b.h - FLAT + .006, wide, tall)
        swings(b, node, i.at, i.end, False, i.swing, k)


def flap(b, i, z0, z1, k, node):
    frame(b, i.at, i.end, z0, z1)
    flat_leaf(b, i, z0, z1, node)
    if b.near and i.wide > 1.4:                                              # stiffeners on its inside
        y, f = b.h - FLAT, H.Face(b, node)
        for q in np.linspace(i.at, i.end, max(2, round(i.wide / .8)) + 1)[1:-1]:
            if f.close:                                                      # a hat, screwed to the sheet
                f.upright("FLAP RIB", "alu", [(q - .034, y - .029), (q - .034, y - .031), (q - .016, y - .031), (q - .012, y - .048), (q + .012, y - .048), (q + .016, y - .031), (q + .034, y - .031), (q + .034, y - .029)], z0 + .05, z1 - .05)
                f.heads([(q + o, y - .031, z) for o in (-.025, .025) for z in np.arange(z0 + .09, z1 - .06, .16)], .0045, out="in")
            else:
                f.box("FLAP RIB", "alu", (q - .02, q + .02), (y - .046, y - .028), (z0 + .05, z1 - .05))
    tilts(b, i, z0, z1, k, node, 88, n=max(2, round(i.wide / 1.0) + 1))


def window(b, i, z0, z1, k, node):
    """A pane in its rubber; one that tilts out is a pane of its own before the frame, on hinges along its top, held by two stays."""
    d, e, y = i.at, i.end, b.h - FLAT
    r, lip = .06, .035
    if not b.near:
        b.box("WINDOW", "smoke", (d, e), (y - .01, y + .006), (z0, z1), 0, seg=0)
        return
    f, fix, n = H.Face(b, node), H.Face(b), b.v.pick(7, 3, 1) if not b.few else 1
    tilt = i.hinge != "fixed"
    if not tilt:                                                             # clamped in one rubber, a bead pressed into its groove
        fix.ring("WINDOW FRAME", "rubber", d - lip, e + lip, z0 - lip, z1 + lip, lip + .004, y - .036, y + .009, r + lip, n, bevel=.006)
        if fix.close:
            fix.ring("WINDOW FRAME", "chrome", d - .021, e + .021, z0 - .021, z1 + .021, .0045, y + .006, y + .0108, r + .021, n, bevel=.001)
        fix.flat("WINDOW", "smoke", rect(d + .001, z0 + .001, e - .001, z1 - .001, r, n), y - .003, y + .003)
        return
    fix.ring("WINDOW FRAME", "alu" if fix.close else "black", d - lip, e + lip, z0 - lip, z1 + lip, lip, y - .036, y + .004, r + lip, n, bevel=.0015)
    if fix.close:
        fix.ring("WINDOW FRAME", "rubber", d - .016, e + .016, z0 - .016, z1 + .016, .016, y + .002, y + .010, r + .016, n, bevel=.003)
        fix.ring("WINDOW FRAME", "black", d - lip - .002, e + lip + .002, z0 - lip - .002, z1 + lip + .002, .006, y - .001, y + .0025, r + lip + .002, n)
    f.flat("WINDOW", "smoke", rect(d - .012, z0 - .012, e + .012, z1 + .012, r, n), y + .010, y + .016, bevel=.002)
    if fix.close:                                                            # the pane's edge is glued into a dark border
        f.ring("WINDOW BORDER", "gloss", d - .011, e + .011, z0 - .011, z1 + .011, .020, y + .0092, y + .0102, r, n)
    py, pz = y + .012, z1 + .018
    if fix.close:
        fix.along("WINDOW HINGE", "alu", [(y + .001, pz - .010), (y + .010, pz - .010), (y + .020, pz - .004), (y + .021, pz + .003), (y + .014, pz + .011), (y + .001, pz + .015)], d + .010, e - .010)
    else:
        for c in (d + .10, e - .10):
            fix.rod("WINDOW HINGE", "black", [(c - .05, py, pz), (c + .05, py, pz)], .010, 5, 5)
    for c, s in ((d + .10, 1), (e - .10, -1)):
        f.box("WINDOW STAY", "black", (c - .024, c + .024), (y - .004, y + .012), (z0 + .012, z0 + .034), .004)                             # the catch inside
        if fix.close:
            f.rod("WINDOW STAY", "stainless", [(c, y + .015, z0 + .023), (c, y + .0185, z0 + .023)], .009, 12)
        if k > 0:
            yy, zz = turned_about(True, y + (.006 if fix.close else .013), z0 + (.05 if fix.close else .09), 40 * k, py, pz)
            foot = (c + s * .02, y - .022, z0 + .10)
            if fix.close:                                                    # a stay in two tubes with its knob
                m = tuple((np.asarray(foot) * .45 + np.asarray((c, yy, zz)) * .55))
                fix.rod("WINDOW STAY", "black", [foot, m], .0075, 10)
                fix.rod("WINDOW STAY", "alu", [m, (c, yy, zz)], .005, 8)
                fix.rod("WINDOW STAY", "black", [m, tuple(np.asarray(m) + (.0, -.004, -.026))], .010, 10)
                fix.box("WINDOW STAY", "black", (c - .014, c + .014), (yy - .010, yy + .010), (zz - .012, zz + .012), .004)
            else:
                fix.rod("WINDOW STAY", "black", [foot, (c, yy, zz)], .006, 6, 4)
    b.hinge(node, (d, py, pz), "x", 40, k)


def vent(b, i, z0, z1, k, node):
    """A grille of slats with a mesh behind it; on the roof a low hood on its foot."""
    d, e, y = i.at, i.end, b.h - FLAT
    if not b.near:
        return
    f = H.Face(b)
    if i.wall == "roof":
        f.flat("ROOF VENT", "alu", rect(d - .025, z0 - .025, e + .025, z1 + .025, .015, f.n(3, 1)), y - .010, y + .010, bevel=.002)
        if f.close:
            f.ring("ROOF VENT", "dark", d + .022, e - .022, z0 + .022, z1 - .022, .010, y + .008, y + .034, .02, 3)
            f.heads([(u, y + .010, z) for u in np.linspace(d - .012, e + .012, 4) for z in (z0 - .012, z1 + .012)], .005)
        b.box("ROOF VENT", "plate_white", (d + .005, e - .005), (y + .030 if f.close else y + .008, y + .085), (z0 + .005, z1 - .005), .030, seg=b.v.pick(4, 1, 0))
        return
    if f.close:
        f.ring("VENT FRAME", "alu", d - .028, e + .028, z0 - .028, z1 + .028, .028, y - .034, y + .004, .012, 3, bevel=.001)
        f.ring("VENT FRAME", "alu", d - .006, e + .006, z0 - .006, z1 + .006, .006, y - .002, y + .009, .006, 2, bevel=.001)
        f.heads([(u, y + .004, z) for u in np.linspace(d - .017, e + .017, max(2, round(i.wide / .2) + 1)) for z in (z0 - .017, z1 + .017)], .0045)
    else:
        f.ring("VENT FRAME", "alu", d - .028, e + .028, z0 - .028, z1 + .028, .028, y - .034, y + .007, .012, 1)
    f.box("VENT BACK", "black", (d, e), (y - .034, y - .028), (z0, z1), 0, 0)
    n = max(2, round(i.high / (.028 if f.close else .05)))
    p = i.high / n
    for q in range(n):
        z = z0 + q * p
        f.along("VENT SLAT", "alu", [(y - .024, z + .74 * p), (y - .021, z + .66 * p), (y - .002, z + .16 * p), (y + .003, z + .06 * p), (y + .0065, z + .06 * p), (y + .005, z + .16 * p), (y + .000, z + .24 * p), (y - .019, z + .74 * p)] if f.close else [(y - .022, z + .62 * p), (y + .003, z + .10 * p), (y + .005, z + .16 * p), (y - .018, z + .74 * p)], d, e)


def lamp(b, i, z0, z1, k, node):
    """An LED work lamp in its bracket: ribs behind, a glass with its row of lights, the cable into the wall."""
    d, e, y = i.at, i.end, b.h - FLAT - .0035
    zm, high = (z0 + z1) / 2, z1 - z0
    f = H.Face(b)
    back = y + (.016 if f.close else -.002)
    f.box("WORK LAMP", "black", (d, e), (back, y + .036), (z0, z1), .010, 2 if f.close else 1)
    b.lamp("WORK LAMP", node, "work", (i.wide - .016, .008, high - .016), (-(d + e) / 2, y + .036, zm), (0, 1, 0), .004, "lens_white")
    b.out[-1].zone = b.zone
    if not b.near:
        return
    if not f.close:
        for q in (d - .006, e + .006):
            f.box("LAMP BRACKET", "stainless", (q - .006, q + .006), (y - .002, y + .026), (zm - .018, zm + .018), .003)
        return
    n = max(2, round((e - d - .02) / (high - .02)))
    for q in np.linspace(d, e, 2 * n + 1)[1::2]:                              # the reflectors one sees through the glass
        f.rod("WORK LAMP", "reflector", [(q, y + .0385, zm), (q, y + .0404, zm)], min(.36 * (high - .02), .30 * (e - d) / n), 14)
    for q in np.arange(d + .012, e - .006, .012):                             # cooling ribs
        f.box("WORK LAMP", "black", (q - .002, q + .002), (y + .006, y + .020), (z0 + .008, z1 - .008), 0, 0)
    for q, s in ((d, -1), (e, 1)):                                            # a bracket bent round it, a bolt at each end
        f.box("LAMP BRACKET", "stainless", tuple(sorted((q + s * .002, q + s * .006))), (y, y + .034), (zm - .014, zm + .014), .001)
        f.rod("LAMP BRACKET", "steel", [(q + s * .004, y + .026, zm), (q + s * .012, y + .026, zm)], .007, 6)
    f.box("LAMP BRACKET", "stainless", (d - .006, e + .006), (y - .001, y + .004), (zm - .014, zm + .014), .001)
    c = d + .30 * (e - d)
    f.rod("LAMP CABLE", "black", [(c, y + .022, z0 + .004), (c, y + .024, z0 - .012), (c + .004, y + .020, z0 - .026), (c + .012, y + .004, z0 - .034), (c + .014, y - .006, z0 - .035)], .0035, 8, spline=4)
    f.rod("LAMP CABLE", "black", [(c + .0125, y - .002, z0 - .0345), (c + .012, y + .010, z0 - .034)], .009, 10)


def ladder(b, i, z0, z1, k, node):
    """A trough in the wall with rungs one can stand on: hollow treads with holes, between two rails."""
    d, e, y = i.at, i.end, b.h - FLAT
    if not b.near:
        b.box("LADDER", "dark", (d, e), (y - .01, y + .003), (z0, z1), 0, seg=0)
        return
    f = H.Face(b)
    f.ring("LADDER TROUGH", "alu", d - .035, e + .035, z0 - .035, z1 + .035, .035, y - .006, y + .005, .012, 2, bevel=.0015)
    f.box("LADDER TROUGH", "alu", (d - .006, e + .006), (y - .105, y - .099), (z0 - .006, z1 + .006), 0, 0)
    for q in (d - .006, e):
        f.box("LADDER TROUGH", "alu", (q, q + .006), (y - .100, y - .004), (z0, z1), 0, 0)
    for q in (z0 - .006, z1):
        f.box("LADDER TROUGH", "alu", (d, e), (y - .100, y - .004), (q, q + .006), 0, 0)
    n = max(2, round(i.high / .28))
    if f.close:
        for q, s in ((d, 1), (e, -1)):
            f.upright("LADDER RAIL", "alu", [(q + s * .002, y - .046), (q + s * .020, y - .046), (q + s * .020, y - .042), (q + s * .006, y - .042), (q + s * .006, y - .014), (q + s * .020, y - .014), (q + s * .020, y - .010), (q + s * .002, y - .010)], z0, z1)
        f.heads([(u, y + .005, z) for u in (d - .020, e + .020) for z in np.arange(z0, z1, .25)], .0045)
    for q in range(n):
        z = z0 + i.high / n * (q + .5)
        if f.close:                                                          # a D-shaped tread, raised holes along it
            f.along("LADDER RUNG", "alu", [(y - .044, z - .010), (y - .016, z - .010), (y - .008, z - .004), (y - .007, z + .006), (y - .012, z + .013), (y - .044, z + .013)], d + .006, e - .006)
            f.heads([(u, y - .027, z + .0128) for u in np.arange(d + .035, e - .025, .030)], .0065, "alu", name="STEP GRIP", out="z")
        else:
            f.box("LADDER RUNG", "galv", (d, e), (y - .040, y - .008), (z - .012, z + .012))


def awning(b, i, z0, z1, k, node):
    """Its case lies in the wall; out, a cloth between the roller and the front rail, on two arms with an elbow, a valance along its edge."""
    d, e, y = i.at, i.end, b.h - FLAT
    f, near, high = H.Face(b), b.near, z1 - z0
    reach = k * min(2.5, .9 * (i.wide - .3))
    drop = .11 * reach
    shut = not k
    if near and b.v.close:                                                   # a case open to the front, round inside: the roller lies in it
        out = y + .002
        f.along("AWNING CASE", "plate_white", [(y - .085, z0 + .010), (y - .075, z0), (out, z0), (out, z0 + .010), (y - .070, z0 + .010), (y - .078, z0 + .018), (y - .078, z1 - .018), (y - .070, z1 - .010), (out, z1 - .010), (out, z1), (y - .075, z1), (y - .085, z1 - .010)], d + .008, e - .008)
        for q in (d, e - .008):
            f.along("AWNING CASE", "grey", [(y - .087, z0 - .001), (out + .002, z0 - .001), (out + .002, z1 + .001), (y - .087, z1 + .001)], q, q + .008)
        f.rod("AWNING ROLL", "tarp", [(d + .02, y - .036, z0 + high * .55), (e - .02, y - .036, z0 + high * .55)], .042 - .016 * min(1, k), 16)
    else:
        b.box("AWNING CASE", "plate_white", (d, e), (y - .085, y + (.002 if k else -.002)), (z0, z1), .010)
    at = y + .008 + reach
    lift = -drop - .02 * (not shut)
    if near and b.v.close:
        f.along("AWNING RAIL", "plate_white", [(at - .006, z0 + .012 + lift), (at + .006, z0 + .010 + lift), (at + .012, z0 + .024 + lift), (at + .013, z1 - .030 + lift), (at + .008, z1 - .014 + lift), (at - .006, z1 - .012 + lift)], d + .010, e - .010)
        for q in (d + .002, e - .010):
            f.along("AWNING RAIL", "grey", [(at - .007, z0 + .010 + lift), (at + .007, z0 + .008 + lift), (at + .014, z0 + .024 + lift), (at + .015, z1 - .030 + lift), (at + .009, z1 - .012 + lift), (at - .007, z1 - .010 + lift)], q, q + .008)
    else:
        b.box("AWNING RAIL", "alu", (d + .01, e - .01), (at - .008, at + .012 + .02 * (k > 0)), (z0 + .012 - drop, z1 - .012 - drop - .02 * (k > 0)), .006)
    if shut:
        return
    z = z0 + .065
    n = max(1, round(i.wide / (.16 if b.v.close else .5))) if near else 1
    edges, thick = np.linspace(d + .03, e - .03, n + 1), .004 if near else .014       # (far off ``plate`` leaves out what is under 6 mm)
    ys = np.linspace(y, at, 7) if b.v.close else (y, at)
    sag = lambda q: -.030 * k * math.sin(math.pi * (q - y) / max(reach, .01)) if b.v.close else 0.0                                         # noqa: E731
    line = [(q, z - drop * (q - y) / max(at - y, .01) + sag(q)) for q in ys]
    for q, (a, c) in enumerate(zip(edges, edges[1:])):
        mat = "tarp" if q % 2 == 0 else "plate_white"
        b.put(plate("AWNING CLOTH", mat, [*line, *((w, h + thick) for w, h in line[::-1])], FRONT, -c, -a, 0))
        if b.v.close and k > .3:                                             # the valance, a wave to each strip
            m, w, zz = (a + c) / 2, at + .012, z0 + .016 + lift
            o = [(a, zz), (a, zz - .090), *((m - (c - a) / 2 * math.cos(t), zz - .090 - .040 * math.sin(t)) for t in np.linspace(.3, math.pi - .3, 5)), (c, zz - .090), (c, zz)]
            f.flat("AWNING CLOTH", mat, o, w - .012, w - .009)
    half = min(2.5, .9 * (i.wide - .3)) * .51
    if near:
        for s, q in ((1, d + .12), (-1, e - .12)):
            side = math.sqrt(max(0.0, half ** 2 - (reach / 2) ** 2))
            A, B, C = (q, y - .02, z - .040), (q + s * side, y + reach / 2, z - .072 - drop / 2), (q, at, z - .040 - drop)          # (the elbow below the cloth, which sags)
            if not b.v.close:
                f.rod("AWNING ARM", "plate_white", [A, B, C], .018, 8, 6)
                continue
            f.rod("AWNING ARM", "plate_white", [A, B], .020, 10, flat=.75)
            f.rod("AWNING ARM", "plate_white", [B, C], .016, 10, flat=.75)
            for p, r in ((A, .030), (B, .026), (C, .021)):                   # shoulder, elbow, wrist
                f.rod("AWNING ARM", "grey", [(p[0], p[1], p[2] - .024), (p[0], p[1], p[2] + .024)], r, 14)
                f.rod("AWNING ARM", "stainless", [(p[0], p[1], p[2] - .028), (p[0], p[1], p[2] + .028)], .008, 8)
            u = np.asarray(C) - np.asarray(B)
            f.rod("AWNING ARM", "steel", [tuple(np.asarray(B) + u * .06 + (0, 0, .019)), tuple(np.asarray(B) + u * .94 + (0, 0, .015))], .0025, 6)       # the cable that pulls it out


def step(b, i, z0, z1, k, node):
    """(Its treads: ``tread``.)"""


def tread(b, kind, d, e, k):
    treads(b, kind, d, e, k)


DRAW = {"door": door, "double": double, "sliding": sliding, "shutter": shutter, "hatch": hatch, "flap": flap, "window": window, "vent": vent, "lamp": lamp, "ladder": ladder,
        "awning": awning, "step": step}
