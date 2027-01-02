"""What the wall has round an opening (task 1018c): the reveal, lintels, ledges, surrounds, and what hangs over a door."""

from __future__ import annotations

import math

from .mesh import outline, rise

WALL = ("wall", "{wall}")
TRIM = ("trim", "{trim}")
FRAME = ("frame", "{frame}")
IRON = ("frame", "iron black")
BRICK, COURSE = 0.21, 0.0625                    # 1018b's brick, in metres of its pattern


def reveal(op) -> None:
    """The hole's own sides, from the wall's face to the frame. ``top`` = 0: the drawing lets the wall's pattern run on."""
    op.tag("reveal")
    if op.depth < .004:
        return
    pts = op.shape()
    n = len(pts)
    run = 0.0
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        s = math.dist(a, b)
        if s < 1e-6:
            continue
        up = abs(a[0] - b[0]) < 1e-6
        if up:                                                      # an upright side: the courses go round the corner
            out = 1 if a[0] > op.w / 2 else -1
            uv = [(a[0], a[1]), (b[0], b[1]), (b[0] + out * op.depth, b[1]), (a[0] + out * op.depth, a[1])]
        else:
            u, v = (b[1] - a[1]) / s * op.depth, (a[0] - b[0]) / s * op.depth
            uv = [(a[0], a[1]), (b[0], b[1]), (b[0] + u, b[1] + v), (a[0] + u, a[1] + v)]
        look = ("sill", "stone grey") if i == 0 and op.kind in ("door", "gate", "balcony") else WALL
        op.body.face([(a[0], 0, a[1]), (b[0], 0, b[1]), (b[0], op.depth, b[1]), (a[0], op.depth, a[1])], look, uv, top=0.0)
        run += s


def section(m, x0, x1, profile, look, skip=()):
    """Extrude a clockwise y,z section, with the last point joined to the first."""
    a = [(x0, *p) for p in profile]
    b = [(x1, *p) for p in profile]
    m.face(a, look)
    m.face(b[::-1], look)
    for k in range(len(a)):
        if k not in skip:
            j = (k + 1) % len(a)
            m.face([a[k], b[k], b[j], a[j]], look)


TREAD_CAP = .017  # recess the seat by this much so the finished stone meets the floor


def _landing(op):
    """Continue the existing top casting out into a clear forecourt."""
    style = op.words.get("_step")
    if not style or op.kind != "door" or op.words.get("back") or not .09 <= op.floor <= .24:
        return False
    a, b = op.words.get("leaf_x") or (0, op.w)
    left, right = min(.14, max(0., op.left - .02)), min(.14, max(0., op.right - .02))
    a, b = a - left, b + right
    m = op.shared
    op.tag("step")
    stone = ("sill", "stone grey")
    if style == "wrap":
        if min(op.left - left, op.right - right) < .31:
            return False
        for x in (a - .30, b):
            m.box(x, x + .30, -.34, 0, -op.floor - .06, -.05, stone, skip="du")
            section(m, x, x + .30, [(0, -.05), (-.34, -.05), (-.34, -.01), (0, -.006)], stone)
        m.box(a - .30, b + .30, -.63, -.34, -op.floor - .06, -.05, stone, skip="du")
        section(m, a - .30, b + .30, [(-.34, -.05), (-.64, -.05), (-.64, -.014), (-.34, -.01)], stone)
        if op.close:
            section(m, a, b, [(0, -TREAD_CAP), (-.34, -TREAD_CAP), (-.34, -.01), (0, 0)], stone)
        return True
    m.box(a + .015, b - .015, -.88, -.32, -op.floor - .06, -.05, stone, skip="du")
    if not op.close:
        m.box(a, b, -.90, -.34, -.05, -.006, stone)
        return False
    # Match the casting at the first joint. Twelve millimetres fall over 900.
    def cap(x, u, front, back):
        seat = -.05 if back else -TREAD_CAP
        section(m, x, u, [(back, seat), (front, seat), (front, front / 75), (back, back / 75)], stone)

    if style == "slab" or b - a < .84:
        cap(a, b, -.34, 0)
        cap(a, b, -.90, -.34)
    else:
        _mat(m, a, b, cap, stone)
    m.box(a, b, -.010, 0, 0, .002, ("dark", ""))
    return True


