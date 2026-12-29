"""The rail grinder (task 0907b): a long machine with a cab at both ends; between its bogies two frames on small wheels, each with six stones over each rail, that come down on the rails; hoses
that draw the dust into the filter house. x = 0 the body's middle, z from the rail.

What moves: ``grind_1``, ``grind_2`` (a frame comes down), on each ``stones_1``, ``stones_2`` (the motors with their stones, pressed on) · the sparks are there only at work.
How: ``core/track_work.py``."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M, words
from ... import track_work as W
from ..kit import SIDE, cross, prism, rbox, rect, rounded, solid, tube
from ..train_frame import Body, Field, Option
from ._kit import sized
from ._look import LIMITS, drawn
from ._works import RAIL_Y, Works
from .cab_works import ROOF_MAT, ROOFS, roof_sheet, section
from .work_tamper import COLOUR, COLOURS, hatch

UP = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
PATTERN = {"dark": "gloss", "orange": "orange_plate", "grey": "bogiegrey", "red": "tap_red"}
TILT = (-22, 14, -8, 20, 4, -15)                # degrees each stone leans: together they give the rail's head its round


@drawn
def grinder(v):
    s = Works(v, LIMITS["body"], 1, drop=("BOLT", "GREASE", "STICKER", "HOSE END", "PIN HEAD"))
    L, w, f, h = v.length / 2, v.wide / 2, v.floor, v.high
    now, unit = W.GRINDER.pose(v.pose), COLOUR[v.units]
    b0, b1 = v.rear_x + 1.85, v.front_x - 1.85
    s.boxes.append(((2 * L, 2 * w, h - f + .1), (0, 0, (h + f) / 2)))
    house(s, v, L, w, f, h, b0, b1)
    m = (b0 + b1) / 2
    long_ = (b1 - b0) / 2 - .30
    for i, x in ((1, m + long_ / 2 + .10), (2, m - long_ / 2 - .10)):
        frame(s, v, i, x, long_ / 2, f, unit, now)
    return s.ready()


def house(s, v, L, w, f, h, b0, b1):
    top, belt = f + .42, f + .92
    r = v.pick(5, 2, 1)
    bay = rounded([(b0, 0), (b1, 0), (b1, top - .22), (b1 - .26, top), (b0 + .26, top), (b0, top - .22)], [0, 0, .05, .05, .05, .05], r)
    pane = lambda a, b: rounded([(a, belt), (b, belt), (b, h - .53), (a, h - .53)], .055, r)                          # noqa: E731
    rows = [(L - .35 - 1.15 * (k + 1), L - .45 - 1.15 * k) for k in range(2)] if v.windows == "yes" else []
    panes = [pane(a, b) for a, b in rows]
    s.shell("BODY SHELL", section(2 * w, f, h, n=v.pick(4, 2, 1)), -L, L, holes=[(0, o) for o in panes], low=[(0, bay)], lining="panel_grey",
            lines=[((x, 0), (x, h - .42)) for x in (b1 + .05, b0 - .05, 0.0)])
    for o in panes:
        s.glass("BODY", o, w)
    roof_sheet(s, 2 * w, f, h, -L, L, ROOF_MAT[v.roof])
    # ---- slanting fields in a second colour along the side, cut out where doors and grilles are not hurt by them
    if v.pattern != "none":
        mat = PATTERN[v.pattern]
        c = M.m3.CrossSection()
        hi, lo = h - .44, f + .50
        n = max(3, round(2 * L / 2.6))
        g = 2 * L / n
        for i in range(n):
            x = -L + i * g
            c = c + cross([(x + .25, lo), (x + g * .80, lo), (x + g * .80 + .55, hi), (x + .80, hi)])
        c = c ^ cross(rect(-L + .05, lo, L - .05, hi, 0))
        for o in panes:
            c = c - cross(np.asarray(M.grown(o, .05)))
        for a, b in ((w, w + .0012 if v.near else w + .003), (-w - (.0012 if v.near else .003), -w)):
            s.put(solid("BODY FIELD", mat, prism(c, SIDE, a, b), 30))
    # ---- filter house over the stones: grilles, doors, the pipe on the roof
    k = max(2, round((b1 - b0) / 1.55))
    e = np.linspace(b0 + .3, b1 - .3, k + 1)
    for i, (a, b) in enumerate(zip(e[:-1], e[1:])):
        if i % 3 == 1:
            s.grille((a + .16, belt + .02, b - .16, h - .60), w + .003)
        elif i % 3 == 2:
            s.louvre(a + .14, b - .14, belt + .02, h - .60, w + .001, pitch=.055, mat="body" if v.pattern == "none" else PATTERN[v.pattern])
        else:
            hatch(s, v, a + .10, b - .10, f + .52, h - .56, w)
    # ---- the ends of the house: engine room behind, tank and store in front
    x0, x1 = -L + .25, b0 - .15
    s.louvre(x0 + .1, x0 + 1.3, f + .10, f + .43, w + .001, pitch=.05)
    if x1 - x0 > 2.5:
        hatch(s, v, x0 + 1.45, x1 - .1, f + .06, f + .45, w)
        s.louvre(x0 + .1, x1 - .1, belt + .04, h - .60, w + .001, pitch=.05, mat="body" if v.pattern == "none" else PATTERN[v.pattern])
    a, b = b1 + .15, L - .25
    if b - a > 2.0:
        hatch(s, v, a + .1, a + .95, f + .06, f + .45, w)
        s.logo += [(q, a + 1.45, f + .22, .8, .32, w + .001) for q in (1, -1)]
    if not v.near:
        return
    for x in (b0 + .8, b1 - .8):                                       # fans that blow the clean air out over the roof
        s.put(M.turned("ROOF FAN", ROOF_MAT[v.roof], [(.62, 0), (.62, .16), (.58, .19), (.54, .19), (.54, .02), (.60, 0)][::-1], v.pick(40, 20, 8)).moved(UP, (x, 0, h - .03)), M.turned("ROOF FAN GRILLE", "black", [(0, .150), (.545, .150), (.545, .158), (0, .158)][::-1], v.pick(40, 20, 8)).moved(UP, (x, 0, h - .03)))
        s.put([tube("ROOF FAN BAR", "galv", [(x + .54 * np.cos(q), .54 * np.sin(q), h + .165), (x - .54 * np.cos(q), -.54 * np.sin(q), h + .165)], .006, 5) for q in np.arange(6) * np.pi / 6])
    for x0, x1 in ((b0 + 1.9, (b0 + b1) / 2 - .3), ((b0 + b1) / 2 + .3, b1 - 1.9)):
        s.box("ROOF HATCH", ROOF_MAT[v.roof], (x0, x1), (-.60, .60), (h - .03, h + .05), .02, 1)
    s.put(M.turned("EXHAUST", "castiron", [(0, 0), (.09, 0), (.09, .24), (.078, .25), (.07, .24), (.07, .05), (0, .05)][::-1], v.pick(24, 12, 6)).moved(UP, (-L + .9, .55, h - .06)))
    # ---- inside, seen through the bay: the floor, the big dust duct, cross beams; the main beams rise over the stones
    s.box("BODY FLOOR", "castiron", (-L + .01, b0 - .02), (-w + .06, w - .06), (f - .05, f), 0, 0)
    s.box("BODY FLOOR", "castiron", (b1 + .02, L - .01), (-w + .06, w - .06), (f - .05, f), 0, 0)
    for x in (b0 - .03, b1 + .03):
        s.box("BAY END", "castiron", (x - .02, x + .02), (-w + .06, w - .06), (.95, top), 0, 0)
    y = 1.12
    lo, hi = 1.0, f - .04
    s.slab("MAIN BEAM", "chassis", [(-L, lo), (b0 - .1, lo), (b0 + .30, top - .08), (b1 - .30, top - .08), (b1 + .1, lo), (L, lo), (L, hi), (b1 + .3, hi), (b1 - .15, top + .20), (b0 + .15, top + .20), (b0 - .3, hi), (-L, hi)], SIDE, y - .05, y + .05, 0, both=True)
    s.box("BAY CEILING", "dark", (b0, b1), (-w + .07, w - .07), (top + .10, top + .12), 0, 0)
    s.put(tube("DUST DUCT", "galv", [(b0 + .2, 0, top - .16), (b1 - .2, 0, top - .16)], .20, v.pick(28, 14, 6)))
    s.put([tube("DUST DUCT RING", "galv", [(x - .02, 0, top - .16), (x + .02, 0, top - .16)], .215, v.pick(28, 14, 6)) for x in np.arange(b0 + .9, b1 - .5, 1.3)])
    for q in (1, -1):
        s.put(words.strip("number", .13, 1.4, (q * -(L - 1.2), q * (w + .002), f + .30), (0, q, 0), name="SIDE NUMBER", lift=.002))
        s.striped(rect(b0 + .30, top + .004, b1 - .30, top + .062, 0), SIDE, q * (w + .0006), .10)
    s.sign("warn", .13, b1 + .22, f + .12, w)
    s.sign("warn", .13, b0 - .22, f + .12, w)


def frame(s, v, i, x, half, f, unit, now):
    """One frame: a beam beside each rail between two pairs of small wheels, six motors that lean a little, each with its stone; plates that keep the sparks in."""
    G = W.GRINDER
    d = G.down
    with s.move(f"grind_{i}", (x, 0, d), "slide", (0, 0, -d), now["frames"]):
        for e in (1, -1):
            s.small_wheels(x + e * (half - .20), .17, z=d, mat="castiron")
            s.box("GRINDER CROSS", "bogiegrey", (x + e * (half - .20) - .06, x + e * (half - .20) + .06), (-1.0, 1.0), (d + .44, d + .56), .01, 1)
            if v.near:
                s.both(M.slab("GRINDER HORN", "bogiegrey", rounded([(x + e * (half - .20) - .10, d + .10), (x + e * (half - .20) + .10, d + .10), (x + e * (half - .20) + .12, d + .50), (x + e * (half - .20) - .12, d + .50)], .03, 2), SIDE, .60, .64, 0))
        s.box("GRINDER BEAM", "bogiegrey", (x - half + .05, x + half - .05), (.95, 1.03), (d + .42, d + .56), .008, 1, both=True)
        s.box("GRINDER BEAM", "bogiegrey", (x - half + .05, x + half - .05), (.44, .52), (d + .42, d + .56), .008, 1, both=True)
        if v.near:
            for e in (1, -1):                                          # sheets at both ends, a strip along the outside: sparks stay under the machine
                s.box("SPARK SHEET", "scuffed", tuple(sorted((x + e * half, x + e * (half + .006)))), (.42, 1.06), (d + .02, d + .46), 0, 0, both=True)
            s.box("SPARK SHEET", "scuffed", (x - half, x + half), (1.055, 1.063), (d + .06, d + .30), 0, 0, both=True)
            s.box("SPARK CURTAIN", "rubber", (x - half, x + half), (1.064, 1.070), (d - .02, d + .10), 0, 0, both=True)
            for q in np.linspace(x - half + .15, x + half - .15, 7):
                s.both(rbox("SPARK SHEET RIB", "scuffed", (.03, .012, .26), (q, 1.067, d + .18), 0, 0))
        n = 6 if v.near else 3
        step = (2 * half - .90) / (n - 1)
        with s.move(f"stones_{i}", (x, 0, d), "slide", (0, 0, -G.press), now["stones"]):
            for j in range(n):
                xx = x - half + .45 + j * step
                for k in (1, -1):
                    q = np.radians(TILT[j % 6]) * k * .8
                    R = np.array([[1, 0, 0], [0, np.cos(q), -np.sin(q)], [0, np.sin(q), np.cos(q)]])
                    s.put([p.moved(R, (xx, k * RAIL_Y, d + G.press - .002)) for p in motor(v, unit, j)])
        if v.near:
            for j in range(n):                                          # the arm each motor hangs in, and its hoses
                xx = x - half + .45 + j * step
                for k in (1, -1):
                    s.put(rbox("PRESS ARM", "bogiegrey", (.09, .50, .05), (xx, k * .74, d + .585), .006, 1), M.hose([(xx - .04, k * (RAIL_Y + .13), d + .72), (xx - .10, k * (RAIL_Y + .20), d + .78), (xx - .24, k * .98, d + .72), (xx - .30, k * .99, d + .55)], .015, ends=v.close))
    down = d * now["frames"]
    if v.near:                                                          # four thick ribbed hoses up to the duct; lifting rams
        for e in (-.55, .55):
            for k in (1, -1):
                P = M.through(np.array([(x + e * half, k * .22, d + .40 - down), (x + e * half, k * .26, d + .62 - down), (x + e * half + .10, k * .24, f + .02), (x + e * half + .14, k * .12, f + .20)]), .02)
                s.put(ribbed_hose(v, P, .085))
        for e in (-1, 1):
            s.both(M.ram("FRAME RAM", (x + e * (half - .45), .30, d + .56 - down), (x + e * (half - .45), .30, f + .34), .055, .45))
    if v.pose == "work" and v.sparks == "yes" and now["sparks"]:
        s.put(sparks(v, x - half + .3, x + half + .4, i))


def ribbed_hose(v, P, r):
    """A suction hose: rings along a line."""
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    n = int(d[-1] / v.pick(.024, .08, .2)) * 2 + 1
    Q = np.stack([np.interp(np.linspace(0, d[-1], n), d, P[:, k]) for k in range(3)], 1)
    return tube("SUCTION HOSE", "hose", Q, np.where(np.arange(n) % 2, r, r * .86), v.pick(14, 7, 5), spline=0)


def motor(v, unit, j):
    """A motor on its stone, upright, the stone's lower face at 0."""
    n = v.pick(26, 14, 7)
    P = [M.turned("STONE", "castiron", [(.055, 0), (.125, 0), (.128, .008), (.128, .062), (.055, .062)][::-1], n).moved(UP), M.turned("STONE CUP", "scuffed", [(0, .062), (.135, .062), (.135, .085), (.05, .105), (0, .105)][::-1], n).moved(UP),
         M.turned("GRIND MOTOR", unit, [(0, .20), (.130, .20), (.145, .22), (.145, .70), (.125, .76), (0, .76)][::-1], n).moved(UP)]
    if v.near:
        P += [tube("MOTOR SHAFT", "steel", [(0, 0, .10), (0, 0, .21)], .038, n), rbox("MOTOR PLATE", unit, (.34, .42, .03), (0, 0, .215), .006, 1), rbox("MOTOR BOX", "blackpaint", (.10, .06, .10), (0, .165 if j % 2 else -.165, .60), .008, 1),
              M.turned("MOTOR CAP", "blackpaint", [(0, .76), (.108, .76), (.112, .79), (.08, .82), (0, .82)][::-1], n).moved(UP)]
        if v.close:
            P += [M.turned("MOTOR FIN", unit, [(.143, z), (.155, z + .003), (.155, z + .009), (.143, z + .012)][::-1], n).moved(UP) for z in np.arange(.27, .68, .05)]
    return P


