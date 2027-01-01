"""A coach with two decks, 4.00 m high (sizes: REF-buses.md, parts 1, 4 and 5)."""
from ..bus_frame import Band, Bus, Level, Step

LOWER, GLASS = (1.60, 1.00, .70), (1.60, 1.18, .79)
TWO = Level("Two decks", (Band("lower", .29, 1.27, LOWER, fill=True), Band("glass", 1.27, 2.22, GLASS, (1.315, 2.145), fill=True), Band("belt", 2.22, 2.86, (3.20, 1.60), fill=True), Band("upper", 2.86, 3.70, GLASS, (2.91, 3.655), fill=True)), roof=3.96, fairing=.04,
            floor=.37, seats=.15, ceiling=1.80, step=.32, driver=.72, clear=2.16, upper=2.25, tags=("low", "decks"))
MODULE = Bus("double_coach", "Double-deck coach", kin=("coach", "double"), steps=(Step("l1", 13.15, (6.16, 7.46)), Step("l2", 14.10, (6.85, 8.15))), levels={"two": TWO}, leaves=("single", "double"), rest="single", near_axle=.60, tyre=(.480, .275, .2858),
             rims=("alloy", "steel", "cover"), pitch=.79, kerb=15.6, kerb_at=13.15, person=.080, offered=True, usual={"length": "l2", "power": "diesel", "door": "swing_out", "seat": "travel", "mirror": "mirrors", "mirror_shell": "body", "bumper": "body"}, often=1.5, colour="RAL 5010", build="coach",
             about="Two decks for long routes")
