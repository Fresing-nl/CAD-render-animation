from ._fascia import brow, dashboard
from .driver_controls import box, cluster


def build(v, m):
    brow(v, m, 520, max(24, cluster(v.dash)[1]+84))
    m.parts.append(box("DISPLAY PLINTH", "black", (-10, 100*v.hand, -66), (24, 330, 200), 10, 3))
    m.parts.append(box("DISPLAY LIP", v.finish, (-24, 100*v.hand, 24), (10, 324, 8), 3, 2))


MODULE = dashboard("split_dash", "Split digital brow", build, "piano")
