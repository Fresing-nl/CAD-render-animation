"""For pigs, sheep and cattle (task 0884e): aluminium walls with long openings, two to four decks, a ramp at the rear, a roof that lifts. On a level bed or stepped
down behind the neck. x = 0 the bed's front edge, z = 0 the bed (the low one)."""
from __future__ import annotations

import math

import numpy as np

from ..kit import rounded
from ..trailer_chassis._kit import Bench, Door
from ..trailer_frame import Body
from . import _closed as C

LIFTS = .35                              # metres the roof lifts for air and tall animals
POSES = {"tail": {"down": {"ramp": 1.0}}, "roof_up": {"up": {"roof_up": 1.0}}}
_LONG = lambda H: round(min(2.30, H - .28), 3)                          # noqa: E731 – the ramp


def _levels(v, H, up) -> list:
    """The decks' tops above the low bed, the lowest first."""
    n = int(v.decks)
    return [0.0] + [round((H - .10) * k / n, 3) for k in range(1, n)]


def make(v):
    s = Bench(v, zone=1)
    L, H, w = v.long, v.height, v.wide
    y, (e, up), decks = w / 2, C.step_of(v), _levels(v, v.height, 0)
    o = C.outline(v, L, H, .12)
    skin = "body" if v.skin == "painted" else "alu"
    # openings: rows of long slots, each deck its own; a field between two posts holds one
    n = max(4, round((L - .3) / 1.32))
    at = np.linspace(.12, L - .16, n + 1)
    rows = []
    for k, z in enumerate(decks):
        top = (decks[k + 1] if k + 1 < len(decks) else H - .10)
        high = top - z
        for q in ((.44, .66) if high < .85 else (.36, .56, .76)):
            rows.append((z + high * q, .058 if high < .85 else .072))
    holes = [rounded([(a + .11, z - h), (b - .11, z - h), (b - .11, z + h), (a + .11, z + h)], [h * .95] * 4, 4 if s.near else 1)
             for a, b in zip(at[:-1], at[1:]) for z, h in rows if z - h > (up if a < e + .02 else 0.0) + .16]
    s.side_plate("LIVESTOCK SIDE", skin, o, (y - .036, y - .008), holes=holes)
    if s.near:                                                         # each plank's edge stands proud
        for z in np.arange(.02, H - .16, .262):
            for a, b in ((.05, e), (e, L - .10)) if e else ((.05, L - .10),):
                if z > (up if a < e - .1 else 0.0) - .05 and all(abs(z - r) > h + .012 for r, h in rows):
                    s.box("PLANK EDGE", skin, (a, b), (y - .010, y - .003), (z - .008, z + .008), .002, both=True)
    for d in at:
        z = (up if d < e else 0.0) - .10
        s.box("SIDE POST", "alu", (d - .030, d + .030), (y - .058, y - .001), (z, H - .06), .006, both=True)
    if v.flaps == "yes":                                               # shutters slide before the openings in winter: half open
        for z, h in rows:
            s.box("SHUTTER", "alu", (e + .1 if z < up + .1 else .12, L - .2), (y - .046, y - .039), (z + h * .15, z + h * 1.25), .002, both=True)
    s.box("BOX FRONT", skin, (.004, .034), (-y + .03, y - .03), (up - .12, H - .04), .003)
    s.box("CORNER TRIM", "alu", (0, .085), (y - .085, y), (up - .12, H - .03), .035, v.pick(4, 3, 1), both=True)
    for (a, z), (b, _z) in (((0.03, up - .12), (e, 0)), ((e, -.12), (L - .09, 0))) if e else (((.03, -.12), (L - .09, 0)),):
        s.box("SIDE SILL", "alu", (a, b), (y - .034, y + .002), (z - .01, z + .11), .008, both=True)
    # the roof on its own rails: it lifts
    r, on = v.pick(4, 3, 1), "roof_up"
    s.box("ROOF RAIL", "alu", (.001, L - .012), (y - .080, y - .0005), (H - .11, H), .040, r, both=True, node=on)
    s.box("ROOF RAIL", "alu", (.0015, .085), (-y + .02, y - .02), (H - .11, H - .001), .040, r, node=on)
    s.box("ROOF RAIL", "alu", (L - .09, L - .013), (-y + .02, y - .02), (H - .11, H - .001), .020, r, node=on)
    s.box("BOX ROOF", "plate_white", (.04, L - .06), (-y + .04, y - .04), (H - .036, H - .010), 0, 0, node=on)
    for d in np.arange(1.0, L - .3, 1.0) if s.near else ():
        s.box("ROOF JOINT", "alu", (d - .020, d + .020), (-y + .07, y - .07), (H - .012, H - .004), .002, node=on)
    for d in (.16, L * .5, L - .20):
        s.box("ROOF RAM", "steel", (d - .020, d + .020), (y - .110, y - .070), (H - .62, H - .08), .004, both=True, node=on)
    s.m.doors["roof_up"] = Door((s.x(L / 2), 0.0, H), "slide", (0.0, 0.0, LIFTS))
    # inside: decks that hang in the posts, gates, straw
    q = y - .060
    for k, z in enumerate(decks):
        a = e + .02 if z < up - .3 else .05
        if k:
            s.box("DECK", "alu", (a, L - .16), (-q, q), (z - .050, z - .010), .003, 0)
            s.box("DECK RAIL", "alu", (a, L - .14), (q - .05, q + .012), (z - .085, z + .02), .005, both=True)
        s.box("STRAW", "headliner", (a + .02, L - .20), (-q + .03, q - .03), (z - (.010 if k else -.002), z + .012), 0, 0)
        top = decks[k + 1] if k + 1 < len(decks) else H
        for d in np.arange(L - 2.9, a + 1.0, -2.75):
            for h in np.linspace(z + .12, min(top - .16, z + 1.05), 5 if s.near else 2):
                s.box("GATE", "galv", (d - .014, d + .014), (-q + .02, q - .02), (h - .014, h + .014), 0, 0)
            for g in (-q + .03, 0, q - .03):
                s.box("GATE", "galv", (d - .018, d + .018), (g - .018, g + .018), (z + .02, min(top - .12, z + 1.10)), 0, 0)
    if e:
        s.box("STEP WALL", "alu", (e + .004, e + .024), (-q, q), (0, up), .002)
    # the rear: posts, a fixed gate at the top, the ramp
    long, p = _LONG(H), y - .075
    s.box("REAR POST", "alu", (L - .10, L), (y - .075, y), (-.12, H - .11), .012, r, both=True)
    s.box("REAR SILL", "alu", (L - .10, L - .004), (-p, p), (-.12, .012), .008)
    s.box("REAR TOP", "alu", (L - .060, L - .020), (-p, p), (long + .05, H - .115), .004)
    s.box("RAMP", skin, (L - .042, L - .004), (-p + .008, p - .008), (.026, .026 + long), .004, node="ramp", zone=2)
    for g in (-p + .06, 0, p - .06):
        s.box("RAMP RIB", "alu", (L - .008, L + .016), (g - .030, g + .030), (.03, .02 + long), .005, node="ramp")
    for z in np.arange(.16, long - .04, .20 if s.near else .7):        # treads on its inside
        s.box("RAMP TREAD", "alu", (L - .058, L - .040), (-p + .04, p - .04), (z - .012, z + .012), .002, 0, node="ramp")
    for k in (1, -1):                                                  # its side gates lie folded on it
        for z in (.10, long * .5, long - .08):
            s.box("RAMP GATE", "galv", (L - .080, L - .060), (min(k * (p - .55), k * (p - .06)), max(k * (p - .55), k * (p - .06))), (z - .014, z + .014), 0, 0, node="ramp")
        s.box("RAMP CATCH", "steel", (L - .02, L + .030), (k * (p - .03) - .035, k * (p - .03) + .035), (long - .16, long - .06), .006, node="ramp")
    s.tube("RAMP HINGE", "steel", [(L + .004, -p + .01, .008), (L + .004, p - .01, .008)], .018, 8)
    s.m.doors["ramp"] = Door((s.x(L + .004), 0.0, .008), "y", round(90 + math.degrees(math.asin(min(.95, (v.floor - .035) / (long + .02)))), 2))
    C.lamps(s, v, 1.10, .16, .14)
    C.buffers(s, L, w, -.12, .20)
    return C.ready(s, v, y, [(e, L, y, -.12, H), (0, e, y, up - .12, H)] if e else [(0, L, y, -.12, H)], POSES)


