"""What makes a British house of the thirties (task 1018c, style ``gb_thirties``): the two-storey bay with hung tiles or mock
timbering between its windows, the arched brick porch, the sunburst in the door and the gate, a gabled hood on oak brackets, a big
stack with tall pots, a low garden wall with piers. How a piece is written: ``tasks/1018/DRAW-API.md``."""

from __future__ import annotations

import math

from . import WHAT
from . import around as A
from . import boxes as BX
from .mesh import Mesh, rise
from .windows import pane

TILE = ("wall", "wall_tiles red")
PLASTER = ("wall", "render_smooth white")
BLACK = ("beam", "timber black")
BRICK = ("base", "{base}")
LEAF = ("door", "{door}")
COPING = ("sill", "brick #6b3527")
CEMENT = ("sill", "concrete grey")
STONE = ("sill", "stone grey")
POTS = (("ridge", "tiles_flat orange"), ("ridge", "tiles_flat yellow"))


# ----------------------------------------------------------------------------------------------------------------------
# the bay: 1018c's bay window, dressed between the storeys
# ----------------------------------------------------------------------------------------------------------------------

def _bay(form: str):
    """The core's bay in this form; what lies between its window and the one above it wears the style's ``apron``."""
    def piece(op) -> None:
        said = op.words
        to, apron = float(said.get("to", 0.0)), op.word("apron")
        dressed = apron in APRONS and to > op.h + .25
        op.words = {**said, "box": {**said["box"], "form": form}, **({"to": op.h + .08} if dressed else {})}
        BX.box(op)
        if dressed:
            pts, _d = BX._bay(op)
            op.tag("tiles" if apron == "hung_tiles" else "timber")
            APRONS[apron](op, pts, op.h + .063, to - .003)
        op.words = said
    return piece


def _course(m, pts, za, zb, ea, eb, look) -> None:
    """One course round the bay: ``ea`` metres proud at its foot, ``eb`` at its top."""
    run = 0.0
    a, b = BX._out(pts, ea), BX._out(pts, eb)
    for k in range(len(pts) - 1):
        s = math.dist(pts[k], pts[k + 1])
        m.face([(*a[k], za), (*a[k + 1], za), (*b[k + 1], zb), (*b[k], zb)], look, [(run, za), (run + s, za), (run + s, zb), (run, zb)])
        run += s


def _under(m, pts, z, inner, outer, look) -> None:
    """The underside between two lines round the bay."""
    a, b = BX._out(pts, inner) if inner else pts, BX._out(pts, outer)
    for k in range(len(pts) - 1):
        m.face([(*a[k], z), (*a[k + 1], z), (*b[k + 1], z), (*b[k], z)], look)


def hung_tiles(op, pts, z0, z1) -> None:
    """Plain tiles in courses that lap over each other, kicked out at the foot to throw the rain off the window's head."""
    m = op.body
    kick = min(.055, max(0.0, op.left - .10), max(0.0, op.right - .10))

    def lean(z):
        return kick * max(0.0, 1 - (z - z0) / .32) ** 2
    if not op.full:
        z = min(z1, z0 + .2)
        _course(m, pts, z0, z, .02 + kick, .02, TILE)
        _course(m, pts, z, z1, .02, .02, TILE)
        _under(m, pts, z0, 0.0, .02 + kick, TILE)
        return
    n = max(2, round((z1 - z0) / .10))
    top = 0.0
    for k in range(n):
        za, zb = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n
        ea, eb = lean(za) + .030, lean(zb) + .013
        _under(m, pts, za, top, ea, TILE)
        _course(m, pts, za, zb, ea, eb, TILE)
        top = eb


def _post(m, before, c, after, w, e, z0, z1, look, sides) -> None:
    """A post round a corner of the bay: ``w`` metres along both sides, ``e`` proud."""
    def side(p, q):
        s = math.dist(p, q)
        return (q[0] - p[0]) / s, (q[1] - p[1]) / s
    d, g = side(before, c), side(c, after)
    n, o = (d[1], -d[0]), (g[1], -g[0])
    k = e / max(.3, 1 + n[0] * o[0] + n[1] * o[1])
    mid = (c[0] + (n[0] + o[0]) * k, c[1] + (n[1] + o[1]) * k)
    p, q = (c[0] - d[0] * w, c[1] - d[1] * w), (c[0] + g[0] * w, c[1] + g[1] * w)
    line = [p, (p[0] + n[0] * e, p[1] + n[1] * e), mid, (q[0] + o[0] * e, q[1] + o[1] * e), q]
    if not sides:
        line = line[1:-1]
    for a, b in zip(line, line[1:]):
        m.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], look)


