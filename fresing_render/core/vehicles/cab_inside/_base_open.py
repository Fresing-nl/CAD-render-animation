"""Rigid pedestal with through access beneath the slides."""
from ..kit import rbox


def draw(v, ps, doors, z, hand):
    for s in (-1, 1):
        for x in (-.039, .309):
            ps.append(rbox("PEDESTAL LEG", v.frame, (.042, .038, z-.036),
                           (x, .172*s, (z-.012)/2), .005, 2))
        ps.append(rbox("PEDESTAL RAIL", v.frame, (.39, .046, .016), (.135, .172*s, .008), .003, 1))
        ps.append(rbox("PEDESTAL TIE", "steel", (.030, .36, .035), (.135+s*.174, 0, .068), .004, 1))
