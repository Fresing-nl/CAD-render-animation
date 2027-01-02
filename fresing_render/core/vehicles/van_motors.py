"""Equipment behind the open van panels. The two power units use opposite ends of the vehicle."""
from __future__ import annotations

import math

import numpy as np

from . import kit
from .van_full import dial, pedals_at


def diesel(d):
    """Transverse four, transaxle on the left. The cooler stands ahead of the belt run."""
    d.m.parts = [p for p in d.m.parts if p.name not in ("ENGINE", "ENGINE TRAY", "SUBFRAME", "UNDERSIDE", "GRILLE FLOOR", "INTAKE FLOOR")]
    for sign in (-1, 1):
        d.box("CRADLE RAIL", "chassis", (.111, .479 * sign, .258), (1.176, .081, .089), .014)
        d.box("CAB RAIL", "chassis", (-.975, .383 * sign, .494), (1.21, .075, .093), .012)
        d.pipe("CRADLE LINK", "chassis", [(-.434, .479 * sign, .258), (-.434, .383 * sign, .494)], .039)
        d.disc("CRADLE BOLT", "galv", (-.434, .479 * sign, .207), .019, .017, 2, n=6)
    d.box("RADIATOR BRIDGE", "chassis", (.691, 0., .261), (.071, 1.046, .075), .012)
    d.box("CRADLE REAR", "chassis", (-.257, 0., .241), (.079, 1.046, .072), .009)
    for x in np.linspace(-1.47, -.55, 9):
        d.box("FLOOR SWAGE", "chassis", (x, 0, .642), (.025, 1.395, .016), .004)
    d.box("PARKING BRAKE", "chassis", (-.80, .05, .483), (.114, .064, .101), .012)
    d.box("CABLE EQUALISER", "steel", (-1.573, .051, .443), (.094, .171, .038), .004)
    d.disc("FUEL FILTER", "alu", (.101, .401, .791), .059, .168, 2)
    d.wire("FILTER FEED", [(-1.59, .277, .519), (-.53, .277, .52), (.039, .287, .568),
                          (.052, .367, .735), (.101, .401, .743)], .007)
    d.wire("FUEL SUPPLY", [(.101, .401, .879), (.1, .225, .942), (.243, .135, .961), (.477, .12, .957)], .006)
    d.box("BLOCK", "castiron", (.335, -.116, .67), (.34, .476, .41), .046)
    d.box("SUMP", "black", (.33, -.116, .416), (.29, .45, .116), .023)
    d.box("CYLINDER HEAD", "alu", (.343, -.116, .885), (.359, .488, .10), .021)
    d.box("CAM COVER", "black", (.331, -.116, .956), (.268, .45, .083), .024)
    d.disc("OIL CAP", "yellow_hose", (.384, -.263, 1.01), .036, .031, 2)
    d.disc("BELL HOUSING", "castiron", (.345, .184, .569), .179, .164, 1)
    d.box("TRANSAXLE", "alu", (.232, .332, .542), (.40, .257, .305), .055)
    d.pipe("FINAL DRIVE", "castiron", [(.2, .305, .485), (.0, .246, .353), (0., -.28, .353)], .083, n=18)
    for sign in (-1, 1):
        for y in (.31, .694):
            for q in range(5):
                d.disc("CV BOOT", "rubber", (.0, sign * (y + .012 * q), .353), .036 + .006 * (q % 2), .013, 1)
        d.box("ENGINE MOUNT", "chassis", (.322, sign * .462, .567), (.16, .197, .06), .012)
        d.disc("MOUNT RUBBER", "rubber", (.322, sign * .518, .523), .043, .05, 2)
        d.box("CRADLE LEG", "chassis", (.263, sign * .518, .377), (.175, .058, .26), .009)
        d.wire("COOLANT", [(.7, sign * .399, .886), (.628, sign * .42, .942), (.53, sign * .374, .956),
                           (.481, .102 if sign > 0 else -.319, .893)], .022)
    d.box("RADIATOR CORE", "dark", (.703, 0., .736), (.037, .883, .57), .007)
    for z in np.linspace(.467, .996, 38):
        d.box("COOLING FIN", "alu", (.723, 0, z), (.003, .863, .003), 0)
    for y in (-.442, .442):
        d.box("HEADER TANK", "black", (.702, y, .736), (.072, .048, .58), .012)
        d.box("RAD FOOT", "chassis", (.702, y, .376), (.086, .062, .16), .006)
    for y in (-.203, .203):
        d.disc("FAN MOTOR", "black", (.618, y, .731), .043, .11)
        d.m.parts.append(kit.revolve("FAN HUB", "black", [(0, .642), (.058, .642), (.063, .637), (.063, .618), (.058, .613), (0, .613)], 24, "x").moved(t=(0, y, .731)))
        for t in np.linspace(0, 2 * math.pi, 7, endpoint=False):
            # A swept stamped blade with its root keyed into the hub.
            c, s = math.cos(t), math.sin(t)
            outline = [(y + u * c - v * s, .731 + u * s + v * c)
                       for u, v in ((.059, -.014), (.168, -.002), (.172, .049), (.138, .046), (.059, .013))]
            d.m.parts.append(kit.plate("FAN BLADE", "black", outline, kit.FRONT, .623, .631, .001))
    d.box("AIR FILTER", "black", (.334, .465, .896), (.292, .304, .22), .034)
    for x in np.linspace(.226, .44, 9):
        d.box("FILTER RIB", "grey", (x, .465, 1.008), (.009, .235, .012))
    d.wire("INTAKE DUCT", [(.589, .30, .98), (.528, .4, .94), (.46, .426, .94)], .045)
    d.disc("TURBO", "castiron", (.165, -.059, .81), .084, .154, 1)
    d.wire("CHARGE AIR", [(.303, .336, .947), (.148, .233, 1.052), (.127, .0, 1.026), (.167, .0, .842)], .038)
    d.pipe("FUEL RAIL", "steel", [(.477, -.34, .957), (.477, .12, .957)], .013)
    for y in np.linspace(-.285, .05, 4):
        d.disc("INJECTOR", "grey", (.299, y, 1.), .021, .034, 2)
        d.wire("INJECTOR LINE", [(.477, y, .957), (.428, y, 1.039), (.327, y, 1.039), (.299, y, 1.014)], .004, "steel")
    d.box("START BATTERY", "black", (.265, -.527, .799), (.268, .186, .264), .015)
    for q, mat in ((.058, "red_hose"), (-.058, "black")):
        d.disc("BATTERY POST", "steel", (.315, -.527 + q, .945), .013, .036, 2)
        d.wire("BATTERY LEAD", [(.315, -.527 + q, .961), (.227, -.527 + q, .976), (.11, -.50 + q, .834),
                                (.095, -.47 + q, .589), (.21, -.47 + q, .586)], .009, mat)
    d.box("EXPANSION VESSEL", "cream", (.521, -.538, .846), (.165, .16, .162), .029)
    d.disc("PRESSURE CAP", "black", (.531, -.53, .947), .036, .046, 2)
    d.wire("VENT LINE", [(.563, -.51, .871), (.625, -.495, .92), (.69, -.444, .971)], .009)
    d.wire("DOWNPIPE", [(.163, -.125, .824), (.094, -.24, .656), (-.18, -.326, .454), (-.6, -.35, .326)], .031, "steel")
    d.wire("STEERING SHAFT", [(-.274, .498, 1.235), (-.191, .492, .653), (-.134, .305, .31)], .019, "steel")
    for sign in (-1, 1):
        d.pipe("STEERING ARM", "castiron", [(-.13, sign * .740, .304), (0., sign * .728, .356)], .024)
        d.disc("BALL JOINT", "rubber", (-.13, sign * .740, .304), .023, .044, 2)
    d.pipe("STEERING RACK", "chassis", [(-.138, -.405, .305), (-.138, .405, .305)], .029)


