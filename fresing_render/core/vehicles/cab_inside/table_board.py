"""Full detail · Passenger board."""
from ..kit import Model
from ._table import brackets, top
from ._furniture import fitting


def make(v):
    y = -.548*v.hand
    return Model(brackets(y, .72, .19)+top(v, -.032, y, .19, .72, .335, .018, contour=True))


MODULE = fitting("table_board", "Passenger board", "in_table", make, "cab_oak")
