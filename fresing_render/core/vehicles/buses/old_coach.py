"""A coach of the eighties and nineties (sizes: REF-buses.md, parts 1 and 5)."""
from ..bus_frame import Band, Bus, Level, Step

HIGH = Level("High floor", (Band("lower", .33, 1.90, (1.50, 1.00, .65), between="flap", fill=True), Band("glass", 1.90, 3.09, (1.50, 1.10, .75), (1.980, 3.000), fill=True)), roof=3.30, fairing=.04, floor=1.10, seats=.15, ceiling=1.90, step=.36, driver=.85, clear=2.96, clear_rest=1.90,
             tags=("high", "old"))
MODULE = Bus("old_coach", "Older coach", kin=("old", "coach", "old_coach"), steps=(Step("l1", 10.00, (4.80,)), Step("l2", 12.00, (6.10,))), levels={"high": HIGH}, leaves=("single",), rest="single", near_axle=1.0, tyre=(.5225, .295, .2858), rims=("old", "steel", "cover"),
             pitch=.78, kerb=12.2, kerb_at=12.0, person=.085, offered=True, usual={"length": "l2", "power": "diesel", "door": "swing_out", "on_roof": ("hatch",), "sign_colour": "white", "seat": "travel", "window": "slider"}, often=1, colour="RAL 9001", build="ribbed", about="Square, with a high floor")
