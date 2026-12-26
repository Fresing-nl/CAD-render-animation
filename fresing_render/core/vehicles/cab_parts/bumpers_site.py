"""Bumpers of building-site cabs (task 0903b): ``MODULES`` for slots with the tag ``site``. Steel, folded and bolted, high off the ground at the wheels; the openings of the lamps and
the lower grille stay where the cab has them. Built after real ones (``tasks/0903/REF-parts.md``); the lines are ours."""
from __future__ import annotations

import numpy as np

from ..slots import Part
from ..truck_frame import Mount
from ._draw import FORE, Draw, bar, bars, blocks, colours, cross, inset, m3, plate_at, rbox, rect, revolve, rod, rounded, slab, smoothstep, soft, studs, sym, tube, upright

ASKS = ("outline", "bow", "lean", "holes")
FINISH = colours("grey", "body", "half", "black", "alu")
SEAM, SIDE = .716, .17                                                          # where the corner pieces start; how far the ends go back


def tones(v):
    """(the middle, the corners, the lower edge)."""
    return {"grey": ("grey", "grey", "black"), "body": ("body", "body", "black"), "half": ("body", "grey", "black"), "black": ("black", "black", "black"), "alu": ("alu", "grey", "black")}[v.colour]


def start(v):
    d = Draw(v)
    d.deepest = -SIDE
    return d, d.holes(.004)


def both(p):
    return [np.asarray(p, float) * [k, 1] for k in (1, -1)]


def bolts(d, places, over, r=.013, out=.0):
    if d.v.near:
        d.put(studs("BUMPER BOLT", "steel", [(k * a, b) for a, b in places for k in (1, -1)], r, .009 + out), over=over)


def eyes(d, b, over=None, a=.46, mat="black"):
    """Two tow eyes: a dark pocket with the pin across it."""
    for k in (1, -1):
        o = rounded(rect(k * a - .055, b - .045, k * a + .055, b + .045, 0), .02, 4)
        d.put(soft("TOW EYE", "steel", inset(o, .012) - inset(o, .001), .020, .03, .004), soft("TOW EYE POCKET", "dark", o, .008, .001, 0), rod("TOW EYE PIN", "steel", [(k * a, b - .05), (k * a, b + .05)], .014, .016), over=over)


def three(v):
    """Folded steel in three pieces: a flat middle with a fold along its lower half, two corner pieces bolted on beside the grille that lean back under the lamps."""
    d, open_ = start(v)
    mid, end, low = tones(v)
    f = d.b0 + .33                                                             # the fold
    over = lambda a, b: -.085 * np.clip((f - .10 - b) / .24, 0, 1) - .040 * np.clip((b - f - .16) / .30, 0, 1) - .022 * smoothstep((np.abs(a) - SEAM + .004) / .008)            # noqa: E731
    d.put(soft("BUMPER", mid, (d.region(open_) ^ slab(d.b0 + .06, 9)) ^ upright(-1, SEAM - .003), .018, SIDE, .007), over=over)
    d.put(soft("BUMPER END", end, (d.region(open_) ^ slab(d.b0 + .06, 9)) ^ upright(SEAM + .003, 3), .004, SIDE, .009), over=over)
    d.put(soft("BUMPER EDGE", low, d.region() ^ slab(-9, d.b0 + .055), .004, SIDE, .006), over=over)
    bolts(d, [(SEAM - .035, f - .22), (SEAM - .035, f - .10), (SEAM + .035, f - .22), (SEAM + .035, f - .10)], over)
    d.put(soft("BUMPER RIB", mid, sym([(0, f - .115), (.40, f - .115), (.42, f - .095), (0, f - .095)]), .016, .014, .004), over=over)
    eyes(d, f - .185, over)
    plate_at(d, 0, f - .010, .006, over)
    return d.done()


def short(v):
    """Short, for free wheels: the corners are cut away under the lamps and only a black flap stands there, so the wheel climbs a kerb without touching steel."""
    d, open_ = start(v)
    mid, end, low = tones(v)
    f, foot = d.b0 + .30, d.b0 + .05
    cutaway = m3.CrossSection([p[::k] for p, k in zip(both([(.80, d.b0 - .1), (1.5, d.b0 - .1), (1.5, d.b0 + .245), (1.04, d.b0 + .185), (.90, d.b0 + .12)]), (1, -1))])
    shell = d.region(open_) - cutaway
    over = lambda a, b: -.11 * np.clip((f - .07 - b) / .22, 0, 1) - .035 * np.clip((b - f - .18) / .30, 0, 1)                    # noqa: E731
    d.put(soft("BUMPER", mid, shell ^ slab(foot, 9), .010, SIDE, .010), over=over)
    d.put(soft("BUMPER FLAP", "black", (cutaway ^ d.region()) ^ slab(d.b0 + .004, 9), -.075, .10, .006), over=over)
    skid = sym(rounded([(0, d.b0 + .002), (.66, d.b0 + .002), (.74, d.b0 + .13), (.70, d.b0 + .16), (0, d.b0 + .16)], [0, .02, .02, .02, 0], 4))
    d.put(soft("BUMPER EDGE", low, (d.region() - cutaway) ^ slab(-9, foot - .004), .004, SIDE, .006), over=over)
    d.put(soft("SKID PLATE", "alu", skid, .020, .02, .005), over=over)
    bolts(d, [(.10, d.b0 + .035), (.36, d.b0 + .035), (.62, d.b0 + .035), (.36, d.b0 + .13), (.62, d.b0 + .13)], lambda a, b: over(a, b) + .02)
    d.put(soft("BUMPER END", end, rounded(rect(.765, f + .075, d.a1 - .02, f + .095, 0), .008, 3), .018, .02, .005), soft("BUMPER END", end, rounded(rect(.765, f + .075, d.a1 - .02, f + .095, 0) * [-1, 1], .008, 3)[::-1], .018, .02, .005), over=over)
    plate_at(d, 0, f - .035, .010, over)
    return d.done()


