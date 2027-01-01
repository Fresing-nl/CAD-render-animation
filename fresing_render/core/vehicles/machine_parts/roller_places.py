"""Driver's places of rollers and graders (task 0891g): cabs of ``earth_cabs`` in outlines of their own, with glass low down where one looks at the drum's edge or the blade."""
from __future__ import annotations

from .. import earth_kit as X
from ..earth_kit import BOTH, drawn, few, pick, rounded, tube
from ..kit import SIDE, TOP, Model, rbox
from types import SimpleNamespace

from . import earth_cabs as C
from ._kit import Mount, Place

ROLLER = C.Look(front=((.04, -.03), (.0, .10), (.0, .42), (.11, .93)), back=((.92, .93), (1.0, .46), (1.0, -.03)), round_=(.05, .7, .9, .10, .10, .9, .05), panes=((1, 2), (2, 3)), left=(("door", .05, .66, .03), ("pane", .71, .955, .30)), right=(("pane", .05, .50, .12), ("pane", .54, .955, .30)),
                rear=.30, posts=.056, over=(.07, .05, .04), mirrors=.15, seat=.56, lamps=2)
ROAD = C.Look(front=((.0, -.03), (-.0, .06), (.0, .40), (.09, .93)), back=((.91, .93), (1.0, .40), (1.0, -.03)), round_=(.05, .4, .7, .10, .10, .7, .05), panes=((1, 2), (2, 3)), left=(("door", .05, .60, .03), ("pane", .65, .955, .08)), right=(("pane", .05, .50, .08), ("pane", .54, .955, .08)),
              rear=.08, posts=.052, over=(.10, .10, .05), mirrors=.12, seat=.54, lamps=2)

MODULES = (C._place("roller_cab", "Cab, glass all round", ROLLER, 5), C._place("road_cab", "Cab, glass down to the floor", ROAD, 3))


# --------------------------------------------------------------------------------------------- a place in the open
@drawn
def open_seat(v):
    """A small roller's: the seat, the wheel on its column, a rail to hold on to, the bar that saves the driver when it rolls over."""
    (x, y), (L, W) = v.seat, v.room
    x0, x1, w, z0, zt = x - L / 2, x + L / 2, W / 2, v.floor, v.top
    h = min(.40, .30 * (zt - z0))
    m = Model([X.slab("DRIVER'S FLOOR", "rubber", rounded([(x0 + .03, y - w + .03), (x1 - .02, y - w + .05), (x1 - .02, y + w - .05), (x0 + .03, y + w - .03)], .04, pick(3, 1, 1)), TOP, z0 - .02, z0 + .010, 0)])
    xs, foot, near_ = C.room_for(SimpleNamespace(k=SimpleNamespace(seat=1 - .36 / L), z0=z0, x=lambda a: x1 - a * L, front_at=lambda _z: x1 + .05))
    C.driver(m, xs, y, z0 + .010, slim=min(1.0, W / 1.05), pedals=False, high=h, console=-1, foot=foot, near_=near_)
    out = m.parts
    # the bar: a hoop behind the seat, its feet bolted to the floor, a joint half way where it folds for a trailer
    r, xb, ye = .030, x0 + .055, w - .055
    from ..machines import bent
    out.append(tube("ROLL BAR", "body", bent([(xb, y + ye, z0), (xb, y + ye, zt - r), (xb, y - ye, zt - r), (xb, y - ye, z0)], .16, pick(12, 7, 1)), r, pick(18, 10, 5)))
    for s in BOTH:
        out.append(rbox("ROLL BAR", "body", (.13, .10, .014), (xb, y + s * ye, z0 + .012), 0, 0))
        out += few([X.screw((xb + a * .048, y + s * ye + c * .034, z0 + .019), (0, 0, 1), .013) for a in BOTH for c in BOTH])
        zj = z0 + .62 * (zt - z0)
        out += few(X.slab("ROLL BAR", "body", rounded([(xb - .055, zj - .06), (xb + .055, zj - .06), (xb + .055, zj + .06), (xb - .055, zj + .06)], .02, 4), SIDE, *sorted((y + s * (ye + r - .004), y + s * (ye + r + .008))), .002), X.screw((xb, y + s * (ye + r + .008), zj + .03), (0, s, 0), .016), X.screw((xb, y + s * (ye + r + .008), zj - .03), (0, s, 0), .016))
        # rails beside the seat, one bends in front to hold on to
        q = [(xb + .10, y + s * ye, z0), (xb + .10, y + s * ye, z0 + .50), (x1 - .16, y + s * ye, z0 + .50), (x1 - .16, y + s * ye, z0)]
        out.append(tube("HAND RAIL", "blackpaint", bent(q, .10, pick(9, 8, 1)), .014, pick(10, 6, 3)))
    if X.near():
        out.append(rbox("REAR SHELF", "blackpaint", (.05, 2 * ye - .06, .12), (xb, y, z0 + .06), 0, 0))
    m.boxes = [((.06, 2 * ye, zt - z0), (xb, y, (zt + z0) / 2)), ((.4, .5, .5), (xs, y, z0 + .4))]
    return m


def spots(v):
    (x, y), (L, W) = v.seat, v.room
    return {"roof_rear": Mount((x - L / 2 + .055, y, v.top - .001), (0, 0, 1), W / 2 - .25)}


MODULES = (*MODULES, Place("roller_open", "Seat in the open, bar behind it", open_seat, weight=3, asks=("floor", "top", "seat", "room"), mounts=spots, gives=("roof",)))
