"""Fire and rescue trucks (task 0894d): the glass of blue lights, day-glow yellow, hoses, light plastic."""

# One transparent skin over the source and mirrored drum. The simpler distant
# lights still use a solid blue face when the drum is absent.
GLASS = {"beacon_glass": (.075, .32, .94)}

LOOKS = {
    "lens_blue": ((.010, .070, .62), .12, 0, .75, .35), "bright_yellow": ((.62, .74, .02), .45, 0, .1, .4), "hose_white": ((.62, .60, .54), .75, 0, .2, .7),
    "slats": ((.74, .75, .76), .38, .35, .2, .9), "light_grey": ((.55, .56, .57), .45, 0, .2, .4)}
