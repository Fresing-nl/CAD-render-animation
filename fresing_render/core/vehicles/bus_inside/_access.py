"""Full, manual low-floor entry. Drawn facing the left kerb, reflected by the bus."""
from ..kit import Door
from ._make import Bench, rbox, tube
from ._full import swing


def ramp(v):
    b = Bench(v)
    y, z = 1.178, v.floor_z + .017
    node = "access_ramp"
    b.doors[node] = Door((0, y, z), "x", -190)
    b.block("SILL PLATE", "alu", (.96, .064, .010), (0, y, z - .012), .003, 1)
    b.rail("RAMP PIN", "steel", [(-.45, y, z), (.45, y, z)], .007, 12)
    for s in (-1, 1):
        b.block("PIN BLOCK", "steel", (.036, .037, .025), (s * .434, y, z), .003, 1)
        b.block("RAMP STOP", "rubber", (.04, .047, .007), (s * .36, y - .96, z - .0135), .002, 1)
        b.add(tube("RAMP KNUCKLE", "alu", [(s * .21, y, z), (s * .402, y, z)], .013, 12, node=node))
        b.add(rbox("RAMP EDGE", "rail_yellow", (.043, 1.004, .022), (s * .388, y - .511, z), .005, 2, node=node))
    b.add(rbox("RAMP", "alu", (.736, 1.004, .020), (0, y - .511, z), .003, 2, node=node))
    for s in (-1, 1):
        b.add(rbox("TREAD", "platform", (.718, .941, .002), (0, y - .49, z + s * .011), .0008, 1, node=node))
        b.add(rbox("LIFT RECESS", "black", (.12, .036, .002), (0, y - .985, z + s * .011), .001, 1, node=node))
        b.add(tube("RAMP LATCH", "steel", [(-.048, y - .985, z + s * .012), (.048, y - .985, z + s * .012)], .004, 8, node=node))
        for k in range(16):
            b.add(rbox("GRIP", "rubber", (.692, .007, .002), (0, y - .05 - k * .058, z + s * .012), 0, 0, node=node))
    swing(b, v)
    return b.done()


def folding(b, x, z):
    b.doors["tip_seat"] = Door((x, 1.135, z + .46), "x", 86)
    b.out[-2].node = "tip_seat"
    b.rail("TIP PIN", "steel", [(x - .225, 1.135, z + .46), (x + .225, 1.135, z + .46)], .010, 10)
    for s in (-1, 1):
        b.block("TIP STOP", "alu", (.031, .105, .078), (x + .212 * s, 1.168, z + .45), .008, 1)
        b.block("TIP BRACKET", "steel", (.043, .032, .42), (x + .174 * s, 1.21, z + .374), .005, 1)
    b.block("TIP DETENT", "black", (.046, .044, .049), (x, 1.144, z + .443), .004, 1)
    b.add(rbox("TIP SHELL", "shell_dark", (.387, .013, .303), (x, 1.151, z + .62), .006, 2, node="tip_seat"))
    swing(b, b.v)
