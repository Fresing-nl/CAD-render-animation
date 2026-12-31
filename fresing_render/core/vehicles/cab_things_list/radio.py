"""CB radio and hand microphone."""
from math import cos, pi, sin

from . import Thing
from ._draw import screw, print_on


def draw(d):
    d.box("RADIO HOUSING", "black", (102, 153, 64), (-6, -32, 33), 7)
    d.box("FASCIA", "bezel", (7, 148, 58), (-57, -32, 33), 3)
    d.box("CHANNEL DISPLAY", "cab_ocean", (3, 60, 21), (-60, -39, 41))
    for i in range(9):
        d.box("SIGNAL BAR", "cab_honey", (1, 3, 2+i*.64), (-61.8, -64+6*i, 33+i*.32), 0)
    for y in (-87, 22):
        d.pipe("TUNING KNOB", "cab_nickel", [(-60, y, 35), (-60.8, y, 35)], 14, 16)
        d.pipe("DIAL GRIP", d.tint, [(-60, y, 35), (-61.8, y, 35)], 11, 16)
    d.box("MICROPHONE CLIP", "steel", (45, 32, 61), (5, 52, 31), 4)
    d.box("MICROPHONE", "bezel", (36, 44, 74), (-27, 73, 52), 12, 3)
    for j in range(6):
        d.box("MICROPHONE SLOT", "dark", (1, 24, 2), (-45, 73, 45+j*5), 0)
    d.pipe("COILED CORD", "rubber", [(-39, 36, 15)]+[(-40+5*cos(t*.6), 39+t*.32, 10+5*sin(t*.6)) for t in range(100)]+[(-28, 73, 19)], 1.3, 6)
    d.lamp("cab_signal", [q for q in d.parts if q.name == "SIGNAL BAR"])
    for y in (-87, 22):
        d.pipe("INDEX", "sign_white", [(-61.75, y, 42), (-61.75, y, 45)], .42)
        for k in range(9):
            a = pi*k/10
            d.pipe("DIAL TICK", "paper", [(-60.6, y+r*cos(a), 35+r*sin(a)) for r in (16,18)], .42, 4)
    d.box("PTT KEY", "case_red", (16, 5, 28), (-27, 95, 55), 2)
    d.box("MIC CONNECTOR", "steel", (10, 12, 12), (-49, 37, 15), 2)
    d.pipe("STRAIN RELIEF", "black", [(-39,36,15),(-49,37,15)], 3.8)
    d.box("MIC GRIP", "grey", (1.2, 23, 12), (-45, 73, 33), .5)
    print_on(d, "CH 19", "sign_white", (-61.6, -38, 46), 42, 9)
    # The edges beside the knobs pick up more dirt than the protected fascia.
    for y in (-87, 22):
        d.pipe("RUBBED EDGE", "blackpaint", [(-60.5, y+t, 7) for t in (-10, 0, 9)], .42, 6)
    for y in (-99, 34):
        screw(d,(-60.5, y, 11))


THING = Thing("CB radio and hand microphone", "dash console", (125, 234, 96), draw, powered=True)
