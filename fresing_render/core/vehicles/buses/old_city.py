"""A city bus of the eighties and nineties, high floor (sizes: REF-buses.md, part 1)."""
from ..bus_frame import Band, Bus, Level, Step

HIGH = Level("High floor", (Band("lower", .33, 1.36, (1.00, .75, .50)), Band("glass", 1.36, 2.80, (1.45, 1.10, .75), (1.42, 2.42))), roof=2.98, floor=.72, seats=.12, ceiling=2.15, step=.35, driver=.72, clear=2.45, standing=5.0, tags=("high", "old"))
MODULE = Bus("old_city", "Older city bus", kin=("old", "old_city"), steps=(Step("l1", 12.00, (6.00,)), Step("l2", 18.00, (5.90, 11.90), (7.60,))), levels={"high": HIGH}, doors=("front_middle", "three", "half", "four", "front"), rims=("old", "steel"), kerb=10.7, kerb_at=12.0,
             usual={"length": "l1", "power": "diesel", "door": "folding", "window": "slider", "on_roof": ("hatch",), "seat": "bench"}, often=1, colour="RAL 2004", about="High floor and folding doors")
