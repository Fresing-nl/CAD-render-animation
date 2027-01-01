import numpy as np
from ..looks.cab_materials import Choice
from . import _sewn
from ._door_card import card, switches


def build(ps, v):
    def face(u, t):
        return np.stack((u-.215, -.022-.003*np.sin(np.pi*t/.25), t-.127), -1)
    ps.extend(_sewn.panel("DOOR INSERT", Choice(v.material, v.sewing, stitch=7), (.43, .25),
                          face, depth=.025, repeat=(.12, .15)))
    switches(ps, 84)


MODULE = card("padded_card", "Padded insert", build, soft=True)
