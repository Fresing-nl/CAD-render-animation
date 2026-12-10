"""Task 0588: what the prototype is judged on – goes through? lies flat? stretch? – the same for every solver."""
import numpy as np


def surface_samples(x, tris, n=6):
    """Points spread over every triangle of the strap's middle surface (so a triangle cutting the edge between
    its corners is seen, not only its corners)."""
    pts = []
    for i in range(n + 1):
        for j in range(n + 1 - i):
            a, b = i / n, j / n
            c = 1.0 - a - b
            pts.append(a * x[tris[:, 0]] + b * x[tris[:, 1]] + c * x[tris[:, 2]])
    return np.concatenate(pts)


def judge(scene, x, tris, shape, near=0.03):
    """near: the strip either side of the edge (m) where 'lies on the edge' is judged."""
    nu, nv = shape
    h = scene.h
    S = surface_samples(x, tris)
    d, _ = scene.sdf(S)
    gap = d - h                   # 0 = the strap's face just touches the steel; < 0 = into it
    out = {}
    out["deepest_into_box_mm"] = round(float(-min(gap.min(), 0.0)) * 1000, 2)
    out["middle_surface_inside_box"] = bool((d < 0).any())     # the strap's middle inside the steel = gone through
    # near the edge: points whose nearest box feature is the edge region
    c = scene.box_centre()
    hx, hy, hz = scene.box_half
    rel = S - c
    at_edge = (np.abs(rel[:, 0] - hx) < near) & (np.abs(rel[:, 2] - hz) < near) & (np.abs(S[:, 1]) < hy)
    g = gap[at_edge]
    out["edge_gap_max_mm"] = round(float(g.max()) * 1000, 2) if g.size else None      # tenting off the edge
    # on the faces (5..30 cm from the edge): the gap across the width
    X = x.reshape(nu, nv, 3)
    dx, _ = scene.sdf(x)
    gx = (dx - h).reshape(nu, nv)
    top = (X[..., 0].mean(1) < -0.05) & (X[..., 0].mean(1) > -0.30) & (X[..., 2].mean(1) < 0.02)
    side = (X[..., 2].mean(1) < -0.05) & (X[..., 2].mean(1) > -0.30) & (np.abs(X[..., 0].mean(1)) < 0.02)
    for name, rows in (("top", top), ("side", side)):
        if rows.any():
            out[f"{name}_face_gap_mm"] = [round(float(gx[rows].min()) * 1000, 2), round(float(gx[rows].max()) * 1000, 2)]
        else:
            out[f"{name}_face_gap_mm"] = None
    # stretch along the strap, per leg (the top leg carries less: friction at the edge, capstan e^(-mu*pi/2))
    Ls = np.linalg.norm(X[1:] - X[:-1], axis=-1) / scene.cell - 1.0
    mid = 0.5 * (X[1:] + X[:-1]).mean(1)
    on_top = mid[:, 0] < -0.05
    on_side = mid[:, 2] < -0.05
    out["strain_top_leg_pct"] = round(float(Ls[on_top].mean()) * 100, 2) if on_top.any() else None
    out["strain_side_leg_pct"] = round(float(Ls[on_side].mean()) * 100, 2) if on_side.any() else None
    out["strain_p99_pct"] = round(float(np.percentile(Ls, 99)) * 100, 2)
    out["strain_max_pct"] = round(float(Ls.max()) * 100, 2)
    return out
