"""Full detail · Perimeter drapes."""
from ..kit import Model, tube
from ._curtain import pleats
from ._furniture import fitting


def make(v):
    out = pleats(v, .129, .18, min(v.high-.06, 1.25), side=True)
    for s in (-1, 1):
        y = s*min(v.half-.056, 1.042)
        end = min(v.front[-1][1]-.12, 1.10)
        out.append(tube("PERIMETER TRACK", "alu", [(0, y, -.022), (end-.07, y, -.022),
                        (end, y*.91, -.022), (end, 0, -.022)], .01, 10))
    return Model(out)


MODULE = fitting("curtain_pair", "Perimeter drapes", "in_curtains", make, "cab_plush")
