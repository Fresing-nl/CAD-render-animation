"""The tamper (task 0907b): a long house on two bogies; under it a frame of its own with rollers that take hold of the rails and, over each rail, a block of tines that dives into the
ballast between the sleepers. The machine rolls on, that frame steps from sleeper to sleeper. x = 0 the body's middle, z from the rail.

What moves: ``frame`` (slides ``STEP`` metres to the front under the machine) · on it ``lift`` (the rollers, down to the rail), ``tines`` (both blocks, ``DIVE`` down) · on those
``close_1`` … (front arms of a sleeper) and ``shut_1`` … (rear arms): they press the stones under the sleeper · ``frame_wheels``. How they move together: ``core/track_work.py``."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M, words
from ... import track_work as W
from ..kit import FRONT, SIDE, TOP, cross, prism, rbox, rect, revolve, rounded, solid, tube
from ..train_frame import Body, Field, Option
from ._kit import sized
from ._look import LIMITS, drawn
from ._works import RAIL_MAT, RAIL_Y, Works, cable_chain
from .cab_works import ROOF_MAT, ROOFS, SKIRT, roof_sheet, section

COLOURS = (("orange", "Orange"), ("red", "Red"), ("green", "Green"), ("grey", "Grey"), ("body", "As the body"))
COLOUR = {"orange": "orange_plate", "red": "tap_red", "green": "mark_green", "grey": "bogiegrey", "body": "body"}
AHEAD = 2.05                                    # from the tines' middle to the rollers that hold the rail
BEHIND = 1.62                                   # … back to the frame's own wheels


def places(v):
    """Where things are along the body: the tines' middle (the frame at the back of its way), the bay, the work cab, the open middle."""
    back = v.rear_x + 1.625 + .10
    t = back + .34 + BEHIND
    a, b = back + .02, t + AHEAD + W.TAMPER.step + .78
    return {"tines": t, "bay": (a, b), "cab": (b + .06, b + 2.35), "open": (b + 2.45, min(b + 6.3, v.length / 2 - 4.2)), "end": v.length / 2}


@drawn
def tamper(v):
    s = Works(v, LIMITS["body"], 1, drop=("BOLT", "GREASE", "STICKER", "HOSE END", "PIN HEAD"))
    q, L, w, f, h = places(v), v.length / 2, v.wide / 2, v.floor, v.high
    unit = COLOUR[v.units]
    s.boxes.append(((2 * L, 2 * w, h - f + .1), (0, 0, (h + f) / 2)))
    house(s, v, q, L, w, f, h)
    frame(s, v, q, L, w, f, h)
    now = W.TAMPER.pose(v.pose)
    t = q["tines"]
    with s.move("frame", (t, 0, 0), "slide", (W.TAMPER.step, 0, 0), now["frame"]):
        satellite(s, v, t, unit)
        with s.move("lift", (t + AHEAD, 0, .4), "slide", (0, 0, -W.TAMPER.grip), now["lift"]):
            rollers(s, v, t + AHEAD)
        with s.move("tines", (t, 0, 1.2), "slide", (0, 0, -W.TAMPER.dive), now["tines"]):
            block(s, v, t, unit, now)
    return s.ready()


