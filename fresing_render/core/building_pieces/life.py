"""What people add (task 1018c): 1018a's ``building_life.things``, drawn. On the street version a shape, close by with its parts."""

from __future__ import annotations

import math

from .. import building as B
from .. import building_shape as S
from . import single, terrace as T
from .mesh import Mesh, _cross, normal

FRAME = ("frame", "{frame}")
WHITE = ("frame", "plastic white")
GREY = ("frame", "steel grey")
LEAF = ("plant", "leaves")
CLAY = ("ridge", "tiles_flat orange")
BOARD = ("beam", "timber oak")


def _leaves(m, x0, x1, y0, y1, z0, z1, n, seed=1, size=.05, look=LEAF) -> None:
    """Loose leaves in a box: two sheets folded along their middle, turned every way."""
    r = seed * 7919 + 13

    def rnd():
        nonlocal r
        r = (r * 1103515245 + 12345) & 0x7FFFFFFF
        return r / 0x7FFFFFFF
    for _ in range(n):
        c = (x0 + (x1 - x0) * rnd(), y0 + (y1 - y0) * rnd(), z0 + (z1 - z0) * rnd())
        a, b, s = rnd() * 6.283, (rnd() - .35) * 1.6, size * (.7 + .8 * rnd())
        d = (math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))
        w = (-math.sin(a) * .5, math.cos(a) * .5, .12)
        p, q = tuple(c[i] - d[i] * s for i in range(3)), tuple(c[i] + d[i] * s for i in range(3))
        e, f = tuple(c[i] + w[i] * s for i in range(3)), tuple(c[i] - w[i] * s for i in range(3))
        m.face([p, e, q], look)
        m.face([p, q, f], look)


