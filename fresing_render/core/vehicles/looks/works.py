"""Looks of bodies that work (task 0894b)."""
LOOKS = {
    "dried": ((.47, .455, .425), .95, 0, 0, .3),                    # dried concrete
    "bare_steel": ((.47, .47, .46), .34, .85, 0, .5),                  # a drum nobody painted
    "worn_steel": ((.33, .33, .33), .42, .8, 0, .6),                   # steel that the work keeps bare
    "hopper_steel": ((.15, .135, .115), .60, .25, 0, .8),               # a hopper's plate: rubbed bare and never clean
    "stain": ((.56, .52, .455), .85, 0, 0, .3),                       # what ran down a wall and dried, thin
    "stain_dark": ((.30, .245, .18), .8, 0, 0, .3),                    # … and where it runs every day
}
GRAIN = {"hopper_steel": (26.0, .22, .0008, 5.0), "dried": (70.0, .5, .004, 5.0), "bare_steel": (9.0, .10, .0006, 5.0)}
