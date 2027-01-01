"""Full detail · Scalloped fringe."""
from ._curtain import pelmet
from ._furniture import fitting


def make(v):
    return pelmet(v, True)


MODULE = fitting("curtain_scallop", "Scalloped fringe", "in_curtains", make, "cab_velour")