def sparks(v, x0, x1, seed):
    """Glowing streaks along both rails: they fly backwards, low over the rail, and spread."""
    if not v.near:
        return [rbox("SPARKS", "sparks", (x1 - x0, .10, .03), ((x0 + x1) / 2, k * RAIL_Y, .03), 0, 0) for k in (1, -1)]
    g = np.random.default_rng(seed + 40)
    n = v.pick(700, 200, 20)
    out = []
    for k in (1, -1):
        a = np.stack([g.uniform(x0, x1, n), k * RAIL_Y + g.normal(0, .05, n), .012 + g.exponential(.025, n)], 1)
        far = np.stack([-g.gamma(2.0, .16, n), g.normal(0, .16, n), g.normal(.02, .07, n)], 1)
        a += far * g.uniform(0, 1.2, n)[:, None]
        a[:, 2] = np.clip(a[:, 2], -.12, .30)
        t = far / np.linalg.norm(far, axis=1)[:, None] * g.uniform(.03, .15, n)[:, None]
        w = g.uniform(.0009, .0022, n)[:, None]
        e1 = np.cross(t, [0, 0, 1.0])
        e1 /= np.maximum(np.linalg.norm(e1, axis=1), 1e-9)[:, None]
        e2 = np.cross(t, e1)
        e2 /= np.maximum(np.linalg.norm(e2, axis=1), 1e-9)[:, None]
        V = np.stack([a + e1 * w, a - e1 * w * .5 + e2 * w, a - e1 * w * .5 - e2 * w, a + t], 1).reshape(-1, 3)
        T = (np.array([[0, 1, 3], [1, 2, 3], [2, 0, 3], [0, 2, 1]])[None] + 4 * np.arange(n)[:, None, None]).reshape(-1, 3)
        q = M.part("SPARKS", "sparks", V, T, 10)
        q.even = True
        out.append(q)
    return out