def timbered(op, pts, z0, z1) -> None:
    """Mock Tudor: white panels between black boards."""
    m = op.shared
    BX._skirt(op.body, pts, z0, z1, PLASTER)
    e, r = .022, .11
    for a, b in ((z0, z0 + r), (z1 - r, z1)):
        if op.full:
            BX._ledge(m, pts, a, b, e, BLACK)
        else:
            _course(m, pts, a, b, e, e, BLACK)
    for k in range(1, len(pts) - 1):
        _post(m, pts[k - 1], pts[k], pts[k + 1], .05, e - .003, z0 + r, z1 - r, BLACK, op.full)
    for p, q in zip(pts, pts[1:]):
        s = math.dist(p, q)
        n = int(s / .42)
        d = ((q[0] - p[0]) / s, (q[1] - p[1]) / s)
        for k in range(1, n):
            x = s * k / n
            a, b = [(p[0] + d[0] * t, p[1] + d[1] * t) for t in (x - .045, x + .045)]
            m.plank(a, b, -e + .003, 0.0, z0 + r, z1 - r, BLACK, skip="bud" if op.full else "budlr")


APRONS = {"hung_tiles": hung_tiles, "timbered": timbered}


# ----------------------------------------------------------------------------------------------------------------------
# the door: its arch, its leaf, its hood
# ----------------------------------------------------------------------------------------------------------------------

def _brick(m, q, y, look, k) -> None:
    """A brick on edge that stands ``y`` proud; its pattern is the inside of one brick."""
    u, v = (k * 7 % 23) * .42 + .012, (k * 5 % 17) * .125 + .009
    uv = [(u, v), (u, v + .044), (u + .085, v + .044), (u + .085, v)]
    m.face([(x, -y, z) for x, z in q], look, uv)
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]
        m.face([(a[0], 0, a[1]), (b[0], 0, b[1]), (b[0], -y, b[1]), (a[0], -y, a[1])], look, uv)


def porch_arch(op) -> None:
    """Two rings of brick on edge round the porch's arch, on toothed jambs down to the ground."""
    room = min(op.up, op.left, op.right) - .02
    if op.head != "round" or room < .13:
        A.arch(op)
        return
    op.tag("lintel")
    m, g, s = op.body, -op.floor, rise(op.w, op.h, op.head)
    cz, c, r0 = op.h - s, op.w / 2, op.w / 2
    rings = 2 if room >= .22 else 1
    out = .105 * rings
    if not op.full:
        a, b = op.shape(-out, g), op.shape(0.0, g)
        m.ring(a, b, -.014, 0, BRICK, y_in=-.014, out=True, open_=(0,))
        return
    # Both the ring and its toothed jambs must clear the facing bricks.
    proud = .008 if op.close else 0.
    for ring in range(rings):
        lo, hi = r0 + .105 * ring + .004, r0 + .105 * (ring + 1) - .004
        n = max(8, round(math.pi * lo / .078))
        for k in range(n):
            w = [math.pi * (1 - (k + t) / n) for t in (.05, .95)]
            q = [(c + r * math.cos(x), cz + r * math.sin(x)) for r, x in ((lo, w[0]), (lo, w[1]), (hi, w[1]), (hi, w[0]))]
            _brick(m, q, proud + .010 + .008 * ring, BRICK, k + 31 * ring)
    n = max(2, round((cz - g) / .30))                                    # the jambs: a long and a short stone in turn
    for k in range(n):
        za, zb = g + (cz - g) * k / n, g + (cz - g) * (k + 1) / n
        w = out if k % 2 else max(.105, out - .105)
        for x0, x1, no in ((-w, 0.0, "br"), (op.w, op.w + w, "bl")):
            # A tall box normally runs its texture along its longest side.
            # The jamb instead continues the horizontal courses of the wall.
            front = -.012 - proud
            m.box(x0, x1, front, 0, za, zb, BRICK, skip=no + "f")
            q = [(x0, za), (x1, za), (x1, zb), (x0, zb)]
            m.face([(x, front, z) for x, z in q], BRICK, q, top=0.)


