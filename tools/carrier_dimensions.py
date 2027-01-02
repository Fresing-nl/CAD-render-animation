"""Generate the review elevations from the Full triangles. Run with bpy, NumPy and Matplotlib."""
from pathlib import Path
import sys

import bpy  # noqa: F401  initialise mathutils before importing the vehicle builders
from matplotlib.figure import Figure
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fresing_render.core import vehicles as V  # noqa: E402

INK, ACCENT = "#16344b", "#00776e"


def elevation(vertices, faces, scale):
    """Orthogonal projection. Nearest surface at each sample, with outlines at depth breaks."""
    size = np.ceil(vertices[:, :2].max(0)*scale).astype(int)+3
    depth = np.full(tuple(size[::-1]), -100.)
    tri = vertices[faces]*[scale, scale, 1.]
    lo, hi = np.ceil(tri[:, :, :2].min(1)).astype(int), np.floor(tri[:, :, :2].max(1)).astype(int)
    width = hi-lo+1
    counts = width.prod(1)
    # Group triangles by projected area to bound temporary memory even on the large deck faces.
    for power in range(int(counts.max()).bit_length()):
        ids = np.flatnonzero((counts >= 2**power) & (counts < 2**(power+1)))
        chunk = max(1, 200000 >> power)
        for start in range(0, len(ids), chunk):
            group = ids[start:start+chunk]
            index = np.repeat(group, counts[group])
            j = np.arange(len(index))-np.repeat(np.cumsum(counts[group])-counts[group], counts[group])
            x = lo[index, 0]+j % width[index, 0]
            y = lo[index, 1]+j // width[index, 0]
            a, b, c = tri[index].transpose(1, 0, 2)
            u, v = (b-a).T, (c-a).T
            det = u[0]*v[1]-u[1]*v[0]
            dx, dy = x-a[:, 0], y-a[:, 1]
            with np.errstate(divide="ignore", invalid="ignore"):
                s = (dx*v[1]-dy*v[0])/det
                t = (dy*u[0]-dx*u[1])/det
                ok = (s >= 0) & (t >= 0) & (s+t <= 1)
                z = a[:, 2]+s*u[2]+t*v[2]
            np.maximum.at(depth, (y[ok], x[ok]), z[ok])
    gy, gx = np.gradient(depth)
    edge = np.hypot(gx, gy) > .032
    tone = np.where(edge, 1., np.where(depth < -90., 0., .14+.25*np.clip(np.hypot(gx, gy)*scale, 0, 1)))
    return 1.-tone[:, :, None]*np.array([.92, .76, .64])


def sheet(tag, kind, choices, title, reference):
    sp = V.new(kind, quality="full", load="none", **choices)
    design = V.design_of(sp)
    parts = design.make(sp, "full", False).parts
    vertices = np.concatenate([p.V for p in parts])
    offsets = np.cumsum([0]+[len(p.V) for p in parts[:-1]])
    faces = np.concatenate([p.T+i for p, i in zip(parts, offsets)])
    base = vertices.min(0)
    vertices -= base
    length, width, height = vertices.max(0)
    gap = 2.
    extent = length+width+gap+2.6
    scale = 2750/extent
    fig = Figure(figsize=(14, 14*(height+6.6)/extent), facecolor="white")
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set(xlim=(-1.8, extent-1.8), ylim=(-3.35, height+3.25), aspect="equal")
    ax.axis("off")

    def label(x, y, value, size=12, color=INK, **kw):
        ax.text(x, y, value, fontsize=size, color=color, va="center", **kw)

    def ruler(x, y, end, z, value):
        ax.plot([x, end], [y, z], color=ACCENT, lw=.9, marker="|" if z == y else "_", ms=10)
        label((x+end)/2, (y+z)/2, f"{1000*value:,.0f}", 13, ACCENT, ha="center",
              rotation=0 if z == y else 90, bbox=dict(fc="white", ec="none", pad=3))

    label(-1.3, height+2.53, title, 20, weight="bold")
    label(-1.3, height+1.93, "FULL MODEL    /    EMPTY    /    MILLIMETRES", 11, ACCENT, weight="bold")
    for x, dims, span, name in [(0, [0, 2, 1], length, "SIDE"), (length+gap, [1, 2, 0], width, "FRONT")]:
        view = vertices[:, dims].copy()
        if x == 0:
            view[:, 2] *= -1
        raster = elevation(view, faces, scale)
        h, w = np.array(raster.shape[:2])/scale
        ax.imshow(raster, origin="lower", extent=[x, x+w, 0, h], interpolation="lanczos")
        ax.plot([x-.25, x+span+.25], [0, 0], lw=.9, color=INK)
        label(x, height+1.12, name, 11, weight="bold")
        ruler(x, height+.52, x+span, height+.52, span)
    ruler(-.76, 0, -.76, height, height)
    # Locate the axle lines from the actual tyre geometry.
    wheels = [p for p in parts if p.name == "TYRE"]
    centres = sorted({round((p.V[:, 0].min()+p.V[:, 0].max())/2-base[0], 3) for p in wheels})
    for x in centres:
        ax.plot([x, x], [-1.21, 1.65], ls="-.", lw=.6, color=ACCENT)
    ruler(centres[0], -1.15, centres[-1], -1.15, centres[-1]-centres[0])
    if tag == "port":
        ruler(centres[1], -.45, centres[-2], -.45, centres[-2]-centres[1])
        beams = np.concatenate([p.V for p in parts if p.name == "WHEEL BEAM"])
        half = np.abs(beams[:, 1]).min()
        mid = length+gap-base[1]
        ruler(mid-half, -.45, mid+half, -.45, 2*half)
    else:
        label(length+gap+width/2, -.8, "Axle spacing is estimated", 11, ha="center")
    label(-1.3, -1.99, f"Published L × W × H     {reference}", 13, weight="bold")
    label(-1.3, -2.65, "Views and green dimensions derived from the review mesh. See REF.md for sources and estimates.", 11)
    out = Path("tasks/1042_page/f/drawings")
    out.mkdir(exist_ok=True)
    fig.savefig(out/f"{tag}.jpg", dpi=112, pil_kwargs={"quality": 88, "optimize": True})


if __name__ == "__main__":
    sheet("pot", "pot_carrier", dict(tonnes="80"), "Cinder 80    /    U-frame carrier", "11,000 × 7,200 × 3,850")
    sheet("port", "straddle_container", dict(over="two", lift=1.6, spreader=20),
          "Ravel 30    /    20 ft spreader", "10,300 × 4,870 × 12,500")