def house(s, v, q, L, w, f, h):
    (b0, b1), (c0, c1), (o0, o1) = q["bay"], q["cab"], q["open"]
    top = f + 1.40
    bay = rounded([(b0, 0), (b1, 0), (b1, top), (b0, top)], [0, 0, .16, .16], v.pick(6, 3, 1))
    belt = f + .92
    r = v.pick(5, 2, 1)
    win = lambda a, b, lo=belt, hi=h - .53: rounded([(a, lo), (b, lo), (b, hi), (a, hi)], .055, r)                  # noqa: E731
    panes = [win(c0 + .16, c0 + 1.30, f + .62), win(c0 + 1.42, c1 - .14)]
    if L + b0 > 2.6:
        panes.append(win(b0 - 1.55, b0 - .50))
    gaps = []
    if v.middle == "open" and o1 - o0 > 1.5:
        n = max(1, round((o1 - o0) / 1.35))
        e = np.linspace(o0, o1, n + 1)
        gaps = [rounded([(a + .05, f + 1.00), (b - .05, f + 1.00), (b - .05, h - .47), (a + .05, h - .47)], .03, r) for a, b in zip(e[:-1], e[1:])]
    lines = [((x, 0), (x, h - .42)) for x in (b1 + .03, c1 + .05, o1 + .05)] + [((b0 - .03, 0), (b0 - .03, h - .42))]
    s.shell("BODY SHELL", section(2 * w, f, h, n=v.pick(4, 2, 1)), -L, L, holes=[(0, o) for o in panes], low=[(0, bay)] + [(0, o) for o in gaps], lines=lines)
    for o in panes:
        s.glass("BODY", o, w)
    roof_sheet(s, 2 * w, f, h, -L, L, ROOF_MAT[v.roof])
    # ---- the bands along the side, stopping at the openings
    if v.band != "none":
        mat = {"dark": "ink", "white": "white"}[v.band]
        no = [cross(np.asarray(M.grown(o, .035))) for o in [bay, *panes, *gaps]]
        for z0, z1 in ((f + .68, f + .745), (f + .785, f + .85)):
            c = cross(rect(-L + .02, z0, L - .02, z1, 0))
            for n_ in no:
                c = c - n_
            for a, b in ((w, w + .0012), (-w - .0012, -w)) if v.near else ((w, w + .003), (-w - .003, -w)):
                s.put(solid("BODY BAND", mat, prism(c, SIDE, a, b), 30))
    # ---- the engine room: air grilles, doors with their hinges and locks
    e0, e1 = o1 + .25, L - .20
    x = e1 - .15
    s.louvre(x - 1.45, x, f + .10, f + .60, w, pitch=.05)
    s.louvre(x - 1.45, x, belt + .06, h - .56, w, pitch=.05)
    doors = [(x - 1.60 - 1.0 * (k + 1), x - 1.66 - 1.0 * k) for k in range(int((x - 1.66 - e0) / 1.0))]
    for k, (a, b) in enumerate(doors):
        hatch(s, v, a, b, f + .06, h - .56 if k % 3 != 1 else f + .62, w)
        if k % 3 == 1:
            s.grille((a + .08, belt + .10, b - .08, h - .62), w + .002)
    if v.near:
        s.put(M.turned("EXHAUST", "castiron", [(0, 0), (.09, 0), (.09, .30), (.078, .31), (.07, .30), (.07, .05), (0, .05)][::-1], v.pick(24, 12, 6)).moved(np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float), (x - .5, .55, h - .06)))
        for a in (x - 1.7, x - 3.0):
            s.box("ROOF HATCH", ROOF_MAT[v.roof], (a - .9, a), (-.62, .62), (h - .03, h + .055), .02, 1)
    # ---- the rear house: a door each, a hatch, a grille
    if L + b0 > 2.6:
        hatch(s, v, -L + .30, -L + 1.10, f + .06, f + .62, w)
        hatch(s, v, -L + 1.16, -L + 1.96, f + .06, f + .62, w)
        s.louvre(-L + .34, -L + 1.10, belt + .06, h - .60, w, pitch=.05)
    # ---- over the bay: mesh one sees the frame through, a board of work lamps
    n = max(2, round((b1 - b0) / 1.5))
    e = np.linspace(b0 + .12, b1 - .12, n + 1)
    for a, b in zip(e[:-1], e[1:]):
        s.louvre(a + .10, b - .10, top + .12, h - .56, w, pitch=.05)
    for x in np.linspace(b0 + .6, b1 - .6, 4 if v.close else 2) if v.near else ():
        s.work_lamp(f"work_{x:.1f}", (float(x), w - .16, top - .09), (0, .0, -1.0))
    s.both([]) if not v.near else inside(s, v, q, w, f, h, belt)
    # ---- what stands on it
    y = w + .0005
    for k in (1, -1):
        x = (o0 + o1) / 2 if v.middle == "open" else (c1 + o1) / 2
        s.put(words.strip("number", .125, 1.3, (x, k * y, f + .40), (0, k, 0), name="SIDE NUMBER", lift=.0015))
        s.logo.append((k, (doors[-1][0] + doors[0][1]) / 2 if len(doors) == 1 else (c0 + c1) / 2 - .0, f + .30, .9, .42, w + .001))
    s.sign("warn", .13, b1 + .28, f + .42, w)
    s.sign("warn", .13, b0 - .24, f + .42, w)
    s.sign("round", .12, b1 + .28, f + .24, w)
    s.sign("hook", .12, L - .16, f + .02, w)
    if v.near:
        for k in (1, -1):                                          # stripes beside the bay: here people get hurt
            for a, b in ((b1, b1 + .09), (b0 - .09, b0)):
                s.striped(rect(a + .003, f - SKIRT + .01, b - .003, top - .1, 0), SIDE, k * (w + .0006), .08)
            s.bar("GRAB RAIL", RAIL_MAT, [(c1 + .02, k * (w - .01), f + .22), (c1 + .02, k * (w + .06), f + .26), (c1 + .02, k * (w + .06), f + 1.62), (c1 + .02, k * (w - .01), f + 1.66)], .015, spline=2)
            s.ladder(c1 - .34, w - .02, .40, f - .10, k=k, wide=.44, step=.27)