def sunburst(op, x0, x1, z1, y) -> None:
    """A leaf with the rising sun in its upper half: rays of wood before frosted glass, three tall fields below."""
    m, w = op.shared, x1 - x0
    st = min(.105, w * .16)
    zg = z1 * .50
    a, b, t = x0 + st, x1 - st, z1 - st
    c, low = (a + b) / 2, zg
    op.tag("door")
    rays = 7 if op.full else 5
    ends = []
    for k in range(rays):                                                # from the sun to the edge of the glass
        w0 = math.pi * (k + .5) / rays
        dx, dz = math.cos(w0), math.sin(w0)
        far = min((b - c) / abs(dx) if abs(dx) > 1e-6 else 1e9, (t - low) / dz)
        ends.append((dx, dz, far))
    r = min(.12, (b - a) * .2)
    sun = [(c + r * math.cos(math.pi * k / 6), low + r * math.sin(math.pi * k / 6)) for k in range(7)]

    def ray(dx, dz, near, far, h):
        return [(c + dx * near + dz * h, low + dz * near - dx * h), (c + dx * far + dz * h, low + dz * far - dx * h),
                (c + dx * far - dz * h, low + dz * far + dx * h), (c + dx * near - dz * h, low + dz * near + dx * h)]
    glass = [(a, low), (b, low), (b, t), (a, t)]
    if not op.full:
        m.ring([(x0, 0), (x1, 0), (x1, z1), (x0, z1)], glass, y, y, LEAF)
        for dx, dz, far in ends:
            m.face([(x, y - .003, z) for x, z in ray(dx, dz, r * .8, far, .014)], LEAF)
        m.face([(x, y - .006, z) for x, z in sun], LEAF)
        pane(op, glass, y, ("glass", "frosted"))
        op.tag("door")
        return
    m.face([(x0, y + .001, 0), (x1, y + .001, 0), (x1, y + .001, .01), (x0, y + .001, .01)], ("dark", ""))        # the slit over the step
    f0, f1 = .19, zg - .22                                               # the lower fields, under the rail with the letter box
    m.ring([(x0, zg - .10), (x1, zg - .10), (x1, z1), (x0, z1)], glass, y, y + .024, LEAF)
    m.ring([(x0, .01), (x1, .01), (x1, zg - .10), (x0, zg - .10)], [(a, f0), (b, f0), (b, f1), (a, f1)], y, y + .014, LEAF)
    m.face([(a, y + .014, f0), (b, y + .014, f0), (b, y + .014, f1), (a, y + .014, f1)], LEAF)
    for k in (1, 2):
        x = a + (b - a) * k / 3
        m.box(x - .022, x + .022, y + .002, y + .014, f0, f1, LEAF, skip="bud")
    m.box(x0 + .01, x1 - .01, y - .012, y, zg - .035, zg - .005, LEAF, skip="b")          # the small shelf below the glass
    for dx, dz, far in ends:
        m.slab(ray(dx, dz, r * .8, far + .01, .011), y + .007, y + .022, LEAF, open_=(1, 3))
    m.slab(sun, y + .003, y + .022, LEAF, open_=(6,))
    pane(op, glass, y + .024, ("glass", "frosted"))
    op.tag("door")


