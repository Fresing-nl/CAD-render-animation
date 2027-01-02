"""1017f. Coordinates about the cab mount, in metres. Only the shoe follows
the crown. A hollow rail carries the wiring forward, clear of the roof vent.
"""
import numpy as np

from ..chassis import _steel as steel


def ladder_seats(lay):
    """Bolt both rails to the strip of solid sheet below the quarter window."""
    x, _, z = lay.seam.mounts["door"].at
    low, high = -.43, .43
    for name, look, outline, _ in lay.room.cut("QUARTER WINDOW", "LOCKER FLAP"):
        line = np.asarray(outline)
        if look != "side" or line[:, 0].max() < x-.18 or line[:, 0].min() > x+.18:
            continue
        if name == "LOCKER FLAP":
            low = max(low, line[:, 1].max()-z+.09)
        else:
            high = min(high, line[:, 1].min()-z-.09)
    return round(float(low), 4), round(float(high), 4)


def measured(lay, mount, v):
    from ..modular import Values

    m = lay.seam.mounts[mount]
    x, y, z = m.at
    r = lay.room
    if mount in ("grille", "bumper"):
        # The mount is a datum in front of a curved pressing. Sample the
        # backing sheet behind the grille, including the roll under the lip.
        # On the low and electric bumpers the plate is in the lamp row.
        # On the tipper the plate sits off centre beside the towing eye.
        if mount == "bumper":
            v = Values(v._module, dict(v._got, twin=lay.cab.id in ("town", "electric"),
                                      lift_bar=.08 if lay.cab.id in ("site", "long_square") else 0.))
        if mount in lay.parts.mounts():
            return v
        face = []
        for dz in (-.123, -.062, -.032, 0., .018, .025, .048, .123):
            row = []
            for dy in (0., .34, .45, .82):
                reach = max((float(q.body.nose_at(dy, z+dz)) for q in r.blocks
                             if q.body.low <= z+dz <= q.body.top and dy < q.body.wide), default=x)
                row.append(round(min(0., max(-.19, reach-x)), 4))
            face.append((dz, row))
        return Values(v._module, dict(v._got, face=face))
    if mount == "door":
        seats = ladder_seats(lay)
        return Values(v._module, dict(v._got, seats=seats, skin=tuple(
            round(float(r.body.side_at(x + dx, z + dz)) - y, 4)
            for dx in (-.14, .14) for dz in seats)))
    cx, length, _ = r.blocks[0].vent
    # Keep even the rear of a lamp bowl forward of the 30 mm hatch surround.
    return Values(v._module, dict(v._got, advance=round(max(0, cx + length/2 + .14 - x), 4),
                                  aft=round(cx - length/2 - .05 - x, 4),
                                  crown=round(r.body.crown, 5),
                                  roof_line=tuple(round(float(h)-z, 5) for h in
                                                  r.body.roof_at(x+np.linspace(-.20, .20, 17)))))


def skin(v, x, y):
    zs = v._got.get("roof_line")
    centre = float(np.interp(x, np.linspace(-.20, .20, len(zs)), zs)) if zs else .012
    return centre - v._got.get("crown", .04)*y*y


def shoe(b, y, top, *, pipe=False, powered=True, x=0.):
    """Bonded rubber washer, folded foot, two hex screws and a gland under the return."""
    z = skin(b.v, x, y)
    first = len(b.out)
    b.block("MOUNT FOOT", "stainless", (.039, .05, top-z), (x, y, (z+top)/2), .004, 1)
    if not b.v.close:
        return
    b.block("ROOF SEAL", "rubber", (.116, .082, .012), (x, y, z), .005, 1)
    b.block("MOUNT FLANGE", "stainless", (.110, .078, .006), (x, y, z+.009), .002, 1)
    b.add(steel.bolts("SHOE BOLT", "steel", [(x+dx, y, z+.012) for dx in (-.04, .04)], (0, 0, 1), .013, .008))
    # Shear the base onto the tangent plane without pitching the lamp.
    slope = (skin(b.v, x+.05, y)-skin(b.v, x-.05, y))/.10
    fall = -2*y*b.v._got.get("crown", .04)
    for i in range(first, len(b.out)):
        p = b.out[i]
        dz = slope*(p.V[:, 0]-x) + fall*(p.V[:, 1]-y)
        if i == first:
            dz *= np.clip((top-p.V[:, 2])/(top-z), 0, 1)
        p.V[:, 2] += dz
        p.N[:, 0] -= slope*p.N[:, 2]
        p.N[:, 1] -= fall*p.N[:, 2]
        p.N /= np.maximum(1e-10, np.linalg.norm(p.N, axis=1, keepdims=True))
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
    row = dict(b.v._got.get("face", ())).get(z)
    x = float(np.interp(abs(y), (0., .34, .45, .82), row)) if row else 0.
    back = x-.036
    b.block("FRONT CLEAT", "chassis", (length-back, .042, .056), ((length+back)/2, y, z), .004, 1)
    if b.v.close:
        b.block("CLEAT SEAL", "rubber", (.016, .096, .074), (x-.004, y, z), .004, 1)
        b.block("CLEAT PLATE", "steel", (.007, .092, .070), (x+.007, y, z), .002, 1)
        b.add(steel.bolts("CLEAT BOLT", "steel", [(x+.010, y+dy, z) for dy in (-.034, .034)], (1, 0, 0), .013, .007))
        if wire:
            b.rail("CABLE GLAND", "black", [(x-.02, y, z-.042), (x+.012, y, z-.042)], .010)
            b.rail("LAMP LEAD", "rubber", [(x-.026, y, z-.042), (.02, y, z-.042), (length, y, z)], .004)
