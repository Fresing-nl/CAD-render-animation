"""What others on the truck may ask about its body (task 0883h; in a file of its own since 0915)."""
from __future__ import annotations

from ..modular import Fact

FACTS = {
    "floor": Fact("the body's loading floor above the frame", lambda lay: lay.floor_at, .18),
    "rear_open": Fact("does the body stand open at the rear (its own choice ``open`` is \"rear\" or \"all\")", lambda lay: lay.own("body", lay.body).get("open") in ("rear", "all"), False),
    "wheels": Fact("metres behind the body's front of the axles under it", lambda lay: tuple(round(lay.body_front - x, 4) for x, *_ in lay.xs if lay.body_front - x > -.6), (3.3,)),
    "nose": Fact("metres the cab's front stands before the body's", lambda lay: round(lay.seam.front - lay.body_front, 4), 2.1),
    "waist": Fact("the height of the cab's two-colour line above the frame", lambda lay: round(lay.waist() - lay.frame_z, 4), .35)}
