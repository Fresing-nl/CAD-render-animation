"""The ceiling (task 0905h): panels from joint to joint, trays with the lamps' covers, slots the air comes out of, hatches, loudspeakers, a camera, a smoke alarm."""
from __future__ import annotations

import numpy as np

from ... import machine_kit as M
from ...kit import TOP, join, plate, rbox, rounded
from . import _room as R
from .walls import cove

LAMP, HALF = .620, .0625                                                             # the lamps' middle from the car's middle, half their covers' width


def ceiling(room, lamps):
    """``lamps`` = {1: the lamp's name on the left, -1: on the right}; the covers take it."""
    cz, st = room.top, room.st
    _line, end = cove(room)
    a, b = room.x0, room.x1
    n = max(1, round((b - a) / 1.85))
    old = room.style == "old"
    t = HALF + .016
    middle = [(LAMP - t if not old else end + .004, cz), (0, cz)]
    if room.style == "back":                                                             # a duct along the middle, a little lower
        middle = R.soft([(LAMP - t, cz), (.345, cz), (.320, cz - .032), (0, cz - .032)], [.02, .02], 4)
    middle = np.concatenate([np.asarray(middle), (np.asarray(middle) * [-1, 1])[::-1][1:]])
    room.put(R.run("ROOM CEILING GROUND", "room_dirt", [(-end - .03, cz + .05), (end + .03, cz + .05)], a, b, (0.0, None)))
    for k in range(n):
        p, q = a + (b - a) * k / n + .002, a + (b - a) * (k + 1) / n - .002
        room.put(R.run("ROOM CEILING", st["panel"], middle, p, q, (0.0, None)))
        for x, s in ((p, 1), (q, -1)):                                                   # the panel's folded edge
            room.put(R.run("ROOM CEILING EDGE", st["panel"], middle + [0, .012], x, x + s * .0006, (0.0, None)))
        if not old:
            room.both(R.run("ROOM CEILING", st["panel"], [(end + .004, cz), (LAMP + t, cz)], p, q, (0.0, None)))
        for x in (p + .05, q - .05):
            for y in ((-.36, .36) if room.style != "back" else (-.27, .27)):
                room.put(R.screw((x, y, cz - (.032 if room.style == "back" else 0)), (0, 0, -1), .0045))
    if old:
        return round_lamps(room, lamps)
    trays(room, lamps, t)
    if end - LAMP - t > .06:
        slots(room, (end + LAMP + t) / 2, cz)
    fittings(room, cz - (.032 if room.style == "back" else 0))


def trays(room, lamps, t):
    """A folded tray the whole length, in it covers of 1.2 m, a joint piece between two."""
    cz, a, b = room.top, room.x0, room.x1
    line = [(LAMP + t, cz + .0005), (LAMP + t - .003, cz - .004), (LAMP + t - .012, cz - .004), (LAMP + t - .014, cz + .030), (LAMP - t + .014, cz + .030), (LAMP - t + .012, cz - .004), (LAMP - t + .003, cz - .004), (LAMP - t, cz + .0005)]
    room.both(R.run("ROOM LAMP TRAY", "room_alu", line, a, b, (LAMP, None)))
    x0, x1 = a + .20, b - .20
    n = max(1, round((x1 - x0) / 1.225))
    w = (x1 - x0) / n
    w0 = HALF - .001
    c = R.soft([(LAMP - w0, cz + .020), (LAMP - w0 + .004, cz - .004), (LAMP - .030, cz - .010), (LAMP + .030, cz - .010), (LAMP + w0 - .004, cz - .004), (LAMP + w0, cz + .020)], [.006, .03, .03, .006], 4)
    for k in (1, -1):
        ps = [R.run("CEILING LIGHT", "white_lamp", c * [k, 1], x0 + i * w + .0125, x0 + (i + 1) * w - .0125, (k * LAMP, None)) for i in range(n)]
        p = join(ps, name="CEILING LIGHT")
        p.lamp = lamps.get(k, "")
        room.put(p)
    for i in range(n + 1):
        x = x0 + i * w
        room.both(R.run("ROOM LAMP JOINT", "room_alu", c + [0, -.0012], x - .0125, x + .0125, (LAMP, None)))


def slots(room, y, cz):
    """The air's outlet: a dark gap with vanes every 11 cm between two lips."""
    a, b = room.x0 + .05, room.x1 - .05
    room.both(plate("ROOM AIR GROUND", "room_dirt", [(a, y - .012), (b, y - .012), (b, y + .012), (a, y + .012)], TOP, cz - .0008, cz),
              *[rbox("ROOM AIR LIP", "room_alu", (b - a, .004, .009), ((a + b) / 2, y + u * .013, cz - .004), .0015, 1) for u in (1, -1)],
              *[rbox("ROOM AIR VANE", "room_alu", (.0022, .024, .007), (x, y, cz - .0038), 0, 0) for x in np.arange(a + .055, b, .055)])


