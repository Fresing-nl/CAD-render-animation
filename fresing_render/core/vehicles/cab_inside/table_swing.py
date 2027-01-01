"""Full detail · Swing-arm tray."""
from ..kit import Door, Model, tube
from ._table import brackets, top
from ._furniture import fitting


def make(v):
    y = -.565*v.hand
    out = brackets(y, .17, .245)
    out.append(tube("SWIVEL BOSS", "black", [(.06, y, z) for z in (.225, .27)], .052, 20))
    out.append(tube("SWIVEL ARM", "alu", [(.06, y, .266), (-.31, y, .266)], .021, 16, "arm"))
    out += top(v, -.31, y, .287, .48, .36, .024, "arm")
    return Model(out, doors={"arm": Door((.06, y, .266), "z", -31*v.hand)})


MODULE = fitting("table_swing", "Swing-arm tray", "in_table", make, "cab_piano")