def _mat(m, a, b, cap, stone):
    """A removable grate on side seats above a recessed, draining tray."""
    x = (a + b - .75) / 2
    for lo, hi in ((a, x), (x + .75, b)):
        cap(lo, hi, -.34, 0)
        cap(lo, hi, -.90, -.34)
    cap(x, x + .75, -.34, 0)
    # The front margin bridges two open weeps. Leave the low edge
    # of the sloped pan open beneath it.
    for u, v in ((0, .13), (.19, .56), (.62, .75)):
        cap(x + u, x + v, -.90, -.79)
    for u in (.13, .56):
        section(m, x + u, x + u + .06, [(-.79, -.026), (-.90, -.026),
                (-.90, -.012), (-.79, -.79 / 75)], stone)
    section(m, x, x + .75, [(-.34, -.05), (-.79, -.05), (-.79, -.043), (-.34, -.032)], ("dark", ""))
    for u in (x, x + .35, x + .73):
        section(m, u, u + .02, [(-.34, -.032), (-.79, -.043), (-.79, -.023), (-.34, -.023)], IRON)
    for k in range(25):
        front = -.79 + k * .018
        m.box(x, x + .75, front, front + .011, -.023, front / 75 - .001, ("frame", "steel grey"))


def _treads(op):
    """The wearing course on the 50 mm tread cast by doors.steps.

    Keep the seat flat against the casting. The hollow at the front dies
    out towards the riser. No part of the topping extends under the leaf.
    """
    if op.kind not in ("door", "shop") or not .03 <= op.floor <= 1.6:
        return
    age, variant = op.words.get("_masonry", (1, 0))
    op.tag("step")
    a, b = op.words.get("leaf_x") or (0, op.w)
    a -= min(.14, max(0., op.left - .02))
    b += min(.14, max(0., op.right - .02))
    n = max(1, round(op.floor / .18))
    m = op.shared
    for k in range(n):
        z, y = -op.floor * k / n - TREAD_CAP, -.34 - k * .30
        back = 0. if k == 0 else y + .30
        depth = (.0, .004, .011, .012)[age]
        look = ("sill", "stone #aea89a" if age and k == 0 else "stone grey")
        previous = None
        for j in range(13):
            t = j / 12
            x = a + t * (b - a)
            loss = depth * math.exp(-((t - .48 - variant * .009) / .205) ** 2)
            toe = y - .011 + .76 * loss
            profile = [(x, back, z), (x, y, z), (x, y, z - .026), (x, y - .005, z - .026),
                       (x, toe, z - .022), (x, toe, z + .009 - loss), (x, toe + .004, z + .013 - loss),
                       (x, y + .12, z + .015 - loss * .45), (x, back, z + TREAD_CAP)]
            if previous is not None:
                for i in range(1, len(profile) + 1):
                    r = i % len(profile)
                    p, q, u, v = previous[r - 1], profile[r - 1], profile[r], previous[r]
                    # Keep the grain continuous along the whole nosing.
                    for tri in ([p, q, u], [p, u, v]):
                        m.face(tri, look, [(px, py + pz) for px, py, pz in tri])
            if j in (0, 12):
                m.face(profile if not j else profile[::-1], look)
            previous = profile


def around_door(op) -> None:
    if not _landing(op) and op.close:
        _treads(op)
    reveal(op)
    op.draw("lintel", op.word("lintel"))
    op.draw("surround", op.word("surround"))


# ----------------------------------------------------------------------------------------------------------------------
# lintels
# ----------------------------------------------------------------------------------------------------------------------

def _brick(m, pts, y0, y1, k) -> None:
    """One brick on edge: a flat shape, its long way along ``pts[1] - pts[2]``; its pattern is the inside of one brick."""
    u, v = (k * 7 % 23) * BRICK * 2 + .012, (k * 5 % 17) * COURSE * 2 + .009
    n = [(u, v), (u, v + .044), (u + .185, v + .044), (u + .185, v)]
    m.face([(x, y0, z) for x, z in pts], WALL, n)
    for i in range(4):
        a, b = pts[i], pts[(i + 1) % 4]
        m.face([(a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1]), (a[0], y0, a[1])], WALL, n)


def _under(op) -> tuple:
    """How far a lintel may go beyond the opening."""
    return min(.11, max(0.0, op.left - .03)), min(.11, max(0.0, op.right - .03))


