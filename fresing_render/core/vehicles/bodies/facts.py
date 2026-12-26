"""What others on the truck may ask about its body (task 0883h; in a file of its own since 0915)."""
from __future__ import annotations

from ..modular import Fact

FACTS = {
    "floor": Fact("the body's loading floor above the frame", lambda lay: lay.floor_at, .18),
    "rear_open": Fact("does the body stand open at the rear (its own choice ``open`` is \"rear\" or \"all\")", lambda lay: lay.own("body", lay.body).get("open") in ("rear", "all"), False)}
