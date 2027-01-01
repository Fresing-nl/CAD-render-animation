"""What the heavy and long trailers are drawn with (task 0884g): the edge of a bed, floors, tubes that slide in one another, the deck over low axles.

Places as in ``_kit``: (d, y, z), d behind the module's own zero.
"""
from __future__ import annotations

import numpy as np

from ..spec import Field, Option

LOOK = Field("build", "How it is built", (Option("new", "New: box edges with lashing pockets", 3), Option("old", "Older: open channel edges with ribs", 1), Option("us", "North American: rub rail and swing-out arms", .5)))
TUBES = Field("tubes", "How often it pulls out", (Option("1", "Once", 3), Option("2", "Twice", 1), Option("3", "Three times", .5)))
TUBES2 = Field("tubes", "How often it pulls out", (Option("1", "Once", 3), Option("2", "Twice", 1)))
SMALL = ("235/75R17.5x2", "215/75R17.5x2")
BIG = ("385/65R22.5", "385/55R22.5", "445/45R19.5", "295/80R22.5x2")


def spots(d0, d1, step, edge=.25):
    """Evenly spread places along a stretch, about ``step`` apart."""
    if d1 - d0 < 2 * edge + .05:
        return np.array([(d0 + d1) / 2])
    return np.linspace(d0 + edge, d1 - edge, max(2, round((d1 - d0 - 2 * edge) / step) + 1))


def bars(v, a, b, gap, edge):
    """Where bars lie across between ``a`` and ``b``: under the feet of the load, or evenly."""
    out = []
    for d in sorted(d for d in v.bars if a + .10 <= d <= b - .10):
        if out and d - out[-1] < .32:
            out[-1] = (out[-1] + d) / 2                               # (two feet close together share one)
        else:
            out.append(d)
    return out if len(out) > 1 else spots(a, b, gap, edge)


def edge(s, d0, d1, z, w, look="new", h=.165):
    """The outer edge of a bed, both sides; its top a little over the bed."""
    if d1 - d0 < .05:
        return
    if look == "new":
        s.box("BED EDGE", "body", (d0, d1), (w - .085, w), (z - h, z + .008), .012, both=True)
        for d in spots(d0, d1, 1.15) if s.near and h > .12 else ():
            if s.v.close:
                s.box("POCKET RIM", "body", (d - .072, d + .072), (w - .001, w + .003), (z - .137, z - .028), .002, 0, both=True)
            s.box("LASHING POCKET", "dark", (d - .060, d + .060), (w - .004, w + .0045 if s.v.close else w + .0015), (z - .125, z - .040), 0, 0, both=True)
            s.tube("LASHING RING", "galv", [(d - .035, w + .001, z - .055), (d - .030, w + .008, z - .100), (d + .030, w + .008, z - .100), (d + .035, w + .001, z - .055)], .008, 5, both=True)
    elif look == "old":
        s.box("EDGE WEB", "body", (d0, d1), (w - .045, w - .033), (z - h, z + .008), 0, 0, both=True)
        s.box("EDGE FLANGE", "body", (d0, d1), (w - .085, w), (z - .008, z + .008), .003, both=True)
        s.box("EDGE FLANGE", "body", (d0, d1), (w - .085, w), (z - h - .012, z - h), .003, both=True)
        for d in spots(d0, d1, .62, .05) if s.near and h > .12 else ():
            s.box("EDGE RIB", "body", (d - .006, d + .006), (w - .033, w - .004), (z - h, z - .008), 0, 0, both=True)
        for d in spots(d0, d1, 1.24, .36) if s.near and h > .12 else ():
            s.tube("LASHING RING", "steel", [(d - .04, w - .02, z - h * .45), (d - .03, w + .010, z - h * .45 - .05), (d + .03, w + .010, z - h * .45 - .05), (d + .04, w - .02, z - h * .45)], .009, 5, both=True)
    else:
        s.box("EDGE BAR", "body", (d0, d1), (w - .070, w - .050), (z - h * .8, z + .006), .004, both=True)
        s.box("RUB RAIL", "body", (d0, d1), (w - .014, w), (z - .105, z - .020), .004, both=True)
        for d in spots(d0, d1, .61, .10) if s.near and h > .12 else ():
            s.box("RUB RAIL SPOOL", "body", (d - .022, d + .022), (w - .050, w - .013), (z - .095, z - .030), .004, both=True)
        for d in spots(d0, d1, 1.6, .5) if s.near and h > .12 else ():                      # arms that swing out for a wider load, folded in
            s.box("SWING-OUT ARM", "yellow_hose", (d - .20, d + .20), (w - .050, w - .016), (z - h * .8 - .035, z - .110), .006, both=True)