def soldier(op) -> None:
    """Bricks on their heads over a straight opening, round an arch when it has one."""
    if rise(op.w, op.h, op.head) > 1e-6:
        arch(op)
        return
    op.tag("lintel")
    a, b = _under(op)
    h = min(.205, op.up - .02)
    if h < .06:
        return
    if not op.full or op.words.get("_repeated"):
        op.body.box(-a, op.w + b, -.008, 0, op.h, op.h + h, WALL, skip="bd")
        f = len(op.body.N) - 4                                       # its front: the pattern turned upright
        k = sum(op.body.N[:f])
        op.body.UV[k:k + 4] = [(0.0, -a), (0.0, op.w + b), (h, op.w + b), (h, -a)]
        return
    style = op.words.get("_head") if op.close else None
    if style == "pads" and min(op.left, op.right) >= .20 and h >= .18:
        for x in (-.18, op.w):
            op.body.box(x, x + .18, -.04, 0, op.h, op.h + .18, TRIM, skip="b")
        a = b = 0.
    if style == "toe" and h > .12:
        section(op.body, -a, op.w + b, [(0, op.h), (-.075, op.h), (-.075, op.h + .012),
                (-.019, op.h + .012), (-.019, op.h + .065), (0, op.h + .065)], ("frame", "steel dark"))
        op.body.box(-a, op.w + b, -.011, 0, op.h + .065, op.h + h, TRIM, skip="b")
        return
    if op.close:
        # Recessed bed for the perps and the exposed toe of the support angle.
        op.body.box(-a, op.w + b, -.006, 0, op.h, op.h + h, ("sill", "stone #86786d"), skip="b")
        op.body.box(-a, op.w + b, -.016, -.006, op.h, op.h + .004, ("frame", "steel dark"))
    if style == "relief" and op.up >= h + .29 and min(a, b) > .075:
        # A shallow second ring. The wall is visible through the lunette.
        for j in range(15):
            def arc(t, outer):
                return (-a + (op.w + a + b) * t, op.h + h + .006 + .4 * t * (1-t) + outer)
            lo, hi = (j + .04) / 15, (j + .96) / 15
            _brick(op.body, [arc(lo, 0), arc(hi, 0), arc(hi, .15), arc(lo, .15)], -.022, 0, j)
    n = max(3, round((op.w + a + b) / .0745))
    p = (op.w + a + b) / n
    for k in range(n):
        x = -a + p * k
        if op.close:
            if style == "soldiers" and h > .17:
                for dz in (.005, h / 2 + .006):
                    op.body.box(x + .005, x + p - .005, -.018, -.006, op.h + dz,
                                op.h + dz + h / 2 - .012, WALL, skip="b")
                continue
            if style == "skew" and min(a, b) > .08:
                left = x + .075 * (1 - 2 * k / n)
                right = x + p + .075 * (1 - 2 * (k + 1) / n)
            else:
                left, right = x, x + p
            pts = [(left + .005, op.h + .005), (right - .005, op.h + .005),
                   (x + p - .005, op.h + h - .002), (x + .005, op.h + h - .002)]
            _brick(op.body, pts, -.015 - .001 * (k % 3), -.006, k)
            continue
        _brick(op.body, [(x + .005, op.h + .003), (x + p - .005, op.h + .003), (x + p - .005, op.h + h), (x + .005, op.h + h)], -.007, 0, k)


