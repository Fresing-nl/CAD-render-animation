"""Looks of tank and cleaning trucks (task 0894e)."""
LOOKS = {
    "food_hose": ((.015, .12, .42), .42, 0, 0, .3),                    # the smooth blue hose for milk and drinking water
    "brass": ((.62, .44, .16), .34, .9, 0, .5),
    "linen": ((.72, .73, .72), .30, 0, .2, .5),                       # a white coated shutter
    "salt": ((.80, .81, .82), .85, 0, 0, .2),                         # road salt, dry
    "salt_wet": ((.66, .68, .69), .62, 0, 0, .3),
    "lime": ((.70, .69, .64), .8, 0, 0, .3),                          # what hard water leaves below a valve
}
GRAIN = {"salt": (90.0, .6, .004, 4.0), "salt_wet": (60.0, .5, .003, 4.0), "lime": (70.0, .4, .002, 4.0)}
