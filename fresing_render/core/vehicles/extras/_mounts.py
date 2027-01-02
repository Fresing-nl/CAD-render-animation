"""1017f. Coordinates about the cab mount, in metres. Only the shoe follows
the crown. A hollow rail carries the wiring forward, clear of the roof vent.
"""
from ..chassis import _steel as steel


def measured(lay, mount, v):
    from ..modular import Values

    m = lay.seam.mounts[mount]
    x, y, z = m.at
    r = lay.room
    if mount == "door":
        return Values(v._module, dict(v._got, skin=tuple(
            round(float(r.body.side_at(x + dx, z + dz)) - y, 4)
            for dx in (-.14, .14) for dz in (-.43, .43))))
    cx, length, _ = r.blocks[0].vent
    # Keep even the rear of a lamp bowl forward of the 30 mm hatch surround.
    return Values(v._module, dict(v._got, advance=round(max(0, cx + length/2 + .14 - x), 4),
                                  aft=round(cx - length/2 - .05 - x, 4),
                                  crown=round(r.body.crown, 5),
                                  roof_z=round(float(r.body.roof_at(x)) - z, 4)))


def skin(v, y):
    return v._got.get("roof_z", .012) - v._got.get("crown", .04)*y*y


def shoe(b, y, top, *, pipe=False, powered=True, x=0.):
    """Bonded rubber washer, folded foot, two hex screws and a gland under the return."""
    z = skin(b.v, y)
    b.block("MOUNT FOOT", "stainless", (.039, .05, top-z), (x, y, (z+top)/2), .004, 1)
    if not b.v.close:
        return
    b.block("ROOF SEAL", "rubber", (.116, .082, .012), (x, y, z), .005, 1)
    b.block("MOUNT FLANGE", "stainless", (.110, .078, .006), (x, y, z+.009), .002, 1)
    b.add(steel.bolts("SHOE BOLT", "steel", [(x+dx, y, z+.012) for dx in (-.04, .04)], (0, 0, 1), .013, .008))
    if powered:
        a, c = x-.032, y+.024
        b.rail("CABLE GLAND", "rubber", [(a, c, z-.006), (a, c, z+.023)], .010)
        b.rail("AIR LINE" if pipe else "LAMP LEAD", "rubber",
               [(a, c, z-.012), (a, c, z+.026), (a-.007, c, top-.015), (x, c, top)], .004, 7)


def crossbar(b, half=.75, z=.094):
    x = b.v._got.get("advance", .14)
    b.rail("LIGHT BAR", "stainless", [(x, -half, z), (x, half, z)], .026, 14)
    for sign in (-1, 1):
        y = sign*(half-.066)
        shoe(b, y, z)
        if x > .001:
            b.rail("LIGHT BAR RETURN", "stainless", [(0, y, z), (x, y, z)], .021)
        if b.v.close:
            b.rail("BAR END CAP", "black", [(x, sign*(half-.002), z), (x, sign*(half+.003), z)], .025, 16)
            b.rail("RAIL COLLAR", "chrome", [(x, y-.02, z), (x, y+.02, z)], .029, 16)
    return x


def saddle(b, x, y, z, base=.094):
    """Lamp pivot and cable returning through the underside of the hollow tube."""
    b.block("LAMP SADDLE", "black", (.036, .045, z-base), (x, y, (base+z)/2), .004, 1)
    if b.v.close:
        b.rail("SADDLE BAND", "stainless", [(x, y-.019, base), (x, y+.019, base)], .029, 14)
        b.add(steel.bolts("TILT BOLT", "steel", [(x, y+.022, base+.042)], (0, 1, 0), .014, .009))
        b.rail("LAMP LEAD", "rubber", [(x-.017, y, base), (x-.065, y, base+.012),
                                      (x-.074, y, z-.01), (x-.014, y, z)], .004, 6)


def plate(b, y, z, length, *, wire=False):
    """Front face cleat and rubber isolator. X points out of the panel."""
    b.block("FRONT CLEAT", "chassis", (length+.02, .042, .056), ((length-.02)/2, y, z), .004, 1)
    if b.v.close:
        b.block("CLEAT SEAL", "rubber", (.016, .096, .074), (-.004, y, z), .004, 1)
        b.block("CLEAT PLATE", "steel", (.007, .092, .070), (.007, y, z), .002, 1)
        b.add(steel.bolts("CLEAT BOLT", "steel", [(.010, y+dy, z) for dy in (-.034, .034)], (1, 0, 0), .013, .007))
        if wire:
            b.rail("CABLE GLAND", "black", [(-.02, y, z-.042), (.012, y, z-.042)], .010)
            b.rail("LAMP LEAD", "rubber", [(-.026, y, z-.042), (.02, y, z-.042), (length, y, z)], .004)
