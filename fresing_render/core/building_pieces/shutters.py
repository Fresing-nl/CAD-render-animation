"""Shutters (task 1018c): one leaf, x = 0 (its hinges) … w, its face to the street at y = -0.035, its back at y = 0. ``side`` 1:
the hinges are on the left, -1: on the right."""

from __future__ import annotations

LOOK = ("shutter", "{shutter}")
IRON = ("frame", "iron black")
T = .035


def _hardware(op, w, h, side, mount, board, stop):
    m = op.shared
    hinge, free = (0., w) if side > 0 else (w, 0.)
    # Wall pintle runs behind the shutter edge. Two collars hold each strap.
    for z in (.14*h, .86*h):
        x = hinge-side*.009
        m.lathe([(.009, z-.048), (.01, z-.043), (.01, z-.02), (.008, z-.018),
                 (.011, z-.016), (.011, z+.019), (.008, z+.022), (.008, z+.028)],
                IRON, (x, -T-.003), caps=(True, True))
        end = hinge+.021*side if mount else x-.015*side
        y = mount[0]+.021*mount[1] if mount else .003
        m.tube([(x, -T-.008, z-.032), (x, -.014, z-.032), (end, y, z-.032)], .006, IRON, caps=(True, True))
        for d in (.024, min(.145, .55*w)):
            a = hinge+side*d
            m.tube([(a, -T-.006, z), (a, -T-.010, z)], .006, ("frame", "steel grey"), n=6, caps=(False, True))
            m.box(a-.003, a+.003, -T-.0105, -T-.010, z-.0007, z+.0007, IRON, skip="b")
    x = free-side*min(.025, .09*w)
    # The espagnolette turns in two guides, with its hooked grip at hand height.
    op.tag("handle")
    y = -T-.013
    m.lathe([(.006, .033), (.006, h-.033)], IRON, (x, y), n=8, caps=(True, True))
    for z in (.085, h-.085):
        m.box(x-.015, x+.015, y-.009, -T+.012 if board else -T, z-.012, z+.012, IRON, skip="b")
        m.tube([(x, y-.009, z), (x, y-.012, z)], .004, ("frame", "steel grey"), caps=(False, True))
    z = min(.43*h, .92)
    m.tube([(x, y, z), (x, y-.026, z), (x-side*.016, y-.036, z),
            (x-side*.084, y-.036, z), (x-side*.095, y-.024, z)], .006, IRON, caps=(True, True))
    detailed = op.kind.split("/")[-1] in ("brace", "split", "bifold", "half vent")
    if detailed:
        m.box(x-.015,x+.015,y-.005,-T+.012 if board else -T,z-.035,z+.035,IRON)
        # Forged scroll on the free end of the handle.
        m.tube([(x-side*d,y-.024,z+t) for d,t in
                ((.095,0),(.108,-.011),(.105,-.027),(.09,-.034),(.077,-.026),(.08,-.013))],
               .0045,IRON,caps=(False,True))
    if mount is None or not stop:
        return
    op.tag("hinge")
    # Low turn button, with a round toe in front of the bottom rail.
    a = free-side*min(.09, w*.26)
    reach = mount[0] + abs(a-hinge)*mount[1]
    m.tube([(a, reach, -.016), (a, -T-.016, -.016)], .006, IRON, caps=(True, True))
    if detailed:
        for xx in (a-.015,a+.009):
            m.box(xx,xx+.006,-T-.022,-T-.009,-.026,-.006,IRON)
        m.tube([(a-.018,-T-.016,-.016),(a+.018,-T-.016,-.016)],.004,IRON,caps=(True,True))
    m.lathe([(.008, -.025), (.012, -.016), (.009, .002), (.014, .047), (.006, .055)],
            IRON, (a, -T-.016), n=8, caps=(True, True))


