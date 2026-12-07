import sys, random, string, itertools
sys.path.insert(0, "/home/user/CAD-render-animation")
from fresing_render.core import units as U
P = U.METRIC_CHOICE
print("5 ton  ->", U.read("5 ton", "mass", choice=P), "kg")
print("5 tons ->", U.read("5 tons", "mass", choice=P), "kg")
print("5 t    ->", U.read("5 t", "mass", choice=P), "kg")
for t in ["1/", ".", "--5", "5 mm mm", "2 ft 3", "1e3", "½", "5,", ",5", "5.", "+", "- 5", "5 -", "1 1/0", "0/0", "1 2/3 m", "3'", "2' 3\"", "5 kn", "°", "45°", "5 m/s2", "1 000 000", "12 5", "5 ' 3", "1,5 m", "１２"]:
    for kind in ("size", "mass", "speed", "angle"):
        try:
            v = U.read(t, kind, choice=P)
        except U.ReadError as e:
            v = "ReadError: " + str(e)[:50]
        except Exception as e:
            v = f"CRASH {type(e).__name__}: {e}"
        if "CRASH" in str(v): print(repr(t), kind, v)
random.seed(1)
alpha = "0123456789 .,/-+'\"mkftinlbs°″′"
crash = {}
for _ in range(200000):
    t = "".join(random.choice(alpha) for _ in range(random.randint(1, 8)))
    for kind in ("size", "distance", "mass"):
        try: U.read(t, kind, choice=P)
        except U.ReadError: pass
        except Exception as e: crash.setdefault(type(e).__name__ + ": " + str(e)[:60], (t, kind))
print("fuzz crashes:", crash)