def arch(op, key=False) -> None:
    """Bricks round an arched head."""
    s = rise(op.w, op.h, op.head)
    if s <= 1e-6:
        soldier(op)
        return
    op.tag("lintel")
    r = min(.205, op.up - .02, op.left - .02 if op.head in ("round", "pointed") else 1.0, op.right - .02 if op.head in ("round", "pointed") else 1.0)
    if r < .05:
        return
    long = math.pi * op.w / 2 if op.head != "segment" else op.w * 1.06
    n = max(6, round(long / .08)) if op.full else 8
    n = op.arc if op.close else n + n % 2
    inn, out = outline(op.w, op.h, op.head, 0.0, 0.0, n)[2:], outline(op.w, op.h, op.head, -r, 0.0, n)[2:]
    if op.head == "segment":                                         # its stones stand square to the arc, not to the frame
        c = op.h + (op.w * op.w / 4 - s * s) / (2 * s) * -1
        out = [(x + (x - op.w / 2) / math.dist((x, z), (op.w / 2, c)) * r, z + (z - c) / math.dist((x, z), (op.w / 2, c)) * r) for x, z in inn]
    for k in range(len(inn) - 1):
        a, b, c, d = inn[k + 1], inn[k], out[k], out[k + 1]          # a … b the foot, left to right
        if op.full:
            t = .055
            a2, b2 = _on(a, b, t), _on(b, a, t)
            c2, d2 = _on(c, d, t), _on(d, c, t)
            _brick(op.body, [a2, b2, c2, d2], -.007, 0, k)
        else:
            op.body.face([(a[0], -.007, a[1]), (b[0], -.007, b[1]), (c[0], -.007, c[1]), (d[0], -.007, d[1])], WALL, [(0, 0), (0, .06), (r, .06), (r, 0)])
            op.body.face([(d[0], -.007, d[1]), (c[0], -.007, c[1]), (c[0], 0, c[1]), (d[0], 0, d[1])], WALL)
    if op.close and op.words.get("_head") == "spring" and min(op.left, op.right) > .17:
        for x in (-.15, op.w):
            op.body.box(x, x + .15, -.035, 0., op.h - s - .10, op.h - s + .05, TRIM)
    if key:
        w0, w1, z0, z1 = .07, .1, op.h - .01, op.h + min(r + .05, op.up - .01)
        op.body.slab([(op.w / 2 - w0, z0), (op.w / 2 + w0, z0), (op.w / 2 + w1, z1), (op.w / 2 - w1, z1)], -.045, 0, TRIM)


def _on(a, b, t):
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def keystone(op) -> None:
    arch(op, True) if rise(op.w, op.h, op.head) > 1e-6 else _beam(op, TRIM, .2, .014, key=True)


def _beam(op, look, h, out, key=False) -> None:
    op.tag("lintel")
    if rise(op.w, op.h, op.head) > 1e-6:
        r = min(h * .8, op.up - .02, max(.0, op.left - .02), max(.0, op.right - .02))
        if r > .04:
            o, i = op.shape(-r, op.spring), op.shape(0.0, op.spring)
            op.body.ring(o, i, -out, 0, look, out=True, open_=(0,))
        return
    a, b = min(.15, max(0.0, op.left - .03)), min(.15, max(0.0, op.right - .03))
    h = min(h, op.up - .02)
    if h > .04:
        if op.close:
            out += .015
            section(op.body, -a, op.w + b, [(0, op.h), (-out + .005, op.h), (-out, op.h + .005),
                    (-out, op.h + h - .006), (-out + .006, op.h + h), (0, op.h + h)], look, skip=(5,))
        else:
            op.body.box(-a, op.w + b, -out, 0, op.h, op.h + h, look, skip="b")
        if key:
            op.body.slab([(op.w / 2 - .07, op.h - .02), (op.w / 2 + .07, op.h - .02), (op.w / 2 + .1, op.h + h + .03), (op.w / 2 - .1, op.h + h + .03)], -out - .03, -out, TRIM)


def stone(op) -> None:
    _beam(op, TRIM, .22, .014)


def concrete(op) -> None:
    _beam(op, TRIM, .15, .010)


def timber(op) -> None:
    _beam(op, ("beam", "timber dark"), .17, .012)


# ----------------------------------------------------------------------------------------------------------------------
# ledges
# ----------------------------------------------------------------------------------------------------------------------

def _ledge_room(op) -> tuple:
    s = float(op.word("surround_w", .12)) if op.word("surround") not in ("none",) else 0.0
    e = max(.055, s + .03 if s else 0.0)
    return min(e, max(0.0, op.left - .01)), min(e, max(0.0, op.right - .01))


