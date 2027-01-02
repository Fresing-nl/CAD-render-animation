"""What there is to read (task 0905h): the map of the line, adverts in frames, screens that say the next stop, the car's number, small notices, a point to call for help, an extinguisher.
Every name, line and advert is invented."""
from __future__ import annotations

import numpy as np

from ... import machine_kit as M
from ...kit import plate, rbox, rounded, tube
from . import _room as R
from .walls import bays, cove, heads

UVW = np.eye(3)
STOPS = ("REED QUAY", "OLD HARBOUR", "KILN PARK", "MARKET HALL", "GARDEN LANE", "CENTRAL", "TOWER ROAD", "MILL BRIDGE", "UNIVERSITY", "HILL END")
INKS = ("room_ink", "room_paper", "room_red", "room_blue", "room_yellow")


def flat(name, mat, x0, y0, x1, y1, w, r=0.0):
    """A thin print in the plane, at the height ``w``."""
    return plate(name, mat, rounded([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], r, 4) if r else [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], UVW, w - .0004, w)


def words(text, high, mat, x, y, w, middle=False, out=.0004):
    x -= M.wide(text, high) / 2 if middle else 0
    return [p.moved(t=(x, y, w)) for p in M.letters(text, high, mat, out=out)]


def on_cove(room, x, k, low=.10):
    """A flat place on the cove's slope on the left (k = 1) or right: (turn, middle, how high it is)."""
    line, _e = cove(room)
    if room.style == "back":
        return None
    a, b = line[len(line) // 2 - 1], line[-1]
    d = np.linalg.norm(np.diff(line, axis=0), axis=1)
    i = int(np.argmax(d[1:])) + 1                                                        # its long straight piece
    a, b = line[i], line[i + 1]
    p, q = np.array([0, k * a[0], a[1]]), np.array([0, k * b[0], b[1]])
    up = (q - p) / np.linalg.norm(q - p)
    right = np.array([k, 0, 0.0])
    out = np.cross(right, up)
    return np.stack([right, up, out], 1), (p + q) / 2 + [x, 0, 0] + out * .0006, float(np.linalg.norm(q - p))


def line_map(wide, high, seed=0):
    """The line with its stops, slanting names over it, one place where one changes."""
    w, h = wide / 2, high / 2
    out = [M.slab("ROOM MAP", "room_paper", rounded([(-w, -h), (w, -h), (w, h), (-w, h)], .004, 2), UVW, 0, .002, .0008, seg=1), flat("ROOM MAP LINE", "room_red", -w + .05, -h * .42 - .0055, w - .04, -h * .42 + .0055, .0024, .005)]
    n = len(STOPS)
    c, s = np.cos(np.radians(42)), np.sin(np.radians(42))
    for i, name in enumerate(STOPS):
        x, y = -w + .062 + (wide - .20) * i / (n - 1), -h * .42
        out += [R.turned("ROOM MAP STOP", "room_ink", [(0, .0026), (.0088, .0026), (.0088, .002)], "z", 20, (x, y, 0)), R.turned("ROOM MAP STOP", "room_paper", [(0, .0030), (.0056, .0030), (.0056, .0024)], "z", 20, (x, y, 0))]
        out += [p.moved(np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]), (x + .004, y + .016, .0021)) for p in M.letters(name, min(.0125, high * .085), "room_ink", out=.0004)]
        if name in ("CENTRAL", "MARKET HALL"):
            out += [flat("ROOM MAP CHANGE", ("room_blue", "room_yellow")[i % 2], x - .004, -h + .012, x + .004, y - .010, .0024), flat("ROOM MAP CHANGE", ("room_blue", "room_yellow")[i % 2], x - .016, -h + .010, x + .016, -h + .024, .0025, .004)]
    out += [flat("ROOM MAP SIGN", "room_red", -w + .012, h - .046, -w + .046, h - .012, .0024, .004)] + words("1", .022, "room_paper", -w + .023, h - .040, .0025)
    return out


