"""A coach with a high floor (sizes: REF-buses.md, parts 1 and 2: a bay of 1.58 m is two rows)."""
from ..bus_frame import Band, Bus, Level, Step

LOWER, GLASS = (1.45, 1.00, .70), (1.58, 1.18, .79)
HIGH = Level("High floor", (Band("lower", .30, 2.08, LOWER, between="flap"), Band("glass", 2.08, 3.42, GLASS, (2.13, 3.10))), roof=3.62, floor=1.37, seats=.15, ceiling=2.01, step=.355, driver=.91, clear=2.60, clear_rest=2.08, tags=("high",))
EXTRA = Level("Extra high floor", (Band("lower", .30, 2.26, LOWER, between="flap"), Band("glass", 2.26, 3.60, GLASS, (2.31, 3.28))), roof=3.80, floor=1.55, seats=.15, ceiling=2.01, step=.355, driver=.91, clear=2.60, clear_rest=2.26, tags=("high",))
MODULE = Bus("coach", "Coach", kin=("coach",), steps=(Step("l1", 10.50, (5.00,)), Step("l2", 12.30, (6.10,)), Step("l3", 13.10, (6.90,)), Step("l4", 13.10, (6.10, 7.45)), Step("l5", 13.90, (6.90, 8.25)), Step("l6", 14.90, (7.10, 8.50))),
             levels={"high": HIGH, "extra": EXTRA}, ahead=2.84, leaves=("single",), rest="single", widths={"single": .85, "double": 1.40}, near_axle=1.10, tyre=(.5225, .295, .2858), rims=("alloy", "steel", "cover"), pitch=.79, kerb=13.0, kerb_at=12.3,
             person=.088, usual={"length": "l3", "power": "diesel", "door": "swing_out", "on_roof": ("aircon", "hatch"), "inside": ("toilet",), "seat": "travel"}, often=4, colour="RAL 9006", about="High floor, luggage below")
