"""Full detail · Slide-out desk."""
from ..kit import Door, Model, rbox
from ._table import brackets, top
from ._furniture import fitting


def make(v):
    y = -.58*v.hand
    out = brackets(y, .46, .225)
    for s in (-1, 1):
        out.append(rbox("DESK RUNNER", "alu", (.34, .028, .023), (-.044, y+s*.175, .236), .005, 2))
    out += top(v, -.044, y, .248, .46, .335, .022, "slide")
    out.append(rbox("LOCK TAB", "grey", (.016, .078, .019), (-.215, y, .249), .006, 2, "slide"))
    return Model(out, doors={"slide": Door((0, y, .248), "slide", (-.221, 0, 0))})


MODULE = fitting("table_slide", "Slide-out desk", "in_table", make, "cab_ash")
