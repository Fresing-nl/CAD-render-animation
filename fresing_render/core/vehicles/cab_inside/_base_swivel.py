"""Short inward turn on a ball race. Rear wall and belt set the stop."""
from ..kit import Door, tube, rbox


def draw(v, ps, doors, z, hand):
    for y in (-.15, .15):
        ps.extend([rbox("SWIVEL RAIL", "chassis", (.4, .062, .026), (.135, y, .013), .005),
                   rbox("SWIVEL SLIDE", "steel", (.34, .042, .021), (.135, y, .036), .004, 1, "runner")])
    doors["runner"] = Door((.135, 0, .026), "slide", (-.028, 0, 0))
    doors["lift"] = Door((.135, 0, z-.06), "z", -hand*10, "runner")
    for low, high, radius, mat, node in ((.046, .058, .205, "black", "runner"), (.058, z-.085, .126, v.frame, "runner"),
                                         (z-.085, z-.062, .2175, "black", "runner"), (z-.062, z-.055, .201, "steel", "runner"),
                                         (z-.055, z-.030, .2175, v.frame, "lift")):
        ps.append(tube("SWIVEL RACE", mat, [(.135, 0, low), (.135, 0, high)], radius, 48, node))