def hatch(s, v, a, b, z0, z1, w):
    """A door in the side: a sheet a little proud with a joint round it, two hinges, two locks."""
    if not v.near:
        return
    s.both(M.slab("DOOR JOINT", "dark", rect(a - .006, z0 - .006, b + .006, z1 + .006, .02, 2), SIDE, w - .002, w + .0008, 0), M.slab("SIDE DOOR", "body", rect(a, z0, b, z1, .016, v.pick(4, 2, 1)), SIDE, w - .002, w + .007, v.pick(.005, 0, 0)))
    if not v.close:
        return
    for z in (z0 + .14, z1 - .14):
        s.both(M.hinge((a + .004, w + .007, z), (0, 0, 1), (0, 1, 0), .08, .008, .032, "blackpaint"))
    for z in (z0 + (z1 - z0) * .3, z0 + (z1 - z0) * .75) if z1 - z0 > .9 else ((z0 + z1) / 2,):
        s.both(M.slab("DOOR LOCK", "blackpaint", rect(b - .13, z - .028, b - .035, z + .028, .012, 3), SIDE, w + .006, w + .016, .004), M.slab("DOOR LOCK", "zinc", rect(b - .115, z - .014, b - .06, z + .014, .006, 2), SIDE, w + .014, w + .021, .003))


def inside(s, v, q, w, f, h, belt):
    """What one sees through panes and openings: floor, walls across, the work cab's seat that looks back at the tines, tanks and valves in the open middle."""
    (b0, b1), (c0, c1), (o0, o1) = q["bay"], q["cab"], q["open"]
    L = q["end"]
    s.box("BODY FLOOR", "castiron", (b1 + .02, L - .01), (-w + .06, w - .06), (f - .05, f), 0, 0)
    s.box("BODY FLOOR", "castiron", (-L + .01, b0 - .02), (-w + .06, w - .06), (f - .05, f), 0, 0)
    s.box("BAY CEILING", "dark", (b0, b1), (-w + .07, w - .07), (h - .30, h - .28), 0, 0)
    for x in (b0 - .01, b1 + .04, c1 + .03, o1 + .02):
        back = x == b1 + .04
        hole = rounded([(-.95, f + .30), (.95, f + .30), (.95, h - .60), (-.95, h - .60)], .05, 3)
        s.put(M.slab("WALL ACROSS", "panel_grey", rounded([(-w + .06, f - .05), (w - .06, f - .05), (w - .06, h - .44), (w - .36, h - .16), (-w + .36, h - .16), (-w + .06, h - .44)], .01, 1), FRONT, x - .02, x + .02, 0, holes=[hole] if back else ()))
        if back:
            s.put(M.laid(M.slab("WORK GLASS", "pane", [(y, z) for y, z in hole], FRONT, x - .004, x, 0), (np.eye(3), np.zeros(3))))
    for y in (.62, -.62):                                          # two sit side by side and look down at the tines
        s.seat(c0 + .95, y, f, -1)
        s.put(M.slab("WORK DESK", "interior", [(c0 + .18, f + .56), (c0 + .52, f + .62), (c0 + .52, f + .56), (c0 + .30, f + .02), (c0 + .18, f + .02)], SIDE, y - .42, y + .42, v.pick(.01, 0, 0)))
        s.put(rbox("DESK SCREEN", "gloss", (.03, .34, .24), (c0 + .26, y, f + .82), .008, 1))
    if v.middle != "open" or o1 - o0 < 1.5:
        return
    m = (o0 + o1) / 2
    s.put(M.slab("OIL TANK", "bogiegrey", rect(m - 1.25, f, m - .15, f + 1.28, .05, 3), SIDE, -.70, .35, v.pick(.03, 0, 0)))
    s.put(tube("OIL FILTER", "blackpaint", [(m - 1.0, -.30, f + 1.28), (m - 1.0, -.30, f + 1.52)], .07, v.pick(18, 10, 5)), tube("OIL FILTER", "blackpaint", [(m - .7, -.30, f + 1.28), (m - .7, -.30, f + 1.52)], .07, v.pick(18, 10, 5)))
    s.box("VALVE BLOCK", "zinc", (m + .10, m + .95), (.55, .85), (f + .55, f + .85), .01, 1)
    s.box("VALVE FRAME", "blackpaint", (m + .10, m + .95), (.58, .82), (f, f + .55), .01, 1)
    for i in range(v.pick(7, 4, 0)):
        x = m + .16 + i * (.75 / v.pick(7, 4, 1))
        s.put(rbox("VALVE", "blackpaint", (.06, .10, .16), (x, .70, f + .93), .008, 1), tube("VALVE CAP", "tap_red" if i % 3 == 0 else "zinc", [(x, .70, f + 1.0), (x, .70, f + 1.05)], .024, 8))
        s.put(M.hose([(x, .85, f + .70), (x, .98, f + .62), (x - .1, 1.0, f + .30), (x - .3, .95, f + .02)], .014, ends=v.close))
    s.box("COOLER", "black", (m + .15, m + .95), (-1.05, -.65), (f, f + 1.35), .02, 1)
    s.put(tube("COOLER FAN", "castiron", [(m + .55, -.64, f + .78), (m + .55, -.60, f + .78)], .30, v.pick(28, 14, 8)))
    s.bar("OPEN RAIL", "tap_red", [(o0 + .05, w - .06, f + 1.32), (o1 - .05, w - .06, f + 1.32)], .018, both=True)


