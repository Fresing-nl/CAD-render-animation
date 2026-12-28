"""A bus between towns (sizes: REF-buses.md, part 1; heights measured on photos of real ones, task 0888c)."""
from ..bus_frame import Band, Bus, Level, Step
from ._floors import GLASS

LOWER = (2.40,)
ENTRY = Level("Low entry, high behind", (Band("lower", .29, 1.20, LOWER, fill=True, behind="louvre"), Band("glass", 1.20, 2.72, GLASS, (1.24, 2.57), fill=True)), roof=2.94, fairing=.06, belt=0.0, floor=.37, floor_rear=.78, up=.32, seats=.21, ceiling=2.13, step=.32, driver=.60, clear=2.50, standing=4.0,
              tags=("entry",))
HIGH = Level("High floor", (Band("lower", .29, 1.28, (2.00,), between="flap", behind="louvre", fill=True), Band("side", 1.28, 1.76, (2.80,), fill=True), Band("glass", 1.76, 3.00, (1.40,), (1.82, 2.86), fill=True)), roof=3.22, fairing=.06, belt=0.0, floor=.891, seats=.21, ceiling=2.08, step=.361,
             driver=.75, clear=2.60, standing=2.0, tags=("high",))
MODULE = Bus("regional", "Regional bus", kin=("regional", "service"), ahead=2.60, near_axle=1.54, arch=.20, steps=(Step("l1", 10.75, (5.27,)), Step("l2", 12.20, (6.20,)), Step("l3", 13.10, (7.00,)), Step("l4", 13.50, (7.25,)), Step("l5", 14.90, (7.15, 8.75))), levels={"entry": ENTRY, "high": HIGH},
             doors=("front_middle", "front"), pitch=.77, kerb=11.3, person=.071, usual={"length": "l2", "power": "diesel", "door": "swing_out", "on_roof": ("aircon", "hatch")}, often=4, about="Low at the front, or high with luggage below")
