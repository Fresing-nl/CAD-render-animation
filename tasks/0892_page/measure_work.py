"""Task 0892b: the steel work boat measured against the maker's drawing (real numbers read from it by hand, 83.77 pixels a metre). Lengths from the after
edge of her stern fender, heights over the water, metres. Writes b/measured_work.json.

    ~/venv/bin/python tasks/0892_page/measure_work.py"""
import json
import math
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import bpy  # noqa: E402,F401
import numpy as np  # noqa: E402
from mathutils import Vector as Vec  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from fresing_render.core import boats as C  # noqa: E402
from fresing_render.core.boats import bake  # noqa: E402
m = bake.model(C.new("small", design="work_boat_2"), "close")
F0 = -8.38


def tree(*names, no=()):
    V, T, n = [], [], 0
    for p in m.parts:
        if (not names or p.name.startswith(names)) and not (no and p.name.startswith(no)):
            V.append(p.V)
            T.append(np.asarray(p.T) + n)
            n += len(p.V)
    return BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(T).tolist())


def ray(t, o, d):
    return t.ray_cast(Vec(o), Vec(d))[0]


def X(f): return f + F0
def down(t, f, y): return ray(t, (X(f), y, 30), (0, 0, -1)).z                                         # noqa: E302,E704
def up(t, f, y): return ray(t, (X(f), y, -30), (0, 0, 1)).z                                           # noqa: E302,E704
def side(t, f, z): return ray(t, (X(f), 30, z), (0, -1, 0)).y                                         # noqa: E302,E704
def fwd(t, y, z): return ray(t, (60, y, z), (-1, 0, 0)).x - F0                                        # noqa: E302,E704
def aft(t, y, z): return ray(t, (-60, y, z), (1, 0, 0)).x - F0                                        # noqa: E302,E704
def V_(n, keep=lambda v: v[:, 0] > -99):                                                              # noqa: E302
    v = np.concatenate([p.V for p in m.parts if p.name == n or p.name.startswith(n + " ")])
    return v[keep(v)]


hull, bul, stem, house, roof = tree("HULL"), tree("BULWARK HULL", "BULWARK OCHRE"), tree("STEM"), tree("HOUSE"), tree("TOP PLATE")
glass = tree("PANE", "WINDOW")
rows, G, D = [], [], []


def row(g, n, real, ours, lim=.05, unit="m"):
    rows.append((g, n, real, round(float(ours), 3), lim, unit))


g = "From the side"
row(g, "Working deck over the water", .58, down(hull, 7.7, 0))
for f, z in ((11, .82), (13, 1.09), (15, 1.34)):
    row(g, f"Deck over the water, {f:g} m from the stern", z, down(hull, f, -.25 if f > 14 else 1.9))
cap = tree("BULWARK CAP")
for f, z in ((5, 1.45), (9.5, 1.74), (12, 2.03), (15, 2.42)):
    row(g, f"Bulwark's upper edge, {f:g} m from the stern", z, max(h.z for y in np.linspace(.8, 2.7, 400) for h in [ray(cap, (X(f), y, 30), (0, 0, -1))] if h))
row(g, "Bulwark's upper edge at the stern, in the middle", 1.35, max(h.z for x in np.linspace(.5, .9, 200) for h in [ray(cap, (X(x), 0, 30), (0, 0, -1))] if h))
row(g, "Notch for the after lines: its lower edge", .95, max(h.z for y in np.linspace(2.0, 2.6, 300) for h in [ray(cap, (X(1.92), y, 30), (0, 0, -1))] if h))
for f, z in ((5, .58), (10, .73), (14, 1.22)):
    row(g, f"Rubber round her: upper edge, {f:g} m from the stern", z, max(h.z for y in np.linspace(1.9, 3, 200) for h in [ray(tree("FENDER"), (X(f), y, 30), (0, 0, -1))] if h))