def gabled_hood(op) -> None:
    """A steep little gable on curved oak brackets, half-timbered like the big one."""
    if op.head != "flat":
        return                                                           # an arched porch wants nothing over it
    op.tag("porch")
    m = op.shared
    x0, x1 = A._wide(op, .27)
    d = min(1.0, max(.55, float(op.word("over_d", .8))))
    z = op.h + .16
    room = max(.15, op.up - .16 - .14)
    c, half = (x0 + x1) / 2, (x1 - x0) / 2
    pitch = min(50.0, math.degrees(math.atan2(room, half)))
    h = half * math.tan(math.radians(pitch))
    A._little_roof(op, x0, x1, d, z, pitch, PLASTER)
    m.face([(x0, -d + .012, z), (x0, 0, z), (x1, 0, z), (x1, -d + .012, z)], BLACK)      # boards below it
    m.box(x0 + .02, x1 - .02, -d + .01, -d + .045, z - .10, z + .05, BLACK)               # the tie beam
    v = .13 / math.cos(math.radians(pitch))
    for q in ([(x0, z + .06 - v), (c, z + h + .06 - v), (c, z + h + .063), (x0, z + .063)], [(c, z + h + .06 - v), (x1, z + .06 - v), (x1, z + .063), (c, z + h + .063)]):
        m.slab(q, -d - .035, -d - .002, BLACK, back=op.full, open_=() if op.full else (2,))
    if op.full and h > .4:
        for x, w, top in ((c, .04, .97), (c - half * .42, .03, .55), (c + half * .42, .03, .55)):
            m.box(x - w, x + w, -d + .035, -d + .049, z + .05, z + h * top - .04, BLACK, skip="bud")
    low = min(.62, op.h * .3)
    for x in (x0 + .07, x1 - .07):
        if op.full:
            m.box(x - .04, x + .04, -d + .06, 0, z - .10, z, BLACK, skip="bu")
        m.box(x - .04, x + .04, -.07, 0, z - low - .08, z - (.10 if op.full else 0.0), BLACK, skip="bu")
        n = 4 if op.full else 1
        m.tube([(x, -.05 - (d - .22) * (1 - math.cos(math.pi / 2 * k / n)), z - low + (low - .12) * math.sin(math.pi / 2 * k / n)) for k in range(n + 1)], .036, BLACK, n=4, caps=(op.full, op.full))


# ----------------------------------------------------------------------------------------------------------------------
# the stack and the garden wall
# ----------------------------------------------------------------------------------------------------------------------

def tall_pots(sh, m, look, x0, x1, y0, y1, z, w, d) -> None:
    """A stack that steps out below its top, cement sloped up to tall pots of two makes. On a shared wall it is half of one stack:
    it reaches the line between the houses and does not step over it."""
    line = [e[0][0] for i, e in enumerate(sh.edges) if sh.role[i] == "party" and abs(e[0][0] - e[1][0]) < 1e-6]
    a = next((x for x in line if -.001 < x0 - x < .1), None)
    b = next((x for x in line if -.001 < x - x1 < .1), None)
    for gap in ((a, x0), (x1, b)):                                       # the slit between the two halves
        if None not in gap and gap[1] - gap[0] > .002:
            m.box(*gap, y0 + .004, y1 - .004, z - 2.2, z - .001, look, skip="d")

    def slab(e, za, zb, what, skip=""):
        m.box(x0 - e if a is None else a, x1 + e if b is None else b, y0 - e, y1 + e, za, zb, what, skip=skip)
    for e, za, zb in (((.03, -.40, -.32), (.03, -.16, -.08), (.06, -.08, .004)) if sh.full else ((.05, -.16, .004),)):
        slab(e, z + za, z + zb, look)
    X0, X1 = x0 if a is None else a, x1 if b is None else b
    g = z + .07
    foot, top = [(X0, y0), (X1, y0), (X1, y1), (X0, y1)], [(X0 + (.08 if a is None else 0), y0 + .08), (X1 - (.08 if b is None else 0), y0 + .08),
                                                          (X1 - (.08 if b is None else 0), y1 - .08), (X0 + (.08 if a is None else 0), y1 - .08)]
    for k in range(4):
        j = (k + 1) % 4
        m.face([(*foot[k], z + .004), (*foot[j], z + .004), (*top[j], g), (*top[k], g)], CEMENT)
    m.face([(*p, g) for p in top], CEMENT)
    keep = m.tag
    m.tag = m.tag // 64 * 64 + WHAT["pot"]
    long, sides = w >= d, 10 if sh.full else 5
    n = max(1, int(max(w, d) / .27))
    n = min(n, 4)
    for k in range(n):
        t = (k + .5) / n
        x, y = (x0 + w * t, (y0 + y1) / 2) if long else ((x0 + x1) / 2, y0 + d * t)
        u = sh.house.number(f"{sh.p.id}/chimney/pot{k}")
        high, r, clay = .42 + .22 * u, .105, POTS[int(u * 7) % 3 == 0]
        if sh.full:
            q = [(r + .012, z), (r + .012, g + .05), (r - .005, g + .07), (r - .018, g + high - .09), (r + .008, g + high - .07), (r + .008, g + high),
                 (r - .025, g + high), (r - .025, g + high - .07)]
        else:
            q = [(r, z), (r - .01, g + high)]
        m.lathe(q, clay, (x, y), sides, caps=(False, False))
        e, zz = (r - .025, g + high - .065) if sh.full else (r - .01, g + high)
        m.face([(x + e * math.cos(2 * math.pi * (i + .5) / sides), y + e * math.sin(2 * math.pi * (i + .5) / sides), zz) for i in range(sides)], ("dark", ""))
    m.tag = keep


