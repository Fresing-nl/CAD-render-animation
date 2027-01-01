"""A city bus with two decks: 4.00 m, or 4.30 m where traffic drives on the left (sizes: REF-buses.md, parts 1 and 5)."""
from ..bus_frame import Band, Bus, Level, Step

LOWER, GLASS = (2.40,), (1.50,)
LOW = Level("4.00 m high", (Band("lower", .29, 1.28, LOWER, fill=True), Band("glass", 1.28, 2.20, GLASS, (1.32, 2.115), fill=True), Band("belt", 2.20, 2.83, (3.00,), fill=True), Band("upper", 2.83, 3.70, GLASS, (2.88, 3.610), fill=True)), roof=3.96, fairing=.04, floor=.37,
            seats=.15, ceiling=1.80, step=.32, driver=.40, clear=2.14, upper=2.25, standing=2.0, tags=("low", "decks"))
TALL = Level("4.30 m high", (Band("lower", .29, 1.28, LOWER, fill=True), Band("glass", 1.28, 2.36, GLASS, (1.32, 2.205), fill=True), Band("belt", 2.36, 3.02, (3.00,), fill=True), Band("upper", 3.02, 3.98, GLASS, (3.07, 3.890), fill=True)), roof=4.26, fairing=.04, floor=.37,
             seats=.15, ceiling=1.95, step=.32, driver=.40, clear=2.31, upper=2.42, standing=2.0, tags=("low", "decks", "tall"))
MODULE = Bus("double_city", "Double-deck city bus", kin=("city", "double", "service"), steps=(Step("l1", 10.90, (5.60,)), Step("l2", 13.15, (6.16, 7.46)), Step("l3", 14.10, (6.85, 8.15))), levels={"low": LOW, "tall": TALL}, doors=("front_middle", "front", "three"),
             pitch=.75, kerb=12.0, kerb_at=10.9, offered=True, usual={"length": "l2", "power": "battery", "energy_at": "rear", "door": "swing_in", "inside": ("wheelchair",), "window": "flap"}, often=1, colour="RAL 3020", build="city", about="Two decks in town")
