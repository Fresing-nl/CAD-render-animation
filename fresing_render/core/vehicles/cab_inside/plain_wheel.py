"""Steering wheel and fixed column of the Full cab. Only the boss, spokes and rim turn."""
import math

import numpy as np

from .. import kit
from ..cab_room import loft
from .driver_controls import box, disc, families, legend, mm, rod, tilt


def rim(style, trim):
    # The grip swells above the spokes. A separate seam sits on the inner radius.
    def ring(r, x, a):
        return np.stack((0*a+x, r*np.cos(a), r*np.sin(a)), axis=-1)

    a = np.arange(96)*math.tau/96
    thickness = 16+4*np.exp(-((np.sin(a)-.31)/.15)**2)
    ps = [rod("STEERING RIM", "black", ring(202, 0, a), thickness, 16, closed=True)]
    for sign in (-1, 1):
        for b in (-.39, .45):
            k = b if sign == 1 else math.pi-b
            ps.append(rod("GRIP JOINT", "bezel", ring(202, 0, np.array([k-.007, k+.007])), 17.8, 16))
    if style != "work":
        ps.append(rod("GRIP SEAM", "dark", ring(203-thickness, -5, a), 1.6, 6, closed=True))
        stitches = []
        for k, r in zip(a, 203-thickness):
            stitches.append(rod("RIM STITCH", "headliner" if style == "comfort" else "reflex_amber",
                                ring(r-1, [-3, -7], np.array([k-.014, k+.014])), .8, 5))
        ps.append(kit.join(stitches))
    if style == "show":
        ps.append(rod("CROWN INLAY", trim, ring(202, -3, np.linspace(.81, math.pi-.81, 36)), 16.4, 16))
        ps.append(rod("CENTRE INDEX", "reflex_amber", ring(202, -3, np.array([1.54, 1.60])), 17, 16))
    return ps


def wheel(style, trim, R, doors):
    ps = rim(style, trim)

    def press(node, at, travel):
        doors[node] = kit.Door(tuple(R @ mm(at)), "slide", tuple(R[:, 0]*travel*.001), "steer")

    edge = {"work": "grey", "comfort": "rim", "show": "chrome"}[style]
    ps.append(disc("STEERING BOSS", "dark", (13, 0, 0), 54, 43, n=40))
    for side in (-1, 1):
        # Taper the spoke into the grip. Thumb keys stay level in the straight-ahead pose.
        rings = [mm([(x, y*side, z) for x, z in ((-15, h), (6, h+1), (12, h-6), (14, -h), (-10, -h), (-15, -h+6))])
                 for y, h in ((55, 41), (123, 35), (160, 32), (198, 20))]
        ps.append(kit.true_sides(loft("WHEEL SPOKE", "black", rings)))
        ps.append(rod("SPOKE EDGE", edge, [(-15, side*75, -36), (-15, side*155, -29), (-14, side*185, -20), (-7, side*197, -15)], 4))
        ps.append(rod("LOWER SPOKE", trim, [(5, side*46, -36), (7, side*64, -108), (3, side*102, -167)], [27, 16, 12], 12))
        ps.append(rod("SPOKE INLAY", edge, [(-11, side*51, -53), (-5, side*65, -108), (-5, side*102, -167)], 4))
        y = 124*side
        ps.append(box("THUMB PAD", trim, (-16, y, 1), (9, 78, 54), 4, 2))
        bank = "wheel_left" if side > 0 else "wheel_right"
        if style != "work":
            roller = bank+"_roller"
            doors[roller] = kit.Door(tuple(R @ mm((-22, y, 10))), "y", 30, "steer")
            ps.append(rod("THUMB ROLLER", "bezel", [(-22, y-15, 10), (-22, y+15, 10)], 8, 14, roller))
            for k in range(-3, 4):
                ps.append(rod("ROLLER RIB", "rim", [(-22, y+4*k-1, 10), (-22, y+4*k, 10)], 8.4, node=roller))
        keys = ("-", "+", "M") if side > 0 else ("1", "2", "3")
        for i, label in enumerate(keys):
            q = y-23*(i-1)
            node = f"{bank}_{i+1}"
            press(node, (-22, q, -12), 1.5)
            ps.append(box("THUMB KEY", "bezel", (-22, q, -12), (6, 20, 17), 2, node=node))
            ps.append(legend("KEY MARK", (-25, q, -12), label, 8, node=node))
    # Shoulder of the horn pad is broader than its lower edge.
    press("wheel_horn", (-22, 0, -17), 2)
    for name, mat, x, w, h, depth in (("HORN WELT", edge, -12, 101, 68, 38), ("HORN PAD", "black", -22, 97, 64, 49)):
        ps.append(kit.rbox(name, mat, mm((depth, w*2, h*2)), mm((x, 0, -17)), .024, 4,
                           node="wheel_horn" if name == "HORN PAD" else "body",
                           taper=lambda p: p * np.column_stack((np.ones(len(p)), .88+p[:, 2]*2.95, np.ones(len(p))))))
    ps.append(box("HORN RECESS", "black", (-47, 0, -6), (5, 69, 34), 2, 2, "wheel_horn"))
    for i in range(-1, 2):
        ps.append(rod("WING EMBLEM", edge, [(-50, -24, 4+7*i), (-50, 0, -6+7*i), (-50, 24, 4+7*i)], 1.8, 8, "wheel_horn"))
    return ps


def make(v, style):
    R = tilt(v.lean)
    doors = {}
    ps = [p.moved(R, node="steer" if p.node == "body" else p.node) for p in wheel(style, v.finish, R, doors)]
    # Universal joint under the stalk switch. The second tube meets the
    # mounting plate below the cluster, also in a shallow bonnet dashboard.
    gap, top, _ = np.array(v.dash)*1000
    start = R[:, 0]*94
    end = np.array([gap+12, 0, top-177 if top > 0 else top-154])
    ps.extend([disc("STEERING SHAFT", "steel", (63, 0, 0), 17, 66).moved(R),
               disc("COLUMN SHROUD", "black", (68, 0, 0), 47, 59, n=32).moved(R),
               disc("SHROUD SEAM", "grey", (73, 0, 0), 47.6, 2, n=32).moved(R),
               rod("COLUMN KNUCKLE", "chassis", [start+[0, -37, 0], start+[0, 37, 0]], 26),
               rod("COLUMN SLEEVE", "black", [start, end], [32, 26], 20)])
    for i in range(5):
        ps.append(rod("COLUMN GAITER", "interior", [end+(start-end)*t for t in (.05*i+.04, .05*i+.078)], 26 if top > 0 else 30, 18))
    return kit.Model(ps, doors=doors, steer=((0., 0., 0.), tuple(-R[:, 0])))


MODULES = tuple(families("wheel", make, ("lean", "dash"), original="plain_wheel"))
