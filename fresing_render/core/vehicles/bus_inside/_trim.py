"""Seat support and upholstery common to the two interiors, dimensions in metres."""
import numpy as np

from ..kit import Door, rbox, tube

from .seats import Y


def bearers(b, v, travel):
    bottom = .387 if v.stand < 0 else .340
    if v.stand >= 0:
        b.block("WALL SHOE", "steel", (.18, .035, .120), (-.4, v.half - .051, .32), .004, 1)
        for x in (-.511, -.289):
            b.rail("FOOT BOLT", "steel", [(x, .46, .009), (x, .46, .021)], .010, 6)
    for y in Y:
        for side in (-1, 1):
            q = y + side * .139
            top = .366 if travel else .419
            # A wheel box has its own pressed support plate.
            low = min(bottom, top - .015)
            b.block("BEARER", "chassis", (.26, .032, top - low), (-.37, q, (low + top) / 2), .005, 1)
            for x in (-.47, -.27):
                b.rail("PAN BOLT", "steel", [(x, q, low - .008), (x, q, low)], .008, 6)


def piping(b, y, travel):
    """Contrasting thread on the cushion and an original broken chevron on the back."""
    for side in (-1, 1):
        q = y + side * (.157 if travel else .149)
        b.rail("SEAT SEAM", "cover_dots", [(-.183, q, .454), (-.33, q, .45), (-.49, q, .456)], .0018, 5)
    # Follow the shell's rake. The little woven dashes are separate from the plastic shell.
    for k in range(10 if travel else 8):
        z = .579 + k * .037
        x = (-.578 - (z - .6) * .18) if travel else (-.565 - (z - .56) * .19)
        for j in range(-3, 4):
            q = y + .039 * j + .009 * (k % 2)
            sign = 1 if (j + k) % 2 else -1
            mat = ("cover_dots", "wear_blue", "wear_mustard", "wear_blue")[(2 * j + k) % 4]
            b.rail("STITCH", mat, [(x + .004, q - .008, z), (x + .002, q + .008, z + sign * .009)], .0023, 4)
    if not travel:
        for sign in (-1, 1):
            q = y + sign * .148
            b.rail("SEAT SEAM", "cover_dots", [(-.559, q, .562), (-.588, q, .70), (-.623, q, .876)], .002, 6)
        for sign in (-1, 1):
            q = y + sign * .125
            for z in (.59, .87):
                x = -.605 - (z - .6) * .19
                b.rail("SHELL RIVET", "steel", [(x - .018, q, z), (x, q, z)], .007, 8)


def tray(b, y, index):
    """Fold into the space behind this back, stops on the two cheek brackets."""
    node = f"tray_{index}"
    b.doors[node] = Door((-.711, y, .656), "y", -79)
    for s in (-1, 1):
        q = y + s * .158
        b.block("TABLE HINGE", "shell_dark", (.067, .026, .059), (-.691, q, .652), .008, 2)
        b.rail("TABLE PIN", "steel", [(-.711, q - .02, .656), (-.711, q + .02, .656)], .007, 10)
        b.add(tube("TABLE STAY", "alu", [(-.711, q, .656), (-.723, q, .72), (-.735, q, .79)], .008, 8, node=node))
    # Top leans back with the shell in the closed position.
    c, s = np.cos(.19), np.sin(.19)
    R = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
    for name, mat, size, offset in (("TABLE", "shell_grey", (.019, .300, .226), (0, 0, .128)),
                                    ("TABLE LIP", "shell_dark", (.024, .297, .009), (0, 0, .237)),
                                    ("TABLE INLAY", "panel_light", (.003, .26, .181), (-.010, 0, .13))):
        b.add(rbox(name, mat, size, offset, .004, 2, node=node).moved(R, (-.711, y, .656)))
    b.block("TABLE CATCH", "black", (.046, .044, .025), (-.744, y, .899), .006, 2)
    for k in range(11):
        q = y - .137 + k * .0274
        b.rail("POCKET WEB", "black", [(-.662, q, .47), (-.707, q, .572), (-.708, q, .602)], .002, 4)
    for j in range(1, 6):
        x = -.662 - min(.045, j * .011)
        b.rail("POCKET WEB", "black", [(x, y - .137, .47 + j * .022), (x, y + .137, .47 + j * .022)], .002, 4)
    b.rail("NET EDGE", "shell_dark", [(-.663, y - .15, .602), (-.708, y - .14, .602), (-.708, y + .14, .602), (-.663, y + .15, .602)], .006, 6)
