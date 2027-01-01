"""Full detail · Folding desk."""
from ..kit import Door, Model, tube
from ._table import brackets, top
from ._furniture import fitting


def make(v):
    y = -.571*v.hand
    out = brackets(y, .58, .24)
    out.append(tube("PIANO HINGE", "alu", [(.049, y+s*.289, .24) for s in (-1, 1)], .012, 16))
    out += top(v, -.136, y, .248, .58, .365, .026, "leaf")
    return Model(out, doors={"leaf": Door((.049, y, .24), "y", -53)})


MODULE = fitting("table_fold", "Folding desk", "in_table", make, "cab_maple")