def planks(s, d0, d1, z, w, thick=.045, mat="wood", inner=0.0, board=.24):
    """A floor of boards along the bed; ``inner`` = it leaves the middle open that far to each side."""
    if d1 - d0 < .05:
        return
    if inner:
        s.box("FLOOR", mat, (d0, d1), (inner, w), (z - thick, z), .003, 0, both=True)
    else:
        s.box("FLOOR", mat, (d0, d1), (-w, w), (z - thick, z), .003, 0)
    if s.near and mat in ("wood", "plywood"):
        n = max(2, round((w - inner) / board))
        for y in np.linspace(inner, w, n + 1)[(0 if not inner else 1):-1]:
            s.box("FLOOR JOINT", "dark", (d0 + .002, d1 - .002), (y - .004, y + .004), (z, z + .0012), 0, 0, both=y > 0)


def steel_deck(s, d0, d1, z, y0, y1, thick=.016):
    """A steel deck beside the middle, both sides, with strips against slipping."""
    if d1 - d0 < .03:
        return
    s.box("STEEL DECK", "body", (d0, d1), (y0, y1), (z - thick, z), .003, 0, both=True)
    if s.near and d1 - d0 > .3:
        for d in np.arange(d0 + .10, d1 - .06, .155):
            s.box("GRIP STRIP", "galv", (d - .010, d + .010), (y0 + .05, y1 - .05), (z, z + .006), 0, 0, both=True)


def tubes(s, d0, pull, n, z0, z1, w, ys=(0.0,), thin=.026, into=.45, bolster=0.0, top=None, name="TUBE"):
    """The tubes between two parts pulled apart, each in the one before it: ``ys`` = the middle of each row of them, ``w`` half their width.
    ``bolster`` = half the width of a cross beam a long load lies on at each joint, its upper side at ``top``. The holes are where the lock goes in."""
    share, mid = pull / n, (z0 + z1) / 2
    for y in ys:
        for k in range(n):
            q, a, b = thin * (k + 1), d0 + share * k, d0 + share * (k + 1)
            hw, lo, hi = w - q, z0 + q, z1 - q
            s.box(name, "body" if k % 2 else "steel", (a - .30, b + (into if k == n - 1 else 0)), (y - hw, y + hw), (lo, hi), .010)
            if k < n - 1:
                s.box(name + " COLLAR", "body", (b - .20, b), (y - hw - .030, y + hw + .030), (lo - .030, hi + .030), .010)
                for q_ in (1, -1):
                    s.box(name + " LOCK", "yellow_hose", (b - .42, b - .28), (y + q_ * hw, y + q_ * (hw + .055)), (mid - .055, mid + .055), .010)
            if s.near:
                for d in np.arange(a + .25, b - .30, .5 if s.v.close else 1.0):
                    for q_ in (1, -1):
                        s.box("LOCK HOLE", "dark", (d - .032, d + .032), (y + q_ * (hw - .001), y + q_ * (hw + .0015)), (mid - .032, mid + .032), 0, 0)
    if bolster:
        for k in range(1, n):
            b, q = d0 + share * k, thin * k
            s.box("TUBE BOLSTER", "body", (b - .19, b - .01), (-bolster, bolster), (top - .115, top), .010)
            s.box("TUBE BOLSTER PAD", "rubber", (b - .16, b - .04), (-bolster + .10, bolster - .10), (top, top + .012), .003, 0)
            if top - .115 > z1 - q + .032:
                s.box("TUBE BOLSTER STAND", "body", (b - .17, b - .03), (-w, w), (z1 - q + .028, top - .113), .006)


def hoses(s, d0, d1, y, z, clips=()):
    """Air, oil and light along the tubes; they hang between their clips and the longer it is pulled out the straighter."""
    if not s.near or d1 - d0 < .3:
        return
    at = sorted({d0, d1, *(c for c in clips if d0 < c < d1)})
    for k, m in enumerate(("red_hose", "yellow_hose", "black")):
        pts = []
        for a, b in zip(at, at[1:]):
            sag = .05 + .10 * min(1.0, 2.5 / max(.5, b - a))
            pts += [(a + (b - a) * t, y + .028 * k, z - sag * 4 * t * (1 - t)) for t in (0, .2, .4, .6, .8)]
        s.tube("LONG HOSE", m, [*pts, (d1, y + .028 * k, z)], .011, 6)


