"""What some special bodies hang on the frame's side: a locker in the body's colour that opens, the blower of a silo (task 0883i). Things as those of chassis/, so
they find their place between the axles by themselves and never stand in a wheel or in the fuel tank."""
from __future__ import annotations

from ..truck_frame import Field, Number, Option, Thing
from ._special import Shop


def locker(v):
    b, L = Shop(v), v.length
    b.lockers("LOCKER", "body", .0, L, -.56, -.04, 1.22, .50, 1 if L < 1.15 else 2, 1, v.doors == "open", "locker", inside=_inside)
    for d in (.14, L - .14):
        b.beam("LOCKER BRACKET", "chassis", (d, .46, -.10), (d, .74, -.10), .05, .10)
    b.boxes = [((L, .5, .52), (-L / 2, .97, -.30))]
    return b.done()


def _inside(b, k, d0, d1, z0, z1, y0, y1):
    from .recovery import tools
    tools(b, k, d0, d1, z0, z1, y0, y1)


def blower(v):
    b, y = Shop(v), .98
    b.box("BLOWER FRAME", "chassis", (.02, .98), (.46, .53), (-.52, -.06), .008)
    for d in (.10, .62):
        b.beam("BLOWER BRACKET", "chassis", (d, .50, -.50), (d, 1.16, -.50), .05, .05)
    b.lathe("BLOWER", "castiron", [(0, -.24), (.16, -.24), (.19, -.20), (.19, .18), (.16, .22), (0, .22)], (.34, y - .06, -.28), "y", 26)
    for q in (-.16, -.08, .0, .08) if b.near else ():
        b.lathe("BLOWER FIN", "castiron", [(.188, q - .008), (.215, q - .008), (.215, q + .008), (.188, q + .008)], (.34, y - .06, -.28), "y", 22)
    b.lathe("AIR FILTER", "black", [(0, 0), (.13, 0), (.14, .03), (.14, .30), (.12, .33), (0, .33)], (.78, y, -.46), "z", 20)
    b.pipe("BLOWER INTAKE", "alu", [(.52, y, -.26), (.66, y, -.26)], .05, 12)
    b.pipe("BLOWER PIPE", "alu", [(.34, y, -.10), (.34, y, -.03), (.34, .62, -.03), (.92, .62, -.03)], .045, 12, bend=.06)
    b.boxes = [((.98, .7, .5), (-.49, .86, -.28))]
    return b.done()


MODULES = (
    Thing("side_locker", "Locker in the body's colour", locker, weight=1, where="side", grow="length", likes=1.1, room=lambda v: v.length or .6, most=3, mass=.08,
          fields=(Number("length", "Length", .6, 1.8, .05), Field("doors", "Doors", (Option("shut", "Shut", 9), Option("open", "Open", 0))))),
    Thing("blower", "Silo blower", blower, weight=0, where="side", room=lambda v: 1.0, mass=.35, needs=(("silo", "A blower belongs to a silo"),)),
)
