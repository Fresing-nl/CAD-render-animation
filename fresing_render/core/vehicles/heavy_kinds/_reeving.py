"""Portal hoist. Two parallel 2:1 purchases on a common lower pin at each corner."""
import numpy as np

from ._steel import GREY, STEEL, sheave, tube

# block_of_sheaves uses 24 mm cheek plates, then shares the remaining width.
PITCH = (.20-2*.024-.01)/2
OFFSETS = (-PITCH/2, PITCH/2)
# Pitch radius at the centre of a 24 mm rope seated between the groove flanks.
LOWER = .186
UPPER = .149
WIRE = .012


def falls(reeve):
    rx, ry = reeve
    return [(x+sign*LOWER, y+offset) for x in (-rx, rx) for y in (-ry, ry)
            for offset in OFFSETS for sign in (-1, 1)]


def wrap(b, x, y, z):
    for offset in OFFSETS:
        b.add(tube("ROPE RETURN", STEEL, [(x+LOWER*np.cos(a), y+offset, z-LOWER*np.sin(a))
                   for a in np.linspace(0, np.pi, 25)], WIRE, 8, caps=False))


def head(b, x, y, z, end, drum_x, drum_y):
    """Fixed socket on the inboard fall. The outer fall turns over the top wheel towards the drum."""
    centre = x+end*(LOWER-UPPER)
    level = z+.44
    anchor = x-end*LOWER
    b.block("ANCHOR BEAM", GREY, (.36, .20, .09), (x-end*.096, y, z-.20))
    for sign in (-1, 1):
        b.block("FAIRLEAD CHEEK", GREY, (.114, .021, .52), (centre, y+sign*.089, z+.21))
    b.add(tube("FAIRLEAD PIN", STEEL, [(centre, y+t, level) for t in (-.11, .11)], .026, 16))
    for offset in OFFSETS:
        yy = y+offset
        b.add(tube("ROPE SOCKET", STEEL, [(anchor, yy, z+h) for h in (-.46, -.24)], .027, 12))
        b.add(sheave(.158, .058, 32).moved(t=(centre, yy, level)))
        lead = [(x+end*LOWER, yy, z-.46)]
        lead.extend((centre+end*UPPER*np.cos(a), yy, level+UPPER*np.sin(a)) for a in np.linspace(0, np.pi/2, 13))
        lead.append((drum_x+end*.46+offset, drum_y+np.sign(y)*.28, z+.62))
        b.add(tube("DRUM LEAD", STEEL, lead, WIRE, 8, caps=False))