def _sloped(op, look, t, out, fall=.018, m=None, x0=None, x1=None) -> None:
    """A ledge whose upper side falls outwards, with a nose."""
    a, b = _ledge_room(op)
    x0, x1 = -a if x0 is None else x0, op.w + b if x1 is None else x1
    m = m or op.body
    style = op.words.get("_sill") if op.close else None
    if style == "ears":
        for end, room in ((False, op.left), (True, op.right)):
            if room < .12:
                continue
            x = x1 if end else x0 - .055
            if (x + .055 - op.w if end else -x) <= room:
                section(m, x, x + .055, [(.09, -t), (-out, -t), (-out, -fall), (.09, -.004)], look)
    y1 = op.depth + .002
    p = [(-out, -t - fall), (0.0, -t), (0.0, -fall * .3), (-out, -fall)]
    if op.close:
        # The water stop is cut into the underside. Keep it behind the lip
        # and outside the face of the masonry, including its stone facing.
        nose = -out - .016
        z = -t - fall
        profile = [(0, -t), (nose + .029, z), (nose + .029, z + .007), (nose + .020, z + .007),
                   (nose + .020, z), (nose + .004, z), (nose, z + .004), (nose, -fall - .004),
                   (nose + .004, -fall), (0, -.3 * fall)]
        if style == "tray":
            metal = ("frame", "aluminium grey")
            section(m, x0, x1, [(0, -.032), (nose + .009, -.047), (nose + .009, -.053),
                    (nose, -.053), (nose, -.018), (0, -.005)], metal, skip=(5,))
            for x in (x0, x1 - .006):
                section(m, x, x + .006, [(0, -.005), (nose, -.018), (nose, .010), (0, .023)], metal)
        else:
            section(m, x0, x1, profile, look, skip=(9,))
    else:
        # the part before the wall
        m.face([(x0, -out, p[0][1]), (x1, -out, p[0][1]), (x1, -out, p[3][1]), (x0, -out, p[3][1])], look)
        m.face([(x0, -out, p[3][1]), (x1, -out, p[3][1]), (x1, 0, p[2][1]), (x0, 0, p[2][1])], look)
        m.face([(x0, 0, p[1][1]), (x1, 0, p[1][1]), (x1, -out, p[0][1]), (x0, -out, p[0][1])], look)
        m.face([(x0, 0, p[1][1]), (x0, -out, p[0][1]), (x0, -out, p[3][1]), (x0, 0, p[2][1])], look)
        m.face([(x1, -out, p[0][1]), (x1, 0, p[1][1]), (x1, 0, p[2][1]), (x1, -out, p[3][1])], look)
    # and the one in the hole
    if op.full:
        m.face([(0, 0, p[2][1] + .012), (op.w, 0, p[2][1] + .012), (op.w, y1, .012), (0, y1, .012)], look)
        m.face([(0, 0, p[2][1] - .001), (op.w, 0, p[2][1] - .001), (op.w, 0, p[2][1] + .012), (0, 0, p[2][1] + .012)], look)


def l_stone(op) -> None:
    op.tag("ledge")
    _sloped(op, ("sill", "{sill}"), .07, .055)


def l_concrete(op) -> None:
    op.tag("ledge")
    _sloped(op, ("sill", "concrete grey"), .08, .05)


def l_timber(op) -> None:
    op.tag("ledge")
    _sloped(op, FRAME, .045, .05, m=op.shared)


def l_metal(op) -> None:
    op.tag("ledge")
    _sloped(op, ("frame", "aluminium grey"), .02, .04, m=op.shared)


def l_tile(op) -> None:
    """Glazed or plain tiles laid to fall, one beside the other."""
    op.tag("ledge")
    look = ("sill", "brick #6b3527")
    if not op.full or op.words.get("_repeated"):
        _sloped(op, look, .035, .045, .03)
        return
    a, b = _ledge_room(op)
    n = max(2, round((op.w + a + b) / .15))
    p = (op.w + a + b) / n
    m = op.body
    for k in range(n):
        x0, x1 = -a + p * k + .003, -a + p * (k + 1) - .003
        lo, hi, t = -.045, op.depth, .02
        if op.close and op.words.get("_sill") == "hook":
            section(m, x0, x1, [(lo, -.05), (lo - .004, -.075), (lo - .012, -.075),
                    (lo - .016, -.036), (lo, -.03)], look, skip=(4,))
        z0, z1 = -.03, .006
        if x0 < 0 or x1 > op.w:
            hi, z1 = 0.0, -.03 + .036 * .045 / (.045 + op.depth)
        u, v = (k * 3 % 19) * BRICK * 2 + .02, (k * 5 % 13) * COURSE * 2 + .01
        uv = [(u, v), (u + .13, v), (u + .13, v + .04), (u, v + .04)]
        m.face([(x0, lo, z0), (x1, lo, z0), (x1, hi, z1), (x0, hi, z1)], look, uv)
        m.face([(x0, lo, z0 - t), (x1, lo, z0 - t), (x1, lo, z0), (x0, lo, z0)], look, uv)
        m.face([(x0, 0, z0 - t), (x1, 0, z0 - t), (x1, lo, z0 - t), (x0, lo, z0 - t)], look, uv)
        m.face([(x0, hi, z1), (x0, hi, z1 - t), (x0, lo, z0 - t), (x0, lo, z0)], look, uv)
        m.face([(x1, lo, z0), (x1, lo, z0 - t), (x1, hi, z1 - t), (x1, hi, z1)], look, uv)
    m.box(-a + .004, op.w + b - .004, -.012, 0, -.085, -.035, ("sill", "concrete grey"), skip="bu")


