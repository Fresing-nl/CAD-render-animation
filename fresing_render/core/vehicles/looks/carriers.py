"""What yard, steel works and port carriers brought (task 0889b)."""

LOOKS = {
    "primer": ((.215, .062, .040), .62, 0, 0, .7),               # a ship's section before it is painted
    "slab_steel": ((.115, .092, .080), .78, .35, 0, .5),         # rolled steel with its scale
    "slag": ((.060, .054, .050), .92, 0, 0, 0),
    "pot_iron": ((.105, .078, .062), .85, .30, 0, .6),           # a slag pot: cast, burnt
    "deck_coat": ((.085, .087, .088), .93, 0, 0, .8),            # rough paint one walks on
    "bearing": ((.030, .031, .034), .55, 0, .1, .6),             # the rubber skirt of an air cushion
    "reel_grey": ((.255, .285, .315), .42, 0, .2, .9)}
GRAIN = {"slag": (9.0, 1.0, .05, 4.0), "slab_steel": (24.0, .30, .003, 3.0), "pot_iron": (30.0, .55, .005, 3.0)}
