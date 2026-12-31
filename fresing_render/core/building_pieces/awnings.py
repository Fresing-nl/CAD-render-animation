"""Sunshades over shop windows, doors and balconies (task 1018c, cut out of ``around.py`` for 1018m)."""

from __future__ import annotations

import math

from .around import _wide
from .terrace import BLACK, CAPS, CREAM, METAL, age, skin


def awning(op, look=("cloth", "{awning}"), d=None, drop=None) -> None:
    """Striped or plain cloth rolled out over a shop window or a balcony."""
    op.tag("awning")
    d = float(op.word("over_d", 1.2)) if d is None else d
    x0, x1 = _wide(op, .1)
    s = float(op.word("surround_w", 0)) if op.word("surround") != "none" else 0.0
    z = op.h + min(s + .04, max(.0, op.up - .3))
    box = min(.16, max(.06, op.up - s - .06))
    fall = d * .42 if drop is None else drop
    if op.close:
        _shade(op, x0, x1, z, d, fall, look)
        return
    m = op.shared
    m.box(x0, x1, -.16, 0, z, z + box, ("frame", "aluminium white"), skip="b")
    sl = math.hypot(d, fall)
    a, b = (-.12, z + .02), (-.12 - d, z + .02 - fall)
    m.face([(x0, *b), (x1, *b), (x1, *a), (x0, *a)], look, [(x0, 0), (x1, 0), (x1, sl), (x0, sl)])
    m.face([(x1, b[0], b[1] - .006), (x0, b[0], b[1] - .006), (x0, a[0], a[1] - .006), (x1, a[0], a[1] - .006)], look, [(x1, 0), (x0, 0), (x0, sl), (x1, sl)])
    v = .2
    m.face([(x0, b[0], b[1] - v), (x1, b[0], b[1] - v), (x1, *b), (x0, *b)], look, [(x0, -v), (x1, -v), (x1, 0), (x0, 0)])
    m.face([(x1, b[0] + .004, b[1] - v), (x0, b[0] + .004, b[1] - v), (x0, b[0] + .004, b[1]), (x1, b[0] + .004, b[1])], look, [(x1, -v), (x0, -v), (x0, 0), (x1, 0)])
    if op.full:
        for x in (x0 + .04, x1 - .04):
            m.tube([(x, 0, z - fall * .75), (x, b[0] + .03, b[1] - .02)], .012, ("frame", "steel grey"), n=4)


PIECES = {"over/awning": awning}


WHITE = ("frame", "aluminium white")


def _rail(m, x0, x1, y, z, r, colour=WHITE):
    m.tube([(x0, y, z), (x1, y, z)], r, colour, n=14, caps=CAPS)


def _skirt(m, a, b, y, z, look, seed, old, stripe=1):
    n = min(24, max(2, round((b-a)/.256)))
    rows = [[], [], []]
    for i in range(8*n+1):
        x = a+(b-a)*i/(8*n)
        wave = math.sin(math.pi*i/8)**2
        sag = .042*wave if seed % 3 else .004*wave
        skew = .014*i/(8*n) if old else 0
        for row, t in zip(rows, (1, .52, 0)):
            row.append((x, y+.009*t*math.sin(i*.65), z-t*(.145+sag+skew)))
    skin(m, rows, look, (0, .003, 0), [[(x*stripe, h) for x, _, h in row] for row in rows])
    m.tube(rows[0], .005, CREAM, n=6, caps=CAPS)
    if old:
        # Replacement tape over a short torn length of binding.
        k = (seed % n)*8
        m.tube(rows[0][k:k+5], .007, ("cloth", "white"), n=6, caps=CAPS)


