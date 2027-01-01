"""Plinth with a real storage opening and sliding shutter."""
from ..kit import Door, rbox


def draw(v, ps, doors, z, hand):
    for s in (-1, 1):
        ps.append(rbox("PLINTH SIDE", v.frame, (.46, .014, z-.03), (.135, s*.218, (z-.03)/2), .005, 2))
    ps.extend([rbox("PLINTH BACK", v.frame, (.012, .426, z-.03), (-.089, 0, (z-.03)/2), .004, 2),
               rbox("PLINTH FLOOR", "black", (.45, .426, .014), (.135, 0, .007), .004),
               rbox("PLINTH FRONT", v.frame, (.012, .222, z-.03), (.355, hand*.102, (z-.03)/2), .004)])
    doors["shutter"] = Door((.367, 0, .115), "slide", (0, .193*hand, 0))
    ps.extend([rbox("PLINTH SHUTTER", v.frame, (.011, .211, z-.042), (.367, -hand*.104, (z-.03)/2), .005, 2, "shutter"),
               rbox("SHUTTER PULL", "black", (.022, .084, .023), (.380, -hand*.104, .135), .007, 2, "shutter")])
