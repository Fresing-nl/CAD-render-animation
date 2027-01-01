"""The trailer coupling panel and manifold on the frame. The Full cab supplies its own mounts."""
from ..modular import Fact
from . import _steel as S
from ._steel import rbox


def panel(lay):
    return lay.fifth_x + lay.gap + .002 if not lay.previous and lay.tractor else None


FACTS = {"panel_x": Fact("trailer panel station", panel, None),
         "power_source": Fact("medium at the frame manifold", lambda lay: lay.drive.engine.sort, "diesel")}


def panel_bearer(b):
    x = b.v._got.get("panel_x")
    if x is None:
        return
    b.add(rbox("PANEL BEARER", "chassis", (.072, .842, .043), (x, 0, .0215), .004, 1))
    for sign, foot in ((-1, -.32), (1, .24)):
        b.add(rbox("PANEL PLINTH", "chassis", (.060, .080, .049), (x, foot, .0675), .004, 1),
              S.bolts("PANEL BOLT", "steel", [(x+dx, sign*.383, .043) for dx in (-.021, .021)],
                      (0, 0, 1), .016, .010))
