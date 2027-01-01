"""The second passenger sits inboard over the removable cover."""
from .. import kit
from . import seats
from ._front import FABRIC, fitting
from ._seating import cushion, feet, seat_mounts


def make(v):
    z = v.hip_high-.19
    y = v.hand*.2325
    ps, doors = [], {}
    for x in (-.039, .323):
        ps.append(kit.rbox("BENCH BEAM", "chassis", (.05, .93, .032), (x, y, z-.016), .006))
        for s in (-1, 1):
            ps.append(kit.rbox("BENCH LEG", "steel", (.055, .055, z-.032), (x, s*.17, (z-.032)/2), .007))
    offset, stations = seat_mounts(v.foot, v.low_back)
    feet(ps, [(x+offset, y) for x, y in stations])
    for n in range(2):
        shift = (0, n*2*y, 0)
        pads = []
        cushion(pads, v.material, .422, .460, z, "body")
        pads.extend([kit.rbox("BACK FRAME", "black", (.045, .45, .69), (-.107, 0, z+.31), .02, 2),
                     kit.rbox("BACK PAD", v.material, (.091, .426, .59), (-.055, 0, z+.39), .042, 4),
                     kit.rbox("HEAD PAD", v.material, (.108, .262, .162), (-.064, 0, z+.74), .041, 3),
                     kit.rbox("LAP REEL", "black", (.087, .028, .096), (.022, -v.hand*.219, z+.038), .01, 2)])
        for side in (-1, 1):
            pads.append(kit.rbox("BACK FOOT", "chassis", (.070, .035, .031),
                                 (-.070, side*.17, z-.016), .004))
        for k in range(4):
            pads.append(kit.rbox("HORIZONTAL ROLL", v.material, (.023, .382, .102),
                                 (-.007, 0, z+.18+.122*k), .011, 3))
        ps.extend(p.moved(t=shift, name=f"PLACE {n+1} "+p.name) for p in pads)
        seats._buckle(shift[1]+v.hand*.213, z+.145, "body", ps, doors, f"PLACE {n+1} ")
    return kit.Model(ps, doors=doors)


MODULE = fitting("passenger_seat", "double_seat", "Divided double bench", make, (FABRIC,), ("hip_high", "hand", "foot", "low_back"))
