"""The seats (task 0888e): a city shell, a regional seat, a coach seat with belt and headrest, an old bench. Two people on one shape.

Every kind has its cushion's top 0.45 above the platform and the hollow of its back at x = -0.56, so the same persons sit on all of them (``people.py``). The
step up from the aisle, on which the row stands, is drawn with it. ``stand`` -1: a bench on the box over a wheel, without legs and step."""
from __future__ import annotations

import numpy as np

from ..bus_frame import Seat
from ..spec import Field, Option
from ._make import FRONT, Bench, bend, pad, plate, platform, rbox, rounded, tube

Y = (.532, .978)                        # the middle of each seat
TOP = .45                               # the cushion above the platform
COVERS = Field("cover", "Cover", (Option("blue", "Blue", 4), Option("grey", "Grey", 3), Option("red", "Red", 2), Option("green", "Green", 2)))
BROWN = Field("cover", "Cover", (Option("brown", "Brown imitation leather", 3), Option("green", "Green", 1), Option("red", "Red", 1)))


def base(b, v):
    """The step the row stands on, and what carries the seats: a beam from the wall and one leg at the aisle, so the floor is easy to sweep."""
    if v.stand > .02:
        platform(b, 0, -v.row_pitch, v.half - .055, -v.stand, 0)
        if v.close:
            b.add(rbox("STEP EDGE", "rail_yellow", (v.row_pitch, .022, .004), (-v.row_pitch / 2, .318, .002), 0, 0), rbox("STEP EDGE", "rail_yellow", (v.row_pitch, .004, .022), (-v.row_pitch / 2, .304, -.011), 0, 0))
    if not b.near:
        return
    if v.stand >= 0:
        b.add(rbox("SEAT LEG", "shell_dark", (.07, .045, .30), (-.40, .46, .15), .012 if v.close else 0, v.pick(2, 0, 0)), rbox("SEAT BEAM", "shell_dark", (.06, v.half - .06 - .40, .05), (-.40, (v.half - .06 + .40) / 2, .315), 0, 0))
        if v.close:
            b.add(rbox("SEAT LEG", "shell_dark", (.30, .06, .012), (-.40, .46, .006), .004, 1))
    else:
        b.add(rbox("SEAT BEAM", "shell_dark", (.34, .80, .03), (-.36, .755, .372), 0, 0))


def dark(b, mat, back):
    """In traffic: the outline of a row, dark behind the glass."""
    b.block("BENCH", mat, (.42, .88, .12), (-.36, .755, .39), 0, 0)
    b.block("BENCH", mat, (.10, .88, back - .40), (-.65, .755, (back + .40) / 2), 0, 0)


def city(v):
    """A thin shell from the front lip over the hollow up the back, a padded inlay in seat and back, a yellow grip at the aisle."""
    b, cover = Bench(v), "cover_" + v.cover
    base(b, v)
    if not b.near:
        dark(b, cover, .96)
        return b.done()
    if v.full:
        from ._trim import bearers, piping
        bearers(b, v, False)
        for y in Y:
            piping(b, y, False)
    line = [(-.135, .405), (-.18, .428), (-.36, .418), (-.51, .425), (-.575, .475), (-.605, .60), (-.648, .82), (-.675, .965)]
    if v.full:
        line[:2] = [(-.207, .395), (-.24, .425)]
    line = bend(line, 2) if v.close else [line[k] for k in (0, 2, 4, 7)]
    for y in Y:
        k = len(line)
        wide = [.218] * (k - 3) + [.214, .200, .165] if v.close else [.215, .218, .216, .185]
        b.add(pad("SEAT SHELL", "shell_grey", line, wide, .020, v.pick(20, 6, 0), .016, .5, 3.0, y))
        if v.close:
            b.add(pad("SEAT", cover, bend([(-.217 if v.full else -.17, .444), (-.33, .440), (-.49, .447)], 3), .178, .026, 14, .007, .4, 5, y), pad("SEAT", cover, bend([(-.578, .56), (-.605, .70), (-.640, .885)], 3), [.170] * 5 + [.162, .150], .026, 14, .007, .4, 5, y))
        else:
            b.add(pad("SEAT", cover, [(-.16, .446), (-.49, .446)], .180, .030, 6, 0, 0, 5, y), pad("SEAT", cover, [(-.575, .55), (-.638, .885)], .165, .030, 6, 0, 0, 5, y))
    b.add(tube("SEAT GRIP", "rail_yellow", [(-.672, .345, .80), (-.700, .333, .90), (-.716, .345, .985), (-.722, .40, 1.015), (-.722, .60, 1.015), (-.712, .66, .985), (-.690, .665, .93)] if v.close else [(-.690, .345, .84), (-.720, .345, 1.01), (-.720, .62, 1.01), (-.700, .64, .93)], .0135, v.pick(8, 3, 3), spline=v.pick(2, 0, 0)))
    return b.done()


