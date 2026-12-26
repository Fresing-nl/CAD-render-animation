"""Floors that more than one type has (metres above the road; ``tasks/0888/REF-buses.md``, parts 1 and 4)."""
from ..bus_frame import Band, Level

LOWER, GLASS = (1.00, .75, .50), (1.45, 1.10, .75)
LOW = Level("Low floor", (Band("lower", .29, 1.12, LOWER), Band("glass", 1.12, 2.80, GLASS, (1.16, 2.56))), roof=2.95, floor=.37, seats=.28, ceiling=2.31, step=.32, driver=.31, clear=2.52, standing=5.5, tags=("low",))
ENTRY = Level("Low entry, high behind", (Band("lower", .30, 1.16, LOWER), Band("glass", 1.16, 2.84, GLASS, (1.20, 2.58))), roof=3.00, floor=.37, floor_rear=.78, up=.20, seats=.21, ceiling=2.20, step=.32, driver=.60, clear=2.50, standing=4.0,
              tags=("entry",))
