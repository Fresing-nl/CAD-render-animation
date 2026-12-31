"""Test model of task 0851e: an invented hoist without its wire – the cable tests draw it by clicking. A winch, a sheave
between two cheeks at the deck, a sheave high in a portal (a pin through both, as the CAD of such a frame has it) and a
load under it. From study 0830c's "customer's" file (tasks/0830/c/make_customer_step.py).

    ~/venv/bin/python tools/make_test_hoist.py        # writes tests/data/test_hoist.step

mm, Z up; the wire runs in the plane y = 0. Each part one solid."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
from fresing_render.demo_model import geom as G  # noqa: E402
import make_test_lay as L  # noqa: E402
import make_test_paths as W  # noqa: E402
import make_test_tracks as TT  # noqa: E402

OUT = os.path.join(ROOT, "tests", "data", "test_hoist.step")
DRUM, FAIR, HEAD = (9000.0, 700.0), (3000.0, 550.0), (0.0, 4300.0)        # (x, z) of the three axes
R = 250.0                                              # the wire's middle on both sheaves
LOAD_X = HEAD[0] - R                                   # the wire hangs down behind the head sheave


def yaxis(x, z):                                       # local z = +Y
    return G.Frame((x, 0.0, z), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))


def model():
    root = G.Asm("HOIST TEST")
    winch = G.Asm("HOIST WINCH.ASM")
    winch.add(G.Part("WINCH DRUM", W.winch_drum(), L.STEEL))
    winch.add(G.Part("WIRE ON DRUM", W.wire_on_drum(), L.GREY))
    winch.add(G.Part("WINCH FRAME", G.fuse(
        *(G.cut(G.box(-120.0, s * 290.0 - 40.0, -DRUM[1], 240.0, 80.0, 800.0),
                G.cyl(40.5, 200.0, (0.0, s * 290.0 - 100.0, 0.0), (0.0, 1.0, 0.0))) for s in (1.0, -1.0)),
        G.box(-400.0, -450.0, -DRUM[1], 800.0, 900.0, 40.0)), L.BLUE))
    root.add(winch, G.T(DRUM[0], 0.0, DRUM[1]))
    sheave = G.Part("SHEAVE", G.sheave(R, 13.0, hub_r=70.0, bore_r=30.5), L.STEEL)
    root.add(sheave, yaxis(*FAIR))
    root.add(G.Part("SHEAVE PIN A", G.cyl(30.0, 300.0, (0.0, 0.0, -150.0)), L.STEEL), yaxis(*FAIR))
    root.add(G.Part("DECK SHEAVE BLOCK", G.fuse(
        *(G.cut(G.box(FAIR[0] - 100.0, s * 110.0 - 25.0, 0.0, 200.0, 50.0, FAIR[1] + 100.0),
                G.cyl(30.5, 400.0, (FAIR[0], -200.0, FAIR[1]), (0.0, 1.0, 0.0))) for s in (1.0, -1.0)),
        G.box(FAIR[0] - 200.0, -200.0, 0.0, 400.0, 400.0, 30.0)), L.BLUE))
    root.add(sheave, yaxis(*HEAD))
    root.add(G.Part("SHEAVE PIN B", G.cyl(30.0, 1840.0, (0.0, 0.0, -920.0)), L.STEEL), yaxis(*HEAD))
    posts = [G.box(HEAD[0] - 125.0, s * 800.0 - 125.0, 0.0, 250.0, 250.0, 4700.0) for s in (1.0, -1.0)]
    top = G.box(HEAD[0] - 125.0, -925.0, 4700.0, 250.0, 1850.0, 250.0)
    root.add(G.Part("PORTAL", G.cut(G.fuse(*posts, top),
                                    G.cyl(30.5, 2200.0, (HEAD[0], -1100.0, HEAD[1]), (0.0, 1.0, 0.0))), L.YELLOW))
    root.add(G.Part("PUMP UNIT", G.fuse(G.box(LOAD_X - 600.0, -500.0, 1.0, 1200.0, 1000.0, 900.0),
                                        G.box(LOAD_X - 60.0, -60.0, 800.0, 120.0, 120.0, 300.0)), L.YELLOW))
    return root


if __name__ == "__main__":
    asm = model()
    TT.write_step(asm, OUT)
    print(OUT, G.count_parts(asm), "parts", round(os.path.getsize(OUT) / 1e3), "kB")
