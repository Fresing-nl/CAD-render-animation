"""The yard's slewing cranes (task 0900a): on a dock's wall or on rails beside the basin. No kind of its own.

``dock_crane(b, name, at, …)`` draws one at ``at``, its rails along x, its boom to ``look``; names: ``<name>`` runs, ``<name> top`` slews, ``<name> hook`` hangs."""
from __future__ import annotations

import math

import numpy as np

from . import kit as S


def flat(parts):
    return [q for p in parts for q in (flat(p) if isinstance(p, (list, tuple)) else [p] if p is not None else [])]


def dock_crane(b, name, at, reach=24.0, leg=8.0, gauge=5.0, look=90.0, on="", span=(0, 0), k=.5, rail_z=.0, over=None, low=None):
    """``over`` = the height its hook hangs above at rest, ``low`` = the lowest it may go (both in the yard). ``span`` = how far it runs from here, left and right. Its foot (the rails' top) at ``at``."""
    X, Y, Z = at
    x = y = z = 0.0                                                                # drawn at 0: two cranes of a yard share one shape
    top, hook = name + " top", name + " hook"
    g, base = gauge / 2, gauge * .55
    R = .22 + .12 * k
    P = []
    for sx in (1, -1):
        for sy in (1, -1):
            P += [S.bar("PORTAL LEG", "yellow", (x + sx * base, y + sy * g, z + R * 2 + .3), (x + sx * base * .55, y + sy * g * .62, z + leg), .42 + .2 * k, .42 + .2 * k), S.box("BOGIE", "yellow", (1.5 + k, .40, R * 1.5), (x + sx * base, y + sy * g, z + R * 1.35), .05)]
            P += [S.rail_wheel(R, .14)[0].moved(t=(x + sx * base + d, y + sy * g, z + R)) for d in (-.42 - .2 * k, .42 + .2 * k)]
            P.append(S.box("BUFFER", "rubber", (.16, .22, .22), (x + sx * (base + .85 + .5 * k), y + sy * g, z + R * 1.4), .03))
    P += [S.bar("PORTAL SILL", "yellow", (x - base, y + s * g, z + R * 2 + .45), (x + base, y + s * g, z + R * 2 + .45), .30, .36) for s in (1, -1)]
    P += [S.disc("PORTAL HEAD", "yellow", (x, y, z + leg + .25), g * .82, .8, "z", 36), S.disc("SLEW RING", "steel", (x, y, z + leg + .75), g * .70, .22, "z", 40)]
    P += S.stairs((x + base * .2, y + g * .9 + .5, z + R * 2), (x - base * .75, y + g * .9 + .5, z + leg), .7, "grey")
    key = f"dock crane {reach:.1f} {leg:.1f} {gauge:.2f} {k:.2f}"
    b.put(b.piece(key + " legs", lambda: flat(P)), at, 0, name)
    zt, h = z + leg + .86, 2.9 + .5 * k
    w = gauge * .62
    T = [S.rbox("CRANE HOUSE", "white", (4.4 + 2 * k, w, h), (x - 1.5 - k, y, zt + h / 2), .10, 2), S.box("HOUSE ROOF", "grey", (4.6 + 2 * k, w + .2, .08), (x - 1.5 - k, y, zt + h + .04)),
         S.rbox("COUNTERWEIGHT", "grey", (1.3 + .5 * k, w + .3, 1.7 + .6 * k), (x - 4.2 - 2.2 * k, y, zt + 1.1), .08, 2), S.rbox("CAB", "yellow", (1.7, 1.4, 2.2), (x + 1.7, y + max(w * .5 + .4, w * .31 + 1.0), zt + 1.2), .08, 2),
         S.box("CAB GLASS", "glass", (1.4, 1.42, 1.1), (x + 1.95, y + max(w * .5 + .4, w * .31 + 1.0), zt + 1.5), .05)]
    T += [S.box("LOUVRE", "dark", (.9, .02, .7), (x - 2.2 - k + d, y + s * (w / 2 + .01), zt + h * .55)) for d in (-1.0, .6) for s in (1, -1)]
    T += [S.handrail([(x - 4.0 - 2 * k, y - w / 2, zt + h + .08), (x + .6, y - w / 2, zt + h + .08), (x + .6, y + w / 2, zt + h + .08), (x - 4.0 - 2 * k, y + w / 2, zt + h + .08)], closed=True, foot=0)]
    foot, a = np.array([x + 1.2, y, zt + .9]), math.radians(48)
    L = reach / math.cos(a)
    tip = foot + np.array([math.cos(a), 0, math.sin(a)]) * L
    head = np.array([x - 1.2, y, zt + h + 3.4 + 2 * k])
    T += [S.lattice("BOOM", "yellow", foot, tip, w * .62, .55, .055 + .02 * k, .028), S.lattice("A FRAME", "yellow", (x + .6, y, zt + h), head, w * .6, .5, .06, .03, 3), S.rod("BACK STAY", "yellow", (x - 4.2 - 2 * k, y, zt + h * .9), head, .07, 8)]
    T += [S.rod("PENDANT", "rope_wire", head + (0, s * .2, 0), tip + (-.5, s * .2, .2), .022, 6) for s in (1, -1)]
    T += [q.moved(t=tip) for q in S.sheave(.34, .10, "grey")] + [S.box("TIP LAMP", "red", (.14, .14, .16), tip + (0, 0, .5), .03), S.rod("LAMP POST", "yellow", tip + (0, 0, .3), tip + (0, 0, .44), .02, 6), *(S.bar("LAMP ARM", "yellow", tip + (-.4, s * .12, .06), tip + (0, s * .02, .32), .04, .04) for s in (1, -1))]
    b.put(b.piece(key + " top", lambda: flat(T)), at, 0, top)
    hang = tip + (.32, 0, 0)
    zh = z + leg * .55 + 2
    if over is not None:
        zh = min(max(zh, over + 1.3 - Z), tip[2] - 1.8)
    b.put(b.piece(key + f" hook {zh:.2f}", lambda: flat([[q.moved(t=(hang[0], y, zh)) for q in S.tackle(.26, 2)], S.tube("HOOK", "yellow", [(hang[0], y, zh - .3), (hang[0], y, zh - .55), (hang[0] + .17, y, zh - .72), (hang[0], y, zh - .9), (hang[0] - .16, y, zh - .74)], .05, 10, spline=4)])), at, 0, hook)
    for s in (-.07, .07):
        b.rope("hoist rope", (X + hang[0], Y + s, Z + tip[2] - .1), (X + hang[0], Y + s, Z + zh + .2), top, hook, .013)
    if span[0] or span[1]:
        b.control(name, name.capitalize() + " along", span[0], span[1], 0.0, "m", .5)
        b.move(name, name, axis=(1, 0, 0), on=on)
    elif on:
        b.controls.setdefault(name, S.Control(name, name.capitalize() + " along", 0, 0, 0, "m", .5))
        b.move(name, name, axis=(1, 0, 0), on=on)
    b.control(top, name.capitalize() + " slew", -360, 360, look, "°", 6)
    b.control(hook, name.capitalize() + " hook", -zh - 6 if low is None else min(-.3, low + 1.3 - Z - zh), tip[2] - zh - 1.4, 0.0, "m", .5)
    b.move(top, top, "turn", (0, 0, 1), (X, Y, 0), on=name)
    b.move(hook, hook, on=top)