def garden_wall(m, h, a, b, y, left, right) -> None:
    """Knee-high brick with bricks on edge along its top, a pier at the way in and a small gate with a rising sun."""
    t, high = .215, .60
    s = .34
    x0, x1 = a, b
    xa, xb = x0 + (s if left else 0), x1 - (s if right else 0)
    if xb - xa > .05:
        m.box(xa, xb, y, y + t, -.2, high, BRICK, skip="du")
        m.box(xa, xb, y - .025, y + t + .025, high, high + .035, COPING)
        if h.full:
            n = max(1, round((xb - xa) / .077))
            for k in range(n):
                p, q = xa + (xb - xa) * (k + .05) / n, xa + (xb - xa) * (k + .95) / n
                m.box(p, q, y, y + t, high + .035, high + .14, BRICK, skip="d")
        else:
            m.box(xa, xb, y, y + t, high + .035, high + .14, BRICK, skip="d")
    for there, x, d in ((left, x0, (-1, 1)), (right, x1 - s, (1, 1))):
        if not there or x1 - x0 < s + .05:
            continue
        ya, yb = y + t / 2 - s / 2, y + t / 2 + s / 2
        m.box(x, x + s, ya, yb, -.2, 1.0, BRICK, skip="d")
        m.box(x - .035, x + s + .035, ya - .035, yb + .035, 1.0, 1.06, STONE)
        e, top = .035, [(x + s / 2, y + t / 2, 1.17)]
        q = [(x - e + .02, ya - e + .02, 1.06), (x + s + e - .02, ya - e + .02, 1.06), (x + s + e - .02, yb + e - .02, 1.06), (x - e + .02, yb + e - .02, 1.06)]
        for k in range(4):
            m.face([q[k], q[(k + 1) % 4], *top], STONE)
        w = math.radians(24 + 20 * h.number(f"gate{d[0]}"))              # its leaf stands ajar, into the garden
        m.add(_gate(m.tag, h.full), (x + (s + .02 if d[0] > 0 else -.02), y + t / 2, 0.0), (d[0] * math.cos(w), math.sin(w)))


def _gate(tag, full) -> Mesh:
    """One leaf of the garden gate, x from its hinge."""
    m = Mesh(tag)
    w, z0, zm, z1, t = .60, .08, .50, .95, .02
    for x in (0.0, w - .06):
        m.box(x, x + .06, -t, t, z0, z1, LEAF)
    for z in (z0 + .05, zm - .06, z1 - .06):
        m.box(.06, w - .06, -t + .003, t - .003, z, z + .06, LEAF, skip="lr")
    n = 4 if full else 1
    for k in range(n):
        p = (w - .12) / n
        m.box(.06 + p * k + (.004 if full else 0), .06 + p * (k + 1) - (.004 if full else 0), -.009, .009, z0 + .11, zm - .06, LEAF, skip="ud")
    c, high = w / 2, z1 - .06 - zm
    rays = 5 if full else 3
    for k in range(rays):
        v = math.pi * (k + .5) / rays if full else math.pi * (k + 1) / 4
        dx, dz = math.cos(v), math.sin(v)
        far = min((w / 2 - .055) / max(abs(dx), 1e-6), (high + .005) / dz)
        e = .011
        m.slab([(c + dx * .05 + dz * e, zm + dz * .05 - dx * e), (c + dx * far + dz * e, zm + dz * far - dx * e),
                (c + dx * far - dz * e, zm + dz * far + dx * e), (c + dx * .05 - dz * e, zm + dz * .05 + dx * e)], -.008, .008, LEAF, back=True, open_=(1, 3))
    if full:
        m.slab([(c + .085 * math.cos(math.pi * k / 6), zm + .085 * math.sin(math.pi * k / 6)) for k in range(7)], -.012, .012, LEAF, back=True, open_=(6,))
    return m


PIECES = {"box/cant": _bay("slant"), "box/bow": _bay("round"), "lintel/porch_arch": porch_arch, "leaf/sunburst": sunburst,
          "over/gabled_hood": gabled_hood, "chimney/tall_pots": tall_pots, "fence/garden wall": garden_wall}
