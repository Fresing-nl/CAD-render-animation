"""Full ceiling panels and the hollow luggage lockers hanging below the coach roof."""

from ..kit import Door
from ._make import Bench, rbox, revolve, tube
from ._full import swing


def lining(b, L, top, lit):
    b.block("CEILING REVEAL", "shell_grey", (L, .697, .009), (-L / 2, 0, top - .004), .004, 1)
    b.block("CEILING LINER", "headliner", (L - .012, .68, .012), (-L / 2, 0, top - .013), .005, 2)
    for s in (-1, 1):
        for k in range(5):
            b.block("RETURN SLOT", "shell_dark", (min(L * .55, .50), .007, .003), (-L / 2, s * (.21 + k * .018), top - .019), .001, 1)
        for x in (-.03, -L + .03):
            b.rail("PANEL FASTENER", "alu", [(x, s * .307, top - .022), (x, s * .307, top - .018)], .007, 6)
        (a, h), (c, q) = lit
        b.block("LIGHT CHANNEL", "alu", (L, c - a, .015), (-L / 2, s * (a + c) / 2, h + .006), .003, 1)
        b.block("LIGHT BOARD", "white_lamp", (L - .038, .044, .006), (-L / 2, s * (a + c) / 2, h - .004), .002, 1)
        for x in (-.008, -L + .008):
            b.rail("LENS END", "alu", [(x, s * a, h), (x, s * c, q)], .008, 6)
    b.rail("SPEAKER", "shell_grey", [(-L / 2, 0, top - .024), (-L / 2, 0, top - .018)], .077, 32)
    for k in range(-5, 6):
        w = (.064**2 - (k * .011)**2)**.5
        b.block("SPEAKER GRILLE", "dark", (.005, 2 * w, .002), (-L / 2 + k * .011, 0, top - .024), 0, 0)


def locker(v):
    b, L, z = Bench(v), v.length, v.floor_z + v.ceiling
    node = "bin_lid"
    b.doors[node] = Door((-L / 2, .696, z - .084), "x", -79)
    b.block("LUGGAGE RACK", "headliner", (L - .003, .496, .034), (-L / 2, .957, z - .249), .013, 3)
    b.block("RACK BACK", "shell_grey", (L - .003, .013, .18), (-L / 2, 1.196, z - .15), .004, 1)
    b.block("BAG STOP", "rubber", (L - .012, .022, .028), (-L / 2, .732, z - .222), .008, 2)
    for x in (-.014, -L + .014):
        b.block("RACK CHEEK", "headliner", (.021, .486, .188), (x, .954, z - .151), .006, 2)
        b.block("LID STAY", "steel", (.023, .056, .054), (x, .709, z - .083), .007, 2)
        b.rail("BIN PIN", "steel", [(x - .012, .696, z - .084), (x + .012, .696, z - .084)], .006, 10)
    b.add(rbox("BIN LID", "headliner", (L - .056, .022, .183), (-L / 2, .696, z - .162), .010, 3, node=node),
          rbox("BIN LINER", "shell_grey", (L - .078, .006, .146), (-L / 2, .707, z - .162), .003, 1, node=node),
          rbox("BIN LATCH", "dark", (.153, .014, .042), (-L / 2, .683, z - .214), .006, 2, node=node),
          rbox("RACK FLAP HANDLE", "chrome", (.114, .012, .017), (-L / 2, .673, z - .216), .005, 2, node=node))
    for x in (-.048, -L + .048):
        b.add(tube("BIN HINGE", "alu", [(x - .026, .696, z - .084), (x + .026, .696, z - .084)], .012, 10, node=node))
    count = max(1, round(L / .79))
    for k in range(count):
        x = -L * (k + .5) / count
        b.block("RACK SERVICE PANEL", "shell_grey", (.30, .19, .013), (x, .969, z - .270), .006, 2)
        for q in (-.046, .046):
            y = .969 + q
            for dx in (-.08, .08):
                b.add(revolve("BEZEL", "alu", [(.023, 0), (.033, .005), (.031, .012), (.022, .013)], 24, "z", closed=True).moved(t=(x + dx, y, z - .286)))
            b.add(revolve("READING LAMP", "white_lamp", [(0, 0), (.015, .001), (.024, .005), (.024, .012), (0, .012)], 20, "z").moved(t=(x + .08, y, z - .289)))
            b.add(revolve("AIR NOZZLE", "shell_dark", [(.010, 0), (.017, .001), (.025, .014), (.021, .024), (.010, .025)], 20, "z", closed=True).moved(t=(x - .08, y, z - .294)))
            b.rail("AIR OUTLET", "black", [(x - .08, y, z - .289), (x - .08, y, z - .275)], .011, 12)
            b.block("LIGHT SWITCH", "shell_dark", (.034, .032, .009), (x, y, z - .279), .004, 2)
            b.block("SWITCH MARK", "screen_white", (.014, .003, .002), (x, y, z - .284), .001, 1)
    swing(b, v)
    return b.done()
