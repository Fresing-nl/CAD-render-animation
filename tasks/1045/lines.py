"""One station approach in ten countries. Pass country codes on the command line."""
from pathlib import Path
import sys
import time

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parent / "0904_page/f2"))
from scene import N, W, RB, fresh, look, rails, shoot
from fresing_render.blender import rail_side
from fresing_render.core import rail_side as S


def picture(country):
    start = time.monotonic()
    sc = fresh()
    net = N.Net(country, (N.Track("t1", ((-80, 0), (115, 0)), use="main"),))
    rails.put(sc, net)
    # Show an electrified US approach too.
    RB.put(sc, W.Wire(kind="us_main" if country == "US" else ""))
    hand = S.ST.signal(country).side
    side = S.Side(longs=(S.Long("p", "platform", "t1", 85, 151, 1, wide=5, ends=("wall", "wall")),
                         S.Long("w", "wall_local", "t1", 91, 145, -1)),
                  own=(("signal", "t1", 78, -hand, 1), ("speed", "t1", 74 if country == "JP" else 82, hand, 1), ("house", "t1", 84, -1, 1)))
    b = rail_side.put(sc, side)
    print(country, b.problems, flush=True)
    assert not b.problems
    look(sc, (-14, -4.5, 3.9), (9., 0, 1.75), 29 if country == "US" else 33)
    shoot(sc, OUT / f"{country}.jpg", 920, 510, 5)
    print(country, time.monotonic()-start, flush=True)


if __name__ == "__main__":
    for code in sys.argv[1:]:
        picture(code)
