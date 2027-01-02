"""One rear lamp tub on a three-point carrier. The opposite one is a reflection."""
from dataclasses import replace

from .. import kit
from ._front import Assembly, finish, groups


def make(v, grade):
    a = Assembly()
    z = v.high/2
    # Follow the width of the well at the height of the bulb, even on a sloping corner.
    half = min(v.wide/2, max(y for y, h in v.outline if h <= z+.06), .195)
    w = max(.076, min(half-.031, .078))
    h = min(.186, v.high-.056)
    # The shallow pocket takes a flush driver with short feet. The cap, plug,
    # adjusters and heat sink are the same size as on the deep tub.
    compact = v.deep < .12
    x = -.134 if compact else -max(.166, min(.188, v.deep + .036))
    length = -.107-x
    metal = finish(v, grade)
    if v.bay[2]:
        a.parts.append(kit.revolve("HEADLIGHT BOWL", "steel", [(.017, 0), (.049, .016), (.083, .052),
                       (.094, length), (.089, length), (.078, .054), (.047, .021), (.017, .006)], 24, "x",
                       closed=True).moved(t=(x, 0, z)))
        a.boss("BULB SOCKET", "rubber", (x-.029, 0, z), .023, .039)
        a.box("TERMINAL BOOT", "black", (x-.037, 0, z), (.021, .039, .028))
        a.box("WING GROMMET", "rubber", (x-.03, -.05, z-.064), (.03, .025, .027))
        a.line("HEADLIGHT CABLE", "hose", [(x-.042, 0, z), (x-.063, -.032, z-.034),
               (x-.032, -.05, z-.064)], .005, smooth=0)
    else:
        a.box("LAMP HOUSING", "black", (x+length/2, 0, z), (length, 2*w, h), .016)
        a.box("LAMP GASKET", "rubber", (x+length+.003, 0, z), (.006, 2*w+.004, h+.003))
    a.box("LAMP CARRIER", metal, (x-.012, 0, z-h/2+.009), (.043, 2*w+.018, .018))
    for sign in (-1, 1):
        y = sign*(w+.010)
        a.box("AIMING EAR", metal, (x+length/3, y, z+.015), (.016, .020, .071), .005)
        a.boss("AIMING SCREW", "zinc", (x-.014, y, z+.029), .005, length/3+.020, 12)
        a.boss("ADJUSTER", "plastic", (x-.021, y, z+.029), .009, .007, 6)
        a.box("LAMP FOOT", "chassis", (x-.023, sign*(w-.016), z-h/2-.003), (.042, .031, .015))
        a.bolt((x-.002, sign*(w-.016), z-h/2-.003))
    # Third reaction at the upper ear, on the side away from the cap.
    # A folded upright sits behind the adjuster and bolts to the carrier.
    y = -w-.007
    a.box("LAMP UPPER BRACKET", metal, (x+length/6-.003, y, z-h/4+.004),
          (length/3+.017, .011, h/2+.011), .002)
    a.bolt((x+length/3+.008, y, z+.006))
    a.boss("AIMING PIVOT", "zinc", (x-.016, 0, z-h/2+.021), .009, .028)
    if v.bay[2]:
        return a.model()
    b = w-.046
    a.boss("BULB NECK", "rubber", (x-.014, b, z+.007), .043, .014, 24)
    a.doors["withdraw"] = kit.Door((x-.014, b, z+.007), "slide", (-.046, 0, 0))
    a.doors["cap"] = kit.Door((x-.014, b, z+.007), "x", 38, "withdraw")
    a.boss("BULB CAP", "chassis", (x-.025, b, z+.007), .040, .011, 24, "cap")
    a.box("BAYONET GRIP", metal, (x-.029, b, z+.007), (.008, .062, .009), .002, "cap")
    p = -w+.032
    a.box("LED DRIVER", "alu", (x-.012, p, z+.005), (.024, .058, .076), .005)
    for i in range(5 + grade):
        a.box("DRIVER FIN", "alu", (x-.030, p+(i-3)*.008, z+.022), (.012, .003, .035), .001)
    a.box("LAMP PLUG", "black", (x-.035, p, z-.017), (.022, .040, .024))
    a.box("PLUG LOCK", "case_red", (x-.043, p, z-.003), (.012, .022, .005), .001)
    a.box("LOOM SOCKET", "rubber", (x-.038, 0, z-h/2+.010), (.016, .026, .022))
    a.box("SOCKET CLIP", "steel", (x-.038, 0, z-h/2+.022), (.012, .018, .003), .001)
    a.line("LAMP CABLE", "hose", [(x-.044, p, z-.017), (x-.05, p, z-.034),
                                  (x-.043, 0, z-h/2+.010)], .004, smooth=0)
    a.boss("VENT ELBOW", "rubber", (x-.012, 0, z+h/2-.012), .008, .012)
    return a.model()


MODULES = tuple(replace(m, version=3) for m in groups("behind_lamps", make, ("outline", "bay")))
