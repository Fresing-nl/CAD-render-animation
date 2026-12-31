"""What an engine or a gearbox stands on when it is shown by itself (task 0896a): a steel stand, a pallet with timber, slings to a hook.

z = 0 the floor. ``posts`` = where it rests: ((x, y, z), …); ``lift_eyes`` = its eyes, for the slings; ``reach`` = (x from, x to, half its width)."""
from __future__ import annotations

import math

import numpy as np

from ..chassis import _steel as S
from ..chassis._steel import rbox
from ..kit import join, tube
from ..truck_drive import Support
from . import _draw as D

HOOK = 1.05                                                           # the hook above the highest eye
ASKS = ("posts", "lift_eyes", "reach", "eyes")


def stand(v):
    """Two rails on castors, a post with a plate under every foot, braces."""
    b = D.Drive(v)
    c = b.c
    x0, x1, half = v.reach
    xs = sorted({round(p[0], 3) for p in v.posts})
    ys = max(abs(p[1]) for p in v.posts) or .22
    y = max(ys, .26)
    a, e = min(xs) - .10, max(xs) + .10
    for s in (1, -1):
        b.add(rbox("STAND", "red_paint", (e - a, .06, .08), ((a + e) / 2, s * y, .165), .006, 1))
        for x in (a + .07, e - .07):
            b.add(S.turned("CASTOR", "black", [(0, 0), (.050, 0), (.055, .006), (.055, .030), (.050, .036), (0, .036)], (x, s * y - .018, .055), (x, 9, .055), 24 if c else 9), rbox("CASTOR FORK", "zinc", (.05, .052, .070), (x, s * y, .090), .004, 1))
    for x in (a + .03, e - .03):
        b.add(rbox("STAND", "red_paint", (.06, 2 * y, .06), (x, 0, .165), .006, 1))
    for p in v.posts:
        s = 1 if p[1] >= 0 else -1
        yy = s * y if abs(p[1]) > .05 else p[1]
        if abs(p[1]) <= .05:                                          # it rests in its middle: a beam across carries the post
            b.add(rbox("STAND", "red_paint", (.07, 2 * y, .06), (p[0], 0, .165), .006, 1))
        b.add(rbox("STAND POST", "red_paint", (.06, .06, p[2] - .20), (p[0], yy, .195 + (p[2] - .20) / 2), .006, 1), rbox("STAND PLATE", "zinc", (.14, .12 if abs(p[1]) > .05 else .26, .012), (p[0], p[1], p[2] - .006), .003, 1))
        if c and abs(p[1]) > .05:
            d = 1 if p[0] < (a + e) / 2 else -1
            b.add(tube("STAND BRACE", "red_paint", [(p[0] + d * .02, yy, p[2] - .06), (p[0] + d * min(.30, (p[2] - .2) * .9), yy, .19)], .016, 8), S.bolts("STAND BOLT", "zinc", [(p[0] + q, p[1], p[2] + .002) for q in (-.050, .050)], (0, 0, 1), .018, .010))
    return b.done()


def pallet(v):
    """A wooden pallet, larger when it must be, timber blocks under the feet, two straps."""
    b = D.Drive(v)
    c = b.c
    x0, x1, half = v.reach
    L, W, m = max(1.20, x1 - x0 + .10), max(.80, 2 * half + .06), (x0 + x1) / 2
    n = max(5, round(W / .16))
    for k, y in enumerate(np.linspace(-W / 2 + .06, W / 2 - .06, n)):
        b.add(rbox("PALLET BOARD", "wood", (L, .115, .021), (m, y, .133), .002, 1))
    for y in (-W / 2 + .06, 0, W / 2 - .06):
        b.add(rbox("PALLET BOARD", "wood", (L, .10, .022), (m, y, .011), .002, 1))
        b.add(*[rbox("PALLET BLOCK", "wood", (.145, .10, .078), (x, y, .061), .003, 1) for x in np.linspace(m - L / 2 + .075, m + L / 2 - .075, 3)])
    b.add(*[rbox("PALLET BOARD", "wood", (.145, W, .022), (x, 0, .111), .002, 1) for x in np.linspace(m - L / 2 + .075, m + L / 2 - .075, 3)])
    for p in v.posts:
        h = p[2] - .1435
        k = max(1, round(h / .10))
        for q in range(k):                                            # stacked crosswise
            across = q % 2 or abs(p[1]) < .05
            b.add(rbox("TIMBER", "wood", (.10, .30, h / k - .001) if across else (.24, .10, h / k - .001), (p[0], p[1], .1435 + h / k * (q + .5)), .003, 1))
    if c:
        b.add(*[S.bolts("PALLET NAIL", "steel", [(x + q, y, .1435) for y in np.linspace(-W / 2 + .06, W / 2 - .06, n) for q in (-.035, .035)], (0, 0, 1), .009, .001) for x in np.linspace(m - L / 2 + .075, m + L / 2 - .075, 3)])
    return b.done()