def advert(wide, high, k):
    """A poster in a frame of metal: plain fields, a few shapes, a line of words, a small picture; five sorts, all invented."""
    w, h = wide / 2, high / 2
    o = rounded([(-w, -h), (w, -h), (w, h), (-w, h)], .004, 2)
    i = M.grown(o, -.010)
    ground, second, ink = (("room_blue", "room_paper", "room_paper"), ("room_yellow", "room_ink", "room_ink"), ("room_paper", "room_red", "room_ink"), ("room_red", "room_yellow", "room_paper"), ("room_ink", "room_cap", "room_paper"))[k % 5]
    out = [M.slab("ROOM ADVERT FRAME", "room_alu", o, UVW, 0, .0065, .002, seg=2, holes=(i,)), plate("ROOM ADVERT", ground, i, UVW, .0010, .0020)]
    text = ("HARBOUR SWIM SUNDAY", "FRESH BREAD EVERY DAY", "NIGHT AT THE MUSEUM", "LEARN TO SAIL", "THE CITY GARDEN IS OPEN")[k % 5]
    s = min(high * .17, (wide * .60) / max(M.wide(text, 1.0), 1))
    out += words(text, s, ink, -w + .035, h * .10, .0021) + words(("ALL AGES  ENTRY FREE", "BAKERY AT KILN PARK", "FROM EIGHT TO MIDNIGHT", "FIRST LESSON FREE", "TAKE LINE 1 TO GARDEN LANE")[k % 5], s * .46, ink, -w + .035, -h * .32, .0021)
    x, art = w - high * .62, lambda m, pts, z: out.append(plate("ROOM ADVERT ART", m, [(x + high * p, high * q) for p, q in pts], UVW, z, z + .0003))                   # noqa: E731
    disc = lambda m, p, q, r, z: art(m, [(p + r * np.cos(t), q + r * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 36, endpoint=False)], z)                                     # noqa: E731
    q = np.linspace(-.44, .44, 23)
    if k % 5 == 0:                                                                       # a sun over waves
        disc("room_yellow", .05, .10, .20, .0021)
        for i, (m, a) in enumerate((("room_paper", -.02), ("room_screen", -.13), ("room_paper", -.26))):
            art(m, [*zip(q, a + .035 * np.sin(q * 14 + i * 2)), *zip(q[::-1], a - .055 + .035 * np.sin(q[::-1] * 14 + i * 2))], .0025 + .0004 * i)
    elif k % 5 == 1:                                                                     # a loaf with its cuts
        art("room_wood", [(-.40, -.12), (-.36, -.20), (.36, -.20), (.40, -.12), (.36, .06), (.22, .16), (0, .20), (-.22, .16), (-.36, .06)], .0021)
        for c in (-.22, -.04, .14):
            art("room_paper", [(c, .0), (c + .05, .0), (c + .13, .13), (c + .08, .13)], .0025)
    elif k % 5 == 2:                                                                     # a house of columns under the moon
        disc("room_yellow", .30, .27, .09, .0021)
        art("room_ink", [(-.36, .06), (.24, .06), (-.06, .26)], .0021), art("room_ink", [(-.36, -.30), (.24, -.30), (.24, -.24), (-.36, -.24)], .0021)
        for c in (-.32, -.18, -.04, .10):
            art("room_ink", [(c, -.24), (c + .07, -.24), (c + .07, .05), (c, .05)], .0021)
    elif k % 5 == 3:                                                                     # a boat
        art("room_paper", [(-.02, -.12), (-.02, .38), (-.36, -.12)], .0021), art("room_yellow", [(.03, -.12), (.03, .26), (.28, -.12)], .0021), art("room_ink", [(-.36, -.17), (.36, -.17), (.24, -.30), (-.26, -.30)], .0021)
    else:                                                                                # leaves
        for t in np.radians((20, 65, 110, 155)):
            c, n = np.cos(t), np.sin(t)
            art("room_cap", [(.03 + c * a - n * b, -.24 + n * a + c * b) for a, b in ((.04, 0), (.20, .075), (.52, 0), (.20, -.075))], .0021)
        art("room_wood", [(.01, -.40), (.05, -.40), (.05, -.16), (.01, -.16)], .0025)
    return out


def info(wide=.62, high=.150, stop="NEXT STOP   GARDEN LANE", colour="room_lit_amber"):
    """A screen in a flat case, what it says in light."""
    w, h = wide / 2, high / 2
    o = rounded([(-w, -h), (w, -h), (w, h), (-w, h)], .012, 4)
    out = [M.slab("ROOM INFO CASE", "room_dark", o, UVW, -.050, 0, .006, seg=2), plate("ROOM INFO GLASS", "room_screen", M.grown(o, -.010), UVW, -.0005, .0012)]
    s = min(high * .26, (wide - .06) / M.wide(stop, 1.0))
    out += words(stop, s, colour, 0, high * .06, .0013, True) + words("1  HILL END", s * .72, colour, 0, -high * .30, .0013, True)
    return out