def frame(s, v, q, L, w, f, h):
    """The machine's own frame: two deep beams that rise over the bay, what hangs under it before the bay, the pull chain."""
    (b0, b1), t = q["bay"], q["tines"]
    lo, hi = .985, f - .05
    up, y, d = f + 1.02, .98, .30
    a, b = b0 + .02, b1 - .02
    line = [(-L, lo), (a, lo), (a + .34, up), (b - .34, up), (b, lo), (L, lo)]
    over = [(L, hi), (b + .16, hi), (b - .22, up + d), (a + .22, up + d), (a - .16, hi), (-L, hi)]
    s.slab("MAIN BEAM", "chassis", [*line, *over], SIDE, y - .07, y + .07, 0, both=True)
    if not v.near:
        s.box("TANK", "chassis", (b1 + 1.4, v.front_x - 2.0), (-1.15, 1.15), (.42, .95), 0, 0)
        return
    for x in (-L + .06, a - .3, b + .3, *np.arange(b + 1.5, L, 1.5)):
        s.box("CROSS BEAM", "chassis", (x - .05, x + .05), (-y, y), (lo + .01, hi - .02), 0, 0)
    for x in np.linspace(a + .5, b - .5, 4):
        s.box("CROSS BEAM", "chassis", (x - .05, x + .05), (-y, y), (up + .06, up + d - .04), 0, 0)
    # ---- under the floor: tank, battery boxes, air tanks, a step rail
    x0, x1 = b1 + 2.75, v.front_x - 1.95
    if x1 - x0 > 2.0:
        m = x0 + (x1 - x0) * .52
        s.put(M.slab("FUEL TANK", "chassis", rounded([(-1.16, .50), (-1.02, .38), (1.02, .38), (1.16, .50), (1.16, .96), (-1.16, .96)], .06, v.pick(4, 2, 1)), FRONT, x0, m - .08, v.pick(.012, 0, 0)))
        for x in (x0 + .35, m - .43):
            s.bar("TANK STRAP", "zinc", [(x, -1.17, .96), (x, -1.17, .49), (x, -1.02, .372), (x, 1.02, .372), (x, 1.17, .49), (x, 1.17, .96)], .012)
        s.both(tube("TANK CAP", "tap_red", [(x0 + .7, 1.15, .84), (x0 + .7, 1.22, .87)], .05, v.pick(16, 8, 5)))
        for k in range(2):
            a_, b_ = m + k * (x1 - m) / 2 + .03, m + (k + 1) * (x1 - m) / 2 - .03
            s.box("BATTERY BOX", "bogiegrey", (a_, b_), (.45, 1.16), (.44, .95), .012, 2, both=True)
            s.slab("BATTERY DOOR", "bogiegrey", rect(a_ + .03, .475, b_ - .03, .92, .015, 2), SIDE, 1.158, 1.170, .004, both=True)
            for z in (.60, .80) if v.close else ():
                s.both(M.slab("DOOR LOCK", "blackpaint", rect(b_ - .12, z - .02, b_ - .05, z + .02, .008, 2), SIDE, 1.169, 1.178, .003))
            s.sign("warn", .10, (a_ + b_) / 2, .72, 1.1705)
        for yy in (-.28, .28):
            s.put(M.turned("AIR TANK", "chassis", [(0, 0), (.09, .012), (.135, .05), (.145, .10), (.145, 1.10), (.135, 1.15), (.09, 1.188), (0, 1.2)], v.pick(26, 14, 6)).moved(np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]], float), (m + .1, yy, .72)))
    # ---- the work's light trolley between bogie and tines: a small axle that feels the track, its arm and the wire's post
    x = b1 + 1.75
    s.small_wheels(x, .16)
    s.both(M.slab("TROLLEY ARM", RAIL_MAT, rounded([(x - .05, .10), (x + .06, .10), (x + .46, .84), (x + .46, .96), (x + .34, .96)], .03, 3), SIDE, .54, .56, v.pick(.003, 0, 0)))
    s.both(M.ram("TROLLEY RAM", (x + .06, .50, .36), (x + .02, .50, .95), .026, .30))
    s.put(tube("TROLLEY POST", "tap_red", [(x, 0, .16), (x, 0, .82)], .018, v.pick(8, 5, 4)))
    cable_chain(s, [(b1 + .10, .28, f + .30), (b1 - .30, .28, f + .28), (b1 - .52, .28, f + .10), (b1 - .55, .28, f - .10), (t + AHEAD + .70, .28, .96)], .16, .08)