def regional(v):
    """Thicker upholstery in a dark back shell, an armrest at the aisle, a grip along the top."""
    b, cover = Bench(v), "cover_" + v.cover
    base(b, v)
    if not b.near:
        dark(b, cover, 1.08)
        return b.done()
    seat = bend([(-.145, .402), (-.25, .409), (-.42, .404), (-.55, .402)], v.pick(2, 1, 1))
    back = bend([(-.585, .44), (-.612, .60), (-.650, .80), (-.690, .98), (-.708, 1.085)], v.pick(2, 1, 1))
    if not v.close:
        seat, back = seat[[0, 3]], back[[0, 2, 4]]
    for y in Y:
        b.add(pad("SEAT", cover, seat, .215, .084, v.pick(18, 6, 0), .012, .35, 4, y), pad("SEAT", cover, back, .213 if not v.close else [.213] * 6 + [.208, .196, .175], .056, v.pick(18, 6, 0), .016, .35, 4, y))
        if v.close:
            b.add(pad("SEAT SHELL", "shell_dark", back - [.034, 0], [.218] * 6 + [.213, .202, .182], .016, 14, .010, .4, 4, y))
            for z in (.62, .78, .94):                                  # quilted across: a dark seam in the back
                b.add(tube("SEAT SEAM", "shell_dark", [(-.558 - (z - .5) * .215, y - .165, z), (-.562 - (z - .5) * .215, y, z), (-.558 - (z - .5) * .215, y + .165, z)], .0035, 4))
    b.add(tube("SEAT GRIP", "rail_yellow", [(-.735, .36, 1.00), (-.752, .36, 1.115), (-.752, .67, 1.115), (-.735, .67, 1.00)], .013, v.pick(8, 3, 3)))
    if v.close:
        b.add(pad("ARMREST", "shell_dark", [(-.26, .655), (-.45, .650), (-.60, .640)], .024, .040, 10, 0, .4, 4, .322))
    return b.done()


def coach(v):
    """A soft high seat with side cushions, a white cover on the headrest, a belt with its red buckle; behind it a folding table, a net and a grip."""
    b, cover = Bench(v), "cover_" + v.cover
    base(b, v)
    if not b.near:
        dark(b, cover, 1.20)
        return b.done()
    if v.full:
        from ._trim import bearers, piping, tray
        from ._full import swing
        bearers(b, v, True)
    seat = bend([(-.199 if v.full else -.135, .403), (-.24, .410), (-.42, .404), (-.55, .404)], v.pick(3, 1, 1))
    back = bend([(-.590, .43), (-.615, .60), (-.650, .80), (-.688, 1.00), (-.712, 1.17)], v.pick(3, 1, 1))
    if not v.close:
        seat, back = seat[[0, 3]], back[[0, 2, 4]]
    for y in Y:
        b.add(pad("SEAT", cover, seat, .218, .088, v.pick(22, 4, 0), .022, v.pick(.35, 0, 0), 4, y), pad("SEAT", cover, back, .216 if not v.close else [.216] * 9 + [.212, .204, .192, .175], .066, v.pick(22, 6, 0), .030, .35, 4, y))
        head = [(-.640, 1.005), (-.655, 1.09), (-.676, 1.175)]
        if v.close:
            b.add(pad("HEADREST", cover, bend(head, 2), .128, .050, 14, .010, .4, 4, y))
        b.add(pad("HEADREST COVER", "wear_white", [(-.633, 1.055), (-.650, 1.12), (-.667, 1.190)] if v.close else [(-.630, 1.07), (-.662, 1.19)], .112, .046, v.pick(12, 4, 0), .010, .3, 4, y))
        if not v.close:
            continue
        b.add(pad("SEAT SHELL", "shell_dark", bend([(-.640, .46), (-.660, .62), (-.692, .82), (-.727, 1.02), (-.746, 1.13)], 2), [.216] * 6 + [.208, .198, .180], .016, 14, .010, .4, 4, y))
        for q in (-.105, .105):                                       # two seams along seat and back
            b.add(tube("SEAT SEAM", "shell_dark", [(-.17, y + q, .449), (-.36, y + q, .450), (-.52, y + q, .449)], .003, 4), tube("SEAT SEAM", "shell_dark", [(-.566, y + q, .58), (-.612, y + q, .82), (-.640, y + q, .97)], .003, 4))
        s = 1 if y < .7 else -1                                       # the belt from the shoulder over the back, its buckle between the seats
        if v.full:
            q = y - s * .202
            b.add(tube("SEAT BELT", "black", [(-.657, q, 1.06), (-.586, q, .82), (-.542, q, .56), (-.50, q, .47)], .019, 8, flat=.12, spline=3))
        else:
            b.add(tube("SEAT BELT", "black", [(-.655, y - s * .160, 1.06), (-.572, y - s * .125, .82), (-.520, y - s * .165, .56), (-.500, y - s * .200, .47)], .020, 6, flat=.12, spline=3))
        b.block("BELT BUCKLE", "black", (.030, .024, .075), (-.500, y + s * .196, .485), .006, 1), b.block("BELT BUCKLE", "button_red", (.024, .018, .010), (-.500, y + s * .196, .526), .003, 1)
        if v.full:
            piping(b, y, True)
            if v.has_trays:
                tray(b, y, Y.index(y))
            for z, x in ((1.06, -.655), (.47, -.5)):
                b.block("BELT ANCHOR", "chassis", (.050, .049, .030), (x, y - s * .202, z), .005, 2)
            continue
        b.add(plate("TABLE", "shell_grey", rounded([(y - .165, .64), (y + .165, .64), (y + .165, .90), (y - .165, .90)], .03, 3), FRONT, 0, .014).moved(LEAN, (-.602, 0, 0)))
        b.add(rbox("NET", "black", (.018, .30, .13), (-.695, y, .535), .008, 1), tube("NET EDGE", "shell_dark", [(-.708, y - .15, .602), (-.708, y + .15, .602)], .006, 5))
    for y in (.318, .755) if v.close else (.318,):
        b.add(pad("ARMREST", "shell_dark", [(-.24, .668), (-.45, .662), (-.62, .650)] if v.close else [(-.24, .668), (-.62, .65)], .026, .044, v.pick(10, 4, 0), 0, v.pick(.4, 0, 0), 4, y))
    if v.close:
        b.add(tube("SEAT GRIP", "shell_dark", [(-.725, .330, .98), (-.738, .318, 1.02), (-.742, .318, 1.10), (-.730, .330, 1.15)], .012, 8))
    if v.full:
        swing(b, v)
    return b.done()


