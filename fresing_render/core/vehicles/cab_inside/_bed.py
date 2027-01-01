"""Panels in metres from the rear bow. Spare width at the centre belongs
to the aisle, never to the two seat backs.
"""
import numpy as np
from ..kit import rbox, rect, tube
from ..looks.cab_materials import Choice
from ._sewn import panel


def pad(out, v, y, width, length, top, node="body", back=.030, base=0.):
    bedding(out, v, y, width, length, top, node, back)
    x = back+length/2
    out.append(rbox("BED DECK", "grey", (length, width, .022), (x, y, base+.011), .008, 2, node))
    out.append(rbox("MATTRESS", v.material, (length-.005, width-.004, top-base-.022),
                    (x, y, (top+base+.022)/2), .023, 4, node))
    ring = rect(back+.004, y-width/2+.004, back+length-.004, y+width/2-.004, .028, 6)
    out.append(tube("TICKING WELT", "rail_linen", [(a, b, top-.022) for a, b in ring],
                    .002, 7, node, closed=True))

    def face(u, w):
        return np.stack((back+.035+u, y-width/2+.036+w, u*0+top+.004), -1)
    out.extend(panel("TICKING", Choice(v.material, "double", stitch=7), (length-.07, width-.072), face,
                     node=node, depth=.008, repeat=(.39, .36)))


def catch(out, x, y, node="body"):
    out.append(rbox("BERTH CATCH", "black", (.013, .106, .036), (x, y, .021), .005, 2, node))
    out.append(rbox("RELEASE", "alu", (.009, .076, .019), (x+.008, y, .022), .004, 2, node))


def bedding(out, v, y, width, length, top, node, back):
    """Dress each moving deck separately. Local y runs from foot to head."""
    if length < .30:
        return  # the narrow slide-out leaves pass under the main cover
    from math import pi, sin, sqrt
    from .. import kit

    def cloth(name, mat, x, a, dx, dy, thick, z):
        # Flatten the filling into the binding, retaining a raised centre.
        # Small uneven folds fan away from the turned edge of the blanket.
        def point(i, j, side):
            u, w = i/20, j/32
            envelope = sqrt(max(0., sin(pi*u)*sin(pi*w)))
            rise = .48 + .52*envelope
            if name == "PILLOW":
                rise = .08 + .92*envelope
            if name == "BLANKET":
                rise += .18*sin(22*u+5*w)*w + .28*(w>.90)
            return (x+dx*u, v.hand*(a+dy*w), z+side*thick*rise)

        vertices, faces, _ = kit.box_cage(21, 33, 2, point)
        triangles = kit.tris(faces)
        if v.hand < 0:
            triangles = triangles[:, ::-1]
        out.append(kit.part(name, mat, vertices, triangles, 42, node))
        edge = [(i,0) for i in range(20)] + [(20,j) for j in range(32)]
        edge += [(i,32) for i in range(20,0,-1)] + [(0,j) for j in range(32,0,-1)]
        out.append(tube(name+" SEAM", "rail_linen", [point(i,j,1) for i,j in edge], .0016, 6, node, closed=True))

    x, dx = back+.026, length-.052
    a, b = y*v.hand-width/2+.022, y*v.hand+width/2-.022
    z = top+.005
    if v.sheet != "none":
        cloth("SHEET", v.sheet, x, a, dx, b-a, .004, z)
        z += .004
    # A divided or reclining head section carries its own pillow.
    if v.pillow != "none" and b > .72:
        cloth("PILLOW", v.pillow, x+.065, b-.399, dx-.13, .373, .084, z)
    if v.blanket != "none" and a < .35:
        cloth("BLANKET", v.blanket, x+.013, a+.018, dx-.026, min(.42,b)-a-.038, .034, z)