def fittings(room, z):
    """What is let into the middle: hatches with locks, loudspeakers of small holes, a camera's dome, a smoke alarm, a thermometer's cap."""
    P, st = room.P, room.st
    doors = [x for x, _h in P.doors] or [0.0]
    free = [x for x in np.linspace(room.x0 + .7, room.x1 - .7, 9) if all(abs(x - q) > .75 for q in doors)]
    for x in free[1::3]:
        o = rounded([(x - .24, -.24), (x + .24, -.24), (x + .24, .24), (x - .24, .24)], .015, 3)
        room.put(plate("ROOM LID GAP", "room_dirt", o, TOP, z - .0006, z + .0004), M.slab("ROOM LID", st["panel"], M.grown(o, -.003), TOP, z - .002, z + .002, .001, seg=1),
                 *[R.turned("ROOM LID LOCK", "room_steel", [(0, .0005), (.005, .0005), (.0055, .0020), (.010, .0016), (.011, 0)], "z", at=(0, 0, 0), n=16).moved(np.diag([1., -1, -1]), (x + u * .205, w * .19, z - .002)) for u in (1, -1) for w in (1, -1)])
    for x in free[::3]:
        speaker(room, x, .0, z)
    for x in (doors[0] - .30, doors[-1] + .30):
        if abs(x) < room.x1 - .2:
            room.put(R.turned("ROOM CAMERA RING", "room_wall", [(.040, .020), (.054, .012), (.060, 0)], "z", n=32).moved(np.diag([1., -1, -1]), (x, .13, z)),
                     R.turned("ROOM CAMERA", "room_screen", [(0, .044), (.016, .041), (.030, .032), (.040, .018), (.042, 0)], "z", n=28).moved(np.diag([1., -1, -1]), (x, .13, z)))
    x = float(np.mean(doors[:2])) if len(doors) > 1 else doors[0] + .2
    room.put(R.turned("ROOM SMOKE ALARM", "room_wall", [(0, .034), (.030, .032), (.036, .024), (.040, .022), (.050, .012), (.052, 0)], "z", n=32).moved(np.diag([1., -1, -1]), (x, -.14, z)),
             R.turned("ROOM SMOKE ALARM LAMP", "room_lit_red", [(0, .003), (.002, .002), (.003, 0)], "z", n=8).moved(np.diag([1., -1, -1]), (x + .040, -.14, z - .019)))


def speaker(room, x, y, z):
    room.put(R.turned("ROOM SPEAKER", room.st["wall"], [(0, .003), (.072, .003), (.078, .0015), (.080, 0)], "z", n=40).moved(np.diag([1., -1, -1]), (x, y, z)))
    dot = [(0, 0)] + [(.011 * r * np.cos(q), .011 * r * np.sin(q)) for r in range(1, 6) for q in np.linspace(0, 2 * np.pi, 6 * r, endpoint=False)]
    room.put(*[plate("ROOM SPEAKER HOLE", "room_dirt", [(x + u + .0032 * np.cos(q), y + w + .0032 * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 6, endpoint=False)], TOP, z - .0034, z - .0026) for u, w in dot])


def round_lamps(room, lamps):
    """Two rows of glass bowls in rings of metal, a moulding along each row."""
    cz, a, b = room.top, room.x0, room.x1
    n = max(2, round((b - a) / 1.15))
    xs = a + (np.arange(n) + .5) * (b - a) / n
    down = np.diag([1., -1, -1])
    for k in (1, -1):
        p = join([R.turned("CEILING LIGHT", "white_lamp", [(0, .062), (.035, .059), (.066, .048), (.088, .029), (.097, .010), (.098, 0)], "z", n=32).moved(down, (x, k * LAMP, cz)) for x in xs], name="CEILING LIGHT")
        p.lamp = lamps.get(k, "")
        room.put(p)
    for x in xs:
        room.both(R.turned("ROOM LAMP RING", "room_steel", [(.095, .004), (.097, .013), (.104, .015), (.118, .009), (.122, 0)], "z", n=40).moved(down, (x, LAMP, cz)))
        for q in np.radians((30, 150, 270)):
            room.both(R.screw((x + .110 * np.cos(q), LAMP + .110 * np.sin(q), cz - .0125), (0, 0, -1), .0035))
    for y in (.40,):
        room.both(M.slab("ROOM CEILING STRIP", "room_wood", rounded([(y - .016, cz + .001), (y + .016, cz + .001), (y + .012, cz - .008), (y - .012, cz - .008)], .003, 2), R.FRONT, a, b, .0, seg=1))
    for x in ((a + b) / 2 - .6, (a + b) / 2 + .6):
        speaker(room, x, 0, cz)
    for x in np.arange(a + .9, b - .8, 1.8):                                             # a cowl the air leaves by
        room.put(R.turned("ROOM AIR COWL", "room_steel", [(0, .018), (.05, .018), (.075, .012), (.080, .004), (.082, 0)], "z", n=32).moved(down, (x, 0, cz))) if abs(x - (a + b) / 2) > .8 else None


__all__ = ["ceiling"]
