"""What one holds on to (task 0905h): posts with flanges, a post that opens into three, screens of glass beside the doors, rails under the ceiling with their straps."""
from __future__ import annotations

import math

import numpy as np

from ... import machine_kit as M
from ...kit import FRONT, plate, rbox, rounded, tube
from .._city import rail
from . import _room as R


def posts(room):
    screens(room)
    for x, h in room.P.doors:
        if room.L - abs(x) < 1.1 and room.style in ("back", "old"):
            continue
        middle(room, x)
        if room.style in ("back", "old") and (room.style == "back" or abs(x) < 1.0):
            reader(room, x)
    rails(room)


def under(room):
    """The ceiling's lower face in the car's middle."""
    return room.top - (.032 if room.style == "back" else 0)


def middle(room, x):
    """The post in the middle of the doorway's room: at the metro it opens into three at the height of the hands."""
    f, top, m = room.bed, under(room), room.st["post"]
    if room.style != "shell":
        room.put(*R.post(m, [(x, 0, f), (x, 0, top)], .0175))
        return
    a, b, r = f + .74, f + 1.80, .078
    room.put(*R.post(m, [(x, 0, f), (x, 0, a)], .019, ends=(True, False)), *R.post(m, [(x, 0, top), (x, 0, b)], .019, ends=(True, False)))
    for z, k in ((a, 1), (b, -1)):
        room.put(R.turned("ROOM POST KNOT", m, [(0, -.030), (.0195, -.030), (.023, -.018), (.024, 0), (.021, .014), (0, .020)], "z", n=24).moved(np.diag([1., k, k]), (x, 0, z)))
    for q in np.radians((90, 210, 330)):
        u = np.array([math.cos(q), math.sin(q)])
        line = [(x + u[0] * d, u[1] * d, z) for d, z in ((.008, a), (.045, a + .055), (r, a + .150), (r + .006, a + .30), (r + .006, b - .30), (r, b - .150), (.045, b - .055), (.008, b))]
        room.put(tube("ROOM POST", m, M.through(line, .035), .0145, 14))


def reader(room, x):
    """Where one holds the card: a yellow box on the door's post in two cast collars, its worn round face towards the seats, a little screen over it, a red box for the stamp on the other side."""
    from . import signs as G
    z = room.bed + 1.12
    turn = np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]])                                         # u across the car, v up, out of it along the car
    face = [M.slab("ROOM READER BACK", "room_dark", rounded([(-.070, -.135), (.070, -.135), (.070, .135), (-.070, .135)], .022, 5), G.UVW, .020, .034, .004, seg=2),
            M.slab("ROOM READER", "room_yellow", rounded([(-.075, -.140), (.075, -.140), (.075, .140), (-.075, .140)], .026, 6), G.UVW, .036, .098, .012, seg=4),
            M.slab("ROOM READER FRAME", "room_dark", rounded([(-.056, .030), (.056, .030), (.056, .112), (-.056, .112)], .010, 4), G.UVW, .096, .1005, .002, seg=2),
            M.slab("ROOM READER SCREEN", "room_screen", rounded([(-.048, .038), (.048, .038), (.048, .104), (-.048, .104)], .004, 3), G.UVW, .1000, .1012, .0004, seg=1),
            *G.words("HOLD CARD HERE", .0080, "room_lit_white", 0, .078, .1013, True), *G.words("ZONE 4", .0130, "room_lit_blue", 0, .052, .1013, True),
            R.turned("ROOM READER FACE", "room_dark", [(0, .1002), (.040, .1002), (.044, .0985), (.044, .0965)], "z", 40, (0, -.052, 0)),
            R.turned("ROOM READER RING", "room_lit_green", [(.0405, .1004), (.0425, .1006), (.0445, .0996), (.0445, .0970)], "z", 40, (0, -.052, 0))]
    face += [q.moved(t=(0, -.052, .1003)) for r in (.010, .018, .026) for q in (tube("ROOM READER MARK", "room_paper", [(r * math.cos(t), r * math.sin(t), 0) for t in np.linspace(-.8, .8, 9)], .0011, 5),)]
    out = [p.moved(turn, (x, 0, z)) for p in face]
    for h in (-.070, .070):                                                                    # the collars round the post, an arm to the box
        out += R.sleeve("room_alu", (x, 0, z + h), (0, 0, 1), r=.0175, long=.030, name="ROOM READER COLLAR")
        out.append(rbox("ROOM READER ARM", "room_alu", (.020, .034, .026), (x + .028, 0, z + h), .003, 1))
    out.append(tube("ROOM READER LEAD", "room_dark", M.through([(x + .045, .030, z - .136), (x + .040, .026, z - .165), (x + .022, .014, z - .185), (x + .015, .010, z - .200)], .02), .0045, 8))
    out += R.sleeve("room_dark", (x, 0, z - .200), (0, 0, 1), r=.0175, long=.024, name="ROOM READER BUSH")
    room.put(*out)


def edge(room, x):
    """How a screen at x stands: (the floor there, y of the wall, y of its free edge)."""
    f = room.P.floor_at(x)
    box = next((w for w in room.P.housings() if w[0] - .02 < x < w[1] + .02), None)
    return (box[3] if box else f), room.wall.half(f + .75), room.wall.half(f + .7) - .545, f


