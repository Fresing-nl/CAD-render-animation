"""Full detail · Dinette with pedestal."""
from ..kit import Model, rbox, tube
from ._table import top
from ._furniture import fitting


def make(v):
    out = top(v, .379, 0, .74, .70, .63, .032)
    for z in (v.tunnel_high+.018, .724):
        out.append(tube("BAYONET SOCKET", "black", [(.37, 0, z+s*.016) for s in (-1, 1)], .101, 28))
    out.append(tube("REMOVABLE LEG", "cab_brushed", [(.37, 0, z) for z in (v.tunnel_high+.028, .71)], .042, 24))
    for s in (-1, 1):
        y = .64*s
        out.append(rbox("BENCH BOX", v.material, (.6, .48, .304), (.38, y, .164), .012, 2))
        out.append(rbox("BENCH SEAT", "cab_smooth", (.61, .5, .127), (.38, y, .379), .039, 3))
        out.append(rbox("BENCH BACK", "cab_smooth", (.61, .082, .513), (.38, s*.927, .59), .032, 3))
    return Model(out)


MODULE = fitting("table_dinette", "Dinette with pedestal", "in_table", make, "cab_walnut_lacquered")
