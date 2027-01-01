"""Replacement centre decks. Keep the tank enclosure forward of the walking surface."""
from functools import partial
from .. import kit
from ..cab_room import loft
from ._front import finish, fitting
from ._trim import screw


def deck(key, label, rise, half, step=False):
    return fitting("tunnel", key, label, partial(make, rise=rise, half=half, step=step),
                   (finish("rubber carpet skin", "ribbed", label="Deck cover"),),
                   ("heel_x", "transition"), rise=rise)


def make(v, rise, half, step):
    half = v._got.get("lid_half", half)
    w = v.wide/2
    end = v.deep-.008
    stations = []
    if v.transition:
        stations.extend([(.012, .37, .19), (v.transition, .37, .19)])
    stations.append((v.transition+.025, w, rise))
    if rise < v.high or rise > .40:
        stations.extend([(v.heel_x-.16, w, rise), (v.heel_x-.045, w, max(rise, v.high))])
    stations.append((end, w, max(rise, v.high)))
    # Return on the pan lip. On stepped cabs the broad shoulders remain over
    # the charge pipes, below the seat runners and the narrower service lid.
    cover, gasket, lid = [], [], []
    for x, width, h in stations:
        # Forward of the heel the header tank crosses the lid edge. Return
        # the shoulders over its cap, or over the compressor on a tall cover.
        if width > .40:
            base = .204
        elif x >= v.heel_x-.045:
            base = .168 if rise < v.high else .065
        else:
            base = 0
        shoulder = min(h-.017, base)
        foot = min(-.008, shoulder-.017)
        path = [(width, foot), (width, shoulder), (half+.024, shoulder),
                (half, h-.016), (half-.006, h-.011)]
        under = [(width-.012, foot), (width-.012, shoulder-.012), (half+.012, shoulder-.012),
                 (half-.012, h-.024)]
        def mirror(row):
            return [(-y, z) for y, z in reversed(row)] + row
        cover.append([(x, y, z) for y, z in mirror(under[::-1])+mirror(path[::-1])[::-1]])
        for into, low, high in ((gasket, h-.011, h-.009), (lid, h-.009, h)):
            into.append([(x, y, z) for y, z in mirror([(half-.009, low), (half-.009, high)])])
    ps = [kit.true_sides(loft("SERVICE SURROUND", v.material, cover)),
          kit.true_sides(loft("COVER GASKET", "seal", gasket)),
          kit.true_sides(loft("SERVICE LID", v.material, lid))]
    for s in (-1, 1):
        for x, z in ((stations[0][0]+.043, stations[0][2]), (end-.055, stations[-1][2])):
            ps.extend(screw("LID SCREW", x, s*(half-.03), z))
        ps.append(kit.tube("LID BINDING", "black", [(x, s*(half-.014), h-.004) for x, _, h in stations], .003, 8))
        if step:
            # Door sill below the heel. The riser meets the underside of the outer scuff plate.
            x = v.heel_x-.231
            y = s*v._got.get("sill", .98)
            ps.extend([kit.rbox("ENTRY RISER", "chassis", (.4, .012, .175), (x, y, -.089), .004),
                       kit.rbox("LOW TREAD", v.material, (.4, .11, .015), (x, y+s*.049, -.1875), .006, 2)])
            for j in range(5):
                ps.append(kit.rbox("TREAD RIB", "rubber", (.364, .009, .005), (x, y+s*(.012+j*.019), -.178), .002))
    return kit.Model(ps)
