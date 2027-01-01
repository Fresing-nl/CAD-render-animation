from ._fascia import dashboard
from .driver_controls import box, disc


def build(v, m):
    m.parts[:] = [p for p in m.parts if p.name != "CLUSTER SHOULDER"]
    for side in (-1, 1):
        y = 206*side+v.driver_y*1000
        m.parts.append(box("CASSETTE FLANGE", v.finish, (5, y, 3), (36, 16, 68), 4))
        for z in (-19, 25):
            m.parts.append(disc("CASSETTE SCREW", "steel", (-14, y, z), 4, 3, n=6))
    for i in range(5):
        y = -(300+i*120)*v.hand
        m.parts.append(box("REMOVABLE TILE", v.finish, (-3, y, -23), (13, 116, 37), 4, 2))
        m.parts.append(box("TILE REVEAL", "dark", (-10, y, -20), (2, 95, 4), 1))


MODULE = dashboard("modular_dash", "Flat modular", build)
