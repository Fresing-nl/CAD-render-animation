"""The materials of the yard as numbers (task 0900a): key -> (colour, roughness, metal, how much rust and dirt it takes, pattern).

Everything below the water's height gets darker, and green a little above it, by itself (``blender/shipyard.py``): no parts of their own for that.
``pattern``: "" plain · "slabs" cast concrete with joints and stains · "planks" · "plates" welded plates with rust runs · "strands" a wire rope."""

PLAIN = {
    "concrete": ((.36, .35, .33), .88, 0, .7, "slabs"), "precast": ((.42, .41, .385), .85, 0, .8, ""), "asphalt": ((.050, .050, .052), .93, 0, .3, ""),
    "sand": ((.50, .40, .27), .97, 0, 0, "sand"), "sheet_pile": ((.13, .085, .06), .8, .2, 1.0, "plates"),
    "galvanised": ((.52, .54, .55), .46, .85, .25, ""), "alu": ((.63, .64, .65), .38, 1, .1, ""), "steel": ((.42, .42, .42), .30, 1, .3, ""),
    "rail_top": ((.60, .59, .57), .20, 1, .0, ""), "rail_steel": ((.17, .095, .06), .72, .4, .8, ""), "rust": ((.21, .085, .035), .85, .2, 1.0, "plates"),
    "blue": ((.030, .115, .30), .42, 0, .6, ""), "yellow": ((.78, .43, .015), .42, 0, .55, ""), "red": ((.42, .035, .02), .45, 0, .6, ""),
    "green": ((.035, .16, .075), .45, 0, .6, ""), "grey": ((.27, .29, .30), .48, 0, .7, ""), "white": ((.76, .77, .76), .42, 0, .5, ""),
    "dock_wall": ((.23, .25, .26), .62, 0, 1.6, "plates"), "dock_deck": ((.235, .12, .075), .78, 0, 1.2, "plates"), "dock_side": ((.055, .09, .14), .55, 0, 1.2, "plates"),
    "timber": ((.33, .215, .115), .82, 0, .3, "planks"), "old_timber": ((.215, .175, .135), .88, 0, .4, "planks"), "softwood": ((.55, .39, .21), .8, 0, .1, "planks"),
    "rubber": ((.018, .018, .019), .74, 0, .15, ""), "carpet": ((.05, .06, .085), 1.0, 0, 0, ""), "black": ((.022, .023, .025), .5, 0, .3, ""),
    "rope_wire": ((.20, .195, .185), .42, .8, .1, "strands"), "rope_soft": ((.60, .54, .40), .9, 0, 0, "strands"), "sling": ((.045, .13, .36), .85, 0, .1, ""),
    "sling_pad": ((.72, .72, .70), .95, 0, .2, ""), "dark": ((.010, .010, .011), .9, 0, 0, ""), "chrome": ((.80, .81, .82), .12, 1, 0, ""),
    "glass": ((.035, .05, .055), .06, 0, 0, ""), "lamp": ((.85, .84, .78), .25, 0, 0, ""), "amber": ((.85, .30, .02), .25, 0, 0, ""), "cladding": ((.36, .41, .43), .45, .1, .5, ""),
    "roof": ((.10, .115, .125), .5, .1, .4, ""), "grease": ((.20, .145, .05), .28, 0, .2, ""), "airbag": ((.030, .031, .033), .62, 0, .5, ""),
    "gel_white": ((.78, .79, .78), .16, 0, 0, ""), "gel_navy": ((.012, .030, .085), .14, 0, 0, ""), "antifoul": ((.27, .030, .022), .62, 0, .2, ""), "antifoul_blue": ((.02, .06, .17), .62, 0, .2, ""),
    "teak": ((.36, .22, .12), .7, 0, 0, "planks"), "water": ((.016, .046, .052), .05, 0, 0, "water"),
}
KEYS = tuple(PLAIN)
