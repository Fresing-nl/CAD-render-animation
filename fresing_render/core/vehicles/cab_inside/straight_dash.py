from ._fascia import dashboard
from .driver_controls import box, disc


def build(v, m):
    m.parts[:] = [p for p in m.parts if p.name not in ("CLUSTER SHOULDER", "DASH TOP PAD", "DASH PIPING")]
    for a, b in ((-v.wide*500+8, v.driver_y*1000-206), (v.driver_y*1000+206, v.wide*500-8)):
        m.parts.append(box("FOLDED STEEL EDGE", v.finish, (4, (a+b)/2, -23), (14, b-a, 46), 3))
        m.parts.append(box("STEEL TOP", v.finish, (34, (a+b)/2, -4), (60, b-a, 7), 2))
        for k in range(int((b-a)/110)):
            m.parts.append(disc("PANEL RIVET", "steel", (-4, a+45+k*110, -22), 4, 3, n=12))


MODULE = dashboard("straight_dash", "Straight steel", build, "brushed")
