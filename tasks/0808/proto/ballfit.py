"""Study 0808: ball ends found from the round faces of the imported parts (what fr_axes stores for a sphere is only its
axis line, not its centre – the centre comes from the face's own points)."""
import numpy as np
from mathutils import Vector

DEBUG = False


def balls(ob):
    """[(centre in world m, radius)] of the ball faces (outside or inside) of one part."""
    me = ob.data
    if "fr_axis_faces" not in me:
        return []
    tri = np.asarray(me["fr_axis_faces"], int).reshape(-1, 3)
    n = len(me.vertices)
    co = np.empty(3 * n, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3).astype(float)
    lv = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", lv)
    axes = me["fr_axes"]
    out = []
    for start, count, axis in tri:
        t3 = co[lv[3 * start:3 * (start + count)]].reshape(-1, 3, 3)       # (every polygon is a triangle in an import)
        p = np.unique(t3.reshape(-1, 3), axis=0)
        if len(p) < 8:
            continue
        m = p.mean(0)
        q = p - m
        A = np.c_[2 * q, np.ones(len(q))]
        x, _res, rank, s = np.linalg.lstsq(A, (q * q).sum(1), rcond=None)
        if rank < 4 or s[-1] < 1e-3 * s[0] * np.abs(q).max():              # flat or a thin ring: no ball
            continue
        r = np.sqrt(max(0.0, x[3] + x[:3] @ x[:3]))
        off = np.abs(np.linalg.norm(q - x[:3], axis=1) - r).max()
        # the end circles of a plain rod or cone lie on a ball too: along the face's own axis a rod's distance from the axis
        # is a straight line, a ball's is an arc
        d = np.asarray(axes[7 * axis + 3:7 * axis + 6])
        z = (q - x[:3]) @ d
        w = np.linalg.norm(q - x[:3] - z[:, None] * d, axis=1)
        line = np.polyfit(z, w, 1) if np.ptp(z) > 1e-3 * r else (0.0, w.mean())
        arc = np.abs(np.polyval(line, z) - w).max()
        if DEBUG:
            print(ob.name, start, count, np.round((x[:3] + m) * 1e3, 2), "r", round(r * 1e3, 3), "off um", round(off * 1e6, 2), "arc", arc / r)
        if off < 2e-6 + 2e-5 * r and arc > 0.02 * r:
            c = np.array(ob.matrix_world) @ np.r_[x[:3] + m, 1.0]
            if not any(np.linalg.norm(c[:3] - d) < 1e-4 for d, _r in out):
                out.append((c[:3], float(r)))
    return out


def ends(link, others, tol=2e-4):
    """The two ball ends of a link and the part each one sits in: [(centre, radius, partner object or None)]."""
    got = []
    boxes = [(o, np.array([o.matrix_world @ Vector(v) for v in o.bound_box])) for o in others]
    boxes = [(o, b.min(0), b.max(0)) for o, b in boxes]                 # first the boxes: a big model has 11,000 other parts
    for c, r in balls(link):
        best = None
        for o in [o for o, lo, hi in boxes if np.all(c > lo - r) and np.all(c < hi + r)]:
            for d, q in balls(o):
                if np.linalg.norm(c - d) < tol and abs(q - r) < 0.1 * r + 1e-3:
                    best = o
        got.append((c, r, best))
    return got
