"""What drives a machine and what one sees of it (task 0891a): an exhaust, a gas bottle, a battery's cover with its plug."""
from __future__ import annotations

from . import forklift_35 as F35, tele_turning as TT, telehandler_17 as T17
from ._kit import SIDE, Bench, Drive, bent, math, np, plate, rbox, revolve, rounded, tube  # noqa: F401


def flap(v, b, name="ENGINE COVER"):
    """The cover on the side(s), its joint and latch."""
    if not v.flap or not v.near:
        return
    x0, x1, y, z0, z1 = v.flap
    if x1 - x0 < .22 or z1 - z0 < .22:                                # no room for one
        return
    for s in ((1, -1) if y > 0 else (-1,)):
        o = rounded([(x0 + .04, z0 + .05), (x1 - .04, z0 + .05), (x1 - .04, z1 - .05), (x0 + .04, z1 - .05)], .04, v.pick(6, 3, 1))
        yy = s * abs(y)
        b.add(plate(name, "body", o, SIDE, *sorted((yy - s * .010, yy + s * .008)), .003), rbox("COVER LATCH", "black", (.07, .012, .035), ((x0 + x1) / 2, yy + s * .012, z1 - .11), .004, 1))


def exhaust(v, b, r=.030):
    if not v.exhaust:
        return
    x, y, z, *side = v.exhaust                                        # a fourth number: its end turns to that side, away from a driver behind it
    ex, ey = (.04, .11 * side[0]) if side else (-.10, 0)
    path = bent([(x, y, z - .32), (x, y, z + .42), (x + ex, y + ey, z + .50)], .06)
    if v.full:
        from ..machine_arm import along
        end = np.array(path[-1])
        R = along(end - path[-2])
        b.add(tube("EXHAUST", "steel", path, r, 32, caps=False),
              tube("EXHAUST BORE", "black", path[::-1], r-.004, 32, caps=False),
              revolve("EXHAUST RIM", "steel", [(r-.004,-.01),(r,-.01),(r,0),(r-.004,0)],32,"x",closed=True).moved(R,end))
    else:
        b.add(tube("EXHAUST", "steel", path, r, v.pick(18, 12, 5)))
    b.add(revolve("EXHAUST FOOT", "black", [(0, 0), (r * 1.7, 0), (r * 1.7, .015), (0, .015)], 18, "z").moved(t=(x, y, z)))
    if v.near:
        b.add(tube("HEAT SHIELD", "black", [(x, y, z + .06), (x, y, z + .34)], r * 1.45, v.pick(18, 12, 5)))


def diesel(v):
    if v.look == F35.LOOK:
        return F35.drive(v)
    if v.look == T17.LOOK:
        return T17.drive(v)
    if v.look == TT.LOOK:
        return TT.drive(v)
    b = Bench(v)
    flap(v, b)
    exhaust(v, b, .030 * max(1.0, min(2.0, (v.lifts / 4) ** .4)))
    return b.done()


def gas(v):
    """The bottle lies across on the counterweight, strapped in its cradle."""
    b, (x, y, z), r, h = Bench(v), v.bottle, .150, .27
    flap(v, b)
    zc = z + r + .05
    prof = [(0, -h - .06), (r * .6, -h - .05), (r, -h + .02), (r, h - .04), (r * .72, h + .03), (.045, h + .06), (.045, h + .09), (0, h + .09)]
    b.add(revolve("GAS BOTTLE", "alu", prof, v.pick(40, 24, 8)).moved(t=(x, y, zc)))
    for s in (-.16, .14):
        b.add(rbox("BOTTLE CRADLE", "black", (.32, .05, .34), (x, y + s, z - .065), .008, 1))
        if v.near:
            b.add(revolve("BOTTLE STRAP", "steel", [(r + .001, s - .02), (r + .006, s - .02), (r + .006, s + .02), (r + .001, s + .02)], 28, closed=True).moved(t=(x, y, zc)))
    if v.near:
        b.add(revolve("BOTTLE COLLAR", "steel", [(.095, h + .02), (.100, h + .12), (.094, h + .12), (.089, h + .02)], 20, closed=True).moved(t=(x, y, zc)), rbox("BOTTLE VALVE", "steel", (.03, .07, .05), (x, y + h + .10, zc), .008, 1),
              tube("GAS HOSE", "red_hose", [(x, y + h + .13, zc), (x + .08, y + h + .15, zc), (x + .16, y + h + .08, zc - .08), (x + .20, y + h - .02, z - .12)], .008, 8, spline=v.pick(6, 4, 0)))
    return b.done()


def electric(v):
    if v.look == F35.LOOK:
        return F35.drive(v, "electric")
    if v.look == T17.LOOK:
        return T17.drive(v, "electric")
    if v.look == TT.LOOK:
        return TT.drive(v, "electric")
    b = Bench(v)
    flap(v, b, "BATTERY COVER")
    if v.flap and v.near and v.flap[1] - v.flap[0] > .32:
        x0, x1, y, z0, z1 = v.flap
        s = 1 if y > 0 else -1
        b.add(rbox("CHARGING PLUG", "black", (.12, .016, .10), (x1 - .16, y + s * .010, z0 + .16), .012, 2), rbox("CHARGE LAMP", "mark_green", (.05, .006, .012), (x1 - .16, y + s * .019, z0 + .235), .002, 1))
    return b.done()


REAL = ("look", "wheelbase", "width", "top", "n")                          # the finished look and its measures
MODULES = (Drive("diesel", "Diesel", diesel, full=True, version=3, weight=5, asks=("flap", "exhaust", "lifts", *REAL), gives=("engine",)),
           Drive("gas", "Gas", gas, weight=2, asks=("flap", "bottle"), gives=("engine", "bottle"), needs=(("-place:walk", "A machine to walk behind does not run on gas"),)),
           Drive("electric", "Electric", electric, version=2, weight=4, asks=("flap", "exhaust", *REAL), gives=("battery",)))
