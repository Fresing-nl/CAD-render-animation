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
    "trim": ((.17, .17, .175), .8, 0, 0, 0), "grey": ((.085, .088, .092), .5, 0, 0, .5),
}
GLASS = {"glass": (.80, .85, .82), "clear": (.96, .97, .98), "smoke": (.10, .11, .12), "pane": (.88, .92, .90)}
SPECIAL = ("body", "plate", "rubber", "mirror", *GLASS)
KEYS = (*SPECIAL, *PLAIN)
# added at the end (0836d1): a kept shape names its materials by their number in KEYS
LATER = {"galv": ((.46, .47, .48), .48, .75, 0, 1.0), "stainless": ((.60, .60, .60), .26, 1, 0, .8), "plywood": ((.085, .050, .030), .55, 0, .1, .8),
         "orange_plate": ((.78, .20, .012), .4, 0, .2, .4)}
# 0891h, what machines carry; always behind "tarp" and what stands there already
LOADS = {"earth": ((.095, .060, .036), .95, 0, 0, 0), "sand": ((.42, .31, .18), .95, 0, 0, 0), "gravel": ((.20, .19, .175), .9, 0, 0, 0), "concrete": ((.36, .355, .34), .85, 0, 0, 0),
         "brick": ((.32, .095, .055), .85, 0, 0, 0), "straw": ((.46, .33, .13), .95, 0, 0, 0), "paper": ((.72, .69, .62), .75, 0, 0, 0), "bag": ((.70, .70, .67), .7, 0, .05, .3), "container": ((.022, .095, .20), .45, 0, .1, .8), "bark": ((.085, .055, .038), .95, 0, 0, 0)}
# 0836e1 and 0891b (machines: black is not one black), behind those
MACHINES = {
    "cloth": ((.20, .21, .235), .9, 0, 0, 0), "alu_paint": ((.50, .51, .53), .30, .6, .5, .9), "bumper": ((.42, .42, .41), .38, 0, .3, 1.0),
    "rim_satin": ((.40, .41, .42), .47, .35, 0, .8), "bumper_black": ((.040, .042, .045), .52, 0, 0, .6),
    "blackpaint": ((.0155, .016, .0165), .33, 0, .35, .9), "greypaint": ((.062, .066, .072), .38, 0, .4, .9), "plastic": ((.027, .0268, .0265), .74, 0, 0, .7), "seal": ((.010, .010, .011), .78, 0, 0, .5),
    "worn": ((.46, .44, .41), .30, 1, 0, .4), "forged": ((.085, .078, .072), .48, .75, 0, .6), "zinc": ((.55, .55, .52), .38, 1, 0, .7), "brass": ((.62, .44, .17), .32, 1, 0, .5), "chain": ((.060, .056, .051), .38, .85, .25, .5),
    "greased": ((.075, .066, .055), .26, .8, .3, .4), "hose": ((.016, .016, .017), .50, 0, .15, .5), "ink": ((.008, .008, .009), .45, 0, 0, .3), "signal": ((.82, .50, .01), .4, 0, .2, .3), "white": ((.80, .80, .78), .4, 0, .2, .3),
    "led": ((.86, .80, .45), .3, 0, .5, 0), "vinyl": ((.024, .025, .028), .52, 0, .1, 0), "gasred": ((.36, .02, .018), .4, 0, .3, .8), "solid_rubber": ((.0105, .0104, .0102), .88, 0, 0, 1.0), "wheelpaint": ((.030, .031, .033), .46, 0, .15, 1.2),
}
LATEST = {"mark_blue": ((.012, .070, .42), .35, 0, .2, .4)}            # 0883e: the AdBlue cap; always behind "tarp"
# 0908b, behind those: paint and iron that go bare where they slide or dig (``wear``: new, they are painted as the rest), a weld's lumpy skin, what shines on a screen
DIGGERS = {"bodywear": ((.8, .42, .02), .4, 0, .5, 1.0), "ironwear": ((.050, .050, .052), .52, .35, .1, .8), "weld": ((.8, .42, .02), .42, 0, .6, 1.0), "undergrey": ((.056, .058, .061), .48, 0, .25, 1.2), "blackweld": ((.0155, .016, .0165), .42, 0, .3, .9), "greyweld": ((.056, .058, .061), .46, 0, .3, 1.2), "cloth_red": ((.42, .02, .015), .8, 0, 0, .4),
           "lit_white": ((.75, .82, .85), .3, 0, 0, 0), "lit_blue": ((.012, .045, .085), .15, 0, 0, 0), "lit_green": ((.05, .55, .16), .3, 0, 0, 0), "lit_amber": ((.85, .36, .02), .3, 0, 0, 0)}
PAINTED = ("body", "bodywear", "weld")                                 # in the vehicle's own colour
EMIT = {"lit_white": 2.2, "lit_blue": 1.2, "lit_green": 2.0, "lit_amber": 2.0}
PLAIN.update(LATER)
PLAIN.update(LATEST)
PLAIN.update(LOADS)
PLAIN.update(MACHINES)
PLAIN.update(DIGGERS)
KEYS = (*KEYS, *LATER, "tarp", *LATEST, *LOADS, *MACHINES, *DIGGERS)