row(g, "Stem at the water", 15.60, fwd(hull, .002, .01))
row(g, "Bow fender's front", 16.76, V_("BOW FENDER")[:, 0].max() - F0)
row(g, "Bow fender's upper edge", 2.47, V_("BOW FENDER")[:, 2].max())
row(g, "Bow fender's lower edge", -.60, V_("BOW FENDER")[:, 2].min())
row(g, "Stern of the hull, .4 m over the water", .21, aft(hull, .4, .22) - .04)
row(g, "Keel, 4 m from the stern", -1.32, up(hull, 4, 0))
row(g, "Keel, 7.5 m from the stern", -1.96, up(hull, 7.5, 0))
row(g, "Keel, 13 m from the stern", -1.955, up(hull, 13, 0))
row(g, "House's front wall, 2 m over the water", 13.05, fwd(house, .2, 2.0))
row(g, "House's after wall, 1 m over the water", 8.06, aft(house, 1.35, 1.0))
row(g, "House's after wall at the windows", 8.33 + .13 * (3.58 - 3.2) / 1.18, aft(house, 1.38, 3.2))
row(g, "Roof's front edge", 13.25, V_("TOP PLATE")[:, 0].max() - F0)
row(g, "Roof's after edge", 8.33, V_("TOP PLATE")[:, 0].min() - F0)
row(g, "Roof's highest line at the front", 3.98, V_("TOP PLATE")[:, 2].max())
row(g, "Roof's highest line at the back", 3.80, down(roof, 8.44, .9))
row(g, "Rail on the roof: upper edge, front end", 4.95, V_("RAIL GRIP", lambda v: v[:, 0] > X(11.7))[:, 2].max())
row(g, "Compass column's upper edge", 5.45, V_("COMPASS")[:, 2].max(), .06)
row(g, "Top of the mast", 8.20, V_("MAST POLE")[:, 2].max())
row(g, "Mast from the stern", 8.95, (V_("MAST POLE")[:, 0].max() + V_("MAST POLE")[:, 0].min()) / 2 - F0)
row(g, "Lowest yard over the water", 5.86, V_("MAST YARD", lambda v: (np.abs(v[:, 1]) > .8) & (v[:, 2] < 6.4))[:, 2].mean())
row(g, "Highest yard over the water", 7.85, V_("MAST YARD", lambda v: (np.abs(v[:, 1]) > .8) & (v[:, 2] > 7.4))[:, 2].mean())
v = V_("TOWING POST")
row(g, "Towing posts: middle from the stern", 6.93, (v[:, 0].max() + v[:, 0].min()) / 2 - F0)
row(g, "Towing posts: upper edge", 1.77, v[:, 2].max())
row(g, "Bar over the after hatches: upper edge", 1.42, V_("TOWING BAR")[:, 2].max())
row(g, "Hatches aft: upper edge", 1.17, V_("HATCH LID", lambda v: (v[:, 0] < X(5)) & (np.abs(v[:, 1]) < .5))[:, 2].max())
row(g, "Forward mooring posts: upper edge", 2.55, V_("POST", lambda v: v[:, 0] > X(12))[:, 2].max())
g = "From above"
row(g, "Greatest breadth over the rubber, half", 2.97, V_("FENDER")[:, 1].max())
for f, y in ((4, 2.65), (8, 2.725), (13, 2.18), (14, 1.76)):
    row(g, f"Half her breadth at the water, {f:g} m from the stern", y, side(hull, f, .01))
for f, y in ((7, 2.58), (9.5, 2.61), (12, 2.46), (14, 2.00), (15, 1.49)):
    row(g, f"Bulwark's foot, {f:g} m from the stern", y, side(bul, f, {7: .60, 9.5: .69, 12: .97, 14: 1.23, 15: 1.35}[f]) - .0)
for f, y in ((5, 2.38), (9.5, 2.47), (12, 2.25), (14, 1.77), (15, 1.15)):
    c = V_("BULWARK CAP", lambda v: (np.abs(v[:, 0] - X(f)) < .2) & (v[:, 1] > .3))                    # noqa: B023
    k = np.polyfit(c[:, 0] - X(f), c[:, 1], 1)
    row(g, f"Bulwark's upper edge, {f:g} m from the stern", y, k[1])
row(g, "Bow fender, half its breadth", .21, V_("BOW FENDER")[:, 1].max())
row(g, "Half the house at its foot", 1.65, side(house, 9.0, .75), .06)
row(g, "Half the roof at the eaves", 1.475, V_("TOP PLATE")[:, 1].max())


def g_(n, real, ours, lim, unit="m"):
    G.append((n, real, round(float(ours), 3), lim, unit))


# every window's own frame, told apart
F_ = []
for p in m.parts:
    if p.name == "WINDOW FRAME":
        same = np.unique(np.round(p.V, 4), axis=0, return_inverse=True)[1].ravel()                      # points at one place count as one
        lab, T = np.arange(same.max() + 1), same[p.T]
        for _ in range(80):
            for a, b in ((0, 1), (1, 2), (2, 0)):
                q = np.minimum(lab[T[:, a]], lab[T[:, b]])
                np.minimum.at(lab, T[:, a], q)
                np.minimum.at(lab, T[:, b], q)
        F_ += [p.V[lab[same] == k] for k in np.unique(lab)]
