"""Mobile telescopic crane (all-terrain) AT-40 … AT-500 (tasks 0191, 0807b): the STEP assembly of a class.

Tree (sub-assembly names = what the rig's joints move; ``classes.mobile_layout`` has every point)::

    AT-100
      CARRIER.ASM               chassis, deck, driver's cab, axles, wheels, boxes, slewing ring (stands still)
      OUTRIGGER BEAM FL.ASM     stage 1 > OUTRIGGER BEAM FL 2.ASM (stage 2 + jack housing) > JACK FL.ASM (rod, pad)
      … FR, RL, RR
      SUPERSTRUCTURE.ASM        turntable, frame, lugs, crane cab, engine house, winch, COUNTERWEIGHT.ASM
        BOOM BASE.ASM           base section (luff) > BOOM SECTION 2.ASM > … > BOOM SECTION N.ASM (head, sheaves)
                                  > HOOK SWING.ASM (hoist rope, its fixed end) > HOOK BLOCK.ASM (block, hook)
      LUFF CYLINDER BARREL, LUFF CYLINDER ROD   (top level: the app's cylinder moves them)

The shapes: ``mobile_carrier`` (carrier, outriggers) and ``mobile_upper`` (upper works, boom); ``mobile_carrier.look``
says what a crane of its size has, so the four sizes differ. ``light=True``: the same crane with the same outside sizes
and names' tree, few triangles.
"""

from __future__ import annotations

from ..demo_model.geom import Asm
from . import classes as C
from . import common as K
from . import hooks as H
from . import mobile_carrier, mobile_upper


def build(c: C.Mobile, light: bool = False):
    L = C.layout(c)
    p = L.pts
    root = Asm(c.name)
    lk = mobile_carrier.look(c)
    mobile_carrier.build(root, c, p, lk, light)
    tip = mobile_upper.build(root, c, L, lk, light)
    rs = p["head_sheave_r"]
    K.hook_tree(tip, p["sheave"], rs, p["d0"], c.block_h, max(7.0, 0.035 * rs), H.spec_of(c), swings=1, light=light,
                fixed_end=True)
    mobile_upper.cylinder(root, L, light)
    K.seat(root)
    return root, L