def l_brick(op) -> None:
    """Bricks on edge, their heads out."""
    op.tag("ledge")
    if not op.full:
        _sloped(op, WALL, .1, .035)
        return
    a, b = _ledge_room(op)
    n = max(3, round((op.w + a + b) / .0745))
    p = (op.w + a + b) / n
    for k in range(n):
        x = -a + p * k
        _brick(op.body, [(x + .005, -.105), (x + p - .005, -.105), (x + p - .005, -.004), (x + .005, -.004)], -.035, .0, k)


# ----------------------------------------------------------------------------------------------------------------------
# surrounds
# ----------------------------------------------------------------------------------------------------------------------

def _ring(op, look, w, out, inset=0.0) -> None:
    if op.close:
        out = max(out, .030)  # rubble projects up to 25 mm from the wall
    w0, w1 = w, inset
    free = min(op.left, op.right) - .01
    w0 = min(w0, max(.03, free), max(.03, op.up - .01))
    if w0 <= w1 + .01:
        return
    o, i = op.shape(-w0, 0.0), op.shape(-w1, 0.0)
    m = op.body
    back = -(.030 if op.close else .022) if inset else 0
    m.ring(o, i, -out, back, look, out=True, open_=(0,))
    for a, b in ((-w0, -w1), (op.w + w1, op.w + w0)):                    # its two feet
        m.face([(a, back, 0), (b, back, 0), (b, -out, 0), (a, -out, 0)], look)


def band(op) -> None:
    op.tag("surround")
    _ring(op, TRIM, float(op.word("surround_w", .12)), .022)


def moulded(op) -> None:
    op.tag("surround")
    w = float(op.word("surround_w", .14))
    _ring(op, TRIM, w, .022)
    if op.full:
        _ring(op, TRIM, w, .042, w * .62)
    if op.up > w + .16 and op.head == "flat" and op.kind != "door":         # a small shelf on top
        e = min(.05, max(0.0, min(op.left, op.right) - w - .01))
        z = op.h + w
        op.body.box(-w - e, op.w + w + e, -.10, 0, z + .03, z + .075, TRIM, skip="b")
        op.body.box(-w, op.w + w, -.06, 0, z, z + .03, TRIM, skip="bu")


def quoins(op) -> None:
    op.tag("surround")
    w = min(float(op.word("surround_w", .2)), min(op.left, op.right) - .01)
    if w < .06:
        return
    top = op.spring
    n = max(2, round(top / .3))
    for k in range(n):
        z0, z1 = top * k / n, top * (k + 1) / n
        x = w if k % 2 == 0 else w * .65
        op.body.box(-x, 0, -.02, 0, z0 + .003, z1 - .003, TRIM, skip="b")
        op.body.box(op.w, op.w + x, -.02, 0, z0 + .003, z1 - .003, TRIM, skip="b")
    _beam(op, TRIM, min(.25, w * 1.2), .02)


def s_timber(op) -> None:
    op.tag("surround")
    _ring(op, ("beam", "timber dark"), float(op.word("surround_w", .12)), .02)


# ----------------------------------------------------------------------------------------------------------------------
# over a door
# ----------------------------------------------------------------------------------------------------------------------

def _wide(op, e) -> tuple:
    return -min(e, max(0.0, op.left - .02)), op.w + min(e, max(0.0, op.right - .02))


