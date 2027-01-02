"""Task 0904f2: the pictures of what stands beside a track. ``~/venv/bin/python things.py <group> …`` (no name = all)."""

import os
import sys

from shots import *  # noqa: F401,F403,I001 - it finds the app
from fresing_render.blender import rail_side as SB
from fresing_render.core import rail_side as SD


def both(net, wire, side, **kw):
    """Tracks with their overhead line (None = without one) and what stands beside them."""
    sc = fresh(**kw)
    rails.put(sc, net)
    if wire is not None:
        RB.put(sc, wire)
    b = SB.put(sc, side)
    print({k: sum(q.kind == k for q in b.things) for k in dict.fromkeys(q.kind for q in b.things)}, b.problems, {k: round(v, 2) for k, v in RB.TIMES.items()}, flush=True)
    return sc, RB.overhead(sc), b


def thing(b, kind, x=0.0, more=lambda q: True):
    return min((q for q in b.things if q.kind == kind and more(q)), key=lambda q: abs(q.at[0] - x))


def platform():
    net = double("NL", long=900)
    sc, o, b = both(net, W.Wire(age="SLIGHT"), SD.Side(longs=(SD.Long("p1", "platform", "t2", 320, 500, 1), SD.Long("p2", "platform", "t1", 320, 500, -1))))
    s = b.strips[0]
    x = 0.0
    look(sc, (x - 14, 8.4, 2.5), (x + 25, 6.6, 1.6), 24)
    snap(sc, "platform")
    snap(sc, "platform_grey", grey=True)
    look(sc, (x + 4, 7.6, 2.35), (x + 9, 5.6, 0.75), 28)
    snap(sc, "platform_edge")
    look(sc, (-46, 0.0, 2.8), (10, 3.0, 1.0), 28)
    snap(sc, "platform_track")
    look(sc, (-16, 24.0, 6.0), (4, 7.0, 1.0), 28)
    snap(sc, "platform_back")


def signals():
    for c in ("NL", "DE"):
        sc, o, b = both(double(c, long=900), W.Wire(), SD.Side(), low=-0.75)
        q = thing(b, "signal")
        p, a, l = Vector(q.at), Vector(q.ahead), Vector(q.left)
        look(sc, p - a * 9 + l * 2.0 + Z * 2.0, p + Z * 2.6, 32)
        snap(sc, f"signal_{c}")
        look(sc, p - a * 1.9 + l * 0.7 + Z * 4.4, p + Z * 4.1, 30)
        snap(sc, f"signal_near_{c}")


def small():
    sc, o, b = both(double("NL", long=900), W.Wire(), SD.Side())
    q = thing(b, "cabinet")
    p, l = Vector(q.at), Vector(q.left) * (1 if q.off > 0 else -1)
    look(sc, p + l * 3.0 + Vector(q.ahead) * 1.6 + Z * 1.2, p + Z * 0.0, 30)
    snap(sc, "cabinet")
    q = thing(b, "balise")
    p = Vector(q.at)
    look(sc, p + Vector((-2.2, 1.0, 1.3)), p + Vector((0.8, 0, -0.1)), 32)
    snap(sc, "balise")
    q = thing(b, "km")
    p, l = Vector(q.at), Vector(q.left) * (-1 if q.off > 0 else 1)
    look(sc, p + l * 2.4 + Vector(q.ahead) * 1.2 + Z * 1.0, p + Z * 0.0, 30)
    snap(sc, "km")
    q = thing(b, "speed", -300)
    p, a, l = Vector(q.at), Vector(q.ahead), Vector(q.left)
    look(sc, p - a * 3.4 + l * 1.0 + Z * 1.5, p + Z * 0.9, 32)
    snap(sc, "speed")


def fences():
    kinds = ("fence_mesh", "fence_pales", "fence_wood", "fence_rail", "wall_concrete", "wall_metal", "wall_glass", "wall_wood", "wall_stone")
    net = N.Net("NL", (N.Track("t1", ((-200, 0), (200, 0)), use="main"),))
    longs = tuple(SD.Long(f"f{i}", k, "t1", 60 + 30 * i, 86 + 30 * i, 1) for i, k in enumerate(kinds))
    sc, o, b = both(net, None, SD.Side(by_itself=False, longs=longs))
    for i, k in enumerate(kinds):
        x = -200 + 73 + 30 * i
        off = b.strips[i].long.off or b.strips[i].kind.off
        look(sc, (x - 4.5, off - 5.0, 1.0), (x, off, 0.45), 30)
        snap(sc, k, small=True)