def satellite(s, v, t, unit):
    """The frame that steps: a beam along the middle, a portal before and behind the tines, two wheels at its rear."""
    n, r = v.pick(24, 12, 6), v.pick(.006, 0, 0)
    e = reach(v)
    x1, x0 = t + AHEAD + .75, t - BEHIND
    s.slab("STEP FRAME", "bogiegrey", rounded([(x0 - .10, .50), (x0 + .20, .50), (t - e - .10, .98), (t - e + .15, 2.06), (t + e - .15, 2.06), (t + e + .12, .90), (x1, .72), (x1, .92), (t + e + .34, 1.14), (t + e + .05, 2.30), (t - e - .05, 2.30), (t - e - .34, 1.14), (x0 - .10, .74)], .05, v.pick(4, 2, 1)),
           SIDE, -.17, .17, r)
    for k in (1, -1):                                              # the portals: legs beside each rail that the columns stand in
        x = t + k * (e + .06)
        s.slab("STEP PORTAL", "bogiegrey", rounded([(-1.16, .60), (-.98, .60), (-.90, .98), (-.40, 1.05), (.40, 1.05), (.90, .98), (.98, .60), (1.16, .60), (1.18, 1.10), (1.10, 2.24), (.95, 2.34), (-.95, 2.34), (-1.10, 2.24), (-1.18, 1.10)], .03, v.pick(3, 1, 1)), FRONT, x - .035, x + .035, r,
               holes=[rounded([(-.92, 1.22), (-.26, 1.22), (-.26, 2.10), (-.92, 2.10)], .06, 3), rounded([(.26, 1.22), (.92, 1.22), (.92, 2.10), (.26, 2.10)], .06, 3)] if v.near else ())
    if not v.near:
        s.small_wheels(x0, .30)
        return
    for k in (1, -1):                                              # two columns over each rail, bright from sliding
        for y in (.60, .91):
            c = t + k * (e - .06)
            s.both(tube("COLUMN", "chrome", [(c, y, .86), (c, y, 2.26)], .038, n), M.turned("COLUMN FOOT", "bogiegrey", [(0, 0), (.065, 0), (.065, .08), (.045, .10), (0, .10)], n).moved(np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float), (c, y, .80)))
        c = t + k * (e - .02)
        s.both(rbox("COLUMN HEAD", "bogiegrey", (.20, .52, .09), (t + k * (e - .06), .755, 2.29), .012, 1), rbox("COLUMN FOOT", "bogiegrey", (.20, .52, .08), (t + k * (e - .06), .755, .82), .012, 1))
    # the ram that throws both blocks down, one over each rail
    down = W.TAMPER.dive * W.TAMPER.pose(v.pose)["tines"]
    s.both(tube("DIVE RAM", unit, [(t, RAIL_Y, 2.05), (t, RAIL_Y, 2.62)], .075, n), tube("DIVE ROD", "chrome", [(t, RAIL_Y, 1.90 - down), (t, RAIL_Y, 2.07)], .042, n), rbox("DIVE HEAD", "bogiegrey", (.24, .30, .10), (t, RAIL_Y, 2.26), .012, 1))
    s.box("DIVE BEAM", "bogiegrey", (t - .10, t + .10), (-RAIL_Y, RAIL_Y), (2.20, 2.32), .01, 1)
    s.small_wheels(x0, .30, node="frame_wheels")
    s.both(M.slab("WHEEL HORN", "bogiegrey", rounded([(x0 - .13, .20), (x0 + .13, .20), (x0 + .16, .62), (x0 - .10, .76), (x0 - .14, .62)], .04, 3), SIDE, .56, .60, r), rbox("WHEEL HORN", "bogiegrey", (.22, .46, .12), (x0 + .02, .38, .64), .012, 1))
    # the beam's front lies on rollers in the machine's frame; the ram that pushes it along
    s.both(M.turned("GUIDE ROLLER", "steel", [(0, .19), (.07, .19), (.075, .20), (.075, .26), (.07, .27), (0, .27)], n).moved(t=(x1 - .25, 0, .82)))
    s.put(M.ram("STEP RAM", (x1 - .10, -.32, .95), (x1 - 1.55, -.32, 1.02), .05, .70, mat=unit))
    for k in (1, -1):                                               # hoses from the machine down to the blocks, in a bundle on each side
        s.hoses((t + e + .10, k * .62, 2.36), (t + .35, k * .86, 2.05 - down), 6, .015, .16, (1, .3, 0))
        s.hoses((t - e - .06, k * .62, 2.36), (t - .35, k * .86, 2.05 - down), 6, .015, .16, (1, .3, 0), mats=("hose", "hose", "red_hose"))


