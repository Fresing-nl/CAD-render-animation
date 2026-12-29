"""A city bus of the eighties and nineties, high floor (sizes: REF-buses.md, parts 1 and 5)."""
from ..bus_frame import Band, Bus, Level, Step

HIGH = Level("High floor", (Band("lower", .33, 1.46, (2.90,), fill=True), Band("glass", 1.46, 2.69, (1.45,), (1.545, 2.580), fill=True)), roof=2.96, fairing=.04, floor=.72, seats=.12, ceiling=1.93, step=.35, driver=.72, clear=2.56, standing=5.0, tags=("high", "old"))
MODULE = Bus("old_city", "Older city bus", kin=("old", "old_city"), steps=(Step("l1", 12.00, (6.00,)), Step("l2", 18.00, (5.90, 11.90), (7.60,))), levels={"high": HIGH}, doors=("front_middle", "three", "half", "four", "front"), rims=("old", "steel"), kerb=10.7, kerb_at=12.0,
             usual={"length": "l1", "power": "diesel", "door": "folding", "window": "slider", "on_roof": ("hatch",)}, often=1, colour="RAL 2004", build="riveted", about="High floor and folding doors")
