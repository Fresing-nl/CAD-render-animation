"""Write the "whole winch" test model as a STEP assembly (task 0845b; generic, invented – no maker's equipment).

    python tools/make_test_winch.py out.step [split | whole | flat | double]      TEST.HOIST (test_winch.step = split)

A small hoist without a wire route: a winch whose wound wire is a part of its own, a head sheave and a load. The wire is
drawn in the app, from the wound wire over the sheave to the load. mm, Z up; the drum's axis along Y through (WX, *, WZ),
the sheave's through (0, *, HZ).

  split   WINCH.ASM: BARREL, DRUM FLANGE (2x), DRUM SHAFT, FLANGE BOLT (4x), HOIST ROPE (the wound wire), BRAKE DISC (turns,
          but no name or shape proves it: the app asks), DRIVE (a round housing on the axis: asks, not ticked),
          MOTOR 22 KW, BEARING BLOCK, WINCH FRAME (stand still)
  whole   WINCH.ASM: WINCH DRUM (barrel, flanges and shaft in one), WIRE ON DRUM, WINCH FRAME
  flat    split without the sub-assembly
  double  a second drum with a wire of its own on the same shaft
"""

from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from fresing_render.demo_model import geom as G  # noqa: E402

WX, WZ, HZ, R = 3000.0, 800.0, 3500.0, 250.0           # the winch's axle (x, z), the head sheave's (0, z), its radius
OUT, D = 245.0, 20.0                                    # the wound wire's outside, the wire's Ø


def model(kind: str = "split"):
    steel, blue = (0.6, 0.6, 0.62), (0.1, 0.2, 0.5)

    def rod(r, y0, y1):                                 # a round bar along the drum's axis (local z)
        return G.cyl(r, y1 - y0, (0.0, 0.0, y0))
    root = G.Asm("TEST.HOIST")
    root.add(G.Part("DECK", G.box(-1500.0, -1500.0, -300.0, 6000.0, 3000.0, 300.0), blue))
    lies = G.Frame((WX, 0.0, WZ), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    parts = []
    if kind == "whole":
        parts += [("WINCH DRUM", G.fuse(rod(200.0, -300.0, 300.0), rod(400.0, -320.0, -300.0), rod(400.0, 300.0, 320.0),
                                        rod(50.0, -450.0, 450.0))),
                  ("WIRE ON DRUM", G.tube(OUT, 200.0, 600.0, (0.0, 0.0, -300.0)))]
    else:
        parts += [("BARREL", G.tube(200.0, 50.0, 600.0, (0.0, 0.0, -300.0))),
                  ("DRUM FLANGE", G.tube(400.0, 50.0, 20.0, (0.0, 0.0, -320.0))),
                  ("DRUM FLANGE", G.tube(400.0, 50.0, 20.0, (0.0, 0.0, 300.0))),
                  ("DRUM SHAFT", rod(50.0, -450.0, 560.0)),
                  ("HOIST ROPE", G.tube(OUT, 200.0, 600.0, (0.0, 0.0, -300.0)))]
        for a in range(0, 360, 90):
            x, y = 330.0 * math.cos(math.radians(a)), 330.0 * math.sin(math.radians(a))
            parts.append(("FLANGE BOLT", G.cyl(12.0, 40.0, (x, y, 295.0))))
        parts += [("BRAKE DISC", G.tube(300.0, 50.0, 25.0, (0.0, 0.0, 420.0))),        # turns, but who says so
                  ("DRIVE", rod(180.0, 560.0, 1000.0)),                                 # stands, but nobody named it
                  ("MOTOR 22 KW", rod(150.0, 1000.0, 1400.0)),
                  ("BEARING BLOCK", G.cut(G.box(-120.0, -120.0, -430.0, 240.0, 240.0, 80.0),
                                          G.cyl(51.0, 200.0, (0.0, 0.0, -500.0))))]
    parts.append(("WINCH FRAME", G.box(-450.0, WZ - 40.0, -450.0, 900.0, 40.0, 900.0)))
    if kind == "double":                                # a second drum with its own wire on the same shaft
        parts = [p for p in parts if p[0] not in ("DRUM SHAFT", "BRAKE DISC", "DRIVE", "MOTOR 22 KW")]
        parts += [("DRUM SHAFT", rod(50.0, -450.0, 1150.0)), ("BARREL 2", G.tube(200.0, 50.0, 600.0, (0.0, 0.0, 400.0))),
                  ("DRUM FLANGE 2", G.tube(400.0, 50.0, 20.0, (0.0, 0.0, 380.0))),
                  ("DRUM FLANGE 2", G.tube(400.0, 50.0, 20.0, (0.0, 0.0, 1000.0))),
                  ("HOIST ROPE 2", G.tube(OUT, 200.0, 600.0, (0.0, 0.0, 400.0)))]
    if kind == "flat":
        for n, s in parts:
            root.add(G.Part(n, s, steel), lies)
    else:
        w = G.Asm("WINCH.ASM")
        for n, s in parts:
            w.add(G.Part(n, s, steel))
        root.add(w, lies)
    root.add(G.Part("SHEAVE", G.sheave(R, 0.6 * D, hub_r=70.0, bore_r=30.5), steel),
             G.Frame((0.0, 0.0, HZ), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)))
    root.add(G.Part("LOAD", G.box(-R - 300.0, -300.0, 100.0, 600.0, 600.0, 600.0), blue))
    return root


def write(kind: str, path: str) -> None:
    G.write_step(model(kind), path)


if __name__ == "__main__":
    write(sys.argv[2] if len(sys.argv) > 2 else "split", sys.argv[1])
