"""The enclosed washroom, galley and underfloor resting place of a touring coach."""
from ..kit import Door
from ._full import swing
from ._make import bend, revolve, rbox


def door(b, node, pivot, angle, height, names):
    x, y, z = pivot
    b.doors[node] = Door(pivot, "z", angle)
    for p in b.out:
        if p.name in names:
            p.node = node
    for h in (.18, height - .14):
        b.rail("HINGE PIN", "steel", [(x, y, z + h - .062), (x, y, z + h + .062)], .005)
        for s in (-1, 1):
            b.block("HINGE LEAF", "alu", (.021, .049, .030), (x, y + .016, z + h + s * .045), .004, 1)
        b.add(rbox("HINGE STOP", "steel", (.043, .020, .054), (x, y, z + h), .004, 1, node=node))
    swing(b, b.v)


def washroom(b, L, z):
    x = -L / 2
    b.block("WC BACK", "panel_light", (L - .108, .025, 1.71), (x + .038, 1.187, z + .855))
    b.block("WC CEILING", "headliner", (L - .108, .80, .018), (x + .038, .80, z + 1.710), .006, 1)
    b.block("WC LAMP", "white_lamp", (.20, .09, .013), (x, .86, z + 1.696), .006, 1)
    for side in (-1, 1):
        a = -.03 if side > 0 else -L + .108
        b.block("TOILET CABIN", "panel_light", (.030, .773, 1.71), (a, .798, z + .855))
        edge = x + side * .305
        b.block("JAMB", "panel_light", (abs(edge - a), .035, 1.71), ((a + edge) / 2, .415, z + .855))
        b.block("DOOR SEAL", "rubber", (.014, .014, 1.625), (edge, .405, z + .846), .004, 1)
    b.block("HEADER", "panel_light", (.61, .035, .047), (x, .415, z + 1.686))
    b.block("WC LINER", "panel_light", (.58, .011, 1.59), (x, .405, z + .845), .005, 2)
    b.block("WC BASE", "panel_light", (.340, .375, .315), (x - .115, .979, z + .157), .053, 3)
    b.add(revolve("BOWL", "wear_white", [(0, .28), (.168, .31), (.198, .415), (.176, .419), (.111, .302), (0, .302)], 36, "z").moved(t=(x - .115, .913, z)))
    b.add(revolve("WC SEAT", "shell_grey", [(.137, .419), (.20, .417), (.195, .437), (.146, .437)], 36, "z", closed=True).moved(t=(x - .115, .913, z)))
    b.block("VANITY", "shell_grey", (.249, .307, .711), (-.179, 1.02, z + .355))
    b.add(revolve("BASIN", "wear_white", [(0, .703), (.103, .721), (.126, .807), (.108, .807), (.068, .730), (0, .730)], 32, "z").moved(t=(-.18, 1., z)))
    b.rail("BASIN TAP", "chrome", bend([(-.18, 1.149, z + .70), (-.18, 1.149, z + .90), (-.18, 1.055, z + .91), (-.18, 1.04, z + .877)], 4), .011)
    b.block("WC MIRROR", "chrome", (.011, .38, .56), (-.05, .961, z + 1.245), .005, 2)
    b.block("WC RAIL FOOT", "alu", (.028, .042, .682), (-.023, .390, z + 1.012), .005, 1)


def galley(b, L, z):
    for x in (-.019, -.40 * L, -L + .020):
        b.block("GALLEY SIDE", "panel_light", (.023, .594, .90), (x, .89, z + .45), .006, 1)
    b.block("GALLEY BACK", "headliner", (L - .035, .021, .90), (-L / 2, 1.184, z + .45))
    b.block("GALLEY FLOOR", "shell_dark", (L - .025, .59, .095), (-L / 2, .89, z + .047))
    b.block("GALLEY RAIL", "panel_light", (L - .025, .031, .060), (-L / 2, .605, z + .87))
    b.block("COOLER", "dark", (.54 * L, .545, .737), (-L * .69, .864, z + .469))
    # Split the counter around the bowl, with a folded return on all four sides.
    for a, c, u, w in ((-L, -.29, .57, 1.2), (-.05, 0, .57, 1.2), (-.29, -.05, .57, .72), (-.29, -.05, 1., 1.2)):
        b.block("KITCHEN TOP", "stainless", (c - a, w - u, .025), ((a + c) / 2, (w + u) / 2, z + .913), .003, 1)
    for s in (-1, 1):
        b.block("SINK WALL", "stainless", (.006, .28, .137), (-.17 + .117*s, .86, z + .858), .002, 1)
        b.block("SINK WALL", "stainless", (.23, .006, .137), (-.17, .86 + .137*s, z + .858), .002, 1)
    b.block("SINK", "stainless", (.24, .28, .009), (-.17, .86, z + .788), .004, 1)
    b.rail("DRAIN", "dark", [(-.17, .86, z + .78), (-.17, .86, z + .794)], .023, 18)
    b.block("WASTE TANK", "shell_grey", (.226, .34, .346), (-.166, .81, z + .268), .024, 3)
    b.rail("DRAIN PIPE", "shell_dark", [(-.17, .86, z + .787), (-.17, .86, z + .44)], .018)
    b.block("FRESH TANK", "wear_white", (.223, .164, .504), (-.165, 1.079, z + .347), .019, 3)
    b.rail("TAP FEED", "cable_blue", [(-.17, 1.05, z + .59), (-.17, 1.05, z + .927)], .009)
    b.block("CABINET LINER", "panel_light", (.31 * L, .014, .711), (-.21 * L, .599, z + .47), .006, 1)
    b.block("CABINET CATCH", "black", (.032, .027, .046), (-.364 * L, .598, z + .773), .004, 1)


def berth(b):
    x, y, z = (b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2, b.z0
    b.block("BUNK BASE", "panel_light", (1.93, .78, .087), (x, y, z + .0435))
    b.block("MATTRESS", "wear_white", (1.91, .758, .117), (x, y, z + .145), .052, 4)
    b.block("PILLOW", "wear_white", (.34, .58, .109), (x + .716, y, z + .251), .052, 4)
    b.block("DUVET", "cover_blue", (1.29, .766, .085), (x - .289, y, z + .242), .041, 4)
    b.block("DUVET TURN", "cover_dots", (.186, .774, .042), (x + .27, y, z + .297), .020, 3)
    b.block("BERTH LIGHT", "shell_grey", (.26, .045, .12), (x + .70, b.y0 + .02, z + .56))
    b.block("BERTH LENS", "white_lamp", (.203, .010, .077), (x + .70, b.y0 + .045, z + .56), .005, 2)
    for k in range(7):
        b.block("BERTH VENT", "dark", (.286, .014, .011), (x - .57, b.y0 + .005, z + .52 + .025*k), .004, 1)
    b.rail("BERTH PULL", "alu", [(x + a, y + w, z + .054) for a, w in ((-.21, .39), (-.20, .46), (.20, .46), (.21, .39))], .013)