def _irons(op, w, h, side, mount, board=False, stop=True) -> None:
    if not op.full:
        return
    op.tag("hinge")
    a, b = (-.012, .17) if side > 0 else (w - .17, w + .012)
    for z in (h * .14, h * .86):
        op.shared.box(a, b, -T - .006, -T, z - .016, z + .016, IRON, skip="b")
    if op.close:
        _hardware(op, w, h, side, mount, board, stop)
    else:
        # Keep a solid return from the strap into the jamb even if a large
        # house, or just its upper floor, has fallen back to full.
        x = 0 if side > 0 else w
        reach = mount[0] + .02*mount[1] if mount else .003
        u = x + (.02 if mount else -.026)*side
        for z in (.14*h, .86*h):
            op.shared.box(min(x,u), max(x,u), -T-.003, reach, z-.012, z+.012, IRON)


def louvred(op, w, h, side=1, mount=(.012, .04), solid=False) -> None:
    """Stiles and rails round slats that lean."""
    m = op.shared
    op.tag("shutter")
    if not op.full:
        m.box(0, w, -T, 0, 0, h, ("shutter", "louvres {shutter}"), skip="d", leaf=(w, h, 0.0))
        return
    s, r = min(.05, w * .15), .07
    for a, b in ((0, s), (w - s, w)):
        m.box(a, b, -T, 0, 0, h, LOOK)
    mid = h-.62 if solid else h * .46
    for z0, z1 in ((0, r), (mid - r / 2, mid + r / 2), (h - r, h)):
        m.box(s, w - s, -T + .002, -.002, z0, z1, LOOK, skip="lr")
    for z0, z1 in ((r, mid - r / 2), (mid + r / 2, h - r)):
        if solid and z0 == r:
            m.box(s,w-s,-T+.012,-.008,z0,z1,LOOK)
            continue
        n = max(2, round((z1 - z0) / .048))
        for k in range(n):
            z = z0 + (z1 - z0) * k / n
            dz = (z1 - z0) / n
            y0, y1 = -T + .004, -.006
            t, up = .007, dz * 1.1
            if op.close:
                pitch = (z1-z0)/(n+.1)
                z = z0+k*pitch
                up = 1.1*pitch-t
            P = ((y0, z), (y1, z + up), (y1, z + up + t), (y0, z + t))                                          # leans in upwards
            for (ya, za), (yb, zb) in zip(P, P[1:] + P[:1]):
                edge = s-.009 if solid and op.close else s
                m.face([(edge, ya, za), (edge, yb, zb), (w - edge, yb, zb), (w - edge, ya, za)], LOOK)
    _irons(op, w, h, side, mount)


def board(op, w, h, side=1, mount=(.012, .04), stop=True) -> None:
    """Upright boards on two ledges."""
    m = op.shared
    op.tag("shutter")
    if not op.full:
        m.box(0, w, -T, 0, 0, h, ("shutter", "boards {shutter}"), skip="d", leaf=(w, h, 0.0))
        return
    n = max(2, round(w / .11))
    for k in range(n):
        m.box(w * k / n + .002, w * (k + 1) / n - .002, -T + .012, 0, 0, h, LOOK)
    for z in (h * .16, h * .84):
        m.box(.02, w - .02, -T, -T + .012, z - .05, z + .05, LOOK, skip="b")
    _irons(op, w, h, side, mount, board=True, stop=stop)


def panel(op, w, h, side=1, mount=(.012, .04), irons=True) -> None:
    """A frame with two fields."""
    m = op.shared
    op.tag("shutter")
    if not op.full:
        m.box(0, w, -T, 0, 0, h, ("shutter", "{shutter}"), skip="d", leaf=(w, h, 0.0))
        return
    s, r = min(.06, w * .16), .08
    for a, b in ((0, s), (w - s, w)):
        m.box(a, b, -T, 0, 0, h, LOOK)
    mid = h * .42
    for z0, z1 in ((0, r), (mid - r / 2, mid + r / 2), (h - r, h)):
        m.box(s, w - s, -T, 0, z0, z1, LOOK, skip="lr")
    for z0, z1 in ((r, mid - r / 2), (mid + r / 2, h - r)):
        m.box(s, w - s, -T + .014, -.008, z0, z1, LOOK, skip="lrud")
    if irons:
        _irons(op, w, h, side, mount)


