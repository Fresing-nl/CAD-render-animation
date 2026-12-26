"""Study 0532: checks on a built lay line (one cable or two) – bend radii, the rope's end at the cable's start, the
tensioner pads against the cable, the stripes' marks across a hand-over. Blender as a Python module."""
import bpy
import numpy as np

from fresing_render.blender import build, paths, paths_sea, spool


def resample(pts, step):
    d = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(d)])
    keep = np.concatenate([[True], d > 1e-9])
    pts, s = pts[keep], s[keep]
    q = np.arange(0.0, s[-1], step)
    return np.stack([np.interp(q, s, pts[:, k]) for k in range(3)], axis=1), q


def bend_radii(pts, step=0.05):
    """Bend radius at every point of the line resampled every ``step`` m (circle through three points 2 steps apart)."""
    p, s = resample(pts, step)
    a, b, c = p[:-4], p[2:-2], p[4:]
    ab, bc, ca = np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1)
    area2 = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    R = np.where(area2 > 1e-12, ab * bc * ca / np.maximum(2 * area2, 1e-30), np.inf)
    return R, s[2:-2], b


def smallest_bends(sc, it, where):
    """{zone: (radius m, s m, point)} at the frame shown: on deck (above z of the deck – 0.5), hanging (between),
    on the seabed (within 0.5 m of its lowest point)."""
    pts = paths.shape_now(sc, it)
    R, s, b = bend_radii(pts)
    zmin = pts[:, 2].min()
    zones = {"deck": b[:, 2] > where["deck_z"] - 0.5, "water": (b[:, 2] < where["water_z"]) & (b[:, 2] > zmin + 0.6),
             "seabed": b[:, 2] <= zmin + 0.6, "over the stern": (b[:, 2] <= where["deck_z"] - 0.5) & (b[:, 2] >= where["water_z"])}
    out = {}
    for k, m in zones.items():
        if m.any():
            i = np.flatnonzero(m)[np.argmin(R[m])]
            out[k] = (round(float(R[i]), 3), round(float(s[i]), 2), [round(float(v), 2) for v in b[i]])
    return out


def eval_verts(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    ev.to_mesh_clear()
    W = np.array(ev.matrix_world)
    return co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]


def rope_meets_cable(sc, it):
    """Smallest distance from the cable's first centre point to the drawn rope on the reel (its surface): ~ the cable's
    radius when the rope's end ring is where the cable starts."""
    sp = spool.of_cable(sc, it)
    if sp is None or sp.owner is None:
        return None
    pts = paths.shape_now(sc, it)
    v = eval_verts(sp.owner)
    if not len(v):
        return None
    d = np.linalg.norm(v - pts[0], axis=1)
    return {"nearest_rope_vertex_mm": round(1000 * float(d.min()), 2), "cable_radius_mm": round(500 * it.diameter, 1),
            "rope_vertices": int(len(v))}


def pads_vs_cable(sc, it, track_names=("Top track", "Bottom track"), x_range=(10.6, 11.4), z_band=(4.40, 4.60)):
    """How far the pads on the gripping run move along x in one frame, against the cable's pay-out in that frame (m)."""
    f0 = sc.frame_start + 10
    out = {}
    pay = []
    for f in (f0, f0 + 1):
        sc.frame_set(f)
        pay.append(paths_sea.payout(sc, it) if it.b_kind == "SEA" else 0.0)
    for tn in track_names:
        tr = next((t for t in sc.fresing.tracks if t.name == tn), None)
        if tr is None:
            continue
        cents = []
        for f in (f0, f0 + 1):
            sc.frame_set(f)
            obs = [o for o in sc.objects if o.get(build.PROP_NAME) == "TRACK PAD" and o.modifiers.get("FR track")]
            cs = []
            for o in obs:
                v = eval_verts(o)
                c = v.mean(axis=0)
                if x_range[0] < c[0] < x_range[1] and z_band[0] - 0.2 < c[2] < z_band[1] + 0.2:
                    cs.append(c)
            cents.append(np.array(cs))
        out[tn] = [len(cents[0]), len(cents[1])]
    # match each pad of frame f0 with its nearest in f0 + 1 along x
    a, b = cents[0], cents[1]
    moves = []
    for c in a:
        d = b - c
        k = np.argmin(np.abs(d[:, 2]) * 100 + np.abs(d[:, 0] + (pay[1] - pay[0])))
        moves.append(float(d[k, 0]))
    out["pay_per_frame_m"] = pay[1] - pay[0]
    out["pad_dx_per_frame_m"] = [round(m, 5) for m in moves]
    return out


def marks(sc, names):
    """The look's mark (s − paid out) of each cable's first and last point: where two cables hand over, the stripes run
    on when the marks agree."""
    out = {}
    for n in names:
        it = paths.find(sc, n)
        pts = paths.shape_now(sc, it)
        L = float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())
        pay = float(it.part.get("fr_cable_pay", 2.0)) - 2.0 if it.part.get("fr_cable_pay") is not None else None
        out[n] = {"length": round(L, 3), "pay": pay}
    return out
