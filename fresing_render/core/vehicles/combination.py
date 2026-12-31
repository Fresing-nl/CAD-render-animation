"""A truck and what hangs behind it as one vehicle on the page (task 0884m; no Blender).

A combination is one spec: the truck's, with the trailer's under ``"trailer"``, and the next one's under that one's. ``row(whole)`` = each of them with what is behind it,
``nest`` the way back. ``put_in`` changes one of them: what is in front of it gives way, in words, or refuses it. ``hang`` · ``take`` = another trailer, none. ``why_not`` = the sentence
beside a grey picture. ``apart(whole)`` = each by itself, as it stands in a project: its paint runs on over all of them. ``bend(whole)`` = the room it needs round a corner.
A train is a row too (task 0905g): ``row``, ``alone``, ``mapped``, ``apart``, ``placed``, ``size``, ``title`` answer for it from ``train_row.py``.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass

import numpy as np

from . import paint, spec as SP, train_row as TR

PULLS = ("truck", "trailer")               # the groups that go in a combination
MOST = 3                                   # vehicles in a row: Directive 96/53/EC's longest combinations
RING = (12.5, 5.3)                         # metres: the circle every road train has to go round (96/53/EC, annex I, 1.5)


# --------------------------------------------------------------------------------------------- one after the other
def row(whole: dict) -> list:
    """[the truck with all behind it, the first trailer with what is behind that, …]"""
    if TR.is_rail(whole):
        return [c["v"] for c in TR.cars(whole)]
    out = [whole]
    while isinstance(out[-1].get("trailer"), dict):
        out.append(out[-1]["trailer"])
    return out


def alone(sp: dict) -> dict:
    return TR.bare(sp)


def nest(those) -> dict:
    """One spec of them all; what hung behind any of them before is forgotten."""
    out = None
    for sp in reversed(list(those)):
        out = {**alone(sp), **({"trailer": out} if out is not None else {})}
    return out


def mapped(whole: dict, do) -> dict:
    """The same row, each one's text through ``do``."""
    return TR.mapped(whole, do) if TR.is_rail(whole) else nest([do(alone(q)) for q in row(whole)])


def pulls(sp: dict) -> bool:
    """Does a combination make sense with it?"""
    return SP.get(sp["kind"]).group in PULLS


# --------------------------------------------------------------------------------------------- its paint
def runs_on(sp: dict) -> bool:
    """Does the paint of the vehicle in front run on over it?"""
    return bool((sp.get("paint") or {}).get("on"))


def same_paint(whole: dict, at: int, on: bool = True) -> dict:
    """The one at ``at`` in the paint of the one before it, or in that paint for itself."""
    r = row(whole)
    t = paint.on_trailer(r[at - 1], r[at]) if on else {**r[at], "paint": {k: v for k, v in r[at]["paint"].items() if k != "on"}}
    return nest([*r[:at], t, *r[at + 1:]])


def settled(whole: dict) -> dict:
    """The paints that run on, worked out again after a change in front of them; one set of lamps and seeds."""
    if TR.is_rail(whole):
        return whole
    r = row(whole)
    for i in range(1, len(r)):
        if runs_on(r[i]):
            r[i] = paint.on_trailer(r[i - 1], r[i])
        if r[i].get("state") != whole.get("state"):
            r[i] = {**r[i], "state": whole.get("state", "AUTO")}
    return nest(r) if len(r) > 1 else whole


def apart(whole: dict) -> list:
    """[(each one's spec by itself, x of its own 0 in the first one's coordinates)]. A paint that runs on keeps the length of them all."""
    if TR.is_rail(whole):
        return [(sp, x) for sp, x, _turned in TR.placed(whole)]
    whole = settled(whole)
    train = SP.train(whole)
    if len(train) == 1:
        return [(alone(whole), 0.0)]
    front, length = paint.span({**whole, "paint": {k: v for k, v in whole["paint"].items() if k != "on"}})
    out = []
    for i, (sp, x) in enumerate(train):
        t = alone(sp)
        if i and runs_on(sp) or not i and runs_on(train[1][0]):
            t["paint"] = {**t["paint"], "on": [round(x, 4), round(front, 4), round(length, 4), round(float(SP.trait(whole, "waist")), 4)]}
        out.append((t, x))
    return out


def placed(whole: dict) -> list:
    """``apart`` with which way each looks: [(spec, x, is it turned round)]."""
    return TR.placed(whole) if TR.is_rail(whole) else [(sp, x, False) for sp, x in apart(whole)]


def together(those) -> dict:
    """``apart``'s way back: one spec of what stands coupled in the project."""
    r = list(those)
    return nest([{**r[0], "paint": {k: v for k, v in r[0]["paint"].items() if k != "on"}}, *r[1:]])


