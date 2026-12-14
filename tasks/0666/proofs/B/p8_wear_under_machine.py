"""0666 B – 0621e's wear map (core/floor_wear.wear_map) does not know where the machine stands. Place the machine puts
it in the middle of the biggest room (maker_workshop.room_middle); the 0622d tour stop / PC check do exactly that. How
worn is the floor there? Plain Python (no Blender).

    ~/venv/bin/python tasks/0666/proofs/B/p8_wear_under_machine.py
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))
from fresing_render.core import workshop as W, floor_wear as FW

ws = W.example()
rooms = W.layout(ws)
big = max(rooms, key=lambda r: r.area)
xs, ys = [p[0] for p in big.outline], [p[1] for p in big.outline]
mx, my = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2         # = maker_workshop.room_middle
wm = FW.wear_map(ws)
h, w = wm.px.shape[:2]
gx = wm.x0 + (np.arange(w) + 0.5) * wm.cell
gy = wm.y0 + (np.arange(h) + 0.5) * wm.cell
X, Y = np.meshgrid(gx, gy)
inside = FW._inside(big.outline, X, Y)
for half in (1.0, 2.0, 3.0):                       # a machine 2 x 2 m … 6 x 6 m round the middle
    box = (abs(X - mx) <= half) & (abs(Y - my) <= half)
    t = wm.px[..., 0][box]
    across = wm.px[..., 3][box]
    tyres = ((across - 0.5) * 2 * FW.ACROSS)
    print(f"machine {2*half:.0f} x {2*half:.0f} m at the room's middle ({mx:.1f}, {my:.1f}): traffic mean {t.mean():.2f} "
          f"max {t.max():.2f}; cells on a truck lane (|across| < 1.5 m): {np.mean(np.abs(tyres) < 1.5):.0%}")
print(f"the room's floor as a whole: traffic mean {wm.px[..., 0][inside].mean():.2f}; "
      f"share of cells with traffic > 0.5: {np.mean(wm.px[..., 0][inside] > 0.5):.0%}")
