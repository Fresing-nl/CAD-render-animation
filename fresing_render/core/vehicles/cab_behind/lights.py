"""One rear lamp tub on a three-point carrier. The opposite one is a reflection."""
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
    length = .011 if compact else .018
    metal = finish(v, grade)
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
    b = w-.046
    a.boss("BULB NECK", "rubber", (x-.014, b, z+.007), .043, .014, 24)
    a.doors["cap"] = kit.Door((x-.014, b, z+.007), "x", 38)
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
    a.line("LAMP CABLE", "hose", [(x-.046, p, z-.017), (x-.049, p, z-.025),
                                  (x-.048, 0, z-h/2+.010), (x-.046, 0, z-h/2+.010)], .006)
    a.boss("VENT ELBOW", "rubber", (x-.012, 0, z+h/2-.012), .008, .012)
    return a.model()


MODULES = groups("behind_lamps", make, ("outline",))