def bench(v):
    """One bench for two on a chromed frame: flat cushions with piping, a bar along the top to hold on to."""
    b, cover = Bench(v), "cover_" + v.cover
    base(b, v)
    if not b.near:
        dark(b, cover, .90)
        return b.done()
    n, m = v.pick(24, 6, 0), .755
    seat, back = [(-.145, .400), (-.34, .404), (-.55, .398)], [(-.592, .50), (-.622, .66), (-.660, .85)]
    b.add(pad("BENCH", cover, bend(seat, 3) if v.close else seat[::2], .440, .090, n, 0, .35, 7, m), pad("BENCH", cover, bend(back, 3) if v.close else back[::2], .440, .055, n, 0, .35, 7, m))
    if v.close:
        b.add(rbox("BENCH SHELL", "shell_grey", (.012, .86, .42), (0, 0, 0), .004, 1).moved(LEAN, (-.660, m, .675)))
        for x, z in ((-.158, .446), (-.55, .444)):
            b.add(tube("PIPING", "shell_dark", [(x, m - .42, z), (x, m + .42, z)], .004, 5))
        b.add(tube("SEAT SEAM", "shell_dark", [(-.16, m, .449), (-.36, m, .452), (-.54, m, .446)], .003, 4))
    b.add(tube("SEAT GRIP", "chrome", [(-.585, .312, .40), (-.640, .312, .62), (-.690, .312, .86), (-.700, .335, .93), (-.703, .39, .945), (-.703, 1.12, .945), (-.700, 1.175, .93), (-.690, 1.198, .86), (-.640, 1.198, .62), (-.585, 1.198, .40)] if v.close else
               [(-.60, .312, .45), (-.703, .312, .945), (-.703, 1.198, .945), (-.60, 1.198, .45)], .0135, v.pick(10, 4, 3)))
    return b.done()


_a = np.radians(11.0)
LEAN = np.array([[np.cos(_a), 0, -np.sin(_a)], [0, 1, 0], [np.sin(_a), 0, np.cos(_a)]])               # as the backs lean
ASKS = ("half", "stand", "row_pitch")
MODULES = (Seat("city", "City shells", city, asks=ASKS, fields=(COVERS,), fits=("service",), weight=3), Seat("regional", "Regional seats", regional, asks=ASKS, fields=(COVERS,), not_for=("old",), weight=2),
           Seat("travel", "Coach seats with belts", coach, asks=ASKS, fields=(COVERS,), weight=2), Seat("bench", "Old benches", bench, asks=ASKS, fields=(BROWN,), fits=("old",)))
