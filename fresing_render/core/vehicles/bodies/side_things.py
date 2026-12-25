"""What some special bodies hang on the frame's side: a locker in the body's colour that opens, the blower of a silo (task 0883i). Things as those of chassis/, so
they find their place between the axles by themselves and never stand in a wheel or in the fuel tank."""
from __future__ import annotations

from ..truck_frame import Field, Number, Option, Thing
from ._special import Shop, math, np, rounded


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


def fuel_cabinet(v):
    """The outlets of a fuel tank: one coupling per compartment, pipes going up behind, the meter; a roller shutter before it."""
    b, L, y = Shop(v), v.length, 1.22
    z0, z1 = -.64, .02
    b.lockers("VALVE CABINET", "alu", .0, L, z0, z1, y, .42, 1, 1, v.doors == "open", "cabinet", shut="roller")
    for d in (.12, L - .12):
        b.beam("LOCKER BRACKET", "chassis", (d, .46, -.10), (d, .82, -.10), .05, .10)
    if b.near and (b.close or v.doors == "open"):
        for d in np.linspace(.16, L - .46, max(2, round((L - .5) / .2))):
            b.pipe("OUTLET PIPE", "alu", [(d, y - .33, z1 - .05), (d, y - .33, z0 + .18), (d, y - .16, z0 + .18)], .045, 10, bend=.09)
            b.valve((float(d), y - .13, z0 + .18), "y", .050)
        b.box("METER", "body", (L - .33, L - .08), (y - .34, y - .10), (z0 + .12, z0 + .42), .03, 2)
        b.box("METER FACE", "plate_white", (L - .29, L - .12), (y - .10, y - .094), (z0 + .26, z0 + .37), .004)
    b.boxes = [((L, .42, .64), (-L / 2, 1.0, -.31))]
    return b.done()


def sweep_gear(v):
    """One side of a sweeper: the channel brush out to the kerb, the nozzle on its rollers, its pipe up into the hopper."""
    b = Shop(v)
    down = v.pose == "down"
    g = -v.frame_z + (.0 if down else .16)
    yb, db, dn, SUB = .92 + (.28 if down else 0.0), .36, .82, .10
    b.lathe("BRUSH DISC", "body", [(0, .30), (.05, .30), (.06, .20), (.22, .19), (.22, .16), (0, .16)], (db, yb, g), "z", 24)
    m = 48 if b.close else 20 if b.near else 0
    for q in range(m):                                                    # bundles of steel wire, spread outwards
        c, s = math.cos(2 * math.pi * q / m), math.sin(2 * math.pi * q / m)
        b.beam("BRUSH WIRE", "steel", (db + .19 * c, yb + .19 * s, g + .17), (db + .33 * c, yb + .33 * s, g + .005), .022, .012, 0)
    if not b.near:
        b.lathe("BRUSH WIRE", "steel", [(0, 0), (.33, 0), (.20, .17), (0, .17)], (db, yb, g), "z", 12)
    b.lathe("BRUSH MOTOR", "black", [(0, 0), (.07, 0), (.07, .14), (0, .14)], (db, yb, g + .30), "z", 14)
    b.beam("BRUSH ARM", "body", (db + .05, .48, SUB - .30), (db, yb - .02, g + .37), .07, .07)
    b.ram((db + .16, .48, SUB - .16), (db + .05, yb - .16, g + .44), .025, .5)
    b.sheet("NOZZLE", "body", rounded([(dn - .15, g + .04), (dn + .13, g + .04), (dn + .10, g + .22), (dn - .08, g + .22)], .03, 3), "side", .62, 1.18, .010)
    b.box("NOZZLE RUBBER", "rubber", (dn - .16, dn + .14), (.61, 1.19), (g + .01, g + .06), 0)
    b.pipe("NOZZLE PIPE", "rubber", [(dn, .92, g + .20), (dn, .92, g + .42), (dn, .80, SUB - .06), (dn, .80, SUB + .10)], .11, 18, bend=.16)
    for q in (.66, 1.14):
        b.lathe("NOZZLE WHEEL", "rubber", [(0, -.03), (.08, -.03), (.08, .03), (0, .03)], (dn + .14, q, g + .08), "y", 16)
    b.hose([(db, yb, g + .44), (db + .14, .85, g + .60), (db + .20, .62, SUB - .25), (db + .30, .48, SUB - .05)], .010)
    if b.near:
        b.box("SPRAY HEAD", "black", (db - .32, db - .27), (yb - .03, yb + .03), (g + .28, g + .33), .006)
    b.boxes = [((1.0, .6, .5), (-.52, .9, g + .3))]
    return b.done()


MODULES = (
    Thing("fuel_cabinet", "Valve cabinet of a fuel tank", fuel_cabinet, weight=0, where="side", grow="length", likes=1.55, room=lambda v: v.length or .9, mass=.15, needs=(("fuel", "A valve cabinet belongs to a fuel tank"),),
          fields=(Number("length", "Length", .9, 1.8, .05), Field("doors", "Shutter", (Option("shut", "Shut", 9), Option("open", "Open", 0))))),
    Thing("sweep_gear", "Brush and suction nozzle", sweep_gear, weight=0, where="side", asks=("frame_z",), room=lambda v: 1.05, mass=.2, needs=(("sweeps", "Brush and nozzle belong to a road sweeper"),),
          fields=(Field("pose", "Stands", (Option("up", "Lifted", 9), Option("down", "On the road, sweeping", 0))),)),
    Thing("side_locker", "Locker in the body's colour", locker, weight=1, where="side", grow="length", likes=1.1, room=lambda v: v.length or .6, most=3, mass=.08,
          fields=(Number("length", "Length", .6, 1.8, .05), Field("doors", "Doors", (Option("shut", "Shut", 9), Option("open", "Open", 0))))),
    Thing("blower", "Silo blower", blower, weight=0, where="side", room=lambda v: 1.0, mass=.35, needs=(("silo", "A blower belongs to a silo"),)),
)