# --------------------------------------------------------------------------------------------- what fits
def put_in(whole: dict, at: int, new: dict) -> tuple:
    """(the whole with ``new`` at that place – with what hangs behind ``new`` –, what gave way in front of it). ``ValueError``, a sentence: it cannot be."""
    r, said = row(whole), []
    for i in range(at - 1, -1, -1):
        new, more = _behind(alone(r[i]), new)
        said = [*more, *said]
    return settled(new), said


LEGS = "The trailer's legs stand further back: the truck's rear end passes them in a bend"
CUTS = (.02, .05, .1, .2, .3, .5)           # metres a trailer is made shorter, rather than going altogether


def again(puller: dict, trailer: dict) -> tuple | None:
    """(the puller with this trailer, what was changed on the trailer) where the trailer fits with its legs further back or a little shorter; None = that is not enough."""
    from . import truck_uses
    if SP.get(puller["kind"]).group != "truck" or SP.field_of(puller, "axles") is None:
        return None

    def with_legs(t):
        whole = {**puller, "trailer": t}
        if not SP.problems(whole):
            return whole, []
        back = truck_uses._legs_back(whole)
        return (back, [LEGS]) if back is not whole and not SP.problems(back) else None
    got = with_legs(trailer)
    f = SP.field_of(trailer, "length")
    if got is not None or f is None or f.sort != "number" or SP.trait(trailer, "hitch")[0] not in (SP.trait(puller, "couplings") or {}):
        return got
    long, why = SP.value(trailer, "length"), next((w for w in SP.legal({**puller, "trailer": trailer}) if w.startswith("Too long")), "")
    for cut in CUTS if why and long else ():
        try:
            t = SP.change(trailer, length=f.on_step(long - cut))
        except ValueError:
            continue
        got = with_legs(t) if not SP.problems(t) else None
        if got is not None:
            return got[0], [f"The trailer is {long - SP.value(t, 'length'):.2f} m shorter: {why[:1].lower() + why[1:]}", *got[1]]
    return None


def _behind(puller: dict, trailer: dict) -> tuple:
    """The puller with this trailer: as they are; else the trailer's legs stand where the truck's rear end passes them; else the puller gives way, as far as another body."""
    t = {**puller, "trailer": trailer}
    if not SP.problems(t):
        return t, []
    back = again(puller, trailer)
    if back is not None:
        return back
    try:
        return SP.change_said(puller, trailer=trailer)
    except ValueError as exc:
        why = exc
    f = SP.field_of(puller, "body")
    if f is None or "tractor" not in f.ids() or puller.get("body") == "tractor":
        raise why
    was = next((o.label for o in f.options if o.id == puller.get("body")), "body")
    new, said = SP.change_said(puller, body="tractor")
    new, more = _behind(new, trailer)
    return new, [f"The truck is a tractor now: its {was[:1].lower() + was[1:]} made room for the trailer", *said, *more]


def why_not(whole: dict, at: int, new: dict) -> str:
    """Why ``new`` cannot stand at that place as everything is now; "" = it fits."""
    r = row(whole)
    behind = r[at].get("trailer") if at < len(r) else None
    new = {**alone(new), **({"trailer": behind} if behind is not None else {})}
    got = SP.problems(settled(nest([*r[:at], *row(new)])))
    return got[0] if got else ""


def hang(whole: dict, at: int, trailer: dict) -> tuple:
    """(the whole with this trailer at that place, what gave way). What hung behind the one before stays where it fits."""
    r = row(whole)
    if at > len(r) or at < 1:
        raise ValueError("There is nothing in front of it to pull it")
    if at >= MOST:
        raise ValueError(f"At most {MOST - 1} trailers behind one another")
    ready = _up(alone(trailer))
    ready["state"] = whole.get("state", "AUTO")
    behind = r[at].get("trailer") if at < len(r) else trailer.get("trailer")
    if isinstance(behind, dict):
        both = {**ready, "trailer": behind}
        if not SP.problems(both):
            return put_in(whole, at, both)
        new, said = put_in(whole, at, ready)
        return new, [*said, "What hung behind it went: it does not fit behind this one"]
    return put_in(whole, at, ready)


def _up(trailer: dict) -> dict:
    """Behind a truck its legs are up."""
    f = SP.field_of(trailer, "legs")
    if f is None or f.sort != "one" or "up" not in f.ids() or trailer.get("legs") == "up":
        return trailer
    try:
        return SP.change(trailer, legs="up")
    except ValueError:
        return trailer


