"""0668 B+C: every function whose Go there (search window, favourites bar) RUNS its button: panel in F.MENUS."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from fresing_render.core import functions as F
for f in F.FUNCTIONS.values():
    if f.panel in F.MENUS:
        print(f"{f.id:28} {f.button:34} {f.title[:70]}")
