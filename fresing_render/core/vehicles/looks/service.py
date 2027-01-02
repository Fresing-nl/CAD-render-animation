"""Looks of winch, cable drum and service trucks (task 0894g)."""
LOOKS = {
    "wire_rope": ((.27, .262, .245), .50, .85, 0, .5),                  # steel rope, a film of grease on it
    "drum_wood": ((.33, .215, .115), .86, 0, 0, .6),                     # sawn boards that stand outdoors
    "drum_wood_old": ((.235, .165, .10), .92, 0, 0, .8),               # the same after a year of rain
    "oil_film": ((.045, .040, .033), .42, 0, .1, 0),                    # oil on a deck or a floor
    "deck_alu": ((.40, .41, .42), .52, .75, 0, .6),                    # chequered aluminium after a few seasons
    "machine_grey": ((.38, .39, .385), .42, 0, .1, .4),                 # a machine's light grey paint
    "floor_grit": ((.085, .087, .09), .80, 0, 0, .4),                    # coated floor plate, gritty
    "mud": ((.16, .115, .075), .95, 0, 0, 0),                           # dried mud
    "service_blue": ((.02, .085, .26), .45, 0, .05, .3), "box_red": ((.36, .025, .02), .45, 0, .05, .3),
    "sheath_black": ((.018, .018, .019), .48, 0, .05, .3),
    "sheath_red": ((.42, .03, .02), .42, 0, .1, .3), "sheath_orange": ((.68, .19, .015), .42, 0, .1, .3)}
GRAIN = {"floor_grit": (220.0, .5, .0012, 2.0), "drum_wood": (26.0, .5, .0025, 6.0), "drum_wood_old": (26.0, .8, .004, 6.0), "mud": (40.0, .7, .008, 4.0)}