def _says(v):
    if int(v.decks) == 4 and v.height < 2.90:
        yield "Four decks need a body of 2.90 m at least: on a bed stepped down behind the neck", "body_decks", "body_height", "frame"


MODULE = Body(
    "livestock", "For livestock", make, weight=.8, asks=("long", "height", "wide", *C.STEP), needs=(("-deep", "This frame carries machines, not a livestock body"), ("-pulls", "A closed body cannot be pulled out"), ("-sunk", "This frame has two decks of its own"), ("floor", "This body needs a bed")),
    fields=(C.choice("decks", "Decks", ("3", "Three", 3), ("2", "Two", 2), ("4", "Four", 1)), C.choice("skin", "Walls", ("alu", "Bare aluminium", 2), ("painted", "Painted", 2)), C.choice("flaps", "Shutters", ("no", "No", 2), ("yes", "Half closed, for winter", 1))),
    states=(C.choice("tail", "Ramp", ("up", "Up", 6), ("down", "Down on the ground", 1)), C.choice("roof_up", "Lifting roof", ("down", "Down", 6), ("up", "Lifted", 1))), poses=POSES, says=_says,
    high=lambda v: v.height + (LIFTS if v.roof_up == "up" else 0), back=lambda v: round(math.sqrt(max(.1, (_LONG(v.height) + .02) ** 2 - v.floor ** 2)), 3) if v.tail == "down" else 0.0, height=(2.2, 3.10, .01, 2.95), dense=1.5, edge="box", mass=3.6,
    special=lambda v: v.tail == "down" or v.roof_up == "up", usual={**C.GUARDED}, moving={"ramp": "Ramp", "roof_up": "Roof that lifts"})
