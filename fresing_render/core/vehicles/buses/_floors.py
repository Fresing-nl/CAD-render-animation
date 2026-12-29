"""Floors that more than one type has (metres above the road; ``tasks/0888/REF-buses.md``, parts 1 and 4)."""
from ..bus_frame import Band, Level

LOWER, GLASS = (2.40,), (1.60,)
LOW = Level("Low floor", (Band("lower", .29, 1.32, LOWER, fill=True), Band("glass", 1.32, 2.84, GLASS, (1.34, 2.58), fill=True)), roof=2.95, fairing=.25, floor=.37, seats=.28, ceiling=2.31, step=.32, driver=.31, clear=2.52, standing=5.5, tags=("low",))
ENTRY = Level("Low entry, high behind", (Band("lower", .29, 1.32, LOWER, fill=True), Band("glass", 1.32, 2.84, GLASS, (1.34, 2.58), fill=True)), roof=2.95, fairing=.25, floor=.37, floor_rear=.78, up=.14, seats=.21, ceiling=2.20, step=.32, driver=.60, clear=2.50, standing=4.0,
              tags=("entry",))