def saloon(d):
    """Trim retained by the cab pressings and the load bay bows."""
    dial(d, .41, .42, 1.167, .059)
    pedals_at(d.m, (.338, .391, .63))
    for y in (-.244, -.162, .158, .239):
        x = .484 - .16 * (abs(y) / .66) ** 2.2
        d.disc("PULL SWITCH", "steel", (x - .018, y, 1.156), .006, .04)
        d.disc("KNOB", "cream", (x - .04, y, 1.156), .014, .014)
    for y in np.linspace(-.064, .064, 14):
        d.box("TUNER SCALE", "cream", (.47, y, 1.163), (.003, .002, .013), 0)
    for y in (-.081, .081):
        d.disc("RADIO KNOB", "black", (.459, y, 1.163), .016, .038)
    for z in np.linspace(1.115, 1.201, 10):
        d.box("SPEAKER SLOT", "dark", (.435, .317, z), (.026, .063, .004), .001)
    for z in np.arange(.628, .711, .012):
        d.disc("LEVER GAITER", "rubber", (-.016, .05, z), .055 - .37 * (z - .628), .014, 2)
    for y in np.linspace(-.579, .579, 20):
        d.pipe("BENCH SEAM", "seat", [(.059, y, .812), (-.286, y, .812)], .002, n=6)
        d.pipe("BACK SEAM", "seat", [(-.22, y, .86), (-.282, y, 1.274)], .002, n=6)
    d.pipe("BENCH PIPING", "cream", [(.112, -.611, .776), (.112, .611, .776)], .003)
    d.box("FRESH AIR DUCT", "cream", (.162, 0., 1.795), (.429, .365, .061), .019)
    for y in np.linspace(-.152, .152, 15):
        d.box("AIR SLOT", "grey", (-.054, y, 1.796), (.008, .006, .034), 0)
    for x in (-.421, -1.03, -1.66, -2.175, -2.699):
        d.pipe("ROOF BOW", "cream", [(x, y, 1.875 - .281 * y ** 2) for y in np.linspace(-.704, .704, 23)], .019)
    for y in np.linspace(-.722, .722, 22):
        d.box("FLOOR RIB", "wood", (-1.20, y, .483), (1.485, .021, .006), .002)
    d.box("REAR FLOOR RISER", "body", (-2.001, 0., .891), (.029, 1.452, .063), .004)
    for y in np.linspace(-.68, .68, 11):
        d.disc("RISER BOLT", "steel", (-1.983, y, .89), .007, .01, n=6)
    if "cargo_front" in d.m.doors:
        d.box("THRESHOLD", "alu", (-1.060, -.789, .465), (1.218, .099, .038), .008)
        for y in (-.763, -.789, -.815):
            d.box("STEP GRIP", "rubber", (-1.060, y, .485), (1.19, .009, .005), .001)
        for z in (.611, 1.497):
            d.disc("DROP BOLT", "galv", (-1.064, -.79 if z < 1 else -.71, z), .009, .31, 2, "cargo_rear")
        d.box("MEETING STRIP", "rubber", (-1.033, -.831, .807), (.015, .016, .73), .002, "cargo_rear")