def flower_box(op, w, which) -> None:
    m = op.shared
    op.tag("flowers")
    if op.close:
        q = Mesh(m.tag)
        w0 = max(.22, w-.08)
        T.planter(q, w0, which, .195, .204, feet=False)
        m.add(q, (.04, -.082, -.22))
        for x in (.04+w0*.15, .04+w0*.85):
            m.box(x-.015, x+.015, -.302, 0, -.195, -.18, GREY, skip="b")
            m.box(x-.015, x+.015, -.302, -.286, -.18, -.104, GREY)
            m.box(x-.023, x+.023, -.022, 0, -.31, -.18, GREY)
            m.tube([(x, -.014, -.277), (x, -.19, -.19)], .009, GREY)
        return
    m.box(.04, w - .04, -.24, -.06, -.20, -.02, BOARD if which else CLAY)
    n = int((130 if op.full else 6) * w)
    _leaves(m, .06, w - .06, -.27, -.05, -.05, .14, n, 3 + which, .045 if op.full else .17)
    _leaves(m, .06, w - .06, -.29, -.06, .02, .17, max(2, n // 3), 9 + which, .035 if op.full else .1, ("cloth", "red" if which else "white"))
    if op.full:
        for x in (.15, w - .15):
            m.box(x - .01, x + .01, -.26, 0, -.215, -.20, GREY, skip="b")


def aircon(op, which) -> None:
    """The outdoor unit on two brackets: 0.8 x 0.55 x 0.3 m."""
    m = op.shared
    op.tag("aircon")
    if op.close:
        _condenser(m, which)
        return
    m.box(0, .8, -.38, -.08, 0, .55, WHITE)
    if op.full:
        c, r = (.31, .27), .21
        ring = [(c[0] + r * math.cos(2 * math.pi * (k + .5) / 16), c[1] + r * math.sin(2 * math.pi * (k + .5) / 16)) for k in range(16)]
        m.face([(x, -.382, z) for x, z in ring], ("dark", ""))
        for k in range(1, 6):
            rr = r * k / 5.5
            m.tube([(c[0] + rr * math.cos(2 * math.pi * j / 16), -.385, c[1] + rr * math.sin(2 * math.pi * j / 16)) for j in range(17)], .003, WHITE, n=3, smooth=False)
        for k in range(9):
            m.box(.58, .76, -.385, -.38, .06 + .05 * k, .075 + .05 * k, GREY, skip="b")
    for x in (.1, .66):
        m.box(x, x + .04, -.36, 0, -.04, 0, GREY, skip="b")
        m.box(x, x + .04, -.03, 0, -.3, -.04, GREY, skip="bu")
    m.tube([(.78, -.12, .1), (.84, -.12, .1), (.84, -.03, .16), (.84, -.03, .7), (.84, 0.0, .72)], .018, WHITE, n=6 if op.full else 3)


def boarded(op, w, h) -> None:
    """Sheets of board screwed over the opening."""
    m = op.shared
    op.tag("boarded")
    n = max(1, round(h / .9))
    for k in range(n):
        m.box(-.03, w + .03, -.047 - .002 * (k % 2), 0, h * k / n + .003, h * (k + 1) / n - .003, ("door", "timber oak"), skip="b")


def broken(op, w, h, which) -> None:
    """A hole in the glass with its points."""
    m = op.shared
    op.tag("glass")
    c, r = (w * (.3 if which else .68), h * .35), min(w, h) * .2
    pts = [(c[0] + r * (.45 if k % 2 else 1.0) * (1 + .3 * math.sin(k * 5.1)) * math.cos(2 * math.pi * k / 14),
            c[1] + r * (.45 if k % 2 else 1.0) * (1 + .3 * math.sin(k * 5.1)) * math.sin(2 * math.pi * k / 14)) for k in range(14)]
    for k in range(14):
        a, b = pts[k], pts[(k + 1) % 14]
        m.face([(c[0], 0, c[1]), (a[0], 0, a[1]), (b[0], 0, b[1])], ("dark", ""))


def washing(op, w, d, which) -> None:
    """Lines before the railing, with towels, shirts and sheets."""
    m = op.shared
    op.tag("washing")
    if op.close:
        _laundry(m, w, d, which)
        return
    colours = ("white", "blue", "white", "red", "cream", "green", "white", "yellow")
    y = -d - .06
    for k, z in enumerate((1.02, .92) if op.full else (1.0,)):
        yy = y - .18 * k
        m.tube([(.05, yy, z), (w - .05, yy, z)], .003 if op.full else .006, WHITE, n=3)
        for x in (.05, w - .05):
            m.box(x - .01, x + .01, yy - .02, -d + .03, z - .01, z + .01, GREY)
        x = .12 + .05 * k
        j = which + 3 * k
        while x < w - .3:
            ww = (.32, .5, .24, .42)[j % 4]
            hh = (.55, .7, .4, .62)[(j + which) % 4]
            ww = min(ww, w - .1 - x)
            look = ("cloth", colours[(j * 3 + which) % 8])
            n = 4 if op.full else 1
            for q in range(n):
                a, b = x + ww * q / n, x + ww * (q + 1) / n
                o, p = (.012 * math.sin(q * 2.2 + j), .012 * math.sin((q + 1) * 2.2 + j)) if op.full else (0, 0)
                m.face([(a, yy + 2 * o, z - hh), (b, yy + 2 * p, z - hh), (b, yy + p, z), (a, yy + o, z)], look, [(a, 0), (b, 0), (b, hh), (a, hh)], smooth=True)
                m.face([(b, yy + 2 * p + .004, z - hh), (a, yy + 2 * o + .004, z - hh), (a, yy + o + .004, z), (b, yy + p + .004, z)], look, [(b, 0), (a, 0), (a, hh), (b, hh)], smooth=True)
            x += ww + .06
            j += 1


def plants(op, w, d, which) -> None:
    m = op.shared
    op.tag("plants")
    if op.close:
        for i in range(min(4, max(1, int(w/.49)))):
            x, y = .29+.48*i, -d+.28
            m.lathe([(.087, -.01), (.121, .218), (.128, .22), (.128, .25), (.112, .25), (.11, .219)],
                    CLAY, (x, y), 16)
            m.lathe([(.11, .22), (.11, .225)], T.BLACK, (x, y), 16)
            T.plant(m, x, y, .225, .18, i+which)
        return
    n = max(2, round(w / .5))
    for k in range(n):
        if (k + which) % 4 == 3:
            continue
        x = .2 + (w - .4) * k / max(1, n - 1)
        y, r = -d + .22, .10 + .03 * ((k + which) % 3)
        h = .2 + .04 * (k % 2)
        m.lathe([(r * .7, 0), (r, h), (r, h + .02)], CLAY, (x, y), 10 if op.full else 4)
        s = .22 + .1 * ((k * 3 + which) % 4)
        _leaves(m, x - r * 1.3, x + r * 1.3, y - r * 1.3, y + r * 1.3, h, h + s, 70 if op.full else 4, k + which + 2, .06 if op.full else .2)


def chairs(op, w, d, which) -> None:
    """A folding chair or two and a small table."""
    m = op.shared
    op.tag("chairs")
    if op.close and d >= .73 and w > .78:
        furniture = Mesh(m.tag)
        T.chair(furniture, .37, -d*.49, 1.53 if w >= 1.43 else .05)
        if w >= 1.43:
            T.table(furniture, .99, -d*.49)
        if w >= 2.08:
            T.chair(furniture, 1.65, -d*.49, -1.52)
        m.add(furniture, (0, 0, -.01))
        return
    look = ("frame", ("timber green", "timber white", "steel black", "timber oak")[which % 4])
    y = -d * .55

    if not op.full:                                                      # from across the street: a seat, a back, a table top
        for x in (.15, w - .55) if w > 1.7 else (.15,) if w > 1.1 else ():
            m.box(x, x + .4, y - .2, y + .2, .40, .45, look, skip="db")
            m.box(x, x + .4, y + .17, y + .2, .45, .85, look, skip="d")
            for a in (x + .02, x + .36):
                m.box(a, a + .02, y - .2, y + .2, 0, .4, look, skip="udb")
        if w > 1.7:
            m.box(w / 2 - .24, w / 2 + .24, y - .24, y + .24, .68, .71, look)
            m.box(w / 2 - .02, w / 2 + .02, y - .02, y + .02, 0, .68, look, skip="udb")
        return

    def chair(x, s):
        r = .012
        for dx in (0, .4):
            for a, b in (((x + dx, y + .2, 0), (x + dx, y - .2, .45)), ((x + dx, y - .2, 0), (x + dx, y + .22, .86))):
                m.tube([a, b], r, look, n=4 if op.full else 3)
        k = 5 if op.full else 1
        for j in range(k):
            a, b = -.2 + .4 * j / k, -.2 + .4 * (j + .8) / k
            m.box(x, x + .4, y + a, y + b, .44, .455, look)
        for z in (.62, .76):
            m.box(x, x + .4, y + .12 + (z - .62) * .45, y + .135 + (z - .62) * .45, z, z + .08, look)
    if w > 1.1 and d > .6:
        chair(.15, 1)
        if w > 1.7:
            chair(w - .55, -1)
            m.lathe([(.02, 0), (.02, .68), (.27, .69), (.27, .71)], look, (w / 2, y), 12 if op.full else 6)


def dish(op, which) -> None:
    """A satellite dish on a short arm; 0 = its foot on the wall or the railing."""
    m = op.shared
    op.tag("dish")
    r, look = .35, (WHITE, GREY)[which % 2]
    m.tube([(0, 0, 0), (0, -.18, 0), (0, -.18, .22)], .018, GREY, n=6 if op.full else 3)
    a, e = math.radians(28), math.radians(30)
    ax = (math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))
    u = (math.cos(a), math.sin(a), 0.0)
    v = _cross(ax, u)
    c = (0, -.24, .26)
    n, k = (40, 9) if op.close else (18, 4) if op.full else (8, 2)
    rows = []
    for j in range(k + 1):
        t = r * j / k
        rows.append([tuple(c[i] + ax[i] * (.10 * (j / k) ** 2) + (u[i] * math.cos(2 * math.pi * q / n) + v[i] * math.sin(2 * math.pi * q / n)) * t for i in range(3)) for q in range(n)])
    for A, C in zip(rows, rows[1:]):
        for q in range(n):
            p = (q + 1) % n
            f = [A[q], A[p], C[p], C[q]] if A is not rows[0] else [A[0], C[p], C[q]]
            if sum(x * y for x, y in zip(normal(f), ax)) < 0:
                f.reverse()
            m.face(f, look, smooth=True)
            m.face([tuple(x - .006 * y for x, y in zip(w, ax)) for w in reversed(f)], look, smooth=True)
    if op.close:
        m.tube(rows[-1]+[rows[-1][0]], .007, look, n=6)
        m.box(-.031, .031, -.032, .014, -.035, .036, GREY)
        m.tube([(0, -.18, .19), tuple(c[j]-.018*ax[j] for j in range(3)), c], .041, GREY, caps=T.CAPS)
        for t in (-.021, .021):
            m.tube([(t, -.032, 0), (t, -.045, 0)], .006, T.BLACK, n=6, caps=T.CAPS)
    tip = tuple(c[i] + ax[i] * .34 for i in range(3))
    m.tube([tuple(c[i] - v[i] * r * .95 + ax[i] * .08 for i in range(3)), tip], .009, GREY, n=4)
    if op.close:
        focus = tuple(tip[j]-.071*ax[j] for j in range(3))
        m.tube([focus, tuple(tip[j]-.099*ax[j] for j in range(3))], .034, WHITE, n=16, caps=T.CAPS)
        m.tube([tip, tuple(c[j]-.95*r*v[j]+.105*ax[j] for j in range(3)),
                (.055, -.26, -.13), (.052, -.13, -.09), (.026, 0, .005)], .005, T.BLACK)
    m.tube([tip, tuple(tip[i] - ax[i] * .08 for i in range(3))], .025, GREY, n=6 if op.full else 3, caps=(True, True))


def sign(op, w, which) -> None:
    """A blank board over a shop: no name, no letters."""
    m = op.shared
    op.tag("sign")
    look = ("frame", ("timber green", "timber black", "timber red", "timber cream", "timber blue", "timber oak")[which % 6])
    m.box(0, w, -.05, 0, 0, .42, look, skip="b")
    if op.full:
        rail = ("frame", "timber cream" if which % 6 != 3 else "timber green")
        for a, b, c, d in ((.03, w - .03, .03, .05), (.03, w - .03, .37, .39), (.03, .05, .05, .37), (w - .05, w - .03, .05, .37)):
            m.box(a, b, -.058, -.05, c, d, rail, skip="b")
        n = max(2, round(w / 1.1))
        for k in range(n):                                               # small lamps over it
            x = w * (k + .5) / n
            m.tube([(x, 0, .50), (x, -.22, .54), (x, -.26, .50)], .009, ("frame", "steel black"), n=5)
            if op.close:
                m.tube([(x, -.02, .50), (x, 0, .50)], .043, T.BLACK, n=16, caps=T.CAPS)
                m.lathe([(.074, .43), (.074, .44), (.028, .486), (.024, .509)], T.BLACK, (x, -.26), 16)
                m.lathe([(.037, .417), (.058, .43)], WHITE, (x, -.26), 16, caps=T.CAPS)
            else:
                m.lathe([(.05, .44), (.02, .50)], ("frame", "steel black"), (x, -.26), 8)
        if op.close and which % 2 == 0:
            _camera(m, w)


# ----------------------------------------------------------------------------------------------------------------------
# on a roof and on a front: drawn straight into the building
# ----------------------------------------------------------------------------------------------------------------------

def _best_slope(sh, c, n) -> list:
    """The slopes at the eaves, the largest first; ``n`` turns the choice."""
    out = [f for f in c.faces if f.kind == "slope" and f.stage == 0 and f.edge >= 0 and sh.role[f.edge] not in ("party", "joint")]
    out.sort(key=lambda f: -sh.n[f.edge])
    return out[:2][::-1] if n > .5 else out[:2]


def _spot(sh, c, i, x0, x1, up0, up1, h=0.0) -> list | None:
    """A rectangle on slope i: x along the eaves, ``up`` along the slope from the wall; None = not all on it."""
    t = c.tan[i]
    s = math.hypot(1, t)
    N = (0.0, -t / s, 1 / s)                                              # in the wall's frame
    out = []
    for x, up in ((x0, up0), (x1, up0), (x1, up1), (x0, up1)):
        q = sh.on(i, x, up / s + N[1] * h, sh.eaves + up * t / s + c.lift + N[2] * h)
        z = c.z(*sh.on(i, x, up / s, 0)[:2])
        if z is None or abs(z - (sh.eaves + up * t / s + c.lift)) > .02:
            return None
        out.append(q)
    return out


def _taken(sh, i, x0, x1) -> bool:
    if any(d["wall"] == i and d["at"] - d["w"] / 2 - .25 < x1 and d["at"] + d["w"] / 2 + .25 > x0 for d in sh.p.roof.dormers):
        return True
    a, o = sh.edges[i][0], sh.d[i]
    for x, y, w, d, _h in sh.p.roof.chimneys:
        u = (x - a[0]) * o[0] + (y - a[1]) * o[1]
        r = max(w, d) / 2 + .1
        if u - r < x1 and u + r > x0:
            return True
    return False


def _slab_on(sh, a, b, look_top, look_side, window=None) -> None:
    """A flat thing between its foot (4 points) and its face."""
    m = sh.m
    m.face(b, look_top, window=window[0] if window else None, pane=window[1] if window else None, uv=[(0, 0), (1, 0), (1, 1), (0, 1)] if window is None and look_top[0] == "panel" else None)
    for k in range(4):
        j = (k + 1) % 4
        m.face([a[k], a[j], b[j], b[k]], look_side)


def on_slope(sh, c, t) -> None:
    if not sh.near:
        return
    if t.what == "solar":
        for f in _best_slope(sh, c, t.number):
            i = f.edge
            if c.tan[i] > 1.9:
                continue
            n = sh.n[i]
            w, h = 1.05, 1.72
            cols = int((n - .6) / w)
            want = 3 + int(t.number * 997) % 6
            done = 0
            for row in range(2):
                y0 = .55 + row * (h + .02)
                for k in range(cols):
                    x0 = (n - cols * w) / 2 + k * w
                    if done >= want or _taken(sh, i, x0, x0 + w):
                        continue
                    a, b = _spot(sh, c, i, x0 + .01, x0 + w - .01, y0, y0 + h, .02), _spot(sh, c, i, x0 + .01, x0 + w - .01, y0, y0 + h, .07)
                    if a and b:
                        sh.tag("solar", f"{sh.p.id}/solar")
                        _slab_on(sh, a, b, ("panel", "solar"), ("frame", "aluminium dark"))
                        done += 1
            if done:
                return
    elif t.what == "roof window":
        for f in _best_slope(sh, c, t.number):
            i = f.edge
            n = sh.n[i]
            w, h = .78, 1.18
            placed = []
            for k in range(1, 6):
                x = n * ((k * .37 + t.number) % 1.0)
                if x < .5 or x + w > n - .5 or _taken(sh, i, x, x + w) or any(abs(x - u) < w + .1 for u in placed):
                    continue
                a, b = _spot(sh, c, i, x, x + w, 1.1, 1.1 + h, .0), _spot(sh, c, i, x, x + w, 1.1, 1.1 + h, .06)
                g = _spot(sh, c, i, x + .07, x + w - .07, 1.17, 1.1 + h - .07, .064)
                if a and b and g:
                    sh.tag("roof window", f"{sh.p.id}/roof window")
                    _slab_on(sh, a, b, ("frame", "aluminium dark"), ("frame", "aluminium dark"))
                    q = [(0, 0), (w - .14, 0), (w - .14, h - .14), (0, h - .14)]
                    sh.m.face(g, ("glass", sh.house.use), q, pane=q, window=(w - .14, h - .14, t.number))
                    placed.append(x)
                    if len(placed) > int(t.number * 10) % 2:
                        return
    elif t.what == "antenna":
        top = max((q for f in c.faces for q in f.points), key=lambda q: q[2])
        others = [q for f in c.faces for q in f.points if q[2] > top[2] - .01]
        far = max(others, key=lambda q: math.dist(q, top))
        for k in (.3 + .4 * t.number, .5, .25, .75, .1, .9):             # beside the chimney, not in it
            x, y = top[0] + (far[0] - top[0]) * k, top[1] + (far[1] - top[1]) * k
            if S.inside_shape((x, y), sh.p.outline, sh.p.yards) and not any(abs(x - q[0]) < q[2] / 2 + .54 and abs(y - q[1]) < q[3] / 2 + .54 for q in sh.p.roof.chimneys):
                break
        else:
            return
        z = top[2] + c.lift
        sh.tag("antenna", f"{sh.p.id}/antenna")
        m, steel = sh.m, ("frame", "aluminium grey")
        n = 6 if sh.full else 3
        m.tube([(x, y, z - .1), (x, y, z + 1.6)], .016, steel, n=n, caps=(False, True))
        dx, dy = (far[0] - top[0], far[1] - top[1]) if math.dist(far, top) > .1 else (1.0, 0.0)
        s = math.hypot(dx, dy)
        dx, dy = dx / s, dy / s
        m.tube([(x - dx * .45, y - dy * .45, z + 1.5), (x + dx * .45, y + dy * .45, z + 1.5)], .009, steel, n=n if sh.full else 3)
        for q in range(8 if sh.full else 4):
            u = -.42 + .84 * q / (7 if sh.full else 3)
            w = .26 - .012 * q
            m.tube([(x + dx * u + dy * w, y + dy * u - dx * w, z + 1.5), (x + dx * u - dy * w, y + dy * u + dx * w, z + 1.5)], .005, steel, n=3, smooth=False)


def on_flat(sh, c, t) -> None:
    """Vents, a hatch, a unit on a flat roof."""
    if not sh.near or t.what != "vents":
        return
    x0, y0, x1, y1 = min(q[0] for q in sh.p.outline), min(q[1] for q in sh.p.outline), max(q[0] for q in sh.p.outline), max(q[1] for q in sh.p.outline)
    z = sh.eaves + .04
    upper = [q.outline for q in sh.b.parts if q.on == sh.p.id]
    def ok(x, y, r):
        return all(S.inside_shape((x + a * r, y + b * r), sh.p.outline, sh.p.yards) and min(S.to_ring((x, y), g) for g in B.rings(sh.p)) > r + .5
                   and not any(S.inside((x + a * r, y + b * r), u) for u in upper) for a in (-1, 1) for b in (-1, 1))
    n = B.number_of(sh.b)
    m = sh.m
    k, there = 0, []
    sh.tag("vents", f"{sh.p.id}/vents")
    while k < 14:
        a, b, w = (B.place_number(n, f"{sh.p.id}/vent{k}{s}") for s in "xyz")
        x, y = x0 + (x1 - x0) * a, y0 + (y1 - y0) * b
        k += 1
        if not ok(x, y, .5) or any(math.dist((x, y), q) < 1.9 for q in there) or any(abs(x - q[0]) < q[2] / 2 + .6 and abs(y - q[1]) < q[3] / 2 + .6 for q in sh.p.roof.chimneys):
            continue
        there.append((x, y))
        if w < .55:
            r = .07 + .05 * w
            m.lathe([(r, z), (r, z + .45), (r * 1.7, z + .47), (r * 1.7, z + .53), (0.0, z + .6)], ("gutter", "zinc grey"), (x, y), 12 if sh.full else 6)
        elif w < .8:
            m.box(x - .45, x + .45, y - .45, y + .45, z, z + .3, ("frame", "aluminium grey"), skip="d")
            m.box(x - .4, x + .4, y - .4, y + .4, z + .3, z + .38, ("panel", "skylight"), skip="d")
        elif ok(x, y, .9) and sh.house.use in ("work", "shop", "public", "store"):
            m.box(x - .8, x + .8, y - .45, y + .45, z + .12, z + 1.15, ("frame", "aluminium grey"))
            for u in (x - .7, x + .6):
                m.box(u, u + .1, y - .45, y + .45, z, z + .12, ("frame", "steel dark"), skip="ud")
        if k > 9:
            break


def on_front(sh, i, t, blocked) -> None:
    if not sh.near:
        return
    n, m = sh.n[i], sh.m
    if t.what == "climber":                                               # leaves over a part of the wall, thinner towards its edge
        sh.tag("climber", f"{sh.p.id}/{i}")
        r = int(t.number * 1e6) + 7

        def rnd():
            nonlocal r
            r = (r * 1103515245 + 12345) & 0x7FFFFFFF
            return r / 0x7FFFFFFF
        cx, w = n * (.15 if t.number < .5 else .85), min(3.0, n * .4)
        high = min(sh.eaves - .5, 2.5 + 4.5 * t.number)
        s0 = .06 if sh.full else .2
        many = int(w * high * (240 if sh.full else 14))
        for _ in range(min(many, 5200 if sh.full else 200)):
            z = high * rnd() ** 1.15
            x = cx + (rnd() - .5) * w * (1.15 - .75 * z / high) * (.7 + .5 * math.sin(z * 2.3 + t.number * 9))
            if not .05 < x < n - .05 or any(a - .02 < x < b + .02 and z0 - .03 < z < z1 + .06 for a, b, z0, z1 in blocked):
                continue
            y, s, a = -.03 - .10 * rnd(), s0 * (.6 + .8 * rnd()), (rnd() - .5) * 2.2
            ux, uz = math.cos(a), math.sin(a)
            tip = .5 * s * (rnd() - .2)
            p = [(x - uz * s * .2, y, z - s * .5), (x + ux * s * .55, y - tip, z + uz * s * .3), (x + uz * s * .2, y - tip * 1.4, z + s * .6), (x - ux * s * .55, y - tip * .6, z - uz * s * .3)]
            m.face([sh.on(i, *q) for q in p], LEAF, [(.5, 0), (1, .5), (.5, 1), (0, .5)])
        return
    if t.what != "scaffold":
        return
    sh.tag("scaffold", f"{sh.p.id}/{i}")
    steel, boards = ("frame", "aluminium grey"), ("beam", "timber yellow")
    k = max(1, round(n / 2.5))
    levels = max(1, int((sh.eaves + .4) / 2.0))
    y0, y1, r = -.35, -1.08, .024
    sides = 8 if sh.full else 3
    for j in range(k + 1):
        x = min(max(n * j / k, .05), n - .05)
        for y in (y0, y1):
            m.tube([sh.on(i, x, y, .02), sh.on(i, x, y, levels * 2.0 + 1.05)], r, steel, n=sides)
            m.box(0, .15, 0, .15, 0, .0, steel)
        for q in range(1, levels + 1):
            m.tube([sh.on(i, x, y0, q * 2.0 - .04), sh.on(i, x, y1, q * 2.0 - .04)], r * .8, steel, n=sides)
    for q in range(1, levels + 1):
        z = q * 2.0
        for j in range(3 if sh.full else 1):
            a, b = y1 + (y0 - y1) * j / (3 if sh.full else 1) + .01, y1 + (y0 - y1) * (j + 1) / (3 if sh.full else 1) - .01
            box = [sh.on(i, .02, a, z), sh.on(i, n - .02, a, z), sh.on(i, n - .02, b, z), sh.on(i, .02, b, z)]
            up = [(p[0], p[1], p[2] + .04) for p in box]
            m.face(up, boards)
            m.face(box[::-1], boards)
            for u in range(4):
                v = (u + 1) % 4
                m.face([box[u], box[v], up[v], up[u]], boards)
        for h in (.5, 1.0):
            m.tube([sh.on(i, .02, y1, z + h), sh.on(i, n - .02, y1, z + h)], r * .8, steel, n=sides)
        j = q % k
        if sh.full or q % 2:
            m.tube([sh.on(i, n * j / k, y1 - .03, z - 1.95), sh.on(i, n * (j + 1) / k, y1 - .03, z)], r * .8, steel, n=sides)


PIECES = {"life/flower box": flower_box, "life/aircon": aircon, "life/boarded": boarded, "life/broken pane": broken, "life/washing": washing, "life/plants": plants,
          "life/chairs": chairs, "life/dish": dish, "life/sign": sign}
__all__ = ("PIECES", "on_slope", "on_flat", "on_front", "single")


def at_opening(h, sh, i, o, words, ground):
    """Close only. Choose before sharing the opening. Place street pieces at true grade, before grid rounding."""
    seed = h.variant(sh.p, o.slot, h.level)["number"]
    age = T.age(h.care)
    if h.b.style == "nl_thirties" and words.get("over") == "awning" and seed % 3 == 0:
        words.setdefault("shade", "hood")
    if not ground or sh.role[i] != "front" or sh.lean[i]:
        return
    if o.q.letter == "D" and words.get("over") != "porch" and not words.get("dated"):
        room = max(o.left, o.right)
        trim = float(words.get("surround_w", 0)) if words.get("surround", "none") != "none" else 0
        if room > .24 + trim:
            wide = room > .43 + trim
            x = (o.x0 - trim - (.22 if wide else .12) if o.left >= o.right
                 else o.x1 + trim + (.22 if wide else .12))
            # doors.door already supplies a bell on a free right pier (rounded down to 5 cm).
            leaf_bell = (o.q.kind == "door" and o.right >= .25-1e-8 and
                         words.get("panel") in ("panelled", "half_glazed", "flush", "boarded"))
            h.one(sh, i, "life/address", 1+int(h.number("address")*12), wide, age, leaf_bell,
                  x=x, z=o.z0, slot=o.slot)
    if o.q.kind != "shop" or words.get("opens") == "leaf" or sh.p is not h.b.parts[0]:
        return
    width = o.x1-o.x0
    if width >= 2.4 and float(h.b.plot.get("front") or 0) >= 4.3 and sh.out[i][1] < -.95 and len(h.b.parts) == 1:
        h.one(sh, i, "life/terrace", round(width, 2), (seed*7+3) % 10, age == 2, x=o.x0, slot=o.slot)
    if width > 1.6 and seed % 3 == 1:
        h.one(sh, i, "life/bin", age, x=o.x0+.28, y=-.54, slot=o.slot)


def address(op, number, wide, age, leaf_bell=False):
    """Enamel plaque with raised digits. Keep the low fittings off narrow piers."""
    from .terrace import BLACK, CAPS
    if not op.close:
        return
    m = op.shared
    op.tag("sign")
    paint = ("frame", ("steel black", "steel blue", "steel green")[age])
    plaque(m, number, paint, 0, 0, 1.53)
    if not wide:
        return
    m.box(-.155, .155, -.112, 0, .66, 1.01, paint, skip="b")
    m.box(-.149, .149, -.118, -.112, .667, .93, paint)
    m.box(-.13, .13, -.125, -.112, .942, .984, BLACK)
    m.tube([(-.134, -.133, .981), (.134, -.133, .981)], .013, GREY, caps=CAPS)
    m.tube([(0, -.116, .877), (0, -.125, .877)], .012, GREY, caps=CAPS)
    if leaf_bell:
        return
    op.tag("bell")
    m.box(-.029, .029, -.023, 0, 1.15, 1.26, paint)
    for z, r in ((1.24, .004), (1.17, .004), (1.205, .016)):
        m.tube([(0, -.023, z), (0, -.03, z)], r, GREY, n=12, caps=CAPS)
    m.tube([(0, -.03, 1.205), (0, -.038, 1.205)], .011, WHITE, n=14, caps=CAPS)


def waste_bin(op, age):
    from .terrace import BLACK
    if op.close:
        op.tag("chairs")
        op.shared.lathe([(.135, 0), (.145, .025), (.158, .61), (.17, .618), (.17, .65), (.145, .664),
                         (.136, .655), (.132, .54)], GREY if age else BLACK, n=28)
        op.shared.lathe([(.133, .543), (.133, .558)], BLACK, n=28)
        for j in range(20):
            a = math.tau*j/20
            op.shared.tube([(r*math.cos(a), r*math.sin(a), z) for r, z in ((.145, .03), (.158, .61))], .006, BLACK, n=5)


PIECES.update({"life/address": address, "life/bin": waste_bin})


def _camera(m, w):
    x = w-.09
    m.box(x-.046, x+.046, -.029, 0, .43, .535, WHITE, skip="b")
    m.tube([(x, -.027, .49), (x, -.176, .49), (x, -.176, .448)], .019, WHITE, n=12)
    m.lathe([(.031, .413), (.061, .437), (.061, .452), (.033, .47)], WHITE, (x, -.176), 20)
    m.lathe([(.015, .379), (.036, .39), (.049, .412), (.05, .432)], T.BLACK, (x, -.176), 20, caps=T.CAPS)
    m.tube([(x, -.208, .411), (x, -.228, .404)], .016, GREY, n=16, caps=T.CAPS)
    start = max(.04, x-.75)
    m.tube([(x, -.015, .459), (start, -.015, .459), (start-.018, 0, .47)], .007, GREY, caps=T.CAPS)
    for u in (start, (x+start)/2):
        m.box(u-.008, u+.008, -.026, 0, .445, .475, WHITE)


def _condenser(m, which):
    """Case, three swept blades behind a wire guard, isolation pads, pipe pair and drain."""
    m.box(0, .8, -.329, -.08, 0, .55, WHITE)
    m.box(.55, .791, -.38, -.329, .008, .542, WHITE)
    m.box(.573, .772, -.385, -.38, .027, .515, ("frame", "plastic cream") if which else WHITE)
    for x in (.589, .756):
        for z in (.045, .497):
            m.tube([(x, -.385, z), (x, -.391, z)], .005, GREY, n=6, caps=T.CAPS)
    for j in range(8):
        z = .08+.047*j
        m.box(.609, .74, -.388, -.385, z, z+.012, T.BLACK)
        m.box(.606, .743, -.396, -.385, z+.008, z+.016, WHITE)
    # A square pressing with a round cutout.
    def point(a, r, depth):
        return .275+r*math.cos(a), depth, .275+r*math.sin(a)
    for j in range(40):
        a, b = math.tau*j/40, math.tau*(j+1)/40
        def rim(t):
            return point(t, .274/max(abs(math.sin(t)), abs(math.cos(t))), -.38)
        m.face([point(a,.223,-.38), rim(a), rim(b), point(b,.223,-.38)], WHITE)
        m.face([point(a,.223,-.38), point(b,.223,-.38), point(b,.223,-.33), point(a,.223,-.33)], GREY)
        m.face([rim(b), rim(a), (rim(a)[0],-.329,rim(a)[2]), (rim(b)[0],-.329,rim(b)[2])], WHITE)
    m.tube([(.275, -.33, .275), (.275, -.335, .275)], .226, T.BLACK, n=40, caps=T.CAPS)
    for j in range(3):
        a = j*math.tau/3+which
        blade = [point(a+t,r,-.355) for t,r in ((0,.036), (.12,.167), (.39,.21), (.86,.205), (1.01,.161), (.44,.036))]
        m.slab([(x,z) for x,_,z in blade], -.361, -.35, GREY, back=True)
    m.tube([(.275, -.331, .275), (.275, -.379, .275)], .051, GREY, n=24, caps=T.CAPS)
    for j in range(1, 13):
        m.tube([point(k*math.tau/40,.019*j,-.396) for k in range(41)], .0028, WHITE, n=5)
    for j in range(16):
        a = math.tau*j/16
        m.tube([point(a,.018,-.401), point(a,.228,-.401), point(a,.238,-.378)], .003, WHITE, n=5)
    m.tube([(.275, -.388, .275), (.275, -.407, .275)], .033, WHITE, n=20, caps=T.CAPS)
    for x in (.113, .682):
        m.box(x-.022, x+.022, -.39, 0, -.053, -.025, GREY)
        for y in (-.33, -.124):
            m.lathe([(.023, -.025), (.023, 0)], T.BLACK, (x,y), 10)
        m.box(x-.021, x+.021, -.021, 0, -.295, -.053, GREY)
        m.tube([(x, -.025, -.265), (x, -.29, -.049)], .014, GREY, n=4, caps=T.CAPS)
    for j in range(2):
        x, z = .848+.042*j, .13+.085*j
        m.tube([(.8, -.188, z), (x, -.188, z), (x+.019, -.157, z), (x+.019, -.032, z+.058),
                (x+.019, -.032, .615), (x+.019, 0, .65)], .016, WHITE, n=10, caps=T.CAPS)
    m.box(.841, .934, -.053, 0, .433, .455, GREY)
    m.tube([(.761, -.153, 0), (.761, -.15, -.085), (.787, -.027, -.12), (.787, -.027, -.24),
            (.787, -.059, -.262)], .01, GREY, n=10)
    m.box(.77, .804, -.042, 0, -.194, -.176, WHITE)
    m.lathe([(.002, -.279), (.006, -.275), (.003, -.263)], ("panel", "glass"), (.787, -.059), 8)


def _laundry(m, w, d, seed):
    for x in (.05, w-.05):
        m.box(x-.016, x+.016, -d-.245, -d+.074, 1.003, 1.027, GREY)
        m.box(x-.018, x+.018, -d+.023, -d+.078, .957, 1.003, GREY)
    for k in range(2):
        y = -d-.076-k*.15
        def cord(x):
            return 1.03-.046*math.sin(math.pi*(x-.05)/(w-.1))
        m.tube([(x, y, cord(x)) for x in (.05+(w-.1)*i/32 for i in range(33))], .003, WHITE, n=6, caps=T.CAPS)
        left = .119
        j = seed+3*k
        while left < w-.31 and j < seed+14:
            span = min((.36,.52,.29,.45)[j % 4], w-left-.088)
            height = (.57,.71,.36,.63)[(seed+j) % 4]
            colour = ("cloth", ("white","blue","cream","red","white","green","yellow")[j % 7])
            rows = []
            for t in (1, .977, .76, .52, .26, .12, .035, 0):
                row = []
                for i in range(25):
                    u = i/24
                    x = left+u*span
                    fold = math.sin((6+j%3)*math.pi*u+j+t*(.9+1.25*math.sin(4*math.pi*u+j)))+.33*math.sin(13*math.pi*u-j)
                    z = cord(x)+.015-height*t-(.058+.016*t)*abs(math.sin((u-.08333)*math.pi*1.2))
                    row.append((x+.012*t*math.sin(j+t)+.008*(1-t)*math.sin(12*math.pi*u), y+(.003+.026*t**.5)*fold, z+.012*t*fold))
                rows.append(row)
            T.skin(m, rows, colour, (0,.003,0))
            m.tube(rows[1], .002, colour, n=4)
            m.tube(rows[0], .004, colour, n=5, caps=T.CAPS)
            for x in (left+span/12, left+span*11/12):
                z = cord(x)
                for side in (-1, 1):
                    m.tube([(x,y+side*.007,z-.018),(x,y+side*.005,z+.018),(x,y+side*.013,z+.056)],
                           .008, BOARD, n=4, caps=T.CAPS)
                m.tube([(x-.009,y,z+.019),(x+.009,y,z+.019)], .006, GREY, n=8, caps=T.CAPS)
            left += span+.044
            j += 1


def plaque(target, number, paint, centre, y, z, width=.196, depth=.015, height=.135):
    from .terrace import CAPS
    from .mesh import Mesh
    m = Mesh(target.tag)
    m.one = target.one
    m.box(-width/2, width/2, -depth, 0, 0, height, paint, skip="b")
    segments = ((0, 2, 1, 2), (1, 2, 1, 1), (1, 1, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1), (0, 1, 0, 2), (0, 1, 1, 1))
    digits = ("012345", "12", "01643", "01623", "5612", "05623", "054326", "012", "0123456", "012356")
    for j, digit in enumerate(str(number)):
        x = (j-len(str(number))/2)*.052+.008
        for line in digits[int(digit)]:
            a, b, c, d = segments[int(line)]
            m.tube([(x+.036*u, -depth-.002, .024+.042*v) for u, v in ((a, b), (c, d))], .004, WHITE, n=6, caps=CAPS)
    for x in (-width/2+.010, width/2-.010):
        m.tube([(x, -depth+.001, .067), (x, -depth-.005, .067)], .005, GREY, caps=CAPS)
    target.add(m, (centre, y, z))
