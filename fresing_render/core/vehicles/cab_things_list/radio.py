"""CB radio and hand microphone."""
from math import cos, pi, sin

from . import Thing


def draw(d):
    d.box("RADIO HOUSING", "black", (102, 153, 64), (-6, -32, 33), 7)
    d.box("FASCIA", "bezel", (7, 148, 58), (-57, -32, 33), 3)
    d.box("CHANNEL DISPLAY", "cab_ocean", (3, 60, 21), (-60, -39, 41))
    for i in range(9):
        d.box("SIGNAL BAR", "cab_honey", (1, 3, 4+i), (-62, -64+6*i, 36+i/2), 0)
    for y in (-87, 22):
        d.pipe("TUNING KNOB", "cab_nickel", [(-60, y, 35), (-62, y, 35)], 14, 16)
        d.pipe("DIAL GRIP", d.tint, [(-60, y, 35), (-62, y, 35)], 11, 16)
    d.box("MICROPHONE CLIP", "steel", (45, 32, 61), (5, 52, 31), 4)
    d.box("MICROPHONE", "bezel", (36, 44, 74), (-27, 73, 52), 12, 3)
    for j in range(6):
        d.box("MICROPHONE SLOT", "dark", (1, 24, 2), (-45, 73, 45+j*5), 0)
    d.pipe("COILED CORD", "rubber", [(-39, 36, 15)]+[(-40+5*cos(t*.6), 39+t*.32, 10+5*sin(t*.6)) for t in range(100)]+[(-28, 73, 19)], 1.3, 6)
    d.lamp("cab_signal", [q for q in d.parts if q.name == "SIGNAL BAR"])


THING = Thing("CB radio and hand microphone", "dash console", (125, 234, 96), draw, powered=True)
