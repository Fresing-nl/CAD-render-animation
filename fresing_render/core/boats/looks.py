"""A boat's materials as numbers (task 0837c1). ``PAINT``: the key's colour is the boat's own (``spec.colours``); ``PLAIN``: (colour,
roughness, metal, coat). ``hull`` is three paints in one by the height over the water: underwater, boot-top, side."""

PAINT = {"hull": "hull", "house": "house", "deck": "deck", "funnel": "funnel", "band": "band", "crane": "crane", "gear": "gear", "mark": "mark", "tube": "hull"}
PLAIN = {
    "rubber": ((.016, .016, .017), .78, 0, 0), "black": ((.017, .018, .019), .5, 0, 0), "frit": ((.005, .005, .006), .10, 0, .5),
    "alu": ((.50, .51, .52), .42, 1, 0), "steel": ((.42, .42, .42), .32, 1, 0), "chrome": ((.80, .81, .82), .12, 1, 0), "bronze": ((.50, .27, .10), .34, 1, 0),
    "anode": ((.55, .56, .58), .7, .4, 0), "rail": ((.68, .69, .70), .28, 1, 0), "yellow": ((.80, .42, .01), .45, 0, .2), "orange": ((.80, .12, .01), .5, 0, .1),
    "white": ((.80, .80, .78), .35, 0, .3), "red": ((.45, .02, .015), .4, 0, .2), "interior": ((.16, .165, .17), .8, 0, 0), "seat": ((.035, .038, .045), .8, 0, 0),
    "screen": ((.01, .03, .05), .15, 0, 0), "rope": ((.55, .50, .38), .9, 0, 0), "dark": ((.008, .008, .009), .8, 0, 0), "grit": ((.05, .052, .055), .92, 0, 0),
    "box": ((.05, .16, .30), .5, 0, .1), "engine": ((.03, .032, .036), .22, 0, .8), "canvas": ((.03, .05, .09), .9, 0, 0),
    # task 0892b (``boat_kit.py``): new ones go to the end
    "frame": ((.012, .012, .013), .30, 0, .35), "grating": ((.016, .115, .062), .62, 0, 0), "crate": ((.36, .37, .38), .55, 0, 0), "crate_tan": ((.46, .24, .085), .55, 0, 0),
    "crate_blue": ((.03, .13, .33), .5, 0, 0), "louvre": ((.33, .34, .35), .5, .2, 0), "console": ((.055, .058, .062), .6, 0, 0), "skin": ((.52, .30, .21), .6, 0, 0),
    "hair": ((.03, .02, .014), .7, 0, 0), "cloth": ((.018, .028, .062), .85, 0, 0), "helmet": ((.78, .78, .76), .3, 0, .4), "hivis": ((.55, .72, .02), .8, 0, 0), "reflex": ((.62, .63, .64), .35, .3, 0),
    "ceiling": ((.62, .62, .60), .8, 0, 0), "lining": ((.30, .31, .32), .75, 0, 0), "rope_new": ((.62, .40, .05), .85, 0, 0), "warm": ((1.0, .82, .60), .5, 0, 0), "green": ((.01, .22, .09), .45, 0, .1), "railing": ((.022, .024, .027), .38, 0, .2), "coverall": ((.58, .075, .004), .9, 0, 0), "fender": ((.0105, .0120, .0135), .72, 0, 0), "signal": ((.66, .38, .006), .5, 0, .1), "jacket": ((.30, .009, .010), .75, 0, 0),
    "ochre": ((.40, .215, .045), .5, 0, .12),
}
# task 0892f: wood, cloth and nets
PLAIN.update({
    "teak": ((.36, .235, .125), .72, 0, 0), "varnish": ((.215, .072, .022), .22, 0, .9), "plank": ((.30, .215, .13), .75, 0, 0), "sail": ((.80, .79, .74), .75, 0, 0),
    "net": ((.020, .165, .095), .85, 0, 0), "net_warm": ((.52, .17, .030), .85, 0, 0), "board": ((.03, .30, .38), .45, 0, .3), "cushion": ((.62, .59, .52), .85, 0, 0), "brick": ((.30, .115, .065), .85, 0, 0),
    "water": ((.05, .32, .42), .08, 0, .5), "leaf": ((.045, .13, .030), .75, 0, 0),
    "hair_brown": ((.075, .040, .020), .7, 0, 0), "hair_grey": ((.13, .12, .11), .7, 0, 0), "hair_fair": ((.20, .115, .045), .7, 0, 0),
    "wear_red": ((.30, .030, .025), .85, 0, 0), "wear_black": ((.022, .023, .026), .85, 0, 0), "wear_tan": ((.36, .27, .17), .85, 0, 0), "wear_green": ((.055, .13, .075), .85, 0, 0),
    "wear_white": ((.66, .65, .62), .85, 0, 0), "wear_ochre": ((.52, .27, .045), .85, 0, 0), "wear_blue": ((.07, .17, .32), .85, 0, 0),
})
PLATED = {"plating": "hull", "walls": "house", "floor": "deck", "trim": "funnel", "lift": "crane"}               # the same paints on plate: seams, welds, slight waves, wear where it is walked and rubbed
GLASS = {"glass": (.36, .42, .42), "clear": (.93, .95, .95)}
GLOSS = {"gel": "hull", "gel_house": "house", "gel_deck": "deck", "gel_band": "band"}                                # the same paints on polyester or sprayed smooth: no plates, no rust
KEYS = (*PAINT, *GLASS, *PLAIN, *PLATED, *GLOSS)