def over_axles(s, v, e0, r, ax, z, g, zw, yb, open_wheels=False, look="new", tail=True):
    """The bed over low axles, from ``e0`` to the rear edge ``r``: steel decks beside a well of width ``g`` for a digger's arm (0: closed), its floor at ``zw``;
    ``open_wheels`` = the tyres look through the deck."""
    w, R = v.wide / 2, v.tyre_r
    lane = v.inner_edge if hasattr(v, "inner_edge") else None
    y0 = g / 2 + .015 if g else 0.0
    gaps = [(max(e0, a - R - .075), min(r - .06, a + R + .075)) for a in ax] if open_wheels else []
    yin = min(yb + .125, w - .60) if lane is None else lane
    if g:
        s.box("WELL WALL", "body", (e0, r - .02), (g / 2, g / 2 + .018), (zw, z + .002), .003, 0, both=True)
        s.side_plate("WELL SLOPE", "body", [(e0, z - .01), (e0 + .55, zw), (e0 + .55, zw - .020), (e0, z - .035)], (-g / 2, g / 2), both=False)
        s.box("WELL FLOOR", "body", (e0 + .55, r - .02), (-g / 2, g / 2), (zw - .020, zw), .002, 0)
        for d in spots(e0 + .6, r, .9, .2) if s.near else ():
            s.box("WELL RING", "galv", (d - .04, d + .04), (g / 2 - .010, g / 2 + .001), (z - .13, z - .06), .003, both=True)
    if open_wheels:
        steel_deck(s, e0, r - .05, z, y0, yin) if g else s.box("STEEL DECK", "body", (e0, r - .05), (-yin, yin), (z - .016, z), .003, 0)
        cuts = [e0, *(x for a, b in gaps for x in (a, b)), r - .05]
        for a, b in zip(cuts[::2], cuts[1::2]):
            if b - a > .03:
                steel_deck(s, a, b, z, yin + .001, w - .086)
                edge(s, a, b, z, w, look, .15)
        for a, b in gaps:                                             # a rim round each opening
            s.box("WHEEL WELL RIM", "body", (a, b), (yin - .010, yin + .012), (z - .10, z + .010), .004, both=True)
    else:
        if g:
            steel_deck(s, e0, r - .05, z, y0, w - .086)
        else:
            s.box("STEEL DECK", "body", (e0, r - .05), (-w + .086, w - .086), (z - .016, z), .003, 0)
            for d in np.arange(e0 + .12, r - .12, .155) if s.near else ():
                s.box("GRIP STRIP", "galv", (d - .010, d + .010), (.10, w - .16), (z, z + .006), 0, 0, both=True)
        edge(s, e0, r - .05, z, w, look, .050)
    if tail:
        lo = z - .24
        if g:
            s.box("REAR BEAM", "body", (r - .10, r), (g / 2, w), (lo, z + .008), .012, both=True)
            s.box("REAR BEAM", "body", (r - .10, r), (-g / 2, g / 2), (lo, zw), .008)
        else:
            s.box("REAR BEAM", "body", (r - .10, r), (-w, w), (lo, z + .008), .012)


def boom_well(q) -> float:
    """How wide the well between the wheels is (REF-trailers.md): the further the wheels steer, the narrower."""
    far = q.one("steering") in ("lines", "bogie")
    return (.604, .754)[not far] if q.width < 2.65 else (.804, .954)[not far] if q.width < 2.90 else (.840, 1.104)[not far]


def lines_under(s, d0, d1, y, z, clip=.75):
    """Pipes along a beam: air and oil; close by their clips and couplings too. ``y`` = the beam's side they are on."""
    if not s.near or d1 - d0 < .6:
        return
    q = 1 if y > 0 else -1
    for k, (m, r) in enumerate((("steel", .013), ("steel", .013), ("black", .010), ("red_hose", .008), ("yellow_hose", .008))):
        s.tube("PIPE LINE", m, [(d0, y + q * .018, z - .036 * k), (d1, y + q * .018, z - .036 * k)], r, 8 if s.v.close else 5)
    for d in np.arange(d0 + .2, d1 - .1, clip) if s.v.close else ():
        s.box("PIPE CLIP", "black", (d - .018, d + .018), sorted((y + q * .002, y + q * .036)), (z - .165, z + .020), .004)
        s.tube("PIPE CLIP BOLT", "galv", [(d, y + q * .034, z + .008), (d, y + q * .046, z + .008)], .008, 6)


def bolts(s, places, y0, y1, r=.014, node="body"):
    """Bolt heads on a side: ``places`` = [(d, z)], from y0 out to y1; only close by."""
    for d, z in places if s.v.close else ():
        s.tube("BOLT HEAD", "galv", [(d, y0, z), (d, y1, z)], r, 6, node=node)
        s.tube("BOLT HEAD", "galv", [(d, -y0, z), (d, -y1, z)], r, 6, node=node)
