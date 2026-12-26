"""Driver's places of building-site machines (task 0891g): cabs of ``earth_cabs`` in other outlines, and roofs on posts over an open seat."""
from __future__ import annotations

from dataclasses import dataclass, replace
from types import SimpleNamespace

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, np, pick, rounded, tube
from ..kit import SIDE, TOP, Model, rbox
from . import earth_cabs as C
from .site_shell import UP
from ._kit import Mount, Place

DOZER = C.Look(front=((.10, -.03), (.0, .10), (.0, .44), (.13, .93)), back=((.93, .93), (1.0, .52), (1.0, -.03)), round_=(.05, .5, .8, .08, .08, .8, .05), left=(("door", .05, .62, .03), ("pane", .67, .955, .36)), right=(("door", .05, .62, .03), ("pane", .67, .955, .36)),
               rear=.30, posts=.066, over=(.05, .05, .05), mirrors=.0, seat=.56, lamps=2, wheel=False)


@dataclass(frozen=True)
class Roof:
    """A roof over an open seat. Posts: ``rear`` / ``front`` = the radius or half width of each pair, 0 = none."""
    rear: float = .055
    front: float = .030
    square: bool = True
    over: tuple = (.12, .10, .05)                                     # beyond the posts in front, behind, beside
    thick: float = .07
    wheel: bool = True
    folds: bool = False
    mat: str = "body"


CANOPY = Roof(.075, .045, wheel=False)
LIGHT = Roof(.032, .032, over=(.10, .10, .06), thick=.06)


def canopy(q):
    @drawn
    def make(v):
        (x, y), (L, W) = v.seat, v.room
        x0, x1, w, z0, zt = x - L / 2, x + L / 2, W / 2, v.floor, v.top
        out = []
        n = pick(4, 2, 1)
        o = [(x0 - q.over[1] + .06, y - w - q.over[2] + .06), (x1 + q.over[0], y - w - q.over[2] + .06), (x1 + q.over[0], y + w + q.over[2] - .06), (x0 - q.over[1] + .06, y + w + q.over[2] - .06)]
        out.append(X.pressed("CANOPY", q.mat, o, .09, TOP, zt - q.thick, zt, (.010, .030), pick(8, 4, 1), pick(4, 2, 1)))
        out += few(X.slab("CANOPY LINING", "headliner", rounded([(a * .94 + .06 * x, b * .92) for a, b in o], .06, 4), TOP, zt - q.thick - .012, zt - q.thick + .002, .004))
        for r, xp, name in ((q.rear, x0 + .06, "ROLL BAR"), (q.front, x1 - .08, "CANOPY POST")):
            if not r:
                continue
            top = zt - q.thick + .01
            for s in BOTH:
                ye = y + s * (w - r - .02)
                if q.square and r > .05:
                    out.append(X.slab(name, "blackpaint" if q.front else "body", rounded([(xp - r, ye - r * .8), (xp + r, ye - r * .8), (xp + r, ye + r * .8), (xp - r, ye + r * .8)], r * .3, n), TOP, z0 - .02, top, 0))
                else:
                    out.append(tube(name, "blackpaint", [(xp, ye, z0 - .02), (xp, ye, top)], r, pick(12, 6, 4)))
                out.append(rbox(name, "blackpaint", (r * 3.4, r * 3.2, .016), (xp, ye, z0 + .008), 0, 0))
                out += few([X.screw((xp + a * r * 1.35, ye + c * r * 1.25, z0 + .016), (0, 0, 1), .014) for a in BOTH for c in BOTH])
            if r > .05:
                out.append(rbox(name, "blackpaint", (.09, 2 * w - .1, .07), (xp, y, zt - q.thick - .03), 0, 0))
        out.append(X.slab("DRIVER'S FLOOR", "rubber", rounded([(x0 + .02, y - w + .02), (x1 - .02, y - w + .02), (x1 - .02, y + w - .02), (x0 + .02, y + w - .02)], .03, 2), TOP, z0 - .02, z0 + .012, 0))
        m = Model(X.flat(out))
        xs, foot, near_ = C.room_for(SimpleNamespace(k=SimpleNamespace(seat=.60), z0=z0, x=lambda a: x1 - a * L, front_at=lambda _z: x1 + .03))
        C.driver(m, xs, y, z0 + .012, console=0 if W < .84 else -1, wheel=q.wheel, slim=min(1.0, W / 1.1), high=min(.44, (zt - z0) * .26), foot=foot, near_=near_, side=min(.345, W / 2 - .10))
        if not q.wheel:                                               # levers before the seat, on a box
            m.parts += X.flat([X.pressed("DASHBOARD", "blackpaint", [(x1 - .06, z0), (x1 - .06, z0 + .72), (x1 - .16, z0 + .84), (x1 - .30, z0 + .74), (x1 - .24, z0)], [.01, .03, .04, .04, .01], SIDE, y - w * .60, y + w * .60, .015, pick(4, 1, 1), pick(3, 1, 1)),
                               [tube("LEVER", "blackpaint", [(x1 - .34, y + a, z0), (x1 - .34, y + a, z0 + .55), (x1 - .40, y + a, z0 + .80)], .011, pick(8, 4, 3)) for a in (-.09, .09)], [tube("LEVER", "plastic", [(x1 - .385, y + a, z0 + .74), (x1 - .41, y + a, z0 + .85)], .020, pick(12, 5, 3)) for a in (-.09, .09)],
                               few([X.turned("GAUGE", "ink", [(0, 0), (.035, 0), (.035, .006), (0, .006)], 20).moved(UP, (x1 - .235, y + a, z0 + .795)) for a in (-.18, -.06, .06, .18)])])
        m.boxes = [((L, W, .08), (x, y, zt - .04)), ((L, .06, zt - z0), (x, y, (zt + z0) / 2)), ((.06, W, zt - z0), (x0 + .06, y, (zt + z0) / 2))]
        return m
    return make


def mounts(q):
    def at(v):
        (x, y), (L, W) = v.seat, v.room
        return {"roof_front": Mount((x + L / 2 - .10, y, v.top - .001), (0, 0, 1), W / 2 - .08), "roof_rear": Mount((x - L / 2 + .14, y, v.top - .001), (0, 0, 1), W / 2 - .08)}
    return at


def _canopy(i, label, q, weight=2):
    return Place(i, label, canopy(q), weight=weight, asks=("floor", "top", "seat", "room"), mounts=mounts(q), gives=("roof",))


MIXER = replace(C.SITE, mirrors=0.0, seat=.58)                              # (no mirrors: the shovel's arms pass close by it)
MODULES = (C._place("mixer_cab", "Small cab", MIXER), C._place("dozer_cab", "Cab with a door on both sides", DOZER, 5), _canopy("dozer_canopy", "Roof on thick posts", CANOPY), _canopy("mixer_roof", "Roof on thin posts", replace(LIGHT, over=(.03, .10, .04))), _canopy("roller_canopy", "Roof on thick posts", Roof(.075, .045)), _canopy("light_roof", "Roof on thin posts", LIGHT))
del np
