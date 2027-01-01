"""Full detail · Centre bridge."""
from ..kit import Model
from ._table import brackets, top
from ._furniture import fitting


def make(v):
    y = -.19*v.hand
    return Model(brackets(y, .49, .07)+top(v, -.033, y, .07, .49, .29, .019))


MODULE = fitting("table_bridge", "Centre bridge", "in_table", make, "cab_oak")