def roller(op, w, h, down, guided=False) -> None:
    """A roller blind in the hole itself: its box under the head, the slats as far down as ``down``."""
    m = op.shared
    op.tag("shutter")
    look = ("frame", "plastic white")
    m.box(.01, w - .01, 0, .09, h - .16, h, look, skip="b")
    if op.close:
        for x in (.018, w-.018):
            if guided:
                for v in (.015,.05):
                    m.box(x-.014,x+.014,v,v+.005,.004,h-.16,look,skip="u")
                edge = .004 if x < w/2 else w-.014
                m.box(edge,edge+.01,.02,.05,.004,h-.16,look)
            else:
                m.box(x-.014, x+.014, .02, .055, .004, h-.16, look, skip="u")
        if guided:
            down = max(down,.022/(h-.16))
        if guided or down > .02:
            foot = max(.022, (h-.16)*(1-down))
            count = max(1, round((h-.16-foot)/.04))
            step = (h-.16-foot)/count
            for i in range(count):
                z = foot+i*step
                m.box(.032, w-.032, .027, .045, z, z+step-.002, look, skip="lr")
                m.box(.032, w-.032, .031, .043, z+step-.002, z+step, ("frame", "steel grey"), skip="lrud")
            edge = .017 if guided else .032
            m.box(edge, w-edge, .023, .048, foot-.02, foot, ("frame", "aluminium grey"))
            if guided:
                for x in (.064,w-.064):
                    m.tube([(x,.023,foot-.01),(x,-.004,foot-.01)],.011,IRON,caps=(False,True))
        return
    if down > .02:
        m.box(.02, w - .02, .03, .045, max(.02, h - .16 - (h - .16) * down), h - .16, ("door", "ribs plastic white"), skip="b", leaf=(w, h, 0.0))


def half_vent(op, w, h, side=1, mount=(0.012, 0.04)):
    louvred(op, w, h, side, mount, solid=True)


def brace(op, w, h, side=1, mount=(0.012, 0.04)):
    board(op, w, h, side, mount)
    if op.full:
        op.tag("shutter")

        def x(d):
            return d if side > 0 else w - d

        lo, high = h * 0.16 + 0.05, h * 0.84 - 0.05
        op.shared.slab([(x(0.02), lo), (x(0.12), lo), (x(w - 0.02), high), (x(w - 0.12), high)][::side], -T, -T + 0.012, LOOK)


def split(op, w, h, side=1, mount=(0.012, 0.04)):
    from .mesh import Mesh

    mid = min(0.98, 0.58 * h)
    main = op.shared
    for z, height in ((0, mid - 0.003), (mid + 0.003, h - mid - 0.003)):
        op.shared = Mesh()
        board(op, w, height, side, mount, stop=z == 0)
        main.add(op.shared, (0, 0, z))
    op.shared = main


def bifold(op, w, h, side=1, mount=(0.012, 0.04)):
    """Two panels hung together, only the outside stile fixed to masonry."""
    from .mesh import Mesh

    width = (w - 0.009) / 2
    main = op.shared
    for x in (0, w - width):
        op.shared = Mesh()
        panel(op, width, h, side, mount, irons=False)
        main.add(op.shared, (x, 0, 0))
    op.shared = main
    _irons(op, w, h, side, mount)
    if op.full:
        op.tag("hinge")
        for z in (0.22 * h, 0.78 * h):
            for x in (w / 2 - 0.038, w / 2 + 0.006):
                main.box(x, x + 0.032, -T - 0.006, -T, z - 0.028, z + 0.028, IRON)
            main.lathe([(0.008, z - 0.034), (0.008, z + 0.034)], IRON, (w / 2, -T - 0.004), n=8, caps=(True, True))


PIECES = {"shutters/half vent": half_vent, "shutters/brace": brace, "shutters/split": split, "shutters/bifold": bifold,
          "shutters/louvred": louvred, "shutters/board": board, "shutters/panel": panel, "shutters/roller": roller}
