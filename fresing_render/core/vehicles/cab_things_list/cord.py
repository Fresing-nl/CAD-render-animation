"""34. A tied charging cord, stowed with both plugs visible."""
import numpy as np

from . import Thing


def draw(d):
    t = np.linspace(0, 8*np.pi, 89)
    path = [(10, 64, 5), (0, 54, 4)]
    path.extend(zip(34*np.cos(t+np.pi/2), 34*np.sin(t+np.pi/2), 4+4.4*t/(2*np.pi)))
    path.extend([(-17, 42, 11), (-20, 54, 6), (-20, 64, 6)])
    d.pipe("CHARGE CORD", "black", path, 1.94, 6)
    for x, w, z in ((10, 15, 5), (-20, 10, 6)):
        d.box("STRAIN RELIEF", d.tint, (w, 15, 7), (x, 69, z), 2)
        d.box("CONNECTOR", "steel", (w-2, 10, 4), (x, 81, z), .8)
        d.box("CONTACTS", "dark", (w-3, 1, 2), (x, 86, z), .4)
    d.box("CABLE TIE", "grey", (13, 7, 24), (0, -34, 13), 3)


THING = Thing("Charging cord", "dash centre console bunk", (81, 178, 28), draw)