def take(whole: dict, at: int) -> tuple:
    """(the whole without the one at that place, what went with it). What hung behind it moves up where it fits."""
    r = row(whole)
    if at < 1 or at >= len(r):
        return whole, []
    left, behind = nest(r[:at]), r[at].get("trailer")
    if isinstance(behind, dict):
        try:
            return hang(left, at, behind)
        except ValueError:
            return left, ["What hung behind it went too: nothing pulls it now"]
    return left, []


def room(whole: dict) -> str:
    """Why no other trailer can hang behind the last one; "" = one can, or the truck can be made to pull one."""
    r = row(whole)
    if len(r) >= MOST:
        return f"At most {MOST - 1} trailers behind one another"
    last = r[-1]
    if SP.trait(last, "couplings"):
        return ""
    f = SP.field_of(last, "body")
    if len(r) == 1 and f is not None and "tractor" in f.ids():
        return ""
    return "Nothing can hang behind a semi-trailer: it has no coupling at its rear" if SP.trait(last, "hitch") is not None else "Nothing on this vehicle pulls a trailer"


# --------------------------------------------------------------------------------------------- in words
def size(whole: dict) -> tuple:
    """(length, width, height) of all of it, straight, metres."""
    if TR.is_rail(whole):
        return TR.size(whole)
    at = [(SP.design_of(s).size(s), x) for s, x in SP.train(whole)]
    return max(z.front + x for z, x in at) - min(z.rear + x for z, x in at), max(z.width for z, _x in at), max(z.height for z, _x in at)


def size_words(whole: dict) -> str:
    n, w, h = size(whole)
    return f"{n:.2f} m long, {w:.2f} m wide, {h:.2f} m high"


def title(whole: dict) -> str:
    """"Sleeper cab, 4 x 2, tractor + Curtain side, smooth"."""
    if TR.is_rail(whole):
        return " + ".join(TR.name_of(whole, a, b) for a, b in TR.groups(whole))
    return " + ".join(SP.title(sp) for sp in row(whole))


def name(sp: dict) -> str:
    """One of them on its button: its design."""
    d = SP.design_of(sp)
    return d.title if d is not None else SP.title(sp)


# --------------------------------------------------------------------------------------------- the bend it needs
@dataclass(frozen=True)
class Bend:
    """How it goes round its tightest circle: ``outer`` and ``inner`` = the circles nothing of it crosses, metres (radius); ``boxes`` = the outline of each part, four (x, y) round
    the circle's middle, the truck first; ``ring`` = does it stay within ``RING``?"""
    outer: float
    inner: float
    boxes: tuple
    ring: bool
    road: float | None
    deemed: bool

    @property
    def wide(self) -> float:
        return self.outer - self.inner


_BENDS: dict = {}


def bend(whole: dict) -> Bend | None:
    """None: nothing of it steers, or a trailer alone."""
    if SP.trait(whole, "hitch") is not None:
        return None
    k = json.dumps([SP.shape_key(sp) for sp in row(whole)])
    if k not in _BENDS:
        while len(_BENDS) > 64:
            _BENDS.pop(next(iter(_BENDS)))
        try:
            _BENDS[k] = _bend(whole)
        except (ValueError, AttributeError, KeyError, ZeroDivisionError):
            _BENDS[k] = None
    return _BENDS[k]


STEER = math.radians(40.0)                 # as ``blender/vehicles.rig`` lets the inner front wheel turn


def puller(sp: dict):
    """The truck as ``core/drive_trailer.py`` wants it."""
    from .. import drive_car as DC
    d = SP.design_of(sp)
    lay, z = d.frame.layout(sp), d.size(sp)
    axles = tuple(DC.Axle(a.x, 2 * a.y, STEER if a.steered else 0.0, not a.steered, a.r, a.twin) for a in lay.axle_list())
    have = SP.trait(sp, "couplings") or {}
    tow = next((at[0] for how, at in have.items() if how != "fifth_wheel"), None)
    return DC.Wheeled(DC.Spec(SP.title(sp), DC.Chassis(axles), z.front - max(a.x for a in axles), min(a.x for a in axles) - z.rear, z.width, 25.0, 3.0, 1.0, 4.0, 2.0, 4.0,
                              fifth=have["fifth_wheel"][0] if "fifth_wheel" in have else None, tow=tow), "truck")


