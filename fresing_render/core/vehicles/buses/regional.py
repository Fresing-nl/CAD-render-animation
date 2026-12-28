"""A bus between towns (sizes: REF-buses.md, part 1)."""
from ..bus_frame import Band, Bus, Level, Step
from ._floors import ENTRY

LOWER, GLASS = (1.00, .75, .50), (1.50, 1.10, .75)
HIGH = Level("High floor", (Band("lower", .34, 1.52, LOWER, between="flap"), Band("glass", 1.52, 3.00, GLASS, (1.57, 2.74))), roof=3.15, floor=.891, seats=.21, ceiling=2.18, step=.361, driver=.75, clear=2.60, standing=2.0, tags=("high",))
MODULE = Bus("regional", "Regional bus", kin=("regional", "service"), steps=(Step("l1", 10.75, (5.27,)), Step("l2", 12.20, (6.20,)), Step("l3", 13.10, (7.00,)), Step("l4", 13.50, (7.25,)), Step("l5", 14.90, (7.15, 8.75))), levels={"entry": ENTRY, "high": HIGH},
             doors=("front_middle", "front"), pitch=.77, kerb=11.3, person=.071, usual={"length": "l2", "power": "diesel", "door": "swing_out", "on_roof": ("aircon", "hatch"), "seat": "regional"}, often=4, about="Low at the front, or high with luggage below")