F_ = [q for q in F_ if q[:, 2].min() > 2.3 and q[:, 2].max() < 3.56]
# (a frame that is made of several rings is one window: rings whose middles lie within 6 cm)
_all, F_ = F_, []
for q in _all:
    k = next((i for i, w in enumerate(F_) if np.linalg.norm((w.min(0) + w.max(0) - q.min(0) - q.max(0)) / 2) < .06), None)
    if k is None:
        F_.append(q)
    else:
        F_[k] = np.concatenate([F_[k], q])
S = sorted([q for q in F_ if q[:, 1].mean() > 1.2 and np.ptp(q[:, 1]) < .4], key=lambda q: q[:, 0].mean())
c = [q for q in F_ if .5 < q[:, 1].mean() < 1.3 and q[:, 0].mean() > X(12)][0]
fr = [q for q in F_ if abs(q[:, 1].mean()) < .1 and q[:, 0].mean() > X(12)][0]


def edge(q, last):
    """(f at the lower, f at the upper edge of the frame) of its after or its front end: the longest upright line of its outline, drawn on to its corners."""
    P = sorted({(round(a, 4), round(b, 4)) for a, b in q[:, [0, 2]].tolist()})

    def half(P):
        out = []
        for p in P:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 1e-6:
                out.pop()
            out.append(p)
        return out[:-1]
    H_ = half(P) + half(P[::-1])
    mid = (P[0][0] + P[-1][0]) / 2
    a, b = max(((H_[k], H_[(k + 1) % len(H_)]) for k in range(len(H_)) if ((H_[k][0] + H_[(k + 1) % len(H_)][0]) / 2 > mid) == last), key=lambda e: abs(e[0][1] - e[1][1]))
    k = (b[0] - a[0]) / (b[1] - a[1])
    return a[0] + (q[:, 2].min() - a[1]) * k - F0, a[0] + (q[:, 2].max() - a[1]) * k - F0


g_("Windows: lower edge over the water", 2.50, S[0][:, 2].min(), .03)
g_("Windows: upper edge over the water", 3.47, S[0][:, 2].max(), .03)
g_("Side windows: number on a side", 2, len(S), 0, "")
for n, q, last, (lo, hi) in (("After side window: after end", S[0], False, (9.12, 9.03)), ("After side window: front end", S[0], True, (10.52, 10.52)), ("Front side window: after end", S[1], False, (10.63, 10.63)), ("Front side window: front end", S[1], True, (11.97, 12.20))):
    a, b = edge(q, last)
    g_(n + ", lower corner, from the stern", lo, a, .03)
    g_(n + ", upper corner, from the stern", hi, b, .03)
f1, f2 = fwd(house, .60, 2.45), fwd(house, .60, 3.53)
g_("Front windows: lean forward", 13.8, math.degrees(math.atan2(f2 - f1, 1.08)), 2, "°")
g_("Front window: half its breadth", .52, fr[:, 1].max(), .03)
g_("Corner window: its after end at the upper edge, from the stern", 12.42, c[c[:, 2] > 3.40][:, 0].min() - F0, .06)
g_("Corner window: its front end at the upper edge, from the stern", 13.13, c[c[:, 2] > 3.40][:, 0].max() - F0, .06)


def d_(n, real, ours):
    D.append((n, real, round(float(ours) * 1000)))


d_("Bow fender in front of the steel behind it, at the water", 260, fwd(tree("BOW FENDER"), 0, .05) - fwd(tree("STEM"), .19, .05))
d_("Rubber out of the hull's side", 220, V_("FENDER", lambda v: np.abs(v[:, 0] - X(8)) < 2)[:, 1].max() - side(hull, 8, .53))
d_("Bulwark's foot within the deck's edge", 170, side(hull, 8, .55) - side(bul, 8, .75))
d_("Bulwark leans in over its height", 130, side(bul, 8, .75) - side(bul, 8, 1.38))
d_("Door behind the house's after edge", 800, aft(tree("DOOR LEAF"), .49, 2.2) - 8.10)
fr_, gl = side(tree("WINDOW FRAME"), 9.115, 2.95), side(tree("PANE"), 9.8, 2.95)
d_("Glass behind its frame", None, fr_ - gl)
json.dump(dict(out=rows, glass=G, depth=D), open(os.path.join(HERE, "b", "measured_work.json"), "w"), indent=0)
for r in rows:
    print(f"{r[0]:14}{r[1]:56}{r[2]:8}{r[3]:8} {round((r[3] - r[2]) * 1000):6} mm", "" if abs(r[3] - r[2]) <= r[4] + 1e-9 else "<<<")
for r in G:
    print(f"{r[0]:66}{r[1]:8}{r[2]:8}", "" if abs(r[2] - r[1]) <= r[3] + 1e-9 else "<<<")
for r in D:
    print(r)
