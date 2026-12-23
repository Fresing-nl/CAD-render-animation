"""0804: the foam belt "follows each hull's length and beam" – the same RIB, the ship and a barge turned on the spot by Place: the belt's width beside the hull."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
import test_sea_faults_0804 as T
from fresing_render.core import sea
W_ = sea.hull_foam_width(2.0, 10.0)
def turn(p, d): a = math.radians(d); return np.asarray(p) @ np.array(((math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))))
BARGE = np.array([(-30, -6), (30, -6), (30, 6), (-30, 6)], float)
for n, h in (("RIB 8.4 x 1.8", T.RIB), ("barge 60 x 12", BARGE), ("ship 120 x 27", T.SHIP)):
    print(n, "10 kn, belt at the middle of the side (m):", {d: round(float(np.median(T._reach(turn(h, d), W_))), 2) for d in (0, 15, 30, 45, 60, 90)})
