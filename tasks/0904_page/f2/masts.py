"""Task 0904f2: the pictures of the masts. ``~/venv/bin/python masts.py <group> …`` (``GROUPS``; no name = all)."""

import sys

from shots import *  # noqa: F401,F403


def nl():
    sc, o = put(double("NL", long=900), W.Wire(age="SLIGHT"))
    f = gate(o)
    p, a, n = axes(f)
    foot = p + n * f.posts[-1]
    look(sc, foot + n * 1.45 - a * 1.7 + Z * 0.35, foot + Z * -0.28, 30)
    snap(sc, "nl_foot")
    snap(sc, "nl_foot_grey", grey=True)
    look(sc, foot + n * 1.9 - a * 0.9 + Z * 1.6, foot + Z * 1.35, 35)
    snap(sc, "nl_signs")
    look(sc, p - a * 3.0 + n * 0.2 + Z * 5.7, p + n * 1.6 + Z * 6.7, 30)
    snap(sc, "nl_beam")
    look(sc, p - a * 20 - n * 5.6 + Z * 1.7, p + n * 1.4 + Z * 4.3, 28)
    snap(sc, "nl_20m")


def de():
    sc, o = put(double("DE", long=900), W.Wire())
    f = gate(o)
    p, a, n = axes(f)
    h = f.holds[0]
    foot = p + n * f.posts[h.post]
    s = 1 if f.posts[h.post] > 0 else -1
    look(sc, foot - n * s * 1.9 - a * 1.5 + Z * 0.75, foot + Z * 0.1, 26)
    snap(sc, "de_foot")
    look(sc, foot - n * s * 1.0 - a * 2.4 + Z * 5.6, foot - n * s * 1.0 + Z * 6.5, 26)
    snap(sc, "de_arm")
    look(sc, p - a * 20 - n * 5.6 + Z * 1.7, p + n * 1.0 + Z * 4.3, 28)
    snap(sc, "de_20m")


def ends():
    sc, o = put(double("NL", long=1700), W.Wire())
    f, e = next((f, e) for f in o.frames for e in f.ends if abs(f.p[0]) < 800)
    post = Vector(o.post_at(f, e[0]))
    c, a, n = Vector(e[3]), Vector(f.a), Vector(f.n)
    out = n * (1 if (post - Vector(f.p)) @ n > 0 else -1)
    look(sc, post + out * 3.6 + c * 2.6 + Z * 2.6, post + c * 0.5 + Z * 2.4, 22)
    snap(sc, "weights")
    look(sc, post + out * 2.4 + c * 2.0 + Z * 6.4, post + c * 0.7 + Z * 6.5, 28)
    snap(sc, "wheel")
    g = next(i for i, name in enumerate(BS.PARTS) if name == "switch")
    print("switches", g)


def switch():
    from fresing_render.core import rail_wire_parts as WP
    sc, o = put(double("DE", long=1700), W.Wire())
    q = WP.overhead(o)[0].arrays()
    at = q["at"][q["kind"] == WP.KIND["switch"]]
    i = min(range(len(at)), key=lambda i: abs(at[i][0]))
    s = Vector(at[i])
    out = Vector((0, 1 if s.y > 2 else -1, 0))
    look(sc, s + out * 2.3 + Vector((1.7, 0, 0.3)), s + Z * -0.1, 30)
    snap(sc, "switch_top")
    look(sc, Vector((s.x + 1.9, s.y + out.y * 1.4, 1.2)), Vector((s.x, s.y, 0.75)), 30)
    snap(sc, "switch_low")


def old():
    sc, o = put(double("NL", long=700, type=""), W.Wire(kind="nl_old", age="WORN"))
    f = gate(o)
    p, a, n = axes(f)
    foot = p + n * f.posts[-1]
    look(sc, foot + n * 1.7 - a * 1.9 + Z * 0.8, foot + Z * 0.2, 28)
    snap(sc, "old_foot")
    look(sc, p + n * (f.posts[-1] + 1.6) - a * 3.0 + Z * 6.0, p + n * (f.posts[-1] + 0.9) + Z * 6.9, 28)
    snap(sc, "old_beam")


def tram():
    net = N.Net("NL", (N.Track("t1", ((-150, 0), (150, 0)), use="tram"), N.Track("t2", (), beside=("t1", 3.0), use="tram")))
    sc, o = put(net, W.Wire(kind="tram_arm"), low=-0.02)
    f = gate(o)
    p, a, n = axes(f)
    foot = p + n * f.posts[0]
    s = 1 if f.posts[0] > 0 else -1
    look(sc, foot - n * s * 1.9 - a * 1.6 + Z * 1.3, foot + Z * 0.9, 30)
    snap(sc, "tram_foot")


GROUPS = dict(nl=nl, de=de, ends=ends, switch=switch, old=old, tram=tram)
from fresing_render.core import rail_beside_shapes as BS  # noqa: E402

if __name__ == "__main__":
    for g in sys.argv[1:] or GROUPS:
        GROUPS[g]()