def screens(room):
    """Beside every door: a low panel and a pane over it in a bent frame, a post at its free edge up to the rail."""
    P, m, cz = room.P, room.st["post"], under(room)
    for x, h in P.doors:
        for s in (1, -1):
            q = x + s * (h + .14)
            if abs(q) > room.L - .2:
                continue
            low, wall, y, f = edge(room, q)
            y1, z0, zm, z1 = wall + .004, max(f + .115, low + .02), f + .655, f + 1.50
            lower = rounded([(y + .030, z0), (y1 - .012, z0), (y1 - .012, zm), (y + .030, zm)], [.045, .006, .006, .006], 5)
            room.both(M.slab("ROOM SCREEN PANEL", room.st["wall"], lower, FRONT, q - .009, q + .009, .003, seg=2))
            glass = rounded([(y + .030, zm + .012), (y1 - .014, zm + .012), (room.wall.half(z1) - .010, z1), (y + .030, z1)], [.004, .004, .02, .07], 6)
            room.both(plate("ROOM SCREEN GLASS", "room_pane", glass, FRONT, q - .004, q + .004, .001), rbox("ROOM SCREEN RAIL", "room_alu", (.026, y1 - y - .022, .024), (q, (y1 + y) / 2 + .008, zm + .003), .004, 1))
            top = [(q, y, max(low, f)), (q, y, z1 - .02)]
            room.both(*R.post(m, [*top, (q, y, cz - .24), (q, y - .012, cz - .10), (q, y - .035, cz)] if room.style in ("shell", "back") else [*top, (q, y, cz + .0)], .017, spline=0))
            for z in (z0 + .08, zm - .06, zm + .09, z1 - .10):                             # what holds it to the post and the wall
                room.both(rbox("ROOM SCREEN CLAMP", "room_alu", (.028, .040, .046), (q, y + .024, z), .005, 2), *M.bolt((q + s * .0135, y + .034, z), (s, 0, 0), .0045, "room_dark", False))
            for z in (f + .40, f + 1.20):
                room.both(rbox("ROOM SCREEN CLAMP", "room_alu", (.030, .030, .060), (q, room.wall.half(z) - .012, z), .004, 1))
            room.both(tube("ROOM SCREEN TOP", m, [(q, y, z1 + .012), (q, y + .08, z1 + .016), (q, room.wall.half(z1 + .02) + .004, z1 + .016)], .0125, 12), R.sleeve(m, (q, y, z1 + .012), (0, 0, 1)))


def rails(room):
    """Two rails under the ceiling, hung from it, with straps: they end where their last hanger is."""
    y, z = rail(room.P)
    m, a, b = room.st["post"], room.x0 + .16, room.x1 - .16
    cz = room.top - (0 if y > .345 or room.style != "back" else .032)
    n = max(2, int(math.ceil((b - a - .3) / 1.20)) + 1)
    at = np.linspace(a + .15, b - .15, n)
    r = .016
    ends = [(a, y, z + .045), (a + .005, y, z + .018), (a + .030, y, z), (b - .030, y, z), (b - .005, y, z + .018), (b, y, z + .045)]
    if cz - z > .08:
        ends = [(a, y, cz), (a, y, z + .055), (a + .016, y, z + .016), (a + .055, y, z), (b - .055, y, z), (b - .016, y, z + .016), (b, y, z + .055), (b, y, cz)]
        room.both(*[R.boot("ROOM RAIL BOOT", m, x, y, cz, -1, r, .022, .034) for x in (a, b)])
    room.both(tube("ROOM RAIL", m, ends, r, 16))
    for x in at:
        if cz - z > .05:
            room.both(tube("ROOM RAIL HANGER", m, [(x, y, z), (x, y, cz)], .011, 12), R.boot("ROOM RAIL BOOT", m, x, y, cz, -1, .011, .016, .030))
        room.both(R.sleeve(m, (x, y, z), (1, 0, 0), r))
    st = strap(r)
    xs = [x + (at[1] - at[0]) * u for x in at[:-1] for u in (.22, .50, .78)]
    from .._inside import many
    for k in (1, -1):
        room.put(*many(st, [(x, k * y, z, 1) for x in xs]))


def strap(r):
    """A strap of web round the rail, its buckle, a grip like a rounded triangle with a thick lower edge."""
    q = np.linspace(-.35, math.pi + .35, 9)
    web = [(.0135 * 0 + (r + .0016) * math.cos(a), (r + .0016) * math.sin(a)) for a in q]
    loop = [(-.0042, -.030), *[(-x, z) for x, z in web], (.0042, -.030)]
    P = np.array([(0, y, z) for y, z in loop] + [(0, .0042, -.115), (0, 0, -.124), (0, -.0042, -.115), (0, -.0042, -.030)])
    out = [M_bar("ROOM STRAP", "room_dark", P, .028, .0022), rbox("ROOM STRAP BUCKLE", "room_shell", (.036, .018, .030), (0, 0, -.044), .005, 2)]
    g = M.through([(-.052, -.215), (0, -.219), (.052, -.215), (.064, -.202), (.058, -.180), (.030, -.132), (.014, -.119), (0, -.117), (-.014, -.119), (-.030, -.132), (-.058, -.180), (-.064, -.202)], .012, True)
    R0 = .0068 + .0036 * np.clip((-.165 - g[:, 1]) / .04, 0, 1)
    out.append(tube("ROOM STRAP GRIP", "room_shell", [(x, 0, z) for x, z in g], R0, 10, closed=True))
    return out


def M_bar(name, mat, P, wide, thick):
    """A web of cloth along a line in the plane across the rail."""
    from ...kit import bar
    d = np.gradient(P, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    N = np.stack([0 * d[:, 0], -d[:, 2], d[:, 1]], 1)
    return bar(name, mat, P, rounded([(-thick / 2, -wide / 2), (thick / 2, -wide / 2), (thick / 2, wide / 2), (-thick / 2, wide / 2)], .0008, 1), up=N, closed=True, angle=40)


__all__ = ["posts"]