def beam(v):
    """With a tow beam: a square steel beam on two brackets before the bumper, a jaw with its pin in the middle, for pulling and pushing."""
    d, open_ = start(v)
    mid, end, low = tones(v)
    z = d.b0 + .175
    over = lambda a, b: -.075 * smoothstep((z + .13 - b) / .05) * smoothstep((.98 - np.abs(a)) / .06) - .035 * np.clip((b - z - .30) / .30, 0, 1)      # noqa: E731
    d.put(soft("BUMPER", mid, d.region(open_) ^ slab(d.b0 + .03, 9), .006, SIDE, .010), over=over)
    d.put(soft("BUMPER EDGE", low, d.region() ^ slab(-9, d.b0 + .026), .002, SIDE, .005), over=over)
    s, h = .055, .060
    sec = [(-s, -h + .012), (-s + .012, -h), (s - .012, -h), (s, -h + .012), (s, h - .012), (s - .012, h), (-s + .012, h), (-s, h - .012)]
    x = .055
    d.put(bar("TOW BEAM", "steel" if v.colour != "black" else "black", [(x, a, z) for a in np.linspace(-.90, .90, 3)], sec, FORE))
    for k in (1, -1):
        d.put(rbox("TOW BEAM END", "black", (.125, .014, .135), (x, k * .905, z), .004, 1), *blocks("TOW BEAM BRACKET", "black", [(k * .40, z)], (.10, .10, .165), -.03, .006))
        d.put(soft("TOW BEAM STRIPE", "reflex_amber", rounded(rect(k * .70 - .10, z - .025, k * .70 + .10, z + .025, 0), .004, 2), x + s + .002, .002, 0))
    p = d.at(0, z)
    d.free(rbox("TOW JAW", "black", (.13, .20, .020), p + [.105, 0, .052], .008, 2), rbox("TOW JAW", "black", (.13, .20, .020), p + [.105, 0, -.052], .008, 2), rbox("TOW JAW", "black", (.012, .22, .15), p + [.056, 0, 0], .003, 1),
           revolve("TOW JAW PIN", "steel", [(0, .095), (.018, .095), (.018, .074), (.014, .072), (.014, -.085), (0, -.085)], 14, "z").moved(t=p + [.125, 0, 0]))
    if v.near:
        d.free(tube("TOW JAW PIN", "steel", [p + [.125, .0, .095], p + [.125, .03, .125], p + [.125, .06, .095], p + [.125, .075, .075]], .005, 6, spline=3))
    plate_at(d, 0, z + .170, .006, over)
    return d.done()


def plough(v):
    """With a plate for a snow plough: the sloping steel plate with its two rows of slots, claws and lock pins stands on brackets before the middle; hoses' couplings beside it."""
    d, open_ = start(v)
    mid, end, low = tones(v)
    over = lambda a, b: -.085 * smoothstep((.62 - np.abs(a)) / .05) * smoothstep((d.b0 + .50 - b) / .04) - .035 * np.clip((b - d.b0 - .5) / .30, 0, 1)       # noqa: E731
    d.put(soft("BUMPER", mid, (d.region(open_) ^ slab(d.b0 + .05, 9)), .006, SIDE, .010), over=over)
    d.put(soft("BUMPER EDGE", low, d.region() ^ slab(-9, d.b0 + .045), .002, SIDE, .006), over=over)
    z0, z1, w = d.b0 + .002, d.b0 + .455, .53
    face = sym(rounded([(0, z0), (w - .10, z0), (w, z0 + .10), (w, z1 - .05), (w - .05, z1), (0, z1)], [0, .015, .015, .015, .015, 0], 4))
    slots = [rounded(rect(a - .013, b - .035, a + .013, b + .035, 0), .0125, 4) for b in (z0 + .11, z1 - .11) for a in (-.42, -.30, .30, .42)] + [rounded(rect(k * .13 - .07, (z0 + z1) / 2 - .10, k * .13 + .07, (z0 + z1) / 2 + .10, 0), .03, 4) for k in (1, -1)]
    x = d.at(0, (z0 + z1) / 2)[0] + .055
    plate_ = [p.moved(t=(x, 0, 0)) for p in soft("PLOUGH PLATE", "orange_plate" if v.colour != "black" else "black", cross(face) - m3.CrossSection([np.asarray(q, float) for q in slots]), .0, .026, .004)]
    d.free(plate_, [rbox("PLOUGH BRACKET", "black", (.15, .022, .36), (x - .095, k * a, (z0 + z1) / 2), .004, 1) for k in (1, -1) for a in (.24, .46)])
    for k in (1, -1):
        d.free(rbox("PLOUGH CLAW", "steel", (.070, .050, .040), (x + .030, k * .37, z1 - .030), .008, 2), rbox("PLOUGH CLAW", "steel", (.022, .050, .070), (x + .055, k * .37, z1 - .005), .007, 2),
               revolve("PLOUGH PIN", "steel", [(0, .030), (.020, .030), (.024, .024), (.024, 0)], 14, "x").moved(t=(x, k * .37, z0 + .055)))
        d.put(soft("HOSE PANEL", "black", rounded(rect(k * .645 - .035, d.b0 + .10, k * .645 + .035, d.b0 + .30, 0), .008, 3), .018, .02, .003), over=over)
        if v.near:
            c = d.at(k * .645, d.b0 + .20, .018, over)
            d.free([revolve("HOSE COUPLING", m, [(0, .045), (.013, .045), (.015, .038), (.015, .012), (.020, .010), (.020, 0)], 10, "x").moved(t=c + [0, 0, q]) for q, m in ((.06, "red_hose"), (0, "steel"), (-.06, "steel"))])
    plate_at(d, 0, None, .012)
    return d.done()


