"""Study 0636 prototype: a plain map of a place drawn from the fetched data (matplotlib) – the picture "beside the
render". The map tile servers could not be reached from the study's session, so this is the same data as a map, not an
independent map. Credit on every picture: © OpenStreetMap contributors, Overture Maps Foundation.
"""

from __future__ import annotations

import sys

import numpy as np

import data_in
import fetch_proto as F
import geo

LAND = {"industrial": "#ebdbe8", "commercial": "#f2dad9", "retail": "#ffd6d1", "residential": "#e0dfdf",
        "railway": "#ebdbe8", "grass": "#cdebb0", "meadow": "#cdebb0", "farmland": "#eef0d5", "park": "#c8facc",
        "garden": "#cdebb0", "pitch": "#aae0cb", "forest": "#add19e", "wood": "#add19e", "scrub": "#c8d7ab",
        "heath": "#d6d99f", "bare_rock": "#dcd6cf", "scree": "#e4dfd8", "sand": "#f5e9c6", "beach": "#fff1ba",
        "wetland": "#d5e8d8", "quarry": "#c5c3c3", "construction": "#c7c7b4", "farmyard": "#f5dcba",
        "parking": "#eeeeee", "pier": "#f2efe9", "port": "#ebdbe8", "dock": "#ebdbe8"}
ROAD = {"motorway": ("#e892a2", 3.2), "trunk": ("#f9b29c", 2.8), "primary": ("#fcd6a4", 2.4),
        "secondary": ("#f7fabf", 2.0), "tertiary": ("#ffffff", 1.8), "residential": ("#ffffff", 1.4),
        "unclassified": ("#ffffff", 1.4), "service": ("#ffffff", 0.8), "living_street": ("#ededed", 1.2),
        "pedestrian": ("#dddde8", 1.0), "track": ("#ac8327", 0.5), "footway": ("#fa8072", 0.35),
        "path": ("#fa8072", 0.35), "cycleway": ("#0000ff", 0.3), "steps": ("#fa8072", 0.35),
        "bridleway": ("#008000", 0.3)}


def draw(place: str, cache: str, half: float, out: str, px: int = 1100, frame: float | None = None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection, PolyCollection
    import shapely

    pl = F.PLACES[place]
    loc = geo.Local(pl["lat"], pl["lon"])
    d = data_in.load(place, cache, loc, half, kinds=("building", "segment", "water", "land_use", "land",
                                                      "infrastructure"))
    fig = plt.figure(figsize=(px / 100, px / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-half, half)
    ax.set_ylim(-half, half)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.add_patch(plt.Rectangle((-half, -half), 2 * half, 2 * half, color="#f2efe9", zorder=0))

    def polys(rows, colour, z, edge="none", lw=0.0):
        rings = []
        for r in rows:
            for p in data_in.parts(r["g"]):
                if p.geom_type == "Polygon" and p.area > 1.0:
                    rings.append(np.asarray(p.exterior.coords))
        if rings:
            ax.add_collection(PolyCollection(rings, facecolors=colour, edgecolors=edge, linewidths=lw, zorder=z))

    def lines(rows, colour, lw, z):
        segs = []
        for r in rows:
            for p in data_in.parts(r["g"]):
                if p.geom_type == "LineString":
                    segs.append(np.asarray(p.coords))
        if segs:
            ax.add_collection(LineCollection(segs, colors=colour, linewidths=lw, zorder=z, capstyle="round"))

    for src in ("land_use", "land"):
        by = {}
        for r in d[src]:
            by.setdefault(r.get("class"), []).append(r)
        for cls, rows in by.items():
            if cls in LAND:
                polys(rows, LAND[cls], 1 if src == "land_use" else 2)
    polys([r for r in d["infrastructure"] if r.get("class") == "parking"], LAND["parking"], 2)
    polys(d["water"], "#aad3df", 3)
    lines([r for r in d["water"] if r.get("class") in ("stream", "river", "canal", "drain", "ditch")], "#aad3df", 1.0, 3)
    polys([r for r in d["infrastructure"] if r.get("class") in ("pier", "quay", "breakwater")], "#f2efe9", 4,
          edge="#b0a89c", lw=0.4)
    lines([r for r in d["infrastructure"] if r.get("class") in ("pier", "quay", "breakwater")], "#b0a89c", 1.5, 4)
    k = 500.0 / half                                        # thicker lines on a close map
    for cls in ("footway", "path", "steps", "cycleway", "bridleway", "track", "service", "pedestrian",
                "living_street", "unclassified", "residential", "tertiary", "secondary", "primary", "trunk",
                "motorway"):
        rows = [r for r in d["segment"] if r.get("subtype") == "road" and r.get("class") == cls and not r["tunnel"]]
        col, lw = ROAD[cls]
        if lw >= 0.8:
            lines(rows, "#b9b2a8", lw * k * 1.0 + 0.8, 5)
        lines(rows, col, lw * k, 6)
    lines([r for r in d["segment"] if r.get("subtype") == "rail" and not r["tunnel"]], "#707070", 0.8, 7)
    polys(d["building"], "#d9d0c9", 8, edge="#b9a99b", lw=0.3)
    trees = np.array([[r["g"].x, r["g"].y] for r in d["land"] if r.get("class") == "tree" and r["g"].geom_type == "Point"])
    if len(trees):
        ax.scatter(trees[:, 0], trees[:, 1], s=6 * k, c="#6fae5c", zorder=9, linewidths=0)
    if frame:
        ax.add_patch(plt.Rectangle((-frame, -frame), 2 * frame, 2 * frame, fill=False, ec="#d4002a", lw=1.6, zorder=20))
    ax.plot([0], [0], marker="+", ms=14, mew=1.6, color="#d4002a", zorder=21)
    bar = 10 ** np.floor(np.log10(half * 0.5))
    bar = bar * (5 if half * 0.5 / bar >= 5 else 2 if half * 0.5 / bar >= 2 else 1)
    x0, y0 = -half * 0.94, -half * 0.93
    ax.plot([x0, x0 + bar], [y0, y0], color="k", lw=2.5, zorder=22)
    ax.text(x0 + bar / 2, y0 + half * 0.02, f"{bar:.0f} m" if bar < 1000 else f"{bar / 1000:.0f} km", ha="center",
            fontsize=10, zorder=22, bbox=dict(fc="white", ec="none", alpha=0.7, pad=1.5))
    ax.text(half * 0.98, -half * 0.975, "© OpenStreetMap contributors, Overture Maps Foundation", ha="right",
            fontsize=8, zorder=22, bbox=dict(fc="white", ec="none", alpha=0.8, pad=1.5))
    ax.annotate("N", xy=(half * 0.9, half * 0.93), xytext=(half * 0.9, half * 0.78), ha="center", fontsize=11,
                arrowprops=dict(arrowstyle="-|>", color="k", lw=1.4), zorder=22)
    fig.savefig(out, dpi=100)
    plt.close(fig)
    return {k2: len(v) for k2, v in d.items()}


if __name__ == "__main__":
    place, cache, half, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
    frame = float(sys.argv[5]) if len(sys.argv) > 5 else None
    print(draw(place, cache, half, out, frame=frame))