def hook(v):
    """A ring in the hook and a chain to every eye, shackles at their ends."""
    b = D.Drive(v)
    c, P = b.c, [np.array(p, float) for p in v.lift_eyes]
    top = np.array([float(np.mean([p[0] for p in P])), float(np.mean([p[1] for p in P])), max(p[2] for p in P) + HOOK])
    n = 20 if c else 8
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    b.add(tube("LIFTING RING", "steel", np.stack([top[0] + .060 * np.cos(a), np.full(n, top[1]), top[2] - .02 + .085 * np.sin(a)], 1), .011, 10 if c else 5, closed=True))
    h = [(0, .30), (0, .16), (.0, .10), (.055, .055), (.062, -.005), (.020, -.045), (-.035, -.040), (-.062, .0), (-.058, .030)]
    b.add(tube("HOOK", "red_paint", [(top[0], top[1] + y, top[2] + z + .115) for y, z in h], [.020, .020, .024, .028, .030, .030, .026, .019, .012] if not c else .025, 12 if c else 6, spline=5 if c else 0),
          S.turned("HOOK BLOCK", "red_paint", [(0, 0), (.055, 0), (.062, .01), (.062, .10), (.03, .13), (0, .13)], (top[0], top[1], top[2] + .33), (top[0], top[1], 99), n))
    for p in P:
        if v.eyes:                                                    # it has none of its own there: a ring screwed in for the lift
            D.lifting_eye(b, p[0], p[1], p[2] - .055, "zinc")
        e = top + [0, 0, -.095]
        d = e - p
        L = float(np.linalg.norm(d))
        d /= L
        if not b.near:
            b.add(tube("CHAIN", "steel", [p, e], .010, 4))
            continue
        R = S.turn_to(d)
        b.add(tube("SHACKLE", "zinc", [p + R @ np.array(q) for q in ((-.022, -.018, 0), (-.026, .020, 0), (-.016, .046, 0), (0, .054, 0), (.016, .046, 0), (.026, .020, 0), (.022, -.018, 0))], .0075, 8 if c else 5), tube("SHACKLE PIN", "zinc", [p + R @ np.array([-.036, -.012, 0]), p + R @ np.array([.036, -.012, 0])], .008, 8 if c else 5))
        if not c:
            b.add(tube("CHAIN", "steel", [p + d * .05, e], .010, 5))
            continue
        k = max(3, round((L - .05) / .038))
        t = np.radians(np.arange(8) * 45)
        out = []
        for q in range(k):                                            # links, every other one a quarter round
            m = p + d * (.055 + (L - .055) * (q + .5) / k)
            u, w = (R[:, 0], R[:, 1]) if q % 2 else (R[:, 2], R[:, 1])
            out.append(tube("CHAIN", "steel", [m + u * .0115 * math.cos(x) + w * .0245 * math.sin(x) for x in t], .0048, 5, closed=True))
        b.add(join(out))
    return b.done()


MODULES = (Support("stand", "On a stand", stand, asks=ASKS, weight=3, height=.62), Support("pallet", "On a pallet", pallet, asks=ASKS, weight=2, height=.24), Support("hook", "In the hook", hook, asks=ASKS, weight=1, height=.95),
           Support("none", "Nothing", None, weight=0, height=0.0))