def step(v):
    """With a step across the front: a tread of open grating stands before the bumper, a second foothold is cut into it, so the screen can be cleaned from there."""
    d, open_ = start(v)
    mid, end, low = tones(v)
    t = d.b0 + .13
    hole = rounded(rect(-.30, t + .10, .30, t + .175, 0), .03, 5)
    foot = [rounded(rect(k * .47 - .11, t + .085, k * .47 + .11, t + .205, 0), .025, 5) for k in (1, -1)]
    over = lambda a, b: -.045 * np.clip((b - t - .30) / .30, 0, 1) - .06 * smoothstep((t + .05 - b) / .05)                      # noqa: E731
    cut = open_ + m3.CrossSection([np.asarray(q, float) for q in foot])
    d.put(soft("BUMPER", mid, d.region(cut) ^ slab(d.b0 + .05, 9), .006, SIDE, .010), over=over)
    d.put(soft("BUMPER EDGE", low, d.region() ^ slab(-9, d.b0 + .045), .002, SIDE, .006), over=over)
    from ._draw import cup
    for q in foot:
        d.put(cup("BUMPER FOOTHOLD", "black", q, .11, .006, "dark", .008), over=over)
        a = q.mean(0)[0]
        d.put(blocks("BUMPER FOOTHOLD", "alu", [(a, t + .093)], (.095, .205, .012), -.055, .002), over=over)
    x, w = .070, .92
    rail = [(-.008, -.030), (.008, -.030), (.008, .024), (-.008, .024)]
    for o in (.012, .135):
        d.put(bar("BUMPER STEP", "steel", [(o, a, t) for a in (-w, 0, w)], rail, FORE))
    n = 41 if v.close else 21 if v.near else 2
    d.put(blocks("BUMPER STEP", "steel", [(a, t + .010) for a in np.linspace(-w + .005, w - .005, n)], (.125, .006 if v.near else .012, .020), x, 0, 0))
    if v.near:
        d.put([bar("BUMPER STEP", "steel", [(o, a, t + .014) for a in (-w, 0, w)], [(-.002, -.006), (.002, -.006), (.002, .006), (-.002, .006)], FORE) for o in (.050, .095)])
    d.put([blocks("BUMPER STEP STAY", "black", [(k * .62, t - .035)], (.13, .016, .07), .06, .003) for k in (1, -1)])
    plate_at(d, 0, t + .20 if d.b0 + .33 < t + .27 else None, .006, over)
    return d.done()


def mount(x, z=.05):
    return lambda v: {"bumper": Mount((x, 0.0, z), FORE, 1.05, .32)}


SITE = dict(slot="bumper", asks=ASKS, fits=("truck", "site"), wide=(2.2, 2.6), high=(.7, .95), fields=(FINISH,), gives=("towing_eye",))
MODULES = (
    Part("steel_three", "Steel, in three pieces", three, **SITE, weight=3, ahead=lambda v: .02, mounts=mount(.01)),
    Part("steel_short", "Short, wheels free", short, **SITE, weight=2, ahead=lambda v: .02, mounts=mount(.02), mass=-.02),
    Part("tow_beam", "With tow beam", beam, **SITE, weight=1, ahead=lambda v: .18, mounts=mount(.18, .12), mass=.09),
    Part("plough_plate", "With plate for a snow plough", plough, **SITE, weight=.4, ahead=lambda v: .13, mounts=lambda v: {"bumper": None}, mass=.12),
    Part("front_step", "With step", step, **SITE, weight=1.5, ahead=lambda v: .15, mounts=mount(.15, .12), mass=.03),
)