def notice(kind):
    """Small signs: (a round one that forbids, a square one that says where, a seat given to who needs it)."""
    ring = lambda r, m, w: R.turned("ROOM NOTICE", m, [(0, w), (r, w), (r, w - .0004)], "z", 28)                 # noqa: E731
    if kind == "smoke":
        a = np.radians(40)
        bar = [(-.024 * np.cos(a) - .0025 * np.sin(a), .024 * np.sin(a) - .0025 * np.cos(a)), (.024 * np.cos(a) - .0025 * np.sin(a), -.024 * np.sin(a) - .0025 * np.cos(a)), (.024 * np.cos(a) + .0025 * np.sin(a), -.024 * np.sin(a) + .0025 * np.cos(a)), (-.024 * np.cos(a) + .0025 * np.sin(a), .024 * np.sin(a) + .0025 * np.cos(a))]
        return [ring(.030, "room_red", .0006), ring(.0245, "room_paper", .0009), flat("ROOM NOTICE", "room_ink", -.017, -.0035, .012, .0035, .0012), flat("ROOM NOTICE", "room_red", .0125, -.0035, .017, .0035, .0012), plate("ROOM NOTICE", "room_red", bar, UVW, .0012, .0015)]
    out = [M.slab("ROOM NOTICE", "room_blue", rounded([(-.060, -.060), (.060, -.060), (.060, .060), (-.060, .060)], .008, 3), UVW, 0, .0008, .0003, seg=1)]
    if kind == "chair":                                                                  # a wheelchair
        q = np.radians(np.linspace(100, 370, 22))
        out += [tube("ROOM NOTICE", "room_paper", np.column_stack([-.004 + .024 * np.cos(q), -.018 + .024 * np.sin(q), 0 * q + .0008]), .0028, 6, flat=.12), R.turned("ROOM NOTICE", "room_paper", [(0, .0012), (.0065, .0012), (.0065, .0008)], "z", 20, (-.008, .040, 0)),
                flat("ROOM NOTICE", "room_paper", -.0125, -.010, -.0045, .030, .0012, .003), flat("ROOM NOTICE", "room_paper", -.0125, -.012, .018, -.005, .0013, .003), flat("ROOM NOTICE", "room_paper", -.010, .010, .014, .016, .0013, .003), flat("ROOM NOTICE", "room_paper", .013, -.036, .020, -.006, .0014, .003)]
    else:                                                                                # who needs a seat
        for x in (-.024, .022):
            out += [R.turned("ROOM NOTICE", "room_paper", [(0, .0012), (.0070, .0012), (.0070, .0008)], "z", 20, (x, .034, 0)), flat("ROOM NOTICE", "room_paper", x - .009, -.012, x + .009, .024, .0012, .006), flat("ROOM NOTICE", "room_paper", x - .007, -.044, x - .001, -.008, .0013), flat("ROOM NOTICE", "room_paper", x + .001, -.044, x + .007, -.008, .0013)]
        out.append(flat("ROOM NOTICE", "room_paper", .036, -.044, .0385, .008, .0012))
    return out


def call_point():
    """A plate with a push to talk to the driver: loudspeaker, lens, a red-ringed button."""
    out = [M.slab("ROOM CALL PLATE", "room_steel", rounded([(-.065, -.100), (.065, -.100), (.065, .100), (-.065, .100)], .010, 4), UVW, 0, .006, .002, seg=2),
           *[flat("ROOM CALL SLOT", "room_dirt", -.032, .060 - .010 * i, .032, .0635 - .010 * i, .0064, .0015) for i in range(5)],
           R.turned("ROOM CALL RING", "room_red", [(0, .008), (.026, .009), (.029, .006)], "z", 32, (0, -.040, 0)), R.turned("ROOM CALL BUTTON", "room_paper", [(0, .0135), (.014, .013), (.0165, .011), (.0165, .006)], "z", 28, (0, -.040, 0)),
           R.turned("ROOM CALL LAMP", "room_lit_green", [(0, .008), (.003, .0075), (.004, .006)], "z", 12, (.042, .066, 0))]
    out += words("HELP", .010, "room_ink", 0, -.088, .0061, True)
    return out + [R.screw((x, y, .006), (0, 0, 1), .0045) for x in (-.055, .055) for y in (-.090, .090)]


def extinguisher():
    """A small red bottle in its clips, x = away from the wall, foot at z = 0."""
    b = [(0, 0), (.046, 0), (.052, .008), (.053, .03), (.053, .29), (.047, .325), (.026, .350), (.016, .358), (.016, .375), (0, .375)]
    out = [R.turned("ROOM EXTINGUISHER", "room_red", b, "z", 36, (.066, 0, 0)), R.turned("ROOM EXTINGUISHER HEAD", "room_dark", [(0, .37), (.018, .37), (.018, .400), (.010, .408), (0, .408)], "z", 20, (.066, 0, 0)),
           rbox("ROOM EXTINGUISHER GRIP", "room_steel", (.020, .095, .010), (.066, .030, .420), .003, 1), rbox("ROOM EXTINGUISHER GRIP", "room_steel", (.020, .080, .007), (.066, .034, .402), .002, 1), tube("ROOM EXTINGUISHER HOSE", "room_rubber", M.through([(.066, -.016, .388), (.070, -.050, .372), (.078, -.066, .30), (.080, -.060, .17), (.078, -.054, .12)], .02), .0075, 10),
           R.turned("ROOM EXTINGUISHER LABEL", "room_paper", [(.0532, .12), (.0537, .12), (.0537, .23), (.0532, .23)], "z", 36, (.066, 0, 0))]
    for z in (.07, .29):
        out.append(tube("ROOM EXTINGUISHER CLIP", "room_dark", [(.0, .050, z), (.066, .057, z), (.110, .032, z), (.122, 0, z), (.110, -.032, z), (.066, -.057, z), (.0, -.050, z)], .0045, 6, spline=3))
    return out + [rbox("ROOM EXTINGUISHER PLATE", "room_dark", (.006, .13, .36), (.003, 0, .19), .002, 1)]


