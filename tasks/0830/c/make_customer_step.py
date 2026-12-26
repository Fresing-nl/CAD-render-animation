"""Task 0830c: the "customer's" STEP for the user test – invented, made only of this repository's own test parts:
make_test_lay's workboat line (hull, carousel, two tensioners, rollers, stern chute; the lesson's variant that passes its
own bend check) and, on starboard, a small hoist: a winch, a sheave at the deck, a sheave in a portal and a load.

    ~/venv/bin/python tasks/0830/c/make_customer_step.py "<out>.step"

mm, Z up, x to the bow, deck z 2500. No wire and no cable is drawn: the testers draw both."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
from fresing_render.demo_model import geom as G  # noqa: E402
import make_test_lay as L  # noqa: E402
import make_test_paths as W  # noqa: E402
import make_test_tracks as TT  # noqa: E402

Y, DECK = 3700.0, 2500.0
DRUM, FAIR, HEAD = (12500.0, 3200.0), (6500.0, 3050.0), (3500.0, 6800.0)
R = 250.0                                              # the wire's middle on both sheaves (wire about 24)
LOAD_X = HEAD[0] - R                                   # the wire hangs down aft of the head sheave


def yaxis(x, z):                                       # local z = +Y
    return G.Frame((x, Y, z), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))


def model():
    root = L.model(lesson=True)
    root.name = "WORKBOAT"
    winch = G.Asm("HOIST WINCH.ASM")
    winch.add(G.Part("WINCH DRUM", W.winch_drum(), L.STEEL))
    winch.add(G.Part("WIRE ON DRUM", W.wire_on_drum(), L.GREY))
    foot = G.fuse(*(G.cut(G.box(-120.0, s * 290.0 - 40.0, DECK - DRUM[1], 240.0, 80.0, 800.0),
                          G.cyl(40.5, 200.0, (0.0, s * 290.0 - 100.0, 0.0), (0.0, 1.0, 0.0))) for s in (1.0, -1.0)),
                  G.box(-400.0, -450.0, DECK - DRUM[1], 800.0, 900.0, 40.0))
    winch.add(G.Part("WINCH FRAME", foot, L.BLUE))
    root.add(winch, G.T(DRUM[0], Y, DRUM[1]))
    sheave = G.Part("SHEAVE", G.sheave(R, 13.0, hub_r=70.0, bore_r=30.5), L.STEEL)
    root.add(sheave, yaxis(*FAIR))
    root.add(G.Part("SHEAVE PIN A", G.cyl(30.0, 300.0, (0.0, 0.0, -150.0)), L.STEEL), yaxis(*FAIR))
    block = G.fuse(*(G.cut(G.box(FAIR[0] - 100.0, Y + s * 110.0 - 25.0, DECK, 200.0, 50.0, FAIR[1] + 100.0 - DECK),
                           G.cyl(30.5, 400.0, (FAIR[0], Y - 200.0, FAIR[1]), (0.0, 1.0, 0.0))) for s in (1.0, -1.0)),
                   G.box(FAIR[0] - 200.0, Y - 200.0, DECK, 400.0, 400.0, 30.0))
    root.add(G.Part("DECK SHEAVE BLOCK", block, L.BLUE))
    root.add(sheave, yaxis(*HEAD))
    root.add(G.Part("SHEAVE PIN B", G.cyl(30.0, 1840.0, (0.0, 0.0, -920.0)), L.STEEL), yaxis(*HEAD))
    posts = [G.box(HEAD[0] - 125.0, Y + s * 800.0 - 125.0, DECK, 250.0, 250.0, 4700.0) for s in (1.0, -1.0)]
    top = G.box(HEAD[0] - 125.0, Y - 925.0, 7200.0, 250.0, 1850.0, 250.0)
    portal = G.cut(G.fuse(*posts, top), G.cyl(30.5, 2200.0, (HEAD[0], Y - 1100.0, HEAD[1]), (0.0, 1.0, 0.0)))
    root.add(G.Part("PORTAL", portal, L.YELLOW))
    load = G.fuse(G.box(LOAD_X - 600.0, Y - 500.0, DECK + 1.0, 1200.0, 1000.0, 900.0),
                  G.box(LOAD_X - 60.0, Y - 60.0, DECK + 800.0, 120.0, 120.0, 300.0))
    root.add(G.Part("PUMP UNIT", load, L.YELLOW))
    return root


root = model()
TT.write_step(root, sys.argv[1])
print(sys.argv[1], G.count_parts(root), "parts", round(os.path.getsize(sys.argv[1]) / 1e6, 2), "MB")