def _drive(m, x, z, motor):
    if motor:
        m.box(x+.034, x+.058, -.025, 0, z-.06, z-.026, METAL, skip="b")
        _rail(m, x-.021, x+.011, -.103, z, .045, BLACK)
        m.tube([(x, -.103, z), (x, -.106, z-.066), (x+.046, -.09, z-.086),
                (x+.046, -.028, z-.086), (x+.046, -.012, z-.045)], .006, BLACK, caps=CAPS)
        return
    m.tube([(x, -.1, z), (x, -.147, z-.085)], .014, METAL, caps=CAPS)
    m.tube([(x+.018*math.cos(j*math.pi/8), -.147, z-.102+.018*math.sin(j*math.pi/8)) for j in range(17)], .004, BLACK)
    m.tube([(x, -.14, z-.11), (x, -.147, z-.121), (x, -.16, z-.85),
            (x+.106, -.16, z-.89), (x+.106, -.16, z-1.04)], .006, METAL, caps=CAPS)
    m.tube([(x+.106, -.16, z-.896), (x+.106, -.16, z-1.05)], .014, BLACK, caps=CAPS)


def _hood(m, a, b, z, radius, out, look, seed, old):
    # Markies. All bows hinge about the same low axis at the two cheeks.
    hinge = z-radius
    sweep = .15+1.42*out
    rows = []
    for j in range(17):
        angle = sweep*j/16
        y = -.07-radius*math.sin(angle)
        h = hinge+radius*math.cos(angle)
        row = [(a+(b-a)*i/16, y, h-.026*math.sin(i*math.pi/16)*math.sin(j*math.pi/4)**2) for i in range(17)]
        rows.append(row)
        if j % 4 == 0:
            m.tube([(a, -.07, hinge), (a, y, h-.01), (b, y, h-.01), (b, -.07, hinge)], .009, WHITE, n=6, caps=CAPS)
    skin(m, rows[::-1], look, (0, .002, -.002), [[(x*1.35, j*.08) for x, _, _ in row] for j, row in enumerate(rows)])
    for x, sign in ((a, -1), (b, 1)):
        m.box(x-.023, x+.023, -.07, 0, hinge-.05, hinge+.05, METAL)
        _rail(m, x-.032, x+.032, -.07, hinge, .028, BLACK)
        for j in range(16):
            p = [(x+sign*.014, -.07, hinge)] + [(x+sign*.014, rows[k][0][1], rows[k][0][2]) for k in (j, j+1)]
            uv = [(0, 0), (j*.078, radius), ((j+1)*.078, radius)]
            m.face(p[::sign], look, uv[::sign])
            m.face([(u+sign*.003, v, w) for u, v, w in p[::-sign]], look, uv[::-sign])
    _skirt(m, a, b, y, h, look, seed+1, old, 1.35)