def _bend(whole: dict) -> Bend:
    from .. import drive_trailer as T, vehicle_combos as C
    m = puller(whole)
    qs = [C.trailer(SP.design_of(sp).frame.layout(sp).drive()) for sp in row(whole)[1:]]

    def at(b):
        """Its outlines round the middle of the circle, going round it with this bend (to the left)."""
        x, y = 0.0, -1.0 / b
        places, units = [(x, y, 0.0)], [m]
        if qs:
            f = T.Follower(m, qs, x, y, 0.0, T.standing(m, qs, b))
            places, units = [*places, *f.places], [m, *f.units]
        out = []
        for (px, py, h), u in zip(places, units):
            if getattr(u, "on", "") == "bogie" or getattr(u, "on", "") == "bar":
                continue
            c, s = math.cos(h), math.sin(h)
            out.append(np.array([(px + c * a - s * q, py + s * a + c * q) for a, q in u.outline()]))
        return out, max(float(np.hypot(*p.T).max()) for p in out), min(_nearest(p) for p in out)
    tight = 1.0 / T.tightest(m, qs) if qs else m.kmax
    boxes, outer, inner = at(tight * .999)
    road = None
    ring = outer <= RING[0]
    if ring:                                                             # the legal test: its outer corner on the outer circle, what is left inside?
        lo, hi = .02, tight * .999
        for _ in range(30):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if at(mid)[1] > RING[0] else (lo, mid)
        clearance = at(hi)[2]
        road = RING[0] - clearance
        ring = clearance >= RING[1]
    return Bend(outer, inner, tuple(tuple(map(tuple, p)) for p in boxes), ring, road, _deemed(qs))


def _deemed(qs: list) -> bool:
    """One semi-trailer counts as going round the ring when its axles stand no further behind the king pin than this (Regulation (EU) 1230/2012, annex I, part D: a
    truck's rounded front lets the king pin run 2.04 m inside the outer circle)."""
    from .. import vehicle_combos as C
    if len(qs) != 1 or qs[0].kind != "semi":
        return False
    return -C.line_of(qs[0]) <= math.sqrt((RING[0] - 2.04) ** 2 - (RING[1] + qs[0].width / 2) ** 2)


def _nearest(p: np.ndarray) -> float:
    """From (0, 0) to the outline."""
    best = math.inf
    for a, b in zip(p, np.roll(p, -1, axis=0)):
        t = float(np.clip(-(a @ (b - a)) / max((b - a) @ (b - a), 1e-12), 0, 1))
        best = min(best, float(np.hypot(*(a + t * (b - a)))))
    return best


def bend_words(whole: dict) -> tuple:
    """Two short lines beside the small picture."""
    if SP.trait(whole, "hitch") is not None:
        return "A trailer alone: hang it behind a truck to see its bend", ""
    b = bend(whole)
    if b is None:
        return "Its bend is not known", ""
    if b.road is None:
        ring = "Cannot turn inside the 25 m ring"
    else:
        how = "fits within" if b.ring else "exceeds"
        ring = f"25 m ring: {b.road:.2f} m {how} 7.20 m"
    if b.deemed and not b.ring:
        ring += ". Legal king pin rule met"
    return f"Tightest circle {2 * b.outer:.1f} m across, {b.wide:.1f} m of road", ring


def bend_picture(whole: dict, size_: int = 112) -> np.ndarray:
    """The bend from above as RGBA, rows bottom to top: the road it needs, the legal ring, each part of it."""
    ss = 3
    W = size_ * ss
    out = np.zeros((W, W, 4), np.float32)
    b = bend(whole) if SP.trait(whole, "hitch") is None else None
    if b is None:
        return out[::ss, ::ss].copy()
    half = max(b.outer, RING[0]) * 1.05
    g = (np.arange(W) + .5) / W * 2 * half - half
    X, Y = np.meshgrid(g, g)
    R = np.hypot(X, Y)
    road = (R <= b.outer) & (R >= b.inner)
    out[road] = (.30, .32, .35, 1)
    line = half / size_ * .9
    for r in RING:
        dash = (np.floor(np.arctan2(Y, X) / math.pi * 18) % 2 == 0)
        out[(np.abs(R - r) < line) & dash] = (.85, .75, .35, 1)
    for i, box in enumerate(b.boxes):
        q = np.array(box)
        inside = np.ones_like(road)
        (ux, uy), (vx, vy) = q[1] - q[0], q[2] - q[1]
        turn = math.copysign(1.0, ux * vy - uy * vx)
        for a, c in zip(q, np.roll(q, -1, axis=0)):
            inside &= ((c[0] - a[0]) * (Y - a[1]) - (c[1] - a[1]) * (X - a[0])) * turn >= 0
        out[inside] = (.95, .55, .15, 1) if not i else (.82, .85, .88, 1)
    out = out.reshape(size_, ss, size_, ss, 4)
    a = out[..., 3:].mean(axis=(1, 3))
    return np.concatenate([(out[..., :3] * out[..., 3:]).mean(axis=(1, 3)) / np.maximum(a, 1e-6), a], -1)
