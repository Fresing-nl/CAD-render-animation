"""Looks of tank and cleaning trucks (task 0894e)."""
LOOKS = {
    "food_hose": ((.015, .12, .42), .42, 0, 0, .3),                    # the smooth blue hose for milk and drinking water
    "brass": ((.62, .44, .16), .34, .9, 0, .5),
    "linen": ((.72, .73, .72), .30, 0, .2, .5),                       # a white coated shutter
    "salt": ((.80, .81, .82), .85, 0, 0, .2),                         # road salt, dry
    "salt_wet": ((.66, .68, .69), .62, 0, 0, .3),
    "lime": ((.70, .69, .64), .8, 0, 0, .3),                          # what hard water leaves below a valve
    "shard_white": ((.50, .58, .55), .16, 0, .75, .4), "shard_green": ((.035, .17, .055), .14, 0, .75, .4), "shard_brown": ((.17, .06, .012), .14, 0, .75, .4),   # broken glass
    "peel": ((.16, .11, .035), .9, 0, 0, .1), "leaf_green": ((.10, .19, .035), .8, 0, 0, .1),                                                               # kitchen and garden waste
    "bin_brown": ((.17, .085, .040), .5, 0, 0, .1),                  # the plastic of a bin for kitchen waste
    "bran": ((.58, .45, .26), .92, 0, 0, .1),                       # feed: its dust and its pellets
    "frost": ((.86, .90, .93), .75, 0, .1, .2),                     # frozen damp on a pipe that carries liquid nitrogen
}
GRAIN = {"shard_white": (34.0, .9, .012, 3.0), "shard_green": (34.0, .9, .012, 3.0), "shard_brown": (34.0, .9, .012, 3.0), "peel": (30.0, .9, .012, 4.0), "leaf_green": (40.0, .9, .010, 4.0),
         "bran": (110.0, .5, .003, 3.0), "frost": (80.0, .7, .004, 4.0), "salt": (90.0, .6, .004, 4.0), "salt_wet": (60.0, .5, .003, 4.0), "lime": (70.0, .4, .002, 4.0)}