def reach(v) -> float:
    """Half the length of the blocks of tines."""
    return .30 * (int(v.per) - 1) + .52


def rollers(s, v, x):
    """The unit that lifts and shifts the track: on each rail a wheel with a flange, two pairs of slanting discs that take the rail's head, rams."""
    if not v.near:
        s.box("ROLLER UNIT", "tap_red", (x - .45, x + .45), (.55, .95), (.10, .5), 0, 0, both=True)
        return
    n = v.pick(28, 14, 7)
    g = W.TAMPER.grip
    s.small_wheels(x, .19, axle=False, mat="tap_red", z=g)
    s.both(M.slab("ROLLER FRAME", "tap_red", rounded([(x - .52, .24), (x - .30, .24), (x - .24, .36), (x + .24, .36), (x + .30, .24), (x + .52, .24), (x + .54, .50), (x + .20, .66), (x - .20, .66), (x - .54, .50)], .03, 3), SIDE, .86, .90, v.pick(.005, 0, 0)),
           M.slab("ROLLER FRAME", "tap_red", rounded([(x - .52, .30), (x + .52, .30), (x + .54, .50), (x + .20, .66), (x - .20, .66), (x - .54, .50)], .03, 3), SIDE, .60, .635, v.pick(.005, 0, 0)), rbox("ROLLER FRAME", "tap_red", (.60, .30, .05), (x, .75, .60), .01, 1))
    for d in (-.40, .40):
        for k in (1, -1):                                            # discs lean over the rail's head from both sides
            c = np.array([x + d, RAIL_Y + k * .105, g + .015])
            to = np.array([0, k * .5, .87])
            s.both(M.turned("CLAMP DISC", "steel", [(0, -.022), (.085, -.022), (.098, -.010), (.098, .006), (.075, .020), (.03, .024), (.03, .16), (0, .16)], n).moved(M._turn(to) @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float), c))
            s.both(tube("CLAMP ARM", "tap_red", [c + to * .15, c + to * .15 + [0, k * .03, .12], (x + d * .8, RAIL_Y + k * .12, .52)], .030, v.pick(12, 7, 4)))
        s.both(M.ram("CLAMP RAM", (x + d, RAIL_Y - .19, .47), (x + d, RAIL_Y + .19, .47), .030, .10, across=(1, 0, 0)))
    s.both(M.ram("LIFT RAM", (x - .06, .74, 1.42), (x - .02, .74, .66), .055, .34, mat="tap_red"), M.ram("LIFT RAM", (x + .30, .74, 1.42), (x + .16, .74, .66), .045, .34, mat="tap_red"))
    s.box("LIFT BRACKET", "bogiegrey", (x - .16, x + .40), (.16, .86), (1.38, 1.46), .008, 1, both=True)
    s.box("LIFT POST", "bogiegrey", (x + .02, x + .18), (.10, .22), (.86, 1.46), .008, 1, both=True)
    s.put(M.ram("SHIFT RAM", (x - .10, -.60, .53), (x - .10, .30, .56), .045, .30, across=(1, 0, 0), mat="tap_red"))
    for k in (1, -1):
        s.hoses((x + .30, k * .30, 1.46), (x + .40, k * .60, .58), 3, .012, .02, (1, 0, 0))


