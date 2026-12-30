"""Can it be put together, does it hold? (task 1010) NumPy + manifold3d, no Blender; mm on the print.

A joint that turns freely in numbers may still be useless: the screw's head has no seat, the tongue cannot get between its
cheeks, the slide falls out. Here each of that is tried with bodies:

* ``Hard`` – a bought part (head, nut, washer, axle, clip) with its body where it sits and the room it needs on its way in
  (also the screwdriver's); ``trouble`` tries both against every finished part, through the whole travel;
* ``way_in`` – the moving side pulled straight out of the fixed one, step by step: what comes out goes in;
* ``hold`` – how much of a screw's head lies on the two lips of a slide, in mm², at the worst place.

Everything is in the joint's own frame, except where a function says so."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .print_solid import _mf, box_of, cut_to

# (radius, height) of what is bought, a little generous: ISO 4762 head 3.8 x 2.0, ISO 7045 head 4.0 x 1.6; nut ISO 4032
# 4.32 over its corners x 1.6; washer ISO 7089 5.0 x 0.3; a clip for a 2 mm axle (DIN 6799 size 1.5 .. 4.0 / starlock) 5 x 0.8
HEAD, NUT, WASHER, CLIP = (2.0, 2.0), (2.2, 1.6), (2.5, 0.3), (2.5, 0.8)
SMALLEST_HEAD = 1.9                # the head that holds least is the smaller of the two
LOSS = 0.15                        # mm a printer may take from a gap: a joint that touches then is said (task 1007b)
HOLD = 1.5                         # mm² a head must lie on. 20 N (a firm tug: 2 kg on a model of 100 g) on PLA at 15 N/mm²,
#                                    a quarter of what it bears once (~60), because it is handled again and again: 1.33, rounded up
TOUCH = 0.01                       # mm³ of overlap that is only rounding


@dataclass
class Hard:
    """A bought part in a joint."""

    what: str                      # "the screw's head"
    solid: object                  # where it sits
    way: object                    # the room it passes on its way in, seat to outside (None: goes in with another one)
    on: int                        # the body it sits in


def _meets(a, b) -> bool:
    p, q = box_of(a)
    r, s = box_of(b)
    if (p >= s).any() or (q <= r).any():
        return False
    v = a ^ b
    return not v.is_empty() and v.volume() > TOUCH


def trouble(hard: list, sides: dict, poses: list, back, own=None) -> tuple:
    """('' or what is in the way in words, the bodies that may only be put on when this one's screw is in).

    ``sides``: 0 = the bodies that stay with the joint's fixed side, 1 = with its moving side, each [(body, solid)]; a part's
    ``on`` is 0 or 1 here. ``poses`` of the moving side; ``back(solid, pose, on)`` = the part as the other side sees it.
    ``own`` = the two bodies of the joint: only they count for the way in, the others are put on later; None = all count."""
    later: set = set()
    for h in hard:
        near, far = sides[h.on], sides[1 - h.on]
        for _n, s in near:
            if _meets(s, h.solid):
                return f"there is no room for {h.what}", later
        for p in poses:
            q = back(h.solid, p, h.on)
            if any(_meets(s, q) for _n, s in far):
                return f"{h.what} would run into something on the way", later
        if h.way is None:
            continue
        shut = {n for n, s in near if _meets(s, h.way)}
        best = None                                            # it goes in at one pose at least
        for p in poses:
            w = back(h.way, p, h.on)
            got = shut | {n for n, s in far if _meets(s, w)}
            if best is None or len(got) < len(best):
                best = got
            if best == shut:
                break
        if best and (own is None or best & set(own)):
            return f"{h.what} cannot be put in", later
        later |= best
    return "", later


SEAT = 1.5                         # mm² of a head or nut that must lie on something (one on a whole plate: 6 to 10)


def seat(h: Hard, near: list) -> float:
    """mm² of a head or nut that lie on the finished bodies ``near`` of its side."""
    (a, b), (c, d) = box_of(h.solid), box_of(h.way)
    e = (c + d - a - b) / 2.0
    e = e / max(float(np.linalg.norm(e)), 1e-9) * 0.12
    foot = h.solid.translate(tuple(-e))
    foot = foot - h.solid
    return sum(max(0.0, (foot ^ s).volume()) for s in near) / 0.1      # (0.02 of the 0.12 is the room it was given)


def loose_head(hard: list, sides: dict) -> str:
    """'' or the head or nut that has nothing to lie on (``sides`` as in ``trouble``)."""
    return next((f"{h.what} has nothing to lie on" for h in hard if h.way is not None and "pin" not in h.what
                 and seat(h, [s for _n, s in sides[h.on]]) < SEAT), "")


# ---- putting it together -------------------------------------------------------------------------------------------

REACH = 0.3                        # mm: more room than this is not measured (looking further is 20 times as slow)


def pull(C, P, d, enough: float = 0.0, step: float = 0.25) -> float:
    """The smallest room on the way when C goes straight out of P along ``d`` (0 = it does not come out, ``REACH`` = that or
    more). Ends early when the room is under ``enough``."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    lo, hi = box_of(P)
    a, b = box_of(C)
    end = np.inf
    for k in range(3):                                         # until their boxes are apart
        if d[k] > 1e-9:
            end = min(end, max(0.0, (hi[k] - a[k]) / d[k]))
        elif d[k] < -1e-9:
            end = min(end, max(0.0, (lo[k] - b[k]) / d[k]))
    at = np.append(np.arange(0.0, end, step), end)
    for q in (at[1:40:3], at[40::4]):                          # blocked? seen at once with a boolean
        for s in q:
            if _meets(P, C.translate(tuple(d * s))):
                return 0.0
    least = REACH
    for s in at:
        q = cut_to(C.translate(tuple(d * s)), lo - REACH - 0.1, hi + REACH + 0.1)
        if q.is_empty():
            continue
        g = q.min_gap(P, REACH)
        if g <= 1e-6 or g < enough:
            return 0.0 if g <= 1e-6 else g
        least = min(least, g)
    return least


def way_in(ways: list, P, good: float = LOSS + 0.01) -> tuple:
    """(the room on the best straight way – 0 = there is none –, that direction, the number of its start) over ``ways`` =
    [(direction the moving side comes out, C as it stands then)]. The first one with ``good`` room is taken."""
    best = (0.0, None, 0)
    for n, (d, q) in enumerate(ways):
        g = pull(q, P, d, best[0])
        if g > best[0]:
            best = (g, tuple(float(x) for x in d), n)
            if g >= good:
                break
    return best


# ---- the slide's head ----------------------------------------------------------------------------------------------

def bears(half: float, r: float) -> float:
    """mm² of a round head of radius ``r`` that lie beside a slot ``2 half`` wide, on both lips together."""
    if half >= r:
        return 0.0
    a = math.acos(max(0.0, half) / r)
    return 2.0 * r * r * (a - math.sin(a) * math.cos(a))


def hold(P, M, r: float, travel: tuple, play: float, loss: float = LOSS) -> tuple:
    """(mm² of the head on the lips at the worst place, the same when the printer is ``loss`` off either way), measured on
    the finished fixed side. ``M``: the slide's frame, x into the moving part, the lips' outer face at x = 0 there, z = the
    way; ``play``: how far the head can stand to the side."""
    mf = _mf()
    L = np.zeros((4, 4))                                       # x up, y and z in the plane
    L[0, 1] = L[1, 2] = L[2, 0] = L[3, 3] = 1.0
    q = P.transform((L @ np.linalg.inv(np.asarray(M, float)))[:3, :4])
    cs = q.slice(0.03)
    out = []
    for off in (0.0, loss, -loss):
        c = cs.offset(off, mf.JoinType.Miter, 2.0) if off else cs
        worst = math.inf
        for z in np.linspace(travel[0], travel[1], 11):
            for y in (-1.0, 0.0, 1.0):
                w = max(0.0, play - off) * y
                worst = min(worst, (c ^ mf.CrossSection.circle(r, 48).translate((w, float(z)))).area())
        out.append(worst)
    return out[0], min(out)
