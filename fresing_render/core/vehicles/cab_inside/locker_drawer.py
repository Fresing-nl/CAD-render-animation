"""Full detail · Under-bed drawer."""
from ..kit import Door, Model, rbox
from .bunk_storage import tray
from ._locker import handle
from ._furniture import fitting


def make(v):
    out = []
    # The hatch is outboard. Bridge the raised engine cover between the two slides.
    z = v.tunnel_high+.01
    tray(out, "LINEN", v.material, .032, .672, 0, .54, z, .28, .012, "drawer")
    for s in (-1, 1):
        out.append(rbox("DRAWER CHANNEL", "alu", (.636, .016, .052), (.352, s*.279, z+.04), .005, 1))
        out.append(rbox("DRAWER CROSS BEARER", "steel", (.617, .04, v.high-z),
                        (.345, s*.308, (v.high+z)/2), .004, 1))
    handle(out, .674, 0, z+.15, "drawer")
    return Model(out, doors={"drawer": Door((.672, 0, z), "slide", (.23, 0, 0))})


MODULE = fitting("locker_drawer", "Under-bed drawer", "in_under_bunk", make, "cab_ash")