def arm(v, k, unit):
    """One arm with its two tines, its bearing at zero, hanging down; ``k`` = 1: before the sleeper. -> parts; y = 0 the arm's middle."""
    P, tip = [], -W.TAMPER.arm
    if not v.near:
        return [rbox("TINE ARM", unit, (.09, .24, .55), (0, 0, -.15), 0, 0), rbox("TINE", "worn", (.05, .24, .55), (0, 0, tip + .28), 0, 0)]
    n, r = v.pick(18, 10, 5), v.pick(.010, 0, 0)
    P.append(M.slab("TINE ARM", unit, M.soft([(-.075, -.46), (.075, -.46), (.080, -.20), (.095, .02), (-k * .02 + .07, .30), (-k * .02 - .07, .30), (-.095, .02), (-.080, -.20)], .05, 20), SIDE, -.055, .055, r))
    P.append(M.turned("ARM BEARING", "castiron", [(0, -.085), (.052, -.085), (.066, -.075), (.066, .075), (.052, .085), (0, .085)], n))
    P.append(rbox("TINE HOLDER", unit, (.135, .30, .16), (0, 0, -.47), .018, 2 if v.close else 1))
    for y in (-.088, .088):
        P.append(tube("TINE", "castiron", [(0, y, -.52), (0, y, -.60), (-k * .006, y, tip + .20), (-k * .006, y, tip + .07)], np.array([.040, .034, .028, .026]), n))
        z = tip
        foot = [(-k * .006 - .012, z + .10), (-k * .006 + .012, z + .10), (-k * .006 + .016, z + .06), (-k * .006 + .009, z + .004), (-k * .006 - .009, z + .004), (-k * .006 - .016, z + .06)]
        P.append(M.slab("TINE FOOT", "worn", foot, SIDE, y - .064, y + .064, v.pick(.004, 0, 0), seg=1))
        if v.close:
            P.append(tube("TINE BOLT", "zinc", [(-.075, y, -.47), (.075, y, -.47)], .016, 6))
    return P


