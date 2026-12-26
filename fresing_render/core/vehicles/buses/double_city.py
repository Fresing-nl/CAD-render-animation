"""A city bus with two decks: 4.00 m, or 4.30 m where traffic drives on the left (sizes: REF-buses.md, part 1)."""
from ..bus_frame import Band, Bus, Level, Step

LOWER, GLASS = (1.00, .75, .50), (1.45, 1.10, .75)
LOW = Level("4.00 m high", (Band("lower", .29, 1.10, LOWER), Band("glass", 1.10, 2.26, GLASS, (1.15, 2.02)), Band("upper", 2.26, 3.82, GLASS, (2.86, 3.62))), roof=4.00, floor=.37, seats=.15, ceiling=1.80, step=.32, driver=.40, clear=2.20, upper=2.25, standing=2.0,
            tags=("low", "decks"))
TALL = Level("4.30 m high", (Band("lower", .29, 1.10, LOWER), Band("glass", 1.10, 2.44, GLASS, (1.15, 2.20)), Band("upper", 2.44, 4.10, GLASS, (3.04, 3.90))), roof=4.30, floor=.37, seats=.15, ceiling=1.95, step=.32, driver=.40, clear=2.35, upper=2.42, standing=2.0,
             tags=("low", "decks", "tall"))
MODULE = Bus("double_city", "Double-deck city bus", kin=("city", "double", "service"), steps=(Step("l1", 10.90, (5.60,)), Step("l2", 13.15, (6.16, 7.46)), Step("l3", 14.10, (6.85, 8.15))), levels={"low": LOW, "tall": TALL}, doors=("front_middle", "front", "three"),
             pitch=.75, kerb=12.0, kerb_at=10.9, usual={"length": "l2", "power": "battery", "energy_at": "rear", "door": "swing_in", "inside": ("wheelchair",)}, often=1, colour="RAL 3020", about="Two decks in town")
