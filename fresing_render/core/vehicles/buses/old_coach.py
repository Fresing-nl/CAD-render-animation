"""A coach of the eighties and nineties (sizes: REF-buses.md, part 1)."""
from ..bus_frame import Band, Bus, Level, Step

HIGH = Level("High floor", (Band("lower", .33, 1.80, (1.30, 1.00, .65), between="flap"), Band("glass", 1.80, 3.12, (1.50, 1.10, .75), (1.86, 2.86))), roof=3.32, floor=1.10, seats=.15, ceiling=1.98, step=.36, driver=.85, clear=2.40, clear_rest=1.80, tags=("high", "old"))
MODULE = Bus("old_coach", "Older coach", kin=("old", "coach", "old_coach"), steps=(Step("l1", 10.00, (4.80,)), Step("l2", 12.00, (6.10,))), levels={"high": HIGH}, leaves=("single",), rest="single", near_axle=1.0, tyre=(.5225, .295, .2858), rims=("old", "steel", "cover"),
             pitch=.78, kerb=12.2, kerb_at=12.0, person=.085, usual={"length": "l2", "power": "diesel", "door": "swing_out", "on_roof": ("hatch",), "seat": "travel"}, often=1, colour="RAL 9001", about="Square, with a high floor")