def canopy(op) -> None:
    """A flat canopy: boards below, a moulded edge, zinc on top, two brackets."""
    op.tag("canopy")
    d = float(op.word("over_d", .8))
    x0, x1 = _wide(op, .32)
    lift = .22 if op.word("lintel") in ("soldier", "stone", "arch") and op.up > .5 else .06
    z = op.h + min(lift, max(.02, op.up - .24))
    t = min(.14, max(.05, op.up - .1))
    m = op.shared
    m.box(x0, x1, -d, 0, z, z + t, FRAME, skip="bu")
    zinc = ("gutter", "zinc grey")
    if op.full:
        m.box(x0 - .02, x1 + .02, -d - .025, 0, z + t * .72, z + t + .012, FRAME, skip="bu")
        m.box(x0 - .025, x1 + .025, -d - .03, 0, z + t + .012, z + t + .03, zinc, skip="b")
        n = max(2, round((x1 - x0) / .09))
        for k in range(1, n):
            x = x0 + (x1 - x0) * k / n
            m.face([(x + .003, -d + .02, z - .001), (x - .003, -d + .02, z - .001), (x - .003, -.0, z - .001), (x + .003, 0, z - .001)], ("dark", ""))
        for x in (x0 + .07, x1 - .07):                                   # the brackets: a strut to the wall
            m.box(x - .025, x + .025, -d * .72, 0, z - .05, z, FRAME, skip="bu")
            m.box(x - .025, x + .025, -.05, 0, z - d * .62, z - .05, FRAME, skip="bu")
            q = [(-d * .66, z - .05), (-d * .56, z - .05), (-.05, z - d * .50), (-.05, z - d * .60)]
            for s, xx in ((1, x - .02), (-1, x + .02)):
                pts = [(xx, y, zz) for y, zz in q]
                m.face(pts if s > 0 else pts[::-1], FRAME)
            for i, j in ((1, 2), (3, 0)):
                m.face([(x - .02, *q[i]), (x - .02, *q[j]), (x + .02, *q[j]), (x + .02, *q[i])][::-1], FRAME)
    else:
        m.face([(x0, -d, z + t), (x1, -d, z + t), (x1, 0, z + t), (x0, 0, z + t)], zinc)


def _little_roof(op, x0, x1, d, z, pitch, front_look) -> None:
    """A gabled roof on two beams, its gable to the street."""
    m, body = op.shared, op.body
    w = x1 - x0
    h = math.tan(math.radians(pitch)) * w / 2
    c = (x0 + x1) / 2
    t = .06
    sl = math.hypot(w / 2, h)
    roof, dark = ("roof", "{roof}"), FRAME
    for s in (-1, 1):
        e = x0 if s < 0 else x1
        q = [(e, -d, z), (e, 0, z), (c, 0, z + h), (c, -d, z + h)] if s < 0 else [(e, 0, z), (e, -d, z), (c, -d, z + h), (c, 0, z + h)]
        uv = [(d, 0), (0, 0), (0, sl), (d, sl)] if s < 0 else [(0, 0), (d, 0), (d, sl), (0, sl)]
        up = [(x, y, zz + t) for x, y, zz in q]
        body.face(up[::-1] if s < 0 else up[::-1], roof, uv[::-1], top=sl)
        m.face(q, dark)
        m.face([(e, -d, z), (e, -d, z + t), (e, 0, z + t), (e, 0, z)] if s < 0 else [(e, 0, z), (e, 0, z + t), (e, -d, z + t), (e, -d, z)], dark)
        a, b = ((e, z), (c, z + h)) if s < 0 else ((c, z + h), (e, z))
        m.face([(a[0], -d, a[1]), (b[0], -d, b[1]), (b[0], -d, b[1] + t), (a[0], -d, a[1] + t)], dark)
    m.face([(x0 + .04, -d + .05, z), (x1 - .04, -d + .05, z), (c, -d + .05, z + h - .04)], front_look)


def porch(op) -> None:
    """Two posts and a small roof with its gable to the street."""
    op.tag("porch")
    d = max(.6, float(op.word("over_d", 1.0)))
    x0, x1 = _wide(op, .26)
    m = op.shared
    pitch = 38.0
    z = op.h + .03
    room = op.up - .15
    pitch = min(pitch, math.degrees(math.atan2(max(.12, room - .1), (x1 - x0) / 2)))
    g = -op.floor - .1
    s = .045
    for x in (x0 + s + .03, x1 - s - .03):
        m.box(x - s, x + s, -d + .03, -d + .03 + 2 * s, g, z - .1, FRAME, skip="du")
        if op.full:
            m.box(x - s - .015, x + s + .015, -d + .015, -d + .045 + 2 * s, g, g + .35, FRAME, skip="d")
    for y0, y1, xa, xb in ((-d + .03, -d + .12, x0, x1), ):
        m.box(xa, xb, y0, y1, z - .1, z, FRAME, skip="u")
    for x in (x0, x1 - .09):
        m.box(x, x + .09, -d + .12, 0, z - .1, z, FRAME, skip="fbu")
    _little_roof(op, x0 - .06, x1 + .06, d + .06, z, pitch, FRAME)


