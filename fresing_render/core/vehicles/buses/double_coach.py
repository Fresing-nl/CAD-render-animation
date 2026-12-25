"""A coach with two decks, 4.00 m high (sizes: REF-buses.md, parts 1 and 4)."""
from ..bus_frame import Band, Bus, Level, Step

LOWER, GLASS = (1.00, .75, .50), (1.58, 1.18, .79)
TWO = Level("Two decks", (Band("lower", .29, 1.14, LOWER), Band("glass", 1.14, 2.26, GLASS, (1.20, 2.02)), Band("upper", 2.26, 3.82, GLASS, (2.86, 3.62))), roof=4.00, floor=.37, seats=.15, ceiling=1.80, step=.32, driver=.90, clear=2.20, upper=2.25,
            tags=("low", "decks"))
MODULE = Bus("double_coach", "Double-deck coach", kin=("coach", "double"), steps=(Step("l1", 13.15, (6.16, 7.46)), Step("l2", 14.10, (6.85, 8.15))), levels={"two": TWO}, leaves=("single", "double"), rest="single", near_axle=.60, tyre=(.480, .275, .2858),
             rims=("alloy", "steel", "cover"), pitch=.79, kerb=15.6, kerb_at=13.15, person=.080, usual={"length": "l2", "power": "diesel", "door": "swing_out", "seat": "travel"}, often=1.5, colour="RAL 7016", about="Two decks for long routes")