def boxer(d):
    """Two opposed pairs, a belt driven fan and generator, with the fuel tank under the rear shelf."""
    d.m.parts = [p for p in d.m.parts if p.name not in ("ENGINE", "ENGINE TIN")]
    d.box("CRANKCASE", "castiron", (-2.805, 0., .477), (.451, .232, .276), .054)
    d.box("COOLING TIN", "black", (-2.76, 0., .643), (.292, .77, .05), .017)
    d.box("FAN SHROUD", "van_trim", (-2.747, 0., .747), (.156, .635, .254), .075)
    d.disc("GENERATOR", "alu", (-2.926, 0., .752), .058, .226)
    for z, r in ((.498, .091), (.752, .053)):
        d.disc("BELT PULLEY", "steel", (-3.042, 0., z), r, .033, n=36)
        for x in (-3.054, -3.038):
            d.disc("BELT FLANGE", "steel", (x, 0., z), r + .009, .004, n=36)
        d.disc("PULLEY BOLT", "galv", (-3.068, 0., z), .018, .021, n=6)
    d.disc("DISTRIBUTOR", "black", (-2.965, .164, .612), .047, .093, 2)
    for sign in (-1, 1):
        d.pipe("V BELT", "rubber", [(-3.046, sign * .097, .512), (-3.046, sign * .059, .761)], .005)
        for i, x in enumerate((-2.69, -2.885)):
            for y in np.linspace(.108, .293, 10):
                d.disc("CYLINDER FIN", "castiron", (x, sign * y, .497), .089, .014, 1, n=14)
            d.box("VALVE COVER", "alu", (x, sign * .331, .499), (.178, .104, .146), .032)
            d.wire("IGNITION LEAD", [(-2.968 + .025 * i, .164 + sign * .021, .652), (-2.935, .164 + sign * .081, .726 + .014 * i),
                                      (x, sign * .303, .691), (x, sign * .318, .555)], .005)
            d.wire("HEADER PIPE", [(x, sign * .285, .452), (x, sign * .285, .319), (-2.939, sign * (.28 - i * .12), .335),
                                   (-2.964, sign * (.28 - i * .12), .401)], .018, "steel")
        d.wire("INLET MANIFOLD", [(-2.81, -.206, .705), (-2.88, sign * .263, .666), (-2.811, sign * .296, .541)], .022, "alu")
        d.disc("REDUCTION GEAR", "castiron", (-2.40, sign * .571, .347), .089, .06, 1)
        d.disc("SWING BOOT", "rubber", (-2.40, sign * .135, .376), .061, .07, 1)
        d.pipe("REAR SHOCK", "black", [(-2.352, sign * .525, .309), (-2.232, sign * .525, .505)], .027)
        d.pipe("DAMPER ROD", "steel", [(-2.255, sign * .525, .466), (-2.17, sign * .525, .605)], .012)
        for x, z in ((-2.352, .309), (-2.17, .605), (.096, .59), (.17, .391)):
            d.disc("SHOCK EYE", "steel", (x, sign * .498, z), .026, .105, 1)
        d.wire("HEATER DUCT", [(-2.79, sign * .262, .438), (-2.73, sign * .233, .359), (-2.61, sign * .232, .362)], .037, "alu")
    d.disc("CARBURETTOR", "alu", (-2.81, -.206, .731), .051, .132, 2)
    d.disc("AIR CLEANER", "black", (-2.81, -.206, .833), .111, .071, 2)
    d.wire("FUEL PIPE", [(-2.431, -.257, .751), (-2.50, -.373, .733), (-2.755, -.363, .721), (-2.813, -.244, .73)], .007)
    d.disc("FILLER RECESS", "black", (-2.363, -.787, .993), .061, .078, 1)
    d.disc("FILLER CAP", "steel", (-2.363, -.831, .993), .042, .014, 1)
    d.disc("FLAP PIN", "steel", (-2.292, -.856, .993), .005, .102, 2)
    d.box("FLAP CATCH", "galv", (-2.407, -.82, .989), (.018, .022, .021), node="filler")
    d.wire("FILLER NECK", [(-2.363, -.77, .993), (-2.375, -.768, .861), (-2.46, -.419, .838), (-2.46, -.268, .84)], .028)
    d.disc("SHIFT PIVOT", "castiron", (-.20, .02, .377), .024, .061, 1)
    d.pipe("SELECTOR LEVER", "steel", [(-.20, .02, .377), (-.017, .05, .441), (-.017, .05, .621)], .012)
    d.box("STEERING BOX", "castiron", (.489, .42, .414), (.129, .108, .133), .018)
    d.wire("COLUMN JOINT", [(.508, .42, .636), (.508, .42, .539), (.49, .42, .439)], .016, "steel")
    d.pipe("DRAG LINK", "chassis", [(.477, .42, .368), (.399, .216, .36), (.061, 0., .341)], .013)
    for sign in (-1, 1):
        d.pipe("STEERING ROD", "steel", [(.061, 0., .341), (.054, .543 * sign, .333)], .012)