def block(s, v, t, unit, now):
    """The block over each rail: a cast middle that slides on the columns, the shaft that shakes the arms with its flywheel, a ram on each arm."""
    per, e = int(v.per), reach(v)
    zp = W.TAMPER.rest + W.TAMPER.arm                             # the arms' bearings above the rail when the block is up
    n, r = v.pick(26, 14, 7), v.pick(.010, 0, 0)
    y = RAIL_Y
    s.both(M.slab("TINE BLOCK", unit, rounded([(t - e + .02, zp - .10), (t + e - .02, zp - .10), (t + e - .02, zp + .34), (t + e - .20, zp + .74), (t - e + .20, zp + .74), (t - e + .02, zp + .34)], .06, v.pick(5, 2, 1)), SIDE, y - .16, y + .16, r))
    if v.near:
        for k in (1, -1):                                         # what slides on the columns
            for q in (-.155, .155):
                s.both(M.turned("GUIDE BUSH", unit, [(.040, -.17), (.070, -.17), (.078, -.155), (.078, .155), (.070, .17), (.040, .17)], n).moved(np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float), (t + k * (e - .06), y + q, zp + .32)))
            s.both(rbox("GUIDE WEB", unit, (.16, .28, .22), (t + k * (e - .12), y, zp + .32), .015, 1))
        s.both(tube("SHAKE SHAFT", "castiron", [(t - e + .16, y, zp + .57), (t + e - .16, y, zp + .57)], .035, n))
        s.both(rbox("BLOCK PLATE", unit, (2 * e - .5, .54, .035), (t, y, zp + .765), .008, 1))
    for i in range(per):
        x = t + ((per - 1) / 2 - i) * W.SLEEPER
        if v.near:                                                # the shaker's bearing with its cover, one over every sleeper
            for q in (1, -1):
                s.both(M.turned("SHAKER COVER", unit, [(0, .0), (.105, .0), (.118, -.012), (.118, -.05), (0, -.05)][::-1], n).moved(np.diag([1.0, q, 1.0]), (x, y + q * .205, zp + .40)))
                if v.close:
                    s.both([p.moved(np.diag([1.0, q, 1.0]), (x, y + q * .205, zp + .40)) for p in M.around([p.moved(t=(.088, 0, 0)) for p in M.bolt((0, .001, 0), (0, 1, 0), .015, washer=False)], 6)])
            s.both(tube("SHAKER MOTOR", "blackpaint", [(x, y + .20, zp + .40), (x, y + .34, zp + .40)], .058, n))
        for name, k in (("close", 1), ("shut", -1)):
            px = x + k * W.TAMPER.open
            with s.move(f"{name}_{i + 1}", (px, 0, zp), "y", -k * W.TAMPER.turn, now["squeeze"]):
                for q in (-.30, .30):
                    s.both([p.moved(t=(px, y + q, zp)) for p in arm(v, k, unit)])
            if v.near:
                for q in (-.30, .30):                               # its ram, from the arm's upper end to the block's plate; the pin through its bearing
                    s.both(M.ram("SQUEEZE RAM", (px - k * .075, y + q, zp + .73), (px - k * .02, y + q, zp + .27), .036, .12, mat="blackpaint", width=1.7))
                    s.both(rbox("ARM LUG", unit, (.13, .05, .17), (px, y + q * .72, zp), .012, 1))
    if v.near:
        for k in (1, -1):
            s.hoses((t + k * .30, y + .30, zp + .80), (t + k * (e - .25), y + .36, zp + .45), 4, .011, .10, (0, .4, 1))
            s.hoses((t + k * .30, -y - .30, zp + .80), (t + k * (e - .25), -y - .36, zp + .45), 4, .011, .10, (0, .4, 1))


FIELDS = (
    Field("per", "Sleepers at a time", (Option("3", "Three", 3), Option("2", "Two", 3), Option("1", "One", 3)), True), Field("pose", "Its tools", (Option("travel", "Up, for travelling", 5), Option("work", "Down in the ballast", 1)), True),
    Field("units", "Colour of the tines' blocks", tuple(Option(*o) for o in COLOURS), False), Field("middle", "Middle of the house", (Option("open", "Open under the roof", 4), Option("closed", "Closed", 3)), True),
    Field("band", "Bands along the side", (Option("dark", "Dark", 5), Option("white", "White", 2), Option("none", "None", 3)), True), Field("roof", "Roof colour", tuple(Option(*q) for q in ROOFS), False))
MOVING = {"frame": "Step frame", "lift": "Rollers on the rails", "tines": "Tines", **{f"{a}_{i}": f"Arms {b} sleeper {i}" for i in (1, 2, 3) for a, b in (("close", "before"), ("shut", "behind"))}, "frame_wheels": "Step frame's wheels"}
ASKS = ("length", "wide", "floor", "high", "front_x", "rear_x")
MODULES = (
    Body("tamper", "Tamper", tamper, version=1, weight=5, kinds=("rail_work",), length=(24.0, 34.0, .1, 30.4), over=5.2, says=("number", "mark"), mass=lambda v: 2.3 * v.length + 6, moving=MOVING, zone=1,
         above=lambda v: 0.26, usual={"gear": "works", "head": "crew", "tail": "crew", "body_across": 2.90, "body_bed": 1.24, "body_top": 3.86}, waist=lambda v: v.bed + .76,
         **{**sized(ASKS, across=(2.6, 3.1), bed=(1.15, 1.4), top=(3.5, 4.2), fields=FIELDS), "close": True}),
)