def pediment(op) -> None:
    op.tag("canopy")
    s = float(op.word("surround_w", .16)) if op.word("surround") != "none" else .08
    x0, x1 = _wide(op, s + .1)
    z = op.h + min(s, max(0, op.up - .4))
    h = min((x1 - x0) * .2, max(.06, op.up - s - .2))
    d = .16
    b = op.body
    b.box(x0, x1, -d, 0, z, z + .09, TRIM, skip="b")
    c = (x0 + x1) / 2
    z += .09
    b.slab([(x0 + .05, z), (x1 - .05, z), (c, z + h)], -d * .45, 0, TRIM, open_=(0,))
    for q in ([(x0, z), (x0 + .16, z), (c, z + h), (c, z + h + .07)], [(x1 - .16, z), (x1, z), (c, z + h + .07), (c, z + h)]):
        b.slab(q, -d, 0, TRIM)


def cornice(op) -> None:
    op.tag("canopy")
    s = float(op.word("surround_w", .16)) if op.word("surround") != "none" else .06
    x0, x1 = _wide(op, s + .1)
    z = op.h + min(s, max(0, op.up - .3))
    b = op.body
    b.box(x0 + .06, x1 - .06, -.07, 0, z, z + .07, TRIM, skip="bu")
    b.box(x0 + .03, x1 - .03, -.14, 0, z + .07, z + .12, TRIM, skip="bu")
    b.box(x0, x1, -.20, 0, z + .12, z + .17, TRIM, skip="b")
    if op.full:
        for x in (x0 + .1, x1 - .22):
            b.box(x, x + .12, -.12, 0, z - .16, z + .07, TRIM, skip="bu")


def hood(op) -> None:
    """A lean-to of tiles on two brackets."""
    op.tag("canopy")
    d = min(1.0, float(op.word("over_d", .8)))
    x0, x1 = _wide(op, .3)
    z = op.h + .05
    h = min(d * .6, max(.1, op.up - .25))
    m = op.shared
    sl = math.hypot(d, h)
    t = .05
    op.body.face([(x0, -d, z + t), (x1, -d, z + t), (x1, 0, z + h + t), (x0, 0, z + h + t)], ("roof", "{roof}"),
                 [(0, 0), (x1 - x0, 0), (x1 - x0, sl), (0, sl)], top=sl)
    m.face([(x1, -d, z), (x0, -d, z), (x0, 0, z + h), (x1, 0, z + h)], FRAME)
    m.box(x0, x1, -d - .002, -d + .0, z - .06, z + t, FRAME, skip="b")
    for x, s in ((x0, -1), (x1, 1)):
        q = [(x, -d, z), (x, 0, z + h), (x, 0, z + h + t), (x, -d, z + t)]
        m.face(q if s < 0 else q[::-1], FRAME)
    for x in (x0 + .06, x1 - .06):
        m.box(x - .03, x + .03, -d * .85, 0, z - .06, z, FRAME, skip="b")
        m.box(x - .03, x + .03, -.06, 0, z - .55, z - .06, FRAME, skip="bu")
        if op.full:
            m.tube([(x, -d * .75, z - .06), (x, -.05, z - .5)], .028, FRAME, n=4)


PIECES = {
    "lintel/soldier": soldier, "lintel/arch": arch, "lintel/keystone": keystone, "lintel/stone": stone, "lintel/concrete": concrete,
    "lintel/timber": timber,
    "ledge/stone": l_stone, "ledge/concrete": l_concrete, "ledge/timber": l_timber, "ledge/metal": l_metal, "ledge/tile": l_tile, "ledge/brick": l_brick,
    "surround/band": band, "surround/moulded": moulded, "surround/quoins": quoins, "surround/timber": s_timber,
    "over/canopy": canopy, "over/porch": porch, "over/pediment": pediment, "over/cornice": cornice, "over/hood": hood,
}
