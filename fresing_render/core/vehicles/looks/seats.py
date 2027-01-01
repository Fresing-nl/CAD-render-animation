"""1017b2 · Woven seat centres, hide and binding. Wear uses the vehicle's dirt input."""

LOOKS = {
    "seat_graphite": ((.065, .073, .082), .88, 0, 0, .45),
    "seat_blue": ((.034, .093, .163), .82, 0, 0, .48),
    "seat_sand": ((.45, .32, .19), .84, 0, 0, .59),
    "seat_claret": ((.23, .035, .032), .84, 0, 0, .50),
    "hide_black": ((.022, .024, .029), .42, 0, .10, .48),
    "hide_blue": ((.018, .046, .090), .43, 0, .10, .48),
    "hide_sand": ((.36, .20, .088), .39, 0, .13, .52),
    "hide_claret": ((.114, .014, .009), .40, 0, .13, .50),
    "belt_web": ((.023, .025, .029), .69, 0, 0, .55),
    "belt_red": ((.40, .022, .011), .68, 0, 0, .50),
    "seat_piping": ((.64, .50, .32), .54, 0, .06, .48),
}
GRAIN = {k: (450., .48, .0013) if k.startswith(("seat_", "belt_")) else (365., .20, .0006) for k in LOOKS}