def changes():
    """One signal at three moments of a film, and the platform without colour."""
    sc, o, b = both(double("NL", long=900), W.Wire(), SD.Side(), low=-0.75)
    i = next(i for i, q in enumerate(b.things) if q.kind == "signal")
    b = SB.set_signal(sc, i, ((1, "stop"), (40, "caution"), (80, "go")))
    q = b.things[i]
    p, a, l = Vector(q.at), Vector(q.ahead), Vector(q.left)
    look(sc, p - a * 5.5 + l * 1.2 + Z * 3.2, p + Z * 4.3, 40)
    for n, f in (("stop", 10), ("caution", 50), ("go", 90)):
        sc.frame_set(f)
        snap(sc, f"changes_{n}", small=True)


def yard():
    """A station with sidings from above: where everything went by itself."""
    from fresing_render.core import rail_make as RM
    net, *_ = RM.yard(double("NL", long=900), "t1", 420.0, 3, 260.0, "right", use="side", both=False)
    sc, o, b = both(net, W.Wire(), SD.Side(longs=(SD.Long("p", "platform", "t2", 330, 520, 1),)))
    look(sc, (52, -30, 26), (100, -1, 0), 30)
    snap(sc, "yard")
    look(sc, (66, -30, 5), (95, -8, 0.5), 30)
    snap(sc, "yard_low")
    q = thing(b, "low_signal")
    p, a, l = Vector(q.at), Vector(q.ahead), Vector(q.left)
    look(sc, p - a * 2.2 + l * 0.7 + Z * 0.7, p + Z * 0.0, 32)
    snap(sc, "low_signal")
    q = thing(b, "end_board")
    p, a, l = Vector(q.at), Vector(q.ahead), Vector(q.left)
    look(sc, p - a * 6 + l * 1.5 + Z * 1.6, p + Z * 0.7, 32)
    snap(sc, "end_board")
    if any(q.kind == "house" for q in b.things):
        q = thing(b, "house")
        p, l = Vector(q.at), Vector(q.left) * (-1 if q.off > 0 else 1)
        look(sc, p + l * 5.5 + Vector((-4, 0, 1.6)), p + Z * 0.6, 30)
        snap(sc, "house")


def land():
    """The other countries' signals."""
    for c in os.environ.get("LAND", "BE FR GB US").split():
        sc, o, b = both(double(c, long=900), W.Wire(kind="us_main") if c == "US" else W.Wire(), SD.Side(), low=-0.75)
        q = thing(b, "signal")
        p, a, l = Vector(q.at), Vector(q.ahead), Vector(q.left)
        far, high = (13, 3.4) if c == "US" else (9, 2.6)          # (the American one is taller: two heads)
        look(sc, p - a * far + l * 2.0 + Z * 2.0, p + Z * high, 32)
        snap(sc, f"signal_{c}", small=True)


def island():
    """Between two tracks, in a bend; and a tram stop."""
    net = N.Net("NL", (N.Track("t1", ((-400, 0), (0, 0), (420, 60)), use="main"), N.Track("t2", (), beside=("t1", 11.0), use="main")))
    sc, o, b = both(net, W.Wire(age="SLIGHT"), SD.Side(longs=(SD.Long("i", "platform", "t1", 300, 470, 1),)))
    look(sc, (-70, 5.5, 3.6), (-20, 6.4, 1.2), 26)
    snap(sc, "island")


def tram():
    net = N.Net("NL", (N.Track("t1", ((-150, 0), (150, 0)), use="tram"), N.Track("t2", (), beside=("t1", 3.0), use="tram")))
    sc, o, b = both(net, W.Wire(kind="tram_arm"), SD.Side(longs=(SD.Long("a", "platform", "t1", 130, 175, -1), SD.Long("b", "platform", "t2", 130, 175, 1))), low=-0.02)
    look(sc, (-28, -5.6, 2.2), (4, -1.0, 0.6), 26)
    snap(sc, "tram_stop")


def stone():
    net = N.Net("NL", (N.Track("t1", ((-200, 0), (200, 0)), use="main"),))
    sc, o, b = both(net, None, SD.Side(by_itself=False, longs=(SD.Long("w", "wall_stone", "t1", 100, 300, 1),)))
    look(sc, (-5, 0.4, 0.9), (-1, 5.5, 0.5), 28)
    snap(sc, "wall_stone", small=True)


GROUPS = {k: v for k, v in globals().items() if k in ("platform", "signals", "small", "fences", "yard", "changes", "land", "stone", "island", "tram")}
if __name__ == "__main__":
    for g in sys.argv[1:] or GROUPS:
        GROUPS[g]()
