"""The plain materials of a vehicle as numbers (task 0836b): (colour, roughness, metal, coat, how much of the dirt it takes)."""

PLAIN = {
    "black": ((.017, .018, .019), .55, 0, 0, .45), "gloss": ((.008, .008, .009), .12, 0, .6, .4), "frit": ((.004, .004, .005), .06, 0, 0, .3),
    "dark": ((.008, .008, .009), .75, 0, 0, .6), "chrome": ((.86, .87, .88), .07, 1, 0, .3), "reflector": ((.80, .81, .82), .16, 1, 0, 0),
    "rim": ((.40, .41, .42), .34, .75, .3, .9), "steel": ((.42, .42, .42), .35, 1, 0, .9), "castiron": ((.075, .065, .058), .7, .4, 0, 1.3),
    "disc": ((.40, .39, .38), .30, 1, 0, 0), "seat": ((.055, .058, .064), .9, 0, 0, 0), "interior": ((.045, .046, .05), .8, 0, 0, 0),
    "headliner": ((.46, .45, .42), .95, 0, 0, 0), "alu": ((.62, .63, .64), .32, 1, 0, 1.1), "chassis": ((.028, .029, .031), .5, 0, .2, 1.5),
    "plate_white": ((.80, .80, .78), .35, 0, 0, .5), "bezel": ((.012, .012, .014), .28, 0, .3, 0), "reflex_amber": ((.75, .20, .01), .18, 0, .8, .4),
    "white_lamp": ((.80, .80, .80), .2, 0, .5, 0), "grease": ((.02, .017, .012), .25, .3, 0, 0), "wood": ((.30, .19, .10), .8, 0, 0, 0),
    "red_hose": ((.45, .02, .015), .4, 0, .2, .3), "yellow_hose": ((.70, .42, .02), .4, 0, .2, .3), "mark_green": ((.063, .328, .022), .22, 0, .8, .2),
    "carton": ((.42, .27, .14), .85, 0, 0, 0), "tape": ((.50, .36, .20), .3, 0, .2, 0), "lens_red": ((.45, .01, .01), .15, 0, .8, .3),
    "lens_amber": ((.8, .25, .02), .15, 0, .8, .3), "lens_white": ((.7, .7, .7), .15, 0, .8, .3), "lens_glass": ((.7, .72, .75), .05, 0, 1, 0),
    "trim": ((.30, .29, .27), .8, 0, 0, 0), "grey": ((.085, .088, .092), .5, 0, 0, .5),
}
GLASS = {"glass": (.52, .58, .55), "clear": (.96, .97, .98), "smoke": (.10, .11, .12), "pane": (.88, .92, .90)}
SPECIAL = ("body", "plate", "rubber", "mirror", *GLASS)
KEYS = (*SPECIAL, *PLAIN)
# added at the end (0836d1): a kept shape names its materials by their number in KEYS
LATER = {"galv": ((.46, .47, .48), .48, .75, 0, 1.0), "stainless": ((.60, .60, .60), .26, 1, 0, .8), "plywood": ((.085, .050, .030), .55, 0, .1, .8),
         "orange_plate": ((.78, .20, .012), .4, 0, .2, .4)}
LATEST = {"mark_blue": ((.012, .070, .42), .35, 0, .2, .4)}            # 0883e: the AdBlue cap; always behind "tarp"
# 0896a: castings bare and painted, exhaust heated brown, plated bolts, copper, the fan's plastic, a clear cup; the same worn, and wet with oil (``OILY``: over what)
DRIVE = {"cast_alu": ((.44, .445, .44), .50, .85, 0, 1.0), "cast_grey": ((.20, .205, .185), .46, 0, .15, 1.0), "cast_blue": ((.012, .055, .24), .40, 0, .25, 1.0), "cast_green": ((.030, .085, .050), .45, 0, .2, 1.0),
         "hot": ((.23, .165, .115), .58, .75, 0, .9), "zinc": ((.52, .47, .33), .34, .95, 0, .8), "copper": ((.42, .16, .06), .35, 1, 0, .5), "fan": ((.30, .31, .31), .42, 0, 0, .9), "red_paint": ((.42, .020, .015), .42, 0, .3, 1.0), "clear_cup": ((.42, .38, .26), .10, 0, .6, .3),
         "used_alu": ((.27, .265, .25), .66, .6, 0, 1.3), "rust": ((.115, .050, .024), .88, .15, 0, 1.0),
         "oily_alu": ((.24, .235, .215), .55, .6, 0, 1.0), "oily_grey": ((.135, .135, .118), .5, 0, .1, 1.0), "oily_blue": ((.010, .040, .16), .45, 0, .2, 1.0), "oily_green": ((.022, .060, .036), .5, 0, .15, 1.0), "oily_iron": ((.055, .047, .040), .65, .4, 0, 1.0)}
OILY = tuple(k for k in DRIVE if k.startswith("oily_"))
PLAIN.update(LATER)
PLAIN.update(LATEST)
PLAIN.update(DRIVE)
KEYS = (*KEYS, *LATER, "tarp", *LATEST, *DRIVE)
