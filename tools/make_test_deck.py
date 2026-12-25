"""Write the test model of "Slots here…" as a STEP assembly (task 0895c; generic, invented – no real product).

    python tools/make_test_deck.py out.step    TEST.DECK (tests/data/test_deck.step, copy in fresing_render/data/)

mm, Z up, z = 0 = the bottom. A deck pontoon, 60 x 17 m, its deck 3 m up. Every part is one solid.

  PONTOON       the hull with its deck and a low side wall along both sides (one solid: the deck is a face of it)
  HATCH         a hatch cover 9 x 5 m standing on the deck, off the middle
  DECK HOUSE    a house 6 x 9 m at the far end
  RAMP          a ramp at the near end (x = -30 m), from the deck down
"""

from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from fresing_render.demo_model import geom as G  # noqa: E402

BLUE, GREY, WHITE, DARK = (0.10, 0.18, 0.30), (0.42, 0.43, 0.45), (0.86, 0.86, 0.84), (0.16, 0.17, 0.18)
L, W, H = 60000.0, 17000.0, 3000.0


def model() -> G.Asm:
    root = G.Asm("TEST.DECK")
    walls = [G.box(-L / 2, s * (W / 2 - 100) - 100, H - 10, L, 200.0, 1010.0) for s in (-1, 1)]
    root.add(G.Part("PONTOON", G.fuse(G.box(-L / 2, -W / 2, 0.0, L, W, H), *walls), BLUE))
    root.add(G.Part("HATCH", G.box(3000.0, 3200.0, H, 9000.0, 5000.0, 900.0), GREY))
    root.add(G.Part("DECK HOUSE", G.box(L / 2 - 6500.0, -4500.0, H, 6000.0, 9000.0, 5200.0), WHITE))
    root.add(G.Part("RAMP", G.prism([(-L / 2, H), (-L / 2, H - 500.0), (-L / 2 - 14000.0, 900.0), (-L / 2 - 14000.0, 1000.0)], 5000.0, G.T(0.0, 2500.0, 0.0) @ G.Rot((1, 0, 0), 90.0)), DARK))
    return root


if __name__ == "__main__":
    G.write_step(model(), sys.argv[1])
    print(f"wrote {sys.argv[1]}")