FIELDS = (
    Field("pose", "Its stones", (Option("travel", "Up, for travelling", 5), Option("work", "Down on the rails", 1)), True), Field("sparks", "Sparks at work", (Option("yes", "Yes"), Option("no", "No")), True),
    Field("pattern", "Fields along the side", (Option("dark", "Dark", 4), Option("orange", "Orange", 2), Option("red", "Red", 2), Option("grey", "Grey", 2), Option("none", "None", 2)), True),
    Field("units", "Colour of the stones' motors", tuple(Option(*o) for o in COLOURS), False), Field("windows", "Windows behind the front cab", (Option("yes", "Yes"), Option("no", "No")), True), Field("roof", "Roof colour", tuple(Option(*q) for q in ROOFS), False))
MOVING = {f"{a}_{i}": f"{b}, {c}" for i, c in ((1, "front"), (2, "rear")) for a, b in (("grind", "Frame with stones"), ("stones", "Stones, pressed on"))}
ASKS = ("length", "wide", "floor", "high", "front_x", "rear_x")
MODULES = (
    Body("grinder", "Rail grinder", grinder, version=1, weight=3, kinds=("rail_work",), length=(20.0, 32.0, .1, 26.1), over=4.4, says=("number", "mark"), mass=lambda v: 2.0 * v.length, moving=MOVING, zone=1,
         above=lambda v: 0.16, usual={"gear": "works", "head": "crew", "tail": "crew", "head_front": "raked", "tail_front": "raked", "body_across": 2.90, "body_bed": 1.24, "body_top": 3.80}, waist=lambda v: v.bed + .76,
         **{**sized(ASKS, across=(2.6, 3.1), bed=(1.15, 1.4), top=(3.5, 4.2), fields=FIELDS), "close": True}),
)