def signs(room, bay=None):
    """Everywhere where a car has them."""
    P, put, W = room.P, room.put, room.wall
    lo, hi = heads(room)
    k = 0
    flat_ = on_cove(room, 0, 1)
    if flat_:
        tall = min(flat_[2] - .03, .30)
        slots, line = [], bays(room, .0)
        for a, b in line:                                                                # posters along the cove, a map near each door
            n = int((b - a - .10) / .92)
            slots += [(a + (b - a) * (i + .5) / n, min(.86, (b - a) / n - .06)) for i in range(n)]
        for x, w in slots:
            for side in (1, -1):
                Rm, t, _h = on_cove(room, x, side)
                put(*R.laid(advert(w, tall, k) if (k + (side < 0)) % 4 != 1 else line_map(w, tall), Rm, t))
                k += 1
        if P.door_z[1] < hi + .01:                                                       # over a door the map, beside it a screen
            for i, (x, h) in enumerate(P.doors):
                for side in (1, -1):
                    Rm, t, _h = on_cove(room, x, side)
                    put(*R.laid(line_map(min(1.16, 2 * h - .06), tall) if (i + (side > 0)) % 2 else info(.74, min(tall, .17)), Rm, t))
    else:
        for i, (x, h) in enumerate(P.doors):                                             # on the case over the door
            zd = P.door_z[1] - .035
            y = W.half(zd) - .170 - .002
            z = (zd + .045 + room.top) / 2
            for side in (1, -1):
                Rm = np.stack([np.array([side, 0, 0.]), [0, 0, 1.], [0, -side, 0.]], 1)
                shows = (i + (side > 0)) % 2
                put(*R.laid(info(.70, .13) if shows else line_map(min(1.10, 2 * h - .1), .13), Rm, (x, side * y, z)))
                if room.style == "back" and shows:                                        # no case behind it: it hangs from the ceiling
                    put(*[rbox("ROOM INFO STEM", "room_alu", (.030, .022, room.top + .004 - z - .055), (x + u, side * (y + .026), (room.top + .004 + z + .055) / 2), .004, 2) for u in (-.22, .22)])
    # ---- notices on the panes' posts and the walls beside the doors
    for i, (x, h) in enumerate(P.doors):
        for side in (1, -1):
            q = x + side * (h + .052 + .055)
            if abs(q) < room.x1 - .1:
                z = lo + .12 if room.style != "back" else lo - .14
                Rm, t = W.frame(side, q, z - .03, z + .03, .0006)
                put(*R.laid([p.moved(np.diag([.72, .72, 1.0])) for p in notice(("seat", "smoke")[i % 2])], Rm, t + [0, 0, .20 if room.style != "back" else 0]))
    # ---- the end walls: the car's number, an extinguisher
    a, h = P.way
    f = room.bed
    for side in (1, -1):
        x = side * (room.L - .101)
        Rm = np.stack([np.array([0, -side, 0.]), [0, 0, 1.], [-side, 0, 0.]], 1)
        n = str(int(4100 + room.L * 37) + (0 if side > 0 else 0))
        half = W.half(f + h - .25)
        if half - a > .20:
            m = (a + .06 + half) / 2
            put(*R.laid(words(n, .034, "room_ink", 0, 0, .0006, True), Rm, (x, -side * m, f + h - .20)), *R.laid(notice("smoke"), Rm, (x, side * m, f + h - .22)))
            if half - a > .30 and side > 0:
                put(*[p.moved(np.diag([-side, -side, 1.0]), (x, -side * (m + .02), f + .30)) for p in extinguisher()])
                put(*R.laid(call_point(), Rm, (x, side * (m + .02), f + 1.18)))
    if bay:
        x0, x1, side = bay
        m = (x0 + x1) / 2
        Rm, t = W.frame(side, m, f + .60, f + .70, .001)
        Rm2, t2 = W.frame(side, x0 + .16, f + .55, f + .68, .001)
        if P.sill > .72:
            put(*R.laid(notice("chair"), Rm, t))
        put(*R.laid([p.moved(np.diag([.8, .8, 1.0])) for p in call_point()], Rm2, t2))


__all__ = ["signs"]
