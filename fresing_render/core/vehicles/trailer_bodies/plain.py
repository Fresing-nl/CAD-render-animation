"""Nothing on it (task 0884a): with a bed and without. The closed bodies: one file each (0884e)."""
from __future__ import annotations

from ..trailer_frame import Body


_GUARDED = {"left": ("side_guard",), "right": ("side_guard",)}

MODULES = (
    Body("open", "Nothing on it", None, weight=3, closed=False, edge="painted", dense=2.2, gives=("open",), needs=(("floor", "This frame has no bed: it carries a tank, a container or a tipping body"), ("-sunk", "This frame has no edge to load over: it needs a box")),
         usual={**_GUARDED, "edge": ("rings",)}, close=False),
    Body("bare", "Nothing on it", None, weight=.2, closed=False, dense=2.6, needs=(("-floor", "This frame has a bed: choose the body with a bed"), ("-saddles", "This frame is made for a tank or a silo"),
         ("-tips", "This frame is made for a tipping body"), ("-beam", "This frame is made for two turning beams")), usual=_GUARDED, close=False),
)
