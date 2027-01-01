"""Headers face the seats. Rear cupboards face the windscreen."""
from ..kit import rbox


def case(v, x, y, z, depth, width, high, sign=1):
    out = []
    mid = x+sign*depth/2
    for s in (-1, 1):
        out += [rbox("SHELF", v.material, (depth, width, .016), (mid, y, z+high/2+s*(high/2-.008)), .004, 2),
                rbox("GABLE", "trim", (depth, .014, high-.032),
                     (mid, y+s*(width-.014)/2, z+high/2), .003, 1)]
    out.append(rbox("CUPBOARD BACK", "interior", (.009, width-.028, high-.032),
                    (x+sign*.005, y, z+high/2), .002, 1))
    return out


def handle(out, x, y, z, node, sign=1):
    out.append(rbox("FINGER RECESS", "black", (.006, .112, .039), (x, y, z), .003, 2, node))
    out.append(rbox("FINGER GRIP", "alu", (.009, .091, .009), (x+sign*.005, y, z+.01), .003, 2, node))