def _shade(op, x0, x1, z, d, fall, look):
    seed = op.number
    wear = age(op.care)
    old = wear == 2
    motor = wear == 0 or bool(seed % 2 and not old)
    out = op.word("extension", (1, .82, 1, .37, 1, .95, 0, .68, 1, .18, 1, .44)[seed])
    form = "drop" if op.w < 1.65 or seed % 4 == 1 else "folding"
    if op.kind == "window" and seed % 3 == 1:
        form = "roller"
    kind = op.word("shade", form)
    m = op.shared
    a, b = x0+.053, x1-.053
    z += .092
    # Hood flashing, back plates, bolt heads, bearing cheeks and a visible roll.
    m.box(x0, x1, -.175, 0, z+.054, z+.066, WHITE, skip="b")
    _rail(m, x0, x1, -.174, z+.052, .013)
    for x in (a-.02, b+.02):
        m.box(x-.03, x+.03, -.025, 0, z-.093, z+.054, METAL, skip="b")
        m.box(x-.013, x+.013, -.16, -.025, z-.068, z+.054, WHITE)
        for s in (-1, 1):
            m.tube([(x, -.159, z+s*.041), (x, -.17, z+s*.041)], .008, METAL, n=6, caps=CAPS)
    _rail(m, a-.012, b+.012, -.10, z, .042 if out < .5 else .036, look)
    for x in (x0, x1-.012):
        _rail(m, x, x+.012, -.097, z-.006, .066, WHITE)
        _rail(m, x-.002, x+.014, -.097, z-.006, .052, METAL)
        _rail(m, x-.005, x+.017, -.097, z-.006, .046, WHITE)
        _rail(m, x-.007, x+.019, -.097, z-.006, .031, WHITE)
    _drive(m, x0+.014, z, motor)
    if kind == "hood":
        _hood(m, a, b, z+.04, min(.82, d*.67, max(.38, op.h*.46)), out, look, seed, old)
        return
    roller = kind == "roller"
    if kind == "folding" and b-a >= 1.4:
        d = min(d, (b-a)*.74-.12)
        fall = min(fall, d*.48)
    reach = 0 if roller else .105 + out*d
    drop = .115 + out*(op.h-.16) if roller else .068 + out*fall
    y0 = -.138
    y, h = y0-reach, z-drop
    if roller:
        for x in (a, b):
            m.box(x-.019, x+.019, -.154, -.11, .02, z-.05, WHITE)
            for q in (.05, z-.12):
                m.box(x-.015, x+.015, -.11, 0, q, q+.046, METAL, skip="b")
    elif kind == "drop" or b-a < 1.4:
        # A fixed pivot and constant arm length throughout the swing.
        length = min(op.h*.86, ((d+.105)**2 + fall**2) / max(.1, 2*fall))
        low = z-.092-length
        reach = min(reach, length)
        y = y0-reach
        h = low + math.sqrt(max(0, length*length-reach*reach)) + .024
        drop = z-h
        for x in (a, b):
            m.box(x-.026, x+.026, -.143, 0, low-.06, low+.06, WHITE, skip="b")
            m.tube([(x, y0, low), (x, y, h-.024)], .018, METAL, caps=CAPS)
            _rail(m, x-.033, x+.033, y0, low, .024, BLACK)
    else:
        length = min((b-a)*.44, .6*d+.09)
        for x, s in ((a+.075, 1), (b-.075, -1)):
            # Equal arm lengths. The knee moves out of the way as the rail comes home.
            delta = math.sqrt(max(.0, length**2 - (reach**2 + (drop-.058)**2)/4))
            k, t, u = x+s*delta, y0-reach/2, z-.083-(drop-.058)/2
            m.box(x-.035, x+.035, -.151, 0, z-.112, z-.059, WHITE, skip="b")
            m.tube([(x, y0, z-.083), (k, t, u), (x, y, h-.025)], .028, WHITE, n=4, caps=CAPS)
            for xx, yy, zz in ((k, t, u), (x, y, h-.025), (x, y0, z-.083)):
                m.lathe([(.025, zz-.028), (.032, zz-.02), (.032, zz+.021)], BLACK, (xx, yy), 12, caps=CAPS)
                m.lathe([(.014, zz-.034), (.014, zz-.028)], METAL, (xx, yy), 8, caps=CAPS)
            m.tube([(k-s*.06, t+.01, u-.016), (k+s*.022, t, u-.016), (k-s*.06, t-.01, u-.016)], .006, METAL, n=6)
    _rail(m, a-.017, b+.017, y, h-.025, .029)
    # Continuous x coordinates keep stripes registered across seams and skirt.
    panels = min(12, max(1, round((b-a)/1.16)))
    rows = []
    for j in range(9):
        t = 1-j/8
        row = []
        for i in range(8*panels+1):
            sag = (.012+.023*math.sin(math.pi*i/8)**2)*math.sin(math.pi*t)*out
            row.append((a+(b-a)*i/(8*panels), y0-reach*t-(sag if roller else 0), z-drop*t-(0 if roller else sag)))
        rows.append(row)
    sl = math.hypot(reach, drop)
    skin(m, rows, look, (0, .003, 0) if roller else (0, 0, -.003),
         [[(x, sl*j/8) for x, _, _ in row] for j, row in enumerate(rows)])
    for i in range(0, 8*panels+1, 8):
        m.tube([row[i] for row in rows], .004, CREAM, n=6, caps=CAPS)
    if not roller:
        _skirt(m, a, b, y-.014, h-.046, look, seed, old)
